"""学院路本部。主轴坐标 (U, V) 沿进校方向及其左手侧，GIS 面与道路检查使用 ENU。"""
from import_gis import *
from math import tau
C=read('data/metadata/landscape.json')


def angle(d):
    return math.radians(d['axis_angle_deg'])


def local(d,p):
    return pose(p,(0,0),angle(d))


def strip(x1,x2,y1,y2):
    k=C['street']['slope']
    return Polygon([(x+k*y,y) for x,y in ((x1,y1),(x2,y1),(x2,y2),(x1,y2))])


def layout(d):
    """Construct footprints once. Share the exact masks with vegetation and QA."""
    street=C['street'];lo,hi=street['edgesU'];v,w=street['extensionV']
    half=street['roadWidth']/2
    mid=(lo+hi)/2
    d['street']=local(d,strip(lo,.3,v,w)).union(local(d,box(lo,-20,8,20)))
    d['asphalt']=local(d,strip(mid-half,mid+half,v,w))
    sport=d['sports'][0]
    d['field']=Polygon(sport['points'])
    ctr=uvpoint(d,sport['center_uv'])
    d['stand']=pose(box(-55,-37,-45.6,37),ctr,math.radians(sport['angle_deg']))
    import fureng as f, fureng_court as fc
    d['libraryPlaza']=local(d,f.uv_geometry(f.config(),fc.plaza()))
    d['pit']=local(d,f.uv_geometry(f.config(),fc.pit()))
    d['floor']=unary_union([poly(r) for r in d['squares'] if r['id']!='TL-S03']+[
        local(d,box(0,-14.51,16.01,14.51)),local(d,box(16,-15.05,109,15.05)),
        local(d,box(35,-132,65,-74)),local(d,box(100,-27,113,26))
    ]).difference(d['built'])
    # Project the road reserve onto the site and separate the paving at intersections.
    paths=unary_union([corridor(r).buffer(r['width_m']*.5,quad_segs=5) for r in d['roads']])
    paths=paths.intersection(d['site']).difference(unary_union([d['built'].buffer(.02),d['field'],d['stand']]))
    # The science block has a projecting staircase. Keep the original source
    # centreline and trim the edge of the path at the foot of the steps.
    sc=config()['landmarks']['science']
    p=read('data/buildings/architecture.json')['science']
    steps=local(d,box(sc[0]-6.29*p['depth']/48, sc[1]-.401*p['width'],
                      sc[0]+.01, sc[1]+.401*p['width']))
    d['routes']=paths=paths.difference(steps).difference(d['libraryPlaza'])
    d['paving']=d['floor'].difference(poly(d['green'][3]))
    d['greens']={r['id']:poly(r).difference(paths) for r in d['green']}
    return d


def marker(m,d,key,name,description,source,pos,eye,look,anchor,g):
    m.assets.append(asset(key,name,description,page(source),uvpoint(d,pos),uvpoint(d,eye),
        uvpoint(d,look),list(g.bounds),priority=True,walkable=True,level='A',anchor=anchor))


def ball(s,p,r,mat):
    x,y,z=p
    n=14
    rings=[pi*(i/8-.5) for i in range(1,8)]
    v=[(x+r*cos(a)*cos(tau*j/n),y+r*cos(a)*sin(tau*j/n),z+r*sin(a)) for a in rings for j in range(n)]
    faces=[]
    for i in range(len(rings)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    end=len(v);v.extend([(x,y,z-r),(x,y,z+r)])
    for j in range(n):
        k=(j+1)%n
        faces.extend(((end,k,j),(end+1,end-n+j,end-n+k)))
    s.mesh(v,faces,mat)


def volume(s,fn,n,h,thickness,mat):
    """Closed sheet with explicit thickness. fn returns a point in the (U,V,Z) frame."""
    v=[];faces=[]
    for layer in range(2):
        for i in range(n+1):
            for j in range(h+1):
                x,y,z=fn(i/n,j/h)
                v.append((x+thickness*layer,y,z))
    N=(n+1)*(h+1)
    for i in range(n):
        for j in range(h):
            a=i*(h+1)+j;b=a+h+1
            faces.extend([(a,a+1,b+1,b),(a+N,b+N,b+1+N,a+1+N)])
    loop=list(range(0,N,h+1))+list(range(N-h,N))+list(range(N-1,h-1,-h-1))+list(range(h,-1,-1))
    loop=list(dict.fromkeys(loop))
    for a,b in zip(loop,loop[1:]+loop[:1]):
        faces.append((a,b,b+N,a+N))
    s.mesh(v,faces,mat)


def sculpture(s):
    p=C['book'];W=p['width'];H=p['height'];base=p['plinth']+.08;mat=p['material']
    # Gold-coloured book blocks stacked below the open, undulating pages.
    s.box((0,0,.15),(2.65,4.42,.17),'darkstone')
    for j,sign in enumerate((1,-1)):
        b=.22+j*(base-.22)*.5
        dz=(base-.22)*.5
        s.box((0,.06*sign,b+dz*.5),(2.18,3.94,dz),'bronze',.037*sign)
        for k in (0,1):
            s.box((0,0,b+dz*k),(2.31,4.18,.085),mat,.037*sign)
    s.box((0,0,base+.08),(1.86,3.72,.18),'darkstone')
    # Facing the gate (-U), page edge runs from the viewer's right to left (+V).
    def pagepoint(t,j):
        u=t*2-1
        x=-.20-.37*math.sin(2.23*pi*u)+.23*abs(u)+j*(.43*u-.27)
        y=W/2*u*(.86+.14*j)+j*.31
        z=base+.09+H*j+.25*sin(2.5*pi*t)+.18*u+.19*j*sin(pi*u)
        return x,y,z
    volume(s,pagepoint,48,10,.56,mat)
    for idx in range(2):
        def leaf(t,j):
            x,y,z=pagepoint(.51+.49*t,j)
            return x-.12*t-.04+.10*idx,y+t*(.28+.17*idx),z+t*(.15+.25*idx)*j
        volume(s,leaf,20,8,.059,mat)
    for side in (0,1):
        a=pagepoint(side*.5,0)
        for i in range(1,25):
            b=pagepoint(side*.5+i/48,0)
            s.beam(a,b,.057,'bronze',6);a=b
    a,b=pagepoint(.5,0),pagepoint(.5,1)
    s.beam(a,b,.066,'bronze',9)


def square(s,d):
    p=C['plaza'];pitch=p['stonePitch']
    # Narrow joints plus a darker band on the larger granite modules.
    for i in range(77):
        x=16+i*pitch
        s.line([(x,-14.47),(x,14.47)],.153 if i%4==0 else .026,.096,'darkstone' if i%4==0 else 'stone')
    for i in range(-11,12):
        y=i*pitch
        s.line([(16,y),(108.7,y)],.157 if i%4==0 else .025,.101,'darkstone' if i%4==0 else 'stone')
    for sign in (1,-1):
        s.box((62.3,sign*14.38,.091),(92.6,.27,.021),'darkstone')
        for i in range(8):
            v=sign*(.87+1.78*i)
            if abs(v-6*sign)<1.2:continue
            r=p['bollardRadius']
            s.cylinder((16.5,v,.133),r*.82,.105,'darkstone',12)
            ball(s,(16.5,v,.164+r*.83),r,'stone')
    x,y=d['poi'][1]['uv'][0];top=p['poleHeight']
    for j,r in enumerate((.85,.65,.42)):
        s.cylinder((x,y,.145+.13*j),r,.14,'darkstone' if j==1 else 'stone')
    s.beam((x,y,.39),(x,y,top),.093,'steel',16,.039)
    ball(s,(x,y,top+.06),.093,'gold')
    def cloth(t,j):
        return x+.275*sin(2.5*pi*t)*t+.06*t*cos(5*j),y+.047+2.32*t,top-1.79+1.539*j-.21*t+.081*t*sin(4*t+j)
    volume(s,cloth,27,8,.016,'#c9262c')
    # Five small gold stars on the visible faces of the flag.
    for t,q,r in ((.16,.77,.215),(.328,.925,.067),(.39,.819,.067),(.39,.67,.067),(.328,.57,.067)):
        for sign in (-1,1):
            def dot(t,q):
                u,v,z=cloth(t,q)
                return u+(.03 if sign>0 else -.014),v,z
            verts=[dot(t,q)]
            for k in range(10):
                a=tau*k/10;r0=r if k%2==0 else .39*r
                verts.append(dot(t+r0*sin(a)/2.32,q+r0*cos(a)/1.539))
            s.mesh(verts,[(0,k+1,(k+1)%10+1) if sign<0 else (0,(k+1)%10+1,k+1) for k in range(10)],'yellow')


def lawn(s):
    for i in range(80):
        x=21+i*.875;y=31.5+2.81*sin(x*.21)
        t=math.atan(.59*cos(x*.21))
        if abs(x-48)>1.4:s.box((x,y,.183),(.47,1.4,.06),'stone',t)
    for x in (31,42,54,69,83):
        y=31.5+2.81*sin(x*.21)+2.17
        for u in (-.71,.71):
            s.box((x+u,y,.39),(.11,.59,.49),'metal')
            s.box((x+u,y+.25,.7),(.089,.1,.77),'metal')
        for i in range(4):
            s.box((x,y-.208+.144*i,.634),(1.89,.115,.074),'wood')
        for j in range(3):
            s.box((x,y+.23,.769+.138*j),(1.89,.072,.112),'wood')


def street(s):
    p=C['street'];mid=sum(p['edgesU'])/2;h=p['roadWidth']*.5;k=p['slope'];lo,hi=p['extensionV']
    def dash(u,v,w):
        return [(u+k*v,v),(u+k*w,w)]
    for x in (mid-h+.32,mid+h-.32,mid-.1,mid+.1):
        for a,b in ((lo,-16.4),(16.4,hi)):
            s.line(dash(x,a,b),.11,.069,'line' if abs(x-mid)>1 else 'yellow')
    for side in (-1,1):
        for i in range(-11,12):
            if abs(i)<3:continue
            s.line(dash(mid+h*.5*side,i*8,i*8+3.8),.12,.069,'line')
    mesh=strip(mid-h+.86,mid+h-.86,-16,16)
    segs=[mesh.boundary.buffer(.093)]
    for side in (-1,1):
        for x in range(-32,33,3):
            segs.append(LineString([(mid+x-20*(side+k),-20),(mid+x+20*(side+k),20)]).buffer(.059).intersection(mesh))
    s.slab(unary_union(segs),.073,.073,'yellow')


def stands(s):
    p=C['track'];length=p['standLength'];n=p['terraces'];rise=.345
    for side in (-1,1):
        for row in range(n):
            x=-46.7-.89*row;z=.081+rise*(row+1)
            s.box((x,side*(length*.25+5),z*.5),(.9,length*.5-10,z),'concrete')
            for j,mat in enumerate(p['colors']):
                w=(length*.5-10)/3
                s.box((x,side*(10+(j+.5)*w),z-.041),(.919,w-.12,.142),mat)
        # Steps flank the raised platform.
        for j in range(16):
            z=.08+rise*.5*(j+1)
            s.box((-46.5-.445*j,side*9,z*.5),(.46,1.92,z),'stone')
    s.box((-50.4,0,1.43),(8.3,16,2.86),'bronze')
    s.box((-50.4,0,2.94),(8.65,16.4,.26),'stone')
    for i in range(-3,4):
        s.box((-46.22,i*2.17,1.22),(.14,1.83,2.03),'glass')
        s.box((-46.135,i*2.17,1.22),(.06,.068,2.03),'steel')
    for sign in (-1,1):
        for x in (-52,-48.45):
            for y in (5.22,7.27):
                s.box((x,y*sign,7.55),(1.04,.98,9),'bronze')
                for j in range(6):
                    s.box((x,y*sign,3.77+1.38*j),(1.048,.989,1.11),'stone')
        for z in (7.01,7.37,7.73,11.92):
            s.box((-50.22,sign*6.22,z),(5.64,3.84,.26),'bronze')
        for z in (3.6,4.03):
            s.beam((-46.18,sign*8,z),(-54.59,sign*8,z),.045,'steel')
        for j in range(9):s.cylinder((-46.18-j,sign*8,3.52),.037,1.02,'steel',6)
    for x in (-52,-48.45):
        s.box((x,0,9.39),(1.09,15.7,1.61),'bronze')
        s.box((x,0,10.26),(1.24,15.87,.16),'stone')
    for z in (3.58,4.04):s.beam((-46.18,8,z),(-46.18,-8,z),.041,'steel')
    for j in range(-16,17):s.cylinder((-46.18,j*.5,3.52),.023,1.03,'steel',6)


def athletics(s,d,white):
    record=d['sports'][0];ctr=uvpoint(d,record['center_uv']);t=math.radians(record['angle_deg'])
    s.place(ctr,t)
    def rel(g):return pose(pose(g,(-ctr[0],-ctr[1]),0),(0,0),-t)
    field=rel(d['field']);inside=rel(Polygon(record['holes'][0]))
    pitch=rel(poly(d['sports'][1]))
    s.slab(field,-.07,.046,'stone' if white else 'track')
    s.slab(inside,.046,.061,'grey' if white else 'court')
    s.slab(pitch,.061,.078,'grassDark')
    if not white:
        a,b,x,y=inside.bounds;R=(x-a)/2;D=(y-b)/2-R
        thickness=(field.bounds[2]-x)
        lanes=C['track']['lanes']
        center=LineString([(0,-D),(0,D)])
        for i in range(lanes+1):
            rr=R+thickness*i/lanes
            g=center.buffer(rr,quad_segs=16)
            s.slab(g.boundary.buffer(.036,join_style=2),.071,.071,'line')
        for sign in (-1,1):
            s.line([(R*sign,-D),(sign*(R+thickness),-D)],.116,.075,'line')
            for i in range(lanes):
                u=sign*(R+i*thickness/lanes)
                s.line([(u,-D+3.1*i),(u+sign*thickness/lanes,-D+3.1*i)],.086,.074,'line')
        A,B=pitch.bounds[2:4]
        for i in range(0,16,2):
            s.slab(box(-A,-B+B*i/8,A,-B+B*(i+1)/8),.083,.083,'grassLight')
        lines=[pitch.boundary.buffer(.071),LineString([(-A,0),(A,0)]).buffer(.061),
            Point(0,0).buffer(9.15).boundary.buffer(.075),Point(0,0).buffer(.14)]
        for sign in (-1,1):
            v=sign*B
            for w,k in ((20.16,16.5),(9.16,5.5)):
                lines.append(LineString([(-w,v),(-w,v-k*sign),(w,v-k*sign),(w,v)]).buffer(.066,join_style=2))
            ballspot=Point(0,v-11*sign)
            lines.extend([ballspot.buffer(.14),ballspot.buffer(9.15).boundary.buffer(.057).difference(
                box(-20,min(v-16.5*sign,v),20,max(v-16.5*sign,v)))])
            for x in (-3.66,3.66):
                s.cylinder((x,v,1.31),.061,2.47,'line',8)
                s.beam((x,v,2.51),(x,v+sign*1.76,.085),.037,'line',6)
                s.beam((x,v,.11),(x,v+sign*1.76,.11),.036,'line',6)
            s.beam((-3.66,v,2.51),(3.66,v,2.51),.061,'line',8)
            s.beam((-3.66,v+sign*1.76,.11),(3.66,v+sign*1.76,.11),.036,'line',6)
            for j in range(25):
                x=-3.66+j*7.32/24
                s.beam((x,v,2.51),(x,v+sign*1.76,.11),.008,'line',4)
            for j in range(1,10):
                y=v+sign*1.76*j/10;z=2.51-2.4*j/10
                s.beam((-3.66,y,z),(3.66,y,z),.008,'line',4)
        s.slab(unary_union(lines),.099,.099,'line')
        stands(s)
    s.place()


def make(m,d,white=False):
    site=m.part('SITE');sq=m.part('TL101');field=m.part('TL102');book=m.part('TL103')
    north=m.part('TL104');rotary=m.part('TL105')
    a=angle(d)
    import fureng as f, fureng_court as fc
    cfg=f.config()
    temp=Part('court_local')
    fc.make(temp,f.footprint(),white)
    forecourt=m.part('FURENGPLAZA').place(uvpoint(d,cfg['door_uv']),a+math.radians(cfg['angle_uv_deg']))
    f.copy_local(forecourt,temp,cfg,white)
    forecourt.place()
    site.slab(box(-800,-800,800,800).difference(d['pit']),-1.05,-1.05,'base')
    site.slab(d['site'].difference(d['pit']),-1.08,-.055,'grey' if white else 'campus','stone')
    site.slab(d['street'],-1.07,.032,'paver','stone')
    site.slab(d['asphalt'],.032,.048,'road')
    campus_paths=d['routes'].difference(d['floor'])
    site.slab(campus_paths,-.055,.063,'stone' if white else 'bank')
    green=d['greens'];circle=green['TL-L04']
    # Keep the gym forecourt selectable with its own landscape, separate from TL101.
    gym=d['paving'].intersection(local(d,box(-40,-160,145,-42)))
    rotary.slab(gym,-.055,.083,'grey' if white else 'paver')
    sq.slab(d['paving'].difference(gym),-.055,.083,'grey' if white else 'paver')
    for key,g in green.items():
        obj=north if key=='TL-L01' else rotary if key=='TL-L04' else sq
        obj.slab(g,-.055,.149,'lawn' if key=='TL-L01' else 'grass')
        obj.slab(g.difference(g.buffer(-.185)),.149,.247,'stone')
    athletics(field,d,white)
    bx,by=d['poi'][0]['uv'][0]
    book.place(uvpoint(d,[bx,by]),a)
    if white:
        book.box((0,0,2.77),(2.18,5.57,5.4),'grey')
    else:
        sculpture(book)
        sq.place((0,0),a);square(sq,d);sq.place()
        north.place((0,0),a);lawn(north);north.place()
        site.place((0,0),a);street(site);site.place()
        # The pale vertical stone in the gymnasium forecourt.
        x,y=circle.centroid.coords[0]
        rotary.beam((x,y,.12),(x+.57,y+.21,2.84),.87,'ivory',7,.32)
        rotary.beam((x-.35,y-.77,.12),(x+.28,y-.68,1.55),.63,'stone',6,.22)
    book.place()
    marker(m,d,'TL101','一中广场','校方照片可见浅色铺地、深色拼缝、球墩和旗杆。广场长度、拼缝和绿带为照片估计。',5530,
        [43,0,.1],[4,-2,15.8],[87,0,3.1],'TL-S01',poly(d['squares'][0]))
    marker(m,d,'TL102','一中运动场','依据校方照片和公开影像估计场地朝向。跑道分道、球门及主席台尺寸为示意。',5531,
        [212,-80,.1],[266,-152,43],[200,-71,1.9],'TL-T01',d['field'])
    marker(m,d,'TL103','书形雕塑','广场中轴上的金色书形雕塑。依据照片模拟展开书页与叠层基座，铭文未核实。',5530,
        [bx,by,2.9],[bx-12,by-4.3,3.6],[bx,by,2.8],'TL-P01',local(d,box(bx-1.5,by-3,bx+1.5,by+3)))
    marker(m,d,'TL104','广场北草坪','开放日照片可见汀步、座椅和棕榈状树冠。树种、数量及曲径位置按照片近似。',6113,
        [59,31,.15],[23,23.8,6.1],[70,31.5,1.6],'TL-L01',green['TL-L01'])
    marker(m,d,'TL105','体育馆前绿地','航拍照片中的圆形绿地和景石。平面、朝向及高度为估计。',6113,
        [34,-61,.92],[12,-47,9.5],[34,-61,.68],'TL-L04',circle)
    m.stats.update(roads=len(d['roads']),road_area_m2=round(d['routes'].area,2),green_areas=len(green))
