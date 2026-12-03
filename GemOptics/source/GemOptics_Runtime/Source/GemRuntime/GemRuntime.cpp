#include "Modules/ModuleManager.h"
#include "GemPerfViewExtension.h"
#include "Misc/CoreDelegates.h"

class FGemRuntimeModule : public FDefaultGameModuleImpl
{
 TSharedPtr<FSceneViewExtensionBase,ESPMode::ThreadSafe> PerfViewExt;
 FDelegateHandle InitHandle;
 void RegisterViewExt()
 {
  if(!PerfViewExt.IsValid())
   PerfViewExt=FSceneViewExtensions::NewExtension<FGemPerfViewExtension>();
 }
public:
 virtual void StartupModule() override
 {
  // FSceneViewExtensions::NewExtension() touches GEngine (SceneViewExtension.cpp:70).
  // Registering inside StartupModule is too early -> ensure(GEngine) fails.
  // Defer until the engine loop is fully initialized.
  InitHandle=FCoreDelegates::OnFEngineLoopInitComplete.AddRaw(this,&FGemRuntimeModule::RegisterViewExt);
 }
 virtual void ShutdownModule() override
 {
  FCoreDelegates::OnFEngineLoopInitComplete.Remove(InitHandle);
  PerfViewExt.Reset();
 }
};
IMPLEMENT_PRIMARY_GAME_MODULE(FGemRuntimeModule,GemRuntime,"GemRuntime");
