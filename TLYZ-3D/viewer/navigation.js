// Local metre coordinates. The walking capsule is tested against actual mapped
// building footprints, a horizontal slice through solid props, and water faces.
function segmentGapSquared(x,y,ax,ay,bx,by){
  const dx=bx-ax,dy=by-ay;
  const u=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy || 1)));
  return (x-ax-dx*u)**2+(y-ay-dy*u)**2;
}

export function inPolygon(x,y,poly,r=0) {
  let inside=false;
  for(let i=0,j=poly.length-1;i<poly.length;j=i++){
    const [ax,ay]=poly[i],[bx,by]=poly[j];
    if(segmentGapSquared(x,y,ax,ay,bx,by)<r*r)return true;
    if((ay>y)!==(by>y) && x<(bx-ax)*(y-ay)/(by-ay)+ax)inside=!inside;
  }
  return inside;
}
export class WalkMap {
  constructor(assets){
    this.blocks=assets.filter(a=>(a.bounds || a.polygon) && !a.walkable);
    this.grid=new Map();
    this.water=assets.flatMap(a=>a.noWalk||[]);
    this.r=.31;
  }
  static key(x,y) {return Math.floor(x/6)+':'+Math.floor(y/6);}
  wall(a,b,r=this.r) {
    const edge=[...a,...b,r*r];
    const [x,y]=a,[xx,yy]=b;
    for(let i=Math.floor((Math.min(x,xx)-r)/6);i<=Math.floor((Math.max(x,xx)+r)/6);i++){
      for(let j=Math.floor((Math.min(y,yy)-r)/6);j<=Math.floor((Math.max(y,yy)+r)/6);j++){
        const k=i+':'+j;
        if(!this.grid.has(k))this.grid.set(k,[]);
        this.grid.get(k).push(edge);
      }
    }
  }
  trunk(x,z){
    this.wall([x,-z],[x,-z],.49);
  }
  addStatic(g,isWater=false) {
    const pos=g.attributes.position;
    const ix=g.index?.array;
    const n=ix?ix.length:pos.count;
    const height=1.11;
    for(let i=0;i<n;i+=3){
      const a=ix?ix[i]:i,b=ix?ix[i+1]:i+1,c=ix?ix[i+2]:i+2;
      const ay=pos.getY(a),by=pos.getY(b),cy=pos.getY(c);
      if(isWater){
        if(Math.abs(ay-by)+Math.abs(by-cy)<.02) this.water.push([a,b,c].map(j=>[pos.getX(j),-pos.getZ(j)]));
        continue;
      }
      if(Math.min(ay,by,cy)>height||Math.max(ay,by,cy)<=height)continue;
      // The horizontal cut leaves archways open but blocks columns and walls.
      const edge=[];
      function clip(u,v,h,k){
        if((h>height)===(k>height))return;
        const t=(height-h)/(k-h);
        edge.push([pos.getX(u)*(1-t)+pos.getX(v)*t,-pos.getZ(u)*(1-t)-pos.getZ(v)*t]);
      }
      clip(a,b,ay,by);clip(b,c,by,cy);clip(c,a,cy,ay);
      if(edge.length===2)this.wall(edge[0],edge[1]);
    }
  }
  clearAt(x,z){
    const r=this.r,y=-z;
    for(const a of this.blocks){
      const b=a.bounds;
      if(b && (x<b[0]-r || x>b[2]+r || y<b[1]-r || y>b[3]+r))continue;
      if(!a.polygon || inPolygon(x,y,a.polygon,r))return false;
    }
    const walls=this.grid.get(WalkMap.key(x,y));
    if(walls)for(const [ax,ay,bx,by,r2] of walls){
      if(segmentGapSquared(x,y,ax,ay,bx,by)<r2)return false;
    }
    for(const triangle of this.water)if(inPolygon(x,y,triangle,.1))return false;
    return true;
  }
}
