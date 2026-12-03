#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GemAssetTools.generated.h"
class UTexture2D;
class UGemOpticsProfile;
class UStaticMesh;
UCLASS()
class GEMRUNTIME_API UGemAssetTools : public UBlueprintFunctionLibrary {
 GENERATED_BODY()
public:
 // Editor-only implementation. Input is tightly packed little-endian RGBA16F.
 UFUNCTION(BlueprintCallable,Category="Gem|Build")
 static UTexture2D* ImportLinearTexture(const FString& FilePath,const FString& AssetPath,int32 Width,int32 Height);
 UFUNCTION(BlueprintCallable,Category="Gem|Build")
 static void RegisterGeneratedCaustic(UGemOpticsProfile* Profile);
 UFUNCTION(BlueprintCallable,Category="Gem|Build")
 static TArray<FVector> ReadImportedVertices(UStaticMesh* Mesh);
};
