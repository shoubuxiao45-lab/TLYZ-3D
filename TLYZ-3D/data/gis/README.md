# 铜陵市第一中学学院路校址空间依据

[平面核对图](../../review/01_plan.png)展示 11 个建筑或组团、10 段道路、3 处铺地、4 处绿地、正门、操场及广场上的两个地标。**这是依据校方总图、公开影像和候选轮廓重建的示意布局。校园内部缺少独立实测控制点，所有校内坐标、宽度及建筑高度仍需现场或图纸复核。**

## 资料边界

[学校简介](https://www.tlyz.net/article?id=5395)、[校史](https://www.tlyz.net/article?id=5607)和[联系方式](https://www.tlyz.net/article?id=5525)共同指向安徽省铜陵市铜官区学院路 601 号。学校于 2002 年 8 月迁到现址。保留 [OpenStreetMap w853301959](https://www.openstreetmap.org/way/853301959) 的历史范围，另按校方公开图纸补入北侧图书馆和前场，排除长江东路旧址、正阳中学及另标为西湖校区的 w769391040。未据此判断西湖校区目前的办学归属。

- **校界**　[OSM 框选请求](https://api.openstreetmap.org/api/0.6/map?bbox=117.821,30.930,117.837,30.943)于北京时间 2026 年 12 月 13 日 03 时 54 分 04 秒取得。校内没有可用的具名建筑轮廓、道路或运动场面。[campus.osm](campus.osm)保留校界及 11 个节点。该边界最后编辑于 2020 年 9 月，计算面积约 7.11 公顷，无地籍效力。
- **屋顶候选**　[Overture 2026-11-18.0 建筑分区 00482](https://stac.overturemaps.org/2026-11-18.0/buildings/building/00482/00482.json)中第 59 号行组覆盖该校。按校界筛出 17 个有效面，[候选 GeoJSON](candidates.geojson)保留 WGS 84 坐标、GERS 编号和源属性，增补 M01 至 M17 短编号。所有面均来自东亚区域机器识别数据，无楼名、楼层和建筑高度。屋面可能分裂、漏检或与实际墙线偏离。
- **影像**　[学校校园风景](https://www.tlyz.net/list?id=62)、[2025 年开放日广角图](https://www.tlyz.net/index/index/article?id=6113)和[2024 年开放日斜视图](https://www.tlyz.net/index/index/article?id=3484)提供地物之间的相对关系。照片只作比对，未将原图并入发布文件。[calibration.json](calibration.json)记录照片链接与哈希、候选数据分片、卫星栅格来源和计算中间值。

## 图书馆的配准与估计

[校方公开总图](https://www.tlyz.net/article?id=3798)和[另一版图纸](https://www.tlyz.net/article?id=3778)都标有图书馆、两处下沉广场和二层、三层分区。图面中用于本次建模的主体、庭院与楼梯几何一致。图书馆在 C 形楼北侧，与[开放日航拍](https://www.tlyz.net/index/index/article?id=6113)画面左缘的拱廊和下沉广场相符。校方总图早于部分实景照片，竣工后变化仍需现场确认。

- 图书馆轮廓位于 2020 年 OSM 校界以北。旧边界仍原样保存在 `boundary`，新增 `extension` 仅用来承托场地，浅绿色示意边缘没有地籍意义。新增地表约 7,575 平方米。
- 以 M01、M02、M03 三栋北区候选建筑的包围盒中心作参照。假定图纸轴线近似东、北，用各对中心的平均平移量确定局部原点，再旋转 6.43°。门廊在主墙中点的 U、V 坐标为 162.6063、178.6933 米，主墙朝右的方向相对 U 轴为 −7.396788°。模型正面朝南偏西约 14°。拟合残差分别为 1.590、2.510、1.392 米，只反映图纸与候选面中心的对齐程度。
- [复算脚本](fureng_fit.py)与[配准记录](calibration.json)保留选点与公式。图纸转换工具返回非致命告警，已核对两个版本中图书馆相关图块和连续弧段，未将整张图纸打入工程包。楼角绝对位置仍缺少独立测量。
- TL-B11 保留三段弧线的外廊、两段弧线的二楼和长方形主馆。TL-S03 表示平台外包范围，内含两处下沉开口，绘制铺地时扣除建筑与庭院。TL-R10 是穿过既有楼间空隙的近似连接线。保留三个原有北侧候选楼组的编号和轮廓。

## 局部坐标和取舍

以科技楼前估计中轴和校界西缘的交点作为正门中点。原点取东经 117.82724098°、北纬 30.93673489°。按 WGS 84 椭球、假设椭球高 0 米转 ECEF，再投影至当地东、北分量。工程坐标 `points` 中 X 朝东，Y 朝北，单位米。便于编辑的 `uv` 坐标以正门为原点，U 轴朝东偏南约 6.43°，V 轴朝入校时左侧。坐标保留位数用于重复建模，实际位置不具备对应测量精度。

| 编号 | 判断依据及保留问题 |
|---|---|
| TL-G01、TL-S01 | [正门](https://www.tlyz.net/index/index/article?id=5529)与[一中广场](https://www.tlyz.net/index/index/article?id=5530)可见校名石、两侧门房、旗杆、书形雕塑和中央穹顶。广场中轴与门墙总宽按比例估计 |
| TL-B01 | M09 至 M13、M15 配合[科技楼](https://www.tlyz.net/index/index/article?id=5539)和[运动场视角](https://www.tlyz.net/index/index/article?id=5531)判断前后翼相连。中庭和后侧墙线需补测 |
| TL-B02、B06 | [逸夫楼](https://www.tlyz.net/index/index/article?id=5544)、[天井](https://www.tlyz.net/index/index/article?id=5538)与开放日影像支持广场北侧教学组团及近门低楼。缺少对应的独立屋顶面，按斜视图估计 |
| TL-B03、B05 | 北侧 M04、M06 至 M08 的分组和[实验楼](https://www.tlyz.net/index/index/article?id=5536)身份仍待确认。南侧 M14、M16 结合照片补足广场侧轮廓，功能待核 |
| TL-B04 | M17 仅覆盖部分屋顶。[体育馆近景](https://www.tlyz.net/index/index/article?id=5540)的弧檐与卫星图中亮屋顶提供轮廓依据。32 个亮像元中心均值约为 U 90.89、V −104.98 米 |
| TL-B07 至 B10 | 直接保留 M05、M01、M02、M03 的检测轮廓，未核实名称、功能和现状 |
| TL-B11、S03 | [图书馆复核页](../../review/fureng/README.md)记录总图、独立建筑模型和可复核立面。无实测控制点 |
| TL-T01、T02 | [Sentinel-2B 2026-10-07 影像](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/S2B_50RNV_20261007_0_L2A)可见红色运动区，真实分辨率 10 米。跑道及场内球场尺寸均为估计 |

广场区域的近似投影使用 P6113 的两个平面方向和已假设的科技楼宽度。模型轮廓以影像、开源屋顶及互不穿插为约束进行人工取舍。没有校正镜头畸变、地坪及遮挡，无法独立验证照片配准误差。未将校外市场和其他建筑补作校内设施。南门绿道、覃思广场及内部设施等未取得稳定的平面锚点。

运动区按图像中红色像元的中心做稳健拟合，得到中心约 U 212.24、V −79.70 米，长轴朝北偏东约 12.84°。拟合半径 44.53 米，直线段半长约 39.21 米。红色区域含弯道及附属铺装，项目采用外半径 45 米、内半径 37 米的示意环。拟合距离绝对值中位数 6.55 米仅反映红色样本的离散程度。

## 复建与检查

从工程根目录运行，依赖 项目根目录 requirements.txt 所列依赖和中文字体。

```sh
python data/gis/prepare_gis.py --out scratch/gis
python data/gis/check_gis.py
python scripts/draw_plan.py
```

第一条在独立目录重建 [campus.json](campus.json)，省略 `--out` 会更新当前派生数据。第二条从快照复算当前目录的几何并用留存像元中心重做运动场拟合，写入 [checks.json](checks.json)。第三条输出空间核对图，可用 `AHU_FONT` 和 `AHU_FONT_BOLD` 指定字体。已验证重建 JSON 和重绘 PNG 哈希各自一致。

检查含 33 个唯一编号、20 个有效内部分区面。建筑面之间、按估计全宽外扩的道路与建筑面之间没有正面积重叠。正门模型与 OSM 校界斜交，最远端越界约 3.80 米，TL-R01 的入口中心线有 1.42 米位于边界外。保留差异等待核对门区与围墙，未为贴合旧边界整体旋转楼群。检查不含三维挑檐、地形和实际道路通行条件。

## 署名和许可

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 和 [Overture Maps Foundation](https://docs.overturemaps.org/attribution/)。校园空间数据库及派生矢量按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。公开展示请保留署名，发布衍生数据库请履行共享义务。
- Shi, Qian, et al. (2023). [A first high-quality vector data of buildings in East Asian countries based on a comprehensive large-scale mapping framework](https://doi.org/10.5281/zenodo.8174931). Zenodo. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。经 Overture 提供，本项目筛选、投影并对部分候选面进行重新分组和估计。
- Contains modified Copernicus Sentinel data 2026. [Copernicus Sentinel 数据使用说明](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice)。本项目保留分类后的像元中心和估计参数，不包含原始栅格。
