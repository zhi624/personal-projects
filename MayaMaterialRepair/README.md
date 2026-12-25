# Maya Material Repair

A small Maya Python utility for bright-green meshes caused by missing shading-group assignments after modeling operations such as Separate, Extract, Combine, or Bridge.

## Usage

1. Download `repair_missing_materials.py`.
2. Open Maya's Script Editor and switch to Python.
3. Paste and execute the script to scan and repair the active scene.

Alternatively, place the script in your Maya scripts folder and use:

```python
import repair_missing_materials as repair_tool
repair_tool.repair(dry_run=True)  # diagnose only
repair_tool.repair()             # repair missing assignments
```

## Behavior

- Uses Maya Python API 2.0 to inspect per-face shader assignments.
- Assigns only unassigned faces to Maya's initialShadingGroup.
- Leaves existing material assignments, geometry, UVs and construction history intact.
- Reports repair counts and failures; groups interactive repairs into one undo chunk.
- Does not need third-party plugins or alter scene units.

## Limitations

This repairs missing assignments, not the underlying Maya modeling bug. It cannot recover an original material whose assignment has already been lost, and does not fix green vertex colors, display overrides or broken shader networks. Back up important scenes before running it.
