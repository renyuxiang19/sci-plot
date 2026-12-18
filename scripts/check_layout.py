#!/usr/bin/env python3
"""Layout and visual-hygiene auditor for Matplotlib figures and rendered PNGs.

Programmatic usage (exact artist bounding-box check):
    from check_layout import audit_figure
    report = audit_figure(fig)

CLI usage (post-render PNG edge-clipping and geometry check):
    python check_layout.py path/to/figure.png
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.transforms import Bbox


@dataclass(frozen=True)
class _BoxItem:
    role: str
    label: str
    bbox: Bbox
    axis_id: int | None = None


def _is_nonempty_visible_text(text_obj: Any) -> bool:
    if text_obj is None or not text_obj.get_visible():
        return False
    return bool(str(text_obj.get_text()).strip())


def _visible_inrange_ticks(ax: Axes, axis: str) -> list[Any]:
    if axis == "x":
        lo, hi = sorted(ax.get_xlim())
        scale = ax.get_xscale()
        tick_objs = ax.xaxis.get_major_ticks()
    else:
        lo, hi = sorted(ax.get_ylim())
        scale = ax.get_yscale()
        tick_objs = ax.yaxis.get_major_ticks()

    labels: list[Any] = []
    for tick in tick_objs:
        loc = tick.get_loc()
        if scale == "log" and lo > 0 and hi > 0:
            in_range = (lo * (1.0 - 1e-4)) <= loc <= (hi * (1.0 + 1e-4))
        else:
            span = max(abs(hi - lo), 1e-12)
            tol = span * 1e-4
            in_range = (lo - tol) <= loc <= (hi + tol)
        if not in_range:
            continue
        for lbl in (tick.label1, tick.label2):
            if _is_nonempty_visible_text(lbl):
                labels.append(lbl)
    return labels


def _collect_items(fig: Figure, renderer: Any) -> tuple[list[_BoxItem], list[_BoxItem]]:
    texts: list[_BoxItem] = []
    legends: list[_BoxItem] = []
    seen_ids: set[int] = set()

    def _add_text(obj: Any, role: str, ax_id: int | None = None) -> None:
        if id(obj) in seen_ids or not _is_nonempty_visible_text(obj):
            return
        seen_ids.add(id(obj))
        bbox = obj.get_window_extent(renderer=renderer)
        if bbox.width <= 0.5 or bbox.height <= 0.5:
            return
        texts.append(_BoxItem(role=role, label=str(obj.get_text()).strip()[:40], bbox=bbox, axis_id=ax_id))

    for txt in fig.texts:
        _add_text(txt, "fig_text")
    for leg in fig.legends:
        if leg.get_visible():
            bbox = leg.get_window_extent(renderer=renderer)
            if bbox.width > 0.5 and bbox.height > 0.5:
                legends.append(_BoxItem(role="fig_legend", label="figure legend", bbox=bbox))

    for idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        _add_text(ax.title, f"ax[{idx}].title", idx)
        _add_text(getattr(ax, "_left_title", None), f"ax[{idx}].left_title", idx)
        _add_text(getattr(ax, "_right_title", None), f"ax[{idx}].right_title", idx)
        _add_text(ax.xaxis.label, f"ax[{idx}].xlabel", idx)
        _add_text(ax.yaxis.label, f"ax[{idx}].ylabel", idx)
        _add_text(ax.xaxis.offsetText, f"ax[{idx}].xoffset", idx)
        _add_text(ax.yaxis.offsetText, f"ax[{idx}].yoffset", idx)

        for lbl in _visible_inrange_ticks(ax, "x"):
            _add_text(lbl, f"ax[{idx}].xtick", idx)
        for lbl in _visible_inrange_ticks(ax, "y"):
            _add_text(lbl, f"ax[{idx}].ytick", idx)
        for txt in ax.texts:
            _add_text(txt, f"ax[{idx}].text", idx)

        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            bbox = leg.get_window_extent(renderer=renderer)
            if bbox.width > 0.5 and bbox.height > 0.5:
                legends.append(_BoxItem(role=f"ax[{idx}].legend", label=f"axes[{idx}] legend", bbox=bbox, axis_id=idx))

    return texts, legends


def _overlap_metrics(a: Bbox, b: Bbox) -> tuple[float, float, float]:
    ix0 = max(a.x0, b.x0)
    iy0 = max(a.y0, b.y0)
    ix1 = min(a.x1, b.x1)
    iy1 = min(a.y1, b.y1)
    iw = max(0.0, ix1 - ix0)
    ih = max(0.0, iy1 - iy0)
    if iw <= 0.0 or ih <= 0.0:
        return 0.0, 0.0, 0.0
    inter_area = iw * ih
    min_area = min(a.width * a.height, b.width * b.height)
    ratio = inter_area / min_area if min_area > 0 else 0.0
    return iw, ih, ratio


def audit_figure(
    fig: Figure,
    *,
    overlap_ratio: float = 0.06,
    min_overlap_px: float = 2.0,
) -> dict[str, Any]:
    """Audit a live Matplotlib Figure for text/legend collisions and layout issues."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts, legends = _collect_items(fig, renderer)

    issues: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    # 1. Text vs. Text collisions
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            a, b = texts[i], texts[j]
            iw, ih, ratio = _overlap_metrics(a.bbox, b.bbox)
            if iw >= min_overlap_px and ih >= min_overlap_px and ratio >= overlap_ratio:
                issues.append(
                    {
                        "type": "text_overlap",
                        "a": f"{a.role} ({a.label!r})",
                        "b": f"{b.role} ({b.label!r})",
                        "overlap_px": [round(iw, 1), round(ih, 1)],
                        "overlap_ratio": round(ratio, 3),
                    }
                )

    # 2. Legend vs. Text collisions
    for leg in legends:
        for txt in texts:
            iw, ih, ratio = _overlap_metrics(leg.bbox, txt.bbox)
            if iw >= min_overlap_px and ih >= min_overlap_px and ratio >= overlap_ratio:
                issues.append(
                    {
                        "type": "legend_text_overlap",
                        "a": leg.role,
                        "b": f"{txt.role} ({txt.label!r})",
                        "overlap_px": [round(iw, 1), round(ih, 1)],
                        "overlap_ratio": round(ratio, 3),
                    }
                )

    # 3. Legend vs. Legend collisions
    for i in range(len(legends)):
        for j in range(i + 1, len(legends)):
            a, b = legends[i], legends[j]
            iw, ih, ratio = _overlap_metrics(a.bbox, b.bbox)
            if iw >= min_overlap_px and ih >= min_overlap_px and ratio >= overlap_ratio:
                issues.append(
                    {
                        "type": "legend_overlap",
                        "a": a.role,
                        "b": b.role,
                        "overlap_px": [round(iw, 1), round(ih, 1)],
                        "overlap_ratio": round(ratio, 3),
                    }
                )

    # 4. Figure canvas boundary check (advisory when saving with bbox_inches='tight')
    fig_bbox = fig.bbox
    for item in (*texts, *legends):
        if (
            item.bbox.x0 < fig_bbox.x0 - 2.0
            or item.bbox.y0 < fig_bbox.y0 - 2.0
            or item.bbox.x1 > fig_bbox.x1 + 2.0
            or item.bbox.y1 > fig_bbox.y1 + 2.0
        ):
            warnings.append(
                {
                    "type": "outside_canvas",
                    "item": f"{item.role} ({item.label!r})",
                    "note": "Extends beyond nominal figure canvas; ensure bbox_inches='tight' or adjust padding.",
                }
            )

    w_in, h_in = fig.get_size_inches()
    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "metrics": {
            "width_in": round(float(w_in), 3),
            "height_in": round(float(h_in), 3),
            "dpi": float(fig.dpi),
            "n_axes": len(fig.axes),
            "n_texts_checked": len(texts),
            "n_legends_checked": len(legends),
        },
    }


def audit_png(path: str | Path, *, bg_tol: int = 12) -> dict[str, Any]:
    """Inspect a saved raster PNG for edge clipping, dimensions, and whitespace margins."""
    from PIL import Image

    img_path = Path(path)
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    with Image.open(img_path) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.int16)
        dpi_info = im.info.get("dpi")

    h, w, _ = rgb.shape
    corners = np.array([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]])
    bg = np.median(corners, axis=0)
    non_bg = np.any(np.abs(rgb - bg) > bg_tol, axis=2)

    issues: list[dict[str, Any]] = []
    if not np.any(non_bg):
        issues.append({"type": "blank_image", "note": "Rendered image appears completely blank."})
        margins = {"top": h, "bottom": h, "left": w, "right": w}
    else:
        ys, xs = np.where(non_bg)
        margins = {
            "top": int(ys.min()),
            "bottom": int(h - 1 - ys.max()),
            "left": int(xs.min()),
            "right": int(w - 1 - xs.max()),
        }
        clipped_edges = [edge for edge, px in margins.items() if px == 0]
        if clipped_edges:
            issues.append(
                {
                    "type": "edge_clipping",
                    "edges": clipped_edges,
                    "note": "Non-background pixels touch the outermost image border; check for clipped labels.",
                }
            )

    return {
        "ok": len(issues) == 0,
        "path": str(img_path),
        "issues": issues,
        "metrics": {
            "width_px": int(w),
            "height_px": int(h),
            "aspect_ratio": round(w / h, 3) if h else 0.0,
            "dpi": list(dpi_info) if dpi_info else None,
            "margins_px": margins,
        },
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python check_layout.py <figure.png>", file=sys.stderr)
        return 2
    report = audit_png(argv[1])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
