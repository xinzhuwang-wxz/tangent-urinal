"""Arc assembly. Components in mm, in installation coordinates. No CAD package required."""
import json
from math import pi,sin,cos
import numpy as np
from pathlib import Path
from shape import mesh,grid_faces
from arc import ARC as FINAL
from study import table

def clean(v,f):
    v,inv=np.unique(np.round(np.asarray(v),7),axis=0,return_inverse=True)
    f=inv[np.array(f)]
    tri=v[f]
    vol=(tri[:,0]*np.cross(tri[:,1],tri[:,2])).sum()/6
    if vol<0:f=f[:,::-1]
    return v,f

def loft(rings,cycle=False):
    rings=np.asarray(rings)
    n,k,_=rings.shape
    ids=np.arange(n*k).reshape(n,k)
    if cycle:ids=np.vstack([ids,ids[0]])
    f=grid_faces(np.column_stack([ids,ids[:,0]]))
    if not cycle:
        for i in [0,-1]:
            cap=np.stack([np.full(k-2,ids[i,0]),ids[i,1:-1],ids[i,2:]],1)
            f=np.vstack((f,cap[:,::-1] if i==-1 else cap))
    return clean(rings.reshape(-1,3),f)

def block(x,y,z,dx,dy,dz):
    corners=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*[dx/2,dy/2]+[x,y]
    return loft([np.column_stack((corners,np.full(4,z+h))) for h in [-dz/2,dz/2]])

def square_tube(x,y0,y1,z=260):
    def ring(y,r):
        return [[x+i*r,y,z+j*r] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return loft([ring(y0,15),ring(y1,15),ring(y1,13),ring(y0,13)],True)

def drilled(center,dx,dy,dz,n,r,angle=0):
    # Equally spaced through holes in a plate. Local drilling points down and +y.
    pts=[];faces=[]
    step=dx/n
    a=np.arange(48)*2*pi/48;cs,sn=np.cos(a),np.sin(a)
    outer=np.column_stack((cs/np.maximum(abs(cs),abs(sn)),sn/np.maximum(abs(cs),abs(sn))))*[step/2,dy/2]
    for i in range(n):
        loops=[]
        for zz,inside in [(-dz/2,False),(-dz/2,True),(dz/2,True),(dz/2,False)]:
            xy=np.column_stack((cs*r,sn*r/cos(angle)-zz*np.tan(angle))) if inside else outer
            loops.append(np.column_stack((xy+[(i+.5)*step-dx/2,0],np.full(len(a),zz)))+center)
        idx=np.arange(4*len(a)).reshape(4,-1)+len(pts)
        pts.extend(np.vstack(loops))
        faces.extend(grid_faces(np.column_stack((idx,idx[:,0]))))
        for j in range(len(a)):
            t=(j+1)%len(a)
            if (i>0 and max(outer[j,0],outer[t,0]) < -step/2+1e-6) or (i<n-1 and min(outer[j,0],outer[t,0])>step/2-1e-6):continue
            faces.extend([[idx[-1,j],idx[0,j],idx[0,t]],[idx[0,t],idx[-1,t],idx[-1,j]]])
    return clean(pts,faces)

def lathe(rz,cy=26):
    a=np.arange(96)*2*pi/96
    return loft([np.column_stack((r*np.cos(a),cy+r*np.sin(a),np.full(len(a),z))) for r,z in rz],True)

def rotate_y(part,x,y,z):
    v,f=part
    return np.column_stack((v[:,0],v[:,2],-v[:,1]))+[x,y,z],f

def trap():
    # U-bend on y-z plane. Pipe centre starts vertical down, ends with 2% fall.
    path=[(26,250,0,-1)]
    for a in np.linspace(-pi,0,65):
        path.append((78+52*cos(a),126+52*sin(a),-sin(a),cos(a)))
    for a in np.linspace(pi,pi/2,33):
        path.append((190+60*cos(a),140+60*sin(a),sin(a),-cos(a)))
    path.extend([(210,199.8,1,-.02),(460,194.8,1,-.02)])
    th=np.arange(96)*2*pi/96
    def ring(data,r):
        y,z,ty,tz=data
        a=np.arctan2(tz,ty)
        return np.column_stack((r*np.cos(th),y-r*np.sin(th)*sin(a),z+r*np.sin(th)*cos(a)))
    return loft([ring(c,25) for c in path]+[ring(c,20) for c in path[::-1]],True)

def parts():
    pieces=[]
    def part(code,kind,what,vf):
        v,f=vf
        pieces.append((code,kind,what,v,f))
    for hand in [-1,1]:
        suffix='L' if hand<0 else 'R'
        x=hand*140
        # wall plates drilled in z at 230, 370, 510, 650. Support lug at z=560.
        v,f=drilled((0,0,0),560,60,8,4,6)
        part('B1'+suffix,'steel','wall plate', (v[:,[1,2,0]]+[x,456,440],f))
        part('B2'+suffix,'steel','lower 30x30x2 rail',square_tube(x,-14,452))
        part('B3'+suffix,'steel','rear stop',square_tube(x,419,452,560))
        part('B4'+suffix,'steel','rear spreader',block(x,417,560,44,4,64))
        part('B5'+suffix,'rubber','bonding pad',block(x,413,560,42,4,62))
        for j,y in enumerate((18,245)):
            a=np.arange(48)*2*pi/48
            xx=x+19*np.cos(a);yy=y+19*np.sin(a)
            ztop=299+.135*(np.hypot(xx,yy-26)-25)
            def foot(za,zb):return loft([np.column_stack((xx,yy,np.broadcast_to(q,xx.shape))) for q in (za,zb)])
            part('B6'+suffix+str(j),'polymer','profiled saddle',foot(275,ztop-4))
            part('B7'+suffix+str(j),'rubber','compliant seat',foot(ztop-4,ztop))
        part('B8'+suffix,'polymer','rail end plate',block(x,-15.5,260,30,3,30))
        for j,h in enumerate([230,370,510,650]):
            part('B9'+suffix+str(j),'steel','M10 head and clearance shank',
                 rotate_y(lathe([(1,0),(8,0),(9,1),(9,6),(5,6),(5,14),(1,14)],0),x,446,h))
    # Under-mounted drain leaves no strainer boss or water pool in the wetted cavity.
    part('C1','rubber','tapered bonded gasket',lathe([(25.5,299.0675),(39,300.89),(39,295),(25.5,295)]))
    part('C2','steel','transition socket',lathe([(25.5,295),(39,295),(39,288),(32,288),
             (32,225),(27,225),(27,250),(20,250),(20,281)]))
    part('C3','rubber','pipe seal',lathe([(25,225),(27,225),(27,250),(25,250)]))
    part('C4','pipe','50 OD 40 ID return bend',trap())
    # Box-section manifold. Bottom and back are drilled before welding.
    part('D1','steel','wash bar 21 outlets',drilled((0,254,1120),336,30,4,21,1.1,.39479))
    part('D2','steel','wash bar lid',block(0,254,1144,336,30,4))
    part('D3','steel','wash bar front',block(0,241,1132,336,4,20))
    part('D4','steel','wash bar back',rotate_y(drilled((0,0,0),336,20,4,1,7),0,267,1132))
    for hand in (-1,1):
        s='L' if hand<0 else 'R'
        part('D5'+s,'steel','wash bar end',block(hand*166,254,1132,4,22,20))
        part('D6'+s,'steel','wash bar arm',rotate_y(lathe([(7,0),(7,185),(5,185),(5,0)],0),hand*135,269,1132))
        part('D7'+s,'steel','upper wall flange',rotate_y(drilled((0,0,0),90,34,6,2,5),hand*135,457,1132))
        for j in [-1,1]:
            part('D9'+s+str((j+1)//2),'steel','M8 head and clearance shank',
                   rotate_y(lathe([(1,0),(7,0),(8,1),(8,5),(4,5),(4,11),(1,11)],0),hand*135+j*22.5,449,1132))
    part('D8','steel','feed pipe',rotate_y(lathe([(9,0),(9,191),(7,191),(7,0)],0),0,269,1132))
    return pieces

def write_obj(path,parts):
    with open(path,'w') as s:
        i=1
        s.write('# Tangent Arc | mm | world coordinates, +z up\n')
        for code,kind,what,v,f in parts:
            s.write('o '+code+'_'+kind+'\n')
            for x,y,z in v:s.write('v %.7f %.7f %.7f\n'%(x,y,z))
            for a,b,c in f+i:s.write('f %d %d %d\n'%(a,b,c))
            i+=len(v)
def export():
    ps=parts();rows=[]
    for code,kind,what,v,f in ps:
        tri=v[f]
        vol=np.sum(tri[:,0]*np.cross(tri[:,1],tri[:,2]))/6
        edges=np.vstack([f[:,[i,(i+1)%3]] for i in range(3)])
        a=edges[:,0]*len(v)+edges[:,1];b=edges[:,1]*len(v)+edges[:,0]
        assert vol>0 and len(np.unique(a))==len(a) and np.array_equal(np.sort(a),np.sort(b)),code
        assert np.min(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1))>1e-9,code
        rows.append(dict(part=code,material=kind,item=what,cm3=vol/1000,
                  **{k:round(x,4) for k,x in zip(['x0','y0','z0','x1','y1','z1'],[*v.min(0),*v.max(0)])}))
    table('models/parts.csv',rows)
    write_obj('models/fittings-mm.obj',ps)
    print(len(ps),'closed parts')
if __name__=='__main__':export()
