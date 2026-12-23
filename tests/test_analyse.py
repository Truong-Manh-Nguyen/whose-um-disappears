import json
import random

from whose_um import analyse as module
from whose_um.segments import Segment


def test_full_report_on_made_up_output(monkeypatch):
    monkeypatch.setattr(module, "mixed_model", lambda speakers: {})
    rng = random.Random(0)
    segments, outputs = [], {}
    pairs = [("N1", "N1")] * 5 + [("L2", "N1")] * 4 + [("L2", "L2")] * 8 + [("N2", "N2")] * 4
    for c, pair in enumerate(pairs):
        for side, group in enumerate(pair):
            for k in range(8):
                name = f"{c}-{side}-{k}"
                segments.append(Segment(name, f"EDACC-C{c:02d}-{'AB'[side]}", f"EDACC-C{c:02d}", group, "UM THE CAT UH SAW A DOG UM", 5.0))
                drop = 0.8 if group == "L2" else 0.2
                outputs[name] = " ".join(
                    w for w in "um the cat uh saw a dog um".split()
                    if rng.random() > (drop if w in ("um", "uh") else 0.2 if w in ("a", "the") else 0)
                )
    outputs["0-0-0"] = "um " * 9
    report = module.analyse(segments, outputs, 0.10)
    json.dumps(report)
    assert report["h1_reading"] == "L2 missed more often"
    assert abs(report["tests"]["H1"]["estimate"] - 0.6) < 0.1
    assert report["tests"]["H1"]["df"] == 8 and report["tests"]["H4"]["df"] == 3
    assert set(report["holm_p"]) == {"H3", "H4"}
    assert report["tests"]["H3"]["low95"] > 0
    assert report["groups"]["N1"]["segments_with_loops"] == 1
    assert report["within_mixed_conversations"]["conversations"] == 4
    assert report["unmarked_pauses"]["tipping_point"]["added_to"] == "N1"
    assert report["unmarked_pauses"]["all_in_L2"]["estimate"] > report["unmarked_pauses"]["all_in_N1"]["estimate"]
    robust = report["robustness_H1"]
    assert robust["loops_counted_as_missed"]["estimate"] < robust["without_repetition_loops"]["estimate"]
