"""Draw the two figures of the paper from the result files.

Usage: python -m whose_um.figures --results results --out paper/figures
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"
NAMES = {
    "S2": "S2 Whisper, prompted\n(primary)", "S1": "S1 Whisper", "S3": "S3 CrisperWhisper", "S4": "S4 wav2vec 2.0",
}
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 8, "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": INK, "axes.edgecolor": GRID, "svg.fonttype": "none", "pdf.fonttype": 42,
}


def clean(axis) -> None:
    for side in ("top", "right", "left"):
        axis.spines[side].set_visible(False)
    axis.tick_params(length=0)
    axis.grid(axis="x", color=GRID, linewidth=0.6)
    axis.set_axisbelow(True)


def gaps(report: dict, path: Path) -> None:
    """Miss-rate gap between L2 and N1 for each system: the H1 estimate and its two parts."""
    figure, axis = plt.subplots(figsize=(6.3, 2.9), layout="constrained")
    rows = [("H1", BLUE, "o", 0.0), ("um", GREY, "s", 0.24), ("uh", GREY, "D", 0.44)]
    axis.axvspan(-10, 10, color="#f4f4f4", zorder=0)
    axis.axvline(0, color=MUTED, linewidth=0.8, zorder=1)
    for y, system in enumerate(NAMES):
        result = report["systems"][system]
        for name, color, marker, shift in rows:
            value = result["tests"]["H1"] if name == "H1" else result["h1_by_type"][name]
            low, middle, high = (100 * value[k] for k in ("low95", "estimate", "high95"))
            width = 2 if name == "H1" else 1.2
            axis.plot([low, high], [y + shift] * 2, color=color, linewidth=width, solid_capstyle="round", zorder=2)
            label = {"H1": "both types (H1)", "um": "“um” only", "uh": "“uh” only"}[name] if y == 0 else None
            axis.plot(middle, y + shift, marker, color=color, markersize=7 if name == "H1" else 4.5,
                      markeredgecolor="white", label=label, zorder=3)
            if name == "H1":
                axis.text(24.5, y, f"{middle:+.1f} [{low:.1f}, {high:.1f}]".replace("-", "−"), ha="right", va="center",
                          bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    axis.set_yticks(range(len(NAMES)), NAMES.values())
    axis.set_ylim(3.75, -0.45)
    axis.set_xlim(-23, 25)
    axis.set_xticks(range(-20, 21, 10), ["−20", "−10", "0", "+10", "+20"])
    axis.set_xlabel("Miss rate of L2 minus N1, percentage points (95% interval)")
    clean(axis)
    figure.legend(loc="outside upper left", ncols=3, frameon=False, handletextpad=0.3)
    save(figure, path)


def losses(report: dict, extra: dict, path: Path) -> None:
    """Filled pauses lost per 100 words, and what the L2 excess over N1 is made of, for the primary system."""
    intervals = dict(report["systems"]["S2"]["decomposition_L2_vs_N1"])
    for kind, value in extra["added_after_the_results"]["losses_by_type"].items():
        intervals[f"more_{kind}"] = value["gap_from_more_filled_pauses"]
    figure, (left, right) = plt.subplots(1, 2, figsize=(6.3, 1.85), layout="constrained", width_ratios=[1, 1.15])
    for axis, rows, color, title in (
        (left, [("N1", "lost_per_100_words_N1"), ("L2", "lost_per_100_words_L2")], BLUE, "Lost per 100 words"),
        (right, [("L2 minus N1", "gap"), ("from using\nmore “uh”", "more_uh"), ("from using\nmore “um”", "more_um"),
                 ("from the\nmiss rate", "gap_from_higher_miss_rate")], ORANGE, "Where the L2 excess comes from"),
    ):
        for y, (_, key) in enumerate(rows):
            low, middle, high = (intervals[key][k] for k in ("low95", "estimate", "high95"))
            axis.barh(y, middle, height=0.5, color=color)
            axis.plot([low, high], [y, y], color=INK, linewidth=1)
            axis.text(high + 0.04, y, f"{middle:.2f}".replace("-", "−"), va="center")
        axis.set_yticks(range(len(rows)), [name for name, _ in rows])
        axis.invert_yaxis()
        axis.axvline(0, color=MUTED, linewidth=0.8)
        axis.set_title(title, loc="left", fontsize=8, color=INK)
        clean(axis)
    left.set_xlim(0, 1.5)
    right.set_xlim(-0.4, 1.25)
    save(figure, path)


def save(figure, path: Path) -> None:
    for suffix in (".pdf", ".png"):
        figure.savefig(path.with_suffix(suffix), dpi=200, metadata={"CreationDate": None} if suffix == ".pdf" else None)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--out", type=Path, default=Path("paper/figures"))
    args = parser.parse_args()
    report, extra = (json.loads((args.results / name).read_text(encoding="utf-8")) for name in ("main.json", "exploratory.json"))
    args.out.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLE):
        gaps(report, args.out / "gaps")
        losses(report, extra, args.out / "losses")


if __name__ == "__main__":
    main()
