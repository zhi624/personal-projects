# GemOptics editable source

本目录是2026-12-03工作区源码快照，包含UE C++模块、HLSL、Python烘焙/资产生成/测试脚本，以及独立实验台代码。测试结论见[记录入口](../README.md)。新增形状表与历史实验代码不代表全部形状都经过UE验收，V2/V3报告主要覆盖圆钻和梨形。

## 目录

- `GemOptics_Runtime/Source/`：宝石管理器、交互、环境探针、焦散缓存和验证代码。
- `GemOptics_Runtime/Shaders/`：实时光学核心与形状平面表。
- `GemOptics_Runtime/*.py`：离线生成、UE编辑器资产构建和测试采集工具。
- `gemoptics.py`：独立数值光学核心；`firelab/`与`pathlab/`：浏览器实验代码。

## 重建准备

需要UE5.7、匹配的Visual Studio C++工具链，以及`python -m pip install -r requirements.txt`。建议把整个`source`目录复制到纯英文路径，保持当前层级；UE工程位于`GemOptics_Runtime/GemRuntime.uproject`。先编译GemRuntimeEditor目标，再在正常UE编辑器中运行资产生成脚本。

先检查各脚本中的引擎安装路径，按本机位置修改。按依赖顺序运行`prepare_v2.py`、`bake_caustics_v2.py`、`prepare_v3.py`生成模型、环境和焦散数据；在正常UE编辑器Python环境中依次运行`build_v2_assets.py`与`build_v3_assets.py`。这些脚本会创建或改写演示资产，应在独立工程副本中运行。旧`build_demo.py`、升级和清理脚本保留供查阅，不属于默认重建步骤。

本次上传不包含`Content`下的UE二进制资产、DLL、缓存、生成纹理和逐帧日志，因而不能仅下载源码后直接打开现成演示关卡。原有预设、材质与关卡主要由构建脚本生成；仍应逐项核对构建脚本需要的模板资产与UE编辑器设置。尚未在干净机器上验证完整重建流程，不宣称开箱即用。`validate_v3_data.py`等历史核验还会使用未发布的开工备份。

浏览器实验同样需要先运行相应的烘焙脚本生成数据；单独运行前端可能缺少生成资源。参见[预烘焙实验记录](../experiments/path-prebake/report.md)，其中计时批次矛盾已明确标注。

## 此次整理与校验

仅对发布副本移除了Android File Server配置和依赖未发布模板地图的启动项，把两处用户临时目录改为系统临时目录；原始工作区未修改。Python文件做了语法检查，文件哈希见`SOURCE_MANIFEST.json`。此次未重新编译UE、运行游戏或重测性能，原有实测仅对应记录中的原始构建。
