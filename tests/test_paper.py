"""The numbers in the paper and the README must match results/*.json."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAIN = json.loads((ROOT / "results/main.json").read_text())["systems"]
EXTRA = json.loads((ROOT / "results/exploratory.json").read_text())
COUNTS = json.loads((ROOT / "results/data_counts.json").read_text())["main"]["groups"]
S2 = MAIN["S2"]


def fmt(value, digits=1, sign=False):
    return f"{value:{'+' if sign else ''}.{digits}f}".replace("-", "−")


def points(d, sign=True):
    return fmt(100 * d["estimate"], sign=sign), fmt(100 * d["low95"]), fmt(100 * d["high95"])


def rate(system, group):
    return fmt(50 * sum(MAIN[system]["groups"][group]["miss_rate"][k]["estimate"] for k in ("um", "uh")))


def paper_claims():
    parts = S2["decomposition_L2_vs_N1"]
    two = lambda k, f="estimate": fmt(parts[k][f], 2)
    h1, h4 = points(S2["tests"]["H1"]), points(S2["tests"]["H4"])
    pooled = points(S2["robustness_H1"]["um_and_uh_pooled"])
    default = points(MAIN["S1"]["tests"]["H1"])
    h3 = S2["tests"]["H3"]
    unmarked = S2["unmarked_pauses"]
    isolated = EXTRA["added_after_the_results"]["isolated_matches"]
    plan = {k: [fmt(100 * r) for r in v["miss_rate"]] for k, v in EXTRA["planned"].items()}
    pause = lambda g: fmt(100 * (COUNTS[g]["um"] + COUNTS[g]["uh"]) / COUNTS[g]["words"])
    yield f"({rate('S2', 'L2')}% and {rate('S2', 'N1')}%; difference {h1[0]} points, 95% interval {h1[1]} to {h1[2]})"
    yield f"90% interval {fmt(100 * S2['tests']['H1']['low90'])} to {fmt(100 * S2['tests']['H1']['high90'])}"
    for s, name in (("S2", "[*S2, primary*]"), ("S1", "[S1]"), ("S3", "[S3]"), ("S4", "[S4]")):
        yield f"{name}, [{rate(s, 'N1')}], [{rate(s, 'N2')}], [{rate(s, 'L2')}]"
    yield f"L2 speakers produced {pause('L2')} filled pauses per 100 words and N1 speakers {pause('N1')}"
    yield f"lost {two('lost_per_100_words_L2')} per 100 words for L2 and {two('lost_per_100_words_N1')} for N1"
    yield f"excess of {two('gap')} (95% interval {two('gap', 'low95')} to {two('gap', 'high95')}) splits into " \
          f"{two('gap_from_more_filled_pauses')} from producing more filled pauses and " \
          f"{two('gap_from_higher_miss_rate')} ({two('gap_from_higher_miss_rate', 'low95')} to {two('gap_from_higher_miss_rate', 'high95')})"
    yield f"{default[0]} points ({default[1]} to {default[2]})"
    yield f"by {fmt(-h3['estimate'], 2)} on the log-odds scale (95% interval {fmt(-h3['high95'], 2)} to {fmt(-h3['low95'], 2)})"
    yield f"(p = {S2['holm_p']['H3']:.3f})"
    yield f"{h4[0]} points ({h4[1]} to {h4[2]})"
    yield f"{pooled[0]} points ({pooled[1]} to {pooled[2]})"
    yield f"mean gap was {fmt(100 * S2['within_mixed_conversations']['mean_gap'], sign=True)} points"
    yield "({}% and {}%)".format(*plan["L2_with_US_or_British_accent_label_vs_other_L2"])
    yield "{}% for the 8 Vietnamese speakers and {}% for other L2 speakers".format(*plan["Vietnamese_vs_other_L2"])
    yield "N1 ({}% and {}%) and L2 ({}% and {}%)".format(*plan["women_vs_men_in_N1"], *plan["women_vs_men_in_L2"])
    yield f"as low as {fmt(100 * unmarked['all_in_N1']['estimate'], 0)} points or as high as {fmt(100 * unmarked['all_in_L2']['estimate'], 0, True)}"
    invented = {g: fmt(S2["groups"][g]["invented_per_100_words"]) for g in ("L2", "N1")}
    yield f"L2 speakers ({invented['L2']} per 100 words) than for N1 ({invented['N1']})"
    yield " and ".join(f"from {fmt(100 * isolated[g]['missed'])}% to {fmt(100 * isolated[g]['missed_or_isolated'])}% for {g}" for g in ("N1", "L2"))


def readme_claims():
    for s in MAIN:
        gap = points(MAIN[s]["tests"]["H1"])
        yield f"{rate(s, 'N1')}% | {rate(s, 'L2')}%"
        yield f"{gap[0]} ({gap[1]} to {gap[2]})"


@pytest.mark.parametrize("claim", list(paper_claims()))
def test_paper(claim):
    text = (ROOT / "paper/paper.typ").read_text(encoding="utf-8")
    assert claim in text


@pytest.mark.parametrize("claim", list(readme_claims()))
def test_readme(claim):
    assert claim in (ROOT / "README.md").read_text(encoding="utf-8")


def includes_zero(check):
    return check["low95"] <= 0 <= check["high95"] if "low95" in check else check["groupL2"]["p"] >= 0.05


def test_statements_about_the_checks():
    assert len(S2["robustness_H1"]) == 8 and all(includes_zero(c) for c in S2["robustness_H1"].values())
    assert sorted(k for k, c in MAIN["S1"]["robustness_H1"].items() if not includes_zero(c)) == ["log_odds_scale", "mixed_model", "um_and_uh_pooled"]
    assert all(includes_zero(v["gap"]) for v in EXTRA["planned"].values())
    shift = {k: abs(c["estimate"] - S2["tests"]["H1"]["estimate"]) for k, c in S2["robustness_H1"].items() if "estimate" in c and k != "log_odds_scale"}
    assert max(shift, key=shift.get) == "um_and_uh_pooled"
    assert [MAIN[s]["h1_reading"] for s in ("S1", "S2", "S3", "S4")] == ["inconclusive", "any difference is smaller than the margin", "inconclusive", "inconclusive"]
