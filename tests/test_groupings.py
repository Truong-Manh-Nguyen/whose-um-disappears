from collections import Counter

from whose_um.groupings import regroup
from whose_um.table import Speaker


def test_regroup_changes_only_the_native_group():
    people = [Speaker("a", "c1", "N1", Counter(um=1)), Speaker("b", "c1", "N1"), Speaker("c", "c2", "N2"), Speaker("d", "c2", "L2")]
    language = {"a": "Irish English", "b": "South African English", "c": "Indian English", "d": "Vietnamese"}
    groups = {name: {s.id: s.group for s in members} for name, members in regroup(people, language).items()}
    assert groups["without_south_african"] == {"a": "N1", "c": "N2", "d": "L2"}
    assert groups["all_native_together"] == {"a": "N1", "b": "N1", "c": "N1", "d": "L2"}
    assert [s.group for s in people] == ["N1", "N1", "N2", "L2"]
