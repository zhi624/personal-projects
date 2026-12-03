#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GemEnvironmentRig.generated.h"
class USceneCaptureComponentCube;
class UTextureCube;
class UTextureRenderTargetCube;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class AMovingGem;
UENUM(BlueprintType)
enum class EGemEnvironmentSource : uint8 { Analytic, CubeAsset, SceneProbe };
// One shared probe/material per rig, never one render target per gemstone.
UCLASS()
class GEMRUNTIME_API AGemEnvironmentRig : public AActor {
 GENERATED_BODY()
public:
 AGemEnvironmentRig();
 virtual void BeginPlay() override;
 virtual void Tick(float Delta) override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<USceneCaptureComponentCube> Capture;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Environment") EGemEnvironmentSource Source=EGemEnvironmentSource::Analytic;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Environment") TObjectPtr<UTextureCube> EnvironmentCube;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Environment") TObjectPtr<UMaterialInterface> BaseMaterial;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Environment") float Gain=1;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Environment") float Yaw=0;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Probe",meta=(ClampMin="32",ClampMax="256")) int32 Resolution=128;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Probe") bool AutoCapture=false;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Probe",meta=(ClampMin="0.5")) float CaptureInterval=1;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 CaptureCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 BoundGemCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") int32 SharedMaterialCount=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") float LastCaptureCpuMs=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Stats") bool EnvironmentReady=false;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Transient,Category="Probe") TObjectPtr<UTextureRenderTargetCube> ProbeTexture;
 UFUNCTION(BlueprintCallable,Category="Environment") void RefreshEnvironment();
 UFUNCTION(BlueprintCallable,Category="Environment") void CaptureNow();
private:
 UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SharedMaterial;
 TMap<TWeakObjectPtr<AMovingGem>,TWeakObjectPtr<UMaterialInterface>> Originals;
 EGemEnvironmentSource LastSource=EGemEnvironmentSource::Analytic;
 TWeakObjectPtr<UTextureCube> LastCube;
 float LastGain=-1,LastYaw=-10000;
 double LastCapture=-10000;
 bool Active=true;
 void BindGems();
};
