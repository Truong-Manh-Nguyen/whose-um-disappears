"""Load EdAcc metadata, assign speaker groups and count filled pauses."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

IGNORE_MARK = "IGNORE_TIME_SEGMENT_IN_SCORING"
TAG = re.compile(r"<[^>]*>")
UM = {"UM"}
UH = {"UH", "UHH"}
BACKCHANNEL_NEXT = {"HUH", "OH"}
CONFIG_DIR = Path(__file__).resolve().parents[2] / "configs"


def load_config(name: str) -> dict:
    return yaml.safe_load((CONFIG_DIR / name).read_text(encoding="utf-8"))


def is_scored(text: str) -> bool:
    return IGNORE_MARK not in text


def words(text: str) -> list[str]:
    """Reference words in upper case, without tags or surrounding punctuation."""
    tokens = (t.strip(".,?!;:\"()[]") for t in TAG.sub(" ", text).upper().split())
    return [t for t in tokens if t]


@dataclass(frozen=True)
class PauseCount:
    um: int
    uh: int
    backchannel: int  # "uh" left out because "huh" or "oh" follows


def count_pauses(tokens: list[str]) -> PauseCount:
    um = uh = backchannel = 0
    for i, token in enumerate(tokens):
        if token in UM:
            um += 1
        elif token in UH:
            if i + 1 < len(tokens) and tokens[i + 1] in BACKCHANNEL_NEXT:
                backchannel += 1
            else:
                uh += 1
    return PauseCount(um, uh, backchannel)


def group_of(l1: str, groups: dict[str, list[str]]) -> str:
    for name, values in groups.items():
        if l1.strip() in values:
            return name
    return "L2"


def conversation_of(speaker: str) -> str:
    """`EDACC-C07-A` belongs to conversation `EDACC-C07`."""
    match = re.fullmatch(r"(EDACC-C\d+)-[A-Z0-9]+", speaker)
    if not match:
        raise ValueError(f"Unexpected speaker id: {speaker!r}")
    return match.group(1)
