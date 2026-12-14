"""Task 0679: read Blender's glTF and USD files back with outside readers (pygltflib, Pixar's usd-core) – no Blender.

  PYTHONPATH=<folder with pxr, pygltflib> python3 readback.py <out dir>     → <out dir>/readback.json

What is in them: nodes / prims, the hierarchy above the joint nodes, names, part ids, materials, instancing, units, up
axis, any physics. Run with ``-I``-free Python only for the PYTHONPATH (both libraries come from PyPI).
"""
from __future__ import annotations

import json
import os
import sys
import time


def gltf(path):
    import pygltflib
    t0 = time.time()
    g = pygltflib.GLTF2().load(path)
    t = time.time() - t0
    nodes = g.nodes
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.children or []:
            parent[c] = i
    joint_nodes = [i for i, n in enumerate(nodes) if (n.name or "").startswith("Joint ")]
    chains = {}
    for i in joint_nodes:
        chain, p = [], i
        while p in parent:
            p = parent[p]
            chain.append(nodes[p].name)
        chains[nodes[i].name] = chain
    with_uid = sum(1 for n in nodes if isinstance(n.extras, dict) and n.extras.get("fr_uid"))
    inst = sum(1 for n in nodes if n.extensions and "EXT_mesh_gpu_instancing" in n.extensions)
    mesh_users = {}
    for n in nodes:
        if n.mesh is not None:
            mesh_users[n.mesh] = mesh_users.get(n.mesh, 0) + 1
    mats = [m.name for m in g.materials]
    pbr = [{"name": m.name, "base": m.pbrMetallicRoughness.baseColorFactor if m.pbrMetallicRoughness else None,
            "metal": m.pbrMetallicRoughness.metallicFactor if m.pbrMetallicRoughness else None,
            "rough": m.pbrMetallicRoughness.roughnessFactor if m.pbrMetallicRoughness else None,
            "textures": bool(m.pbrMetallicRoughness and m.pbrMetallicRoughness.baseColorTexture)}
           for m in g.materials[:8]]
    jx = next((n for n in nodes if n.name == "Joint X"), None)
    return {"load s": round(t, 3), "nodes": len(nodes), "meshes": len(g.meshes), "materials": len(mats),
            "meshes used more than once": sum(1 for v in mesh_users.values() if v > 1),
            "nodes with EXT_mesh_gpu_instancing": inst,
            "extensionsUsed": g.extensionsUsed, "nodes with extras.fr_uid": with_uid,
            "joint node chains (node: its parents up to the root)": chains,
            "Joint X node": None if jx is None else {"translation": jx.translation, "rotation": jx.rotation,
                                                     "extras keys": sorted((jx.extras or {}).keys())},
            "first materials": pbr, "animations": len(g.animations),
            "physics": [e for e in (g.extensionsUsed or []) if "physics" in e.lower()]}


def usd(path):
    from pxr import Usd, UsdGeom, UsdShade
    t0 = time.time()
    st = Usd.Stage.Open(path)
    t = time.time() - t0
    kinds = {}
    with_uid = 0
    inst = 0
    phys = []
    joint_paths = {}
    for p in st.Traverse():
        kinds[p.GetTypeName()] = kinds.get(p.GetTypeName(), 0) + 1
        if p.GetAttribute("userProperties:fr_uid"):
            with_uid += 1
        if p.IsInstanceable() or p.IsInstance():
            inst += 1
        if any("Physics" in s for s in p.GetAppliedSchemas()) or p.GetTypeName().startswith("Physics"):
            phys.append(str(p.GetPath()))
        if p.GetName().startswith("Joint_"):
            joint_paths[p.GetName()] = str(p.GetPath())
    mats = [p for p in st.Traverse() if p.IsA(UsdShade.Material)]
    jx = st.GetPrimAtPath(joint_paths.get("Joint_X", "/")) if joint_paths.get("Joint_X") else None
    ops = [op.GetOpName() for op in UsdGeom.Xformable(jx).GetOrderedXformOps()] if jx else []
    surf = None
    if mats:
        sh = [c for c in mats[0].GetChildren() if c.GetTypeName() == "Shader"]
        surf = {"material": mats[0].GetName(), "shaders": [str(s.GetAttribute("info:id").Get()) for s in sh]}
    return {"open s": round(t, 3), "upAxis": UsdGeom.GetStageUpAxis(st),
            "metersPerUnit": UsdGeom.GetStageMetersPerUnit(st), "prim types": kinds,
            "prims with userProperties:fr_uid": with_uid, "instance / instanceable prims": inst,
            "materials": len(mats), "first material": surf, "physics prims": phys[:5],
            "joint prims": joint_paths, "Joint_X xform ops": ops}


if __name__ == "__main__":
    out = sys.argv[1]
    r = {"gltf": gltf(os.path.join(out, "model.glb")), "usd": usd(os.path.join(out, "model.usdc"))}
    with open(os.path.join(out, "readback.json"), "w") as fh:
        json.dump(r, fh, indent=1, default=str)
    print(json.dumps(r, indent=1, default=str)[:6000])
