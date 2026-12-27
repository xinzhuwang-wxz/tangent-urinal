"""Out-of-sample sensitivity tests for the assumptions that are least constrained."""
from study import (reference_planes,np,subprocess,TRACE,FLAT,cases,jets,table,scene,primary,trace,dot,
                   summary,aggregate,pack,AREA)
from arc import ARC as FINAL,BOX,MATCH

from eject import secondary,fan,response

def drag(tris,rays,d,dt):
    front,lip,center=reference_planes(tris)
    raw=subprocess.run([str(TRACE),str(len(tris)),str(len(rays)),str(d),str(dt),str(front),str(lip),str(center)],
           input=tris.tobytes()+np.ascontiguousarray(rays,dtype=np.float64).tobytes(),
           stdout=subprocess.PIPE,check=True).stdout
    z=np.frombuffer(raw,dtype=np.float64).reshape(-1,12).copy()
    return z

def drop_primary(tris,j,d,dt):
    z=drag(tris,j['rays'],d,dt)
    h=z[:,:8];v=z[:,8:11]/1000
    tag=h[:,1].astype(int);hit=(tag>=1)&(tag<=4)
    speed=np.linalg.norm(v,axis=1)
    vn=np.abs(dot(v,h[:,2:5]))*hit
    angle=np.degrees(np.arcsin(np.minimum(1,vn/np.maximum(1e-9,speed))))
    return dict(h=h,v=v,vn=vn,speed=speed,angle=angle,tag=tag,hit=hit,miss=(tag==0)|(tag==6))

def drag_eject(tris,j,o,d,dt,k=12):
    ids=np.flatnonzero(o['hit']&(j['w']>0))
    x=drag(tris,fan(o,ids,k,'fast'),d,dt)
    yes=np.isin(x[:,1],[0,6])|(x[:,11]>0)
    a=np.zeros_like(j['w'])
    a[ids]=yes.reshape(-1,k).mean(1)
    return aggregate(j,a*response(o['angle'])).mean()

def probes():
    rows=[];aeros=[];directions=[]
    c=cases(256,77491)
    for p in [FLAT,MATCH,FINAL]:
        for res,bins in [(1,24),(2,24),(1,48),(1,96)]:
            j=jets(c,bins)
            tri=scene(p,res);o=primary(tri,j)
            s=summary(j,o)
            rows.append(dict(plan=p.name,refine=res,bins=bins,**{k:v.mean() for k,v in s.items()}))
        tris=scene(p)
        j=jets(c);o=primary(tris,j)
        for model in ('slow','fan','fast','rebound'):
            for k in ([12,24,48,96] if model in ('fan','fast') else [24]):
                ev=secondary(tris,j,o,k,model)
                directions.append(dict(plan=p.name,k=k,model=model,**{k:v.mean() for k,v in ev.items()}))
        for diam,dt in [(0,.004),(4.4,.004),(4.4,.002),(7.2,.004)]:
            out=drop_primary(tris,j,diam,dt) if diam else o
            s=summary(j,out)
            aeros.append(dict(plan=p.name,diameter=diam,step=dt,cut30=s['cut30'].mean(),energy=s['energy'].mean(),
                miss=s['miss'].mean(),source=aggregate(j,response(out['angle'])).mean()))
    table('data/resolution.csv',rows)
    table('data/fans.csv',directions)
    table('data/drag.csv',aeros)
    rows=[]
    for p in [FLAT,MATCH,FINAL]:
        tris=scene(p)
        j=jets(cases(128,3133),12);o=primary(tris,j)
        for d,dt in [(0,.004),(.5,.004),(1,.004),(1,.002),(2,.004)]:
            esc=(drag_eject(tris,j,o,d,dt) if d else secondary(tris,j,o,12,'fast')['escape'].mean())
            rows.append(dict(plan=p.name,d_mm=d,step=dt,fast_escape=esc))
    table('data/drag_eject.csv',rows)

def aiming():
    # A separate deterministic test, including a weak horizontal or downward tail stream.
    rows=[]
    for p in [FLAT,MATCH,BOX,FINAL]:
        tris=scene(p)
        values=np.array([(q,d,y,a,z) for q in [1,400/60,700/60,20,1900/60] for d in [0,10,20]
                for y in [-60,0,20] for a in range(-28,29,2) for z in [794,864,933]],float)
        q,d,y,a,z=values.T
        j=pack(np.column_stack([0*q,y,z]),a,d,q/AREA,q,np.ones(len(q)))
        o=primary(tris,j)
        s=secondary(tris,j,o,32,'fast')
        for i in range(len(q)):
            rows.append(dict(plan=p.name,q=q[i],down=d[i],y=y[i],yaw=a[i],height=z[i],
                    tag=o['tag'][i],angle=o['angle'][i] if o['hit'][i] else np.nan,
                    fast_escape=s['escape'][i]))
    table('data/aim.csv',rows)

if __name__=='__main__':
    probes()
    aiming()
