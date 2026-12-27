"""Paired body and exterior contact metrics for continuous shell profiles."""
from pathlib import Path
from dataclasses import asdict
import numpy as np
from study import scene,FLAT,table
from arc import BOX,ARC as FINAL
from exposure import paths,setup,sample
from body import Pose,environment,surfaces

from shape import Plan
from eject import response


def per_pose(paths_,w,keep=.35):
    a=sample(paths_,w,paths_.shape[1],keep)
    t=paths_[:,:,:,0].astype(int);first=t[:,:,0];k=paths_.shape[1]
    direct=(first==0)|(first==6)|(first>=10)
    outside=(t>=10)|(t==6)
    bounced=(~direct)&outside.any(2)
    src=response(paths_[:,:,0,5])
    w0=w[:,None]/k
    factor=w0*keep**np.maximum(0,outside.argmax(2)-1)
    a['out_secondary']=np.sum(factor*src*bounced)
    a['out_constant']=np.sum(factor*bounced)
    a['outside_direct']=np.sum(w0*direct)
    a['on_rim']=np.sum(w0*(first==4))
    a['garment']=a['shin']+a['trousers']+a['jacket']
    reached=(t>=10)&(t<=15)
    fbody=w0*keep**np.maximum(0,reached.argmax(2)-1)*reached.any(2)
    a['constant']=fbody.sum()
    a['sin2']=(fbody*np.sin(np.radians(paths_[:,:,0,5]))**2).sum()
    a['no_floor']=(fbody*src*(~(t==20).any(2))).sum()
    a['body_through_rim']=(fbody*src*np.isin(t,[4]).any(2)).sum()
    a['retained_upper']=np.sum(w0*src*keep**(t.shape[2]-1)*np.isin(t[:,:,-1],[1,2,3,4,6,20,21,22]))
    a.pop('tail_bound');a.pop('fifth_remaining')
    return a

def summarize(rows,seed=55087,ref='Arc'):
    rng=np.random.default_rng(seed)
    allrows=[]

    for fast in (0,1):
        def get(name,key):
            return np.array([r[key] for r in rows if r['fast']==fast and r['plan']==name])
        idx=rng.integers(len(get(ref,'index')),size=(5000,len(get(ref,'index'))))
        for other in sorted(set(r['plan'] for r in rows)-{ref}):
            for key in list(rows[0])[7:]:
                a,b=get(ref,key),get(other,key);delta=a-b
                lo,hi=np.quantile(delta[idx].mean(1),[.025,.975])
                allrows.append(dict(fast=fast,other=other,metric=key,**{ref.replace("-",""):a.mean()},base=b.mean(),
                    reduction=(1-a.mean()/b.mean()) if b.mean()>0 else 'NA',lo=lo,hi=hi,
                    lower=sum(delta<0),higher=sum(delta>0)))
    return allrows
