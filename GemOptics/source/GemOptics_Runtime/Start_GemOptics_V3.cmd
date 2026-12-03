@echo off
set "GemUE=C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%GemUE%" (
 echo Open GemRuntime.uproject with UE5.7 and load /Game/GemOptics/RuntimeV3/GemDemoV3.
 pause
 exit /b 1
)
start "GemOptics V3" "%GemUE%" "%~dp0GemRuntime.uproject" /Game/GemOptics/RuntimeV3/GemDemoV3 -game -windowed -ResX=1280 -ResY=720 -nosplash
