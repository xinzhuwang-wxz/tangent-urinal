# 三维形状、耗散和数值边界

本算例在一个相连液滴的有限形状族上做能量投影。三维积分保留液体内部的运动和自由表面积。形状只有 3 或 4 个自由度，无法代替逐网格求解三维两相流。

## 1　几何和运动

取初始液滴半径 $R_0=D/2$、速率 $U$、时间 $R_0/U$ 为基准。下式使用无量纲变量。$x$ 沿壁面指向入射切向分量，$z$ 沿法向离开壁面。以 $h$ 表示高度，$s$ 表示顶点相对接触斑中心的切向位移，$X$ 表示质心切向位置。主模型采用圆形接触斑。椭圆对照另允许面内伸长 $\ell$，两轴分别乘 $e^\ell$ 和 $e^{-\ell}$。

基准球冠曲率半径 $R$、接触斑等面积半径 $a$、质心法向位置 $C$ 由体积约束确定。

$$
R=(h+4/h^2)/3,\qquad a^2=h(2R-h),\qquad
c=1/3+h^3/48,\qquad C=hc.
$$

对距顶点深度 $d$ 的圆截面，令 $z=h-d$，$\eta=z/h-c$，取截面内任一点 $(p,q)$，其中 $p^2+q^2\le d(2R-d)$。映射为

$$
x=X+s\eta+e^\ell p,\qquad y=e^{-\ell}q,\qquad z=h-d.
$$

剪切和面内伸长的行列式均为 1，故总体积恒为 $\pi h(h^2+3a^2)/6=4\pi/3$。接触斑面积为 $\pi a^2$，顺流接触长度与初始滴径之比为 $a e^\ell$。椭圆的有效直径比仍是 $a$。

以截面以上的体积分数 $3d^2(R-d/3)/4$ 标记物质层，层内粒子按截面半径同比例运动。对固定物质标签求导，得到

$$
W=\frac{dz}{dh}=1+\frac{R'd}{2R-d},\qquad
b=\frac{RR'}{(2R-d)^2},\qquad
P=\frac{d\eta}{dh}=\frac{W-z/h}{h}-\frac{h^2}{16}.
$$

$$
u_x=\dot X+\dot s\eta+sP\dot h+e^\ell p(b\dot h+\dot\ell),\qquad
u_y=e^{-\ell}q(b\dot h-\dot\ell),\qquad u_z=W\dot h.
$$

因为 $\partial_z W=-2b$，速度场无散度。$W$ 从底壁的 0 变到顶点的 1，在整个液滴内同号。因此该速度场没有同时向上喷射和向下冲入的自由度。

## 2　动力学

动能和势能以 $mU^2$ 归一化，$m$ 为整滴质量。记体积平均为 $\langle\cdot\rangle$，平面相对水平的倾角为 $\psi$，Young 平衡接触角为 $\theta_Y$。自由表面积 $S$ 和接触面积 $A$ 以 $R_0^2$ 为单位。

$$
T=\tfrac12\langle|\mathbf u|^2\rangle,\qquad
V=\frac{\sigma}{\rho R_0 U^2}
\frac{S-A\cos\theta_Y}{4\pi/3}
+\frac{gR_0}{U^2}(C\cos\psi-X\sin\psi).
$$

自由表面积由基准球冠面积元乘 $\lVert F^{-T}\mathbf n\rVert$ 积分，$F$ 是上述剪切和伸长变换的矩阵，$\mathbf n$ 为球面单位法向。无重力、无剪切、无伸长时，静态解满足

$$
h_{\rm eq}^3=\frac{4(1-\cos\theta_Y)}{2+\cos\theta_Y}.
$$

程序对每个广义坐标 $q_i$ 积分

$$
\frac{d}{dt}\frac{\partial T}{\partial\dot q_i}
-\frac{\partial T}{\partial q_i}+
\frac{\partial V}{\partial q_i}
=-\tfrac12\frac{\partial \mathcal P}{\partial\dot q_i}.
$$

$\mathcal P$ 是耗散功率，以 $mU^3/R_0$ 归一化。下列三项先按有量纲表达式定义，再换算到求解器单位。

1. **体黏性**按 $2\mu\int \mathbf D:\mathbf D\,dV$ 计算，$\mathbf D$ 是对称速度梯度。
2. **壁面阻力**按 $(f\mu/\delta)\int_A|\mathbf u_t|^2dA$ 估计。以启动剪切层在 $D/U$ 时刻的尺度 $\delta=\sqrt{\pi\nu D/U}$ 近似未解析的底部速度梯度。主算例 $f=1$，另取 0.5、2。薄层阻力对照使用 $\max(\mu/\delta,3\mu/\bar h)$，其中 $\bar h$ 为体积除以接触面积。后一项来自底部无滑移、上表面零切应力的抛物线速度分布。这时底面仍为干壁，不含预先存在的液膜。
3. **接触线阻力**按 $\zeta\oint V_{\perp,\mathrm{line}}^2\,dl$ 计算。$V_{\perp,\mathrm{line}}$ 是接触线在壁面内沿自身法向的速度。对单相稳态黏性楔形流，令流函数为 $r f(\phi)$，两边不穿透，壁面无滑移、自由表面无切应力。在接触线系内，$f''+f$ 与 $\sin(\theta_Y-\phi)$ 成正比，比例系数为 $2V_{\perp,\mathrm{line}}\sin\theta_Y/(\theta_Y-\sin\theta_Y\cos\theta_Y)$。积分局部耗散 $\mu(f''+f)^2\,dr\,d\phi/r$ 得

$$
\frac{\zeta}{\mu}=
\frac{2\sin^2\theta_Y}{\theta_Y-\sin\theta_Y\cos\theta_Y}
\ln\!\left(\frac{L_{\rm out}}{L_{\rm in}}\right).
$$

式中角度用弧度。宏微尺度比没有试片校准数据，主算例假设为 $10^3$，另取 1、$10^2$、$10^4$。用平衡角代表运动楔角属于简化。体、面、线三个耗散近似的作用区可能重叠，特别是铺展后薄层和接触线附近。主圆斑工况的 $\delta/h_{\min}$ 为 0.17 至 0.74。不得把这组阻力参数视作实测材料常数。

## 3　初值、时间和指标

首个接触斑半径默认 $0.10R_0$，另测 $0.05R_0$ 和 $0.20R_0$。均匀来流投影到可容许速度场上，初始 $\dot X=\cos\alpha$，$\dot h=-\sin\alpha\,C'(h)/M_{hh}$，其余广义速度为零。$M_{hh}$ 是速度场关于高度的质量矩阵对角项。初始投影保留主工况入射动能的 99.80% 至 99.98%。能量核查从投影后的小接触斑开始，不包括首次触壁奇异过程。

- **法向动能峰值**为 $\max_t[\langle W^2\rangle\max(\dot h,0)^2]$，已除以 $mU^2/2$。它是瞬时值的峰值。质心离壁峰速为 $\max_t[U C'(h)\max(\dot h,0)]$。两项均不累计穿过某一平面的质量。
- **固定法向速度对照**取 $U\sin\alpha=1.1871$ m/s，并调节 $f$ 使有量纲壁面阻力系数不变。锁住剪切后，四角度的最大接触直径比差小于 $6\times10^{-6}$。允许剪切后，该比值从 20° 的 6.616 变到 90° 的 5.485。改变总速率时，离壁动能的归一化分母也随之变化。
- **数值方法**使用 Gauss–Legendre 求积，沿物质层和自由表面分别积分。默认 48 阶。时间用 Dormand–Prince 5(4) 自适应积分，默认容差 $10^{-9}$。每个接受步内用三次 Hermite 插值补采 4 点估计峰值。回到初始接触面积时二分定位终点。
- **独立检查**对同体积标签反解截面、对面积与质量矩阵求数值导数，并用三角面片交叉积和有向四面体复核表面积与体积。能量残差是机械能变化加累计耗散后，除以初始入射动能尺度的绝对值。

## 4　数据读法

| 字段 | 含义 |
|---|---|
| group | 主矩阵 main、椭圆 ellipse、水盘参数 water_plate、速度 speed、假设变化 sensitivity、固定法向速度 matched、求积 quadrature、时间收敛 timestep、极限 limit |
| closure | base 为圆斑，ellipse 为椭圆，axis 锁住剪切，film 只改变薄层壁阻 |
| order、tolerance | 求积阶数和无量纲时间步误差容差 |
| line_decades、line_mu | 尺度比的十进对数和 $\zeta/\mu$。line_theta_override 非零表示固定阻力公式所用角度 |
| max_spread_D、max_span_x_D、max_span_y_D | 峰值面积等效直径、顺流接触长度和横向接触长度，均除以初始滴径 |
| K_up、K_early、K_60ms、K_first | 全计算段、前 $1.5D/U$、前 60 ms 和首次回缩段的离壁法向动能峰值 |
| patch_limit、time_ms | 1 表示缩回初始接触面积而停止。时间列给出实际停止时刻 |
| max_abs_shear、max_axis_ratio | 最大 $\lvert s/h\rvert$ 和最大接触斑长短轴比。极端值反映形状约束风险 |
| x_y_at_spread、x_y_at_vpeak | 在最大接触面积、最大离壁质心速度时的顺流与横向接触长度比 |
| loss_bulk、loss_wall、loss_line | 三类累计耗散，按初始总动能归一化。重力和润湿能可以做功，三者之和可超过 1 |
| final_theta_base_deg | 忽略剪切和伸长后的等效球冠角，只有在无剪切无伸长时才等于整个接触线的局部角度 |
