"""Loads that swing on the hook (prep 0803, prototype): the pendulum of ``core/swing.py`` written as keys at Build.

**What turns.** A crane's hoist is a SLIDE joint: its frame empty stands where the rope comes off the head sheave, its
motion empty goes down with the hook, and the hook block, the drawn falls (a Hook modifier), the slings, the shackles
and the load (``FR hang``) all hang on that motion. So ONE object per crane gets keys – the hoist joint's **frame** –
and everything below follows by Blender's own parenting. The keys go on the frame's *delta* rotation and location,
which stand at 0: the joint itself, its value and its limits are not touched, and Stop sets them back to 0.

**When.** ``bake`` runs in Build after the joints', mechanisms' and parts' keys and before the camera, trails, hoses,
cables and people, which therefore see the swinging load. It reads where the sheaves are at every frame once
(``flex.read_places``) – so cranes on ships, on moving carriages or driven by a table work the same way.
"""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import swing as core

LAST: list = []              # what the last bake did, for tests: dicts


def hooks(scene) -> list:
    return [j for j in scene.fresing.joints if j.kind == "SLIDE" and j.swing != "NONE" and j.frame and j.motion]


def riders(scene, motion) -> list:
    """The meshes that hang on this hook: below the motion empty, and the parts held to something there."""
    kids, held = {}, {}
    for o in scene.objects:
        if o.parent is not None:
            kids.setdefault(o.parent.name, []).append(o)
        for c in o.constraints:
            t = getattr(c, "target", None)
            if c.type == "CHILD_OF" and t is not None:
                held.setdefault(t.name, []).append(o)
    out, todo = {}, [motion]
    while todo:
        o = todo.pop()
        for k in kids.get(o.name, []) + held.get(o.name, []):
            if k.name not in out:
                out[k.name] = k
                todo.append(k)
    return [o for o in out.values() if o.type == "MESH" and len(o.data.vertices)]


def _corners(obs) -> np.ndarray:
    return np.array([o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]).reshape(-1, 3)


def _load(scene, j):
    from . import lifting
    for ld in lifting.plan(scene).loads:
        if ld.rig_state == "HUNG" and ld.hang is not None and ld.hang.parent == j.motion:
            return ld
    return None


def _multi(scene, j) -> bool:
    """Is this the hoist of a crane that carries a load together with another one?"""
    from . import lifting
    names = {c.crane for it in lifting.plan(scene).multi_lifts for c in it.cranes}
    return any(j.name.startswith(lifting.prefix(c)) for c in lifting.plan(scene).cranes if c.name in names)


def _gap(scene, j, obs) -> float:
    """How far the lowest thing on the hook is above what is under it now (m)."""
    from . import lifting_rig
    ld = _load(scene, j)
    if ld is not None:
        g = lifting_rig.ground_gap(scene, ld)
        return g["gap"] if g else 1e9
    P = _corners(obs)
    low = P[P[:, 2] < P[:, 2].min() + 0.3]
    names = {o.name for o in obs}
    return min(float(p[2]) - lifting_rig.surface_at(scene, p[:2], float(p[2]) + 0.05, names, -1e9)[0]
               for p in np.unique(np.round(low, 3), axis=0)[:16])


def bake(scene, anim, f_end: int) -> list[str]:
    from . import animation, flex
    LAST.clear()
    notes, js = [], []
    for j in hooks(scene):
        if _multi(scene, j):
            notes.append(f"'{j.name}': the load hangs straight – two cranes hold it together")
        else:
            js.append(j)
    if not js:
        return notes
    fps = scene.render.fps / scene.render.fps_base
    obs = []
    for j in js:
        obs += [j.frame, j.motion] + ([j.frame.parent] if j.frame.parent else [])
    here = scene.frame_current
    at = flex.read_places(scene, obs, 1, f_end)
    for j in js:
        fr = j.frame
        F, M = at[fr.name], at[j.motion.name]
        base = at[fr.parent.name] if fr.parent else np.tile(np.eye(4), (f_end, 1, 1))
        axis = M[:, :3, 3] - F[:, :3, 3]
        d = F[:, :3, 2]                                     # the slide runs along the frame's z
        d = d / np.linalg.norm(d, axis=1)[:, None]
        if d[0, 2] > 0:
            d = -d
        out = np.einsum("ij,ij->i", axis, d)                # rope paid out (m, + = down)
        pivot = F[:, :3, 3] - d * j.swing_top
        # the centre of gravity of what hangs there, below the hook's own point
        scene.frame_set(1)
        hang = riders(scene, j.motion)
        ld = _load(scene, j)
        from . import lifting
        if ld is not None:
            cog = np.asarray(lifting.cog_world(ld), float)
        elif hang:
            P = _corners(hang)
            cog = (P.min(axis=0) + P.max(axis=0)) / 2.0
        else:
            cog = M[0, :3, 3]
        below = float((cog - M[0, :3, 3]) @ d[0])
        length = j.swing_top + out + below
        st = core.STYLES[j.swing]
        # guided by hand where the load stands on something
        z = M[:, 2, 3]
        touch, gaps = {}, {}
        if hang:
            for f in core.lows(z):
                scene.frame_set(f + 1)
                g = gaps[f] = _gap(scene, j, hang)
                if g < 0.05:
                    touch[f] = float(z[f])
        hold = core.guided(z, touch)
        u = core.shown(core.solve(pivot, length, fps, st, hold), st)
        rv = core.turn(d, u, 1.0 - hold)                    # world: the plain direction onto the swung one
        B = base[:, :3, :3] / np.linalg.norm(base[:, :3, :3], axis=1)[:, None, :]
        scale = np.linalg.norm(base[:, :3, :3], axis=1).mean(axis=1)
        R = core.matrices(np.einsum("nji,nj->ni", B, rv))   # … in the frame's parent
        off = np.einsum("nji,nj->ni", B, F[:, :3, 3] - pivot) / scale[:, None]
        loc = np.einsum("nij,nj->ni", R, off) - off
        cb = animation._channelbag(fr, "OBJECT")
        eul, prev = [], None
        for r in R:
            prev = Matrix(r.tolist()).to_euler("XYZ", prev) if prev is not None else Matrix(r.tolist()).to_euler("XYZ")
            eul.append(tuple(prev))
        if fr.rotation_mode != "XYZ":
            fr.rotation_mode = "XYZ"
        for path, rows in (("delta_rotation_euler", np.array(eul)), ("delta_location", loc)):
            if path == "delta_location" and abs(rows).max() < 1e-7:
                continue
            for i in range(3):
                animation._write(cb, path, i, thin(rows[:, i]))
        LAST.append({"joint": j.name, "angle": core.angles(u) * (1.0 - hold), "length": length, "pivot": pivot,
                     "hold": hold, "dir": u, "touch": touch, "gaps": gaps, "keys": int(sum(len(fc.keyframe_points) for fc in cb.fcurves))})
    scene.frame_set(here)
    return notes


def thin(v: np.ndarray, eps: float = 1e-7) -> list:
    n = len(v)
    keep = [i for i in range(n) if i in (0, n - 1) or abs(v[i] - v[i - 1]) > eps or abs(v[i] - v[i + 1]) > eps]
    return [(i + 1, float(v[i]), "LINEAR", "AUTO") for i in keep]


def after_clear(scene) -> None:
    for j in scene.fresing.joints:
        f = j.frame
        if f is not None and (any(f.delta_location) or any(f.delta_rotation_euler)):
            f.delta_location = (0.0, 0.0, 0.0)
            f.delta_rotation_euler = (0.0, 0.0, 0.0)
