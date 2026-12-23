"""Step 5: the locked analysis of the main set.

Usage: python -m whose_um.analyse --data data/edacc --out outputs --margin 0.10
Refuses to run until the protocol is locked at Gate 2.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .data import load_config
from .glmm import mixed_model
from .lock import require_locked_protocol
from .normalise import output_tokens, reference_tokens
from .segments import Segment, load_segments
from .stats import ARTICLES, FILLED, Interval, Sample, confirmatory, general_claim, holm, read_h1, with_minimum
from .table import Speaker, has_loop, load_outputs, speaker_table


# Unmarked filled pauses per marked one that the listening check cannot exclude (PROTOCOL.md, section 9).
UNMARKED_UPPER = {"L2": 0.42, "N1": 0.62}


def analyse(segments: list[Segment], outputs: dict[str, str], margin: float) -> dict:
    speakers = speaker_table(segments, outputs)
    sample = Sample(speakers)
    tests = confirmatory(sample)

    gap_df = sample.df("L2", "N1")

    def h1(chosen: list[Speaker]) -> dict:
        s = Sample(chosen)
        return asdict(Interval.of(s.difference("L2", FILLED), s.df("L2", "N1")))

    def h1_types_pooled() -> dict:
        gap = sample.miss_rate("L2", FILLED) - sample.miss_rate("N1", FILLED)
        return asdict(Interval.of(gap, gap_df))

    checks: dict[str, Callable[[], dict]] = {
        "segments_under_30_s": lambda: h1(speaker_table(segments, outputs, max_seconds=30)),
        "without_overlap": lambda: h1(speaker_table(segments, outputs, drop_overlap=True)),
        "without_repetition_loops": lambda: h1(speaker_table(segments, outputs, loops="drop")),
        "loops_counted_as_missed": lambda: h1(speaker_table(segments, outputs, loops="missed")),
        "um_and_uh_pooled": h1_types_pooled,
        "log_odds_scale": lambda: asdict(Interval.of(sample.log_odds_difference("L2", FILLED), gap_df)),
        "speakers_with_5_of_each": lambda: h1(with_minimum(speakers)),
        "mixed_model": lambda: mixed_model(speakers),
    }
    group_rates = [float(np.mean([sample.miss_rate(g, [k])[0] for k in FILLED])) for g in ("N1", "L2")]
    gaps = [float(sample.difference("L2", [k])[0]) for k in FILLED]
    loops = Counter(
        s.group for s in segments
        if has_loop(output_tokens(outputs[s.id])) and not has_loop(reference_tokens(s.text))
    )

    def precision(members: list[Speaker]) -> float:
        """Precision: the share of output filled pauses that are paired with a reference one."""
        kept = sum(s.outcomes[k, o] for s in members for k in FILLED for o in ("kept", "swapped"))
        invented = sum(s.invented for s in members)
        return kept / (kept + invented) if kept + invented else float("nan")

    groups = {}
    for group in ("N1", "N2", "L2"):
        members = [s for s in speakers if s.group == group]
        groups[group] = {
            "speakers": len(members),
            "miss_rate": {k: asdict(Interval.of(sample.miss_rate(group, [k]), sample.df(group))) for k in FILLED},
            "outcomes": {f"{k}_{o}": sum(s.outcomes[k, o] for s in members)
                         for k in FILLED for o in ("kept", "swapped", "replaced", "deleted")},
            "segments_with_loops": loops[group],
            "output_pauses_matched": precision(members),
            "invented_per_100_words": 100 * sum(s.invented for s in members) / sum(s.words for s in members),
            "wer_without_filled_pauses": sum(s.word_errors for s in members) / sum(s.plain_words for s in members),
        }
    return {
        "tests": {name: asdict(value) for name, value in tests.items()},
        "holm_p": holm({name: tests[name].p for name in ("H3", "H4")}),
        "h1_reading": read_h1(tests["H1"], margin, group_rates, gaps),
        "h1_by_type": {k: asdict(Interval.of(sample.difference("L2", [k]), gap_df)) for k in FILLED},
        "decomposition_L2_vs_N1": {k: asdict(Interval.of(v, gap_df)) for k, v in sample.decomposition("L2").items()},
        "groups": groups,
        "gap_by_word_log_odds": {k: float(sample.log_odds_difference("L2", [k])[0]) for k in (*FILLED, *ARTICLES)},
        "within_mixed_conversations": sample.paired_gap("L2"),
        "unmarked_pauses": {
            "all_in_L2": asdict(Interval.of(sample.unmarked("L2", UNMARKED_UPPER["L2"]), gap_df)),
            "all_in_N1": asdict(Interval.of(sample.unmarked("L2", -UNMARKED_UPPER["N1"]), gap_df)),
            "tipping_point": sample.tipping_point("L2"),
        },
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
    report["general_claim_allowed"] = general_claim({s: r["h1_reading"] for s, r in report["systems"].items()})
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.results}")


if __name__ == "__main__":
    main()
