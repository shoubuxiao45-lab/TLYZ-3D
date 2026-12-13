import * as T from 'three';
import { RGBELoader } from './vendor/loaders/RGBELoader.js';

// Only the sky is an environment image. No site photograph or foreign building is drawn.
export async function daylight(renderer, scene){
  const source=document.getElementById('lh-sky');
  let url='../assets/textures/daylight.hdr';
  if(source){
    const bytes=Uint8Array.from(atob(source.textContent),c=>c.charCodeAt(0));
    url=URL.createObjectURL(new Blob([bytes]));source.remove();
  }
  const hdri=await new RGBELoader().loadAsync(url);
  if(source)URL.revokeObjectURL(url);
  hdri.mapping=T.EquirectangularReflectionMapping;
  scene.userData.daySky=hdri;
  // Leave the solar disc to the directional light instead of counting it twice.
  const data=hdri.image.data;
  for(let i=0;i<data.length;i++)if((i&3)!==3)data[i]=Math.min(0x4700,data[i]);
  const pmrem=new T.PMREMGenerator(renderer);
  scene.environment=pmrem.fromEquirectangular(hdri).texture;
  pmrem.dispose();scene.environmentIntensity=.68;scene.environmentRotation.y=-1.9513;
  const sky=new T.Mesh(new T.SphereGeometry(1,32,16),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,depthTest:false,
    uniforms:{panorama:{value:hdri}},
    vertexShader:'varying vec3 ray;void main(){ray=position;vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);gl_Position=p.xyww;}',
    fragmentShader: String.raw`
      varying vec3 ray;
      uniform sampler2D panorama;
      void main(){
        vec3 d=normalize(ray);
        vec2 p=vec2(atan(d.z,-d.x)*.159154943+.5,asin(clamp(d.y,-1.,1.))*.318309886+.5);
        vec3 sky=texture2D(panorama,p).rgb;
        // Long paths across the horizon acquire a small amount of atmospheric haze.
        float haze=1.-smoothstep(-.012,.14,d.y);
        sky=mix(sky*vec3(1.04,1.14,1.22),vec3(.83,.88,.88),haze*.49);
        sky=mix(sky,vec3(.49,.564,.56),smoothstep(.0,.1,-d.y));
        gl_FragColor=vec4(sky,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `
  }));
  sky.renderOrder=-2000;sky.frustumCulled=false;
  scene.userData.skyMesh=sky;
  scene.add(sky);
  const hemi=new T.HemisphereLight(0xcbe4ff,0xe1cfad,.7);
  const sun=new T.DirectionalLight(0xfff2df,3.08);
  sun.castShadow=true;
  sun.shadow.mapSize.setScalar(Math.min(4096,renderer.capabilities.maxTextureSize));
  sun.shadow.camera.near=3;
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.autoUpdate=false;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  scene.add(sun,sun.target,hemi);
  let lastRadius=0;
  const focus=new T.Vector3();
  return (target,extent,force=false)=>{
    const radius=Math.max(46,extent);
    if(!force && Math.abs(radius-lastRadius)<radius*.23 && target.distanceTo(focus)<radius*.29)return;
    lastRadius=radius;
    const c=sun.shadow.camera,base=Math.max(220,radius*2.1);
    Object.assign(c,{left:-radius,right:radius,bottom:-radius,top:radius,far:base*3});
    c.updateProjectionMatrix();
    sun.shadow.normalBias=Math.max(.009,radius*.00025);
    sun.shadow.bias=-Math.max(.000012,.003/base);
    focus.copy(target);
    // West-facing afternoon lighting. Unmirrored sky peak: x=1218 y=239 (2048 x 1024), azimuth 34.10°, altitude 47.99°.
    sun.position.set(-.5545,.743,.375).multiplyScalar(base).add(focus);
    sun.target.position.copy(focus);
    renderer.shadowMap.needsUpdate=true;
  };
}

const variations=String.raw`
varying vec3 vCity;
float lhHash(vec2 p) {
  vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);
  return fract((q.x+q.y)*q.z);
}
float lhNoise(vec2 p) {
  vec2 f=fract(p),b=floor(p);f=f*f*(3.-2.*f);
  return mix(mix(lhHash(b),lhHash(b+vec2(1,0)),f.x),mix(lhHash(b+vec2(0,1)),lhHash(b+vec2(1,1)),f.x),f.y);
}
`;
const windows=String.raw`
  vec3 wn=inverseTransformDirection(normal,viewMatrix);
  vec3 e=normalize(vCity-cameraPosition);
  vec3 reflected=reflect(e,wn);
  float facing=clamp(abs(dot(e,wn)),0.,1.);
  float fr=pow(1.-facing,4.);
  float pane=mix(vCity.x,vCity.z,step(.68,abs(wn.x)));
  float floorID=floor((vCity.y+.3)/3.95);
  float bay=floor(pane/3.7+.5);
  float q=lhHash(vec2(bay,floorID));
  float lineNoise=lhNoise(vec2(pane*.55,vCity.y*.2))-.5;
  reflected.y+=lineNoise*.021;
  vec3 glassSky=texture2D(daySky,vec2(atan(reflected.z,-reflected.x)*.159154943+.5,
                     .5+asin(clamp(reflected.y,-1.,1.))*.318309886)).rgb;
  float hAngle=atan(reflected.z,-reflected.x);
  float line=lhNoise(vec2(hAngle*41.+vCity.x*.13+vCity.z*.16,4.));
  float horizon=reflected.y+vCity.y*.021-.19-(line-.5)*.13;
  float foliage=1.-smoothstep(-.028,.025,horizon);
  glassSky=mix(glassSky,vec3(.079,.132,.084)*(.54+.68*line),foliage);
  float inner=mix(.45,1.13,q);
  vec3 interior=mix(vec3(.019,.035,.048),vec3(.06,.093,.114),paneLight)*inner;
  float band=fract(vCity.y/3.95);
  float curtains=step(.76,q)*(1.-smoothstep(.01,.055,abs(band-.65)-.22));
  interior+=vec3(.056,.052,.04)*curtains;
  vec3 tinted=glassSky*vec3(.79,.97,1.08)*(.24+.61*fr+.06*q);
  outgoingLight=mix(outgoingLight,interior+tinted,.84);
`;
const plants=String.raw`
  float branchNoise=lhNoise(vCity.xz*.66+vCity.y*.13);
  float high=smoothstep(1.,13.,vCity.y);
  vec3 canopy=vec3(.011,.026,.006)*(1.0+.7*branchNoise);
  float trans=pow(max(.0,dot(normalize(vCity-cameraPosition),vec3(-.5545,.743,.375))),3.);
  outgoingLight=outgoingLight*mix(.85,1.27,branchNoise)*(1.+.18*high)+canopy*(.42+trans*2.);
  outgoingLight=mix(outgoingLight,vec3(dot(outgoingLight,vec3(.27,.6,.13))),.082);
`;
const lawn=String.raw`
  vec2 p=vCity.xz;float grain=lhNoise(p*.34);
  float grassStain=lhNoise(p*.095);
  float stripe=.5+.5*cos(.96*p.y+.036*p.x);
  outgoingLight*=vec3(.91,1.0,1.08)*(.78+.16*grain+.14*grassStain+.07*stripe);
`;
const wall=String.raw`
  vec2 panel=vec2(vCity.x+vCity.z,vCity.y);
  float mottling=lhNoise(panel*vec2(.22,.95));
  float soil=(1.-smoothstep(.0,1.02,vCity.y))*(.1+.18*lhNoise(panel*.85));
  float rain=(lhNoise(panel*vec2(2.85,.14))-.5)*.044;
  outgoingLight*=.975+.047*mottling+rain-soil;
`;
export function finishes(materials,sky,anisotropy){
  for(const m of materials){
    if(!m.isMeshStandardMaterial)continue;
    const n=m.name;
    for(const tex of [m.map,m.roughnessMap,m.aoMap,m.normalMap]){
      if(tex)tex.anisotropy=Math.min(/^twig|^leaf/.test(n)?2:8,anisotropy);
    }
    const code=/^glass/.test(n)?windows:/^(twig|leaf)/.test(n)?plants:/^(lawn|grass)$/.test(n)?lawn:
      /^(cream|white|wall|brick|tlbrick|tile|stone|darkstone|concrete)$/.test(n)?wall:null;
    if(!code)continue;
    const base=m.onBeforeCompile;
    const glass=code===windows;
    m.customProgramCacheKey=()=>n+'-tl-v1';
    m.onBeforeCompile=(shader,renderer)=>{
      base.call(m,shader,renderer);
      if(glass){
        shader.uniforms.daySky={value:sky};
        shader.uniforms.paneLight={value:n==='glass2'?1.:0.};
      }
      shader.vertexShader='varying vec3 vCity;\n'+shader.vertexShader.replace('#include <project_vertex>',`
        #include <project_vertex>
        vec4 localLH=vec4(transformed,1.);
        #ifdef USE_INSTANCING
          localLH=instanceMatrix*localLH;
        #endif
        vCity=(modelMatrix*localLH).xyz;
      `);
      shader.fragmentShader=variations+(glass?'uniform sampler2D daySky;uniform float paneLight;\n':'')+
        shader.fragmentShader.replace('#include <opaque_fragment>',code+'\n#include <opaque_fragment>');
    };
  }
}

