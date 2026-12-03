"""Sequential UE runs with preflight validation; never run two render jobs at once."""
from pathlib import Path
import subprocess,time,json,csv,hashlib,argparse,shutil
R=Path(__file__).resolve().parent;OUT=R/'Evidence/V2/Runs';OUT.mkdir(exist_ok=True)
EXE=Path('C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe')
def run(name,extra,duration=18,warmup=8):
 d=OUT/name;d.mkdir(exist_ok=True);perf=d/'frames.csv'
 assert not perf.exists(),f'Refusing to overwrite {perf}'
 args=[str(EXE),str(R/'GemRuntime.uproject'),'/Game/GemOptics/RuntimeV2/GemDemoV2','-game','-windowed','-ResX=1280','-ResY=720','-unattended','-nosplash','-nosound','-novsync',f'-GemPerf={perf.as_posix()}',f'-GemRun={name}',f'-GemCase={name}','-GemBuild=V2',f'-GemWarmup={warmup}',f'-GemDuration={duration}','-GemAutoQuit','-GemFreezeMotion',f'-abslog={(d/"runtime.log").as_posix()}']+extra
 cfg=dict(requested=args,dll_sha256=hashlib.sha256((R/'Binaries/Win64/UnrealEditor-GemRuntime.dll').read_bytes()).hexdigest(),source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (R/'Source/GemRuntime').glob('*') if f.is_file()},started_unix=time.time())
 (d/'config.json').write_text(json.dumps(cfg,indent=2),encoding='utf8')
 print('START',name,flush=True)
 hw=None;hwout=None
 if shutil.which('nvidia-smi'):
  hwout=(d/'hardware.csv').open('w')
  hw=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,pstate,clocks.sm,power.draw,temperature.gpu,utilization.gpu,memory.used','--format=csv','-l','1'],stdout=hwout,stderr=subprocess.DEVNULL)
 with (d/'stdout.log').open('w',encoding='utf8') as output:
  p=subprocess.Popen(args,stdout=output,stderr=subprocess.STDOUT)
  start=time.monotonic();seen=False
  try:
   while p.poll() is None:
    elapsed=time.monotonic()-start
    if perf.exists() and perf.stat().st_size>1000:seen=True
    if elapsed>90 and not seen:raise RuntimeError('Preflight: no CSV data after 90 seconds')
    if elapsed>max(150,duration+warmup+90):raise RuntimeError('Run timeout')
    time.sleep(1)
  except Exception:
   p.terminate();p.wait(timeout=20);raise
  finally:
   if hw:hw.terminate();hw.wait(timeout=10);hwout.close()
 with perf.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
 assert len(rows)>100,(name,len(rows))
 assert all(row['GpuTimeMs'] and row['InternalWidth'] for row in rows),(name,'missing timing or view rect')
 assert not any(None in row for row in rows),'truncated CSV row'
 if '-GemFunctional' in extra:assert json.loads((d/'functional.json').read_text())['all_pass']
 (d/'complete.json').write_text(json.dumps(dict(rows=len(rows),returncode=p.returncode,elapsed=time.monotonic()-start,ended_unix=time.time()),indent=2))
 print('DONE',name,len(rows),'frames',flush=True)
def main():
 global OUT
 parser=argparse.ArgumentParser();parser.add_argument('--suite',choices=['smoke','perf','visual','shots','within','trace','schedule'],default='smoke');parser.add_argument('--tag',default='');a=parser.parse_args()
 if a.tag:OUT=OUT/a.tag;OUT.mkdir(exist_ok=True)
 if a.suite=='smoke':
  run('functional',['-GemFunctional','-GemScreenshots'],duration=7,warmup=0)
  run('half_resolution',['-GemScreenPct=50','-GemTestCount=1'],duration=5,warmup=4)
 elif a.suite=='visual':run('visual',[],duration=180,warmup=0)
 elif a.suite=='shots':
  run('functional_shots',['-GemFunctional','-GemScreenshots'],duration=8,warmup=0)
  run('analytic_shot',['-GemTestCount=1','-GemBounces=32','-GemScreenshots'],duration=8,warmup=0)
  run('cache_shot',['-GemTestCount=1','-GemBounces=32','-GemScreenshots','-GemBakedEnvironment'],duration=8,warmup=0)
 elif a.suite=='within':
  run('schedule_within',['-GemTestCount=100','-GemScheduleAB'],duration=72,warmup=8)
  run('environment_within',['-GemTestCount=1','-GemBounces=32','-GemEnvironmentAB'],duration=72,warmup=8)
 elif a.suite=='schedule':run('schedule_within',['-GemTestCount=100','-GemScheduleAB'],duration=72,warmup=8)
 elif a.suite=='trace':
  trace=Path(__import__('tempfile').gettempdir())/'GemOpticsV2Trace_20261203/trace.utrace';trace.parent.mkdir(exist_ok=True)
  run('gpu_trace',['-GemTestCount=1','-trace=cpu,gpu,frame,bookmark','-tracefile='+trace.as_posix()],duration=10,warmup=5)
  assert trace.exists() and trace.stat().st_size>1000,'Trace output missing'
  shutil.copy2(trace,OUT/'gpu_trace/trace.utrace')
 else:
  for i in range(3):
   modes=[('cadence',[]),('everyframe',['-GemEveryFrameQuality'])]
   if i%2:modes.reverse()
   for name,flags in modes:run(f'{name}_r{i+1}',['-GemTestCount=100']+flags)
  for i in range(3):
   modes=[('analytic',[]),('envcache',['-GemBakedEnvironment'])]
   if i%2:modes.reverse()
   for name,flags in modes:run(f'{name}_r{i+1}',['-GemTestCount=1','-GemBounces=32']+flags)
if __name__=='__main__':main()
