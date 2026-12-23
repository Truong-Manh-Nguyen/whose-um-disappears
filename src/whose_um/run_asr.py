"""Run one recogniser and append each batch to a JSONL file as soon as it is done.

Usage: python -m whose_um.run_asr S1 --data data/edacc --subset pilot --out outputs
Start the same command again after an interruption: finished segments are skipped.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import time
from collections.abc import Iterable, Iterator
from pathlib import Path

import numpy as np

from .data import load_config
from .lock import require_locked_protocol
from .segments import SAMPLE_RATE, iter_audio, load_segments
from .systems import KINDS, WINDOW, fetch, sha256

PACKAGES = ("torch", "transformers", "crisperwhisper", "ctranslate2-crisperwhisper", "numpy", "soxr")


def read_done(path: Path) -> dict[str, dict]:
    """Finished records. A half-written last line is cut off so that appending is safe."""
    if not path.exists():
        return {}
    data = path.read_bytes()
    end = data.rfind(b"\n") + 1
    if end != len(data):
        with path.open("r+b") as handle:
            handle.truncate(end)
    done = {}
    for line in data[:end].splitlines():
        record = json.loads(line)
        if record["id"] in done:
            raise ValueError(f"{path} contains {record['id']} twice")
        done[record["id"]] = record
    return done


def batches(clips: list[tuple[str, np.ndarray]], short_batch: int, long_batch: int) -> Iterator[list[tuple[str, np.ndarray]]]:
    """Group clips of similar length; clips over 30 s never share a batch with shorter ones."""
    ordered = sorted(clips, key=lambda c: len(c[1]))
    for selected, size in (
        ([c for c in ordered if len(c[1]) <= WINDOW], short_batch),
        ([c for c in ordered if len(c[1]) > WINDOW], long_batch),
    ):
        for start in range(0, len(selected), size):
            yield selected[start : start + size]


def check_same_run(path: Path, info: dict) -> None:
    """Refuse to mix two models or settings in one output file."""
    if not path.exists():
        path.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
        return
    old = json.loads(path.read_text(encoding="utf-8"))
    changed = [k for k in ("system", "config", "subset", "weights_sha256", "packages", "batch") if old.get(k) != info[k]]
    if changed:
        raise ValueError(f"{path} was written with a different {', '.join(changed)}; use another output folder")


def run(system, chunks: Iterable[list[tuple[str, np.ndarray]]], out: Path, short_batch: int, long_batch: int) -> int:
    done = read_done(out)
    written = 0
    with out.open("a", encoding="utf-8") as handle:
        for clips in chunks:
            for batch in batches([c for c in clips if c[0] not in done], short_batch, long_batch):
                start = time.perf_counter()
                texts = system.transcribe([audio for _, audio in batch])
                spent = time.perf_counter() - start
                if len(texts) != len(batch):
                    raise RuntimeError(f"Expected {len(batch)} transcripts, got {len(texts)}")
                total = sum(len(audio) for _, audio in batch)
                for (segment_id, audio), text in zip(batch, texts):
                    record = {
                        "id": segment_id, "text": text, "audio_s": round(len(audio) / SAMPLE_RATE, 3),
                        "compute_s": round(spent * len(audio) / total, 4),
                    }
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
                written += len(batch)
            print(f"{out.name}: {len(done) + written} segments done", flush=True)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("system", choices=["S1", "S2", "S3", "S4"])
    parser.add_argument("--data", type=Path, default=Path("data/edacc"))
    parser.add_argument("--subset", choices=["pilot", "main"], default="pilot")
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--short-batch", type=int, default=16)
    parser.add_argument("--long-batch", type=int, default=4)
    args = parser.parse_args()
    if args.subset == "main":
        require_locked_protocol()

    import torch

    config = load_config("systems.yaml")[args.system]
    folder = fetch(config)
    weights = [p for p in folder.iterdir() if p.suffix in (".safetensors", ".bin")]
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / f"{args.system}_{args.subset}"
    check_same_run(stem.with_suffix(".info.json"), {
        "system": args.system, "config": config, "subset": args.subset,
        "weights_sha256": {p.name: sha256(p.resolve()) for p in weights},
        "packages": {name: importlib.metadata.version(name) for name in PACKAGES},
        "batch": [args.short_batch, args.long_batch],
        "gpu": torch.cuda.get_device_name() if torch.cuda.is_available() else None,
    })
    wanted = {s.id for s in load_segments(args.data, load_config("data.yaml"), args.subset)}
    out = stem.with_suffix(".jsonl")
    wanted -= set(read_done(out))
    print(f"{args.system}: {len(wanted)} segments to do", flush=True)
    if wanted:
        run(KINDS[config["kind"]](folder, config), iter_audio(args.data, wanted), out, args.short_batch, args.long_batch)


if __name__ == "__main__":
    main()
