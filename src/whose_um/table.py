"""Join recogniser output with the references and count outcomes per speaker."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .align import DELETED, KEPT, REPLACED, SWAPPED, Score, score
from .normalise import UM, output_tokens, reference_tokens
from .run_asr import read_done
from .segments import Segment


@dataclass
class Speaker:
    id: str
    conversation: str
    group: str
    n: Counter = field(default_factory=Counter)  # occurrences by type: um, uh, a, the
    missed: Counter = field(default_factory=Counter)
    outcomes: Counter = field(default_factory=Counter)  # (type, outcome)
    invented: int = 0
    words: int = 0
    word_errors: int = 0
    plain_words: int = 0

    def add(self, s: Score) -> None:
        for kind, outcome, _ in s.fillers:
            name = "um" if kind == UM else "uh"
            self.n[name] += 1
            self.missed[name] += outcome in (DELETED, REPLACED)
            self.outcomes[name, outcome] += 1
        for name, kept in s.articles:
            self.n[name] += 1
            self.missed[name] += not kept
        self.invented += s.invented
        self.words += s.reference_words
        self.word_errors += s.word_errors
        self.plain_words += s.plain_words


def load_outputs(path: Path, segments: list[Segment]) -> dict[str, str]:
    """Raw text by segment id. Every segment must be present, so nothing is dropped silently."""
    records = read_done(path)
    missing = [s.id for s in segments if s.id not in records]
    if missing:
        raise ValueError(f"{path} lacks {len(missing)} of {len(segments)} segments; finish the run first")
    return {s.id: records[s.id]["text"] for s in segments}


def has_loop(tokens: list[str], repeats: int = 6, longest: int = 8) -> bool:
    """True if a phrase of up to `longest` words comes at least `repeats` times in a row."""
    for size in range(1, longest + 1):
        run = 0
        for i in range(size, len(tokens)):
            run = run + 1 if tokens[i] == tokens[i - size] else 0
            if run >= size * (repeats - 1):
                return True
    return False


def speaker_table(
    segments: list[Segment], outputs: dict[str, str], *,
    max_seconds: float | None = None, drop_overlap: bool = False, loops: str = "score",
) -> list[Speaker]:
    """Count outcomes per speaker. `loops` says what to do with output that repeats a phrase over and over:
    "score" it like any other, "drop" the segment, or count every filled pause in it as "missed"."""
    if loops not in ("score", "drop", "missed"):
        raise ValueError(loops)
    speakers: dict[str, Speaker] = {}
    for segment in segments:
        if max_seconds is not None and segment.seconds >= max_seconds:
            continue
        if drop_overlap and re.search(r"<OVERLAP>", segment.text):
            continue
        reference, output = reference_tokens(segment.text), output_tokens(outputs[segment.id])
        if loops != "score" and has_loop(output) and not has_loop(reference):
            if loops == "drop":
                continue
            output = []
        speaker = speakers.setdefault(segment.speaker, Speaker(segment.speaker, segment.conversation, segment.group))
        speaker.add(score(reference, output))
    return list(speakers.values())


__all__ = ["DELETED", "KEPT", "REPLACED", "SWAPPED", "Speaker", "load_outputs", "speaker_table"]
