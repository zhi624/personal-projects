"""Shape/IOR/absorption-specific forward transport for fixed-pose caustic assets."""
from pathlib import Path
import sys,json,time
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent))
from gemoptics import intersect,boundary,unit,EPS
from firelab.bake import blur
from prepare_v2 import planes,hdr
O=R/'GeneratedV2'
PROFILES=[('DiamondRound','ROUND',2.417,.044,[0,0,0]),('ParaibaPear','PEAR',1.62,.018,[.09,.004,.001])]
def bake(name,cut,nd,disp,sig):
 p=planes(cut);grid=112;size=512;extent=15;ground=-2.15
 field=np.zeros((size,size,3));stats=[];q=(np.arange(grid)+.5)/grid*12-6;y,x=np.meshgrid(q,q)
 eta=nd+disp/1.910388519314808e-6*(1/np.array([656.3,587.6,486.1])**2-1/587.6**2)
 for direction,power,color in [([-.45,-.2,.87],1,[1,1,1]),([.5,-.4,.6],.6,[.025,.32,1])]:
  ld=unit(np.array(direction));a=unit(np.cross(ld,[0,1,0]));b=np.cross(ld,a)
  origin=ld*14+x.ravel()[:,None]*a+y.ravel()[:,None]*b;inc=np.broadcast_to(-ld,origin.shape)
  t,n,ok=intersect(origin,inc,p);idx=np.where(ok)[0]
  for ch in range(3):
   f,d,_=boundary(inc[idx],n[idx],1,eta[ch]);w=1-f;accounted=f.copy();pos=(origin[idx]+t[idx,None]*inc[idx])*(1-1e-5);lost=0
   flux=144/grid**2*power*color[ch]
   for step in range(32):
    dist,normal,hit=intersect(pos,d,p);lost+=int((~hit&(w>1e-7)).sum());dist=np.where(hit,dist,0)
    attenuation=np.exp(-sig[ch]*dist);accounted+=w*(1-attenuation);w*=attenuation;pos+=d*dist[:,None]
    f,out,_=boundary(d,-normal,eta[ch],1);escape=w*(1-f)*hit;accounted+=escape
    down=out[:,2]<-1e-8;distance=(ground-pos[:,2])/np.where(down,out[:,2],-1);landing=pos+out*distance[:,None]
    px=np.floor((landing[:,0]/(2*extent)+.5)*size).astype(int);py=np.floor((landing[:,1]/(2*extent)+.5)*size).astype(int)
    valid=down&(distance>0)&hit&(px>=0)&(px<size)&(py>=0)&(py<size)
    np.add.at(field[...,ch],(py[valid],px[valid]),escape[valid]*flux)
    w*=f*hit;d=unit(d-2*np.sum(d*normal,1)[:,None]*normal);pos*=1-1e-5
   error=float(np.max(abs(accounted+w-1)));assert error<1e-9 and lost==0,(name,error,lost)
   stats.append(dict(channel=ch,energy_accounting_max_error=error,lost_intersections=lost,mean_residual=float(w.mean())))
 field=blur(field/((2*extent/size)**2),1.25);assert np.isfinite(field).all() and field.max()>0
 np.save(O/f'{name}_Caustic.npy',field);hdr(O/f'{name}_Caustic.hdr',field[::-1])
 display=field/(1+field);display=np.where(display<.0031308,display*12.92,1.055*display**(1/2.4)-.055)
 Image.fromarray((np.clip(display[::-1],0,1)*255).astype('uint8')).save(O/f'{name}_Caustic.png')
 return dict(name=name,cut=cut,ior=nd,dispersion=disp,absorption=sig,receiver_z_mm=ground,receiver_half_extent_mm=extent,grid=grid,depth=32,stats=stats)
if __name__=='__main__':
 start=time.perf_counter();results=[bake(*p) for p in PROFILES]
 (O/'caustic_manifest.json').write_text(json.dumps(dict(seconds=time.perf_counter()-start,profiles=results,limitations='Fixed upright pose, receiver height and two sampled collimated beams. Rotation/height following in game remains artistic approximation, not recomputed optics.'),indent=2));print('Baked two profile caustics',time.perf_counter()-start)
