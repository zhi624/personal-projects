#include "GemRuntimeActors.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InputComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "InputCoreTypes.h"
#include "Camera/CameraActor.h"
#include "GemEnvironmentRig.h"
#include "EngineUtils.h"

namespace {
FVector HalfSize(AMovingGem* G,float Margin){return G->Gem->GetStaticMesh()->GetBounds().BoxExtent*G->Gem->GetComponentScale().GetAbs()+FVector(Margin);}
FVector CenterOffset(AMovingGem* G,const FQuat& Q){return Q.RotateVector(G->Gem->GetStaticMesh()->GetBounds().Origin*G->Gem->GetComponentScale());}
FCollisionQueryParams Query(const AActor* Self,AMovingGem* G,APlayerController* PC){FCollisionQueryParams Q(SCENE_QUERY_STAT(GemHold),false);Q.AddIgnoredActor(Self);Q.AddIgnoredActor(G);if(PC&&PC->GetPawn())Q.AddIgnoredActor(PC->GetPawn());return Q;}
}
AGemInteractionController::AGemInteractionController(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=false;PrimaryActorTick.TickGroup=TG_PrePhysics;}
void AGemInteractionController::BeginPlay(){
 Super::BeginPlay();auto* PC=UGameplayStatics::GetPlayerController(this,0);if(!PC)return;EnableInput(PC);
 InputComponent->BindKey(EKeys::E,IE_Pressed,this,&AGemInteractionController::TogglePickup);
 InputComponent->BindKey(EKeys::R,IE_Pressed,this,&AGemInteractionController::RotateHeld);
 InputComponent->BindKey(EKeys::MouseScrollUp,IE_Pressed,this,&AGemInteractionController::MoveCloser);
 InputComponent->BindKey(EKeys::MouseScrollDown,IE_Pressed,this,&AGemInteractionController::MoveFarther);
 InputComponent->BindKey(EKeys::Left,IE_Pressed,this,&AGemInteractionController::LookLeft);
 InputComponent->BindKey(EKeys::Right,IE_Pressed,this,&AGemInteractionController::LookRight);
 InputComponent->BindKey(EKeys::Up,IE_Pressed,this,&AGemInteractionController::LookUp);
 InputComponent->BindKey(EKeys::Down,IE_Pressed,this,&AGemInteractionController::LookDown);
 InputComponent->BindKey(EKeys::T,IE_Pressed,this,&AGemInteractionController::CycleEnvironment);
 InputComponent->BindKey(EKeys::C,IE_Pressed,this,&AGemInteractionController::RefreshProbe);
}
bool AGemInteractionController::IsPlacementClear(AMovingGem* G,const FTransform& T) const {
 if(!IsValid(G)||!G->Gem->GetStaticMesh())return false;
 auto* PC=UGameplayStatics::GetPlayerController(this,0);auto Q=Query(this,G,PC);
 const auto Bounds=G->Gem->GetStaticMesh()->GetBounds();const FVector Scale=T.GetScale3D().GetAbs();
 return !GetWorld()->OverlapBlockingTestByChannel(T.GetLocation()+T.GetRotation().RotateVector(Bounds.Origin*Scale),T.GetRotation(),InteractionChannel,FCollisionShape::MakeBox(Bounds.BoxExtent*Scale+FVector(Clearance)),Q);
}
bool AGemInteractionController::FindSafePlacement(AMovingGem* G,const FVector& Desired,const FQuat& Rotation,FVector& Safe,bool Initial){
 auto* PC=UGameplayStatics::GetPlayerController(this,0);if(!PC)return false;
 FVector Eye;FRotator Camera;PC->GetPlayerViewPoint(Eye,Camera);auto Q=Query(this,G,PC);
 const FVector Offset=CenterOffset(G,Rotation);const FCollisionShape Shape=FCollisionShape::MakeBox(HalfSize(G,0));
 FHitResult Hit;Safe=Desired;PlacementQueries=0;
 ++PlacementQueries;
 if(GetWorld()->SweepSingleByChannel(Hit,Eye,Desired+Offset,Rotation,InteractionChannel,Shape,Q)){
  if(Hit.bStartPenetrating){LastFailure=TEXT("CameraSpaceBlocked");return false;}
  Safe=Hit.Location+Hit.Normal*(FMath::Max(Clearance,0.f)+.25f)-Offset;LastFailure=TEXT("HoldBlocked");
 }
 ++PlacementQueries;
 if(GetWorld()->SweepSingleByChannel(Hit,G->GetActorLocation()+CenterOffset(G,G->GetActorQuat()),Safe+Offset,Rotation,InteractionChannel,Shape,Q)){
  if(Initial||Hit.bStartPenetrating){LastFailure=TEXT("PickupPathBlocked");return false;}
  Safe=Hit.Location+Hit.Normal*(FMath::Max(Clearance,0.f)+.25f)-Offset;LastFailure=TEXT("HoldBlocked");
 }
 ++PlacementQueries;
 if(!IsPlacementClear(G,FTransform(Rotation,Safe,G->GetActorScale3D()))){LastFailure=TEXT("PlacementBlocked");return false;}
 return true;
}
bool AGemInteractionController::PickUp(AMovingGem* Target){
 LastFailure=NAME_None;auto* PC=UGameplayStatics::GetPlayerController(this,0);
 if(!PC||!IsValid(Target)||!Target->CanInteract||Target->IsHeld||!Target->Gem->GetStaticMesh()||!Target->Gem->IsVisible()){LastFailure=TEXT("InvalidTarget");return false;}
 FVector Eye;FRotator Rot;PC->GetPlayerViewPoint(Eye,Rot);
 if(FVector::Dist(Eye,Target->GetActorLocation())>Reach){LastFailure=TEXT("BeyondReach");return false;}
 auto Q=Query(this,Target,PC);if(HeldGem)Q.AddIgnoredActor(HeldGem);FHitResult Hit;
 if(GetWorld()->LineTraceSingleByChannel(Hit,Eye,Target->Gem->Bounds.Origin,InteractionChannel,Q)){LastFailure=TEXT("Occluded");return false;}
 const float Distance=FMath::Max(InspectDistance,Target->Gem->Bounds.SphereRadius+NearClipMargin);FVector Safe;
 if(!FindSafePlacement(Target,Eye+Rot.Vector()*Distance,Target->GetActorQuat(),Safe,true))return false;
 if(HeldGem&&!TryRelease())return false;
 HeldGem=Target;PickupTransform=Target->GetActorTransform();WasSimulating=Target->Gem->IsSimulatingPhysics();SavedCollision=Target->Gem->GetCollisionEnabled();
 SavedLinearVelocity=Target->Gem->GetPhysicsLinearVelocity();SavedAngularVelocity=Target->Gem->GetPhysicsAngularVelocityInRadians();
 Target->Gem->SetSimulatePhysics(false);Target->Gem->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 InspectRotation=Target->GetActorRotation();Target->SetHeld(true);Target->SetActorLocation(Safe);SetActorTickEnabled(true);return true;
}
void AGemInteractionController::FinishRelease(){
 if(IsValid(HeldGem)){
  HeldGem->SetHeld(false);HeldGem->Gem->SetCollisionEnabled(SavedCollision);HeldGem->Gem->SetSimulatePhysics(WasSimulating);
  if(WasSimulating){HeldGem->Gem->SetPhysicsLinearVelocity(SavedLinearVelocity);HeldGem->Gem->SetPhysicsAngularVelocityInRadians(SavedAngularVelocity);}
 }
 HeldGem=nullptr;SetActorTickEnabled(false);
}
bool AGemInteractionController::TryRelease(){
 if(!IsValid(HeldGem)){FinishRelease();return true;}
 const FTransform Destination=ReturnToPickupTransform?PickupTransform:HeldGem->GetActorTransform();
 if(!IsPlacementClear(HeldGem,Destination)){LastFailure=TEXT("ReturnBlocked");return false;}
 HeldGem->SetActorTransform(Destination);FinishRelease();LastFailure=NAME_None;return true;
}
void AGemInteractionController::Release(){TryRelease();}
void AGemInteractionController::TogglePickup(){
 if(HeldGem){TryRelease();return;}auto* PC=UGameplayStatics::GetPlayerController(this,0);if(!PC)return;
 FVector Eye;FRotator Rot;PC->GetPlayerViewPoint(Eye,Rot);FHitResult Hit;FCollisionQueryParams Q;Q.AddIgnoredActor(this);if(PC->GetPawn())Q.AddIgnoredActor(PC->GetPawn());
 if(GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Rot.Vector()*Reach,InteractionChannel,Q))PickUp(Cast<AMovingGem>(Hit.GetActor()));
}
void AGemInteractionController::RotateHeld(){InspectRotation.Yaw+=15;InspectRotation.Roll+=7.5;}
void AGemInteractionController::MoveCloser(){InspectDistance=FMath::Clamp(InspectDistance-5,15.f,150.f);}
void AGemInteractionController::MoveFarther(){InspectDistance=FMath::Clamp(InspectDistance+5,15.f,150.f);}
void AGemInteractionController::TurnCamera(float Yaw,float Pitch){if(auto* PC=UGameplayStatics::GetPlayerController(this,0))if(auto* Camera=Cast<ACameraActor>(PC->GetViewTarget())){FRotator R=Camera->GetActorRotation();R.Yaw+=Yaw;R.Pitch=FMath::Clamp(R.Pitch+Pitch,-85.f,85.f);Camera->SetActorRotation(R);}}
void AGemInteractionController::LookLeft(){TurnCamera(-3,0);}void AGemInteractionController::LookRight(){TurnCamera(3,0);}void AGemInteractionController::LookUp(){TurnCamera(0,3);}void AGemInteractionController::LookDown(){TurnCamera(0,-3);}
void AGemInteractionController::CycleEnvironment(){for(TActorIterator<AGemEnvironmentRig> I(GetWorld());I;++I){I->Source=EGemEnvironmentSource((int32(I->Source)+1)%3);I->RefreshEnvironment();break;}}
void AGemInteractionController::RefreshProbe(){for(TActorIterator<AGemEnvironmentRig> I(GetWorld());I;++I){I->CaptureNow();break;}}
void AGemInteractionController::Tick(float Dt){
 Super::Tick(Dt);auto* PC=UGameplayStatics::GetPlayerController(this,0);if(!PC||!IsValid(HeldGem)){FinishRelease();return;}
 FVector Eye;FRotator Rot;PC->GetPlayerViewPoint(Eye,Rot);const float Distance=FMath::Max(InspectDistance,HeldGem->Gem->Bounds.SphereRadius+NearClipMargin);
 const FVector Desired=FMath::VInterpTo(HeldGem->GetActorLocation(),Eye+Rot.Vector()*Distance,Dt,HoldSmoothing);
 const FQuat Rotation=FMath::QInterpTo(HeldGem->GetActorQuat(),InspectRotation.Quaternion(),Dt,HoldSmoothing);FVector Safe;
 LastFailure=NAME_None;if(FindSafePlacement(HeldGem,Desired,Rotation,Safe,false))HeldGem->SetActorLocationAndRotation(Safe,Rotation);
 else {++PlacementQueries;if(IsPlacementClear(HeldGem,FTransform(Rotation,HeldGem->GetActorLocation(),HeldGem->GetActorScale3D())))HeldGem->SetActorRotation(Rotation);}
}
void AGemInteractionController::EndPlay(const EEndPlayReason::Type Reason){FinishRelease();Super::EndPlay(Reason);}
