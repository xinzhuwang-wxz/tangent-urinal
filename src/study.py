"""Simulation core. Run from repository root. Lengths in mm unless specified."""
import csv, itertools, math, subprocess
from pathlib import Path
from dataclasses import asdict
import numpy as np
from shape import Plan,mesh,metrics,HOLE,BASE,CY,TOP,T,LIP,W

TRACE=Path('build/trace')
FLAT=Plan('Flat')
G=9810.
AREA=np.pi*7*2.5/4
BINS=24

def table(path,rows):
    rows=list(rows)
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:repr(float(v)) if isinstance(v,(np.floating,float)) else v for k,v in row.items()})

def cases(n,seed,stress=False):
    # Columns specify independent scenario choices, not a population model.
    rng=np.random.default_rng(seed)
    def un(a,b): return rng.uniform(a,b,n)
    def norm(sd,cap): return np.clip(rng.normal(0,sd,n),-cap,cap)
    i=np.arange(n)
    return dict(id=i,moving=i%2,height=un(680,1000) if stress else un(760,960),
        depth=un(-125,60) if stress else un(-55,35),
        lateral=norm(48,105) if stress else norm(26,70),
        yaw=norm(15,38) if stress else norm(7,20),
        down=un(-12,42) if stress else un(-5,23),
        peak=un(4,38) if stress else un(12,32),area_scale=un(.8,1.2),
        volume=un(150,450),rise=un(.18,.39),fall=un(.40,.57),
        phase=un(0,2*np.pi),split=(i%5==0).astype(int))

def jets(c,bins=BINS):
    # Row order: event, time, branch. The split occurs after the effective outlet.
    t=(np.arange(bins)+.5)/bins
    def col(k):return c[k][:,None]
    r,f=col('rise'),col('fall')
    wave=np.minimum(1,np.minimum(t/r,(1-t)/f))
    q=col('peak')*wave
    volume=col('volume')
    dt=volume/q.sum(1,keepdims=True)
    u=np.where(col('moving')==1,np.where(q<=10,q/5.6,(10/5.6)*(q/10)**(1/3)),q/AREA)/col('area_scale')
    a=2*np.pi*t+col('phase')
    def both(arr):return np.stack([arr+0*q,arr+0*q],2)
    yaw=both(col('yaw')+2.5*np.sin(1.5*a))+col('split')[:,:,None]*np.array([-2.,8.])
    down=both(col('down')+2*np.cos(a)+12*t**6)+col('split')[:,:,None]*np.array([0,6])
    xyz=np.stack([both(col('lateral')+4*np.sin(a)),both(col('depth')),both(col('height'))],3)
    weights=np.stack([1-.2*col('split'),.2*col('split')],2)
    return pack(xyz,yaw,down,both(u),both(q)*weights,both(dt)*both(q)*weights)

def pack(xyz,yaw,down,u,q,w):
    a,b=np.radians(yaw),np.radians(down)
    vel=np.stack([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),-np.sin(b)],-1)*u[...,None]*1000
    return dict(rays=np.concatenate([xyz,vel],-1).reshape(-1,6),q=q.ravel(),w=w.ravel(),n=len(xyz))

def trace(tris,rays):
    raw=subprocess.run([str(TRACE),str(len(tris)),str(len(rays))],
         input=tris.tobytes()+np.ascontiguousarray(rays,dtype=np.float64).tobytes(),
         stdout=subprocess.PIPE,check=True).stdout
    return np.frombuffer(raw,dtype=np.float64).reshape(-1,8)

def scene(p,refine=1):
    v,f,tag=mesh(p,refine)
    return np.column_stack([v[f].reshape(-1,9),tag])

def dot(x,y):return np.sum(x*y,axis=-1)
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)

def reference_planes(tris):
    # Front projection, crest elevation and drain location are independent design dimensions.
    rim=tris[tris[:,9]==4,:9].reshape(-1,3)
    throat=tris[tris[:,9]==5,:9].reshape(-1,3)
    front=rim[:,1].min()
    lip=rim[rim[:,1]<=front+T+1.e-4,2].max()
    center=.5*(throat[:,1].min()+throat[:,1].max())
    return float(front),float(lip),float(center)

def primary(tris,j):
    rays=j['rays']
    h=trace(tris,rays)
    t,tag=h[:,0],h[:,1].astype(int)
    # A ray passing through the aperture can also strike the inner drain tube.
    td=(rays[:,5]+np.sqrt(rays[:,5]**2+2*G*(rays[:,2]-BASE)))/G
    _,_,center=reference_planes(tris)
    d=rays[:,:2]+td[:,None]*rays[:,3:5]-[0,center]
    drain=(tag==5)|((tag==0)&(np.linalg.norm(d,axis=1)<=HOLE))
    miss=((tag==0)|(tag==6))&~drain
    tag[drain]=5
    hit=(tag>=1)&(tag<=4)
    v=rays[:,3:].copy();v[:,2]-=G*t
    v/=1000
    vn=np.abs(dot(h[:,2:5],v))*hit
    speed=np.linalg.norm(v,axis=1)
    angle=np.degrees(np.arcsin(np.clip(vn/speed,0.,1.)))
    return dict(h=h,v=v,vn=vn,speed=speed,angle=angle,tag=tag,hit=hit,miss=miss)

def aggregate(j,x):
    a=x.reshape(j['n'],-1);w=j['w'].reshape(j['n'],-1)
    return np.sum(a*w,1)/w.sum(1)

def summary(j,out):
    def avg(x):return aggregate(j,x)
    a=out['angle']
    hit=out['hit']
    loss=avg(out['miss'])
    e=avg(.5*out['vn']**2)
    return dict(miss=loss,drain=avg(out['tag']==5),rim=avg(out['tag']==4),
        cut25=avg(a>25),cut30=avg(a>30),cut35=avg(a>35),cut45=avg(a>45),
        energy=e,mean_angle=avg(a),hit=avg(hit),
        screen=avg((a>30).astype(float)+.25*(a>45)+.15*.5*out['vn']**2)+2*loss)

def weighted_q(j,out,q):
    w=j['w']/j['w'].reshape(j['n'],-1).sum(1).repeat(len(j['w'])//j['n'])
    w=w*out['hit']
    i=np.argsort(out['angle'])
    return np.interp(q,np.cumsum(w[i])/w.sum(),out['angle'][i])
