# Visual Taste & Critique

## Hierarchy and readability

- Judge readability at the intended viewing size. Scale text, strokes and ticks
  together, accounting for panel density. Leave room around peaks, annotations
  and panel edges without wasting space.
- Give data the strongest contrast. Keep spines, reference lines and grids
  lighter. Draw grids behind data only in directions that help readers estimate
  values. Use translucent, borderless uncertainty bands.
- For modest samples, show observations alongside summaries such as median
  and IQR or mean and confidence interval. Reveal dense regions with smaller
  markers, transparency, density maps or contours.

## Color and encoding

- **Categorical fields**. Use discrete colors without interpolation, center
  ticks on swatches and preserve order and colors even if a category is absent.
- **Competing curves**. Mute background trajectories in gray and highlight
  focal series. For crossings or grayscale, pair hue with line style or
  sparsely spaced markers (`markevery`).
- Choose light or dark annotation text by the luminance of the underlying
  cell or bar.

## Layout, labels and scales

- **Legends**. Label well-separated curves directly near endpoints when practical.
  - For shared legends, prefer a frameless row above or below the panels.
  - When insets, annotations or dense curves compete for space, try a frameless
    legend outside the plot, typically `outside right`.
  - If a corner is clear, use a frameless legend on open axes. On boxed axes,
    fit a square, opaque frame flush against the spines, matching their color
    and line width.
- **Ticks**. Use sparse, round intervals and shorter, thinner minor ticks only
  where they help interpolation. On images and categorical axes, omit unwanted
  marks while keeping informative labels. Include units on axes and colorbars.
  Use scientific or compact labels (`k`, `%`) to avoid excess decimals or
  colliding offset text.
- **Colorbars**. Match each panel's colorbar to the full height or width of its
  axes. Keep thickness and gaps consistent, with ticks and labels facing out.
- **Panels**. Align edges, use consistent labels such as (a), (b), and remove
  redundant interior tick labels on shared axes. Share axis labels for the same
  quantity and units. Combine repeated legends and colorbars only when their
  encodings agree.
- **Geometry**. Preserve spatial proportions when distances matter. Reserve 3D
  for meaningful depth. Prefer aligned panels or normalization over dual y-axes.
  If dual axes are necessary, match each spine, ticks and label to its curve
  and disable secondary gridlines.
