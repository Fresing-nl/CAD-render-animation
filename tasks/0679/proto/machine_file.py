"""Task 0679 prototype: "the machine file" – the small open JSON that sits beside a standard model file (glTF / USD) and
says what no standard says: the machine's functions (lead motions), its joints in Fresing's own words, the PLC tag map,
units, frames and part ids. Draft 0.1 – the schema is ``../machine.schema.json``.

``from_scene`` runs inside Blender (the app's package loaded); ``check_points`` records the world places a reader must
reproduce. Nothing here is app code.
"""
from __future__ import annotations

import math

FORMAT = "fresing-machine"
VERSION = "0.1"

# 0589's mapping table (tasks/0589/proto/plc_client_bpy.py MAPPING), written as the machine file holds it
PLC_MAP = [
    {"tag": '"DB_Axes"."X_Act"', "type": "REAL", "unit": "mm", "joint": "X", "scale": 0.001, "offset": 0.0, "sign": 1},
    {"tag": '"DB_Axes"."Y_Act"', "type": "REAL", "unit": "mm", "joint": "Y", "scale": 0.001, "offset": 0.0, "sign": 1},
    {"tag": '"DB_Axes"."Z_Act"', "type": "REAL", "unit": "mm", "joint": "Z", "scale": 0.001, "offset": 0.0, "sign": 1},
    {"tag": '"DB_Axes"."Carousel_Act"', "type": "REAL", "unit": "deg", "joint": "Carousel",
     "scale": math.pi / 180.0, "offset": 0.0, "sign": 1},
    {"tag": '"DB_Axes"."Step"', "type": "INT", "unit": "", "show": "Step"},
    {"tag": '"DB_Axes"."Clock_ms"', "type": "DINT", "unit": "ms", "heartbeat": True},
]


def _r(v, n=6):
    return [round(float(x), n) for x in v]


def from_scene(bpy, sc) -> dict:
    import fresing_render
    from fresing_render.blender import build
    from fresing_render.blender import lead_motions as blm
    from fresing_render.core import lead_motions as core
    s = sc.fresing
    joints = []
    for j in s.joints:
        fw = j.frame.matrix_world
        rides = _carrier(s, j)
        d = {"id": j.name, "kind": "slide" if j.kind == "SLIDE" else "turn",
             "frame_node": j.frame.name, "motion_node": j.motion.name,
             "axis_local": [0.0, 0.0, 1.0],
             "origin": _r(fw.translation), "axis": _r(fw.col[2][:3]),
             "rides_on": rides,
             "moves": [m.obj.get(build.PROP_UID, m.obj.name) for m in j.members if m.obj],
             "home": 0.0}
        if j.use_limits:
            d["limits"] = ([j.slide_min, j.slide_max] if j.kind == "SLIDE" else [j.rot_min, j.rot_max])
        if j.follows:
            d["follows"] = {"joint": j.follows, "ratio": j.couple_ratio,
                            "offset": j.couple_offset_dist if j.kind == "SLIDE" else j.couple_offset_angle}
        joints.append(d)
    functions = []
    for lm in s.lead_motions:
        f = core.to_data(blm.to_core(lm))
        f["id"] = f.pop("name")
        functions.append(f)
    parts = []
    for ob in sc.objects:
        uid = ob.get(build.PROP_UID)
        if uid and ob.type == "MESH":
            parts.append({"id": uid, "node": ob.name, "name": ob.get(build.PROP_NAME, ob.name)})
    tags = [m for m in PLC_MAP if not m.get("joint") or any(j["id"] == m["joint"] for j in joints)] if joints else []
    doc = {
        "format": FORMAT, "version": VERSION,
        "made_by": {"app": "Fresing Render", "version": fresing_render.__version__},
        "units": {"length": "m", "angle": "rad", "time": "s"},
        "frame": {"up": "+Z", "handedness": "right",
                  "note": "Every point and direction in this file is in Fresing's world: Z up, metres. A glTF file is "
                          "+Y up: glTF (x, y, z) = Fresing (x, z, -y). A USD file from Blender is Z up, metresPerUnit 1."},
        "model": [{"file": "model.glb", "kind": "gltf", "from_fresing": [[1, 0, 0], [0, 0, 1], [0, -1, 0]]},
                  {"file": "model.usdc", "kind": "usd", "from_fresing": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                   "names": "USD prim names are Blender's with every character outside A-Z a-z 0-9 _ made '_' "
                            "('Joint X (motion)' -> 'Joint_X__motion_'): find a node by its fr_uid / path"}],
        "nodes": "Joints and parts name their node in the model file by its name; a part's node also carries its id "
                 "as extras.fr_uid (glTF) or userProperties:fr_uid (USD).",
        "joints": joints,
        "joint_rule": "A joint's motion node sits in its frame node. The axis is axis_local in the frame node's own "
                      "coordinates, given in Fresing's frame: in a model file multiply it by the file's from_fresing "
                      "(glTF: local +Z becomes local +Y). Slide: the motion node moves v along the axis; turn: it "
                      "turns v rad about it (right hand). origin / axis are the world values at home, as a check.",
        "functions": functions,
        "function_rule": "As Fresing Render's lead motions: a row moves its joint from v0 to v1 while the function's "
                         "position runs from start % to end %, eased (SMOOTH = 0.5 - 0.5 cos(pi p), LINEAR, EASE_IN = "
                         "1 - cos(p pi/2), EASE_OUT = sin(p pi/2)); a LEAD row runs another function from 'from' % to "
                         "'to' % in its window. A joint on two rows takes the later row's value once it has started.",
        "parts": parts,
    }
    if tags:
        doc["signals"] = {"source": {"kind": "opcua", "endpoint": "opc.tcp://127.0.0.1:4840",
                                     "namespace": "http://www.siemens.com/simatic-s7-opcua", "access": "read"},
                          "map": tags,
                          "map_rule": "joint value = (tag value - offset) * scale * sign, in the joint's unit (m / rad)"}
    return doc


def _carrier(s, j):
    """The joint whose motion node is the NEAREST above this joint's frame (X rides on Y, Z on X), or None."""
    motions = {k.motion: k.name for k in s.joints if k.motion is not None}
    p = j.frame.parent
    while p is not None:
        if p in motions:
            return motions[p]
        p = p.parent
    return None


def _below(ob, anc) -> bool:
    p = ob.parent
    while p is not None:
        if p == anc:
            return True
        p = p.parent
    return False


def check_points(bpy, sc) -> list:
    """World places (Fresing's frame) of one moved part per joint, at function positions – what a reader must match."""
    from fresing_render.blender import joints as J
    from fresing_render.blender import lead_motions as blm
    s = sc.fresing
    if not s.joints:
        return []
    out = []
    probe = {}
    for j in s.joints:
        m = next((x.obj for x in j.members if x.obj), None)
        mesh = next((c for c in m.children_recursive if c.type == "MESH"), m) if m is not None else None
        if mesh is not None:
            probe[j.name] = mesh
    for lm in s.lead_motions:
        for pct in (0.0, 30.0, 70.0, 100.0):
            blm.apply(sc, lm, pct)
            bpy.context.view_layer.update()
            bpy.context.view_layer.update()
            vals = {j.name: J.get_value(j) for j in s.joints}
            out.append({"function": lm.name, "position": pct, "joints": {k: round(v, 6) for k, v in vals.items()},
                        "places": {k: _r(o.matrix_world.translation) for k, o in probe.items()},
                        "nodes": {k: o.name for k, o in probe.items()}})
        blm.apply(sc, lm, 0.0)
    bpy.context.view_layer.update()
    return out
