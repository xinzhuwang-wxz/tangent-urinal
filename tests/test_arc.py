"""Release gate for the integrated shell, including all matched comparisons."""
import sys,struct,csv,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from shape import mesh,metrics
from arc import ARC,MATCH
from locked import poses
from gate import summarize
from arc_stress import stress_poses

def load(file):
    with open('data/'+file+'.csv') as f:
        return [{k:v if k in ('plan','other','metric','probe') or v=='NA' else float(v) for k,v in r.items()}
                for r in csv.DictReader(f)]

def validate(file,n):
    rows=load(file+'_pose');summary=load(file)
    assert len(rows)==n*4*2,(file,len(rows))
    for plan in ('Arc','Box-E','Flat','Box'):
        for fast in (0,1):
            panel=[r for r in rows if r['plan']==plan and r['fast']==fast]
            assert len(panel)==n
            for i,r in enumerate(panel):
                assert i==r['pose']
                for keys in [('shoe','shin','trousers','jacket','hand','head'),('g0','g1','g2','g3','g4','g5')]:
                    assert abs(sum(r[k] for k in keys)-r['index'])<1e-12
                assert abs(r['garment']-sum(r[k] for k in ['shin','trousers','jacket']))<1e-12
    for r in summary:
        def sample(p):return np.array([v[r['metric']] for v in rows if v['plan']==p and v['fast']==r['fast']])
        x,y=sample('Arc'),sample(r['other'])
        np.testing.assert_allclose([x.mean(),y.mean()],[r['Arc'],r['base']],rtol=1e-10,atol=1e-14)
        assert (x<y).sum()==r['lower'] and (x>y).sum()==r['higher']
    return rows, summary

def main():
    v,f,t=mesh(ARC,2)
    m=metrics(v,f)
    assert m['triangles']==230328
    np.testing.assert_allclose(m['extent_mm'],[452,475,801],atol=.01)
    b=Path('models/Arc-mm.stl').read_bytes()
    assert struct.unpack('<I',b[80:84])[0]==len(f)
    tri=np.frombuffer(b[84:],dtype=[('normal','<f4',(3,)),('xyz','<f4',(3,3)),('flag','<u2')])
    np.testing.assert_array_equal(tri['xyz'],v[f].astype('f'))
    for suffix in ['glb','blend']:assert Path('models/Arc.'+suffix).stat().st_size>500000
    with open('models/Arc.glb','rb') as glb:
        a,b,c,n=struct.unpack('<4sIII',glb.read(16))
        assert a==b'glTF' and b==2 and glb.read(4)==b'JSON'
        assert len(json.loads(glb.read(n))['meshes'])==48
    # One connected shell
    links=np.column_stack((f.ravel(),np.roll(f,1,axis=1).ravel()))
    component=np.arange(len(v))
    for i in range(200):
        lo=np.minimum(component[links[:,0]],component[links[:,1]])
        np.minimum.at(component,links[:,0],lo);component=component[component]
        if component.max()==0:break
    assert component.max()==0
    # Same outline and drainage location, distinct rear script and nose cross-section.
    w,g,tags=mesh(MATCH,2)
    np.testing.assert_allclose(np.ptp(v,axis=0),np.ptp(w,axis=0),atol=.01)
    for a,tr,reg in ((v,f,t),(w,g,tags)):
        ring=a[np.unique(tr[reg==5])]
        np.testing.assert_allclose(np.hypot(ring[:,0],ring[:,1]-26),25)
    pose=poses()
    rows,table=validate('confirm',len(pose))
    assert len(set(pose))==len(pose)
    for r in rows:
        p=pose[int(r['pose'])]
        assert [p.z,p.y,p.x,p.wide]==[r[k] for k in ['z','y','x','wide']]
    validate('arc/stress',len(stress_poses()))
    checks=[r for r in table if r['metric']=='index']
    assert {(r['fast'],r['other']) for r in checks}=={(x,p) for x in (0,1) for p in ('Box','Box-E','Flat')}
    assert len(checks)==6
    for r in checks:
        assert abs(1-r['Arc']/r['base']-r['reduction'])<1.e-9
        print('Arc vs',r['other'],'fast',r['fast'],'reduction',round(r['reduction']*100,3),'%')
        assert r['reduction']>=.30 and r['hi']<0
    print('PASS — connected shell, matched geometry, body scores and six release criteria')
if __name__=='__main__':main()
