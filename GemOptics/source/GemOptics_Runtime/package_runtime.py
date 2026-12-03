from pathlib import Path
import json,shutil,zipfile,hashlib
R=Path(__file__).resolve().parent
e=R/'Evidence';e.mkdir(exist_ok=True)
checks=[]
for count in [1,10,30,100]:
    p=R/'Saved'/f'GemSmoke_{count}.json';d=json.loads(p.read_text());assert d['count']==count and d['budget_ok'];assert d['moving_actors_observed']>0
    checks.append(d);shutil.copy2(p,e/p.name)
for name in ['MultiGem.png','editor_runtime_checks.json','build_runtime.log','demo.log','cleanup.log','game_1.log','game_10.log','game_30.log','game_100.log','game_100_final.log']:
    shutil.copy2(R/name,e/name)
assert 'Result: Succeeded' in (R/'build_runtime.log').read_text(errors='replace')
assert 'RUNTIME_CAPTURE_ACTORS_REMOVED' in (R/'cleanup.log').read_text(errors='replace')
for p in (R/'Saved/Profiling/CSV').glob('*.csv'):
    shutil.copy2(p,e/p.name)
(e/'summary.json').write_text(json.dumps({'game_mode_checks':checks,'editor_preview':json.loads((R/'editor_runtime_checks.json').read_text()),'csv_complete':False,'performance_speedup_verified':False},indent=2))
cfg=R/'Config/DefaultEngine.ini';s=cfg.read_text(encoding='utf8')
import re
for key in ['EditorStartupMap','GameDefaultMap']:
    s=re.sub(r'^'+key+r'=.*$',key+'=/Game/GemOptics/Runtime/MultiGemDemo.MultiGemDemo',s,flags=re.M)
cfg.write_text(s,encoding='utf8')
files=[]
for p in R.rglob('*'):
    if not p.is_file():continue
    rel=p.relative_to(R)
    if rel.parts[0] in ['Saved','Intermediate','Intermediate_UnicodeAttempt','DerivedDataCache','.vs']:continue
    if p.suffix in ['.pdb','.obj','.exp','.lib','.ilk','.log']:continue
    files.append(p)
# Keep only the curated evidence logs, not duplicated stdout or cached compiler logs.
files += [p for p in e.glob('*.log')]
dest=R.parent/'GemOptics_Runtime_V1.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,Path(R.name)/p.relative_to(R))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None;assert len(z.namelist())==len(set(z.namelist()))
print(json.dumps(checks));print('Archive',dest,'MB',round(dest.stat().st_size/1e6,2))
