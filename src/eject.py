"""Post-impact scenarios, not an absolute splash law."""
import numpy as np
from study import reference_planes,G,W,LIP,BASE,T,CY,HOLE,TOP,dot,unit,aggregate,trace

def response(a):
    # Smooth-ish trend used for sensitivity, chosen by eye after Fig 2 (PNAS Nexus).
    return np.interp(a,np.arange(0,91,10),[0,.0,.0,.025,.12,.36,.65,.86,.92,1.])

def fan(out,idx,k=16,model='fan'):
    """Equal-solid-angle hemisphere with rotated azimuth. Pair by packet index."""
    h=out['h'][idx]
    n=h[:,2:5];v=out['v'][idx]
    t=v-dot(v,n)[:,None]*n
    # A fixed reference avoids unstable azimuths at head-on impact.
    ref=np.tile([0.,0.,1.],(len(n),1))
    ref[np.abs(n[:,2])>.95]=[1.,0.,0.]
    b=unit(np.cross(n,ref));c=np.cross(n,b)
    j=np.arange(k)+.5
    phi=2*np.pi*(j*.61803398875+((idx[:,None]*.754877666)%1))
    cos=j[None,:]/k
    radial=b[:,None,:]*np.cos(phi)[:,:,None]+c[:,None,:]*np.sin(phi)[:,:,None]
    R=n[:,None,:]*cos[:,:,None]+np.sqrt(1-cos**2)[:,:,None]*radial
    # speed coefficients are stress parameters, not measurements
    if model=='rebound':
        vel=.78*t[:,None,:]+.38*out['vn'][idx,None,None]*R
    else:
        f,s={'fan':(.50,.18),'slow':(.28,.2),'fast':(.78,0.)}[model]
        vel=s*t[:,None,:]+f*out['speed'][idx,None,None]*R
    pos=h[:,5:]+.01*n
    return np.concatenate([np.broadcast_to(pos[:,None,:],vel.shape),vel*1000],2).reshape(-1,6)

def classify(tris,rays):
    h=trace(tris,rays)
    t,tag=h[:,0],h[:,1]
    # Unobstructed outward crossing of the frontmost plane before a second contact.
    front,lip,center=reference_planes(tris)
    tf=(front-rays[:,1])/np.minimum(-1.e-12,rays[:,4])
    zf=rays[:,2]+tf*(rays[:,5]-.5*G*tf)
    xf=rays[:,0]+rays[:,3]*tf
    gate=(rays[:,4]<0)&(tf>=0)&((tf<t)|(tag==0))&(zf>=lip)&(abs(xf)<W+T)
    # Any free particle still uncaught by floor level, excluding drain aperture.
    td=(rays[:,5]+np.sqrt(np.maximum(0,rays[:,5]**2+2*G*(rays[:,2]-BASE))))/G
    d=rays[:,:2]+td[:,None]*rays[:,3:5]-[0,center]
    escaped=((tag==0)&(np.linalg.norm(d,axis=1)>HOLE))|(tag==6)|gate
    return gate,escaped

def secondary(tris,j,out,k=16,model='fan'):
    indices=np.flatnonzero(out['hit']&(j['w']>0))
    pf=np.zeros_like(j['w']);pe=pf.copy()
    for i in range(0,len(indices),6000):
        ids=indices[i:i+6000]
        samples=fan(out,ids,k,model)
        gate,escaped=classify(tris,samples)
        pf[ids]=gate.reshape(-1,k).mean(1);pe[ids]=escaped.reshape(-1,k).mean(1)
    src=response(out['angle'])
    return dict(source=aggregate(j,src),front=aggregate(j,pf*src),escape=aggregate(j,pe*src),
           unweighted=aggregate(j,pf),sin2_front=aggregate(j,pf*np.sin(np.radians(out['angle']))**2))
