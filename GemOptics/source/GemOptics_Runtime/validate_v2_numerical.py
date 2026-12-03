from pathlib import Path
import json,zipfile,hashlib
import numpy as np
R=Path(__file__).resolve().parent;g=json.loads((R/'GeneratedV2/geometry.json').read_text());checks={}
for name,x in g.items():
 v=np.array(x['vertices']);p=np.array(x['planes']);f=np.array(x['faces'])
 violation=float(np.max(v@p[:,:3].T+p[:,3]));area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
 assert violation<3e-6 and area.min()>1e-8
 edges={}
 for tri in f:
  for a,b in [(tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])]:edges[tuple(sorted([int(a),int(b)]))]=edges.get(tuple(sorted([int(a),int(b)])),0)+1
 assert set(edges.values())=={2},name
 checks[name]={'closed_manifold_edges':True,'hull_max_violation_mm':violation,'minimum_triangle_area_mm2':float(area.min()),'planes':len(p),'vertices':len(v)}
for name in ['DiamondRound','ParaibaPear']:
 a=np.load(R/'GeneratedV2'/f'{name}_Caustic.npy');assert np.isfinite(a).all() and a.min()>=0 and a.max()>0
 checks[name]={'finite_nonnegative_caustic':True,'peak':float(a.max())}
wl=np.array([656.3,587.6,486.1]);ior=2.417+.044/1.910388519314808e-6*(1/wl**2-1/587.6**2)
checks['diamond_rgb_ior']=ior.tolist()
snapshot=next((R/'Evidence/V2').glob('before_v2_*.zip'))
with zipfile.ZipFile(snapshot) as z:
 name='Content/GemOptics/Runtime/MultiGemDemo.umap';checks['original_demo_restored_byte_identical']=(R/name).read_bytes()==z.read(name)
assert checks['original_demo_restored_byte_identical']
(R/'Evidence/V2/numerical_validation.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
