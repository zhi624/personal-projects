# GemOptics Runtime V2 — 可编辑预设、交互与低频调度

这是在 V1 上继续实施的 UE5.7 原型。原演示关卡保留，新关卡为 `/Game/GemOptics/RuntimeV2/GemDemoV2`。源码、资产、实际测试数据和失败记录均保留；正式结果见 `Evidence/V2/IMPLEMENTATION_REPORT.md`。

## 打开和操作

打开 `GemRuntime.uproject`，载入 `Content/GemOptics/RuntimeV2/GemDemoV2` 后 Play；也可使用同目录的 `Start_GemOptics_V2.cmd` 直接运行游戏窗口。当前附带的是本机 UE5.7 编辑器模块 DLL，并非打包的 Shipping 游戏。

- 方向键：调整演示相机朝向。
- 对准宝石按 E：拾取观察；再次 E：默认回到拿起前的位置和姿态。
- R：旋转手中宝石。
- 滚轮：调整观察距离。
- `GemInteractionController.ReturnToPickupTransform=false` 可改为在观察位置释放；默认不启用此行为。

交互控制器是可选的演示 Actor。接入自己的角色时，可移除它并从已有输入系统调用 `PickUp` / `Release` 或 `MovingGem.SetHeld`。它不替代背包、网络同步或带阻挡处理的物理抓取系统。自动测试实际调用了同一个控制器 API；键盘操作路径未覆盖所有游戏输入配置。

## 创建有材质的宝石

放置 `MovingGem`，选择 Profile 并执行 `ApplyProfile`，或在编辑器中设置 Profile 触发构建。Profile 自动带入网格、共用主材质、折射率、色散、RGB 吸收、亮度和匹配的焦散材质。

预置：

| 预设 | 切割 | n_d | 色散参数 | 吸收 mm⁻¹ |
|---|---|---:|---:|---|
| `P_DiamondRound` | 圆钻 57 平面 | 2.417 | 0.044 | (0,0,0) |
| `P_ParaibaPear` | 梨形 66 平面 | 1.620 | 0.018 | (0.09,0.004,0.001) |

帕拉伊巴的颜色参数是可调示例，未用实物光谱标定。RGB 三通道色散也不是完整光谱模拟。

复制一个 Profile 就能制作新的材质参数预设；无需为每颗宝石创建动态材质实例。两种切割共用 `M_GemRuntimeV2` 与 `GemRuntimeAdvanced.ush`，通过平面表范围和 CPD 参数选择几何。不同切割需要匹配的网格和平面表，不能任意换模型后继续使用旧表。

Profile 是共享默认值。可在 Actor 上调 `IOR`、`Dispersion`、`AbsorptionPerMM`、`Brightness`、`PathThreshold` 和 `EnvironmentYaw`；编辑器构建不会反复覆盖已经应用预设后的单颗参数。再次执行 ApplyProfile 或点击 Refresh Profile 会重新应用 Profile 默认值。`EnvironmentYaw` 单位为度；吸收系数单位为每毫米。

本原型的 `Dispersion` 定义为 Cauchy 公式中的 n(486.1nm)−n(656.3nm)，不能直接代入不同波长定义的宝石学色散常数。内置数值属于示例参数；例如圆钻 RGB IOR 实际为约 (2.40377,2.41700,2.44777)，不是 V1 的硬编码三通道表。

## 已实施的优化

1. 默认约 10Hz 重新计算候选可见性、投影尺寸、排序与档位；移动、旋转和参数变化仍逐帧上传。手持状态变化会立即触发重新分配。
2. 采用带球体半径的相机侧面/近面候选判断；这不是遮挡剔除，也不代表对象实际提交绘制。
3. 迟滞、最短保持时间以及当前档位的排序保留倾向，减少边界抖动和相近对象争抢预算。
4. 切档次数按对象的真实 Depth 改变统计，不再按排序数组槽位估计。
5. 28 个 CPD 数据以整块方式更新，值未改变时不上传。静止对象不创建 MID、SceneCapture 或专属 RenderTarget。
6. 共用一张预烘焙环境辐亮度图，提供 `MI_GemCachedEnvironment` 作为可测试选项。默认 Profile 仍用解析环境路径；是否采用缓存须参考实际画面和性能对照。
7. 圆钻、梨形各有一张按其 IOR/吸收预计算的焦散贴图。改变 Profile 光学参数但没有重烘焙匹配焦散时，会关闭不匹配的焦散，而不是继续投射旧效果。

`MaxFullGems`、`MaxMediumGems`、`MaxCaustics` 控制预算，默认 2 / 8 / 6。`FullBounces`、`MediumBounces`、`LowBounces` 默认 32 / 16 / 8；推荐保持档位次数互不相同、由高到低。`QualityInterval` 默认 0.1 秒，`QualityHoldSeconds` 默认 0.35 秒。手持对象优先占用 Full 名额；当 Full 预算为 0 或超过预算的多个对象同时被标记手持时，不能保证全部 Full。

## 烘焙范围

环境缓存保存的是固定程序化灯光环境的方向辐亮度，1024×512 线性半精度 RGBA，无 mip。它支持运行时改变环境朝向、光学参数、观察方向，不是三视角最终颜色截图。它不读取 UE 场景中任意灯光、阴影或局部反射，固定环境换光必须重新生成/替换环境资源。

焦散由 CPU 前向传播生成，含折射、内反射、RGB 色散和吸收，使用两个离散方向的平行光束。基准接收面 z=-2.15mm，覆盖 ±15mm，512×512。游戏内旋转、平移和高度跟随仍是美术近似，不是任意姿态下重新求解。非水平接收面、复杂遮挡和点光源尚未完整支持。

当前环境及两张焦散均为 RGBA16F、无 mip：像素存储计算约 4+2+2=8MiB，不含驱动、源数据与编辑器开销；不是实测总显存。不会为每个实例重复创建这些资源。

## 记录器修正

- 仅传 `-GemPerf=绝对路径` 时写入测试数据；正常运行不写 CSV。
- 内部尺寸改从 UE5.7 渲染线程的 `FViewInfo::ViewRect` 获取。已用 50% 档验证实际得到 640×360，而输出保持 1280×720。
- GPU 帧号、延迟及新鲜度无法确认时留空。连续计时值相同只记作重复值，不再猜测 Fresh。
- `ManagerMs` 包含本轮调度、参数检查、焦散跟随与接收面更新，排除后续 CSV 格式化及写盘；不能用 GPU 差值代替它。
- CSV 缓冲至 512 行，正常结束时刷新尾部。截图只在显式 `-GemScreenshots` 且正常游戏视口下执行，性能轮不请求截图。
- 尺寸接口使用 UE5.7 Renderer 私有头文件，升级引擎需重新检查。当前只记录 PlayerIndex=0，未验证 VR 双眼或分屏。

## 复现与编辑

- `prepare_v2.py`：从切面平面重建匹配网格，生成共享平面表及环境缓存。
- `bake_caustics_v2.py`：生成两个预设的前向焦散和能量统计。
- `build_v2_assets.py`：在正常 UE 编辑器 Python 中生成独立 V2 资产与关卡；不能当作无 Slate 的 commandlet 运行。
- `run_v2_tests.py`：顺序启动测试，预检数据并保存每轮配置、源码/DLL 哈希、逐帧数据与可用的 NVIDIA 硬件采样。
- `validate_v2_release.py`：先构建关卡与画面预检，再执行短性能对照。
- `analyze_v2.py`：按每轮统计并比较，不把同一运行的每帧当作独立重复实验。
- `analyze_v2_within.py`：同进程交替对照，剔除切换后的 2 秒过渡。
- `export_v2_trace.py`：调用本机 Unreal Insights 导出实际录制的 GPU 事件。

同进程开关为 `-GemScheduleAB` / `-GemEnvironmentAB`，仅与 `-GemPerf` 一起用于测试。每段 12 秒，建议采 72 秒、预热 8 秒；分析保留每段后 10 秒。跨进程异常数据原样保留，不据此宣称 GPU 加速。环境缓存默认未启用。

重新烘焙需要 NumPy/Pillow。重新编译建议使用真正独立的纯英文目录；避免中文路径或指回中文目录的 Intermediate 链接导致 PCH 问题。

未实现：任意网格自动求切割、完整光谱、任意视角内部光路 LUT、ISM/HISM、真实物理动态焦散、联网抓取、VR 性能验收。旧会话六倍性能差异也未被本轮彻底归因。
