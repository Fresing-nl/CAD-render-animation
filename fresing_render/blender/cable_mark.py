"""The red ring where a cable bends tighter than its smallest bend (task 0532d, piece D; study 0532 pick 3).

A POST_VIEW draw handler (the pattern of ``clash``'s red overlay: gpu, added once, taken away in ``unregister``) draws
one ring at the place of the tightest station of every cable whose ``show_tightest`` is on, only while the fold
"Along the cable" is open and only when that station is under the cable's smallest bend (MBR).

Nothing here walks the scene at a redraw: the station's distance along the cable ``s`` is handed in by the panel
(``note``, from the rows it already read), the cable's drawn points are the shapes arrays ``paths`` keeps, and the
ring's place is worked out once per (cable, frame, tightest) and kept.

Hooks (the worker wires them): ``unregister()`` from the add-on's ``unregister``; ``ensure()`` is called by the fold's
draw, so the handler exists as soon as the fold was drawn once.
"""

from __future__ import annotations

import math

import bpy

from ..core import lay_line as L

RED = (0.95, 0.12, 0.1, 1.0)
SEGMENTS = 40
_DRAW: dict = {"handle": None}
_S: dict = {}                    # cable name -> the station's distance along the cable ({"text", "name", "label", "s"})
_PLACE: dict = {}                # cable name -> ((frame, text), (x, y, z), radius) – the ring's place, made once


def note(item, rows: list) -> None:
    """The panel hands in the stations it read: keep the tightest one's ``s`` (once per saved tightest)."""
    from . import lay_stations
    info = lay_stations.along_info(item)
    t = info.get("tightest")
    if not t:
        _S.pop(item.name, None)
        return
    text = item.along_info
    got = _S.get(item.name)
    if got is not None and got["text"] == text:
        return
    if t.get("s") is not None:                  # (task 0870b: a cable into the ground says where itself)
        _S[item.name] = {"text": text, "s": float(t["s"])}
        _PLACE.pop(item.name, None)
        return
    for r in rows:
        if r["name"] == t.get("name") and r["label"] == t.get("label"):
            _S[item.name] = {"text": text, "s": float(r["s"])}
            _PLACE.pop(item.name, None)
            return
    _S.pop(item.name, None)


def forget() -> None:
    _S.clear()
    _PLACE.clear()


def under(info: dict) -> bool:
    """True when the saved tightest bend is under the cable's smallest bend."""
    t = (info or {}).get("tightest")
    return bool(t) and t.get("r") is not None and L.under(float(t["r"]),
                                                          float(t.get("limit") or info.get("mbr") or 0.0))


def wanted(scene) -> list:
    """The cables that get a ring: on, enabled, a tightest under the MBR and its ``s`` known."""
    from . import lay_stations, ui
    if not ui.fold_is_open("fr_cables_along"):
        return []
    out = []
    for cb in scene.fresing.cables:
        if not (cb.show_tightest and cb.enabled and cb.along_info):
            continue
        got = _S.get(cb.name)
        if got is None or got["text"] != cb.along_info:
            continue
        if under(lay_stations.along_info(cb)):
            out.append(cb)
    return out


def place(scene, cb):
    """((x, y, z) world, radius m) of the ring now, or None (kept per cable, frame and saved tightest)."""
    from . import paths
    got = _S.get(cb.name)
    if got is None:
        return None
    key = (int(scene.frame_current), cb.along_info)
    hit = _PLACE.get(cb.name)
    if hit is not None and hit[0] == key:
        return hit[1]
    out = None
    try:
        along = paths.lengths_now(scene, cb)
        pts = paths.shape_now(scene, cb)
        if len(pts):
            i = int(abs(along - got["s"]).argmin())
            out = (tuple(float(v) for v in pts[i]), max(0.15, 3.0 * float(cb.diameter)))
    except Exception:  # noqa: BLE001 - a ring never breaks the view
        out = None
    _PLACE[cb.name] = (key, out)
    return out


def _draw() -> None:
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        from mathutils import Vector
        scene = bpy.context.scene
        rv = bpy.context.region_data
        if scene is None or rv is None or not hasattr(scene, "fresing"):
            return
        cables = wanted(scene)
        if not cables:
            return
        inv = rv.view_matrix.inverted()
        right, up = Vector(inv.col[0][:3]), Vector(inv.col[1][:3])
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        gpu.state.line_width_set(3.0)
        for cb in cables:
            got = place(scene, cb)
            if got is None:
                continue
            c, r = Vector(got[0]), got[1]
            ring = [c + (right * math.cos(2 * math.pi * k / SEGMENTS) + up * math.sin(2 * math.pi * k / SEGMENTS)) * r
                    for k in range(SEGMENTS + 1)]
            shader.uniform_float("color", RED)
            batch_for_shader(shader, "LINE_STRIP", {"pos": [tuple(v) for v in ring]}).draw(shader)
        gpu.state.line_width_set(1.0)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def ensure() -> None:
    """Add the draw handler once (the fold's draw calls this; ``refresh`` too)."""
    if _DRAW["handle"] is None and not bpy.app.background:
        try:
            _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
        except Exception:  # noqa: BLE001
            _DRAW["handle"] = None


def refresh(context=None) -> None:
    """``show_tightest`` changed (or the fold opened / closed): draw the 3D views again."""
    ensure()
    wm = getattr(context or bpy.context, "window_manager", None)
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def unregister() -> None:
    if _DRAW["handle"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        except Exception:  # noqa: BLE001
            pass
        _DRAW["handle"] = None
    forget()
