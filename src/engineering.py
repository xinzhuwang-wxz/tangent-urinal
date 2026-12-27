"""First-order checks for a process prototype, not anchor, joint or safety ratings."""
import numpy as np
from arc import ARC as FINAL
from shape import mesh
from study import table

def integrate(v,f,tags,h=614.):
    # Signed tetrahedra, origin at the drain. This also caps the drain opening
    # and a horizontal cut at lip level when that cut is chosen as the origin.
    tri=v[f]
    def moments(q,origin):
        x=q-origin
        weights=np.sum(x[:,0]*np.cross(x[:,1],x[:,2]),axis=1)/6.
        return abs(weights.sum())/1e6,np.average(x.sum(axis=1)*.25,axis=0,weights=weights)+origin
    shell,c=moments(tri,np.array([0.,26.,310.]))
    # Below 615 the walls are vertical. Clip the wetted surfaces at 614 mm
    # (one mm below crest). Use an explicit reversed cap at the throat.
    # The cap is swept from the inner tangent through its crest to the outside.
    # At z=614 the connected pool reaches only its inner half.
    wet=np.isin(tags,[1,2,3])
    rim=np.flatnonzero(tags==4)
    assert len(rim)%2==0
    wet[rim[:len(rim)//2]]=True
    q=tri[wet]
    keep=q[q[:,:,2].max(axis=1)<=h]
    cuts=[]
    for face in q[(q[:,:,2].min(1)<h)&(q[:,:,2].max(1)>h)]:
        p=[]
        for start,end in zip(face,np.roll(face,-1,axis=0)):
            if start[2]<=h:p.append(start)
            if (start[2]<=h)!=(end[2]<=h):
                p.append(start+(end-start)*(h-start[2])/(end[2]-start[2]))
        for i in range(1,len(p)-1):cuts.append([p[0],p[i],p[i+1]])
    ring=tri[tags==5]
    for face in ring:
        top=face[face[:,2]==310]
        if len(top)==2:
            a,b=top
            if np.cross(a-[0,26,310],b-[0,26,310])[2]<0:a,b=b,a
            cuts.append([[0,26,310],a,b])
    pool=np.concatenate([keep,np.array(cuts)])
    water,cw=moments(pool,np.array([0.,26.,h]))
    # A horizontal lid contributes zero when the origin is in its plane.
    # Changing that origin must not affect the result.
    for x,y in [(0,0),(110,190),(-110,400)]:
        check,centroid=moments(pool,np.array([x,y,h]))
        assert abs(check-water)<1e-9
        np.testing.assert_allclose(centroid,cw,rtol=1e-10,atol=1e-8)
    return shell,c,water,cw

def run(plan=FINAL,path="data/arc/loads.csv"):
    results=[]
    for level in (1,2):
        vol,c,w,cw=integrate(*mesh(plan,level),h=plan.lip-plan.dip-1)
        for density in (1.08,2.4):
            for blocked in (False,True):
                dry=vol*density;water=w if blocked else 0
                mass=dry+water;cy=(dry*c[1]+water*cw[1])/mass
                # Each rail sees half, ideal seats at y=18 and 245. Ignore rear adhesive.
                load=mass*9.81/2
                rear=load*(cy-18)/(245-18);front=load-rear
                I=(30**4-26**4)/12;E=200000.
                moment=front*(452-18)+rear*(452-245)
                tip=sum(F*a*a*(3*466-a)/(6*E*I) for F,a in [(front,434),(rear,207)])
                results.append(dict(mesh=level,solid_kg_L=density,blocked=int(blocked),shell_L=vol,cy_shell=c[1],
                    dry_kg=dry,water_L=water,cy_mm=cy,front_N=front,rear_N=rear,
                    rail_moment_Nm=moment/1000,nominal_MPa=moment*15/I,tip_mm=tip))
    table(path,results)
    for row in results[4:]:
        print(*[round(float(v),3) for v in row.values()])
if __name__=='__main__':run()
