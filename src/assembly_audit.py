"""Check Arc component contacts, gasket fit and clothed-body clearances in mm."""
import argparse
import csv
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np

from assembly import parts
from body import LABELS, Pose, person
from body_audit import BINARY, pack
from arc import ARC as FINAL
from shape import mesh

PADS = ("B7L0", "B7L1", "B7R0", "B7R1", "C1")


def required_contacts():
    """Mating faces of the installed geometry, independent of triangle count."""
    pairs = set()
    def link(a, *others):
        for b in others:
            pairs.add(tuple(sorted((a, b))))

    for s in ("L", "R"):
        link("A", "B5"+s)
        link("B1"+s, "B2"+s, "B3"+s, *("B9"+s+str(i) for i in range(4)))
        link("B2"+s, "B6"+s+"0", "B6"+s+"1", "B8"+s)
        link("B3"+s, "B4"+s)
        link("B4"+s, "B5"+s)
        for suffix in ("0", "1"):
            link("B6"+s+suffix, "B7"+s+suffix)
        link("D5"+s, "D1", "D2", "D3", "D4")
        link("D6"+s, "D4", "D7"+s)
        link("D7"+s, "D9"+s+"0", "D9"+s+"1")
    link("A", *PADS)
    link("C1", "C2")
    link("C2", "C3", "C4")
    link("C3", "C4")
    link("D1", "D3", "D4")
    link("D2", "D3", "D4")
    link("D4", "D8")
    return pairs


def check_part(name, v, f):
    a = f.ravel()
    b = np.roll(f, -1, axis=1).ravel()
    key = a*len(v)+b
    if len(np.unique(key)) != len(key) or not np.array_equal(np.sort(key), np.sort(b*len(v)+a)):
        raise ValueError(f"Open or misoriented edges on {name}")
    p = v[f]
    n = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
    if not np.isfinite(p).all() or np.min(np.linalg.norm(n, axis=1)) < 1e-9 or np.sum(p[:, 0]*n) <= 0:
        raise ValueError(f"Invalid oriented surface on {name}")


def contains(a, b):
    """For disjoint connected surfaces only, detect a fully buried part by solid angle."""
    v, f = a
    w, _ = b
    if (w.min(0)<v.min(0)).any() or (w.max(0)>v.max(0)).any():
        return False
    d = v[f] - w[0]
    p, q, r = (d/np.linalg.norm(d, axis=2, keepdims=True)).transpose(1,0,2)
    num = np.sum(p*np.cross(q, r), axis=1)
    den = 1+np.sum(p*q+q*r+r*p, axis=1)
    return abs(np.arctan2(num, den).sum()) > np.pi


def pair_checks(objects):
    names = list(objects)
    frames = [np.array([len(objects)], dtype=np.int32).tobytes()]
    for name, (v, f) in objects.items():
        check_part(name, v, f)
        frames.append(pack(v, f, np.ones(len(f))))
    raw = subprocess.check_output([str(BINARY), "--assembly"], input=b"".join(frames))
    rows, actual = [], set()
    for line in raw.decode("ascii").splitlines():
        i, j, gap, touch, cross = line.split()
        a, b = names[int(i)], names[int(j)]
        gap, touch, cross = float(gap), int(touch), int(cross)
        if i == j:
            if touch:
                raise ValueError(f"Non-adjacent self-contact on {a}")
            continue
        pair = tuple(sorted((a, b)))
        if touch:
            actual.add(pair)
        elif contains(objects[a], objects[b]) or contains(objects[b], objects[a]):
            raise ValueError(f"One part is enclosed by the other: {pair}")
        if cross and not (a=="A" and b in PADS):
            raise ValueError(f"Unexpected transverse intersection: {pair}")
        rows.append(dict(a=a, b=b, gap_mm=gap, touching_face_pairs=touch,
                         crossing_face_pairs=cross))
    if len(rows) != len(names)*(len(names)-1)//2:
        raise ValueError("Incomplete pair report.")
    expected = required_contacts()
    if actual != expected:
        raise ValueError(f"Missing contacts {expected-actual}, extra contacts {actual-expected}")
    return rows


def planes(v, f, sign):
    """Triangles with the selected z normal, projected into xy with z = gradient.xy + offset."""
    p = v[f]
    n = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
    mask = n[:, 2]*sign > 1e-9
    p, n = p[mask], n[mask]
    gradient = -n[:, :2]/n[:, 2, None]
    offset = p[:, 0, 2] - np.sum(gradient*p[:, 0, :2], axis=1)
    return p[:, :, :2], gradient, offset


def clip_to_triangle(p, triangle):
    """Clip a convex polygon by three oriented half-planes."""
    for s, e in zip(triangle, np.roll(triangle, -1, axis=0)):
        x, y = e-s
        d = x*(p[:, 1]-s[1])-y*(p[:, 0]-s[0])
        if d.min() >= -1e-9:
            continue
        if d.max() < -1e-9:
            return None
        clipped = []
        for k in range(len(p)):
            j = (k+1)%len(p)
            if d[k] >= -1e-9:
                clipped.append(p[k])
            if (d[k] >= -1e-9) != (d[j] >= -1e-9):
                clipped.append(p[k]+(p[j]-p[k])*d[k]/(d[k]-d[j]))
        if len(clipped) < 3:
            return None
        p = np.array(clipped)
    return p


def pad_deviation(pad, underside):
    """Extrema of z_pad - z_liner over every projected triangle intersection."""
    a, da, ca = planes(*pad, 1)
    b, db, cb = underside
    b0, b1 = b.min(1), b.max(1)
    keep = ((b0<a.max((0,1))+1e-8) & (b1>a.min((0,1))-1e-8)).all(1)
    b, db, cb, b0, b1 = (q[keep] for q in (b,db,cb,b0,b1))
    low, high, area = np.inf, -np.inf, 0.
    for i, triangle in enumerate(a):
        intersect = ((b0<triangle.max(0)+1e-8) & (b1>triangle.min(0)-1e-8)).all(1)
        for j in np.flatnonzero(intersect):
            p = clip_to_triangle(b[j], triangle)
            if p is None:
                continue
            x, y = p.T
            area += .5*abs(x@np.roll(y,-1)-y@np.roll(x,-1))
            diff = p@(da[i]-db[j])+ca[i]-cb[j]
            low, high = min(low,diff.min()), max(high,diff.max())
    x, y = a[:, :, 0], a[:, :, 1]
    projected = .5*np.abs((x*np.roll(y,-1,axis=1)-y*np.roll(x,-1,axis=1)).sum(1)).sum()
    if not np.isclose(area,projected,rtol=1e-7):
        raise ValueError("Pad footprint does not fully match the underside projection.")
    return {"min_mm": round(float(low), 8), "max_mm": round(float(high), 8)}


def body_clearances(objects):
    poses = [Pose(*q) for q in product((794,864,933), (-90,-25,20), (-60,0,60), (0,1))]
    frames = [np.array([len(poses)], dtype=np.int32).tobytes()]
    frames.extend(pack(*person(p, 32)) for p in poses)
    batch = b"".join(frames)
    rows, minima = [], {}
    for region in "BCD":
        vertices, faces, count = [], [], 0
        for name, (v, f) in objects.items():
            if name.startswith(region):
                vertices.append(v)
                faces.append(f+count)
                count += len(v)
        v, f = np.vstack(vertices), np.vstack(faces)
        raw = subprocess.check_output([str(BINARY), "--body"],
                                      input=pack(v, f, np.ones(len(f)))+batch)
        gaps = np.fromstring(raw.decode("ascii"), sep=" ").reshape(len(poses), 6)
        if not np.isfinite(gaps).all() or gaps.min()<=0:
            raise ValueError(f"Body intersects group {region}")
        minima[region] = {LABELS[i+10]: round(float(gaps[:,i].min()),6) for i in range(6)}
        for p, row in zip(poses, gaps):
            rows.append(dict(group=region, **asdict(p),
                             **{LABELS[i+10]+"_mm": round(float(row[i]),6) for i in range(6)}))
    return rows, minima


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Write JSON and two CSV files in this directory.")
    parser.add_argument("--arc",action="store_true",help="Audit the final Arc shell.")
    args = parser.parse_args()
    from arc import ARC
    plan=ARC if args.arc else FINAL
    v, f, t = mesh(plan, 2)
    objects = {"A": (v, f)}
    for code, _, _, vv, ff in parts():
        if code in objects:
            raise ValueError(f"Duplicated part ID {code}")
        objects[code] = vv, ff
    pairs = pair_checks(objects)
    underside = planes(v, f[t==6], -1)
    pad_fit = {code: pad_deviation(objects[code], underside) for code in PADS}
    body_rows, gaps = body_clearances(objects)
    summary = dict(plan=plan.name, liner_refine=2, parts_including_liner=len(objects),
                   part_pairs=len(pairs), mating_pairs=sum(q["touching_face_pairs"]>0 for q in pairs),
                   elastic_crossings=sum(q["crossing_face_pairs"]>0 for q in pairs),
                   pad_z_delta=pad_fit, body_poses=54, ring_points=32, clearance_mm=gaps)
    result = json.dumps(summary, indent=2, allow_nan=False)+"\n"
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        write_table(args.out / "assembly_pairs.csv", pairs)
        write_table(args.out / "assembly_body.csv", body_rows)
        (args.out / "assembly_audit.json").write_text(result, encoding="utf8")
    print(result, end="")


if __name__ == "__main__":
    main()
