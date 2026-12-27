"""Clothed standing surrogate. Angles measured with respect to +y, z up (mm)."""
import numpy as np
from dataclasses import dataclass
from shape import grid_faces
from pathlib import Path

LABELS={10:'shoe',11:'shin',12:'trousers',13:'jacket',14:'hand',15:'head'}
@dataclass(frozen=True)
class Pose:
    z:int=864
    y:int=20
    x:int=0
    wide:int=0

def person(pose,steps=24):
    """Closed, overlapping garment volumes. Test the first surface as a union."""
    V=[];F=[];regions=[]
    def loft(tag,rings,turn=0,power=1):
        start=sum(map(len,V))
        z,x,y,a,b=np.array(rings,dtype=float).T
        th=np.arange(steps)*2*np.pi/steps
        def expo(q):return np.sign(q)*abs(q)**power
        dx=a[:,None]*expo(np.cos(th));dy=b[:,None]*expo(np.sin(th))
        cs=np.cos(turn);sn=np.sin(turn)
        pts=np.stack((x[:,None]+cs*dx+sn*dy,y[:,None]-sn*dx+cs*dy,z[:,None]+0*dx),-1)
        ids=np.arange(len(rings)*steps).reshape(-1,steps)+start
        caps=np.array([[x[0],y[0],z[0]],[x[-1],y[-1],z[-1]]])
        V.append(np.vstack([pts.reshape(-1,3),caps]))
        loops=grid_faces(np.column_stack([ids,ids[:,0]]) .T)
        center=ids[-1,-1]+1
        fs=np.vstack((loops,
            np.stack([ids[0],np.full(steps,center),np.roll(ids[0],-1)],1),
            np.stack([ids[-1],np.roll(ids[-1],-1),np.full(steps,center+1)],1)))
        F.append(fs);regions.extend([tag]*len(fs))
    w=pose.wide;stance=112+43*w;cloth=9*w
    for s in [-1,1]:
        ankle=-215-(14*w if s<0 else 0)
        toe=.11+.09*w
        # Footwear: flared sole, toe box, instep and ankle collar.
        loft(10,[(z,s*(stance+np.sin(toe)*y),ankle+np.cos(toe)*y,a,b)
              for z,y,a,b in [(0,71,52,139),(6,71,58,145),(18,71,58,145),
                 (22,71,55,143),(38,70,55,140),(54,65,54,129),
                 (65,48,52,109),(78,26,50,85),(95,3,48,61),(108,0,46,56)]],s*toe,.81)
        loft(11,[(z,s*(stance-x*w),ankle+dy,a+cloth,b+cloth) for z,x,dy,a,b in
           [(85,0,0,61,68),(103,0,0,64,71),(133,1,0,61,65),(178,3,-4,57,61),
           (298,9,-5,65,72),(384,13,7,68,75),(470,17,16,65,70),(510,20,17,67,72)]])
        loft(12,[(z,s*(stance+(target-stance)*(z-480)/370),y,a+cloth*.55,b+cloth)
                 for z,target,y,a,b in [(480,90,-199,67,72),(535,92,-198,70,77),
                   (644,91,-203,75,86),(756,89,-207,85,97),(850,83,-208,90,109),(923,78,-210,86,108)]])
    loft(12,[(802,0,-213,134,91),(830,0,-213,163,106),(869,0,-213,178,120),
              (936,0,-209,173,121),(985,0,-208,165,112)])
    # Torso leans slightly toward the wall. Shoulders, elbows and wrists vary by pose.
    loft(13,[(913,0,-205,178,122+cloth),(931,0,-205,182,123+cloth),(959,0,-203,177,116+cloth),
        (1045,0,-200,172,111+cloth),(1160,0,-193,175,117+cloth),(1280,0,-182,199,127+cloth),
        (1368,0,-171,208,131+cloth),(1420,0,-166,206,120),(1460,0,-164,157,96),(1484,0,-161,80,75)])
    for s in [-1,1]:
        active=s>0 or w==0
        if active:
            arm=[(930,107,-83,46,48),(965,123,-93,49,52),(1010,166,-112,52,55),
                 (1085,211,-143,58,66),(1120,218,-149,60,66)]
            loft(14,[(823,s*52,-51,17,21),(839,s*57,-50,28,29),(882,s*68,-55,35,33),
                      (910,s*83,-67,38,33),(962,s*111,-87,31,30)])
        else:
            arm=[(819,230,-177,43,49),(870,228,-168,46,53),(1010,226,-169,54,59),
                 (1085,219,-165,57,62),(1120,218,-164,62,67)]
            loft(14,[(667,s*223,-143,14,25),(685,s*225,-149,22,34),(773,s*231,-166,32,49),
                    (806,s*231,-170,31,35),(847,s*230,-176,30,31)])
        arm+=[(1210,217,-162,64,75),(1332,211,-168,66,78),(1405,201,-168,61,72),
              (1440,192,-166,51,62),(1467,182,-166,20,31)]
        loft(13,[(z,s*x,y,a,b) for z,x,y,a,b in arm])
    loft(15,[(1450,0,-155,66,65),(1510,0,-146,57,61),(1580,0,-138,59,66)])
    loft(15,[(1510,0,-72,24,29),(1535,0,-86,53,65),(1577,0,-111,68,90),
        (1620,0,-120,78,98),(1660,0,-128,80,100),(1700,0,-130,72,91),
        (1735,0,-133,55,69),(1751,0,-133,29,37),(1755,0,-133,9,11)])
    loft(15,[(1588,0,-33,9,20),(1603,0,-29,15,27),(1635,0,-38,9,17)])
    v=np.vstack(V)*(pose.z/864)
    v[:,:2]+=[pose.x,pose.y]
    return v,np.vstack(F),np.array(regions)

def surfaces(p):
    v,f,r=person(p)
    return np.column_stack([v[f].reshape(-1,9),r])

def environment(extension=0.):
    # High rear wall with clearance, hard floor, and an absorbing drain opening.
    def quad(a,b,c,d,tag):return [[*a,*b,*c,tag],[*a,*c,*d,tag]]
    out=quad((-4000,-5000,0),(4000,-5000,0),(4000,460,0),(-4000,460,0),20)
    out+=quad((-4000,460,0),(4000,460,0),(4000,460,3000),(-4000,460,3000),21)
    r=np.arange(65)*np.pi/32
    pts=np.stack([25*np.cos(r),(66-extension)+25*np.sin(r),310+0*r],1)
    out+=[[0,66-extension,310,*a,*b,5] for a,b in zip(pts[:-1],pts[1:])]
    return np.array(out,float)

def wavefront(p,path):
    v,f,t=person(p,32)
    with open(path,'w') as stream:
        stream.write('# mm, z up, clothed impact surrogate\n')
        for x,y,z in v:stream.write('v %.5f %.5f %.5f\n'%(x,y,z))
        prev=0
        for (a,b,c),k in zip(f+1,t):
            if k!=prev:stream.write('g '+LABELS[k]+'\n')
            prev=k
            stream.write('f %d %d %d\n'%(a,b,c))

if __name__=='__main__':
    wavefront(Pose(),'models/standing-mm.obj')
