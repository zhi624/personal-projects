from pathlib import Path
import subprocess,time,json,csv,hashlib,argparse,shutil
R=Path(__file__).resolve().parent
def run(name,level,flags,duration=32,warmup=1):
 d=R/'Evidence/V3/Runs'/name;d.mkdir(parents=True,exist_ok=True);frames=d/'frames.csv';assert not frames.exists(),name
 exe='C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe'
 args=[exe,str(R/'GemRuntime.uproject'),level,'-game','-windowed','-ResX=1280','-ResY=720','-unattended','-nosplash','-nosound','-novsync','-GemFreezeMotion','-GemAutoQuit','-GemBuild=V3',f'-GemRun={name}',f'-GemCase={name}',f'-GemPerf={frames.as_posix()}',f'-GemWarmup={warmup}',f'-GemDuration={duration}',f'-abslog={(d/"runtime.log").as_posix()}']+flags
 config={'args':args,'dll_sha256':hashlib.sha256((R/'Binaries/Win64/UnrealEditor-GemRuntime.dll').read_bytes()).hexdigest(),'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'Source/GemRuntime').glob('*') if p.is_file()},'started_unix':time.time()}
 (d/'config.json').write_text(json.dumps(config,indent=2),encoding='utf8');print('START',name,flush=True)
 with (d/'stdout.log').open('w') as output:
  p=subprocess.Popen(args,stdout=output,stderr=subprocess.STDOUT);t=time.monotonic()
  try:
   while p.poll() is None:
    if time.monotonic()-t>150:raise RuntimeError('Engine timeout')
    time.sleep(1)
  except BaseException:p.terminate();p.wait(timeout=20);raise
 assert p.returncode==0,(name,p.returncode)
 with frames.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
 assert len(rows)>100 and not any(None in x for x in rows)
 checkfile='v3_checks.json' if '-GemV3Test' in flags else 'functional.json'
 checks=json.loads((d/checkfile).read_text());assert checks['all_pass'],checks
 (d/'complete.json').write_text(json.dumps({'frames':len(rows),'checks':checks,'elapsed':time.monotonic()-t},indent=2));print('PASS',name,len(rows),flush=True)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--tag',default='v3_first');parser.add_argument('--regression',action='store_true');a=parser.parse_args()
 run(a.tag,'/Game/GemOptics/RuntimeV3/GemDemoV3',['-GemV3Test','-GemV3Shots'])
 if a.regression:run(a.tag+'_v2','/Game/GemOptics/RuntimeV2/GemDemoV2',['-GemFunctional','-GemScreenshots'],duration=8,warmup=0)
