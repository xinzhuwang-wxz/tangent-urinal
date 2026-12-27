"""One-piece liner. All positions in mm, z is height above floor."""
from dataclasses import dataclass
from math import atan, sin, cos, tan, pi, ceil, hypot
from pathlib import Path
import numpy as np

W,D,C=215.,365.,44.       # half width, rear limit and plan corner radius
G,T=16.,11.               # floor fillet and nominal shell thickness
CY,HOLE,BASE=66.,25.,310.
LIP,TOP=450.,1100.         # crest heights (incl. rolled edge)
SLOPE=.135

@dataclass(frozen=True)
class Plan:
    name:str
    depth:float=D
    lip:float=LIP
    lean:float=0.
    knee:float=455.
    stop:float=865.
    extension:float=0.
    reach:float=0.        # move front tangent only, leaving drain & mounting points fixed
    crown:float=T/2       # vertical semi-axis of the continuous front round
    skew:float=0.         # lateral shift of the crown apex in the front cross-section
    dip:float=0.          # smooth center relief on the front edge

def profile(p,refine=1):
    """Back in increasing x, inner wall and outward unit normal. Exact circular arcs."""
    out=[]
    def put(x,y,a):
        out.append((x,y,-sin(a),cos(a)))
    def line(x,y):
        x0,y0=out[-1][:2]
        n=max(1,ceil(hypot(x-x0,y-y0)/18*refine))
        a=np.arctan2(y-y0,x-x0)
        for i in range(1,n+1):
            put(x0+(x-x0)*i/n,y0+(y-y0)*i/n,a)
    def arc(x,y,r,a,b):
        n=max(2,ceil(abs(b-a)*12*refine))
        for v in np.linspace(a,b,n+1)[1:]:
            put(x+r*sin(v),y-r*cos(v),v)
    d=p.depth
    put(-W,d-C,pi/2)
    arc(-W+C,d-C,-C,pi/2,0)
    line(W-C,d)
    arc(W-C,d-C,-C,0,-pi/2)
    return np.array(out)

def grid_faces(idx):
    a,b,c,d=(q.reshape(-1) for q in (idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]))
    return np.concatenate([np.stack([a,b,c],1),np.stack([c,d,a],1)])

class Mesh:
    def __init__(self):
        self.points=[]; self.faces=[]; self.labels=[]; self.n=0
    def vertices(self,xyz):
        v=np.array(xyz).reshape(-1,3)
        idx=np.arange(self.n,self.n+len(v)).reshape(xyz.shape[:-1])
        self.points.append(v); self.n+=len(v)
        return idx
    def add(self,f,label):
        self.faces.append(f);self.labels.append(np.full(len(f),label))
    def strip(self,a,b,label):
        pair=np.stack([a,b],1)
        self.add(grid_faces(np.vstack([pair,pair[:1]]))[:,::-1],label)
    def arrays(self):
        return np.vstack(self.points),np.vstack(self.faces),np.concatenate(self.labels)


def remesh_sides(v,f,tags):
    # The two cheek panels on each face are planar. Keep their sewn boundary
    # and triangulate in yz after bending, without carrying over folded rows.
    faces=[]; regions=[]
    used=np.zeros(len(f),bool)
    for label,width,out in ((1,W,-1),(6,W+T,1)):
        for sign in (-1,1):
            mask=(tags==label)&np.all(abs(v[f,0]-sign*width)<1e-8,1)
            used|=mask
            edges=set()
            for a,b,c in f[mask]:
                for u,w in [(a,b),(b,c),(c,a)]:
                    if (w,u) in edges:edges.remove((w,u))
                    else:edges.add((u,w))
            nxt=dict(edges)
            ids=[min(nxt)]
            while len(ids)<len(edges):ids.append(nxt[ids[-1]])
            assert nxt[ids[-1]]==ids[0] and len(set(ids))==len(ids)
            ids=np.array(ids)
            def cross(a,b):
                return sign*out*(a[...,0]*b[...,1]-a[...,1]*b[...,0])
            tris=[]
            while len(ids)>3:
                p=v[ids,1:]
                a=np.roll(p,1,axis=0); b=np.roll(p,-1,axis=0)
                area=cross(p-a,b-p)
                quality=area/np.sum((a-b)**2+(p-a)**2+(b-p)**2,axis=1)
                for j in np.argsort(-quality):
                    if area[j]<1e-8: raise ValueError('No convex ear on cheek')
                    inside=((cross(p[j]-a[j],p-a[j])>=-1e-9)
                         &(cross(b[j]-p[j],p-p[j])>=-1e-9)
                         &(cross(a[j]-b[j],p-b[j])>=-1e-9))
                    if inside.sum()!=3:continue
                    tris.append(ids[[(j-1)%len(ids),j,(j+1)%len(ids)]])
                    ids=np.delete(ids,j)
                    break
                else:raise ValueError('No valid ear on cheek')
            tris.append(ids)
            faces.append(np.array(tris))
            regions.append(np.full(len(tris),label))
    return np.vstack([f[~used],*faces]),np.concatenate([tags[~used],*regions])


def mesh(p,refine=1):
    m=Mesh()
    b=profile(p,refine)
    # Partition the floor around a square patch for an exactly circular throat.
    xb=b[:,0]-G*b[:,2]
    assert np.all(np.diff(xb)>0)
    more=np.linspace(-32,32,17*refine+1)
    # Keep the longitudinal curves exact at the fillets. Interpolate between samples.
    fresh=[x for x in more if min(abs(x-xb))>0.35 or (abs(x)==32 and min(abs(x-xb))>1e-7)]
    xx=np.sort(np.r_[xb,fresh])
    bb=np.array([np.interp(xx,xb,row) for row in b.T]).T
    # Reconstruct the angle of the normal and the wall from the floor line.
    n=bb[:,2:]; n=n/np.linalg.norm(n,axis=1,keepdims=True)
    back=np.stack([xx,bb[:,1]-G*bb[:,3]],1)
    s=np.clip((np.abs(xx)-(W-C))/(C-G),0,1)*np.sign(xx)
    nf=np.stack([s,-np.sqrt(np.maximum(0,1-s*s))],1)
    front=np.stack([xx,C+(C-G)*nf[:,1]-p.reach],1)
    fy=front[:,1];by=back[:,1]
    y1=np.maximum(fy+7,CY-32)
    y2=np.minimum(by-5,CY+32)
    assert np.all(y2>y1)
    ka,kb=3*refine,16*refine
    y=np.concatenate([np.linspace(fy,y1,ka+1)[:-1],np.linspace(y1,y2,kb+1)[:-1],np.linspace(y2,by,15*refine+1)]).T
    x=np.broadcast_to(xx[:,None],y.shape)
    z=BASE+SLOPE*(np.hypot(x,y-CY)-HOLE)
    grid=np.stack([x,y,z],2)
    l,r=[int(np.argmin(abs(xx-v))) for v in (-32,32)]
    assert abs(xx[l]+32)+abs(xx[r]-32)<1e-6 and min(by[l:r+1])>=CY+37
    rings=[]
    for sign in [1,-1]:
        ids=m.vertices(grid-[0,0,(1-sign)*T/2])
        f=grid_faces(ids)
        mask=np.ones((len(x)-1,x.shape[1]-1),bool)
        mask[l:r,ka:ka+kb]=False
        f=f[np.tile(mask.ravel(),2)]
        m.add(f if sign==1 else f[:,::-1],2 if sign==1 else 6)
        def border(k):
            return np.r_[k[:-1,0],k[-1,:-1],k[:0:-1,-1],k[0,:0:-1]]
        outer=border(ids)
        hole=border(ids[l:r+1,ka:ka+kb+1])
        a=border(np.arange(z.size).reshape(z.shape)[l:r+1,ka:ka+kb+1])
        dx,dy=x.flat[a],y.flat[a]-CY
        dist=np.hypot(dx,dy)
        h=m.vertices(np.stack([dx*HOLE/dist,CY+dy*HOLE/dist,np.full_like(dx,BASE-(1-sign)*T/2)],1))
        if sign==1: m.strip(h,hole,2)
        else: m.strip(hole,h,6)
        rings.append((outer,h))
    # strip(a,b) points inward when a is lower than b around a CCW plan loop.
    m.strip(rings[1][1],rings[0][1],5)
    rid=border(np.arange(z.size).reshape(z.shape))
    base=grid.reshape(-1,3)[rid]
    nr=len(y[0])-2
    normals=np.vstack([nf,np.tile([1.,0.],(nr,1)),n[::-1],np.tile([-1.,0.],(nr,1))])
    assert len(normals)==len(base)
    xy=base[:,:2]+G*normals
    # Low front rail, raised cheeks. The back is always full height.
    side=p.depth
    # Roll the lip in its local normal plane. Two tangent arcs connect each
    # steep cheek to the horizontal front/back. Reparameterize the top loop
    # independently of the floor fillet so small radii are resolved.
    topxy=xy.copy()
    top=np.full(len(xy),p.lip-T/2)
    top[len(nf)+nr:len(nf)+nr+len(n)]=TOP-T/2
    theta=np.zeros(len(xy))
    # Blend the oval front section into the normal rolled edge before the corners.
    heights=np.full(len(xy),T/2)
    q=np.clip((W-C-abs(xy[:len(nf),0]))/48,0,1)
    blend=q*q*(3-2*q)
    heights[:len(nf)]+=(p.crown-T/2)*blend
    top[:len(nf)]-=(p.crown-T/2)*blend+p.dip*np.maximum(0,1-(xy[:len(nf),0]/(W-C))**2)**2
    run=side-2*C+p.reach-p.lean*(p.stop-p.knee); rise=TOP-p.lip
    assert run>T/.72
    R=min(25.,.36*run)
    angle=2*atan(rise/(run+(run*run+rise*(rise-4*R))**.5))
    steps=13*refine
    t=np.linspace(0,angle,steps+1)
    points=np.column_stack((R*np.sin(t),R*(1-np.cos(t))))
    bridge=np.linspace(points[-1],[run,rise]-points[-1],nr+2-2*steps)[1:-1]
    yz=np.vstack((points,bridge,[run,rise]-points[::-1]))[1:-1]
    ta=np.r_[t,np.full(len(bridge),angle),t[::-1]][1:-1]
    for sl in [slice(len(nf),len(nf)+nr),slice(-1,-nr-1,-1)]:
        topxy[sl,1]=C+yz[:,0]-p.reach
        top[sl]+=yz[:,1]
        theta[sl]=ta
    def ring(offset,height):
        return m.vertices(np.column_stack([xy+normals*offset,height]))
    cap_nodes=[]
    def rim(a):
        delta=heights*sin(a)
        pts=topxy+normals*(T/2*(1-cos(a)))
        if p.skew:
            pts[:len(nf),1]-=p.skew*blend*sin(a)**2
        pts[:,1]-=delta*np.sin(theta)
        ids=m.vertices(np.column_stack((pts,top+delta*np.cos(theta))))
        cap_nodes.extend((ids[len(nf):len(nf)+nr],ids[-nr:]))
        return ids
    prev=rings[0][0]
    def advance(k,tag):
        nonlocal prev
        m.strip(prev,k,tag); prev=k
    for a in np.linspace(0,pi/2,10*refine+1)[1:]:
        advance(ring(G*(sin(a)-1),base[:,2]+G*(1-cos(a))),3)
    def wall(offset,reverse,tag):
        if not p.lean: return
        low=np.column_stack((xy+normals*offset,base[:,2]+G))
        high=np.column_stack((topxy+normals*offset,top))
        for t in np.linspace(0,1,32*refine+1)[1:-1]:
            f=1-t if reverse else t
            advance(m.vertices((1-f)*low+f*high),tag)
    wall(0,False,1)
    advance(rim(0),1)
    # Increase angular resolution for the higher aspect ratio at the center front.
    segments=12*refine*max(1,ceil(p.crown/(T/2)))
    for a in np.linspace(0,pi,segments+1)[1:]:
        advance(rim(a),4)
    wall(T,True,6)
    advance(ring(T,base[:,2]+G),6)
    for a in np.linspace(pi/2,0,10*refine+1)[1:-1]:
        advance(ring((G+T)*sin(a)-G,base[:,2]+G-(G+T)*cos(a)),6)
    advance(rings[1][0],6)
    v,f,tags=m.arrays()
    if p.lean:
        def soft(u):
            return np.where(u>40,u,np.maximum(0,u+40)**2/160)
        travel=p.lean*(soft(v[:,2]-p.knee)-soft(v[:,2]-p.stop))
        assert max(travel)<side-2*C+p.reach-5
        travel[np.concatenate(cap_nodes)]=0
        v[:,1]-=travel*np.clip((v[:,1]-C+p.reach)/(side-2*C+p.reach),0,1)
    if p.lean: f,tags=remesh_sides(v,f,tags)
    v[:,1]-=p.extension
    used,remap=np.unique(f.ravel(),return_inverse=True)
    return v[used],remap.reshape(f.shape),tags

def metrics(v,f):
    tri=v[f]
    cr=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area=np.linalg.norm(cr,axis=1)/2
    edges=np.concatenate([f[:,[i,(i+1)%3]] for i in range(3)])
    key=edges[:,0]*len(v)+edges[:,1]
    rev=edges[:,1]*len(v)+edges[:,0]
    assert len(np.unique(key))==len(key) and np.array_equal(np.sort(key),np.sort(rev))
    assert len(v)-len(key)//2+len(f)==0
    volume=(tri[:,0]*cr).sum()/6
    assert area.min()>1e-9 and volume>0,(area.min(),volume)
    return dict(triangles=len(f),vertices=len(v),min_mm2=float(area.min()),litres=float(volume/1e6),
                extent_mm=np.ptp(v,axis=0).tolist(),surface_m2=float(area.sum()/1e6))
