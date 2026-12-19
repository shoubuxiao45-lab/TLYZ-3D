"""从本地 OSM、Overture 快照和有影像依据的估计参数复建校园平面。"""

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

from shapely.geometry import Polygon

BASE = Path(__file__).resolve().parent
ORIGIN = [117.82724098, 30.93673489]
ANGLE = -6.43
groups = "buildings roads water sports gates green parking poi squares".split()


def enu(uv):
    a = radians(ANGLE)
    u, v = uv
    return [round(u * cos(a) - v * sin(a), 3), round(u * sin(a) + v * cos(a), 3)]


def local(xy):
    a = radians(ANGLE)
    x, y = xy
    return [round(x * cos(a) + y * sin(a), 3), round(y * cos(a) - x * sin(a), 3)]


def ecef(lon, lat):
    lng, t = radians(lon), radians(lat)
    e = 6.6943799901413165e-3
    n = 6378137 / sqrt(1 - e * sin(t) ** 2)
    return n * cos(t) * cos(lng), n * cos(t) * sin(lng), n * (1 - e) * sin(t)


def project(p):
    lon, lat = map(radians, ORIGIN)
    x, y, z = [a - b for a, b in zip(ecef(*p), ecef(*ORIGIN))]
    return [
        round(-sin(lon) * x + cos(lon) * y, 3),
        round(-sin(lat) * cos(lon) * x - sin(lat) * sin(lon) * y + cos(lat) * z, 3),
    ]


def build():
    osm = ET.parse(BASE / "campus.osm").getroot()
    nodes = {
        n.get("id"): project([float(n.get("lon")), float(n.get("lat"))]) for n in osm.iter("node")
    }
    w = next(osm.iter("way"))
    pts = [nodes[n.get("ref")] for n in w.findall("nd")][:-1]
    site = Polygon(pts)
    raw = json.loads((BASE / "candidates.geojson").read_text("utf8"))
    cands = {f["internal_ref"]: f for f in raw["features"]}
    outlines = {
        k: [project(p) for p in f["geometry"]["coordinates"][0][:-1]] for k, f in cands.items()
    }
    assert len(cands) == 17 and all(site.covers(Polygon(p)) for p in outlines.values())
    data = {
        "origin": ORIGIN,
        "origin_id": "TL-G01",
        "origin_method": "Estimated intersection of plaza axis and west OSM boundary. Not a surveyed entrance.",
        "axis_angle_deg": ANGLE,
        "coordinates": "WGS84 to ECEF to local ENU, metres. X east Y north. uv = gate-axis coordinates. No surveyed elevations.",
        "boundary": {
            "id": "w853301959",
            "name": "铜陵市第一中学",
            "kind": "polygon",
            "points": pts,
            "uv": list(map(local, pts)),
            "tags": {a.get("k"): a.get("v") for a in w.findall("tag")},
            "version": int(w.get("version")),
            "edited": w.get("timestamp"),
            "confidence": "OSM 校界，非实测",
        },
        **{k: [] for k in groups},
    }

    def feature(group, ident, name, uv, tags, refs, evidence, kind="polygon", conf="低"):
        obj = {
            "id": "TL-" + ident,
            "name": name,
            "kind": kind,
            "points": [enu(p) for p in uv],
            "uv": [list(p) for p in uv],
            "tags": {**tags, "name": name},
            "version": 1,
            "edited": None,
            "sources": refs.split(),
            "basis": evidence,
            "confidence": conf,
            "estimated": True,
        }
        data[group].append(obj)
        return obj

    def building(ident, name, outline, refs, why, lev=0):
        obs = refs.split()
        source = [s for s in obs if s in cands]
        uv = [local(p) for p in outlines[outline]] if isinstance(outline, str) else outline
        b = feature("buildings", ident, name, uv, {"building": "school"}, refs, why)
        if isinstance(outline, str):
            b["points"] = outlines[outline]
        b["candidate_ids"] = [cands[k]["id"] for k in source]
        b["levels_estimate"] = lev or None
        b["footprint_method"] = (
            "overture_candidate" if isinstance(outline, str) else "photo_interpretation"
        )
        return b

    building(
        "B01",
        "科技楼",
        [
            (114, 30),
            (114, 7),
            (111, 7),
            (111, -7),
            (114, -7),
            (114, -30),
            (150, -30),
            (150, -18),
            (132, -18),
            (132, 17),
            (154, 17),
            (154, 10),
            (162, 10),
            (162, 32),
            (136, 32),
            (136, 30),
        ],
        "M09 M10 M11 M12 M13 M15 P5539 P5530 P5531 P6113 P3484",
        "中央穹顶、楼前书形雕塑与后侧运动场可相互核对。前后翼、南翼与塔楼的连通范围依据照片估计。",
        5,
    )
    building(
        "B02",
        "逸夫楼",
        [(64, 52), (64, 68), (115, 68), (115, 64), (164, 64), (164, 45), (104, 45), (104, 52)],
        "P5544 P5538 P5530 P3484 P6113 S2",
        "北侧折接式楼组。题字可见，楼体分段与连接部位按斜视图估计。",
        5,
    )
    building(
        "B03",
        "实验楼候选",
        [
            (90, 80),
            (130, 76),
            (143, 76),
            (143, 67),
            (158, 67),
            (157, 96),
            (138, 98),
            (98, 103),
            (97, 92),
            (91, 90),
        ],
        "M04 M06 M07 M08 P5536 P6113",
        "北侧组团按三块候选屋面合并，实验楼名称对应关系和内部天井未核实。",
        4,
    )
    # Pale roof in the 10 m Sentinel-2 raster, with silhouette from the school photograph.
    building(
        "B04",
        "体育馆",
        [(90 + 36 * cos(i * pi / 24), -104 + 27 * sin(i * pi / 24)) for i in range(48)],
        "M17 P5540 P6113 P3484 S2",
        "M17 只覆盖部分浅色屋面。中心和外包络结合卫星可见亮区及椭圆檐口估计。",
        2,
    )
    building(
        "B05",
        "广场南侧楼组",
        [
            (23, -25),
            (51, -25),
            (51, -29),
            (78, -29),
            (78, -27),
            (104, -27),
            (104, -43),
            (79, -43),
            (79, -45),
            (23, -42),
        ],
        "M14 M16 P3484 P6113 P5530",
        "广场右侧低楼，候选屋面有断裂，按实景补足外缘。功能与栋数待核。",
        3,
    )
    building(
        "B06",
        "广场北侧楼",
        [(21, 46), (38, 46), (38, 51), (55, 51), (55, 63), (21, 63)],
        "P3484 P6113",
        "由两幅广场斜视图估计近门低楼。无单独矢量轮廓，功能待核。",
        3,
    )
    for ident, k in [("B07", "M05"), ("B08", "M01"), ("B09", "M02"), ("B10", "M03")]:
        building(
            ident, "北区候选楼体 " + k, k, k, "保留开放数据检测轮廓。用途、名称、楼高和现状待核。"
        )
    # Keep the historical OSM polygon unchanged. The school plan locates
    # the library beyond its northern edge. The patch only supports rendering.
    import sys
    sys.path.insert(0, str(BASE.parents[1] / "scripts"))
    import fureng, fureng_court
    fc = fureng.config()
    ext = fc["extension_uv"]
    data["extension"] = dict(uv=ext, points=[enu(v) for v in ext], sources=["D3798", "P6113"],
        estimated=True, basis="图书馆补模的地表边缘，外沿仅作衔接，非地籍或现行校界。")
    def outline_fc(g):
        return [list(q) for q in fureng.uv_geometry(fc,g).exterior.coords[:-1]]
    lib = building("B11", "辅礽图书馆", outline_fc(fureng.footprint()),
        "D3798 P6113 P6689 P6689-3 P3177 P5543 P3172",
        "校方总图与航拍对应北侧扩建区。主楼、弧翼及两处庭院按总图重建，整体配准为估计。", 3)
    lib.update(footprint_method="registered_school_plan", confidence="轮廓有总图依据，位置为近似配准", design_height_m=fc["height"])
    gate = feature(
        "gates",
        "G01",
        "正门",
        [(0, 0)],
        {"barrier": "gate"},
        "P5529 P3484 P6113 OSM",
        "学院路方向入口，西侧校界与中心轴的估计交点。门房在内的总宽为比例估算。",
        "point",
    )
    gate.update(line_points=[enu((0, v)) for v in [-24.4, 24.4]], length_m=48.8)

    def rect(a, b, c, d):
        return [(a, b), (c, b), (c, d), (a, d)]

    feature(
        "squares",
        "S01",
        "一中广场",
        rect(16, -14.5, 109, 14.5),
        {"place": "square"},
        "P5530 P6113 P3484",
        "由正门石、书形雕塑和科技楼立面估算中心轴与边缘。",
    )
    feature(
        "squares",
        "S02",
        "体育馆前铺地",
        rect(16, -76, 54, -47),
        {"place": "square"},
        "P6113 P5540",
        "靠近体育馆入口的铺地，外轮廓为估计。",
    )
    plaza = feature("squares", "S03", "图书馆前场", outline_fc(fureng_court.plaza()),
        {"place":"square"}, "D3798 P3177 P3177-14 P3184",
        "总图平台控制范围，实际铺地扣除建筑和两处下沉广场。")
    plaza["courts"] = [outline_fc(g) for g in fureng_court.pit().geoms]
    for k, name, u, v in [("P01", "书形雕塑", 70, 0), ("P02", "广场旗杆", 14, 0)]:
        feature(
            "poi",
            k,
            name,
            [(u, v)],
            {},
            "P5530 P6113 P3484",
            "沿广场中轴，距门距离由照片估算。",
            "point",
        )
    for ident, name, uv in [
        ("L01", "广场北草坪", rect(19, 24, 94, 40)),
        ("L02", "广场北侧绿带", rect(19, 15, 96, 19)),
        ("L03", "广场南侧绿带", rect(19, -20, 96, -15)),
        (
            "L04",
            "馆前圆形绿地",
            [(34 + 8 * cos(i * pi / 16), -61 + 8 * sin(i * pi / 16)) for i in range(32)],
        ),
    ]:
        feature(
            "green",
            ident,
            name,
            uv,
            {"landuse": "grass"},
            "P6113 P5530 P3484",
            "以航拍中连续可辨认的绿带为依据。树位和用地边缘需核实。",
        )
    for i, (uv, width, kind) in enumerate(
        [
            (
                [(0, 9), (10, 9), (13, 21.5), (102, 21.5), (102, -22), (12, -22), (9, -9), (0, -9)],
                4,
                "service",
            ),
            ([(12, 21.5), (12, 43), (110, 39), (169, 40)], 5, "service"),
            ([(12, 43), (19, 73), (84, 72)], 4, "footway"),
            ([(12, -22), (12, -73), (22, -89), (43, -92)], 5, "service"),
            ([(12, -50), (71, -51), (113, -53), (143, -58)], 4, "service"),
            ([(102, -22), (107, -23), (108, -37), (108, -53)], 3, "footway"),
            ([(48, 23.5), (48, 40)], 1.8, "footway"),
            ([(15, 42), (16, -22)], 3, "footway"),
            ([(53, -51), (53, -77)], 3, "footway"),
        ],
        1,
    ):
        f = feature(
            "roads",
            f"R{i:02d}",
            "",
            uv,
            {"highway": kind, "width": str(width)},
            "P6113 P3484 P5530",
            "由公开航拍可见铺装与楼间通道估计中心线和宽度。未核实通行属性。",
            "line",
        )
        f.update(closed=False, width_m=width)

    # Through the gap between the teaching block and the eastern pavilion.
    access=feature("roads", "R10", "图书馆前通道",
            [(169,40),(171,69),(162,96),(155,111),(155,138),(156,149),(151,152)],
            {"highway":"footway","width":"4"}, "D3798 P6113 P3177",
            "依据总图及楼间开口估计连接线，具体铺地边线与通行属性待核。","line")
    access.update(closed=False,width_m=4)
    # Running field axis estimated from red track pixels. Positive long-axis vector is northeast.
    def sportuv(x, y):
        a = radians(-6.41)
        return (212.24 + cos(a) * x - sin(a) * y, -79.70 + sin(a) * x + cos(a) * y)

    def oval(radius):
        return [
            sportuv(radius * cos(a), y + radius * sin(a))
            for sign in [0, 1]
            for y in [39.21 if sign == 0 else -39.21]
            for a in [pi * (sign + i / 32) for i in range(33)]
        ]

    track = feature(
        "sports",
        "T01",
        "一中运动场",
        oval(45),
        {"leisure": "track", "sport": "athletics", "surface": "tartan"},
        "S2 P5531 P6113",
        "用 Sentinel-2 红色像元拟合两直道及半圆端部，内外圈宽度估计。",
    )
    track.update(
        holes=[[enu(p) for p in oval(37)]],
        uv_holes=[oval(37)],
        center_uv=[212.24, -79.70],
        angle_deg=-12.84,
    )
    feature(
        "sports",
        "T02",
        "场内足球场",
        [sportuv(*p) for p in rect(-29, -47, 29, 47)],
        {"leisure": "pitch", "sport": "soccer"},
        "S2 P5531",
        "仅能判定场内足球用途与轴向；边线与长度为估计。",
    )
    data["source"] = {
        "url": osm.get("source"),
        "retrieved_utc": osm.get("retrieved_utc"),
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors · Overture Maps Foundation · Shi et al. (2023), CC BY 4.0 · Contains modified Copernicus Sentinel data 2026",
        "copyright": osm.get("attribution"),
        "snapshot_sha256": hashlib.sha256((BASE / "campus.osm").read_bytes()).hexdigest(),
        "overture": raw["source"],
        "candidates_sha256": hashlib.sha256((BASE / "candidates.geojson").read_bytes()).hexdigest(),
    }
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", type=Path, default=BASE)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    d = build()
    (args.out / "campus.json").write_text(
        json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf8", newline="\n"
    )
    print({k: len(d[k]) for k in groups})
