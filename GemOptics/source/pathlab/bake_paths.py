"""Small view-conditioned path-cache experiment; not a universal 4D asset."""
from pathlib import Path
import sys,json,time
import numpy as np
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent))
from gemoptics import geometry,intersect,boundary,unit,EPS
W,H,K=384,216,8
ANGLES=[-.2,.1,.4]
IOR=[2.407,2.417,2.435]

def bake():
    start=time.perf_counter();out=R/'data';out.mkdir(exist_ok=True)
    g=geometry();p=np.array(g['planes']);views=[]
    for angle in ANGLES:
        eye=np.array([17*np.sin(angle),-17*np.cos(angle),6.5]);forward=unit(np.array([0,0,-.7])-eye)
        right=unit(np.cross(forward,[0,0,1]));up=np.cross(right,forward)
        y,x=np.mgrid[0:H,0:W];uv=np.stack([(x.ravel()+.5)/W*2-1,(y.ravel()+.5)/H*2-1],1)
        o=eye+uv[:,0,None]*right*2.65*W/H+uv[:,1,None]*up*2.65;d=np.broadcast_to(forward,o.shape)
        t,n,hit=intersect(o,d,p);ids=np.where(hit)[0];first=o[ids]+t[ids,None]*d[ids]
        dirs=[];weights=[];lengths=[];stats=[]
        for ch,ior in enumerate(IOR):
            f,rd,_=boundary(d[ids],n[ids],1,ior)
            dd=[d[ids]-2*np.sum(d[ids]*n[ids],axis=1)[:,None]*n[ids]];ww=[f];ll=[np.zeros(len(ids))]
            pos=first-n[ids]*4*EPS;weight=1-f;travel=np.zeros(len(ids));lost=0
            for b in range(32):
                dist,normal,ok=intersect(pos,rd,p);lost+=int(np.sum(~ok&(weight>1e-7)))
                dist=np.where(ok,dist,0);pos+=dist[:,None]*rd;travel+=dist
                f,tr,_=boundary(rd,-normal,ior,1)
                dd.append(tr);ww.append(weight*(1-f)*ok);ll.append(travel.copy())
                weight*=f*ok;rd=unit(rd-2*np.sum(rd*normal,axis=1)[:,None]*normal);pos-=normal*4*EPS
            allw=np.stack(ww,1);order=np.argsort(-allw,axis=1)[:,:K]
            selected=np.take_along_axis(allw,order,axis=1)
            alld=np.stack(dd,1);alll=np.stack(ll,1)
            packed=np.zeros((K,H*W,4),dtype=np.float16);lens=np.zeros((K,H*W),dtype=np.float16)
            for k in range(K):
                packed[k,ids,:3]=alld[np.arange(len(ids)),order[:,k]]
                packed[k,ids,3]=selected[:,k]
                lens[k,ids]=alll[np.arange(len(ids)),order[:,k]]
            dirs.append(packed.reshape(K,H,W,4));lengths.append(lens.reshape(K,H,W))
            stats.append({'channel':ch,'lost_intersections':lost,'mean_residual_at_32':float(weight.mean()),'discarded_escape_weight_top8_mean':float((allw.sum(1)-selected.sum(1)).mean()),'discarded_escape_weight_top4_mean':float((allw.sum(1)-selected[:,:4].sum(1)).mean())})
        a=np.concatenate(dirs);l=np.concatenate(lengths)
        vi=len(views);a.astype('<f2').tofile(out/f'directions_{vi}.bin');l.astype('<f2').tofile(out/f'lengths_{vi}.bin')
        views.append({'angle':angle,'channels':stats,'bytes':a.nbytes+l.nbytes})
    manifest={'width':W,'height':H,'paths':K,'depth':32,'ior':IOR,'views':views,'planes':g['planes'],'seconds':time.perf_counter()-start,'format':'RGBA16F direction.xyz + weight; R16F path length in mm; 24 array layers per view','constraints':'Fixed cut, IOR, orthographic framing and elevation; only sampled camera azimuths. Top-weight paths retained, not complete transport.'}
    (R/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8');print(json.dumps({'seconds':manifest['seconds'],'raw_MB':sum(v['bytes'] for v in views)/1e6,'views':views},indent=2))
if __name__=='__main__':bake()
