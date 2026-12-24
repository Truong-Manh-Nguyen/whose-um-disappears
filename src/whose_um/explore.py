"""Exploratory results for S2 (PROTOCOL.md, section 10) and checks added after the results (DEVIATIONS.md).

Usage: python -m whose_um.explore --data data/edacc --out outputs
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from .align import align
from .data import load_config
from .lock import require_locked_protocol
from .normalise import FILLERS, output_tokens, reference_tokens
from .segments import Segment, _rows, load_segments
from .stats import FILLED, Interval, Sample
from .table import Speaker, load_outputs, speaker_table


def compare(speakers: list[Speaker], first: set[str], second: set[str]) -> dict:
    """H1's estimate for two other sets of speakers."""
    chosen = [replace(s, group="first" if s.id in first else "second") for s in speakers if s.id in first | second]
    sample = Sample(chosen)
    rate = {g: float(np.mean([sample.miss_rate(g, [k])[0] for k in FILLED])) for g in ("first", "second")}
    gap = Interval.of(sample.difference("first", FILLED, "second"), sample.df("first", "second"))
    return {"speakers": [len(first), len(second)], "miss_rate": [rate["first"], rate["second"]], "gap": asdict(gap)}


def isolated_matches(segments: list[Segment], outputs: dict[str, str]) -> dict:
    """Pooled miss rate if a kept filled pause also needed a matching word right before or after it.

    Without one, the match may be a chance pairing with an invented filled pause."""
    n: Counter = Counter()
    for segment in segments:
        reference, output = reference_tokens(segment.text), output_tokens(outputs[segment.id])
        if not any(token in FILLERS for token in reference):
            continue
        pairs = align(reference, output)
        same = [i is not None and j is not None and reference[i] == output[j] for i, j in pairs]
        for k, (i, j) in enumerate(pairs):
            if i is None or reference[i] not in FILLERS:
                continue
            n[segment.group, "all"] += 1
            if j is None or output[j] not in FILLERS:
                n[segment.group, "missed"] += 1
            elif len(pairs) > 1 and not any(same[max(k - 1, 0):k] + same[k + 1:k + 2]):
                n[segment.group, "isolated"] += 1
    return {g: {"missed": n[g, "missed"] / n[g, "all"], "missed_or_isolated": (n[g, "missed"] + n[g, "isolated"]) / n[g, "all"]}
            for g in ("N1", "N2", "L2")}


def losses_by_type(speakers: list[Speaker]) -> dict:
    """Use per 100 words and the loss decomposition of L2 against N1, for "um" and "uh" separately."""
    sample = Sample(speakers)
    df = sample.df("L2", "N1")
    words = {g: sum(s.words for s in speakers if s.group == g) for g in ("N1", "N2", "L2")}
    return {k: {
        "used_per_100_words": {g: 100 * sum(s.n[k] for s in speakers if s.group == g) / words[g] for g in words},
        **{name: asdict(Interval.of(v, df)) for name, v in sample.decomposition("L2", kinds=[k]).items()},
    } for k in FILLED}


def invented_per_100_words(speakers: list[Speaker]) -> dict[str, float]:
    return {g: 100 * sum(s.invented for s in speakers if s.group == g) / sum(s.words for s in speakers if s.group == g)
            for g in ("N1", "N2", "L2")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data/edacc"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--results", type=Path, default=Path("results/exploratory.json"))
    args = parser.parse_args()
    digest = require_locked_protocol()
    segments = load_segments(args.data, load_config("data.yaml"), "main")
    outputs = load_outputs(args.out / "S2_main.jsonl", segments)
    speakers = speaker_table(segments, outputs)
    group = {s.id: s.group for s in speakers}
    about = {row["speaker"]: row for _, _, row in _rows(args.data, ["speaker", "accent", "gender", "l1"])}
    members = lambda g, test=lambda row: True: {s for s in group if group[s] == g and test(about[s])}
    us_uk = members("L2", lambda r: r["accent"] in ("Mainstream US English", "Southern British English"))
    vietnamese = members("L2", lambda r: r["l1"] == "Vietnamese")
    report = {
        "protocol_sha256": digest, "system": "S2",
        "planned": {
            "L2_with_US_or_British_accent_label_vs_other_L2": compare(speakers, us_uk, members("L2") - us_uk),
            "L2_without_that_label_vs_N1": compare(speakers, members("L2") - us_uk, members("N1")),
            "Vietnamese_vs_other_L2": compare(speakers, vietnamese, members("L2") - vietnamese),
            **{f"women_vs_men_in_{g}": compare(speakers, members(g, lambda r: r["gender"] == "female"),
                                               members(g, lambda r: r["gender"] == "male")) for g in ("N1", "L2")},
        },
        "added_after_the_results": {
            "isolated_matches": isolated_matches(segments, outputs),
            "losses_by_type": losses_by_type(speakers),
            "invented_per_100_words": invented_per_100_words(speakers),
            "invented_per_100_words_without_loops": invented_per_100_words(speaker_table(segments, outputs, loops="drop")),
        },
    }
    args.results.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
