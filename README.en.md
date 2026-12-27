# Tangent Arc · How did that drop reach your shoe?

[中文](README.md) · **English**　|　[Offline lab](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.en.html) · [3D assembly](models/Arc.glb) · [Five A3 sheets](docs/Arc-drawings.en.pdf) · [Reproduce](docs/REPRODUCE.md)

The same arriving jet, the same posture, one sampled direction. On the left a droplet grazes the rounded lip, then hits a shoe. On the right the curved front sends it back into the basin.

![Cutaway replay of a selected return path in Box-E and the one-piece Arc](figures/en/turn.gif)

*Case 09, selected to illustrate the mechanism. The left fixture is the matched flat-back control, Box-E. Both cutaways use enlarged tracers and at most five redirects. [Video](figures/en/turn.mp4) · [Control contacts](data/arc/Box-E.json) · [Arc contacts](data/arc/Arc.json)*

## One continuous shell, two changes

<table>
<tr><td width="50%"><img src="figures/arc-hero.jpg" alt="Arc product rendering"></td><td width="50%"><img src="figures/arc-overhead.jpg" alt="Arc interior"></td></tr>
<tr><td><strong>The back</strong> starts curving forward 635 mm above the floor. Its middle segment leans 25.64° from vertical, directing more of a fast incoming jet along the wall.</td><td><strong>The leading edge</strong> has a taller curved section. Its peak shifts 2.4 mm toward the user. This changes the local tangent for drips that reach the lip.</td></tr>
</table>

The front edge, sides, back and conical floor form **one closed solid**. The wetted surface is continuous. Separate mounts, a rinse bar and a trap serve the mechanical and plumbing interfaces.

## How much does the shape help?

The strictest control, Box-E, shares Arc's width, depth, height, 615 mm lip elevation, 524 mm projection from the wall and drain position. We change only the front edge profile and the shape of the back.

We locked the geometry before testing **360 fresh postures**. Against Box-E, the **body contact index fell 39.5% under nominal ejection and 41.8% under fast ejection**. The corresponding secondary escape indices fell 64.5% and 48.3%.

| Change from the matched Box-E | Nominal | Fast |
|---|---:|---:|
| Whole-body contact index | −39.5% | −41.8% |
| Shoes | −20.5% | −18.4% |
| Clothing including trouser legs | −54.0% | −41.3% |
| Secondary escape index | −64.5% | −48.3% |

These indices weight incoming volume by impact angle, path intersections and retention through later redirects. **All results are simulated. No escaped mass or clothing weight gain was measured.**

![Body scores under both ejection assumptions for all three controls and Arc](figures/en/result.svg)

**Two limits matter.**

- In a separate set of 80 extreme poses and flow conditions, the body index fell by just 23.7% and 23.6% against Box-E. The shoe component fell by 8.7% and 5.5%. A wall cannot recover a terminal drip that misses the opening entirely.
- Give every impact angle the same initial weight and the fast body index rises by 2.5% instead. The ranking depends on how much liquid leaves the surface as well as where the paths go. Angle-dependent release is the most important unresolved input.

[Pose-level records](data/confirm_pose.csv) · [Paired estimates](data/confirm.csv) · [Stress panel](data/arc/stress.csv) · [Acceptance report](docs/ARC_REVIEW.md)

## What counts as a good result?

The fixture must reduce the whole-body score by at least 30% on average in both launch scenarios against each of three controls. The 95% empirical interval for the paired mean difference must stay below zero. **Arc clears all six comparisons.** The controls isolate the effect of depth, lip height and profile. The stress panel shows where performance falls short.

## From a drop to a full-body target

| Scale | Model |
|---|---|
| Person | Two stances, 15 closed components. Shoes, lower legs, upper trousers, shirt, hands and head scored separately |
| Stream | Fixed ellipse and variable outlet, changing flow, aim drift, splitting, interruption and terminal drips |
| Local impact | 2D APIC, a 95% FLIP / 5% PIC cross-check, 3D FLIP and a reduced wetting model |
| Repeated contact | 3D gravity paths against triangles, including the floor, sides, edge and person. Sensitivity up to eleven redirects |
| Engineering | Thickness, intersections, slope, component fits, blocked-drain load, rinse coverage proxies and tooling |

![3D FLIP, three drops striking a film at 30 and 60 degrees](figures/en/impact.gif)

These frames render local free surfaces. The angle is relative to the tangent plane. Reconstructed volume drifts over time and across grids, so the animation illustrates shape. Separate conditional launch laws drive the fixture-scale simulation. [3D diagnostics](render/README.md) · [Pulse comparison](figures/en/pulses.gif) · [Material effects](material/material-en.svg)

**Try it yourself.** Download [lab.en.html](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.en.html) and open it in a WebGL browser. Vary flow, depth, outlet height, pitch and yaw across four shapes. In **Body replay** choose case 09 and switch between Arc and Box-E. The 21 cases were selected for body contact with the Box-E control. Their hit count is not an estimate of real-world incidence.

## Can it be built?

![One shell and its installation, rinse and drain components](figures/arc-assembly.gif)

The shell spans **452 × 475 × 801 mm**. The 230,328-triangle mesh has a minimum inner-to-outer gap of about 9.92 mm. A 13.5% radial floor slope leads to a 50 mm throat. The 48-part assembly was checked across 1,128 part pairs.

The proposed first article uses large-format ASA printing, removable supports and a sealed, leveled surface with stainless steel supports and rinse hardware. A ceramic process would need tooling that clears the 124.8 mm undercut. In the 360 static poses, minimum clearance was 16.19 mm. Moving everyone 20 mm closer resulted in three contacts. These are prototype drawings. Dynamic clearances, anchors, seals, wear and actual splash performance remain unverified.

| Purpose | Files |
|---|---|
| View the assembly | [Exploded view](figures/en/arc-exploded.png) · [Five A3 drawings](docs/Arc-drawings.en.pdf) · [Parts](models/parts.csv) |
| Orbit or edit | [GLB](models/Arc.glb) · [Blender](models/Arc.blend) · [Clothed target](models/standing-mm.obj) |
| Rebuild the geometry | [Parameters](src/arc.py) · [Liner STL](models/Arc-mm.stl) · [Plan DXF](models/Arc-plan-mm.dxf) · [Front edge](models/Arc-crown.csv) · [Back profile](models/Arc-back.csv) |
| Check the interfaces | [Fittings OBJ](models/fittings-mm.obj) · [Engineering calculations](docs/ARC_ENGINEERING.md) · [Clearance data](data/arc/assembly_clearance.csv) |

## Reproduce and discuss

From the repository root, with Python 3.10+, NumPy, Make and a C++17 compiler available, run

```sh
make test
make local-smoke material-smoke
```

[Full reproduction](docs/REPRODUCE.md) · [Technical guide](docs/METHODS.en.md) · [Data map](docs/DATA.md) · [Independent AI reviews](docs/ARC_REVIEW.md) · [Release](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest)

**When do your shoes get wet?** If you find a counterexample in the lab, share the flow, position, pitch and yaw in [Issues](https://github.com/xinzhuwang-wxz/tangent-urinal/issues). Cases where the matched flat back consistently wins are especially useful.
