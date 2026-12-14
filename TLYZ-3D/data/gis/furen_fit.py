"""从校方公开图纸摘录的地上建筑锚点复算辅礽图书馆在项目中的估计位置。

将脚本放入 data/gis 后运行。也可从其他目录运行并指定工程的 data/gis 路径。
校方 DWG 来源 https://www.tlyz.net/article?id=3798 （2022 年发布）
               https://www.tlyz.net/article?id=3778 （2021 年发布）
两版中用作定位的主体与庭院图块相同。坐标并非学校实测控制点。
"""

import json
import math
import sys
from pathlib import Path
from statistics import mean


def centre(points):
    return tuple((max(t) + min(t)) / 2 for t in zip(*points))


def estimate(gis):
    campus = json.loads((gis / 'campus.json').read_text('utf8'))
    candidates = {b['id']: b['uv'] for b in campus['buildings']}
    anchors = {
        # 使用包围盒中心。CAD 取图面轴，模型取 UV 轴，允许形状与朝向差异。
        # M01 食堂候选。使用轮廓线 41CD/41CE/41CF/3F84/411B/411C/411D 起点。
        'TL-B08': (55656.22056471, 22772.56159107),
        # M02 男生宿舍候选。图面 4E89。
        'TL-B09': (55711.16206471, 22759.95159107),
        # M03 女生宿舍候选。图面 4E88。
        'TL-B10': (55760.61856471, 22738.17032399),
    }
    # 图块 4E8A（块名 1）门廊两边在主墙处的中点，及主墙正面向右方向。
    door = 55751.18569162, 22805.41574330
    facade_angle_deg = -13.826787597
    rotation_deg = -float(campus['axis_angle_deg'])
    a = math.radians(rotation_deg)
    c, s = math.cos(a), math.sin(a)
    offsets = []
    for id_, (x, y) in anchors.items():
        u, v = centre(candidates[id_])
        offsets.append((x - c * u - s * v, y + s * u - c * v))
    origin = tuple(map(mean, zip(*offsets)))

    def uv(pt):
        x, y = (v - z for v, z in zip(pt, origin))
        return (x * c - y * s, x * s + y * c)

    position = uv(door)
    return {
        'assumption': 'DWG 各轴近似对应东、北，单位米。匹配三个邻楼的候选框中心，只估计平移。',
        'origin_cad': [round(x, 6) for x in origin],
        'rotation_deg': rotation_deg,
        'estimated_door_uv': [round(x, 4) for x in position],
        'estimated_angle_uv_deg': round(facade_angle_deg + rotation_deg, 6),
        'anchor_residual_m': {
            k: round(math.dist(uv(pt), centre(candidates[k])), 3)
            for k, pt in anchors.items()
        },
        'limitation': '中心残差反映候选面与图纸的拟合程度。模型的实际空间误差未知。',
    }


if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    print(json.dumps(estimate(folder), indent=2, ensure_ascii=False))
