"""Check the Arc rear curve, structural proxies and isolated rinse drops."""
import argparse
import csv
from pathlib import Path
import subprocess

import numpy as np

from arc import ARC

from arc_section import connected_water, reactions, volume_and_y
from assembly import parts
from assembly_audit import pair_checks
from geometry_audit import sinks, surface_checks
from shape import C, mesh
from study import TRACE, trace, reference_planes

SPEEDS = (.50,.75,1.,1.25,1.50,2.)
DIAMETERS = (.5,1.,2.2,4.4,7.2)


def launch():
    tilt = .39479
    y = 254+2*np.tan(tilt)
    return np.array([[x,y,1118.,0.,1000*u*np.sin(tilt),-1000*u*np.cos(tilt)]
                     for u in SPEEDS for x in range(-160,161,16)],dtype=np.float64)


def spheres(tris,rays,diameter,dt):
    # The droplet center follows the same point-contact convention as the jet.
    raw = subprocess.check_output([str(TRACE),str(len(tris)),str(len(rays)),str(diameter),str(dt),*map(str,reference_planes(tris))],
                                  input=tris.tobytes()+rays.tobytes())
    return np.frombuffer(raw,dtype=np.float64).reshape(len(SPEEDS),21,12)


def rinse_cases(plan,triangles):
    rays = launch()
    vacuum = trace(triangles,rays).reshape(len(SPEEDS),21,8)
    rows = []
    for d in (0.,*DIAMETERS):
        if d:
            coarse = spheres(triangles,rays,d,.002)
            hits = spheres(triangles,rays,d,.001)
        else:
            coarse = hits = vacuum
        for u,group,prior in zip(SPEEDS,hits,coarse):
            wall = group[:,1]==1
            floor = group[:,1]==2
            same = group[:,1]==prior[:,1]
            if not np.isfinite(group).all():
                raise ValueError("Non-finite rinse result.")
            diff = abs(group[same,7]-prior[same,7])
            rows.append(dict(plan=plan.name, speed_m_s=u, sphere_mm=d,
                             wall=int(wall.sum()), upper_straight=int((wall & (group[:,7]>=plan.stop+40)).sum()),
                             floor=int(floor.sum()),other=int((~(wall|floor)).sum()),
                             center_z_mm=round(float(group[10,7]),6),
                             min_z_mm=round(float(group[:,7].min()),6),
                             max_z_mm=round(float(group[:,7].max()),6),
                             step_tag_changes=int((~same).sum()),
                             step_z_max_mm=round(float(diff.max()),8) if len(diff) else "NA"))
    return rows


def evaluate(plan):
    v,f,tags = mesh(plan,2)
    surfaces = surface_checks(v,f,tags)
    if surfaces["contacts"] or sinks(v,f,tags):
        raise ValueError(f"Surface check failed on {plan.name}")
    assembly = {"A": (v,f)}
    assembly.update({code:(p,faces) for code,_,_,p,faces in parts()})
    pairs = pair_checks(assembly)
    gaps = {row["b"]:row["gap_mm"] for row in pairs if row["a"]=="A"}
    solid,sy = volume_and_y(v[f])
    water,wy = connected_water(v,f,tags,plan.lip-plan.dip-1,plan.extension)
    heavy = reactions(solid,sy,water,wy,2.4,1)
    overhang = plan.lean*(plan.stop-plan.knee)
    back = plan.depth-plan.extension-overhang
    triangles = np.column_stack((v[f].reshape(-1,9),tags))
    drops = rinse_cases(plan,triangles)
    ideal = sum(r["wall"] for r in drops if not r["sphere_mm"])
    probe = sum(r["wall"] for r in drops if r["sphere_mm"])
    record = dict(plan=plan.name,lean=plan.lean,knee_mm=plan.knee,stop_mm=plan.stop,
                  rear_y_mm=round(back,6), overhang_mm=round(overhang,6),
                  split_y_margin_mm=round(back-C-200,6),
                  slide_margin_mm=round(135-overhang,6),
                  wall_min_mm=surfaces["min_separation"]["wall"]["mm"],
                  D1_gap_mm=gaps["D1"], shell_L=round(solid,6), blocked_L=round(water,6),
                  heavy_blocked_Nm=round(heavy["rail_moment_Nm"],6),
                  heavy_blocked_MPa=round(heavy["nominal_MPa"],6),
                  heavy_blocked_tip_mm=round(heavy["tip_mm"],6),
                  ballistic_wall_hits=ideal, sphere_wall_hits=probe,
                  fine_step_tag_changes=sum(r["step_tag_changes"] for r in drops))
    return record,drops


def write(path,rows):
    with path.open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Directory for optional diagnostics.")
    args = parser.parse_args()
    choices = {}
    choices["Arc"] = ARC
    overview,details = [],[]
    for code in ['Arc']:
        if code not in choices:
            parser.error("Unknown rear profile "+code)
        record,rows = evaluate(choices[code])
        print(record,flush=True)
        overview.append(record)
        details.extend(rows)
    if args.out:
        args.out.mkdir(parents=True,exist_ok=True)
        write(args.out/"rear_geometry.csv",overview)
        write(args.out/"rinse_drops.csv",details)
