"""辅礽图书馆前场。以门厅中心为原点，局部 Y 轴指向馆内。

轮廓据校方总图 3778、3798，局部朝向以正门为准。依据 3177、3184
图集制作标牌、红砖下沉庭院及转角楼梯。左庭院折梯平面据 3798
总图块 232323，铺装分格和地下标高为估值。右侧梯段暂无近景，为占位。
"""
from math import ceil, cos, pi, sin, tau
from shapely.geometry import box
from shapely.ops import unary_union

GRADE = .085
DEPTH = 3.74
COURT = (-46.004,-23.35,-11.904,-15.984)
EAST = (11.596,-23.35,38.496,-7.584)
RETURN = (20.396,-7.584,38.496,.25)
FORECOURT = (-51.724,-28.5,47.146,7.)


def pit():
    """所有地表层都应使用这个轮廓开洞。"""
    return unary_union([box(*COURT),box(*EAST),box(*RETURN)])


def plaza():
    return box(*FORECOURT)


def _sphere(s, x, y, r=.193):
    # 磨面花岗岩车挡，圆座和球体底部咬合。
    z = GRADE + .071 + r*.83
    s.cylinder((x,y,GRADE+.022),r*1.04,.044,'darkstone',12)
    s.cylinder((x,y,GRADE+.058),r*.86,.031,'stone',12)
    n = 12
    v = [(x,y,z-r),(x,y,z+r)]
    faces = []
    for i in range(1,8):
        a = pi*(i/8-.5)
        for j in range(n):
            t = tau*j/n
            v.append((x+r*cos(a)*cos(t),y+r*cos(a)*sin(t),z+r*sin(a)))
            k = 2+(i-1)*n+j
            h = 2+(i-1)*n+(j+1)%n
            faces.append((0,h,k) if i==1 else (k-n,h-n,h,k))
            if i==7:
                faces.append((1,k,h))
    s.mesh(v,faces,'stone')


def _sign(s, x, y):
    # 书脊、内页及封皮。保持来访者通往正门的视线通畅。
    for i,h in enumerate((.65,.65,.65,.65,.42,.57,.4)):
        a = 0 if i<5 else -.21
        u = x+(i-1.5)*.143
        for dx,w,dh,mat in ((0,.127,.028,'metal'),(-.068,.012,0,'dark'),(.068,.012,0,'dark')):
            _tilt(s,u+dx,y,h,w,dh,a,mat)
        s.beam((u,y-.243,GRADE),(u-h*sin(a),y-.243,GRADE+h),.071,'dark')
    for i in range(4):
        z = GRADE+.65+(.5+i)*.495
        s.box((x,y,z),(.52,.52,.495),'wood' if i%2 else 'glass',
              (.48,0,-.35,0)[i])
        if i>=2:
            # 略转的蓝色路牌正面也在自身局部坐标中刻字。
            base,theta = s.base,s.a
            try:
                a = -.35 if i==2 else 0
                s.place((x,y),a,z)
                s.text('阅览中心' if i==2 else '美育中心',(0,-.269,.124),.099,'white')
                for p,q in [((.055,0),(.211,0)),((.158,.052),(.211,0)),((.158,-.052),(.211,0))]:
                    s.beam((p[0],-.269,p[1]-.139),(q[0],-.269,q[1]-.139),.009,'white',6)
            finally:
                s.place(base[:2],theta,base[2])


def _tilt(s,x,y,h,w,dh,a,mat):
    v = [(x+u-t*sin(a),y+b,GRADE+t) for t in (0,h-dh)
         for u,b in ((-w/2,-.245),(w/2,-.245),(w/2,.245),(-w/2,.245))]
    s.mesh(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def _rail(s,p,q,terminal=False):
    for h,r in ((.145,.017),(.877,.019),(1.04,.031)):
        s.beam((*p[:2],p[2]+h),(*q[:2],q[2]+h),r,'steel',6)
    count = ceil(max(abs(a-b) for a,b in zip(p,q))/1.48)
    for i in range(count+int(terminal)):
        x,y,z = [a+(b-a)*i/count for a,b in zip(p,q)]
        s.box((x,y,z+.495),(.042,.042,1.07),'steel')


def _shell(s,shape,white,wall=.16):
    g,f = GRADE,GRADE-DEPTH
    inner = shape.buffer(-wall,join_style=2)
    s.slab(shape,f-.32,f,'grey' if white else 'rubberBlue')
    s.slab(shape.difference(inner),f,g,'grey' if white else 'furengBrick')
    if not white:
        # Perimeter drain and non-slip control joints in the blue surfacing.
        edge=inner.difference(inner.buffer(-.21,join_style=2))
        s.slab(edge,f,f+.009,'darkstone')
        l,b,r,t=inner.bounds
        joints=unary_union([box(x,b,x+.021,t) for x in range(ceil(l),int(r),3)]
                           +[box(l,y,r,y+.021) for y in range(ceil(b),int(t),3)])
        s.slab(joints.intersection(inner.buffer(-.21)),f,f+.005,'#517584')
    return inner


def _atrium(s,white):
    g,f = GRADE,GRADE-DEPTH
    l,b,r,t = _shell(s,box(*COURT),white,.10).bounds
    # 图块 232323 中“上”箭头先沿 +X，至转角平台后沿 +Y。
    w,d = 1.8,.30
    x,y = r-w,b+w
    x0,y1 = x-16*d,y+8*d
    mid = f+DEPTH*16/24
    for lo,hi,h in ((b,y,mid),(y1,t,g)):
        s.box(((x+r)/2,(lo+hi)/2,h-.12),(w,hi-lo,.24),'grey' if white else 'darkstone')
    for k in range(24):
        z = f+(k+1)*DEPTH/24
        u,v = ((x0+(k+.5)*d,(b+y)/2) if k<16 else ((x+r)/2,y+(k-15.5)*d))
        dims = (d,w) if k<16 else (w,d)
        s.box((u,v,z-.155),(*dims,.31),'stone' if not white else 'grey')
    if white:
        return
    # 保留首层入口缺口，平台折角接续内侧斜扶手。
    line = [(r,t,g),(r,b,g),(l,b,g),(l,t,g),(x,t,g),(x,y1,g),
            (x,y,mid),(x0,y,f)]
    for p,q in zip(line,line[1:]):
        _rail(s,p,q,terminal=q[2]==f)
    for wall,sign in ((b,1),(t,-1)):
        start = l+.45
        end = x0-.22 if sign==1 else x-.43
        span = (end-start+.56)/5
        for bay in range(5):
            a = start+bay*span
            c = a+span-.56
            n = max(2,round((c-a)/.99))
            s.box(((a+c)/2,wall+sign*.019,f+1.52),(c-a,.038,2.82),'glass')
            for j in range(n+1):
                s.box((a+(c-a)*j/n,wall+sign*.048,f+1.52),(.067,.045,2.86),'dark')
            for h in (.12,.94,2.35,2.93):
                s.box(((a+c)/2,wall+sign*.073,f+h),(c-a,.033,.061),'dark')
    s.box((r-.025,(y1+t)/2,f+1.12),(.05,1.16,2.24),'steel')
    s.box((l+.02,(b+t)/2,f+1.21),(.04,1.75,2.42),'dark')
    for dy in (-1.84,1.84):
        s.box((l+.02,(b+t)/2+dy,f+1.5),(.04,1.46,2.5),'glass')


def _right_atrium(s,white):
    """总图右侧两矩形共用一条边，内部不另设挡墙。"""
    inner = _shell(s,box(*EAST).union(box(*RETURN)),white)
    l,b,r,t = inner.bounds
    g,f = GRADE,GRADE-DEPTH
    # 右场梯段暂无特写，预留靠短边的两跑直梯作为占位。
    x = l+2.1
    step = .31
    run = step*11
    y = b+run
    y2 = y+1.78
    for k in range(22):
        u = (b if k<11 else y2)+(k%11+.5)*step
        h = g-(k+1)*DEPTH/22
        s.box(((l+x)/2,u,h-.155),(x-l,step,.31),'grey' if white else 'stone')
    mid = (g+f)/2
    s.box(((l+x)/2,(y+y2)/2,mid-.12),(x-l,y2-y,.24),'grey' if white else 'darkstone')
    if white:
        return
    # The outline is legible in the drawing. Approximate rear glazing
    # follows the photographed vocabulary of the opposite courtyard.
    for z0,z1,u,v,yw in [(f+.15,f+2.98,20.86,37.99,t),(f+.15,f+2.98,12.18,20.15,EAST[3]-.16)]:
        n=round((v-u)/4.15)
        width=(v-u)/n
        for i in range(n):
            a=u+width*i+.172
            c=u+width*(i+1)-.172
            s.box(((a+c)/2,yw-.042,(z0+z1)/2),(c-a,.091,z1-z0),'glass')
            for j in range(5):
                s.box((a+j*(c-a)/4,yw-.106,(z0+z1)/2),(.07,.068,z1-z0+.1),'dark')
            for h in (z0,z0+.8,z1-.51,z1):
                s.box(((a+c)/2,yw-.11,h),(c-a,.071,.069),'dark')
    elbow = RETURN[0]+.16
    back = EAST[3]-.16
    line = [(l,b,g),(l,back,g),(elbow,back,g),(elbow,t,g),(r,t,g),(r,b,g),
            (x,b,g),(x,y,mid),(x,y2,mid),(x,y2+run,f)]
    for p,q in zip(line,line[1:]):
        _rail(s,p,q,terminal=q[2]==f)


def _edges(s):
    from generate_vegetation import _leaf_mass
    import random
    rng=random.Random(3177)
    # Low clipped hedges along the photographed railing and lamp at the west.
    for l,r,y in [(-45.8,-12.05,-23.92),(-44.1,-15.4,-15.55),(14.34,38.2,-23.92)]:
        bed=box(l,y-.348,r,y+.348)
        s.slab(bed,GRADE,GRADE+.166,'grassDark')
        s.slab(bed.buffer(.083,join_style=2).difference(bed),GRADE,GRADE+.172,'stone')
        n=round((r-l)/.57)
        for i in range(n):
            x=l+(i+.5)*(r-l)/n
            _leaf_mass(s,rng,(x,y+rng.uniform(-.106,.106),.42),rng.uniform(.337,.495),
                       ['leaf4','leaf2','leaf1'][i%3],False,True)
    for x,y in [(-25.4,-23.89),(-42.1,-23.89)]:
        s.cylinder((x,y,2.77),.066,5.49,'metal',12)
        s.cylinder((x,y,.412),.121,.64,'metal',12)
        s.beam((x,y,4.77),(x+.96,y,5.48),.054,'metal')
        s.beam((x,y,5.37),(x+.86,y,5.47),.038,'metal')
        s.box((x+1.14,y,5.48),(.71,.384,.134),'metal')
        s.box((x+1.15,y,5.401),(.613,.319,.034),'cream')

def make(s,footprint,white=False):
    """在未放置的 Part 上造景。调用者统一转换门厅局部坐标。"""
    pavement = plaza().difference(footprint).difference(pit())
    if white:
        s.slab(pavement,-.08,GRADE,'grey')
    else:
        # 平面分区嵌铺，避免细线在俯视远景闪烁。
        l,b,r,t = FORECOURT
        path = box(-.65,b,.65,-2.)
        seams = unary_union([box(i-.042,b,i+.042,t) for i in range(-51,46,6)]
                            +[box(l,j-.042,r,j+.042) for j in (-27.9,-21.9,-15.9,-9.9,-3.9,2.1)])
        borders = seams.intersection(pavement).difference(path)
        s.slab(pavement,-.08,GRADE-.016,'concrete')
        s.slab(pavement.difference(path.union(seams)),GRADE-.016,GRADE,'paver')
        s.slab(path.intersection(pavement),GRADE-.016,GRADE,'brick')
        s.slab(borders,GRADE-.016,GRADE,'stone')
        for u in (-9,-6.6,-4.2,-1.8,1.8,4.2,6.6,9):
            _sphere(s,u,-28.1)
        _sign(s,-5.53,-26.85)
        _edges(s)
    _atrium(s,white)
    _right_atrium(s,white)
