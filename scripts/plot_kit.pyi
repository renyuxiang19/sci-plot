"""Plotting helpers. Look up only the relevant signatures."""

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from typing import Any, Literal

import matplotlib as mpl
import numpy as np
from cycler import Cycler
from matplotlib import colors as mcolors
from matplotlib import ticker
from matplotlib.axes import Axes
from matplotlib.colorbar import Colorbar
from matplotlib.figure import Figure
from matplotlib.legend import Legend

ThemeName = Literal["classic_box", "clean_sans", "open_axes"]

# PALETTES["classic"] is the shared category cycle.
PALETTES: dict[str, tuple[str, ...]]

def suggest_fontsize(
    figsize: tuple[float, float], *, nrows: int = 1, ncols: int = 1, density: float = 2.6, min_size: float = 8.0
) -> float: ...

def style_context(
    theme: ThemeName = "classic_box",
    *,
    base_fontsize: float | Literal["auto"] = 12.5,
    figsize: tuple[float, float] | None = None,
    grid_shape: tuple[int, int] = (1, 1),
    scale: float | None = None,
    palette: str | Sequence[str] | Cycler | None = None,
    ticks: bool = True,
    minor_ticks: bool | None = None,
    grid: bool | Literal["x", "y", "both"] = False,
    font_family: str | None = None,
    cjk: bool = False,
    tex: bool = False,
    overrides: Mapping[str, Any] | None = None,
) -> AbstractContextManager[None]: ...

def set_color_cycle(
    ax: Axes,
    palette: str | Sequence[str] | Cycler | mcolors.ListedColormap = "classic",
    *,
    linestyles: Sequence[str] | None = None,
    markers: Sequence[str] | None = None,
) -> Axes: ...

# "number", "linear", "log" or (name, n), ("step", d), ("fix", locs), "null" or Locator.
def set_axis_loc(
    ax: Axes,
    *,
    xmin: float | None = None, xmax: float | None = None, xlocator: str | Sequence[Any] | ticker.Locator | None = None,
    ymin: float | None = None, ymax: float | None = None, ylocator: str | Sequence[Any] | ticker.Locator | None = None,
) -> Axes: ...

# Formats: "sci", "k", "plain", "percent" or Formatter. See factories below. Percent accepts decimals and xmax.
def set_axis_fmt(
    ax: Axes,
    *,
    x: str | ticker.Formatter | None = None, y: str | ticker.Formatter | None = None,
    cbar: str | ticker.Formatter | None = None, cbar_obj: Colorbar | None = None,
    **kwargs: Any,
) -> Axes: ...

# shrink applies only with external LaTeX.
def sci_formatter(decimals: int = 0, *, shrink: bool = True, plain_exp_range: int = 0, omit_one: bool = False) -> ticker.FuncFormatter: ...
def plain_formatter() -> ticker.FuncFormatter: ...
def k_formatter(decimals: int | None = None) -> ticker.FuncFormatter: ...

# Inset or shared bar. Set a common norm first. Use nice_limits=False for fixed ranges.
def add_cbar(
    ax: Axes | Sequence[Axes] | np.ndarray,
    mappable: Any,
    *,
    vmin: float | None = None, vmax: float | None = None, vcenter: float | None = None,
    symmetric: bool = False, log: bool = False, nice_limits: bool = True,
    position: Literal["right", "left", "top", "bottom"] = "right",
    size: float | str = 0.04, pad: float = 0.025, label: str | None = None,
    extend: Literal["neither", "both", "min", "max"] = "neither",
    **kwargs: Any,
) -> Colorbar: ...

# loc: standard Matplotlib loc or "outside right" | "outside left" | "outside top" | "outside bottom"
# Framed corner legends sit flush on boxed axes.
def add_legend(
    ax: Axes, loc: str = "best", *,
    nrows: int = 1, ncols: int | None = None, pad: float | None = None,
    frameon: bool | None = None, match_spine: bool = True, **kwargs: Any,
) -> Legend: ...

# Keeps the first handle per label across panels by default.
def add_fig_legend(
    fig: Figure, axes: Axes | Sequence[Axes] | np.ndarray | Mapping[Any, Axes] | None = None, *,
    loc: str = "outside upper center", nrows: int = 1, ncols: int | None = None,
    deduplicate: bool = True, frameon: bool = False, **kwargs: Any,
) -> Legend: ...

# style: "(a)" | "a" | "a)" | "a." | "(A)" | "A" | "A)" | "A." | Sequence[str]
# dx and dy are point offsets from each panel's upper left.
def add_panel_labels(
    axes: Axes | Sequence[Axes] | np.ndarray | Mapping[Any, Axes], *,
    style: str | Sequence[str] = "(a)", outside: bool = True,
    dx: float | None = None, dy: float | None = None,
    fontweight: str = "bold", fontsize: float | None = None, **kwargs: Any,
) -> list[mpl.text.Text]: ...
