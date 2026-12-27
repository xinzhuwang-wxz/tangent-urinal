"""Dry-wall footprint trajectories and wetting sweep, rendered directly from CSV."""
import csv,io
from pathlib import Path

ROOT=Path(__file__).resolve().parent
colors=('#5eb9ff','#55dfc3','#fac861','#ff816e')
fg='#eff6fa';muted='#b4c9d4'
def figure(data,lang):
    rows=list(csv.DictReader(io.StringIO(data)))
    series=list(csv.DictReader((ROOT/'trajectories.csv').read_text().splitlines()))
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1580" height="576" viewBox="0 0 1580 576" font-family="Arial, PingFang SC, Noto Sans CJK SC, sans-serif"><rect width="1580" height="576" fill="#081621"/>']
    tr=lambda cn,en:en if lang=='en' else cn
    def text(x,y,label,align="middle",col=muted,size=20,rot=0):
        s.append(f'<text x="{x}" y="{y}" transform="rotate({rot} {x} {y})" text-anchor="{align}" fill="{col}" font-size="{size}">{label}</text>')
    def line(x,y,u,v,c="#263e4d",w=1.3):
        s.append(f'<path d="M{x} {y}L{u} {v}" fill="none" stroke="{c}" stroke-width="{w}"/>')
    def dot(x,y,c,r=5):
        s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    angles=[20,30,60,90]
    for j,a in enumerate(angles):
        x=570+j*137;line(x,32,x+32,32,colors[j],4)
        text(x+43,39,str(a)+'°','start',colors[j],22)
    for j in range(3):
        x=93+521*j;y=114;w=394;h=358
        labels=[tr('铺展与回缩','Spread and recoil'),tr('最大接触直径','Maximum contact diameter'),tr('质心离壁峰速','Peak outward speed')]
        text(x-47,89,'(%s)   '%('abc'[j])+labels[j],'start',fg,24)
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#0e2332"/>')
        X=lambda u:x+w*(u/45 if not j else (u-30)/66)
        Y=lambda v:y+h*(1-v/(8.5 if j!=2 else .85))
        for xt in ([0,10,20,30,40] if not j else [36,60,90]):
            line(X(xt),y,X(xt),y+h);text(X(xt),y+h+32,str(xt))
        for tick in range(0,9,2):
            val=tick if j!=2 else tick/10
            line(x,Y(val),x+w,Y(val));text(x-11,Y(val)+7,'%g'%val,'end')
        line(x,y,x,y+h,muted);line(x,y+h,x+w,y+h,muted)
        text(x-59,y+h/2,['d / D','max(d / D)','v (m/s)'][j],'middle',fg,22,-90)
        text(x+w/2,550,'t (ms)' if not j else tr('平衡接触角 θ (°)','Contact angle θ (°)'),'middle',fg,22)
        for a,col in zip(angles,colors):
            if j==0:
                d=[(float(r['ms']),float(r['spread_D'])) for r in series if r['case']=='warm60' and int(r['angle_deg'])==a]
            else:
                metric='max_spread_D' if j==1 else 'vn_peak_m_s'
                d=[(theta,next(float(r[metric]) for r in rows if r['case']=='warm'+str(theta) and int(r['angle_deg'])==a)) for theta in (36,60,90)]
            assert len(d)>2
            assert all(x-1e-6<=X(t)<=x+w+1e-6 and y-1e-6<=Y(v)<=y+h+1e-6 for t,v in d)
            poly=' '.join('%.3f,%.3f'%(X(t),Y(v)) for t,v in d)
            s.append(f'<polyline points="{poly}" stroke="{col}" stroke-width="3" stroke-linejoin="round" fill="none"/>')
            for t,v in (d if j else d[-1:]):dot(X(t),Y(v),col)
    return ''.join(s)+'</svg>\n'
def write_all(data):
    for lang in ('en','zh'):
        (ROOT/('material-'+lang+'.svg')).write_text(figure(data,lang))
if __name__=='__main__':write_all((ROOT/'cases.csv').read_text())
