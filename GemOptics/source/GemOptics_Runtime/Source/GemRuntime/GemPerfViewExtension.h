#pragma once
#include "SceneViewExtension.h"
#include "HAL/PlatformAtomics.h"

// Captures the ACTUAL rendered rectangle of the main scene view, after screen
// percentage and dynamic resolution have been applied. This is the only
// sanctioned source for InternalWidth/InternalHeight; we never compute it as
// output_size * r.ScreenPercentage.
class FGemPerfViewExtension final : public FSceneViewExtensionBase
{
public:
 FGemPerfViewExtension(const FAutoRegister& AutoRegister)
  : FSceneViewExtensionBase(AutoRegister)
 {
  FPlatformAtomics::InterlockedExchange(&GMainViewW, 0);
  FPlatformAtomics::InterlockedExchange(&GMainViewH, 0);
  FPlatformAtomics::InterlockedExchange(&GMainViewSeen, 0);
 }
 virtual void PreRenderView_RenderThread(FRDGBuilder& GraphBuilder,FSceneView& InView) override;
 static volatile int32 GMainViewW,GMainViewH,GMainViewSeen;
};
