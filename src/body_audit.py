"""Standing-person clearance for the design. Uses the geometry audit kernel, independent of jet paths."""
import argparse
import csv
from dataclasses import asdict, fields
import itertools
import json
from pathlib import Path
import subprocess

import numpy as np

from body import LABELS, Pose, person
from shape import Plan, mesh
from arc import ARC as FINAL, BOX

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build" / "geometry_audit"
PARTS = ("left_shoe", "left_shin", "left_thigh", "right_shoe", "right_shin", "right_thigh",
         "pelvis", "torso", "left_hand", "left_sleeve", "right_hand", "right_sleeve",
         "neck", "head", "nose")
REGIONS = (10,11,12,10,11,12,12,13,14,13,14,13,15,15,15)
JOINTS = ((0,1), (1,2), (2,6), (3,4), (4,5), (5,6), (6,7), (7,9), (7,11),
          (7,12), (8,9), (10,11), (12,13), (13,14))


def resolve_plan(name, params):
    if params:
        values = json.loads(params)
        if not isinstance(values, dict):
            raise ValueError("--params expects a JSON object.")
        values.setdefault("name", "custom")
        return Plan(**values)
    from arc import ARC, MATCH
    for current in (FINAL, BOX, ARC, MATCH):
        if current.name == name:
            return current
    raise ValueError("Plan not found in data tables. Use --params for custom geometry.")


def pack(v, f, tags):
    return (np.array([len(v), len(f)], dtype=np.int32).tobytes()
            + v.astype(np.float64, copy=False).tobytes()
            + np.column_stack((f, tags)).astype(np.int32).tobytes())


def components(f, n):
    """Connected parts by vertex indices. Interlocking clothing surfaces stay separate."""
    parent = np.arange(n)
    for a, b, c in f:
        head = min(parent[a], parent[b], parent[c])
        for k in (a, b, c):
            if parent[k] != head:
                parent[parent == parent[k]] = head
    return np.unique(parent, return_inverse=True)[1].ravel()[f[:, 0]]


def check_person(v, f, tags, parts):
    if len(np.unique(parts)) != len(PARTS):
        raise ValueError("Expected 15 closed components.")
    if not np.isfinite(v).all() or v[:, 2].min() != 0:
        raise ValueError("Body must meet, but never cross, the floor.")
    a = f.ravel()
    b = np.roll(f, -1, axis=1).ravel()
    edges = a*len(v)+b
    if len(edges) != len(np.unique(edges)) or not np.array_equal(np.sort(edges), np.sort(b*len(v)+a)):
        raise ValueError("Unpaired or repeated edge.")
    shoes = 0
    for part in np.unique(parts):
        ff = f[parts == part]
        labels = np.unique(tags[parts == part])
        if len(labels) != 1 or labels[0] != REGIONS[part]:
            raise ValueError("Inconsistent region.")
        faces = v[ff]
        normal = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])
        if np.min(np.linalg.norm(normal, axis=1)) <= 1e-9 or np.sum(faces[:, 0]*normal) <= 0:
            raise ValueError("Degenerate or inward-facing part.")
        bottom = np.all(faces[:, :, 2] == 0, axis=1)
        if labels[0] == 10:
            shoes += 1
            if not bottom.any() or (normal[bottom, 2] >= 0).any():
                raise ValueError("A sole is lifted or reversed.")
        elif np.any(faces[:, :, 2] <= 0):
            raise ValueError("A non-shoe part reaches the floor.")
    if shoes != 2:
        raise ValueError("Expected two separate shoes.")


def joint_checks(v, f, parts):
    raw = subprocess.check_output([str(BINARY), "--joints"], input=pack(v, f, parts))
    matrix = np.fromstring(raw.decode("ascii"), sep=" ", dtype=int).reshape(len(PARTS), len(PARTS))
    if np.trace(matrix):
        raise ValueError("Self-intersection inside a body component.")
    pairs = set(zip(*np.nonzero(matrix)))
    missing = set(JOINTS) - pairs
    if missing:
        raise ValueError(f"Required overlaps missing: {sorted(missing)}")
    # The required links form a spanning tree. Also show incidental overlaps.
    def describe(edges):
        return [[PARTS[i], PARTS[j]] for i, j in sorted(edges)]
    return {"required": len(JOINTS), "detected": len(pairs),
            "other_overlaps": describe(pairs - set(JOINTS))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--plan", default=FINAL.name, help="Name of a modeled shell.")
    group.add_argument("--params", help="JSON object of Plan arguments. Omitted fields use Plan defaults.")
    parser.add_argument("--coarse", action="store_true", help="Use the simulation mesh and 24-point rings.")
    parser.add_argument("--csv", type=Path, help="Write the six separations in mm for each pose.")
    args = parser.parse_args()
    if not BINARY.exists() and not BINARY.with_suffix(".exe").exists():
        parser.error("Compile src/geometry_audit.cpp to build/geometry_audit first.")
    try:
        plan = resolve_plan(args.plan, args.params)
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    refine, steps = (1, 24) if args.coarse else (2, 32)
    poses = [Pose(*q) for q in itertools.product((794,864,933), (-90,-25,20), (-60,0,60), (0,1))]
    frames = [pack(*mesh(plan, refine)), np.array([len(poses)], dtype=np.int32).tobytes()]
    templates, links = {}, {}
    for wide in (0, 1):
        v, f, tags = person(Pose(864, 0, 0, wide), steps)
        parts = components(f, len(v))
        check_person(v, f, tags, parts)
        links[wide] = joint_checks(v, f, parts)
        templates[wide] = v, f, tags
    for pose in poses:
        v, f, tags = person(pose, steps)
        base, base_f, base_t = templates[pose.wide]
        # Uniform positive scaling and translation preserve the joint graph and orientation.
        expected = base*(pose.z/864) + [pose.x, pose.y, 0.]
        if not (np.array_equal(f, base_f) and np.array_equal(tags, base_t)
                and np.allclose(v, expected, rtol=0., atol=1e-9)):
            raise ValueError(f"Unexpected change of body shape for {pose}")
        frames.append(pack(v, f, tags))
    raw = subprocess.check_output([str(BINARY), "--body"], input=b"".join(frames))
    gaps = np.fromstring(raw.decode("ascii"), sep=" ").reshape(len(poses), 6)
    if not np.isfinite(gaps).all():
        raise ValueError("Invalid clearance result.")
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["z","y","x","wide"] + [LABELS[k]+"_mm" for k in range(10,16)])
            for pose,row in zip(poses,gaps):
                writer.writerow([pose.z,pose.y,pose.x,pose.wide] + [f"{value:.6f}" for value in row])
    closest = {}
    for code, label in LABELS.items():
        column = gaps[:, code-10]
        index = int(np.argmin(column))
        closest[label] = {"mm": float(column[index]), "pose": asdict(poses[index])}
    report = {"plan": asdict(plan), "refine": refine, "ring_points": steps,
              "poses": len(poses), "body_parts": len(PARTS), "joints_by_wide": links,
              "min_clearance": closest}
    print(json.dumps(report, indent=2, allow_nan=False))
    if gaps.min() <= 0:
        raise SystemExit("At least one standing target touches the liner.")


if __name__ == "__main__":
    main()
