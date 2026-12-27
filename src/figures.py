"""Generate bilingual data figures. Units and input cohorts are defined in figures/README.md."""
import csv,math,base64,struct,zlib,subprocess,sys
from html import escape
from pathlib import Path
import numpy as np
from arc import ARC,MATCH
from study import AREA,table,scene,pack,primary
from shape import mesh

BG='#081621';panel='#0e2332';grid='#243e4e';rule='#668395'
FG='#eff6fa';muted='#b4c9d4';green='#55dfc3';red='#ff816e';gold='#fac861';blue='#5eb9ff'
palette=['#214884','#257cbd','#32c9d0','#96e3b2','#f7db66','#ff8d50','#ff534b']
def data(file):
    with open(file,encoding='utf-8') as f:return list(csv.DictReader(f))
def start(w,h):
    global s
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Arial,Helvetica,PingFang SC,Noto Sans CJK SC,sans-serif">']
    rect(0,0,w,h,BG)
def rect(x,y,w,h,color):
    s.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{color}"/>')
def text(x,y,st,size=21,c=FG,a='start',bold=400,rot=0):
    s.append(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{a}" font-size="{size}" font-weight="{bold}" transform="rotate({rot} {x} {y})">{escape(str(st))}</text>')
def poly(xy,c=FG,width=2,dash='',fill='none'):
    att=' stroke-dasharray="'+dash+'"' if dash else ''
    points=' '.join('%.3f,%.3f'%(x,y) for x,y in xy)
    s.append(f'<polyline points="{points}" fill="{fill}" stroke="{c}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{att}/>')
def line(x,y,X,Y,c=grid,w=1.25,dash=''):poly([(x,y),(X,Y)],c,w,dash)
def dot(x,y,r,c,edge=None):
    s.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{c}" stroke="{edge or c}" stroke-width="1.3"/>')
def label(x,y,letter,title):
    text(x,y,'('+letter+')',25,FG,'start',700)
    text(x+50,y,title,24,FG,'start',550)
def key(x,y,items,delta=148):
    for i,(name,c,dash) in enumerate(items):
        a=x+i*delta;line(a,y-7,a+36,y-7,c,4,dash);text(a+47,y,name,21,c)
def tr(zh,en):return en if english else zh
def export(name,bitmap=False):
    folder=Path('figures/en' if english else 'figures')
    folder.mkdir(exist_ok=True,parents=True)
    body=''.join(s)+'</svg>'
    if not bitmap:(folder/(name+'.svg')).write_text(body,encoding='utf8')
    for ext in ['pdf','png']:
        sp=['rsvg-convert','-f',ext,'-o',str(folder/(name+'.'+ext))]
        subprocess.run(sp,input=body.encode('utf8'),check=True)
def colours(x):
    pal=np.array([[int(h[i:i+2],16) for i in [1,3,5]] for h in palette])
    u=np.clip(x,0,1)*(len(pal)-1)
    i=np.minimum(u.astype(int),len(pal)-2)
    return np.rint(pal[i]+(pal[i+1]-pal[i])*(u-i)[...,None]).astype(np.uint8)
def embed(x,y,width,height,rgb):
    # Encode a computed field, without a graphics runtime or external image service.
    h,w,d=rgb.shape
    def chunk(key,b):return struct.pack('>I',len(b))+key+b+struct.pack('>I',zlib.crc32(key+b))
    image=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2 if d==3 else 6,0,0,0))
    image+=chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r.tobytes() for r in rgb),6))+chunk(b'IEND',b'')
    s.append(f'<image x="{x}" y="{y}" width="{width}" height="{height}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{base64.b64encode(image).decode()}"/>')
def scale(x,y,w,ticks,name):
    a=colours(np.linspace(0,1,512));embed(x,y,w,15,a[None,:,:])
    for i,value in enumerate(ticks):
        z=x+w*i/(len(ticks)-1);line(z,y+16,z,y+23,rule);text(z,y+46,value,20,muted,'middle')
    text(x-30,y+14,name,21,FG,'end',550)
class Ax:
    def __init__(self,x,y,w,h,xr,yr,xt,yt,xlab='',ylab='',showgrid=True):
        self.x,self.y,self.w,self.h=x,y,w,h
        self.xr,self.yr=xr,yr
        rect(x,y,w,h,panel)
        for tick in xt:
            a=self.X(tick)
            if showgrid:line(a,y,a,y+h)
            line(a,y+h,a,y+h+7,rule,1.6)
            text(a,y+h+32,'%g'%tick,20,muted,'middle')
        for tick in yt:
            b=self.Y(tick)
            if showgrid:line(x,b,x+w,b)
            line(x-7,b,x,b,rule,1.6)
            text(x-14,b+7,'%g'%tick,20,muted,'end')
        line(x,y,x,y+h,rule,1.6);line(x,y+h,x+w,y+h,rule,1.6)
        if xlab:text(x+w/2,y+h+72,xlab,22,FG,'middle')
        if ylab:text(x-69,y+h/2,ylab,22,FG,'middle',400,-90)
    def X(self,a):return self.x+(a-self.xr[0])*self.w/(self.xr[1]-self.xr[0])
    def Y(self,a):return self.y+self.h-(a-self.yr[0])*self.h/(self.yr[1]-self.yr[0])
    def plot(self,x,y,*args):poly(zip(self.X(np.array(x)),self.Y(np.array(y))),*args)
    def pt(self,x,y,r,c):dot(self.X(x),self.Y(y),r,c)
def effects():
    start(1640,585)
    rows=data('data/confirm_pose.csv')
    def get(n,k,f):
        g=[r for r in rows if r['plan']==n and int(r['fast'])==f]
        assert [int(r['pose']) for r in g]==list(range(360))
        return np.array([float(r[k]) for r in g])*1000
    names=[tr('常规出射','Nominal ejection'),tr('高速出射','Fast ejection')]
    for i,(limit,ticks) in enumerate([(1.8,[0,.4,.8,1.2,1.6]),(18,range(0,19,3))]):
        x=108+i*500;label(x-44,50,'ab'[i],names[i])
        a=Ax(x,94,401,378,(0,limit),(0,100),ticks,range(0,101,20),tr('全身接触指数 × 10³','Body index × 10³'),tr('超过阈值的姿态 (%)','Postures above threshold (%)') if not i else '')
        for j,(name,c,dash) in enumerate([('Box-E',red,'9 6'),('Arc',green,'')]):
            arr=get(name,'index',i);assert arr.max()<=limit
            xx=np.unique(np.r_[0,arr,limit]);yy=np.array([(arr>q).mean()*100 for q in xx])
            a.plot(np.repeat(xx,2)[1:],np.repeat(yy,2)[:-1],c,3.5,dash)
        key(x+98 if i==0 else x+124,141,[('Box-E',red,'9 6'),('Arc',green,'')],143)
        text(x+376,184,'n = 360',20,muted,'end')
    label(1061,50,'c',tr('相对降幅与 95% 区间','Reduction and 95% interval'))
    a=Ax(1221,94,360,378,(-10,80),(0,4),[0,20,40,60,80],[],tr('相对 Box-E 降幅 (%)','Reduction vs Box-E (%)'))
    line(a.X(0),94,a.X(0),472,muted,1.7,'5 5')
    rng=np.random.default_rng(14252);idx=rng.integers(360,size=(5000,360));output=[]
    for b,(k,nm) in enumerate(zip(['index','shoe','garment','out_secondary'],[tr('全身','Body'),tr('鞋面','Shoes'),tr('衣物','Clothing'),tr('二次外逸','Escape')])):
        yc=181+b*78
        text(1198,yc+7,nm,22,muted,'end')
        for i,c in enumerate([gold,blue]):
            u,v=get('Arc',k,i),get('Box-E',k,i)
            point=100*(1-u.mean()/v.mean())
            low,high=np.quantile(100*(1-u[idx].mean(1)/v[idx].mean(1)),[.025,.975])
            output.append(dict(metric=k,fast=i,pct=point,lo=low,hi=high))
            y=yc+i*23-11
            assert low>=-10 and high<=80,(low,high)
            line(a.X(low),y,a.X(high),y,c,3)
            for v in (low,high):line(a.X(v),y-6,a.X(v),y+6,c,2)
            if i:rect(a.X(point)-6,y-6,12,12,c)
            else:dot(a.X(point),y,6,c)
    dot(1264,120,6,gold);text(1281,127,tr('常规','Nominal'),19,gold)
    rect(1412,114,12,12,blue);text(1436,127,tr('高速','Fast'),19,blue)
    table('data/relative_intervals.csv',output)
    export('result')
def geometry():
    start(1660,730)
    colors=[gold,blue,green]
    a=Ax(98,91,398,543,(-160,500),(260,1160),[-100,0,100,200,300,400],[300,500,700,900,1100],'y (mm)','z (mm)')
    label(52,48,'a',tr('中心纵剖面','Sagittal section'))
    import drawings
    layer=[];drawings.put=layer.append
    drawings.section(drawings.v,drawings.f,0,.003,(1,2),a.X(0),a.Y(0),a.h/900,FG,'#638492')
    s.append(''.join(layer))
    a.plot([400,400],[635,1094],red,3,'9 6')
    q=np.arange(4,35.01,.25)
    angles=[]
    for p in (MATCH,ARC):
        zero=np.zeros(len(q))
        j=pack(np.column_stack([zero,zero+20,zero+864]),zero,zero,q/AREA,q,np.ones_like(q))
        o=primary(scene(p,2),j)
        angles.append(o['angle'])
    for i,Q in enumerate([7,16,32]):
        k=np.argmin(abs(q-Q));ts=np.linspace(0,o['h'][k,0],80)
        y=20+1000*Q/AREA*ts;z=864-4905*ts**2
        a.plot(y,z,colors[i],3.4)
        a.pt(y[-1],z[-1],5.4,colors[i])
    key(117,122,[(str(q),c,'') for q,c in zip([7,16,32],colors)],94);text(471,122,'mL/s',19,muted,'end')
    a.plot([-81,-38,-38,-81,-81],[587,587,627,627,587],gold,2)
    text(122,401,'b',22,gold,'start',700)
    b=Ax(608,91,346,543,(-66,-51),(594,617.54),[-65,-62,-59,-56,-53],[595,600,605,610,615],'y (mm)','z (mm)')
    label(562,48,'b',tr('前缘局部截面','Front edge'))
    z=np.linspace(0,np.pi,241)
    for plan,c,dsh in [(MATCH,red,'10 7'),(ARC,green,'')]:
        ys=-58.5+5.5*np.cos(z)-plan.skew*np.sin(z)**2;zs=615-plan.crown*(1-np.sin(z))
        b.plot(np.r_[-53,ys,-64],np.r_[594,zs,594],c,3.8,dsh)
    b.plot([-60.9,-60.9],[615,616.8],green,1.7);b.plot([-58.5,-58.5],[615,616.8],red,1.7)
    b.plot([-60.9,-58.5],[616,616],FG,1.8)
    text(b.X(-59.7),b.Y(616.38),'2.4 mm',19,FG,'middle')
    text(b.X(-58.5),b.Y(597.4),'Arc',24,green,'middle',650)
    text(b.X(-58.5),b.Y(607.9),'Box-E',22,red,'middle',650)
    c=Ax(1080,91,524,543,(4,35),(0,100),[5,10,15,20,25,30,35],range(0,101,20),tr('流量 Q (mL/s)','Flow rate Q (mL/s)'),tr('入射角 α (°)','Impact angle α (°)'))
    label(1022,48,'c',tr('入射角随流量的变化','Incidence vs flow'))
    for y,col,d in zip(angles,[red,green],['10 6','']):c.plot(q,y,col,3.8,d)
    c.plot([4,35],[30,30],gold,1.7,'4 6')
    text(c.X(5.2),c.Y(32),'30°',19,gold)
    key(1305,135,[('Box-E',red,'9 5'),('Arc',green,'')],148)
    for Q,col in zip([7,16,32],colors):c.pt(Q,angles[-1][np.argmin(abs(q-Q))],5.5,col)
    table('data/incidence.csv',[dict(Q_ml_s=x,Box_E_deg=u,Arc_deg=v) for x,u,v in zip(q,*angles)])
    export('sections')
if __name__=='__main__':
    for english in (False,True):
        geometry();effects()


def contact(front):
    start(1380,865)
    raw=data('data/contacts.csv')
    H=680;W=H/2
    curves=[]
    for i,(name,c) in enumerate([('Box-E',red),('Arc',green)]):
        xx=106+409*i
        label(xx-52,46,'ab'[i],name)
        a=Ax(xx,84,W,H,(-300,300),(0,1200),[-200,0,200],range(0,1201,200),'x (mm)','z (mm)' if not i else '',False)
        # Use an orthographic reference body at exactly the same x and z scale.
        encoded=base64.b64encode(front.read_bytes()).decode()
        s.append(f'<svg x="{xx}" y="84" width="{W}" height="{H}" overflow="hidden" viewBox="0 0 600 1200"><image x="0" y="-560" width="600" height="1760" opacity=".64" xlink:href="data:image/png;base64,{encoded}"/></svg>')
        sel=[r for r in raw if r['plan']==name]
        h=np.zeros((240,120))
        for row in sel:
            x,z=float(row['x']),float(row['z']);assert z<1200
            h[int(z/5),int((x+300)/5)]+=float(row['index'])*1e6
        # Color represents the mean projected weight in each cell. Transparent for zero.
        rgb=colours(h[::-1]/4)
        alpha=np.where(h[::-1]>0,255,0).astype(np.uint8)
        embed(xx,84,W,H,np.dstack((rgb,alpha)).repeat(5,0).repeat(5,1))
        curves.append(h.reshape(48,5,120).sum((1,2)))
        text(xx+W/2,68,'n = 180',19,muted,'middle')
    label(918,46,'c',tr('高度分布','Height profile'))
    top=math.ceil(max(max(x) for x in curves)/100)*100
    a=Ax(923,84,282,H,(0,top),(0,1200),np.linspace(0,top,5),[],tr('每 25 mm 指数 × 10⁶','Index per 25 mm × 10⁶'))
    for y in range(0,1201,200):line(923,a.Y(y),1205,a.Y(y))
    for i,curve in enumerate(curves):
        x=np.repeat(curve,2);z=np.repeat(np.arange(0,1201,25),2)[1:-1]
        a.plot(x,z,[red,green][i],3.7,['8 5',''][i])
    key(1040,137,[('Box-E',red,'8 5')]);key(1040,174,[('Arc',green,'')])
    embed(1254,84,21,H,colours(np.linspace(1,0,512))[:,None,:])
    for j in range(5):
        y=84+(4-j)*H/4
        line(1275,y,1283,y,rule)
        text(1291,y+6,j if j<4 else '4+',20,muted)
    text(1349,424,tr('单格接触指数 × 10⁶','Index per cell × 10⁶'),21,FG,'middle',400,-90)
    export('contacts',True)
def samples(deg):
    rows=[]
    with open('build/fields/%d.bin'%deg,'rb') as f:
        for i in range(61):
            t,n=struct.unpack('=di',f.read(12))
            x,z,speed=np.fromfile(f,dtype=np.float32,count=n*3).reshape(-1,3).T
            assert abs(t-i/40)<.006
            rows.append((t,x,z,speed))
    return rows
def velocity(frames,i,animated=False):
    # Local velocities normalized by incident speed, equal aspect on x/D and z/D.
    cols=len(i)
    ww=600 if animated else 388
    hh=round(ww*.46)
    gap=18;left=125;total=left+(ww+gap)*cols+28
    start(total,2*hh+240)
    for col,time in enumerate(i):
        ox=left+col*(ww+gap)
        text(ox+ww/2,41,'tU/D = %.3g'%(time*.025),23,FG,'middle',550)
        for r,deg in enumerate([30,60]):
            oy=66+r*(hh+24)
            t,x,z,u=frames[deg][time]
            if col==0:
                text(27,oy+hh/2-25,'(a)' if r==0 else '(b)',23,muted,'start',600)
                text(27,oy+hh/2+12,str(deg)+'°',30,FG,'start',600)
            # Bin in 2x display resolution. Local particle averaging within each cell.
            w=ww*2;h=hh*2
            ii=np.floor((x+1.25)*w/4).astype(int)
            jj=np.floor(z*w/4).astype(int)
            take=(ii>=0)&(ii<w)&(jj>=0)&(jj<h)
            k=(h-1-jj[take])*w+ii[take]
            wts=np.bincount(k,u[take],minlength=h*w).reshape(h,w)
            count=np.bincount(k,minlength=h*w).reshape(h,w)
            def kernel(a):
                # Compact disk support; never extrapolate beyond one marker radius.
                radius=int(np.ceil(w/690))
                result=np.zeros_like(a,dtype=float)
                for x in range(-radius,radius+1):
                    for y in range(-radius,radius+1):
                        if x*x+y*y>(radius+.18)**2: continue
                        result[max(0,y):min(h,h+y),max(0,x):min(w,w+x)]+=a[max(0,-y):min(h,h-y),max(0,-x):min(w,w-x)]
                return result
            count=kernel(count);avg=kernel(wts)/np.maximum(1,count)
            raster=colours(avg/2.4)
            raster[count==0]=[14,35,50]
            embed(ox,oy,ww,hh,raster)
            gy=oy+hh-.45*ww/4
            line(ox,gy,ox+ww,gy,'#f1e4c8',1.4,'6 5')
            line(ox,oy+hh,ox+ww,oy+hh,'#89aebe',2)
            if col==0 and r==0:
                line(ox+19,oy+24,ox+19+ww/4,oy+24,FG,3)
                text(ox+19+ww/8,oy+49,'D',19,FG,'middle')
    scale(total*.29,2*hh+148,total*.45,['0','0.4','0.8','1.2','1.6','2.0','≥2.4'],'|u| / U')
    export('field',True)
if __name__=='__main__':
    frames={d:samples(d) for d in (30,60)}
    for english in (False,True):
        folder=Path('figures/en' if english else 'figures')
        if len(sys.argv)>1:contact(Path(sys.argv[1])/'front.png')
    english=False;folder=Path('figures')
    velocity(frames,[0,10,30,60])
