"""Sensitivity to repeated impacts; check the post-usage rinse jets independently."""
from exposure import paths,sample,setup,scene,Pose,environment,surfaces
import numpy as np
from study import FLAT,table,trace
from arc import ARC as FINAL,BOX

def rinse(plan=FINAL,file="data/arc/rinse.csv"):
    bowl=scene(plan,2)
    a=.39479
    rows=[]
    for u in [.5,.75,1.,1.25,1.5,2.]:
        r=np.array([[x,254+2*np.tan(a),1118,0,u*np.sin(a)*1000,-u*np.cos(a)*1000]
                     for x in range(-160,161,16)],float)
        h=trace(bowl,r)
        for ray,(time,tag,nx,ny,nz,x,y,z) in zip(r,h):
            rows.append(dict(u=u,flow_L_min=21*np.pi*.0011**2*u*60000,
                     outlet=ray[0],target=tag,x=x,y=y,z=z,flight_s=time))
    table(file,rows)
if __name__=='__main__':rinse()
