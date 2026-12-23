import hashlib
import json

import numpy as np
import pytest

from whose_um.lock import ProtocolNotLocked, require_locked_protocol
from whose_um.pilot import choose, pooled
from whose_um.run_asr import batches, check_same_run, read_done, run
from whose_um.segments import Segment, iter_audio, load_segments
from whose_um.data import load_config
from whose_um.table import has_loop, load_outputs, speaker_table

from test_data import dataset, wav  # noqa: F401


class Fake:
    """Stops with an error after a set number of calls."""

    def __init__(self, fail_after=None):
        self.calls, self.fail_after = 0, fail_after

    def transcribe(self, clips):
        if self.fail_after is not None and self.calls >= self.fail_after:
            raise ConnectionError("lost")
        self.calls += 1
        return [f"um {len(c)}" for c in clips]


def clips(*seconds):
    return [(f"s{i}", np.zeros(int(s * 16000), dtype=np.float32)) for i, s in enumerate(seconds)]


def test_batches_keep_long_clips_apart():
    made = [[len(a) / 16000 for _, a in b] for b in batches(clips(40, 1, 3, 35, 2, 30), 3, 1)]
    assert made == [[1, 2, 3], [30], [35], [40]]


def test_resume_after_a_lost_connection(tmp_path):
    out, data = tmp_path / "S1.jsonl", clips(1, 2, 3, 4, 5)
    with pytest.raises(ConnectionError):
        run(Fake(fail_after=1), [data], out, 2, 1)
    assert len(read_done(out)) == 2
    with out.open("a") as handle:
        handle.write('{"id": "s4", "te')  # the line that was being written
    assert run(Fake(), [data], out, 2, 1) == 3
    done = read_done(out)
    assert set(done) == {f"s{i}" for i in range(5)}
    assert done["s4"]["text"] == "um 80000"


def test_duplicates_are_refused(tmp_path):
    path = tmp_path / "x.jsonl"
    path.write_text('{"id": "a"}\n{"id": "a"}\n')
    with pytest.raises(ValueError):
        read_done(path)


def test_changed_settings_are_refused(tmp_path):
    info = {"system": "S1", "config": {}, "subset": "pilot", "weights_sha256": {}, "packages": {}, "batch": [1, 1], "gpu": "T4"}
    check_same_run(tmp_path / "i.json", info)
    check_same_run(tmp_path / "i.json", info | {"gpu": "L4"})
    with pytest.raises(ValueError):
        check_same_run(tmp_path / "i.json", info | {"config": {"revision": "other"}})


def test_missing_segments_are_refused(tmp_path):
    path = tmp_path / "x.jsonl"
    path.write_text('{"id": "a", "text": ""}\n')
    with pytest.raises(ValueError, match="lacks 1 of 2"):
        load_outputs(path, [Segment(i, "s", "c", "N1", "UM", 1.0) for i in "ab"])


def test_segments_and_audio_share_ids(dataset):  # noqa: F811
    (dataset / "test.parquet").rename(dataset / "test-00000-of-00001.parquet")
    pilot = load_segments_skipping_broken(dataset, "pilot")
    assert [s.id for s in pilot] == ["test-00000", "test-00001"]
    (loaded,) = iter_audio(dataset, {s.id for s in pilot})
    assert [(i, len(a)) for i, a in loaded] == [("test-00000", 16000), ("test-00001", 31 * 16000)]


def load_segments_skipping_broken(root, subset):
    return load_segments(root, load_config("data.yaml"), subset)


def segment(i, speaker, group, text, seconds=1.0):
    return Segment(str(i), speaker, speaker[:9], group, text, seconds)


def test_speaker_table_and_filters():
    segments = [
        segment(0, "EDACC-C01-A", "N1", "UM YES THE CAT"),
        segment(1, "EDACC-C01-A", "N1", "UH NO <OVERLAP>"),
        segment(2, "EDACC-C01-B", "L2", "UM UM", 40),
        segment(3, "EDACC-C01-B", "L2", ""),
    ]
    outputs = {"0": "um yes cat", "1": "no", "2": "um", "3": "uh"}
    a, b = speaker_table(segments, outputs)
    assert (a.n["um"], a.missed["um"], a.n["uh"], a.missed["uh"], a.missed["the"]) == (1, 0, 1, 1, 1)
    assert (b.n["um"], b.missed["um"], b.invented) == (2, 1, 1)
    assert speaker_table(segments, outputs, drop_overlap=True)[0].n["uh"] == 0
    assert speaker_table(segments, outputs, max_seconds=30)[1].n["um"] == 0


def test_pilot_report_never_mentions_groups():
    segments = [segment(0, "EDACC-C01-A", "N1", "UM UH YES"), segment(1, "EDACC-C01-B", "L2", "UM NO")]
    report = pooled(speaker_table(segments, {"0": "um yes", "1": "no"}))
    assert report["kept_rate"] == pytest.approx(1 / 3)
    assert not any(name in json.dumps(report) for name in ("N1", "N2", "L2", "EDACC"))


@pytest.mark.parametrize("rates, chosen", [
    ((0.0, 0.5, 0.98, 0.6), "S2"),
    ((0.1, 0.5, 0.98, 0.6), "S1"),
    ((0.0, 0.05, 0.98, 0.6), "S4"),
    ((0.0, 0.05, 0.9, 0.95), "S3"),
    ((0.0, 0.05, 0.98, 0.95), None),
])
def test_choice_of_primary_system(rates, chosen):
    assert choose(dict(zip(("S1", "S2", "S3", "S4"), rates))) == chosen


def test_choice_needs_all_four():
    with pytest.raises(ValueError):
        choose({"S1": 0.5})


def test_main_set_stays_closed(tmp_path):
    with pytest.raises(ProtocolNotLocked):
        require_locked_protocol(tmp_path)
    (tmp_path / "configs").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("v1")
    record = tmp_path / "configs" / "protocol.sha256"
    record.write_text(hashlib.sha256(b"v1").hexdigest() + "  PROTOCOL.md\n")
    require_locked_protocol(tmp_path)
    (tmp_path / "PROTOCOL.md").write_text("v2")
    with pytest.raises(ProtocolNotLocked):
        require_locked_protocol(tmp_path)


@pytest.mark.parametrize("text, loop", [
    ("and and and and and and", True), ("no no no no no", False), ("so " + "i am not sure " * 6, True),
    ("i am not sure " * 5, False), ("", False),
])
def test_loops(text, loop):
    assert has_loop(text.split()) is loop


def test_loop_bounds():
    segments = [segment(0, "EDACC-C01-A", "N1", "UM YES"), segment(1, "EDACC-C01-A", "N1", "UM NO")]
    table = speaker_table(segments, {"0": "um yes", "1": "um " * 8}, loops="drop")
    assert (table[0].n["um"], table[0].missed["um"]) == (1, 0)
    table = speaker_table(segments, {"0": "um yes", "1": "um " * 8}, loops="missed")
    assert (table[0].n["um"], table[0].missed["um"]) == (2, 1)
