#include "GemRuntimeActors.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/App.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#include "UnrealClient.h"
#include "Materials/Material.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/DateTime.h"
#include "GemPerfViewExtension.h"
#include "GemCausticPoseSet.h"
#include "GemV3Validation.h"
#include "Components/InputComponent.h"
#include "InputCoreTypes.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

// GemPerf v3 header. Naming follows the spec strictly:
//  - Assigned*  = manager STATE, not "actually drawn"
//  - CandidateVisible = frustum-candidate count, not submitted geometry
//  - SceneDrawCalls = GNumDrawCallsRHI[0], WHOLE scene draw calls
//  - InternalWidth/Height come from FViewInfo::ViewRect on the render thread
static FString PerfCsvHeader(){return TEXT(
 "RunID,TestCase,BuildID,Timestamp,FrameIndex,WallFrameMs,GameMs,RenderMs,"
 "GpuTimeMs,RawGpuTimeValue,GpuSampleFrame,GpuSampleAgeFrames,GpuSampleValid,"
 "GpuSampleFresh,GpuDuplicateRuns,GpuTimeSource,ManagerMs,"
 "RegisteredCount,CandidateVisibleCount,SceneDrawCalls,"
 "AssignedFullCount,AssignedMediumCount,AssignedLowCount,CausticCount,QualitySwitchCount,"
 "InteractionState,OutputWidth,OutputHeight,InternalWidth,InternalHeight,InternalSource,"
 "WindowFocused,WindowMinimized,EventMarker\n");}

AGemDemoGameMode::AGemDemoGameMode(){DefaultPawnClass=nullptr;}

AMovingGem::AMovingGem(){PrimaryActorTick.bCanEverTick=false;Gem=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Gem"));SetRootComponent(Gem);Gem->SetMobility(EComponentMobility::Movable);Gem->SetCastShadow(false);Gem->SetCollisionProfileName(TEXT("PhysicsActor"));Gem->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);}
void AMovingGem::BeginPlay(){Super::BeginPlay();InitialPosition=GetActorLocation();}
void AMovingGem::OnConstruction(const FTransform& T){Super::OnConstruction(T);UploadedCPD.Reset();HasOptics=false;if(Profile&&Profile!=AppliedProfile)ApplyProfile(Profile);UpdateOptics(Depth<0?32:Depth);}
void AMovingGem::ApplyProfile(UGemOpticsProfile* P){
 if(!P)return;Profile=P;AppliedProfile=P;Cut=P->Cut;IOR=P->IOR;Dispersion=P->Dispersion;AbsorptionPerMM=P->AbsorptionPerMM;Brightness=P->Gain;PathThreshold=P->PathThreshold;
 if(P->Mesh)Gem->SetStaticMesh(P->Mesh);if(P->Material)Gem->SetMaterial(0,P->Material);
 UploadedCPD.Reset();UpdateOptics(FMath::Max(Depth,0));
}
void AMovingGem::SetHeld(bool Held){
 if(IsHeld==Held)return;
 if(Held){SavedHero=Hero;SavedCaustic=Caustic;SavedDemoMotion=DemoMotion;Hero=true;Caustic=false;DemoMotion=false;}
 else{Hero=SavedHero;Caustic=SavedCaustic;DemoMotion=SavedDemoMotion;InitialPosition=GetActorLocation();}
 IsHeld=Held;
}
bool AMovingGem::IsCausticBakeCompatible() const {
 return !UsesSceneEnvironment&&Profile&&Profile->CausticBakedCut==Cut&&FMath::IsNearlyEqual(Profile->CausticBakedIOR,IOR)&&FMath::IsNearlyEqual(Profile->CausticBakedDispersion,Dispersion)&&Profile->CausticBakedAbsorption.Equals(AbsorptionPerMM)&&FMath::Abs(FMath::FindDeltaAngleDegrees(0.f,EnvironmentYaw))<.1f;
}
bool AMovingGem::IsPoseCacheCompatible() const {
 auto* P=Profile?Profile->CausticPoses.Get():nullptr;
 return !UsesSceneEnvironment&&P&&P->Atlas&&P->Material&&P->Cut==Cut&&FMath::IsNearlyEqual(P->IOR,IOR)&&FMath::IsNearlyEqual(P->Dispersion,Dispersion)&&P->Absorption.Equals(AbsorptionPerMM)&&FMath::Abs(FMath::FindDeltaAngleDegrees(0.f,EnvironmentYaw))<.1f;
}
void AMovingGem::UpdateOptics(int32 NewDepth){
 const FTransform T=Gem->GetComponentTransform();const FVector S=T.GetScale3D();
 const bool Uniform=S.X>0&&S.Y>0&&S.Z>0&&FMath::IsNearlyEqual(S.X,S.Y,.0001)&&FMath::IsNearlyEqual(S.X,S.Z,.0001);
 Gem->SetVisibility(Uniform);
 if(!Uniform)return;
 Depth=FMath::Clamp(NewDepth,0,32);
 TArray<float,TInlineAllocator<28>> Data;Data.Init(0,28);
 Data[0]=Depth;Data[1]=1.f/FMath::Max(S.X*100.f,.001f);
 FVector Ax[3]={T.GetUnitAxis(EAxis::X),T.GetUnitAxis(EAxis::Y),T.GetUnitAxis(EAxis::Z)};
 for(int32 i=0;i<3;i++)for(int32 j=0;j<3;j++)Data[2+i*3+j]=Ax[i][j];
 Data[11]=FMath::Max(Brightness,0.f);Data[12]=FMath::Clamp(IOR,1.01f,3.f);Data[13]=FMath::Clamp(Dispersion,0.f,.2f);
 for(int32 i=0;i<3;i++)Data[14+i]=FMath::Max(AbsorptionPerMM[i],0.0);
 Data[17]=float(Cut==EGemCut::Pear);Data[18]=FMath::Clamp(PathThreshold,1e-7f,.01f);Data[19]=FMath::DegreesToRadians(EnvironmentYaw);
 const FVector Origin=T.GetLocation();for(int32 i=0;i<3;i++)Data[24+i]=Origin[i];
 if(UploadedCPD.Num()!=Data.Num())UploadedCPD.Init(TNumericLimits<float>::Max(),Data.Num());
 bool Changed=false;for(int32 i=0;i<Data.Num();i++)if(UploadedCPD[i]!=Data[i]){Changed=true;break;}
 if(Changed){Gem->SetCustomPrimitiveDataFloatArray(0,MakeArrayView(Data));UploadedCPD=Data;}
 HasOptics=true;LastTransform=T;LastBrightness=Brightness;
}
AGemRenderManager::AGemRenderManager(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostPhysics;SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));}

void AGemRenderManager::WriteEvent(const FString& Msg){
 if(PerfPath.IsEmpty())return;
 const FString EvPath=FPaths::GetPath(PerfPath)/TEXT("events.csv");
 const FString Line=FString::Printf(TEXT("%.3f,%s,%s\n"),FPlatformTime::Seconds()-PerfStartSeconds,*PerfRun,*Msg);
 FFileHelper::SaveStringToFile(Line,*EvPath,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
}

void AGemRenderManager::WriteRuntimeActual(){
 if(PerfDir.IsEmpty())return;
 FString RHI=TEXT("unknown");
 if(GDynamicRHI)RHI=GDynamicRHI->GetName();
 auto CVStr=[](const TCHAR* Name)->FString{auto* C=IConsoleManager::Get().FindConsoleVariable(Name);return C?C->GetString():FString(TEXT("<missing>"));};
 FVector Eye(0,0,0);FRotator Rot(0,0,0);float Fov=0;
 if(auto* PC=UGameplayStatics::GetPlayerController(this,0)){PC->GetPlayerViewPoint(Eye,Rot);if(PC->PlayerCameraManager)Fov=PC->PlayerCameraManager->GetFOVAngle();}
 else if(PreviewCamera){Eye=PreviewCamera->GetActorLocation();Rot=PreviewCamera->GetActorRotation();Fov=PreviewCamera->GetCameraComponent()->FieldOfView;}
 FString MatPath=TEXT("none");
 for(TActorIterator<AMovingGem> I(GetWorld());I;++I)if(I->Gem&&I->Gem->GetMaterial(0)){MatPath=I->Gem->GetMaterial(0)->GetPathName();break;}
 const FString J=FString::Printf(
  TEXT("{\n  \"run_id\":\"%s\",\n  \"engine_version\":\"%s\",\n  \"rhi\":\"%s\",\n")
  TEXT("  \"r_ScreenPercentage\":\"%s\",\n  \"r_DynamicRes_OperationMode\":\"%s\",\n  \"r_VSync\":\"%s\",\n  \"t_MaxFPS\":\"%s\",\n  \"r_SetRes\":\"%s\",\n")
  TEXT("  \"camera_location\":\"%.2f,%.2f,%.2f\",\n  \"camera_rotation\":\"%.2f,%.2f,%.2f\",\n  \"camera_fov\":%.2f,\n  \"first_gem_material\":\"%s\",\n")
  TEXT("  \"internal_size_source\":\"RenderThread.FViewInfo.ViewRect (primary player view)\",\n  \"internal_width\":%d,\n  \"internal_height\":%d,\n  \"internal_seen\":%d,\n")
  TEXT("  \"gpu_time_source\":\"RHIGetGPUFrameCycles() -> GGPUFrameTime atomic; latest completed GPU span, latency unknown, NOT pure shader cost\",\n  \"recorder_version\":\"GemPerf-v4\"\n}\n"),
  *PerfRun,TEXT("++UE5+Release-5.7-CL-51494982"),*RHI,
  *CVStr(TEXT("r.ScreenPercentage")),*CVStr(TEXT("r.DynamicRes.OperationMode")),*CVStr(TEXT("r.VSync")),*CVStr(TEXT("t.MaxFPS")),*CVStr(TEXT("r.SetRes")),
  Eye.X,Eye.Y,Eye.Z,Rot.Pitch,Rot.Yaw,Rot.Roll,Fov,*MatPath,
  (int32)FPlatformAtomics::AtomicRead(&FGemPerfViewExtension::GMainViewW),
  (int32)FPlatformAtomics::AtomicRead(&FGemPerfViewExtension::GMainViewH),
  (int32)FPlatformAtomics::AtomicRead(&FGemPerfViewExtension::GMainViewSeen));
 FFileHelper::SaveStringToFile(J,*(PerfDir/TEXT("runtime_actual.json")));
}

void AGemRenderManager::BeginPlay(){
 Super::BeginPlay();
 if(FParse::Param(FCommandLine::Get(),TEXT("GemV3Test")))GetWorld()->SpawnActor<AGemV3Validation>();
 UseLegacyScheduler=FParse::Param(FCommandLine::Get(),TEXT("GemEveryFrameQuality"));
 bScheduleAB=FParse::Param(FCommandLine::Get(),TEXT("GemScheduleAB"));
 bEnvironmentAB=FParse::Param(FCommandLine::Get(),TEXT("GemEnvironmentAB"));
 if(bEnvironmentAB){ABAnalytic=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/RuntimeV2/M_GemRuntimeV2.M_GemRuntimeV2"));ABCached=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/RuntimeV2/MI_GemCachedEnvironment.MI_GemCachedEnvironment"));}
 FString PerfArg;
 if(FParse::Value(FCommandLine::Get(),TEXT("GemPerf="),PerfArg)&&!PerfArg.IsEmpty()){
  PerfPath=PerfArg;PerfDir=FPaths::GetPath(PerfPath);bPerfOn=true;PerfStartSeconds=FPlatformTime::Seconds();PerfLastWallSeconds=PerfStartSeconds;
  FParse::Value(FCommandLine::Get(),TEXT("GemRun="),PerfRun);
  FParse::Value(FCommandLine::Get(),TEXT("GemCase="),PerfCase);
  FParse::Value(FCommandLine::Get(),TEXT("GemBuild="),PerfBuild);
  FParse::Value(FCommandLine::Get(),TEXT("GemEvent="),PerfEvent);
  double WarmSec=30,DurSec=120;
  FParse::Value(FCommandLine::Get(),TEXT("GemWarmup="),WarmSec);
  FParse::Value(FCommandLine::Get(),TEXT("GemDuration="),DurSec);
  PerfWarmupSec=WarmSec;PerfDurationSec=DurSec;
  FParse::Value(FCommandLine::Get(),TEXT("GemBounces="),PerfBounceOverride);
  FParse::Value(FCommandLine::Get(),TEXT("GemScreenPct="),PerfScreenPct);
  FString Mode;FParse::Value(FCommandLine::Get(),TEXT("GemMode="),Mode);
  if(Mode==TEXT("A0")){PerfMode=1;bPerfHideGems=true;bPerfNoCaustics=true;}
  else if(Mode==TEXT("A1")){PerfMode=2;bPerfNoCaustics=true;}
  else if(Mode==TEXT("A2")){PerfMode=3;bPerfNoCaustics=true;}
  else if(Mode==TEXT("A3")){PerfMode=4;}
  else if(Mode==TEXT("A4")){PerfMode=5;bPerfHideGems=true;bPerfNoCaustics=true;}
  else if(Mode==TEXT("B0")){PerfMode=10;}
  else if(Mode==TEXT("B1")){PerfMode=11;bPerfNoBudget=true;}
  else if(Mode==TEXT("MAGENTA")){PerfMode=20;bPerfNoCaustics=true;}
  else if(Mode==TEXT("REAL")){PerfMode=21;bPerfNoCaustics=true;}
  else if(Mode==TEXT("REALCAU")){PerfMode=22;}
  else if(Mode==TEXT("SWITCH")){PerfMode=30;bPerfNoCaustics=true;}
  if(PerfScreenPct>0)if(auto* CV=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))CV->Set((float)PerfScreenPct,ECVF_SetByConsole);
  FFileHelper::SaveStringToFile(PerfCsvHeader(),*PerfPath);
  UE_LOG(LogTemp,Display,TEXT("[GemPerf-v4] recording %s run=%s mode=%s warm=%.0fs dur=%.0fs"),*PerfPath,*PerfRun,*Mode,WarmSec,DurSec);
 }
 if(auto* PC=UGameplayStatics::GetPlayerController(this,0))if(PreviewCamera)PC->SetViewTarget(PreviewCamera);
 const bool Freeze=FParse::Param(FCommandLine::Get(),TEXT("GemFreezeMotion"));
 const bool Cached=FParse::Param(FCommandLine::Get(),TEXT("GemBakedEnvironment"));
 for(TActorIterator<AMovingGem> I(GetWorld());I;++I){if(Freeze)I->DemoMotion=false;if(Cached)if(auto* M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/RuntimeV2/MI_GemCachedEnvironment.MI_GemCachedEnvironment")))I->Gem->SetMaterial(0,M);}
 int32 Count=0;if(!FParse::Value(FCommandLine::Get(),TEXT("GemTestCount="),Count)){if(bPerfOn)WriteRuntimeActual();return;}
 Count=FMath::Clamp(Count,1,256);TArray<AMovingGem*> Found;for(TActorIterator<AMovingGem> I(GetWorld());I;++I)Found.Add(*I);
 if(Found.IsEmpty()){if(bPerfOn)WriteRuntimeActual();return;}
 UStaticMesh* Mesh=Found[0]->Gem->GetStaticMesh();auto* Mat=Found[0]->Gem->GetMaterial(0);
 while(Found.Num()>Count){Found.Last()->Destroy();Found.Pop();}
 while(Found.Num()<Count){int32 i=Found.Num();auto* G=GetWorld()->SpawnActor<AMovingGem>();G->Gem->SetStaticMesh(Mesh);G->Gem->SetMaterial(0,Mat);G->SetActorScale3D(FVector(.02));G->SetActorLocation(FVector((i%10-4.5)*16,(i/10)*20,4.3));Found.Add(G);}
 const int32 Columns=FMath::CeilToInt(FMath::Sqrt(float(Count)));
 for(int32 i=0;i<Found.Num();i++){
  auto* G=Found[i];if(Found[0]->Profile)G->ApplyProfile(Found[0]->Profile);
  G->DemoMotion=!Freeze&&G->DemoMotion;G->Hero=i<2;G->SetActorScale3D(FVector(Count==1?.04:.02));G->SetActorLocation(FVector((i%Columns-(Columns-1)*.5)*16,(i/Columns)*20,Count==1?8.6:4.3));G->InitialPosition=G->GetActorLocation();
  if(Cached)G->Gem->SetMaterial(0,Mat);
 }
 if(bPerfOn&&PerfMode==2){PerfSavedMaterial=Mat;auto* S=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));if(S)for(auto* G:Found)G->Gem->SetMaterial(0,S);}
 if(bPerfOn&&(PerfMode==20||PerfMode==30)){
  PerfSavedMaterial=Mat;
  PerfMagentaMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/Runtime/M_VizMagenta.M_VizMagenta"));
  if(!PerfMagentaMaterial)PerfMagentaMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
  if(PerfMode==20&&PerfMagentaMaterial)for(auto* G:Found)G->Gem->SetMaterial(0,PerfMagentaMaterial);
  UE_LOG(LogTemp,Display,TEXT("[GemPerf-v4] VIZ material: %s"),PerfMagentaMaterial?*PerfMagentaMaterial->GetName():TEXT("NONE"));
 }
 if(bPerfHideGems)for(auto* G:Found)G->Gem->SetVisibility(false);
 if(bPerfOn)WriteRuntimeActual();
}
void AGemRenderManager::EnsurePool(){
 const int32 Count=FMath::Clamp(MaxCaustics,0,32);
 while(Pool.Num()<Count){auto* P=NewObject<UStaticMeshComponent>(this);P->SetupAttachment(GetRootComponent());P->SetMobility(EComponentMobility::Movable);P->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));P->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/Runtime/M_CausticRuntime.M_CausticRuntime")));P->SetCollisionEnabled(ECollisionEnabled::NoCollision);P->SetCastShadow(false);P->SetComponentTickEnabled(false);P->RegisterComponent();Pool.Add(P);}
 for(auto P:Pool)P->SetVisibility(false);
}
bool AGemRenderManager::HasProjectedCaustic(AMovingGem* Target) const {for(int32 i=0;i<Owners.Num()&&i<Pool.Num();i++)if(Owners[i].Get()==Target&&Pool[i]->IsVisible())return true;return false;}
void AGemRenderManager::FlushPerf(){
 if(PerfRows.IsEmpty())return;
 FString All;for(const FString& Row:PerfRows)All+=Row;
 PerfRows.Reset();
 FFileHelper::SaveStringToFile(All,*PerfPath,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
}
void AGemRenderManager::EndPlay(const EEndPlayReason::Type Reason){
 FlushPerf();if(bPerfOn)WriteRuntimeActual();Super::EndPlay(Reason);
}
void AGemRenderManager::Tick(float Dt){
 TRACE_CPUPROFILER_EVENT_SCOPE(GemManagerTick);
 const uint64 PerfT0=bPerfOn?FPlatformTime::Cycles64():0;
 Super::Tick(Dt);Clock+=Dt;Refresh-=Dt;Print+=Dt;QualityClock-=Dt;CausticClock-=Dt;
 bool HeldState=false,MembershipChanged=false;
 if(Refresh<=0){Refresh=1;TArray<TWeakObjectPtr<AMovingGem>> Found;for(TActorIterator<AMovingGem> I(GetWorld());I;++I)Found.Add(*I);MembershipChanged=Found!=Gems;Gems=MoveTemp(Found);Registered=Gems.Num();}
 if(bPerfOn&&(bScheduleAB||bEnvironmentAB)){
  const double T=FPlatformTime::Seconds()-PerfStartSeconds-PerfWarmupSec;
  const int32 Phase=T<0?-1:FMath::FloorToInt(T/12.0);
  if(Phase>=0&&Phase!=ABPhase){
   ABPhase=Phase;const bool B=Phase%2!=0;
   if(bScheduleAB){UseLegacyScheduler=B;PerfEvent=B?TEXT("Schedule_EveryFrame"):TEXT("Schedule_Cadence");}
   else{PerfEvent=B?TEXT("Environment_Cached"):TEXT("Environment_Analytic");for(auto Weak:Gems)if(auto* G=Weak.Get())G->Gem->SetMaterial(0,B?ABCached:ABAnalytic);}
   QualityClock=0;WriteEvent(PerfEvent);
  }
 }
 for(auto Weak:Gems)if(auto* G=Weak.Get()){
  HeldState|=G->IsHeld;
  if(G->DemoMotion){G->SetActorLocation(G->InitialPosition+FVector(FMath::Sin(Clock)*6,0,0));G->SetActorRotation(FRotator(0,Clock*20,0));}
  // Live transforms and color edits remain responsive at render cadence.
  G->UpdateOptics(FMath::Max(G->Depth,0));if(bPerfHideGems)G->Gem->SetVisibility(false);
 }
 for(int32 i=0;i<Owners.Num()&&i<Pool.Num();i++){
  auto* G=Owners[i].Get();if(!G||G->IsHeld||!G->Caustic||G->UsesSceneEnvironment){Pool[i]->SetVisibility(false);continue;}
  FVector Now=G->GetActorLocation(),Delta=Now-LastPositions[i],N=ReceiverNormals[i];Delta.Z=-(N.X*Delta.X+N.Y*Delta.Y)/FMath::Max(N.Z,.01);Pool[i]->AddWorldOffset(Delta);if(!OwnerPoseCaches.IsValidIndex(i)||!OwnerPoseCaches[i])Pool[i]->SetWorldRotation(FRotationMatrix::MakeFromZX(N,G->GetActorForwardVector()).Rotator());LastPositions[i]=Now;
 }
 FVector Eye;FRotator Rot;float Fov=50;
 if(auto* PC=UGameplayStatics::GetPlayerController(this,0)){PC->GetPlayerViewPoint(Eye,Rot);if(PC->PlayerCameraManager)Fov=PC->PlayerCameraManager->GetFOVAngle();}
 else if(PreviewCamera){Eye=PreviewCamera->GetActorLocation();Rot=PreviewCamera->GetActorRotation();Fov=PreviewCamera->GetCameraComponent()->FieldOfView;}else return;
 int32 W=1280,H=720;if(auto* PC=UGameplayStatics::GetPlayerController(this,0))PC->GetViewportSize(W,H);
 const float Focal=.5f*FMath::Max(W,1)/FMath::Tan(FMath::DegreesToRadians(Fov*.5f));
 int32 AssignedFull=FullCount,AssignedMedium=MediumCount,AssignedLow=CachedLow,CandidateVisible=CachedCandidateVisible,QualitySwitches=0;
 struct FEntry{AMovingGem* G;float Pixels;float Score;};TArray<FEntry,TInlineAllocator<128>> Entries;
 const bool Reclassify=UseLegacyScheduler||QualityClock<=0||HeldState!=bLastHeldState||MembershipChanged;
 if(HeldState!=bLastHeldState)WriteEvent(HeldState?TEXT("HELD_BEGIN"):TEXT("HELD_END"));
 bLastHeldState=HeldState;
 if(Reclassify){
  QualityClock=FMath::Max(QualityInterval,.01f);AssignedFull=AssignedMedium=AssignedLow=CandidateVisible=0;
  const FVector Forward=Rot.Vector(),Right=FRotationMatrix(Rot).GetUnitAxis(EAxis::Y),Up=FRotationMatrix(Rot).GetUnitAxis(EAxis::Z);
  const float TanH=FMath::Tan(FMath::DegreesToRadians(Fov*.5f)),TanV=TanH*FMath::Max(H,1)/FMath::Max(W,1);
  for(auto Weak:Gems)if(auto* G=Weak.Get()){
   const FVector V=G->Gem->Bounds.Origin-Eye;const float Z=FVector::DotProduct(V,Forward),Radius=G->Gem->Bounds.SphereRadius;
   const bool Candidate=!G->IsHidden()&&Z+Radius>0&&FMath::Abs(FVector::DotProduct(V,Right))<Z*TanH+Radius*FMath::Sqrt(1+TanH*TanH)&&FMath::Abs(FVector::DotProduct(V,Up))<Z*TanV+Radius*FMath::Sqrt(1+TanV*TanV);
   float P=Candidate?2*Radius*Focal/FMath::Max(Z,1.f):0;G->ProjectedPixels=P;if(Candidate)CandidateVisible++;
   Entries.Add({G,P,P+(G->IsHeld?200000.f:G->Hero?100000.f:0.f)+(G->Depth==FullBounces?30.f:G->Depth==MediumBounces?12.f:0.f)});
  }
  Entries.Sort([](const FEntry&A,const FEntry&B){if(A.Score==B.Score)return A.G->GetUniqueID()<B.G->GetUniqueID();return A.Score>B.Score;});
  for(auto& E:Entries){auto* G=E.G;const float P=E.Pixels;int32 NewDepth=0;
   if(PerfMode==1)continue;
   if(PerfBounceOverride>0)NewDepth=P>24?FMath::Clamp(PerfBounceOverride,0,32):0;
   else if(bPerfNoBudget)NewDepth=P>24?FullBounces:0;
   else{
    const bool Hold=Clock-G->LastQualityChange<QualityHoldSeconds;
    const bool WantFull=G->IsHeld||G->Hero||P>(G->Depth==FullBounces?170:200)||(Hold&&P>24&&G->Depth==FullBounces);
    const bool WantMedium=P>(G->Depth==MediumBounces?68:80)||(Hold&&P>24&&G->Depth==MediumBounces);
    if((P>0||G->IsHeld)&&WantFull&&AssignedFull<FMath::Max(MaxFullGems,0))NewDepth=FMath::Clamp(FullBounces,1,32);
    else if(P>0&&WantMedium&&AssignedMedium<FMath::Max(MaxMediumGems,0))NewDepth=FMath::Clamp(MediumBounces,1,32);
    else if(P>(G->Depth==LowBounces?20:24))NewDepth=FMath::Clamp(LowBounces,1,32);
   }
   if(NewDepth==FullBounces)AssignedFull++;else if(NewDepth==MediumBounces)AssignedMedium++;else if(NewDepth>0)AssignedLow++;
   if(NewDepth!=G->Depth){QualitySwitches++;G->LastQualityChange=Clock;}
   G->UpdateOptics(NewDepth);if(bPerfHideGems)G->Gem->SetVisibility(false);
  }
  FullCount=AssignedFull;MediumCount=AssignedMedium;CachedLow=AssignedLow;CachedCandidateVisible=CandidateVisible;
 }
 QualitySwitchCount=QualitySwitches;
 if(!bScreenshotRequested&&Clock>5&&FParse::Param(FCommandLine::Get(),TEXT("GemScreenshots"))&&!FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen"))&&GEngine&&GEngine->GameViewport&&GEngine->GameViewport->Viewport){
  FScreenshotRequest::RequestScreenshot(PerfDir/TEXT("main.png"),false,false);bScreenshotRequested=true;
 }
 if(FParse::Param(FCommandLine::Get(),TEXT("GemFunctional")))RunFunctionalChecks();
 if(bPerfNoCaustics){for(auto P:Pool)P->SetVisibility(false);CausticCount=0;Owners.Reset();}
 else if(CausticClock<=0){
  CausticClock=.1f;EnsurePool();CausticCount=0;Owners.Reset();LastPositions.Reset();ReceiverNormals.Reset();OwnerPoseCaches.Reset();int32 Queries=0;
  // Cached screen sizes are refreshed at QualityInterval. No extra per-frame sort.
  if(Entries.IsEmpty())for(auto Weak:Gems)if(auto* G=Weak.Get())Entries.Add({G,G->ProjectedPixels,0});
  for(auto& E:Entries){auto* G=E.G;if(G->IsHeld||!G->Caustic||E.Pixels<40||CausticCount>=FMath::Min(MaxCaustics,Pool.Num()))continue;
   if(Queries>=FMath::Max(0,MaxCaustics)*2)break;Queries++;
   const FVector Pos=G->GetActorLocation();FHitResult Hit;FCollisionQueryParams Q;Q.AddIgnoredActor(this);for(auto Weak:Gems)if(auto* Other=Weak.Get())Q.AddIgnoredActor(Other);
   if(!GetWorld()->LineTraceSingleByChannel(Hit,Pos,Pos-FVector(0,0,MaxCausticDistance),ECC_Visibility,Q)||Hit.ImpactNormal.Z<.5)continue;
   const float Scale=G->Gem->GetComponentScale().X*100,Height=Pos.Z-Hit.ImpactPoint.Z;if(Scale<=0)continue;
   auto* Pose=G->Profile?G->Profile->CausticPoses.Get():nullptr;FGemCausticLookup Lookup;
   UMaterialInterface* CM=nullptr;
   if(Pose){
    if(!G->IsPoseCacheCompatible()||Hit.ImpactNormal.Z<.995f)continue;
    Lookup=Pose->Lookup(G->GetActorRotation(),Height/Scale);if(!Lookup.Valid)continue;
    if((!Pose->AllowApproximateInterpolation||!G->ApproximateMovingCaustic)&&FMath::Abs(FRotator::NormalizeAxis(G->GetActorRotation().Roll))>.05f)continue;
    if((!Pose->AllowApproximateInterpolation||!G->ApproximateMovingCaustic)&&((!FMath::IsNearlyZero(Lookup.YawAlpha,.001f)&&!FMath::IsNearlyEqual(Lookup.YawAlpha,1.f,.001f))||(!FMath::IsNearlyZero(Lookup.PitchAlpha,.001f)&&!FMath::IsNearlyEqual(Lookup.PitchAlpha,1.f,.001f))||(!FMath::IsNearlyZero(Lookup.HeightAlpha,.001f)&&!FMath::IsNearlyEqual(Lookup.HeightAlpha,1.f,.001f))))continue;
    CM=Pose->Material;
   }else{
    const bool Exact=FMath::Abs(Height/Scale-2.15)<.15&&G->GetActorUpVector().Z>.999&&FMath::Abs(G->GetActorRotation().Yaw)<.5;
    if(!Exact&&!G->ApproximateMovingCaustic)continue;
    const bool Matches=G->IsCausticBakeCompatible();CM=Matches?G->Profile->CausticMaterial.Get():nullptr;
    if(!CM&&(G->UsesSceneEnvironment||G->Profile||G->Cut!=EGemCut::Round||!FMath::IsNearlyEqual(G->IOR,2.417f,.001f)||!G->AbsorptionPerMM.IsNearlyZero()))continue;
   }
   auto* P=Pool[CausticCount++].Get();P->SetMaterial(0,CM?CM:LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/Runtime/M_CausticRuntime.M_CausticRuntime")));
   P->SetCustomPrimitiveDataFloat(0,FMath::Max(G->Brightness*G->RuntimeEnvironmentGain,0.f));
   if(Pose){P->SetCustomPrimitiveDataFloat(1,Lookup.YawBase);P->SetCustomPrimitiveDataFloat(2,Lookup.PitchBase);P->SetCustomPrimitiveDataFloat(3,Lookup.YawAlpha);P->SetCustomPrimitiveDataFloat(4,Lookup.PitchAlpha);P->SetCustomPrimitiveDataFloat(5,Lookup.HeightAlpha);P->SetCustomPrimitiveDataFloat(6,1.f/FMath::Max(2*Pose->HalfExtentMM*Scale,.001f));}
   Owners.Add(G);LastPositions.Add(Pos);ReceiverNormals.Add(Hit.ImpactNormal);OwnerPoseCaches.Add(Pose!=nullptr);P->SetWorldLocation(Hit.ImpactPoint+Hit.ImpactNormal*.15);P->SetWorldRotation(Pose?FRotator::ZeroRotator:FRotationMatrix::MakeFromZX(Hit.ImpactNormal,G->GetActorForwardVector()).Rotator());
   const float Foot=Pose?2*Pose->HalfExtentMM*Scale:30*Scale*(G->ApproximateMovingCaustic?FMath::Clamp(Height/(2.15f*Scale),.7f,2.f):1.f);P->SetWorldScale3D(FVector(Foot/100,Foot/100,1));P->SetVisibility(true);
  }
 }
 if(bPerfOn)ManagerMilliseconds=FPlatformTime::ToMilliseconds(FPlatformTime::Cycles64()-PerfT0);
 if(bPerfOn){
  const double NowWall=FPlatformTime::Seconds();
  const double WallFrameMs=(NowWall-PerfLastWallSeconds)*1000.0;
  PerfLastWallSeconds=NowWall;
  const double Elapsed=NowWall-PerfStartSeconds;
  if(Elapsed>=PerfWarmupSec&&Elapsed<=PerfWarmupSec+PerfDurationSec){
   ++PerfFrames;
   const uint32 RawGpu=RHIGetGPUFrameCycles();
   if(RawGpu==PerfLastRawGpu)PerfGpuDuplicateRuns++;else PerfGpuDuplicateRuns=0;
   PerfLastRawGpu=RawGpu;
   const double GameMs=FPlatformTime::ToMilliseconds(GGameThreadTime);
   const double RenderMs=FPlatformTime::ToMilliseconds(GRenderThreadTime);
   const double GpuMs=FPlatformTime::ToMilliseconds((uint64)RawGpu);
   const double ManagerMs=ManagerMilliseconds;
   const int32 IW=(int32)FPlatformAtomics::AtomicRead(&FGemPerfViewExtension::GMainViewW);
   const int32 IH=(int32)FPlatformAtomics::AtomicRead(&FGemPerfViewExtension::GMainViewH);
   const FString IWS=IW>0?FString::FromInt(IW):FString();
   const FString IHS=IH>0?FString::FromInt(IH):FString();
   const FString Src=IW>0?FString(TEXT("RenderThread.FViewInfo.ViewRect")):FString();
   const int32 Valid=RawGpu>0?1:0;
   // Equality of values does not reveal GPU sample freshness. Leave it unknown.
   PerfRows.Add(FString::Printf(TEXT("%s,%s,%s,%.3f,%d,%.4f,%.4f,%.4f,%.4f,%u,,,%d,,%d,RHIGetGPUFrameCycles/GGPUFrameTime,%.4f,%d,%d,%d,%d,%d,%d,%d,%d,%s,%d,%d,%s,%s,%s,,,%s\n"),
    *PerfRun,*PerfCase,*PerfBuild,Elapsed,(int32)GFrameCounter,
    WallFrameMs,GameMs,RenderMs,GpuMs,RawGpu,
    Valid,PerfGpuDuplicateRuns,ManagerMs,
    Registered,CandidateVisible,(int32)GNumDrawCallsRHI[0],
    AssignedFull,AssignedMedium,AssignedLow,CausticCount,QualitySwitches,
    HeldState?TEXT("Held"):TEXT("World"),W,H,*IWS,*IHS,*Src,*PerfEvent));
   if(PerfRows.Num()>=512)FlushPerf();
  }
 }
 if(bPerfOn&&PerfDurationSec>0&&FPlatformTime::Seconds()-PerfStartSeconds>PerfWarmupSec+PerfDurationSec){
 FlushPerf();WriteRuntimeActual();if(FParse::Param(FCommandLine::Get(),TEXT("GemAutoQuit")))FPlatformMisc::RequestExit(false);
 bPerfOn=false;
 }
 if(Print>5){Print=0;UE_LOG(LogTemp,Display,TEXT("[GemRuntime] total=%d assigned_full=%d assigned_med=%d caustics=%d"),Registered,FullCount,MediumCount,CausticCount);}
 if(!WroteSmoke&&Clock>5&&GetWorld()->IsGameWorld()){
  WroteSmoke=true;int32 TestCount=0;FParse::Value(FCommandLine::Get(),TEXT("GemTestCount="),TestCount);
  int32 Moved=0;for(auto Weak:Gems)if(auto* G=Weak.Get())if(G->DemoMotion&&!G->GetActorLocation().Equals(G->InitialPosition,.1))Moved++;
  FString Record=FString::Printf(TEXT("{\"count\":%d,\"full\":%d,\"medium\":%d,\"caustics\":%d,\"moving_actors_observed\":%d,\"budget_ok\":%s}"),Registered,FullCount,MediumCount,CausticCount,Moved,(FullCount<=MaxFullGems&&MediumCount<=MaxMediumGems&&CausticCount<=MaxCaustics)?TEXT("true"):TEXT("false"));
  FFileHelper::SaveStringToFile(Record,*(FPaths::ProjectSavedDir()/FString::Printf(TEXT("GemSmoke_%d.json"),TestCount)));}
}
