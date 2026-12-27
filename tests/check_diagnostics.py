"""Geometric landmarks that must agree across analytical and drag calculations."""
import sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from arc import plans
from study import reference_planes,scene
import numpy as np
from probes import drag
expected={'Arc':(-64,615,26),'Box-E':(-64,615,26),'Box':(-51,555,26),'Flat':(-11,450,66)}
for name,p in plans().items():
    for level in [1,2]:
        tri=scene(p,level)
        front,lip,cy=reference_planes(tri)
        np.testing.assert_allclose([front,lip,cy],expected[name],atol=1e-7)
        # A low outbound packet must recontact the inner wall. The high one clears.
        r=np.array([[0.,60.,lip-35,0.,-2500.,0.],[0.,60.,lip+140,0.,-2500.,0.],
                    [0.,cy,700.,0.,0.,-1400.]])
        result=drag(tri,r,1.,.002)
        assert int(result[0,1])==1 and int(result[0,11])==0
        assert int(result[1,11])==1
        assert int(result[2,1])==5
print('PASS — matched front plane, crest elevation, aperture and drag gates')
