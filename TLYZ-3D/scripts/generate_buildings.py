"""铜陵一中学院路本部。局部正面为 -Y，+X 指向入校观察者的右手方。

模型只输出本地网格。放置由调用者统一处理，参数和照片索引分别在
data/buildings/architecture.json 和 data/references/地标.md。
"""
from math import sin,cos,atan2,pi
from shapely.geometry import Polygon
from geometry import Part, read


def box(s,left,right,front,back,low,high,mat):
    size=(right-left,back-front,high-low)
    if min(size)<=0:
        raise ValueError(f"部件尺寸无效 {size}")
    s.box(((right+left)/2,(back+front)/2,(low+high)/2),size,mat)


def panel(s,l,r,y,lo,hi,mat):
    s.mesh([(l,y,lo),(r,y,lo),(r,y,hi),(l,y,hi)],[(0,1,2,3)],mat)


def crest(s,x,y,z,w,h,panelled=True):
    # 奶白色圆弧窗楣及檐下小拱。形成有厚度的石材弧线。
    pts,faces=[],[]
    for i in range(17):
        t=i*pi/16
        k=4*i
        for dw,dz,dy in ((0,0,.052),(0,0,-.083),(.105,.105,-.083),(.105,.105,.052)):
            pts.append((x+(w/2+dw)*cos(t),y+dy,z+(h+dz)*sin(t)))
        if i<16:
            faces.extend([(k,k+4,k+5,k+1),(k+1,k+5,k+6,k+2),
                          (k+2,k+6,k+7,k+3),(k+3,k+7,k+4,k)])
    faces.extend([(0,1,2,3),(k+3,k+2,k+1,k)])
    s.mesh(pts,[face[::-1] for face in faces],"ivory")
    if panelled:
        profile=[(x+w*.51*cos(i*pi/16),y+.021,z+h*sin(i*pi/16)) for i in range(17)]
        s.mesh(profile,[tuple(range(17))],"white")
        s.box((x,y-.05,z+h+.012),(.18,.166,.235),"white")


def window(s,x,y,z,w,h,n=3,glass="glass",detail=True):
    l,r,b,t=x-w/2,x+w/2,z-h/2,z+h/2
    box(s,l-.074,r+.074,y-.068,y+.032,b-.069,t+.071,"ivory")
    panel(s,l-.018,r+.018,y-.081,b-.012,t+.015,"metal")
    for i in range(n):
        a=l+w*i/n
        panel(s,a+.025,a+w/n-.025,y-.095,b+.025,b+h*.698,glass)
        panel(s,a+.025,a+w/n-.025,y-.096,b+h*.731,t-.024,"glass2")
        if i and detail:
            s.box((a,y-.121,z),(.061,.116,h),"ivory")
    s.box((x,y-.121,b+.712*h),(w,.124,.064),"ivory")
    if detail:
        s.box((x,y-.123,b-.075),(w+.24,.31,.10),"white")
        for u in (l,r):
            s.box((u,y-.128,z),(.069,.119,h+.06),"ivory")


def entablature(s,l,r,f,b,z,detail=True):
    """半米高的分层檐线，齿饰按开间重新排布。"""
    for d,h0,h1,m in ((.12,0,.13,"ivory"),(.16,.13,.30,"stone"),
                       (.27,.30,.43,"ivory"),(.365,.43,.52,"sill"),(.40,.52,.58,"darkstone")):
        box(s,l-d,r+d,f-d,b+d,z+h0,z+h1,m)
    if detail:
        count=max(2,round((r-l)/.34))
        for i in range(count):
            x=l+(r-l)*(i+.5)/count
            s.box((x,f-.209,z+.218),(.112,.14,.157),"ivory")


def column(s,x,y,z,h,r=.29):
    s.cylinder((x,y,z+h/2),r,h,"ivory",16)
    for dz,rad,height,mat in ((.09,r*1.35,.18,"stone"),(.22,1.18*r,.08,"white"),
                                (h-.198,r*1.10,.066,"stone"),(h-.102,r*1.32,.15,"white")):
        s.cylinder((x,y,z+dz),rad,height,mat,16)


def steps(s,x,y,width,height,n,run,mat="stone"):
    for k in range(n):
        front=y+run*k/n
        top=height*(k+1)/n
        box(s,x-width/2,x+width/2,front,front+run/n,0,top,mat)
        box(s,x-width/2,x+width/2,front-.022,front+.058,top-.044,top+.003,"sill")


def long_side(s,start,angle,length,levels,stride=3.4,onset=.72,arched=True):
    """次立面的窗列与线脚。参数均以起点沿立面向右计。"""
    s.place(start,angle)
    bays=max(1,round(length/3.40))
    for k in range(levels):
        z=onset+stride*(k+.52)
        box(s,0,length,-.107,.016,onset+k*stride,onset+k*stride+.087,"ivory")
        for i in range(bays):
            x=(i+.5)*length/bays
            w=min(2.17,.64*length/bays)
            window(s,x,0,z,w,stride*.49,3,"glass" if (i+k)%4 else "glass2",False)
            if arched and k in (levels-1,levels-3):
                crest(s,x,-.15,z+stride*.27,w,.40,False)
    s.place()


def _gate(s,cfg):
    m=cfg["materials"]
    # 深红校名石。两级台基、内外退进的碑面与正面的五个小照明盒。
    box(s,-5.80,5.80,-.11,1.77,0,.23,"#653b35")
    box(s,-5.67,5.67,0,1.62,.23,2.23,m["tablet"])
    box(s,-5.09,5.09,.014,1.57,2.23,2.72,m["tablet"])
    box(s,-5.20,5.20,-.076,.04,.27,2.26,m["tablet"])
    for x in (-4.98,-2.46,0,2.46,4.98):
        panel(s,x-.008,x+.008,-.084,.30,2.21,"#6d3635")
    for z in (.78,1.97):
        panel(s,-5.18,5.18,-.086,z,z+.012,"#6d3635")
    s.text("安徽省铜陵市第一中学",(0,-.116,1.56),.635,m["letters"])
    english="NO.1 MIDDLE SCHOOL OF TONGLING ANHUI"
    for i,ch in enumerate(english):
        x=(i-(len(english)-1)*.5)*.181
        if ch==".": s.box((x,-.116,.981),(.031,.072,.033),m["letters"])
        elif ch!=" ": s.text(ch,(x,-.119,1.03),.156,m["letters"])
    for x in (-3.15,-1.58,0,1.58,3.15):
        s.box((x,-.22,.43),(.084,.093,.46),"metal")
        s.box((x,-.204,.60),(.255,.19,.34),"white")
    for side in (-1,1):
        l,r=sorted((13.26*side,24.28*side))
        box(s,l,r,1.36,7.90,.03,3.92,m['brick'])
        box(s,l-.12,r+.12,-.016,8,3.88,4.11,m["shade"])
        box(s,l-.15,r+.15,-.13,8.10,4.11,4.33,"stone")
        box(s,l-.12,r+.12,-.19,8.06,4.33,4.52,"ivory")
        box(s,l-.08,r+.08,-.14,8.01,4.52,4.60,"darkstone")
        for x in (13.74*side,23.71*side):
            column(s,x,.44,.01,3.88,.30)
            for j in range(8):
                t=j*pi/4
                s.cylinder((x+.291*cos(t),.44+.291*sin(t),1.92),.035,3.34,"white",5)
        if side==-1:
            # 北门房临路转角窗。
            for k in range(12):
                a=-pi/2+k*pi/12
                x=-16.44+1.50*cos(a)
                y=1.50+1.50*sin(a)
                s.box((x,y,1.29),(.398,.104,2.49),m['brick'],a+pi/2)
                s.box((x+.065*cos(a),y+.065*sin(a),2.18),(.393,.081,1.39),"glass2",a+pi/2)
                s.box((x+.112*cos(a),y+.112*sin(a),2.18),(.049,.073,1.47),"ivory",a+pi/2)
                for z in (1.47,2.58,2.93):
                    s.box((x+.126*cos(a),y+.126*sin(a),z),(.444,.103,.077),"ivory",a+pi/2)
            s.cylinder((-16.44,1.50,3.41),1.51,.91,m['brick'],24)
            window(s,-21.1,1.36,2.19,2.28,1.71)
        else:
            window(s,21.69,1.36,2.13,1.85,1.53)
            box(s,13.76,18.59,1.22,1.42,.92,3.36,"stone")
            window(s,19.40,1.36,1.49,1.11,2.57,2)
        s.place((13.26*side,4.46),-side*pi/2)
        window(s,0,0,2.12,4.39,1.71,5)
        s.place()
        # 折叠门收至侧边，保持通道开放。
        for i in range(10):
            x=side*(12.12+.116*i)
            s.box((x,1.13,.88),(.041,.195,1.61),"metal")
            s.beam((x,1.01,.24),(x+side*.335,1.01,1.47),.02,"dark",5)
            s.beam((x,1.01,1.47),(x+side*.335,1.01,.24),.02,"dark",5)
        for z in (.16,1.63):
            s.box((side*12.79,1.13,z),(1.51,.234,.085),"dark")
        s.box((side*12.05,1.13,.98),(.20,.32,1.84),"steel")
        s.place((0,7.90),pi)
        for i in (16.13,19.10,22.08):
            window(s,-i*side,0,2.13,1.83,1.66,3)
        s.place()


def _dome(s,cfg):
    m=cfg["materials"]
    y=3.3
    for z,r,h,mat in ((20.45,3.4,.22,"ivory"),(20.67,3.22,2.80,m["shade"]),
                       (23.47,3.36,.14,"stone"),(23.61,3.5,.10,"ivory"),
                       (23.71,3.55,.075,"darkstone"),(23.785,3.50,.10,"white")):
        s.cylinder((0,y,z+h*.5),r,h,mat,48)
    for j in range(10):
        t=j*2*pi/10
        x0=3.19*sin(t)
        y0=y-3.19*cos(t)
        s.place((x0,y0),t)
        crest(s,0,-.073,22.52,.99,.60,False)
        for x in (-.54,.54):
            s.box((x,-.086,21.89),(.104,.127,1.27),"ivory")
        s.box((0,-.058,21.26),(1.26,.23,.103),"stone")
        s.place()
        column(s,3.23*sin(t+.1*pi),y-3.23*cos(t+.1*pi),20.6,2.91,.115)
    def shell(z,r,h,n,ribs):
        seg=14
        def xyz(a,t,d=0):
            return ((r+d)*cos(t)*cos(a),y+(r+d)*cos(t)*sin(a),z+(h+d)*sin(t))
        vs=[xyz(k*2*pi/n,j*pi/2/seg) for j in range(seg) for k in range(n)]+[(0,y,z+h)]
        fs=[]
        for k in range(n):
            i=(k+1)%n
            for j in range(seg-1):
                fs.append((k+j*n,i+j*n,i+(j+1)*n,k+(j+1)*n))
            fs.append((k+(seg-1)*n,i+(seg-1)*n,n*seg))
        s.mesh(vs,fs,m["dome"])
        for k in range(ribs):
            a=k*2*pi/ribs
            for j in range(seg-1):
                s.beam(xyz(a,j*pi/2/seg,.018),xyz(a,(j+1)*pi/2/seg,.018),r*.013,"steel",5)
    shell(23.87,3.22,3.04,48,cfg["dome_ribs"])
    for z,r,h in ((26.85,.68,.15),(28.27,.74,.146),(28.42,.69,.05)):
        s.cylinder((0,y,z+h/2),r,h,"ivory",24)
    for k in range(6):
        t=k*pi/3
        column(s,.52*sin(t),y-.52*cos(t),26.94,1.35,.091)
    s.cylinder((0,y,27.59),.18,1.27,"dark")
    shell(28.46,.6,.47,18,6)
    s.beam((0,y,28.90),(0,y,29.24),.147,"ivory",10,.064)
    s.beam((0,y,29.24),(0,y,32.2),.033,"metal",8,.015)


def _rooflight(s,cfg):
    # 纵向金属格栅和拱形天窗。
    n=cfg["rooflight_bays"]
    for side in (-1,1):
        l,r=sorted((7.05*side,23*side))
        def point(x,j):
            t=j*pi/12
            return (x,7.16-3.66*cos(t),17.14+2.65*sin(t))
        for j in range(12):
            s.mesh([point(l,j),point(r,j),point(r,j+1),point(l,j+1)],[(0,1,2,3)],cfg["materials"]["rooflight"])
            s.beam(point(l,j),point(r,j),.036,"metal",6)
            for k in range(n+1):
                x=l+(r-l)*k/n
                s.beam(point(x,j),point(x,j+1),.064 if k%4==0 else .024,"metal",5)


def _arc_entrance(s,cfg):
    m=cfg["materials"]
    def path(x): return -3.52+.024*x*x
    def band(a,b,d,mat):
        p=[(x,path(x)-d) for x in [i*.42 for i in range(-16,17)]]
        s.slab(Polygon(p+[(6.72,.19),(-6.72,.19)]),a,b,mat)
    for a,b,d,mat in ((6.14,6.32,.10,"stone"),(6.32,6.49,.18,"ivory"),(6.49,13.02,0,m["brick"]),
                       (13.02,13.15,.08,"ivory"),(13.15,13.35,.22,"stone"),(13.35,13.51,.32,"white"),
                       (13.51,13.58,.37,"darkstone"),(13.58,16.23,-.25,"glass2"),(16.23,16.31,-.21,"sill"),
                       (16.31,20.12,-.86,m["brick"]),(20.12,20.25,-.76,"stone"),(20.25,20.38,-.64,"ivory"),
                       (20.38,20.47,-.58,"darkstone")):
        band(a,b,d,mat)
    for i in range(-16,16):
        a,b=i*.42,(i+1)*.42
        for z in (14.03,14.67,15.32,15.98):
            s.beam((a,path(a)+.207,z),(b,path(b)+.207,z),.039,"metal",5)
        s.box((a,path(a)-.235,13.27),(.14,.108,.13),"ivory")
    for i in range(-8,9):
        x=i*.84
        w=.236 if i%2==0 else .043
        s.box((x,path(x)+.183,15),(w,w+.036,3.29 if i%2==0 else 2.94),"steel" if i%2==0 else "metal",atan2(x*.048,1))
    for side in (-1,1):
        for a in (1.28,2.35,4.61,5.67):
            x=a*side
            s.place((x,path(x)+.855),atan2(x*.048,1))
            window(s,0,0,17.96,.458,1.77,1,"dark",False)
        x=4.22*side
        s.place((x,path(x)),atan2(x*.048,1))
        window(s,0,0,10.79,.91,4.28,1,"glass2")
        for z in (9.58,10.33,11.07,12.65):
            s.box((0,-.148,z),(.89,.08,.057),"metal")
        s.place()
        s.box((side*6.11,-1.15,3.61),(1.42,2.95,5.29),m["brick"])
        column(s,side*3.34,-2.65,1.03,5.11,.385)
    # 铜色校徽占位。中心图案仅按照片轮廓示意。
    for r,d,mat in ((.862,.066,"darkstone"),(.823,.115,"gold"),(.783,.152,"cream"),(.57,.19,"stone")):
        s.beam((0,-3.51,9.84),(0,-3.52-d,9.84),r,mat,36)
    for i in range(36):
        t=i*pi/18
        s.box((.706*cos(t),-3.698,9.84+.706*sin(t)),(.039,.051,.046),"bronze")
    s.box((0,-3.733,9.84),(.099,.101,.82),"red")
    for a in (-1,1):
        s.beam((a*.265,-3.756,10.19),(a*.219,-3.756,9.68),.054,"gold",8)
        s.beam((a*.219,-3.756,9.68),(0,-3.756,9.53),.054,"gold",8)
    window(s,0,0,2.43,10.39,2.68,10,"dark")
    window(s,0,0,4.97,10.44,2.01,10,"glass")
    s.box((0,-.26,3.85),(10.61,.60,.45),"white")


def _arched_bay(s,x,y,w,m):
    # 红砖窗间墙、浅色窗套、浮雕裙板。
    for a in (-1,1):
        s.box((x+a*(w/2+.11),y-.115,8.59),(.172,.24,9.12),"ivory")
    for j in range(3):
        z=5.01+j*3.05
        s.box((x,y-.092,z-.115),(w*.83,.185,.862),"ivory")
        s.box((x,y-.192,z-.115),(w*.68,.083,.652),"sill")
        window(s,x,y,z+1.355,w,1.53,4,"dark")
    crest(s,x,y-.212,13.345,w+.22,.802)
    s.box((x,y-.154,13.33),(w+.50,.318,.118),"ivory")


def _science(s,cfg):
    m=cfg["materials"]
    brick=m["brick"]
    shape=Polygon([(-30,0),(30,0),(30,36),(18,36),(18,18),(-17,18),(-17,40),
                   (-10,40),(-10,48),(-32,48),(-32,22),(-30,22)])
    s.slab(shape,0,16.91,brick)
    s.slab(shape.buffer(.19,join_style=2),16.91,17.08,"ivory")
    s.slab(shape.buffer(.29,join_style=2),17.08,17.17,"roof")
    box(s,-24,24,-3.60,0,0,1.04,"stone")
    steps(s,0,-6.20,48,1.04,7,2.60)
    for a in (-1,1):
        # 端塔的 T 形高窗、菱形金属纹样与白色分层腰线。
        l,r=sorted((a*22.67,a*30))
        x=(l+r)/2
        box(s,l-.028,r+.028,-.54,13.62,0,19.95,brick)
        entablature(s,l,r,-.54,13.62,19.95)
        for z in (3.97,7.21,10.43,13.65,16.87):
            box(s,l-.108,r+.108,-.66,13.74,z,z+.178,"ivory")
        window(s,x,-.604,10.48,1.01,12.89,1,"glass")
        for z in (5.65,7.21,8.84,10.43,12.08,13.65,15.26):
            s.box((x,-.767,z),(1.01,.128,.084),"steel")
        window(s,x,-.671,17.91,3.41,2.05,3,"glass2")
        for j in range(4):
            def tip(k):return (x+.904*cos(k*pi/2),-.877,17.91+.446*sin(k*pi/2))
            s.beam(tip(j),tip(j+1),.038,"bronze",6)
        l,r=sorted((6.68*a,23.16*a))
        entablature(s,l,r,-1.21,1.75,16.99)
        box(s,l,r,-1.23,.015,16.12,16.99,brick)
        box(s,l,r,-1.69,.034,3.82,4.09,"ivory")
        box(s,l+.45,r-.45,-1.13,.04,4.09,14.54,brick)
        for j in range(4):
            x=a*(9.60+3.43*j)
            _arched_bay(s,x,-1.13,2.10,m)
            window(s,x,0,2.49,3.24,2.52,3,"glass2")
            column(s,x,-1.25,1.04,2.78,.25)
            window(s,x,0,15.29,3.13,1.46,4)
        for j in range(5):
            x=a*(7.89+3.43*j)
            s.box((x,-.59,15.315),(.155,1.18,1.72),"white")
        box(s,l,r,-1.2,.015,14.44,14.61,"ivory")
        s.box((a*15.23,-1.125,16.124),(15.44,.36,.129),"white")
    box(s,-7.68,7.68,-.92,15.06,16.81,19.92,brick)
    entablature(s,-7.68,7.68,-.92,15.06,19.92)
    _arc_entrance(s,cfg)
    _rooflight(s,cfg)
    _dome(s,cfg)
    # 运动场方向，弧窗和边塔的分段参考官网 5531 号照片。
    for start,angle,length in (((-30,22),-pi/2,22),((-32,48),-pi/2,26),((30,0),pi/2,36),
                               ((30,36),pi,12),((18,36),-pi/2,18),((-17,18),pi/2,22),
                               ((-10,40),pi/2,8),((-10,48),pi,22)):
        long_side(s,start,angle,length,5,3.18,.69)
    for x in (-14.44,15.55):
        box(s,x-2.48,x+2.48,12.93,18.94,0,19.68,brick)
        entablature(s,x-2.48,x+2.48,12.93,18.94,19.68)
        s.place((x,18.94),pi)
        for j in range(6):
            z=.44+3.16*j
            window(s,0,0,z+1.48,1.52,1.66,2)
            box(s,-2.51,2.51,-.165,.021,z,z+.17,"ivory")
        s.place()
    s.place((.54,18),pi)
    for k in range(7):
        x=(k-3)*3.42
        _arched_bay(s,x,0,2.15,m)
        window(s,x,0,2.46,2.21,2.04)
        window(s,x,0,15.42,2.98,1.68,4)
    entablature(s,-12.32,12.39,-.18,1.2,16.99)
    s.place()


def _stair(s,cfg,z0,dz):
    # 中部设有平台，斜板、台阶、实心砖栏板和上扶手分别成形。
    n=cfg["landing_steps"]
    m=cfg["materials"]
    for a,b,y in ((29,32.83,-.02),(35.39,39.22,-.02)):
        h0=z0+dz if a==29 else z0+dz/2
        h1=h0-dz/2
        for k in range(n):
            front=a+k*(b-a)/n
            z=h0-k*(h0-h1)/n
            box(s,front,front+(b-a)/n,y,y+2.77,z-.38,z,"stone")
        for lo,hi,f,d,mat in ((-.44,-.19,y-.05,y+2.78,"concrete"),(-.32,1.01,y-.14,y+.07,m["brick"])):
            verts=[(x,v,h+i) for x,h in ((a,h0),(b,h1)) for i in (lo,hi) for v in (f,d)]
            s.mesh(verts,[(0,4,6,2),(3,7,5,1),(1,5,4,0),(2,6,7,3),(0,2,3,1),(4,5,7,6)],mat)
        for k in range(5):
            s.box((a+(b-a)*k/4,y-.06,h0+(h1-h0)*k/4+1.117),(.055,.055,.24),"metal")
        for z in (1.01,1.24):
            s.beam((a,y-.06,h0+z),(b,y-.06,h1+z),.047,"metal",6)
    for a,b,h in ((32.83,35.39,z0+dz/2),(39.22,40.05,z0)):
        box(s,a,b,-.04,2.79,h-.36,h,"stone")
        box(s,a,b,-.16,.05,h-.32,h+1.01,m["brick"])
        for z in (1.01,1.24):
            s.beam((a,-.08,h+z),(b,-.08,h+z),.047,"metal",6)


def _yifu(s,cfg):
    m=cfg["materials"]
    brick=m["brick"]
    dz=3.52
    s.place((8,0),pi/2)
    box(s,4.08,40,2.83,16,.01,18.23,m["shade"])
    entablature(s,0,40,-.31,16.17,18.23)
    box(s,4.08,40,-.24,2.83,17.29,18.23,brick)
    box(s,4.08,40,-.43,3.02,0,.79,"stone")
    for j in range(5):
        z=.79+dz*j
        if j<4:
            _stair(s,cfg,z,dz)
        if j>0:
            box(s,4.08,29,-.26,2.83,z-.36,z,"ivory")
            box(s,4.08,29,-.21,.12,z,z+1.02,brick)
            box(s,4.08,29,-.26,.16,z+1.02,z+1.097,m["shade"])
        for k in range(5):
            a=k*5.73
            window(s,a+1.35,2.83,z+1.58,1.93,1.59,2)
            window(s,a+3.05,2.83,z+1.57,.64,1.57,1,"glass",False)
            window(s,a+4.56,2.83,z+1.278,1.18,2.48,2,"dark")
            if j and k==2:
                box(s,a+.82,a+4.90,-.48,-.16,z+.56,z+.94,"bronze")
                box(s,a+.89,a+4.82,-.438,-.19,z+.94,z+1.253,"leaf1")
    for k in range(6):
        x=.25+5.69*k
        s.box((x,.139,8.93),(.43,.65,16.32),brick)
    steps(s,18,-2.49,15,.79,5,2.06)
    box(s,29,40,.43,2.85,15.44,17.43,"steel")
    window(s,34.53,.43,16.42,10.78,1.89,10,"glass2")
    s.place()
    # 近校门的一端为楼梯转角塔，圆弧墙面与分格带窗。
    box(s,-8,8,0,4.08,0,18.29,brick)
    s.cylinder((7.78,2.14,5.49),1.68,10.98,brick,32)
    s.cylinder((7.78,2.14,11.06),1.83,.16,"ivory",32)
    for j in range(3):
        z=2.2+j*3.52
        for i in range(-6,7):
            t=i*pi/16
            def along(r):return (7.78+r*cos(t),2.14+r*sin(t))
            s.box((*along(1.69),z),(.35,.078,1.46),"glass2",t+pi/2)
            s.box((*along(1.757),z),(.056,.085,1.51),"ivory",t+pi/2)
            for top in (-.74,.74):
                s.box((*along(1.764),z+top),(.374,.106,.09),"ivory",t+pi/2)
    for z in (4.02,7.54,11.06,14.58):
        box(s,-8.13,8.12,-.12,4.09,z,z+.15,"ivory")
    for k in range(5):
        for x in (-5.94,-2.34,1.75,5.60):
            window(s,x,0,2.49+dz*k,2.27,1.78)
    box(s,4,8.21,.024,6.53,10.73,21.64,brick)
    entablature(s,4,8.21,.024,6.53,21.64)
    s.place((8.21,0),pi/2)
    window(s,3.09,0,15.14,1.56,7.70,1)
    crest(s,3.09,-.13,19.11,1.65,.46,False)
    s.place()
    # 后段主体，正对校门的转角楼梯间题字与三角窗楣。
    box(s,-4,15,40,100,0,18.39,brick)
    box(s,-8,-4,40,51,0,18.39,brick)
    entablature(s,-8,15,40,50,18.39)
    entablature(s,-4,15,50.03,100,18.39,False)
    box(s,4.44,15.031,39.79,47.56,0,20.63,brick)
    entablature(s,4.44,15,39.79,47.56,20.63)
    box(s,6.02,13.44,41.07,46.84,20.94,22.42,m["shade"])
    entablature(s,6.02,13.44,41.07,46.84,22.42)
    for k in range(5):
        z=.79+k*dz
        box(s,4.33,15.14,39.67,47.64,z-.17,z+.018,"white")
        window(s,6.58,39.79,z+1.68,1.86,1.68,3)
        if k==4:
            for side in (-1,1):
                s.beam((6.58+1.20*side,39.60,z+2.63),(6.58,39.60,z+3.32),.113,"ivory",4)
    for i,ch in enumerate("逸夫楼"):
        s.text(ch,(11.47,39.65,16.46-dz*i),1.65,m["letters"])
    box(s,4.23,15.87,37.83,48.27,3.91,4.45,"stone")
    box(s,4.07,16,37.75,48.37,4.45,4.62,"ivory")
    window(s,11.25,39.62,2.25,6.43,2.93,6,"glass")
    steps(s,11.25,37.69,7.47,.79,5,2.10)
    s.place((15,40),pi/2)
    window(s,3.71,0,10.59,1.24,13.21,1,"glass2")
    crest(s,3.71,-.138,17.41,1.31,.79,False)
    for i in range(15):
        x=9.40+i*3.35
        w=1.95 if i%2 else 2.42
        for j in range(5):
            z=.77+dz*j
            window(s,x,0,z+1.59,w,1.69,3)
            if j in (1,2,4):crest(s,x,-.126,z+2.61,w+.09,.51,False)
        for a in (-1,1):
            s.box((x+a*(w/2+.125),-.087,9.30),(.101,.183,16.88),"ivory")
    for j in range(5):
        z=.71+dz*j
        box(s,7.52,60.03,-.16,.04,z-.088,z+.091,"ivory")
    s.place()
    for start,angle,length in (((15,100),pi,19),((-4,100),-pi/2,49),((-8,51),-pi/2,51)):
        long_side(s,start,angle,length,5,dz,.71)


def build(s,key,params=None):
    """局部参数覆盖。保留外部传入的放置变换。"""
    c=read("data/buildings/architecture.json")[key]
    if params:
        c={**c,**params,"materials":{**c["materials"],**params.get("materials",{})}}
    draw,reference={
        "gate":(_gate,(48.8,8,4.6)),
        "science":(_science,(60,48,32.2)),
        "yifu":(_yifu,(16,100,23))
    }[key]
    raw=Part(key)
    draw(raw,c)
    a,b,h=(c[name]/v for name,v in zip(("width","depth","height"),reference))
    if min(a,b,h)<=0:raise ValueError("建筑尺寸必须为正")
    for mat,(vs,fs) in raw.g.items():
        s.mesh([(x*a,y*b,z*h) for x,y,z in vs],fs,c["materials"]["trim"] if mat=="ivory" else mat)
    return s
