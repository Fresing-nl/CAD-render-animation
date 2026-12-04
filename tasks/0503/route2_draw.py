"""Study 0503 – route 2's drawing cost, measured in the real app: the same nodes drawn by our own draw handler (boxes,
title bars in any colour, two lines of text, the picture, the connectors) on an empty node editor, at the same view.

Used by drive.py (``measure(area, g)``); nothing here is a canvas yet – no mouse, no undo: only what the drawing costs.
"""
from __future__ import annotations

import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

import canvas as C
import pictures as PIC
import topdown as TD

_S = {"on": False, "items": [], "segs": [], "ms": []}


def _family_rgb(kind):
    return C.FAMILY.get(C.family(kind), (0.3, 0.3, 0.3))


def prepare(g):
    """Node boxes in view units (the same places and sizes as route 1's nodes)."""
    f = C.fac()
    want = C.expected(g)
    w = C.WIDTH * f
    h = 70 * f if C.LOOK[0] == "compact" else 89 * f
    items = []
    by = {}
    for n in g.nodes:
        x, y = want[n["id"]]
        x0, y1 = x * f, y * f
        items.append((x0, y1 - h, x0 + w, y1, n["kind"], n, C._detail(n["kind"], n, short=True),
                      TD._ls().TITLES.get(n["kind"], n["kind"])))
        by[n["id"]] = (x0 + w / 2, y1 - h, y1)
    segs = []
    gap = C.ROW * f * 0.5
    for k in g.links:
        a, b = by.get(k["from"]), by.get(k["to"])
        if a and b:
            ax, ay, _ = a
            bx, _, by_ = b
            mid = by_ + min(gap * 0.45, (ay - by_) * 0.5)
            segs += [(ax, ay), (ax, mid), (ax, mid), (bx, mid), (bx, mid), (bx, by_)]
    _S["items"], _S["segs"] = items, segs


def _view():
    t0 = time.perf_counter()
    f = C.fac()
    sh = gpu.shader.from_builtin("SMOOTH_COLOR")
    pos, col = [], []
    hb = 20 * f
    for x0, y0, x1, y1, kind, n, _d, _t in _S["items"]:
        body = _family_rgb(kind) + (1.0,)
        head = tuple(min(1.0, c * 1.35) for c in _family_rgb(kind)) + (1.0,)   # title bar in the kind's colour
        for (a, b, c_, d), cc in (((x0, y0, x1, y1 - hb), body), ((x0, y1 - hb, x1, y1), head)):
            pos += [(a, b), (c_, b), (c_, d), (a, b), (c_, d), (a, d)]
            col += [cc] * 6
    gpu.state.blend_set("ALPHA")
    batch_for_shader(sh, "TRIS", {"pos": pos, "color": col}).draw(sh)
    ln = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    vp = gpu.state.viewport_get()
    ln.bind()
    ln.uniform_float("viewportSize", (vp[2], vp[3]))
    ln.uniform_float("lineWidth", 2.0)
    ln.uniform_float("color", (0.8, 0.8, 0.78, 1.0))
    batch_for_shader(ln, "LINES", {"pos": [(x, y, 0) for x, y in _S["segs"]]}).draw(ln)
    img = gpu.shader.from_builtin("IMAGE")
    side = C.PIC_SCALE[0] * 20 * f
    groups = {}
    for x0, y0, x1, y1, kind, n, _d, _t in _S["items"]:
        tex = PIC.texture(kind, n)
        if tex is not None:
            a, b = x0 + 7 * f, y1 - 25 * f
            groups.setdefault(id(tex), [tex, []])[1].append((a, b - side, a + side, b))
    for tex, quads in groups.values():
        p, uv = [], []
        for a, b, c_, d in quads:
            p += [(a, b), (c_, b), (c_, d), (a, b), (c_, d), (a, d)]
            uv += [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]
        img.bind()
        img.uniform_sampler("image", tex)
        batch_for_shader(img, "TRIS", {"pos": p, "texCoord": uv}).draw(img)
    gpu.state.blend_set("NONE")
    _S["view_ms"] = (time.perf_counter() - t0) * 1000


def _pixel():
    t0 = time.perf_counter()
    reg = bpy.context.region
    v2 = reg.view2d
    f = C.fac()
    x0v, _ = v2.region_to_view(0, 0)
    x1v, _ = v2.region_to_view(100, 0)
    z = 100 / max(1e-6, x1v - x0v)                  # px per view unit
    size = 11 * z
    if size >= 5:                                    # as Blender: no text when it would be unreadable
        blf.size(0, size)
        blf.color(0, 0.92, 0.92, 0.92, 1.0)
        side = C.PIC_SCALE[0] * 20 * f
        for x0, y0, x1, y1, kind, n, d, title in _S["items"]:
            px, py = v2.view_to_region(x0, y1, clip=False)
            if px > reg.width or py < 0 or px < -400 or py > reg.height + 200:
                continue
            blf.position(0, px + 8 * z, py - 15 * z, 0)
            blf.draw(0, title)
            blf.position(0, px + (14 + side) * z, py - 45 * z, 0)
            blf.draw(0, d)
    _S["pixel_ms"] = (time.perf_counter() - t0) * 1000


_H = []


def measure(area, g, override):
    """Redraw times of the canvas area with route 2's drawing instead of route 1's nodes (median of 5)."""
    import statistics
    prepare(g)
    sp = area.spaces.active
    empty = bpy.data.node_groups.new("FR route 2 empty", "GeometryNodeTree")
    old = (sp.tree_type, sp.node_tree)
    sp.tree_type = "GeometryNodeTree"
    sp.pin = True
    sp.node_tree = empty
    _H.append(bpy.types.SpaceNodeEditor.draw_handler_add(_view, (), "WINDOW", "POST_VIEW"))
    _H.append(bpy.types.SpaceNodeEditor.draw_handler_add(_pixel, (), "WINDOW", "POST_PIXEL"))
    ms, mv, mp = [], [], []
    try:
        for i in range(6):
            t0 = time.perf_counter()
            with override(area):
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            ms.append((time.perf_counter() - t0) * 1000)
            mv.append(_S.get("view_ms", 0))
            mp.append(_S.get("pixel_ms", 0))
        base = []
        for h in _H:
            bpy.types.SpaceNodeEditor.draw_handler_remove(h, "WINDOW")
        _H.clear()
        for i in range(6):                           # the empty editor alone (what any route costs)
            t0 = time.perf_counter()
            with override(area):
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            base.append((time.perf_counter() - t0) * 1000)
    finally:
        for h in _H:
            bpy.types.SpaceNodeEditor.draw_handler_remove(h, "WINDOW")
        _H.clear()
        sp.pin = False
        sp.tree_type = old[0]
        sp.node_tree = old[1]
        bpy.data.node_groups.remove(empty)
    return {"route2_redraw_ms": round(statistics.median(ms[1:]), 1),
            "route2_boxes_pictures_lines_ms": round(statistics.median(mv[1:]), 2),
            "route2_text_ms": round(statistics.median(mp[1:]), 2),
            "empty_editor_ms": round(statistics.median(base[1:]), 1)}
