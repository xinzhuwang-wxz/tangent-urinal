# Tangent Arc · 一体式小便池的撞击与反溅仿真

**中文** · [English](README.en.md)　｜　[看完整短片](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/Tangent-Arc.zh.mp4) · [离线交互试验台](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.html) · [三维总装](models/Arc.glb) · [五张 A3 图纸](docs/Arc-drawings.pdf) · [复算](docs/REPRODUCE.md)

**研究问题**　不改变外包尺寸、前唇高度和排水孔位置，仅改变一体内胆的前缘与后壁，能否减少回到鞋和衣服上的液体？

![同一入流与方向样本的剖面慢放，左侧 Box-E 命中鞋面，右侧 Arc 留在池内](figures/turn.gif)

**图 1　配对轨迹，案例 09。** 同一入流和方向编号，左侧水滴经前唇转向鞋面，右侧回到池内。截面为剖切显示，示踪点放大。该例用于解释机制，不能用来估计频率。[视频](figures/turn.mp4) · [平背碰撞记录](data/arc/Box-E.json) · [Arc 碰撞记录](data/arc/Arc.json)

## 1　几何与入射条件

<table>
<tr><td width="50%"><img src="figures/arc-hero.jpg" alt="Arc 侧前方渲染图"></td><td width="50%"><img src="figures/arc-overhead.jpg" alt="Arc 俯视内腔"></td></tr>
<tr><td><strong>后壁</strong>　从离地 635 mm 开始平滑前倾，中段偏离竖直 25.64°。高速射流撞上它时，更多运动沿壁面向下。</td><td><strong>前缘</strong>　把圆截面拉长，再将最高点向使用者移动 2.4 mm。低速末滴落在边沿时，局部切面随之改变。</td></tr>
</table>

前缘、两侧、后壁和锥底是**同一个闭合实体**，接液面连续。防溅效果来自内胆几何。安装支架、布水管与排水组件独立装配。

![从同一网格取出的后壁剖面与前缘放大图](figures/sections.png)

**图 2　截面与首次撞击。** (a) 中央剖面上的三条射流，颜色对应流量。虚线是平背对照。(b) 前缘放大图，坐标单位 mm。(c) 固定椭圆口，仅改变流量，起点 (0, 20, 864) mm，水平出射。约 16 mL/s 附近的陡变来自落点由池底转到后壁。曲面段的细小锯齿与三角面法向离散有关。[数据](data/incidence.csv) · [矢量图](figures/sections.pdf)

## 2　接触分布与效应量

最严格的对照 Box-E 与 Arc 同宽、同深、同高，前唇都高 615 mm，最前端离墙都是 524 mm，排水孔也在同一位置。两者只改变前缘截面与后壁走势。

锁定设计后，用 **360 组新姿态**做配对仿真。对 Box-E，Arc 的**全身接触指数在常规飞滴假设下低 39.5%，高速假设下低 41.8%**。两组的二次外逸指数分别低 64.5% 和 48.3%。

| 相对同尺寸平背 Box-E | 常规飞滴 | 高速飞滴 |
|---|---:|---:|
| 全身接触指数 | −39.5% | −41.8% |
| 鞋面 | −20.5% | −18.4% |
| 衣物，包括裤脚 | −54.0% | −41.3% |
| 发生碰撞后再到达池外的指数 | −64.5% | −48.3% |

指数按输入液量、首撞角度、路径能否到达人和多次转向衰减加权。百分比描述模型内的相对变化。**项目全程仿真，尚未测量实际溅出的克数或衣物增重。**

![全身接触指数超过给定阈值的姿态比例，以及各终点的配对降幅](figures/result.png)

**图 3　超越概率与配对降幅。** (a–b) 纵轴是指数严格超过横轴阈值的姿态比例。横轴范围随工况变化，零值保留在分母中。(c) 点为相对降幅，线为按完整姿态配对重采样 5,000 次所得的 95% 经验区间。验收使用均值差的区间，两种口径分别归档。[相对降幅区间](data/relative_intervals.csv) · [矢量图](figures/result.pdf)

### 2.1　人体首触位置

![对照与 Arc 在相同色标下的正面首触分布](figures/contacts.png)

**图 4　人体接触权重的正面投影。** (a–b) 高速组 180 个窄站姿，配准到同一身高，网格 5 × 5 mm。颜色表示每格的平均接触权重，4 × 10⁻⁶ 以上使用同一颜色。每条路径只计首次接触。(c) 每 25 mm 高度带的横向总和。在这 180 个窄站姿中，离地 500–800 mm 高度带贡献了两组指数差的 78.8%。[命中网格](data/contacts.csv) · [PDF](figures/contacts.pdf)

### 2.2　压力工况与模型敏感性

- 另取 80 组偏站、远站、弱流和大偏角组合时，对 Box-E 的全身指数只低 23.7% 和 23.6%，鞋面只低 8.7% 和 5.5%。越过池口直接落地的尾滴，后壁很难接住。
- 如果假设所有入射角产生等量飞滴，高速组的全身指数会反高 2.5%。所以决定效果的既有几何遮挡，也有液体撞壁后如何分裂。这个未知量是整项研究最值得继续验证的地方。

[逐姿态记录](data/confirm_pose.csv) · [配对差与区间](data/confirm.csv) · [压力工况](data/arc/stress.csv) · [验收和反例](docs/ARC_REVIEW.md)

### 2.3　验收标准

对三款平背、两种飞滴假设，全身接触指数的平均降幅都要达到 30%，配对均差 95% 经验区间的上限都要低于零。**Arc 通过了这六项比较。** 判定针对全身指标，鞋面分项与极端工况单独列出。

## 3　分尺度模拟

| 层次 | 实际计算 |
|---|---|
| 人 | 两种站姿，15 个闭合分件。分别记录鞋、裤脚、腰腿、上衣、手和头颈的首次接触 |
| 主流 | 固定椭圆口与变截面出口、时间变化的流量、左右摇摆、下垂、分叉、断流和尾滴 |
| 局部撞击 | 二维 APIC、95% FLIP + 5% PIC 交叉复算、三维 FLIP、干壁润湿与黏性模型 |
| 再次反溅 | 三维抛物线与网格逐面求交，考虑地面、侧壁、唇边和身体，延长至 11 次转向做敏感性检查 |
| 工程 | 厚度、自交、坡度、装配间隙、堵塞载荷、冲洗落点和分芯可行性 |

![二维 APIC 不同角度下的等时速度场](figures/field.png)

**图 5　等时速度场。** 单滴撞击厚度为 0.2D 的静止液膜，图中 D 是滴径，U 是入射速度。以首次几何接触为时间零点，两排共用速度色标。虚线位于液膜上方 0.25D。颜色表示粒子速度模与 U 的比值，超过 2.4 的部分截色，画面仅显示近场。[速度场 PDF](figures/field.pdf) · [粒子输出程序](local/snapshot.cpp)

![三维 FLIP 水滴撞液膜，30 度与 60 度](figures/impact.gif)

**图 6　三滴列撞击液膜的三维 FLIP 慢放。** 角度从切平面量起。三维重建体积随时间和网格变化，画面用于看形态。整机轨迹采用独立的条件出射模型。[三维算例](render/README.md) · [多滴与短液柱](local/PULSES.md) · [材料与润湿](material/README.md)

**动手试。** 下载 [lab.html](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.html) 后在支持 WebGL 的浏览器里打开。切换四款几何，拖动流量、站距、出口高度、俯角与偏航。点「人体与多次反溅」，选第 09 条，分别切到 Arc、Box-E，比较水滴去哪了。两组回放共用 21 个挑选出的入流样本，不能用命中条数估算发生率。

## 4　制造与装配

![Arc 一体内胆与安装、布水、排水组件的分解动画](figures/arc-assembly.gif)

**图 7　机构分解。** 为便于查看，部件沿不同方向分离。图中运动不表示实际安装顺序。

Arc 内胆外包 **452 × 475 × 801 mm**，包含 230,328 个三角面。模型最小内外间距约 9.92 mm。锥底以 13.5% 的径向坡度汇向 Ø50 mm 排水孔。整机共 48 件，逐对核查了 1,128 组配合。

![标号爆炸图，内胆、布水、承托与存水弯](figures/arc-exploded.png)

**图 8　装配关系。** A 为一体成型内胆，B 为支架，C 为排水及密封，D 为布水组件。

首件路线为大幅面 ASA 一体成型、可移除支撑、表面封闭与整平，配 304 不锈钢承托和布水件。若改做釉面卫生陶瓷，后壁有 124.8 mm 倒扣，需分块模具或牺牲芯。360 个静态站位下最小人体净距为 16.19 mm，整体再前移 20 mm 时有 3 个站位发生接触。这是样件工程图，动态净距、锚固、密封、表面耐磨与实机性能仍待确认。

| 使用目的 | 文件 |
|---|---|
| 看结构 | [爆炸图](figures/arc-exploded.png) · [五张 A3 工程图](docs/Arc-drawings.pdf) · [零件表](models/parts.csv) |
| 旋转或编辑 | [GLB](models/Arc.glb) · [Blender](models/Arc.blend) · [穿衣人台](models/standing-mm.obj) |
| 复建表面 | [参数源码](src/arc.py) · [内胆 STL](models/Arc-mm.stl) · [平面 DXF](models/Arc-plan-mm.dxf) · [前缘剖面](models/Arc-crown.csv) · [后壁母线](models/Arc-back.csv) |
| 复核装配 | [配件 OBJ](models/fittings-mm.obj) · [制造、分芯与载荷说明](docs/ARC_ENGINEERING.md) · [间隙表](data/arc/assembly_clearance.csv) |

## 5　复现与讨论

已有 Python 3.10+、NumPy、C++17 编译器和 Make 时，在根目录执行。

```sh
make test
make local-smoke material-smoke
```

[完整复现](docs/REPRODUCE.md) · [方法与证据](docs/METHODS.md) · [数据字典](docs/DATA.md) · [分角色 AI 验收](docs/ARC_REVIEW.md) · [下载版本](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest)

[论文图、源数据与统计口径](figures/README.md)

如果你在试验台里找到了反例，欢迎在 [Issues](https://github.com/xinzhuwang-wxz/tangent-urinal/issues) 留下流量、站位、俯角与偏航。我们尤其想知道哪些条件会让同尺寸平背稳定胜出。
