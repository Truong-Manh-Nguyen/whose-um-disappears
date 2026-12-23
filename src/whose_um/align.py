"""Word alignment that keeps track of what happened to every filled pause."""

from __future__ import annotations

from dataclasses import dataclass, field

from .normalise import FILLERS

# One integer cost ranks alignments by, in order: fewest edits, most filled
# pauses paired with a filled pause, fewest filled pauses paired with a word.
_EDIT, _PAIR, _MIXED = 10**10, 10**5, 1

KEPT, SWAPPED, REPLACED, DELETED = "kept", "swapped", "replaced", "deleted"


def _cost(ref: str, hyp: str) -> int:
    cost = 0 if ref == hyp else _EDIT
    ref_filler, hyp_filler = ref in FILLERS, hyp in FILLERS
    if ref_filler and hyp_filler:
        return cost - _PAIR
    return cost + _MIXED if ref_filler or hyp_filler else cost


def align(ref: list[str], hyp: list[str]) -> list[tuple[int | None, int | None]]:
    """Best alignment as (reference index, output index) pairs; None marks a gap."""
    n, m = len(ref), len(hyp)
    previous = [j * _EDIT for j in range(m + 1)]
    moves = [bytearray([2] * (m + 1))]
    for i in range(1, n + 1):
        word = ref[i - 1]
        costs = {h: _cost(word, h) for h in set(hyp)}
        current = [i * _EDIT] + [0] * m
        row = bytearray(m + 1)
        row[0] = 1
        left = current[0]
        for j in range(1, m + 1):
            best, move = previous[j - 1] + costs[hyp[j - 1]], 0
            up = previous[j] + _EDIT
            if up < best:
                best, move = up, 1
            left += _EDIT
            if left < best:
                best, move = left, 2
            current[j] = left = best
            row[j] = move
        previous = current
        moves.append(row)
    pairs, i, j = [], n, m
    while i or j:
        move = moves[i][j]
        if move == 0:
            i, j = i - 1, j - 1
            pairs.append((i, j))
        elif move == 1:
            i -= 1
            pairs.append((i, None))
        else:
            j -= 1
            pairs.append((None, j))
    return pairs[::-1]


@dataclass
class Score:
    """Outcome of one segment."""

    fillers: list[tuple[str, str, str | None]] = field(default_factory=list)  # (type, outcome, output word)
    articles: list[tuple[str, bool]] = field(default_factory=list)  # ("a" or "the", kept)
    invented: int = 0  # output filled pauses not paired with a reference one
    reference_words: int = 0
    word_errors: int = 0  # edits after filled pauses are removed from both sides
    plain_words: int = 0


def edit_count(ref: list[str], hyp: list[str]) -> int:
    return sum(i is None or j is None or ref[i] != hyp[j] for i, j in align(ref, hyp))


def score(ref: list[str], hyp: list[str]) -> Score:
    result = Score(reference_words=len(ref))
    for i, j in align(ref, hyp):
        r = ref[i] if i is not None else None
        h = hyp[j] if j is not None else None
        if r in FILLERS:
            if h is None:
                outcome = DELETED
            elif h == r:
                outcome = KEPT
            else:
                outcome = SWAPPED if h in FILLERS else REPLACED
            result.fillers.append((r, outcome, h))
        elif h in FILLERS:
            result.invented += 1
        if r in ("a", "the"):
            result.articles.append((r, h == r))
    plain_ref = [w for w in ref if w not in FILLERS]
    plain_hyp = [w for w in hyp if w not in FILLERS]
    result.plain_words = len(plain_ref)
    result.word_errors = edit_count(plain_ref, plain_hyp)
    return result
