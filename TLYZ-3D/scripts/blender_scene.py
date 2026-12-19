"""Import the campus GLB, make an editable Blender scene and verify the saved file.

Run with Python + bpy 4.5, or blender -b --factory-startup -P scripts/blender_scene.py.
All inputs and outputs are relative to the project directory, overridable with --root.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct
import sys

import bpy
import numpy as np
from mathutils import Vector, Matrix


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def choose_destination(directory, previous):
    # A designer's edit changes the hash. Never overwrite an unknown blend.
    for n in range(1000):
        name = ("Tongling.blend" if n == 0 else "Tongling.generated.blend" if n == 1
                else f"Tongling.generated.{n:03d}.blend")
        dst = directory / name
        if not dst.exists() or previous.get(name) == file_hash(dst):
            return dst
    raise FileExistsError("No free generated scene name")


def collection(parent, name, color=0):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    if color:
        c.color_tag = f"COLOR_{color:02d}"
    return c


def setup_collection_tree(scene, meta, expected):
    groups = [
        collection(scene.collection, n, i+1) for i, n in enumerate([
            "01  地标建筑与景观", "02  其他建筑 · 估计", "03  场地与道路",
            "04  植被 · 共享网格", "05  运动场地", "06  设施与小品",
            "07  相机与光照"
        ])
    ]
    names = {x["id"]: x["name"] for x in meta["assets"]}
    imported = [o for o in scene.objects if o.type == "MESH"]
    original = list(scene.collection.objects)
    sub, pivots = {}, {}
    for obj in imported:
        key = obj.name.partition("__")[0]
        obj["asset_id"] = key
        if key=="FURENGPLAZA":
            if key not in sub:sub[key]=collection(groups[0],"TL015  馆前广场与下沉庭院")
            target=sub[key]
            if "TL015" in pivots:
                obj.parent=pivots["TL015"]
                obj.matrix_parent_inverse=Matrix.Translation(-pivots["TL015"].location)
        elif key.startswith(("TL", "OSM")):
            if key not in sub:
                label = key + "  " + names.get(key, "")
                sub[key] = collection(groups[0 if key in ("TL001","TL002","TL003","TL004","TL015") or key.startswith("TL1") else 1], label)
                if key in expected:
                    lo, hi = np.array(expected[key])
                    centre = (lo + hi)*.5
                    centre[2] = lo[2]
                    pivot = bpy.data.objects.new(key + "  整体控制", None)
                    pivot.empty_display_type = "PLAIN_AXES"
                    pivot.empty_display_size = 1.2
                    pivot.location = centre
                    pivot["asset_id"] = key
                    pivot["name_zh"] = names.get(key, "")
                    sub[key].objects.link(pivot)
                    pivots[key] = pivot
            if key in pivots:
                obj.parent = pivots[key]
                obj.matrix_parent_inverse = Matrix.Translation(-pivots[key].location)
            target = sub[key]
        elif key.upper().startswith(("VEG", "TREE", "PLANT", "SHRUB", "BUSH")):
            target = groups[3]
        elif key.upper().startswith(("WATER", "COURT", "TRACK", "POOL", "FIELD")):
            target = groups[4]
        elif key.upper().startswith(("PROP", "LIGHT", "LAMP", "BENCH", "SIGN")):
            target = groups[5]
        else:
            target = groups[2]
        target.objects.link(obj)
    for obj in original:
        if obj.type == "MESH":
            scene.collection.objects.unlink(obj)
    bpy.context.view_layer.update()
    return groups[-1]


def cameras(scene, group, meta):
    def make(name, eye, target, ortho=0):
        cam = bpy.data.cameras.new(name)
        cam.clip_start, cam.clip_end = .09, 6500
        cam.sensor_fit = "VERTICAL"
        cam.sensor_height = 24
        cam.lens = 12/math.tan(math.radians(meta.get("fov", 50))/2)
        if ortho:
            cam.type, cam.ortho_scale = "ORTHO", ortho
        obj = bpy.data.objects.new(name, cam)
        group.objects.link(obj)
        obj.location = eye
        if not ortho:
            obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()
        obj["target_enu"] = list(target)
        return obj

    scene.camera = make("CAM_01  正门向内", meta["camera"], meta["target"])
    for item in meta["assets"]:
        if item["id"] in ("TL002","TL003","TL004","TL015","TL007","TL101","TL102","TL103") and item.get("camera") and item.get("target"):
            make("CAM_" + item["id"][2:] + "  " + item["name"], item["camera"], item["target"])
    center = meta["center"]
    make("CAM_90  校园鸟瞰", meta["overview"], center)
    make("CAM_91  北向上正交总图", [*center[:2], 1300], center, max(450,meta.get("extent", 430)*1.10))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.clip_start, space.clip_end = .1, 6500
            space.region_3d.view_distance = 320
            space.region_3d.view_location = center
            space.region_3d.view_perspective = "CAMERA"
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
            space.overlay.show_extras = False
            space.overlay.show_relationship_lines = False
            space.overlay.show_floor = False


def lights(scene, group, sky_image):
    sun = bpy.data.lights.new("晴天日光 · 示意", "SUN")
    sun.energy = 2.78
    sun.angle = math.radians(1.05)
    sun.color = (1.0,.92,.81)
    obj = bpy.data.objects.new(sun.name,sun)
    obj.location = (306,-115,290)
    obj.rotation_euler = Vector((.5545,.375,-.743)).to_track_quat("-Z","Y").to_euler()
    group.objects.link(obj)
    world = bpy.data.worlds.new("天空 · 日间")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    bg = tree.nodes.get("Background")
    bg.inputs["Strength"].default_value = .79
    env = tree.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(str(sky_image))
    env.image.pack()
    env.image.filepath = '//../assets/textures/daylight.hdr'
    # An explicit sun handles the direct light component. Limit the world contribution.
    clamp = tree.nodes.new('ShaderNodeVectorMath')
    clamp.operation = 'MINIMUM'
    clamp.inputs[1].default_value = (7.,7.,7.)
    env.location,clamp.location=(-620,0),(-310,0)
    tree.links.new(env.outputs['Color'],clamp.inputs[0])
    tree.links.new(clamp.outputs[0],bg.inputs["Color"])


def import_scene(src, dst, meta, expected):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "铜陵市第一中学 · 本部"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    scene["axes"] = "X east / Y north / Z up · m"
    scene["source"] = "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright · Overture Maps Foundation · Shi et al. 2023 (CC BY 4.0) · Contains modified Copernicus Sentinel data 2026"
    scene["scope"] = "本部校内位置、建筑形态、高程与植被为估算。手工精修建议另存为 Tongling.art.blend。"
    scene.render.resolution_x,scene.render.resolution_y = 3840,2160
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = "//../review/Tongling_"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.import_scene.gltf(filepath=str(src), import_pack_images=True,import_scene_as_collection=False,
                              import_select_created_objects=False,import_shading="NORMALS")
    # Texture-linked materials should still retain their base color in solid view.
    with src.open("rb") as f:
        f.seek(12)
        n, _ = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(n))
    for description in gltf["materials"]:
        material = bpy.data.materials.get(description["name"])
        if material:
            material.diffuse_color = description["pbrMetallicRoughness"]["baseColorFactor"]
    rig = setup_collection_tree(scene, meta, expected)
    cameras(scene, rig, meta)
    lights(scene, rig, src.parent.parent/'assets/textures/daylight.hdr')
    for im in bpy.data.images:
        if im.source == "FILE" and not im.packed_file:
            im.pack()
    bpy.context.view_layer.update()
    result = bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=False)
    if "FINISHED" not in result:
        raise RuntimeError("Cannot write the output blend")


def verify(dst, expected):
    """Read actual saved mesh vertices after all node transforms, not local box corners."""
    bpy.ops.wm.open_mainfile(filepath=str(dst),load_ui=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    stats = {}
    count = triangles = 0
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        count += 1
        triangles += len(obj.data.loop_triangles)
        key = obj.get("asset_id", "")
        if key not in expected:
            continue
        v = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
        obj.data.vertices.foreach_get("co",v)
        transform = np.asarray(obj.matrix_world,dtype=np.float64)
        v = v.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]
        lo,hi = stats.get(key,(np.full(3,np.inf),np.full(3,-np.inf)))
        stats[key] = np.minimum(lo,v.min(axis=0)), np.maximum(hi,v.max(axis=0))
    files = [i for i in bpy.data.images if i.source == "FILE"]
    missing = [i.name for i in files if not i.packed_file or not i.size[0]]
    checks = {}
    max_pct = max_m = 0.
    for key, reference in expected.items():
        if key not in stats:
            checks[key] = {"pass":False, "error":"missing object"}
            continue
        actual = np.array(stats[key])
        ref = np.asarray(reference)
        size = ref[1]-ref[0]
        change = abs((actual[1]-actual[0])-size)
        rel = np.divide(change*100,size,out=np.zeros(3),where=size>1e-5)
        offset = float(np.max(abs(actual-ref)))
        pct = float(rel.max())
        checks[key] = {"pass":pct<=.5 and offset<=.01, "bounds_m":actual.round(6).tolist(),
                       "dimension_delta_pct":rel.round(7).tolist(),"max_bound_delta_m":round(offset,7)}
        max_pct,max_m = max(max_pct,pct),max(max_m,offset)
    return {
        "pass": bool(expected) and not missing and all(item["pass"] for item in checks.values()),
        "note":"GLB 导入 Blender 并保存、再打开后的 ENU 世界坐标包围盒对照。仅验证数据转换，无法反映实地测量精度。",
        "blender":bpy.app.version_string, "scene":"scene/"+dst.name, "scene_bytes":dst.stat().st_size,
        "meshes":len(bpy.data.meshes), "mesh_nodes":count, "triangles_including_instances":triangles,
        "materials":len(bpy.data.materials), "packed_images":len(files)-len(missing), "missing_images":missing,
        "cameras":[x.name for x in scene.objects if x.type=="CAMERA"],
        "threshold_pct":.5, "position_threshold_m":.01, "reference_count":len(expected),
        "max_dimension_delta_pct":round(max_pct,7), "max_bound_delta_m":round(max_m,7), "objects":checks
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    if bpy.app.binary_path and "--" not in sys.argv:
        args = []
    root = parser.parse_args(args).root.resolve()
    metadata = root/"data/metadata"
    meta = read(metadata/"viewer.json")["scenes"][0]
    expected = read(metadata/"bounds.json")
    check_path = root/"review/blender_check.json"
    check_path.parent.mkdir(exist_ok=True,parents=True)
    output = root/"scene"
    output.mkdir(exist_ok=True,parents=True)
    previous = read(check_path).get("generated_sha256",{}) if check_path.exists() else {}
    dst = choose_destination(output,previous)
    import_scene(root/"export/tongling.glb", dst, meta, expected)
    report = verify(dst,expected)
    previous[dst.name] = file_hash(dst)
    report["generated_sha256"] = previous
    check_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("objects","generated_sha256")}))
    if not report["pass"]:
        raise RuntimeError("Review the failed checks in review/blender_check.json")


if __name__ == "__main__":
    main()
