#include "GemV3Validation.h"
#include "GemRuntimeActors.h"
#include "GemEnvironmentRig.h"
#include "GemCausticPoseSet.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTargetCube.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponentCube.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"

AGemV3Validation::AGemV3Validation(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostUpdateWork;}
void AGemV3Validation::Check(const TCHAR* Name,bool Passed){Checks.Add(Name,Passed);UE_LOG(LogTemp,Display,TEXT("[GemV3Test] %s=%s"),Name,Passed?TEXT("PASS"):TEXT("FAIL"));}
void AGemV3Validation::Shot(const TCHAR* Name){if(FParse::Param(FCommandLine::Get(),TEXT("GemV3Shots")))FScreenshotRequest::RequestScreenshot(Directory/(FString(Name)+TEXT(".png")),false,false);}
AStaticMeshActor* AGemV3Validation::Wall(FVector Pos,FVector Scale){auto* A=GetWorld()->SpawnActor<AStaticMeshActor>(Pos,FRotator::ZeroRotator);auto* C=A->GetStaticMeshComponent();C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));C->SetCollisionProfileName(TEXT("BlockAll"));A->SetActorScale3D(Scale);return A;}
void AGemV3Validation::Tick(float Dt){
 Super::Tick(Dt);Clock+=Dt;
 if(Controller)MaxQueries=FMath::Max(MaxQueries,Controller->PlacementQueries);
 if(Clock<Stage+1)return;
 auto* PC=UGameplayStatics::GetPlayerController(this,0);if(!PC)return;FVector Eye;FRotator Camera;PC->GetPlayerViewPoint(Eye,Camera);
 switch(Stage){
 case 0:{
  FString Path;FParse::Value(FCommandLine::Get(),TEXT("GemPerf="),Path);Directory=FPaths::GetPath(Path);
  for(TActorIterator<AMovingGem> I(GetWorld());I;++I)if(I->Hero){Target=*I;break;}
  for(TActorIterator<AGemEnvironmentRig> I(GetWorld());I;++I){Rig=*I;break;}
  for(TActorIterator<AGemRenderManager> I(GetWorld());I;++I){Manager=*I;break;}
  Check(TEXT("fixture_ready"),Target&&Rig&&Manager);
  if(!Target||!Rig||!Manager){Stage=100;return;}
  Original=Target->GetActorTransform();Controller=GetWorld()->SpawnActor<AGemInteractionController>();Shot(TEXT("analytic"));break;
 }
 case 1:
  Blocker=Wall((Eye+Original.GetLocation())*.5,FVector(1,.02,1));
  Check(TEXT("wall_blocks_direct_pickup"),!Controller->PickUp(Target)&&Controller->LastFailure==TEXT("Occluded")&&!Target->IsHeld);Blocker->Destroy();break;
 case 2:Check(TEXT("open_pickup"),Controller->PickUp(Target));break;
 case 3:
  Check(TEXT("held_full_and_clear"),Target->IsHeld&&Target->Depth==Manager->FullBounces&&Controller->IsPlacementClear(Target,Target->GetActorTransform()));Shot(TEXT("held_safe"));break;
 case 4:Blocker=Wall(Eye+Camera.Vector()*60,FVector(1,.02,1));Controller->InspectDistance=100;Controller->RotateHeld();break;
 case 5:
  Check(TEXT("moving_hold_stops_before_wall"),Controller->IsPlacementClear(Target,Target->GetActorTransform())&&FVector::DotProduct(Target->GetActorLocation()-Eye,Camera.Vector())<60);
  Check(TEXT("held_rotation_applied"),!Target->GetActorQuat().Equals(Original.GetRotation(),.001));
  Blocker->Destroy();Controller->InspectDistance=35;break;
 case 6:
  Blocker=Wall(Original.GetLocation(),FVector(.4));Check(TEXT("occupied_return_rejected"),!Controller->TryRelease()&&Controller->HeldGem==Target&&Controller->LastFailure==TEXT("ReturnBlocked"));break;
 case 7:
  Blocker->Destroy();break;
 case 8:
  Check(TEXT("release_restores_transform"),Controller->TryRelease()&&!Target->IsHeld&&Target->GetActorTransform().Equals(Original,.01)&&!Controller->IsActorTickEnabled());
  Check(TEXT("bounded_hold_queries"),MaxQueries<=4);
  Target->SetActorLocation(FVector(Original.GetLocation().X,Original.GetLocation().Y,Target->GetActorScale3D().X*100*4.3f));Target->SetActorRotation(FRotator(15,45,0));break;
 case 9:
  Check(TEXT("pose_key_projects"),Manager->HasProjectedCaustic(Target));Shot(TEXT("pose_key"));Target->SetActorLocation(Target->GetActorLocation()+FVector(0,0,100));break;
 case 10:
  Check(TEXT("out_of_height_cache_hidden"),!Manager->HasProjectedCaustic(Target));Target->SetActorTransform(Original);break;
 case 11:{
  auto* P=Target->Profile->CausticPoses.Get();Check(TEXT("pose_metadata_and_bounds"),P&&P->Lookup(FRotator(0,359.9f,0),2.15f).Valid&&!P->Lookup(FRotator(30,0,0),2.15f).Valid&&!P->Lookup(FRotator(0,0,20),2.15f).Valid);
  const float ND=Target->IOR;Target->IOR+=.1f;Check(TEXT("optics_change_rejects_cache"),!Target->IsPoseCacheCompatible());Target->IOR=ND;
  Rig->Source=EGemEnvironmentSource::CubeAsset;Rig->RefreshEnvironment();break;
 }
 case 12:
  Check(TEXT("shared_cube_environment"),Rig->SharedMaterialCount==1&&Rig->BoundGemCount>=8&&Target->UsesSceneEnvironment);
  Check(TEXT("external_environment_hides_fixed_caustic"),!Manager->HasProjectedCaustic(Target));Shot(TEXT("cube_environment"));break;
 case 13:Rig->Source=EGemEnvironmentSource::SceneProbe;Rig->Resolution=128;Rig->RefreshEnvironment();Captures=Rig->CaptureCount;break;
 case 14:
  Check(TEXT("scene_probe_single_capture"),Captures==1&&Rig->ProbeTexture&&Rig->ProbeTexture->SizeX==128&&!Rig->Capture->bCaptureEveryFrame&&Rig->CaptureCount==Captures);
  Check(TEXT("probe_excludes_gems_and_caustic_owner"),Rig->Capture->HiddenActors.Contains(Target)&&Rig->Capture->HiddenActors.Contains(Manager));Rig->CaptureNow();break;
 case 15:Check(TEXT("manual_probe_refresh"),Rig->CaptureCount==Captures+1);Shot(TEXT("scene_probe"));break;
 case 16:Rig->Source=EGemEnvironmentSource::Analytic;Rig->RefreshEnvironment();break;
 case 17:
  Check(TEXT("analytic_restores_cache"),!Target->UsesSceneEnvironment&&Manager->HasProjectedCaustic(Target));Shot(TEXT("restored"));break;
 case 18:{
  bool All=true;FString Json=TEXT("{\"checks\":{");bool First=true;
  for(auto& Pair:Checks){if(!First)Json+=TEXT(",");First=false;Json+=FString::Printf(TEXT("\"%s\":%s"),*Pair.Key,Pair.Value?TEXT("true"):TEXT("false"));All&=Pair.Value;}
  Json+=FString::Printf(TEXT("},\"all_pass\":%s,\"max_hold_queries\":%d,\"probe_captures\":%d,\"shared_materials\":%d}"),All?TEXT("true"):TEXT("false"),MaxQueries,Rig->CaptureCount,Rig->SharedMaterialCount);
  FFileHelper::SaveStringToFile(Json,*(Directory/TEXT("v3_checks.json")));UE_LOG(LogTemp,Display,TEXT("[GemV3Test] ALL_PASS=%s"),All?TEXT("true"):TEXT("false"));SetActorTickEnabled(false);break;
 }
 default:break;
 }
 Stage++;
}
