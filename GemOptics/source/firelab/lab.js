'use strict';
const $=id=>document.getElementById(id),cv=$('view'),gl=cv.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});
const vs=`#version 300 es
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}`;
const sceneFS=`#version 300 es
precision highp float;
out vec4 frag;
uniform vec2 resolution;uniform vec4 planes[64];uniform int planeCount,depth,mode,lightMode,floorStyle;
uniform vec3 iors;uniform float orbit,gain;uniform sampler2D caustic;
const float EPS=.00001;
bool hit(vec3 o,vec3 d,out float t,out vec3 n){float lo=-1e20,hi=1e20;vec3 en=vec3(0),ex=vec3(0);
for(int i=0;i<64;i++){if(i>=planeCount)break;vec4 p=planes[i];float a=dot(p.xyz,o)+p.w,b=dot(p.xyz,d);
if(abs(b)<1e-8){if(a>EPS)return false;}else{float q=-a/b;if(b<0.){if(q>lo){lo=q;en=p.xyz;}}else if(q<hi){hi=q;ex=p.xyz;}}}
t=lo>EPS?lo:hi;n=lo>EPS?en:ex;return hi>=max(lo,0.)&&t>EPS;}
float boundary(vec3 d,vec3 n,float ni,float nt,out vec3 tr){float c=clamp(-dot(d,n),0.,1.),eta=ni/nt,s=eta*eta*(1.-c*c);if(s>=1.){tr=vec3(0);return 1.;}
float ct=sqrt(1.-s),rs=(ni*c-nt*ct)/max(ni*c+nt*ct,1e-20),rp=(nt*c-ni*ct)/max(nt*c+ni*ct,1e-20);tr=normalize(eta*d+(eta*c-ct)*n);return .5*(rs*rs+rp*rp);}
vec3 env(vec3 d){vec3 col=vec3(.0006,.0008,.0012);
col+=pow(max(0.,dot(d,normalize(vec3(-.45,-.2,.87)))),700.)*vec3(60);
col+=pow(max(0.,dot(d,normalize(vec3(.5,-.4,.6)))),32.)*(lightMode==0?vec3(.025,.32,1):vec3(.7))*16.;
col+=pow(max(0.,dot(d,normalize(vec3(-.8,.2,.3)))),90.)*(lightMode==0?vec3(.01,.8,1):vec3(.5))*12.;
// A broad blue strip supplies colored facet blocks; sharp white sources supply fire.
float strip=exp(-pow((dot(d,normalize(vec3(.1,.8,.3)))-.3)*14.,2.))*pow(max(d.z,0.),.5);
col+=strip*(lightMode==0?vec3(.01,.15,.8):vec3(.15))*2.;return col;}
vec3 floorColor(vec3 p){vec2 uv=p.xy/30.+.5;if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1))))return vec3(0);
vec3 e=texture(caustic,uv).rgb;if(lightMode==1)e=vec3(dot(e,vec3(.2126,.7152,.0722)));
vec3 reflectance=floorStyle==0?vec3(.015,.22,1.):vec3(1.);
return e*gain*reflectance*.24/3.14159265;}
vec3 sampleOutside(vec3 o,vec3 d){if(d.z<-.00001){float t=(-3.1-o.z)/d.z;if(t>EPS)return floorColor(o+t*d);}return env(d);}
void main(){vec2 uv=(gl_FragCoord.xy/resolution-.5)*2.;float aspect=resolution.x/resolution.y;
vec3 camera=vec3(17.*sin(orbit),-17.*cos(orbit),6.5),target=vec3(0,0,-.7);
float extent=mode==1?2.65:5.9;if(mode==2){camera=vec3(0,-.01,24);target=vec3(0,0,-3.1);extent=13.;}
vec3 forward=normalize(target-camera),right=normalize(cross(forward,vec3(0,0,1))),up=cross(right,forward);
vec3 rd=forward,o=camera+right*uv.x*extent*aspect+up*uv.y*extent;
float t;vec3 n;bool gem=mode!=2&&hit(o,rd,t,n);float groundT=rd.z<0.?(-3.1-o.z)/rd.z:1e20;
vec3 color=vec3(0);
if(gem&&t<groundT){vec3 first=o+t*rd;
for(int ch=0;ch<3;ch++){vec3 d;float f=boundary(rd,n,1.,iors[ch],d),w=1.-f;
float value=f*sampleOutside(first+n*EPS*4.,reflect(rd,n))[ch];vec3 pos=first-n*EPS*4.;
for(int b=0;b<64;b++){if(b>=depth||w<1e-7)break;float dist;vec3 normal;if(!hit(pos,d,dist,normal))break;pos+=dist*d;vec3 tr;f=boundary(d,-normal,iors[ch],1.,tr);
if(f<1.)value+=w*(1.-f)*sampleOutside(pos+normal*EPS*4.,tr)[ch];w*=f;d=normalize(reflect(d,normal));pos-=normal*EPS*4.;}color[ch]=value;}
}else if(groundT>0.&&groundT<1e19)color=floorColor(o+groundT*rd);
frag=vec4(max(color,vec3(0)),1);}`;
const blurFS=`#version 300 es
precision highp float;out vec4 frag;uniform sampler2D src;uniform vec2 resolution,axis;uniform int extract;
void main(){vec2 uv=gl_FragCoord.xy/resolution;vec3 c=vec3(0);float sum=0.;for(int i=-5;i<=5;i++){float w=exp(-float(i*i)/8.);vec3 x=texture(src,uv+axis*float(i)).rgb;
if(extract==1)x*=max(max(x.r,max(x.g,x.b))-1.0,0.)/max(max(x.r,max(x.g,x.b)),.00001);c+=x*w;sum+=w;}frag=vec4(c/sum,1);}`;
const composeFS=`#version 300 es
precision highp float;out vec4 frag;uniform sampler2D hdr,glow;uniform vec2 resolution;uniform float exposure,bloom;
void main(){vec2 uv=gl_FragCoord.xy/resolution;vec3 c=(texture(hdr,uv).rgb+texture(glow,uv).rgb*bloom)*exposure;
c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=clamp(c,0.,1.);c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(vec3(.0031308),c));frag=vec4(c,1);}`;
async function start(){
if(!gl||!gl.getExtension('EXT_color_buffer_float'))throw Error('需要 WebGL2 + EXT_color_buffer_float');
const linear=!!gl.getExtension('OES_texture_float_linear');gl.bindVertexArray(gl.createVertexArray());
function program(fs){const p=gl.createProgram();for(const [type,source]of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));gl.attachShader(p,s);}gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
const scene=program(sceneFS),blur=program(blurFS),compose=program(composeFS);
const data=await(await fetch('scene.json')).json();const maps=[];
for(const name of ['caustic','caustic_no_dispersion','caustic_tilted']){const arr=new Float32Array(await(await fetch('results/'+name+'.bin')).arrayBuffer());const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,512,512,0,gl.RGBA,gl.FLOAT,arr);params(linear?gl.LINEAR:gl.NEAREST);maps.push(t);}
function params(filter){gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,filter);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,filter);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);}
function target(w,h){const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,w,h,0,gl.RGBA,gl.HALF_FLOAT,null);params(gl.LINEAR);const fbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('HDR framebuffer incomplete');return {texture,fbo,w,h};}
const hdr=target(960,540),ping=target(480,270),pong=target(480,270);
const loc=(p,n)=>gl.getUniformLocation(p,n);const draw=()=>gl.drawArrays(gl.TRIANGLES,0,3);
function bind(tex,unit){gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,tex);}
function use(p,t){gl.useProgram(p);gl.bindFramebuffer(gl.FRAMEBUFFER,t?.fbo||null);gl.viewport(0,0,t?.w||960,t?.h||540);gl.uniform2f(loc(p,'resolution'),t?.w||960,t?.h||540);}
let phase=+$('orbit').value,spin=false,last=0;
function render(){const tilted=$('pose').value==='1';if(tilted)$('disp').value='1';const disp=$('disp').value==='1';const p=data.geometry.planes.map(v=>v.slice());
if(tilted){const a=.18,c=Math.cos(a),s=Math.sin(a);for(const v of p){const x=v[0],z=v[2];v[0]=c*x+s*z;v[2]=-s*x+c*z;}}
use(scene,hdr);gl.uniform4fv(loc(scene,'planes[0]'),new Float32Array(p.flat()));gl.uniform1i(loc(scene,'planeCount'),p.length);gl.uniform1i(loc(scene,'depth'),+$('depth').value);gl.uniform1i(loc(scene,'mode'),['wide','close','floor'].indexOf($('viewMode').value));gl.uniform1i(loc(scene,'lightMode'),+$('lightMode').value);gl.uniform1i(loc(scene,'floorStyle'),+$('floorStyle').value);gl.uniform3fv(loc(scene,'iors'),new Float32Array(disp?data.ior:[2.417,2.417,2.417]));gl.uniform1f(loc(scene,'orbit'),phase);gl.uniform1f(loc(scene,'gain'),+$('gain').value);bind(maps[tilted?2:disp?0:1],0);gl.uniform1i(loc(scene,'caustic'),0);draw();
use(blur,ping);bind(hdr.texture,0);gl.uniform1i(loc(blur,'src'),0);gl.uniform2f(loc(blur,'axis'),1/960,0);gl.uniform1i(loc(blur,'extract'),1);draw();
for(let i=0;i<3;i++){use(blur,pong);bind(ping.texture,0);gl.uniform2f(loc(blur,'axis'),0,1/270);gl.uniform1i(loc(blur,'extract'),0);draw();use(blur,ping);bind(pong.texture,0);gl.uniform2f(loc(blur,'axis'),1/480,0);draw();}
use(compose,null);bind(hdr.texture,0);bind(ping.texture,1);gl.uniform1i(loc(compose,'hdr'),0);gl.uniform1i(loc(compose,'glow'),1);gl.uniform1f(loc(compose,'exposure'),+$('exposure').value);gl.uniform1f(loc(compose,'bloom'),+$('bloom').value);draw();}
for(const id of ['viewMode','pose','disp','depth','lightMode','floorStyle','exposure','bloom','gain','orbit'])$(id).oninput=()=>{phase=+$('orbit').value;render();};
$('spin').onclick=()=>{spin=!spin;$('spin').textContent=spin?'停止观察':'环绕观察';};
function frame(t){if(spin){phase+=Math.min(t-last,100)*.00015;if(phase>.8)phase=-.8;$('orbit').value=phase;render();}last=t;requestAnimationFrame(frame);}requestAnimationFrame(frame);
async function capture(name){await fetch('/shot/'+name,{method:'POST',body:cv.toDataURL('image/png')});}
async function tests(){spin=false;phase=.1;const rows=[];
for(const [name,mode,pose,disp,bloom] of [['wide','wide','0','1','.22'],['close','close','0','1','.22'],['no_bloom','close','0','1','0'],['no_dispersion','close','0','0','.22'],['floor','floor','0','1','.22'],['tilted','wide','1','1','.22']]){
$('viewMode').value=mode;$('pose').value=pose;$('disp').value=disp;$('bloom').value=bloom;render();const pixels=new Uint8Array(960*540*4);gl.readPixels(0,0,960,540,gl.RGBA,gl.UNSIGNED_BYTE,pixels);rows.push({name,gl_error:gl.getError(),nonzero_channels:pixels.filter((v,i)=>i%4!==3&&v>0).length});await capture(name);}
const ext=gl.getExtension('EXT_disjoint_timer_query_webgl2');let times=[];
if(ext)for(let i=0;i<7;i++){const q=gl.createQuery();gl.beginQuery(ext.TIME_ELAPSED_EXT,q);render();gl.endQuery(ext.TIME_ELAPSED_EXT);let ok=false;for(let j=0;j<120;j++){await new Promise(r=>setTimeout(r,16));if(gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)){ok=true;break;}}if(ok&&!gl.getParameter(ext.GPU_DISJOINT_EXT))times.push(gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6);gl.deleteQuery(q);}
times.sort((a,b)=>a-b);const report={webgl:gl.getParameter(gl.VERSION),renderer:gl.getParameter(gl.RENDERER),float_linear:linear,resolution:[960,540],passes:9,rows,gpu_samples_ms:times,median_gpu_ms:times.length?times[Math.floor(times.length/2)]:null,note:'GPU scene + bloom + composite; photon bake excluded'};
await fetch('/capture',{method:'POST',body:JSON.stringify(report)});$('status').textContent=JSON.stringify(report,null,2);$('pose').value='0';$('viewMode').value='wide';render();}
$('test').onclick=()=>tests().catch(e=>$('status').textContent=e.stack);render();$('status').textContent='WebGL2 · HDR 场景与泛光已初始化\n960×540 / 焦散为光源方向追踪的预计算纹理';if(location.search.includes('test'))await tests();
}
start().catch(e=>{$('status').textContent=e.stack;fetch('/capture',{method:'POST',body:JSON.stringify({error:e.stack})});});
