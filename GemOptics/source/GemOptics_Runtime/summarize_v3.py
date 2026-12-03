from pathlib import Path
import json,csv,hashlib
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;E=R/'Evidence/V3';D=E/'Runs/v3_second'
c=json.loads((D/'v3_checks.json').read_text());old=json.loads((E/'Runs/v3_second_v2/functional.json').read_text());n=json.loads((E/'numerical.json').read_text());m=json.loads((R/'GeneratedV3/manifest.json').read_text())
assert c['all_pass'] and old['all_pass'];sha=hashlib.sha256((R/'Binaries/Win64/UnrealEditor-GemRuntime.dll').read_bytes()).hexdigest();assert sha==json.loads((D/'config.json').read_text())['dll_sha256']
with (D/'frames.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
summary={'functional':c,'v2_regression':old,'recorded_frames':len(rows),'internal_sizes':sorted({(r['InternalWidth'],r['InternalHeight']) for r in rows}),'numeric':n,'dll_sha256':sha,'performance_speedup_verified':False,'live_arbitrary_pose_caustic_solved':False}
(E/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
sheet=Image.new('RGB',(1280,2*752),'#0b121c');draw=ImageDraw.Draw(sheet)
for i,(file,label) in enumerate([('analytic.png','UE: analytic environment + matching baked caustics'),('scene_probe.png','UE: one shared scene probe; incompatible caustics disabled')]):
 draw.text((12,i*752+9),label,fill='white');sheet.paste(Image.open(D/file).convert('RGB'),(0,i*752+32))
sheet.save(E/'environment_comparison.png')
bytes_sum=sum(p['raw_atlas_bytes'] for p in m['profiles'])
report=f'''# GemOptics Runtime V3 实施与实际测试

日期：2026-12-03。新增的 C++ 模块已实际编译，材质已在 UE5.7 中编译；测试来自正常游戏主视口，不是生成式图片或浏览器代替 UE。

## 本轮结果

| 项目 | 实际结果 |
|---|---|
| V3 场景检查 | {len(c['checks'])} 项全部通过 |
| V2 基础交互回归 | 全部通过 |
| 本轮记录帧数 | {len(rows)}，包含截图、阻挡测试及探针刷新，不作为纯性能轮 |
| 实际内部尺寸 | {summary['internal_sizes']} |
| 手持位置求解最大查询计数 | {c['max_hold_queries']}，设计上限4 |
| 多宝石环境共享 | 1个共享 MID，测试场景8颗宝石 |
| 探针捕获 | 初次1次，等待无自动追加，手动刷新后2次 |
| 焦散 | 圆钻/梨形各48个前向计算关键帧 |
| 任意连续姿态焦散 | 尚未解决，近似插值默认关闭 |
| GPU/整帧加速 | 本轮未证明，不给FPS或VR承诺 |

最终 DLL SHA-256：`{sha}`。每轮 config.json 保存命令行与源码/DLL哈希。

## 具体功能

共享环境支持解析灯光、可替换的 UE TextureCube 和单点 HDR 场景探针。两种切割仍使用同一主材质，光学参数继续走 CPD。场景探针只按需刷新；自动更新默认关闭，启用后间隔下限0.5秒。它排除宝石和光斑管理器，减少自反馈风险。检查验证了排除列表、调用次数和共享材质数量。

这是从一个位置采样场景辐亮度的环境近似，没有逐出射位置的局部遮挡/视差，没有精确接入所有 UE 光源的直接高光。新环境不匹配原来的两束光烘焙时，会自动隐藏旧焦散。

交互增加了直接 API 的视线检查、拉向观察位置的路径检查、旋转包围盒扫掠、终点重叠与占位拒绝放回。保持状态只在手持期间 Tick。靠墙时移动受阻，仍可尝试安全的原地旋转；释放成功才恢复原碰撞/物理状态。完整物理抓取、联网、挤压/外物直接传送进宝石的解算尚未实现。

## 检查明细

```json
{json.dumps(c,indent=2,ensure_ascii=False)}
```

## 焦散缓存与数值结果

每种预设采样：偏航8档（45度间隔）、俯仰-15/0/15度、高度2.15/4.3mm；每帧128×128，边缘2像素。每种一个1056×792 RGBA16F图集。两张图集像素存储计算 {bytes_sum/1048576:.2f} MiB，全部实例共享；不含其他资源、驱动和编辑器开销，不是实测总显存。128平方/面的无mip RGBA16F探针像素数据约0.75MiB。

全部96帧有限且非负，没有记录有效路径求交丢失。关键帧与实际存储图集一致，只存在半精度量化；最大的绝对量化差分别为 {n['DiamondRound']['max_float16_absolute_error']:.8f}、{n['ParaibaPear']['max_float16_absolute_error']:.8f}。32次边界后仍有剩余吞吐，能量账目平衡不代表无限次传播已经收敛。

未采样姿态：俯仰7.5度、偏航22.5度、高度3.225mm。与同采样预算的直接前向结果相比，8邻居图像混合的相对L1分布差为 {n['DiamondRound']['withheld_relative_l1']:.4f} / {n['ParaibaPear']['withheld_relative_l1']:.4f}。指标为线性RGB绝对差之和除以参考RGB总量，不是主观画面百分比。结果较大，因此 `AllowApproximateInterpolation=false` 为默认。

关键姿态模式在中间角度/高度不显示光斑；可显式启用美术近似混合。外部环境、未知参数、不支持的滚转及接收面也不会继续使用旧图。没有把有限缓存包装成任意姿态物理动态焦散。

## 实际图像

![同一UE关卡环境切换](environment_comparison.png)

图像来自 `Runs/v3_second` 的正常游戏主视口。下图光斑消失是匹配保护的设计行为，不能拿它与上图做渲染成本A/B。

## 失败与修正

1. Python反射属性 Height0MM 的自动命名与预期不同，改用原始反射属性名。
2. Python Rotator 的位置参数顺序导致姿态边界测试失败，所有构造改为显式 pitch/yaw/roll 关键字；并验证45度偏航对应索引1。
3. 第一轮靠墙旋转失败：位置解算失败连带拒绝旋转。增加安全接触余量，位置失败时独立检查原地旋转；第二轮全部检查通过，失败轮原始记录保留。
4. 焦散插值精度失败：没有隐藏测试结果，也没有默认启用不准确的连续插值。

## 保留和限制

V2关卡已与开工备份逐字节核对一致；V3使用独立 `/Game/GemOptics/RuntimeV3/GemDemoV3`。公共模块增加了兼容接口，V2原有交互回归通过。

尚未完成任意网格自动建模/烘焙、完整光谱标定、任意场景灯光下的动态焦散、局部反射遮挡、完整刚体抓取、背包存档、网络同步、ISM/HISM、Shipping和VR验收。历史跨会话GPU时间异常也未被本轮归因。
'''
(E/'REPORT.md').write_text(report,encoding='utf8');print(json.dumps({'checks':len(c['checks']),'all_pass':c['all_pass'],'frames':len(rows),'atlas_MiB':bytes_sum/1048576},indent=2))
