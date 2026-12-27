"""Rebuild and verify the dry-wall drop-shape sensitivity study."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
ANGLES = (20, 30, 60, 90)
WATER = (998, 1.002, 72.8)
LIQUIDS = {
    "warm": (1015, 0.842, 59),
    "sigma67": (1015, 0.842, 67),
    "mu1086": (1015, 1.086, 59),
    "cool": (1015, 1.086, 67),
    "water": WATER,
}


def plate_speed(d_mm, weber):
    return math.sqrt(weber*WATER[2]/(WATER[0]*d_mm))


U_REF = plate_speed(4.4, 340)


def wedge(theta, decades):
    """One-phase creeping wedge with an explicit log-scale sensitivity."""
    t = math.radians(theta)
    return 2*math.sin(t)**2/(t-math.sin(t)*math.cos(t))*decades*math.log(10)


@dataclass(frozen=True)
class Case:
    group: str = "main"
    name: str = "warm60"
    alpha: int = 30
    d: float = 4.4
    speed: float = U_REF
    theta: int = 60
    fluid: str = "warm"
    tilt: int = 90
    gravity: float = 9.81
    drag: float = 1
    decades: float = 3
    fixed_line_angle: int = 0
    seed: float = 0.10
    order: int = 48
    tolerance: float = 1e-9
    ms: float = 120
    init: str = "impact"
    closure: str = "base"
    inviscid: bool = False

    @property
    def key(self):
        return self.name, self.alpha

    def arguments(self):
        rho, mu, sigma = LIQUIDS[self.fluid]
        line = wedge(self.fixed_line_angle or self.theta, self.decades)
        return (self.d, self.speed, self.alpha, self.theta, rho, 0 if self.inviscid else mu,
                sigma, self.tilt, self.gravity, self.drag, line, self.seed, self.order,
                self.tolerance, self.ms, self.init, self.closure)


def cases():
    out = []

    def add(group, name, angles=ANGLES, **kw):
        out.extend(Case(group, name, a, **kw) for a in angles)

    for fluid in LIQUIDS:
        for theta in (36, 60, 90):
            add("main", f"{fluid}{theta}", fluid=fluid, theta=theta)
            add("ellipse", f"ell_{fluid}{theta}", fluid=fluid, theta=theta, closure="ellipse")
    # Other water-plate input pairs. The measured We is an input, never an output fit.
    for d, we in ((5.4, 370), (5.9, 450), (7.2, 580), (5.5, 1400)):
        add("water_plate", f"plate{we}", fluid="water", d=d, speed=plate_speed(d, we))
    for d, speed, name in ((2.0, 0.35, "slow"), (2.0, 0.75, "small"),
                           (2.0, 1.5, "small_fast"), (4.4, 3.2, "fast"),
                           (7.2, 3.2, "large_fast")):
        add("speed", name, d=d, speed=speed)
    for name, overrides in (
            ("wall_half", dict(drag=0.5)), ("wall_double", dict(drag=2)),
            ("line_none", dict(decades=0)), ("line_2", dict(decades=2)),
            ("line_4", dict(decades=4)), ("tilt_horizontal", dict(tilt=0)),
            ("tilt_60", dict(tilt=60)), ("gravity_off", dict(gravity=0)),
            ("seed_05", dict(seed=0.05)), ("seed_20", dict(seed=0.2))):
        add("sensitivity", name, **overrides)
    for theta in (36, 60, 90):
        add("sensitivity", f"film{theta}", theta=theta, closure="film")
        add("sensitivity", f"axis{theta}", theta=theta, closure="axis")
        if theta != 60:
            add("sensitivity", f"same_line{theta}", theta=theta, fixed_line_angle=60)
    for theta in (32, 40, 50, 70):
        add("sensitivity", f"wetting{theta}", theta=theta)
    # Hold both dimensional incident normal speed and the wall friction coefficient.
    # The 30-degree cases deliberately repeat the main and axis controls.
    for a in ANGLES:
        u = 0.5*U_REF/math.sin(math.radians(a))
        for mode in ("base", "axis"):
            add("matched", "matched_"+mode, (a,), speed=u, drag=math.sqrt(U_REF/u), closure=mode)
    for order in (16, 24, 32, 64, 96):
        add("quadrature", f"order{order}", order=order)
    for tol in (1e-6, 1e-7, 1e-8, 2e-10):
        add("timestep", f"tol{tol:g}", tolerance=tol)
    for theta in (36, 90):
        add("quadrature", f"order96_theta{theta}", theta=theta, order=96)
    for theta in (36, 60, 90):
        add("quadrature", f"order96_ellipse{theta}", theta=theta, order=96, closure="ellipse")
    add("quadrature", "order96_plate1400", d=5.5, speed=plate_speed(5.5, 1400),
        fluid="water", order=96)
    for theta in (36, 60, 90):
        add("limit", f"static{theta}", (90,), theta=theta, gravity=0, ms=120, init="equilibrium")
        add("limit", f"relax{theta}", (90,), theta=theta, gravity=0, ms=1500,
            order=20, tolerance=1e-7, init="perturb")
    add("limit", "conservative", (90,), gravity=0, inviscid=True, init="perturb", ms=250)
    add("limit", "conservative_ell", (90,), gravity=0, inviscid=True,
        init="perturb", ms=250, closure="ellipse")
    add("limit", "relax_ell", (90,), gravity=0, ms=1500, order=20,
        tolerance=1e-7, init="perturb", closure="ellipse")
    add("limit", "normal_ell", (90,), gravity=0, closure="ellipse")
    if len(set(c.key for c in out)) != len(out):
        raise ValueError("duplicate case keys")
    return out


CASES = cases()
TRACES = {("warm60", a) for a in ANGLES} | {("warm36", a) for a in (30, 60)} | {
    ("small", 30), ("small", 60), ("axis60", 20), ("film60", 20)} | {
    ("ell_warm60", a) for a in ANGLES}


def check(ok, what):
    if not ok:
        raise ValueError(what)


def execute(*args):
    return subprocess.run([str(a) for a in args], text=True, check=True,
                          stdout=subprocess.PIPE, cwd=ROOT).stdout


def compile_one(folder, name):
    target = folder / name
    compiler = os.environ.get("CXX", "c++")
    execute(compiler, "-std=c++17", "-O3", "-ffp-contract=off", "-Wall", "-Wextra",
            "-Wpedantic", ROOT / f"{name}.cpp", "-o", target)
    return target


def simulate(exe, c, save_trace=True):
    trace = []
    if save_trace and c.key in TRACES:
        trace = [exe.parent / f"{c.name}_{c.alpha}.csv"]
    return (f"{c.group},{c.name},{c.fluid},{c.decades},{c.fixed_line_angle},"
            + execute(exe, *c.arguments(), *trace))


def trajectories(folder):
    lines = []
    for name, alpha in sorted(TRACES):
        raw = (folder / f"{name}_{alpha}.csv").read_text(encoding="ascii").splitlines()
        if not lines:
            lines.append("case,angle_deg," + raw[0])
        records = raw[1:]
        keep = {round((len(records)-1)*i/240) for i in range(241)}
        for column in (1, 6, 7):
            keep.add(max(range(len(records)), key=lambda i: float(records[i].split(",")[column])))
        lines.extend(f"{name},{alpha},"+records[i] for i in sorted(keep))
    return "\n".join(lines)+"\n"


def validate(data, mesh, traces, jobs=CASES):
    raw = list(csv.DictReader(data.splitlines()))
    check(len(raw) == len(jobs), "case count")
    results = {}
    for r, c in zip(raw, jobs):
        metric = {k: float(v) for k, v in r.items()
                  if k not in ("group", "fluid", "case", "closure", "init")}
        key = c.key
        check((r["case"], metric["angle_deg"]) == key and r["group"] == c.group and
              r["init"] == c.init and r["closure"] == c.closure, "row labels")
        for source, expected in zip(("D_mm", "U_m_s", "angle_deg", "theta_deg", "rho",
                                     "mu_mPa_s", "sigma_mN_m", "tilt_deg", "g", "drag",
                                     "line_mu", "a0_R", "order", "tolerance", "window_ms"),
                                    c.arguments()[:15]):
            check(math.isclose(metric[source], expected, rel_tol=1e-10, abs_tol=1e-13),
                  f"{key} input drift in {source}")
        check(all(math.isfinite(v) or (c.inviscid and k == "Re_D" and v==math.inf)
                  for k, v in metric.items()), f"{key} nonfinite data")
        check(abs(metric["theta_eq_deg"]-c.theta)<1e-8, f"{key} Young equilibrium")
        check(metric["volume_error"]<1e-11 and metric["kinematic_error"]<1e-10, f"{key} volume")
        check(metric["balance_error"]<max(1e-6, 100*c.tolerance), f"{key} energy balance")
        check(min(metric[k] for k in ("loss_bulk", "loss_wall", "loss_line")) >= -1e-12,
              f"{key} negative dissipation")
        if c.init == "impact":
            check(0.95 < metric["projection_ratio"] <= 1+1e-10, f"{key} initial projection")
            check(0 <= metric["K_early"] <= metric["K_up"] and
                  0 <= metric["K_first"] <= metric["K_up"] and
                  metric["max_axis_ratio"] >= 1, f"{key} peak consistency")
            check(metric["time_ms"] > 0 and (metric["patch_limit"]==1 or
                  abs(metric["time_ms"]-c.ms)<1e-6), f"{key} integration stopped")
        if c.init == "equilibrium":
            check(metric["shape_change"]<1e-10, f"{key} static drift")
        if c.name.startswith("relax"):
            check(abs(metric["final_theta_base_deg"]-c.theta) < 0.03 and
                  abs(metric["final_s_R"]) < 1e-3 and abs(metric["final_ell"])<1e-3,
                  f"{key} relaxation tolerance")
        if c.inviscid:
            check(sum(metric[k] for k in ("loss_bulk","loss_wall","loss_line")) == 0,
                  "inviscid loss")
        results[key] = metric

    meshdata = list(csv.DictReader(mesh.splitlines()))
    check(len(meshdata) == 40, "mesh sweep count")
    for r in meshdata:
        check(max(float(r[k]) for k in ("gradient_error", "label_error","power_error"))<1e-6,
              "differential tests")
        if int(r["grid"])==256:
            check(max(float(r[k]) for k in ("area_rel_error","volume_rel_error"))<0.0002,
                  "triangulation error")
    if jobs == CASES:
        axis = [results["matched_axis",a]["max_spread_D"] for a in ANGLES]
        check(max(axis)-min(axis)<1e-4, "fixed-normal, translation-invariant control")
        for field in ("max_spread_D","K_up","vn_peak_m_s"):
            check(abs(results["normal_ell",90][field]-results["gravity_off",90][field])<1e-5,
                  f"symmetry control {field}")
            for ref, finer in (("warm60","order96"),("warm60","tol2e-10"),
                               ("ell_warm60","order96_ellipse60"),
                               ("warm36","order96_theta36"),("warm90","order96_theta90"),
                               ("ell_warm36","order96_ellipse36"),("ell_warm90","order96_ellipse90"),
                               ("plate1400","order96_plate1400")):
                for angle in ANGLES:
                    err=abs(results[finer,angle][field]/results[ref,angle][field]-1)
                    check(err<0.005,f"{ref} vs {finer}: {field} convergence at {angle}")
        observed = {}
        for row in csv.DictReader(traces.splitlines()):
            key = row["case"], int(row["angle_deg"])
            t = float(row["ms"])
            check(t>observed.get(key,-1), f"{key} trajectory order")
            observed[key]=t
        check(set(observed)==TRACES, "history labels")
        for key, end in observed.items():
            check(abs(end-results[key]["time_ms"])<1e-7, f"{key} history truncation")
    return results


def summary(rows):
    print(f"{len(rows)} rows passed. Maximum volume and energy residuals "
          f"{max(r['volume_error'] for r in rows.values()):.3g} and "
          f"{max(r['balance_error'] for r in rows.values()):.3g}.")
    for group in ("main","ellipse","water_plate","speed","sensitivity"):
        names = sorted({c.name for c in CASES if c.group==group and c.key in rows})
        if not names:
            continue
        print(f"{group}: {len(names)} sets")
        for field in ("spread_early_D","max_spread_D","max_span_x_D","max_span_y_D",
                      "K_up","K_first","vn_peak_m_s"):
            ok=0
            for name in names:
                y=[rows[name,a][field] for a in ANGLES]
                ok+=int(max(y[:2])<min(y[2:]))
            print(f"  {field}, shallow pair below steep pair: {ok}/{len(names)}")


def main():
    args=argparse.ArgumentParser(description=__doc__)
    mode=args.add_mutually_exclusive_group()
    mode.add_argument("--check",action="store_true")
    mode.add_argument("--smoke",action="store_true")
    args.add_argument("--jobs",type=int,default=1,choices=(1,2,3))
    opt=args.parse_args()
    names=("cases.csv","mesh.csv","trajectories.csv")
    if opt.check:
        from plot import figure
        from xml.etree import ElementTree
        saved=[(ROOT/name).read_text(encoding="ascii") for name in names]
        summary(validate(*saved))
        for locale in ("zh","en"):
            svg=(ROOT/f"material-{locale}.svg").read_text(encoding="utf-8")
            ElementTree.fromstring(svg)
            check(svg==figure(saved[0],locale),f"{locale} figure drift")
        return
    jobs=CASES if not opt.smoke else [c for c in CASES if c.name in
                                     ("warm60","ell_warm60","static60","conservative")]
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        tmp=Path(folder)
        exe=compile_one(tmp,"cap")
        mesh=execute(compile_one(tmp,"verify"))
        header="group,case,fluid,line_decades,line_theta_override,"+execute(exe)
        with ThreadPoolExecutor(max_workers=opt.jobs) as pool:
            tasks=[pool.submit(simulate,exe,c,not opt.smoke) for c in jobs]
            data=header+"".join(t.result() for t in tasks)
        traces=trajectories(tmp) if not opt.smoke else ""
        rows=validate(data,mesh,traces,jobs)
        summary(rows)
        if opt.smoke:
            expected=validate(*[(ROOT/name).read_text(encoding="ascii") for name in names])
            for k,r in rows.items():
                for field in ("max_spread_D","K_up"):
                    check(abs(r[field]-expected[k][field])<0.0001, f"{k} {field} regression")
            return
        for name,payload in zip(names,(data,mesh,traces)):
            (ROOT/name).write_text(payload,encoding="ascii")
        from plot import write_all
        write_all(data)


if __name__=="__main__":
    main()
