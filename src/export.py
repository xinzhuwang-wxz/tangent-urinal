"""Generate millimetre STL, DXF, control samples and self-contained browser lab."""
import base64,json,struct
from pathlib import Path
from dataclasses import asdict
import numpy as np
from shape import mesh,metrics,profile,BASE,CY,HOLE,G,T,W,C
from study import FLAT,scene,trace,unit,table


from arc import ARC as FINAL,BOX
from arc import ARC,MATCH
from body import person,Pose,wavefront
from assembly import parts,export as fittings

def stl(path,vertices,f):
    tri=vertices[f]
    rows=np.empty(len(f),dtype=[('normal','<f4',(3,)),('triangle','<f4',(3,3)),('attribute','<u2')])
    rows['normal']=unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    rows['triangle']=tri
    rows['attribute']=0
    with open(path,'wb') as stream:
        stream.write(b'Tangent | mm | datum z=0 floor | inner liner'.ljust(80,b' '))
        stream.write(struct.pack('<I',len(f)))
        stream.write(rows.tobytes())

def export_dxf(FINAL):
    # XY template of vertical walls closed by the low lip. DXF R12.
    d=[]
    def emit(*pairs):
        d.extend(map(str,pairs))
    emit(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1009',0,'ENDSEC',0,'SECTION',2,'ENTITIES')
    def poly(layer,pts):
        emit(0,'POLYLINE',8,layer,66,1,70,1,10,0,20,0,30,0)
        for x,y in pts:
            emit(0,'VERTEX',8,layer,10,'%.6f'%x,20,'%.6f'%y,30,0)
        emit(0,'SEQEND',8,layer)
    b=profile(FINAL,8)
    b[:,1]-=FINAL.extension
    for dist,layer in [(0,'INNER_MM'),(T,'OUTER_MM')]:
        r=C+dist
        pts=list(b[:,:2]+b[:,2:]*dist)
        for a in np.linspace(0,-np.pi/2,129):
            pts.append((W-C+r*np.cos(a),C+r*np.sin(a)-FINAL.extension-FINAL.reach))
        for a in np.linspace(-np.pi/2,-np.pi,129):
            pts.append((-W+C+r*np.cos(a),C+r*np.sin(a)-FINAL.extension-FINAL.reach))
        poly(layer,pts)
    emit(0,'CIRCLE',8,'DRAIN',10,0,20,int(CY-FINAL.extension),30,0,40,int(HOLE))
        # R12 has no reliable unit field. Import in millimetres.
    emit(0,'ENDSEC',0,'EOF')
    Path('models/'+FINAL.name+'-plan-mm.dxf').write_text('\n'.join(d)+'\n')
    z=np.linspace(380.,1094.5,141)
    soft=lambda u:np.where(u>40,u,np.maximum(0,u+40)**2/160)
    table('models/'+FINAL.name+'-back.csv',[dict(z=h,y=400.-FINAL.lean*(soft(h-FINAL.knee)-soft(h-FINAL.stop)),x=0) for h in z])

def normals(v,f):
    tri=v[f]
    n=unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    total=np.zeros_like(v)
    for i in range(3):
        a=unit(tri[:,(i+1)%3]-tri[:,i]);b=unit(tri[:,(i+2)%3]-tri[:,i])
        angles=np.arccos(np.clip(np.sum(a*b,axis=1),-1,1))
        np.add.at(total,f[:,i],n*angles[:,None])
    return unit(total)

def ao(p,v,f,n,k=36):
    # Cosine-weighted near-field visibility on the surface; rendering only.
    b=unit(np.cross(n,np.where((abs(n[:,2])>.9)[:,None],np.array([1,0,0]),np.array([0,0,1]))))
    c=np.cross(n,b)
    z=(np.arange(k)+.5)/k
    phi=2*np.pi*.61803398875*np.arange(k)
    direction=np.sqrt(z)[None,:,None]*n[:,None,:]+np.sqrt(1-z)[None,:,None]*(
            np.cos(phi)[None,:,None]*b[:,None,:]+np.sin(phi)[None,:,None]*c[:,None,:])
    origins=np.broadcast_to((v+n*.15)[:,None,:],direction.shape)
    rays=np.concatenate([origins,direction*1.e7],axis=2).reshape(-1,6)
    tris=scene(p)
    dist=np.concatenate([trace(tris,r)[:,0] for r in np.array_split(rays,6)])*1.e7
    value=np.where(dist<0,1.,1-np.exp(-np.maximum(0,dist)/240.)).reshape(-1,k).mean(1)
    for _ in range(2):
        val=np.bincount(f.ravel(),weights=np.repeat(np.mean(value[f],1),3))/np.bincount(f.ravel())
        value=.55*value+.45*val
    return value

def export_viewer():
    objects={}
    def encode(arr):return base64.b64encode(arr.tobytes()).decode()
    for p in [ARC,MATCH,BOX,FLAT]:
        v,f,tags=mesh(p)
        assert len(v)<65535
        n=normals(v,f)
        vis=ao(p,v,f,n)
        objects[p.name]=dict(points=encode(v.astype('<f4')),faces=encode(f.astype('<u2')),
             normals=encode(np.round(n*127).astype('i1')),ao=encode(np.round(vis*255).astype('u1')),
             tags=encode(tags.astype('u1')))
    for wide in (0,1):
        v,f,tags=person(Pose(y=0,wide=wide))
        objects['body'+str(wide)]=dict(points=encode(v.astype('<f4')),faces=encode(f.astype('<u2')),
            normals=encode(np.round(normals(v,f)*127).astype('i1')),tags=encode(tags.astype('u1')))
    def fittings_mesh():
        vv=[];ff=[];i=0
        for _,_,_,v,f in parts():
            vv.append(v);ff.append(f+i);i+=len(v)
        v=np.vstack(vv);f=np.vstack(ff)
        assert len(v)<65535
        return dict(points=encode(v.astype('<f4')),faces=encode(f.astype('<u2')),
            normals=encode(np.round(normals(v,f)*127).astype('i1')))
    objects['fix']=fittings_mesh()
    for key in ('Arc','Box-E'):objects[key+'Cases']=json.loads(Path('data/arc/'+key+'.json').read_text())

    Path('build').mkdir(exist_ok=True)
    Path('build/objects.json').write_text(json.dumps(objects,separators=(',',':')))
    template=Path('src/lab.html').read_text()
    Path('lab.html').write_text(template.replace('/*@DATA@*/',json.dumps(objects,separators=(',',':'))))

def export():
    fittings();wavefront(Pose(),'models/standing-mm.obj')
    export_dxf(ARC)
    va,fa,_=mesh(ARC,2)
    stl('models/Arc-mm.stl',va,fa)
    table('models/Arc-crown.csv',[dict(y=-58.5+5.5*np.cos(a)-2.4*np.sin(a)**2,z=596+19*np.sin(a)) for a in np.linspace(0,np.pi,97)])
    Path('models/Arc.json').write_text(json.dumps(dict(**asdict(ARC),unit='mm',
        top_z=1100,drain_center=[0,26,310],drain_diameter=50,
        nominal_thickness=T,fillet=G,**metrics(va,fa)),indent=2)+'\n')
    export_viewer()
if __name__=='__main__':export()
