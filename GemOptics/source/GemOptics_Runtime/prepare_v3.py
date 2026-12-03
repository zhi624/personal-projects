from pathlib import Path
import json,time,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent))
from gemoptics import intersect,boundary,unit,EPS
from firelab.bake import blur
from prepare_v2 import planes,hdr
O=R/'GeneratedV3';O.mkdir(exist_ok=True)
YAW=list(range(0,360,45));PITCH=[-15,0,15];HEIGHT=[2.15,4.3];SIZE=128;BORDER=2
PROFILES=[('DiamondRound','ROUND',2.417,.044,[0,0,0]),('ParaibaPear','PEAR',1.62,.018,[.09,.004,.001])]
def render(cut,nd,disp,sigma,pitch,yaw,height,grid=80):
 p=planes(cut);a,b=np.deg2rad([pitch,yaw]);cp,sp,cy,sy=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
 # Columns are Unreal FRotator(Pitch,Yaw,0)'s local X/Y/Z world axes.
 rotation=np.array([[cp*cy,-sy,-sp*cy],[cp*sy,cy,-sp*sy],[sp,0,cp]])
 p[:,:3]=p[:,:3]@rotation.T
 field=np.zeros((SIZE,SIZE,3));q=(np.arange(grid)+.5)/grid*12-6;y,x=np.meshgrid(q,q)
 eta=nd+disp/1.910388519314808e-6*(1/np.array([656.3,587.6,486.1])**2-1/587.6**2)
 worst=0;lost=0;residual=[]
 for direction,power,color in [([-.45,-.2,.87],1,[1,1,1]),([.5,-.4,.6],.6,[.025,.32,1])]:
  ld=unit(np.array(direction));ax=unit(np.cross(ld,[0,1,0]));ay=np.cross(ld,ax)
  origin=ld*14+x.ravel()[:,None]*ax+y.ravel()[:,None]*ay;inc=np.broadcast_to(-ld,origin.shape)
  t,n,hit=intersect(origin,inc,p);idx=np.where(hit)[0]
  for ch in range(3):
   f,d,_=boundary(inc[idx],n[idx],1,eta[ch]);w=1-f;accounted=f.copy();pos=(origin[idx]+t[idx,None]*inc[idx])*(1-1e-5)
   flux=144/grid**2*power*color[ch]
   for step in range(32):
    dist,normal,ok=intersect(pos,d,p);lost+=int((~ok&(w>1e-7)).sum());dist=np.where(ok,dist,0)
    attenuation=np.exp(-sigma[ch]*dist);accounted+=w*(1-attenuation);w*=attenuation;pos+=d*dist[:,None]
    f,out,_=boundary(d,-normal,eta[ch],1);escape=w*(1-f)*ok;accounted+=escape
    down=out[:,2]<-1e-8;distance=(-height-pos[:,2])/np.where(down,out[:,2],-1);landing=pos+out*distance[:,None]
    px=np.floor((landing[:,0]/30+.5)*SIZE).astype(int);py=np.floor((landing[:,1]/30+.5)*SIZE).astype(int)
    keep=down&(distance>0)&ok&(px>=0)&(px<SIZE)&(py>=0)&(py<SIZE)
    np.add.at(field[...,ch],(py[keep],px[keep]),escape[keep]*flux)
    w*=f*ok;d=unit(d-2*np.sum(d*normal,axis=1)[:,None]*normal);pos*=1-1e-5
   worst=max(worst,float(np.max(abs(accounted+w-1))));residual.append(float(w.mean()))
 field=blur(field/(30/SIZE)**2,1.25)
 assert np.isfinite(field).all() and field.min()>=0 and worst<1e-8 and lost==0,(cut,pitch,yaw,height,worst,lost)
 return field,dict(energy_error=worst,lost=lost,mean_residual=float(np.mean(residual)))
def bake(profile):
 name,cut,nd,disp,sigma=profile;frames=[];stats=[];start=time.perf_counter()
 for hi,h in enumerate(HEIGHT):
  for pi,p in enumerate(PITCH):
   for yi,y in enumerate(YAW):
    image,s=render(cut,nd,disp,sigma,p,y,h);frames.append(image);stats.append(dict(pitch=p,yaw=y,height=h,**s))
   print(name,'height',h,'pitch',p,'frames',len(frames),flush=True)
 a=np.array(frames);np.save(O/(name+'_frames.npy'),a.astype(np.float32))
 atlas=np.zeros(((SIZE+2*BORDER)*6,(SIZE+2*BORDER)*8,3))
 for i,image in enumerate(a):
  tile=np.pad(image[::-1],((BORDER,BORDER),(BORDER,BORDER),(0,0)),mode='edge');row,col=divmod(i,8);atlas[row*(SIZE+4):(row+1)*(SIZE+4),col*(SIZE+4):(col+1)*(SIZE+4)]=tile
 hdr(O/(name+'_PoseAtlas.hdr'),atlas)
 # Held-out direction/height: interpolation is evaluated, not assumed correct.
 exact,_=render(cut,nd,disp,sigma,7.5,22.5,3.225)
 prediction=sum(a[h*24+p*8+y] for h in [0,1] for p in [1,2] for y in [0,1])/8
 relative=float(np.abs(prediction-exact).sum()/max(exact.sum(),1e-12))
 for suffix,image in [('withheld_reference',exact),('withheld_interpolated',prediction)]:
  c=image/(1+image);c=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055);Image.fromarray((np.clip(c[::-1],0,1)*255).astype('uint8')).save(O/(name+'_'+suffix+'.png'))
 return dict(name=name,cut=cut,ior=nd,dispersion=disp,absorption=sigma,tile_pixels=SIZE,border=BORDER,columns=8,rows=6,height_mm=HEIGHT,pitch_degrees=PITCH,yaw_degrees=YAW,frames=48,half_extent_mm=15,raw_atlas_bytes=atlas.shape[0]*atlas.shape[1]*8,withheld_relative_l1=relative,seconds=time.perf_counter()-start,statistics=stats)
def shader():
 s=(R/'Shaders/GemRuntimeAdvanced.ush').read_text();body=s[s.index('float3 GRTrace('):].replace('GRTrace(','GRTraceScene(',1)
 body=body.replace('float baked){','float baked,TextureCube SceneEnv,SamplerState SceneEnvSampler,float useScene){',1)
 body=body.replace('GREnv(','GREnvScene(').replace('Env,EnvSampler,baked)[ch]','Env,EnvSampler,baked,SceneEnv,SceneEnvSampler,useScene)[ch]')
 head='''// Generated from the V2 transport loop; hull and boundary helpers remain shared.
float3 GREnvScene(float3 d,float yaw,Texture2D Env,SamplerState EnvSampler,float baked,TextureCube SceneEnv,SamplerState SceneEnvSampler,float useScene){
 if(useScene>.5){float c=cos(yaw),s=sin(yaw);d=float3(c*d.x+s*d.y,-s*d.x+c*d.y,d.z);return TextureCubeSampleLevel(SceneEnv,SceneEnvSampler,d,0).rgb;}
 return GREnv(d,yaw,Env,EnvSampler,baked);
}
'''
 (R/'Shaders/GemRuntimeScene.ush').write_text(head+body)
if __name__=='__main__':
 shader();start=time.perf_counter();results=[bake(p) for p in PROFILES]
 (O/'manifest.json').write_text(json.dumps({'profiles':results,'seconds':time.perf_counter()-start,'limitations':'Fixed two-beam lighting. Interpolation is an artistic transport approximation; arbitrary roll and receiver slopes are not covered.'},indent=2));print('V3_BAKE_DONE',time.perf_counter()-start,flush=True)
