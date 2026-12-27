# Figure data · 图注与原始量

[中文首页](../README.md) · [English](../README.en.md)

The data figures have a dark, common plotting field. Arc is teal and the matched control is dashed coral where profiles or curves are compared. Continuous colors encode a quantity only in panels with a color scale. The local and material studies have their own legends.

| Figure | Representation and data | Print files |
|---|---|---|
| Fig. 1 | A single fast-fan path, index 09 in both trajectory files, picked to show how a return path changes at the lip. [Coordinates](../data/arc/Arc.json) | [中文视频](turn.mp4) · [English video](en/turn.mp4) |
| Fig. 2 | Center cut of the 2× shell. Three primary trajectories overlaid at model coordinates. Front edge close-up. Incidence vs flow at 0.25 mL/s steps. [Data](../data/incidence.csv) | [中文 PDF](sections.pdf) · [English PDF](en/sections.pdf) |
| Fig. 3 | Empirical complementary CDF of body index for each fan. The fraction strictly above zero includes only positive hits. The third panel bootstraps 360 complete pairs with seed 14252 for 5,000 draws, computing 100 × (1 − mean Arc / mean Box-E) each time. [Intervals](../data/relative_intervals.csv) | [中文 PDF](result.pdf) · [English PDF](en/result.pdf) |
| Fig. 4 | Orthographic front projection, x reversed for viewing. Fast ejection, 180 narrow stances. Translate by outlet x and y and scale to the reference height. Each 5 × 5 mm cell sums contributions and divides by 180. Right panel sums adjoining cells in 25 mm elevation bands. [Data](../data/contacts.csv) | [中文 PDF](contacts.pdf) · [English PDF](en/contacts.pdf) |
| Fig. 5 | Single drop, 60 cells per D, 0.20D film, 2D APIC. Color encodes particle speed, averaged only within the compact display kernel. The four columns show the first step at or after tU/D = 0, 0.25, 0.75 and 1.5. Maximum timing offset is less than 0.006 D/U. The view covers −1.25 ≤ x/D ≤ 2.75 and 0 ≤ z/D ≤ 1.84. High values clip at 2.4. [Snapshot source](../local/snapshot.cpp) | [PDF](field.pdf) |
| Fig. 6 | Independently solved 3D FLIP free surface. Reconstruction is qualitative. [Volume drift and grid sensitivity](../render/README.md) | [中文视频](impact.mp4) · [English video](en/impact.mp4) |
| Figs. 7–8 | One-piece solid and 47 fittings. Exploded for visibility. [Part schedule](../models/parts.csv) | [Assembly video](arc-assembly.mp4) · [A3 drawings](../docs/Arc-drawings.en.pdf) |

The geometry, distribution curves and interval marks are vector paths. The contact and APIC PDFs embed raster fields with vector labels. Fig. 3 retains zeros and tails that a mean-only bar plot would hide. Fig. 4 separates location from integrated height totals. Fig. 5 uses one speed scale across angles and times. These choices keep comparisons local and make the underlying denominators explicit.

Run `make fields` and `python3 src/figures.py` from the project root to recreate the numerical plots. The contact map also needs the rendered silhouette. See [rendering](../render/README.md). The [original data](../data/confirm_pose.csv) are separate from the rounded display values.
