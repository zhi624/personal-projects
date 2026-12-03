#include "GemPerfViewExtension.h"
#include "SceneRendering.h"
volatile int32 FGemPerfViewExtension::GMainViewW=0;
volatile int32 FGemPerfViewExtension::GMainViewH=0;
volatile int32 FGemPerfViewExtension::GMainViewSeen=0;
void FGemPerfViewExtension::PreRenderView_RenderThread(FRDGBuilder&,FSceneView& View){
 // UE 5.7 renderer-private API: this hook receives FViewInfo after resolution setup.
 if(View.PlayerIndex!=0||View.bIsSceneCapture)return;
 const FIntRect R=static_cast<FViewInfo&>(View).ViewRect;
 if(R.Width()>0&&R.Height()>0){
  FPlatformAtomics::InterlockedExchange(&GMainViewW,R.Width());
  FPlatformAtomics::InterlockedExchange(&GMainViewH,R.Height());
  FPlatformAtomics::InterlockedExchange(&GMainViewSeen,1);
 }
}
