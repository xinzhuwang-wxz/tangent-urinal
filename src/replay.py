"""Matched launch examples selected for a Box-E contact. No inference from their proportions."""
from locked import poses,strict_bowl,SEED
from gate import paths,setup,np,surfaces
from dataclasses import asdict
from pathlib import Path
import json

def run():
    selected={}
    scenes=[strict_bowl(p) for p in ['Box-E','Arc']]
    examples=[]
    for i,po in enumerate(poses()[:72]):
        r,w=setup(po,SEED+500+i,10,24)
        vt=surfaces(po)
        tr=[paths(np.vstack([bowl,vt,env]),r,24,True) for bowl,env in scenes]
        z,l=[x[:,:,:,0].astype(int) for x in tr]
        wasbody=(z>=10)&(z<=15);isbody=(l>=10)&(l<=15)
        hit=wasbody.any(2);c=wasbody.argmax(2)
        record=np.argwhere(hit&(tr[0][:,:,0,5]>25)&(z[:,:,0]<=4))
        for a,b in record:
            bounces=int(c[a,b])
            tag=z[a,b,bounces]
            onfloor=20 in z[a,b]
            level=(int(tag),onfloor,bounces,bool(isbody[a,b].any()))
            def describe(j):
                x=tr[j][a,b]
                return dict(plan=['Box-E','Arc'][j],pose=asdict(po),start=r[a].tolist(),pose_id=i,packet=int(a),branch=int(b),
                   fast=True,contacts=x[x[:,0]>0].tolist())
            if level not in selected:
                selected[level]=(describe(0),describe(1))
            if tag==10 and onfloor and not isbody[a,b].any() and z[a,b,0]==1 and min(tr[0][a,b,:bounces+1,1])>.035:
                score=min(tr[0][a,b,:bounces+1,1])+.04*int(l[a,b,1]==2)
                examples.append((score,describe(0),describe(1)))
    assert examples
    score,left,right=max(examples,key=lambda e:e[0])
    print('Floor-return pool:',len(examples),'paths',flush=True)
    pairs=[(left,right)]+[v for v in selected.values() if v[0]!=left]
    # Include reversals in the interactive set and cap it at 21.
    pairs=pairs[:21]
    for j,key in enumerate(['Box-E','Arc']):
        Path('data/arc/'+key+'.json').write_text(json.dumps([v[j] for v in pairs],indent=1)+'\n')
if __name__=='__main__':run()
