"""Portable indexed glTF 2.0, Y up. Textures and shared prototypes embedded."""
from geometry import *
from PIL import Image
import struct,hashlib,os

palette=read('assets/materials/palette.json')
def textures():
    root=ROOT/'assets/textures'
    from leaf_shader import generate
    generate(root)
    rng=np.random.default_rng(741)
    size=1024
    y,x=np.mgrid[0:size,0:size]
    def noise(n):
        a=rng.normal(0,1,(n,n))
        q=np.arange(size)*n/size
        i=q.astype(int);j=(i+1)%n
        f=q-i;f=f*f*(3-2*f)
        z=a[:,i]*(1-f)+a[:,j]*f
        return z[i]*(1-f[:,None])+z[j]*f[:,None]
    def grid(dx,dy,stagger):
        return (((x+stagger*(y//dy))%dx<1)|(y%dy<1))*1.
    for key in sorted({v[3] for v in palette.values() if len(v)>3}):
        n1,n2,n3,fine=noise(7),noise(29),noise(130),noise(size)
        tint=0
        if key=='grass':
            a=4*n1+6*n2+11*n3+21*fine;tint=7*n2
        if key=='leaves':a=9*n1+21*n2+22*n3+13*fine;tint=11*n2
        if key=='plaster':a=3*n1+2*n2+3*n3+5*fine
        if key=='tile':a=2*n1+2.5*n2+2.5*fine-29*grid(128,64,0)
        if key=='yzbrick':
            # Running bond, eight 256 mm bricks per tile and 32 courses per tile.
            q=(x+64*(y//32))%1024
            mortar=((y%32<3)|(q%128<3))
            shade=rng.normal(0,7,(32,8))[y//32,q//128]
            a=3*n1+4*n2+4*n3+5*fine+shade-56*mortar
        if key=='wood':a=6*n1+4*n2+9*noise(140)[y//8,x]+6*fine
        if key=='asphalt':a=4*n1+5*n2+6*n3+14*fine
        if key=='pavers':a=2*n1+3*n2+4*n3+6*fine-61*grid(128,64,64)-12*grid(128,64,64).take(np.arange(size)-1,axis=0)+rng.normal(0,5.5,(16,8))[y//64,(x+64*(y//64))%1024//128]
        if key=='stone':a=3*n1+4*n2+5*n3+11*fine
        a=a.astype(float)
        height=a*(.005 if key!='leaves' else .009)
        u=np.roll(height,1,1)-np.roll(height,-1,1)
        v=np.roll(height,1,0)-np.roll(height,-1,0)
        norm=np.stack((u,v,np.ones_like(u)),axis=-1)
        norm=norm/np.linalg.norm(norm,axis=-1,keepdims=True)*127+128
        rgb=np.stack((237+a+tint,237+a,237+a-tint),axis=-1)
        orm=np.stack((np.minimum(255,249+a*.34),240+a*.45,np.zeros_like(a)),axis=-1)
        for suffix,arr in [('color',rgb),('normal',norm),('orm',orm)]:
            Image.fromarray(arr.clip(0,255).astype('u1')).save(root/(key+'_'+suffix+'.jpg'),quality=90,subsampling=0)

def linear(hexcode):
    rgb=bytes.fromhex(hexcode.lstrip('#'))
    return [round(((v/255+.055)/1.055)**2.4,5) if v>10 else v/3294.6 for v in rgb]+[1.]
def axis(v):
    return np.stack((v[...,0],v[...,2],-v[...,1]),axis=-1).astype('<f4')

class Writer:
    def __init__(self):
        self.buf=bytearray()
        self.mat={};self.tex={};self.counts={};self.problem=[]
        self.d={'asset':{'version':'2.0','generator':'TLYZ Tongling / procedural campus','copyright':'Geodata © OpenStreetMap contributors, ODbL 1.0 · https://www.openstreetmap.org/copyright · Overture Maps Foundation · Shi et al. 2023 (CC BY 4.0) · Contains modified Copernicus Sentinel data 2026'},
                'scene':0,'scenes':[{'name':'Tongling','nodes':[]}],'nodes':[],'meshes':[],'buffers':[],'bufferViews':[],'accessors':[],'materials':[]}
    def add(self,key,item):
        ls=self.d.setdefault(key,[]);ls.append(item);return len(ls)-1
    def view(self,data):
        v=self.add('bufferViews',dict(buffer=0,byteOffset=len(self.buf),byteLength=len(data)))
        self.buf.extend(data);self.buf.extend(b'\0'*(-len(self.buf)%4))
        return v
    def acc(self,arr,pos=False):
        data=dict(bufferView=self.view(np.ascontiguousarray(arr).tobytes()),componentType=5126 if arr.dtype.kind=='f' else 5125,
                  count=len(arr),type='SCALAR' if arr.ndim==1 else 'VEC%d'%arr.shape[1])
        self.d['bufferViews'][data['bufferView']]['target']=34963 if arr.ndim==1 else 34962
        if pos:
            data.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
        return self.add('accessors',data)
    def texture(self,name):
        if name not in self.tex:
            ext='.png' if name=='twigs' else '.jpg'
            blob=(ROOT/'assets/textures'/(name+ext)).read_bytes()
            src=self.add('images',dict(bufferView=self.view(blob),mimeType='image/png' if ext=='.png' else 'image/jpeg',name=name))
            self.tex[name]=self.add('textures',dict(source=src))
        return {'index':self.tex[name]}
    def material(self,m):
        if m in self.mat:return self.mat[m]
        color,rough,metal,*extra=palette.get(m,[m,.75,0])
        pbr=dict(baseColorFactor=linear(color),metallicFactor=metal,roughnessFactor=rough)
        d=dict(name=m,pbrMetallicRoughness=pbr,doubleSided=m in ('water','glass','glass2','canopy') or m.startswith('leaf'))
        if extra:
            k=extra[0]
            if not m.startswith('twig') or k+'_color' in self.tex:
                pbr.update(baseColorTexture=self.texture(k+'_color'))
            pbr.update(metallicRoughnessTexture=self.texture(k+'_orm'))
            d.update(normalTexture={**self.texture(k+'_normal'),'scale':.65},occlusionTexture=self.texture(k+'_orm'))
        if m.startswith('twig'):
            d.update(alphaMode='MASK',alphaCutoff=.49,doubleSided=True)
            pbr.update(baseColorTexture=self.texture('twigs'))
        self.mat[m]=self.add('materials',d)
        return self.mat[m]
    def primitive(self,name,points,faces,m):
        xyz=np.array(points,dtype='f4')
        tri=xyz[np.array(faces,dtype='i4')]
        cr=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        areas=np.linalg.norm(cr,axis=1)
        mask=areas>1e-8
        if not mask.all():self.problem.append([name,int((~mask).sum())])
        if not mask.any():return
        p=tri[mask].reshape(-1,3)
        n=np.repeat((cr[mask]/areas[mask,None]),3,axis=0)
        if not np.isfinite(p).all():raise ValueError(name)
        uvscale=palette.get(m,[0]*5)[-1] if len(palette.get(m,[]))>3 else None
        data=[p,n]
        if uvscale:
            d=np.argmax(np.abs(n),axis=1)
            uv=np.stack((np.where(d==0,p[:,1],p[:,0]),-np.where(d==2,p[:,1],p[:,2])),axis=-1)/uvscale
            data.append(uv)
        # Exact binary vertex deduplication leaves hard edges intact.
        a=np.ascontiguousarray(np.hstack(data),dtype='<f4')
        b=a.view(np.dtype((np.void,a.dtype.itemsize*a.shape[1]))).reshape(-1)
        _,ids,idx=np.unique(b,return_index=True,return_inverse=True)
        at=dict(POSITION=self.acc(axis(p[ids]),True),NORMAL=self.acc(axis(n[ids])))
        if uvscale:
            at['TEXCOORD_0']=self.acc(uv[ids].astype('<f4'))
            # UVs come from the dominant planar projection. Build its exact local basis.
            unit=np.eye(3,dtype='f4')
            ux=unit[np.where(d[ids]==0,1,0)]
            vx=-unit[np.where(d[ids]==2,1,2)]
            tn=np.cross(n[ids],vx)
            tn/=np.linalg.norm(tn,axis=1,keepdims=True)
            tn*=np.where((tn*ux).sum(1,keepdims=True)<0,-1.,1.)
            w=np.where((np.cross(n[ids],tn)*vx).sum(1)<0,-1.,1.)
            at['TANGENT']=self.acc(np.column_stack((axis(tn),w)).astype('<f4'))
        # Eliminate exactly duplicated faces (e.g. adjoining shared post modules).
        # The hard-edge vertex ID also encodes the normal, UV and tangent.
        ix=idx.reshape(-1,3)
        _,keep=np.unique(np.sort(ix,axis=1),return_index=True,axis=0)
        idx=ix[np.sort(keep)]
        if not hasattr(self,'repeated'):self.repeated=0
        self.repeated+=len(ix)-len(idx)
        prim=dict(attributes=at,indices=self.acc(idx.ravel().astype('<u4')),material=self.material(m))
        index=self.add('meshes',dict(name=name,primitives=[prim]))
        self.counts[index]=len(idx)
        return index
    def node(self,key,ix,**xf):
        self.d['scenes'][0]['nodes'].append(self.add('nodes',dict(name=key,mesh=ix,**xf)))
    def run(self,model,dst,include=None):
        protos={i[0] for i in model.instances}
        groups={}
        for key,part in model.parts.items():
            if include and key not in include:continue
            groups[key]=[]
            for m,(pts,faces) in part.g.items():
                if not faces:continue
                name=key+'__'+m.replace('#','rgb')
                mi=self.primitive(name,pts,faces,m)
                if mi is None:continue
                if key in protos:groups[key].append((name,mi))
                else:self.node(name,mi)
        for i,(key,xyz,a,scale) in enumerate(model.instances):
            if key not in groups:continue
            for name,ix in groups[key]:
                self.node(name+'_%04d'%i,ix,translation=axis(np.array(xyz)).tolist(),rotation=[0,sin(a*.5),0,cos(a*.5)],scale=[scale]*3)
        self.d['buffers']=[dict(byteLength=len(self.buf))]
        info=json.dumps(self.d,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
        info+=b' '*(-len(info)%4)
        with dst.open('wb') as f:
            f.write(struct.pack('<4sIIII',b'glTF',2,28+len(info)+len(self.buf),len(info),0x4E4F534A))
            f.write(info)
            f.write(struct.pack('<I4s',len(self.buf),b'BIN\0'))
            f.write(self.buf)
        return dict(file=dst.name,bytes=dst.stat().st_size,unique_triangles=sum(self.counts.values()),
            triangles=sum(self.counts[n['mesh']] for n in self.d['nodes']),nodes=len(self.d['nodes']),meshes=len(self.counts),
            materials=len(self.mat),textures=len(self.tex),degenerates_removed=sum(n for _,n in self.problem),duplicates_removed=self.repeated)
def export(model,name,include=None):
    dst=ROOT/'export'/name
    tmp=dst.with_suffix('.glb.tmp')
    result=Writer().run(model,tmp,include)
    result['file']=name
    result['sha256']=hashlib.sha256(tmp.read_bytes()).hexdigest()
    os.replace(tmp,dst)
    print(result,flush=True)
    return result
if __name__=='__main__':
    import build_campus
    build_campus.main()

