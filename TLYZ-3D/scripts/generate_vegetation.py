"""Lightweight, deterministic branching trees. Local geometry uses Z up and metres."""
from import_gis import *
from generate_roads import C, local, angle
import random
from math import pi, cos, sin, tau, hypot, sqrt


def _radial(p,a,r,dz=0):
    return (p[0]+r*cos(a), p[1]+r*sin(a), p[2]+dz)


def _axis(p,q):
    return _unit([b-a for a,b in zip(p,q)])


def _unit(d):
    k=max(1.e-10,sqrt(sum(v*v for v in d)))
    return tuple(v/k for v in d)


def _cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def _stem(s,rng,knots,radii,n,paint=0):
    """Sweep connected sections. Paint and bark meet at a shared uneven ring."""
    prev=None
    phase=rng.uniform(0,tau)
    ridges=[rng.uniform(.94,1.06) for _ in range(n)]
    for k,(p,r) in enumerate(zip(knots,radii)):
        tangent=_axis(knots[max(k-1,0)],knots[min(k+1,len(knots)-1)])
        if prev is None:
            side=(1,0,0) if abs(tangent[0])<.84 else (0,1,0)
        # Project onto the new tangent plane to avoid twisting branch sections.
        cross=_unit(_cross(tangent,side))
        side=_cross(cross,tangent)
        ring=[]
        for j in range(n):
            a=phase+tau*j/n
            rr=r*ridges[j]*rng.uniform(.971,1.029)
            u,v=cos(a)*rr,sin(a)*rr
            seam=(.036*sin(3*a)+.018*sin(7*a)+rng.uniform(-.025,.025)) if k==paint and paint else 0
            ring.append(tuple(p[i]+u*side[i]+v*cross[i]+(seam if i==2 else 0) for i in range(3)))
        if k:
            faces=[]
            for j in range(n):
                b=(j+1)%n
                faces.append((j,b,b+n,j+n))
            if k==1:faces.append(tuple(range(n-1,-1,-1)))
            if k==len(knots)-1:faces.append(tuple(range(n,2*n)))
            s.mesh(prev+ring,faces,'cream' if k<=paint else 'bark')
        prev=ring


def _leaf_mass(s,rng,center,r,mat,quality,compact=False):
    """A lobed volume with tapered sprays joined to its perimeter, no flat cards."""
    x,y,z=center
    a=rng.uniform(.88,1.12)*r
    b=rng.uniform(.89,1.10)*r
    h=rng.uniform(.76,.94)*r
    sides=8 if quality else 5
    angle=rng.random()*tau
    lean=rng.uniform(-.18,.18)
    # Closely spaced lobes soften the outline, with small gaps underneath.
    levels=((-0.67,.63),(-.13,1.),(.47,.91),(.8,.5)) if quality else ((-.5,.75),(.11,1.0),(.7,.66))
    if compact:levels=((-0.42,.77),(.47,.79))
    tips=[];vertices=[];faces=[]
    for row,(elevation,width) in enumerate(levels):
        for i in range(sides):
            theta=angle+tau*i/sides+.21*row+rng.uniform(-.17,.17)
            rr=width*rng.uniform(.85,1.13)
            ex=elevation+rng.uniform(-.1,.1)
            point=(x+a*(rr*cos(theta)+ex*lean),y+b*rr*sin(theta),z+h*ex)
            vertices.append(point)
            if row:
                j=(row-1)*sides+i
                k=(row-1)*sides+(i+1)%sides
                faces.append((j,k,k+sides,j+sides))
            if (row+i)%2==0:
                tips.append((point,theta,ex))
    n=len(vertices)
    vertices.extend([(x-a*lean*.22,y,z-h*.94),(x+a*lean,y,z+h)])
    for i in range(sides):
        j=(i+1)%sides
        faces.extend([(n,j,i),(n+1,n-sides+i,n-sides+j)])
    if quality or not compact:
        # Each spray grows *from* a shell vertex and bends to a pointed tip.
        # Angular gaps and bends are bounded so clusters remain contiguous.
        for start,theta,ex in tips:
            if not quality and rng.random()<.48: continue
            orient=theta+rng.uniform(-.39,.39)
            spread=r*rng.uniform(.22,.39)
            distance=r*rng.uniform(.24,.53)
            lift=(.57*ex+rng.uniform(-.13,.21))*r
            shoulder=_radial(start,orient,distance*.26,lift*.39)
            tip=_radial(start,orient,distance,lift)
            v1=_radial(shoulder,orient+pi/2,spread,rng.uniform(-.15,.21)*r)
            v2=_radial(shoulder,orient-pi/2,spread*.88,rng.uniform(-.12,.20)*r)
            pivot=_radial(start,orient,distance*.50,lift*.54+r*.135)
            k=len(vertices)
            vertices.extend((start,v2,tip,v1,pivot))
            faces.extend(((k,k+1,k+4),(k+1,k+2,k+4),(k+2,k+3,k+4),(k+3,k,k+4)))
    s.mesh(vertices,faces,mat.replace('leaf','twig'))


def crown(s,rng,center,r,mat,quality):
    """Grounded understory cluster used by the reference scenes and hedges."""
    x,y,z=center
    h=min(z,r*.6)
    _stem(s,rng,[(x,y,-.21),(x+.02*r,y,h)], [.076*r,.024*r],4)
    _leaf_mass(s,rng,(x,y,h+.04*r),r*.85,mat,quality)
    for i in range(3 if quality else 2):
        _leaf_mass(s,rng,_radial((x,y,h),i*2.4,.44*r,rng.uniform(-.23,.28)*r),
                   r*rng.uniform(.42,.63),mat,False,compact=True)


def tree(s,seed,hi,avenue=False):
    rng=random.Random(seed+313*avenue)
    spin=rng.uniform(0,tau)
    skew=rng.uniform(.31,.78)
    wide=rng.uniform(.93,1.08)
    # Old avenue trees lean over the carriageway. Anchor the flare below grade.
    flare=(.50 if avenue else .39)*wide
    bend=1 if avenue else rng.choice([-1,1])
    tx=rng.uniform(.51,.89) if avenue else cos(spin)*skew
    ty=sin(spin)*skew*.8
    top=(1.21*tx-.26,ty+.41,9.18)
    root=(0.,0.,-.34)
    lower=(.28*tx,.33*ty,2.55)
    fork=(.67*tx+.06,.61*ty,4.37)
    middle=(1.08*tx,.78*ty+.33*bend,6.55)
    if hi:
        start=(.017,-.012,.15)
        waist=(.072*tx,.082*ty,.72)
        line=(.133*tx+.036,.15*ty,rng.uniform(1.20,1.40))
        verts=[root,start,waist,line,lower,(.48*tx+.064,.47*ty,3.46),fork,
               (tx,ty-.05,5.36),middle,(.81*tx-.18,ty+.37,7.76),top]
        diam=[1.24,1.,.75,.685,.64,.58,.51,.405,.35,.21,.095]
        _stem(s,rng,verts,[flare*u for u in diam],12 if avenue else 9,3 if avenue else 0)
        for i in range(7 if avenue else 5):
            a=spin+i*2.398+rng.uniform(-.18,.18)
            reach=rng.uniform(.63,1.1)*(.72 if avenue else 1)
            ctrl=[(.01,-.01,rng.uniform(.34,.63)),_radial(start,a,flare*.73,.018),
                  _radial(start,a,reach*.88,-.13),_radial(start,a+.16,reach,-.31)]
            _stem(s,rng,ctrl,[flare*.41,flare*.32,flare*.13,.024],5,1 if avenue else 0)
    else:
        _stem(s,rng,[root,lower,fork,middle,top],[flare,.226,.182,.103,.034],6)
    count=7 if hi else 4
    tone=['twig1','twig2','twig4'] if seed%2 or avenue else ['twig1','twig4','twig2']
    for i in range(count):
        # Stagger growing points at successive heights along the limb.
        t=i/count
        angle=spin+i*2.4+rng.uniform(-.23,.23)
        if t<.5:
            u,v,a=lower,fork,.34+1.26*t
        else:
            u,v,a=fork,middle,.025+1.82*(t-.5)
        attach=tuple((1-a)*j+a*k for j,k in zip(u,v))
        length=rng.uniform(3.02,4.26)*(1.0-.18*t)
        if avenue:length*=1.15 if cos(angle)>.3 else .88
        rise=rng.uniform(2.89,3.54)
        knuckle=_radial(attach,angle-.17,length*.35,rise*.48)
        elbow=_radial(attach,angle+.09,length*.71,rise*.67)
        tip=_radial(attach,angle,length,rise)
        rad=rng.uniform(1.56,2.05) if hi else rng.uniform(2.07,2.55)
        ramp=(.18 if avenue else .132)*(1-.31*t)
        if hi:
            _stem(s,rng,[attach,knuckle,elbow,tip],[ramp,.72*ramp,.39*ramp,.025],6 if avenue else 5)
            for side in (-1,1):
                b=angle+side*rng.uniform(.65,1.05)
                end=_radial(elbow,b,rng.uniform(1.03,1.86),rng.uniform(.55,1.86))
                off=_radial(elbow,b+.14*side,.59,end[2]*.42-elbow[2]*.42+.081)
                _stem(s,rng,[elbow,off,end],[.066,.038,.012],4)
                shade=tone[(i+(side>0))%3]
                _leaf_mass(s,rng,_radial(end,b,.09,.17),rad*rng.uniform(.49,.77),shade,True)
            if avenue:
                b=angle+rng.choice([-.99,1.26])
                tip2=_radial(knuckle,b,2.04,2.1)
                _stem(s,rng,[knuckle,_radial(knuckle,b-.16,1.03,1.42),tip2],[.08,.041,.013],5)
                _leaf_mass(s,rng,tip2,rng.uniform(.92,1.41),tone[i%3],True)
        else:
            _stem(s,rng,[attach,knuckle,tip],[ramp,.071,.025],4)
            if i%2==0:_leaf_mass(s,rng,_radial(tip,angle+1.15,1.17,.53),rad*.49,tone[i%3],False,True)
        _leaf_mass(s,rng,_radial(tip,angle,.19,.41),rad,tone[(i+1)%3],hi)
    _leaf_mass(s,rng,top,rng.uniform(2.18,2.69),tone[0],hi)
    if hi:
        for i in range(3):
            theta=i*2.39+spin
            endpoint=_radial(top,theta,1.36,.85+.38*sin(theta))
            _stem(s,rng,[top,endpoint],[.06,.016],4)
            _leaf_mass(s,rng,endpoint,1.43,tone[(i+1)%3],True)


def plant(m,seed=1928):
    rng=random.Random(seed)
    number=0
    def emit(x,y,h=1,hi=True,ave=False,z=0):
        nonlocal number
        kind=rng.randint(0,2)
        key='VEG__'+('A' if ave else 'T' if hi else 'F')+str(kind)
        if key not in m.parts:tree(m.part(key),722+kind,hi,ave)
        theta=rng.uniform(0,tau)
        scale=h*rng.uniform(.86,1.15)
        if ave:
            theta=(0 if x<0 else pi)+.47*sin(theta)
            scale=.90+.21*(scale-.88)
        m.instance(key,(x,y,z),theta,scale)
        number+=1;m.stats['trees']=number
    return emit,rng



def palm(s,rng,u,v,h):
    """Fan-shaped leaves on two levels, each supported by a separate petiole."""
    _stem(s,rng,[(u,v,0),(u+.07,v,h*.53),(u+.13,v,h-.07),(u+.12,v,h+.23)],
          [.19,.16,.23,.11],9)
    for i in range(19):
        a=i*2.399;lift=.69-.079*i
        length=rng.uniform(.81,1.15)
        p=(u+.12,v,h);start=_radial(p,a,length*.77,lift*.82)
        s.beam(p,start,.034,'bark',5,.021)
        verts=[start]
        for j in range(17):
            bend=a+(j-8)*.115
            step=length*(.91 if j%2 else 1.26)
            verts.append(_radial(start,bend,step,lift*.6-.47+(j%2)*.21))
        s.mesh(verts,[(0,j+1,j+2) for j in range(16)],
               ['leaf3','leaf4','leaf2'][i%3])


def campus_trees(m,d):
    from shapely import prepare
    params=C['vegetation'];emit,rng=plant(m,params['seed'])
    a=angle(d);sq=m.part('TL101').place((0,0),a);north=m.part('TL104').place((0,0),a)
    rot=m.part('TL105')
    def put(u,v,k,near,base=.13):
        emit(*uvpoint(d,(u,v)),k,near,False,base)
    # The plaza has two mirrored lines of rounded shrubs and lower red-green borders.
    for side in (1,-1):
        for i,x in enumerate(C['plaza']['treeU']):
            put(x,side*(17.1+.18*cos(i*2.65)),.58+.051*rng.random(),True)
        for i in range(97):
            x=19.72+i*.784
            z=.516+sin(i*.23)*.06
            for j in range(2):
                y=side*(16.01+j*1.55+.32*sin(i*.31+j*.35))
                col=('#843e30' if i%14<8 else '#a34532') if j and i%27<23 else 'leaf4' if i%22<16 else 'leaf2'
                _leaf_mass(sq,rng,(x,y,z),rng.uniform(.53,.68),col,False,compact=True)
    for p in params['palms']:palm(north,rng,*p)
    for u,v,k in [(23,36,.39),(32,27.1,.47),(39,35.9,.63),(56,26,.41),(63,36,.55),(77,27.1,.39),(90,27,.35)]:
        put(u,v,k,True)
    for u,v,k in [(24,26,.83),(30,36,.65),(41,27,.58),(55,34,.62),(64,26,.77),(83,28,.66),(87,36,.85)]:
        crown(north,rng,(u,v,.8),k,'leaf3',True)
    for i in range(87):
        x=20+i*.846
        if abs(x-48)<1.54:continue
        _leaf_mass(north,rng,(x,24.59,.38),.49,'leaf4',False,compact=True)
    x,y=d['greens']['TL-L04'].centroid.coords[0]
    for i in range(64):
        t=tau*i/64
        _leaf_mass(rot,rng,(x+7.36*cos(t),y+7.36*sin(t),.45),.54,'leaf4',False,compact=True)
    sq.place();north.place()
    # Head-on street view has a wide opening in the two lines of trees at the gate.
    limits=C['street'];lo,hi=limits['edgesU']
    for j,u in enumerate((lo+3.4,hi-3.4)):
        for i in range(-10,12):
            v=i*8.8+rng.uniform(-1.15,1.15)
            if abs(v)<(14 if j==0 else 25):continue
            put(u+limits['slope']*v+rng.uniform(-.95,.95),v,.94,abs(v)<47,.032)
    # Restrict supporting trees to the campus edge and verges visible in the aerial view.
    mask=unary_union([d['libraryPlaza'].buffer(3),local(d,box(98,144,210,181)),d['built'].buffer(3.33,quad_segs=3),d['field'].buffer(1.5),
        d['stand'].buffer(1.4),d['routes'].buffer(.95),d['paving'].buffer(1.2),
        local(d,box(-22,-25,98,41)),local(d,box(23,-78,66,-47)),
        local(d,box(16,-128,68,-80)),local(d,box(95,-32,118,32))])
    outer=d['site'].buffer(-1.69)
    bands=unary_union([outer.difference(outer.buffer(-14.5)),d['built'].buffer(10.8),
        d['stand'].buffer(11),d['routes'].buffer(8.8)])
    area=outer.intersection(bands).difference(mask)
    prepare(area)
    step=params['backgroundSpacing']
    sites=[pos[:2] for _,pos,_,_ in m.instances]
    xa,ya,xb,yb=area.bounds
    for x in np.arange(xa,xb,step):
        for y in np.arange(ya,yb,step):
            u,v=map(float,(x+rng.uniform(-2.1,2.1),y+rng.uniform(-2.1,2.1)))
            if not area.contains(Point(u,v)):continue
            if any((u-i)**2+(v-j)**2<5.9**2 for i,j in sites):continue
            sites.append((u,v))
            emit(u,v,params['backgroundScale']*rng.uniform(.81,1.1),False,False,-.055)
    # Framing trees outside the platform. Avoid the CAD footprint and plaza.
    import fureng
    lib=fureng.config()
    for x,y,k in [(19,10.6,.78),(25.2,10.7,.9),(33.5,11.5,1.08),(42.6,11.8,1.13),(48.8,3.8,.94),(48.8,-4.8,.91),(48.8,-14,.89)]:
        u,v=uvpoint(d, fureng.uv_point(lib,(x,y,0))[:2])
        pt=Point(u,v)
        if not outer.covers(pt) or d['built'].distance(pt)<3.45 or any((u-i)**2+(v-j)**2<4.65**2 for i,j in sites):continue
        sites.append((u,v))
        emit(u,v,k,True,False,-.055)
    m.stats.update(palms=len(params['palms']),tree_locations='影像分区内程序化示意')
