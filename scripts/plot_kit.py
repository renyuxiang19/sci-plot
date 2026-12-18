"""Matplotlib craft primitives for scientific figures.

Requires Python 3.10+, Matplotlib 3.8+, and NumPy. Themes use cmcrameri.
See sibling ``plot_kit.pyi`` for the compact public API stub.
"""

from __future__ import annotations

import math
import shutil
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from cycler import Cycler, cycler
from matplotlib import colors as mcolors
from matplotlib import font_manager, ticker, transforms
from matplotlib.axes import Axes
from matplotlib.colorbar import Colorbar
from matplotlib.figure import Figure
from matplotlib.legend import Legend

__all__ = [
    "PALETTES",
    "ThemeName",
    "suggest_fontsize",
    "style_context",
    "set_color_cycle",
    "set_axis_loc",
    "set_axis_fmt",
    "sci_formatter",
    "plain_formatter",
    "k_formatter",
    "add_cbar",
    "add_legend",
    "add_fig_legend",
    "add_panel_labels",
]

STYLES_DIR = Path(__file__).resolve().parent.parent / "resources" / "styles"
ThemeName = Literal["classic_box", "clean_sans", "open_axes"]

PALETTES: dict[str, tuple[str, ...]] = {
    "classic": ("#0C5DA5", "#00B945", "#FF9500", "#FF2C00", "#845B97", "#474747", "#9E9E9E"),
}

_GENERIC_FAMILIES = frozenset({"serif", "sans-serif", "monospace", "cursive", "fantasy"})
_VALID_LOCATORS = ("number", "linear", "step", "fix", "log", "null")


def _detect_cjk_fonts(prefer_serif: bool) -> list[str]:
    # Share the probe's candidate order without running its environment checks.
    if __package__:
        from .check_env import CJK_SANS_CANDIDATES, CJK_SERIF_CANDIDATES
    else:
        from check_env import CJK_SANS_CANDIDATES, CJK_SERIF_CANDIDATES

    installed = set(font_manager.get_font_names())
    families = (CJK_SERIF_CANDIDATES, CJK_SANS_CANDIDATES)
    return [name for group in (families if prefer_serif else reversed(families))
            for name in group if name in installed]


def _validate_font_family(font_family: str) -> str:
    lowered = font_family.lower()
    if lowered in _GENERIC_FAMILIES:
        return lowered
    installed = sorted(set(font_manager.get_font_names()))
    if font_family in installed:
        return font_family
    matches = [f for f in installed if lowered in f.lower()][:8]
    hint = f" Similar installed fonts: {matches}." if matches else ""
    raise ValueError(f"Font '{font_family}' is not installed in Matplotlib's font list.{hint}")


def _resolve_palette(palette: str | Sequence[str] | Cycler | mcolors.ListedColormap) -> list[str] | Cycler:
    if isinstance(palette, Cycler):
        return palette
    if isinstance(palette, (list, tuple)):
        if not palette:
            raise ValueError("Color palette sequence cannot be empty.")
        return list(palette)
    if isinstance(palette, str):
        if palette in PALETTES:
            return list(PALETTES[palette])
        try:
            cmap = plt.get_cmap(palette)
        except ValueError as exc:
            raise ValueError(
                f"Unknown palette '{palette}'. Built-in: {', '.join(sorted(PALETTES))}; "
                "or pass a discrete Matplotlib qualitative colormap name."
            ) from exc
        if hasattr(cmap, "colors") and len(cmap.colors) <= 24:
            return [mcolors.to_hex(c) for c in cmap.colors]
        raise ValueError(f"Colormap '{palette}' is continuous or too large for a discrete color cycle.")
    if hasattr(palette, "colors"):
        return [mcolors.to_hex(c) for c in palette.colors]
    raise ValueError(f"Unsupported palette type: {type(palette).__name__}")


def suggest_fontsize(
    figsize: tuple[float, float],
    *,
    nrows: int = 1,
    ncols: int = 1,
    density: float = 2.6,
    min_size: float = 8.0,
) -> float:
    """Compute a scale-invariant base font size (pt) from canvas dimensions."""
    w, h = float(figsize[0]), float(figsize[1])
    if w <= 0 or h <= 0:
        raise ValueError(f"figsize dimensions must be positive, got {figsize!r}.")
    if nrows < 1 or ncols < 1:
        raise ValueError(f"nrows and ncols must be >= 1, got ({nrows}, {ncols}).")
    return round(max(min_size, density * math.sqrt(w * h) / ((nrows * ncols) ** 0.14)), 1)


@contextmanager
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
) -> Iterator[None]:
    """Temporarily apply a cohesive, proportionally scaled Matplotlib style."""
    style_path = STYLES_DIR / f"{theme}.mplstyle"
    if not style_path.exists():
        avail = sorted(p.stem for p in STYLES_DIR.glob("*.mplstyle"))
        raise ValueError(f"Unknown theme '{theme}'. Available: {avail}")

    if base_fontsize == "auto":
        if figsize is None:
            raise ValueError("base_fontsize='auto' requires figsize=(width, height).")
        eff_fs = suggest_fontsize(figsize, nrows=grid_shape[0], ncols=grid_shape[1])
    else:
        eff_fs = float(base_fontsize)
        if eff_fs <= 0:
            raise ValueError(f"base_fontsize must be positive, got {base_fontsize}.")

    s = float(scale) if scale is not None else eff_fs / 11.5
    if s <= 0:
        raise ValueError(f"scale must be positive, got {s}.")

    rc: dict[str, Any] = {
        "text.usetex": tex,
        "font.size": eff_fs,
        "axes.labelsize": eff_fs,
        "axes.titlesize": eff_fs * 1.08,
        "figure.titlesize": eff_fs * 1.16,
        "figure.labelsize": eff_fs * 1.04,
        "xtick.labelsize": eff_fs * 0.90,
        "ytick.labelsize": eff_fs * 0.90,
        "legend.fontsize": eff_fs * 0.90,
        "legend.title_fontsize": eff_fs * 0.94,
        "axes.linewidth": 0.8 * s,
        "axes.titlepad": 6.5 * s,
        "axes.labelpad": 4.8 * s,
        "lines.linewidth": 1.6 * s,
        "lines.markersize": 4.8 * s,
        "lines.markeredgewidth": 0.75 * s,
        "patch.linewidth": 0.8 * s,
        "grid.linewidth": 0.6 * s,
        "xtick.major.width": 0.8 * s,
        "xtick.minor.width": 0.58 * s,
        "ytick.major.width": 0.8 * s,
        "ytick.minor.width": 0.58 * s,
        "xtick.major.size": (4.2 * s) if ticks else 0.0,
        "xtick.minor.size": (2.1 * s) if ticks else 0.0,
        "ytick.major.size": (4.2 * s) if ticks else 0.0,
        "ytick.minor.size": (2.1 * s) if ticks else 0.0,
        "xtick.major.pad": 4.5 * s,
        "ytick.major.pad": 4.5 * s,
    }

    if minor_ticks is not None:
        rc["xtick.minor.visible"] = rc["ytick.minor.visible"] = bool(minor_ticks)

    if isinstance(grid, bool):
        rc["axes.grid"] = grid
    elif grid in ("x", "y", "both"):
        rc["axes.grid"], rc["axes.grid.axis"] = True, grid
    else:
        raise ValueError(f"grid must be bool or 'x'/'y'/'both', got {grid!r}.")

    if palette is not None:
        resolved = _resolve_palette(palette)
        rc["axes.prop_cycle"] = resolved if isinstance(resolved, Cycler) else cycler("color", resolved)

    prefer_serif = theme == "classic_box"
    if font_family is not None:
        validated = _validate_font_family(font_family)
        rc["font.family"] = validated
        prefer_serif = validated == "serif"

    if cjk:
        cjk_fonts = _detect_cjk_fonts(prefer_serif=prefer_serif)
        if not cjk_fonts:
            raise RuntimeError("cjk=True requested, but no known CJK font was found.")
        latin = ["Times New Roman", "STIXGeneral"] if prefer_serif else ["Arial", "Helvetica"]
        tail = "DejaVu Serif" if prefer_serif else "DejaVu Sans"
        rc["font.family"] = [cjk_fonts[0], *latin, *cjk_fonts[1:], tail]

    if tex:
        if not shutil.which("latex"):
            raise RuntimeError("tex=True requested, but no 'latex' executable was found on PATH.")
        rc["font.family"] = "serif" if prefer_serif else "sans-serif"
        rc["text.latex.preamble"] = (
            r"\usepackage{amsmath}\usepackage{amssymb}"
            if prefer_serif
            else r"\usepackage{amsmath}\usepackage{amssymb}\usepackage{sfmath}"
        )

    if overrides:
        rc.update(overrides)

    # Import only for themes. cmcrameri registers cmc.lipari with Matplotlib.
    import cmcrameri  # noqa: F401

    with plt.style.context([str(style_path), rc]):
        yield


def set_color_cycle(
    ax: Axes,
    palette: str | Sequence[str] | Cycler | mcolors.ListedColormap = "classic",
    *,
    linestyles: Sequence[str] | None = None,
    markers: Sequence[str] | None = None,
) -> Axes:
    """Apply a color cycle (optionally paired with linestyles and/or markers) to an Axes."""
    resolved = _resolve_palette(palette)
    if isinstance(resolved, Cycler):
        if linestyles is not None or markers is not None:
            raise ValueError("Cannot combine linestyles/markers with a pre-built Cycler.")
        ax.set_prop_cycle(resolved)
        return ax

    n = len(resolved)
    prop = cycler("color", resolved)
    if linestyles is not None:
        prop = prop + cycler("linestyle", [linestyles[i % len(linestyles)] for i in range(n)])
    if markers is not None:
        prop = prop + cycler("marker", [markers[i % len(markers)] for i in range(n)])
    ax.set_prop_cycle(prop)
    return ax


def _parse_locator_spec(spec: str | Sequence[Any] | ticker.Locator) -> tuple[str | None, Any]:
    if isinstance(spec, ticker.Locator):
        return "__instance__", spec
    if isinstance(spec, str):
        return spec, None
    if isinstance(spec, Sequence) and len(spec) in (1, 2):
        return str(spec[0]), (spec[1] if len(spec) == 2 else None)
    raise ValueError(f"Unsupported locator specification: {spec!r}.")


def _build_locator(name: str, param: Any) -> ticker.Locator:
    if name == "__instance__":
        return param
    if name == "number":
        return ticker.MaxNLocator(nbins=int(param)) if param is not None else ticker.MaxNLocator()
    if name == "linear":
        return ticker.LinearLocator(numticks=int(param)) if param is not None else ticker.LinearLocator()
    if name == "step":
        if param is None or float(param) <= 0:
            raise ValueError("'step' locator requires a positive step size, e.g. ('step', 0.5).")
        return ticker.MultipleLocator(float(param))
    if name == "fix":
        if param is None:
            raise ValueError("'fix' locator requires a sequence of tick positions.")
        return ticker.FixedLocator(list(param))
    if name == "log":
        return ticker.LogLocator(base=10.0) if param is None else ticker.LogLocator(base=10.0, numticks=int(param))
    if name == "null":
        return ticker.NullLocator()
    raise ValueError(f"Unknown locator '{name}'. Valid options: {', '.join(_VALID_LOCATORS)}.")


def set_axis_loc(
    ax: Axes,
    *,
    xmin: float | None = None,
    xmax: float | None = None,
    xlocator: str | Sequence[Any] | ticker.Locator | None = None,
    ymin: float | None = None,
    ymax: float | None = None,
    ylocator: str | Sequence[Any] | ticker.Locator | None = None,
) -> Axes:
    """Configure x/y axis scale, limits, and major tick locators."""
    x_name, x_param = _parse_locator_spec(xlocator) if xlocator is not None else (None, None)
    y_name, y_param = _parse_locator_spec(ylocator) if ylocator is not None else (None, None)

    if x_name == "log":
        ax.set_xscale("log")
    if y_name == "log":
        ax.set_yscale("log")
    if xmin is not None or xmax is not None:
        ax.set_xlim(left=xmin, right=xmax)
    if ymin is not None or ymax is not None:
        ax.set_ylim(bottom=ymin, top=ymax)

    if x_name is not None:
        ax.xaxis.set_major_locator(_build_locator(x_name, x_param))
        if x_name == "null":
            ax.xaxis.set_minor_locator(ticker.NullLocator())
    if y_name is not None:
        ax.yaxis.set_major_locator(_build_locator(y_name, y_param))
        if y_name == "null":
            ax.yaxis.set_minor_locator(ticker.NullLocator())
    return ax


def _apply_minus_sign(text: str) -> str:
    return text.replace("-", "\u2212") if mpl.rcParams.get("axes.unicode_minus", True) else text


def sci_formatter(
    decimals: int = 0,
    *,
    shrink: bool = True,
    plain_exp_range: int = 0,
    omit_one: bool = False,
) -> ticker.FuncFormatter:
    """Format scientific notation, shrinking the suffix only with external LaTeX."""

    def _fmt(x: float, _pos: int | None) -> str:
        if x == 0 or abs(x) < 1e-300:
            return "$0$"
        exp = int(math.floor(math.log10(abs(x))))
        mant = x / (10.0**exp)
        if round(abs(mant), decimals) >= 10.0:
            mant /= 10.0
            exp += 1
        if abs(exp) <= plain_exp_range:
            return f"${x:g}$" if decimals == 0 else f"${x:.{decimals}f}$"
        if omit_one and abs(abs(mant) - 1.0) < 10.0 ** (-(decimals + 2)):
            return rf"${'-' if mant < 0 else ''}10^{{{exp}}}$"
        shrink_cmd = r"\scriptstyle " if shrink and mpl.rcParams["text.usetex"] else ""
        return rf"${mant:.{decimals}f}{shrink_cmd}\times 10^{{{exp}}}$"

    return ticker.FuncFormatter(_fmt)


def plain_formatter() -> ticker.FuncFormatter:
    """Return a clean '%g' tick formatter that preserves Unicode minus signs."""
    return ticker.FuncFormatter(lambda x, _pos: _apply_minus_sign(f"{(0.0 if abs(x) < 1e-12 else x):g}"))


def k_formatter(decimals: int | None = None) -> ticker.FuncFormatter:
    """Return a compact thousands formatter (e.g. 1500 -> '1.5k')."""

    def _fmt(x: float, _pos: int | None) -> str:
        if x == 0 or abs(x) < 1e-12:
            return "0"
        if abs(x) < 1000.0:
            return _apply_minus_sign(f"{x:g}")
        k = x / 1000.0
        if decimals is None:
            raw = f"{int(k)}k" if float(k).is_integer() else f"{k:g}k"
        elif decimals == 0 and float(round(k, 6)).is_integer():
            raw = f"{int(round(k))}k"
        else:
            raw = f"{k:.{decimals}f}k"
        return _apply_minus_sign(raw)

    return ticker.FuncFormatter(_fmt)


def _find_colorbar(ax: Axes) -> Colorbar | None:
    for mappable in (*ax.images, *ax.collections):
        cb = getattr(mappable, "colorbar", None)
        if cb is not None:
            return cb
    return None


def _build_formatter(spec: str | ticker.Formatter, kwargs: dict[str, Any]) -> ticker.Formatter:
    if isinstance(spec, ticker.Formatter):
        return spec
    if spec == "sci":
        return sci_formatter(**{k: v for k, v in kwargs.items() if k in {"decimals", "shrink", "plain_exp_range", "omit_one"}})
    if spec == "k":
        return k_formatter(**{k: v for k, v in kwargs.items() if k in {"decimals"}})
    if spec == "plain":
        return plain_formatter()
    if spec == "percent":
        return ticker.PercentFormatter(**{k: v for k, v in kwargs.items() if k in {"decimals", "xmax"}})
    raise ValueError(f"Unknown formatter '{spec}'. Valid: sci, k, plain, percent, or a Formatter.")


def set_axis_fmt(
    ax: Axes,
    *,
    x: str | ticker.Formatter | None = None,
    y: str | ticker.Formatter | None = None,
    cbar: str | ticker.Formatter | None = None,
    cbar_obj: Colorbar | None = None,
    **kwargs: Any,
) -> Axes:
    """Apply major tick formatters to x-axis, y-axis, and/or associated colorbar."""
    if x is not None:
        ax.xaxis.set_major_formatter(_build_formatter(x, kwargs))
    if y is not None:
        ax.yaxis.set_major_formatter(_build_formatter(y, kwargs))
    if cbar is not None:
        cb = cbar_obj if cbar_obj is not None else _find_colorbar(ax)
        if cb is None:
            raise ValueError("No colorbar found on ax; pass cbar_obj explicitly or attach a colorbar first.")
        cb.formatter = _build_formatter(cbar, kwargs)
        cb.update_ticks()
    return ax


def _snap_nice_bounds(
    lo: float, hi: float, *, center: float | None = None, symmetric: bool = False
) -> tuple[float, float, np.ndarray]:
    if center is not None and symmetric:
        half = max(abs(lo - center), abs(hi - center))
        lo, hi = center - half, center + half
    best_ticks: np.ndarray | None = None
    best_span = math.inf
    for nbins in (5, 6):
        ticks = ticker.MaxNLocator(nbins=nbins, steps=[1, 2, 2.5, 5, 10]).tick_values(lo, hi)
        if center is not None and symmetric:
            half_t = max(abs(ticks[0] - center), abs(ticks[-1] - center))
            step = float(ticks[1] - ticks[0]) if len(ticks) > 1 else half_t
            n_side = max(1, int(round(half_t / step)))
            ticks = center + np.arange(-n_side, n_side + 1, dtype=float) * step
        if float(ticks[-1] - ticks[0]) < best_span:
            best_span = float(ticks[-1] - ticks[0])
            best_ticks = ticks
    assert best_ticks is not None
    return float(best_ticks[0]), float(best_ticks[-1]), best_ticks


def _apply_norm_and_limits(
    mappable: Any, *, vmin: float | None, vmax: float | None, vcenter: float | None, log: bool, symmetric: bool, nice_limits: bool
) -> np.ndarray | None:
    if log and vcenter is not None:
        raise ValueError("Cannot combine log=True with vcenter.")
    cur_lo, cur_hi = mappable.get_clim()
    auto_bounds = vmin is None and vmax is None
    lo, hi = (cur_lo if vmin is None else vmin), (cur_hi if vmax is None else vmax)

    if log:
        if lo is None or hi is None or lo <= 0 or hi <= lo:
            raise ValueError(f"Log colorbar requires 0 < vmin < vmax, got vmin={lo}, vmax={hi}.")
        mappable.set_norm(mcolors.LogNorm(vmin=lo, vmax=hi))
        return None

    nice_ticks: np.ndarray | None = None
    if vcenter is not None:
        if auto_bounds and lo is not None and hi is not None:
            if nice_limits:
                lo, hi, nice_ticks = _snap_nice_bounds(lo, hi, center=vcenter, symmetric=symmetric)
            elif symmetric:
                half = max(abs(lo - vcenter), abs(hi - vcenter))
                lo, hi = vcenter - half, vcenter + half
        if lo is None or hi is None or not (lo < vcenter < hi):
            raise ValueError(f"vcenter requires vmin < vcenter < vmax, got vmin={lo}, vcenter={vcenter}, vmax={hi}.")
        mappable.set_norm(mcolors.TwoSlopeNorm(vmin=lo, vcenter=vcenter, vmax=hi))
        return nice_ticks

    # Only plain linear normalization can safely use automatic linear ticks.
    if (auto_bounds and nice_limits and type(mappable.norm) is mcolors.Normalize
            and lo is not None and hi is not None and hi > lo):
        lo, hi, nice_ticks = _snap_nice_bounds(lo, hi)
        mappable.set_clim(vmin=lo, vmax=hi)
        return nice_ticks
    if vmin is not None or vmax is not None:
        mappable.set_clim(vmin=lo, vmax=hi)
    return None


def add_cbar(
    ax: Axes | Sequence[Axes] | np.ndarray,
    mappable: Any,
    *,
    vmin: float | None = None,
    vmax: float | None = None,
    vcenter: float | None = None,
    symmetric: bool = False,
    log: bool = False,
    nice_limits: bool = True,
    position: Literal["right", "left", "top", "bottom"] = "right",
    size: float | str = 0.04,
    pad: float = 0.025,
    label: str | None = None,
    extend: Literal["neither", "both", "min", "max"] = "neither",
    **kwargs: Any,
) -> Colorbar:
    """Attach a crisp colorbar to a single Axes (via inset_axes) or shared across multiple Axes."""
    if position not in ("right", "left", "top", "bottom"):
        raise ValueError(f"position must be right/left/top/bottom, got {position!r}.")
    nice_ticks = _apply_norm_and_limits(
        mappable, vmin=vmin, vmax=vmax, vcenter=vcenter, log=log, symmetric=symmetric, nice_limits=nice_limits
    )
    if nice_ticks is not None and "ticks" not in kwargs:
        kwargs = {**kwargs, "ticks": nice_ticks}

    size_frac = float(size.rstrip("%")) / 100.0 if isinstance(size, str) and size.endswith("%") else float(size)
    is_vert = position in ("right", "left")

    if isinstance(ax, Axes):
        bounds = {
            "right": [1.0 + pad, 0.0, size_frac, 1.0],
            "left": [-(size_frac + pad), 0.0, size_frac, 1.0],
            "top": [0.0, 1.0 + pad, 1.0, size_frac],
            "bottom": [0.0, -(size_frac + pad), 1.0, size_frac],
        }[position]
        cax = ax.inset_axes(bounds)
        cb = ax.get_figure().colorbar(mappable, cax=cax, orientation=("vertical" if is_vert else "horizontal"), extend=extend, **kwargs)
        axis_obj = cb.ax.yaxis if is_vert else cb.ax.xaxis
        axis_obj.set_ticks_position(position)
        axis_obj.set_label_position(position)
    else:
        axes_list = list(np.asarray(ax, dtype=object).ravel())
        if not axes_list:
            raise ValueError("ax sequence cannot be empty.")
        cb = axes_list[0].get_figure().colorbar(
            mappable, ax=axes_list, location=position, fraction=size_frac, pad=pad, extend=extend, **kwargs
        )

    cb.ax.tick_params(axis=("y" if is_vert else "x"), which="both", direction="out")
    if label is not None:
        cb.set_label(label)
    return cb


_LEGEND_DEFAULTS = dict(
    fancybox=False, handlelength=1.6, labelspacing=0.3, handletextpad=0.5, columnspacing=1.4
)


def _first_visible_spine(ax: Axes):
    for side in ("bottom", "left", "top", "right"):
        if (sp := ax.spines.get(side)) is not None and sp.get_visible():
            return sp
    return next(iter(ax.spines.values()))


def _derive_ncols(n_items: int, nrows: int) -> int:
    if nrows < 1:
        raise ValueError(f"nrows must be >= 1, got {nrows}.")
    return math.ceil(max(n_items, 1) / nrows)


def add_legend(
    ax: Axes,
    loc: str = "best",
    *,
    nrows: int = 1,
    ncols: int | None = None,
    pad: float | None = None,
    frameon: bool | None = None,
    match_spine: bool = True,
    **kwargs: Any,
) -> Legend:
    """Add an Axes legend. Framed corner legends sit flush on boxed axes by default."""
    outside = {
        "outside right": ("upper left", lambda p: (1.0 + p, 1.0), 0.02, False),
        "outside left": ("upper right", lambda p: (-p, 1.0), 0.14, False),
        "outside top": ("lower left", lambda p: (0.0, 1.0 + p), 0.03, True),
        "outside bottom": ("upper left", lambda p: (0.0, -p), 0.16, True),
    }
    params: dict[str, Any] = _LEGEND_DEFAULTS.copy()
    if loc in outside:
        anchor_loc, anchor_fn, default_pad, is_horiz = outside[loc]
        params.update(
            loc=anchor_loc,
            bbox_to_anchor=anchor_fn(default_pad if pad is None else pad),
            borderaxespad=0.0,
            frameon=(False if frameon is None else frameon),
        )
        if is_horiz and ncols is None:
            handles = kwargs.get("handles")
            n_items = len(handles) if handles is not None else len(ax.get_legend_handles_labels()[0])
            params["ncols"] = _derive_ncols(n_items, nrows)
    else:
        params["loc"] = loc
        if frameon is not None:
            params["frameon"] = frameon
        if (
            params.get("frameon", mpl.rcParams["legend.frameon"])
            and loc in ("upper left", "upper right", "lower left", "lower right")
            and kwargs.get("bbox_to_anchor") is None
            and ax.axison and ax.get_frame_on()
            and all(side in ax.spines and ax.spines[side].get_visible()
                    for side in ("left", "right", "top", "bottom"))
        ):
            params.update(borderaxespad=0.0, framealpha=1.0)

    if ncols is not None:
        params["ncols"] = ncols
    params.update(kwargs)

    legend = ax.legend(**params)
    if match_spine and legend.get_frame_on():
        spine = _first_visible_spine(ax)
        legend.get_frame().set_edgecolor(spine.get_edgecolor())
        legend.get_frame().set_linewidth(spine.get_linewidth())
    return legend


def _flatten_axes(axes: Axes | Sequence[Axes] | np.ndarray | Mapping[Any, Axes]) -> list[Axes]:
    if isinstance(axes, Axes):
        return [axes]
    if isinstance(axes, Mapping):
        return list(axes.values())
    return list(np.asarray(axes, dtype=object).ravel())


def add_fig_legend(
    fig: Figure,
    axes: Axes | Sequence[Axes] | np.ndarray | Mapping[Any, Axes] | None = None,
    *,
    loc: str = "outside upper center",
    nrows: int = 1,
    ncols: int | None = None,
    deduplicate: bool = True,
    frameon: bool = False,
    **kwargs: Any,
) -> Legend:
    """Add a deduplicated figure-level legend integrated with ``constrained_layout``."""
    target_axes = _flatten_axes(axes) if axes is not None else list(fig.axes)
    handles, labels, seen = [], [], set()
    for ax in target_axes:
        for h, lbl in zip(*ax.get_legend_handles_labels()):
            if deduplicate and lbl in seen:
                continue
            seen.add(lbl)
            handles.append(h)
            labels.append(lbl)
    if not handles:
        raise ValueError("No labeled artists found to populate figure legend.")

    if ncols is None and ("upper" in loc or "lower" in loc):
        ncols = _derive_ncols(len(handles), nrows)

    params: dict[str, Any] = dict(_LEGEND_DEFAULTS, loc=loc, frameon=frameon)
    if ncols is not None:
        params["ncols"] = ncols
    params.update(kwargs)
    return fig.legend(handles, labels, **params)


def add_panel_labels(
    axes: Axes | Sequence[Axes] | np.ndarray | Mapping[Any, Axes],
    *,
    style: str | Sequence[str] = "(a)",
    outside: bool = True,
    dx: float | None = None,
    dy: float | None = None,
    fontweight: str = "bold",
    fontsize: float | None = None,
    **kwargs: Any,
) -> list[mpl.text.Text]:
    """Place consistently point-offset panel labels across any Axes collection or mosaic."""
    axes_list = _flatten_axes(axes)
    templates = {
        "(a)": lambda i: f"({chr(97 + i)})",
        "a": lambda i: chr(97 + i),
        "a)": lambda i: f"{chr(97 + i)})",
        "a.": lambda i: f"{chr(97 + i)}.",
        "(A)": lambda i: f"({chr(65 + i)})",
        "A": lambda i: chr(65 + i),
        "A)": lambda i: f"{chr(65 + i)})",
        "A.": lambda i: f"{chr(65 + i)}.",
    }
    if isinstance(style, str):
        if style not in templates:
            raise ValueError(f"Unknown panel label style '{style}'. Valid: {', '.join(templates)}.")
        labels = [templates[style](i) for i in range(len(axes_list))]
    else:
        labels = list(style)
        if len(labels) < len(axes_list):
            raise ValueError(f"Provided {len(labels)} labels for {len(axes_list)} axes.")

    eff_dx = (0.0 if outside else 6.0) if dx is None else dx
    eff_dy = (6.0 if outside else -6.0) if dy is None else dy
    va = "bottom" if outside else "top"

    created: list[mpl.text.Text] = []
    for ax, text in zip(axes_list, labels):
        offset = transforms.ScaledTranslation(eff_dx / 72.0, eff_dy / 72.0, ax.get_figure().dpi_scale_trans)
        created.append(
            ax.text(
                0.0,
                1.0,
                text,
                transform=ax.transAxes + offset,
                ha="left",
                va=va,
                fontweight=fontweight,
                fontsize=fontsize if fontsize is not None else mpl.rcParams["axes.titlesize"],
                **kwargs,
            )
        )
    return created
