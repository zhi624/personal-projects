# UE5 HLSL integration / 未在 UE5 编译或运行

`GemOptics.ush` is a shader-library port, not a packaged Unreal plugin or a tested material asset. No Unreal installation or project has been used for this delivery. Shader compilation, resource bindings, coordinate conventions, image quality and engine GPU cost remain to be verified.

1. Use a C++ project module or plugin to map a virtual shader directory `/GemOptics` to the directory containing both `.ush` files with `AddShaderSourceDirectoryMapping`. Add `RenderCore` to module dependencies. Follow your engine version's shader-directory setup; mapping code and plugin packaging are not supplied.
2. Import `diamond.obj` or `paraiba.obj`. OBJ coordinates are millimetres; UE centimetres require an import scale of 0.1. These closed convex models must match the included planes. Do not substitute a different mesh while retaining these planes.
3. Create an opaque, unlit material. The gemstone mesh is a raster proxy for the environment-only tracer. This V1 does not composite opaque scene objects behind the stone, cast physical transmission shadows, or integrate Lumen. Avoid double-counting engine specular lighting.
4. Include `/GemOptics/GemOptics.ush` in Custom expression **Include File Paths**. Use output type Float3. Provide explicit inputs described below. Custom-node arguments are function-local, so all texture/sampler inputs are passed explicitly to helpers.

| Custom input | Meaning |
|---|---|
| OriginMM | Camera world position transformed to mesh local coordinates, in mm |
| RayDirLocal | Normalized vector from camera toward current surface pixel, transformed to local coordinates |
| Pear | 0 for diamond, 1 for pear |
| IORs | RGB indices: diamond (2.407,2.417,2.435), pear (1.625,1.630,1.638) |
| Sigma | RGB absorption per mm: diamond (0,0,0), pear (.26,.015,.035) |
| Depth | 1–64 internal boundary encounters |
| Env | Linear HDR TextureCube object; UE's paired sampler is normally EnvSampler |
| AxisX, AxisY, AxisZ | Unit local axes expressed in world coordinates |

Example Custom expression body (requires engine compilation to confirm):

```hlsl
float3 residual;
// HLSL constructor uses rows; transpose to place world axes in columns.
float3x3 rotation = transpose(float3x3(AxisX, AxisY, AxisZ));
return GemTrace(OriginMM, RayDirLocal, Pear > 0.5, IORs, Sigma,
    (int)Depth, Env, EnvSampler, rotation, residual);
```

Connect returned **linear HDR** to Emissive Color. Let UE perform exposure and display conversion; do not copy the browser's Reinhard/sRGB conversion into Emissive. For parity use the same environment in both implementations. Browser currently uses a procedural environment, whereas this port accepts a cube map, so screenshots will differ without matching lighting.

Only rigid transforms and uniform scale are supported. A scaled gem needs OriginMM and absorption calibrated to its actual size. Nonuniform scale invalidates distances and normals unless planes and mesh are rebuilt together. Negative determinant transforms require explicit review. Keep a single unit convention throughout.

Next engine validation: compile shader; check exterior and interior cameras; compare a white cube with residual output; rotate cube lighting and stone independently; render two eyes with actual per-eye view positions; use UE GPU profiler at multiple coverage sizes. Compare against UE Path Tracer only after matching geometry/material/light assumptions. None of these steps has been executed here.

Official reference: [Epic Custom Material Expressions](https://dev.epicgames.com/documentation/en-us/unreal-engine/custom-material-expressions-in-unreal-engine), checked 2026-11-30.
