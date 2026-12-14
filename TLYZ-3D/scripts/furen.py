"""辅仁图书馆 / 辅礽图书馆.  Form study from TLYZ P6689 and P3177.
Local origin at the centre of the middle arch, X to the visitor's right.
The GIS outline and the render mesh share the same local footprint.
"""
from geometry import Part, Polygon, sin, cos, pi, math, read, pose, unary_union
from shapely import box

BRICK = 'furenBrick'
INK = '#232933'
TRIM = 'ivory'
SAND = '#d6c5ac'
DARK = '#75372e'
GLAZE = 'furenGlass'
X0, X1, Y0, Y1 = -29.754, 16.45, 0., 16.
W=X1-X0
DOORS = [(0,2.36,6.04),(-6.36,1.16,5.38),(6.36,1.16,5.38)]

def config():
    return read('data/buildings/furen.json')

def wingline(upper=False,detail=1):
    # Reconstruct tangent arcs in the entrance frame from the school site plan.
    # Ends and centres are rounded independently, so retain the exact joins.
    if upper:
        a=(-18.823,0.)
        arcs=[((-34.869,5.03),-129.332,9,(-48.93,-4.194)),
              ((-32.095,5.924),-68.941,6,(-47.586,18.))]
    else:
        a=(-6.5,-2.)
        arcs=[((-6.95,-19.131),48.121,3,(-19.404,-7.36)),
              ((-34.869,5.03),-108.208,8,(-51.471,-5.79)),
              ((-32.095,5.924),-63.385,6,(-51.248,18.))]
    pts=[a]
    for (cx,cy),extent,n,b in arcs:
        x,y=a[0]-cx,a[1]-cy
        for i in range(1,n*detail):
            t=math.radians(extent)*i/(n*detail)
            pts.append((cx+x*cos(t)-y*sin(t),cy+y*cos(t)+x*sin(t)))
        a=b
        pts.append(a)
    return pts

def sector(upper=False):
    pts=wingline(upper,6)
    return Polygon(pts+[(X0,18.),(X0,0.)]+([] if upper else [(-6.5,0.)]))

def footprint():
    return unary_union([box(X0,Y0,X1,Y1),box(-7.4,-2,7.4,.1),sector()])

def uv_geometry(cfg, g):
    from shapely.affinity import scale
    w,d=cfg['width']/W,cfg['depth']/16
    return pose(scale(g,w,d,origin=(0,0)), cfg['door_uv'], math.radians(cfg['angle_uv_deg']))

def uv_point(cfg, xyz):
    x,y,z=xyz
    a=math.radians(cfg['angle_uv_deg'])
    u,v=cfg['door_uv']
    x*=cfg['width']/W
    y*=cfg['depth']/16
    return [u+x*cos(a)-y*sin(a), v+x*sin(a)+y*cos(a), z*cfg['height']/16.2]

def block(s,x,w,y0,y1,z0,z1,mat):
    s.box((x,(y0+y1)/2,(z0+z1)/2),(w,y1-y0,z1-z0),mat)

def vertical(s,geom,y0,y1,mat):
    """Extrude a front-facing XZ profile. Rotation preserves outward winding."""
    t=Part('profile')
    t.slab(geom,-y1,-y0,mat)
    for key,(v,f) in t.g.items():
        s.mesh([(x,-z,y) for x,y,z in v],f,key)

def arch(c,r,h,base=-.1,n=32):
    return Polygon([(c-r,base),(c+r,base)]+[(c+r*cos(i*pi/n),h+r*sin(i*pi/n)) for i in range(n+1)])

def glass(s,x,w,lo,hi,y,n=2,detail=True):
    # Offset glazing, raised aluminium transoms, stone reveals and drip sill.
    block(s,x,w+.145,y-.114,y+.05,lo-.078,hi+.075,INK)
    block(s,x,w,y-.155,y-.11,lo,hi,GLAZE if n!=1 else 'glass')
    for j in range(1,n):
        block(s,x-w/2+w*j/n,.055,y-.212,y-.14,lo,hi,INK)
    for t in ([.73,.27] if hi-lo>3 else [.73]):
        z=lo+t*(hi-lo)
        block(s,x,w+.065,y-.213,y-.143,z-.031,z+.031,INK)
    if detail:
        for j in (-1,1):
            block(s,x+j*(w/2+.116),.104,y-.255,y+.051,lo-.13,hi+.108,TRIM)
        block(s,x,w+.4,y-.343,y+.071,lo-.172,lo-.078,'sill')
        block(s,x,w+.4,y-.27,y+.072,hi+.066,hi+.156,TRIM)

def disc(s,x,y,z):
    block(s,x,1.075,y-.102,y+.025,z-.545,z+.54,BRICK)
    s.beam((x,y-.19,z),(x,y-.093,z),.337,SAND,24)
    s.beam((x,y-.204,z),(x,y-.179,z),.261,TRIM,24)

def door(s,x,r,h):
    opening=arch(x,r,h)
    vertical(s,arch(x,r+.158,h,.122).difference(opening),-.124,.052,TRIM)
    vertical(s,arch(x,r+.05,h,.14).difference(arch(x,r-.055,h)),.061,.52,SAND)
    vertical(s,arch(x,r,h,.195),.76,.91,'#192b37')
    vertical(s,arch(x,r-.09,h,.22),.67,.752,'glass')
    # Individual bars stop at the curved reveal. The middle arch has eight lights.
    num=8 if x==0 else 4
    for j in range(num+1):
        u=(2*j/num-1)*(r-.064)
        top=h+math.sqrt(r*r-u*u)-.03
        block(s,x+u,.078,.537,.69,.213,top,INK)
    for z in (1.09,2.79,3.17,3.91,4.77,5.56,6.36,7.16,7.96):
        if z>h+r-.056:continue
        half=math.sqrt(r*r-max(0,z-h)**2)-.014
        block(s,x,2*half,.53,.69,z-.039,z+.039,INK)
    for sign in (-1,1):
        a=x+sign*.115
        s.beam((a,.393,1.05),(a,.393,1.85),.018,'steel',8)
        for z in (1.12,1.78):
            s.beam((a,.387,z),(a,.56,z),.018,'steel',8)
    block(s,x,2*r+.44,-.046,1.18,.024,.215,'stone')

def portico(s,sign):
    panel=box(-9.5,.061,9.5,9.41)
    for x,r,h in DOORS:
        panel=panel.difference(arch(x,r,h))
        door(s,x,r,h)
    vertical(s,panel,0,.645,BRICK)
    for k in (-1,1):
        block(s,k*9.23,.54,.576,2.65,-.03,9.45,BRICK)
    block(s,0,19,.92,2.73,-.05,9.48,'dark')
    block(s,0,19.21,-.17,2.86,9.27,9.57,TRIM)
    block(s,0,19.1,-.11,2.83,9.55,10.37,'cream')
    block(s,0,19.44,-.33,2.88,10.31,10.48,SAND)
    block(s,0,19.65,-.41,2.95,10.47,10.61,TRIM)
    block(s,0,9.44,.02,2.69,10.42,15.14,'cream')
    for j in range(-3,4):
        glass(s,j*.954,.493,10.82,13.06,-.025,1,False)
    block(s,0,7.53,-.135,.25,13.18,14.91,TRIM)
    block(s,0,7.56,-.191,.25,13.128,13.235,SAND)
    s.text(sign,(0,-.208,14.02),.93,'#242128')
    for k in (-1,1):
        for x,w,top in [(k*4.06,1.55,11.63),(k*8.81,1.4,9.36)]:
            block(s,x,w,-.41,.29,.012,top,BRICK)
            block(s,x,w+.093,-.484,.345,.015,1.37,DARK)
            block(s,x,w+.235,-.546,.381,1.31,1.66,'brickDark')
            block(s,x,w+.019,-.449,.333,1.658,4.88,'white')
            for z in (2.55,3.52,4.52):
                block(s,x,w,-.46,-.436,z,z+.022,SAND)
            block(s,x,w+.416,-.61,.45,4.83,5.23,'sill')
            block(s,x,.087,-.475,-.403,5.21,top-1.08,TRIM)
            block(s,x,.292,-.487,-.407,top-1.27,top-.87,TRIM)
            block(s,x,w+.22,-.511,.54,top-.05,top+.159,SAND)
            block(s,x,w+.043,-.431,2.73,top+.13,15.11 if abs(x)<5 else 10.52,TRIM)
            if abs(x)>5:
                block(s,x,w+.43,-.623,2.76,10.44,10.668,TRIM)
    block(s,0,10.28,-.62,2.79,14.99,15.27,'stone')
    block(s,0,9.61,-.26,2.61,15.24,15.97,'cream')
    block(s,0,9.78,-.333,2.67,15.92,16.01,TRIM)

def wall(s,length,count,front=False):
    p=length/count
    mid=length/2
    for i in range(count):
        x=(i+.5)*p
        # The portico obscures the lower middle bays. Upper storey alternates double windows.
        fx=x+X0
        if not front or fx>8.5 or -17.4<fx<-8.7:
            glass(s,x,p*.545,.83,3.83,0,3)
            glass(s,x,p*.554,5.35,8.98,0,3)
            block(s,x,p*.711,-.18,.087,3.99,5.16,'cream')
        if not front or abs(fx)>4.1:
            if i%3==0:
                for k in (-1,1):glass(s,x+k*p*.17,p*.235,10.5,12.77,0,2,False)
            else:glass(s,x,p*.475,10.5,12.77,0,2,False)
        if i>0:
            block(s,x-p/2,.655,-.227,.05,.03,9.58,BRICK)
            block(s,x-p/2,.847,-.306,.067,9.43,9.67,TRIM)
            block(s,x-p/2,.661,-.144,.05,10.09,13.016,TRIM)
            disc(s,x-p/2,0,13.58)
        for j in range(5):
            block(s,x+(j-2)*p*.143,.167,-.246,.02,13.411,14.034,TRIM)
    for a,b,d,mat in [(.08,.74,.103,'brickDark'),(9.39,9.61,.151,SAND),(9.87,10.13,.335,TRIM),
                       (10.17,10.28,.18,SAND),(12.96,13.086,.206,TRIM),(14.039,14.29,.5,TRIM)]:
        block(s,mid,length,-d,.04,a,b,mat)

def roof(s):
    # Hip roof, solid fascia, raised ridges, individual tile runs on all four slopes.
    l,r=X0-.6,X1+.6
    f,b=Y0-.61,Y1+.61
    m=(b+f)/2
    z=14.31
    h=16.104
    w=8.9
    corners=[(l,f,z),(r,f,z),(r,b,z),(l,b,z)]
    peaks=[(l+w,m,h),(r-w,m,h)]
    s.mesh(corners+peaks,[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)],'furenSlate')
    block(s,(l+r)*.5,r-l,f,b,14.215,14.314,'sill')
    for i,(a,j) in enumerate(zip(corners,[0,1,1,0])):
        s.beam(a,peaks[j],.082,'#70777d',10)
        e=corners[(i+1)%4]
        n=round(math.dist(a,e)/.243)
        for k in range(1,n):
            start=tuple(u+(v-u)*k/n for u,v in zip(a,e))
            if i%2==0:
                x=start[0]
                end=(min(max(x,l+w),r-w),m,h)
                t=min(1,(x-l)/w,(r-x)/w)
                end=(x,start[1]+(m-start[1])*t,z+(h-z)*t)
            else:
                y=start[1]
                t=1-abs(y-m)/((b-f)/2)
                end=(start[0]+(w if i==3 else -w)*t,y,z+(h-z)*t)
            s.beam(start,end,.021,'#8b9091',5)
    s.beam(*peaks,.096,'#797f83',12)

def wing(s):
    lower,upper=sector(),sector(True)
    for g,lo,hi,mat in [(lower,0,.204,'paver'),(upper,.19,4.891,BRICK),
                         (lower.buffer(.15),4.77,5.063,'sill'),
                         (upper,5.019,9.167,BRICK),(upper.buffer(.18),9.07,9.29,TRIM),
                         (upper.buffer(.022),9.256,10.32,'cream'),
                         (upper.buffer(.235),10.23,10.496,TRIM),
                         (upper.buffer(.05),10.47,10.59,'furenSlate')]:
        s.slab(g,lo,hi,mat)
    for g,lo,hi,mat in [(lower,5.025,5.99,BRICK),(lower.buffer(.12),5.961,6.143,TRIM)]:
        s.slab(g.difference(lower.buffer(-.32)),lo,hi,mat)
    # Work right to left along each curve. Bend a cut arch around the plan
    # by remapping its X positions onto the circular arc.
    for top in (False,True):
        pts=wingline(top)
        fine=wingline(top,6)
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            t=math.atan2(p[1]-q[1],p[0]-q[0])
            w=math.dist(p,q)
            mid=fine[i*6+3]
            s.place(mid,t)
            if top:
                # Window is set in a flat reveal tangent to the curved brick wall.
                block(s,0,2.29,-.064,.237,5.76,8.991,BRICK)
                glass(s,0,1.89,5.919,8.484,-.065,2)
                block(s,0,2.22,-.17,.041,8.59,9.074,TRIM)
                block(s,0,1.763,-.191,-.156,8.726,9.012,'brickDark')
                for j in range(-1,2):
                    block(s,j*w*.237,.172,-.218,.138,9.646,10.25,TRIM)
                s.place(p,t)
                block(s,0,.59,-.158,.208,5.077,9.121,TRIM)
                disc(s,0,0,9.721)
                continue
            # First bay starts inside the end pier of the main portal.
            chord=((p[0]+q[0])/2,(p[1]+q[1])/2)
            s.place(chord,t)
            panel=box(-w/2-.009,.156,w/2+.009,4.8).difference(arch(0,1.29,3.126))
            vertical(s,panel,0,.489,BRICK)
            vertical(s,arch(0,1.295,3.126,.202).difference(arch(0,1.252,3.126)),.052,.513,'brickDark')
            s.place(mid,t)
            for k in (-1,1):
                block(s,k*1.14,.244,-.091,.22,5.031,5.995,'cream')
            if i==0:continue
            s.place(p,t)
            block(s,0,.67,-.206,.478,.08,4.79,BRICK)
            block(s,0,.754,-.302,.5,.026,1.006,DARK)
            block(s,0,.83,-.331,.535,.915,1.161,'brickDark')
            block(s,0,.068,-.243,-.197,1.157,3.782,TRIM)
            block(s,0,.201,-.246,-.203,3.7,4.001,TRIM)
            block(s,0,.339,-.08,.22,4.985,6.014,'cream')
        if top:
            for i,(p,q) in enumerate(zip(pts,pts[1:])):
                s.place(fine[i*6+3],math.atan2(p[1]-q[1],p[0]-q[0]))
                glass(s,0,2.22,.29,3.77,0,3,False)
    s.place((-47.586,18),pi)
    for k in range(4):
        for h in (.79,5.81):glass(s,-2.25-k*4.42,2.31,h,h+2.76,0,3)
    s.place()
    block(s,-40.51,21.49,17.6,18.03,.088,4.84,BRICK)

def entry(s,sign):
    # The plan gives a 14.8 m portico, four 300 mm treads and a landing.
    temp=Part('portico')
    portico(temp,sign)
    for mat,(vs,fs) in temp.g.items():
        s.mesh([(x*14.8/19,y*.79-2,.483+z*.965) for x,y,z in vs],fs,mat)
    for i in range(4):
        a=7.4-i*.3
        y=-5.2+i*.3
        z=.085+(i+1)*.15
        block(s,0,2*a,y,-1.26,z-.175,z,'stone')
        block(s,0,2*a+.026,y-.021,-1.38,z-.037,z+.009,'sill')
    for k in range(-6,7):
        block(s,k*.954,.012,-4.28,-2.024,.689,.697,'concrete')

def make(dst,cfg,white=False):
    s=Part('furen_local')
    if white:
        s.slab(footprint(),0,5,'grey')
        s.slab(sector(True),5,10.5,'grey')
        block(s,0,14.8,-2,0,5,10.43,'grey')
        block(s,0,7.45,-2.1,0,10.43,15.95,'grey')
        block(s,(X0+X1)/2,W,Y0,Y1,5,14.3,'grey')
    else:
        block(s,(X0+X1)/2,W,Y0,Y1,-.042,9.614,BRICK)
        block(s,(X0+X1)/2,W,Y0,Y1,9.614,14.3,'cream')
        for x,y,t,w,n in [(X0,Y0,0,W,11),(X1,Y0,pi/2,Y1-Y0,4),
                          (X1,Y1,pi,W,11),(X0,Y1,-pi/2,Y1-Y0,4)]:
            s.place((x,y),t)
            wall(s,w,n,t==0)
        s.place()
        # Shallow glass canopy and compressor grilles visible left of the entry.
        for x in (-15.36,-11.12,15.95):
            block(s,x,.986,-.652,-.113,9.003,9.69,'cream')
            s.beam((x-.1,-.684,9.345),(x-.1,-.649,9.345),.279,'darkstone',24)
            for j in range(-3,4):
                z=9.345+.069*j
                block(s,x-.1,.5,-.703,-.68,z,z+.017,'steel')
            for k in (-1,1):
                block(s,x+k*.411,.058,-.694,.015,8.886,9.01,'metal')
        block(s,-9.37,3.81,-1.583,.04,8.978,9.062,'glass2')
        for x in (-10.94,-10.14,-9.34,-8.54,-7.74):
            block(s,x,.068,-1.615,.026,8.918,9.008,'metal')
        entry(s,cfg['inscription'])
        wing(s)
    roof(s)
    copy_local(dst,s,cfg,white)

def copy_local(dst,s,cfg,white):
    mats=cfg['materials']
    for mat,(vs,fs) in s.g.items():
        dst.mesh([(x*cfg['width']/W,y*cfg['depth']/16,z*cfg['height']/16.2) for x,y,z in vs],fs,
                 'grey' if white else mats.get(mat,mat))
