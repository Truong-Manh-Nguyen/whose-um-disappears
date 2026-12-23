"""Estimates for H1, H3 and H4, the loss decomposition, and conversation-level bootstrap intervals."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .table import Speaker

RHO = 0.15  # fixed before any result: weight of a speaker with n tokens is n / (1 + (n - 1) * RHO)
DRAWS = 2000
SEED = 20261223
FILLED = ("um", "uh")
ARTICLES = ("a", "the")


def weight(n: np.ndarray) -> np.ndarray:
    return np.where(n > 0, n / (1 + (n - 1) * RHO), 0.0)


def resample(conversations: int, draws: int = DRAWS, seed: int = SEED) -> np.ndarray:
    """How often each conversation is drawn; the first row is the original sample."""
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(conversations, np.full(conversations, 1 / conversations), size=draws)
    return np.vstack([np.ones(conversations, dtype=int), counts])


class Sample:
    """Speakers together with one shared set of bootstrap draws."""

    def __init__(self, speakers: Sequence[Speaker], draws: int = DRAWS, seed: int = SEED):
        self.speakers = list(speakers)
        names = sorted({s.conversation for s in speakers})
        self.index = np.array([names.index(s.conversation) for s in speakers])
        self.counts = resample(len(names), draws, seed)

    def _total(self, values: np.ndarray) -> np.ndarray:
        """Sum of per-speaker values in every draw."""
        return self.counts[:, self.index] @ values

    def _mask(self, group: str) -> np.ndarray:
        return np.array([s.group == group for s in self.speakers], dtype=float)

    def miss_rate(self, group: str, kinds: Sequence[str]) -> np.ndarray:
        """Weighted mean of speakers' miss rates. Several kinds are pooled within a speaker."""
        n = np.array([sum(s.n[k] for k in kinds) for s in self.speakers], dtype=float)
        missed = np.array([sum(s.missed[k] for k in kinds) for s in self.speakers], dtype=float)
        w = weight(n) * self._mask(group)
        rate = np.divide(missed, n, out=np.zeros_like(n), where=n > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return self._total(w * rate) / self._total(w)

    def difference(self, group: str, kinds: Sequence[str], base: str = "N1") -> np.ndarray:
        """Unweighted mean over kinds of the group difference in miss rate."""
        return np.mean([self.miss_rate(group, [k]) - self.miss_rate(base, [k]) for k in kinds], axis=0)

    def decomposition(self, group: str, base: str = "N1") -> dict[str, np.ndarray]:
        """Split the gap in filled pauses lost per 100 words into a rate-of-use part and a miss-rate part."""
        use, miss = {}, {}
        for g in (group, base):
            mask = self._mask(g)
            words = self._total(np.array([s.words for s in self.speakers], dtype=float) * mask)
            for k in FILLED:
                n = self._total(np.array([s.n[k] for s in self.speakers], dtype=float) * mask)
                lost = self._total(np.array([s.missed[k] for s in self.speakers], dtype=float) * mask)
                use[g, k] = 100 * np.divide(n, words, out=np.full_like(n, np.nan), where=words > 0)
                miss[g, k] = np.divide(lost, n, out=np.zeros_like(n), where=n > 0)
        by_use = sum((use[group, k] - use[base, k]) * (miss[group, k] + miss[base, k]) / 2 for k in FILLED)
        by_miss = sum((miss[group, k] - miss[base, k]) * (use[group, k] + use[base, k]) / 2 for k in FILLED)
        lost = {g: sum(use[g, k] * miss[g, k] for k in FILLED) for g in (group, base)}
        return {
            f"lost_per_100_words_{group}": lost[group], f"lost_per_100_words_{base}": lost[base],
            "gap": lost[group] - lost[base], "gap_from_more_filled_pauses": by_use, "gap_from_higher_miss_rate": by_miss,
        }


@dataclass(frozen=True)
class Interval:
    estimate: float
    low95: float
    high95: float
    low90: float
    high90: float
    p: float  # two-sided, from the share of draws on either side of zero
    unusable_draws: int  # draws in which a group had no tokens

    @classmethod
    def of(cls, values: np.ndarray) -> Interval:
        estimate, draws = float(values[0]), values[1:]
        good = draws[np.isfinite(draws)]
        if not np.isfinite(estimate) or len(good) == 0:
            raise ValueError("A group has no tokens of this kind")
        low95, low90, high90, high95 = np.quantile(good, [0.025, 0.05, 0.95, 0.975])
        tail = min(int((good <= 0).sum()), int((good >= 0).sum()))
        p = min(1.0, 2 * (tail + 1) / (len(good) + 1))
        return cls(estimate, *map(float, (low95, high95, low90, high90)), p, len(draws) - len(good))


def holm(p_values: dict[str, float]) -> dict[str, float]:
    adjusted, running = {}, 0.0
    ordered = sorted(p_values, key=p_values.get)
    for rank, name in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p_values[name]))
        adjusted[name] = running
    return adjusted


def read_h1(h1: Interval, margin: float) -> str:
    """The reading fixed in section 6 of the plan. `margin` is a proportion, for example 0.10."""
    if h1.low95 > 0:
        return "L2 missed more often"
    if h1.high95 < 0:
        return "N1 missed more often"
    if h1.low90 > -margin and h1.high90 < margin:
        return "any difference is smaller than the margin"
    return "inconclusive"


def confirmatory(sample: Sample) -> dict[str, Interval]:
    """H1, H3 and H4. H2 needs the acoustic measurements and is computed elsewhere."""
    h1 = sample.difference("L2", FILLED)
    return {
        "H1": Interval.of(h1),
        "H3": Interval.of(h1 - sample.difference("L2", ARTICLES)),
        "H4": Interval.of(sample.difference("N2", FILLED)),
    }


def with_minimum(speakers: Sequence[Speaker], minimum: int = 5) -> list[Speaker]:
    """Speakers with at least `minimum` tokens of each filled pause."""
    return [s for s in speakers if all(s.n[k] >= minimum for k in FILLED)]
