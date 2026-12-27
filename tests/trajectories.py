"""Numerical checks, an analytic collision, estimator replication and path readback."""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import study
from locked import strict_bowl,poses,SEED
from study import primary,trace,jets,cases
from gate import setup,surfaces,paths
plane=np.array([[-200,-200,500,200,-200,500,0,200,500,1]],dtype=np.float64)
r=np.array([[0.,0.,460.,0.,0.,1500.]])
t=trace(plane,r)[0,0]
np.testing.assert_allclose(t,(1500-np.sqrt(1500**2-2*9810*40))/9810)
j=jets(cases(80,30))
np.testing.assert_allclose(j['w'].reshape(80,-1).sum(1),cases(80,30)['volume'])
a,_=strict_bowl('Arc')
mirror=a.copy();mirror[:,0:9:3]*=-1
mirror[:,[3,4,5,6,7,8]]=mirror[:,[6,7,8,3,4,5]]
other=dict(j);other['rays']=j['rays'].copy();other['rays'][:,[0,3]]*=-1
one,two=primary(a,j),primary(mirror,other)
np.testing.assert_allclose(one['h'][:,0],two['h'][:,0],atol=1e-10)
np.testing.assert_allclose(one['angle'],two['angle'],atol=1e-5)
np.testing.assert_allclose(one['h'][:,5],-two['h'][:,5],atol=1e-6)
study.TRACE=Path('build/trace_strict')
repeat=primary(a,j);study.TRACE=Path('build/trace')
np.testing.assert_allclose(one['angle'],repeat['angle'],atol=1e-5)
print('max angle error, mirror / compiler',np.max(abs(one['angle']-two['angle'])),np.max(abs(one['angle']-repeat['angle'])))
for name in ['Arc','Box-E']:
    b,env=strict_bowl(name)
    examples=json.load(open('data/arc/'+name+'.json'))
    for i in set(e['pose_id'] for e in examples):
        po=poses()[i]
        r,w=setup(po,SEED+500+i,10,24)
        tr=paths(np.vstack([b,surfaces(po),env]),r,24,True)
        for e in examples:
            if i!=e['pose_id']:continue
            np.testing.assert_allclose(e['start'],r[e['packet']])
            actual=tr[e['packet'],e['branch'],:len(e['contacts'])]
            np.testing.assert_allclose(actual,e['contacts'],rtol=1e-6,atol=1e-5)
print('PASS — analytic root, volume, symmetry, build stability and all replay pairs')
