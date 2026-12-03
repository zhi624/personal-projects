"""Forward, RGB-split photon tracing for GemOptics FireLab. Units mm.
No painted rays: each caustic sample comes from an exit ray/plane intersection.
"""
import sys,json,time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from gemoptics import geometry,unit,intersect,boundary,EPS
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
IOR=np.array([2.407,2.417,2.435])
LIGHTS=[dict(direction=[-.45,-.2,.87],color=[1,1,1],flux=1.),dict(direction=[.5,-.4,.6],color=[.025,.32,1],flux=.60)]

def blur(a,sigma=1.25):
    radius=int(np.ceil(sigma*3));x=np.arange(-radius,radius+1)
    k=np.exp(-x*x/(2*sigma*sigma));k/=k.sum()
    for axis in [0,1]:
        pad=[(0,0)]*3;pad[axis]=(radius,radius)
        padded=np.pad(a,pad);b=np.zeros_like(a)
        for i,w in enumerate(k):
            sl=[slice(None)]*3;sl[axis]=slice(i,i+a.shape[axis]);b+=w*padded[tuple(sl)]
        a=b
    return a

def photons(planes,grid=224,depth=48,dispersion=True,spin=0.):
    size=512;extent=15.;ground=-3.10
    field=np.zeros((size,size,3));stats=[]
    q=(np.arange(grid)+.5)/grid*8-4;yy,xx=np.meshgrid(q,q,indexing='ij')
    for light_id,light in enumerate(LIGHTS):
        ld=unit(np.array(light['direction']));d0=-ld
        a=unit(np.cross(ld,[0,1,0]));b=np.cross(ld,a)
        o=ld*12+xx.ravel()[:,None]*a+yy.ravel()[:,None]*b
        d=np.broadcast_to(d0,o.shape).copy()
        entry_t,n,hit=intersect(o,d,planes);ids=np.where(hit)[0]
        for ch in range(3):
            eta=IOR[ch] if dispersion else IOR[1]
            f,rd,_=boundary(d[ids],n[ids],1.,eta)
            w=1-f;pos=o[ids]+entry_t[ids,None]*d[ids]-n[ids]*4*EPS
            accounted=f.copy();floor_power=0.;outside=0.;upward=0.;lost=0
            photon_flux=64/(grid*grid)*light['flux']*light['color'][ch]
            for bounce in range(depth):
                t,normal,ok=intersect(pos,rd,planes)
                lost+=int(np.sum(~ok&(w>1e-8)))
                t=np.where(ok,t,0);pos+=t[:,None]*rd
                f,out,tir=boundary(rd,-normal,eta,1.)
                escape=w*(1-f)*ok
                accounted+=escape
                down=out[:,2]<-1e-8
                dist=(ground-pos[:,2])/np.where(down,out[:,2],-1)
                landing=pos+out*dist[:,None]
                valid=down&(dist>0)&ok
                px=np.floor((landing[:,0]/(2*extent)+.5)*size).astype(int)
                py=np.floor((landing[:,1]/(2*extent)+.5)*size).astype(int)
                inside=(px>=0)&(px<size)&(py>=0)&(py<size)
                keep=valid&inside
                np.add.at(field[:,:,ch],(py[keep],px[keep]),escape[keep]*photon_flux)
                floor_power+=float(np.sum(escape[keep])*photon_flux)
                outside+=float(np.sum(escape[valid&~inside])*photon_flux)
                upward+=float(np.sum(escape[~valid])*photon_flux)
                w*=f*ok;rd=unit(rd-2*np.sum(rd*normal,axis=1)[:,None]*normal);pos-=normal*4*EPS
            error=float(np.max(abs(accounted+w-1)))
            assert error<1e-10 and lost==0,(error,lost)
            stats.append(dict(light=light_id,channel=ch,launched=grid*grid,hit=len(ids),floor_flux=floor_power,outside_receiver_flux=outside,upward_flux=upward,residual_flux=float(w.sum()*photon_flux),max_accounting_error=error,lost_intersections=lost))
    field/=((2*extent/size)**2)
    before=field.sum((0,1)).copy();field=blur(field)
    assert np.isfinite(field).all() and np.min(field)>=0
    return field,dict(grid=grid,depth=depth,receiver_extent_mm=extent,receiver_z_mm=ground,light_model='collimated beams, 8x8 mm launch area, deterministic grid',normalization='incident irradiance times launch area / ray count; divide deposited flux by cell area',blur_sigma_texels=1.25,blur_energy_fraction=(field.sum((0,1))/np.maximum(before,1e-30)).tolist(),paths=stats)

def save(name,a):
    np.save(OUT/(name+'.npy'),a)
    rgba=np.concatenate([a,np.ones((*a.shape[:2],1))],axis=2).astype('<f4')
    rgba.tofile(OUT/(name+'.bin'))
    x=np.maximum(a,0);x=x/(1+x);x=np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
    Image.fromarray(np.uint8(np.clip(x[::-1],0,1)*255)).save(OUT/(name+'.png'))

def main():
    start=time.perf_counter();geo=geometry();p=np.array(geo['planes'])
    field,stats=photons(p);save('caustic',field)
    nodisp,s0=photons(p,grid=160,dispersion=False);save('caustic_no_dispersion',nodisp)
    # A genuine second geometry orientation, not rotating an existing map.
    ang=.18;c,s=np.cos(ang),np.sin(ang);r=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    tilted=p.copy();tilted[:,:3]=p[:,:3]@r.T
    rotated,s1=photons(tilted,grid=160);save('caustic_tilted',rotated)
    # Deterministic repeatability at lower resolution and equal-budget dispersion control.
    a,sa=photons(p,grid=64,depth=12);b,sb=photons(p,grid=64,depth=12)
    neutral,_=photons(p,grid=64,depth=12,dispersion=False)
    repeat=float(np.max(abs(a-b)));assert repeat==0
    delta=float(np.mean(abs(a-neutral)));assert delta>1e-6
    checks=dict(repeat_max_error=repeat,equal_budget_dispersion_mae=delta,tilt_changes_distribution=float(np.mean(abs(field-rotated))),finite_nonnegative=True)
    (ROOT/'scene.json').write_text(json.dumps(dict(geometry=geo,ior=IOR.tolist(),lights=LIGHTS)),encoding='utf8')
    (OUT/'numerical.json').write_text(json.dumps(dict(base=stats,no_dispersion=s0,tilted=s1,checks=checks,seconds=time.perf_counter()-start),indent=2),encoding='utf8')
    print(json.dumps(checks),flush=True)

if __name__=='__main__':main()
