import unreal,json,traceback
from pathlib import Path
R=Path(__file__).resolve().parent;source=json.loads((R/'GeneratedV2/geometry.json').read_text());results={}
try:
 for name in ['Round','Pear']:
  mesh=unreal.load_asset('/Game/GemOptics/RuntimeV2/SM_'+name)
  verts=unreal.GemAssetTools.read_imported_vertices(mesh)
  expected={tuple(round(v*100,2) for v in p) for p in source[name]['vertices']}
  actual={tuple(round(v,2) for v in [p.x,p.y,p.z]) for p in verts}
  results[name]={'actual_unique_vertices':len(actual),'expected_unique_vertices':len(expected),'matches':actual==expected,'matches_if_flip_y':{(x,-y,z) for x,y,z in actual}==expected,'actual_vertices':sorted(actual)}
 (R/'Evidence/V2/imported_geometry.json').write_text(json.dumps(results,indent=2))
 unreal.log('IMPORTED_V2_GEOMETRY_CHECKED')
except Exception:unreal.log_error(traceback.format_exc())
finally:unreal.SystemLibrary.quit_editor()
