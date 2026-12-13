# 植被

[景观参数](../../data/metadata/landscape.json)和[生成脚本](../../scripts/generate_vegetation.py)负责生成示意植被。正式导出的植被已嵌入 GLB，树冠近景使用分枝与叶簇，较远处共享简化网格。[叶片贴图生成器](../../scripts/leaf_shader.py)使用程序方式生成透明轮廓。实际品种、树龄和位置需要重新调查。

手工精修的树模型可以在此目录单独维护，之后在 Blender 副本中替换共享网格。当前构建脚本不会自动扫描和导入手工资源。
