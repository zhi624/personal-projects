from pathlib import Path
r=Path(__file__).resolve().parent
p=r/'Source/GemRuntime/GemRuntimeActors.cpp'
s=p.read_text(encoding='utf8')
s=s.replace('for(int32 i=0;i<Data.Num();i++)if(UploadedCPD[i]!=Data[i]){Gem->SetCustomPrimitiveDataFloat(i,Data[i]);UploadedCPD[i]=Data[i];}', 'bool Changed=false;for(int32 i=0;i<Data.Num();i++)if(UploadedCPD[i]!=Data[i]){Changed=true;break;}\n if(Changed){Gem->SetCustomPrimitiveDataFloatArray(0,MakeArrayView(Data));UploadedCPD=Data;}')
start=s.index('void AGemRenderManager::Tick(float Dt)')
perf=s[s.index(' if(bPerfOn){',start):s.index(' // SWITCH mode:',start)]
perf=perf.replace('const double ManagerMs=FPlatformTime::ToMilliseconds(FPlatformTime::Cycles64()-PerfT0);','const double ManagerMs=ManagerMilliseconds;')
perf=perf.replace('const int32 Fresh=PerfGpuDuplicateRuns<3?1:0;','// Equality of values does not reveal GPU sample freshness. Leave it unknown.')
perf=perf.replace('const int32 Valid=RawGpu>0?1:0;','const int32 Valid=RawGpu>0?1:0;')
perf=perf.replace('SceneView.UnscaledViewRect','RenderThread.FViewInfo.ViewRect')
perf=perf.replace('%u,,,%d,%d,%d,RHIGetGPUFrameCycles','%u,,,%d,,%d,RHIGetGPUFrameCycles').replace('Valid,Fresh,PerfGpuDuplicateRuns','Valid,PerfGpuDuplicateRuns')
perf=perf.replace('if(PerfRows.Num()>=100)FlushPerf();','if(PerfRows.Num()>=512)FlushPerf();')
tail=s[s.index(' if(Print>5)',start):]
tick=r'''void AGemRenderManager::EndPlay(const EEndPlayReason::Type Reason){
 FlushPerf();if(bPerfOn)WriteRuntimeActual();Super::EndPlay(Reason);
}
void AGemRenderManager::Tick(float Dt){
 TRACE_CPUPROFILER_EVENT_SCOPE(GemManagerTick);
 const uint64 PerfT0=bPerfOn?FPlatformTime::Cycles64():0;
 Super::Tick(Dt);Clock+=Dt;Refresh-=Dt;Print+=Dt;QualityClock-=Dt;CausticClock-=Dt;
 bool HeldState=false,MembershipChanged=false;
 if(Refresh<=0){Refresh=1;TArray<TWeakObjectPtr<AMovingGem>> Found;for(TActorIterator<AMovingGem> I(GetWorld());I;++I)Found.Add(*I);MembershipChanged=Found!=Gems;Gems=MoveTemp(Found);Registered=Gems.Num();}
 for(auto Weak:Gems)if(auto* G=Weak.Get()){
  HeldState|=G->IsHeld;
  if(G->DemoMotion){G->SetActorLocation(G->InitialPosition+FVector(FMath::Sin(Clock)*6,0,0));G->SetActorRotation(FRotator(0,Clock*20,0));}
  // Live transforms and color edits remain responsive at render cadence.
  G->UpdateOptics(FMath::Max(G->Depth,0));if(bPerfHideGems)G->Gem->SetVisibility(false);
 }
 for(int32 i=0;i<Owners.Num()&&i<Pool.Num();i++){
  auto* G=Owners[i].Get();if(!G||G->IsHeld||!G->Caustic){Pool[i]->SetVisibility(false);continue;}
  FVector Now=G->GetActorLocation(),Delta=Now-LastPositions[i],N=ReceiverNormals[i];Delta.Z=-(N.X*Delta.X+N.Y*Delta.Y)/FMath::Max(N.Z,.01);Pool[i]->AddWorldOffset(Delta);Pool[i]->SetWorldRotation(FRotationMatrix::MakeFromZX(N,G->GetActorForwardVector()).Rotator());LastPositions[i]=Now;
 }
 FVector Eye;FRotator Rot;float Fov=50;
 if(auto* PC=UGameplayStatics::GetPlayerController(this,0)){PC->GetPlayerViewPoint(Eye,Rot);if(PC->PlayerCameraManager)Fov=PC->PlayerCameraManager->GetFOVAngle();}
 else if(PreviewCamera){Eye=PreviewCamera->GetActorLocation();Rot=PreviewCamera->GetActorRotation();Fov=PreviewCamera->GetCameraComponent()->FieldOfView;}else return;
 int32 W=1280,H=720;if(auto* PC=UGameplayStatics::GetPlayerController(this,0))PC->GetViewportSize(W,H);
 const float Focal=.5f*FMath::Max(W,1)/FMath::Tan(FMath::DegreesToRadians(Fov*.5f));
 int32 AssignedFull=FullCount,AssignedMedium=MediumCount,AssignedLow=CachedLow,CandidateVisible=CachedCandidateVisible,QualitySwitches=0;
 struct FEntry{AMovingGem* G;float Pixels;float Score;};TArray<FEntry,TInlineAllocator<128>> Entries;
 const bool Reclassify=UseLegacyScheduler||QualityClock<=0||HeldState!=bLastHeldState||MembershipChanged;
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
 if(bPerfNoCaustics){for(auto P:Pool)P->SetVisibility(false);CausticCount=0;Owners.Reset();}
 else if(CausticClock<=0){
  CausticClock=.1f;EnsurePool();CausticCount=0;Owners.Reset();LastPositions.Reset();ReceiverNormals.Reset();int32 Queries=0;
  // Cached screen sizes are refreshed at QualityInterval. No extra per-frame sort.
  if(Entries.IsEmpty())for(auto Weak:Gems)if(auto* G=Weak.Get())Entries.Add({G,G->ProjectedPixels,0});
  for(auto& E:Entries){auto* G=E.G;if(G->IsHeld||!G->Caustic||E.Pixels<40||CausticCount>=FMath::Min(MaxCaustics,Pool.Num()))continue;
   if(Queries>=FMath::Max(0,MaxCaustics)*2)break;Queries++;
   const FVector Pos=G->GetActorLocation();FHitResult Hit;FCollisionQueryParams Q;Q.AddIgnoredActor(this);for(auto Weak:Gems)if(auto* Other=Weak.Get())Q.AddIgnoredActor(Other);
   if(!GetWorld()->LineTraceSingleByChannel(Hit,Pos,Pos-FVector(0,0,MaxCausticDistance),ECC_Visibility,Q)||Hit.ImpactNormal.Z<.5)continue;
   const float Scale=G->Gem->GetComponentScale().X*100,Height=Pos.Z-Hit.ImpactPoint.Z;if(Scale<=0)continue;
   const bool Exact=FMath::Abs(Height/Scale-2.15)<.15&&G->GetActorUpVector().Z>.999&&FMath::Abs(G->GetActorRotation().Yaw)<.5;
   if(!Exact&&!G->ApproximateMovingCaustic)continue;
   // Hide mismatched shape/color/IOR caustics unless a matching profile supplies one.
   UMaterialInterface* CM=G->Profile?G->Profile->CausticMaterial.Get():nullptr;
   if(!CM&&(G->Cut!=EGemCut::Round||!FMath::IsNearlyEqual(G->IOR,2.417f,.001f)||!G->AbsorptionPerMM.IsNearlyZero()))continue;
   auto* P=Pool[CausticCount++].Get();P->SetMaterial(0,CM?CM:LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/GemOptics/Runtime/M_CausticRuntime.M_CausticRuntime")));
   Owners.Add(G);LastPositions.Add(Pos);ReceiverNormals.Add(Hit.ImpactNormal);P->SetWorldLocation(Hit.ImpactPoint+Hit.ImpactNormal*.15);P->SetWorldRotation(FRotationMatrix::MakeFromZX(Hit.ImpactNormal,G->GetActorForwardVector()).Rotator());
   const float Foot=30*Scale*(G->ApproximateMovingCaustic?FMath::Clamp(Height/(2.15f*Scale),.7f,2.f):1.f);P->SetWorldScale3D(FVector(Foot/100,Foot/100,1));P->SetVisibility(true);
  }
 }
 if(bPerfOn)ManagerMilliseconds=FPlatformTime::ToMilliseconds(FPlatformTime::Cycles64()-PerfT0);
'''
s=s[:start]+tick+perf+''' if(bPerfOn&&PerfDurationSec>0&&FPlatformTime::Seconds()-PerfStartSeconds>PerfWarmupSec+PerfDurationSec){
 FlushPerf();WriteRuntimeActual();if(FParse::Param(FCommandLine::Get(),TEXT("GemAutoQuit")))FPlatformMisc::RequestExit(false);
 bPerfOn=false;
 }
'''+tail
s=s.replace('FSceneView::UnscaledViewRect (main player view)','RenderThread.FViewInfo.ViewRect (primary player view)').replace('one-frame-delayed GPU span','latest completed GPU span, latency unknown').replace('GemPerf-v3','GemPerf-v4')
# Freshness must not be inferred from equal timing values; update explanatory comment.
s=s.replace('//  - InternalWidth/Height come from FSceneView::UnscaledViewRect (main view)','//  - InternalWidth/Height come from FViewInfo::ViewRect on the render thread')
# Optional scheduler control for reproducible paired tests.
s=s.replace('Super::BeginPlay();\n FString PerfArg;', 'Super::BeginPlay();\n UseLegacyScheduler=FParse::Param(FCommandLine::Get(),TEXT("GemEveryFrameQuality"));\n FString PerfArg;')
p.write_text(s,encoding='utf8')
