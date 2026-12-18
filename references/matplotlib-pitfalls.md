# Matplotlib Pitfalls

## Vector output

- The bundled themes use `pdf.fonttype` and `ps.fonttype` 42 and
  `svg.fonttype` "none" to keep text editable where supported. With native
  styles set these keys in a local `rc_context` before saving.
- For large vector files, rasterize dense scatter or mesh layers with
  `rasterized=True` while leaving axes and text as vectors.

## Ticks and formatters

- Set the log scale before the limits. To hide ticks entirely, use
  `NullLocator` for both major and minor ticks. To keep labels, set tick length
  to zero instead.
- `FormatStrFormatter("%g")` can produce ASCII hyphens even with Unicode minus
  enabled. Prefer `ScalarFormatter` or `plot_kit.plain_formatter()`. In custom
  callbacks use `Formatter.fix_minus` on plain numeric text.
- Handle rounding across powers of ten and omit redundant ×10⁰. MathText can
  reject `\scriptstyle`. Use it only with external TeX.

## Legends and panels

- Axes-relative anchors just above or below the plot can collide with titles
  or x labels. With constrained layout, prefer a figure legend such as
  `fig.legend(loc="outside upper center", frameon=False)` for shared entries.
  Check that identical labels represent identical styles before deduplicating.
- Match framed legends to a visible spine. Offset panel labels in physical
  points so unequal panels have consistent gaps.

## Colorbars

- For a single panel, `ax.inset_axes` keeps the bar aligned. On dark endpoints
  use outward ticks. After replacing `cb.formatter`, call `cb.update_ticks()`.
- For a shared bar, pass the same colormap and norm with explicit limits to
  each artist. Passing several axes controls placement. Changing the supplied
  artist's norm afterwards can break the shared mapping.
- Align automatic linear bounds with major ticks for readable endpoints.
  To preserve fixed limits with `plot_kit.add_cbar`, pass `nice_limits=False`
  and omit new limits and normalization options. Use `cb.set_ticks(...)` to
  change ticks alone. Use `extend` only for out-of-range values.
- Require positive lower bounds for `LogNorm`. For asymmetric deviations use
  `TwoSlopeNorm(vcenter=center, vmin=lo, vmax=hi)` with `lo < center < hi`.

## MathText and LaTeX

- Use `stix` for serif or `stixsans` for sans-serif MathText. For requested
  LaTeX, `python scripts/check_env.py --test-tex` checks basic compilation.
  Render a small figure with the actual macros and backend to catch missing
  packages or tools.
- For cache errors, set a writable `MPLCONFIGDIR` before importing Matplotlib.
  Check TeX cache permissions separately. Windows MiKTeX may also need access
  to the user registry and AppData.

## CJK text

Use `scripts/check_env.py` to identify installed fonts. In mixed strings like
`r"相位 $\Delta\phi$"`, MathText may miss glyphs when a Latin-only font comes
first. Put a verified CJK font first in `font.family` or use
`style_context(cjk=True)`. Keep Unicode minus enabled and check the actual
labels, including math, for missing glyphs.
