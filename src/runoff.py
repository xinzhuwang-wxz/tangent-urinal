"""Adverse test: wet exterior flow detaches below the exterior and drops from rest."""
from locked import strict_bowl,poses,SEED
from gate import np,table,paths,per_pose,setup,surfaces
from study import trace
import csv

def run():
    saved=list(csv.DictReader(open('data/confirm_pose.csv')))
    rows=[]
    for name,lip in [('Arc',-64),('Box-E',-64),('Box',-51),('Flat',-11)]:
        bowl,env=strict_bowl(name)
        # Reclassify the outer half of the rounded edge for this probe only.
        rim=np.flatnonzero(bowl[:,9]==4)
        bowl[rim[len(rim)//2:],9]=6
        scores=[r for r in saved if r['plan']==name]
        for i,p in enumerate(poses()):
            r,w=setup(p,SEED+500+i,10,24)
            geom=np.vstack([bowl,surfaces(p),env])
            h=trace(geom,r)
            # Probe any primary exterior hit, including edges. The hinge height
            # and front detachment plane are the same convention on both sides.
            ids=np.flatnonzero(h[:,1]==6)
            for fast in (0,1):
                base=scores[2*i+fast]; assert int(base['pose'])==i
                add={key:0. for key in ('index','shoe','garment')}
                if len(ids):
                    fall=np.zeros((len(ids),6))
                    fall[:,0]=h[ids,5];fall[:,1]=lip-.5;fall[:,2]=349.9
                    # Preserve the i-dependent quadrature orientation by using all rows.
                    if fast==0:
                        remap=r.copy()
                        remap[ids]=fall
                    before=paths(geom,r,24,fast)[ids]
                    after=paths(geom,remap,24,fast)[ids]
                    wt=w[ids]/w[ids].sum()
                    a=per_pose(before,wt);b=per_pose(after,wt)
                    add={key:(b[key]-a[key])*w[ids].sum() for key in add}
                rows.append(dict(plan=name,pose=i,fast=fast,exterior=w[ids].sum(),
                            **{key:float(base[key])+val for key,val in add.items()}))
        print(name,flush=True)
    table('data/runoff.csv',rows)
if __name__=='__main__':run()
