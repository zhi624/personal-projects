#version 300 es
precision highp float;
precision highp sampler2DArray;
out vec4 frag;
uniform vec4 planes[64];uniform int planeCount,lightMode,split,method,pathCount,interpolateViews;
uniform float angle,lightAngle,absorb,exposure;
uniform sampler2DArray directions,lengths;
const float EPS=.00001;
bool hit(vec3 o,vec3 d,out float t,out vec3 n){float lo=-1e20,hi=1e20;vec3 en=vec3(0),ex=vec3(0);
for(int i=0;i<64;i++){if(i>=planeCount)break;vec4 p=planes[i];float a=dot(p.xyz,o)+p.w,b=dot(p.xyz,d);
if(abs(b)<1e-8){if(a>EPS)return false;}else{float q=-a/b;if(b<0.){if(q>lo){lo=q;en=p.xyz;}}else if(q<hi){hi=q;ex=p.xyz;}}}
t=lo>EPS?lo:hi;n=lo>EPS?en:ex;return hi>=max(lo,0.)&&t>EPS;}
float boundary(vec3 d,vec3 n,float ni,float nt,out vec3 tr){float c=clamp(-dot(d,n),0.,1.),eta=ni/nt,s=eta*eta*(1.-c*c);if(s>=1.){tr=vec3(0);return 1.;}
float ct=sqrt(1.-s),rs=(ni*c-nt*ct)/max(ni*c+nt*ct,1e-20),rp=(nt*c-ni*ct)/max(nt*c+ni*ct,1e-20);tr=normalize(eta*d+(eta*c-ct)*n);return .5*(rs*rs+rp*rp);}
vec3 envBase(vec3 d){vec3 col=vec3(.0006,.0008,.0012);
col+=pow(max(0.,dot(d,normalize(vec3(-.45,-.2,.87)))),700.)*vec3(60);
col+=pow(max(0.,dot(d,normalize(vec3(.5,-.4,.6)))),32.)*(lightMode==0?vec3(.025,.32,1):vec3(.7))*16.;
col+=pow(max(0.,dot(d,normalize(vec3(-.8,.2,.3)))),90.)*(lightMode==0?vec3(.01,.8,1):vec3(.5))*12.;
// A broad blue strip supplies colored facet blocks; sharp white sources supply fire.
float strip=exp(-pow((dot(d,normalize(vec3(.1,.8,.3)))-.3)*14.,2.))*pow(max(d.z,0.),.5);
col+=strip*(lightMode==0?vec3(.01,.15,.8):vec3(.15))*2.;return col;}

vec3 env(vec3 d){float c=cos(lightAngle),s=sin(lightAngle);return envBase(vec3(c*d.x+s*d.y,-s*d.x+c*d.y,d.z));}
vec3 raytrace(vec2 uv){
vec3 eye=vec3(17.*sin(angle),-17.*cos(angle),6.5),fwd=normalize(vec3(0,0,-.7)-eye);
vec3 right=normalize(cross(fwd,vec3(0,0,1))),up=cross(right,fwd);
vec3 o=eye+uv.x*right*2.65*(384./216.)+uv.y*up*2.65,d=fwd,n;float t;
if(!hit(o,d,t,n))return vec3(0);vec3 first=o+t*d,color=vec3(0),eta=vec3(2.407,2.417,2.435);
for(int ch=0;ch<3;ch++){vec3 rd;float f=boundary(d,n,1.,eta[ch],rd),w=1.-f,L=0.;float value=f*env(reflect(d,n))[ch];vec3 pos=first-n*EPS*4.;
for(int b=0;b<32;b++){if(w<1e-7)break;float dist;vec3 nn;if(!hit(pos,rd,dist,nn))break;pos+=rd*dist;L+=dist;vec3 tr;f=boundary(rd,-nn,eta[ch],1.,tr);
if(f<1.)value+=w*(1.-f)*exp(-(ch==0?absorb:absorb*.02)*L)*env(tr)[ch];w*=f;rd=normalize(reflect(rd,nn));pos-=nn*EPS*4.;}color[ch]=value;}return color;}
vec3 cachedView(ivec2 pixel,int vi){vec3 color=vec3(0);
for(int ch=0;ch<3;ch++)for(int k=0;k<8;k++){if(k>=pathCount)break;int layer=vi*24+ch*8+k;vec4 q=texelFetch(directions,ivec3(pixel,layer),0);if(q.w<=0.)continue;
float L=texelFetch(lengths,ivec3(pixel,layer),0).r;color[ch]+=q.w*exp(-(ch==0?absorb:absorb*.02)*L)*env(normalize(q.xyz))[ch];}return color;}
void main(){float x=gl_FragCoord.x;bool useCache=method==1;if(split==1){useCache=x>=384.;x=mod(x,384.);}
vec2 pixel=vec2(x,gl_FragCoord.y),uv=pixel/vec2(384,216)*2.-1.;vec3 color;
if(useCache){float v=clamp((angle+.2)/.3,0.,2.);if(interpolateViews==0)color=cachedView(ivec2(pixel),int(floor(v+.5)));
else{int a=int(floor(v)),b=min(a+1,2);color=mix(cachedView(ivec2(pixel),a),cachedView(ivec2(pixel),b),fract(v));}}
else color=raytrace(uv);
color=max(color*exposure,vec3(0));color=(color*(2.51*color+.03))/(color*(2.43*color+.59)+.14);color=clamp(color,0.,1.);
color=mix(12.92*color,1.055*pow(color,vec3(1./2.4))-.055,step(vec3(.0031308),color));frag=vec4(color,1);}
