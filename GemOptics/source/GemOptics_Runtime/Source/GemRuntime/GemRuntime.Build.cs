using UnrealBuildTool;
public class GemRuntime : ModuleRules {
 public GemRuntime(ReadOnlyTargetRules Target) : base(Target) {
 PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
 PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","InputCore","RenderCore","RHI"});
 PrivateDependencyModuleNames.Add("Renderer");
 if(Target.bBuildEditor)PrivateDependencyModuleNames.Add("AssetRegistry");
 PrivateIncludePaths.Add(System.IO.Path.Combine(EngineDirectory,"Source/Runtime/Renderer/Private"));
 PrivateIncludePaths.Add(System.IO.Path.Combine(EngineDirectory,"Source/Runtime/Renderer/Internal"));
 }
}
