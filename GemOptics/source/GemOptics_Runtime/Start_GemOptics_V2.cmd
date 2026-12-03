@echo off
set "GemUE=C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%GemUE%" (
 echo UE5.7 was not found. Open GemRuntime.uproject and load /Game/GemOptics/RuntimeV2/GemDemoV2.
 pause
 exit /b 1
)
start "GemOptics V2" "%GemUE%" "%~dp0GemRuntime.uproject" /Game/GemOptics/RuntimeV2/GemDemoV2 -game -windowed -ResX=1280 -ResY=720 -nosplash
