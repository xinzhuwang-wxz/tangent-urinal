"""Broader, off-axis panel independent of the locked confirmation set."""
from locked import strict_bowl
from gate import *
from study import jets,cases
def stress_poses():
    rng=np.random.default_rng(599488)
    return [Pose(int(rng.integers(785,970)),int(rng.integers(-145,19)),int(rng.integers(-92,93)),i%2) for i in range(80)]
def run(folder="data/arc"):
    rows=[]
    for name in ('Arc','Box-E','Box','Flat'):
        bowl,env=strict_bowl(name)
        for i,po in enumerate(stress_poses()):
            c=cases(16,414677+i,True)
            for k,v in zip(('height','depth','lateral'),(po.z,po.y,po.x)):c[k][:]=v
            j=jets(c,16)
            active=j['w']>0
            w=j['w'].reshape(16,-1);w=(w/w.sum(1,keepdims=True)).ravel()[active]/16
            tris=np.vstack([bowl,env,surfaces(po)])
            for fast in (0,1):
                t=paths(tris,j['rays'][active],24,fast)
                a=per_pose(t,w)
                rows.append(dict(plan=name,fast=fast,pose=i,**asdict(po),**a))
        print(name,flush=True)
    table(folder+'/stress_pose.csv',rows)
    table(folder+'/stress.csv',summarize(rows,71189))
if __name__=='__main__':run()
