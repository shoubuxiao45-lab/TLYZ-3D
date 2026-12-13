import * as T from 'three';

// C-level window/sill batches retain complete source geometry. Only the currently
// visible index ranges are compacted. The ownership table follows the same order.
export function distanceLod(mesh,assets) {
  const g=mesh.geometry,mat=mesh.material.name;
  if(!g.index || !/^(stone|glass|glass2)$/.test(mat))return;
  const intervals=mesh.userData.intervals;
  let from=0,hasLod=false;
  const chunks=intervals.map(([lastFace,id])=>{
    const a=assets.get(id);
    const range={from,to:lastFace*3,id,visible:true};
    if(a?.level==='C' && a.bounds) {
      hasLod=true;
      const [x,y,X,Y]=a.bounds;
      range.box=new T.Box3(new T.Vector3(x,0,-Y),new T.Vector3(X,(a.position?.[2]||12)*2,-y));
    }
    from=lastFace*3;
    return range;
  });
  if(!hasLod)return;
  const raw=g.index.array.slice();
  const distance=mat==='stone'?460:730;
  g.index.setUsage(T.DynamicDrawUsage);
  return eye=>{
    let dirty=false;
    for(const part of chunks) {
      if(!part.box)continue;
      const visible=part.box.distanceToPoint(eye)<distance*(part.visible?1.06:1);
      if(visible!==part.visible){part.visible=visible;dirty=true;}
    }
    if(!dirty)return false;
    const updated=[];
    let count=0;
    for(const part of chunks) {
      if(!part.visible)continue;
      g.index.array.set(raw.subarray(part.from,part.to),count);
      count+=part.to-part.from;
      updated.push([count/3,part.id]);
    }
    mesh.userData.intervals=updated;
    g.index.needsUpdate=true;
    g.setDrawRange(0,count);
    return true;
  };
}
