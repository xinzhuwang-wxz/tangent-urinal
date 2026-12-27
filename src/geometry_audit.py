"""Check the two-level Arc mesh without invoking the trajectory solver."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import subprocess

import numpy as np

from shape import Plan, mesh, metrics

from arc import ARC as PLAN
REFINE = 2
BINARY = Path(__file__).resolve().parents[1] / "build" / "geometry_audit"


def sinks(v, f, tag):
    """Every wet vertex must have a strictly downhill edge or meet the drain."""
    wet = f[np.isin(tag, (1, 2, 3))]
    a = wet.ravel()
    b = np.roll(wet, -1, axis=1).ravel()
    dz = v[b, 2] - v[a, 2]
    lower = np.zeros(len(v), dtype=bool)
    lower[a[dz < -1e-8]] = True
    lower[b[dz > 1e-8]] = True
    drain = np.zeros(len(v), dtype=bool)
    drain[f[tag == 5].ravel()] = True
    return int(np.count_nonzero(~(lower | drain)[np.unique(a)]))


def surface_checks(v, f, tag):
    header = np.array([len(v), len(f)], dtype=np.int32)
    records = np.column_stack((f, tag)).astype(np.int32)
    data = header.tobytes() + v.astype(np.float64, copy=False).tobytes() + records.tobytes()
    try:
        lines = subprocess.check_output([str(BINARY)], input=data).decode("ascii").splitlines()
    except FileNotFoundError as exc:
        raise SystemExit("Compile src/geometry_audit.cpp to build/geometry_audit first.") from exc
    tested, contacts = map(int, lines[0].split())
    gaps = {}
    for index, name in enumerate(("wall", "floor", "fillet"), start=1):
        value, inner, outer = lines[index].split()
        gaps[name] = {"mm": float(value), "faces": [int(inner), int(outer)]}
    return {"pairs_tested": tested, "contacts": contacts, "min_separation": gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--float32", action="store_true",
                        help="Round XYZ to float32 before double-precision geometry checks.")
    parser.add_argument("--arc",action="store_true",help="Audit the final Arc shell.")
    args = parser.parse_args()
    from arc import ARC
    plan=ARC if args.arc else PLAN
    v, f, tag = mesh(plan, refine=REFINE)
    if args.float32:
        v = v.astype(np.float32).astype(np.float64)
    if not np.isfinite(v).all() or set(np.unique(tag)) != set(range(1, 7)):
        raise SystemExit("Invalid coordinates or missing surface regions.")
    result = {
        "plan": asdict(plan),
        "refine": REFINE,
        "coordinates": "float32" if args.float32 else "float64",
        "mesh": metrics(v, f),
        "off_drain_sinks": sinks(v, f, tag),
        **surface_checks(v, f, tag),
    }
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["contacts"] or result["off_drain_sinks"]:
        raise SystemExit(1)
    if any(gap["mm"] <= 0 for gap in result["min_separation"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
