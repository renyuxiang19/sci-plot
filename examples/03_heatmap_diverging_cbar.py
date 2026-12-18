"""Golden example 03: Diverging and logarithmic 2D fields with aligned inset colorbars."""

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
    x = np.linspace(-3.0, 3.0, 120)
    y = np.linspace(-2.0, 2.0, 100)
    X, Y = np.meshgrid(x, y)

    # Signed temperature anomaly (diverging around 0)
    anomaly = (
        2.6 * np.exp(-((X - 0.9) ** 2 + (Y - 0.4) ** 2) / 1.1)
        - 1.9 * np.exp(-((X + 1.0) ** 2 + (Y + 0.5) ** 2) / 1.3)
        + 0.4 * np.sin(1.2 * X) * np.cos(1.1 * Y)
    )

    # Multi-decade positive spectral density (logarithmic)
    spectrum = 1e-3 + 8.5 * np.exp(-(X**2 + 1.4 * Y**2) / 0.55) + 0.12 * np.exp(-((X - 1.5) ** 2 + Y**2) / 0.35)

    figsize = (9.2, 3.1)
    with pk.style_context(base_fontsize="auto", figsize=figsize, grid_shape=(1, 2)):
        fig, axes = plt.subplots(1, 2, figsize=figsize, layout="compressed", sharey=True)
        for ax in axes:
            ax.set_aspect("equal")
            pk.set_axis_loc(ax, xmin=-3, xmax=3, xlocator=("step", 1.5),
                            ymin=-2, ymax=2, ylocator=("step", 1.0))
            pk.set_axis_fmt(ax, x="plain", y="plain")
        fig.supxlabel(r"$x$ (mm)")
        axes[0].set_ylabel(r"$y$ (mm)")

        # Left: Diverging field anchored symmetrically at 0 with tick-aligned bounds
        im0 = axes[0].pcolormesh(X, Y, anomaly, cmap="RdBu_r", shading="auto", rasterized=True)
        pk.add_cbar(
            axes[0],
            im0,
            vcenter=0.0,
            symmetric=True,
            position="right",
            size="4.8%",
            pad=0.03,
            label=r"$\Delta T$ (K)",
        )
        axes[0].set_title("(a) Signed Anomaly Field", loc="left")

        # Right: Logarithmic positive field
        im1 = axes[1].pcolormesh(X, Y, spectrum, shading="auto", rasterized=True)
        cb1 = pk.add_cbar(
            axes[1],
            im1,
            vmin=1e-3,
            vmax=1e1,
            log=True,
            position="right",
            size="4.8%",
            pad=0.03,
            label=r"Spectral Power (W Hz$^{-1}$)",
        )
        pk.set_axis_fmt(axes[1], cbar="sci", decimals=0, omit_one=True, cbar_obj=cb1)
        axes[1].set_title("(b) Log-Scale Spectral Power", loc="left")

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
