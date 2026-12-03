"""Normal UE editor Python, never a headless import commandlet."""
import unreal,json,traceback
from pathlib import Path
R=Path(__file__).resolve().parent
# Reuse authoring helpers without executing the V2 level builder.
exec((R/'build_v2_assets.py').read_text(encoding='utf8').split('\ndef main():',1)[0],globals())
D='/Game/GemOptics/RuntimeV3'
def texture(file,name,w,h):
 t=unreal.GemAssetTools.import_linear_texture(str(R/'GeneratedV3'/file),D+'/'+name,w,h);assert t;unreal.EditorAssetLibrary.save_loaded_asset(t);return t
def data_asset(name,klass):
 fac=unreal.DataAssetFactory();fac.set_editor_property('data_asset_class',klass)
 return unreal.load_asset(D+'/'+name) or at.create_asset(name,D,klass,fac)
def main():
 unreal.EditorAssetLibrary.make_directory(D);manifest=json.loads((R/'GeneratedV3/manifest.json').read_text())
 cube=unreal.load_asset(D+'/T_EnvironmentCube')
 if not cube:
  task=unreal.AssetImportTask();task.set_editor_property('filename',str(R/'GeneratedV2/Environment.hdr'));task.set_editor_property('destination_path',D);task.set_editor_property('destination_name','T_EnvironmentCube');task.set_editor_property('automated',True);task.set_editor_property('save',True);at.import_asset_tasks([task]);cube=unreal.load_asset(D+'/T_EnvironmentCube')
 assert isinstance(cube,unreal.TextureCube),str(cube)
 cube.set_editor_property('srgb',False);cube.set_editor_property('max_texture_size',256);unreal.EditorAssetLibrary.save_loaded_asset(cube)
 m=material('M_GemRuntimeV3');inputs=[(n,node(m,c)) for n,c in [('Cam',unreal.MaterialExpressionCameraPositionWS),('WP',unreal.MaterialExpressionWorldPosition),('Normal',unreal.MaterialExpressionPixelNormalWS)]]
 defaults=[32,.25,1,0,0,0,1,0,0,0,1,4,2.417,.044,0,0,0,0,1e-7,0,0,0,0,0,0,0,0,0]
 inputs += [('P'+str(i),scalar(m,'CPD_'+str(i),v,i)) for i,v in enumerate(defaults)]
 for name,asset in [('Env',unreal.load_asset('/Game/GemOptics/RuntimeV2/T_Environment')),('SceneEnv',cube)]:
  tx=node(m,unreal.MaterialExpressionTextureObjectParameter);tx.set_editor_property('parameter_name','Environment' if name=='Env' else 'SceneEnvironment');tx.set_editor_property('texture',asset);inputs.append((name,tx))
 inputs += [(n,scalar(m,key,default)) for n,key,default in [('UseBaked','UseBakedEnvironment',0),('UseScene','UseSceneEnvironment',0),('EnvGain','EnvironmentGain',1),('GlobalYaw','GlobalEnvironmentYaw',0)]]
 code='''float3 ax=float3(P2,P3,P4),ay=float3(P5,P6,P7),az=float3(P8,P9,P10);
float3 delta=Cam-float3(P24,P25,P26),rd=normalize(WP-Cam);float yaw=P19+GlobalYaw;
if(P0<1){float f0=pow((P12-1)/(P12+1),2),f=f0+(1-f0)*pow(1-abs(dot(-rd,normalize(Normal))),5);return GREnvScene(reflect(rd,normalize(Normal)),yaw,Env,EnvSampler,UseBaked,SceneEnv,SceneEnvSampler,UseScene)*f*P11*EnvGain;}
float3 o=float3(dot(delta,ax),dot(delta,ay),dot(delta,az))*P1,d=normalize(float3(dot(rd,ax),dot(rd,ay),dot(rd,az)));
return GRTraceScene(o,d,ax,ay,az,(int)P0,(int)P17,P12,P13,float3(P14,P15,P16),P18,yaw,Env,EnvSampler,UseBaked,SceneEnv,SceneEnvSampler,UseScene)*P11*EnvGain;'''
 custom(m,code,inputs,['/Project/GemRuntime.ush','/Project/GemRuntimeAdvanced.ush','/Project/GemRuntimeScene.ush'])
 profiles={}
 for entry in manifest['profiles']:
  name=entry['name'];block=entry['tile_pixels']+2*entry['border'];atlas=texture(name+'_PoseAtlas.rgba16f','T_'+name+'PoseAtlas',block*8,block*6)
  ca=material('M_PoseCaustic_'+name,True);tx=node(ca,unreal.MaterialExpressionTextureObjectParameter);tx.set_editor_property('parameter_name','PoseAtlas');tx.set_editor_property('texture',atlas)
  ins=[('Tex',tx),('WP',node(ca,unreal.MaterialExpressionWorldPosition)),('Obj',node(ca,unreal.MaterialExpressionObjectPositionWS))]+[(n,scalar(ca,'PoseCPD_'+str(i),v,i)) for n,i,v in [('Gain',0,4),('Y0',1,0),('P0',2,1),('YF',3,0),('PF',4,0),('HF',5,0),('InvFoot',6,1/60)]]
  code=f'''float2 uv=float2((WP.x-Obj.x)*InvFoot+.5,.5-(WP.y-Obj.y)*InvFoot);float3 sum=0;
[unroll]for(int h=0;h<2;h++)[unroll]for(int p=0;p<2;p++)[unroll]for(int y=0;y<2;y++){{
float weight=(h==0?1-HF:HF)*(p==0?1-PF:PF)*(y==0?1-YF:YF);
if(weight>0){{int frame=h*24+((int)P0+p)*8+(((int)Y0+y)%8);int col=frame%8,row=frame/8;
float2 at=(float2(col,row)*{block}+{entry['border']}+.5+saturate(uv)*{entry['tile_pixels']-1})/float2({block*8},{block*6});sum+=Texture2DSampleLevel(Tex,TexSampler,at,0).rgb*weight;}}}}
return sum*Gain;'''
  custom(ca,code,ins)
  pose=data_asset('C_'+name,unreal.GemCausticPoseSet)
  cut=unreal.GemCut.ROUND if entry['cut']=='ROUND' else unreal.GemCut.PEAR
  for k,v in [('cut',cut),('ior',entry['ior']),('dispersion',entry['dispersion']),('absorption',unreal.Vector(*entry['absorption'])),('atlas',atlas),('material',ca),('Height0MM',entry['height_mm'][0]),('Height1MM',entry['height_mm'][1]),('tile_pixels',entry['tile_pixels']),('border',entry['border'])]:pose.set_editor_property(k,v)
  unreal.EditorAssetLibrary.save_loaded_asset(pose)
  profile=data_asset('P_'+name,unreal.GemOpticsProfile)
  old=unreal.load_asset('/Game/GemOptics/RuntimeV2/P_'+name)
  for k in ['cut','mesh','caustic_material','ior','dispersion','absorption_per_mm','gain','path_threshold']:profile.set_editor_property(k,old.get_editor_property(k))
  profile.set_editor_property('material',m);profile.set_editor_property('caustic_poses',pose);unreal.GemAssetTools.register_generated_caustic(profile);unreal.EditorAssetLibrary.save_loaded_asset(profile);profiles[name]=profile
  assert pose.lookup(unreal.Rotator(pitch=0,yaw=0,roll=0),2.15).valid
  assert not pose.lookup(unreal.Rotator(pitch=30,yaw=0,roll=0),2.15).valid
  assert not pose.lookup(unreal.Rotator(pitch=0,yaw=0,roll=20),2.15).valid
  assert not pose.lookup(unreal.Rotator(pitch=0,yaw=0,roll=0),8).valid
  assert pose.lookup(unreal.Rotator(pitch=0,yaw=45,roll=0),2.15).yaw_base==1
 if unreal.EditorAssetLibrary.does_asset_exist(D+'/GemDemoV3'):
  assert unreal.EditorLevelLibrary.load_level(D+'/GemDemoV3')
  for a in unreal.EditorLevelLibrary.get_all_level_actors():
   if isinstance(a,(unreal.MovingGem,unreal.GemRenderManager,unreal.GemInteractionController,unreal.GemEnvironmentRig,unreal.StaticMeshActor,unreal.CameraActor,unreal.PostProcessVolume)):unreal.EditorLevelLibrary.destroy_actor(a)
 else:assert unreal.EditorLevelLibrary.new_level(D+'/GemDemoV3')
 dark=unreal.load_asset('/Game/GemOptics/Runtime/M_DarkGround')
 floor=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(0,30,-5));floor.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'));floor.set_actor_scale3d(unreal.Vector(3,3,.1));floor.static_mesh_component.set_material(0,dark)
 for name,color,x in [('Red',unreal.LinearColor(12,.03,.01,1),-140),('Blue',unreal.LinearColor(.01,.1,12,1),140)]:
  mat=material('M_Panel'+name);c=node(mat,unreal.MaterialExpressionConstant3Vector);c.set_editor_property('constant',color);mel.connect_material_property(c,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR);mel.recompile_material(mat);unreal.EditorAssetLibrary.save_loaded_asset(mat)
  wall=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(x,50,60));wall.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'));wall.static_mesh_component.set_material(0,mat);wall.set_actor_scale3d(unreal.Vector(.02,2,1.2))
 for i in range(8):
  pos=unreal.Vector(0,-10,8.6) if i==0 else unreal.Vector((i%4-1.5)*25,30+(i//4)*30,4.3 if i<4 else 8.6)
  g=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.MovingGem,pos);g.apply_profile(profiles['DiamondRound' if i%2==0 else 'ParaibaPear']);g.set_actor_scale3d(unreal.Vector(*([.04 if i==0 else .02]*3)));g.set_editor_property('hero',i==0)
  if i>0:g.set_actor_rotation(unreal.Rotator(pitch=0,yaw=(i%8)*45,roll=0),False)
 loc=unreal.Vector(0,-110,70);rot=unreal.MathLibrary.find_look_at_rotation(loc,unreal.Vector(0,25,0));cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.CameraActor,loc,rot);cam.camera_component.set_editor_property('field_of_view',50.)
 manager=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.GemRenderManager,unreal.Vector());manager.set_editor_property('preview_camera',cam)
 unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.GemInteractionController,unreal.Vector())
 rig=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.GemEnvironmentRig,unreal.Vector(0,0,35));rig.set_editor_property('base_material',m);rig.set_editor_property('environment_cube',cube)
 ws=unreal.EditorLevelLibrary.get_editor_world().get_world_settings();ws.set_editor_property('default_game_mode',unreal.GemDemoGameMode.static_class())
 pp=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PostProcessVolume,unreal.Vector());pp.set_editor_property('unbound',True);st=pp.get_editor_property('settings')
 for k,v in [('override_auto_exposure_method',True),('auto_exposure_method',unreal.AutoExposureMethod.AEM_MANUAL),('override_auto_exposure_apply_physical_camera_exposure',True),('auto_exposure_apply_physical_camera_exposure',False),('override_auto_exposure_bias',True),('auto_exposure_bias',0.),('override_bloom_intensity',True),('bloom_intensity',.3)]:st.set_editor_property(k,v)
 pp.set_editor_property('settings',st);unreal.EditorLevelLibrary.set_level_viewport_camera_info(loc,rot);assert unreal.EditorLevelLibrary.get_editor_world().get_path_name().startswith(D+'/GemDemoV3');unreal.EditorLevelLibrary.save_current_level();unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
 (R/'Evidence/V3/assets.json').write_text(json.dumps({'level':D+'/GemDemoV3','profiles':{k:v.get_path_name() for k,v in profiles.items()},'cube':cube.get_path_name(),'frames_per_profile':48,'probe_default_auto_capture':False},indent=2));unreal.log('GEM_V3_ASSETS_OK')
try:main()
except Exception:
 (R/'Evidence/V3/assets_error.txt').write_text(traceback.format_exc());unreal.log_error(traceback.format_exc())
finally:unreal.SystemLibrary.quit_editor()
