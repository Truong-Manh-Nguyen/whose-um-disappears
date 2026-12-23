from collections import Counter

import pytest

from whose_um.listening import draw
from whose_um.segments import Segment


def pool(per_group=60):
    out = []
    for group in ("N1", "N2", "L2"):
        for i in range(per_group):
            speaker = f"EDACC-C{i % 15:02d}-{group}"
            out.append(Segment(f"{group}-{i}-p", speaker, "c", group, "UM YES", 3.0))
            out.append(Segment(f"{group}-{i}-n", speaker, "c", group, "UH HUH YES", 3.0))
        out.append(Segment(f"{group}-short", "x", "c", group, "UM", 0.2))
        out.append(Segment(f"{group}-long", "y", "c", group, "UM", 12.0))
    return out


def test_draw_is_balanced_and_repeatable():
    clips = draw(pool())
    assert len(clips) == 102 and len({c.id for c in clips}) == 102
    assert Counter((c.group, c.id[-1]) for c in clips) == {(g, k): n for g in ("N1", "N2", "L2") for k, n in (("p", 20), ("n", 14))}
    assert max(Counter(c.speaker for c in clips).values()) <= 3
    assert not any(c.id.endswith(("short", "long")) for c in clips)
    assert draw(pool()) == clips
    assert [c.group for c in clips] != sorted(c.group for c in clips)


def test_too_few_clips_is_an_error():
    with pytest.raises(ValueError):
        draw(pool(per_group=5))
