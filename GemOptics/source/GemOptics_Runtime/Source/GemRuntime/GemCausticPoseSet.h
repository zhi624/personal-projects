#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GemRuntimeActors.h"
#include "GemCausticPoseSet.generated.h"

USTRUCT(BlueprintType)
struct FGemCausticLookup {
 GENERATED_BODY()
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) bool Valid=false;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) int32 YawBase=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) int32 PitchBase=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) float YawAlpha=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) float PitchAlpha=0;
 UPROPERTY(VisibleAnywhere,BlueprintReadOnly) float HeightAlpha=0;
};
UCLASS(BlueprintType)
class GEMRUNTIME_API UGemCausticPoseSet : public UDataAsset {
 GENERATED_BODY()
public:
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") EGemCut Cut=EGemCut::Round;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float IOR=2.417f;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float Dispersion=.044f;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") FVector Absorption=FVector::ZeroVector;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float Height0MM=2.15f;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float Height1MM=4.3f;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float MinPitch=-15;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float PitchStep=15;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") int32 PitchCount=3;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") int32 YawCount=8;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float MaxRoll=5;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Quality") bool AllowApproximateInterpolation=false;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") int32 TilePixels=128;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") int32 Border=2;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") float HalfExtentMM=15;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") TObjectPtr<UTexture2D> Atlas;
 UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Bake") TObjectPtr<UMaterialInterface> Material;
 UFUNCTION(BlueprintPure,Category="Gem") FGemCausticLookup Lookup(FRotator Rotation,float HeightMM) const;
};
