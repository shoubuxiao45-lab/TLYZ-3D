# 铜陵市第一中学 · 学院路本部 · 三维校园

> 本页为完整包使用手册。文中的离线页面、BLEND 和 GLB 随[完整包](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip)提供。仅克隆源码时，请先设置本机中文字体 AHU_FONT，再从生成脚本重建。

解压后双击[开始浏览（完整包）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip)，或将单文件 [Tongling.html（下载离线版）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/Tongling.html) 用新版 Chrome、Edge 打开。支持离线查看，推荐启用硬件加速。从正门向内看，书形雕塑和科技楼位于广场中轴上。选择“体育馆”可查看曲面挑檐和玻璃带。

## 辅礽图书馆

[直接到馆前（下载离线版）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/Tongling.html) · [仅下载图书馆与前场 GLB](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/fureng.glb) · [复原依据与近景](review/fureng/README.md)

![图书馆正立面](review/fureng/辅礽图书馆_4K.jpg)

图书馆以中国经济学家董辅礽命名，馆名作“辅礽图书馆”。按 F 搜索“辅礽图书馆”“图书馆”或 `TL015` 均可打开该建筑。选中后点“漫游”可从馆前出发。原校园入口、编号和其他楼体仍然保留。随包影片录制于补模之前。

## 覆盖范围

学院路 601 号本部。保留 OSM 历史校界。北侧图书馆及前场按学校总平面图补入，其余区域依据 Overture 建筑候选面、Copernicus 卫星影像和学校照片推定。11 个建筑组包含未核实的北区候选体量。道路、楼位、轮廓和高度均须复测。请把此模型用于校园辨识和展示，避免作为实地导航或施工底图。 本轮包含 17 个可查询对象和 331 个乔木实例及 3 株单独建模的棕榈。建筑分级只代表制作细节，不等同于空间精度。校内地物数不代表校方公布的建筑或设施总数。

| 内容 | 文件 |
|---|---|
| 依据和取舍 | [委托提示词](../铜陵市第一中学-三维建模工程提示词.md) · [来源登记](data/references/README.md) · [底图与证据](data/gis/README.md) |
| 核对与交互 | [总图](review/01_plan.png) · [资产清单](data/metadata/assets.csv) · [查看器操作](viewer/README.md) |
| 模型 | [主场景（完整包）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip) · [体块白模（完整包）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip) · [核心地标（完整包）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip) · [运动场组（完整包）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip) |
| 编辑 | [Blender 工程（完整包）](https://github.com/shoubuxiao45-lab/TLYZ-3D/releases/download/v1.1.0/TLYZ-3D-complete.zip) · [地标参数](data/buildings/architecture.json) · [图书馆参数](data/buildings/fureng.json) · [场景参数](data/metadata/settings.json) · [材质](assets/materials/palette.json) |
| 验收 | [检查记录](review/验收记录.md) · [投影叠合](review/16_projection.svg) · [视频与封面](../发布说明.md) |

模型在局部 ENU 米制坐标中工作，X 东、Y 北、Z 上。导出 GLB 为 X、Z、−Y，Blender 导入后恢复 Z 朝上。对象编号与节点名前缀一致。独立 GLB 包含网格与材质，水面、天空、屏幕空间阴影和锐化属于查看器效果，通用模型软件中会有差异。Blender 工程有 11 台相机，采用 4K 输出设置，图像已嵌入。

## 本地复现

在工程根目录使用 Python 3.12 环境，按顺序运行以下命令。只浏览无需安装依赖。先把二次编辑的文件另存，生成器通过 SHA-256 保护手改的 GLB 与 BLEND。重建会更新程序纹理、派生数据及检查报告。要保留已有贴图，请给 build_campus.py 加上 --keep-textures 参数。

```sh
python -m pip install -r requirements.txt
python data/gis/fureng_fit.py
python data/gis/prepare_gis.py
python data/gis/check_gis.py
python scripts/draw_plan.py
python scripts/build_campus.py
python scripts/footprint_check.py
python scripts/check_fureng.py
python scripts/standalone.py
blender -b --factory-startup -P scripts/blender_scene.py
python scripts/verify_offline.py
python scripts/verify_assets.py
python scripts/verify_fureng.py --uhd
python scripts/verify_web.py library4k uhd shots
python scripts/verify_web.py bench fast
```

在 Windows 上用 Blender 4.5.9 LTS 测试，也可在独立的 Python 3.11 中安装 bpy==4.5.9、numpy==1.26.4 后运行 `python -I scripts/blender_scene.py`。模型校验可用 Node.js，先 `npm install --no-save gltf-validator@2.0.0-dev.3.10`，再 `node scripts/validate_glb.cjs`。调试查看器可运行 `python -m http.server 8000 --bind 127.0.0.1`，访问 [本机页面](http://127.0.0.1:8000/viewer/)。

影片需本机 Chrome 支持 WebCodecs H.264，且 FFmpeg、ffprobe 在 PATH 中。按顺序执行。分镜小样检查三处时刻，最终用各自的 4K 摄影机逐帧输出。

```sh
python scripts/score.py --out scratch/audio
python scripts/film.py scratch/audio --proof
python scripts/film.py scratch/audio --output scratch/release
python scripts/check_film.py scratch/release
```

发布版不附逐字轮廓缓存。重建前请设置 AHU_FONT 指向可授权的中文字体。自行生成缓存后，更换字体前请先备份并移出相应的 .wkt 文件。默认代理字形来自系统楷体。校名和徽记均为近似表达。系统字体文件未随工程分发，商业用途请核对字体与学校标识的许可。

## 署名与范围

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) · Shi et al. (2023), [East Asian Buildings](https://doi.org/10.5281/zenodo.8174931), CC BY 4.0 · Contains modified Copernicus Sentinel data 2026。数据筛选、坐标变换和照片辅助推定见[GIS 说明](data/gis/README.md)。 对外发布时须保留来源、许可，并根据 ODbL 提供相应衍生数据库。Three.js r178 及 RGBELoader 按 [MIT](viewer/vendor/LICENSE) 使用。纯天空 [Kloofendal 48d Partly Cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) 由 Greg Zaal、Jarod Guest 制作，CC0。天空仅用于模拟日光。此项目为独立制作的三维演示，未获校方测绘认证或官方宣传授权。
