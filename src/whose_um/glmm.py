"""Call lme4 for the mixed-model robustness check."""

from __future__ import annotations

import csv
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from .stats import FILLED
from .table import Speaker

SCRIPT = Path(__file__).with_name("glmm.R")


def mixed_model(speakers: Sequence[Speaker]) -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as folder:
        counts, out = Path(folder, "counts.csv"), Path(folder, "out.csv")
        with counts.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["speaker", "conversation", "group", "type", "n", "missed"])
            writer.writerows([s.id, s.conversation, s.group, k, s.n[k], s.missed[k]] for s in speakers for k in FILLED)
        subprocess.run(["Rscript", str(SCRIPT), str(counts), str(out)], check=True, capture_output=True, text=True)
        with out.open() as handle:
            rows = list(csv.DictReader(handle))
    flags = ("converged", "singular")
    return {
        row.pop("term"): {k: v == "TRUE" if k in flags else float(v) for k, v in row.items()} for row in rows
    }
