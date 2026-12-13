// Render locked camera paths on the same scene used for interactive viewing.
// Appended to the viewer's module in a loopback-only recording session.
window.lhFilm = async function(vertical=false, proof=false, frames=180) {
  benchmarkActive=true;
  setUi(false);
  const W=vertical?1080:1920,H=vertical?1920:1080;
  const scale=proof?0.625:2;
  const pixelsW=W*scale,pixelsH=H*scale;
  renderer.setPixelRatio(1);
  renderer.setSize(pixelsW,pixelsH,false);
  cam.aspect=W/H;
  const film=document.createElement('canvas'), prior=document.createElement('canvas');
  film.width=prior.width=pixelsW;film.height=prior.height=pixelsH;
  const c=film.getContext('2d',{alpha:false,desynchronized:false});
  c.scale(scale,scale);
  const serif='"Source Han Serif SC Heavy", "STZhongsong", SimSun,serif';
  const sans='"Microsoft YaHei", sans-serif';
  await document.fonts.load('92px '+serif,'铜陵一中');
  await document.fonts.load('32px '+sans,'铜陵一中');
  const S='tongling',view='校内布局推定';
  const wide=[
    [S,'铜陵市第一中学','从学院路的校门，望见红砖楼上的白穹顶','TONGLING    /    ANHUI',[-55,4.4,10.5],[-32,2.8,4.3],[17,0,2.1],[10,0,2.9],38],
    [S,'一中广场','广场尽头，白色窗列沿两翼展开','THE SQUARE',[8,10,26],[37,5,15],[85,-3,7],[110,0,10],41],
    [S,'书形雕塑','翻开的书页，接住了午后的阳光','OPEN BOOK',[47,-8,4.8],[58,3,3.4],[70,0,3.5],[70,0,2.6],36],
    [S,'科技楼','顺着弧形门厅向上看，穹顶就在眼前','SCIENCE BUILDING',[43,3,10],[72,-6,15],[114,0,13],[115,0,19],39],
    [S,'广场北草坪','石径穿过草地，长廊藏在树影里','NORTH LAWN',[33,30.3,6.2],[48,31,3.3],[78,32,2.1],[84,35,3.4],48],
    [S,'逸夫楼','外廊连着折返的楼梯，层层向上','YIFU BUILDING',[43,8,17],[73,15,13],[91,56,9],[110,54,11],42],
    [S,'体育馆','拾级而上，弧形挑檐在玻璃外墙上投下阴影','GYMNASIUM',[1,-61,24],[22,-91,12],[87,-101,10],[82,-104,10],39],
    [S,'一中运动场','环形跑道把绿茵围在中间','ATHLETICS FIELD',[292,-175,97],[306,-117,72],[193,-52,1],[190,-68,1],49],
    [S,'跑道边的风景','隔着球场，再看一眼熟悉的白穹顶','ACROSS THE FIELD',[240,-108,12],[216,-62,9],[141,-16,10],[130,4,11],32],
    [S,'回望一中','从校门到操场，哪一段路留在你的记忆里？','TONGLING NO. 1',[-44,-2,62],[-124,1,121],[95,-16,1],[108,-17,1],38]
  ];
  const tall=[
    [S,'铜陵市第一中学','从学院路，走近红砖与白穹顶','TONGLING    /    ANHUI',[-62,4,8],[-37,2.8,4],[10,0,1],[3,0,1.5],60],
    [S,'一中广场','沿着广场，向科技楼走去','THE SQUARE',[11,-1,35],[36,2,19],[73,0,4],[86,0,6],63],
    [S,'书形雕塑','光落在翻开的金色书页上','OPEN BOOK',[44,-6,5.8],[51,3,4.9],[70,0,1.3],[70,0,1.2],46],
    [S,'科技楼','抬头看，弧形窗上是白穹顶','SCIENCE BUILDING',[54,-3,10],[82,2,14],[116,0,12],[114,0,18],57],
    [S,'体育馆','绕过广场，看弧顶下的玻璃幕墙','GYMNASIUM',[-14,-70,36],[7,-105,15],[85,-104,6],[79,-104,8],61],
    [S,'回望一中','校门、广场，还有记忆里的操场','TONGLING NO. 1',[-42,0,59],[-91,0,115],[83,0,1],[78,0,1],57]
  ];
  // Author in plaza coordinates, then rotate into the campus ENU frame.
  const bearing=(cfg.axis_angle_deg??-6.43)*Math.PI/180;
  for(const shot of [...wide,...tall]) for(const i of [4,5,6,7]){
    const [u,v,z]=shot[i];
    shot[i]=[u*Math.cos(bearing)-v*Math.sin(bearing),u*Math.sin(bearing)+v*Math.cos(bearing),z];
  }
  const itinerary=vertical?tall:wide;
  const rate=30,local=vertical?'v':'h';
  const clamp=x=>Math.min(1,Math.max(0,x));
  const smooth=x=>clamp(x)**2*(3-2*clamp(x));
  const vlerp=(a,b,t)=>a.map((q,i)=>q+(b[i]-q)*t);
  const drawText=(s,x,y,size,f=sans,color='#fff',weight=400,spacing=0)=>{
    c.fillStyle=color;c.font=weight+' '+size+'px '+f;c.letterSpacing=spacing+'px';
    c.fillText(s,x,y);c.letterSpacing='0px';
  };
  function overlay(row,i,t){
    const [sc,title,line,en]=row;
    const first=i===0, last=i===itinerary.length-1;
    const x=vertical?74:105, y=vertical?1340:843;
    const c1=c.createLinearGradient(0,0,0,H);
    c1.addColorStop(0,'rgba(6,28,33,.34)');
    c1.addColorStop(.17,'rgba(9,26,26,0)');
    c1.addColorStop(.48,'rgba(10,25,30,0)');
    c1.addColorStop(.79,'rgba(7,25,27,.48)');
    c1.addColorStop(1,'rgba(4,23,26,.87)');
    c.fillStyle=c1;c.fillRect(0,0,W,H);
    c.save();
    c.shadowColor='rgba(0,0,0,.42)';c.shadowBlur=9;
    c.globalAlpha=.94;
    const top=vertical?143:70;
    drawText(vertical?'铜陵一中  /  学院路本部':'安徽     /     铜陵市第一中学 · 学院路本部',x,top,vertical?29:23,sans,'#fffef4',600,2);
    c.textAlign='right';
    drawText('三维演示   ·   '+view,W-x,top,vertical?27:22,sans,'#fffef4',400,1);
    c.textAlign='left';
    c.restore();
    c.save();
    const intro=smooth((t-.035)/.14), end=smooth((1-t)/.1);
    c.globalAlpha=intro*end;
    c.translate(0,23*(1-intro));
    const s=vertical?82:66;
    const yy=y+(vertical?34:10);
    c.shadowColor='rgba(0,12,18,.46)';c.shadowBlur=13;
    c.fillStyle='#eacd89';c.fillRect(x,yy-54,(vertical?63:53)*intro,3);
    drawText((first?'':String(i).padStart(2,'0')+'   /   ')+en,x+(vertical?88:78),yy-46,vertical?23:20,'Arial','#f7dfaa',600,3.1);
    if(first&&vertical) {
      drawText('铜陵市',x,yy-246,74,serif,'#fffdf4',400,3);
      drawText('第一中学',x,yy-115,118,serif,'#fffdf4',400,4);
    } else drawText(title,x-3,yy-98,first?93:s,serif,'#fffdf5',400,first?5:3);
    drawText(line,x,yy+23,vertical?42:36,sans,'#fbfdf7',500,1.2);
    c.restore();
    if(last){
      c.save();
      c.globalAlpha=smooth((t-.24)/.12);
      const y2=vertical?H-358:H-122;
      drawText('© OpenStreetMap contributors   ·   openstreetmap.org/copyright',x,y2,vertical?24:22,sans,'#ebf1e6');
      drawText('Overture Maps Foundation   ·   Shi et al. (2023)   ·   CC BY 4.0',x,y2+34,vertical?24:22,sans,'#ebf1e6');
      drawText('Contains modified Copernicus Sentinel data 2026',x,y2+68,vertical?24:22,sans,'#ebf1e6');
      c.restore();
    }
    if(first && t<.065 || last && t>.89){
      const fade=first?1-smooth(t/.065):smooth((t-.89)/.11);
      c.fillStyle='rgba(5,25,28,'+fade+')';c.fillRect(0,0,W,H);
    }
  }
  let fail=null,parts=[],encoder;
  const push=async(i,blob,ext='h264')=>{
    const r=await fetch('/frames/'+local+i+'.'+ext,{method:'POST',body:blob});
    if(!r.ok)throw Error('Could not store output '+i);
  };
  if(!proof){
    const codec={codec:'avc1.640033',width:pixelsW,height:pixelsH,bitrate:45500000,framerate:rate,latencyMode:'realtime',avc:{format:'annexb'}};
    if(!(await VideoEncoder.isConfigSupported(codec)).supported)throw Error('AVC unavailable');
    encoder=new VideoEncoder({output:chunk=>{const b=new Uint8Array(chunk.byteLength);chunk.copyTo(b);parts.push(b)},error:e=>{fail=String(e)}});
    encoder.configure(codec);
  }
  for (const [i,row] of itinerary.entries()){
    const [sc,, , ,p0,p1,q0,q1,fov]=row;
    if(cfg.id!==sc)await api.scene(sc);
    const n=proof?3:frames;
    const lightPos=world(vlerp(q0,q1,.5));
    const rad=Math.max(80,world(p0).distanceTo(world(q0))*.96,world(p1).distanceTo(world(q1))*.96);
    light(lightPos,rad,true);
    renderer.toneMappingExposure=1.035;
    for(let j=0;j<n;j++){
      const t=proof?[.06,.53,.91][j]:j/(frames-1);
      const u=.25*smooth(t)+.75*t;
      const p=world(vlerp(p0,p1,u)),q=world(vlerp(q0,q1,u));
      const near=T.MathUtils.clamp(p.distanceTo(q)*.002,.065,3);
      cam.position.copy(p);cam.lookAt(q);cam.near=near;cam.fov=fov;
      cam.updateProjectionMatrix();cam.updateMatrixWorld();
      campus.updateWater(cam.position,i*6+t*6,false);
      campus.cull(cam,renderer.shadowMap.needsUpdate);
      finish.draw(scene,cam);
      c.drawImage(canvas,0,0,W,H);
      if(!proof && i>0 && j<10){
        c.globalAlpha=1-smooth(j/10);c.drawImage(prior,0,0,W,H);c.globalAlpha=1;
      }
      if(j===n-1)prior.getContext('2d').drawImage(film,0,0);
      overlay(row,i,t);
      if(proof){
        await push(i+'_'+j,await new Promise(r=>film.toBlob(r,'image/jpeg',.93)),'jpg');
      }else{
        while(encoder.encodeQueueSize>6 && !fail)await new Promise(r=>setTimeout(r,3));
        if(fail)throw Error(fail);
        const frame=new VideoFrame(film,{timestamp:Math.round((i*n+j)*1000000/rate),duration:Math.round(1000000/rate)});
        encoder.encode(frame,{keyFrame:j%60===0});frame.close();
      }
    }
    if(!proof){
      await encoder.flush();if(fail)throw Error(fail);
      await push(i,new Blob(parts));parts=[];
    }
    console.log('Shot '+(i+1)+' / '+itinerary.length+'  '+row[1]);
  }
  if(encoder)encoder.close();
  return itinerary.map(a=>a[1]);
};

