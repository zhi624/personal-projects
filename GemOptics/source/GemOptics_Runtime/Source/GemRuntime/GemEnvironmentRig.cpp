#include "GemEnvironmentRig.h"
#include "GemRuntimeActors.h"
#include "Components/SceneCaptureComponentCube.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/TextureCube.h"
#include "Engine/TextureRenderTargetCube.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"

AGemEnvironmentRig::AGemEnvironmentRig(){
 PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickInterval=.25f;
 Capture=CreateDefaultSubobject<USceneCaptureComponentCube>(TEXT("SharedEnvironmentCapture"));SetRootComponent(Capture);
 Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;Capture->CaptureSource=ESceneCaptureSource::SCS_SceneColorHDR;
}
void AGemEnvironmentRig::BeginPlay(){
 Super::BeginPlay();for(TActorIterator<AGemEnvironmentRig> I(GetWorld());I;++I)if(*I!=this&&I->SharedMaterial){Active=false;SetActorTickEnabled(false);return;}
 RefreshEnvironment();
}
void AGemEnvironmentRig::BindGems(){
 BoundGemCount=0;if(!SharedMaterial)return;
 for(TActorIterator<AMovingGem> I(GetWorld());I;++I){auto* G=*I;auto* Current=G->Gem->GetMaterial(0);
  if(Current!=SharedMaterial&&Current!=BaseMaterial)continue;
  if(Current!=SharedMaterial){Originals.FindOrAdd(G)=Current;G->Gem->SetMaterial(0,SharedMaterial);}
  G->UsesSceneEnvironment=Source!=EGemEnvironmentSource::Analytic||FMath::Abs(FMath::FindDeltaAngleDegrees(0.f,Yaw))>.001f;G->RuntimeEnvironmentGain=FMath::Max(Gain,0.f);BoundGemCount++;
 }
}
void AGemEnvironmentRig::CaptureNow(){
 if(!Active||Source!=EGemEnvironmentSource::SceneProbe)return;
 const double Start=FPlatformTime::Seconds();
 const int32 Size=FMath::Clamp(int32(FMath::RoundUpToPowerOfTwo(FMath::Max(Resolution,32))),32,256);
 if(!ProbeTexture||ProbeTexture->SizeX!=Size){ProbeTexture=NewObject<UTextureRenderTargetCube>(this);ProbeTexture->ClearColor=FLinearColor::Black;ProbeTexture->bHDR=true;ProbeTexture->bAutoGenerateMips=false;ProbeTexture->InitAutoFormat(Size);ProbeTexture->UpdateResourceImmediate(true);}
 Capture->TextureTarget=ProbeTexture;Capture->HiddenActors.Reset();Capture->HiddenActors.Add(this);
 for(TActorIterator<AMovingGem> I(GetWorld());I;++I)Capture->HiddenActors.Add(*I);
 for(TActorIterator<AGemRenderManager> I(GetWorld());I;++I)Capture->HiddenActors.Add(*I);
 Capture->CaptureScene();CaptureCount++;LastCapture=FPlatformTime::Seconds();
 LastCaptureCpuMs=(LastCapture-Start)*1000;
 if(SharedMaterial)SharedMaterial->SetTextureParameterValue(TEXT("SceneEnvironment"),ProbeTexture);
}
void AGemEnvironmentRig::RefreshEnvironment(){
 if(!Active)return;if(!BaseMaterial)BaseMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/RuntimeV3/M_GemRuntimeV3.M_GemRuntimeV3"));
 if(!SharedMaterial&&BaseMaterial){SharedMaterial=UMaterialInstanceDynamic::Create(BaseMaterial,this);SharedMaterialCount=SharedMaterial?1:0;}
 if(!SharedMaterial)return;
 if(Source==EGemEnvironmentSource::SceneProbe&&(!ProbeTexture||LastSource!=Source))CaptureNow();
 if(Source==EGemEnvironmentSource::CubeAsset&&EnvironmentCube)SharedMaterial->SetTextureParameterValue(TEXT("SceneEnvironment"),EnvironmentCube);
 if(Source==EGemEnvironmentSource::SceneProbe&&ProbeTexture)SharedMaterial->SetTextureParameterValue(TEXT("SceneEnvironment"),ProbeTexture);
 const bool HasCube=Source==EGemEnvironmentSource::SceneProbe?ProbeTexture!=nullptr:EnvironmentCube!=nullptr;
 EnvironmentReady=Source==EGemEnvironmentSource::Analytic||HasCube;
 SharedMaterial->SetScalarParameterValue(TEXT("UseSceneEnvironment"),Source!=EGemEnvironmentSource::Analytic&&HasCube?1:0);
 SharedMaterial->SetScalarParameterValue(TEXT("EnvironmentGain"),FMath::Max(Gain,0.f));SharedMaterial->SetScalarParameterValue(TEXT("GlobalEnvironmentYaw"),FMath::DegreesToRadians(Yaw));
 LastSource=Source;LastCube=EnvironmentCube;LastGain=Gain;LastYaw=Yaw;BindGems();
}
void AGemEnvironmentRig::Tick(float Dt){
 Super::Tick(Dt);if(Source!=LastSource||EnvironmentCube!=LastCube.Get()||Gain!=LastGain||Yaw!=LastYaw)RefreshEnvironment();else BindGems();
 if(Source==EGemEnvironmentSource::SceneProbe&&AutoCapture&&FPlatformTime::Seconds()-LastCapture>=FMath::Max(.5f,CaptureInterval))CaptureNow();
}
void AGemEnvironmentRig::EndPlay(const EEndPlayReason::Type Reason){
 for(auto& Item:Originals)if(auto* G=Item.Key.Get()){if(G->Gem->GetMaterial(0)==SharedMaterial)G->Gem->SetMaterial(0,Item.Value.Get());G->UsesSceneEnvironment=false;G->RuntimeEnvironmentGain=1;}
 Super::EndPlay(Reason);
}
