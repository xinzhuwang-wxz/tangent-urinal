"""Use the world-to-camera projections exported by studio.py, case 09 in both meshes."""
from compose import *
import compose
def label(en,cn,us):return us if en else cn
def both(en):
    compose.dst=root/'figures'/('en' if en else '')
    cases=[json.loads((work/(x+'.json')).read_text()) for x in ['slice','arc-slice']]
    bg=[pic(name+'.png',610*i,95,610,527) for i,name in enumerate(['slice','arc-slice'])]
    def tr(a,b):return label(en,a,b)
    for i in range(87):
        t=min(1.14,i/60)
        s=start(1220,700,ink)
        for j,segs in enumerate(cases):
            x=610*j;offset=0
            s+=bg[j]
            s+=tx(x+25,44,['Box-E','Arc'][j],27,white,650)
            s+=tx(x+26,75,[tr('同尺寸平背','Matched flat back'),tr('一体曲面','One-piece contour')][j],19,'#adcfcc')
            for k,seg in enumerate(segs):
                dt=seg['duration']
                a=max(0,min(1,(t-offset)/dt))
                color='#08709a' if k==0 else ('#c4490c' if j==0 else '#007255')
                if a>0:
                    pts=[(x+610*h,95+527*v) for h,v in seg['xy']][:round(a*100)+1]
                    if len(pts)>1:
                        pp=' '.join('%.3f,%.3f'%p for p in pts)
                        for c,width in [(white,7),(color,4)]:
                            s+=f'<polyline points="{pp}" fill="none" stroke="{c}" stroke-width="{width}" stroke-linecap="round"/>'
                    u,v=pts[-1]
                    s+=dot(u,v,7,white)+dot(u,v,4.6,color)
                    if a<1 or k==len(segs)-1:
                        s+=f'<circle cx="{u}" cy="{v}" r="13" fill="none" stroke="{color}" stroke-width="2"/>'
                offset+=dt
            if t>.61:
                s+=tx(x+577,60,[tr('转向鞋面','To the shoe'),tr('回到池内','Turns inward')][j],23,['#ffb880','#7af1c2'][j],650,anc='end')
        s+=ln(610,0,610,625,ink,4)
        s+=code(25,670,'t = %.3f s'%t,20,'#9ce1d1')
        s+=tx(1196,670,tr('同一股入流，同一个出射方向样本  ·  首次人体接触或第 5 次转向后停止','Same jet and sampled direction   /   stop at first body hit or after five redirects'),20,white,500,anc='end')
        write(s,work/('turn%03d.png'%i))
    animate('turn',87,16)
def exploded(en):
    s=start(1440,1152,'#e3ece8')+pic('arc-explode.png',0,0,1440,1152)
    s+=code(50,61,'TANGENT   /   ARC',24)
    s+=tx(50,126,'Assembly' if en else '装配分解',46,ink,700)
    items=[(675,110,986,86,'D    Rinse bar','D    布水组件'),(535,593,58,382,'A    Inner shell','A    接液内胆'),(993,573,1127,473,'B    Supports','B    承托组件'),(531,885,68,963,'C    Trap','C    排水与密封')]
    for a,b,x,y,us,cn in items:
        s+=ln(a,b,x if x>760 else x+210,y+8,sea,2)+dot(a,b,6,sea)+tx(x,y,us if en else cn,28,ink,650)
    s+=code(952,1097,'48 PARTS   /   NOT TO SCALE',20)
    write(s,compose.dst/'arc-exploded.png')
if __name__=='__main__':
    for n in ['arc-hero','arc-overhead','arc-portrait']:
        sp.run(['ffmpeg','-v','error','-y','-i',str(work/(n+'.png')),'-q:v','2',str(dst/(n+'.jpg'))],check=True)
    for en in (False,True):both(en);exploded(en)
