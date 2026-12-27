"""A3 fabrication-reference drawings generated from the same triangulated sections.
Output is self-contained HTML, print at actual size with zero margins and backgrounds enabled.
"""
from pathlib import Path
import numpy as np
from math import pi,cos,sin
from html import escape
from shape import mesh
from arc import ARC as FINAL
from assembly import parts
v,f,_=mesh(FINAL,2);hardware=parts()
ink='#142f39';teal='#007773';gray='#536a73';steel='#819598';rust='#ae441a';pale='#e4f0ee'
def put(s):art.append(s)
def path(ps,c=ink,w=2,fill='none',dash=''):
    attr=(' stroke-dasharray="'+dash+'"') if dash else ''
    put(f'<polyline points="'+ ' '.join('%.3f,%.3f'%tuple(p) for p in ps)+f'" stroke="{c}" fill="{fill}" stroke-width="{w}"{attr}/>')
def rect(x,y,w,h,fill='none',stroke=ink,weight=1.6,r=0):
    put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" stroke="{stroke}" stroke-width="{weight}" fill="{fill}" rx="{r}"/>')
def line(x,y,u,b,c=ink,w=1.5,dash=''):path([(x,y),(u,b)],c,w,dash=dash)
def circle(x,y,r,c=ink,fill='none',w=1.7):
    put(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{c}" stroke-width="{w}" fill="{fill}"/>')
def t(x,y,text,size=18,c=ink,weight=500,a='start',rot=0):
    put(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{weight}" text-anchor="{a}" transform="rotate({rot} {x} {y})">{escape(str(text))}</text>')
def dim(x,u,y,ref,label):
    for p in (x,u):
        line(p,ref,p,y-8 if y<ref else y+8,steel,1)
        line(p-5,y+5,p+5,y-5,teal,1.8)
    line(x,y,u,y,teal,1.3)
    t((x+u)/2,y-7,label,17,teal,650,'middle')
def vert(x,y,b,ref,label):
    for p in (y,b):
        line(ref,p,x+(-8 if x<ref else 8),p,steel,1)
        line(x-5,p+5,x+5,p-5,teal,1.7)
    line(x,y,x,b,teal,1.2)
    t(x-8,(y+b)/2,label,17,teal,650,'middle',-90)
def call(x,y,u,b,label,side=1,c=teal,size=17):
    circle(x,y,3,c,c)
    path([(x,y),(u,b),(u+side*20,b)],c,1.4)
    t(u+side*27,b+6,label,size,c,550,'start' if side==1 else 'end')
def notes(x,y,items,w):
    for head,lst in items:
        line(x,y,x+w,y,steel,1.2)
        t(x,y+33,head,22,teal,650)
        for j,txt in enumerate(lst):
            t(x,y+65+29*j,txt,17,ink)
        y+=79+len(lst)*29
def new(num,title,ratio):
    global art
    art=[]
    put('<svg viewBox="0 0 1680 1188" xmlns="http://www.w3.org/2000/svg" stroke-linejoin="round" stroke-linecap="round">')
    rect(28,28,1624,1132,'white',ink,2)
    rect(28,28,1624,62,ink,ink,0)
    t(54,69,'TANGENT    /    ARC',27,'white',700)
    t(450,69,title,26,'white',600)
    t(1625,68,'ARC–0'+str(num)+'     |     0'+str(num)+' / 05',20,'#a5e8d9',600,'end')
    line(28,1082,1652,1082)
    t(50,1113,'工程研究样件    /    尺寸优先，未注公差待工艺确认',18,ink,650)
    t(50,1142,'共用坐标    x 向右    y 向墙    z 向上    参照地面 z = 0',16,gray)
    for x,j,k in [(800,'版本','R1    /    数字样机'),(1080,'图幅 / 单位','A3    /    mm'),(1320,'出图比例',ratio)]:
        line(x,1082,x,1160,steel,1)
        t(x+19,1110,j,15,gray);t(x+19,1141,k,19,ink,650)
def end():
    pages.append(''.join(art)+'</svg>')
def section(m,fac,axis,value,axes,ox,oy,s,c=ink,fill=pale):
    tri=m[fac];d=tri[:,:,axis]-value
    tri=tri[(d.min(1)<0)&(d.max(1)>0)]
    edges={}
    def code(p):return tuple(np.round([ox+p[axes[0]]*s,oy-p[axes[1]]*s],5))
    for tr in tri:
        pts=[]
        for a,b in zip(tr,np.roll(tr,1,axis=0)):
            if (a[axis]<value)!=(b[axis]<value):
                h=(value-a[axis])/(b[axis]-a[axis])
                pts.append(code(a+(b-a)*h))
        if len(pts)!=2 or pts[0]==pts[1]:continue
        a,b=pts
        edges.setdefault(a,[]).append(b);edges.setdefault(b,[]).append(a)
    loops=[]
    while edges:
        first=next(iter(edges));cur=first;loop=[cur]
        while edges.get(cur):
            nxt=edges[cur].pop()
            edges[nxt].remove(cur)
            if not edges[cur]:del edges[cur]
            if nxt in edges and not edges[nxt]:del edges[nxt]
            cur=nxt
            if cur==first:break
            loop.append(cur)
        if len(loop)>2:loops.append('M'+' L'.join('%.3f %.3f'%p for p in loop)+' Z')
    put(f'<path stroke="{c}" stroke-width="1.6" fill="{fill}" fill-rule="evenodd" d="'+' '.join(loops)+'"/>')
def sectionparts(prefix,axis,val,axes,ox,oy,sc):
    for code,kind,desc,p,fac in hardware:
        if code.startswith(prefix):section(p,fac,axis,val,axes,ox,oy,sc,ink,'#95c9be' if kind=='rubber' else '#cbd6d8')
pages=[]
new(1,'总装与安装基准    /    General arrangement','1 : 5')
s=.8; Y=1055; X=327; U=757
def Z(z):return Y-z*s
def B(x,y,w,h,base=X,shade='#edf3f0',color=ink):
    rect(base+x*s,Z(y+h),w*s,h*s,shade,color,1.6)
t(56,134,'01    正视投影',21,teal,650);t(618,255,'02    A–A',21,teal,650)
line(61,Y,1148,Y,gray,2)
for sig in (-1,1):
    B(sig*140-30,160,60,560,shade='#f0f2f2')
    B(sig*140-15,245,30,30,shade=steel)
    B(sig*140-19,275,38,46,shade='#c2d2d3')
    B(sig*135-45,1115,90,34,shade=pale)
rect(X-25*s,Z(289),50*s,s*240,'#dae3e3',ink,1.6,14)
B(-35,225,70,71,shade=steel)
B(-168,1118,336,28,shade='#dbe4e5')
rect(X-226*s,Z(1100),452*s,787*s,'#f5f9f7',ink,2,8)
rect(X-215*s,Z(1089),430*s,484*s,'#e5efec',ink,1.5,10)
for z in (635,715,895,975):line(X-215*s,Z(z),X+215*s,Z(z),steel,1,'5 6')
path([(X-226*s,Z(615)),(X+226*s,Z(615))],ink,3)
path([(X-226*s,Z(313)),(X,Z(299)),(X+226*s,Z(313))],ink,2)
line(X,166,X,1057,teal,1.3,'16 5 3 5')
t(X+9,126,'A',18,teal,700);t(X+9,1073,'A',18,teal,700)
dim(X-226*s,X+226*s,459,Z(615),'452')
vert(85,Z(1100),Z(299),X-226*s,'801')
vert(559,Z(615),Y,X+226*s,'615')
line(U+460*s,112,U+460*s,Y,ink,3)
section(v,f,0,.003,(1,2),U,Y,s)
sectionparts('C',0,.003,(1,2),U,Y,s)
sectionparts('D',0,.003,(1,2),U,Y,s)
dim(U-64*s,U+460*s,132,Z(1132),'524  墙至最前端')
line(U-64*s,132,U-64*s,Z(615),steel,1,'4 5')
vert(1190,Z(1132),Y,U+460*s,'1 132  供水轴线')
call(U+402*s,Z(550),987,670,'后壁下段',-1)
call(U+158*s,Z(195),1009,959,'存水弯')
call(U+135*s,Z(325),708,708,'锥底',-1)
call(U+254*s,Z(1120),865,205,'布水管',-1)
t(1043,1076,'地面 ±0',17,gray)
notes(1230,149,[('A    接液内胆',['外包 452 × 475 × 801','前唇顶 z = 615','后壁顶 z = 1 100','直壁厚 11，前缘见第 5 张']),('B    承托组件',['墙面 y = 460','双轨中心距 280','四点承托，后垫限位']),('C    排水组件',['孔心 (0, 26, 310)','内胆通孔 Ø50','墙面排水轴高 194.8']),('D    布水组件',['中心供水孔 Ø14','箱体 336 × 30 × 28','下斜孔 21 × Ø2.2']),('尺寸基准',['A–A 经过器具中心。','左图为简化外轮廓。','底部支架见第 4 张。'])],380)
end()
new(2,'内胆几何与成型    /    Wetted shell','1 : 3    /    1 : 2')
t(60,145,'01    水平截面  z = 500',21,teal,650)
x=421;y=817;s=4/3
section(v,f,2,500.001,(0,1),x,y,s)
line(x,170,x,969,steel,1,'17 5 2 5')
line(x-352,y,x+345,y,steel,1,'17 5 2 5')
dim(x-226*s,x+226*s,194,y-411*s,'452')
vert(72,y-411*s,y+64*s,x-226*s,'475')
dim(x-215*s,x+215*s,954,y+64*s,'430  内净宽')
circle(x,y-26*s,25*s,teal)
call(x+25*s,y-26*s,558,737,'Ø50')
call(x-190*s,y-393*s,269,354,'R44 内角')
t(x,556,'墙侧 ↑',22,gray,500,'middle')
t(x,660,'排水孔为投影线',17,gray,500,'middle')
t(65,1027,'平面模板见 Arc-plan-mm.dxf，孔心距最前外缘 90。',18,gray)
t(776,122,'02    后壁中心剖面  1 : 2',21,teal,650)
sx=1029
s=2
sy=998
def syz(z):return sy-(z-596)*s
def coord(z):return [sx+(400-.48*(max(0,z-635)**2-max(0,z-715)**2-max(0,z-895)**2+max(0,z-975)**2)/160-400)*s,syz(z)]
back=[coord(z) for z in np.linspace(585,995,240)]
path(back+[(x+22,y) for x,y in back[::-1]]+[back[0]],ink,2,pale)
dim(sx-249.6,sx,174,syz(995),'124.80')
for z in [635,715,895,975]:
    a,b=coord(z);line(a-20,b,1118,b,gray,1,'5 4')
    circle(a,b,4,teal,teal);t(1125,b+6,'z '+str(z),16)
call(*coord(770),983,525,'25.64°',1)
line(1211,150,1211,1040,steel,1)
notes(1241,161,[('后壁的纵向变化',['内表面沿高度向前移动。','z ≤ 635，y = 400','z ≥ 975，y = 275.20','中段 dy/dz = −0.48','两端各用 80 的二次过渡。']),('锥底与过渡',['径向坡度 13.5%','底壁圆角 R16','孔上缘 z = 310','孔下缘 z = 299']),('工艺边界',['成品最薄处约 9.92。','外形可用大幅面 ASA 打印。','悬伸段需支撑和后处理。','分块或牺牲芯用于浇注。','直抽一体硬芯存在干涉。'])],359)
end()
new(3,'承托、排水与密封    /    Support and outlet','1 : 3    /    1 : 1')
t(60,139,'01    排水纵剖面  x = 0    /    1 : 3',21,teal,650)
s=4/3;x=114;y=739
sectionparts('C',0,.001,(1,2),x,y,s)
line(60,y,789,y,gray,2);line(x+460*s,191,x+460*s,y,gray,2)
vert(788,y-194.8*s,y,x+460*s,'194.8')
call(x+59*s,y-292*s,247,233,'C2  过渡承口')
call(x+322*s,y-196*s,498,366,'出口坡度 2%')
vert(68,y-49*s,y,155,'49')
dim(x+26*s,x+460*s,815,y,'434  孔轴至墙')
line(x+26*s,y-295*s,x+26*s,y-36*s,teal,1,'7 5')
t(64,888,'管外径 50，内径 40。两弯中心线半径 52、60。',19)
t(64,925,'装入行程 25，预装最低点距地 24。墙端须预留滑移活接。',18,gray)
t(64,966,'静态水封几何估值 86，墙孔与外接件按现场复核。',18,gray)
t(845,139,'02    接口放大    /    1 : 1',21,teal,650)
u=1154;y=380+300*4;x=u-26*4
for code,kind,what,vp,fp in hardware:
    if code in ['C1','C2','C3']:section(vp,fp,0,.001,(1,2),x,y,4,ink,pale if code=='C2' else '#8bc9b9')
for sign in [-1,1]:
    path([(u+sign*100,340),(u+sign*198,326.77),(u+sign*198,370.77),(u+sign*100,384),(u+sign*100,340)],ink,2,'#d5e2e4')
    rect(u+(80 if sign==1 else -100),580,20,148,'#d5e2e4',ink)
dim(u-100,u+100,251,340,'Ø50')
call(u+143,389,1379,298,'C1  锥面垫')
call(u+123,479,1395,473,'C2  过渡承口')
call(u+104,642,1395,604,'C3  密封套')
call(u+90,707,1395,704,'C4  插管')
vert(939,580,680,u-111,'25')
line(u,285,u,742,teal,1,'15 4 3 4')
notes(856,795,[('密封面与承托',['C1 内径 51，外径 78。C3 装入态内径 50，外径 54。','槽底为理想配合面，胶粘剂层厚、自由态过盈与倒角由工艺选型确认。','四个 Ø38 鞍座置于宽 30 轨道，锥形顶部随内胆底面加工。','支座中心 (±140, 18)、(±140, 245)，轨顶 z = 275。'])],746)
end()
new(4,'墙面放样与布水    /    Wall pattern and rinse rail','1 : 4    /    1 : 2')
t(59,146,'01    墙面定位  y = 460    /    1 : 4',21,teal,650)
x=350;y=1063;s=1
# The wall pattern has a vertical break.
def zpos(h):return 1038-(h-120)+ (245 if h>850 else 0)
line(x,170,x,1040,teal,1,'16 4 2 4')
for sig in (-1,1):
    cx=x+140*sig
    rect(cx-30,zpos(720),60,560,pale,ink,1.8)
    for h in (230,370,510,650):circle(cx,zpos(h),6,ink,'white')
    rect(x+135*sig-45,zpos(1149),90,34,pale,ink)
    for dx in (-22.5,22.5):circle(x+135*sig+dx,zpos(1132),5,ink,'white')
circle(x,zpos(194.8),25,teal);circle(x,zpos(1132),9,teal)
dim(x-140,x+140,402,zpos(720),'280')
for h in (230,370,510,650,1132):
    yy=zpos(h);line(x+150,yy,566,yy,steel,1,'5 5');t(574,yy+6,'z '+str(h),16)
path([(103,347),(282,347),(310,332),(352,362),(389,347),(595,347)],gray,1.5)
call(x,zpos(194.8),429,1016,'排水中心 z 194.8')
t(738,146,'02    布水组件   /   底视  1 : 2',21,teal,650)
x=1156;y=329
rect(x-336,y-30,672,60,pale,ink,2)
for i in range(-10,11):circle(x+32*i,y,2.2,ink,teal,1)
dim(x-336,x+336,227,y-30,'336')
dim(x-320,x+320,431,y+30,'20 × 16 = 320')
call(x-128,y,1066,382,'21 × Ø2.2',1,teal,16)
t(746,493,'孔心沿 x 对称分布，孔轴由铅直向 +y 倾斜 22.62°。',18,gray)
notes(744,543,[('墙面孔系  /  左图高度为绝对标高，断开处不按比例',['B1 板 60 × 560 × 8，共两块。8 × Ø12，横坐标 ±140。','D7 板 90 × 34 × 6，共两块。4 × Ø10，横坐标 ±112.5、±157.5。','供水中心 x = 0，z = 1 132。供水管 Ø18 / Ø14。']),('装配顺序',['先装承托架与鞍座，再定位内胆、排水及后限位。最后装布水组件。','紧固件为占位几何。墙材、荷载、锚固和维护间隙需按安装条件确认。','布水孔成形去毛刺后再封焊，保留墙端拆卸、冲洗与除垢通道。']),('交付几何',['Arc-mm.stl 与 fittings-mm.obj 共用坐标。部件明细见 parts.csv。'])],833)
end()
new(5,'前缘连续曲面    /    Continuous front profile','5 : 1')
t(60,150,'01    中央纵剖面    |x| ≤ 123',23,teal,650)
u=474;y=682
points=[(u+20*(5.5*cos(a)-2.4*sin(a)**2),y-380*sin(a)) for a in np.linspace(0,pi,257)]
path([(u+110,948),*points,(u-110,948)],ink,2,'#dfeee9')
line(u,y-417,u,946,steel,1,'8 4')
line(u-48,222,u-48,750,teal,1,'8 4')
line(315,y,700,y,steel,1,'9 4')
dim(u-110,u+110,992,948,'11')
vert(278,y-380,y,u-48,'19')
dim(u-48,u,233,294,'2.4')
call(u-48,y-380,572,313,'z = 615')
call(u-110,y,220,782,'y = −64',-1)
call(u+110,y,689,789,'y = −53',1)
call(u+110*cos(.82)-48*sin(.82)**2,y-380*sin(.82),687,502,'y = f(θ)')
t(63,1013,'← 使用者',18,gray)
t(747,1013,'池内 →',18,gray)
line(915,135,915,1038,steel)
notes(963,156,[('中心线截面  /  0 ≤ θ ≤ π',['y = −58.5 + 5.5 cos θ − 2.4 sin² θ','z = 596 + 19 sin θ','最高点 (−60.9, 615)，该点局部曲率半径 1.592。','中央截面最小曲率半径 1.441，位于 θ ≈ 94.19°。']),('横向过渡  /  123 < |x| < 171',['q = (171 − |x|) / 48,     b = q²(3 − 2q)','H = 5.5 + 13.5 b','y = −58.5 + 5.5 cos θ − 2.4 b sin² θ','z = 615 − H + H sin θ','过渡末端连接 R5.5 圆截面，再沿两侧抬升。']),('成品与加工',['内胆为一件连续壳体。剖面线见 Arc-crown.csv。','末端加工需复核分层、打磨与表面封闭余量。','尺寸按成品面，未含材料收缩或专用模具公差。'])],633)
end()

Path('build').mkdir(exist_ok=True)
Path('build/drawings.html').write_text('<!doctype html><meta charset="utf-8"><style>@page{size:A3 landscape;margin:0}body{margin:0;font-family:"PingFang SC","Microsoft Yahei",sans-serif}svg{display:block;width:420mm;height:297mm;break-after:page}svg:last-child{break-after:auto}</style>'+''.join(pages))
