"""Within-process A/B: exclude the first two seconds after each 12s switch."""
from pathlib import Path
import csv,json
import numpy as np
R=Path(__file__).resolve().parent;BASE=R/'Evidence/V2/Runs/within'
def main():
 result={}
 for name in ['schedule_within','environment_within']:
  p=BASE/name/'frames.csv'
  final=R/'Evidence/V2/Runs/within_final'/name/'frames.csv'
  if final.exists() and (final.parent/'complete.json').exists():p=final
  if not p.exists() or not (p.parent/'complete.json').exists():continue
  with p.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
  groups={}
  for x in rows:
   elapsed=float(x['Timestamp'])-8;phase=int(elapsed//12)
   if elapsed<0 or phase>=6 or elapsed%12<2:continue
   groups.setdefault(phase,[]).append(x)
  phases=[]
  for phase,rr in sorted(groups.items()):
   stats={'phase':phase,'event':sorted({x['EventMarker'] for x in rr}),'frames':len(rr),'counts':sorted({tuple(int(x[k]) for k in ['AssignedFullCount','AssignedMediumCount','AssignedLowCount','CausticCount']) for x in rr}),'sizes':sorted({(x['InternalWidth'],x['InternalHeight']) for x in rr})}
   for field in ['GpuTimeMs','WallFrameMs','ManagerMs']:
    a=np.array([float(x[field]) for x in rr]);stats[field]={'mean':float(a.mean()),'p50':float(np.percentile(a,50)),'p95':float(np.percentile(a,95))}
   phases.append(stats)
  pairs=[]
  for i in range(3):
   aa=[x for x in phases if x['phase']==i*2];bb=[x for x in phases if x['phase']==i*2+1]
   if not(aa and bb):continue
   a,b=aa[0],bb[0]
   # Both comparisons report the optimized mode's savings relative to baseline.
   baseline,optimized=(b,a) if name=='schedule_within' else (a,b)
   pairs.append({'pair':i+1,'gpu_ms_saved':baseline['GpuTimeMs']['mean']-optimized['GpuTimeMs']['mean'],'gpu_fraction_saved':1-optimized['GpuTimeMs']['mean']/baseline['GpuTimeMs']['mean'],'manager_ms_saved':baseline['ManagerMs']['mean']-optimized['ManagerMs']['mean'],'wall_ms_saved':baseline['WallFrameMs']['mean']-optimized['WallFrameMs']['mean']})
  result[name]={'run_dir':str(p.parent.relative_to(R)),'phases':phases,'pairs':pairs}
 report={'method':'Same process; 8s warmup, 6 alternating 12s phases; first 2s of each phase excluded. Three adjacent pairs, not independent process repetitions.','tests':result,'limits':'No independent GPU timestamp capture. No packaged Shipping build. Temporal or external GPU state drift can still affect adjacent phases.'}
 (R/'Evidence/V2/within_analysis.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
