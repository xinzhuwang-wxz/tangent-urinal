"""Shared English strings for the desktop lab and A3 layouts."""
from pathlib import Path
import re
def translate(s,block):
    pairs=[line.split('|',1) for line in block.strip().splitlines() if line]
    for a,b in sorted(pairs,key=lambda p:-len(p[0])):s=s.replace(a,b)
    leftover=set(re.findall('[一-龥]+',s))
    if leftover:raise ValueError(leftover)
    return s

def lab(s):
    en=translate(s,"""
拖动参数实时重算单个时刻。撞击角从切平面量起。动画慢放，路径数量固定，仅展示方向与遮挡，不预测外溅滴数。上方可切换至全身接触回放。|Adjust an instant in the flow. Angles are relative to the tangent plane. Slow motion shows directions and occlusion, not physical drop counts. Use the button above for body replay.\x20
坐标单位 mm。手脚与衣服为参数化表面。|Coordinates in mm. Limbs and garments are parametric envelopes.\x20
射流试验台|Jet lab
列表标示对照组路径。保持入流和方向编号不变，切换 Arc 与 Box-E 比较。|The menu shows the control paths. Switch between Arc and Box-E with the same jet and direction index.
回放只计算接液内胆、人体、地面与后墙。|Only the shell, body, floor and back wall enter these replays.
向右 4° · 高流量|High flow · 4° right
偏左站位 · 斜射|Offset stance · Oblique jet
回放模型|Replay fixture
共用基准面 y=0。Arc 和 Box-E 的最前缘均在 y=−64 mm。|The front edges of Arc and Box-E are at y = −64 mm on the common datum.
安装件|Hardware
追踪窗内未触及人体|No body hit in this window
坐标单位 mm。手脚与衣服为参数化表面。Arc 与 Box-E 回放计入支架和管路。|Positions in mm. Limbs and clothing are parametric surfaces. Arc and Box-E replays include the mount and plumbing.
人体与多次反溅 →|Body replay →
可旋转的三维内胆与射流模拟|Orbit the 3D shell and simulated jet
同深平背|Box
短池|Flat
斜视|Orbit
俯视|Top
正视|Front
暂停|Pause
播放|Play
拖动旋转 · 滚轮缩放 · 双击复位|Drag to orbit · Scroll to zoom · Double-click to reset
此浏览器的 WebGL 未启用。可在支持 WebGL 的浏览器打开，或查看项目静态图和 STL。|WebGL is unavailable. Use a WebGL browser or see the figures and STL.
同一股射流，换一个内腔|One jet, four profiles
示例工况|Load a case
居中 · 高流量|Centered · High flow
居中 · 中流撞底|Centered · Moderate flow
中流 · 向左 8°|Moderate flow · 8° left
偏左站位 · 撞侧肩|Left offset · Shoulder challenge
距池过远 · 尾滴漏接|Step back · Terminal drips miss
自定义|Custom
撞击角|Angle
撞击速度|Impact speed
出口速度|Exit speed
首次接触|First contact
出口速度模型|Outlet model
固定椭圆出口 · 7 × 2.5 mm|Fixed ellipse · 7 × 2.5 mm
变截面出口 · 小样本经验式|Variable area · Small-sample model
显示 24 条假设飞滴路径|Show 24 hypothetical paths
高速飞滴假设|Fast ejection scenario
主流|Jet
池内再接触|Recaptured
可能外逸|Escapes
追踪一条飞滴路径|Follow a single return path
人体接触回放|Body contact replay
回放进度|Playback position
高亮显示被人体或池壁遮挡的轨迹|Show the path through occlusions
蓝色是主流。橙色是首次撞击后的一条方向样本。遇到鞋、衣物、手或头部即停止。轨迹按原始碰撞时刻慢放，亮点大小已放大。|Blue shows the incident stream. Orange tracks one sample after impact. Paths stop at shoes, clothes, hands or head. Slow motion preserves relative timing. Points are enlarged.
坐标单位 mm。手脚与衣服是参数化碰撞包络。支架和管路用于定位，各案例另核对所选路径与配件的交点。|Dimensions in mm. Body parts and garments are collision envelopes. Fittings are shown for orientation and were checked against these selected paths.
瞬时流量|Flow
出口高度|Height
前后位置|Depth
左右偏移|Offset
左右偏角|Yaw
向下俯角|Pitch
鞋面|Shoe
裤脚与小腿|Lower leg
上部裤装|Trousers
上衣|Shirt
手部|Hand
头颈|Head
内壁|Wall
池底|Basin
底部圆角|Fillet
底圆角|Fillet
唇边|Rim
外壁|Exterior
地面|Floor
后墙|Back wall
漏接|Miss
边缘|Rim
排水口|Drain
落点|Hit
未触及内腔|Missed fixture
浅角入射|Shallow
超过 30° 参考线|Over 30°
假设路径外逸|Escapes
主流进入预留孔，未模拟孔下结构。|The jet enters the drain opening.
主流未被内腔接住。试着靠近一些。|The jet missed. Try moving closer.
碰撞|Contact
命中　|Hit\x20
次转向后抵达|redirects to\x20
出口高|Height
横向|offset
前后|depth
宽站姿|Wide
窄站姿|Narrow
高速扇形|Fast
常规扇形|Nominal
全身接触回放|Body replay
← 返回射流试验台|← Back to jet lab
""")
    return en.replace('lang="zh-CN"','lang="en"').replace('strong{font-size:18px}','strong{font-size:15px}').replace("+' redirects to '","+(eventPath.order===1?' redirect to ':' redirects to ')")

def drawing(s):
    return translate(s,"""
前缘连续曲面    /    Continuous front profile|Continuous front profile
01    中央纵剖面    |01    Center plane\x20\x20\x20\x20
← 使用者|← User
池内 →|Inside →
中心线截面  /  0 ≤ θ ≤ π|Central section   /   0 ≤ θ ≤ π
最高点 (−60.9, 615)，该点局部曲率半径 1.592。|Peak (−60.9, 615). Local radius at peak 1.592.
中央截面最小曲率半径 1.441，位于 θ ≈ 94.19°。|Section minimum radius 1.441 at θ ≈ 94.19°.
横向过渡  /  123 &lt; |Lateral blend   /   123 &lt;\x20
过渡末端连接 R5.5 圆截面，再沿两侧抬升。|The blend meets a round R5.5 section before the side rise.
成品与加工|Finished surface
内胆为一件连续壳体。剖面线见 Arc-crown.csv。|Manufacture as one shell. See Arc-crown.csv.
末端加工需复核分层、打磨与表面封闭余量。|Check layers, polishing and sealing at the apex.
尺寸按成品面，未含材料收缩或专用模具公差。|Allow separately for process shrinkage and tool tolerance.
工程研究样件    /    尺寸优先，未注公差待工艺确认|Engineering prototype    /    Confirm tolerances before fabrication
共用坐标    x 向右    y 向墙    z 向上    参照地面 z = 0|Coordinates    x right    y toward wall    z up    floor at z = 0
版本|Revision
R1    /    数字样机|R1    /    Digital prototype
图幅 / 单位|Sheet / units
出图比例|Plot scale
总装与安装基准    /    General arrangement|General arrangement
01    正视投影|01    Front
524  墙至最前端|524  to wall
1 132  供水轴线|1 132  feed axis
后壁下段|Lower back
存水弯|Trap
锥底|Floor
布水管|Rinse bar
地面 ±0|Floor ±0
A    接液内胆|A    Wetted shell
外包 452 × 475 × 801|Envelope 452 × 475 × 801
前唇顶 z = 615|Lip crest z = 615
后壁顶 z = 1 100|Back crest z = 1 100
直壁厚 11，前缘见第 5 张|Offset 11, front edge on sheet 5
B    承托组件|B    Mount
墙面 y = 460|Wall y = 460
双轨中心距 280|Rail spacing 280
四点承托，后垫限位|Four seats plus rear stops
C    排水组件|C    Drain
孔心 (0, 26, 310)|Center (0, 26, 310)
内胆通孔 Ø50|Shell opening Ø50
墙面排水轴高 194.8|Outlet axis at wall 194.8
D    布水组件|D    Rinse bar
中心供水孔 Ø14|Supply bore Ø14
箱体 336 × 30 × 28|Box 336 × 30 × 28
下斜孔 21 × Ø2.2|21 angled outlets Ø2.2
尺寸基准|Reading the sheet
A–A 经过器具中心。|A–A follows the center plane.
左图为简化外轮廓。|Simplified front silhouette.
底部支架见第 4 张。|See sheet 4 for mounts.
内胆几何与成型    /    Wetted shell|Wetted shell and tooling
01    水平截面  z = 500|01    Horizontal cut  z = 500
430  内净宽|430 clear
R44 内角|R44 inside
墙侧 ↑|Wall ↑
排水孔为投影线|Drain shown in projection
平面模板见 Arc-plan-mm.dxf，孔心距最前外缘 90。|Arc-plan-mm.dxf   /   Drain center 90 from the front edge.
02    后壁中心剖面  1 : 2|02    Back profile   1 : 2
后壁的纵向变化|Back profile
内表面沿高度向前移动。|The upper wall tilts forward.
中段 dy/dz = −0.48|Middle dy/dz = −0.48
两端各用 80 的二次过渡。|80 mm blend at each end.
锥底与过渡|Floor and fillet
径向坡度 13.5%|Radial slope 13.5%
底壁圆角 R16|Bottom fillet R16
孔上缘 z = 310|Throat top z = 310
孔下缘 z = 299|Bottom z = 299
工艺边界|Fabrication
成品最薄处约 9.92。|Minimum modeled gap 9.92.
外形可用大幅面 ASA 打印。|Large-format ASA is an option.
悬伸段需支撑和后处理。|Support and finish the overhang.
分块或牺牲芯用于浇注。|Cast with split or sacrificial cores.
直抽一体硬芯存在干涉。|Rigid straight pulls interfere.
承托、排水与密封    /    Support and outlet|Support and outlet
01    排水纵剖面  x = 0    /    1 : 3|01    Trap cut  x = 0    /    1 : 3
C2  过渡承口|C2  Adapter
出口坡度 2%|2% fall
434  孔轴至墙|434  drain to wall
管外径 50，内径 40。两弯中心线半径 52、60。|Tube OD 50, ID 40. Centerline bend radii 52 and 60.
装入行程 25，预装最低点距地 24。墙端须预留滑移活接。|Insertion travel 25. Floor clearance before lift 24. Allow a slip joint.
静态水封几何估值 86，墙孔与外接件按现场复核。|Nominal trap seal 86. Verify wall opening and external couplings.
02    接口放大    /    1 : 1|02    Socket detail    /    1 : 1
C1  锥面垫|C1  Seal
C3  密封套|C3  Sleeve
C4  插管|C4  Spigot
密封面与承托|Sealing and support
C1 内径 51，外径 78。C3 装入态内径 50，外径 54。|C1 ID 51, OD 78. Installed C3 ID 50, OD 54.
槽底为理想配合面，胶粘剂层厚、自由态过盈与倒角由工艺选型确认。|Select adhesive gap, free-state interference and edge breaks for the process.
四个 Ø38 鞍座置于宽 30 轨道，锥形顶部随内胆底面加工。|Four Ø38 saddles on 30-wide rails. Machine tops to fit the conical shell.
支座中心 (±140, 18)、(±140, 245)，轨顶 z = 275。|Seat centers (±140, 18) and (±140, 245). Rail tops z = 275.
墙面放样与布水    /    Wall pattern and rinse rail|Wall pattern and rinse rail
01    墙面定位  y = 460    /    1 : 4|01    Wall face  y = 460    /    1 : 4
排水中心 z 194.8|Drain z 194.8
02    布水组件   /   底视  1 : 2|02    Rinse rail    /    From below   1 : 2
孔心沿 x 对称分布，孔轴由铅直向 +y 倾斜 22.62°。|Symmetric hole pattern. Axes tilt 22.62° from vertical toward +y.
墙面孔系  /  左图高度为绝对标高，断开处不按比例|Wall template   /   Absolute elevations. Break omitted from scale.
B1 板 60 × 560 × 8，共两块。8 × Ø12，横坐标 ±140。|B1 pair 60 × 560 × 8. Eight Ø12 holes at x = ±140.
D7 板 90 × 34 × 6，共两块。4 × Ø10，横坐标 ±112.5、±157.5。|D7 pair 90 × 34 × 6. Four Ø10 holes at x = ±112.5 and ±157.5.
供水中心 x = 0，z = 1 132。供水管 Ø18 / Ø14。|Supply axis x = 0, z = 1 132. Tube Ø18 / Ø14.
装配顺序|Assembly
先装承托架与鞍座，再定位内胆、排水及后限位。最后装布水组件。|Mount the frame, seats, shell, outlet and rear stops. Install the rinse bar last.
紧固件为占位几何。墙材、荷载、锚固和维护间隙需按安装条件确认。|Fasteners are envelopes. Verify wall, loads, anchors and maintenance access.
布水孔成形去毛刺后再封焊，保留墙端拆卸、冲洗与除垢通道。|Drill and deburr before welding. Retain access for removal and descaling.
交付几何|Geometry
Arc-mm.stl 与 fittings-mm.obj 共用坐标。部件明细见 parts.csv。|Arc-mm.stl and fittings-mm.obj share coordinates. See parts.csv.
""")

if __name__=='__main__':
    p=Path('src/lab.html')
    s=lab(p.read_text())
    Path('lab.en.html').write_text(s.replace('/*@DATA@*/',Path('build/objects.json').read_text()))
    Path('build/drawings.en.html').write_text(drawing(Path('build/drawings.html').read_text()))
