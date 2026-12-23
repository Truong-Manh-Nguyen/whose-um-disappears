import itertools
import random

import pytest

from whose_um.align import DELETED, KEPT, REPLACED, SWAPPED, _cost, _EDIT, align, score
from whose_um.data import count_pauses, words
from whose_um.normalise import UH, UM, output_tokens, reference_tokens


def outcomes(reference, output):
    s = score(reference_tokens(reference), output_tokens(output))
    return [(kind, outcome) for kind, outcome, _ in s.fillers], s


@pytest.mark.parametrize("reference, output, expected", [
    ("UM I THINK SO", "Um, I think so.", [(UM, KEPT)]),
    ("UM I THINK SO", "I think so.", [(UM, DELETED)]),
    ("UM I THINK SO", "Then I think so.", [(UM, REPLACED)]),
    ("UM I THINK SO", "Uh, I think so.", [(UM, SWAPPED)]),
    ("UH I THINK SO", "Er, I think so.", [(UH, KEPT)]),
    ("UM I THINK SO", "[um] I think so", [(UM, KEPT)]),
    ("UH I THINK SO", "[UH] I think so [laughter]", [(UH, KEPT)]),
    ("UM UM I THINK", "um um I think", [(UM, KEPT), (UM, KEPT)]),
    ("UM UM I THINK", "um I think", [(UM, DELETED), (UM, KEPT)]),
    ("UM UM I THINK", "I think", [(UM, DELETED), (UM, DELETED)]),
    ("UH HUH", "uh-huh", []),
    ("UH HUH", "um", []),
    ("UM YES", "", [(UM, DELETED)]),
    ("", "um yes", []),
    ("<LAUGH>", "", []),
    ("UM I PAID FIVE HUNDRED THIRTY", "I paid 530", [(UM, DELETED)]),
    ("I PAID UM FIVE HUNDRED THIRTY", "I paid um 530", [(UM, KEPT)]),
])
def test_filler_outcomes(reference, output, expected):
    got, _ = outcomes(reference, output)
    assert sorted(got) == sorted(expected)


def test_uh_huh_in_output_does_not_rescue_a_missed_uh():
    got, s = outcomes("UH YES", "uh-huh yes")
    assert got == [(UH, REPLACED)] or got == [(UH, DELETED)]
    assert s.invented == 0


def test_invented_fillers_and_word_errors():
    _, s = outcomes("I THINK SO", "um I think uh so")
    assert (s.invented, s.word_errors, s.plain_words) == (2, 0, 3)
    _, s = outcomes("UM I THINK SO", "I drink so")
    assert (s.invented, s.word_errors, s.plain_words) == (0, 1, 3)


def test_articles():
    _, s = outcomes("UM THE CAT SAW A DOG", "the cat saw dog")
    assert s.articles == [("the", True), ("a", False)]


def test_tie_prefers_filler_pair():
    # Deleting "um" and changing "so" costs the same as pairing um with uh.
    got, _ = outcomes("UM SO", "uh")
    assert got == [(UM, SWAPPED)]


@pytest.mark.parametrize("reference, output", [
    ("I DON'T KNOW", "I do not know"),
    ("I CAN'T GO", "I cannot go"),
    ("WE'RE GONNA GO", "We are going to go"),
    ("NINETEEN NINETY FIVE", "1995"),
    ("AT NINE THIRTY", "at 9:30"),
    ("ONE HUNDRED FIVE POUNDS", "£105"),
    ("TWENTY FIRST", "21st"),
    ("ONE THOUSAND TWO HUNDRED", "1,200"),
    ("FIFTY PERCENT", "50%"),
    ("WELL KNOWN", "well-known"),
    ("IT’S OKAY", "it's ok"),
])
def test_same_words_after_normalising(reference, output):
    assert reference_tokens(reference) == output_tokens(output)


@pytest.mark.parametrize("word, token", [
    ("Umm", UM), ("ummm", UM), ("Uhm", UM), ("erm", UM), ("uhhh", UH), ("er", UH),
    ("umbrella", "umbrella"), ("error", "error"), ("hmm", "hmm"), ("mm", "mm"), ("ah", "ah"),
])
def test_output_filler_spellings(word, token):
    assert output_tokens(word) == [token]


def test_reference_count_agrees_with_the_gate_1_counter():
    for text in ["UM UH HUH UHH UH OH", "UH UH HUH UM", "<LAUGH> UM, UH.", "MM AH UH EH"]:
        tokens = reference_tokens(text)
        counted = count_pauses(words(text))
        assert (tokens.count(UM), tokens.count(UH)) == (counted.um, counted.uh)


def brute_force(ref, hyp):
    best = None
    for k in range(min(len(ref), len(hyp)) + 1):
        for a in itertools.combinations(range(len(ref)), k):
            for b in itertools.combinations(range(len(hyp)), k):
                cost = sum(_cost(ref[i], hyp[j]) for i, j in zip(a, b))
                cost += (len(ref) + len(hyp) - 2 * k) * _EDIT
                best = cost if best is None else min(best, cost)
    return best


def test_alignment_is_optimal():
    rng = random.Random(0)
    for _ in range(300):
        ref = rng.choices([UM, UH, "a", "b", "c"], k=rng.randint(0, 5))
        hyp = rng.choices([UM, UH, "a", "b", "c"], k=rng.randint(0, 5))
        pairs = align(ref, hyp)
        assert [i for i, _ in pairs if i is not None] == list(range(len(ref)))
        assert [j for _, j in pairs if j is not None] == list(range(len(hyp)))
        cost = sum(_EDIT if i is None or j is None else _cost(ref[i], hyp[j]) for i, j in pairs)
        assert cost == brute_force(ref, hyp)
