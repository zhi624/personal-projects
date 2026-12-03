import unreal
path='/Game/GemOptics/Runtime/MultiGemDemo'
unreal.EditorLevelLibrary.load_level(path)
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if isinstance(a,unreal.SceneCapture2D):unreal.EditorLevelLibrary.destroy_actor(a)
unreal.EditorLevelLibrary.save_current_level()
unreal.log('RUNTIME_CAPTURE_ACTORS_REMOVED')
