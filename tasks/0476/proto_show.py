"""Study 0476 prototype: ONE "show these parts" overlay for every list row (never shipped; tasks/ only).

    show(objs, look="tint", label="Machine green (RAL 6018)", pulse=True)
    clear()
    STATS  -> timings of the last show / redraws

Built on joint_show.py's rules (task 0469): the parts are held as objects (no name lookup at a redraw), their
triangles go to the graphics card as ONE merged batch (in world space: a list row's parts need not be rigid with one
joint), made once per show and again only when a held part moved (a depsgraph update names it) or was hidden / shown.
Above ``MAX_TRIS`` the batch is not made: the look falls back to boxes (one line batch).

Looks (``LOOKS``):
  tint      the visible faces of the parts tinted in the highlight colour (joint_show's look)
  through   tint + the parts seen through what covers them, lighter (two passes: depth off, then depth on)
  outline   tint + a 2 px outline round the parts' silhouette, drawn over everything (also behind covers)
  faded     everything else greyed by a sheet, the parts drawn on top in their own colour with simple light
            (the lesson's part look 3)
  boxes     each part's box as lines (cheap at any size)
  select    no overlay: the parts are SELECTED (Blender's own orange outline) – for comparison
A short pulse (0.6 s) at the start of every look but select and boxes when ``pulse``.

A line at the bottom of the view: the label, "n parts", "m hidden".
"""

from __future__ import annotations

import time

import blf
import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

GREEN = (0x47 / 255, 0x9B / 255, 0x29 / 255)      # the highlight colour (Fresing Green #479B29), screen values
LIGHTER = (0.62, 0.85, 0.55)                       # its lighter shade (riders, through-covers)
WARN = (0.93, 0.33, 0.20)                          # a warning shade (clash rows)
LOOKS = ("tint", "through", "outline", "faded", "boxes", "select")
MAX_TRIS = int(__import__("os").environ.get("FR0476_MAX_TRIS", "6000000"))                                # above this: boxes
PULSE = 0.6

S: dict = {"look": "", "obs": [], "label": "", "batch": None, "fbatch": None, "boxes": None, "dirty": False,
           "t0": 0.0, "handle": None, "phandle": None, "pulse": True, "hidden": 0, "names": set(), "colour": GREEN,
           "off": None, "tris": 0, "timer": False}
STATS: dict = {}


# ---------------------------------------------------------------------------------------------------------------------
# shaders (screen colours in, linear out – as highlight._LIT_FRAG)
# ---------------------------------------------------------------------------------------------------------------------

_LIN = "vec3 lin(vec3 c){return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(vec3(0.04045), c));}\n"
_SH: dict = {}


def _shader(kind):
    if kind in _SH:
        return _SH[kind]
    info = gpu.types.GPUShaderCreateInfo()
    info.push_constant("MAT4", "mvp")
    if kind == "flat":                                   # one colour, alpha
        info.push_constant("VEC4", "colour")
        info.push_constant("FLOAT", "bias")
        info.vertex_in(0, "VEC3", "pos")
        info.fragment_out(0, "VEC4", "frag")
        info.vertex_source("void main(){gl_Position = mvp*vec4(pos,1.0); gl_Position.z -= bias*gl_Position.w;}")
        info.fragment_source(_LIN + "void main(){frag = vec4(lin(colour.rgb), colour.a);}")
    elif kind == "lit":                                  # per-vertex colour, flat light (faded look)
        info.push_constant("VEC3", "light")
        info.push_constant("VEC3", "view")
        info.vertex_in(0, "VEC3", "pos")
        info.vertex_in(1, "VEC3", "nor")
        info.vertex_in(2, "VEC3", "col")
        iface = gpu.types.GPUStageInterfaceInfo("fr0476_lit")
        iface.flat("VEC3", "c")
        info.vertex_out(iface)
        info.fragment_out(0, "VEC4", "frag")
        info.vertex_source("void main(){float s = 0.30 + 0.45*abs(dot(nor, light)) + 0.25*abs(dot(nor, view));"
                           "c = clamp(col*s, 0.0, 1.0); gl_Position = mvp*vec4(pos,1.0);}")
        info.fragment_source(_LIN + "void main(){frag = vec4(lin(c), 1.0);}")
    elif kind == "edge":                                 # full-screen: outline where the mask changes
        info.push_constant("VEC4", "colour")
        info.push_constant("FLOAT", "width")
        info.push_constant("FLOAT", "debug")
        info.sampler(0, "FLOAT_2D", "mask")
        info.vertex_in(0, "VEC2", "pos")
        iface = gpu.types.GPUStageInterfaceInfo("fr0476_edge")
        iface.smooth("VEC2", "uv")
        info.vertex_out(iface)
        info.fragment_out(0, "VEC4", "frag")
        info.vertex_source("void main(){uv = pos*0.5+0.5; gl_Position = vec4(pos, 0.0, 1.0);}")
        info.fragment_source(
            _LIN + "void main(){ivec2 p = ivec2(gl_FragCoord.xy); float m = texelFetch(mask, p, 0).a;"
            "float hi = m; float lo = m; int r = int(width + 0.5);"
            "for (int i = -4; i <= 4; i++) { for (int j = -4; j <= 4; j++) {"
            "  if (abs(i) + abs(j) <= r) { float v = texelFetch(mask, p + ivec2(i, j), 0).a;"
            "    hi = max(hi, v); lo = min(lo, v); } } }"
            "if (debug > 0.5) { frag = vec4(m, hi - lo, 0.0, 0.5); return; }"
            "if (hi - lo < 0.5) discard; frag = vec4(lin(colour.rgb), colour.a);}")
    _SH[kind] = gpu.shader.create_from_info(info)
    return _SH[kind]


# ---------------------------------------------------------------------------------------------------------------------
# geometry: one merged batch of the held parts, in world space
# ---------------------------------------------------------------------------------------------------------------------

_MESH: dict = {}                                         # mesh pointer -> (n*3, 3) float32 triangle corners


def _tri_points(me):
    key = me.as_pointer()
    hit = _MESH.get(key)
    if hit is None:
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        hit = _MESH[key] = co.reshape(-1, 3)[tri]
    return hit


def _part_colour(ob):
    m = ob.active_material
    c = tuple(m.diffuse_color[:3]) if m is not None else (0.45, 0.45, 0.45)
    return tuple(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in
                 (min(max(v, 0.0), 1.0) for v in c))


def merged(obs, colours=False):
    """(positions, normals or None, colours or None) of the visible ``obs`` in world space; None above MAX_TRIS."""
    parts, cols, total = [], [], 0
    for ob in obs:
        if ob.type != "MESH" or not ob.visible_get():
            continue
        pos = _tri_points(ob.data)
        total += len(pos) // 3
        if total > MAX_TRIS:
            return None
        m = np.array(ob.matrix_world, np.float32)
        parts.append(pos @ m[:3, :3].T + m[:3, 3])
        if colours:
            cols.append((len(pos), _part_colour(ob)))
    if not parts:
        return np.empty((0, 3), np.float32), None, None
    P = np.concatenate(parts)
    N = C = None
    if colours:
        c = P.reshape(-1, 3, 3)
        n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        N = np.repeat(n, 3, axis=0).astype(np.float32)
        C = np.concatenate([np.tile(np.array(col, np.float32), (k, 1)) for k, col in cols])
    return P, N, C


_EDGES: dict = {}                                        # mesh pointer -> (m*2, 3) float32 ends of its sharp edges


def _sharp_edges(me, angle_deg=30.0):
    """The mesh's feature lines: edges between two triangles that meet at more than ``angle_deg``, and border edges.
    Once per mesh (NumPy)."""
    key = me.as_pointer()
    hit = _EDGES.get(key)
    if hit is not None:
        return hit
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    if not len(tri):
        _EDGES[key] = np.empty((0, 3), np.float32)
        return _EDGES[key]
    c = co[tri]
    n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    f = np.tile(np.arange(len(tri)), 3)
    e.sort(axis=1)
    key2 = e[:, 0].astype(np.int64) * (len(co) + 1) + e[:, 1]
    order = np.argsort(key2, kind="stable")
    k2, e, f = key2[order], e[order], f[order]
    first = np.r_[True, k2[1:] != k2[:-1]]
    starts = np.flatnonzero(first)
    counts = np.diff(np.r_[starts, len(k2)])
    keep = counts == 1                                   # border edges
    two = counts == 2
    a, b = f[starts[two]], f[starts[two] + 1]
    sharp = np.einsum("ij,ij->i", n[a], n[b]) < np.cos(np.radians(angle_deg))
    sel = np.zeros(len(starts), bool)
    sel[keep] = True
    sel[np.flatnonzero(two)[sharp]] = True
    ends = e[starts[sel]]
    hit = _EDGES[key] = co[ends].reshape(-1, 3)
    return hit


def edges(obs):
    """All visible parts' feature lines in world space (line pieces), or None above MAX_TRIS triangles."""
    parts, total = [], 0
    for ob in obs:
        if ob.type != "MESH" or not ob.visible_get():
            continue
        L = _sharp_edges(ob.data)
        total += len(L) // 2
        if total > MAX_TRIS:
            return None
        m = np.array(ob.matrix_world, np.float32)
        parts.append(L @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(parts) if parts else np.empty((0, 3), np.float32)


def boxes(obs):
    """Line pieces of every visible part's world box (12 edges each)."""
    corners = []
    for ob in obs:
        if not ob.visible_get():
            continue
        m = np.array(ob.matrix_world, np.float32)
        bb = np.array(ob.bound_box, np.float32)
        corners.append(bb @ m[:3, :3].T + m[:3, 3])
    if not corners:
        return np.empty((0, 3), np.float32)
    C = np.stack(corners)                               # (n, 8, 3), Blender's bound_box order
    e = np.array([0, 1, 1, 2, 2, 3, 3, 0, 4, 5, 5, 6, 6, 7, 7, 4, 0, 4, 1, 5, 2, 6, 3, 7])
    return C[:, e].reshape(-1, 3)


# ---------------------------------------------------------------------------------------------------------------------
# the state
# ---------------------------------------------------------------------------------------------------------------------

def show(obs, look="tint", label="", pulse=True, colour=GREEN) -> dict:
    """Show ``obs`` (mesh objects) with ``look``. Returns the timings of making it (the first draw comes later)."""
    t0 = time.perf_counter()
    clear()
    obs = [o for o in obs if o.type == "MESH"]
    S.update(look=look, obs=obs, label=label, pulse=pulse and look not in ("select", "boxes"), colour=colour,
             names={o.name for o in obs}, t0=time.perf_counter(), dirty=False)
    STATS.clear()
    STATS.update(parts=len(obs), look=look, redraws=0, draw_s=0.0, draw_max=0.0)
    S["hidden"] = sum(1 for o in obs if not o.visible_get())
    t1 = time.perf_counter()
    if look == "select":
        ctx = bpy.context
        for o in ctx.selected_objects:
            o.select_set(False)
        act = None
        for o in obs:
            if o.visible_get():
                o.select_set(True)
                act = act or o
        if act is not None:
            try:                                      # the app widens a selection when the active part changes
                import addon_utils                    # (a click selects a subassembly / group): not for this one,
                import importlib                      # as tree.select_objects does
                name = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")),
                            None)
                if name:
                    importlib.import_module(name + ".blender.handlers").ignore_next(act)
            except Exception:  # noqa: BLE001
                pass
            ctx.view_layer.objects.active = act
    else:
        _make()
    STATS["make_s"] = time.perf_counter() - t1
    STATS["hold_s"] = t1 - t0
    if not bpy.app.background:
        if S["handle"] is None and look != "select":
            S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
        if S["phandle"] is None:
            S["phandle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_text, (), "WINDOW", "POST_PIXEL")
        if bpy.app.handlers.depsgraph_update_post.count(_moved) == 0:
            bpy.app.handlers.depsgraph_update_post.append(_moved)
        if S["pulse"] and not S["timer"]:
            S["timer"] = True
            bpy.app.timers.register(_tick, first_interval=0.04)
    _redraw()
    STATS["show_s"] = time.perf_counter() - t0
    return dict(STATS)


def _make():
    """The merged batch (or boxes) of the held parts."""
    S["batch"] = S["fbatch"] = S["boxes"] = S["ebatch"] = None
    S["tris"] = S["lines"] = 0
    if S["look"] != "boxes":
        res = merged(S["obs"], colours=S["look"] == "faded")
        if res is not None:
            P, N, C = res
            S["tris"] = len(P) // 3
            if len(P):
                if S["look"] == "faded":
                    S["fbatch"] = batch_for_shader(_shader("lit"), "TRIS", {"pos": P, "nor": N, "col": C})
                else:
                    S["batch"] = batch_for_shader(_shader("flat"), "TRIS", {"pos": P})
            if S["look"] == "outline":
                L = edges(S["obs"])
                S["lines"] = len(L) // 2 if L is not None else 0
                if L is not None and len(L):
                    S["ebatch"] = batch_for_shader(gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR"), "LINES",
                                                   {"pos": L})
            return
        STATS["fallback"] = "boxes"
    L = boxes(S["obs"])
    if len(L):
        S["boxes"] = batch_for_shader(_shader("flat"), "LINES", {"pos": L})


def clear() -> None:
    if S["look"] == "select":
        for o in S["obs"]:
            try:
                o.select_set(False)
            except (ReferenceError, RuntimeError):
                pass
        bpy.context.view_layer.objects.active = None
    for key in ("handle", "phandle"):
        if S[key] is not None:
            bpy.types.SpaceView3D.draw_handler_remove(S[key], "WINDOW")
            S[key] = None
    while _moved in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_moved)
    if S["off"] is not None:
        S["off"].free()
    S.update(look="", obs=[], batch=None, fbatch=None, boxes=None, names=set(), off=None)
    S.pop("mask_k", None)
    _redraw()


def _moved(scene, depsgraph):
    """A held part moved (a joint drag, a pose): make the batch again at the next draw. Only the updates Blender
    names are looked at – nothing when nothing moved."""
    names = S["names"]
    for u in depsgraph.updates:
        if u.is_updated_transform and getattr(u.id, "name", None) in names:
            S["dirty"] = True
            return


def _tick():
    if not S["look"]:
        S["timer"] = False
        return None
    _redraw()
    if time.perf_counter() - S["t0"] > PULSE + 0.1:
        S["timer"] = False
        return None
    return 0.04


def _redraw():
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _strength() -> float:
    """1.0 steady; during the pulse up to 1.8 and back (one smooth bump)."""
    if not S["pulse"]:
        return 1.0
    t = (time.perf_counter() - S["t0"]) / PULSE
    if t >= 1.0:
        return 1.0
    import math
    return 1.0 + 0.8 * math.sin(math.pi * t)


# ---------------------------------------------------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------------------------------------------------

def _mvp():
    return gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()


BIAS = 2e-5                                          # pulls the tint a hair in front of the part's own faces


def _flat(batch, mvp, rgba, bias=0.0):
    sh = _shader("flat")
    sh.bind()
    sh.uniform_float("mvp", mvp)
    sh.uniform_float("bias", bias)
    sh.uniform_float("colour", rgba)
    batch.draw(sh)


def _draw():
    t0 = time.perf_counter()
    try:
        space = bpy.context.space_data
        if space is None or not space.overlay.show_overlays or not S["look"]:
            return
        if S["dirty"]:
            S["dirty"] = False
            _make()
        mvp = _mvp()
        col = S["colour"]
        k = _strength()
        look = S["look"]
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_mask_set(False)
        if S["boxes"] is not None:
            gpu.state.depth_test_set("NONE")
            gpu.state.line_width_set(1.0)
            _flat(S["boxes"], mvp, (*col, 0.9))
        elif look in ("tint", "through", "outline") and S["batch"] is not None:
            gpu.state.face_culling_set("BACK")
            if look == "through":                       # only where something is in front of the part
                gpu.state.depth_test_set("GREATER")
                _flat(S["batch"], mvp, (*LIGHTER, min(1.0, 0.30 * k)), BIAS)
            gpu.state.depth_test_set("LESS_EQUAL")
            _flat(S["batch"], mvp, (*col, min(0.9, 0.45 * k)), BIAS)
            gpu.state.face_culling_set("NONE")
            if look == "outline" and S.get("ebatch") is not None:
                _lines(col, k)
        elif look == "faded" and S["fbatch"] is not None:
            _faded(mvp, k)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001
        import traceback
        print("0476 draw:", e, traceback.format_exc(limit=4), flush=True)
    finally:
        dt = time.perf_counter() - t0
        STATS["redraws"] = STATS.get("redraws", 0) + 1
        STATS["draw_s"] = STATS.get("draw_s", 0.0) + dt
        STATS["draw_max"] = max(STATS.get("draw_max", 0.0), dt)
        if "first_draw_s" not in STATS:
            STATS["first_draw_s"] = dt
            STATS["first_draw_after_click_s"] = time.perf_counter() - S["t0"]


def _lines(col, k):
    """The parts' sharp edges: a dark line 4 px wide, then the colour 2 px wide on it, over everything (so the edges
    of parts behind covers show too)."""
    region = bpy.context.region
    sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    sh.bind()
    sh.uniform_float("viewportSize", (region.width, region.height))
    gpu.state.depth_test_set("NONE")
    sh.uniform_float("lineWidth", 4.0)
    sh.uniform_float("color", (0.10, 0.125, 0.153, 0.55))
    S["ebatch"].draw(sh)
    sh.uniform_float("lineWidth", 2.0 * k)
    sh.uniform_float("color", (*col, 1.0))
    S["ebatch"].draw(sh)


def _outline(mvp, col, k):
    """The parts' silhouette into a mask (an offscreen picture the size of the view), then a 2 px line where the mask
    changes, over everything."""
    region = bpy.context.region
    w, h = region.width, region.height
    off = S["off"]
    if off is None or off.width != w or off.height != h:
        if off is not None:
            off.free()
        off = S["off"] = gpu.types.GPUOffScreen(w, h)
    with off.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.0, 0.0, 0.0, 0.0))
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
        _flat(S["batch"], mvp, (1.0, 1.0, 1.0, 1.0))
    S["mask_k"] = k                                   # the line is drawn by the POST_PIXEL handler (_edges): drawn
                                                      # in POST_VIEW after an offscreen's bind, nothing showed (5.2.3)


def _edges():
    off = S["off"]
    if off is None or S["look"] != "outline" or "mask_k" not in S:
        return
    k, col = S["mask_k"], S["colour"]
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("NONE")
    sh = _shader("edge")
    sh.bind()
    sh.uniform_sampler("mask", off.texture_color)
    import os
    sh.uniform_float("debug", float(os.environ.get("FR0476_DEBUG", "0")))
    quad = S.get("quad")
    if quad is None:
        quad = S["quad"] = batch_for_shader(sh, "TRI_FAN", {"pos": [(-1, -1), (1, -1), (1, 1), (-1, 1)]})
    # a dark halo 4 px wide, then the colour 2 px wide on it: the line reads on light, dark and green parts alike
    sh.uniform_float("colour", (0.10, 0.125, 0.153, 0.75))
    sh.uniform_float("width", 4.0)
    quad.draw(sh)
    sh.uniform_float("colour", (*col, 1.0))
    sh.uniform_float("width", 2.0 if k <= 1.0 else 2.0 + (k - 1.0) * 2.5)
    quad.draw(sh)


def _faded(mvp, k):
    from mathutils import Vector
    a = 0.68
    sh = _shader("flat")
    gpu.state.depth_test_set("NONE")
    sheet = S.get("sheet")
    if sheet is None:
        sheet = S["sheet"] = batch_for_shader(sh, "TRI_FAN", {"pos": [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]})
    _flat(sheet, Matrix.Identity(4), (0.23, 0.24, 0.25, a * min(1.0, k)))
    gpu.state.active_framebuffer_get().clear(depth=1.0)
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    gpu.state.blend_set("NONE")
    sh = _shader("lit")
    sh.bind()
    sh.uniform_float("mvp", mvp)
    view = bpy.context.region_data.view_rotation @ Vector((0.0, 0.0, 1.0))
    sh.uniform_float("light", Vector((0.35, -0.55, 0.76)).normalized())
    sh.uniform_float("view", view)
    S["fbatch"].draw(sh)
    gpu.state.depth_mask_set(False)


def _draw_text():
    if not S["look"]:
        return
    t0 = time.perf_counter()
    _edges()
    STATS["draw_s"] = STATS.get("draw_s", 0.0) + time.perf_counter() - t0
    region = bpy.context.region
    n = len(S["obs"])
    hidden = S["hidden"]
    parts = f"{n:,} part{'s' if n != 1 else ''}"
    text = f"{S['label']}  ·  {parts}" + (f"  ·  {hidden:,} hidden" if hidden else "")
    if STATS.get("fallback") == "boxes":
        text += "  ·  shown as boxes (too many to tint)"
    scale = bpy.context.preferences.system.ui_scale
    size = int(13 * scale)
    blf.size(0, size)
    tw, th = blf.dimensions(0, text)
    x, y = int(region.width / 2 - tw / 2), int(28 * scale)
    gpu.state.blend_set("ALPHA")
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    pad = 8 * scale
    pts = [(x - pad, y - pad), (x + tw + pad, y - pad), (x + tw + pad, y + th + pad), (x - pad, y + th + pad)]
    sh.bind()
    sh.uniform_float("color", (0.10, 0.125, 0.153, 0.82))
    batch_for_shader(sh, "TRI_FAN", {"pos": pts}).draw(sh)
    sh.uniform_float("color", (*S["colour"], 1.0))
    bar = [(x - pad, y - pad), (x - pad + 4 * scale, y - pad), (x - pad + 4 * scale, y + th + pad), (x - pad, y + th + pad)]
    batch_for_shader(sh, "TRI_FAN", {"pos": bar}).draw(sh)
    blf.color(0, 0.95, 0.95, 0.95, 1.0)
    blf.position(0, x, y, 0)
    blf.draw(0, text)
    gpu.state.blend_set("NONE")
