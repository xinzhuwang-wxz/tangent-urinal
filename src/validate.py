from study import np,pack,AREA,table,scene,primary,cases,jets
from arc import ARC,MATCH,BOX,FLAT
PLANS=[ARC,MATCH,BOX,FLAT]
def single(q=20,height=864,y=20,x=0,yaw=0,down=0,moving=0):
    u=(q/5.6 if q<=10 else (10/5.6)*(q/10)**(1/3)) if moving else q/AREA
    return pack(np.array([[x,y,height]]),np.array([yaw]),np.array([down]),np.array([u]),np.array([q]),np.ones(1))

def nondim(j,o,p):
    w=j['w']/j['w'].reshape(j['n'],-1).sum(1).repeat(len(j['w'])//j['n'])
    hit=o['hit']
    w=w*hit;w=w/w.sum()
    U=o['speed'];vn=o['vn']
    out=[]
    for kind,rho,mu,sigma in [('warm',1015,.000842,.059),('cool',1015,.001086,.067),
                                  ('water',998,.001002,.0728)]:
        for state,d in [('column',np.sqrt(4*j['q']*1e-6/(np.pi*U))),
                        ('drops4.4',.0044),('drops7.2',.0072)]:
            Re=rho*U*d/mu;We=rho*U*U*d/sigma;Wn=rho*vn*vn*d/sigma
            row=dict(plan=p.name,fluid=kind,state=state,We_in_plate_range=w[(We>=340)&(We<=1400)].sum())
            for key,b in [('Re',Re),('We',We),('Wn',Wn),('Fr',U/np.sqrt(9.81*np.maximum(d,1e-12)))]:
                idx=np.argsort(b); idx=idx[w[idx]>0]
                for pc,val in zip([10,50,90],np.interp([.1,.5,.9],np.cumsum(w[idx]),b[idx])):
                    row[key+str(pc)]=val
            out.append(row)
    return out


if __name__=='__main__':
    rows=[]
    j=jets(cases(1536,74091))
    for p in PLANS:rows.extend(nondim(j,primary(scene(p),j),p))
    table('data/regimes.csv',rows)
