# sci-plot gallery

These four figures use simulated data and the [sci-plot skill](../README.md).
Each heading links to the script that generated the figure.

## [Convergence with uncertainty bands](../examples/01_lineplot_errorband.py)

A frameless legend sits outside the plot on the right. The inset magnifies the
same observations and bands to show how the methods separate late in training.

![Three validation accuracy curves with shaded uncertainty bands and a magnified view of steps 5,000 to 9,500.](01_lineplot_errorband.png)

## [Comparing three methods](../examples/02_multipanel_mosaic.py)

One legend identifies the methods across all three panels. Markers and line
styles keep the error curves distinguishable in grayscale.

![A log-log error plot alongside success rates with individual observations and a bar chart of relative speedup.](02_multipanel_mosaic.png)

## [Spatial fields and color scales](../examples/03_heatmap_diverging_cbar.py)

Both panels preserve equal distances along the two spatial axes. The left
colorbar centers on zero, while the right spans four orders of magnitude.

![A red and blue temperature anomaly map and a logarithmic spectral power map with separate colorbars.](03_heatmap_diverging_cbar.png)

## [Wavepacket responses](../examples/04_spotlight_scaling.py)

Two focal curves stand out against a gray ensemble. The equation and the
framed corner legend share the space above the peak.

![Dashed blue and solid green wavepacket curves over eight gray trajectories, with a legend flush against the upper-right spines.](04_spotlight_scaling.png)
