"""Step 3: pooled pilot results and the choice of the primary system.

Nothing here reports speakers or groups, so the choice cannot be guided by the comparison of interest.

Usage: python -m whose_um.pilot --data data/edacc --out outputs
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data import load_config
from .run_asr import read_done
from .segments import load_segments
from .table import KEPT, SWAPPED, Speaker, load_outputs, speaker_table

ORDER = ("S1", "S2", "S4", "S3")
LOW, HIGH = 0.10, 0.90


def pooled(speakers: list[Speaker]) -> dict:
    total = sum(s.n["um"] + s.n["uh"] for s in speakers)
    outcome = lambda *names: sum(s.outcomes[kind, name] for s in speakers for kind in ("um", "uh") for name in names)
    return {
        "speakers": len(speakers),
        "filled_pauses": total,
        "kept_rate": outcome(KEPT, SWAPPED) / total,
        "swapped_rate": outcome(SWAPPED) / total,
        "invented_per_100_words": 100 * sum(s.invented for s in speakers) / sum(s.words for s in speakers),
        "wer_without_filled_pauses": sum(s.word_errors for s in speakers) / sum(s.plain_words for s in speakers),
    }


def choose(kept_rates: dict[str, float]) -> str | None:
    """First system in the fixed order whose pooled retention lies in [10%, 90%]; None means stop and ask."""
    if set(kept_rates) != set(ORDER):
        raise ValueError("All four systems are needed before choosing")
    return next((s for s in ORDER if LOW <= kept_rates[s] <= HIGH), None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data/edacc"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--results", type=Path, default=Path("results/pilot.json"))
    args = parser.parse_args()
    config = load_config("data.yaml")
    segments = load_segments(args.data, config, "pilot")
    main_hours = sum(s.seconds for s in load_segments(args.data, config, "main")) / 3600
    report = {}
    for system in ORDER:
        path = args.out / f"{system}_pilot.jsonl"
        report[system] = pooled(speaker_table(segments, load_outputs(path, segments)))
        records = read_done(path).values()
        speed = sum(r["audio_s"] for r in records) / sum(r["compute_s"] for r in records)
        report[system] |= {"audio_seconds_per_compute_second": speed, "main_set_hours_at_this_speed": main_hours / speed}
    primary = choose({s: r["kept_rate"] for s, r in report.items()})
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text(json.dumps({"systems": report, "primary": primary}, indent=2) + "\n", encoding="utf-8")
    for system, r in report.items():
        print(system, " ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))
    print(f"Primary system: {primary}" if primary else "STOP: no system keeps between 10% and 90%. Ask before going on.")


if __name__ == "__main__":
    main()
