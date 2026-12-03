"""Run with UE PythonScript commandlet AFTER building the V2 C++ module."""
import unreal,json,traceback
from pathlib import Path
R=Path(__file__).resolve().parent;D='/Game/GemOptics/RuntimeV2'
at=unreal.AssetToolsHelpers.get_asset_tools();mel=unreal.MaterialEditingLibrary
def node(m,c):return mel.create_material_expression(m,c,0,0)
def material(name,add=False):
 m=unreal.load_asset(D+'/'+name)
 if m:mel.delete_all_material_expressions(m)
 else:m=at.create_asset(name,D,unreal.Material,unreal.MaterialFactoryNew())
 m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
 if add:m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_ADDITIVE)
 return m
def scalar(m,name,value,index=None):
 p=node(m,unreal.MaterialExpressionScalarParameter);p.set_editor_property('parameter_name',name);p.set_editor_property('default_value',value)
 if index is not None:p.set_editor_property('use_custom_primitive_data',True);p.set_editor_property('primitive_data_index',index)
 return p
def custom(m,code,inputs,includes=[]):
 c=node(m,unreal.MaterialExpressionCustom);c.set_editor_property('code',code);c.set_editor_property('output_type',unreal.CustomMaterialOutputType.CMOT_FLOAT3);c.set_editor_property('include_file_paths',includes)
 ins=[]
 for name,e in inputs:i=unreal.CustomInput();i.set_editor_property('input_name',name);ins.append(i)
 c.set_editor_property('inputs',ins)
 for name,e in inputs:mel.connect_material_expressions(e,'',c,name)
 mel.connect_material_property(c,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR);mel.recompile_material(m);unreal.EditorAssetLibrary.save_loaded_asset(m)
def mesh_positions_match(asset,cut):
 data=json.loads((R/'GeneratedV2/geometry.json').read_text())[cut]
 expected={tuple(round(v*100,2) for v in p) for p in data['vertices']}
 actual={tuple(round(v,2) for v in [p.x,p.y,p.z]) for p in unreal.GemAssetTools.read_imported_vertices(asset)}
 return actual==expected,{(x,-y,z) for x,y,z in actual}==expected
def import_asset(file,name,mesh=False,attempt=0):
 existing=unreal.load_asset(D+'/'+name)
 sourcefile=R/'GeneratedV2'/file
 if existing and mesh:
  matches,mirrored=mesh_positions_match(existing,Path(file).stem)
  if matches:return existing
  assert mirrored,('Unexpected imported coordinate transform',name)
  # OBJ import flips handedness even with convert_scene=false. Precompensate
  # both positions and winding, then verify the actual built UE vertex buffer.
  lines=[]
  for line in sourcefile.read_text().splitlines():
   if line.startswith('v '):
    x,y,z=map(float,line.split()[1:]);line=f'v {x:.7f} {-y:.7f} {z:.7f}'
   elif line.startswith('f '):
    face=line.split()[1:];line='f '+' '.join(face[::-1])
   lines.append(line)
  sourcefile=sourcefile.with_name(sourcefile.stem+'_UE.obj');sourcefile.write_text('\n'.join(lines)+'\n');existing=None
 if existing and not mesh and isinstance(existing,unreal.TextureCube):
  unreal.EditorAssetLibrary.rename_asset(D+'/'+name,D+'/'+name+'_CubeBackup');existing=None
 if existing:return existing
 if not mesh:
  w,h=(1024,512) if file=='Environment.hdr' else (512,512)
  asset=unreal.GemAssetTools.import_linear_texture(str((R/'GeneratedV2'/file).with_suffix('.rgba16f')),D+'/'+name,w,h);assert asset,file;unreal.EditorAssetLibrary.save_loaded_asset(asset);return asset
 task=unreal.AssetImportTask();task.set_editor_property('filename',str(sourcefile));task.set_editor_property('destination_path',D);task.set_editor_property('destination_name',name);task.set_editor_property('automated',True);task.set_editor_property('save',True);task.set_editor_property('replace_existing',True);task.set_editor_property('replace_existing_settings',True)
 if mesh:
  ui=unreal.FbxImportUI();ui.set_editor_property('import_mesh',True);ui.set_editor_property('import_as_skeletal',False);ui.set_editor_property('import_materials',False);ui.set_editor_property('import_textures',False);ui.set_editor_property('mesh_type_to_import',unreal.FBXImportType.FBXIT_STATIC_MESH)
  ui.static_mesh_import_data.set_editor_property('auto_generate_collision',True);ui.static_mesh_import_data.set_editor_property('convert_scene',False)
  task.set_editor_property('options',ui)
 at.import_asset_tasks([task]);asset=unreal.load_asset(D+'/'+name);assert asset,(file,task.imported_object_paths)
 if mesh and not mesh_positions_match(asset,Path(file).stem)[0]:
  assert attempt==0,('Could not compensate mesh import',name)
  return import_asset(file,name,mesh,attempt+1)
 return asset
def instance(name,parent):
 mi=unreal.load_asset(D+'/'+name) or at.create_asset(name,D,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew());mel.set_material_instance_parent(mi,parent);return mi
def main():
 unreal.EditorAssetLibrary.make_directory(D)
 meshes={cut:import_asset(cut+'.obj','SM_'+cut,True) for cut in ['Round','Pear']}
 env=import_asset('Environment.hdr','T_Environment')
 env.set_editor_property('srgb',False);env.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_HDR);env.set_editor_property('mip_gen_settings',unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS);unreal.EditorAssetLibrary.save_loaded_asset(env)
 m=material('M_GemRuntimeV2');inputs=[(n,node(m,c)) for n,c in [('Cam',unreal.MaterialExpressionCameraPositionWS),('WP',unreal.MaterialExpressionWorldPosition),('Normal',unreal.MaterialExpressionPixelNormalWS)]]
 defaults=[32,.25,1,0,0,0,1,0,0,0,1,4,2.417,.044,0,0,0,0,1e-7,0,0,0,0,0,0,0,0,0]
 inputs += [('P'+str(i),scalar(m,'CPD_'+str(i),v,i)) for i,v in enumerate(defaults)]
 tex=node(m,unreal.MaterialExpressionTextureObjectParameter);tex.set_editor_property('parameter_name','Environment');tex.set_editor_property('texture',env)
 inputs += [('Env',tex),('UseBaked',scalar(m,'UseBakedEnvironment',0))]
 code='''float3 ax=float3(P2,P3,P4),ay=float3(P5,P6,P7),az=float3(P8,P9,P10);
float3 delta=Cam-float3(P24,P25,P26);float3 rd=normalize(WP-Cam);
if(P0<1){float f=.17+.83*pow(1-abs(dot(-rd,normalize(Normal))),5);return GREnv(reflect(rd,normalize(Normal)),P19,Env,EnvSampler,UseBaked)*f*P11;}
float3 o=float3(dot(delta,ax),dot(delta,ay),dot(delta,az))*P1;
float3 d=normalize(float3(dot(rd,ax),dot(rd,ay),dot(rd,az)));
return GRTrace(o,d,ax,ay,az,(int)P0,(int)P17,P12,P13,float3(P14,P15,P16),P18,P19,Env,EnvSampler,UseBaked)*P11;'''
 custom(m,code,inputs,['/Project/GemRuntime.ush','/Project/GemRuntimeAdvanced.ush'])
 cached=instance('MI_GemCachedEnvironment',m);mel.set_material_instance_scalar_parameter_value(cached,'UseBakedEnvironment',1);unreal.EditorAssetLibrary.save_loaded_asset(cached)
 ca=material('M_CausticV2',True);tx=node(ca,unreal.MaterialExpressionTextureObjectParameter);tx.set_editor_property('parameter_name','Caustic');tx.set_editor_property('texture',import_asset('DiamondRound_Caustic.hdr','T_CausticDiamond'))
 custom(ca,'return Texture2DSample(Tex,TexSampler,UV.xy).rgb*Gain;',[('Tex',tx),('UV',node(ca,unreal.MaterialExpressionTextureCoordinate)),('Gain',scalar(ca,'CausticGain',4,0))])
 profiles={}
 baked_profiles={p['name']:p for p in json.loads((R/'GeneratedV2/caustic_manifest.json').read_text())['profiles']}
 for name,cut,nd,disp,sigma,texture in [('DiamondRound','Round',2.417,.044,[0,0,0],'T_CausticDiamond'),('ParaibaPear','Pear',1.62,.018,[.09,.004,.001],'T_CausticParaiba')]:
  cm=instance('MI_Caustic'+name,ca);t=import_asset(name+'_Caustic.hdr',texture);t.set_editor_property('srgb',False);unreal.EditorAssetLibrary.save_loaded_asset(t);mel.set_material_instance_texture_parameter_value(cm,'Caustic',t);unreal.EditorAssetLibrary.save_loaded_asset(cm)
  fac=unreal.DataAssetFactory();fac.set_editor_property('data_asset_class',unreal.GemOpticsProfile)
  p=unreal.load_asset(D+'/P_'+name) or at.create_asset('P_'+name,D,unreal.GemOpticsProfile,fac)
  for key,value in [('cut',unreal.GemCut.ROUND if cut=='Round' else unreal.GemCut.PEAR),('mesh',meshes[cut]),('material',m),('caustic_material',cm),('ior',nd),('dispersion',disp),('absorption_per_mm',unreal.Vector(*sigma)),('gain',4.)]:p.set_editor_property(key,value)
  baked=baked_profiles[name];assert baked['ior']==nd and baked['dispersion']==disp and baked['absorption']==sigma and baked['cut']==cut.upper(),('Bake does not match profile',name)
  unreal.GemAssetTools.register_generated_caustic(p)
  unreal.EditorAssetLibrary.save_loaded_asset(p);profiles[name]=p
 # New isolated demo; original MultiGemDemo and materials are retained.
 if unreal.EditorAssetLibrary.does_asset_exist(D+'/GemDemoV2'):
  assert unreal.EditorLevelLibrary.load_level(D+'/GemDemoV2')
  for actor in unreal.EditorLevelLibrary.get_all_level_actors():
   if isinstance(actor,(unreal.MovingGem,unreal.GemRenderManager,unreal.GemInteractionController,unreal.StaticMeshActor,unreal.CameraActor,unreal.PostProcessVolume)):
    unreal.EditorLevelLibrary.destroy_actor(actor)
 else:assert unreal.EditorLevelLibrary.new_level(D+'/GemDemoV2')
 ground=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(0,30,-5));ground.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'));ground.set_actor_scale3d(unreal.Vector(3,3,.1));ground.static_mesh_component.set_material(0,unreal.load_asset('/Game/GemOptics/Runtime/M_DarkGround'))
 gems=[]
 for i in range(12):
  pos=unreal.Vector(0,-10,8.6) if i==0 else unreal.Vector((i%4-1.5)*25,28+(i//4)*28,8.6 if i==1 else 4.3)
  g=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.MovingGem,pos);g.set_actor_label('V2_'+str(i));g.apply_profile(profiles['DiamondRound' if i%2==0 else 'ParaibaPear']);g.set_actor_scale3d(unreal.Vector(*([.04 if i<2 else .02]*3)));g.set_editor_property('hero',i<2);g.set_editor_property('demo_motion',i in [0,5]);gems.append(g)
 loc=unreal.Vector(0,-110,70);rot=unreal.MathLibrary.find_look_at_rotation(loc,unreal.Vector(0,25,0));cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.CameraActor,loc,rot);cam.camera_component.set_editor_property('field_of_view',50.)
 manager=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.GemRenderManager,unreal.Vector());manager.set_editor_property('preview_camera',cam)
 unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.GemInteractionController,unreal.Vector())
 ws=unreal.EditorLevelLibrary.get_editor_world().get_world_settings();ws.set_editor_property('default_game_mode',unreal.GemDemoGameMode.static_class())
 pp=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PostProcessVolume,unreal.Vector());pp.set_editor_property('unbound',True);st=pp.get_editor_property('settings')
 for key,value in [('override_auto_exposure_method',True),('auto_exposure_method',unreal.AutoExposureMethod.AEM_MANUAL),('override_auto_exposure_apply_physical_camera_exposure',True),('auto_exposure_apply_physical_camera_exposure',False),('override_auto_exposure_bias',True),('auto_exposure_bias',0.),('override_bloom_intensity',True),('bloom_intensity',.3)]:st.set_editor_property(key,value)
 pp.set_editor_property('settings',st);unreal.EditorLevelLibrary.set_level_viewport_camera_info(loc,rot);unreal.EditorLevelLibrary.save_current_level();unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
 assert all(g.is_caustic_bake_compatible() for g in gems)
 old_nd=gems[0].get_editor_property('ior');gems[0].set_editor_property('ior',old_nd+.1)
 assert not gems[0].is_caustic_bake_compatible(),'Edited IOR incorrectly reused an old caustic'
 assert abs(gems[0].get_editor_property('ior')-(old_nd+.1))<1e-4,'Actor optical override was reset by construction'
 gems[0].set_editor_property('ior',old_nd);assert gems[0].is_caustic_bake_compatible()
 unreal.EditorLevelLibrary.save_current_level()
 assert unreal.EditorLevelLibrary.get_editor_world().get_path_name().startswith(D+'/GemDemoV2'),unreal.EditorLevelLibrary.get_editor_world().get_path_name()
 (R/'Evidence/V2/assets.json').write_text(json.dumps({'profiles':{k:v.get_path_name() for k,v in profiles.items()},'material':m.get_path_name(),'cached_material':cached.get_path_name(),'level':unreal.EditorLevelLibrary.get_editor_world().get_path_name(),'manual_exposure_physical_camera':bool(st.get_editor_property('auto_exposure_apply_physical_camera_exposure')),'manual_exposure_bias':float(st.get_editor_property('auto_exposure_bias')),'environment_class':env.get_class().get_name(),'mesh_bounds':{k:str(v.get_bounds()) for k,v in meshes.items()}},indent=2))
 unreal.log('GEM_V2_ASSETS_OK')
try:
 main()
 unreal.SystemLibrary.quit_editor()
except Exception:
 (R/'Evidence/V2/assets_error.txt').write_text(traceback.format_exc());unreal.log_error(traceback.format_exc());raise
