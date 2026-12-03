#include "GemRuntimeActors.h"
#include "Engine/World.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// Runs only with -GemFunctional; drives the SAME controller API as E/R input.
void AGemRenderManager::RunFunctionalChecks(){
 if(TestStage==0&&Clock>1){
  for(auto Weak:Gems)if(auto* G=Weak.Get()){TestGem=G;break;}
  TestInteraction=GetWorld()->SpawnActor<AGemInteractionController>();
  if(TestGem){TestSavedHero=TestGem->Hero;TestSavedCaustic=TestGem->Caustic;TestPickup=TestInteraction->PickUp(TestGem);}
  TestStage=1;WriteEvent(TEXT("FUNCTIONAL_PICKUP"));
 }
 if(TestStage==1&&Clock>2){
  TestFull=TestGem&&TestGem->IsHeld&&TestGem->Depth==FullBounces&&!TestGem->Caustic;
  if(FParse::Param(FCommandLine::Get(),TEXT("GemScreenshots")))FScreenshotRequest::RequestScreenshot(PerfDir/TEXT("held.png"),false,false);
  TestInteraction->RotateHeld();TestStage=2;WriteEvent(TEXT("FUNCTIONAL_ROTATE"));
 }
 if(TestStage==2&&Clock>3){TestInteraction->Release();TestStage=3;WriteEvent(TEXT("FUNCTIONAL_RELEASE"));}
 if(TestStage==3&&Clock>4){
  TestRelease=TestGem&&!TestGem->IsHeld&&!TestInteraction->HeldGem&&!TestInteraction->IsActorTickEnabled();
  TestRestore=TestGem&&TestGem->Hero==TestSavedHero&&TestGem->Caustic==TestSavedCaustic;
  bool ScaleRejected=false;if(TestGem){const FVector S=TestGem->GetActorScale3D();TestGem->SetActorScale3D(S*FVector(1,1.2,1));TestGem->UpdateOptics(TestGem->Depth);ScaleRejected=!TestGem->Gem->IsVisible();TestGem->SetActorScale3D(S);TestGem->UpdateOptics(TestGem->Depth);}
  const bool Budget=FullCount<=MaxFullGems&&MediumCount<=MaxMediumGems;
  FString Json=FString::Printf(TEXT("{\"pickup\":%s,\"held_full\":%s,\"release_idle_tick_disabled\":%s,\"restored_flags\":%s,\"nonuniform_rejected\":%s,\"budget_ok\":%s,\"all_pass\":%s}"),
   TestPickup?TEXT("true"):TEXT("false"),TestFull?TEXT("true"):TEXT("false"),TestRelease?TEXT("true"):TEXT("false"),TestRestore?TEXT("true"):TEXT("false"),ScaleRejected?TEXT("true"):TEXT("false"),Budget?TEXT("true"):TEXT("false"),TestPickup&&TestFull&&TestRelease&&TestRestore&&ScaleRejected&&Budget?TEXT("true"):TEXT("false"));
  FFileHelper::SaveStringToFile(Json,*((PerfDir.IsEmpty()?FPaths::ProjectSavedDir():PerfDir)/TEXT("functional.json")));
  UE_LOG(LogTemp,Display,TEXT("[GemFunctional] %s"),*Json);TestStage=4;
 }
}
