"""绘制校园局部米制平面核对图。使用 Pillow 10+，从工作区读取，无网络依赖。
可设置 AHU_FONT、AHU_FONT_BOLD 环境变量来切换中文字体。
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[1]
GIS = BASE / "data" / "gis"
DATA = json.loads((GIS / "campus.json").read_text("utf-8"))
DATE = datetime.fromisoformat(DATA["source"]["retrieved_utc"].replace("Z", "+00:00")).astimezone(
    timezone(timedelta(hours=8))
)
outline = DATA["boundary"]["points"]
hectares = (
    abs(sum(x * b - a * y for (x, y), (a, b) in zip(outline, outline[1:] + outline[:1]))) / 20000
)
BG = "#f6f6f1"

INK = "#252e35"
MID = "#456669"
SOFT = "#678080"
LINE = "#c5d1c9"
TEAL = "#8e3d2f"
WATER = "#84bfce"
GREEN = "#c8dfc5"
BUILDING = "#91a6a3"
ROAD = "#b9a78f"
PLAZA = "#e9dbc1"
PITCH = "#efb67e"
PIN = "#ab462c"
WHITE = "#ffffff"
S = 2
W, H = 1940, 1730
PX = 3.04
X, Y = 292, 846
img = Image.new("RGB", (W * S, H * S), BG)
g = ImageDraw.Draw(img)


def fontpath(bold):
    key = "AHU_FONT_BOLD" if bold else "AHU_FONT"
    candidates = [
        os.environ.get(key, ""),
        "msyhbd.ttc" if bold else "msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "simhei.ttf",
    ]
    for name in candidates:
        if not name:
            continue
        try:
            ImageFont.truetype(name, 16)
        except OSError:
            continue
        return name
    raise RuntimeError("请在 AHU_FONT 和 AHU_FONT_BOLD 中设置中文字体路径。")


F = [fontpath(False), fontpath(True)]


@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype(F[int(bold)], size * S)


def pt(x, y):
    return (round(x * S), round(y * S))


def to_xy(x, y):
    return X + PX * x, Y - PX * y


def line(points, col, width=1):
    g.line([pt(*p) for p in points], fill=col, width=round(width * S), joint="curve")


def box(rect, col):
    g.rectangle([pt(*rect[:2]), pt(*rect[2:])], fill=col)


def dot(x, y, r, col):
    g.ellipse([pt(x - r, y - r), pt(x + r, y + r)], fill=col)


def poly(coords, col, edge=None, w=1):
    g.polygon([pt(*p) for p in coords], fill=col)
    if edge:
        line(coords + [coords[0]], edge, w)


def txt(x, y, s, size, col=INK, bold=False, anchor="lm", halo=0, hc=BG):
    g.text(
        pt(x, y),
        s,
        fill=col,
        font=font(size, bold),
        anchor=anchor,
        stroke_width=round(halo * S),
        stroke_fill=hc,
    )


def ring(f):
    return [to_xy(*p) for p in f["points"]]


def uv(u, v):
    a = radians(DATA["axis_angle_deg"])
    return to_xy(u * cos(a) - v * sin(a), u * sin(a) + v * cos(a))


box((0, 0, W, 10), TEAL)
txt(70, 57, "TONGLING NO. 1 HIGH SCHOOL      /      SITE STUDY     01", 18, TEAL, True)
txt(66, 121, "铜陵市第一中学", 50, INK, True)
txt(470, 127, "学院路校址   ·   空间核对图", 32, TEAL, True)
txt(W - 72, 72, "安徽 · 铜陵    /    铜官区学院路 601 号", 23, INK, True, "rm")
txt(W - 72, 124, "WGS 84    ·    X 东    Y 北    /    米", 19, MID, False, "rm")
line([(72, 176), (W - 72, 176)], LINE, 2)
bd = ring(DATA["boundary"])
poly(bd, WHITE)
ext=ring(DATA["extension"])
poly(ext,"#edf3ed","#a5b8b0",1.4)
for name, col in [("squares", PLAZA), ("green", GREEN)]:
    for f in DATA[name]:
        poly(ring(f), col, "#a3b798", 1.2)
for pit in DATA["squares"][2]["courts"]:
    poly([uv(u,v) for u,v in pit],"#84a2a5",INK,.7)
for f in DATA["roads"]:
    line(ring(f), ROAD, float(f["width_m"]) * PX)
for f in DATA["sports"]:
    poly(ring(f), "#cf7755" if f.get("holes") else "#87af8b", "#936448", 1.4)
    for hole in f.get("holes", []):
        poly([to_xy(*p) for p in hole], "#c9e1bf", WHITE, 2)
for i, f in enumerate(DATA["buildings"]):
    col = TEAL if i in [0, 1, 3, 10] else "#b7896b" if i < 6 else BUILDING
    poly(ring(f), col, INK, 1.4)
    u, v = (
        [(122, 0), (113, 56), (125, 87), (90, -104), (63, -35), (37, 56)][i]
        if i < 6
        else [sum(q) / len(q) for q in zip(*f["uv"])]
    )
    txt(*uv(u, v), f["id"][3:], 18, WHITE, True, "mm", 2, col)
line(bd + [bd[0]], "#315953", 3)
line([to_xy(*p) for p in DATA["gates"][0]["line_points"]], TEAL, 8)
for f in DATA["poi"]:
    dot(*ring(f)[0], 7, TEAL)
for u, v, t in [(-20, 0, "正门"), (46, 0, "一中广场"), (211, -80, "一中运动场"), (75, 32, "草坪")]:
    txt(*uv(u, v), t, 21, INK, True, "mm", 2, WHITE)
cx, cy = 144, 299
txt(cx, cy - 53, "N", 21, INK, True, "mm")
poly([(cx, cy - 34), (cx + 18, cy + 28), (cx, cy + 15), (cx - 18, cy + 28)], INK)
x, y = 98, 1490
for i in range(4):
    box((x + 76 * i, y, x + 85 * (i + 1), y + 10), INK if i % 2 == 0 else WHITE)
line([(x, y), (x + 304, y), (x + 304, y + 10), (x, y + 10), (x, y)], INK, 1.5)
for i in [0, 1, 2, 4]:
    txt(x + i * 76, y - 21, str(i * 25) + (" m" if i == 4 else ""), 17, MID, False, "mm")
line([(1240, 215), (1240, 1540)], LINE, 2)
x = 1304
txt(x, 250, "楼组与证据", 29, TEAL, True)
txt(W - 72, 250, "轮廓依据", 19, SOFT, True, "rm")
for i, f in enumerate(DATA["buildings"]):
    y = 325 + 53 * i
    col = TEAL if i in [0, 1, 3, 10] else "#b7896b" if i < 6 else BUILDING
    box((x, y - 16, x + 57, y + 16), col)
    txt(x + 28, y, f["id"][3:], 16, WHITE, True, "mm")
    txt(x + 78, y, f["name"], 22, INK, True)
    txt(
        W - 72,
        y,
        (
            "照片与开源候选面",
            "斜视照片",
            "候选面合并",
            "卫星与照片",
            "照片与开源候选面",
            "斜视照片",
        )[i]
        if i < 6
        else "校方总图与照片" if i==10 else "机器识别候选面",
        18,
        MID,
        False,
        "rm",
    )
line([(x, 922), (W - 72, 922)], LINE, 2)
txt(x, 980, "平面图例", 28, TEAL, True)
for i, (name, col) in enumerate(
    [
        ("OSM 校界", "#315953"),
        ("道路估计范围", ROAD),
        ("广场铺地", PLAZA),
        ("绿地", GREEN),
        ("运动场跑道", "#cf7755"),
        ("校门和广场地标", TEAL),
    ]
):
    a = x + i % 2 * 285
    b = 1044 + i // 2 * 50
    box((a, b - 7, a + 32, b + 7), col)
    txt(a + 50, b, name, 21, INK)
line([(x, 1199), (W - 72, 1199)], LINE, 2)
txt(x, 1251, "精度说明", 27, TEAL, True)
for i, t in enumerate(
    [
        "正门中心为估计原点，入校方向为东偏南约 6°。",
        "北侧浅绿底为图书馆补模范围，非新校界。",
        "运动场参考 10 米分辨率卫星影像拟合。",
        "未确认的区域留空，楼高与路宽均待测。",
        "本图仅供建模参考，不作为测量或通行依据。",
    ]
):
    txt(x, 1317 + 45 * i, t, 21, MID)
line([(72, 1588), (W - 72, 1588)], LINE, 2)
txt(
    72,
    1630,
    "© OpenStreetMap contributors   ·   Overture Maps Foundation   /   ODbL 1.0    ·    https://www.openstreetmap.org/copyright",
    18,
    MID,
)
txt(
    72,
    1671,
    "Shi et al. (2023)   ·   doi:10.5281/zenodo.8174931   /   CC BY 4.0    ·    Contains modified Copernicus Sentinel data 2026",
    18,
    MID,
)
txt(W - 72, 1652, "三维复原研究    /    估计布局", 20, TEAL, True, "rm")
out = BASE / "review" / "01_plan.png"
out.parent.mkdir(parents=True, exist_ok=True)
img.resize((W, H), Image.Resampling.LANCZOS).save(out, optimize=True)
print(out)
