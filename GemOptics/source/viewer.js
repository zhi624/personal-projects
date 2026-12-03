'use strict';
const $=id=>document.getElementById(id),canvas=$('view'),gl=canvas.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});
const fragment=`#version 300 es
precision highp float;
out vec4 frag;
uniform vec2 resolution;
uniform vec4 planes[64];
uniform int planeCount,depth;
uniform vec3 iors,sigma;
uniform float angle,extent;
const float EPS=0.00001;
bool hit(vec3 o,vec3 d,out float t,out vec3 normal){
 float lo=-1e20,hi=1e20;vec3 en=vec3(0),ex=vec3(0);
 for(int i=0;i<64;i++){if(i>=planeCount)break;vec3 n=planes[i].xyz;float a=dot(n,o)+planes[i].w,b=dot(n,d);
  if(abs(b)<1e-8){if(a>EPS)return false;}else{float q=-a/b;if(b<0.){if(q>lo){lo=q;en=n;}}else{if(q<hi){hi=q;ex=n;}}}}
 t=lo>EPS?lo:hi;normal=lo>EPS?en:ex;return hi>=max(lo,0.)&&t>EPS;
}
float boundary(vec3 d,vec3 n,float ni,float nt,out vec3 tr){
 float c=clamp(-dot(d,n),0.,1.),eta=ni/nt,s2=eta*eta*(1.-c*c);
 if(s2>=1.){tr=vec3(0);return 1.;}float ct=sqrt(1.-s2);
 float rs=(ni*c-nt*ct)/max(ni*c+nt*ct,1e-20),rp=(nt*c-ni*ct)/max(nt*c+ni*ct,1e-20);
 tr=normalize(eta*d+(eta*c-ct)*n);return .5*(rs*rs+rp*rp);
}
vec3 env(vec3 d){vec3 col=vec3(.025,.035,.06)+max(d.z,0.)*vec3(.1,.12,.15);
 col+=pow(max(0.,dot(d,normalize(vec3(-.5,.3,1)))),90.)*vec3(1,.93,.8)*12.;
 col+=pow(max(0.,dot(d,normalize(vec3(.8,-.4,.3)))),150.)*vec3(.7,.9,1)*8.;
 col+=pow(max(0.,dot(d,normalize(vec3(-.4,-.7,-.4)))),70.)*5.;return col;}
vec3 rotate(vec3 v){float c=cos(.36),s=sin(.36);v=vec3(v.x,c*v.y-s*v.z,s*v.y+c*v.z);c=cos(angle);s=sin(angle);return vec3(c*v.x-s*v.y,s*v.x+c*v.y,v.z);}
void main(){vec2 uv=(gl_FragCoord.xy/resolution-.5)*2.*extent;
 vec3 o=rotate(vec3(uv,40)),rd=rotate(vec3(0,0,-1)),n;float t;
 vec3 color=env(rd);
 if(hit(o,rd,t,n)){
  vec3 first=o+t*rd;for(int ch=0;ch<3;ch++){
   vec3 d;float f=boundary(rd,n,1.,iors[ch],d),w=1.-f;
   float value=f*env(reflect(rd,n))[ch];vec3 pos=first-n*EPS*4.;
   for(int b=0;b<64;b++){if(b>=depth||w<1e-7)break;float dist;vec3 normal;
    if(!hit(pos,d,dist,normal))break;w*=exp(-sigma[ch]*dist);pos+=dist*d;
    vec3 outDir;f=boundary(d,-normal,iors[ch],1.,outDir);
    if(f<1.)value+=w*(1.-f)*env(outDir)[ch];w*=f;d=normalize(reflect(d,normal));pos-=normal*EPS*4.;
   }color[ch]=value;
  }
 }
 color=max(color,vec3(0));color=color/(1.+color);
 color=mix(12.92*color,1.055*pow(color,vec3(1./2.4))-.055,step(vec3(.0031308),color));frag=vec4(color,1);
}`;
async function start(){
 if(!gl)throw Error('WebGL2 unavailable');
 const assets=await (await fetch('assets.json')).json();
 function shader(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
 const program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,`#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}`));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);gl.bindVertexArray(gl.createVertexArray());
 const loc=n=>gl.getUniformLocation(program,n);let spinning=false,phase=.35;
 function draw(){const pear=$('gem').value==='paraiba',g=assets[$('gem').value],base=+$('ior').value,disp=+$('disp').value,abs=+$('abs').value;
  const size=+$('resolution').value;if(canvas.width!==size||canvas.height!==size)canvas.width=canvas.height=size;gl.viewport(0,0,canvas.width,canvas.height);
  gl.uniform2f(loc('resolution'),canvas.width,canvas.height);gl.uniform4fv(loc('planes[0]'),new Float32Array(g.planes.flat()));gl.uniform1i(loc('planeCount'),g.planes.length);gl.uniform1i(loc('depth'),+$('depth').value);
  gl.uniform3f(loc('iors'),base+(pear?-.005:-.010)*disp,base,base+(pear?.008:.018)*disp);gl.uniform3f(loc('sigma'),pear?.26*abs:0,pear?.015*abs:0,pear?.035*abs:0);
  gl.uniform1f(loc('angle'),phase);gl.uniform1f(loc('extent'),pear?11:4.4);gl.drawArrays(gl.TRIANGLES,0,3);
  $('io').value=base.toFixed(3);$('di').value=disp.toFixed(2);$('ab').value=abs.toFixed(2);
 }
 for(const id of ['depth','ior','disp','abs','resolution','angle'])$(id).oninput=()=>{phase=+$('angle').value;draw();};
 $('gem').onchange=()=>{$('ior').value=$('gem').value==='diamond'?2.417:1.63;draw();};
 $('spin').onclick=()=>{spinning=!spinning;$('spin').textContent=spinning?'停止旋转':'自动旋转';};
 let last=0;function animate(now){if(spinning){phase+=(now-last)*.00025;$('angle').value=phase%6.28;draw();}last=now;requestAnimationFrame(animate);}requestAnimationFrame(animate);
 const ext=gl.getExtension('EXT_disjoint_timer_query_webgl2');
 async function benchmark(){spinning=false;const rows=[];for(const name of ['diamond','paraiba'])for(const depth of [1,3,5,8,12]){
  $('gem').value=name;$('ior').value=name==='diamond'?2.417:1.63;$('depth').value=depth;draw();
  if(!ext){rows.push({name,depth,error:'GPU timer unsupported'});continue;}
  let times=[];for(let sample=0;sample<5;sample++){const q=gl.createQuery();gl.beginQuery(ext.TIME_ELAPSED_EXT,q);draw();gl.endQuery(ext.TIME_ELAPSED_EXT);
   let ready=false;for(let attempt=0;attempt<300;attempt++){await new Promise(r=>setTimeout(r,16));if(gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)){ready=true;break;}}
   if(!ready||gl.getParameter(ext.GPU_DISJOINT_EXT)){gl.deleteQuery(q);continue;}times.push(gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6);gl.deleteQuery(q);}
  times.sort((a,b)=>a-b);rows.push({name,depth,resolution:canvas.width,samples_ms:times,median_gpu_ms:times.length?times[Math.floor(times.length/2)]:null});
 }
 const pixels=new Uint8Array(canvas.width*canvas.height*4);gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
 const payload={webgl:gl.getParameter(gl.VERSION),renderer:gl.getParameter(gl.RENDERER),timer_supported:!!ext,gl_error:gl.getError(),rows};
 $('status').textContent=JSON.stringify(payload,null,2);await fetch('/capture',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
 await fetch('/screenshot',{method:'POST',body:canvas.toDataURL('image/png')});return payload;
 }
 $('bench').onclick=()=>benchmark().catch(e=>$('status').textContent=e.stack);draw();$('status').textContent='WebGL2 shader linked · ready\nGPU 耗时请运行测试；未验证 UE5。';
 if(new URLSearchParams(location.search).has('test'))await benchmark();
}
start().catch(e=>{$('status').textContent=e.stack;fetch('/capture',{method:'POST',body:JSON.stringify({error:e.stack})});});
