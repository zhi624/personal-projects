import json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
report=json.loads((OUT/'browser.json').read_text())
assert 'error' not in report,report
assert all(x['gl_error']==0 and x['nonzero_channels']>0 for x in report['rows'])
load=lambda name:np.array(Image.open(OUT/(name+'.png')).convert('RGB'),dtype=float)/255
close=load('close');off=load('no_bloom');neutral=load('no_dispersion')
checks={'bloom_display_mae':float(np.mean(abs(close-off))),'dispersion_display_mae':float(np.mean(abs(close-neutral))),'pose_display_mae':float(np.mean(abs(load('wide')-load('tilted')))),'bloom_increases_mean':bool(close.mean()>off.mean())}
assert checks['bloom_display_mae']>1e-5 and checks['dispersion_display_mae']>1e-5 and checks['pose_display_mae']>1e-5 and checks['bloom_increases_mean']
num=json.loads((OUT/'numerical.json').read_text())
checks['max_photon_accounting_error']=max(x['max_accounting_error'] for case in ['base','no_dispersion','tilted'] for x in num[case]['paths'])
checks['lost_photon_intersections']=sum(x['lost_intersections'] for case in ['base','no_dispersion','tilted'] for x in num[case]['paths'])
assert checks['max_photon_accounting_error']<1e-10 and checks['lost_photon_intersections']==0
(OUT/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
print(json.dumps(checks,indent=2))
