"""Golden example 02: Asymmetric subplot_mosaic with panel labels and shared figure legend."""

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
    rng = np.random.default_rng(7)
    colors = pk.PALETTES["classic"]

    figsize = (8.4, 4.6)
    with pk.style_context("open_axes", base_fontsize="auto", figsize=figsize, grid_shape=(2, 2)):
        fig, axd = plt.subplot_mosaic(
            [["A", "B"], ["A", "C"]],
            figsize=figsize,
            width_ratios=[1.25, 1.0],
            layout="constrained",
        )

        # Panel A: Power-law scaling on log-log axes with redundant linestyle/marker encoding
        ax_a = axd["A"]
        n_vals = np.logspace(1, 4, 20)
        pk.set_color_cycle(
            ax_a,
            linestyles=["-", "--", "-."],
            markers=["o", "s", "^"],
        )
        ax_a.plot(
            n_vals,
            2.2 * n_vals ** (-0.52),
            label="Method A",
            markevery=3,
            markeredgecolor="white",
            markeredgewidth=0.6,
        )
        ax_a.plot(
            n_vals,
            3.5 * n_vals ** (-0.82),
            label="Method B",
            markevery=3,
            markeredgecolor="white",
            markeredgewidth=0.6,
        )
        ax_a.plot(
            n_vals,
            4.8 * n_vals ** (-1.05),
            label="Method C",
            markevery=3,
            markeredgecolor="white",
            markeredgewidth=0.6,
        )
        # Slope guide line (disable cycler marker explicitly)
        ax_a.plot(
            [3e2, 2e3],
            [8e-3, 8e-3 * (2e3 / 3e2) ** (-1.0)],
            color="#666666",
            lw=1.0,
            ls=":",
            marker="none",
        )
        ax_a.text(7e2, 9e-4, r"$\propto N^{-1}$", fontsize=10.5, color="#555555")

        pk.set_axis_loc(
            ax_a,
            xmin=8,
            xmax=1.5e4,
            xlocator="log",
            ymin=2e-4,
            ymax=2.0,
            ylocator="log",
        )
        pk.set_axis_fmt(ax_a, x="sci", y="sci", decimals=0, omit_one=True)
        ax_a.set_xlabel("Sample Size $N$")
        ax_a.set_ylabel("Approximation Error")

        # Panel B: Raw jittered observations + median & IQR markers
        ax_b = axd["B"]
        groups = [
            rng.normal(0.72, 0.06, 22),
            rng.normal(0.81, 0.05, 22),
            rng.normal(0.89, 0.04, 22),
        ]
        positions = np.arange(3)
        for pos, vals, col, name in zip(positions, groups, colors[:3], ["Method A", "Method B", "Method C"]):
            jitter = rng.uniform(-0.14, 0.14, size=vals.size)
            ax_b.scatter(pos + jitter, vals, color=col, alpha=0.45, s=18, edgecolors="none", zorder=2)
            q25, med, q75 = np.percentile(vals, [25, 50, 75])
            ax_b.errorbar(
                pos,
                med,
                yerr=[[med - q25], [q75 - med]],
                fmt="o",
                color="#1A1A1A",
                markerfacecolor=col,
                markeredgewidth=1.0,
                capsize=3.5,
                elinewidth=1.2,
                markersize=6.0,
                zorder=4,
            )
        ax_b.set_xticks(positions, ["A", "B", "C"])
        pk.set_axis_loc(ax_b, ymin=0.55, ymax=1.02, ylocator=("step", 0.1))
        pk.set_axis_fmt(ax_b, y="percent", xmax=1.0, decimals=0)
        ax_b.set_ylabel("Success Rate")
        ax_b.grid(axis="y")

        # Panel C: Relative speedup bars
        ax_c = axd["C"]
        speedups = [1.0, 2.4, 3.8]
        bars = ax_c.bar(positions, speedups, width=0.52, color=colors[:3], edgecolor="none", zorder=3)
        for bar, val in zip(bars, speedups):
            ax_c.text(
                bar.get_x() + bar.get_width() / 2,
                val + 0.18,
                f"{val:.1f}×",
                ha="center",
                va="bottom",
                fontsize=10.5,
            )
        ax_c.set_xticks(positions, ["A", "B", "C"])
        pk.set_axis_loc(ax_c, ymin=0.0, ymax=5.0, ylocator=("step", 1.0))
        ax_c.set_ylabel("Speedup")
        ax_c.grid(axis="y")

        pk.add_panel_labels(axd, style="(a)", outside=True)
        # Keep one shared key above all three panels.
        pk.add_fig_legend(fig, axd, loc="outside upper center", nrows=1)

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
