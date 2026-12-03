from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parent;E=R/'Evidence/V3';summary=json.loads((E/'summary.json').read_text());config=json.loads((E/'Runs/v3_second/config.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert summary['functional']['all_pass'] and summary['v2_regression']['all_pass']
assert sha(R/'Binaries/Win64/UnrealEditor-GemRuntime.dll')==config['dll_sha256']
for name,value in config['source_sha256'].items():assert sha(R/name)==value,name
assert 'Result: Succeeded' in (E/'build.log').read_text(encoding='utf8',errors='replace')
assert 'GEM_V3_ASSETS_OK' in (E/'assets3.log').read_text(encoding='utf8',errors='replace')
assert 'Failed to compile Material' not in (E/'assets3.log').read_text(encoding='utf8',errors='replace')
files=[]
for folder in ['Source','Shaders','Config','Content','Binaries','GeneratedV2','GeneratedV3']:
 for p in (R/folder).rglob('*'):
  if p.is_file() and p.suffix not in ['.pdb','.lib','.exp','.bak','.bak2','.bak3'] and '__pycache__' not in p.parts:files.append(p)
files += [p for p in E.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
for name in ['IMPLEMENTATION_REPORT.md','analysis.json','numerical_validation.json','imported_geometry.json']:
 p=R/'Evidence/V2'/name
 if p.exists():files.append(p)
rootnames=['GemRuntime.uproject','README_RUNTIME_V2.md','README_RUNTIME_V3.md','Start_GemOptics_V2.cmd','Start_GemOptics_V3.cmd','prepare_v2.py','bake_caustics_v2.py','build_v2_assets.py','prepare_v3.py','build_v3_assets.py','run_v3_tests.py','validate_v3_data.py','summarize_v3.py','package_v3.py']
files += [R/n for n in rootnames];files=sorted(set(files))
manifest={'version':'V3','ue_functional_checks':19,'v2_regression_pass':True,'shared_probe_and_material':True,'pose_frames_per_shape':48,'arbitrary_pose_caustic_solved':False,'approximate_interpolation_default':False,'gpu_speedup_verified':False,'dll_sha256':sha(R/'Binaries/Win64/UnrealEditor-GemRuntime.dll'),'files':{str(p.relative_to(R)):sha(p) for p in files}}
(R/'DELIVERY_MANIFEST_V3.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
dest=R.parent/'GemOptics_Runtime_V3.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,6) as z:
 for p in files:z.write(p,Path(R.name)/p.relative_to(R))
 z.write(R/'DELIVERY_MANIFEST_V3.json',R.name+'/DELIVERY_MANIFEST_V3.json')
 for name in ['gemoptics.py','requirements.txt']:z.write(R.parent/name,name)
 z.write(R.parent/'firelab/bake.py','firelab/bake.py')
 z.writestr('START_HERE.txt','GemOptics Runtime V3\n使用UE5.7。解压后运行 GemOptics_Runtime/Start_GemOptics_V3.cmd。\nE拾取/放回，R旋转，滚轮距离，方向键相机。T切换环境，C刷新场景探针。\n每种宝石48帧关键姿态焦散；连续插值精度未通过，默认关闭近似插值。\n实测：GemOptics_Runtime/Evidence/V3/REPORT.md\n说明：GemOptics_Runtime/README_RUNTIME_V3.md\n不是Shipping/VR性能验收；如回退请在新目录解压旧V2或开工快照，避免覆盖合并新增源码。\n')
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(set(z.namelist()))
 for p in files:
  key=str(Path(R.name)/p.relative_to(R)).replace('\\','/');assert hashlib.sha256(z.read(key)).hexdigest()==sha(p)
print(json.dumps({'archive':str(dest),'bytes':dest.stat().st_size,'files':len(files)+5,'crc_and_hashes':'PASS','sha256':sha(dest)},indent=2))
