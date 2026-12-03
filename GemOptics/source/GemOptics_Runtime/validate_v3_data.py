from pathlib import Path
import numpy as np,json,zipfile,hashlib
R=Path(__file__).resolve().parent;G=R/'GeneratedV3';E=R/'Evidence/V3';m=json.loads((G/'manifest.json').read_text());checks={}
for p in m['profiles']:
 name=p['name'];a=np.load(G/(name+'_frames.npy'));n=p['tile_pixels'];b=p['border'];block=n+2*b
 raw=np.fromfile(G/(name+'_PoseAtlas.rgba16f'),dtype='<f2').reshape(block*6,block*8,4).astype(np.float32)
 assert a.shape==(48,n,n,3) and np.isfinite(raw).all() and (a>=0).all()
 maxerr=0
 for i in range(48):
  row,col=divmod(i,8);actual=raw[row*block+b:row*block+b+n,col*block+b:col*block+b+n,:3];expected=a[i,::-1]
  err=np.abs(actual-expected);maxerr=max(maxerr,float(err.max()));assert np.all(err<1e-6+np.abs(expected)*.001)
 assert all(x['lost']==0 and x['energy_error']<1e-8 for x in p['statistics'])
 checks[name]={'frames':48,'finite':True,'exact_keys_match_float16_atlas':True,'max_float16_absolute_error':maxerr,'withheld_relative_l1':p['withheld_relative_l1'],'raw_atlas_bytes':p['raw_atlas_bytes']}
snapshot=next(E.glob('before_v3_*.zip'))
with zipfile.ZipFile(snapshot) as z:
 checks['v2_map_unchanged']=(R/'Content/GemOptics/RuntimeV2/GemDemoV2.umap').read_bytes()==z.read('Content/GemOptics/RuntimeV2/GemDemoV2.umap')
assert checks['v2_map_unchanged']
(E/'numerical.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
