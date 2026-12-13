"""Small mesh kernel. Local (east, north, up), metre. Angles in radians."""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import json, math, os
import numpy as np
from math import sin, cos, pi, sqrt
from shapely import Polygon, MultiPolygon, GeometryCollection, LineString, Point, orient_polygons
from shapely.ops import unary_union
from shapely.affinity import affine_transform
import mapbox_earcut as earcut

ROOT = Path(__file__).resolve().parents[1]
def read(p): return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def save(p,d):
    path=ROOT/p
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def pieces(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>0.00001:yield orient_polygons(g)
    elif hasattr(g,'geoms'):
        for sub in g.geoms:yield from pieces(sub)
def pose(poly,xy,theta):
    c,s=cos(theta),sin(theta)
    return affine_transform(poly,[c,-s,s,c,*xy])
def triangles(poly):
    rings = [np.asarray(r.coords[:-1],dtype='f8') for r in [poly.exterior,*poly.interiors]]
    xyz = np.vstack(rings)
    ends=np.cumsum(list(map(len,rings)),dtype='u4')
    indices=earcut.triangulate_float64(xyz,ends).reshape(-1,3)
    return xyz, indices

class Part:
    def __init__(self,key):
        self.key=key
        self.g=defaultdict(lambda: [[],[]])
        self.base=(0,0,0)
        self.a=0
    def place(self,xy=(0,0),theta=0,z=0):
        self.base=(*xy,z)
        self.a=theta
        return self
    def mesh(self,vertices,faces,mat):
        if len(vertices)<3:return
        vs,fs=self.g[mat]
        offset=len(vs)
        x,y,z=self.base
        if self.a or x or y or z:
            c,s=cos(self.a),sin(self.a)
            vs.extend((x+c*vx-s*vy,y+s*vx+c*vy,z+vz) for vx,vy,vz in vertices)
        else:vs.extend(vertices)
        for f in faces:
            a=f[0]+offset
            for j in range(1,len(f)-1):
                fs.append((a,offset+f[j],offset+f[j+1]))
    def box(self,center,size,mat,angle=0):
        x,y,z=center
        dx,dy,dz=[i*.5 for i in size]
        if min(dx,dy,dz)<=0:return
        c,s=cos(angle),sin(angle)
        self.mesh([(x+c*u-s*v,y+s*u+c*v,z+w) for w in (-dz,dz) for u,v in ((-dx,-dy),(dx,-dy),(dx,dy),(-dx,dy))],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def beam(self,p1,p2,r,mat,n=8,r2=None):
        x,y,z=p1;X,Y,Z=p2
        dx,dy,dz=X-x,Y-y,Z-z
        h=sqrt(dx*dx+dy*dy+dz*dz)
        if h<.0001:return
        q=math.hypot(dx,dy)
        ax,ay=(-dy/q,dx/q) if q>1e-8 else (1,0)
        bx,by,bz=-dz*ay/h,dz*ax/h,(dx*ay-dy*ax)/h
        vs=[];fs=[]
        for i in range(n):
            a=2*pi*i/n
            c,s=cos(a),sin(a)
            u,v,w=ax*c+bx*s,ay*c+by*s,bz*s
            rr=r2 if r2!=None else r
            vs.extend([(x+r*u,y+r*v,z+r*w),(X+rr*u,Y+rr*v,Z+rr*w)])
            j=2*i;k=(j+2)%(2*n)
            fs.append((j,k,k+1,j+1))
        fs.extend([tuple(range(2*n-2,-1,-2)),tuple(range(1,2*n,2))])
        self.mesh(vs,fs,mat)
    def cylinder(self,center,r,h,mat,n=16):
        x,y,z=center
        self.beam((x,y,z-h*.5),(x,y,z+h*.5),r,mat,n)
    def slab(self,geom,bottom,top,mat,side=None):
        """Closed extrusion with holes. Zero thickness produces an upward face."""
        for p in pieces(geom):
            xy,ind=triangles(p)
            n=len(xy)
            vs=[(x,y,top) for x,y in xy]
            fs=ind.astype(int).tolist()
            if bottom<top:
                vs+=[(x,y,bottom) for x,y in xy]
                fs.extend((ind[:,::-1]+n).tolist())
                edge=[];k=0
                for ring in [p.exterior,*p.interiors]:
                    length=len(ring.coords)-1
                    for i in range(k,k+length):
                        j=k if i==k+length-1 else i+1
                        edge.append((n+i,n+j,j,i))
                    k+=length
                if side and side!=mat:self.mesh(vs,edge,side)
                else:fs+=edge
            self.mesh(vs,fs,mat)
    def line(self,points,w,z,mat):
        if len(points)>1:
            self.slab(LineString(points).buffer(w*.5,cap_style=2,join_style=2),z,z,mat)
    def text(self,txt,center,height,mat,vertical=False):
        x,y,z=center
        for i,ch in enumerate(txt):
            if ch.isspace():continue
            dx=(i-(len(txt)-1)/2)*height*1.16
            for p in pieces(glyph(ch)):
                xy,idx=triangles(p)
                vertices=[(x+u*height+(0 if vertical else dx),y,z+v*height-(dx if vertical else 0)) for u,v in xy]
                self.mesh(vertices,idx.tolist(),mat)
                self.mesh([(u,v+.05,w) for u,v,w in vertices],idx[:,::-1].tolist(),mat)
                for ring in [p.exterior,*p.interiors]:
                    edges=[(x+u*height+(0 if vertical else dx),y,z+v*height-(dx if vertical else 0)) for u,v in ring.coords]
                    for a,b in zip(edges,edges[1:]):
                        self.mesh([a,b,(b[0],y+.05,b[2]),(a[0],y+.05,a[2])],[(3,2,1,0)],mat)
    def bounds(self):
        vs=np.vstack([np.asarray(a,dtype=float) for a,b in self.g.values() if len(a)])
        return [vs.min(0).round(5).tolist(),vs.max(0).round(5).tolist()]

@lru_cache(None)
def glyph(ch):
    # Build vector contours once. Rebuilds can use the portable outline cache.
    from fontTools.pens.basePen import BasePen
    from fontTools.ttLib import TTFont
    import shapely
    path=ROOT/'assets/architecture'/('u%x.wkt'%ord(ch))
    if path.exists():return shapely.from_wkt(path.read_text())
    font_path=os.environ.get('AHU_FONT','C:/Windows/Fonts/simkai.ttf')
    font=TTFont(font_path,fontNumber=0)
    class Pen(BasePen):
        def __init__(self,gs):super().__init__(gs);self.paths=[]
        def _moveTo(self,p):self.paths.append([p])
        def _lineTo(self,p):self.paths[-1].append(p)
        def _qCurveToOne(self,b,c):
            a=self.paths[-1][-1]
            for t in (.25,.5,.75,1):
                self._lineTo(tuple((1-t)**2*a[k]+2*t*(1-t)*b[k]+t*t*c[k] for k in (0,1)))
    gs=font.getGlyphSet()
    pen=Pen(gs);gs[font.getBestCmap()[ord(ch)]].draw(pen)
    result=Polygon()
    for ring in pen.paths:
        if len(ring)>=3:result=result.symmetric_difference(Polygon(ring).buffer(0))
    x,y,X,Y=result.bounds
    scale=1/max(X-x,Y-y)
    result=affine_transform(result,[scale,0,0,scale,-(x+X)*.5*scale,-(y+Y)*.5*scale]).simplify(.0009)
    path.write_text(shapely.to_wkt(result),encoding='ascii')
    return result

class Model:
    def __init__(self):
        self.parts={};self.instances=[];self.assets=[];self.stats={}
    def part(self,key):
        if key not in self.parts:self.parts[key]=Part(key)
        return self.parts[key]
    def instance(self,key,position,angle=0,scale=1):
        self.instances.append((key,position,angle,scale))

