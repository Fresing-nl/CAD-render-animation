"""A workshop's roller and sectional doors – and an overhead crane's hoist rope – on the web 3D page (task 0736; the
formula: ``core/web3d_doors.py``).

``find`` tells the parts whose shape a door's joint bends (the curtain, the row of panels: Geometry Nodes of
``maker_doors``) and reads the door's numbers from the modifier, as the nodes have them. The file gets the joint's own
empty as a node without a mesh: like any part it is moved by the sliders' clips and by the animation, and the page reads
from its place how far the door is open.
"""

from __future__ import annotations

import numpy as np

from ..core import web3d_doors as core


class Bend:
    """One bent part of the export: ``kind`` "roll" | "panels", ``numbers``, its door's ``joint`` motion empty."""

    def __init__(self, ob, kind: str, numbers: dict, motion, lift: float, hang: dict | None = None):
        self.ob, self.kind, self.numbers, self.motion, self.lift = ob, kind, numbers, motion, lift
        self.hang = hang or {}                  # task 0803c: a rope that leans with its hook (``_hang``)
        self.way = None                         # task 0831a: a trailing cable: its joint's way in the part's own coordinates

    def reach(self) -> float:
        """How far from the joint's empty its turns count (m): a leaning rope's lower ends hang this far down."""
        return max(1.0, self.lift + self.hang.get("top", 0.0))

    def rest(self) -> np.ndarray:
        """``core.ATTRIBUTE`` of every point of the part's own mesh (the door shut)."""
        from . import workshop_crane as WC
        me = self.ob.data
        if self.kind == "feed":
            from . import crane_chain
            return crane_chain.page_rest(self.ob)
        if self.kind == "fall" and me.shape_keys is None:
            g = self.ob.vertex_groups[WC.ROPE_GROUP].index
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            low = [any(e.group == g for e in v.groups) for v in me.vertices]
            return np.column_stack([co.reshape(-1, 3)[:, 1:], low]).astype(np.float32)
        if self.kind == "fall":
            a, b = _keys(me)
            return np.column_stack([a[:, 1], a[:, 2], np.abs(b - a).max(axis=1) > 1e-6]).astype(np.float32)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        a = me.attributes.get("fr_s0")
        s0 = None
        if a is not None and a.domain == "POINT":
            s0 = np.empty(len(me.vertices), np.float32)
            a.data.foreach_get("value", s0)
        return core.rest_points(self.kind, co.reshape(-1, 3), s0)

    def spec(self, node: int) -> dict:
        """The node extras ``bend``; ``node`` = the joint's node in the file."""
        if self.kind == "feed":                  # task 0831a: read on the part the cable is on, not in the world
            at = self.ob.matrix_world.inverted() @ self.motion.matrix_world.translation
            return {"k": "feed", "node": node, "lift": round(self.lift, 6), "p0": [round(float(v), 6) for v in at],
                    **{k: round(v, 7) for k, v in self.numbers.items()}, "way": self.way}
        m = self.hang.get("straight") or self.motion.matrix_world
        ax = m.to_3x3().col[2].normalized()
        more = {k: self.hang[k] for k in ("top", "q", "piv", "dn") if k in self.hang}
        return {"k": self.kind, "node": node, "lift": round(self.lift, 6), "p0": [round(float(v), 6) for v in m.translation],
                "ax": [round(float(v), 7) for v in ax], **{k: round(v, 7) for k, v in self.numbers.items()}, **more}


def is_bent(ob) -> bool:
    """A roller door's curtain or a sectional door's panels, drawn by the doors' modifier alone."""
    from . import maker_doors as MD
    mod = ob.modifiers.get(MD.MOD) if len(ob.modifiers) else None
    return (mod is not None and mod.type == "NODES" and mod.node_group is not None and MD.KEY_TAG in ob
            and sum(1 for m in ob.modifiers if m.show_render) == 1 and mod.show_render)


def _keys(me) -> tuple:
    """The points of a mesh's first two shape keys."""
    out = []
    for kb in me.shape_keys.key_blocks[:2]:
        v = np.empty(len(me.vertices) * 3, np.float32)
        kb.data.foreach_get("co", v)
        out.append(v.reshape(-1, 3))
    return tuple(out)


def _hang(ob, m, lift: float, top: float) -> dict:
    """What the page needs to lean a rope with its hook (task 0803c), read from its Hook modifier ``m``, in the rope's own
    coordinates: ``q`` the turn from the joint's frame hanging straight (w, x, y, z), ``dn`` the way down, ``piv`` the point it
    swings about, ``top`` how far that lies above the joint's start; ``straight`` = the joint's place in the world without a
    swing (the file may be written at a moment it leans)."""
    from mathutils import Matrix
    F = m.matrix_inverse.inverted()                      # the joint's frame, hanging straight
    dn = F.to_3x3().col[2].normalized()
    q = F.to_quaternion().normalized()
    return {"straight": ob.matrix_world @ F @ Matrix.Translation((0.0, 0.0, lift)), "top": round(top, 6),
            "q": [round(float(v), 8) for v in q], "dn": [round(float(v), 8) for v in dn],
            "piv": [round(float(v), 6) for v in F.translation - dn * top]}


def is_rope(ob) -> bool:
    """An overhead crane's hoist rope: its lower ends hang on the hoist joint (a crane made before task 0803c: they go
    down by a driven shape key)."""
    from . import workshop_crane as WC
    if ob.get(WC.PART) == WC.ROPE and WC.rope_hooked(ob):
        from . import crane_chain                        # (task 0831a: a load chain's links are drawn near the camera only)
        return ob.data.shape_keys is None and all(m.name in (WC.ROPE_HOOK, crane_chain.LINKS) for m in ob.modifiers)
    keys = getattr(ob.data, "shape_keys", None) if ob.type == "MESH" else None
    return (keys is not None and len(keys.key_blocks) == 2 and WC.OLD_ROPE_KEY in keys.key_blocks and not len(ob.modifiers)
            and keys.animation_data is not None and len(keys.animation_data.drivers) == 1)


def find(scene, obs: list, drawn) -> dict:
    """{object name: ``Bend``} among the export's parts: drawn by the doors' modifier, driven by a joint."""
    from . import crane_chain, joints, maker_doors as MD
    out = {}
    motions = {j.motion: j for j in scene.fresing.joints if j.motion is not None}
    for ob in obs:
        if crane_chain.is_feed(ob):
            j = motions.get(ob.modifiers[crane_chain.HOOK].object)
            if j is not None and drawn.kind(ob) == "SHAPE":
                numbers, way = crane_chain.page_numbers(ob, j)
                out[ob.name] = Bend(ob, "feed", numbers, j.motion, float(joints.get_value(j)))
                out[ob.name].way = way
            continue
        if is_rope(ob):
            from ..core import workshop_crane as wc
            from . import workshop_crane as WC
            hook = ob.modifiers.get(WC.ROPE_HOOK)
            if hook is not None:
                j = motions.get(hook.object)
                if j is not None and drawn.kind(ob) == "SHAPE":
                    lift = float(joints.get_value(j))
                    out[ob.name] = Bend(ob, "fall", {"short": 0.0}, hook.object, lift,
                                        _hang(ob, hook, lift, float(j.swing_top)))
                continue
            fc = ob.data.shape_keys.animation_data.drivers[0]
            lead = next((t.id for v in fc.driver.variables for t in v.targets if t.id in motions), None)
            if lead is not None and drawn.kind(ob) == "SHAPE":
                out[ob.name] = Bend(ob, "fall", {"short": float(wc.ROPE_SHORT)}, lead,
                                    float(joints.get_value(motions[lead])))
            continue
        if not is_bent(ob) or drawn.kind(ob) != "SHAPE" or len(drawn.mesh(ob).vertices) != len(ob.data.vertices):
            continue                                   # (with a modifier of the user's own it stays as it stands)
        mod = ob.modifiers[MD.MOD]
        kind = "roll" if mod.node_group.name.startswith("FR door roll") else "panels"
        ins = MD._inputs(mod.node_group)
        n = {k: float(getattr(mod.properties.inputs, ins["".join(p.capitalize() for p in k.split("_"))]).value)
             for k in core.KEYS[kind]}
        fcs = ob.animation_data.drivers if ob.animation_data is not None else ()
        lead = next((t.id for fc in fcs if fc.data_path.endswith(f'.{ins["Lift"]}.value')
                     for v in fc.driver.variables for t in v.targets if t.id in motions), None)
        if lead is None:
            continue
        out[ob.name] = Bend(ob, kind, n, lead, float(joints.get_value(motions[lead])))
    return out


def door_parts(scene) -> list:
    """Every shown part of the workshop's doors."""
    from . import maker_doors as MD
    col = MD.collection(scene, make=False)
    return [] if col is None else [ob for ob in col.objects if ob.type == "MESH" and len(ob.data.polygons)
                                   and ob.visible_get()]


def drawn_points(ob) -> np.ndarray:
    """``ob``'s points as Blender draws them now (world, metres)."""
    import bpy
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v = np.empty(len(ev.data.vertices) * 3, np.float32)
    ev.data.vertices.foreach_get("co", v)
    m = np.array(ev.matrix_world, np.float64)
    return v.reshape(-1, 3).astype(np.float64) @ m[:3, :3].T + m[:3, 3]


def worst(job, doc: dict, binary: bytes, block: dict, slider: int, pct: float, parts=None) -> tuple:
    """(metres, part): how far the page's doors are from Blender's as they stand now, with the page's slider ``slider``
    at ``pct`` – every door part's place, and every point of a curtain and of the panels. For the tests, the tour and the
    PC check; the scene's own slider stands at ``pct`` already. ``parts``: other parts than the doors' (a crane's)."""
    from ..core import web3d as w3
    from ..core import web3d_lead as lead
    parts = door_parts(job.scene) if parts is None else list(parts)
    node = {ob: n for ob, n in job._nodes}
    ids = [node[ob] for ob in parts] + [b.spec(node[b.motion])["node"] for b in job._bends.values()]
    at = dict(zip(ids, lead.page_places(doc, binary, block, ids, [(slider, pct)])))
    out = (0.0, "")
    for ob in parts:
        want = drawn_points(ob)
        n = node[ob]
        if ob.name in job._bends:
            got = core.page_points(doc, binary, n, at)
        else:
            nd, off, scale = doc["nodes"][n], np.zeros(3), 1.0
            if "mesh" not in nd:
                nd = doc["nodes"][nd["children"][0]]
                off, scale = np.asarray(nd.get("translation", [0, 0, 0]), float), float(nd.get("scale", [1.0])[0])
            p = doc["meshes"][nd["mesh"]]["primitives"][0]["attributes"]["POSITION"]
            got = w3.accessor_array(doc, binary, p).astype(np.float64) * scale + off
            got = got @ at[n][:3, :3].T + at[n][:3, 3]
        from mathutils.kdtree import KDTree
        kd = KDTree(len(want))
        for i, v in enumerate(want):
            kd.insert(v, i)
        kd.balance()
        d = max(kd.find(v)[2] for v in got)
        if d > out[0]:
            out = (float(d), ob.name)
    return out


PAGE_PCT = (0.0, 25.0, 50.0, 100.0)


def page(scene, folder: str, size: int = 256) -> dict:
    """The web 3D model saved as Export… does (live light) and every door of the workshop compared with the app at
    PAGE_PCT of the slider "Open the doors"; for the tour's stop and the PC check. {"out", "worst" (m), "slider",
    "parts" (the workshop's own on the page), "bent", "rigid" [(door part, its node)]}; ValueError in words."""
    import os

    import bpy

    from . import lead_motions, maker_doors_motion, maker_workshop, web3d
    from ..core import web3d as w3
    from ..core import web3d_env as env
    lm = lead_motions.find(scene, maker_doors_motion.NAME)
    if lm is None:
        raise ValueError(f"there is no lead motion '{maker_doors_motion.NAME}'")
    was, far = lm.position, (0.0, "")
    try:
        lm.position = 0.0
        bpy.context.view_layer.update()
        job = web3d.Job(scene, os.path.join(folder, "Workshop.glb"), size=size, animation=False, light="LIVE")
        out = job.run()
        with open(out["path"], "rb") as fh:
            doc, binary = w3.read_glb(fh.read())
        with open(out["html"], encoding="utf-8") as fh:
            block = env.page_settings(fh.read()).get("lead") or {}
        names = [m["name"] for m in block.get("motions", [])]
        if lm.name not in names:
            raise ValueError(f"the slider '{lm.name}' is not on the page ({names})")
        node = {ob: n for ob, n in job._nodes}
        hall = [ob for ob in maker_workshop.objects(scene).values()
                if ob.type == "MESH" and len(ob.data.polygons) and ob.visible_get()]
        gone = [ob.name for ob in hall + door_parts(scene) if ob not in node]
        if gone:
            raise ValueError(f"not on the page: {', '.join(gone[:5])}")
        k = names.index(lm.name)
        for pct in PAGE_PCT:
            lm.position = pct
            bpy.context.view_layer.update()
            d = worst(job, doc, binary, block, k, pct)
            if d[0] > 1e-3:
                raise ValueError(f"at {pct:.0f} % the page's {d[1]} is {d[0] * 1000:.1f} mm off the app's")
            far = max(far, d)
    finally:
        lm.position = was
        bpy.context.view_layer.update()
    return {"out": out, "worst": far[0], "slider": k, "parts": len(hall), "bent": out["bent"],
            "rigid": [(ob, node[ob]) for ob in door_parts(scene) if ob.name not in job._bends]}
