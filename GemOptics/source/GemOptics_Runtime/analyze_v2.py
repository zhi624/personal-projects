"""Summarize per-run repetitions, not a pooled pseudo-replicated frame population."""
from pathlib import Path
import csv,json,statistics
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;BASE=R/'Evidence/V2/Runs/release'
def describe(a):
 a=np.array(a,dtype=float);return {'mean':float(a.mean()),'p50':float(np.percentile(a,50)),'p95':float(np.percentile(a,95)),'p99':float(np.percentile(a,99))}
def run(d):
 with (d/'frames.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
 result={'rows':len(rows),'duration_recorded_s':float(rows[-1]['Timestamp'])-float(rows[0]['Timestamp']),'internal_sizes':sorted({(x['InternalWidth'],x['InternalHeight']) for x in rows}),
  'assigned_counts':sorted({(int(x['AssignedFullCount']),int(x['AssignedMediumCount']),int(x['AssignedLowCount']),int(x['CausticCount'])) for x in rows}),
  'candidate_visible':sorted({int(x['CandidateVisibleCount']) for x in rows}),
  'quality_switches':sum(int(x['QualitySwitchCount']) for x in rows),
  'gpu_freshness_is_unknown':all(x['GpuSampleFresh']=='' for x in rows)}
 for field in ['WallFrameMs','GpuTimeMs','GameMs','RenderMs','ManagerMs']:result[field]=describe([x[field] for x in rows])
 result['long_frames']={str(t):sum(float(x['WallFrameMs'])>t for x in rows) for t in [16.667,33.333,50,100]}
 return result
def compare_images():
 a=BASE/'analytic_shot/main.png';b=BASE/'cache_shot/main.png'
 if not(a.exists() and b.exists()):return None
 left=np.asarray(Image.open(a).convert('RGB'),dtype=float)/255;right=np.asarray(Image.open(b).convert('RGB'),dtype=float)/255
 mask=np.maximum(left.max(2),right.max(2))>8/255;e=np.abs(left-right)
 image_result={'display_mae_full':float(e.mean()),'foreground_mae':float(e[mask].mean()),'max_channel_error':float(e.max()),'foreground_pixels':int(mask.sum()),'foreground_fraction_channels_over_005':float((e[mask]>.05).mean()),'mask':'union RGB max >8/255; includes shared background and bloom when visible; display-space, not physical energy'}
 # Project the known stationary Round mesh to isolate gemstone pixels from shared caustics.
 geometry=json.loads((R/'GeneratedV2/geometry.json').read_text())['Round'];vertices=np.array(geometry['vertices'])*4+[0,0,8.6]
 eye=np.array([0,-110,70]);f=np.array([0,25,0])-eye;f=f/np.linalg.norm(f);right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,f);v=vertices-eye;z=v@f;focal=640/np.tan(np.deg2rad(25))
 points=sorted(map(tuple,np.stack([640+(v@right)/z*focal,360-(v@up)/z*focal],1)))
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 hull=[]
 for seq in [points,points[::-1]]:
  part=[]
  for pt in seq:
   while len(part)>1 and cross(part[-2],part[-1],pt)<=0:part.pop()
   part.append(pt)
  hull+=part[:-1]
 gemmask=Image.new('1',(1280,720));ImageDraw.Draw(gemmask).polygon(hull,fill=1);gemmask=np.asarray(gemmask,dtype=bool)
 image_result['projected_gem_mask_pixels']=int(gemmask.sum());image_result['gem_mae']=float(e[gemmask].mean());image_result['gem_fraction_channels_over_005']=float((e[gemmask]>.05).mean())
 image_result['gem_mask_note']='Projected known Round mesh at fixed test transform; polygon edge rasterization is approximate.'
 sheet=Image.new('RGB',(1280,2*720+64),'#0b121c');draw=ImageDraw.Draw(sheet)
 for i,(path,label) in enumerate([(a,'UE analytic environment'),(b,'UE baked environment (same optical paths)')]):draw.text((12,i*752+10),label,fill='white');sheet.paste(Image.open(path).convert('RGB'),(0,i*752+32))
 sheet.save(R/'Evidence/V2/environment_comparison.png')
 return image_result
def main():
 data={d.name:run(d) for d in BASE.iterdir() if d.is_dir() and (d/'complete.json').exists()}
 pairs={}
 for left,right in [('everyframe','cadence'),('analytic','envcache')]:
  p=[]
  for i in range(1,4):
   if f'{left}_r{i}' not in data or f'{right}_r{i}' not in data:continue
   a,b=data[f'{left}_r{i}'],data[f'{right}_r{i}']
   p.append({'round':i,'gpu_ms_saved':a['GpuTimeMs']['mean']-b['GpuTimeMs']['mean'],'gpu_fraction_saved':1-b['GpuTimeMs']['mean']/a['GpuTimeMs']['mean'],'manager_ms_saved':a['ManagerMs']['mean']-b['ManagerMs']['mean'],'wall_ms_saved':a['WallFrameMs']['mean']-b['WallFrameMs']['mean']})
  pairs[f'{left}_vs_{right}']=p
 report={'runs':data,'paired_repetitions':pairs,'images':compare_images(),'limitations':['Short 8-second warmup + 18-second collection pilots, three repetitions per setting; not final 30/120-second certification.','Windows Development editor module -game, not a packaged shipping build.','Latest completed GPU span is asynchronous; freshness unknown.','GPU workload reductions are not automatically FPS improvements.','No arbitrary-view internal path LUT is used.']}
 (R/'Evidence/V2/analysis.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps({'complete_runs':len(data),'pairs':pairs,'images':report['images']},indent=2))
if __name__=='__main__':main()
