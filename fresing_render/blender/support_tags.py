"""Beside every support under a load, the tonnes that stand on it (task 0889d, round 2): in the 3D view only, never in a picture.

Shown while the load, its supports or one of them is active and "Tonnes in the view" is on. The handler goes from the active object up to its supports' empty and reads what is stored
there (``PIECE``): nothing over the scene, nothing kept from one drawing to the next."""
from __future__ import annotations

import json

import bpy
from mathutils import Vector

from . import vehicle_supports as SU

SHOWN: list = []                        # [(x, y in the region, words, state)] of the last drawing: tests read it
_HANDLES: list = []
RGB = {"over": (1.0, .42, .34), "off": (1.0, .72, .28), "mine": (.62, .84, 1.0), "": (1.0, 1.0, 1.0)}


def _top(ob, scene=None):
    """The supports' empty from the active object: itself or above it; for the load the one the panel or the button found last (``SU.SEEN``: names, looked up again)."""
    while ob is not None:
        if SU.TEXT in ob:
            return ob
        top = (scene or bpy.context.scene).objects.get(SU.SEEN.get(ob.name, ""))
        if top is not None and top.get(SU.LOAD) == ob:
            return top
        ob = ob.parent
    return None


def words(top) -> list:
    """[(place in the scene, words, state)]"""
    out = []
    for ob in top.children:
        if SU.PIECE not in ob or ob.hide_get():
            continue
        q = json.loads(ob[SU.PIECE])
        if "share" not in q or q["kind"] == "stairs":
            continue
        s, beam = q["size"], q["kind"] in ("cross", "along")
        z = s.get("high", .4) * (.5 if beam else .55)
        p = (0.0, -s["long"] / 2, z) if beam and q["kind"] == "cross" else (s["long"] / 2, 0.0, z) if beam else (0.0, s.get("lean", 0.0) * .5, z)
        can = q.get("can")
        if not q["share"] and not beam:
            text, state = "carries nothing", "off"
        else:
            text, state = f"{q['share']:.0f} t", "over" if can is not None and q["share"] > can * 1.005 else "off" if q.get("said") else "mine" if q.get("mine") else ""
            if state == "over":
                text += f" of {can:.0f}"
        out.append((ob.matrix_world @ Vector(p), text, state, ob.select_get()))
    return out


def _draw() -> None:
    context = bpy.context
    SHOWN.clear()
    scene, region, rv = context.scene, context.region, context.region_data
    q = getattr(getattr(scene, "fresing", None), "vehicle_support", None)
    if q is None or not q.tags or rv is None or not context.space_data.overlay.show_overlays:
        return
    top = _top(context.view_layer.objects.active, scene)
    if top is None:
        return
    import blf
    import gpu
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from gpu_extras.batch import batch_for_shader
    s = context.preferences.system.ui_scale
    size, pad = 12 * s, 4 * s
    blf.size(0, size)
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    taken = []
    for p, text, state, sel in sorted(words(top), key=lambda v: not v[3]):       # the selected ones first: they keep their place
        at = location_3d_to_region_2d(region, rv, p)
        if at is None:
            continue
        w, h = blf.dimensions(0, text)[0] + 2 * pad, size + 2 * pad
        x, y = at.x - w / 2, at.y - h / 2
        for _try in range(6):                                                      # one over another goes up
            if not any(x < c and a < x + w and y < d and b < y + h for a, b, c, d in taken):
                break
            y += h + 2
        else:
            if not sel:
                continue
        taken.append((x, y, x + w, y + h))
        SHOWN.append((x, y, text, state))
        sh.uniform_float("color", (.10, .30, .52, .95) if sel else (.07, .07, .08, .82))
        batch_for_shader(sh, "TRI_FAN", {"pos": [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]}).draw(sh)
        blf.color(0, *RGB[state], 1.0)
        blf.position(0, x + pad, y + pad + 1, 0)
        blf.draw(0, text)
    gpu.state.blend_set("NONE")


def register() -> None:
    from . import dunnage
    dunnage.watch(True)
    if not _HANDLES and not bpy.app.background:
        _HANDLES.append(bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL"))


def unregister() -> None:
    from . import dunnage
    dunnage.watch(False)
    while _HANDLES:
        bpy.types.SpaceView3D.draw_handler_remove(_HANDLES.pop(), "WINDOW")
