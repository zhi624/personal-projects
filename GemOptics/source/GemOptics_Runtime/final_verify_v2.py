from pathlib import Path
import subprocess,sys,json,shutil,argparse
parser=argparse.ArgumentParser();parser.add_argument('--tag',default='shipped');parser.add_argument('--skiptrace',action='store_true');args=parser.parse_args()
R=Path(__file__).resolve().parent;EXE='C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe'
log=R/('Evidence/V2/assets_'+args.tag+'.log')
subprocess.run([EXE,str(R/'GemRuntime.uproject'),'-ExecutePythonScript='+str(R/'build_v2_assets.py'),'-unattended','-nosplash','-nosound','-abslog='+str(log)],check=True,timeout=180)
s=log.read_text(encoding='utf8',errors='replace');assert 'GEM_V2_ASSETS_OK' in s and 'Failed to compile Material' not in s and 'Traceback' not in s
subprocess.run([sys.executable,str(R/'run_v2_tests.py'),'--suite','smoke','--tag',args.tag],check=True)
if not args.skiptrace:subprocess.run([sys.executable,str(R/'run_v2_tests.py'),'--suite','trace','--tag','trace_ascii'],check=True)
print('FINAL_V2_FUNCTIONAL_AND_TRACE_COMPLETE',flush=True)
