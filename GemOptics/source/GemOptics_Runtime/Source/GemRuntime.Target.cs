using UnrealBuildTool;
public class GemRuntimeTarget : TargetRules {
 public GemRuntimeTarget(TargetInfo Target):base(Target){Type=TargetType.Game;DefaultBuildSettings=BuildSettingsVersion.V6;IncludeOrderVersion=EngineIncludeOrderVersion.Unreal5_7;ExtraModuleNames.Add("GemRuntime");}
}
