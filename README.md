# 铜陵市第一中学学院路本部 · 三维校园

从学院路校门前的校名石出发，穿过广场上的书形雕塑，抬头可见科技楼的白穹顶。镜头继续经过逸夫楼的外廊和楼梯，再从体育馆上空回望操场。

**[下载完整工程 ZIP](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.0.0/TLYZ-3D-complete.zip)**　·　[竖屏短片 36 秒](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.0.0/Tongling-vertical-4K.mp4)　·　[横屏短片 60 秒](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.0.0/Tongling-landscape-4K.mp4)　·　[校验值](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.0.0/SHA256SUMS.txt)

![铜陵市第一中学学院路本部三维渲染](TLYZ-3D/review/18_科技楼_4K.jpg)

## 漫游与编辑

1. 下载上方完整包，解压后双击 `开始浏览.html`，可观看影片、查看图集或进入三维校园。
2. 在 Chrome 或 Edge 中打开 `TLYZ-3D/Tongling.html`，拖动环绕，滚轮缩放，点选建筑查看资料。进入漫游后用 WASD 移动，Esc 退出。
3. 在 Blender 4.5 中打开 `TLYZ-3D/scene/Tongling.blend`。若需导入其他软件，可使用 `TLYZ-3D/export/` 下的 GLB。

| 一中广场 | 逸夫楼 |
|:---:|:---:|
| ![一中广场](TLYZ-3D/review/21_一中广场_4K.jpg) | ![逸夫楼](TLYZ-3D/review/19_逸夫楼_4K.jpg) |

## 项目文件

| 目的 | 入口 |
|---|---|
| 重建与编辑 | [工程说明](TLYZ-3D/README.md) · [生成脚本](TLYZ-3D/scripts/) · [建筑参数](TLYZ-3D/data/buildings/) · [查看器](TLYZ-3D/viewer/) |
| 底图与证据 | [平面图](TLYZ-3D/review/01_plan.png) · [来源登记](TLYZ-3D/data/references/README.md) · [空间数据库](TLYZ-3D/data/gis/) |
| 影片与复核 | [发布说明](发布说明.md) · [分镜](TLYZ-3D/scripts/film.js) · [配乐](TLYZ-3D/scripts/score.py) · [验收记录](TLYZ-3D/review/验收记录.md) |
| 项目需求 | [建模任务书](铜陵市第一中学-三维建模工程提示词.md) |

两个版本均为 4K、30 帧/秒，采用 H.264 视频与 AAC 立体声。竖屏为 2160 × 3840，横屏为 3840 × 2160。完整包包含两部影片、封面、离线入口、源文件、Blender 工程和 GLB。GitHub 的 **Code → Download ZIP** 仅下载源文件及复核资料。直接浏览请使用上方的完整工程包。

## 适用范围

范围限定为学院路 601 号本部。依据公开校界、建筑候选面和公开影像拟合 10 个建筑组。校内布局、道路、楼高和植栽均为估算，北区候选建筑尚待实景核实。 本项目使用 AI 辅助编程与三维渲染，独立制作，未经校方认证。仅用于校园风貌展示与建模交流，不作为测绘、施工或实地导航依据。

地理数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，派生空间数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。[数据与处理方法](TLYZ-3D/data/gis/README.md)可直接下载。
另含 [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) 建筑数据，使用 [Shi et al. (2023), East Asian Buildings](https://doi.org/10.5281/zenodo.8174931) 的筛选、投影与归并结果，依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名。Contains modified Copernicus Sentinel data 2026.

Three.js 依 [MIT 许可](TLYZ-3D/viewer/vendor/LICENSE) 提供。环境贴图来自 [Poly Haven](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)，作者 Greg Zaal 与 Jarod Guest，CC0。项目不附参考照片与系统字体。各项第三方许可分别适用，未对其他代码、模型与影片另行授予统一许可。

## 同系列

[安徽大学龙河校区](https://github.com/shoubuxiao45-lab/AHU-Longhe-3D) · [安徽大学磬苑校区](https://github.com/shoubuxiao45-lab/AHU-Qingyuan-3D)
