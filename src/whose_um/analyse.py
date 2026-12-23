"""Step 5: the locked analysis of the main set.

Usage: python -m whose_um.analyse --data data/edacc --out outputs --margin 0.10
Refuses to run until the protocol is locked at Gate 2.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from .data import load_config
from .glmm import mixed_model
from .lock import require_locked_protocol
from .segments import Segment, load_segments
from .stats import FILLED, Interval, Sample, confirmatory, read_h1, with_minimum
from .table import Speaker, load_outputs, speaker_table


def analyse(segments: list[Segment], outputs: dict[str, str], margin: float) -> dict:
    speakers = speaker_table(segments, outputs)
    sample = Sample(speakers)
    tests = confirmatory(sample)

    def h1(chosen: list[Speaker]) -> dict:
        return asdict(Interval.of(Sample(chosen).difference("L2", FILLED)))

    checks: dict[str, Callable[[], dict]] = {
        "segments_under_30_s": lambda: h1(speaker_table(segments, outputs, max_seconds=30)),
        "without_overlap": lambda: h1(speaker_table(segments, outputs, drop_overlap=True)),
        "speakers_with_5_of_each": lambda: h1(with_minimum(speakers)),
        "mixed_model": lambda: mixed_model(speakers),
    }
    groups = {}
    for group in ("N1", "N2", "L2"):
        members = [s for s in speakers if s.group == group]
        groups[group] = {
            "speakers": len(members),
            "miss_rate": {k: asdict(Interval.of(sample.miss_rate(group, [k]))) for k in FILLED},
            "outcomes": {f"{k}_{o}": sum(s.outcomes[k, o] for s in members)
                         for k in FILLED for o in ("kept", "swapped", "replaced", "deleted")},
            "invented_per_100_words": 100 * sum(s.invented for s in members) / sum(s.words for s in members),
            "wer_without_filled_pauses": sum(s.word_errors for s in members) / sum(s.plain_words for s in members),
        }
    return {
        "tests": {name: asdict(value) for name, value in tests.items()},
        "h1_reading": read_h1(tests["H1"], margin),
        "h1_by_type": {k: asdict(Interval.of(sample.difference("L2", [k]))) for k in FILLED},
        "decomposition_L2_vs_N1": {k: asdict(Interval.of(v)) for k, v in sample.decomposition("L2").items()},
        "groups": groups,
        "robustness_H1": {name: check() for name, check in checks.items()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data/edacc"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--margin", type=float, required=True)
    parser.add_argument("--results", type=Path, default=Path("results/main.json"))
    args = parser.parse_args()
    digest = require_locked_protocol()
    segments = load_segments(args.data, load_config("data.yaml"), "main")
    report = {"protocol_sha256": digest, "systems": {}}
    for system in ("S1", "S2", "S3", "S4"):
        outputs = load_outputs(args.out / f"{system}_main.jsonl", segments)
        report["systems"][system] = analyse(segments, outputs, args.margin)
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.results}")


if __name__ == "__main__":
    main()
