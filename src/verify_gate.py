"""Numerical cross-checks on a balanced subset of the fresh confirmation panel."""
from gate import *
from locked import poses,strict_bowl,SEED
from assembly import parts
def run():
    out=[]
    subset=poses()
    fixed=np.vstack([np.column_stack([v[f].reshape(-1,9),np.full(len(f),22)]) for _,_,_,v,f in parts()])
    for plan in ['Box','Box-E','Arc']:
        bowl,env=strict_bowl(plan)
        for i in [j for w in (0,1) for j in [h for h,po in enumerate(subset) if po.wide==w][:8]]:
            p=subset[i]
            r,w=setup(p,SEED+500+i,10,24)
            tris=np.vstack([bowl,surfaces(p),env])
            for fast in (0,1):
                for name,d,gain,k,n in [('nominal',0,.40,24,6),('extended',0,.4,24,12),('drag',1,.4,24,6),
                        ('more_directions',0,.4,48,6),('assembly',0,.40,24,6)]:
                    if name=='assembly' and plan!='Arc':continue
                    a=np.vstack([tris,fixed]) if name=='assembly' else tris
                    tr=paths(a,r,k,fast,d,gain,n)
                    stats=per_pose(tr,w)
                    out.append(dict(plan=plan,pose=i,fast=fast,probe=name,**{key:stats[key] for key in ['index','shoe','garment','out_secondary','outside_direct']}))
        print(plan,flush=True)
    table('data/confirm_probes.csv',out)
if __name__=='__main__':run()
