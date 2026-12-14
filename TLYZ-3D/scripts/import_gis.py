"""OSM site constraints and the mapping from record IDs to scene objects."""
from geometry import *
from shapely import box,make_valid
def poly(a):
    return Polygon(a['points'],a.get('holes',[])).buffer(0)
def corridor(r):
    pts=r['points']
    return LineString(pts+([pts[0]] if r.get('closed') else []))

def osm(r):
    return 'https://www.openstreetmap.org/'+{'w':'way','n':'node','r':'relation'}[r[0]]+'/'+r[1:]
def load():
    rows=read('data/gis/campus.json')
    rows['site']=poly(rows['boundary']).union(poly(rows['extension']))
    rows['built']=unary_union([poly(r) for r in rows['buildings']])
    rows['ponds']=unary_union([poly(r) for r in rows['water']])
    rows['sport']=unary_union([poly(r) for r in rows['sports']])
    return rows
def config():
    return read('data/metadata/settings.json')
def asset(key,title,detail,url,pos,cam,target,bounds=None,source='铜陵市第一中学 · 校园风景',priority=True,walkable=False,**meta):
    return dict(id=key,name=title,detail=detail,source=source,url=url,position=list(pos),camera=list(cam),
                target=list(target),bounds=bounds,priority=priority,walkable=walkable,**meta)

def basic(s,g,h,levels,mat,white=False,hero='',isDorm=False):
    """Use original ENU footprints even for minor wings. Repeated components follow the edges."""
    for p in pieces(g):
        if p.area<1:continue
        if white:s.slab(p,0,h,'grey');continue
        body=mat
        s.slab(p,0,h-.37,'roof',body)
        s.slab(p.buffer(.18,join_style=2,mitre_limit=1.5),h-.37,h-.23,'roof','sill')
        s.slab(p.buffer(.07).difference(p.buffer(-.16)),h-.23,h+.37,'sill','stone')
        s.slab(p.buffer(.055,join_style=2),.01,.65,'brickDark')
        co=list(p.exterior.coords)
        for a,b in zip(co,co[1:]):
            x,y=a;dx=b[0]-x;dy=b[1]-y;L=math.hypot(dx,dy)
            if L<3:continue
            t=math.atan2(dy,dx)
            ux,uy=dx/L,dy/L
            n=max(1,round(L/(3.84 if isDorm else 4.25)))
            pitch=L/n;dz=(h-.9)/levels
            def xy(u,v):return x+u*ux+v*uy,y+u*uy-v*ux
            def panel(u,z,w,wh,v,m):
                pts=[(*xy(u+i*w,v),z+j*wh) for i,j in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
                s.mesh(pts,[(0,1,2,3)],m)
            def boxat(u,v,z,w,d,H,mat):s.box((*xy(u,v),z),(w,d,H),mat,t)
            main=False;mid=L*.5
            detailed=bool(hero) and L>10
            if L>9:
                for u in range(0,n+1,2 if not isDorm else 3):
                    at=min(L-.25,max(.25,pitch*u))
                    if main and abs(at-mid)<8:continue
                    boxat(at,.11,h*.5,.37 if isDorm else .51,.4,h-.65,'sill')
                for j in range(1,levels):
                    boxat(L/2,.085,j*dz+.54,L,.24,.20 if isDorm else .32,'ivory')
            for k in range(n):
                u=(k+.5)*pitch
                if main and abs(u-mid)<8.8:continue
                w=min(pitch*(.59 if isDorm else .62),3.62);wh=min(dz*.60,3.6)
                for j in range(levels):
                    z=.41+(j+.55)*dz
                    tint='glass2' if (j*3+k)%7 in (1,2) else 'glass'
                    if detailed:boxat(u,.055,z,w+.24,.177,wh+.25,'ivory')
                    else:panel(u,z,w+.16,wh+.16,.078,'metal')
                    for side in (-1,1):panel(u+side*(w+.077)*.25,z,(w-.07)/2,wh,.151 if detailed else .102,tint)
                    if detailed:
                        boxat(u,.17,z,.06,.07,wh,'sill')
                        boxat(u,.17,z+wh*.21,w,.074,.066,'steel')
                        boxat(u,.14,z-wh*.5-.067,w+.31,.48,.117,'sill')
                    if isDorm and L>14 and (k+j)%4==0:
                        boxat(u,.29,z-wh*.5-.067,w+.22,.77,.23,'concrete')
                        panel(u,z-.14*wh,w+.16,wh*.51,.681,'steel')

def uvpoint(d,uv):
    a=math.radians(d['axis_angle_deg']);x,y,*z=uv
    return [x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),*z]
def page(n):return f'https://www.tlyz.net/article?id={n}'
def buildings(m,d,white=False):
    from generate_buildings import build
    from gymnasium import make
    cfg=config();arch=read('data/buildings/architecture.json')
    a=math.radians(d['axis_angle_deg']);ang=a-pi/2
    def uv(x):return uvpoint(d,x)
    gate=cfg['landmarks']['gate'];s=m.part('TL001').place(uv(gate),ang)
    if white:s.box((0,3.8,2.24),(48.8,7.6,4.48),'grey')
    else:build(s,'gate',arch['gate'])
    s.place()
    m.assets.append(asset('TL001','学校正门','依据校方正门照片和广场轴线推定入口位置。门房、题字和门柱均为近似复原。',page(5529),uv([2,0,2]),uv([-38,0,6.6]),uv([2,0,2.7]),list(pose(box(-24.4,-1,24.4,8),uv(gate),ang).bounds),priority=True,walkable=True,level='A',anchor='TL-G01'))
    focus={
        'TL-B01':('TL002','science',5539,[45,0,9.3],[116,0,14.6]),
        'TL-B02':('TL003','yifu',5544,[41,6,18],[97,55,10]),
        'TL-B04':('TL004','gym',5540,[4,-67,21],[86,-104,9.7])
    }
    for r in d['buildings']:
        i=r['id'];g=poly(r);ctr=g.centroid.coords[0];key='TL%03d'%(int(i[-2:])+4)
        override=cfg['building_parameters'].get(i,{})
        lv=override.get('levels',r.get('levels_estimate') or cfg['default_levels'])
        h=override.get('height',lv*3.84+.9)
        gt=i in focus
        if i=='TL-B11':
            import furen as f
            fc=f.config()
            key=fc['id']
            def locate(k):return uv(f.uv_point(fc,fc[k]))
            s=m.part(key).place(uv(fc['door_uv']),a+math.radians(fc['angle_uv_deg']))
            f.make(s,fc,white)
            s.place()
            m.assets.append(asset(key,r['name'],
                '校方校园风景页写作“辅仁图书馆”，门头题字为“辅礽图书馆”。三层、弧形翼楼两层，设计高度 16.2 米。校方总图与旧底图近似配准，立面按照片复原。',page(6689),
                [*ctr,8.1],locate('camera'),locate('target'),list(g.bounds),'铜陵市第一中学 · 图书馆实景',True,True,
                level='A',anchor=i,polygon=r['points'],aliases=fc['aliases'],fov=fc['fov'],soloCamera=locate('soloCamera'),
                soloTarget=locate('soloTarget'),soloFov=fc['soloFov'],
                walkCamera=uv(f.uv_point(fc,[-3.05,-23.27,1.81])),
                walkTarget=uv(f.uv_point(fc,[0,-2,5.45])),
                noWalk=[list(g.exterior.coords)[:-1] for g in d['pit'].geoms]))
            continue
        if gt:
            key,kind,pn,eye,target=focus[i]
            h=cfg['gym']['height'] if kind=='gym' else arch[kind]['height']
            s=m.part(key)
            if white:s.slab(g,0,h,'grey')
            else:
                s.place(uv(cfg['landmarks'][kind]),ang)
                if kind=='gym':make(s,cfg['gym'])
                else:build(s,kind,arch[kind])
                s.place()
            url=page(pn);source='铜陵市第一中学 · 校园风景'
            level='A';camera,target=uv(eye),uv(target)
        else:
            s=m.part(key)
            level='B' if i in ['TL-B03','TL-B05','TL-B06'] else 'C'
            basic(s,g,h,lv,override.get('material','brick'),white,level=='B')
            dist=max(29,(g.bounds[2]-g.bounds[0])*.79)
            camera=[ctr[0]-dist*.65,ctr[1]+(1 if i=='TL-B05' else -1)*dist,h+dist*.33]
            target=[*ctr,h*.48];url=page(6113);source='铜陵市第一中学 · 开放日图文'
        desc=r['basis']+' 本部内部定位可信度低。立面细节、高度和开间均为估计。'
        m.assets.append(asset(key,r['name'],desc,url,[*ctr,h*.5],camera,target,list(g.bounds),source,gt,anchor=i,level=level,polygon=r['points']))
    m.stats.update(building_groups=len(d['buildings']),origin='正门中心推定，校内轴线按公开照片及数据推断')
if __name__=='__main__':
    d=load();print(d['origin'],d['axis_angle_deg'],len(d['buildings']))

