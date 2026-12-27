"""Bilingual dry-wall figures, generated only from simulation results."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
SLOPES = (20, 30, 60, 90)
WETTING = (36, 60, 90)
COLORS = ("#007E77", "#3365AE", "#D78A19", "#AB4937")
INK, GREY, LINE = "#102C46", "#425D70", "#D9E4EB"


def figure(data, lang):
    def tr(zh, en):
        return zh if lang == "zh" else en
    rows = list(csv.DictReader(data.splitlines()))
    values = {(r["case"],int(r["angle_deg"])): r for r in rows}
    title = tr("浅角撞击的接触面积较小，整滴回缩速度未必较低",
               "Shallower impacts give smaller footprints, but recoil speed varies")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1520" height="990" viewBox="0 0 1520 990" role="img">',
        f'<title>{title}</title>',
        '<rect width="1520" height="990" fill="white"/>',
        '<g font-family="Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
    ]
    add = out.append

    def label(x,y,s,size=19,color=INK,bold=400,anchor="start"):
        add(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{bold}" fill="{color}">{escape(str(s))}</text>')

    def rect(x,y,w,h,c):
        add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{c}"/>')

    def line(x,y,x2,y2,c=LINE,w=1):
        add(f'<path d="M{x:g},{y:g} L{x2:g},{y2:g}" stroke="{c}" stroke-width="{w}" fill="none"/>')

    label(45,52,title,34,INK,700)
    label(46,88,tr("干燥竖直平面  ·  单滴直径 4.4 mm  ·  速率 2.374 m/s  ·  三维球冠形状模型",
                   "Dry vertical plane   /   4.4 mm drop   /   2.374 m/s   /   3D reduced-order cap model"),21,GREY)
    line(45,111,1475,111)
    label(45,148,tr("圆形接触斑", "Circular footprint"),21,INK,700)
    label(258,148,"1015 kg/m³   ·   0.842 mPa·s   ·   59 mN/m",19,GREY)
    label(1082,148,tr("相对壁面的入射角","Incidence from wall"),18,GREY,400,"end")
    for j,(a,color) in enumerate(zip(SLOPES,COLORS)):
        x=1106+95*j
        rect(x,132,17,17,color)
        label(x+26,148,f"{a}°",19,INK,600)

    for chart in (0,1):
        offset=741*chart
        field=("max_spread_D","vn_peak_m_s")[chart]
        heading=(tr("最大接触直径 / 初始滴径","Peak contact diameter / initial diameter"),
                 tr("质心离壁峰速（m/s）","Peak outward speed of the center of mass (m/s)"))[chart]
        label(46+offset,203,heading,25,INK,650)
        left=98+offset
        right=left+636
        low,high=538,235
        limit=(8.4,0.84)[chart]
        for tick in range(5):
            v=tick*(2 if not chart else 0.2)
            y=low-(low-high)*v/limit
            line(left,y,right,y,LINE if tick else INK,1 if tick else 1.5)
            label(left-12,y+6,str(int(v)) if not chart else f"{v:.1f}",17,GREY,400,"end")
        for i,theta in enumerate(WETTING):
            mid=left+106+212*i
            if i:
                line(mid-106,240,mid-106,low,LINE)
            label(mid,low+34,tr(f"接触角 {theta}°",f"Contact angle {theta}°"),18,GREY,500,"middle")
            for j,(a,color) in enumerate(zip(SLOPES,COLORS)):
                v=float(values[f"warm{theta}",a][field])
                x=mid+(j-1.5)*47
                height=v*(low-high)/limit
                rect(x-16,low-height,32,height,color)
                label(x,low-height-8,f"{v:.3f}" if chart else f"{v:.2f}",16,INK,600,"middle")

    line(45,603,1475,603)
    label(45,643,tr("各物性与接触角组合中，浅角两项均小于陡角两项的组数",
                    "How often both shallow angles give a lower result than both steep angles"),25,INK,650)
    label(46,678,tr("每种接触斑各比较 5 组物性与 3 个平衡接触角。仅当 20°、30° 中的较大值低于 60°、90° 中的较小值时计入。",
                    "15 combinations per footprint   ·   5 fluid settings × 3 equilibrium contact angles   ·   Compare max at 20° and 30° with min at 60° and 90°."),18,GREY)
    cols=[
        ("max_spread_D",tr("面积等效直径","Area-equivalent diameter")),
        ("max_span_x_D",tr("沿来流方向接触长度","Streamwise contact length")),
        ("vn_peak_m_s",tr("质心离壁速度","Outward speed")),
        ("K_up",tr("离壁法向动能","Outward kinetic energy")),
    ]
    rect(45,703,1430,45,"#EFF5F8")
    label(66,732,tr("峰值比较","Peak values"),18,GREY,600)
    for i,(_,caption) in enumerate(cols):
        label(448+291*i,732,caption,18,GREY,600,"middle")
    for j,group in enumerate(("main","ellipse")):
        y=780+j*54
        caption=(tr("圆形  ·  3 自由度","Circle  ·  3 DOF"),tr("椭圆  ·  4 自由度","Ellipse  ·  4 DOF"))[j]
        label(66,y,caption,20,INK,600)
        names=sorted({r["case"] for r in rows if r["group"]==group})
        for i,(field,_) in enumerate(cols):
            count=0
            for name in names:
                q=[float(values[name,a][field]) for a in SLOPES]
                count+=int(max(q[:2])<min(q[2:]))
            x=448+291*i
            for k in range(len(names)):
                rect(x-104+10*k,y-13,8,14,"#1B6A75" if k<count else "#DDE8ED")
            label(x+113,y,f"{count}/{len(names)}",19,INK,600,"end")
        line(45,y+19,1475,y+19)
    label(45,894,tr("计至 120 ms 或接触斑缩回初始面积。部分椭圆在回缩后期极度拉长，长短轴比最高约 151。",
                     "Runs end at 120 ms or when the contact area returns to its initial value. Late in recoil the ellipse aspect ratio can reach 151."),19,GREY)
    label(45,935,tr("模型只描述相连液滴的铺展和回缩，未解析液冠、破裂、脱滴或整机外溅。",
                     "The model tracks an attached drop. It does not resolve crown formation, breakup, detached droplets or escaped mass."),20,INK,600)
    add('</g></svg>')
    return "\n".join(out)+"\n"


def write_all(data):
    for locale in ("zh","en"):
        svg=figure(data,locale)
        (ROOT/f"material-{locale}.svg").write_text(svg,encoding="utf-8")


if __name__=="__main__":
    write_all((ROOT/"cases.csv").read_text(encoding="ascii"))
