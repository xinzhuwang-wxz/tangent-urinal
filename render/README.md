# Rendering and local 3D FLIP · 渲染与局部三维计算

The English and Chinese figures share the same underlying simulation records. Rendering is optional. The CPU trajectory study runs without Blender. The reference images use Blender 4.5.18 LTS, Cycles, and the built-in liquid solver. Media assembly uses Python, FFmpeg and librsvg. The commands assume a Blender executable available as `blender`. Set TANGENT_METAL=1 only on a compatible Apple GPU. All clips are silent.

## Three different kinds of image

1. **Assembly** · The product views, mesh model and exploded animation read [the shell generator](../src/shape.py) and [fittings](../src/assembly.py). The exploded motion separates components for illustration. It is not a collision-free installation instruction. In the layout shots, the display mannequin is voxel-smoothed and given fabric relief and sole trim. Collision tests always use the underlying closed envelopes.
2. **Trajectories** · [The replay](../figures/en/turn.gif) follows case 09 from [Box-E](../data/arc/Box-E.json) and [Arc](../data/arc/Arc.json). Segment times and contact coordinates reconstruct gravity parabolas, ignoring the 0.01 mm restart offset in the display only. Both cutaways show the same direction index, enlarged and projected into the camera view. The 21 deliberately selected examples come from the fast fan and share the same outlet data. The assembly hardware is shown for context. Body scoring uses the shell, person, wall, ground and drain.
3. **Free surface** · [The moving liquid](../figures/en/impact.gif) comes from a separate 3D FLIP solve. It has no assigned launch fan. Three nominally spherical source regions, diameter 0.64 and center spacing 0.84 in solver coordinates, approach a horizontal film at 30° or 60°. The nominal top of the film is z = 0.30. The 6.8 × 4.2 × 3.8 box has closed boundaries. Gravity, explicit physical diffusion and surface tension are disabled for this early inertia comparison. Initial source speed is 3 scene units per solver time unit. The working grid excludes a boundary band. Initial captured film thickness, drop shape and actual speed can differ from the source prescription. These model units are not the mm and s used by the full-scale trajectory solver.

## 解读三维网格

三维 FLIP 的速度增量比例取 0.95。时间缩放 1.75，场景 60 帧/秒，每帧 2–8 子步。最长边网格数设 96、120、152，名义每滴直径约 9、11、14 格。重建表面使用 2 倍网格、粒子半径系数 1.65，含平滑处理。动画只用 120 格算例前 58 帧，慢放并在末帧暂停。不同入射角的首触时刻不同。透明蓝色是示踪材质。

| Longest edge | 30° top at frame 60 | 60° top at frame 60 | 30° mesh volume drift | 60° mesh volume drift |
|---|---:|---:|---:|---:|
| 96 | 1.461 | 1.614 | +2.3% | +11.0% |
| 120 | 1.188 | 1.535 | +8.1% | +16.8% |
| 152 | 1.506 | 1.733 | +12.3% | +16.5% |

The global maximum includes any remaining incoming or connected liquid. The 60° maximum was higher at frame 60 in every pair. Absolute maxima did not converge monotonically. **Apparent mesh volume drifted by up to about 17% at frame 60** relative to frame 1. This measures the reconstructed surface, not the solver's particle count or the amount of liquid escaping a fixture. The experiment is used only for morphology. Do not infer a physical spray fraction, fabric wetting or a millimeter-scale jet height. See [frame data](../data/flip) and the separate [2D conservation tests](../local/README.md).

## Rebuild from repository root

Use a single sh or bash session for both code blocks. Use a new scratch directory with several GB free. Bake location names are used by the compositor. The root must include the already archived data files. The first pass makes the mesh caches and geometry checks.

```sh
mkdir -p build/frames data/flip
w="$PWD/build/frames"
make build/trace build/paths
python3 src/replay.py
for res in 96 120 152; do
  for a in 30 60; do
    name="q$res-$a"
    last=60
    if [ "$res" = 120 ]; then name="f$a"; last=76; fi
    blender -b --factory-startup -t 4 --python-exit-code 1 -P render/liquid.py -- "$w/$name" "$a" "$res" "$last"
    blender -b "$w/$name/case.blend" -t 4 --python-exit-code 1 -P render/measure.py -- "$PWD/data/flip/$name.csv"
  done
done
```

Next, render the local liquid and mechanical views. The native Blender model uses the 2× shell. The manufacturing STL is the 2× tessellation. The layout and exploded views use 2×. The GLB uses meters, Y-up after Blender export.

```sh
for a in 30 60; do
  blender -b "$w/f$a/case.blend" -t 4 --python-exit-code 1 -P render/studio.py -- "$w/m$a" liquid 720 12 1 59 1
done
for job in 'arc-hero 1560 36' 'arc-overhead 1240 28' 'arc-explode 1500 26' 'slice 1160 24 8' 'arc-slice 1160 24 8' 'arc-portrait 1170 26 3' 'arc-assembly 900 10' 'arc-model 900 8'; do
  set -- $job
  blender -b --factory-startup -t 4 --python-exit-code 1 -P render/studio.py -- "$w" "$@"
done
python3 render/compose.py "$w"
python3 render/english.py "$w"
python3 render/english.py local
python3 render/arc_media.py "$w"
sh render/turntable.sh "$w"
```

The native Arc.blend and Arc.glb are exported into the scratch directory. Copy them to models after inspecting the output. Use a font that supports Chinese text. The English APIC plate reads the saved occupation grids. Blender's surface mesher and renderer can vary with build, GPU and floating-point order. The small sample count on moving scenes, smoothing, enlarged tracers and frozen contact markers are presentation choices.

## Contact map and film

The body plate is computed separately from the 180 narrow-stance blocks of the fast scenario, in the same model and with the same samples as the confirmation panel. Each posture sum is checked against the archive. We translate and scale each first-contact point to the reference height before 5 mm binning. The color range clips at 4 × 10⁻⁶ per cell, and unoccupied cells show the shaded reference body. This is a projection of weights. It cannot predict garment wetting area.

```sh
python3 src/contact_map.py
for job in 'front 720 20' 'orbit 1216 12'; do
  set -- $job
  blender -b --factory-startup -t 4 --python-exit-code 1 -P render/studio.py -- "$w" "$@"
done
make fields
python3 src/figures.py "$w"
python3 render/film.py "$w"
```
