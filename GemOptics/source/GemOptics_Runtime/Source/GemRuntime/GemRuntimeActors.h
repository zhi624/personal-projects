#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "Engine/DataAsset.h"
#include "Engine/EngineTypes.h"
#include "GemRuntimeActors.generated.h"
class UStaticMeshComponent;
class UMaterialInterface;
class ACameraActor;
class UTexture2D;
class UStaticMesh;
class AGemInteractionController;
class UGemCausticPoseSet;

UCLASS()
class GEMRUNTIME_API AGemDemoGameMode : public AGameModeBase {
 GENERATED_BODY()
public:
 AGemDemoGameMode();
};

UENUM(BlueprintType)
enum class EGemCut : uint8 { Round, Pear };

// Shared immutable defaults; each gem uploads only its small CPD parameter block.
UCLASS(BlueprintType)
class GEMRUNTIME_API UGemOpticsProfile : public UDataAsset {
 GENERATED_BODY()
public:
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Gem") EGemCut Cut=EGemCut::Round;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Gem") TObjectPtr<UStaticMesh> Mesh;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Gem") TObjectPtr<UMaterialInterface> Material;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Gem") TObjectPtr<UMaterialInterface> CausticMaterial;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") TObjectPtr<UGemCausticPoseSet> CausticPoses;
 // Immutable provenance of the attached bake; changing optical defaults must not relabel old pixels.
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Bake") EGemCut CausticBakedCut=EGemCut::Round;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Bake") float CausticBakedIOR=2.417f;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Bake") float CausticBakedDispersion=.044f;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Bake") FVector CausticBakedAbsorption=FVector::ZeroVector;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Optics",meta=(ClampMin="1.01",ClampMax="3")) float IOR=2.417f;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Optics",meta=(ClampMin="0",ClampMax="0.2")) float Dispersion=.044f;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Optics") FVector AbsorptionPerMM=FVector::ZeroVector;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Optics") float Gain=4;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Optics") float PathThreshold=.0000001f;
};

UCLASS()
class GEMRUNTIME_API AMovingGem : public AActor {
 GENERATED_BODY()
public:
 AMovingGem();
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Gem;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Gem") bool Hero=false;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Gem") float Brightness=4;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Gem") bool Caustic=true;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Gem") bool ApproximateMovingCaustic=true;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Gem") bool DemoMotion=false;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Gem") TObjectPtr<UGemOpticsProfile> Profile;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Optics") EGemCut Cut=EGemCut::Round;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Optics",meta=(ClampMin="1.01",ClampMax="3")) float IOR=2.417f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Optics",meta=(ClampMin="0",ClampMax="0.2")) float Dispersion=.044f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Optics") FVector AbsorptionPerMM=FVector::ZeroVector;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Optics",meta=(ClampMin="0.0000001",ClampMax="0.01")) float PathThreshold=.0000001f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Optics") float EnvironmentYaw=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Interaction") bool IsHeld=false;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") bool CanInteract=true;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Transient,Category="Optics") bool UsesSceneEnvironment=false;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Transient,Category="Optics") float RuntimeEnvironmentGain=1;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") float ProjectedPixels=0;
 float LastQualityChange=-1000;
 FVector InitialPosition;
 int32 Depth=-1;
 FTransform LastTransform;
 float LastBrightness=-1;
 bool HasOptics=false;
 virtual void BeginPlay() override;
 virtual void OnConstruction(const FTransform& Transform) override;
 UFUNCTION(BlueprintCallable,Category="Gem") void SetHeld(bool Held);
 UFUNCTION(BlueprintCallable,Category="Gem") void ApplyProfile(UGemOpticsProfile* NewProfile);
 UFUNCTION(CallInEditor,Category="Gem") void RefreshProfile(){if(Profile)ApplyProfile(Profile);}
 UFUNCTION(BlueprintPure,Category="Gem") bool IsCausticBakeCompatible() const;
 UFUNCTION(BlueprintPure,Category="Gem") bool IsPoseCacheCompatible() const;
 void UpdateOptics(int32 NewDepth);
private:
 TArray<float> UploadedCPD;
 UPROPERTY() TObjectPtr<UGemOpticsProfile> AppliedProfile;
 bool SavedHero=false,SavedCaustic=false,SavedDemoMotion=false;
};

UCLASS()
class GEMRUNTIME_API AGemRenderManager : public AActor {
 GENERATED_BODY()
public:
 AGemRenderManager();
 virtual void BeginPlay() override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 UFUNCTION(BlueprintCallable,CallInEditor,Category="Preview") void PreviewStep(float Delta){Tick(Delta);}
 virtual void Tick(float Delta) override;
 virtual bool ShouldTickIfViewportsOnly() const override {return true;}
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") int32 MaxFullGems=2;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") int32 MaxMediumGems=8;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") int32 MaxCaustics=6;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") float MaxCausticDistance=180;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget",meta=(ClampMin="0.01")) float QualityInterval=.1f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget",meta=(ClampMin="0")) float QualityHoldSeconds=.35f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") int32 FullBounces=32;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") int32 MediumBounces=16;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") int32 LowBounces=8;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Budget") bool UseLegacyScheduler=false;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Preview") TObjectPtr<ACameraActor> PreviewCamera;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 Registered=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 FullCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 MediumCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 CausticCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 QualitySwitchCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") float ManagerMilliseconds=0;
 UFUNCTION(BlueprintPure,Category="Stats") bool HasProjectedCaustic(AMovingGem* Target) const;
private:
 UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pool;
 TArray<TWeakObjectPtr<AMovingGem>> Owners;
 TArray<FVector> LastPositions;
 TArray<FVector> ReceiverNormals;
 TArray<bool> OwnerPoseCaches;
 TArray<TWeakObjectPtr<AMovingGem>> Gems;
 float Refresh=0,Clock=0,Print=0,QualityClock=0,CausticClock=0;
 int32 CachedCandidateVisible=0,CachedLow=0;
 bool bLastHeldState=false;
 bool bScheduleAB=false,bEnvironmentAB=false;
 int32 ABPhase=-1;
 UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ABAnalytic;
 UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ABCached;
 bool bScreenshotRequested=false;
 UPROPERTY(Transient) TObjectPtr<AGemInteractionController> TestInteraction;
 UPROPERTY(Transient) TObjectPtr<AMovingGem> TestGem;
 int32 TestStage=0;
 bool TestPickup=false,TestFull=false,TestRelease=false,TestRestore=false;
 bool TestSavedHero=false,TestSavedCaustic=false;
 bool WroteSmoke=false;
 // ---- GemPerf v3 recorder ----
 FString PerfPath,PerfDir,PerfRun,PerfCase,PerfBuild,PerfEvent;
 TArray<FString> PerfRows;
 TArray<int32> PerfLastDepths;
 int32 PerfWarmupFrames=0,PerfFrames=0;      // warmup now specified in seconds -> converted
 double PerfWarmupSec=0,PerfDurationSec=0,PerfLastWallSeconds=0;
 int32 PerfMode=0;  // 0 normal,1..5 A0..A4,10 B0,11 B1,20 V-Magenta,21 V-Real,22 V-Real+Caustic,30 SWITCH
 int32 PerfBounceOverride=0,PerfScreenPct=0;
 int32 SwitchPhase=-1;
 double PerfStartSeconds=0;
 UMaterialInterface* PerfSavedMaterial=nullptr;
 UMaterialInterface* PerfMagentaMaterial=nullptr;
 bool bPerfOn=false,bPerfHideGems=false,bPerfNoCaustics=false,bPerfNoBudget=false;
 // GPU sample audit state
 uint32 PerfLastRawGpu=0;
 int32 PerfGpuDuplicateRuns=0;
 void FlushPerf();
 void EnsurePool();
 void WriteRuntimeActual();
 void WriteEvent(const FString& Msg);
 void RunFunctionalChecks();
};

// Opt-in controller for the standalone demo; no tick when no gem is held.
UCLASS()
class GEMRUNTIME_API AGemInteractionController : public AActor {
 GENERATED_BODY()
public:
 AGemInteractionController();
 virtual void BeginPlay() override;
 virtual void Tick(float Delta) override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") float Reach=250;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") float InspectDistance=35;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") bool ReturnToPickupTransform=true;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") float HoldSmoothing=12;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") float Clearance=.1f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") float NearClipMargin=12;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Interaction") TEnumAsByte<ECollisionChannel> InteractionChannel=ECC_Visibility;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Interaction") FName LastFailure;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Interaction") int32 PlacementQueries=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Interaction") TObjectPtr<AMovingGem> HeldGem;
 UFUNCTION(BlueprintCallable,Category="Interaction") bool PickUp(AMovingGem* Target);
 UFUNCTION(BlueprintCallable,Category="Interaction") void Release();
 UFUNCTION(BlueprintCallable,Category="Interaction") bool TryRelease();
 UFUNCTION(BlueprintPure,Category="Interaction") bool IsPlacementClear(AMovingGem* Target,const FTransform& Transform) const;
 UFUNCTION(BlueprintCallable,Category="Interaction") void TogglePickup();
 UFUNCTION(BlueprintCallable,Category="Interaction") void RotateHeld();
 void MoveCloser();
 void MoveFarther();
 void LookLeft();
 void LookRight();
 void LookUp();
 void LookDown();
 void CycleEnvironment();
 void RefreshProbe();
private:
 bool WasSimulating=false;
 TEnumAsByte<ECollisionEnabled::Type> SavedCollision;
 FRotator InspectRotation=FRotator::ZeroRotator;
 FTransform PickupTransform;
 FVector SavedLinearVelocity=FVector::ZeroVector,SavedAngularVelocity=FVector::ZeroVector;
 bool FindSafePlacement(AMovingGem* Target,const FVector& Desired,const FQuat& Rotation,FVector& SafeLocation,bool InitialPickup);
 void FinishRelease();
 void TurnCamera(float Yaw,float Pitch);
};
