"""Step 4: build the blind listening check of the reference transcripts.

Writes one offline HTML page with 102 clips and a separate key. The page shows no transcript,
speaker, group or recogniser output.

Usage: python -m whose_um.listening --data data/edacc --out outputs/listening
"""

from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import random
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf

from .data import count_pauses, load_config, words
from .segments import SAMPLE_RATE, Segment, iter_audio, load_segments

SEED = 20261223
WITH, WITHOUT = 20, 14  # per group
SHORTEST, LONGEST = 1.0, 10.0  # seconds; clips under 1 s are mostly a lone "yeah"
PER_SPEAKER = 3
PLACEHOLDER = "/*CLIPS*/[]"


def draw(segments: list[Segment], seed: int = SEED) -> list[Segment]:
    """34 clips per group, at most three per speaker, in random order."""
    rng = random.Random(seed)
    chosen: list[Segment] = []
    used: Counter = Counter()
    for group in ("N1", "N2", "L2"):
        pool = [s for s in segments if s.group == group and SHORTEST <= s.seconds < LONGEST and words(s.text)]
        rng.shuffle(pool)
        for has_pause, wanted in ((True, WITH), (False, WITHOUT)):
            taken = 0
            for s in pool:
                count = count_pauses(words(s.text))
                if taken < wanted and used[s.speaker] < PER_SPEAKER and bool(count.um + count.uh) == has_pause:
                    chosen.append(s)
                    used[s.speaker] += 1
                    taken += 1
            if taken < wanted:
                raise ValueError(f"Only {taken} of {wanted} clips available for {group}")
    rng.shuffle(chosen)
    return chosen


def mp3(audio: np.ndarray) -> str:
    """Base64 MP3 at a common peak level."""
    buffer = io.BytesIO()
    sf.write(buffer, audio * (0.9 / max(float(np.abs(audio).max()), 1e-4)), SAMPLE_RATE, format="WAV")
    done = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-map_metadata", "-1", "-b:a", "64k", "-f", "mp3", "pipe:1"],
        input=buffer.getvalue(), capture_output=True, check=True,
    )
    return base64.b64encode(done.stdout).decode()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("data/edacc"))
    parser.add_argument("--out", type=Path, default=Path("outputs/listening"))
    args = parser.parse_args()
    clips = draw(load_segments(args.data, load_config("data.yaml"), "main"))
    audio = {i: a for file in iter_audio(args.data, {s.id for s in clips}) for i, a in file}
    page = Path(__file__).with_name("listening.html").read_text(encoding="utf-8")
    if page.count(PLACEHOLDER) != 1:
        raise RuntimeError("listening.html must contain the clip placeholder once")
    args.out.mkdir(parents=True, exist_ok=True)
    page = page.replace(PLACEHOLDER, json.dumps([mp3(audio[s.id]) for s in clips]))
    (args.out / "listening_check.html").write_text(page, encoding="utf-8")
    with (args.out / "key.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["clip", "id", "group", "um", "uh"])
        for number, s in enumerate(clips, 1):
            count = count_pauses(words(s.text))
            writer.writerow([number, s.id, s.group, count.um, count.uh])
    print(f"{len(clips)} clips, {sum(s.seconds for s in clips) / 60:.1f} minutes of audio")


if __name__ == "__main__":
    main()
