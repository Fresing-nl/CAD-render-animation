"""The finishing in the camera view (task 0514, user tests V4).

While the 3D view looks through the camera it shows on top of the camera's frame what the finished video will put
there: the labels, a caption, the logo in its corner – or the title card / end card while one is picked to look at
(Finishing > Show in the camera view). The places, sizes and colours come from ``core/finish_layout.py``, the same
description ``video.py`` turns into the MP4's strips, so the view and the video cannot drift apart.

Only drawing: nothing is stored but the two choices (``scene.fresing.finish_in_view``, ``finish_card_view``); nothing
runs unless the view looks through a camera and something is switched on. The labels' places are worked out once per
frame / camera / change of the scene, not at every redraw."""

from __future__ import annotations

import bpy

from ..core import brand
from ..core import finish_layout as FL

_DRAW: list = [None]
_CACHE: dict = {"key": None, "draws": [], "gen": 0, "boxes": None}
_TEX: dict = {}                         # logo path -> (GPUTexture, (w, h))
_FONTS: dict = {}
RECORDING = [0]                         # > 0: the quick look records the view – it puts the finishing on itself


# ---------------------------------------------------------------------------
# what to show
# ---------------------------------------------------------------------------

def _anim(scene):
    from . import animation
    s = scene.fresing
    if s.anim_baked and s.animations.get(s.anim_baked) is not None:
        return s.animations.get(s.anim_baked)
    return animation.active(scene)


def finishing(scene):
    """(Finishing, animation or None): the selected animation's video finishing, or a still's when there is none."""
    from . import video
    a = _anim(scene)
    if scene.fresing.finish_card_view == "STILL":           # task 0559 (0550 row 13): look at the still's own logo
        return video.finishing_for_still(scene, labels=False), None
    if a is not None:
        return video.finishing_for_animation(scene, a), a
    return video.finishing_for_still(scene, labels=False), None


def logo_size(path: str):
    if not path:
        return None
    hit = _TEX.get(path)
    if hit is not None:
        return hit[1]
    from . import video
    try:
        return video._image_size(path)
    except RuntimeError:
        return None


def _boxes(scene):
    """The parts' own boxes, read ONCE and kept (task 0551e: reading every object's box at each played frame cost
    150–200 ms on 11,000 parts). Each frame then only reads the objects' places (``PartBoxes.world_corners``, two
    ``foreach_get`` calls). They are read again only when objects came or went, or a mesh changed (``_changed``)."""
    from . import callouts
    boxes = _CACHE["boxes"]
    if boxes is None or not boxes.valid(scene):
        boxes = _CACHE["boxes"] = callouts.PartBoxes(scene)
    return boxes


def _labels(scene, size, a, fin) -> list:
    from . import callouts
    if not callouts.any_labels(scene):
        return []
    cam = scene.camera
    key = (scene.frame_current, size, tuple(round(v, 6) for row in cam.matrix_world for v in row),
           a.name if a is not None else "", _CACHE["gen"], fin.font, scene.fresing.callout_size)
    if _CACHE["key"] != key:
        built = a is not None and scene.fresing.anim_baked == a.name
        seconds = (scene.frame_current - 1) / max(1, int(a.fps)) if built else None
        _CACHE["draws"] = callouts.draws_at(scene, size, seconds, a if built else None, fin.font, _boxes(scene))
        _CACHE["key"] = key
    return _CACHE["draws"]


def picture(scene) -> FL.Picture | None:
    """What the camera view shows on top of the camera's frame now (None: nothing)."""
    from . import callouts
    s = scene.fresing
    if not s.finish_in_view or scene.camera is None or scene.camera.type != "CAMERA":
        return None
    size = callouts.picture_size(scene)
    fin, a = finishing(scene)
    lw = logo_size(fin.logo_file) if fin.logo_file else None
    part = s.finish_card_view if a is not None and s.finish_card_view in ("TITLE", "END") else "BODY"
    if part != "BODY":
        return FL.picture(fin, size, part, logo_wh=lw)
    fin.label_px = callouts.C.font_px(size[1], s.callout_size)
    draws = _labels(scene, size, a, fin)
    text, lift = "", ()
    if a is not None and s.anim_baked == a.name:            # task 0613d: a lift's shares at this frame
        from . import video_lift
        lift = video_lift.view_items(fin, size, video_lift.now(scene, a), lw)
    if a is not None and s.anim_baked == a.name and (fin.captions_on or fin.title_on):
        from . import animation, video
        fps = max(1, int(a.fps))
        body = animation.frame_of(a, animation.length_seconds(a))
        pl = brand.plan(fin, body, fps, video.captions_of(a, scene))
        text, _al = FL.caption_at(pl.captions, pl.title_frames + scene.frame_current)
    return FL.picture(fin, size, "BODY", draws, text, logo_wh=lw, lift=lift)


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

def camera_frame(scene, region, rv3d):
    """(x0, y0, x1, y1) of the camera's picture in the region's pixels, or None."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    cam = scene.camera
    pts = []
    for v in cam.data.view_frame(scene=scene):
        p = location_3d_to_region_2d(region, rv3d, cam.matrix_world @ v)
        if p is None:
            return None
        pts.append(p)
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _font(path: str) -> int:
    import blf
    if not path:
        return 0
    if path not in _FONTS:
        try:
            _FONTS[path] = blf.load(path)
        except Exception:
            _FONTS[path] = 0
    return max(0, _FONTS[path])


def _texture(path: str):
    hit = _TEX.get(path)
    if hit is None:
        import gpu
        import numpy as np
        from . import video
        px = video._load_rgba(path, max_w=1024)[::-1]          # row 0 at the bottom for the texture
        h, w = px.shape[:2]
        tex = gpu.types.GPUTexture((w, h), format="RGBA16F",
                                   data=gpu.types.Buffer("FLOAT", w * h * 4, np.ascontiguousarray(px).ravel()))
        full = logo_size(path) or (w, h)
        hit = _TEX[path] = (tex, full)
    return hit[0]


def _tris(pts, rgba) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    sh.uniform_float("color", rgba)
    batch_for_shader(sh, "TRIS", {"pos": pts}).draw(sh)


def _rect(x0, y0, x1, y1, rgba) -> None:
    _tris([(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)], rgba)


def _line(p0, p1, rgba, width) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    vp = gpu.state.viewport_get()
    sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    sh.uniform_float("viewportSize", (vp[2], vp[3]))
    sh.uniform_float("lineWidth", max(1.0, width))
    sh.uniform_float("color", rgba)
    batch_for_shader(sh, "LINES", {"pos": [p0, p1]}).draw(sh)


def _disc(cx, cy, r, rgba, n=16) -> None:
    import math
    pts = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pts += [(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))]
    _tris(pts, rgba)


def _image(path, x0, y0, x1, y1, alpha) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    try:
        tex = _texture(path)
    except Exception:
        return
    sh = gpu.shader.from_builtin("IMAGE_COLOR")
    batch = batch_for_shader(sh, "TRI_FAN", {"pos": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
                                             "texCoord": [(0, 0), (1, 0), (1, 1), (0, 1)]})
    sh.uniform_sampler("image", tex)
    sh.uniform_float("color", (1.0, 1.0, 1.0, alpha))
    batch.draw(sh)


def _text(it, X, Y, k, font_path) -> None:
    import blf
    fid = _font(font_path)
    size = max(1.0, it.px * k)
    blf.size(fid, size)
    lines = it.text.split("\n")
    step = (it.line_space or it.px * 1.25) * k
    dims = [blf.dimensions(fid, ln) for ln in lines]
    w = max(d[0] for d in dims)
    h = size + step * (len(lines) - 1)
    left = X(it.x) if it.anchor == "LEFT" else X(it.x) - w / 2
    top = Y(it.y) + h / 2
    if it.box is not None:
        m = it.margin * k
        _rect(left - m, top - h - m * 0.6, left + w + m, top + m * 0.6, it.box)
    if it.shadow:
        blf.enable(fid, blf.SHADOW)
        blf.shadow(fid, 3, 0.0, 0.0, 0.0, 0.7 * it.alpha)
        blf.shadow_offset(fid, 1, -1)
    blf.color(fid, *it.rgb[:3], it.alpha)
    for i, (ln, d) in enumerate(zip(lines, dims)):
        x = left if it.anchor == "LEFT" or len(lines) > 1 else X(it.x) - d[0] / 2
        blf.position(fid, x, top - size * 0.85 - i * step, 0)
        blf.draw(fid, ln)
    if it.shadow:
        blf.disable(fid, blf.SHADOW)


def draw_picture(pic: FL.Picture, frame, font_path: str = "") -> None:
    """Draw ``pic`` (picture pixels) into the camera's frame ``frame`` (region pixels)."""
    import gpu
    x0, y0, x1, y1 = frame
    k = (x1 - x0) / max(1, pic.size[0])
    X = lambda v: x0 + v * k                                    # noqa: E731
    Y = lambda v: y0 + v * k                                    # noqa: E731
    gpu.state.blend_set("ALPHA")
    try:
        for it in pic.items:
            if it.kind == "rect":
                _rect(X(it.x), Y(it.y), X(it.x + it.w), Y(it.y + it.h), (*it.rgb[:3], it.alpha))
            elif it.kind == "line":
                rgba = (*it.rgb[:3], it.alpha)
                _line((X(it.p0[0]), Y(it.p0[1])), (X(it.p1[0]), Y(it.p1[1])), rgba, it.width * k)
                _disc(X(it.p0[0]), Y(it.p0[1]), max(1.5, it.dot * k / 2), rgba)
            elif it.kind == "image":
                _image(it.path, X(it.x), Y(it.y), X(it.x + it.w), Y(it.y + it.h), it.alpha)
            elif it.kind == "text":
                _text(it, X, Y, k, font_path)
    finally:
        gpu.state.blend_set("NONE")


def _draw() -> None:
    if RECORDING[0]:
        return
    ctx = bpy.context
    scene, region, rv3d = ctx.scene, ctx.region, ctx.region_data
    if scene is None or region is None or rv3d is None or rv3d.view_perspective != "CAMERA":
        return
    try:
        if not scene.fresing.finish_in_view:
            return
        pic = picture(scene)
        if pic is None or not pic.items:
            return
        frame = camera_frame(scene, region, rv3d)
        if frame is None:
            return
        from . import video
        draw_picture(pic, frame, video._kit_fields(scene.fresing)["font"])
    except (ReferenceError, AttributeError, RuntimeError, ValueError):
        pass


@bpy.app.handlers.persistent
def _changed(scene, depsgraph) -> None:
    """Something in the scene changed: the labels' places are worked out again at the next draw."""
    if depsgraph.id_type_updated("OBJECT") or depsgraph.id_type_updated("SCENE"):
        _CACHE["gen"] += 1
    if depsgraph.id_type_updated("MESH"):
        _CACHE["boxes"] = None                   # a mesh changed (milling, a model update): read again


@bpy.app.handlers.persistent
def forget(*_args) -> None:
    _CACHE["key"] = None
    _CACHE["boxes"] = None
    _TEX.clear()


def register() -> None:
    if _DRAW[0] is None:
        _DRAW[0] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
    if _changed not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_changed)
    if forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(forget)


def unregister() -> None:
    if _DRAW[0] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW[0], "WINDOW")
        _DRAW[0] = None
    for lst, fn in ((bpy.app.handlers.depsgraph_update_post, _changed), (bpy.app.handlers.load_post, forget)):
        if fn in lst:
            lst.remove(fn)
    forget()
