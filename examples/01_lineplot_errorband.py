"""Golden example 01: Simulated response curves with uncertainty bands and inset zoom."""

from __future__ import annotations

import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SKILL_SCRIPTS = SKILL_ROOT / "scripts"
if str(SKILL_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS))

import matplotlib.pyplot as plt
import numpy as np

import check_layout
import plot_kit as pk


def build_figure(output_path: str | Path | None = None, *, dpi: int = 200):
    rng = np.random.default_rng(42)
    steps = np.linspace(0, 10_000, 220)

    baseline = 0.62 + 0.23 * (1 - np.exp(-steps / 2600)) - 0.015 * np.sin(steps / 1400)
    adaptive = 0.58 + 0.34 * (1 - np.exp(-steps / 1900)) + 0.01 * np.cos(steps / 1600)
    regularized = 0.55 + 0.39 * (1 - np.exp(-steps / 2300))

    series = [
        ("Baseline SGD", baseline, 0.022 + 0.012 * np.exp(-steps / 3000)),
        ("Adaptive LR", adaptive, 0.018 + 0.010 * np.exp(-steps / 2500)),
        ("Spectral Reg.", regularized, 0.015 + 0.008 * np.exp(-steps / 2200)),
    ]

    figsize = (8.0, 3.8)
    with pk.style_context("classic_box", base_fontsize="auto", figsize=figsize, grid="y", palette="classic"):
        fig, ax = plt.subplots(figsize=figsize, layout="constrained")

        ax.axhline(0.92, color="#7A7A7A", linestyle="--", linewidth=1.0, zorder=1)
        ax.text(
            450,
            0.930,
            "Target = 0.92",
            ha="left",
            va="bottom",
            fontsize=10.5,
            color="#555555",
        )

        axins = ax.inset_axes([0.55, 0.11, 0.41, 0.38])
        for (label, mean, err), color in zip(series, pk.PALETTES["classic"]):
            y = mean + rng.normal(0, 0.0025, size=steps.size)
            for panel in (ax, axins):
                panel.fill_between(steps, y - err, y + err, color=color, alpha=0.18, linewidth=0, zorder=2)
            ax.plot(steps, y, color=color, label=label, zorder=3)
            axins.plot(steps, y, color=color, linewidth=1.35, zorder=3)

        ax.set_xlabel("Optimization Steps")
        ax.set_ylabel("Validation Accuracy")
        ax.set_title("Convergence With Uncertainty Bands")

        pk.set_axis_loc(
            ax,
            xmin=0,
            xmax=10_000,
            xlocator=("step", 2000),
            ymin=0.5,
            ymax=1.0,
            ylocator=("step", 0.1),
        )
        pk.set_axis_fmt(ax, x="k", y="plain")
        pk.add_legend(ax, loc="outside right")

        # Clean inset zoom highlighting the late-stage separation
        pk.set_axis_loc(
            axins,
            xmin=5000,
            xmax=9500,
            xlocator=("fix", [5000, 7000, 9000]),
            ymin=0.80,
            ymax=0.96,
            ylocator=("fix", [0.80, 0.88, 0.96]),
        )
        pk.set_axis_fmt(axins, x="k", y="plain")
        axins.tick_params(labelsize=9.5)
        axins.grid(False)
        ax.indicate_inset_zoom(axins, edgecolor="#666666", linewidth=0.7, alpha=0.8)

        report = check_layout.audit_figure(fig)
        if output_path is not None:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
            plt.close(fig)
        return fig, report


if __name__ == "__main__":
    out = SKILL_ROOT / "gallery" / f"{Path(__file__).stem}.png"
    _, rep = build_figure(out)
    print(rep)
