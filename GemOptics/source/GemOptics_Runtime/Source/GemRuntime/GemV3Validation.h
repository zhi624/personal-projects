#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GemV3Validation.generated.h"
class AMovingGem;
class AGemInteractionController;
class AGemEnvironmentRig;
class AGemRenderManager;
class AStaticMeshActor;
UCLASS()
class GEMRUNTIME_API AGemV3Validation : public AActor {
 GENERATED_BODY()
public:
 AGemV3Validation();
 virtual void Tick(float Delta) override;
private:
 UPROPERTY() TObjectPtr<AMovingGem> Target;
 UPROPERTY() TObjectPtr<AGemInteractionController> Controller;
 UPROPERTY() TObjectPtr<AGemEnvironmentRig> Rig;
 UPROPERTY() TObjectPtr<AGemRenderManager> Manager;
 UPROPERTY() TObjectPtr<AStaticMeshActor> Blocker;
 FTransform Original;
 TMap<FString,bool> Checks;
 float Clock=0;
 int32 Stage=0,Captures=0,MaxQueries=0;
 FString Directory;
 void Shot(const TCHAR* Name);
 AStaticMeshActor* Wall(FVector Position,FVector Scale);
 void Check(const TCHAR* Name,bool Passed);
};
