"""Estimates for H1, H3 and H4, the loss decomposition, and conversation-level bootstrap intervals."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from scipy.stats import t as student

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

    def log_odds_difference(self, group: str, kinds: Sequence[str], base: str = "N1") -> np.ndarray:
        """Like `difference`, on the log-odds scale, so that kinds with different base rates compare."""
        with np.errstate(divide="ignore", invalid="ignore"):
            logit = lambda g, k: (lambda r: np.log(r / (1 - r)))(self.miss_rate(g, [k]))
            return np.mean([logit(group, k) - logit(base, k) for k in kinds], axis=0)

    def paired_gap(self, group: str, base: str = "N1") -> dict[str, float | int]:
        """Mean gap within conversations that pair the two groups: same call, same transcriber. Descriptive only."""
        gaps = []
        for c in range(self.counts.shape[1]):
            pair = {s.group: s for s, i in zip(self.speakers, self.index) if i == c}
            if set(pair) == {group, base} and all(sum(s.n[k] for k in FILLED) for s in pair.values()):
                rate = {g: sum(s.missed[k] for k in FILLED) / sum(s.n[k] for k in FILLED) for g, s in pair.items()}
                gaps.append(rate[group] - rate[base])
        return {"conversations": len(gaps), "mean_gap": float(np.mean(gaps)) if gaps else float("nan")}

    def unmarked(self, group: str, extra: float, base: str = "N1") -> np.ndarray:
        """`difference` if one group had `extra` more filled pauses per marked one that the reference leaves out
        and the recogniser missed. Positive `extra` adds them to `group`, negative to `base`."""
        rates = {g: np.mean([self.miss_rate(g, [k]) for k in FILLED], axis=0) for g in (group, base)}
        changed = group if extra > 0 else base
        rates[changed] = (rates[changed] + abs(extra)) / (1 + abs(extra))
        return rates[group] - rates[base]

    def tipping_point(self, group: str, base: str = "N1") -> dict[str, float | str] | None:
        """Smallest number of such pauses, per marked one, that removes a significant H1 result.

        They are added to the group with the lower miss rate. None if H1 is not significant."""
        df = self.df(group, base)
        h1 = Interval.of(self.difference(group, FILLED, base), df)
        if h1.low95 <= 0 <= h1.high95:
            return None
        side = 1 if h1.estimate < 0 else -1

        def smallest(gone: Callable[[Interval], bool]) -> float:
            low, high = 0.0, 1.0
            while not gone(Interval.of(self.unmarked(group, side * high, base), df)):
                low, high = high, 2 * high
                if high > 1e6:
                    return float("inf")
            for _ in range(40):
                middle = (low + high) / 2
                low, high = (low, middle) if gone(Interval.of(self.unmarked(group, side * middle, base), df)) else (middle, high)
            return high

        return {
            "added_to": group if side > 0 else base,
            "interval_reaches_zero": smallest(lambda i: i.high95 >= 0 if side > 0 else i.low95 <= 0),
            "estimate_reaches_zero": smallest(lambda i: i.estimate * side >= 0),
        }

    def df(self, *groups: str) -> int:
        """Conversations that contain the rarest group, minus one."""
        return min(len({s.conversation for s in self.speakers if s.group == g}) for g in groups) - 1

    def decomposition(self, group: str, base: str = "N1", kinds: Sequence[str] = FILLED) -> dict[str, np.ndarray]:
        """Split the gap in filled pauses lost per 100 words into a rate-of-use part and a miss-rate part.

        Each part is computed for "um" and "uh" separately and summed, so the use part also holds
        the effect of using relatively more of the type that is missed more often."""
        use, miss = {}, {}
        for g in (group, base):
            mask = self._mask(g)
            words = self._total(np.array([s.words for s in self.speakers], dtype=float) * mask)
            for k in kinds:
                n = self._total(np.array([s.n[k] for s in self.speakers], dtype=float) * mask)
                lost = self._total(np.array([s.missed[k] for s in self.speakers], dtype=float) * mask)
                use[g, k] = 100 * np.divide(n, words, out=np.full_like(n, np.nan), where=words > 0)
                miss[g, k] = np.divide(lost, n, out=np.zeros_like(n), where=n > 0)
        by_use = sum((use[group, k] - use[base, k]) * (miss[group, k] + miss[base, k]) / 2 for k in kinds)
        by_miss = sum((miss[group, k] - miss[base, k]) * (use[group, k] + use[base, k]) / 2 for k in kinds)
        lost = {g: sum(use[g, k] * miss[g, k] for k in kinds) for g in (group, base)}
        return {
            f"lost_per_100_words_{group}": lost[group], f"lost_per_100_words_{base}": lost[base],
            "gap": lost[group] - lost[base], "gap_from_more_filled_pauses": by_use, "gap_from_higher_miss_rate": by_miss,
        }


@dataclass(frozen=True)
class Interval:
    """Estimate with a t interval built on the bootstrap standard error.

    Simulations on the main set's speakers and token counts gave 93% coverage for the plain
    percentile interval and 95% for this one, because the N1 speakers sit in only 17 conversations.
    """

    estimate: float
    se: float
    df: int
    low95: float
    high95: float
    low90: float
    high90: float
    p: float
    unusable_draws: int  # draws in which a group had no tokens, or a rate of exactly 0 or 1 on the log-odds scale

    @classmethod
    def of(cls, values: np.ndarray, df: int) -> Interval:
        estimate, draws = float(values[0]), values[1:]
        good = draws[np.isfinite(draws)]
        if not np.isfinite(estimate) or len(good) < 2 or df < 1:
            raise ValueError("Too few tokens or conversations for an interval")
        se = float(good.std(ddof=1))
        half95, half90 = (float(student.ppf(q, df)) * se for q in (0.975, 0.95))
        p = float(2 * student.sf(abs(estimate) / se, df)) if se > 0 else float(estimate == 0)
        return cls(estimate, se, df, estimate - half95, estimate + half95, estimate - half90, estimate + half90,
                   p, len(draws) - len(good))


def holm(p_values: dict[str, float]) -> dict[str, float]:
    adjusted, running = {}, 0.0
    ordered = sorted(p_values, key=p_values.get)
    for rank, name in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p_values[name]))
        adjusted[name] = running
    return adjusted


def read_h1(
    h1: Interval, margin: float, miss_rates: Sequence[float], by_type: Sequence[float], low: float = 0.20, high: float = 0.80,
) -> str:
    """The reading fixed in the protocol. All arguments except the interval are proportions.

    Near 0% or 100% missed, a gap is small whatever the cause, so the margin is only used when both groups'
    `miss_rates` lie between `low` and `high`. The gaps for "um" and "uh" (`by_type`) must each be inside
    the margin too, so that two opposite gaps cannot cancel out.
    """
    if h1.low95 > 0:
        return "L2 missed more often"
    if h1.high95 < 0:
        return "N1 missed more often"
    inside = h1.low90 > -margin and h1.high90 < margin and all(abs(gap) < margin for gap in by_type)
    if inside and all(low <= rate <= high for rate in miss_rates):
        return "any difference is smaller than the margin"
    return "inconclusive"


def general_claim(readings: dict[str, str], primary: str = "S2", replication: str = "S4") -> bool:
    """A claim about recognisers in general needs the same significant direction in two unlike systems."""
    return readings[primary] == readings[replication] and readings[primary].endswith("missed more often")


def confirmatory(sample: Sample) -> dict[str, Interval]:
    """H1 and H4 in proportions; H3 in log-odds, because "a" and "the" have other base rates than "um" and "uh"."""
    l2, n2 = sample.df("L2", "N1"), sample.df("N2", "N1")
    return {
        "H1": Interval.of(sample.difference("L2", FILLED), l2),
        "H3": Interval.of(sample.log_odds_difference("L2", FILLED) - sample.log_odds_difference("L2", ARTICLES), l2),
        "H4": Interval.of(sample.difference("N2", FILLED), n2),
    }


def with_minimum(speakers: Sequence[Speaker], minimum: int = 5) -> list[Speaker]:
    """Speakers with at least `minimum` tokens of each filled pause."""
    return [s for s in speakers if all(s.n[k] >= minimum for k in FILLED)]
