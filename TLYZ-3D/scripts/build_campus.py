"""One-command deterministic campus build. Never opens manual projects."""
import csv,sys,hashlib
from import_gis import *
from export_glb import textures, export
import generate_roads as roads

def scene(model,key,title,subtitle,eye,at,extent,**kw):
    return dict(id=key,title=title,subtitle=subtitle,file='../export/'+key+'.glb',
                camera=eye,target=at,extent=extent,assets=sorted(model.assets,key=lambda a:not a['priority']),**kw)

def campus(d,plants=True):
    model=Model()
    buildings(model,d)
    roads.make(model,d)
    if plants:
        from generate_vegetation import campus_trees
        campus_trees(model,d)
    settings=config()['view']
    for key in ('camera','target','walkCamera','walkTarget','overview','center','extent','fov'):
        assert key in settings
        if key not in ("extent","fov"):settings[key]=uvpoint(d,settings[key])
    settings["eye"]=settings.pop("camera");settings["at"]=settings.pop("target")
    cfg=scene(model,'tongling','学院路本部',f"{len(d['buildings'])} 个建筑组 · 校内位置与尺寸为估算",north=True,axis_angle_deg=d["axis_angle_deg"],**settings)
    save('data/metadata/bounds.json',{a['id']:model.parts[a['id']].bounds() for a in model.assets})
    return model,cfg

def write_inventory(scenes):
    with (ROOT/'data/metadata/assets.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(['ID','名称','场景','等级','本部数据编号','来源','平面定位','精度说明'])
        for sc in scenes:
            for a in sc['assets']:
                out.writerow([a['id'],a['name'],sc['title'],a.get('level','B'),a.get('anchor',a.get('osm','')),a['url'],'据公开影像和数据推定',a['detail']])

def check_outputs():
    # Refuse to replace untracked meshes or changed output files. Originals and
    # manual refinements can also be kept separately in assets/architecture/.
    report='review/build.json'
    previous=read(report)['files'] if (ROOT/report).is_file() else []
    known={v['file']:v.get('sha256') for v in previous}
    for name in ('tongling','white','core','sports','fureng'):
        dst=ROOT/'export'/(name+'.glb')
        if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest()!=known.get(dst.name):
            raise RuntimeError(f'{dst.name} 已修改，保留手工原件。请将其另存后移出生成目录。')

def main():
    check_outputs()
    if '--keep-textures' not in sys.argv:textures()
    d=roads.layout(load())
    m=Model();buildings(m,d,True);roads.make(m,d,True)
    reports=[export(m,'white.glb')]
    m,c=campus(d)
    scenes=[c]
    reports.append(export(m,'tongling.glb'))
    reports.append(export(m,'core.glb',{'TL001','TL002','TL003','TL015','FURENGPLAZA','TL101','TL103'}))
    reports.append(export(m,'fureng.glb',{'TL015','FURENGPLAZA'}))
    reports.append(export(m,'sports.glb',{'TL004','TL102','TL105'}))
    save('data/metadata/viewer.json',dict(scenes=scenes))
    write_inventory(scenes)
    save('review/build.json',dict(summary=m.stats,files=reports))
if __name__=='__main__':main()
