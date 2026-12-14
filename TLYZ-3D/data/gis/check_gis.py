"""离线验证空间资料、归属、工程坐标及运动场估算，写出 checks.json。"""

import json
from itertools import combinations
from math import hypot

import numpy as np
from prepare_gis import BASE, build, enu, groups
from shapely.geometry import LineString, Point, Polygon


def load(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


if not __debug__:
    raise RuntimeError("请关闭 Python -O 以执行几何检查。")
data = load("campus.json")
assert data == json.loads(json.dumps(build())), "与本地快照和估算参数不一致"
raw = load("candidates.geojson")
cal = load("calibration.json")
site = Polygon(data["boundary"]["points"])
extension=Polygon(data["extension"]["points"])
assert extension.is_valid and extension.intersects(site)
combined=site.union(extension)
assert combined.geom_type=="Polygon"
assert site.is_valid and data["boundary"]["id"] == "w853301959"
assert site.boundary.distance(Point(0, 0)) < 0.001
ids = [f["id"] for k in groups for f in data[k]]
assert len(ids) == len(set(ids))
refs = {f["internal_ref"] for f in raw["features"]}
used = {key for b in data["buildings"] for key in b["sources"] if key in refs}
assert len(refs) == 17 and used == refs
all_refs = refs | {"S2", "OSM"} | set(cal["photo_references"]) | set(cal["site_plans"])
geoms = {}
residuals = []
for k in groups:
    for f in data[k]:
        assert set(f["sources"]) <= all_refs and f["confidence"] and f["estimated"]
        coords = f["points"]
        assert len(coords) == len(f["uv"])
        for uv, p in zip(f["uv"], coords):
            x, y = enu(uv)
            residuals.append(hypot(x - p[0], y - p[1]))
        if f["kind"] == "point":
            g = Point(coords[0])
        elif f["kind"] == "line":
            g = LineString(coords)
        else:
            g = Polygon(coords, f.get("holes", []))
            check_site = combined if f["id"] in {"TL-B11","TL-S03"} else site
            assert check_site.covers(g), f["id"]
        assert g.is_valid and not g.is_empty
        geoms[f["id"]] = g
assert max(residuals) < 0.002
buildings = {f["id"]: geoms[f["id"]] for f in data["buildings"]}
for a, b in combinations(buildings, 2):
    assert buildings[a].intersection(buildings[b]).area < 0.0001, (a, b)
outside = {}
road_length = 0.0
for f in data["roads"]:
    line = geoms[f["id"]]
    road_length += line.length
    corridor = line.buffer(f["width_m"] * 0.5, cap_style="flat")
    assert all(corridor.intersection(g).area < 0.0001 for g in buildings.values()), f["id"]
    if f["id"]=="TL-R10":
        assert combined.covers(line)
    elif line.difference(site).length > 0.001:
        outside[f["id"]] = round(line.difference(site).length, 3)
assert set(outside) == {"TL-R01"}
gate = LineString(data["gates"][0]["line_points"])
track = geoms["TL-T01"]
assert Polygon(track.interiors[0]).covers(geoms["TL-T02"])
assert all(track.disjoint(g) for g in buildings.values())


def fit_distance(p):
    x, y = red[:, 0] - p[0], red[:, 1] - p[1]
    a = np.deg2rad(p[2])
    u = x * np.cos(a) + y * np.sin(a)
    v = y * np.cos(a) - x * np.sin(a)
    return np.hypot(u, np.maximum(0, np.abs(v) - p[4])) - p[3]


# Robust IRLS on the stadium outline. Refit from the stored red-pixel centres.
sat = cal["satellite"]
red = np.array(sat["red_pixel_centers_uv"])
p = np.array([204.0, -90.0, -5.0, 42.0, 42.0])
for _ in range(100):
    err = fit_distance(p)
    jac = np.column_stack(
        [(fit_distance(p + v) - fit_distance(p - v)) / (2e-4) for v in np.eye(5) * 1e-4]
    )
    w = (1 + (err / 5.0) ** 2) ** (-0.25)
    step = np.linalg.lstsq(jac * w[:, None], -err * w, rcond=None)[0]
    p += step
    if np.linalg.norm(step) < 1e-7:
        break
assert np.max(np.abs(p - sat["track_fit_cx_cy_angle_radius_half_straight"])) < 0.03
roof = np.array(sat["pale_roof_pixel_centers_uv"])
report = {
    "scope": "二维设计估计与快照的一致性、平面楼组间及道路外扩与楼组之间的相交检查。不能据此推断实地精度。",
    "offline_rebuild_matches": True,
    "osm_boundary_id": data["boundary"]["id"],
    "source_area_m2": round(site.area, 2),
    "bounds_xy_m": list(site.bounds),
    "additional_model_terrain_m2":round(combined.area-site.area,2),
    "library_outside_historic_boundary_m2":round(geoms["TL-B11"].difference(site).area,2),
    "extension_scope":"仅图书馆及其前场、连接道使用扩展地表，原校界独立保留。",
    "counts": {k: len(data[k]) for k in groups},
    "unique_ids": len(ids),
    "overture_candidates": len(refs),
    "estimated_building_groups": len(buildings),
    "surveyed_heights": 0,
    "polygons_valid": sum(g.geom_type == "Polygon" for g in geoms.values()),
    "building_overlaps": [],
    "full_width_road_building_overlaps": [],
    "road_centreline_m": round(road_length, 2),
    "uv_roundtrip_max_m": round(max(residuals), 6),
    "outside_boundary": {
        "road_centreline_m": outside,
        "gate_end_max_distance_m": round(max(site.distance(Point(p)) for p in gate.coords), 3),
        "note": "正门与校界斜交，模型门宽为估算，未强制移动或旋转门房。",
    },
    "satellite_check": {
        "red_pixels": len(red),
        "robust_fit_uv_angle_radius_half_length": p.round(3).tolist(),
        "red_pixel_radial_median_abs_distance_m": round(
            float(np.median(np.abs(fit_distance(p)))), 2
        ),
        "pale_roof_pixel_count": len(roof),
        "pale_roof_mean_uv_m": np.mean(roof, axis=0).round(2).tolist(),
        "note": "距拟合红区的统计值，不是建筑或跑道定位误差。",
    },
}
s = json.dumps(report, ensure_ascii=False, indent=2)
(BASE / "checks.json").write_text(s + "\n", encoding="utf-8", newline="\n")
print(s)
