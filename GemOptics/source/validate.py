"""Independent triangle intersections, convergence and actual GPU image parity."""
import json
import numpy as np
from PIL import Image
from gemoptics import ROOT,OUT,geometry,unit,intersect,render,save_image

def triangles_hit(o,d,g):
    # Moller-Trumbore triangles, independent of halfspace planes.
    v=np.array(g['vertices']); ts=np.full(len(o),np.inf)
    for face in g['faces']:
        for k in range(1,len(face)-1):
            a,b,c=v[[face[0],face[k],face[k+1]]];e1=b-a;e2=c-a
            h=np.cross(d,e2);det=h@e1;valid=abs(det)>1e-12
            inv=np.where(valid,1/np.where(valid,det,1),0)
            s=o-a;u=inv*np.sum(s*h,axis=1);q=np.cross(s,e1)
            w=inv*np.sum(d*q,axis=1);t=inv*(q@e2)
            ok=valid&(u>=-1e-10)&(w>=-1e-10)&(u+w<=1+1e-10)&(t>1e-5)
            ts=np.minimum(ts,np.where(ok,t,np.inf))
    return ts

def main():
    rng=np.random.default_rng(42);result={}
    for name,pear in [('diamond',False),('paraiba',True)]:
        g=geometry(pear);o=unit(rng.normal(size=(4000,3)))*30
        d=unit(rng.normal(size=(4000,3))*3-o)
        t,n,h=intersect(o,d,np.array(g['planes']));tri=triangles_hit(o,d,g)
        mismatch=int(np.sum(h!=np.isfinite(tri)));err=float(np.max(abs(t[h]-tri[h])))
        assert mismatch==0 and err<1e-8
        ior=np.array([1.625,1.63,1.638] if pear else [2.407,2.417,2.435]);sigma=np.array([.26,.015,.035] if pear else [0,0,0])
        im64,mask,s64=render(g,ior,sigma,64,128)
        im256,_,s256=render(g,ior,sigma,256,128)
        save_image(OUT/(name+'_256.png'),im256)
        result[name]={'triangle_random_rays':4000,'hit_mismatches':mismatch,'max_distance_error_mm':err,'rmse_64_to_256':float(np.sqrt(np.mean((im64[mask]-im256[mask])**2))),'residual64':s64,'residual256':s256}
    path=OUT/'browser.png'
    if path.exists():
        image=np.array(Image.open(path).convert('RGB'))/255
        size=image.shape[0]
        cpu,_,_=render(geometry(True),np.array([1.625,1.63,1.638]),np.array([.26,.015,.035]),12,size)
        save_image(OUT/'parity_cpu.png',cpu)
        quant=np.array(Image.open(OUT/'parity_cpu.png'))/255
        error=abs(image-quant)
        result['gpu_parity']={'case':'paraiba 12 / angle .35 / RGB / absorption 1','size':size,'display_rgb_mae':float(error.mean()),'max_channel_error':float(error.max()),'fraction_channels_over_2_levels':float(np.mean(error>2/255))}
        assert error.mean()<.015, result['gpu_parity']
    (OUT/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
