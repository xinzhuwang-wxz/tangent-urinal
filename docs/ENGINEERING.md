# 制造和物性依据 / Materials and process references

[Arc 工程核算](ARC_ENGINEERING.md) · [PDF](Arc-drawings.pdf) · [English PDF](Arc-drawings.en.pdf)

## 先确定制造路径

**样件基材为 ASA 工程塑料，布水和承托优先考虑 304 不锈钢，密封与承托垫按弹性件建模。** 实物外观渲染采用白色光泽面。成型后应对接液面做封孔、整平和光滑耐清洁涂层。釉面卫生陶瓷是希望保持同一接液几何的后续工艺选项。干壁材料试验的接触角均是边界条件，未经本样件标定。

[Stratasys F900 规格表](https://www.stratasys.com/siteassets/3d-printers/printer-catalog/polyjet/j4100/pss_fdm_stratasysf900_0721a.pdf)列出 914.4 × 609.6 × 914.4 mm 工作空间及 ASA 可溶支撑。成品网格 452 × 475 × 801 mm 按当前朝向置入，三轴剩余总量分别为 462.4、134.6、113.4 mm。净包络可容纳。锥底需要支撑基础，靠近后壁的悬伸要能排出支撑残液。工艺预留不能只看打印机标称体积。打印坐标 z 减 299 mm，装配时加回。STL 是目标成品面，未附机型专用支撑和切片指令。

[ASA 比重数据](https://www.stratasys.com/siteassets/materials/materials-catalog/fdm-materials/asa/mds_fdm_asa_0826a.pdf?v=4a575c#page=9)支持 1.08 kg/L 实心估值。重材工况取假设密度 2.4 kg/L。按 [304 不锈钢数据](https://www.outokumpu.com/de-de/products/product-ranges/-/media/files/products/core/outokumpu-core-range-datasheet.pdf#page=10)取弹性模量 200 GPa。载荷计算忽略人员倚靠、冲击、薄壳局部应力、胶接和壁体强度。

中国工程对接参考 [GB/T 6952-2015 卫生陶瓷](https://std.samr.gov.cn/gb/search/gbDetailed?id=71F772D80C3ED3A7E05397BE0A0AB82A) 与 [GB 28377-2019 小便器水效限定值及水效等级](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=219327157C69D17773E81B64AE40476C)。项目未开展产品型式试验、无障碍适配或水效评级。
