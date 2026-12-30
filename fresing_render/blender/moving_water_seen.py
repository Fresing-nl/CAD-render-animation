"""Show what the water sees (task 0862c): the shapes the moving water flows round, drawn over the 3D view on the cells it is worked
out in. Never in a render; nothing is made in the project. The boxes: ``core/moving_water_seen.py``."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import moving_water_seen as S

COLOURS = {S.CLOSED: (0.95, 0.20, 0.16), S.RAISED: (1.0, 0.66, 0.10), S.THIN: (0.25, 0.62, 1.0)}
_H: list = []
_KEEP: dict = {}         # scene name -> (the pictures it was made from, [(colour, faces, lines)])
_SAID: set = set()


def shapes(scene) -> list:
    """[(kind, points, quads)] of the water shown now."""
    from . import moving_water as MW
    rt = MW._RT.get(scene.name)
    got = [S.boxes(a.patch) for a in rt.areas if a.pic is not None] if rt is not None else []
    out = []
    for kind in (S.RAISED, S.CLOSED, S.THIN):
        lo, hi = (np.concatenate([g[n][g[0] == kind] for g in got]) if got else np.zeros((0, 3)) for n in (1, 2))
        if len(lo):
            out.append((kind, *S.mesh(lo, hi)))
    return out


def arrays(kind_mesh) -> tuple:
    """(points, triangles, lines of the lids' rims) as the card takes them: whole rows, one after the other."""
    _kind, V, Q = kind_mesh
    T = np.concatenate([Q[:, (0, 1, 2)], Q[:, (0, 2, 3)]])
    E = np.concatenate([Q[0::5][:, (k, (k + 1) % 4)] for k in range(4)])
    return tuple(np.ascontiguousarray(a, t) for a, t in ((V, np.float32), (T, np.int32), (E, np.int32)))


def _batches(scene, rt) -> list:
    now = [a.pic for a in rt.areas]
    kept = _KEEP.get(scene.name)
    if kept is not None and len(kept[0]) == len(now) and all(a is b for a, b in zip(kept[0], now)):
        return kept[1]
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    out = []
    for one in shapes(scene):
        V, T, E = arrays(one)
        out.append((COLOURS[one[0]], batch_for_shader(sh, "TRIS", {"pos": V}, indices=T), batch_for_shader(sh, "LINES", {"pos": V}, indices=E)))
    _KEEP.clear()
    _KEEP[scene.name] = (now, out)
    return out


def draw() -> None:
    from . import moving_water as MW
    try:
        scene = bpy.context.scene
        if not MW._on(scene) or not MW.settings(scene).seen:
            return
        rt = MW._RT.get(scene.name)
        if rt is None or not rt.areas:
            return
        import gpu
        sh = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("ALPHA")
        gpu.state.face_culling_set("BACK")
        for colour, faces, lines in _batches(scene, rt):
            sh.bind()
            sh.uniform_float("color", (*colour, 0.22))
            faces.draw(sh)
            sh.uniform_float("color", (*colour, 0.85))
            lines.draw(sh)
    except Exception as exc:  # noqa: BLE001 - a picture over the view never stops the view
        if repr(exc) not in _SAID:
            _SAID.add(repr(exc))
            print("Fresing Render: what the water sees could not be drawn:", exc)
    finally:
        import gpu
        gpu.state.face_culling_set("NONE")
        gpu.state.blend_set("NONE")
        gpu.state.depth_test_set("NONE")


def forget() -> None:
    _KEEP.clear()


def register():
    if not _H and not bpy.app.background:
        _H.append(bpy.types.SpaceView3D.draw_handler_add(draw, (), "WINDOW", "POST_VIEW"))


def unregister():
    while _H:
        bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
    forget()
