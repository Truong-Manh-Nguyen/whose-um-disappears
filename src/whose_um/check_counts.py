"""Gate 1: recompute the plan's reference counts and compare every number.

Usage: python -m whose_um.check_counts data/edacc
Exits with status 1 if any number differs.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from .data import conversation_of, count_pauses, group_of, is_scored, load_config, words


def read_rows(root: Path) -> list[dict]:
    files = sorted(root.rglob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"No parquet files under {root}")
    rows = []
    for file in files:
        rows += pq.read_table(file, columns=["speaker", "text", "l1"]).to_pylist()
    return rows


def summarise(rows: list[dict], config: dict) -> dict:
    pilot_ids = set(config["pilot_conversations"])
    speakers: dict[str, dict] = {}
    lengths = []
    backchannel = long_pauses = 0
    for row in rows:
        if not is_scored(row["text"]):
            continue
        tokens = words(row["text"])
        pauses = count_pauses(tokens)
        lengths.append(len(tokens))
        backchannel += pauses.backchannel
        if len(tokens) > 75:
            long_pauses += pauses.um + pauses.uh
        group = group_of(row["l1"], config["groups"])
        entry = speakers.setdefault(
            row["speaker"],
            {"group": group, "conversation": conversation_of(row["speaker"]), "words": 0, "um": 0, "uh": 0},
        )
        if entry["group"] != group:
            raise ValueError(f"Speaker {row['speaker']} has more than one group")
        entry["words"] += len(tokens)
        entry["um"] += pauses.um
        entry["uh"] += pauses.uh

    def by_group(selected: list[dict]) -> dict:
        out: dict[str, Counter] = defaultdict(Counter)
        for s in selected:
            out[s["group"]].update(
                speakers=1, words=s["words"], um=s["um"], uh=s["uh"],
                speakers_5_um=int(s["um"] >= 5), speakers_5_uh=int(s["uh"] >= 5),
            )
        return {g: dict(c) for g, c in out.items()}

    everyone = list(speakers.values())
    pilot = [s for s in everyone if s["conversation"] in pilot_ids]
    main = [s for s in everyone if s["conversation"] not in pilot_ids]
    total = sum(s["um"] + s["uh"] for s in everyone)
    return {
        "all": {
            "segments": len(lengths),
            "conversations": len({s["conversation"] for s in everyone}),
            "backchannel_uh_excluded": backchannel,
            "segments_over_75_words": sum(n > 75 for n in lengths),
            "longest_segment_words": max(lengths, default=0),
            "share_of_pauses_in_long_segments": round(long_pauses / total, 4) if total else None,
            "groups": by_group(everyone),
        },
        "pilot": {
            "conversations": len({s["conversation"] for s in pilot}),
            "speakers": dict(Counter(s["group"] for s in pilot)),
            "filled_pauses": sum(s["um"] + s["uh"] for s in pilot),
        },
        "main": {"conversations": len({s["conversation"] for s in main}), "groups": by_group(main)},
    }


def differences(expected: dict, found: dict, path: str = "") -> list[str]:
    out = []
    for key, want in expected.items():
        got = found.get(key)
        here = f"{path}{key}"
        if isinstance(want, dict):
            out += differences(want, got or {}, here + ".")
        elif got != want:
            out.append(f"{here}: expected {want}, found {got}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path, default=Path("results/data_counts.json"))
    args = parser.parse_args()
    found = summarise(read_rows(args.root), load_config("data.yaml"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    problems = differences(load_config("expected_counts.yaml"), found)
    print(json.dumps(found, indent=2))
    print("\n".join(["MISMATCH", *problems]) if problems else "ALL COUNTS MATCH")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
