"""Build the local solver, reproduce the parameter sweep, or audit its CSV."""

import argparse
import csv
import math
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ANGLES = (20, 30, 60, 90)
GROUPS = (
    ("base", 20, 0.2, 0.35, "fixed"),
    ("base", 40, 0.2, 0.35, "fixed"),
    ("base", 60, 0.2, 0.35, "fixed"),
    ("base", 80, 0.2, 0.35, "fixed"),
    ("half_step", 40, 0.2, 0.175, "fixed"),
    ("thin", 40, 0.1, 0.35, "fixed"),
    ("thick", 40, 0.3, 0.35, "fixed"),
    ("normal", 40, 0.2, 0.35, "normal"),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(data, groups=GROUPS):
    rows = list(csv.DictReader(data.splitlines()))
    expected = [(g, a) for g in groups for a in ANGLES]
    require(len(rows) == len(expected), "missing or extra cases")
    result = {}
    for row, ((name, n, h, cfl, window), angle) in zip(rows, expected):
        key = name, n, angle
        require(row.pop("series") == name, f"{key}: wrong series")
        r = {k: float(v) for k, v in row.items()}
        require(all(map(math.isfinite, r.values())), f"{key}: nonfinite value")
        require((r["cells_D"], r["deg"], r["h_D"], r["cfl"]) == (n, angle, h, cfl),
                f"{key}: incorrect case")
        t = 1.5 if window == "fixed" else 1 / math.sin(math.radians(angle))
        require(abs(r["t_U_D"] - t) < 1e-8, f"{key}: wrong end time")
        require(r["final_N"] == r["drop_N"] + r["film_N"] and
                r["film_N"] == round(20 * n * n * h * 4) and
                abs(r["drop_N"] / n**2 - math.pi) < 0.03, f"{key}: marker mass")
        require(r["max_mass_error"] < 1e-9 and r["max_px_error"] < 1e-8 and
                r["max_div_cell"] < 1e-7, f"{key}: conservation or projection")
        require(0 < r["end_KE_ratio"] <= r["peak_KE_ratio"] <= 1.000001 and
                0 < r["max_cfl"] <= cfl + 1e-8, f"{key}: energy or timestep")
        require(r["edge_speed"] < 1e-5 and r["max_y_D"] < 6 - 2/n,
                f"{key}: flow too close to a domain boundary")
        for level in ("25", "50"):
            count = r["N" + level]
            require(0 <= r["film_N" + level] <= count <= r["final_N"] and
                    abs(r["M" + level] - count/r["drop_N"]) < 1e-8, f"{key}: mass at {level}")
            e, left = r["E" + level], r["reverse_E" + level]
            require(0 <= left <= e, f"{key}: energy at {level}")
            if angle == 90:
                require(abs(e - 2*left) < 1e-4, f"{key}: lost normal-impact symmetry")
        result[key] = r
    return result


def summarize(rows, groups=GROUPS):
    print(f"{len(rows)} cases passed conservation, boundary, and symmetry checks")
    for metric in ("max_mass_error", "max_px_error", "max_div_cell", "edge_speed"):
        print(f"  {metric} <= {max(r[metric] for r in rows.values()):.4g}")
    print("Shallow pair below steep pair (strict separation across angles)")
    for metric in ("E25", "E50", "M25", "M50"):
        misses = []
        for name, n, *_ in groups:
            vals = [rows[name, n, a][metric] for a in ANGLES]
            if max(vals[:2]) >= min(vals[2:]):
                misses.append(f"{name}/{n}")
        print(f"  {metric}: {len(groups)-len(misses)} of {len(groups)}. Exceptions: "
              + (", ".join(misses) if misses else "none"))


def call(*args):
    return subprocess.run(args, text=True, check=True, stdout=subprocess.PIPE).stdout


def build(tmp):
    exe = tmp / "impact"
    call(os.environ.get("CXX", "c++"), "-std=c++17", "-O3", "-ffp-contract=off",
         "-Wall", "-Wextra", "-Wpedantic", HERE / "impact.cpp", "-o", exe)
    call(exe, "--test")
    return exe


def solve(tmp, exe, item):
    (name, n, depth, cfl, mode), a = item
    extra = [tmp / f"{a}.snap"] if name == "base" and n == 80 else []
    result = call(exe, str(n), str(a), str(depth), str(cfl), mode, *extra)
    print(f"  {name} N={n} angle={a} done", flush=True)
    return name + "," + result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="audit committed data only")
    mode.add_argument("--smoke", action="store_true", help="translation and four coarse impacts")
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    target = HERE / "results.csv"
    if args.check:
        summarize(parse(target.read_text(encoding="utf-8")))
        return
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tmp = Path(folder)
        exe = build(tmp)
        groups = GROUPS[:1] if args.smoke else GROUPS
        order = [(g, a) for g in groups for a in ANGLES]
        # Longest cases first. Save rows in canonical order independent of scheduling.
        work = sorted(order, key=lambda job: -job[0][1])
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            tasks = {item: pool.submit(solve, tmp, exe, item) for item in work}
            data = "series," + call(exe) + "".join(tasks[item].result() for item in order)
        rows = parse(data, groups)
        summarize(rows, groups)
        if args.smoke:
            saved = parse(target.read_text(encoding="utf-8"))
            for key, row in rows.items():
                for metric in ("M25", "M50", "E25", "E50"):
                    require(abs(row[metric] - saved[key][metric]) < 0.005,
                            f"{key}: {metric} shifted by more than 0.005")
            return
        from figure import render
        svg = render(rows, tmp)
        target.write_text(data, encoding="utf-8")
        (HERE / "impact.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
