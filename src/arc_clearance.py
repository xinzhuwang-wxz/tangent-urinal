"""Clearance from clothed targets to the full Arc assembly, using millimetres."""
import argparse
import csv
from dataclasses import asdict, replace
import itertools
from pathlib import Path
import subprocess

import numpy as np

from arc import ARC
from arc_stress import stress_poses
from assembly import parts
from body import LABELS, Pose, person
from body_audit import BINARY, pack
from locked import poses as confirmation_poses
from shape import mesh

ROOT = Path(__file__).resolve().parents[1]


def assembly():
    v,f,_ = mesh(ARC,2)
    vertices,faces,count = [v],[f],len(v)
    for _,_,_,points,indices in parts():
        vertices.append(points)
        faces.append(indices+count)
        count += len(points)
    if len(vertices)!=48:
        raise ValueError("Expected the Arc shell and 47 pieces of hardware.")
    return pack(np.vstack(vertices),np.vstack(faces),np.ones(sum(map(len,faces))))


def clearance(model, panel):
    result = []
    for i in range(0,len(panel),80):
        batch = panel[i:i+80]
        block = np.array([len(batch)],dtype=np.int32).tobytes()
        block += b"".join(pack(*person(pose,32)) for pose in batch)
        raw = subprocess.check_output([str(BINARY),"--body"], input=model+block)
        result.append(np.fromstring(raw.decode("ascii"),sep=" ").reshape(len(batch),6))
    gaps = np.vstack(result)
    if not np.isfinite(gaps).all() or (gaps<0).any():
        raise ValueError("Bad geometry result.")
    return gaps


def archived_check(path, panel):
    if not path.is_file():
        return
    with path.open(encoding="utf8",newline="") as stream:
        archived = [Pose(*[int(r[k]) for k in ("z","y","x","wide")])
                    for r in csv.DictReader(stream) if r["plan"]=="Arc" and int(r["fast"])==0]
    if archived!=panel:
        raise ValueError(f"Poses differ from {path.name}")


def audit():
    model = assembly()
    base = [Pose(*q) for q in itertools.product((794,864,933),(-90,-25,20),(-60,0,60),(0,1))]
    trials = {"reference":base, "confirmation":confirmation_poses(), "stress":stress_poses()}
    archived_check(ROOT/"data"/"confirm_pose.csv", trials["confirmation"])
    archived_check(ROOT/"data"/"arc"/"stress_pose.csv", trials["stress"])
    detail, summary = [],[]
    for name,panel in trials.items():
        gaps = clearance(model,panel)
        if gaps.min()<=0:
            raise ValueError(f"Body interference at initial positions in {name}.")
        for i,(pose,q) in enumerate(zip(panel,gaps)):
            detail.append(dict(panel=name,pose=i,**asdict(pose),
                               **{LABELS[k+10]+"_mm":round(float(x),6) for k,x in enumerate(q)}))

        # Rigid translation by dy changes every distance by at most dy.
        # An initial distance above min + 2*dy can neither hit nor become the minimum.
        d0 = gaps.min(1)
        for dy in (0,10,15,20,30):
            if dy==0:
                ids,trial = np.arange(len(panel)),gaps
            else:
                ids = np.flatnonzero(d0<=d0.min()+2*dy+1e-6)
                moved = [replace(panel[i],y=panel[i].y+dy) for i in ids]
                trial = clearance(model,moved)
            i,j = np.unravel_index(np.argmin(trial),trial.shape)
            hit = ids[(trial<=0).any(1)]
            row = dict(panel=name, poses=len(panel), forward_mm=dy,
                       min_mm=round(float(trial.min()),6), pose=int(ids[i]),
                       region=LABELS[int(j)+10], contacts=len(hit),
                       contact_poses=" ".join(str(k) for k in hit))
            print(name,dy,"mm forward, minimum",row["min_mm"],"mm, contacts",len(hit),flush=True)
            summary.append(row)
    return detail,summary


def write_table(path,rows):
    with path.open("w",newline="",encoding="utf8") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Directory for two optional CSV tables.")
    args = parser.parse_args()
    detail,summary = audit()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=True)
        write_table(args.out/"assembly_clearance.csv",detail)
        write_table(args.out/"forward.csv",summary)
