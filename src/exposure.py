"""Full standing target, ceramic, floor and wall. Follow up to five redirects."""
import itertools,subprocess,json
import numpy as np
from pathlib import Path
from dataclasses import asdict
from study import scene,cases,jets,FLAT,table

from eject import response
from body import Pose,environment,surfaces,wavefront,LABELS


def paths(tris,rays,k,fast,d=0,gain=.40,limit=6):
    raw=subprocess.run([('build/paths' if limit==6 else 'build/paths12'),str(len(tris)),str(len(rays)),str(k),str(int(fast)),str(d),str(gain)],
         input=np.ascontiguousarray(tris,dtype=np.float64).tobytes()+
               np.ascontiguousarray(rays,dtype=np.float64).tobytes(),stdout=subprocess.PIPE,check=True).stdout
    return np.frombuffer(raw,dtype=np.float64).reshape(-1,k,limit,6)

def setup(pose,seed,n=12,bins=12):
    # Half of each posture panel intentionally challenges the lateral shoulders.
    c=cases(n,seed)
    c['yaw'][n//2:]=np.random.default_rng(seed+4000).permutation(np.resize([7.,14.,24.],n-n//2))
    c={key:np.tile(v,2) for key,v in c.items()}
    c['yaw'][n:]*=-1
    n*=2
    for k,v in zip(('height','depth','lateral'),(pose.z,pose.y,pose.x)):
        c[k][:]=v
    j=jets(c,bins)
    ids=j['w']>0
    weights=j['w'].reshape(n,-1)
    w=(weights/weights.sum(1,keepdims=True)).ravel()[ids]/n
    return j['rays'][ids],w

def sample(tracks,w,k,keep=.35,wet=True):
    # All secondary probes start with equal directional weight. The unsourced
    # contact fraction and the angle-weighted index have different meanings.
    limit=tracks.shape[2]
    tags=tracks[:,:,:,0].astype(int)
    person=(tags>=10)&(tags<=15)
    assert np.all(person.sum(2)<=1)
    contact=person.any(2);generation=person.argmax(2)
    assert np.allclose(w.sum(),1)
    first=tags[:,:,0]
    source=response(tracks[:,:,0,5])
    source=np.where(person[:,:,0],1.,source)
    weight=(w[:,None]/k)*source*keep**np.maximum(0,generation-1)
    floor=(tags==20).any(2)
    if not wet:weight=weight*(~floor)
    end=(tags*person).sum(2)
    total=(weight*contact).sum()
    ans=dict(index=total,any_direction=((w[:,None]/k)*contact).sum(),
        via_floor=(weight*contact*floor).sum(),
        tail_bound=(w[:,None]/k*source*keep**(limit-1)*np.isin(tags[:,:,-1],[1,2,3,4,6,20,21,22])*(True if wet else ~floor)).sum(),
        via_shoulder=(weight*contact*(tracks[:,:,0,3]>50)*(tracks[:,:,0,3]<175)*(first==1)).sum(),
        primary_floor=(w[:,None]/k*(first==20)).sum(),
        fifth_remaining=(w[:,None]/k*np.isin(tags[:,:,-1],[1,2,3,4,6,20,21,22])).sum())
    for code,name in LABELS.items():
        ans[name]=(weight*(end==code)).sum()
    for b in range(limit):
        ans['g%d'%b]=(weight*person[:,:,b]).sum()
    assert abs(sum(ans[s] for s in LABELS.values())-total)<1e-10
    assert abs(sum(ans['g%d'%i] for i in range(limit))-total)<1e-10
    return ans
