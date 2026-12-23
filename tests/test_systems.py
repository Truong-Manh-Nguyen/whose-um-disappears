"""Run the real loading and decoding code on tiny random-weight models.

The text is meaningless. What is checked: every clip gets one transcript, 31 s and 75 s clips
go through long-form decoding, and the S2 prompt is used in every window but never printed.
Only tokenizer and config files are downloaded.
"""

import json
import shutil

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")

from huggingface_hub import snapshot_download  # noqa: E402

from whose_um.data import load_config  # noqa: E402
from whose_um.systems import CTC, CrisperWhisper, Whisper  # noqa: E402

CONFIG = load_config("systems.yaml")


def small_files(system):
    config = CONFIG[system]
    try:
        return snapshot_download(config["model"], revision=config["revision"], allow_patterns=["*.json", "*.txt"])
    except Exception as error:  # offline
        pytest.skip(f"cannot fetch tokenizer files: {type(error).__name__}")


@pytest.fixture(scope="module")
def noise():
    rng = np.random.default_rng(0)
    return lambda seconds: (0.1 * rng.normal(size=int(seconds * 16000))).astype(np.float32)


def tiny_whisper(system, folder):
    from transformers import GenerationConfig, WhisperConfig, WhisperForConditionalGeneration

    source = small_files(system)
    shutil.copytree(source, folder, dirs_exist_ok=True)
    torch.manual_seed(0)
    config = WhisperConfig.from_pretrained(source)
    config.d_model = config.encoder_ffn_dim = config.decoder_ffn_dim = 32
    config.encoder_layers = config.decoder_layers = config.num_hidden_layers = 1
    config.encoder_attention_heads = config.decoder_attention_heads = 2
    model = WhisperForConditionalGeneration(config)
    model.generation_config = GenerationConfig.from_pretrained(source)
    model.generation_config.alignment_heads = [[0, 0]]
    model.save_pretrained(folder)
    return folder


@pytest.mark.parametrize("system", ["S1", "S2"])
def test_whisper(system, tmp_path, noise):
    model = Whisper(tiny_whisper(system, tmp_path), CONFIG[system])
    model.options["max_new_tokens"] = 12
    starts = []
    forward = model.model.model.decoder.forward

    def spy(*args, **kwargs):
        ids = kwargs.get("input_ids")
        if ids is not None and ids.shape[1] > 1:
            starts.append(model.processor.tokenizer.decode(ids[0]))
        return forward(*args, **kwargs)

    model.model.model.decoder.forward = spy
    assert len(model.transcribe([noise(0.13), noise(3), noise(30)])) == 3
    long = [noise(31), noise(75)]
    texts = model.transcribe(long)
    assert len(texts) == 2
    assert model.transcribe(long[1:]) == texts[1:]
    prompt = CONFIG[system]["prompt"]
    assert len(starts) >= 5
    if prompt:
        assert all(prompt in start for start in starts)
        assert not any(prompt[:12] in text for text in texts)
    else:
        assert all(start == "<|startoftranscript|><|en|><|transcribe|>" for start in starts)


def test_crisperwhisper(tmp_path, noise, monkeypatch):
    pytest.importorskip("ctranslate2")
    import crisperwhisper.converter as converter

    monkeypatch.setattr(converter, "_DEFAULT_CACHE", tmp_path / "cache")
    model = CrisperWhisper(tiny_whisper("S3", tmp_path / "model"), CONFIG["S3"])
    texts = model.transcribe([noise(0.13), noise(3), noise(31)])
    assert len(texts) == 3 and all(isinstance(t, str) for t in texts)
    assert not any("verbatim_" in t for t in texts)


def test_ctc(tmp_path, noise):
    from transformers import Wav2Vec2Config, Wav2Vec2ForCTC

    source = small_files("S4")
    shutil.copytree(source, tmp_path, dirs_exist_ok=True)
    config = Wav2Vec2Config.from_pretrained(source)
    config.hidden_size = config.intermediate_size = 32
    config.num_attention_heads, config.num_hidden_layers = 2, 1
    Wav2Vec2ForCTC(config).save_pretrained(tmp_path)
    assert json.loads((tmp_path / "vocab.json").read_text())["U"] == 16
    texts = CTC(tmp_path, CONFIG["S4"]).transcribe([noise(0.13), noise(3), noise(75)])
    assert len(texts) == 3 and all(isinstance(t, str) for t in texts)
