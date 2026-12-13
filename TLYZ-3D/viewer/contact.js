import * as T from 'three';

// A local ground-occlusion atlas, drawn from exported geometry at load time.
// It supplements the finite-resolution directional shadow near plinths and trunks.
// The atlas is a visual approximation, not a baked irradiance measurement.
export function contactMap(cfg, nav, mats){
  const n=cfg.extent>300?2048:1024;
  const image=document.createElement('canvas');
  image.width=image.height=n;
  const g=image.getContext('2d');
  const [cx,cy]=cfg.center||cfg.target;
  const length=cfg.extent*1.30;
  const s=n/length;
  const X=x=>(x-cx)*s+n/2;
  const Y=y=>(cy-y)*s+n/2;
  g.fillStyle='white';g.fillRect(0,0,n,n);
  // Broad, soft ambient darkening at mapped building footprints.
  g.save();
  g.shadowColor='rgba(0,0,0,.65)';
  g.shadowBlur=3.3*s;
  g.fillStyle='rgba(0,0,0,.53)';
  g.strokeStyle='rgba(0,0,0,.3)';
  g.lineWidth=1.3*s;
  for(const a of nav.blocks){
    if(!a.polygon?.length)continue;
    g.beginPath();g.moveTo(X(a.polygon[0][0]),Y(a.polygon[0][1]));
    for(const p of a.polygon)g.lineTo(X(p[0]),Y(p[1]));
    g.closePath();g.fill();g.stroke();
  }
  g.restore();
  const lines=new Set();
  for(const group of nav.grid.values())for(const edge of group)lines.add(edge);
  const trunks=[];
  g.beginPath();
  for(const [a,b,c,d,r2] of lines) {
    if(r2>.20){trunks.push([a,b]);continue;}
    g.moveTo(X(a),Y(b));g.lineTo(X(c),Y(d));
  }
  g.lineJoin='round';g.lineCap='round';
  for(const [w,alpha] of [[3.4,.07],[1.9,.13],[.84,.27]]){
    g.strokeStyle='rgba(0,0,0,'+alpha+')';
    g.lineWidth=w*s;
    g.stroke();
  }
  for(const [a,b] of trunks){
    const x=X(a),y=Y(b),r=s*4;
    const grad=g.createRadialGradient(x,y,0,x,y,r);
    grad.addColorStop(0,'rgba(0,0,0,.72)');
    grad.addColorStop(.16,'rgba(0,0,0,.47)');
    grad.addColorStop(.43,'rgba(0,0,0,.22)');
    grad.addColorStop(1,'rgba(0,0,0,0)');
    g.fillStyle=grad;
    g.fillRect(x-r,y-r,r*2,r*2);
  }
  const tex=new T.CanvasTexture(image);
  const amount={value:1};
  for(const material of mats) {
    if(!material.isMeshStandardMaterial||/leaf|water|glass|metal/i.test(material.name))continue;
    material.onBeforeCompile=shader=>{
      shader.uniforms.contactMap={value:tex};
      shader.uniforms.contactIntensity=amount;
      shader.uniforms.contactUv={value:new T.Vector3(cx,cy,1/length)};
      shader.vertexShader='varying vec3 groundSample;\n'+shader.vertexShader.replace('#include <project_vertex>',`
        #include <project_vertex>
        vec4 campusPos = vec4(transformed,1.);
        #ifdef USE_INSTANCING
          campusPos=instanceMatrix*campusPos;
        #endif
        groundSample=(modelMatrix*campusPos).xyz;
      `);
      shader.fragmentShader=`
        uniform sampler2D contactMap;
        uniform float contactIntensity;
        uniform vec3 contactUv;
        varying vec3 groundSample;
      `+shader.fragmentShader.replace('#include <opaque_fragment>',`
        vec2 uvGround=(vec2(groundSample.x,-groundSample.z)-contactUv.xy)*contactUv.z+.5;
        float occ=texture2D(contactMap,uvGround).r;
        float k=1.0-smoothstep(.14,2.1,groundSample.y);
        outgoingLight*=mix(1.,occ,k*.86*contactIntensity);
        #include <opaque_fragment>
      `);
    };
  }
  return {tex,amount};
}
