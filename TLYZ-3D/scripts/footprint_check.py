"""Read the delivered GLB independently and compare plan projections to the estimated footprint polygons."""
from import_gis import *
from generate_roads import layout
import shapely as sh,struct
raw=(ROOT/'export/tongling.glb').read_bytes()
n=struct.unpack_from('<I',raw,12)[0]
info=json.loads(raw[20:20+n])
def field(i):
    a=info['accessors'][i]; v=info['bufferViews'][a['bufferView']]
    stride={'VEC3':3,'SCALAR':1}[a['type']]
    begin=n+28+v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(raw,{5125:'<u4',5126:'<f4'}[a['componentType']],count=a['count']*stride,offset=begin).reshape(-1,stride)
d=layout(load())
records={a['id']:a for a in read('data/metadata/viewer.json')['scenes'][0]['assets'] if a.get('anchor') in {row['id'] for row in d['buildings']}}
lst=defaultdict(list)
low=defaultdict(list)
for node in info['nodes']:
    k=node['name'].partition('__')[0]
    if k not in records:continue
    assert 'matrix' not in node and 'translation' not in node
    for part in info['meshes'][node['mesh']]['primitives']:
        xyz=field(part['attributes']['POSITION'])
        xy=xyz[:,[0,2]]*[1.,-1.]
        tri=xy[field(part['indices']).reshape(-1,3)]
        uv,uw=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
        ts=tri[(uv[:,0]*uw[:,1]-uv[:,1]*uw[:,0])>.00005]
        if len(ts):lst[k].append(sh.union_all(sh.polygons(ts),grid_size=.005))
        ht=xyz[:,1][field(part['indices']).reshape(-1,3)]
        ground=tri[(np.abs(uv[:,0]*uw[:,1]-uv[:,1]*uw[:,0])>.00005)&(ht.max(axis=1)<.31)]
        if len(ground):low[k].append(sh.union_all(sh.polygons(ground),grid_size=.005))
checks=[];selected=[]
for k,asset in records.items():
    g=poly(next(a for a in d['buildings'] if a['id']==asset['anchor']))
    proj=sh.union_all(lst[k],grid_size=.005)
    cover=proj.intersection(g).area
    checks.append(dict(id=k,name=asset['name'],anchor=asset['anchor'],base_faces_over_road_m2=round(sh.union_all(low[k],grid_size=.005).intersection(d['routes']).area,3),source_m2=round(g.area,2),projected_m2=round(proj.area,2),coverage_pct=round(100*cover/g.area,2),
                        iou_pct=round(100*cover/proj.union(g).area,2),projection_over_road_m2=round(proj.intersection(d['routes']).area,2)))
    if k in ['TL002','TL004','TL003']:selected.append((g,proj,checks[-1]))
save('review/projections.json',dict(
    method='GLB 朝上三角面向 ENU 水平投影，5 毫米计算网格。投影包括屋檐、台阶、门廊与窗台，来源面为校内估计轮廓。IoU 衡量二者面积交并比，不反映实地位置误差。',
    road_overlap_source_buildings_m2=round(d['built'].intersection(d['routes']).area,6),
    road_overlap_water_m2=round(d['ponds'].intersection(d['routes']).area,6),buildings=checks))
def draw(g,color,scale,cx,cy,dx,dy):
    path=''
    for a in pieces(g.simplify(.045)):
        for loop in [a.exterior,*a.interiors]:
            path+='M'+'L'.join('%0.2f,%0.2f'%(dx+(x-cx)*scale,dy-(y-cy)*scale) for x,y in loop.coords)+'Z'
    return f'<path d="{path}" fill="{color}" fill-rule="evenodd"/>'
svg=['''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1170" style="font-family:Microsoft YaHei,sans-serif" viewBox="0 0 1600 1170">
<rect width="1600" height="1170" fill="#f6f6f1"/><g fill="#153a39"><text x="64" y="72" font-size="40" font-weight="bold">铜陵一中 · 学院路本部  /  建筑轮廓核对</text>
<text x="65" y="122" font-size="22">从最终 GLB 读取三维网格，按正北向上投影。三幅图各自适配比例。</text>
<rect x="900" y="88" width="24" height="24" fill="#36776e"/><text x="938" y="110" font-size="22">重合</text>
<rect x="1032" y="88" width="24" height="24" fill="#e77f45"/><text x="1070" y="110" font-size="22">仅三维投影</text>
<rect x="1250" y="88" width="24" height="24" fill="#649dd0"/><text x="1288" y="110" font-size="22">仅估计基底</text>''']
for i,(g,p,r) in enumerate(selected):
    y=172+288*i
    X,Y,x,y2=g.union(p).bounds
    scale=min(945/(x-X),240/(y2-Y))
    svg.append(f'<path d="M64 {y}H1536" stroke="#b4c3bf"/><text x="70" y="{y+73}" font-size="30" font-weight="bold">{r["name"]}</text>')
    for j,title in enumerate([r['id']+'  /  '+r['anchor'],'底图面积  '+str(r['source_m2'])+' m²','模型投影  '+str(r['projected_m2'])+' m²','面积交并比  '+str(r['iou_pct'])+'%']):
        svg.append(f'<text x="70" y="{y+115+38*j}" font-size="22">{title}</text>')
    for a,c in [(g,'#649dd0'),(p,'#e77f45'),(p.intersection(g),'#36776e')]:
        svg.append(draw(a,c,scale,(X+x)/2,(Y+y2)/2,1000,y+145))
svg.append('''<path d="M64 1036H1536" stroke="#b4c3bf"/><text x="68" y="1082" font-size="21">模型投影包括挑檐、外阶和柱廊。底图轮廓的具体测绘口径未知，交并比不能用来证明实地精度。</text>
<text x="68" y="1128" font-size="20" fill="#43695f">OSM contributors · Overture Maps Foundation · Shi et al. 2023 CC BY 4.0 · Copernicus Sentinel 2026</text></g></svg>''')
(ROOT/'review/16_projection.svg').write_text(''.join(svg),encoding='utf8')
print('Compared',len(checks),'GLB building groups')
print([r for r in checks if r['id'].startswith('TL') or r['projection_over_road_m2']])

