"""Spatial guidance, interrupted flow and terminal drip scenarios."""
import numpy as np
from study import cases,jets,scene,primary,summary,pack,table,FLAT
from arc import ARC,MATCH,BOX

from eject import secondary

def episodic():
    # One fixed demonstration trace including two short flow interruptions,
    # pressure decay and a separate drip phase. Offsets are deterministic.
    time=np.arange(.125,31,.25)
    rate=np.interp(time,[0,2,6,11,13,14,15,17,19,20,21,22,24,27,30,31],
                          [0,9,23,19,13,0,0,15,11,0,0,8,7,5,1,0])
    yaw=2*np.sin(.9*time)+np.where(time>14,-6.,0.)
    pitch=5+1.5*np.cos(.54*time)+14*(time/31)**5
    rows=[]
    for p in [FLAT,BOX,MATCH,ARC]:
        tris=scene(p)
        for moving in [0,1]:
            u=(np.where(rate<=10,rate/5.6,10/5.6*(rate/10)**(1/3)) if moving else rate/(np.pi*7*2.5/4))
            active=rate>0
            j=pack(np.column_stack([time*0,time*0+10,time*0+864])[active],yaw[active],
                   pitch[active],u[active],rate[active],rate[active]*.25)
            o=primary(tris,j)
            for k,i in enumerate(np.flatnonzero(active)):
                rows.append(dict(plan=p.name,moving=moving,t=time[i],q=rate[i],u=u[i],yaw=yaw[i],
                    pitch=pitch[i],volume=rate[i]*.25,tag=o['tag'][k],
                    angle=o['angle'][k] if o['hit'][k] else np.nan))
    table('data/interrupted.csv',rows)
    rows=[]
    for p in [FLAT,BOX,MATCH,ARC]:
        tris=scene(p)
        y=np.arange(-100,76,1.)
        for forward in [0.,.05,.15]:
            xyz=np.column_stack([0*y,y,0*y+864])
            j=pack(xyz,0*y,0*y,0*y+forward,0*y+1,0*y+1)
            o=primary(tris,j)
            for i in range(len(y)):
                rows.append(dict(plan=p.name,y=y[i],u=forward,tag=o['tag'][i],miss=int(o['miss'][i])))
    table('data/drips.csv',rows)
if __name__=='__main__':
    episodic()
