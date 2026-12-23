import io

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import soundfile as sf

from whose_um.check_audio import inspect_clip, summarise_audio
from whose_um.check_counts import differences, read_rows, summarise
from whose_um.data import PauseCount, conversation_of, count_pauses, group_of, is_scored, load_config, words

CONFIG = load_config("data.yaml")


@pytest.mark.parametrize("text, expected", [
    ("UM I THINK UH YES", PauseCount(1, 1, 0)),
    ("UM UM", PauseCount(2, 0, 0)),
    ("UHH WELL", PauseCount(0, 1, 0)),
    ("UH HUH", PauseCount(0, 0, 1)),
    ("UH OH", PauseCount(0, 0, 1)),
    ("UH UH HUH", PauseCount(0, 1, 1)),
    ("UH <LAUGH> HUH", PauseCount(0, 0, 1)),
    ("UM, uh. NO", PauseCount(1, 1, 0)),
    ("MM HMM AH EH", PauseCount(0, 0, 0)),
    ("UMBRELLA HUH", PauseCount(0, 0, 0)),
    ("<OVERLAP>", PauseCount(0, 0, 0)),
    ("", PauseCount(0, 0, 0)),
])
def test_count_pauses(text, expected):
    assert count_pauses(words(text)) == expected


def test_words_drop_tags_and_keep_apostrophes():
    assert words("<LAUGH> I DON'T KNOW <OVERLAP>") == ["I", "DON'T", "KNOW"]


def test_ignored_segments():
    assert not is_scored("IGNORE_TIME_SEGMENT_IN_SCORING")
    assert is_scored("HELLO")


@pytest.mark.parametrize("l1, group", [
    ("Irish English", "N1"), ("English", "N1"), ("Ghanain English", "N2"), ("Vietnamese", "L2"),
])
def test_groups(l1, group):
    assert group_of(l1, CONFIG["groups"]) == group


def test_conversation_id():
    assert conversation_of("EDACC-C07-A") == "EDACC-C07"
    with pytest.raises(ValueError):
        conversation_of("someone")


def wav(seconds, rate=16000):
    buffer = io.BytesIO()
    sf.write(buffer, 0.1 * np.sin(np.arange(int(seconds * rate)) / 10), rate, format="WAV")
    return buffer.getvalue()


@pytest.fixture
def dataset(tmp_path):
    rows = [
        ("EDACC-C07-A", "UM HELLO UH", "Irish English", wav(1)),
        ("EDACC-C07-B", "UH HUH <LAUGH>", "Vietnamese", wav(31)),
        ("EDACC-C01-A", "UH " * 80, "Vietnamese", b"broken"),
        ("EDACC-C01-B", "<LAUGH>", "Indian English", wav(1)),
        ("EDACC-C01-B", "IGNORE_TIME_SEGMENT_IN_SCORING", "Indian English", wav(1)),
    ]
    table = pa.table({
        "speaker": [r[0] for r in rows], "text": [r[1] for r in rows], "l1": [r[2] for r in rows],
        "audio": [{"bytes": r[3], "path": None} for r in rows],
    })
    pq.write_table(table, tmp_path / "test.parquet")
    return tmp_path


def test_summary_on_known_answer(dataset):
    found = summarise(read_rows(dataset), CONFIG)
    assert found["all"]["segments"] == 4
    assert found["all"]["conversations"] == 2
    assert found["all"]["backchannel_uh_excluded"] == 1
    assert found["all"]["segments_over_75_words"] == 1
    assert found["all"]["groups"]["L2"]["uh"] == 80
    assert found["pilot"] == {"conversations": 1, "speakers": {"N1": 1, "L2": 1}, "filled_pauses": 2}
    assert found["main"]["groups"]["L2"]["speakers_5_uh"] == 1
    assert found["main"]["groups"]["N2"]["words"] == 0


def test_differences_name_the_number():
    assert differences({"a": {"b": 1}}, {"a": {"b": 1}}) == []
    assert differences({"a": {"b": 1}}, {"a": {"b": 2}}) == ["a.b: expected 1, found 2"]
    assert differences({"a": {"b": 1}}, {}) == ["a.b: expected 1, found None"]


def test_audio_summary(dataset):
    report = summarise_audio(dataset)
    assert report["clips_decoded"] == 3
    assert sum(report["errors"].values()) == 1
    assert report["clips_over_30s"] == 1
    assert report["empty_text_segments"] == 1
    assert inspect_clip(b"") == {"error": "no audio bytes"}


def test_expected_counts_add_up():
    e = load_config("expected_counts.yaml")
    for kind in ("um", "uh"):
        assert sum(g[kind] for g in e["all"]["groups"].values()) == {"um": 3637, "uh": 5795}[kind]
    assert sum(g["words"] for g in e["all"]["groups"].values()) == 304631
    main_total = sum(g["um"] + g["uh"] for g in e["main"]["groups"].values())
    assert main_total + e["pilot"]["filled_pauses"] == 3637 + 5795
    for name, g in e["main"]["groups"].items():
        assert g["speakers"] + e["pilot"]["speakers"][name] == e["all"]["groups"][name]["speakers"]
