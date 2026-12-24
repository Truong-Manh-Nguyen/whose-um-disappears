"""The numbers in the paper and the README must match results/*.json."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAIN = json.loads((ROOT / "results/main.json").read_text())["systems"]
EXTRA = json.loads((ROOT / "results/exploratory.json").read_text())
S2 = MAIN["S2"]
REGROUPED = json.loads((ROOT / "results/groupings.json").read_text())["systems"]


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
    by_type = EXTRA["added_after_the_results"]["losses_by_type"]
    used = lambda k, g: fmt(by_type[k]["used_per_100_words"][g])
    kept = lambda s, g: fmt(100 - 50 * sum(MAIN[s]["groups"][g]["miss_rate"][k]["estimate"] for k in ("um", "uh")))
    by_word = lambda k: ", ".join(f"[{fmt(100 * S2['groups'][g]['miss_rate'][k]['estimate'])}]" for g in ("N1", "N2", "L2"))
    yield f"missed {rate('S2', 'L2')}% of filled pauses from second-language (L2) speakers and {rate('S2', 'N1')}% from"
    yield f"(difference {h1[0]} points, 95% interval {h1[1]} to {h1[2]},"
    yield f"difference was {h1[0]} points (95% interval {h1[1]} to {h1[2]}; 90% interval " \
          f"{fmt(100 * S2['tests']['H1']['low90'])} to {fmt(100 * S2['tests']['H1']['high90'])}; p = {S2['tests']['H1']['p']:.2f})"
    yield f"{points(S2['h1_by_type']['um'])[0]} points for “um” and {points(S2['h1_by_type']['uh'])[0]} for “uh”"
    yield f"for “uh” alone, where the 90% interval reaches {fmt(100 * S2['h1_by_type']['uh']['low90'])}"
    yield f"[“um” only], {by_word('um')}"
    yield f"[“uh” only], {by_word('uh')}"
    for s, name in (("S2", "[*S2, primary*]"), ("S1", "[S1]"), ("S3", "[S3]"), ("S4", "[S4]")):
        yield f"{name}, [{rate(s, 'N1')}], [{rate(s, 'N2')}], [{rate(s, 'L2')}]"
    s4 = MAIN["S4"]["tests"]["H3"]
    yield f"{fmt(-s4['estimate'], 2)} ({fmt(-s4['high95'], 2)} to {fmt(-s4['low95'], 2)}; p = {MAIN['S4']['holm_p']['H3']:.3f})"
    yield f"Lost “uh” makes up {fmt(by_type['uh']['gap']['estimate'], 2)} of the {two('gap')}"
    yield f"it is {fmt(100 * (isolated['L2']['missed'] - isolated['N1']['missed']), sign=True)}"
    yield f"{used('um', 'L2')} per 100 words for L2 and {used('um', 'N1')} for N1"
    yield f"{used('uh', 'L2')} against {used('uh', 'N1')}"
    yield f"“uh” alone accounts for {fmt(by_type['uh']['gap_from_more_filled_pauses']['estimate'], 2)} of the {two('gap_from_more_filled_pauses')}"
    yield f"lost {two('lost_per_100_words_L2')} filled pauses per 100 words for L2 and {two('lost_per_100_words_N1')} for N1"
    yield f"excess of {two('gap')} (95% interval {two('gap', 'low95')} to {two('gap', 'high95')})"
    yield f"{two('gap_from_more_filled_pauses')} from using more filled pauses and " \
          f"{two('gap_from_higher_miss_rate')} ({two('gap_from_higher_miss_rate', 'low95')} to {two('gap_from_higher_miss_rate', 'high95')})"
    yield f"{default[0]} points ({default[1]} to {default[2]}; p = {MAIN['S1']['tests']['H1']['p']:.3f})"
    yield f"kept {kept('S1', 'L2')}% of L2 filled pauses and {kept('S1', 'N1')}% of N1’s"
    yield f"by {fmt(-h3['estimate'], 2)} on the log-odds scale (95% interval {fmt(-h3['high95'], 2)} to {fmt(-h3['low95'], 2)})"
    yield f"(p = {S2['holm_p']['H3']:.3f})"
    yield f"{h4[0]} points ({h4[1]} to {h4[2]})"
    yield f"{pooled[0]} points ({pooled[1]} to {pooled[2]})"
    yield f"mean gap was {fmt(100 * S2['within_mixed_conversations']['mean_gap'], sign=True)} points"
    for s in ("S2", "S1"):
        first, second = (points(REGROUPED[s][name]["gap"]) for name in ("without_south_african", "all_native_together"))
        yield f"{first[0]} points ({first[1]} to {first[2]}) and {second[0]} ({second[1]} to {second[2]})"
    yield f"as low as {fmt(100 * unmarked['all_in_N1']['estimate'], 0)} points or as high as {fmt(100 * unmarked['all_in_L2']['estimate'], 0, True)}"
    extra = {g: fmt(S2["groups"][g]["invented_per_100_words"]) for g in ("L2", "N1")}
    matched = {g: fmt(100 * S2["groups"][g]["output_pauses_matched"], 0) for g in ("L2", "N1")}
    alone = {g: fmt(EXTRA["added_after_the_results"]["invented_per_100_words_without_loops"][g]) for g in ("L2", "N1")}
    yield f"wrote {extra['L2']} filled pauses per 100 words with no counterpart in the transcript for L2 speakers and {extra['N1']} for N1"
    yield f"its precision was {matched['L2']}% and {matched['N1']}%"
    wer = {g: fmt(100 * S2["groups"][g]["wer_without_filled_pauses"]) for g in ("N1", "N2", "L2")}
    yield f"{wer['L2']}% for L2, {wer['N1']}% for N1 and {wer['N2']}% for N2"
    yield f"Without those segments the rates are {alone['L2']} and {alone['N1']}"
    yield " and ".join(f"from {fmt(100 * isolated[g]['missed'])}% to {fmt(100 * isolated[g]['missed_or_isolated'])}% for {g}" for g in ("N1", "L2"))


def readme_claims():
    by_type = EXTRA["added_after_the_results"]["losses_by_type"]
    yield f"said “uh” {fmt(by_type['uh']['used_per_100_words']['L2'])} times per 100 words against {fmt(by_type['uh']['used_per_100_words']['N1'])}".replace("“", '"').replace("”", '"')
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
    on_points = [c for k, c in S2["robustness_H1"].items() if k not in ("log_odds_scale", "mixed_model")]
    assert len(on_points) == 6 and all(-0.1 < c["low90"] and c["high90"] < 0.1 for c in on_points)
    assert all(MAIN[s]["gap_by_word_log_odds"][word] > 0 for s in MAIN for word in ("a", "the"))
    assert [MAIN[s]["h1_reading"] for s in ("S1", "S2", "S3", "S4")] == ["inconclusive", "any difference is smaller than the margin", "inconclusive", "inconclusive"]
