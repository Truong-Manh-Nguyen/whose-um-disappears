"""Decode every clip once and summarise duration, sampling rate and failures.

Usage: python -m whose_um.check_audio data/edacc
"""

from __future__ import annotations

import argparse
import io
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from .data import is_scored, words


def inspect_clip(data: bytes | None) -> dict:
    if not data:
        return {"error": "no audio bytes"}
    try:
        audio, rate = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    except (sf.LibsndfileError, RuntimeError) as error:
        return {"error": f"decode failed: {type(error).__name__}"}
    if len(audio) == 0:
        return {"error": "zero samples"}
    return {
        "seconds": len(audio) / rate,
        "rate": rate,
        "channels": audio.shape[1],
        "finite": bool(np.isfinite(audio).all()),
        "silent": bool(np.abs(audio).max() < 1e-4),
    }


def summarise_audio(root: Path) -> dict:
    durations, rates, channels, errors = [], Counter(), Counter(), Counter()
    empty_text = silent = not_finite = 0
    for file in sorted(root.rglob("*.parquet")):
        for batch in pq.ParquetFile(file).iter_batches(batch_size=32, columns=["text", "audio"]):
            for row in batch.to_pylist():
                if not is_scored(row["text"]):
                    continue
                empty_text += not words(row["text"])
                info = inspect_clip(row["audio"]["bytes"])
                if "error" in info:
                    errors[info["error"]] += 1
                    continue
                durations.append(info["seconds"])
                rates[info["rate"]] += 1
                channels[info["channels"]] += 1
                silent += info["silent"]
                not_finite += not info["finite"]
    d = np.array(durations)
    return {
        "clips_decoded": len(d),
        "errors": dict(errors),
        "empty_text_segments": empty_text,
        "silent_clips": silent,
        "clips_with_non_finite_samples": not_finite,
        "sampling_rates": {str(k): v for k, v in rates.items()},
        "channels": {str(k): v for k, v in channels.items()},
        "hours": round(float(d.sum()) / 3600, 2),
        "seconds_quantiles": {q: round(float(np.quantile(d, float(q))), 2) for q in ("0", "0.05", "0.5", "0.95", "1")} if len(d) else {},
        "clips_over_30s": int((d > 30).sum()),
        "clips_under_0.1s": int((d < 0.1).sum()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path, default=Path("results/audio_check.json"))
    args = parser.parse_args()
    report = summarise_audio(args.root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
