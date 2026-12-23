"""Stable segment ids, metadata and 16 kHz audio."""

from __future__ import annotations

import io
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from .data import conversation_of, group_of, is_scored

SAMPLE_RATE = 16_000


@dataclass(frozen=True)
class Segment:
    id: str  # split and row number, for example "test-00042"
    speaker: str
    conversation: str
    group: str
    text: str
    seconds: float


def _files(root: Path) -> list[Path]:
    files = sorted(root.rglob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"No parquet files under {root}")
    return files


def _rows(root: Path, columns: list[str]) -> Iterator[tuple[Path, str, dict]]:
    position: dict[str, int] = {}
    for file in _files(root):
        split = file.name.split("-")[0]
        for batch in pq.ParquetFile(file).iter_batches(batch_size=64, columns=columns):
            for row in batch.to_pylist():
                index = position.get(split, 0)
                position[split] = index + 1
                yield file, f"{split}-{index:05d}", row


def load_segments(root: Path, config: dict, subset: str) -> list[Segment]:
    """Scored segments of the pilot set, the main set or both ("all")."""
    pilot = set(config["pilot_conversations"])
    out = []
    for _, segment_id, row in _rows(root, ["speaker", "text", "l1", "audio"]):
        conversation = conversation_of(row["speaker"])
        if not is_scored(row["text"]) or (subset != "all" and (conversation in pilot) != (subset == "pilot")):
            continue
        out.append(Segment(
            segment_id, row["speaker"], conversation, group_of(row["l1"], config["groups"]), row["text"],
            sf.info(io.BytesIO(row["audio"]["bytes"])).duration,
        ))
    return out


def iter_audio(root: Path, wanted: set[str]) -> Iterator[list[tuple[str, np.ndarray]]]:
    """Yield the wanted clips one parquet file at a time, as 16 kHz mono float32."""
    import soxr

    clips: list[tuple[str, np.ndarray]] = []
    current = None
    for file, segment_id, row in _rows(root, ["audio"]):
        if file != current:
            if clips:
                yield clips
            clips, current = [], file
        if segment_id not in wanted:
            continue
        audio, rate = sf.read(io.BytesIO(row["audio"]["bytes"]), dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        clips.append((segment_id, soxr.resample(audio, rate, SAMPLE_RATE, quality="HQ").astype(np.float32)))
    if clips:
        yield clips
