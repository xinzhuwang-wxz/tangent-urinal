"""English labels for the generated media. All numerical inputs are shared."""
from pathlib import Path
import shutil,re,sys,subprocess as sp
ROOT=Path(__file__).resolve().parents[1]

def mapping(block):
    return dict(line.split('|',1) for line in block.strip().splitlines() if line)
media=mapping("""
浅角入射|Shallow impact
较陡入射|Steeper impact
同速三滴列撞击液膜  ·  局部仿真慢放|Three drops, equal speed  ·  Slow motion
入射角与入射形态对照，|Angle and inlet shape,\x20
单滴、三滴列与短液柱撞击液膜|One drop, a train and a short liquid slug
二维 APIC   ·   同速入射   ·   初始膜厚 0.20D   ·   每直径 40 格|2D APIC   ·   Equal speed   ·   Film thickness 0.20D   ·   40 cells per diameter
原液膜|Wet film
入射液体|Inflow
两者同格|Mixed cell
观测线  h + 0.25D|Gate  h + 0.25D
动能比为累计向上穿线的法向动能占本组初始总动能的比例|E25 divides normal crossing energy by initial kinetic energy
单滴|Single
三滴列|Train
短液柱|Slug
1 份|1 unit
3 份|3 units
约 3 份|~3 units
动能比|E25
位置  x/D|Position  x/D
角度从壁面切线量起。图示中心 14D，动能统计覆盖全域。每个粒子只计首次向上穿线，包含相连液体。|Impact angles are from the wall. View covers 14D. E25 includes the first upward crossing of each particle anywhere in the domain.
一份指初始单滴质量。横条范围 0 至 20%。仅展示二维短时惯性响应，无法据此推算整机外溅率。|One unit is one drop mass. Bars span 0 to 20%. Early inertial response includes connected liquid. Whole-fixture splash is not inferred.
液滴撞击液膜后的二维粒子分布与向上穿线指标|Impact on a film and first upward crossings
相同速率、相同观察时间下，20 和 30 度的向上穿线动能低于 60 和 90 度。统计包含相连的液体。|Lower crossing energy at 20 and 30 degrees for fixed speed and duration. Includes connected liquid.
浅角入射时，向上穿过观测线的动能较低|Shallower impact reduces upward crossing energy
二维惯性算例   ·   初始膜厚 0.20D   ·   每个直径 80 格   ·   tU/D = 1.5|2D inertia   ·   Film 0.20D   ·   80 cells per diameter   ·   tU/D = 1.5
入射液滴|Drop
入射角|Angle
末时刻的粒子分布|Particle distribution at the final instant
角度从壁面切线量起，向右为正|Angle relative to the wall
首次向上穿线量 / 入射液滴初始量|Upward crossings / initial value
法向动能|Energy
质量|Mass
条形刻度均为 0 至 40%|Bars show 0–40%
每个粒子首次从下方向上穿线时计入，包含与主体相连的液体。条形显示累计量，左图只显示末时刻。|Each particle counts once, including connected liquid. Bars are cumulative. The image shows the final instant.
""")
def apply(s,d):
    for k in sorted(d,key=len,reverse=True):s=s.replace(k,d[k])
    return s
def checks(s):
    if re.search('[一-龥]',s):
        print(set(re.findall('[一-龥]+',s)))
        raise ValueError('Untranslated labels')

def movies(folder):
    import compose
    compose.dst=ROOT/'figures'/'en'
    compose.dst.mkdir(exist_ok=True)
    tx=compose.tx
    def eng(x,y,t,*args,**kwargs):
        return tx(x,y,apply(str(t),media),*args,**kwargs)
    compose.tx=eng
    compose.liquids()
    for kind in ('hero','overhead','portrait'):
        (compose.dst/(kind+'.jpg')).unlink(missing_ok=True)

def local():
    folder=ROOT/'local'
    sys.path.insert(0,str(folder))
    import animate
    translate=animate.draw
    def draw(*args):
        s=apply(translate(*args),media);checks(s);return s
    animate.draw=draw
    dest=ROOT/'figures'/'en'
    dest.mkdir(exist_ok=True)
    s=apply((folder/'impact.svg').read_text(),media)
    checks(s)
    (dest/'local.svg').write_text(s)
    # Use a separate temporary copy of the three archived inputs.
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        animate.HERE=Path(temp)
        for name in ('pulses.csv','history.csv','frames.rle.gz'):
            shutil.copy(folder/name,animate.HERE/name)
        sys.argv=['animate.py','--gif']
        animate.main()
        shutil.copy(animate.HERE/'pulses.gif',dest/'pulses.gif')

if __name__=='__main__':
    if sys.argv[-1]=='local':local()
    else: movies(sys.argv[1])
