"""Repair missing polygon material assignments in Maya.

Run in Maya's Python Script Editor, or import and call repair().
Only unassigned faces are changed; existing assignments and history remain.
"""
import maya.cmds as cmds
import maya.api.OpenMaya as om

DEFAULT_GROUP = "initialShadingGroup"


def missing_faces(mesh):
    selection = om.MSelectionList()
    selection.add(mesh)
    dag = selection.getDagPath(0)
    fn = om.MFnMesh(dag)
    groups, indices = fn.getConnectedShaders(dag.instanceNumber())
    return [i for i, index in enumerate(indices) if index == -1], fn.numPolygons


def repair(dry_run=False):
    """Scan non-intermediate mesh instances; repair only missing assignments."""
    if not cmds.objExists(DEFAULT_GROUP):
        raise RuntimeError("Default shading group does not exist.")
    if not cmds.listConnections(DEFAULT_GROUP + ".surfaceShader",
                                source=True, destination=False):
        raise RuntimeError("Default shading group has no surface shader.")

    found = repaired = 0
    failures = []
    meshes = cmds.ls(type="mesh", long=True, allPaths=True,
                     noIntermediate=True) or []
    if not dry_run:
        cmds.undoInfo(openChunk=True, chunkName="Repair Missing Materials")
    try:
        for mesh in sorted(set(meshes)):
            try:
                missing, total = missing_faces(mesh)
                if not missing:
                    continue
                found += len(missing)
                print("{}: {}/{} missing".format(mesh, len(missing), total))
                if dry_run:
                    continue
                # Assign the whole shape only when every face is unassigned.
                members = mesh if len(missing) == total else [
                    "{}.f[{}]".format(mesh, i) for i in missing
                ]
                cmds.sets(members, edit=True, forceElement=DEFAULT_GROUP)
                remaining, _ = missing_faces(mesh)
                repaired += len(missing) - len(remaining)
                if remaining:
                    failures.append((mesh, "{} faces still missing".format(len(remaining))))
            except Exception as exc:
                failures.append((mesh, str(exc)))
    finally:
        if not dry_run:
            cmds.undoInfo(closeChunk=True)

    print("Missing faces: {}; repaired: {}; failures: {}; dry run: {}".format(
        found, repaired, len(failures), dry_run))
    for mesh, reason in failures:
        cmds.warning("{}: {}".format(mesh, reason))
    return {"missing": found, "repaired": repaired, "failures": failures}


if __name__ == "__main__":
    repair()
