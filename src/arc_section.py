"""Independent projected-area volumes, beam integration and profile checks for Arc."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from arc import ARC
from assembly import parts
from assembly_audit import pad_deviation, planes
from shape import BASE, C, CY, T, W, mesh

DATA = Path(__file__).resolve().parents[1]/"data"/"arc"


def volume_and_y(tri, intercept=0., sign=1):
    """Vertical flux through a triangulated surface. The lid contributes zero at its own z."""
    area = .5*np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
    height = sign*(tri[:,:,2]-intercept)
    y = tri[:,:,1]
    volume = np.sum(area*height.mean(1))
    # Exact area integral of the product of two linear fields, y and height.
    first_moment = np.sum(area*(height.sum(1)*y.sum(1)+(height*y).sum(1))/12)
    if volume<=0:
        raise ValueError("Invalid surface orientation or volume.")
    return float(volume/1e6),float(first_moment/volume)


def connected_water(v, f, tags, level, extension=None):
    """Flood the rim from submerged inner walls, independent of face ordering."""
    inside = np.isin(tags,[1,2,3])
    below = v[:,2]<level
    wet = np.zeros(len(v),dtype=bool)
    wet[f[inside].ravel()] = True
    wet &= below
    rim = f[tags==4]
    while True:
        old = wet.sum()
        wet[rim[wet[rim].any(1)].ravel()] = True
        wet &= below
        if wet.sum()==old:
            break
    faces = np.vstack([f[inside],rim[wet[rim].any(1)]])
    z = v[faces,2]
    full = v[faces[z.max(1)<=level]]
    clipped = []
    for face in v[faces[(z.min(1)<level)&(z.max(1)>level)]]:
        loop = []
        for a,b in zip(face,np.roll(face,1,axis=0)):
            if (a[2]-level)*(b[2]-level)<0:
                loop.append(a+(b-a)*(level-a[2])/(b[2]-a[2]))
            if a[2]<=level:
                loop.append(a)
        for i in range(1,len(loop)-1):
            clipped.append([loop[0],loop[i],loop[i+1]])
    center = np.array([0.,CY-(ARC.extension if extension is None else extension),BASE])
    drain = v[np.unique(f[tags==5])]
    rim = drain[abs(drain[:,2]-BASE)<1e-8]
    rim = rim[np.argsort(np.arctan2(rim[:,1]-center[1],rim[:,0]))]
    clipped.extend([[center,a,b] for a,b in zip(rim,np.roll(rim,-1,axis=0))])
    return volume_and_y(np.vstack([full,clipped]),level,-1)


def reactions(solid, solid_y, water, water_y, density, blocked):
    # Derive moment from the mass centers before solving for the reactions.
    dry = density*solid
    liquid = water*blocked
    per_rail = .5*9.81
    total = per_rail*(dry+liquid)
    moment = per_rail*(dry*(452-solid_y)+liquid*(452-water_y))
    front = (moment-total*207)/(434-207)
    rear = total-front
    if min(front,rear)<0:
        raise ValueError("One of the assumed compression-only reactions is negative.")
    inertia = (30.**4-26.**4)/12
    # Virtual work. Exact Simpson integration over each quadratic interval.
    displacement = 0.
    for a,b in ((0,207),(207,434),(434,466)):
        x = np.array([a,(a+b)/2,b])
        bending = front*np.maximum(0,434-x)+rear*np.maximum(0,207-x)
        work = bending*(466-x)/(200000*inertia)
        displacement += (b-a)*np.dot(work,[1.,4.,1.])/6
    return dict(shell_L=solid,cy_shell=solid_y,dry_kg=dry,water_L=liquid,
                cy_mm=(dry*solid_y+liquid*water_y)/(dry+liquid),
                front_N=front,rear_N=rear,rail_moment_Nm=moment/1000,
                nominal_MPa=moment*15/inertia,tip_mm=float(displacement))


def section_radii(a,b,k):
    """Locate extrema of the analytic offset section. c = cos(theta)."""
    from numpy.polynomial import Polynomial
    if abs(2*k)>=a:
        raise ValueError("The profile no longer has strictly positive curvature.")
    c = Polynomial([0.,1.])
    # Speed squared V and signed curvature numerator b*D.
    v = (1-c*c)*(a+2*k*c)**2 + b*b*c*c
    d = a+2*k*c**3
    roots = (3*v.deriv()*d-2*v*d.deriv()).roots()
    candidates = [-1.,0.,1.] + [float(z.real) for z in roots if abs(z.imag)<1e-9 and abs(z.real)<1]
    def radius(x):
        return float(v(x)**1.5/(b*d(x)))
    x = min(candidates,key=radius)
    return x,radius(x),radius(0.),radius(1.),radius(-1.)


def crown(v,f,tags):
    """Check vertical front sections of the nominal profile, independent of mesh normals."""
    a,b,k = T/2,ARC.crown,ARC.skew
    if ARC.dip!=0 or b<a:
        raise ValueError("This check assumes no vertical relief and a tall front profile.")
    datum_y = -ARC.extension-ARC.reach-a
    p = v[np.unique(f[tags==4])]
    x,y,z = p[(abs(p[:,0])<=W-C+1e-8)&(p[:,1]<0)].T
    q = np.clip((W-C-abs(x))/48,0,1)
    blend = q*q*(3-2*q)
    axes = a+(b-a)*blend
    sine = (z-ARC.lip+axes)/axes
    cosine = (y-datum_y+k*blend*sine**2)/a
    residual = cosine**2+sine**2-1
    if abs(residual).max()>1e-9 or abs(z.max()-ARC.lip)>1e-9:
        raise ValueError("Front mesh and analytic section disagree.")
    c,r,top,inside,outside = section_radii(a,b,k)
    # Sweep the taper separately. These are samples across x, not a global radius on the part.
    factors = np.linspace(0,1,257)
    taper_min = min(section_radii(a,a+(b-a)*u,k*u)[1] for u in factors)
    if taper_min<r-1e-8:
        raise ValueError("A sampled taper section has tighter curvature than the center.")
    depths = [.1,.2,.3,.5,1.]
    widths = [float(2*a*np.sqrt(1-(1-h/b)**2)) for h in depths]
    station = [float(datum_y+a*c-k*(1-c*c)),float(ARC.lip-b+b*np.sqrt(1-c*c))]
    return dict(datum_yz_mm=[datum_y,ARC.lip-b],profile_axes_mm=[a,b],skew_mm=k,
                apex_yz_mm=[datum_y-k,ARC.lip],central_half_span_mm=W-C-48,
                transition_mm=48,apex_radius_mm=top,minimum_section_radius_mm=r,
                minimum_at_yz_mm=station,minimum_at_parameter_deg=float(np.degrees(np.arccos(c))),
                inner_tangent_radius_mm=inside,outer_tangent_radius_mm=outside,
                taper_samples=len(factors),sampled_minimum_radius_mm=taper_min,
                max_equation_residual=float(abs(residual).max()),
                depth_below_tip_mm=depths,slice_width_mm=widths,
                slice_midpoints_y_mm=[float(datum_y-k*(1-h/b)**2) for h in depths])


def rear_pads(v,f,tags):
    # Rotate (x,y,z) to (x,z,-y) to measure mating-face departures along depth.
    def rotate(points):
        return points[:,[0,2,1]]*[1,1,-1]
    back = f[(tags==6)&(v[f,1].min(1)>250)]
    panel = planes(rotate(v),back,-1)
    return {code:pad_deviation((rotate(vertices),triangles),panel)
            for code,_,_,vertices,triangles in parts() if code.startswith("B5")}


def rinse(v,f,tags):
    """Verify launch, flight and surface membership, including missed upper-wall cases."""
    angle = .39479
    rear = ARC.depth-ARC.extension-ARC.lean*(ARC.stop-ARC.knee)
    y0 = 254+2*np.tan(angle)
    checks = {}
    triangles = v[f]
    lo,hi = triangles.min(1),triangles.max(1)
    with (DATA/"rinse.csv").open(encoding="utf8",newline="") as stream:
        records = list(csv.DictReader(stream))
    expected = {(u,x) for u in (.5,.75,1.,1.25,1.5,2.) for x in range(-160,161,16)}
    if len(records)!=126 or {(float(r["u"]),float(r["outlet"])) for r in records}!=expected:
        raise ValueError("Expected six rinse speeds and 21 holes.")
    for r in records:
        u,x,t = (float(r[k]) for k in ("u","outlet","flight_s"))
        tag = int(float(r["target"]))
        point = np.array([float(r[k]) for k in ("x","y","z")])
        if t<=0 or not np.isfinite(point).all():
            raise ValueError("Invalid time or position in rinse data.")
        yz = [y0+1000*u*np.sin(angle)*t,1118-1000*u*np.cos(angle)*t-4905*t*t]
        np.testing.assert_allclose(point,[x,*yz],rtol=1e-10,atol=1e-8)
        # A hit must lie on a triangle of the reported region. Test independently
        # by plane distance and oriented edges, without invoking the ray solver.
        cand = ((lo<=point+1e-7) & (hi>=point-1e-7)).all(1) & (tags==tag)
        tri = triangles[cand]
        n = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        n /= np.linalg.norm(n,axis=1)[:,None]
        plane = np.abs(((point-tri[:,0])*n).sum(1))
        edge = np.roll(tri,-1,axis=1)-tri
        side = (np.cross(edge,point-tri)*n[:,None,:]).sum(2)
        if not ((plane<1e-7) & (side>=-1e-7).all(1)).any():
            raise ValueError("Reported rinse hit is off the mesh.")
        c = checks.setdefault(str(u),dict(wall=0,floor=0,other=0))
        c[{1:"wall",2:"floor"}.get(tag,"other")] += 1
        if x==0:
            c["center_z_mm"] = float(point[2])
    return dict(upper_y_mm=rear, by_speed_m_s=checks)


def rear_profile():
    overhang = ARC.lean*(ARC.stop-ARC.knee)
    upper = ARC.depth-ARC.extension-overhang
    return dict(lean=ARC.lean, transition_mm=[ARC.knee-40,ARC.knee+40,ARC.stop-40,ARC.stop+40],
                angle_from_vertical_deg=float(np.degrees(np.arctan(ARC.lean))),
                inclined_wall_nominal_mm=float(T/np.hypot(1,ARC.lean)),upper_y_mm=upper,
                overhang_mm=overhang,split_at_y200_margin_mm=upper-C-200,
                slide_by_135_margin_mm=135-overhang,
                left_after_slide_mm=200-135-(CY-ARC.extension+25))


def audit():
    with (DATA/"loads.csv").open(encoding="utf8",newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows)!=8:
        raise ValueError("Expected two meshes, two materials, two water levels.")
    values,errors = {},{}
    level = ARC.lip-1.
    for resolution in (1,2):
        v,f,tags = mesh(ARC,resolution)
        solid,sy = volume_and_y(v[f])
        water,wy = connected_water(v,f,tags,level)
        values[resolution] = dict(solid_L=solid,solid_y_mm=sy,water_L=water,water_y_mm=wy)
        keys = set()
        for row in rows:
            if int(row["mesh"])!=resolution:
                continue
            rho,blocked = float(row["solid_kg_L"]),int(row["blocked"])
            keys.add((rho,blocked))
            result = reactions(solid,sy,water,wy,rho,blocked)
            for field,expected in result.items():
                err = abs(expected-float(row[field]))
                errors[field] = max(errors.get(field,0.),err)
                if err>1e-7:
                    raise ValueError(f"Load comparison failed: {field}, {resolution}x, {rho}, {blocked}")
        if keys!={(1.08,0),(1.08,1),(2.4,0),(2.4,1)}:
            raise ValueError("Unexpected load cases.")
    return dict(plan=ARC.name,water_level_mm=level,flux_check=values,
                max_absolute_load_table_errors=errors,crown=crown(v,f,tags),
                rear_pad_delta_mm=rear_pads(v,f,tags),rear=rear_profile(),rinse=rinse(v,f,tags))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Directory for the optional JSON report.")
    args = parser.parse_args()
    output = json.dumps(audit(),indent=2,allow_nan=False)+"\n"
    if args.out:
        args.out.mkdir(parents=True,exist_ok=True)
        (args.out/"section_check.json").write_text(output,encoding="utf8")
    print(output,end="")
