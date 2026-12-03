from pathlib import Path
import json,hashlib,zipfile,csv
R=Path(__file__).resolve().parent;E=R/'Evidence/V2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cfg=json.loads((E/'Runs/deliverable/functional/config.json').read_text())
assert cfg['dll_sha256']==sha(R/'Binaries/Win64/UnrealEditor-GemRuntime.dll')
assert json.loads((E/'Runs/deliverable/functional/functional.json').read_text())['all_pass']
assert all(x['matches'] for x in json.loads((E/'imported_geometry.json').read_text()).values())
with (E/'Runs/deliverable/half_resolution/frames.csv').open(encoding='utf-8-sig') as f:
 rows=list(csv.DictReader(f));assert {(x['InternalWidth'],x['InternalHeight']) for x in rows}=={('640','360')}
assert 'Result: Succeeded' in (E/'build.log').read_text(encoding='utf8',errors='replace')
assert 'GEM_V2_ASSETS_OK' in (E/'assets_mesh_verified.log').read_text(encoding='utf8',errors='replace')
files=[]
for folder in ['Source','Shaders','Config','Content','Binaries','GeneratedV2']:
 for p in (R/folder).rglob('*'):
  if p.is_file() and p.suffix not in ['.pdb','.lib','.exp','.obj','.bak','.bak2','.bak3']:
   files.append(p)
# Generated OBJ sources are intentional editable mesh assets, not object files.
files += list((R/'GeneratedV2').glob('*.obj'))
for p in E.rglob('*'):
 if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.ucache']:files.append(p)
names=['GemRuntime.uproject','README_RUNTIME_V2.md','Start_GemOptics_V2.cmd','prepare_v2.py','bake_caustics_v2.py','build_v2_assets.py','run_v2_tests.py','analyze_v2.py','analyze_v2_within.py','validate_v2_numerical.py','validate_v2_release.py','final_verify_v2.py','export_v2_trace.py','write_v2_report.py','check_imported_v2.py','package_v2.py']
files += [R/n for n in names]
files=sorted(set(files))
manifest={'functional_pass':True,'actual_imported_mesh_vertices_match':True,'internal_resolution_test_pass':True,'cpu_schedule_saved_ms':.028473123632766315,'cpu_schedule_saved_fraction':.20636582291877804,'gpu_cache_speedup_verified':False,'shipping_or_vr_verified':False,'binary_sha256':sha(R/'Binaries/Win64/UnrealEditor-GemRuntime.dll'),'files':{str(p.relative_to(R)):sha(p) for p in files}}
(R/'DELIVERY_MANIFEST_V2.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
dest=R.parent/'GemOptics_Runtime_V2.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,6) as z:
 for p in files:z.write(p,Path(R.name)/p.relative_to(R))
 z.write(R/'DELIVERY_MANIFEST_V2.json',R.name+'/DELIVERY_MANIFEST_V2.json')
 for name in ['gemoptics.py','requirements.txt']:z.write(R.parent/name,name)
 z.write(R.parent/'firelab/bake.py','firelab/bake.py')
 z.writestr('START_HERE.txt','GemOptics Runtime V2\n\n使用 UE5.7。解压后运行 GemOptics_Runtime/Start_GemOptics_V2.cmd。\nE 拾取/放回，R 旋转，滚轮调整距离，方向键调整演示相机。\n完整说明：GemOptics_Runtime/README_RUNTIME_V2.md\n实际结果：GemOptics_Runtime/Evidence/V2/IMPLEMENTATION_REPORT.md\n环境缓存性能未证实，默认关闭。不是 Shipping 或 VR 性能验收。\n')
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(set(z.namelist()))
 assert R.name+'/Content/GemOptics/RuntimeV2/GemDemoV2.umap' in z.namelist()
 for p in files:
  assert hashlib.sha256(z.read(str(Path(R.name)/p.relative_to(R)).replace('\\','/'))).hexdigest()==sha(p)
print(json.dumps({'archive':str(dest),'bytes':dest.stat().st_size,'files':len(files)+5,'crc_and_hashes':'PASS','sha256':sha(dest)},indent=2))
