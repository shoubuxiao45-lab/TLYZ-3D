"""Compare the library binaries, the plan registration and the court masks offline."""
import json, hashlib, sys, math, struct
from pathlib import Path
from shapely.geometry import Polygon
from geometry import read, save, ROOT
import fureng, fureng_court

sys.path.insert(0,str(ROOT/'data/gis'))
from fureng_fit import estimate

def mesh_hashes(name):
    data=(ROOT/'export'/name).read_bytes()
    tag,version,size,jlen,jtag=struct.unpack_from('<4sIIII',data)
    assert (tag,version,size,jtag)==(b'glTF',2,len(data),0x4e4f534a)
    doc=json.loads(data[20:20+jlen])
    assert all('uri' not in im for im in doc.get('images',[]))
    assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0]
    out={}
    for node in doc['nodes']:
        if node['name'].split('__')[0] not in {'TL015','FURENGPLAZA'}:
            assert name!='fureng.glb'
            continue
        assert not any(k in node for k in ['translation','rotation','matrix','scale'])
        h=hashlib.sha256()
        for part in doc['meshes'][node['mesh']]['primitives']:
            for i in [part['indices'],*part['attributes'].values()]:
                acc=doc['accessors'][i]
                view=doc['bufferViews'][acc['bufferView']]
                off=jlen+28+view.get('byteOffset',0)
                h.update(data[off:off+view['byteLength']])
        out[node['name']]=h.hexdigest()
    return out

if __name__=='__main__':
    if not __debug__:raise RuntimeError('请开启断言检查')
    params=fureng.config()
    fit=estimate(ROOT/'data/gis')
    derived=read('data/gis/campus.json')
    library=next(b for b in derived['buildings'] if b['id']==params['anchor'])
    poly=fureng.uv_geometry(params,fureng.footprint())
    assert poly.equals_exact(Polygon(library['uv']),.0001)
    holes=fureng.uv_geometry(params,fureng_court.pit())
    platform=fureng.uv_geometry(params,fureng_court.plaza())
    assert holes.is_valid and len(holes.geoms)==2
    assert holes.disjoint(poly) and platform.contains(holes)
    for a in derived['buildings']:
        if a['id']!=params['anchor']:
            assert platform.disjoint(Polygon(a['uv']))
    solo=mesh_hashes('fureng.glb')
    assert solo and solo==mesh_hashes('tongling.glb')==mesh_hashes('core.glb')
    report=dict(passed=True, identical_meshes=len(solo), embedded_images=True,
        registration=fit, user_offset_m=math.dist(fit['estimated_door_uv'],params['door_uv']),
        user_rotation_delta_deg=params['angle_uv_deg']-fit['estimated_angle_uv_deg'],
        footprint_m2=round(poly.area,3),court_openings_m2=round(holes.area,3),
        court_to_footprint_min_m=round(holes.distance(poly),3),
        note='检查校园、核心组与单体导出使用相同的顶点和索引。距离仅为建模计算结果。')
    save('review/fureng/geometry.json',report)
    print(report)
