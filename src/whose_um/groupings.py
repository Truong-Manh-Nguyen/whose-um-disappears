"""H1 with two other ways to group native speakers. Added after the results (DEVIATIONS.md).

Usage: python -m whose_um.groupings --data data/edacc --out outputs
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from .data import load_config
from .lock import require_locked_protocol
from .segments import _rows, load_segments
from .stats import FILLED, Interval, Sample
from .table import Speaker, load_outputs, speaker_table

SOUTH_AFRICAN = "South African English"


def regroup(speakers: list[Speaker], first_language: dict[str, str]) -> dict[str, list[Speaker]]:
    """Speaker lists in which N1 is replaced by another native group."""
    return {
        "without_south_african": [s for s in speakers if first_language[s.id] != SOUTH_AFRICAN],
        "all_native_together": [replace(s, group="N1") if s.group == "N2" else s for s in speakers],
    }


def h1(speakers: list[Speaker]) -> dict:
    sample = Sample(speakers)
    gap = Interval.of(sample.difference("L2", FILLED), sample.df("L2", "N1"))
    return {"native_speakers": sum(s.group == "N1" for s in speakers), "gap": asdict(gap)}


def one_system(system: str, data: Path, out: Path) -> dict:
    segments = load_segments(data, load_config("data.yaml"), "main")
    speakers = speaker_table(segments, load_outputs(out / f"{system}_main.jsonl", segments))
    first_language = {row["speaker"]: row["l1"] for _, _, row in _rows(data, ["speaker", "l1"])}
    return {name: h1(people) for name, people in regroup(speakers, first_language).items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data/edacc"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--results", type=Path, default=Path("results/groupings.json"))
    args = parser.parse_args()
    digest = require_locked_protocol()
    names = ("S1", "S2", "S3", "S4")
    with ProcessPoolExecutor() as pool:
        jobs = {name: pool.submit(one_system, name, args.data, args.out) for name in names}
        report = {"protocol_sha256": digest, "systems": {name: job.result() for name, job in jobs.items()}}
    args.results.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
