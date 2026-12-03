#include "GemAssetTools.h"
#include "GemRuntimeActors.h"
#include "Engine/Texture2D.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "StaticMeshCompiler.h"
#endif
UTexture2D* UGemAssetTools::ImportLinearTexture(const FString& FilePath,const FString& AssetPath,int32 W,int32 H){
#if WITH_EDITOR
 TArray<uint8> Bytes;if(W<=0||H<=0||!FFileHelper::LoadFileToArray(Bytes,*FilePath)||Bytes.Num()!=int64(W)*H*8)return nullptr;
 UPackage* Package=CreatePackage(*AssetPath);const FString Name=FPackageName::GetLongPackageAssetName(AssetPath);
 UTexture2D* Tex=FindObject<UTexture2D>(Package,*Name);
 if(!Tex){Tex=NewObject<UTexture2D>(Package,*Name,RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(Tex);}
 Tex->Source.Init(W,H,1,1,TSF_RGBA16F,Bytes.GetData());Tex->SRGB=false;Tex->CompressionSettings=TC_HDR;Tex->MipGenSettings=TMGS_NoMipmaps;Tex->NeverStream=true;Tex->UpdateResource();Tex->MarkPackageDirty();return Tex;
#else
 return nullptr;
#endif
}
void UGemAssetTools::RegisterGeneratedCaustic(UGemOpticsProfile* P){
#if WITH_EDITOR
 if(P){P->CausticBakedCut=P->Cut;P->CausticBakedIOR=P->IOR;P->CausticBakedDispersion=P->Dispersion;P->CausticBakedAbsorption=P->AbsorptionPerMM;P->MarkPackageDirty();}
#endif
}
TArray<FVector> UGemAssetTools::ReadImportedVertices(UStaticMesh* Mesh){
 TArray<FVector> Positions;
#if WITH_EDITOR
 if(!Mesh)return Positions;
 FStaticMeshCompilingManager::Get().FinishCompilation({Mesh});
 if(auto* Data=Mesh->GetRenderData())if(Data->LODResources.Num()>0){const auto& Buffer=Data->LODResources[0].VertexBuffers.PositionVertexBuffer;for(uint32 i=0;i<Buffer.GetNumVertices();i++)Positions.Add(FVector(Buffer.VertexPosition(i)));}
#endif
 return Positions;
}
