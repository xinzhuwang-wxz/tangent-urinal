# 复算与复现 / Reproduce the study

## 只看结果 / Explore offline

Download [中文](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.html) or [English](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.en.html). Save the HTML file locally and open it in a modern WebGL browser. Each copy contains its own models and traces. No server, credentials or network requests are needed.

## 从仓库根目录运行 / Run at repository root

Core runs use Python 3.10 or later with NumPy, a C++17 compiler and Make on macOS or Linux. The reference run used Python 3.14, NumPy 2.4.1, Apple Clang and arm64. Commands use existing tools without an installer or dependency download. To select another interpreter or compiler set PYTHON and CXX when calling Make. A clean run can take several minutes.

```sh
make test
make local-smoke material-smoke
```

- `make test` rebuilds two ray solvers, the multipath solver and geometric checks. It checks the archived APIC, material and panel results, actual STL readback, GLB node count, assembly, contact paths, mirror symmetry and an analytic impact.
- `make local-smoke material-smoke` executes small solver regressions. The full local solvers run separately.
- `make check` reads the archived results, checks the shell and verifies local links.
- Run these commands before changing any design constants. Some tests intentionally pin the reference shape, counts and named examples.

## Recompute / 重新计算

Use a clean copy. The following commands overwrite the corresponding tables, figures and models. Arc has a single continuous wetted shell. The other meshes are independent controls.

```sh
make study
make probes
make geometry
make assets
make local-full
make material-full
make test
```

- **study** runs the locked 360-pose study, checks all six primary criteria, evaluates the 80-pose stress set and writes the 21 matched replays. The script exits with code 2 if a reduction is below 30% or if a paired upper interval reaches zero.
- **probes** covers the additional drag, mesh, sensitivity, repeated-impact, dribble and exterior runoff cases. Use the current confirm_pose.csv, which is checked into this repository.
- **geometry** writes the STL-derived dimensions, component interfaces, body clearance, static load and rinse-flow checks for Arc.
- **assets** requires librsvg for the PNG and PDF export of scientific figures. It compiles the local particle snapshot writer and exports both offline HTML files, regenerated plots, the STL, OBJ, DXF and print layouts. See [Figure data](../figures/README.md) for the plotted quantities. Print build/drawings.html and build/drawings.en.html to PDF in a browser, A3 landscape, zero margins, 100% scale, backgrounds on.
- **local-full** runs APIC and the mixed transfer comparison. **material-full** recalculates the small-degree-of-freedom material study. The separate [Blender and media instructions](../render/README.md) cover 3D FLIP, GLB, .blend, Cycles views and animations.
- On a different CPU or compiler, small differences near grazing contacts and local particle crossing thresholds are expected. Check numerical tolerances and grouped results.

**中文说明**　默认测试直接核验归档数据与模型。完整重算按上述顺序运行，使用已有 Python、NumPy、Make 和 C++17 编译器。四款模型共用坐标系，变更参数后要重新核查接触、支架、布水和人体间隙。三维 FLIP 场景和渲染需要单独运行 Blender，交互页无需安装软件。

[Parameters](../src/arc.py) · [Data map](DATA.md) · [Methods](METHODS.en.md) · [工程核验](ARC_ENGINEERING.md)
