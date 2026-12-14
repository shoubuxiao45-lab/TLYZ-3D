# 铜陵一中 · 辅仁图书馆复核

[馆前漫游（下载离线版）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/Tongling.html)　[单体及前场](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/furen.glb)　[总平面核对](../01_plan.png)　[浏览器测试](checks.json)

![馆前实渲](辅仁图书馆_4K.jpg)

## 图纸和照片怎样对应

[学校校园风景页](https://www.tlyz.net/article?id=5543)将其称为辅仁图书馆。按[门头照片](https://www.tlyz.net/article?id=6689)的写法，模型上为“辅礽图书馆”。搜索两种写法、阅览中心或 TL015 都可以找到。稳定建筑编号为 TL-B11，可选场景对象为 TL015。选择后点“漫游”从广场出发，点“独立查看”可旋转观察楼体和两个下沉庭院。

| 部位 | 可核对内容 | 仍需补充的资料 |
|---|---|---|
| [主楼及题字](inscription.jpg) | [学校总图](https://www.tlyz.net/article?id=3798)主楼长约 46.2 米、深约 16 米。正面偏右的三拱门、四道柱、七道竖窗与横排题字参考 2026 年照片 | 门窗进深、字体、檐口高度与颜色均按影像估计 |
| [弧形外廊](arcade.jpg) | 首层三段弧线、二层两段弧线。开放拱廊、退台、檐下齿饰、砖墙饰带来自[美育中心揭牌照片](https://www.tlyz.net/article?id=3177) | 圆弧分段数、窗格、背面和被遮挡部分按可见开间近似延伸 |
| [入口与广场](balcony.jpg) | 14.8 米宽门廊前设平台、四级外阶。前场分色铺装、路牌、石球和路灯参考校方照片 | 级高、压顶、灯位、绿化等细部为估算，立面未逐点测绘 |
| [下沉庭院](courts.jpg) | 左院为长方形，折梯按图面 16 级转 8 级，靠墙窗带、金属栏杆及蓝色地坪见[校方图集](https://www.tlyz.net/article?id=3184)。右院按图面两块相邻矩形围合 | 庭院深度暂取 3.74 米。右侧开窗和楼梯为可替换构件，尚无独立近照 |
| [整体鸟瞰](aerial.jpg) | 总图与[开放日影像](https://www.tlyz.net/index/index/article?id=6113)对应北侧扩建区域。保留原 C 形楼和旧地图边界 | 根据三栋相邻建筑近似配准，具体位置、地坪及新校界待测 |

[招标公告](https://www.tlyz.net/article?id=2756)列明地上三层、局部二层，高 16.2 米。本次按该设计高度建模，图纸中的地上建筑面积没有用于反推室内空间。模型表现外观及露天下沉庭院，未重建地下室内部、车库与藏书室。地面漫游未模拟上下楼，洞口处有防穿越限制。

## 编辑和复建

- [参数](../../data/buildings/furen.json)中的 `door_uv` 控制门廊与主墙交线中点，`angle_uv_deg` 控制主墙走向。局部 X 向站在馆前的观察者右手边，Y 向楼内，Z 向上。主楼宽、深控制场地和相机的相应方向缩放。
- [配准复算](../../data/gis/furen_fit.py)和[底图说明](../../data/gis/README.md)记录图纸和既有校园之间的转换。修改总定位后按[复建说明](../../README.md)先重建 GIS 数据，随后生成 GLB、Blender 和单文件页面。
- [楼体脚本](../../scripts/furen.py)与[前场脚本](../../scripts/furen_court.py)共用同一局部坐标。GLB 内的 TL015 和 FURENPLAZA 分别表示楼体与前场。查看器可同时选中两者，Blender 中使用 TL015 整体控制对象移动。独立 GLB 沿用校园 ENU 原点，导入其他软件后可用“选中全部并聚焦”查看。
- [桌面视图](desktop.jpg)　[手机尺寸模拟](mobile.jpg)　[独立查看](isolated.jpg)　[步行视角](walk.jpg)　[几何一致性](geometry.json)　[投影检查](../projections.json)　[Blender 回读](../blender_check.json)

所有截图直接来自本地三维渲染。原始学校图片和图纸不随工程分发。
