"""GemOptics V1: deterministic NumPy reference; units are millimetres."""
import json, math, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'
EPS = 1e-5

def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-30)

def geometry(pear=False):
    # Convex 2D hull, homothetic rings: every side is exactly planar.
    t = np.arange(16)*2*np.pi/16
    xy = np.stack([np.sin(t)*(1-.35*np.cos(t)) if pear else np.sin(t), np.cos(t)], axis=1)
    points = sorted(map(tuple, xy))
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lower=[]; upper=[]
    for p in points:
        while len(lower)>1 and cross(lower[-2],lower[-1],p)<=0: lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper)>1 and cross(upper[-2],upper[-1],p)<=0: upper.pop()
        upper.append(p)
    xy=np.array(lower[:-1]+upper[:-1])
    xy[:,0]*=(6 if pear else 3)/np.max(abs(xy[:,0]))
    xy[:,1]*=9 if pear else 3
    # z relative to girdle; total depth 7mm pear, 3.9mm diamond.
    depth=7 if pear else 3.9
    rings=[(.56,.27*depth),(1.,0.),(1.,-.035*depth),(.02,-.73*depth)]
    verts=np.array([[x*s,y*s,z] for s,z in rings for x,y in xy])
    n=len(xy); faces=[list(reversed(range(n))),list(range(3*n,4*n))]
    for r in range(3):
        for i in range(n):
            j=(i+1)%n; faces.append([r*n+i,r*n+j,(r+1)*n+j,(r+1)*n+i])
    planes=[]
    for face in faces:
        a,b,c=verts[face[:3]]; normal=unit(np.cross(b-a,c-a))
        if np.dot(normal,a-verts.mean(0))<0:
            normal=-normal
            face.reverse()  # Keep exported raster mesh winding consistent with planes.
        planes.append([*normal,-np.dot(normal,a)])
    return dict(vertices=verts.tolist(),faces=faces,planes=np.array(planes).tolist())

def intersect(o,d,p):
    """Halfspace slab clipping; valid from outside or inside, n.x+w<=0."""
    a=o@p[:,:3].T+p[:,3]; b=d@p[:,:3].T
    parallel=abs(b)<1e-10
    ts=-a/np.where(parallel,1,b)
    enters=np.where((b<0)&~parallel,ts,-np.inf)
    exits=np.where((b>0)&~parallel,ts,np.inf)
    lo=enters.max(1); hi=exits.min(1)
    outside=lo>EPS
    distance=np.where(outside,lo,hi)
    face=np.where(outside,enters.argmax(1),exits.argmin(1))
    valid=(hi>=np.maximum(lo,0))&(distance>EPS)&~np.any(parallel&(a>EPS),axis=1)
    return distance, p[face,:3], valid

def boundary(d,n,ni,nt):
    """n faces incident medium. Exact unpolarized dielectric Fresnel."""
    ci=np.clip(-np.sum(d*n,axis=-1),0,1)
    eta=ni/nt; st2=eta*eta*(1-ci*ci); tir=st2>=1
    ct=np.sqrt(np.maximum(0,1-st2))
    rs=(ni*ci-nt*ct)/np.maximum(ni*ci+nt*ct,1e-30)
    rp=(nt*ci-ni*ct)/np.maximum(nt*ci+ni*ct,1e-30)
    f=np.where(tir,1,.5*(rs*rs+rp*rp))
    tr=eta*d+(eta*ci-ct)[...,None]*n
    return f,unit(tr),tir

def environment(d,white=False):
    if white: return np.ones_like(d)
    col=np.tile([.025,.035,.06],(len(d),1)) + np.maximum(d[:,2:3],0)*np.array([.1,.12,.15])
    for direction,color,power,width in [([-.5,.3,1],[1,.93,.8],12,90),([.8,-.4,.3],[.7,.9,1],8,150),([-.4,-.7,-.4],[1,1,1],5,70)]:
        s=np.maximum(0,d@unit(np.array(direction)))**width
        col+=s[:,None]*np.array(color)*power
    return col

def render(geo,ior,sigma,bounces=8,size=160,angle=.35,white=False,legacy=False):
    p=np.array(geo['planes']); extent=11 if max(np.array(geo['vertices'])[:,1])>5 else 4.4
    yy,xx=np.mgrid[0:size,0:size]; screen=np.stack([(xx.ravel()+.5-size/2)*2*extent/size,(size/2-yy.ravel()-.5)*2*extent/size,np.zeros(size*size)],axis=1)
    # Camera tilt plus azimuth. Rays and environment both use object coordinates.
    ca,sa=np.cos(angle),np.sin(angle); ct,st=np.cos(.36),np.sin(.36)
    rot=np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]])@np.array([[1,0,0],[0,ct,-st],[0,st,ct]])
    origins=(screen+[0,0,40])@rot.T; dirs=np.tile(np.array([0,0,-1])@rot.T,(len(screen),1))
    t,n,hit=intersect(origins,dirs,p)
    image=environment(dirs,white); idx=np.where(hit)[0]
    residual=np.zeros((len(idx),3)); lost=0; tir_count=0
    for ch in range(3):
        d=dirs[idx]; nn=n[idx]; pos=origins[idx]+t[idx,None]*d
        f,d,tir=boundary(d,nn,1,ior[ch])
        reflected=dirs[idx]-2*np.sum(dirs[idx]*nn,axis=1)[:,None]*nn
        color=f*environment(reflected,white)[:,ch]; weight=1-f
        pos-=nn*EPS*4
        for bounce in range(bounces):
            dist,normal,ok=intersect(pos,d,p)
            lost+=int(np.sum(~ok & (weight>1e-8)))
            dist=np.where(ok,dist,0); weight*=np.exp(-sigma[ch]*dist)
            pos=pos+dist[:,None]*d
            f,out,tir=boundary(d,-normal,ior[ch],1)
            tir_count+=int(np.sum(tir&ok))
            color+=weight*(1-f)*environment(out,white)[:,ch]*ok
            weight*=f*ok
            d=unit(d-2*np.sum(d*normal,axis=1)[:,None]*normal)
            # Regression mode deliberately nudges to the WRONG side after reflection.
            pos+=normal*EPS*4 if legacy else -normal*EPS*4
        image[idx,ch]=color; residual[:,ch]=weight
    stats=dict(lost_intersections=lost,tir_events=tir_count,residual_mean=float(residual.mean()),residual_max=float(residual.max()))
    if white and np.all(np.asarray(sigma)==0):
        stats['furnace_max_per_channel_error']=float(np.max(abs(image[idx]+residual-1)))
    return image.reshape(size,size,3),hit.reshape(size,size),stats

def save_image(path,im):
    # Reinhard tone map, then sRGB transfer (no bloom or fabricated sparkle).
    x=np.maximum(im,0); x=x/(1+x)
    x=np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
    Image.fromarray(np.uint8(np.clip(x,0,1)*255)).save(path)

def run():
    OUT.mkdir(exist_ok=True)
    assets={'diamond':geometry(),'paraiba':geometry(True)}
    (ROOT/'assets.json').write_text(json.dumps(assets),encoding='utf8')
    for name,g in assets.items():
        with (ROOT/(name+'.obj')).open('w') as f:
            for v in g['vertices']: f.write('v '+' '.join(map(str,v))+'\n')
            for face in g['faces']: f.write('f '+' '.join(str(i+1) for i in face)+'\n')
    tests=[]
    def check(name,value,passed): tests.append(dict(name=name,value=value,passed=bool(passed)))
    d=np.array([[0.,0.,-1.]])
    f,_,_=boundary(d,np.array([[0.,0.,1.]]),1,2.417)
    expected=((2.417-1)/(2.417+1))**2
    check('normal Fresnel',float(f[0]),abs(f[0]-expected)<1e-12)
    for deg in [20,30]:
        a=np.deg2rad(deg); f,r,tir=boundary(np.array([[np.sin(a),0,np.cos(a)]]),np.array([[0,0,-1]]),2.417,1)
        check('diamond TIR '+str(deg),bool(tir[0]),bool(tir[0])==(deg==30))
    a=.3; _,r,_=boundary(np.array([[np.sin(a),0,-np.cos(a)]]),np.array([[0,0,1]]),1,1.63)
    err=abs(np.sin(a)-1.63*abs(r[0,0])); check('Snell residual',float(err),err<1e-12)
    check('Beer 2mm sigma=.2',float(np.exp(-.2*2)),abs(np.exp(-.4)-.670320046)<1e-9)
    for name,g in assets.items():
        v=np.array(g['vertices']); p=np.array(g['planes'])
        e=float(np.max(v@p[:,:3].T+p[:,3])); check(name+' halfspace convexity',e,e<1e-8)
        edges={}
        for face in g['faces']:
            for i,j in zip(face,face[1:]+face[:1]):
                key=tuple(sorted([i,j])); edges[key]=edges.get(key,0)+1
        check(name+' closed manifold',len(edges),all(x==2 for x in edges.values()))
        center=v.mean(0)
        winding=[float(np.dot(np.cross(v[f[1]]-v[f[0]],v[f[2]]-v[f[0]]),v[f[0]]-center)) for f in g['faces']]
        check(name+' outward mesh winding',min(winding),min(winding)>0)
    cube=np.array([[1,0,0,-1],[-1,0,0,-1],[0,1,0,-1],[0,-1,0,-1],[0,0,1,-1],[0,0,-1,-1]],float)
    t,_,h=intersect(np.array([[0,0,3],[2,0,3],[0,0,0]],float),np.array([[0,0,-1]]*3,float),cube)
    check('parallel slabs / inside ray',t.tolist(),h.tolist()==[True,False,True] and abs(t[0]-2)<1e-10 and abs(t[2]-1)<1e-10)
    results={}; images={}
    for name,g in assets.items():
        ior=np.array([2.407,2.417,2.435] if name=='diamond' else [1.625,1.63,1.638])
        sigma=np.array([0,0,0] if name=='diamond' else [.26,.015,.035])
        ref,mask,stats=render(g,ior,sigma,64,128)
        save_image(OUT/(name+'_reference.png'),ref)
        results[name]={}
        for depth in [1,3,5,8,12]:
            start=time.perf_counter(); im,_,s=render(g,ior,sigma,depth,128); elapsed=time.perf_counter()-start
            s.update(cpu_seconds=elapsed,linear_rmse_to_64=float(np.sqrt(np.mean((im[mask]-ref[mask])**2))))
            results[name][str(depth)]=s
            save_image(OUT/(name+f'_{depth}.png'),im)
            if depth==8: images[name]=im
            check(name+f' finite nonnegative {depth}',float(im.min()),np.isfinite(im).all() and im.min()>=0)
        im,mask,s=render(g,ior,np.zeros(3),12,96,white=True)
        meanerr=abs(float(im[mask].mean())+s['residual_mean']-1)
        check(name+' white furnace accounted energy',s['furnace_max_per_channel_error'],s['furnace_max_per_channel_error']<1e-10)
        results[name]['furnace']={'mean_energy_error':meanerr,**s}
        shifted,_,_=render(g,ior,sigma,8,128,angle=.48)
        no_disp,_,_=render(g,np.repeat(ior[1],3),sigma,8,128)
        save_image(OUT/(name+'_rotated.png'),shifted); save_image(OUT/(name+'_no_dispersion.png'),no_disp)
        delta=float(np.mean(abs(shifted-images[name]))); chroma=float(np.mean(abs(no_disp-images[name])))
        check(name+' view changes image',delta,delta>1e-4)
        check(name+' dispersion changes image',chroma,chroma>1e-5)
        _,_,bad=render(g,ior,sigma,8,96,legacy=True)
        _,_,good=render(g,ior,sigma,8,96)
        results[name]['offset_regression']={'wrong_side':bad,'fixed_inward':good}
        check(name+' inward offset regression',good['lost_intersections'],good['lost_intersections']==0 and bad['lost_intersections']>0)
    (OUT/'measurements.json').write_text(json.dumps(dict(tests=tests,render=results,platform=__import__('platform').platform(),numpy=np.__version__),indent=2),encoding='utf8')
    sheet=Image.new('RGB',(128*6,170*2),(12,16,24)); draw=ImageDraw.Draw(sheet)
    for row,name in enumerate(assets):
        for col,label in enumerate(['1','3','5','8','12','reference']):
            sheet.paste(Image.open(OUT/(name+'_'+label+'.png')),(col*128,row*170+28))
            draw.text((col*128+5,row*170+8),name+' / '+label,fill='white')
    sheet.save(OUT/'comparison.png')
    print(json.dumps(dict(passed=sum(t['passed'] for t in tests),total=len(tests),render=results),indent=2))
    assert all(t['passed'] for t in tests), 'See results/measurements.json'

if __name__=='__main__': run()
