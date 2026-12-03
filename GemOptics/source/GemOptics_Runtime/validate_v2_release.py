"""Build the isolated demo, verify normal viewport captures, then run paired pilots."""
from pathlib import Path
import subprocess,sys,json
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent
exe='C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe'
log=R/'Evidence/V2/assets_release.log'
subprocess.run([exe,str(R/'GemRuntime.uproject'),'-ExecutePythonScript='+str(R/'build_v2_assets.py'),'-unattended','-nosplash','-nosound','-abslog='+str(log)],check=True,timeout=180)
s=log.read_text(encoding='utf8',errors='replace');assert 'GEM_V2_ASSETS_OK' in s and 'Failed to compile Material' not in s and 'Traceback' not in s
subprocess.run([sys.executable,str(R/'run_v2_tests.py'),'--suite','shots','--tag','release'],check=True)
for name in ['functional_shots','analytic_shot','cache_shot']:
 p=R/'Evidence/V2/Runs/release'/name/'main.png';a=np.asarray(Image.open(p).convert('RGB'))
 assert (a.max(2)>64).sum()>1000,('Missing visible image signal',name)
print('Visible viewport captures passed; starting paired performance pilots.',flush=True)
subprocess.run([sys.executable,str(R/'run_v2_tests.py'),'--suite','perf','--tag','release'],check=True)
print('V2_RELEASE_TESTS_COMPLETE',flush=True)
