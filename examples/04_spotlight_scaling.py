"""Golden example 04: Spotlight encoding, proportional font scaling, and complex math formulas."""

from __future__ import annotations

import argparse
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


def build_figure(output_path: str | Path | None = None, *, dpi: int = 200, tex: bool = False):
    rng = np.random.default_rng(123)
    phi = np.linspace(-4.0, 4.0, 260)

    figsize = (7.2, 4.3)
    with pk.style_context("classic_box", base_fontsize="auto", figsize=figsize, grid="both", tex=tex):
        fig, ax = plt.subplots(figsize=figsize, layout="constrained")

        # Background ensemble trajectories (muted gray spotlight pattern)
        for i in range(8):
            phase = rng.uniform(-0.4, 0.4)
            amp = rng.uniform(0.65, 1.05)
            y_bg = amp * np.exp(-0.22 * (phi - phase) ** 2) * np.cos(1.3 * phi + phase)
            ax.plot(
                phi,
                y_bg,
                color="#C4C4C4",
                linewidth=1.0,
                alpha=0.75,
                zorder=2,
                label="Ensemble (n = 8)" if i == 0 else None,
            )

        # Highlighted focal curves use the theme's color cycle.
        y_ctrl = 1.15 * np.exp(-0.18 * phi**2) * np.cos(1.3 * phi)
        y_opt = 1.35 * np.exp(-0.16 * (phi - 0.35) ** 2) * np.cos(1.15 * phi - 0.2)

        ax.plot(phi, y_ctrl, linewidth=2.2, linestyle="--", label="Control", zorder=4)
        ax.plot(phi, y_opt, linewidth=2.4, linestyle="-", label="Proposed", zorder=5)

        ax.axhline(0.0, color="#666666", linewidth=0.85, linestyle=":", zorder=1)

        # Leave the upper-right corner free for the flush legend.
        eq_wave = (
            r"$\psi(\Delta\phi, t) = \frac{1}{\sqrt{2\pi\sigma_0^2}}"
            r"\int_{-\infty}^{\infty} \hat{G}(k)\,"
            r"\exp\!\left[i(k\Delta\phi - \omega_k t) - \frac{\gamma k^2 t}{2}\right]\mathrm{d}k$"
        )
        ax.text(
            0.035,
            0.89,
            eq_wave,
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=11.5,
            bbox=dict(boxstyle="square,pad=0.35", facecolor="white", edgecolor="#D0D0D0", linewidth=0.7, alpha=0.92),
            zorder=6,
        )

        ax.set_xlabel(r"Relative Phase $\Delta\phi = \phi - \phi_0$ (rad)")
        ax.set_ylabel(r"Normalized Field $\tilde{E} = -\frac{1}{E_0}\nabla\psi$")
        ax.set_title("Dispersive Wavepacket Response Across Parameter Ensemble")

        pk.set_axis_loc(
            ax,
            xmin=-4.0,
            xmax=4.0,
            xlocator=("step", 2.0),
            ymin=-0.95,
            ymax=1.95,
            ylocator=("step", 0.5),
        )
        pk.set_axis_fmt(ax, x="plain", y="plain")
        pk.add_legend(ax, loc="upper right", frameon=True)

        report = check_layout.audit_figure(fig)
        if output_path is not None:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
            plt.close(fig)
        return fig, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render golden example 04.")
    parser.add_argument("--tex", action="store_true", help="Enable external LaTeX (text.usetex=True).")
    default_out = SKILL_ROOT / "gallery" / f"{Path(__file__).stem}.png"
    parser.add_argument("-o", "--output", type=Path, default=default_out, help="Override the gallery output path.")
    args = parser.parse_args()
    _, rep = build_figure(args.output, tex=args.tex)
    print(rep)
