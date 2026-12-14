# 铜陵市第一中学学院路本部 · 三维校园

本版补入北侧的辅仁图书馆。站在馆前，可以看到左侧弧形红砖拱廊、偏右的三拱入口和四级台阶。选择“独立查看”可从空中观察两处下沉广场，选择“漫游”可从馆前出发。

**[下载完整工程 ZIP](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip)**　·　[竖屏短片 36 秒](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/Tongling-vertical-4K.mp4)　·　[横屏短片 60 秒](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/Tongling-landscape-4K.mp4)　·　[校验值](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/SHA256SUMS.txt)

![铜陵市第一中学学院路本部三维渲染](TLYZ-3D/review/furen/辅仁图书馆_4K.jpg)

**v1.1.0**　[单文件离线漫游](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/Tongling.html) · [图书馆单体及前场 GLB](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/furen.glb) · [建模依据与近景](TLYZ-3D/review/furen/README.md)

[学校校园风景页](https://www.tlyz.net/article?id=5543)写作“辅仁图书馆”，[正立面题字](https://www.tlyz.net/article?id=6689)为“辅礽图书馆”，两个名字对应同一个地点。两部 4K 短片保留补模前的画面，新增图书馆可在三维校园或单体模型中查看。

## 漫游与编辑

1. 下载上方完整包，解压后双击 `开始浏览.html`，可观看影片、查看图集或进入三维校园。 想直接看新馆，可双击 `辅仁图书馆.html`，也可按 F 搜索“辅仁图书馆”“辅礽图书馆”或 `TL015`。
2. 在 Chrome 或 Edge 中打开 `TLYZ-3D/Tongling.html`，拖动环绕，滚轮缩放，点选建筑查看资料。进入漫游后用 WASD 移动，Esc 退出。
3. 在 Blender 4.5 中打开 `TLYZ-3D/scene/Tongling.blend`。若需导入其他软件，可使用 `TLYZ-3D/export/` 下的 GLB。

| 图书馆与两处下沉广场 | 弧形拱廊与入口台阶 |
|:---:|:---:|
| ![图书馆与两处下沉广场](TLYZ-3D/review/furen/aerial.jpg) | ![弧形拱廊与入口台阶](TLYZ-3D/review/furen/arcade.jpg) |

## 项目文件

| 目的 | 入口 |
|---|---|
| 重建与编辑 | [工程说明](TLYZ-3D/README.md) · [生成脚本](TLYZ-3D/scripts/) · [建筑参数](TLYZ-3D/data/buildings/) · [查看器](TLYZ-3D/viewer/) |
| 底图与证据 | [平面图](TLYZ-3D/review/01_plan.png) · [来源登记](TLYZ-3D/data/references/README.md) · [空间数据库](TLYZ-3D/data/gis/) |
| 影片与复核 | [发布说明](发布说明.md) · [分镜](TLYZ-3D/scripts/film.js) · [配乐](TLYZ-3D/scripts/score.py) · [验收记录](TLYZ-3D/review/验收记录.md) |
| 项目需求 | [建模任务书](铜陵市第一中学-三维建模工程提示词.md) |

两部影片均为 4K、30 帧/秒，采用 H.264 视频与 AAC 立体声。竖屏为 2160 × 3840，横屏为 3840 × 2160。完整包包含两部影片、封面、离线入口、源文件、Blender 工程和 GLB。GitHub 的 **Code → Download ZIP** 仅下载源文件及复核资料。直接浏览请使用上方的完整工程包。

## 适用范围

项目覆盖学院路 601 号本部的 11 个建筑组和 17 个可选地点。图书馆依据校方公开总平面图与实景照片复原，按三栋邻楼近似配准。场地定位、立面细节和右侧庭院梯段仍需现场核实。 本项目使用 AI 辅助编程与三维渲染，独立制作，未经校方认证。仅用于校园风貌展示与建模交流，不作为测绘、施工或实地导航依据。

地理数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，派生空间数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。[数据与处理方法](TLYZ-3D/data/gis/README.md)可直接下载。
另含 [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) 建筑数据，使用 [Shi et al. (2023), East Asian Buildings](https://doi.org/10.5281/zenodo.8174931) 的筛选、投影与归并结果，依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名。Contains modified Copernicus Sentinel data 2026.

Three.js 依 [MIT 许可](TLYZ-3D/viewer/vendor/LICENSE) 提供。环境贴图来自 [Poly Haven](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)，作者 Greg Zaal 与 Jarod Guest，CC0。项目不附参考照片与系统字体。各项第三方许可分别适用，未对其他代码、模型与影片另行授予统一许可。

## 同系列

[安徽大学龙河校区](https://github.com/shoubuxiao45-lab/AHU-Longhe-3D) · [安徽大学磬苑校区](https://github.com/shoubuxiao45-lab/AHU-Qingyuan-3D)
