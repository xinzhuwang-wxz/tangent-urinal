# Tangent Arc · 一滴水是怎么绕到鞋上的？

**中文** · [English](README.en.md)　｜　[离线交互试验台](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.html) · [三维总装](models/Arc.glb) · [五张 A3 图纸](docs/Arc-drawings.pdf) · [复算](docs/REPRODUCE.md)

同一个人、同一股射流、相同编号的一条飞滴路径。左边的水滴擦过前唇，落到鞋上。右边的弧面让它转回了池内。

![同一入流与方向样本的剖面慢放，左侧 Box-E 命中鞋面，右侧 Arc 留在池内](figures/turn.gif)

*第 09 个案例，选来展示机制。左侧为同尺寸平背 Box-E，右侧为 Arc。水滴和路径放大显示，最多跟踪五次转向。[视频](figures/turn.mp4) · [平背碰撞记录](data/arc/Box-E.json) · [Arc 碰撞记录](data/arc/Arc.json)*

## 一块连续的内胆，改两个地方

<table>
<tr><td width="50%"><img src="figures/arc-hero.jpg" alt="Arc 侧前方渲染图"></td><td width="50%"><img src="figures/arc-overhead.jpg" alt="Arc 俯视内腔"></td></tr>
<tr><td><strong>后壁</strong>　从离地 635 mm 开始平滑前倾，中段偏离竖直 25.64°。高速射流撞上它时，更多运动沿壁面向下。</td><td><strong>前缘</strong>　把圆截面拉长，再将最高点向使用者移动 2.4 mm。低速末滴落在边沿时，局部切面随之改变。</td></tr>
</table>

前缘、两侧、后壁和锥底是**同一个闭合实体**，接液面连续。防溅效果来自内胆几何。安装支架、布水管与排水组件独立装配。

## 到底少溅了多少？

最严格的对照 Box-E 与 Arc 同宽、同深、同高，前唇都高 615 mm，最前端离墙都是 524 mm，排水孔也在同一位置。两者只改变前缘截面与后壁走势。

锁定设计后，用 **360 组新姿态**做配对仿真。对 Box-E，Arc 的**全身接触指数在常规飞滴假设下低 39.5%，高速假设下低 41.8%**。两组的二次外逸指数分别低 64.5% 和 48.3%。

| 相对同尺寸平背 Box-E | 常规飞滴 | 高速飞滴 |
|---|---:|---:|
| 全身接触指数 | −39.5% | −41.8% |
| 鞋面 | −20.5% | −18.4% |
| 衣物，包括裤脚 | −54.0% | −41.3% |
| 发生碰撞后再到达池外的指数 | −64.5% | −48.3% |

指数按输入液量、首撞角度、路径能否到达人和多次转向衰减加权。百分比描述模型内的相对变化。**项目全程仿真，尚未测量实际溅出的克数或衣物增重。**

![三款平背与 Arc 的接触指数，常规和高速分别比较](figures/result.svg)

**两个容易被平均数遮住的结果**

- 另取 80 组偏站、远站、弱流和大偏角组合时，对 Box-E 的全身指数只低 23.7% 和 23.6%，鞋面只低 8.7% 和 5.5%。越过池口直接落地的尾滴，后壁很难接住。
- 如果假设所有入射角产生等量飞滴，高速组的全身指数会反高 2.5%。所以决定效果的既有几何遮挡，也有液体撞壁后如何分裂。这个未知量是整项研究最值得继续验证的地方。

[逐姿态记录](data/confirm_pose.csv) · [配对差与区间](data/confirm.csv) · [压力工况](data/arc/stress.csv) · [验收和反例](docs/ARC_REVIEW.md)

## 怎样才算有效？

对三款平背、两种飞滴假设，全身接触指数的平均降幅都要达到 30%，配对均差 95% 经验区间的上限都要低于零。**Arc 通过了这六项比较。** 判定针对全身指标，鞋面分项与极端工况单独列出。

## 从液滴到整个人

| 层次 | 实际计算 |
|---|---|
| 人 | 两种站姿，15 个闭合分件。分别记录鞋、裤脚、腰腿、上衣、手和头颈的首次接触 |
| 主流 | 固定椭圆口与变截面出口、时间变化的流量、左右摇摆、下垂、分叉、断流和尾滴 |
| 局部撞击 | 二维 APIC、95% FLIP + 5% PIC 交叉复算、三维 FLIP、干壁润湿与黏性模型 |
| 再次反溅 | 三维抛物线与网格逐面求交，考虑地面、侧壁、唇边和身体，延长至 11 次转向做敏感性检查 |
| 工程 | 厚度、自交、坡度、装配间隙、堵塞载荷、冲洗落点和分芯可行性 |

![三维 FLIP 水滴撞液膜，30 度与 60 度](figures/impact.gif)

这是局部自由表面求解器的慢放。角度从切平面量起。三维重建体积随时间和网格变化，画面用于看形态。整机轨迹采用独立的条件出射模型。[三维算例](render/README.md) · [多滴与短液柱](local/PULSES.md) · [材料与润湿](material/README.md)

**动手试。** 下载 [lab.html](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest/download/lab.html) 后在支持 WebGL 的浏览器里打开。切换四款几何，拖动流量、站距、出口高度、俯角与偏航。点「人体与多次反溅」，选第 09 条，分别切到 Arc、Box-E，比较水滴去哪了。两组回放共用 21 个挑选出的入流样本，不能用命中条数估算发生率。

## 能做出来吗？

![Arc 一体内胆与安装、布水、排水组件的分解动画](figures/arc-assembly.gif)

Arc 内胆外包 **452 × 475 × 801 mm**，包含 230,328 个三角面。模型最小内外间距约 9.92 mm。锥底以 13.5% 的径向坡度汇向 Ø50 mm 排水孔。整机共 48 件，逐对核查了 1,128 组配合。

首件路线为大幅面 ASA 一体成型、可移除支撑、表面封闭与整平，配 304 不锈钢承托和布水件。若改做釉面卫生陶瓷，后壁有 124.8 mm 倒扣，需分块模具或牺牲芯。360 个静态站位下最小人体净距为 16.19 mm，整体再前移 20 mm 时有 3 个站位发生接触。这是样件工程图，动态净距、锚固、密封、表面耐磨与实机性能仍待确认。

| 使用目的 | 文件 |
|---|---|
| 看结构 | [爆炸图](figures/arc-exploded.png) · [五张 A3 工程图](docs/Arc-drawings.pdf) · [零件表](models/parts.csv) |
| 旋转或编辑 | [GLB](models/Arc.glb) · [Blender](models/Arc.blend) · [穿衣人台](models/standing-mm.obj) |
| 复建表面 | [参数源码](src/arc.py) · [内胆 STL](models/Arc-mm.stl) · [平面 DXF](models/Arc-plan-mm.dxf) · [前缘剖面](models/Arc-crown.csv) · [后壁母线](models/Arc-back.csv) |
| 复核装配 | [配件 OBJ](models/fittings-mm.obj) · [制造、分芯与载荷说明](docs/ARC_ENGINEERING.md) · [间隙表](data/arc/assembly_clearance.csv) |

## 复现与讨论

已有 Python 3.10+、NumPy、C++17 编译器和 Make 时，在根目录执行。

```sh
make test
make local-smoke material-smoke
```

[完整复现](docs/REPRODUCE.md) · [方法与证据](docs/METHODS.md) · [数据字典](docs/DATA.md) · [分角色 AI 验收](docs/ARC_REVIEW.md) · [下载版本](https://github.com/xinzhuwang-wxz/tangent-urinal/releases/latest)

**哪一种情况最容易弄湿你的鞋？** 如果你在试验台里找到了反例，欢迎在 [Issues](https://github.com/xinzhuwang-wxz/tangent-urinal/issues) 留下流量、站位、俯角与偏航。我们尤其想知道哪些条件会让同尺寸平背稳定胜出。
