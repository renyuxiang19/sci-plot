"""Automated verification suite for the sci-plot skill."""

from __future__ import annotations

import ast
import importlib.util
import inspect
import io
import logging
import runpy
import shutil
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pytest
from PIL import Image

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
EXAMPLES_DIR = SKILL_ROOT / "examples"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_env
import check_layout
import plot_kit as pk


def _load_example(filename: str):
    path = EXAMPLES_DIR / filename
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_plot_kit_stub_matches_implementation():
    """Ensure scripts/plot_kit.pyi stays strictly synchronized with plot_kit.py."""
    stub_tree = ast.parse((SCRIPTS_DIR / "plot_kit.pyi").read_text(encoding="utf-8"))
    stub_funcs = {
        node.name: node for node in stub_tree.body if isinstance(node, ast.FunctionDef)
    }
    impl_funcs = {
        name: getattr(pk, name)
        for name in pk.__all__
        if inspect.isfunction(getattr(pk, name))
    }
    assert set(stub_funcs) == set(impl_funcs), (
        f"Stub/impl function mismatch: only_in_stub={set(stub_funcs) - set(impl_funcs)}, "
        f"only_in_impl={set(impl_funcs) - set(stub_funcs)}"
    )

    for name, func in impl_funcs.items():
        stub_args = stub_funcs[name].args
        sig = inspect.signature(func)

        stub_pos = [a.arg for a in stub_args.posonlyargs + stub_args.args]
        stub_kwonly = [a.arg for a in stub_args.kwonlyargs]
        impl_pos = [
            p.name
            for p in sig.parameters.values()
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ]
        impl_kwonly = [
            p.name for p in sig.parameters.values() if p.kind == inspect.Parameter.KEYWORD_ONLY
        ]
        assert stub_pos == impl_pos, f"{name}: positional args mismatch {stub_pos} != {impl_pos}"
        assert stub_kwonly == impl_kwonly, f"{name}: kwonly args mismatch {stub_kwonly} != {impl_kwonly}"
        assert (stub_args.kwarg is not None) == any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ), f"{name}: **kwargs mismatch"

        # Verify default literals match
        pos_defaults = [None] * (len(stub_pos) - len(stub_args.defaults)) + list(stub_args.defaults)
        for arg_name, default_node in zip(stub_pos, pos_defaults):
            param = sig.parameters[arg_name]
            if default_node is None:
                assert param.default is inspect.Parameter.empty, f"{name}.{arg_name} missing default in stub"
            else:
                assert ast.literal_eval(default_node) == param.default, f"{name}.{arg_name} default mismatch"
        for arg_name, default_node in zip(stub_kwonly, stub_args.kw_defaults):
            param = sig.parameters[arg_name]
            if default_node is None:
                assert param.default is inspect.Parameter.empty, f"{name}.{arg_name} missing default in stub"
            else:
                assert ast.literal_eval(default_node) == param.default, f"{name}.{arg_name} default mismatch"


def test_probe_environment():
    info = check_env.probe_environment()
    assert set(info["available_styles"]) == {"classic_box", "clean_sans", "open_axes"}
    assert info["total_installed_fonts"] > 0
    assert isinstance(info["latex_available"], bool)
    assert info["recommended_fonts"]["serif"]
    assert info["recommended_fonts"]["sans"]


@pytest.mark.parametrize("theme", ["classic_box", "clean_sans", "open_axes"])
def test_style_context_isolation_and_scaling(theme: str):
    before_fontsize = mpl.rcParams["font.size"]
    before_lw = mpl.rcParams["lines.linewidth"]
    before_cmap = mpl.rcParams["image.cmap"]

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pk.style_context(theme, base_fontsize=14.0, grid="y"):
            assert mpl.rcParams["font.size"] == pytest.approx(14.0)
            assert mpl.rcParams["xtick.labelsize"] == pytest.approx(14.0 * 0.90)
            assert mpl.rcParams["xtick.major.width"] == pytest.approx(mpl.rcParams["ytick.major.width"])
            assert mpl.rcParams["axes.grid"] is True
            assert mpl.rcParams["axes.grid.axis"] == "y"
            assert plt.get_cmap().name == "cmc.lipari"
            assert mpl.rcParams["axes.prop_cycle"].by_key()["color"] == list(pk.PALETTES["classic"])

            fig, ax = plt.subplots()
            ax.plot([0, 1], [0, 1])
            fig.canvas.draw()
            plt.close(fig)

    findfont_warnings = [w for w in caught if "findfont" in str(w.message).lower()]
    assert not findfont_warnings, f"Unexpected findfont warnings: {[str(w.message) for w in findfont_warnings]}"
    assert mpl.rcParams["font.size"] == before_fontsize
    assert mpl.rcParams["lines.linewidth"] == before_lw
    assert mpl.rcParams["image.cmap"] == before_cmap


def test_mathtext_overrides_and_restores_outer_tex():
    with mpl.rc_context({"text.usetex": True}):
        with pk.style_context(tex=False):
            assert not mpl.rcParams["text.usetex"]
        assert mpl.rcParams["text.usetex"]


def test_style_context_validation(monkeypatch):
    with pytest.raises(ValueError, match="Unknown theme"):
        with pk.style_context("nonexistent"):  # type: ignore[arg-type]
            pass

    with pytest.raises(ValueError, match="base_fontsize"):
        with pk.style_context("classic_box", base_fontsize=0):
            pass

    with pytest.raises(ValueError, match="figsize"):
        with pk.style_context("classic_box", base_fontsize="auto"):
            pass

    small = pk.suggest_fontsize((4.0, 3.0))
    medium = pk.suggest_fontsize((8.0, 6.0))
    assert medium == pytest.approx(small * 2.0, abs=0.2)

    with pk.style_context("classic_box", base_fontsize="auto", figsize=(8.0, 3.5)):
        assert mpl.rcParams["font.size"] == pytest.approx(pk.suggest_fontsize((8.0, 3.5)))

    with pytest.raises(ValueError, match="grid"):
        with pk.style_context("classic_box", grid="invalid"):  # type: ignore[arg-type]
            pass

    with pytest.raises(ValueError, match="not installed"):
        with pk.style_context("classic_box", font_family="DefinitelyNotARealFontXYZ"):
            pass

    monkeypatch.setattr(shutil, "which", lambda _name: None)
    with pytest.raises(RuntimeError, match="latex"):
        with pk.style_context("classic_box", tex=True):
            pass


def test_color_cycle_and_double_encoding():
    assert set(pk.PALETTES) == {"classic"}
    fig, ax = plt.subplots()
    pk.set_color_cycle(ax)
    assert [ax.plot([0, 1])[0].get_color() for _ in pk.PALETTES["classic"]] == list(pk.PALETTES["classic"])
    custom = ["#004488", "#DDAA33", "#BB5566"]
    pk.set_color_cycle(ax, custom, linestyles=["-", "--", ":"], markers=["o", "s", "^"])
    lines = [ax.plot([0, 1], [i, i + 1])[0] for i in range(3)]
    assert [ln.get_color() for ln in lines] == custom
    assert [ln.get_linestyle() for ln in lines] == ["-", "--", ":"]
    assert [ln.get_marker() for ln in lines] == ["o", "s", "^"]
    plt.close(fig)

    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="continuous"):
        pk.set_color_cycle(ax, "twilight")
    plt.close(fig)


def test_axis_locators_and_formatters():
    fig, ax = plt.subplots()
    ax.plot([1, 1000], [1, 1000])
    pk.set_axis_loc(ax, xmin=1, xmax=1000, xlocator=("log", 4), ylocator=("step", 250))
    assert ax.get_xscale() == "log"
    assert isinstance(ax.yaxis.get_major_locator(), mpl.ticker.MultipleLocator)

    pk.set_axis_loc(ax, ylocator="null")
    assert isinstance(ax.yaxis.get_major_locator(), mpl.ticker.NullLocator)
    assert isinstance(ax.yaxis.get_minor_locator(), mpl.ticker.NullLocator)

    with pytest.raises(ValueError, match="Unknown locator"):
        pk.set_axis_loc(ax, xlocator=("bogus", 5))
    plt.close(fig)

    sci = pk.sci_formatter(decimals=0, shrink=True)
    assert sci(0, None) == "$0$"
    assert sci(2.0, None) == "$2$"
    assert sci(9.99, None) == r"$1\times 10^{1}$"

    sci_log = pk.sci_formatter(decimals=0, omit_one=True)
    assert sci_log(1e-3, None) == r"$10^{-3}$"
    assert sci_log(-1e4, None) == r"$-10^{4}$"

    kfmt = pk.k_formatter()
    assert kfmt(0, None) == "0"
    assert kfmt(500, None) == "500"
    assert kfmt(1000, None) == "1k"
    assert kfmt(1500, None) == "1.5k"
    assert kfmt(-2000, None) == "\u22122k"

    plain = pk.plain_formatter()
    assert plain(-1.5, None) == "\u22121.5"
    assert plain(0.0, None) == "0"


def test_sci_formatter_renders_non_unit_mantissas():
    with pk.style_context():
        fig, ax = plt.subplots()
        ax.set_xticks([-2e5, 0, 2e5])
        pk.set_axis_fmt(ax, x="sci")
        fig.canvas.draw()
        assert ax.get_xticklabels()[-1].get_text() == r"$2\times 10^{5}$"
        plt.close(fig)
    with mpl.rc_context({"text.usetex": True}):
        assert r"\scriptstyle" in pk.sci_formatter()(2e5)
        assert r"\scriptstyle" not in pk.sci_formatter(shrink=False)(2e5)


def test_cbar_preserves_discrete_boundaries_and_ticks():
    fig, ax = plt.subplots()
    bounds = np.arange(5) - 0.5
    norm = mpl.colors.BoundaryNorm(bounds, 4)
    im = ax.imshow([[0, 1], [2, 3]], norm=norm, cmap=mpl.colors.ListedColormap(pk.PALETTES["classic"][:4]))
    cb = pk.add_cbar(ax, im, ticks=range(4))
    fig.canvas.draw()
    assert im.norm is norm
    assert im.get_clim() == (bounds[0], bounds[-1])
    np.testing.assert_array_equal(cb.get_ticks(), np.arange(4))
    plt.close(fig)


def test_linear_colorbar_readable_endpoints_and_fixed_limits():
    fig, axes = plt.subplots(1, 2)
    auto, fixed = [ax.imshow([[0.12, 0.97]]) for ax in axes]
    cb = pk.add_cbar(axes[0], auto)
    pk.add_cbar(axes[1], fixed, nice_limits=False)
    assert auto.get_clim() == (0, 1)
    np.testing.assert_allclose(cb.get_ticks()[[0, -1]], auto.get_clim())
    assert fixed.get_clim() == (0.12, 0.97)
    plt.close(fig)


def test_cbar_modes_and_formatter():
    data = np.linspace(-2.0, 3.0, 100).reshape(10, 10)
    with pk.style_context("clean_sans"):
        fig, ax = plt.subplots()
        im = ax.imshow(data, cmap="RdBu_r")
        cb = pk.add_cbar(ax, im, vcenter=0.0, symmetric=True, position="right", label="Delta")
        assert isinstance(im.norm, mpl.colors.TwoSlopeNorm)
        assert im.norm.vmin == pytest.approx(-3.0)
        assert im.norm.vmax == pytest.approx(3.0)
        pk.set_axis_fmt(ax, cbar="plain")
        assert cb.ax.yaxis.get_label().get_text() == "Delta"
        plt.close(fig)

        # Auto nice-bounds snapping on asymmetric diverging data
        fig, ax = plt.subplots()
        im_auto = ax.imshow(np.linspace(-2.2, 2.7, 100).reshape(10, 10), cmap="RdBu_r")
        pk.add_cbar(ax, im_auto, vcenter=0.0, symmetric=True, nice_limits=True)
        assert im_auto.norm.vmin == pytest.approx(-3.0)
        assert im_auto.norm.vmax == pytest.approx(3.0)
        plt.close(fig)

        fig, ax = plt.subplots()
        im_raw = ax.imshow(np.linspace(-2.2, 2.7, 100).reshape(10, 10), cmap="RdBu_r")
        pk.add_cbar(ax, im_raw, vcenter=0.0, symmetric=True, nice_limits=False)
        assert im_raw.norm.vmin == pytest.approx(-2.7)
        assert im_raw.norm.vmax == pytest.approx(2.7)
        plt.close(fig)

        # Shared multi-axes colorbar
        fig, axes = plt.subplots(1, 2, layout="constrained")
        norm = mpl.colors.LogNorm(0.1, 10.0)
        im0 = axes[0].imshow(np.abs(data) + 0.1, norm=norm)
        im1 = axes[1].imshow(np.abs(data) * 3 + 0.1, norm=norm)
        cb_shared = pk.add_cbar(axes, im0)
        fig.canvas.draw()
        assert im0.norm is im1.norm is cb_shared.norm is norm
        assert im0.get_clim() == (0.1, 10.0)
        values = np.array([0.1, 0.5, 1.0, 10.0])
        np.testing.assert_allclose(im0.to_rgba(values), im1.to_rgba(values))
        plt.close(fig)

        # Invalid log + vcenter combination
        fig, ax = plt.subplots()
        im_bad = ax.imshow(np.abs(data) + 0.1)
        with pytest.raises(ValueError, match="Cannot combine"):
            pk.add_cbar(ax, im_bad, log=True, vcenter=1.0)
        plt.close(fig)


def test_legends_and_panel_labels():
    with pk.style_context("open_axes"):
        fig, axes = plt.subplots(1, 2, layout="constrained")
        for ax in axes:
            ax.plot([0, 1], [0, 1], label="Signal")
            ax.plot([0, 1], [1, 0], label="Noise")

        leg_ax = pk.add_legend(axes[0], loc="upper right", frameon=True, match_spine=True)
        assert leg_ax.get_frame_on() is True
        assert leg_ax.borderaxespad == mpl.rcParams["legend.borderaxespad"]
        assert leg_ax.get_frame().get_alpha() == mpl.rcParams["legend.framealpha"]

        leg_fig = pk.add_fig_legend(fig, axes, loc="outside upper center", nrows=1, deduplicate=True)
        assert [t.get_text() for t in leg_fig.get_texts()] == ["Signal", "Noise"]

        labels = pk.add_panel_labels(axes, style="(a)", outside=True)
        assert [t.get_text() for t in labels] == ["(a)", "(b)"]
        plt.close(fig)


@pytest.mark.parametrize("loc", ["upper left", "upper right", "lower left", "lower right"])
def test_boxed_corner_legend_aligns_with_spines(loc):
    with pk.style_context("classic_box"):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1], label="Signal")
        legend = pk.add_legend(ax, loc=loc, frameon=True)
        fig.canvas.draw()
        box = legend.get_window_extent()
        x = "x0" if "left" in loc else "x1"
        y = "y1" if "upper" in loc else "y0"
        assert getattr(box, x) == pytest.approx(getattr(ax.bbox, x))
        assert getattr(box, y) == pytest.approx(getattr(ax.bbox, y))
        frame = legend.get_frame()
        assert frame.get_alpha() == 1
        assert frame.get_linewidth() == ax.spines["bottom"].get_linewidth()
        assert frame.get_edgecolor() == ax.spines["bottom"].get_edgecolor()
        plt.close(fig)


def test_corner_legend_defaults_and_overrides():
    with pk.style_context("clean_sans", overrides={"legend.frameon": True}):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1], label="Signal")
        assert pk.add_legend(ax, "upper left").borderaxespad == 0
        custom = pk.add_legend(ax, "upper left", borderaxespad=0.8, framealpha=0.6, fancybox=True)
        assert custom.borderaxespad == 0.8
        assert custom.get_frame().get_alpha() == 0.6
        assert isinstance(custom.get_frame().get_boxstyle(), mpl.patches.BoxStyle.Round)
        for loc, kwargs in [("best", {}), ("upper left", {"frameon": False}),
                            ("upper left", {"bbox_to_anchor": (1.1, 1)})]:
            legend = pk.add_legend(ax, loc, **kwargs)
            assert legend.borderaxespad == mpl.rcParams["legend.borderaxespad"]
        outside = pk.add_legend(ax, "outside right")
        assert not outside.get_frame_on()
        assert outside.get_bbox_to_anchor().x0 > ax.bbox.x1
        plt.close(fig)


def test_layout_auditor_catches_overlap_and_clipping(tmp_path: Path):
    # Deliberate text overlap must be caught
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot([0, 1], [0, 1])
    ax.text(0.5, 0.5, "Overlapping Label Alpha", ha="center", va="center")
    ax.text(0.5, 0.5, "Overlapping Label Beta", ha="center", va="center")
    report = check_layout.audit_figure(fig)
    plt.close(fig)
    assert report["ok"] is False
    assert any(i["type"] == "text_overlap" for i in report["issues"])

    # Deliberate edge-clipped PNG must be caught
    clipped_path = tmp_path / "clipped.png"
    arr = np.full((60, 80, 3), 255, dtype=np.uint8)
    arr[0, 10:30] = [0, 0, 0]  # Ink touching top edge
    Image.fromarray(arr).save(clipped_path)
    png_report = check_layout.audit_png(clipped_path)
    assert png_report["ok"] is False
    assert png_report["issues"][0]["type"] == "edge_clipping"


def test_optional_cjk_mixed_mathtext():
    env = check_env.probe_environment()
    if not (env["recommended_fonts"]["cjk_serif"] or env["recommended_fonts"]["cjk_sans"]):
        pytest.skip("No CJK fonts installed in this environment")

    log_buf = io.StringIO()
    handler = logging.StreamHandler(log_buf)
    mt_logger = logging.getLogger("matplotlib.mathtext")
    mt_logger.addHandler(handler)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with pk.style_context("classic_box", cjk=True):
                fig, ax = plt.subplots()
                ax.plot([-1, 0, 1], [-1, 0, 1], label="对照组")
                ax.set_xlabel(r"相对相位 $\Delta\phi$ (rad)")
                ax.set_title("中英混排测试")
                ax.legend()
                fig.canvas.draw()
                plt.close(fig)
    finally:
        mt_logger.removeHandler(handler)

    font_warnings = [
        str(w.message)
        for w in caught
        if any(k in str(w.message).lower() for k in ("findfont", "glyph", "missing from font"))
    ]
    assert not font_warnings, f"Unexpected CJK warnings: {font_warnings}"
    assert not log_buf.getvalue().strip(), f"Unexpected CJK mathtext errors: {log_buf.getvalue()}"


@pytest.mark.parametrize("source", sorted(EXAMPLES_DIR.glob("[0-9]*.py")), ids=lambda p: p.stem)
def test_running_example_updates_gallery(source: Path, tmp_path: Path, monkeypatch):
    # Exercise the script entry point without touching the checked-in gallery.
    examples = tmp_path / "examples"
    examples.mkdir()
    script = shutil.copy(source, examples)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [str(script)])
    monkeypatch.setattr(sys, "path", sys.path.copy())
    runpy.run_path(str(script), run_name="__main__")
    assert (tmp_path / "gallery" / source.with_suffix(".png").name).is_file()
    assert not list(examples.glob("*.png"))


@pytest.mark.parametrize(
    "example_file",
    [
        "01_lineplot_errorband.py",
        "02_multipanel_mosaic.py",
        "03_heatmap_diverging_cbar.py",
        "04_spotlight_scaling.py",
    ],
)
def test_golden_examples_render_cleanly(example_file: str, tmp_path: Path):
    mod = _load_example(example_file)
    out_png = tmp_path / f"{Path(example_file).stem}.png"

    log_buf = io.StringIO()
    handler = logging.StreamHandler(log_buf)
    mt_logger = logging.getLogger("matplotlib.mathtext")
    mt_logger.addHandler(handler)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            fig, fig_report = mod.build_figure(out_png, dpi=180)
    finally:
        mt_logger.removeHandler(handler)

    font_warnings = [
        str(w.message)
        for w in caught
        if any(k in str(w.message).lower() for k in ("findfont", "glyph", "missing from font"))
    ]
    assert not font_warnings, f"Font/glyph warnings in {example_file}: {font_warnings}"
    assert not log_buf.getvalue().strip(), f"Mathtext glyph errors in {example_file}: {log_buf.getvalue()}"
    assert out_png.exists() and out_png.stat().st_size > 1024
    assert fig_report["ok"] is True, f"Layout issues in {example_file}: {fig_report['issues']}"
    assert fig_report["warnings"] == [], f"Layout warnings in {example_file}: {fig_report['warnings']}"

    if example_file.startswith("01_"):
        main = fig.axes[0]
        inset = main.child_axes[0]
        for line, zoom in zip(main.get_legend_handles_labels()[0], inset.lines, strict=True):
            np.testing.assert_array_equal(line.get_xydata(), zoom.get_xydata())
    elif example_file.startswith("03_"):
        assert [ax.collections[0].get_cmap().name for ax in fig.axes] == ["RdBu_r", "cmc.lipari"]
        for ax in fig.axes:
            assert ax.get_aspect() == 1.0

    png_report = check_layout.audit_png(out_png)
    assert png_report["ok"] is True, f"PNG audit issues in {example_file}: {png_report['issues']}"
