# Tangent Arc · Impact and splashback in a one-piece urinal

[中文](README.md) · **English**　|　[Watch the film](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/Tangent-Arc.en.mp4) · [Offline lab](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.en.html) · [3D assembly](models/Arc.glb) · [Five A3 sheets](docs/Arc-drawings.en.pdf) · [Reproduce](docs/REPRODUCE.md)

**Research question**　Can the front and back profiles reduce return paths to shoes and clothing while holding envelope, lip height and drain position fixed?

![Cutaway replay of a selected return path in Box-E and the one-piece Arc](figures/en/turn.gif)

**Fig. 1 · Paired trajectories, case 09.** With identical input and direction index, one path reaches the shoe and the other returns to the basin. Cutaway view with enlarged tracers. This example illustrates a mechanism. It does not estimate frequency. [Video](figures/en/turn.mp4) · [Control contacts](data/arc/Box-E.json) · [Arc contacts](data/arc/Arc.json)

## 1 · Geometry and incidence

<table>
<tr><td width="50%"><img src="figures/arc-hero.jpg" alt="Arc product rendering"></td><td width="50%"><img src="figures/arc-overhead.jpg" alt="Arc interior"></td></tr>
<tr><td><strong>The back</strong> starts curving forward 635 mm above the floor. Its middle segment leans 25.64° from vertical, directing more of a fast incoming jet along the wall.</td><td><strong>The leading edge</strong> has a taller curved section. Its peak shifts 2.4 mm toward the user. This changes the local tangent for drips that reach the lip.</td></tr>
</table>

The front edge, sides, back and conical floor form **one closed solid**. The wetted surface is continuous. Separate mounts, a rinse bar and a trap serve the mechanical and plumbing interfaces.

![Back profile and leading-edge detail from the simulation geometry](figures/en/sections.png)

**Fig. 2 · Section and first impact.** (a) Three flow rates on the central plane. The dashed outline is the control. (b) Leading edge in mm. (c) Horizontal flow from (0, 20, 864) mm with a fixed elliptical outlet. The sharp shift near 16 mL/s occurs when the impact moves from floor to back. Small steps in the curved section reflect faceted normals. [Data](data/incidence.csv) · [Vector figure](figures/en/sections.pdf)

## 2 · Contact distribution and effect sizes

The strictest control, Box-E, shares Arc's width, depth, height, 615 mm lip elevation, 524 mm projection from the wall and drain position. We change only the front edge profile and the shape of the back.

We locked the geometry before testing **360 fresh postures**. Against Box-E, the **body contact index fell 39.5% under nominal ejection and 41.8% under fast ejection**. The corresponding secondary escape indices fell 64.5% and 48.3%.

| Change from the matched Box-E | Nominal | Fast |
|---|---:|---:|
| Whole-body contact index | −39.5% | −41.8% |
| Shoes | −20.5% | −18.4% |
| Clothing including trouser legs | −54.0% | −41.3% |
| Secondary escape index | −64.5% | −48.3% |

These indices weight incoming volume by impact angle, path intersections and retention through later redirects. **All results are simulated. No escaped mass or clothing weight gain was measured.**

![Empirical exceedance functions and paired interval estimates](figures/en/result.png)

**Fig. 3 · Exceedance and relative reduction.** (a–b) Fraction of postures strictly above each threshold. Horizontal scales differ. Zeros remain in the denominator. (c) Points show relative reductions. Lines show empirical 95% intervals from 5,000 paired posture resamples. The acceptance test uses intervals on mean differences. [Relative intervals](data/relative_intervals.csv) · [Vector figure](figures/en/result.pdf)

### 2.1 · First contact locations

![Registered first contacts on the same scale for Box-E and Arc](figures/en/contacts.png)

**Fig. 4 · Frontal projections of body contact.** (a–b) The 180 narrow stances from the fast panel are aligned to one stature. Color is mean contact weight per 5 × 5 mm cell, clipped above 4 × 10⁻⁶. Each path contributes only its first contact. (c) Sum across each 25 mm height band. The 500–800 mm band accounts for 78.8% of the score difference in this subset. [Raw grid](data/contacts.csv) · [PDF](figures/en/contacts.pdf)

### 2.2 · Stress cases and sensitivity

- In a separate set of 80 extreme poses and flow conditions, the body index fell by just 23.7% and 23.6% against Box-E. The shoe component fell by 8.7% and 5.5%. A wall cannot recover a terminal drip that misses the opening entirely.
- Give every impact angle the same initial weight and the fast body index rises by 2.5% instead. The ranking depends on how much liquid leaves the surface as well as where the paths go. Angle-dependent release is the most important unresolved input.

[Pose-level records](data/confirm_pose.csv) · [Paired estimates](data/confirm.csv) · [Stress panel](data/arc/stress.csv) · [Acceptance report](docs/ARC_REVIEW.md)

### 2.3 · Acceptance criterion

The fixture must reduce the whole-body score by at least 30% on average in both launch scenarios against each of three controls. The 95% empirical interval for the paired mean difference must stay below zero. **Arc clears all six comparisons.** The controls isolate the effect of depth, lip height and profile. The stress panel shows where performance falls short.

## 3 · Simulation across scales

| Scale | Model |
|---|---|
| Person | Two stances, 15 closed components. Shoes, lower legs, upper trousers, shirt, hands and head scored separately |
| Stream | Fixed ellipse and variable outlet, changing flow, aim drift, splitting, interruption and terminal drips |
| Local impact | 2D APIC, a 95% FLIP / 5% PIC cross-check, 3D FLIP and a reduced wetting model |
| Repeated contact | 3D gravity paths against triangles, including the floor, sides, edge and person. Sensitivity up to eleven redirects |
| Engineering | Thickness, intersections, slope, component fits, blocked-drain load, rinse coverage proxies and tooling |

![Synchronized APIC velocity fields at two angles](figures/field.png)

**Fig. 5 · Velocity fields.** One drop strikes a film of thickness 0.2D. D denotes diameter and U the incoming speed. Time starts at geometric contact. Both rows share the speed scale. Dashed lines are 0.25D above the initial film. Speed ratios above 2.4 are clipped in this near-field view. [PDF](figures/field.pdf) · [Particle export](local/snapshot.cpp)

![3D FLIP, three drops striking a film at 30 and 60 degrees](figures/en/impact.gif)

**Fig. 6 · Three-drop train in 3D FLIP.** The angle is relative to the tangent plane. Reconstructed volume drifts over time and across grids, so the animation illustrates shape. Separate conditional launch laws drive the fixture-scale simulation. [3D diagnostics](render/README.md) · [Pulse comparison](figures/en/pulses.gif) · [Material effects](material/material-en.svg)

**Try it yourself.** Download [lab.en.html](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.en.html) and open it in a WebGL browser. Vary flow, depth, outlet height, pitch and yaw across four shapes. In **Body replay** choose case 09 and switch between Arc and Box-E. The 21 cases were selected for body contact with the Box-E control. Their hit count is not an estimate of real-world incidence.

## 4 · Fabrication and assembly

![One shell and its installation, rinse and drain components](figures/arc-assembly.gif)

**Fig. 7 · Exploded motion.** Parts separate for visibility. The animation does not specify the installation sequence.

The shell spans **452 × 475 × 801 mm**. The 230,328-triangle mesh has a minimum inner-to-outer gap of about 9.92 mm. A 13.5% radial floor slope leads to a 50 mm throat. The 48-part assembly was checked across 1,128 part pairs.

![Annotated exploded view, including the shell, supports, rinse bar and trap](figures/en/arc-exploded.png)

**Fig. 8 · Assembly interfaces.** A, one-piece liner. B, support frame. C, drain and seal. D, rinse bar.

The proposed first article uses large-format ASA printing, removable supports and a sealed, leveled surface with stainless steel supports and rinse hardware. A ceramic process would need tooling that clears the 124.8 mm undercut. In the 360 static poses, minimum clearance was 16.19 mm. Moving everyone 20 mm closer resulted in three contacts. These are prototype drawings. Dynamic clearances, anchors, seals, wear and actual splash performance remain unverified.

| Purpose | Files |
|---|---|
| View the assembly | [Exploded view](figures/en/arc-exploded.png) · [Five A3 drawings](docs/Arc-drawings.en.pdf) · [Parts](models/parts.csv) |
| Orbit or edit | [GLB](models/Arc.glb) · [Blender](models/Arc.blend) · [Clothed target](models/standing-mm.obj) |
| Rebuild the geometry | [Parameters](src/arc.py) · [Liner STL](models/Arc-mm.stl) · [Plan DXF](models/Arc-plan-mm.dxf) · [Front edge](models/Arc-crown.csv) · [Back profile](models/Arc-back.csv) |
| Check the interfaces | [Fittings OBJ](models/fittings-mm.obj) · [Engineering calculations](docs/ARC_ENGINEERING.md) · [Clearance data](data/arc/assembly_clearance.csv) |

## 5 · Reproduction and discussion

From the repository root, with Python 3.10+, NumPy, Make and a C++17 compiler available, run

```sh
make test
make local-smoke material-smoke
```

[Full reproduction](docs/REPRODUCE.md) · [Technical guide](docs/METHODS.en.md) · [Data map](docs/DATA.md) · [Independent AI reviews](docs/ARC_REVIEW.md) · [Release](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest)

[Figure sources and statistical definitions](figures/README.md)

If you find a counterexample in the lab, share the flow, position, pitch and yaw in [Issues](https://github.com/xinzhuwang-wxz/tangent-urinal/issues). Cases where the matched flat back consistently wins are especially useful.
