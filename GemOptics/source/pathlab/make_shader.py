from pathlib import Path
R=Path(__file__).resolve().parent
s=(R.parent/'firelab/lab.js').read_text(encoding='utf8')
helper=s.split('const float EPS=')[1].split('vec3 floorColor')[0]
helper='const float EPS='+helper
helper=helper.replace('vec3 env(vec3 d)','vec3 envBase(vec3 d)')
head='''#version 300 es
precision highp float;
precision highp sampler2DArray;
out vec4 frag;
uniform vec4 planes[64];uniform int planeCount,lightMode,split,method,pathCount,interpolateViews;
uniform float angle,lightAngle,absorb,exposure;
uniform sampler2DArray directions,lengths;
'''
body='''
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
'''
(R/'shader.frag').write_text(head+helper+body,encoding='utf8')
