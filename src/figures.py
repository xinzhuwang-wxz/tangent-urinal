"""Bilingual, data-driven vector plates. No plotting packages."""
from pathlib import Path
from html import escape
import csv,math
import numpy as np
ink='#112f38';sea='#00796f';sage='#c5d8d4';orange='#c65828';gray='#536c73'
def rows(name):return list(csv.DictReader(open('data/'+name+'.csv')))
def put(s):elements.append(s)
def heading(x,y,label,size=21,color=ink,weight=500,align='start'):
    put(f'<text x="{x}" y="{y}" text-anchor="{align}" fill="{color}" font-size="{size}" font-weight="{weight}">{escape(str(label))}</text>')
def rect(x,y,w,h,c,r=0):
    put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
def line(x,y,u,v,color=ink,w=1):
    put(f'<path d="M{x} {y}L{u} {v}" stroke="{color}" stroke-width="{w}"/>')
def dot(x,y,r,c):put(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def start(h):
    global elements
    elements=[]
    put(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 {h}" width="1320" height="{h}" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,Arial,sans-serif">')
    rect(0,0,1320,h,'#f5f8f6',12)
def save(key):
    put('</svg>');(folder/(key+'.svg')).write_text(''.join(elements))
def tr(zh,us):return us if english else zh
def final_results():
    start(749)
    heading(45,60,tr('同样的站位，哪款更少碰到人？','Same posture, different contact scores'),35,ink,700)
    heading(45,102,tr('360 组姿态配对  ·  全身接触指数 × 1,000  ·  越小越好。两栏刻度不同。','360 paired postures   ·   Body index × 1,000   ·   Lower is better. Scales differ.'),20,gray)
    data=rows('confirm')
    for speed,x in enumerate([40,674]):
        rect(x,137,605,376,'white',14)
        heading(x+24,181,[tr('常规飞滴','Nominal ejection'),tr('高速飞滴','Fast ejection')][speed],25,ink,650)
        sub=[r for r in data if int(r['fast'])==speed and r['metric']=='index']
        values={r['other']:float(r['base'])*1000 for r in sub}
        values['Arc']=float(sub[0]['Arc'])*1000
        for j,key in enumerate(['Flat','Box','Box-E','Arc']):
            y=235+j*70
            heading(x+24,y,key,20,ink,600)
            rect(x+119,y-17,340,19,'#e9f1ee',2)
            rect(x+119,y-17,340*values[key]/values['Flat'],19,(sea if key=='Arc' else '#5f8792' if key=='Box-E' else '#a6bdbe'),2)
            heading(x+569,y,f'{values[key]:.3f}',21,sea if key=='Arc' else ink,650,'end')
    heading(45,571,tr('对相同外包尺寸的 Box-E','Versus Box-E at the same maximum dimensions'),25,ink,650)
    for i,(k,label) in enumerate(zip(['index','shoe','garment','out_secondary'],[tr('全身','Body'),tr('鞋面','Shoes'),tr('衣物','Clothes'),tr('二次外逸','Escape')])):
        x=45+317*i
        heading(x,621,label,20,gray,600)
        for j in [0,1]:
            a=next(r for r in data if int(r['fast'])==j and r['metric']==k and r['other']=='Box-E')
            v=-float(a['reduction'])*100
            heading(x+140*j,666,'%+.1f%%'%v,25,sea if v<0 else orange,650)
    heading(45,718,tr('每对数值中左为常规，右为高速。正值表示 Arc 更高，指数没有换算成克数。','Nominal on the left, fast on the right. Positive values mean more contact or escape for Arc.'),19,gray)
    save('result')
for english in (False,True):
    folder=Path('figures')/('en' if english else '')
    final_results()
