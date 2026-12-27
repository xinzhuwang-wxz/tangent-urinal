"""Fresh postures after locking the continuous shell. No tuning on this panel."""
import csv,itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from gate import Pose,table,scene,surfaces,setup,environment,paths,per_pose,summarize

from dataclasses import asdict

SEED=986051
N=360
DESIGNS=('Arc','Box-E','Box','Flat')
def poses():
    rng=np.random.default_rng(SEED)
    panel=[]
    for yi,zi,xi,wide in itertools.product(range(12),range(5),range(3),range(2)):
        z=round(784+(zi+rng.random())*32)
        x=round(-70+(xi+rng.random())*140/3)
        y=round(-100+(yi+rng.random())*10)
        panel.append(Pose(z,y,x,wide))
    rng.shuffle(panel)
    assert len(panel)==N
    return panel

from arc import ARC, MATCH, plans

def strict_bowl(name):
    selected=plans()[name]
    return scene(selected),environment(selected.extension)

def solve_one(name):
    bowl,env=strict_bowl(name)
    results=[]
    for i,p in enumerate(poses()):
        geom=np.vstack([bowl,surfaces(p),env])
        r,w=setup(p,SEED+500+i,10,24)
        for fast in (0,1):
            a=per_pose(paths(geom,r,24,fast),w)
            results.append(dict(plan=name,fast=fast,pose=i,**asdict(p),**a))
        if (i+1)%64==0:print(name,i+1,flush=True)
    table(Path('build')/(name+'-confirm.csv'),results)
    print(name,[(f,round(float(np.mean([r['index'] for r in results if r['fast']==f])),8)) for f in (0,1)],flush=True)
    return results

def aggregate(rows,folder='data'):
    assert len(rows)==len(DESIGNS)*2*N
    reference=poses()
    for fixture in DESIGNS:
        for fast in (0,1):
            group=[r for r in rows if r['plan']==fixture and r['fast']==fast]
            assert [r['pose'] for r in group]==list(range(N))
            assert [Pose(*[r[k] for k in ('z','y','x','wide')]) for r in group]==reference
    table(folder+'/confirm_pose.csv',rows)
    out=summarize(rows,120889)
    table(folder+'/confirm.csv',out)
    filters=[r for r in out if r['metric']=='index' and r['other'] in ('Flat','Box','Box-E')]
    passed=len(filters)==6 and all(r['reduction']>=.30 and r['hi']<0 for r in filters)
    print('Performance gate:',passed)
    if not passed:raise SystemExit(2)

if __name__=='__main__':
    import sys
    names=sys.argv[1:] or DESIGNS
    if names==['aggregate']:
        rows=[]
        for name in DESIGNS:
            for r in csv.DictReader(open('build/'+name+'-confirm.csv')):
                rows.append({k:v if k=='plan' else int(v) if k in ['fast','pose','z','x','y','wide'] else float(v) for k,v in r.items()})
        aggregate(rows)
    else:
        with ProcessPoolExecutor(max_workers=2) as pool:
            results=[r for part in pool.map(solve_one,names) for r in part]
        if tuple(names)==DESIGNS:aggregate(results)
