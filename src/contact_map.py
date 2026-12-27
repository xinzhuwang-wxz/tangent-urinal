"""Map all first body hits in the fast, narrow-stance subset to a reference stature."""
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from locked import poses, SEED, strict_bowl
from exposure import setup, paths, surfaces
from eject import response
from study import table
import csv
def project(name):
    pts=[];scores=[]
    data=list(csv.DictReader(open('data/confirm_pose.csv')))
    bowl,env=strict_bowl(name)
    for i,p in enumerate(poses()):
        if p.wide:continue
        r,w=setup(p,SEED+500+i,10,24)
        a=paths(np.vstack([bowl,surfaces(p),env]),r,24,True)
        ii,jj,gg=np.where((a[:,:,:,0]>=10)&(a[:,:,:,0]<=15))
        wt=w[ii]*response(a[ii,jj,0,5])*.35**np.maximum(0,gg-1)/24
        expected=next(x for x in data if int(x['pose'])==i and x['fast']=='1' and x['plan']==name)
        assert np.isclose(sum(wt),float(expected['index']),atol=1e-10,rtol=1e-8)
        scores.append(sum(wt))
        positions=(a[ii,jj,gg,2:5]-[p.x,p.y,0])*864/p.z
        pts.append(np.column_stack((positions,wt)))
    hits=np.vstack(pts)
    # Front view, seen from the fixture. Aggregate in 5 x 5 mm cells.
    H,_,_=np.histogram2d(-hits[:,0],hits[:,2],bins=(120,352),range=((-300,300),(0,1760)),weights=hits[:,3]/len(scores))
    assert np.isclose(H.sum(),np.mean(scores))
    print(name,len(hits),H.sum(),flush=True)
    ii,jj=np.where(H>0)
    return [dict(plan=name,x=a*5-297.5,z=b*5+2.5,index=H[a,b]) for a,b in zip(ii,jj)]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        table('data/contacts.csv',sum(list(pool.map(project,['Box-E','Arc'])),[]))
