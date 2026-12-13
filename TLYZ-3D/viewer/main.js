import * as T from 'three';
import { OrbitControls } from './vendor/controls/OrbitControls.js';
import { GLTFLoader } from './vendor/loaders/GLTFLoader.js';
import { world,project,compileCampus } from './world.js';
import { icon } from './icons.js';
import { daylight } from './day.js';
import { createFinish } from './finish.js';
let finish;

const $ = id=>document.getElementById(id);
const canvas=$('world'), app=$('stage');
const vector=()=>new T.Vector3();
const pressed=(el,on)=>el.setAttribute('aria-pressed',Boolean(on));
const bind=(id,fn)=>$(id).addEventListener('click',fn);
const keys=new Set(), reduced=matchMedia('(prefers-reduced-motion:reduce)');
let renderer,scene,cam,controls,light,configs,cfg,campus,mode,selected,isolated;
let yaw=0,pitch=0,white=false,flight=null,targetFov=50,frameTime=0,refreshLight=true;
let loaderToken=0, benchmarkActive=false;
let mouseDown=null, hoverTimer,toastTimer;
const ray=new T.Raycaster(),pointer=new T.Vector2(),axis=new T.Vector3(0,1,0);
function toast(text,time=2600){
  $('hint').textContent=text;$('hint').hidden=false;
  clearTimeout(toastTimer); toastTimer=setTimeout(()=>$('hint').hidden=true,time);
}
function fail(err) {
  $('loading').hidden=false;
  $('loadText').textContent='暂时无法载入三维视图';
  $('loadHint').textContent='请检查本地服务、模型文件及 WebGL 2 支持。'+err.message;
  document.querySelector('.spinner').hidden=true;
  console.error(err);
}
function quality(setting){
    finish.enabled=setting!=='fast' && finish.supported;
    finish.amount=setting==='soft'?0.:.74;
    $('quality').value=finish.enabled?setting:'fast';
    refreshLight=true;
  }
function frameSize() {
  const w=innerWidth,h=innerHeight;
  renderer.setPixelRatio(Math.min(devicePixelRatio,Math.sqrt(8350000/(w*h)),2));
  renderer.setSize(w,h,false);
  cam.aspect=w/h;
  setFov(targetFov);
}
function setFov(value) {
  targetFov=value;
  const compact=cam.aspect<1.1 && mode!=='walk' && !app.classList.contains('uiHidden');
  cam.fov=compact?Math.min(94,T.MathUtils.radToDeg(2*Math.atan(Math.tan(T.MathUtils.degToRad(value/2))*1.1/cam.aspect))):value;
  if(selected?.id==='TL003' && !isolated && innerWidth>650 && !app.classList.contains('uiHidden')){
    // Keep the vertical lettering clear of the information panel. The saved
    // camera is restored exactly when capturing a view without the interface.
    const space=Math.min(innerWidth*.27,345);
    cam.fov=T.MathUtils.radToDeg(2*Math.atan(Math.tan(T.MathUtils.degToRad(value*.5))*innerWidth/(innerWidth-space)));
    cam.setViewOffset(innerWidth,innerHeight,-space*.53,0,innerWidth,innerHeight);
  }else if(isolated && !app.classList.contains('uiHidden')){
    const shift=innerWidth>650?Math.min(122,innerWidth*.10):0;
    cam.setViewOffset(innerWidth,innerHeight,-shift,innerWidth>650?8:55,innerWidth,innerHeight);
  }else cam.clearViewOffset();
  cam.updateProjectionMatrix();
}
function selectMode(next) {
  mode=next; flight=null;keys.clear();
  controls.enabled=next!=='walk'; canvas.classList.toggle('walk',next==='walk');
  for(const id of ['orbit','walk','sky'])pressed($(id),id===next);
  $('walkKeys').hidden=next!=='walk';
  $('guide').textContent=next==='walk'?'拖动转头　W A S D 移动　Shift 快行　Esc 退出':'左键旋转　右键平移　滚轮缩放　点击建筑查看详情';
  setFov(next==='walk'?62:(cfg.fov||50));
  refreshLight=true;
}
function position(p,t,animate=false) {
  flight=null;
  if(animate && !reduced.matches){
    const from=cam.position.clone(),look=controls.target.clone();
    const dist=from.distanceTo(p);
    const lift=Math.min(cfg.extent*.22,dist*.28);
    flight={from,look,p,t,lift,start:performance.now(),duration:Math.min(1500,530+dist*2.25)};
    controls.enabled=false;
  }else{
    cam.position.copy(p); controls.target.copy(t);
    cam.lookAt(t); controls.update(); cam.updateMatrixWorld();
    refreshLight=true;
  }
}
function orbit() {
  if(mode==='walk') {
    const dir=cam.getWorldDirection(vector());
    controls.target.copy(cam.position).addScaledVector(dir,16);
    controls.target.y=Math.min(2,Math.max(.1,controls.target.y));
  }
  selectMode('orbit'); controls.update();
}
function closeIndex() {
  $('places').hidden=true;
  $('index').setAttribute('aria-expanded',false);
}
function closeDetails(){
  $('details').hidden=true; selected=null;
  if(isolated){campus.isolate(null);isolated=null;refreshLight=true;}
  if(cam)setFov(targetFov);
}
function reset(){
  closeDetails(); closeIndex(); $('hint').hidden=true; $('hover').hidden=true;
}
function home(animate=false){
  reset();selectMode('orbit');
  position(world(cfg.camera),world(cfg.target),animate);
}
function overview(animate=false) {
  reset();selectMode('sky');
  const center=world(cfg.center||cfg.target);
  const eye=cfg.overview?world(cfg.overview):center.clone().add(new T.Vector3(0,cfg.extent*1.14,cfg.extent*.68));
  const narrow=cam.aspect < .95;
  if(narrow && cfg.north)eye.copy(center).add(new T.Vector3(-75,417,267));
  if(narrow)eye.sub(center).multiplyScalar(1.14).add(center);
  position(eye,center,animate);
}
function walkLook(){
  cam.rotation.set(pitch,yaw,0,'YXZ');
  cam.updateMatrixWorld();
}
function walk() {
  reset();selectMode('walk');
  const start=world(cfg.walkCamera||cfg.camera);
  start.y=cfg.walkCamera?start.y:1.75;
  const look=world(cfg.walkTarget||cfg.target);
  if(!cfg.walkTarget)look.y=start.y;
  const dir=look.sub(start).normalize();
  yaw=Math.atan2(-dir.x,-dir.z); pitch=Math.asin(T.MathUtils.clamp(dir.y,-.96,.96));
  cam.position.copy(start); walkLook();
  if(!campus.canWalk(start.x,start.z)) {
    // Some supplied camera positions can fall inside a coarse building envelope.
    for(let r=1;r<=30;r++) {
      const p=start.clone().addScaledVector(dir,-r);
      if(campus.canWalk(p.x,p.z)){cam.position.set(p.x,start.y,p.z);break;}
    }
  }
}
function move(dx,dz) {
  const p=cam.position,c=world(cfg.center||cfg.target),limit=cfg.extent*.88;
  if(Math.abs(p.x+dx-c.x)<limit && campus.canWalk(p.x+dx,p.z))p.x+=dx;
  if(Math.abs(p.z+dz-c.z)<limit && campus.canWalk(p.x,p.z+dz))p.z+=dz;
}
function moveKeys(dt){
  const test=(a,b)=>Number(keys.has(a)||keys.has(b));
  const x=test('KeyD','ArrowRight')-test('KeyA','ArrowLeft'),z=test('KeyS','ArrowDown')-test('KeyW','ArrowUp');
  if(!x&&!z)return;
  const speed=keys.has('ShiftLeft')||keys.has('ShiftRight')?6.2:2.9;
  const step=new T.Vector3(x,0,z).normalize().applyAxisAngle(axis,yaw).multiplyScalar(dt*speed);
  move(step.x,step.z);
}
function zoom(factor) {
  if(mode==='walk'){
    setFov(T.MathUtils.clamp(targetFov*factor,32,88));return;
  }
  const off=cam.position.clone().sub(controls.target).multiplyScalar(factor);
  position(off.add(controls.target),controls.target.clone(),true);
}
function north(){
  if(mode==='walk'){yaw=0;pitch=0;walkLook();return;}
  const off=cam.position.clone().sub(controls.target);
  position(new T.Vector3(0,off.y,Math.hypot(off.x,off.z)).add(controls.target),controls.target.clone(),true);
}
function clay(enable){
  white=Boolean(enable);campus.clay(white);
  pressed($('pbr'),!white);pressed($('clay'),white);
  refreshLight=true;
}
function details(a) {
  selected=a;
  closeIndex();$('details').hidden=false;
  $('assetTitle').textContent=a.name;
  $('assetId').textContent=a.id;
  $('assetDesc').textContent=a.detail || '体量与高度仅供场景比对，尚待实测校验。';
  $('sourceName').textContent=a.source||'资料未注明来源';
  $('sourceLink').hidden=!/^https?:\/\//i.test(a.url || '');
  if(!$('sourceLink').hidden)$('sourceLink').href=a.url;
  $('isolate').disabled=!campus.hasId(a.id);
  $('isolate').hidden=a.id==='AVENUE';
  $('isolate').querySelector('span').textContent=isolated?'回到校园':'独立查看';
  pressed($('isolate'),!!isolated);
  setFov(targetFov);
}
function focus(id,alone=false,animate=false) {
  const a=campus.assets.get(id);
  if(!a)throw Error('没有此地点 '+id);
  selectMode('orbit');
  if(!campus.isolate(alone?id:null))return false;
  isolated=alone?id:null;
  details(a);
  setFov(targetFov);
  const t=world(a.target||a.position||cfg.target);
  let p=world(a.camera||cfg.camera);
  if(!a.camera && a.bounds){
    const [x,y,X,Y]=a.bounds;
    p=t.clone().add(new T.Vector3(.4,.68,1).multiplyScalar(Math.max(15,Math.hypot(X-x,Y-y))));
  }
  if(alone && a.bounds) {
    const [x,y,X,Y]=a.bounds;
    const center=new T.Vector3((X+x)/2,t.y,-(Y+y)/2);
    const v=p.clone().sub(t);
    const distance=Math.max(15, Math.hypot(X-x,Y-y)*1.08,t.y*2.86);
    v.y=Math.max(v.y,Math.hypot(v.x,v.z)*.24);
    p=v.setLength(distance).add(center); t.copy(center);
  }
  position(p,t,animate); refreshLight=true;return true;
}
function populate(query='') {
  const list=$('placeList');
  list.replaceChildren();
  const q=query.toLowerCase().trim();
  const rows=cfg.assets.filter(a=>(a.name+' '+a.id).toLowerCase().includes(q));
  for(const priority of [true,false]) {
    const group=rows.filter(a=>!!a.priority===priority);
    if(!group.length)continue;
    const heading=document.createElement('small');
    heading.textContent=(priority?'重点地标':'其他地点')+'　'+group.length;
    list.append(heading);
    for(const a of group) {
      const b=document.createElement('button');
      b.innerHTML='<i>'+icon(priority?'pin':'cube')+'</i><span></span><code></code>';
      b.querySelector('span').textContent=a.name;
      b.querySelector('code').textContent=a.id;
      b.addEventListener('click',()=>focus(a.id,false,true));
      list.append(b);
    }
  }
  if(!rows.length)list.textContent='没有找到该地点';
  list.scrollTop=0;
}
function openIndex(){
  if(!$('places').hidden){closeIndex();return;}
  $('dock').classList.remove('folded');$('fold').setAttribute('aria-expanded',true);
  closeDetails();$('places').hidden=false;$('index').setAttribute('aria-expanded',true);
  $('search').value='';populate();
  if(innerWidth>650)$('search').focus({preventScroll:true});
}
function getAsset(e) {
  if(!campus)return;
  pointer.set((e.clientX/innerWidth)*2-1,1-(e.clientY/innerHeight)*2);
  ray.setFromCamera(pointer,cam);
  return campus.pick(ray);
}
function setUi(show) {
  app.classList.toggle('uiHidden',!show);frameSize();
}
async function loadScene(id) {
  const next=typeof id==='number'?configs[id]:configs.find(a=>a.id===id);
  if(!next)throw Error('找不到场景 '+id);
  const token=++loaderToken;
  api.ready=false; $('loading').hidden=false; $('loadText').textContent='正在载入 '+next.title;
  reset(); keys.clear();
  if(campus) {
    scene.remove(campus.holder);campus.dispose();campus=null;
    renderer.renderLists.dispose();
  }
  const doc=await new GLTFLoader().loadAsync(next.file,e=>{
    if(e.lengthComputable)$('loadHint').textContent='读取场景文件　'+Math.round(e.loaded/e.total*100)+'%';
  });
  if(token!==loaderToken)return;
  cfg=next;
  campus=compileCampus(doc.scene,cfg,scene.userData.daySky,renderer.capabilities.getMaxAnisotropy());scene.add(campus.holder);
  scene.fog=new T.FogExp2(0xdde8e9,.34/Math.max(580,cfg.extent*.97));
  controls.maxDistance=Math.max(150,cfg.extent*2.8);
  controls.cursor.copy(world(cfg.center||cfg.target));controls.maxTargetRadius=cfg.extent;
  cam.far=Math.max(1000,cfg.extent*5.6);
  $('scenes').value=cfg.id;
  $('subtitle').textContent=cfg.subtitle||'局部模型 · 尺寸待核实';
  $('sourceNote').textContent=$('subtitle').textContent+'。点击各地点查看资料出处与估计范围。漫游采用简化碰撞，视点高度固定。';
  $('orient').textContent=(cfg.north??cfg===configs[0])?'N':'前';
  $('index').disabled=!cfg.assets.length;
  home();clay(white);
  $('loadText').textContent='正在准备渲染';
  $('loadHint').textContent='正在创建光照、阴影与贴图';
  draw(performance.now());
  $('loading').hidden=true;
  api.ready=true;
}
function draw(time) {
  if(!campus)return;
  const dt=Math.min(.07,(time-frameTime)/1000);
  frameTime=time;
  if(flight) {
    const f=flight;
    const part=T.MathUtils.clamp((time-f.start)/f.duration,0,1);
    const u=part*part*(3-2*part);
    cam.position.lerpVectors(f.from,f.p,u);cam.position.y+=Math.sin(Math.PI*u)*f.lift;
    controls.target.lerpVectors(f.look,f.t,u);
    cam.lookAt(controls.target);
    if(part===1){flight=null;controls.enabled=true;refreshLight=true;}
  }
  if(mode==='walk')moveKeys(dt);
  else if(!flight)controls.update();
  const dist=cam.position.distanceTo(controls.target);
  const at=mode==='walk'?cam.position:controls.target;
  const radius=mode==='walk'?110:Math.min(cfg.extent*.94,Math.max(dist*.87,80));
  const near=mode==='walk'?.09:T.MathUtils.clamp(dist*.003,.07,5);
  if(Math.abs(near-cam.near)>.022){cam.near=near;cam.updateProjectionMatrix();}
  light(at,radius,campus.updateLod(cam.position)||refreshLight);refreshLight=false;
  campus.updateWater(cam.position,time*.001,mode==='walk');
  const direction=mode==='walk'?yaw:controls.getAzimuthalAngle();
  $('rose').style.transform='rotate('+direction+'rad)';
  campus.cull(cam,renderer.shadowMap.needsUpdate,mode==='walk');
  // With opaque surfaces in place, early depth rejection avoids shading hidden sky.
  scene.userData.skyMesh.renderOrder=mode==='walk'?2000:-2000;
  scene.userData.skyMesh.material.depthTest=mode==='walk';
  finish.draw(scene,cam);
}
function loop(time){if(!benchmarkActive)draw(time); requestAnimationFrame(loop);}
function attach() {
  const f=()=>{
    if(!flight)return;
    flight=null;controls.enabled=mode!=='walk';
    if(mode!=='walk') controls.update();
  };
  canvas.addEventListener('pointerdown',e=>{
    f();closeIndex();
    if(e.button!==0)return;
    mouseDown=[e.clientX,e.clientY,e.pointerId,yaw,pitch];
    if(mode==='walk')canvas.setPointerCapture(e.pointerId);
  },true);
  canvas.addEventListener('wheel',f,{capture:true,passive:true});
  const hideHover=()=>{clearTimeout(hoverTimer);$('hover').hidden=true;};
  canvas.addEventListener('pointermove',e=>{
    hideHover();
    if(mode==='walk' && mouseDown && e.pointerId===mouseDown[2]) {
      yaw=mouseDown[3]-(e.clientX-mouseDown[0])*.004;
      pitch=T.MathUtils.clamp(mouseDown[4]-(e.clientY-mouseDown[1])*.004,-1.39,1.39);
      walkLook();
    }else if(!e.buttons && e.pointerType==='mouse' && mode!=='walk' && !flight)hoverTimer=setTimeout(()=>{
      const a=getAsset(e);
      if(!a||isolated)return;
      const h=$('hover');h.textContent=a.name;h.hidden=false;
      h.style.left=Math.max(5,Math.min(innerWidth-h.offsetWidth-8,e.clientX+13))+'px';
      h.style.top=Math.min(innerHeight-h.offsetHeight-8,e.clientY+15)+'px';
    },210);
  });
  canvas.addEventListener('pointerleave',hideHover);
  canvas.addEventListener('pointercancel',()=>mouseDown=null);
  canvas.addEventListener('pointerup',e=>{
    if(mouseDown && mouseDown[2]===e.pointerId && Math.hypot(mouseDown[0]-e.clientX,mouseDown[1]-e.clientY)<5) {
      const a=getAsset(e);
      if(a)details(a);
      else if(!isolated)closeDetails();
    }
    mouseDown=null;
  });
  for (const el of $('walkKeys').children) {
    el.addEventListener('pointerdown',e=>{el.setPointerCapture(e.pointerId);keys.add(el.dataset.key);});
    el.addEventListener('lostpointercapture',()=>keys.delete(el.dataset.key));
  }
  window.addEventListener('blur',()=>{mouseDown=null;keys.clear();});
  window.addEventListener('keyup',e=>keys.delete(e.code));
  window.addEventListener('keydown',e=>{
    if(!api.ready||benchmarkActive||$('guidePanel').open||e.metaKey||e.ctrlKey||e.altKey)return;
    if(e.key==='Escape'){
      if(!$('places').hidden)closeIndex();
      else if(selected)closeDetails();
      else if(mode==='walk')orbit();
      else home(true);return;
    }
    if(e.target.matches('input,select,textarea'))return;
    if(e.repeat)return;
    if(mode==='walk' && /^(Key[WASD]|Arrow|Shift)/.test(e.code)) {
      keys.add(e.code);e.preventDefault();return;
    }
    const fn={KeyO:orbit,KeyH:()=>home(true),KeyT:()=>overview(true),KeyF:openIndex,KeyW:walk,KeyB:()=>clay(!white),Slash:()=>$('guidePanel').showModal()}[e.code];
    if(fn){e.preventDefault();fn();}
  });
  $('scenes').onchange=e=>loadScene(e.target.value).catch(fail);
  $('quality').onchange=()=>quality($('quality').value);
  bind('orbit',orbit);bind('walk',walk);bind('sky',()=>overview(true));
  bind('home',()=>home(true));bind('north',north);
  bind('plus',()=>zoom(.72));bind('minus',()=>zoom(1/.72));
  bind('pbr',()=>clay(false));bind('clay',()=>clay(true));
  bind('help',()=>$('guidePanel').showModal());bind('index',openIndex);bind('closePlaces',closeIndex);
  $('search').oninput=e=>populate(e.target.value);
  bind('close',closeDetails);
  bind('focus',()=>focus(selected.id,!!isolated,true));
  bind('isolate',()=>focus(selected.id,!isolated,false));
  bind('fold',()=>{
    closeIndex(); const open=!$('dock').classList.toggle('folded');
    $('fold').setAttribute('aria-expanded',open);
    $('fold').title=open?'折叠工具栏':'展开工具栏';
    $('fold').setAttribute('aria-label',$('fold').title);
  });
  bind('expand',async()=>{
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else await app.requestFullscreen();
    }catch{toast('当前环境不支持全屏显示');}
  });
  if(!document.fullscreenEnabled)$('expand').hidden=true;
  window.addEventListener('resize',frameSize);
  canvas.addEventListener('webglcontextlost',()=>fail(Error('显卡上下文已丢失，请刷新页面。')));
}
function info() {
  const gl=renderer.getContext();
  const ext=gl.getExtension('WEBGL_debug_renderer_info');
  return {scene:cfg?.id,quality:$('quality').value,renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),
    width:canvas.width,height:canvas.height,camera:project(cam.position),target:project(mode==='walk'?cam.getWorldDirection(vector()).add(cam.position):controls.target),
    fov:cam.fov,mode,white,isolated,selected:selected?.id,assets:cfg.assets.length,stats:campus?.stats,
    calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,version:T.REVISION,
    missing:cfg.assets.filter(a=>!campus.hasId(a.id)).map(a=>a.id)};
}
const raf=()=>new Promise(resolve=>requestAnimationFrame(resolve));
async function benchmark(seconds=60){
  if(benchmarkActive||!api.ready)throw Error('场景尚未就绪');
  if(!(seconds>0 && seconds<=3600))throw Error('无效时长');
  benchmarkActive=true;
  try{
    walk(); clay(false);
    const samples=[], origin=cam.position.clone(),startYaw=yaw;
    const dir=new T.Vector3(-Math.sin(yaw),0,-Math.cos(yaw));
    let length=0;
    while(length<22) {
      const p=origin.clone().addScaledVector(dir,length+.1);
      if(!campus.canWalk(p.x,p.z))break;
      length+=.1;
    }
    const warm=await raf();
    let last;
    do{last=await raf();draw(last);}while(last-warm<3000);
    const start=last;
    let maxCalls=0,maxTriangles=0;
    while(last-start<seconds*1e3) {
      const now=await raf(),t=(now-start)*.001;
      samples.push(now-last);last=now;
      const phase=t*Math.PI/10;
      cam.position.copy(origin).addScaledVector(dir,length*.5*(1-Math.cos(phase)));
      yaw=startYaw+.39*Math.sin(phase); walkLook();
      draw(now);
      maxCalls=Math.max(maxCalls,renderer.info.render.calls);
      maxTriangles=Math.max(maxTriangles,renderer.info.render.triangles);
    }
    samples.sort((a,b)=>a-b);
    return {...info(),seconds:(last-start)/1000,warmup:3,frames:samples.length,fps:samples.length*1000/(last-start),
      p95Ms:samples[Math.ceil(.95*samples.length)-1],maxCalls,maxTriangles,route:{start:project(origin),end:project(origin.clone().addScaledVector(dir,length)),
      periodSeconds:20,panRadians:.39,eyeZ:origin.y}};
  }finally{benchmarkActive=false;}
}
const api=window.campusQA={
  quality,ready:false,scene:loadScene,home:()=>home(),overview:()=>overview(),focus:(id,alone=false)=>focus(id,alone),
  walk,white:clay,ui:setUi,info,benchmark,
  view(p,t,fov=cfg.fov||50){selectMode('orbit');setFov(fov);position(world(p),world(t));},
};
async function start(){
  renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance',alpha:false});
  renderer.toneMapping=T.NeutralToneMapping;renderer.toneMappingExposure=1.02;
  renderer.outputColorSpace=T.SRGBColorSpace;
  scene=new T.Scene();
  cam=new T.PerspectiveCamera(50,1,.1,5000);
  frameSize();
  finish=createFinish(renderer);
  $('quality').value=finish.enabled?'detail':'fast';
  $('quality').disabled=!finish.supported;
  light=await daylight(renderer,scene);
  controls=new OrbitControls(cam,canvas);
  // Allow a genuine upward view. Limit the polar angle to the tangent of the
  // ground plane for the current radius instead of forcing a downward view.
  const updateControls=controls.update.bind(controls);
  controls.update=(dt)=>{
    const range=Math.max(controls.minDistance,cam.position.distanceTo(controls.target));
    controls.maxPolarAngle=Math.acos(T.MathUtils.clamp((.38-controls.target.y)/range,-.9999,.9999));
    const changed=updateControls(dt);
    if(cam.position.y<.38){
      cam.position.y=.38;cam.lookAt(controls.target);
    }
    return changed;
  };
  controls.minDistance=1.2;controls.screenSpacePanning=false;
  controls.rotateSpeed=.66;controls.panSpeed=.83;
  const response=await fetch('../data/metadata/viewer.json',{cache:'no-store'});
  if(!response.ok)throw Error('缺少 viewer.json。');
  configs=(await response.json()).scenes;
  for(const c of configs)$('scenes').add(new Option(c.title,c.id));
  $('scenes').disabled=configs.length<2;
  attach();await loadScene(0);requestAnimationFrame(loop);
}
start().catch(fail);
