"""Task 0627b (P3): the terrain's Map view in the Surroundings maker's window – contour lines, hill shading and the slots'
colours drawn from above as a texture over the terrain, plus the view switch 3D | Map | Camera.

* ``view(scene)`` / ``set_view(scene, mode)`` – "3D", "MAP" or "CAMERA"; kept per scene name in memory, never saved.
* ``show(scene, on)`` / ``is_on(scene)`` – the map on or off (MAP turns it on, the other two off).
* ``refresh(scene, tiles=None)`` – the picture (NumPy RGBA uint8 per scene, row 0 = south) made again, only the windows of
  ``tiles`` when given; then, with a graphics context and the map shown, a GPU texture and a redraw. ``picture(scene)``.
* a POST_VIEW handler draws the texture as a quad over the terrain's rectangle in the maker window's view only; nothing is
  put in ``bpy.data`` and nothing shows in a render. Task 0628c: over it the plants as dots in their layer's colour
  (``ops_maker_scatter.dots`` / ``draw_dots``, at most 2,000 a layer).
Without a graphics context (background, tests) only the NumPy picture and the state are kept."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import terrain as T

MODES = ("3D", "MAP", "CAMERA")

_VIEW: dict = {}        # scene name -> mode
_ON: dict = {}          # scene name -> bool
_PIC: dict = {}         # scene name -> RGBA uint8 array, shape (rows, cols, 4)
_TEX: dict = {}         # scene name -> GPUTexture
_SAVED: dict = {}       # scene name -> the maker view's settings before the map
_HANDLES: list = []


def _terrain(scene):
    from . import maker_terrain
    return maker_terrain.current(scene)


def _key(scene) -> str:
    return scene.name


def view(scene) -> str:
    return _VIEW.get(_key(scene), "3D")


def is_on(scene) -> bool:
    return bool(_ON.get(_key(scene), False))


def picture(scene):
    return _PIC.get(_key(scene))


def forget(scene=None) -> None:
    if scene is None:
        for d in (_VIEW, _ON, _PIC, _TEX, _SAVED):
            d.clear()
    else:
        for d in (_VIEW, _ON, _PIC, _TEX, _SAVED):
            d.pop(_key(scene), None)


def _redraw() -> None:
    try:
        from . import maker_window
        maker_window.redraw()
    except Exception:  # noqa: BLE001 – no window
        pass


def _region_3d():
    from . import maker_window
    area = maker_window.area_of(maker_window.window())
    if area is None:
        return None
    sp = area.spaces.active
    return getattr(sp, "region_3d", None)


def _remember(scene, rv) -> None:
    k = _key(scene)
    if k in _SAVED or rv is None:
        return
    _SAVED[k] = dict(matrix=rv.view_matrix.copy(), persp=rv.view_perspective, dist=rv.view_distance,
                     loc=rv.view_location.copy(), rot=rv.view_rotation.copy())


def _put_back(scene, rv) -> None:
    s = _SAVED.pop(_key(scene), None)
    if s is None or rv is None:
        return
    rv.view_perspective = s["persp"]
    rv.view_distance = s["dist"]
    rv.view_location = s["loc"]
    rv.view_rotation = s["rot"]


def _frame_map(scene, rv) -> None:
    from mathutils import Quaternion, Vector
    t = _terrain(scene)
    if t is None:
        return
    x0, y0, x1, y1 = t.rect
    w, h = max(1.0, x1 - x0), max(1.0, y1 - y0)
    try:
        from . import maker_window
        reg = maker_window.view_region(maker_window.area_of(maker_window.window()))
        rw, rh = (max(1.0, reg.width), max(1.0, reg.height)) if reg is not None else (1.0, 1.0)
    except Exception:  # noqa: BLE001
        rw, rh = 1.0, 1.0
    need = max(w * max(1.0, rh / rw), h * max(1.0, rw / rh))
    rv.view_perspective = "ORTHO"
    rv.view_rotation = Quaternion((1.0, 0.0, 0.0, 0.0))
    rv.view_location = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0.0))
    rv.view_distance = max(2.0, need * 1.1 / 1.44)


def set_view(scene, mode: str) -> str:
    """Switch the maker window's view; '' or why it stayed where it was."""
    if mode not in MODES:
        raise ValueError(f"unknown view {mode!r}")
    k = _key(scene)
    rv = _region_3d()
    why = ""
    if mode == "CAMERA":
        if scene.camera is None:
            why = "There is no camera yet - add one in 5 Scene & Render first."
            mode = "3D"
            try:
                from . import maker_window
                maker_window.say(why, bad=True)
            except Exception:  # noqa: BLE001
                pass
    if mode == "MAP":
        _remember(scene, rv)
        _ON[k] = True
        if rv is not None:
            _frame_map(scene, rv)
        refresh(scene)
    elif mode == "CAMERA":
        _ON[k] = False
        if rv is not None:
            _remember(scene, rv)
            rv.view_perspective = "CAMERA"
    else:
        _ON[k] = False
        _put_back(scene, rv)
    _VIEW[k] = mode
    _redraw()
    return why


def show(scene, on: bool) -> None:
    _ON[_key(scene)] = bool(on)
    if on:
        refresh(scene)
    _redraw()


def refresh(scene, tiles=None) -> None:
    """Make the kept picture again (``tiles`` = [(tx, ty)] of a stroke, None = all) and, when shown, its texture."""
    k = _key(scene)
    try:
        t = _terrain(scene)
    except Exception:  # noqa: BLE001
        t = None
    if t is None:
        forget(scene)
        return
    pic = _PIC.get(k)
    if tiles is None or pic is None or pic.shape[:2] != tuple(t.shape):
        pic = np.ascontiguousarray(T.map_picture(t), np.uint8)
        _PIC[k] = pic
    else:
        for tx, ty in tiles:
            win = t.tile_window(tx, ty)
            pic[win[0], win[1]] = T.map_window(t, win)
    if bpy.app.background or not is_on(scene):
        _TEX.pop(k, None)
        return
    _TEX[k] = _texture(pic)
    _redraw()


def _texture(pic):
    try:
        import gpu
        data = np.ascontiguousarray(pic, np.float32).ravel() / 255.0
        buf = gpu.types.Buffer("FLOAT", data.size, data)
        return gpu.types.GPUTexture((pic.shape[1], pic.shape[0]), format="RGBA8", data=buf)
    except Exception:  # noqa: BLE001 – no graphics context
        return None


def _hook(scene, tiles=None) -> None:
    refresh(scene, tiles)


def draw_view() -> None:
    ctx = bpy.context
    scene = ctx.scene
    if scene is None or not is_on(scene):
        return
    from . import maker_window
    if not maker_window.is_view(ctx):
        return
    tex = _TEX.get(_key(scene))
    t = _terrain(scene)
    if tex is None or t is None:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    x0, y0, x1, y1 = t.rect
    sh = gpu.shader.from_builtin("IMAGE")
    batch = batch_for_shader(sh, "TRI_FAN", {"pos": [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)],
                                             "texCoord": [(0, 0), (1, 0), (1, 1), (0, 1)]})
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("ALPHA")
    sh.uniform_sampler("image", tex)
    batch.draw(sh)
    gpu.state.blend_set("NONE")
    try:                                          # task 0629c: the roads, a colour per kind
        from . import ops_maker_roads
        ops_maker_roads.draw_map(scene)
    except Exception:  # noqa: BLE001 - the map never breaks over its roads
        pass
    try:                                          # task 0904c: the railway tracks
        from . import ops_maker_rails
        ops_maker_rails.draw_map(scene)
    except Exception:  # noqa: BLE001 - nor over its tracks
        pass
    try:                                          # task 0628c: the plants as dots in their layer's colour
        from . import ops_maker_scatter
        ops_maker_scatter.draw_dots(scene)
    except Exception:  # noqa: BLE001 - the map never breaks over its dots
        pass


def _on_load(_d=None):
    forget()


def register():
    if not _HANDLES and not bpy.app.background:
        _HANDLES.append(bpy.types.SpaceView3D.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    try:
        from . import maker_terrain
        if _hook not in maker_terrain.AFTER_UPDATE:
            maker_terrain.AFTER_UPDATE.append(_hook)
    except (ImportError, AttributeError):
        pass


def unregister():
    while _HANDLES:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_HANDLES.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    try:
        from . import maker_terrain
        while _hook in maker_terrain.AFTER_UPDATE:
            maker_terrain.AFTER_UPDATE.remove(_hook)
    except (ImportError, AttributeError):
        pass
    forget()
