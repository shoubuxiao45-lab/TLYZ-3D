import * as T from 'three';
import { mergeGeometries } from './vendor/utils/BufferGeometryUtils.js';
import { Reflector } from './vendor/objects/Reflector.js';
import { WalkMap } from './navigation.js';
import { contactMap } from './contact.js';
import { distanceLod } from './lod.js';

export const world = xyz => new T.Vector3(xyz[0], xyz[2] || 0, -xyz[1]);
export const project = v => [v.x,-v.z,v.y];

import {finishes} from './day.js';
// Transform the real horizontal water boundary to the reflector's local XY plane.
function makeWater(g) {
  g.computeBoundingBox();
  const y=g.boundingBox.max.y+.008;
  const geometry=g.clone().translate(0,-y,0).rotateX(Math.PI/2);
  const plane = new Reflector(geometry,{
    textureWidth:1280,textureHeight:832,multisample:0,clipBias:.002,
    color:0x295955,
    shader:{
      name:'Shallow water',
      uniforms:{...Reflector.ReflectorShader.uniforms,time:{ value:0 }},
      vertexShader:`
        uniform mat4 textureMatrix;
        varying vec4 uvMirror;
        varying vec3 worldPos;
        void main(){
          worldPos=(modelMatrix * vec4(position,1.)).xyz;
          uvMirror=textureMatrix*vec4(position,1.);
          gl_Position=projectionMatrix * viewMatrix * vec4(worldPos,1.);
        }
      `,
      fragmentShader:`
        uniform sampler2D tDiffuse;
        uniform vec3 color;
        uniform float time;
        varying vec4 uvMirror;
        varying vec3 worldPos;
        void main(){
          vec2 p=worldPos.xz;
          vec2 uv=uvMirror.xy/uvMirror.w;
          float wave=sin(dot(p,vec2(2.3,4.9))+time*1.1+cos(p.x*3.)) + sin(dot(p,vec2(3.,-3.6))+time*1.21+sin(p.y*2.48)) + .5*sin(dot(p,vec2(8.7,14.))+time*1.71+sin(p.x*4.));
          uv.y += .0028*wave+.0007*sin(p.y*18.+p.x*4.2+time);
          uv.x += .0011*cos(p.y*7.3+p.x*5.2+time*.78);
          vec3 r=texture2D(tDiffuse,uv).rgb;
          float k=pow(1.-max(.0, normalize(cameraPosition-worldPos).y),2.);
          gl_FragColor=vec4(mix(color+vec3(.003,.006,.006)*wave,r,.23+.58*k),1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }
      `
    }
  });
  plane.rotation.x=-Math.PI/2;
  plane.position.y=y;
  plane.updateMatrix();
  return plane;
}

function objectId(node, ids) {
  while(node) {
    const s=node.name.split('__')[0];
    if (s==='FURENGPLAZA' && ids.has('TL015')) return 'TL015';
    if (ids.has(s) || s==='VEG') return s;
    node=node.parent;
  }
}

function flatMesh(node) {
  const mesh=new T.Mesh(node.geometry,node.material);
  mesh.matrixAutoUpdate=false;
  mesh.matrix.copy(node.matrixWorld);
  mesh.castShadow=true;
  mesh.receiveShadow=true;
  return mesh;
}

// Generate draw batches without changing the GLB. Each face interval maps back to its owner.
// Plant meshes share geometry. Instancing keeps the number of calls independent of tree count.
export function compileCampus(raw, cfg, sky, anisotropy) {
  raw.updateMatrixWorld(true);
  const holder=new T.Group(), batches=new T.Group(), solo=new T.Group();
  holder.add(batches,solo);
  const assets=new Map(cfg.assets.map(a=>[a.id,a]));
  const waterBounds=[],waterParts=[], refs=new Map(), statics=new Map(), flora=new Map();
  const originalGeom=new Set(), originalMat=new Set(), rawMaps=new Set(), extraGeom=new Set(), instances=[];
  const walkMap=new WalkMap(cfg.assets);
  const lod=[];
  const pickables=[],isolatedPickables=[];
  const ice=new T.MeshStandardMaterial({color:0xe7e8e4,roughness:.9,metalness:0,side:T.DoubleSide});
  const groundIce=ice.clone(); groundIce.color.set(0xc7cbc6);
  function batch(mesh, plant=false, ownId=null) {
    mesh.updateMatrix();
    mesh.matrixAutoUpdate=false;
    mesh.castShadow=true;
    mesh.receiveShadow=true;
    mesh.userData.plant=plant;
    mesh.userData.owner=ownId;
    mesh.userData.nativeMat=mesh.material;
    batches.add(mesh);
    if (!plant) pickables.push(mesh);
  }
  raw.traverse(node=>{
    if (!node.isMesh) return;
    const id=objectId(node,assets);
    const g=node.geometry,m=node.material;
    originalGeom.add(g); originalMat.add(m);
    for (const prop of Object.values(m)) if (prop && prop.isTexture) rawMaps.add(prop);
    if (id && id!=='VEG') {
      if (!refs.has(id)) refs.set(id,[]);
      refs.get(id).push(node);
    }
    if (id==='VEG') {
      const key=g.uuid+'_'+m.uuid;
      if (!flora.has(key)) flora.set(key,[]);
      flora.get(key).push(node);
      if (/bark|trunk/i.test(m.name)) {
        const [x,,z]=new T.Vector3().setFromMatrixPosition(node.matrixWorld).toArray();
        walkMap.trunk(x,z);
      }
    } else {
      const group=assets.get(id);
      // Separate the north campus batches. These are completely outside many
      // ground-level views and can now be rejected without touching shared geometry.
      const tile=id==='TL015'?'library':group?.level==='C' && group.bounds ? [Math.floor(group.position[0]/315),Math.floor(group.position[1]/315)].join(':'):'';
      const key=[m.uuid,tile,Boolean(g.index),Object.keys(g.attributes).sort().join(',')].join('|');
      if (!statics.has(key)) statics.set(key,[]);
      statics.get(key).push({node,id});
    }
  });
  // Reuse the existing lower-density tree prototypes for distant T trees on
  // foot. Keep the original transform and switch trunk + all leaf batches
  // together. Never reduce the authored detail of orbit views or film shots.
  const treeKey=n=>n.name.split('__')[1]+'/'+n.material.name;
  const variants=new Map([...flora.values()].map(group=>[treeKey(group[0]),group]));
  for(const originals of flora.values()) {
    const key=treeKey(originals[0]);
    const swap=/^T\d+\//.test(key) && variants.has('F'+key.slice(1));
    const aliases=/^F\d+\//.test(key) && variants.get('T'+key.slice(1));
    const group=aliases?originals.concat(aliases):originals;
    const m=new T.InstancedMesh(group[0].geometry, group[0].material,group.length);
    group.forEach((node,i)=>m.setMatrixAt(i,node.matrixWorld));
    // Cache the original matrices and bounds. A camera turn only repacks visible instances.
    m.computeBoundingSphere();
    m.userData.original=m.instanceMatrix.array.slice();
    m.instanceMatrix.setUsage(T.DynamicDrawUsage);
    m.userData.switchFrom=swap?0:aliases?originals.length:group.length;
    m.userData.useLow=Boolean(aliases);
    m.userData.far=new Uint8Array(group.length);
    m.userData.bounds=group.map(({matrixWorld:M})=>{
      const g=m.geometry;
      if(!g.boundingSphere)g.computeBoundingSphere();
      return g.boundingSphere.clone().applyMatrix4(M);
    });
    instances.push(m); batch(m,true);
  }
  const clip=new T.Frustum(),vp=new T.Matrix4();
  function cull(cam,shadows,walk=false){
    if(!instances.length || isolated || white)return;
    const all=shadows || mirror?.visible;
    cam.updateMatrixWorld();
    clip.setFromProjectionMatrix(vp.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse));
    for(const {mesh,box} of north){
      mesh.visible=all || clip.intersectsBox(box);
    }
    for(const m of instances){
      const {original,bounds,switchFrom,useLow,far}=m.userData;
      if(all && m.count===bounds.length && switchFrom===bounds.length)continue;
      const scale=Math.max(1,cam.projectionMatrix.elements[5]/1.67);
      let count=0,changed=false;
      const dst=m.instanceMatrix.array;
      for(let i=0;i<bounds.length;i++){
        if(i>=switchFrom){
          const dx=cam.position.x-original[i*16+12], dz=cam.position.z-original[i*16+14];
          const cutoff=scale*(far[i]?58:69);
          far[i]=+(walk && dx*dx+dz*dz>cutoff*cutoff);
          if(Boolean(far[i])!==useLow)continue;
        }
        if(!all && !clip.intersectsSphere(bounds[i]))continue;
        const a=16*count++,b=i*16;
        if(dst[a+12]===original[b+12] && dst[a+14]===original[b+14] && dst[a+13]===original[b+13])continue;
        changed=true;
        for(let j=0;j<16;j++)dst[a+j]=original[b+j];
      }
      m.count=count;
      if(changed)m.instanceMatrix.needsUpdate=true;
    }
  }
  const north=[];
  let mirror=null;
  for(const group of statics.values()) {
    const mat=group[0].node.material;
    const intervals=[];
    let faceCount=0;
    const geos=group.map(({node,id})=>{
      const g=node.geometry.clone().applyMatrix4(node.matrixWorld);
      faceCount+=(g.index||g.attributes.position).count/3;
      intervals.push([faceCount,id]);
      return g;
    });
    const g=geos.length===1?geos[0]:mergeGeometries(geos);
    if (!g) throw Error('无法合并材质 '+mat.name);
    if(geos.length>1) geos.forEach(o=>o.dispose());
    extraGeom.add(g);
    const mesh=new T.Mesh(g,mat);
    if(group[0].id==='TL015'){
      g.computeBoundingBox();
      north.push({mesh,box:g.boundingBox});
    }
    mesh.userData.intervals=intervals;
    batch(mesh);
    const pass=distanceLod(mesh,assets);
    if(pass)lod.push(pass);
    walkMap.addStatic(g,/^water([_.]|$)/i.test(mat.name));
    if (/^water([_.]|$)/i.test(mat.name) && !mirror) {
      for (const geom of geos){
        geom.computeBoundingBox();
        waterBounds.push(geom.boundingBox.clone());
      }
      mirror=makeWater(g);
      batches.add(mirror);
      waterParts.push(mesh);
    }
  }
  const atlas=contactMap(cfg,walkMap,originalMat);
  finishes(originalMat,sky,anisotropy);
  let isolated=null,white=false;
  let isoGround=null;
  function recolor(mesh){
    const std=mesh.userData.nativeMat;
    if(!std)return;
    mesh.material=white ? (/asphalt|grass|road|ground|soil|water/i.test(std.name)?groundIce:ice) : std;
    mesh.visible=!white || !mesh.userData.plant;
  }
  function clay(enable) {
    white=Boolean(enable);
    batches.children.forEach(recolor);
    solo.children.forEach(recolor);
    if(mirror)mirror.visible=false;
  }
  function isolate(id) {
    if(id && !refs.has(id))return false;
    isolated=id;
    atlas.amount.value=id?0:1;
    if(id==='AVENUE'){
      isolated=null;atlas.amount.value=1;
      return true;
    }
    solo.clear(); isolatedPickables.length=0;
    batches.visible=!id;
    if(!id)return true;
    const bb=new T.Box3();
    for(const node of refs.get(id)) {
      const mesh=flatMesh(node);
      mesh.userData.owner=id;
      mesh.userData.nativeMat=mesh.material;
      bb.expandByObject(mesh);
      recolor(mesh); solo.add(mesh); isolatedPickables.push(mesh);
    }
    const center=bb.getCenter(new T.Vector3());
    if(!isoGround){
      const g=new T.PlaneGeometry(1,1).rotateX(-Math.PI/2);
      const m=new T.MeshStandardMaterial({color:0xb5c3bc,roughness:.95});
      extraGeom.add(g); originalMat.add(m);
      isoGround=new T.Mesh(g,m); isoGround.receiveShadow=true;
    }
    const length=Math.max(30,bb.getSize(new T.Vector3()).length()*3.5);
    isoGround.scale.setScalar(length);
    isoGround.position.set(center.x,bb.min.y-.03,center.z);
    solo.add(isoGround);
    return true;
  }
  function pick(ray) {
    const hits=ray.intersectObjects(isolated?isolatedPickables:pickables,false);
    if(!hits.length)return;
    const hit=hits[0],user=hit.object.userData;
    if(user.owner)return assets.get(user.owner);
    return assets.get(user.intervals?.find(pair=>pair[0]>hit.faceIndex)?.[1]);
  }
  function updateWater(eye,elapsed,walking=false) {
    if (!mirror || isolated)return;
    if (!mirror.geometry.boundingSphere)mirror.geometry.computeBoundingSphere();
    const d=mirror.geometry.boundingSphere;
    const close=waterBounds.some(b=>b.distanceToPoint(eye)<(walking?13:72));
    mirror.visible=Boolean(!white && close);
    for(const m of waterParts)m.visible=!mirror.visible;
    if(mirror.visible)mirror.material.uniforms.time.value=elapsed;
  }
  const canWalk=(x,z)=>walkMap.clearAt(x,z);
  function dispose(){
    mirror?.dispose(); mirror?.geometry.dispose();
    atlas.tex.dispose();
    for(const set of [instances,originalGeom,extraGeom,originalMat,rawMaps]) for (const item of set) item.dispose();
    ice.dispose();groundIce.dispose();
    holder.clear();
  }
  function updateLod(eye) {
    let dirty=false;
    if(!isolated)for(const pass of lod)if(pass(eye))dirty=true;
    return dirty;
  }
  return {holder,assets,clay,isolate,pick,cull,updateWater,canWalk,dispose,updateLod,
    hasId:id=>refs.has(id),stats:{nodes:raw.children.length,instances:instances.length,batches:batches.children.length}};
}
