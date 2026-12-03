import unreal,json,time,traceback
from pathlib import Path
R=Path(__file__).resolve().parent;D='/Game/GemOptics/Runtime'
at=unreal.AssetToolsHelpers.get_asset_tools();mel=unreal.MaterialEditingLibrary
def node(m,c):return mel.create_material_expression(m,c,0,0)
def mat(name,add=False):
    m=unreal.load_asset(D+'/'+name)
    if m:mel.delete_all_material_expressions(m)
    else:m=at.create_asset(name,D,unreal.Material,unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
    if add:m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_ADDITIVE)
    return m
def cpd(m,index,value):
    p=node(m,unreal.MaterialExpressionScalarParameter);p.set_editor_property('parameter_name','CPD_'+str(index));p.set_editor_property('default_value',value);p.set_editor_property('use_custom_primitive_data',True);p.set_editor_property('primitive_data_index',index);return p
def custom(m,code,inputs,inc=None):
    c=node(m,unreal.MaterialExpressionCustom);c.set_editor_property('code',code);c.set_editor_property('output_type',unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    if inc:c.set_editor_property('include_file_paths',[inc])
    ins=[]
    for name,e in inputs:i=unreal.CustomInput();i.set_editor_property('input_name',name);ins.append(i)
    c.set_editor_property('inputs',ins)
    for name,e in inputs:mel.connect_material_expressions(e,'',c,name)
    mel.connect_material_property(c,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR);mel.recompile_material(m);unreal.EditorAssetLibrary.save_loaded_asset(m)
def main():
    unreal.EditorAssetLibrary.make_directory(D)
    if unreal.EditorAssetLibrary.does_asset_exist(D+'/MultiGemDemo'):
        unreal.EditorLevelLibrary.load_level(D+'/MultiGemDemo')
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            if isinstance(a,(unreal.MovingGem,unreal.GemRenderManager,unreal.StaticMeshActor,unreal.CameraActor,unreal.SceneCapture2D,unreal.PostProcessVolume)):unreal.EditorLevelLibrary.destroy_actor(a)
    else:unreal.EditorLevelLibrary.new_level(D+'/MultiGemDemo')
    m=mat('M_GemRuntime')
    inputs=[(n,node(m,c)) for n,c in [('Cam',unreal.MaterialExpressionCameraPositionWS),('WP',unreal.MaterialExpressionWorldPosition),('Obj',unreal.MaterialExpressionObjectPositionWS),('Normal',unreal.MaterialExpressionPixelNormalWS)]]
    defaults=[32,.25,1,0,0,0,1,0,0,0,1,4]
    inputs += [('P'+str(i),cpd(m,i,v)) for i,v in enumerate(defaults)]
    code='''float3 ax=float3(P2,P3,P4),ay=float3(P5,P6,P7),az=float3(P8,P9,P10);
float3 delta=Cam-Obj;float3 rd=normalize(WP-Cam);
if(P0<1){float f=.17+.83*pow(1-abs(dot(-rd,normalize(Normal))),5);return FLEnv(reflect(rd,normalize(Normal)))*f*P11;}
float3 o=float3(dot(delta,ax),dot(delta,ay),dot(delta,az))*P1;
float3 d=normalize(float3(dot(rd,ax),dot(rd,ay),dot(rd,az)));
return FLTrace(o,d,ax,ay,az,(int)P0)*P11;'''
    custom(m,code,inputs,'/Project/GemRuntime.ush')
    ca=mat('M_CausticRuntime',True);tn=node(ca,unreal.MaterialExpressionTextureObject);tn.set_editor_property('texture',unreal.load_asset('/Game/GemOptics/FireLabParity/T_TunedLinear'))
    custom(ca,'return Texture2DSample(Tex,TexSampler,UV.xy).rgb*4*24*float3(.015,.22,1)*.24/3.14159265;',[('Tex',tn),('UV',node(ca,unreal.MaterialExpressionTextureCoordinate))])
    groundmat=mat('M_DarkGround');c=node(groundmat,unreal.MaterialExpressionConstant3Vector);c.set_editor_property('constant',unreal.LinearColor(.001,.002,.004,1));mel.connect_material_property(c,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR);mel.recompile_material(groundmat);unreal.EditorAssetLibrary.save_loaded_asset(groundmat)
    floor=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(0,30,-5));floor.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'));floor.set_actor_scale3d(unreal.Vector(3,3,.1));floor.static_mesh_component.set_material(0,groundmat)
    mesh=unreal.load_asset('/Game/GemOptics/Gems/Gem_ruby_round/StaticMeshes/Gem_ruby_round')
    gems=[]
    for i in range(12):
        g=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.MovingGem,unreal.Vector((i%4-1.5)*25,(i//4)*28,8.6 if i<2 else 4.3));g.set_actor_label('Gem_'+str(i));g.gem.set_static_mesh(mesh);g.gem.set_material(0,m);s=.04 if i<2 else .02;g.set_actor_scale3d(unreal.Vector(s,s,s));g.set_editor_property('hero',i<2);g.set_editor_property('demo_motion',i in [0,5]);gems.append(g)
    loc=unreal.Vector(0,-110,70);rot=unreal.MathLibrary.find_look_at_rotation(loc,unreal.Vector(0,25,0));cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.CameraActor,loc,rot);cam.camera_component.set_editor_property('field_of_view',50.)
    cam.set_editor_property('auto_activate_for_player',unreal.AutoReceiveInput.PLAYER0)
    manager=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.GemRenderManager,unreal.Vector(0,0,0));manager.set_editor_property('preview_camera',cam)
    # Isolated demo runs without the template character; normal games keep their own game mode.
    ws=unreal.EditorLevelLibrary.get_editor_world().get_world_settings();ws.set_editor_property('default_game_mode',unreal.GameModeBase.static_class())
    pp=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PostProcessVolume,unreal.Vector(0,0,0));pp.set_editor_property('unbound',True);st=pp.get_editor_property('settings')
    for n,v in [('override_auto_exposure_method',True),('auto_exposure_method',unreal.AutoExposureMethod.AEM_MANUAL),('override_auto_exposure_bias',True),('auto_exposure_bias',0.),('override_bloom_intensity',True),('bloom_intensity',.3)]:st.set_editor_property(n,v)
    pp.set_editor_property('settings',st)
    unreal.EditorLevelLibrary.set_level_viewport_camera_info(loc,rot)
    rt=unreal.load_asset(D+'/RT_Demo') or at.create_asset('RT_Demo',D,unreal.TextureRenderTarget2D,unreal.TextureRenderTargetFactoryNew());rt.set_editor_property('size_x',960);rt.set_editor_property('size_y',540);rt.set_editor_property('render_target_format',unreal.TextureRenderTargetFormat.RTF_RGBA8)
    cap=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,loc,rot);co=cap.get_editor_property('capture_component2d');co.set_editor_property('texture_target',rt);co.set_editor_property('fov_angle',50.);co.set_editor_property('capture_source',unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR);co.set_editor_property('capture_every_frame',False);co.set_editor_property('capture_on_movement',False);co.set_editor_property('post_process_settings',st)
    unreal.EditorLevelLibrary.save_current_level();unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    state={'t':time.time(),'stage':0}
    def tick(dt):
        manager.preview_step(dt)
        t=time.time()-state['t']
        if t>180:unreal.SystemLibrary.quit_editor();return
        if state['stage']==0 and t>35:
            co.capture_scene();state['stage']=1;state['mark']=time.time()
        elif state['stage']==1 and time.time()-state['mark']>3:
            unreal.RenderingLibrary.export_render_target(unreal.EditorLevelLibrary.get_editor_world(),rt,str(R),'MultiGem.png')
            data={'registered':manager.get_editor_property('registered'),'full':manager.get_editor_property('full_count'),'medium':manager.get_editor_property('medium_count'),'caustics':manager.get_editor_property('caustic_count'),'positions':[str(g.get_actor_location()) for g in gems]}
            (R/'editor_runtime_checks.json').write_text(json.dumps(data,indent=2));state['stage']=2;state['mark']=time.time()
        elif state['stage']==2 and time.time()-state['mark']>2:unreal.SystemLibrary.quit_editor()
    unreal.register_slate_post_tick_callback(tick)
try:main()
except Exception:unreal.log_error(traceback.format_exc());unreal.SystemLibrary.quit_editor()
