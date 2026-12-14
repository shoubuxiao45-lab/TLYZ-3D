import * as T from 'three';
// Full-resolution, depth-aware finishing pass. The six pairs of opposite
// samples reject slopes. Sharpen luminance only, with limits at discontinuities.
export function createFinish(renderer){
  const dims=new T.Vector2();
  const screen=new T.OrthographicCamera(-1,1,1,-1,0,1),post=new T.Scene();
  let target;
  const uni={
    beauty:{value:null},depthField:{value:null},pixel:{value:new T.Vector2()},
    plane:{value:new T.Vector2()}, focal:{value:1},sharp:{value:.7}, exposure:{value:1},
    onFoot:{value:0},aoStrength:{value:.85}
  };
  const mat=new T.ShaderMaterial({
    uniforms:uni,depthTest:false,depthWrite:false,toneMapped:false,
    vertexShader:'varying vec2 coord;void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:String.raw`
    varying vec2 coord;
    uniform vec2 pixel,plane;
    uniform sampler2D beauty,depthField;
    uniform float focal,sharp,exposure,aoStrength,onFoot;
    float dist(vec2 q){
       float raw=texture2D(depthField,q).x;
       return plane.x*plane.y/max(.00001,plane.y+(plane.x-plane.y)*raw);
    }
    float ambient(vec2 d,float z,float r){
      float a=(z-dist(coord+d))/r;
      float b=(z-dist(coord-d))/r;
      vec2 w=vec2(a,b);
      // Suppress halos along silhouettes and discontinuities between foreground and sky.
      vec2 v=smoothstep(vec2(.018),vec2(.34),abs(w))*(1.-smoothstep(vec2(.68),vec2(2.2),abs(w)))*sign(w);
      return max(0.,v.x+v.y);
    }
    vec3 mapped(vec2 q){
      vec3 x=texture2D(beauty,q).rgb*exposure;
      // Gentle shoulder with a continuous derivative; no hard clipping of stone and clouds.
      vec3 t=max(x-.62,vec3(0.));
      vec3 c=min(vec3(.62),x)+t/(1.+t*2.64);
      return sqrt(max(c,vec3(0.)));
    }
    float Y(vec3 c){return dot(c,vec3(.23,.68,.09));}
    void main(){
      float z=dist(coord);
      vec3 mid=mapped(coord);float l=Y(mid);
      vec2 dx=vec2(pixel.x,0.),dy=vec2(0.,pixel.y);
      float a=Y(mapped(coord-dx)),b=Y(mapped(coord+dx)),c=Y(mapped(coord-dy)),d=Y(mapped(coord+dy));
      float low=min(l,min(min(a,b),min(c,d))), high=max(l,max(max(a,b),max(c,d)));
      float gain=sharp*(.29+.71*(1.-smoothstep(.095,.52,high-low)));
      float edge=(l-(a+b+c+d)*.25)*gain;
      float soft=clamp(l+edge,low-.019,high+.019)-l;
      float contrast=high-low;
      float aa=onFoot*smoothstep(.115,.35,contrast);
      float direction=abs(a-b)-abs(c-d);
      float along=direction>0.?(c+d)*.5:(a+b)*.5;
      mid=max(vec3(0.),mid+mix(soft,(along-l)*.38,aa));
      float ao=0.;
      if(z<640.&&aoStrength>0.){
        float metres=max(.095,min(1.15,z*7.5/focal));
        float radius=clamp(focal*metres/z,2.,11.);
        vec2 o=pixel*radius;
        ao=ambient(o*vec2(.32,0.),z,metres*.48)+ambient(o*vec2(0.,.32),z,metres*.48)
          +ambient(o*vec2(.48,.48),z,metres)+ambient(o*vec2(.48,-.48),z,metres)
          +ambient(o*vec2(.97,.18),z,metres*1.5)+ambient(o*vec2(-.18,.97),z,metres*1.5);
        ao=clamp(ao*.071,0.,.32)*aoStrength;
      }
      vec3 outC=mid*mid*(1.-ao);
      outC=mix(vec3(Y(outC)),outC,1.024);
      outC=outC*(1.037-.018*outC)-.005;
      gl_FragColor=vec4(max(vec3(0.),outC),1.);
      #include <colorspace_fragment>
    }
    `
  });
  post.add(new T.Mesh(new T.PlaneGeometry(2,2),mat));
  const supported=renderer.extensions.has('EXT_color_buffer_float');
  const pipeline={
    enabled:supported,supported,amount:.72,
    draw(scene,cam,walking=false){
      renderer.info.reset();
      if(!pipeline.enabled||!supported){renderer.render(scene,cam);return;}
      renderer.getDrawingBufferSize(dims);
      const w=dims.x,h=dims.y;
      // Native resolution while walking. Use single-sample HDR and a
      // contrast-limited edge filter in motion, 4x MSAA for fixed views.
      const samples=walking?0:Math.min(renderer.capabilities.maxSamples,4);
      if(!target||target.width!==w||target.height!==h||target.samples!==samples){
        target?.dispose();
        target=new T.WebGLRenderTarget(w,h,{
          type:T.HalfFloatType,samples,
          minFilter:T.NearestFilter,magFilter:T.NearestFilter,
          depthBuffer:true,depthTexture:new T.DepthTexture(w,h,T.UnsignedIntType)});
        uni.beauty.value=target.texture;uni.depthField.value=target.depthTexture;
        uni.pixel.value.set(1/w,1/h);
      }
      uni.plane.value.set(cam.near,cam.far);
      uni.onFoot.value=walking?1:0;
      uni.sharp.value=pipeline.amount;
      uni.exposure.value=renderer.toneMappingExposure;
      uni.focal.value=h*.5*cam.projectionMatrix.elements[5];
      renderer.setRenderTarget(target);renderer.render(scene,cam);
      renderer.setRenderTarget(null);renderer.render(post,screen);
    }
  };
  renderer.info.autoReset=false;
  return pipeline;
}

