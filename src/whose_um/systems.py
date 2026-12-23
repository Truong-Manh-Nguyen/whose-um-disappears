"""The four speech recognisers behind one interface: a list of clips in, raw text out."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from .segments import SAMPLE_RATE

WINDOW = 30 * SAMPLE_RATE


def _device() -> str:
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1 << 22):
            digest.update(block)
    return digest.hexdigest()


def fetch(config: dict) -> Path:
    """Download the pinned revision and return its local folder."""
    from huggingface_hub import snapshot_download

    weights = ["model.safetensors"] if config["kind"] != "ctc" else ["pytorch_model.bin"]
    return Path(snapshot_download(
        config["model"], revision=config["revision"], allow_patterns=["*.json", "*.txt", *weights],
        ignore_patterns=["*fp32*"],
    ))


class Whisper:
    """Greedy decoding with timestamps for every clip, so short and long clips share one procedure."""

    def __init__(self, folder: Path, config: dict):
        import torch
        from transformers import WhisperForConditionalGeneration, WhisperProcessor

        self.device = _device()
        self.dtype = torch.float16 if self.device == "cuda" else torch.float32
        self.processor = WhisperProcessor.from_pretrained(folder)
        self.model = WhisperForConditionalGeneration.from_pretrained(folder, dtype=self.dtype).to(self.device).eval()
        self.options = {
            "task": "transcribe", "language": "en", "return_timestamps": True,
            "do_sample": False, "num_beams": 1, "condition_on_prev_tokens": False,
        }
        if config.get("prompt"):
            ids = self.processor.get_prompt_ids(config["prompt"], return_tensors="pt").to(self.device)
            self.options |= {"prompt_ids": ids, "condition_on_prev_tokens": True, "prompt_condition_type": "all-segments"}

    def transcribe(self, clips: list[np.ndarray]) -> list[str]:
        import torch

        long = max(len(c) for c in clips) > WINDOW
        inputs = self.processor(
            clips, sampling_rate=SAMPLE_RATE, return_tensors="pt", return_attention_mask=True,
            truncation=not long, padding="longest" if long else "max_length",
        )
        with torch.inference_mode():
            tokens = self.model.generate(
                inputs.input_features.to(self.device, self.dtype),
                attention_mask=inputs.attention_mask.to(self.device), **self.options,
            )
        return [t.strip() for t in self.processor.batch_decode(tokens, skip_special_tokens=True)]


class CrisperWhisper:
    def __init__(self, folder: Path, config: dict):
        import ctranslate2
        from crisperwhisper import CrisperWhisperModel

        ctranslate2.set_random_seed(20261223)  # only its temperature fallback samples
        gpu = _device() == "cuda"
        self.model = CrisperWhisperModel(
            str(folder), backend="ct2", device="cuda" if gpu else "cpu", compute_type="float16" if gpu else "float32",
        )

    def transcribe(self, clips: list[np.ndarray]) -> list[str]:
        return [self.model.transcribe(c, sr=SAMPLE_RATE, language="en", mode="verbatim").text for c in clips]


class CTC:
    """Greedy CTC. Clips over 30 s use overlapping windows whose edges are discarded."""

    def __init__(self, folder: Path, config: dict):
        import torch
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor, pipeline

        processor = Wav2Vec2Processor.from_pretrained(folder)
        self.pipe = pipeline(
            "automatic-speech-recognition", model=Wav2Vec2ForCTC.from_pretrained(folder).eval(),
            tokenizer=processor.tokenizer, feature_extractor=processor.feature_extractor,
            device=_device(), dtype=torch.float32,
            chunk_length_s=config["chunk_seconds"], stride_length_s=config["stride_seconds"],
        )

    def transcribe(self, clips: list[np.ndarray]) -> list[str]:
        inputs = [{"raw": c, "sampling_rate": SAMPLE_RATE} for c in clips]
        return [out["text"] for out in self.pipe(inputs, batch_size=len(inputs))]


KINDS = {"whisper": Whisper, "crisperwhisper": CrisperWhisper, "ctc": CTC}
