---
name: sci-plot
description: >-
  Create, style, polish, or debug scientific and technical figures in Matplotlib,
  including multi-panel plots and heatmaps. Keep typography, colors, and
  layouts consistent and visually verify the rendered result.
---

# sci-plot

Honor requested dimensions, theme, colors, output format and path. Scope styling
with `plt.style.context` or `plot_kit.style_context` to preserve global settings.

## Use resources selectively

- For common styling, axes, colorbars, legends or panel labels, look up only
  relevant signatures in [plot_kit.pyi](scripts/plot_kit.pyi). Add `scripts/`
  to `sys.path` to import `plot_kit`. Reuse helpers where they fit. Use native
  Matplotlib for simple edits or custom designs.
- [Themes](resources/styles/) include `classic_box` (default, serif, inward ticks),
  `clean_sans` (sans, inward ticks) and `open_axes` (outward ticks, open top/right).
  With `plt.style.context`, run `import cmcrameri` first.
- For complex layouts involving legends, insets, annotations, multiple panels
  or dense curves, consult the relevant section of [visual taste](references/visual-taste.md).
  Treat aesthetic preferences as defaults and adapt them to the rendered figure.
- Consult [pitfalls](references/matplotlib-pitfalls.md) for rendering issues
  or a matching [example](examples/) when useful.

## Design

- Emphasize data over grids and decoration. Scale text, strokes and ticks together.
  Start with `layout="constrained"` and use `subplot_mosaic` for asymmetric panels.
- Use `classic` for categories, `cmc.lipari` for magnitudes, `RdBu_r` centered
  on the reference for deviations and `twilight` for cycles. Combine color with
  line styles or markers when needed.
- Preserve specified bounds, thresholds and normalization. Across comparable
  panels, reuse category styles and consistent scales. For shared colorbars,
  verify equal values map to equal colors.
- Default to MathText. Run `scripts/check_env.py` for custom or non-Latin fonts.
  Use external LaTeX only when requested and verified with `--test-tex` and a render.

## Verify every figure

Open the saved PNG with an image viewer. For vector-only output, render,
inspect and remove a temporary PNG preview. Check overlaps, clipping, glyphs,
minus signs (−), contrast, spacing, typography, axis ranges and color mapping.
Fix defects, render and inspect again until clean. Visual inspection is
mandatory even when `scripts/check_layout.py` reports no issues.
