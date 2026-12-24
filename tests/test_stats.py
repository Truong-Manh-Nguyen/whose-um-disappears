import shutil
import subprocess

import numpy as np
import pytest

from whose_um.glmm import mixed_model
from whose_um.stats import Interval, Sample, confirmatory, general_claim, holm, read_h1, weight, with_minimum
from whose_um.table import Speaker


def has_lme4():
    if shutil.which("Rscript") is None:
        return False
    return subprocess.run(["Rscript", "-e", "library(lme4)"], capture_output=True).returncode == 0


def person(name, conversation, group, **counts):
    """counts: um=(n, missed) and so on."""
    s = Speaker(name, conversation, group, words=counts.pop("words", 100))
    for kind, (n, missed) in counts.items():
        s.n[kind], s.missed[kind] = n, missed
    return s


def test_weight():
    assert weight(np.array([0, 1, 10])).tolist() == pytest.approx([0, 1, 10 / 2.35])


def test_h1_by_hand():
    people = [
        person("a", "c1", "N1", um=(1, 0), uh=(10, 2), a=(10, 1), the=(10, 1)),
        person("b", "c1", "N1", um=(10, 5), uh=(10, 4), a=(10, 1), the=(10, 1)),
        person("c", "c2", "L2", um=(4, 3), uh=(0, 0), a=(10, 2), the=(10, 3)),
        person("d", "c2", "L2", um=(4, 1), uh=(20, 10), a=(10, 2), the=(10, 3)),
        person("e", "c3", "N2", um=(5, 0), uh=(5, 5), a=(1, 0), the=(1, 0)),
    ]
    w10 = 10 / 2.35
    n1_um, n1_uh = (0 * 1 + 0.5 * w10) / (1 + w10), 0.3
    l2_um, l2_uh = 0.5, 0.5  # the speaker without "uh" must not count as a rate of zero
    h1 = ((l2_um - n1_um) + (l2_uh - n1_uh)) / 2
    sample = Sample(people, draws=10)
    assert sample.difference("L2", ("um", "uh"))[0] == pytest.approx(h1)
    assert (sample.difference("L2", ("um", "uh")) - sample.difference("L2", ("a", "the")))[0] == pytest.approx(h1 - 0.15)
    assert sample.difference("N2", ("um", "uh"))[0] == pytest.approx(((0 - n1_um) + (1 - n1_uh)) / 2)


def test_draws_resample_whole_conversations():
    sample = Sample([person("a", "c1", "N1"), person("b", "c1", "L2"), person("c", "c2", "L2")], draws=500)
    assert sample.counts.shape == (501, 2)
    assert (sample.counts.sum(axis=1) == 2).all()
    assert sample.index.tolist() == [0, 0, 1]


def test_decomposition_adds_up():
    people = [
        person("a", "c1", "N1", um=(10, 5), uh=(10, 2), words=1000),
        person("b", "c2", "L2", um=(20, 10), uh=(60, 30), words=1000),
    ]
    d = {k: v[0] for k, v in Sample(people, draws=5).decomposition("L2").items()}
    assert d["lost_per_100_words_L2"] == pytest.approx(4.0)
    assert d["gap"] == pytest.approx(3.3)
    assert d["gap_from_more_filled_pauses"] + d["gap_from_higher_miss_rate"] == pytest.approx(d["gap"])


def test_decomposition_is_all_use_when_miss_rates_match():
    people = [
        person("a", "c1", "N1", um=(10, 5), uh=(10, 5), words=1000),
        person("b", "c2", "L2", um=(30, 15), uh=(50, 25), words=1000),
    ]
    d = {k: v[0] for k, v in Sample(people, draws=5).decomposition("L2").items()}
    assert d["gap_from_higher_miss_rate"] == pytest.approx(0)


def test_decomposition_by_type_sums_to_the_total():
    people = [
        person("a", "c1", "N1", um=(10, 5), uh=(10, 2), words=1000),
        person("b", "c2", "L2", um=(20, 10), uh=(60, 30), words=1000),
    ]
    sample = Sample(people, draws=5)
    total, um, uh = (sample.decomposition("L2", kinds=k) for k in (("um", "uh"), ("um",), ("uh",)))
    assert um["gap"][0] == pytest.approx(0.5) and uh["gap"][0] == pytest.approx(2.8)
    assert all(um[k][0] + uh[k][0] == pytest.approx(total[k][0]) for k in total)


def test_holm():
    assert holm({"H2": 0.01, "H3": 0.04, "H4": 0.03}) == pytest.approx({"H2": 0.03, "H4": 0.06, "H3": 0.06})


@pytest.mark.parametrize("low95, high95, low90, high90, rates, reading", [
    (0.01, 0.2, 0.02, 0.19, (0.3, 0.4), "L2 missed more often"),
    (-0.2, -0.01, -0.19, -0.02, (0.3, 0.2), "N1 missed more often"),
    (-0.05, 0.08, -0.04, 0.07, (0.3, 0.3), "any difference is smaller than the margin"),
    (-0.05, 0.08, -0.04, 0.07, (0.3, 0.9), "inconclusive"),
    (-0.05, 0.08, -0.04, 0.07, (0.15, 0.3), "inconclusive"),
    (-0.05, 0.13, -0.04, 0.11, (0.3, 0.3), "inconclusive"),
])
def test_reading(low95, high95, low90, high90, rates, reading):
    assert read_h1(Interval(0, 0.03, 16, low95, high95, low90, high90, 1, 0), 0.10, rates, (0.01, 0.02)) == reading


def test_opposite_gaps_do_not_count_as_equivalence():
    h1 = Interval(0.02, 0.03, 16, -0.05, 0.08, -0.04, 0.07, 1, 0)
    assert read_h1(h1, 0.10, (0.3, 0.3), (0.12, -0.08)) == "inconclusive"


@pytest.mark.parametrize("s2, s4, allowed", [
    ("L2 missed more often", "L2 missed more often", True), ("L2 missed more often", "N1 missed more often", False),
    ("L2 missed more often", "inconclusive", False), ("inconclusive", "inconclusive", False),
])
def test_general_claim(s2, s4, allowed):
    assert general_claim({"S2": s2, "S4": s4}) is allowed


def test_paired_gap_uses_mixed_conversations_only():
    people = [person("a", "c1", "N1", um=(10, 2), uh=(0, 0)), person("b", "c1", "L2", um=(5, 3), uh=(5, 3)),
              person("c", "c2", "L2", um=(10, 10), uh=(0, 0)), person("d", "c2", "L2", um=(10, 10), uh=(0, 0))]
    assert Sample(people, draws=5).paired_gap("L2") == {"conversations": 1, "mean_gap": pytest.approx(0.4)}


def test_interval_by_hand():
    draws = np.array([0.1, 0.0, 0.1, 0.2, np.nan])
    i = Interval.of(draws, df=16)
    assert i.se == pytest.approx(0.1) and i.unusable_draws == 1
    assert (i.low95, i.high95) == pytest.approx((0.1 - 0.2120, 0.1 + 0.2120), abs=1e-4)
    assert (i.low90, i.high90) == pytest.approx((0.1 - 0.1746, 0.1 + 0.1746), abs=1e-4)
    assert i.p == pytest.approx(0.3322, abs=1e-3)


def test_log_odds_gap_ignores_base_rate():
    # The same odds ratio of 4 at different base rates: 20% to 50%, and 50% to 80%.
    people = [
        person("a", "c1", "N1", um=(10, 2), uh=(10, 2), a=(10, 5), the=(10, 5)),
        person("b", "c2", "L2", um=(10, 5), uh=(10, 5), a=(10, 8), the=(10, 8)),
    ]
    sample = Sample(people, draws=5)
    assert sample.log_odds_difference("L2", ("um", "uh"))[0] == pytest.approx(np.log(4))
    assert sample.log_odds_difference("L2", ("a", "the"))[0] == pytest.approx(np.log(4))


def test_df_counts_conversations_of_the_rarer_group():
    people = [person(str(i), f"c{i // 2}", g) for i, g in enumerate(["N1", "N1", "N1", "L2", "L2", "L2", "L2", "L2"])]
    assert Sample(people, draws=5).df("L2", "N1") == 1


def test_empty_group_is_an_error():
    with pytest.raises(ValueError):
        Interval.of(Sample([person("a", "c1", "N1", um=(5, 1), uh=(5, 1))], draws=5).difference("L2", ("um", "uh")), df=5)


def test_minimum():
    people = [person("a", "c1", "N1", um=(5, 1), uh=(5, 1)), person("b", "c1", "N1", um=(4, 1), uh=(50, 1))]
    assert [s.id for s in with_minimum(people)] == ["a"]


def simulate(rng, gap, sd=0.5):
    """51 conversations shaped like the main set, with a true gap on the logit scale."""
    pairs = [("L2", "L2")] * 26 + [("N1", "N1")] * 8 + [("L2", "N1")] * 8 + [("N2", "N2")] * 7 + [("L2", "N2")] * 2
    people = []
    for c, pair in enumerate(pairs):
        shared = rng.normal(0, sd / 2)
        for side, group in enumerate(pair):
            logit = shared + rng.normal(0, sd) + (gap if group == "L2" else 0)
            counts = {}
            for kind in ("um", "uh", "a", "the"):
                n = 1 + rng.poisson(30)
                counts[kind] = (n, rng.binomial(n, 1 / (1 + np.exp(-logit))))
            people.append(person(f"{c}-{side}", f"c{c}", group, **counts))
    return people


def test_interval_finds_a_large_gap_and_covers_zero():
    rng = np.random.default_rng(1)
    assert confirmatory(Sample(simulate(rng, 1.5)))["H1"].low95 > 0
    covered = sum(
        i.low95 <= 0 <= i.high95
        for i in (Interval.of(Sample(simulate(rng, 0.0), draws=500).difference("L2", ("um", "uh")), 15) for _ in range(300))
    )
    assert 0.91 < covered / 300 < 0.985


@pytest.mark.skipif(not has_lme4(), reason="needs R with lme4")
def test_mixed_model_recovers_a_known_gap():
    result = mixed_model(simulate(np.random.default_rng(2), 1.0))
    assert result["groupL2"]["converged"]
    assert abs(result["groupL2"]["log_odds_ratio"] - 1.0) < 3 * result["groupL2"]["se"]
    assert abs(result["groupN2"]["log_odds_ratio"]) < 3 * result["groupN2"]["se"]


def test_unmarked_pauses_by_hand():
    people = [person(f"a{i}", f"c{i}", "N1", um=(10, 2), uh=(10, 2)) for i in range(4)]
    people += [person(f"b{i}", f"d{i}", "L2", um=(10, 5 + i % 2), uh=(10, 5)) for i in range(4)]
    sample = Sample(people)
    assert sample.unmarked("L2", 0)[0] == pytest.approx(0.325)
    assert sample.unmarked("L2", -0.5)[0] == pytest.approx(0.525 - 0.7 / 1.5)
    assert sample.unmarked("L2", 0.5)[0] == pytest.approx(1.025 / 1.5 - 0.2)
    tip = sample.tipping_point("L2")
    assert tip["added_to"] == "N1"
    assert tip["estimate_reaches_zero"] == pytest.approx(0.325 / 0.475)
    assert 0 < tip["interval_reaches_zero"] < tip["estimate_reaches_zero"]


def test_tipping_point_in_the_other_direction_and_when_not_significant():
    people = [person(f"a{i}", f"c{i}", "N1", um=(10, 5 + i % 2), uh=(10, 5)) for i in range(4)]
    people += [person(f"b{i}", f"d{i}", "L2", um=(10, 2), uh=(10, 2)) for i in range(4)]
    tip = Sample(people).tipping_point("L2")
    assert tip["added_to"] == "L2" and tip["estimate_reaches_zero"] == pytest.approx(0.325 / 0.475)
    people = [person(f"{g}{i}", f"{g}{i}", g, um=(10, 2 + i), uh=(10, 3)) for g in ("N1", "L2") for i in range(4)]
    assert Sample(people).tipping_point("L2") is None
