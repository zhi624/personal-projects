from pathlib import Path
import json,statistics,hashlib,csv
R=Path(__file__).resolve().parent;E=R/'Evidence/V2'
w=json.loads((E/'within_analysis.json').read_text());s=w['tests']['schedule_within'];ph=s['phases']
a=statistics.mean(x['ManagerMs']['mean'] for x in ph if x['phase']%2==0);b=statistics.mean(x['ManagerMs']['mean'] for x in ph if x['phase']%2==1)
image=json.loads((E/'analysis.json').read_text())['images'];bake=json.loads((R/'GeneratedV2/caustic_manifest.json').read_text());stats=[s for p in bake['profiles'] for s in p['stats']]
functional_path=E/'Runs/deliverable/functional/functional.json'
functional=json.loads(functional_path.read_text())
sha=hashlib.sha256((R/'Binaries/Win64/UnrealEditor-GemRuntime.dll').read_bytes()).hexdigest()
assert functional['all_pass'] and 'within_final' in s['run_dir']
report=f'''# GemOptics Runtime V2 实施与实测报告

日期：2026-12-03。实际完成 C++ 编译、资产生成、正常 UE5.7 游戏窗口运行、功能测试、截图、同进程 A/B、Trace 录制及离线导出。不是仅有方案或生成式效果图。

## 交付与功能

- 新演示关卡 `/Game/GemOptics/RuntimeV2/GemDemoV2`，原关卡已恢复并与开工备份逐字节核对。
- 圆钻 57 平面、梨形 66 平面使用匹配网格和共享光学核心；闭合网格数值验证通过。
- 两份 DataAsset 预设，创建宝石时一并带入网格、共用材质、IOR、色散、吸收、亮度与匹配焦散。
- 单颗参数可编辑；重新构建不会反复覆盖 Actor 的光学覆盖值；Refresh Profile 可显式恢复预设。
- E 拾取/放回、R 旋转、滚轮调整观察距离、方向键调整演示相机。控制器空闲时关闭 Tick。自动测试调用与输入绑定相同的控制器 API；未宣称已穷尽验证所有实际输入配置、物理抓取或联网场景。
- 手持优先争取 Full 预算、恢复原有 Hero/焦散/演示运动状态，预算不被无限扩张。
- 质量判定约 10Hz；变换与参数逐帧更新，CPD 未变化不上传；切档迟滞按对象保存。
- 两张按切割、IOR 和吸收生成的焦散贴图。保留独立烘焙元数据，修改光学参数或环境朝向后，不再冒用不匹配的旧图。

## 最终构建验证

最终 DLL SHA-256：`{sha}`。

`Runs/deliverable/functional/functional.json`：`{json.dumps(functional,ensure_ascii=False)}`。

UE 实际导入的顶点也已读回：圆钻 41 个、梨形 80 个唯一顶点，按 0.01 本地 cm 精度量化后均与切面生成网格一致。此前梨形曾被导入器镜像 Y，现由导入脚本预补偿位置与面绕序并再次核验；见 `imported_geometry_before_fix.json` / `imported_geometry.json`。不是仅检查包围盒。

`assets_final_build.log` 中的编辑器断言还验证：两份预设的烘焙匹配检查通过；修改 Actor IOR 不被构建覆盖，且旧焦散匹配立即变为 false，恢复 IOR 后重新匹配。该检查调用运行时管理器使用的同一判断函数。

50% 内部尺寸实测为 640×360，输出为 1280×720；读取源是渲染线程 FViewInfo.ViewRect。GPU 新鲜度、样本所属 GPU 帧及延迟未知时留空。

## CPU 优化：有小幅、重复同方向的收益

100 个注册宝石、固定相机、1280×720，同一进程交替 6 段，每段 12 秒，前 2 秒剔除。三组相邻对照不是三次独立启动。性能轮后仅新增了编辑器导入顶点核验辅助接口；运行时调度实现保持相同，具体测试 DLL/源码哈希见每个 Run 的 config.json，不能把所有阶段混为同一个二进制构建。

| 项目 | 三段均值的平均 |
|---|---:|
| 每帧质量判定的 ManagerMs | {b:.6f} ms |
| 10Hz 质量判定的 ManagerMs | {a:.6f} ms |
| 平均减少 | {b-a:.6f} ms，约 {(1-a/b)*100:.2f}% |

三组减少值分别为 {', '.join(f"{x['manager_ms_saved']:.6f}" for x in s['pairs'])} ms。候选数量与档位不变：98 个候选，1 Full / 8 Medium / 89 Low / 6 焦散；这不是实际绘制数量。Full 预算上限为 2，不代表这组相机一定用满 2。

计时范围包含调度、参数检查、焦散跟随与接收面更新，排除随后 CSV 格式化和写盘。GPU 与整帧变化没有稳定同方向，因此不宣称 FPS 提升，也不把 20% 当成整帧加速比。

## 环境预烘焙：画面可用，性能收益未证实

一张 1024×512 线性 RGBA16F 环境方向图，替代运行时环境函数中的部分计算。内部几何求交和反射仍实时执行；支持自由观察与调整吸收，不使用已知会错位的三视角内部光路表。

正常游戏主视口的解析环境/缓存环境对照，已冻结物体运动：

| 图像指标 | 实际值 |
|---|---:|
| 投影宝石区域显示 RGB MAE（0–1） | {image['gem_mae']:.6f} |
| 宝石区域通道误差 >0.05 的比例 | {image['gem_fraction_channels_over_005']*100:.3f}% |
| 全图最大单通道误差 | {image['max_channel_error']:.6f} |

掩膜由已知网格和相机投影，边缘存在光栅化近似；不同进程的时域抗锯齿历史/抖动也可能影响误差。因此这不是纯粹的辐射度误差，更不代表逐像素一致。截图及构建身份见 `Runs/release/analytic_shot` 与 `cache_shot`。

同进程环境比较中，解析环境自身的阶段 GPU 均值从 3.66ms 漂移到 14.77ms、19.05ms，配置和档位未同步改变；缓存收益方向也不一致。跨进程采集更出现约六倍差异。相关原始数据保留，但不用于确认 GPU 加速。缓存材质默认关闭，保留 `MI_GemCachedEnvironment` 和明确测试开关。

## 焦散与数据量

两种预设前向传播，112×112 发射网格、32 次边界上限、两个离散方向平行光束。最大发射能量核算误差 {max(x['energy_accounting_max_error'] for x in stats):.3g}，有效路径求交丢失总数 {sum(x['lost_intersections'] for x in stats)}。核算包含剩余吞吐，不能据此宣称 32 次已经完全收敛。原先切面偏移导致的一条路径丢失，通过向凸体内部作微小比例偏移修正，代码中保留该数值偏置。

环境和两张焦散目前像素存储计算约 8MiB，不含驱动/编辑器/源图数据开销，不是实测总显存。资源跨实例共享；没有每颗单独的 RT 或 SceneCapture。

焦散只在固定姿态和接收高度上做过真实烘焙。运行时旋转、抬高与接收面跟随仍是美术近似；没有解决任意姿态、多灯、复杂遮挡的动态物理焦散。

## 额外诊断证据

`Runs/trace_ascii/gpu_trace/trace.utrace` 为实际录制。已用本机 Unreal Insights 导出 `TraceExport/gpu_events.csv` 和 `gpu_statistics.csv`，可见 BasePass、Translucency、PostProcessing、TSR、Lumen 等事件。导出值的时间单位是秒。

这些是全场景事件，部分包含子事件、队列重叠、等待和启动阶段；不能相加后称为宝石成本，也未分离出纯宝石 shader 的独立 GPU 时间。Trace 只是补充诊断，不用于上述轻量计时结果。

## 失败与修正

1. 无 Slate commandlet 导入 OBJ 断言：改用正常编辑器脚本。
2. HDR 被自动导入为 TextureCube，材质编译失败：增加明确导入 RGBA16F Texture2D 的编辑器辅助函数。成功轮无 Material 编译失败。
3. 物理相机曝光导致画面过暗：在专用关卡中明确关闭物理相机曝光。
4. 目标关卡已存在时，新建失败却继续操作：改成显式载入并校验目标路径；误写的原关卡已从开工备份恢复并核对哈希。
5. 默认球形 Pawn 遮挡中心宝石：新关卡使用不生成默认 Pawn 的专用 GameMode。未把这个现象直接认定为历史六倍差异的唯一原因。
6. 跨进程性能波动：停止剩余轮次，改同进程交替；仍有漂移的环境数据不作收益结论。
7. Trace 写入中文路径失败：改到纯英文临时路径，再复制回项目。
8. 梨形导入发生 Y 镜像：用真实 UE 顶点读回定位，导入时预补偿，重新核验通过。

## 限制与后续

本次是实际 UE Development 游戏窗口验证，不是 Shipping、VR 或目标游戏整帧验收。预设未用实物光谱标定，RGB 三通道与色散参数定义见 README。没有任意网格自动烘焙、ISM/HISM、联网交互、精确近距离光源或完整动态焦散。

当前已确认的是功能链路和小幅 CPU 成本下降；GPU 缓存加速、跨会话六倍差异、时域稳定性和复杂交互碰撞仍未完成验证。
'''
(E/'IMPLEMENTATION_REPORT.md').write_text(report,encoding='utf8')
print('Report written; final CPU saving',b-a,'ms', (1-a/b)*100,'%')
