"""Analyze saved WebGL screenshots; exclude the shared black background."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw

R=Path(__file__).resolve().parent
report=json.loads((R/'results/browser.json').read_text(encoding='utf8'))
manifest=json.loads((R/'manifest.json').read_text(encoding='utf8'))
rows=[]
for row in report['rows']:
    a=np.asarray(Image.open(R/'results'/f"{row['name']}.png").convert('RGB'),dtype=float)/255
    left,right=a[:,:384],a[:,384:]
    mask=np.maximum(left.max(2),right.max(2))>8/255
    e=np.abs(left-right)
    rows.append(dict(name=row['name'],foreground_pixels=int(mask.sum()),
        foreground_mae=float(e[mask].mean()),max_error=float(e.max()),
        foreground_fraction_channels_over_005=float((e[mask]>.05).mean()),
        pixels_any_channel_over_05=int((e.max(2)>.5).sum())))
valid=[]
for f in sorted((R/'data').glob('*.bin')):
    a=np.fromfile(f,dtype='<f2')
    valid.append(dict(file=f.name,bytes=f.stat().st_size,finite=bool(np.isfinite(a).all())))
result=dict(foreground_definition='Union of RGB maxima > 8/255 in either image; display-space RGB MAE, not physical energy error.',rows=rows,data_checks=valid,
    speed_ratio=report['realtime']['median_ms']/report['cached']['median_ms'],
    raw_MiB=report['raw_gpu_data_bytes']/1048576,
    note='Results are for this browser, 384x216 per method. No UE runtime tests.')
(R/'results/analysis.json').write_text(json.dumps(result,indent=2),encoding='utf8')

# A report figure using the unchanged captured render pixels.
names=['exact8','exact4','relight','absorption','unseen_nearest','unseen_blend']
sheet=Image.new('RGB',(768,6*247+38),'#0b121c');d=ImageDraw.Draw(sheet)
d.text((12,12),'LEFT: live 32 bounces     |     RIGHT: baked paths (same lighting)',fill='white')
for i,name in enumerate(names):
    y=38+i*247
    d.text((12,y+5),f"{name}  |  foreground MAE {rows[i]['foreground_mae']:.6f}",fill='#bce2ff')
    sheet.paste(Image.open(R/'results'/f'{name}.png').convert('RGB'),(0,y+28))
sheet.save(R/'results/contact_sheet.png')
print(json.dumps(result,indent=2))
