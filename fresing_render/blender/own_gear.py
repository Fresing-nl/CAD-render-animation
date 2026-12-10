"""PREP 0606 PROTOTYPE – the "Make lifting gear" window (own lifting gear O2; study 0505, core 0605).

Never merged: the real task 0606 takes from here what it wants (tasks/0606_prep/DESIGN.md says what).

The window (screen mark ``MARK``) is made like the Lifting gear window (task 0546): ``ops_setup.open_window``, then
laid out in timer steps (CLAUDE.md 8: no area change in a handler, nothing set on a 3D view before it was drawn):

* **the page left** – the toolbar region of a 3D view used as a page (``ui_own_gear.FRESING_PT_own_gear_page``): the
  six steps, ONE open at a time (the others one title row with their state), so the window fits a 1080p screen;
* **the gear's own 3D view right** – every object type switched off in THIS view (the project is not drawn there),
  the gear drawn by the app from the model's triangles (``draw_view``), the points as numbered markers
  (``draw_pixel``); hovering a round hole lights it, a click ticks / unticks a proposed point or adds the hole.

Nothing is put into the project until **Use once** (``use_once``: one undo step) – the window's own state is a Python
dict ``S`` + the window manager's ``fr_own_gear`` (never saved, never undone). Ctrl+Z over the window = the window's
own history (``undo``).
"""
from __future__ import annotations

import json
import math
import os
import time

import bpy
import numpy as np
from mathutils import Vector

from ..core import gear_points as GP
from ..core import lifting_own as LO

MARK = "fr_own_gear"
PLACE = "own_gear"
TITLE = "Make lifting gear"
SIZE = (1440, 900)              # px at UI scale 1: fits 1920 x 1080 with the taskbar and the title bar (owner's note)
PAGE_W = 500                    # the page's width (px at 100 %)
VIEW_TURN = (1.18, 0.0, 0.62)
NEAR_M = 0.06                   # a click this near a point (m, at least its hole's Ø) ticks / unticks it
NEAR_PX = 14
HISTORY = 50
STEPS = ("model", "kind", "points", "wll", "name")     # "Keep it" is the page's footer: always in view

S: dict = {"door": "FILE", "file": "", "job": None, "parts": [], "item": None, "mesh": None, "bvh": None,
           "tri_axis": None, "axes": None, "axis_tris": None, "axis_part": None, "hover": None, "msg": "", "bad": False,
           "open": "model", "history": [], "view": 0, "laid": False, "tries": 0, "t_open": 0.0, "layout_s": None,
           "read_s": None, "find_s": None, "scene": "", "batch": None, "framed": False, "click_as": "AUTO",
           "times": {}}


def say(text: str, bad: bool = False) -> None:
    S["msg"], S["bad"] = text, bad
    redraw()


def F():
    """The typed fields (window manager: never saved in the project, never undone)."""
    return bpy.context.window_manager.fr_own_gear


# --------------------------------------------------------------------------------------------------------------------
# the model: door 1 (a STEP file) and door 2 (parts in this project)

def start_file(path: str) -> str:
    """Start reading a STEP / mesh file with the import's own reader in its own process (nothing enters the project).
    '' or why not."""
    from ..importer.runner import ImportJob
    from .ops_import import cache_root
    if not path or not os.path.isfile(path):
        return "Pick a STEP file of the item"
    _reset()
    S.update(door="FILE", file=path, t_read=time.perf_counter())
    job = ImportJob(path, "draft", cache_root())
    S["job"] = job
    if job.cached:
        job.done = True
    else:
        job.start()
    bpy.app.timers.register(_poll_job, first_interval=0.1)
    say(f"Reading {os.path.basename(path)} …")
    return ""


def _poll_job():
    job = S["job"]
    if job is None:
        return None
    if not job.done and not job.poll():
        say(f"Reading {os.path.basename(S['file'])} … {job.pct:.0f} %")
        return 0.2
    S["job"] = None
    if job.error:
        say(f"Not read: {job.error}", True)
        return None
    try:
        parts = LO.parts_from_cache(job.cache_dir)
        S["read_s"] = time.perf_counter() - S["t_read"]
        _take(parts, LO.model_name(job.cache_dir) or os.path.splitext(os.path.basename(S["file"]))[0],
              os.path.basename(S["file"]))
    except Exception as exc:  # noqa: BLE001
        say(f"Not read: {exc}", True)
    return None


def read_file_now(path: str) -> str:
    """Tests / PC check: read the file and wait."""
    err = start_file(path)
    if err:
        return err
    job = S["job"]
    while job is not None and not job.done and not job.poll():
        time.sleep(0.05)
    _poll_job()
    return "" if S["item"] is not None else (S["msg"] or "not read")


def parts_of_objects(objs) -> list:
    """``LO.Part`` of the selected parts (and the parts under a selected sub-assembly), world coordinates. Equal meshes
    hand the same arrays over (measured once)."""
    from . import logic
    from . import tree_maps
    want, seen = [], set()
    with tree_maps.operation():
        stack = list(objs)
        while stack:
            ob = stack.pop()
            if ob.name in seen:
                continue
            seen.add(ob.name)
            if ob.type == "MESH":
                want.append(ob)
            stack += list(tree_maps.children(ob))
    arrays: dict = {}
    out = []
    for ob in want:
        me = ob.data
        if me.name not in arrays:
            n = len(me.vertices)
            P = np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", P)
            me.calc_loop_triangles()
            m = len(me.loop_triangles)
            T = np.empty(m * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", T)
            ax = np.asarray(me.get("fr_axes", []), float).reshape(-1, 7)
            af = np.asarray(me.get("fr_axis_faces", []), np.int64).reshape(-1, 3)
            if len(me.polygons) != m:          # the importer's meshes are all triangles; a hand-made one is not
                af = np.zeros((0, 3), np.int64)
            arrays[me.name] = (P.reshape(-1, 3), T.reshape(-1, 3), ax, af)
        P, T, ax, af = arrays[me.name]
        M = np.array(logic.world(ob), float)
        out.append(LO.Part(ob.name, M, ax, points=P, triangles=T, axis_faces=af, material=""))
    return out


def take_objects(context, objs) -> str:
    _reset()
    S["door"] = "PROJECT"
    S["scene"] = context.scene.name
    t = time.perf_counter()
    parts = parts_of_objects(objs)
    S["read_s"] = time.perf_counter() - t
    if not parts:
        return "Select the item's parts (or its sub-assembly) in the 3D view first"
    top = max(objs, key=lambda o: len(o.children_recursive)) if objs else None
    _take(parts, top.name if top is not None else "", context.scene.name)
    return ""


def _reset() -> None:
    S.update(parts=[], item=None, mesh=None, bvh=None, tri_axis=None, axes=None, hover=None, batch=None, history=[],
             framed=False, find_s=None, read_s=None)


def _take(parts: list, name: str, made_from: str) -> None:
    t = time.perf_counter()
    if not name or LO.is_default_name(name):           # "Assembly2", "Part1": the file's own name says more
        name = os.path.splitext(made_from)[0] if S["door"] == "FILE" else (name or "")
    item = LO.make(parts, name=name, made_from=made_from)
    S["find_s"] = time.perf_counter() - t
    S["parts"] = parts
    S["item"] = item
    _mesh(parts)
    f = F()
    S["filling"] = True                                # the fields' updates wait: they would read the old fields
    try:
        f.kind = item.kind
        f.name = item.name
        f.wll = 0.0
        f.mass_plate = 0.0
        f.angle = 0.0
    finally:
        S["filling"] = False
    t0 = time.perf_counter()
    picture()
    S["picture_s"] = time.perf_counter() - t0
    S["open"] = first_open()
    t = sum(1 for q in item.top if q.sure)
    b = sum(1 for q in item.bottom if q.sure)
    from ..core.words import plural
    say(f"{plural(len(parts), 'part')} read – {t} top and {plural(b, 'bottom point')} proposed: check them on the "
        "right, then type the WLL")
    frame()


def _mesh(parts: list) -> None:
    """One mesh of the model for the view (its own coordinates), each triangle's round face (axis) – for hover."""
    P, T, A, AX, AT, AP = [], [], [], [], [], []
    n = 0
    k0 = 0
    for pi, pt in enumerate(parts):
        if not pt.has_mesh:
            continue
        w = pt.points.astype(float) @ pt.M[:3, :3].T + pt.M[:3, 3]
        tri = np.asarray(pt.triangles, np.int64)
        P.append(w.astype(np.float32))
        T.append(tri + n)
        ta = np.full(len(tri), -1, np.int64)
        for start, count, ai in pt.axis_faces:
            if 0 <= ai < len(pt.axes):
                ta[int(start):int(start) + int(count)] = k0 + int(ai)
        A.append(ta)
        for row in pt.axes:
            o = pt.M[:3, :3] @ row[0:3] + pt.M[:3, 3]
            d = pt.M[:3, :3] @ row[3:6]
            d = d / max(float(np.linalg.norm(d)), 1e-12)
            AX.append((o, d, abs(float(row[6])) * float(np.linalg.norm(pt.M[:3, 0]))))
            AP.append(pi)
        k0 += len(pt.axes)
        n += len(w)
    if not P:
        S.update(mesh=None, bvh=None)
        return
    pts = np.concatenate(P)
    tris = np.concatenate(T)
    S["mesh"] = (pts, tris)
    S["tri_axis"] = np.concatenate(A)
    S["axes"] = AX
    S["axis_part"] = AP
    from mathutils.bvhtree import BVHTree
    S["bvh"] = BVHTree.FromPolygons([tuple(map(float, p)) for p in pts], tris.tolist(), all_triangles=True)
    S["batch"] = None


# --------------------------------------------------------------------------------------------------------------------
# the points: hover, click, history

def snapshot() -> None:
    it = S["item"]
    if it is None:
        return
    import copy
    S["history"].append(copy.deepcopy(it))
    del S["history"][:-HISTORY]


def undo() -> bool:
    if not S["history"]:
        say("Nothing to undo in this window")
        return False
    S["item"] = S["history"].pop()
    say("Undone")
    return True


def look(origin, direction):
    """(hit point, axis index or -1, triangle) of the model under a ray, or None."""
    bvh = S["bvh"]
    if bvh is None:
        return None
    loc, _n, idx, _d = bvh.ray_cast(Vector(origin), Vector(direction))
    if loc is None:
        return None
    k = int(S["tri_axis"][idx]) if idx is not None and idx < len(S["tri_axis"]) else -1
    return (np.array(loc), k, idx)


def hole(k: int):
    """(centre, axis, Ø m, plate m, part name) of round face ``k`` (the model's coordinates)."""
    o, d, r = S["axes"][k]
    pts, tris = S["mesh"]
    sel = tris[S["tri_axis"] == k].ravel()
    c, axis, bore, plate = GP.round_hole(pts[sel], o, d, 2000.0 * r)
    return c, axis, bore, plate, S["parts"][S["axis_part"][k]].name


def all_points():
    it = S["item"]
    if it is None:
        return []
    return [(q, "top") for q in it.top] + [(q, "bottom") for q in it.bottom] + [(q, "") for q in it.left_out]


def near_point(p, reach: float):
    best = None
    for q, where in all_points():
        d = math.dist(q.p, p)
        if d <= max(reach, NEAR_M) and (best is None or d < best[0]):
            best = (d, q, where)
    return best


def click_ray(origin, direction) -> str:
    """A click along this ray: a proposed point ticked / unticked, a grey row added, or the hole added as a new
    point. The words of what happened (a refusal starts with "Not")."""
    it = S["item"]
    if it is None:
        return "Not yet: pick the model first"
    hit = look(origin, direction)
    if hit is None:
        return "Not the item – click on its holes, eyes or hooks"
    loc, k, _tri = hit
    if k >= 0:
        c, axis, bore, plate, part = hole(k)
        reach = bore or 0.0
    else:
        c, axis, bore, plate, part, reach = loc, None, None, None, "", 0.0
    near = near_point(c, reach)
    snapshot()
    if near is not None:
        _d, q, where = near
        if where == "":
            it.left_out.remove(q)
            q.where = "top" if _is_top(q.p) else "bottom"
            q.sure = True
            (it.top if q.where == "top" else it.bottom).append(q)
            _renamed()
            return f"Added: {q.label} ({'top' if q.where == 'top' else 'bottom'})"
        q.sure = not q.sure
        _renamed()
        return f"{q.label}: {'ticked' if q.sure else 'not ticked'}"
    if k < 0:
        S["history"].pop()
        return GP.NOT_HOLE
    where = ("top" if _is_top(c) else "bottom") if S["click_as"] == "AUTO" else S["click_as"].lower()
    q = LO.picked(c, where, part=part, bore=bore, plate=plate, axis=axis)
    (it.top if where == "top" else it.bottom).append(q)
    _renamed()
    return f"Added: a {'top' if where == 'top' else 'bottom'} point in the Ø{bore * 1000:.0f} mm hole of {part}"


def _is_top(p) -> bool:
    it = S["item"]
    lo, hi = np.array(it.lo), np.array(it.hi)
    return float(p[2]) > float(lo[2] + hi[2]) / 2.0


def _renamed() -> None:
    it = S["item"]
    LO.name_points(it.top, it.bottom, it.left_out)
    it.positions = LO.propose_positions(it.bottom, it.top, it.cog)
    it.position = min(it.position, max(0, len(it.positions) - 1))


def sync_fields() -> None:
    """The typed fields into the item (before the checks)."""
    it = S["item"]
    if it is None or S.get("filling"):
        return
    f = F()
    it.name = f.name.strip()
    LO.set_kind(it, f.kind)
    it.wll = f.wll if f.wll > 0 else None
    it.mass_plate = f.mass_plate if f.mass_plate > 0 else None
    a = f.angle if f.angle > 0 else None
    it.top_sling_angle_max = LO.from_level(a) if a is not None and f.angle_from == "LEVEL" else a


def checks() -> list:
    if S["item"] is None:
        return []
    sync_fields()
    return LO.checks(S["item"])


def step_done(step: str) -> bool:
    it = S["item"]
    if step == "model":
        return it is not None
    if it is None:
        return False
    ids = {c.id for c in checks() if c.level == LO.RED}
    return {"kind": True, "points": not ids & {"no_top", "no_bottom", "bottom_above_top", "empty_position"},
            "wll": not ids & {"no_wll", "no_position_wll", "bad_wll", "bad_mass", "no_mass", "bad_angle"},
            "name": "no_name" not in ids, "keep": False}.get(step, False)


def first_open() -> str:
    """The step to open: the first not done ('' = all done: every step folded, the footer's buttons in view)."""
    return next((s for s in STEPS if not step_done(s)), "")


def advance() -> None:
    """After a typed field: the next step not done opens by itself (fewer clicks)."""
    S["open"] = first_open()
    redraw()


_PREVIEWS: dict = {}


def picture() -> None:
    """The item's picture, drawn from its model by 0544's drawer (graphics card, else NumPy) – 256 px for the page."""
    from ..core import lifting_pictures as LP
    from ..core import lifting_shapes as SH
    from . import gear_pictures as GPIC
    if S["mesh"] is None:
        S["icon"] = 0
        return
    pts, tris = S["mesh"]
    it = S["item"]
    o = np.array([(it.lo[0] + it.hi[0]) / 2, (it.lo[1] + it.hi[1]) / 2, it.lo[2]])
    imgs = GPIC.draw([(SH.Mesh(pts.astype(float) - o, tris), LP.STEEL)], LP.DEFAULT_VIEW)
    img = imgs[max(imgs)]
    import bpy.utils.previews
    if "p" not in _PREVIEWS:
        _PREVIEWS["p"] = bpy.utils.previews.new()
    pc = _PREVIEWS["p"]
    name = "own_gear"
    pv = pc.get(name) or pc.new(name)
    n = img.shape[0]
    pv.icon_size = pv.image_size = (n, n)
    pv.image_pixels_float = img.astype(np.float32).ravel()
    pv.icon_pixels_float = img.astype(np.float32).ravel()
    S["icon"] = pv.icon_id


# --------------------------------------------------------------------------------------------------------------------
# keep it: Use once (the project) / Save to my library

def project_scene():
    return bpy.data.scenes.get(S["scene"]) if S["scene"] else None


def use_once(scene) -> str:
    """The item into the project: ``scene.fresing.lifting.own_gear`` gets a row (the copy's JSON) and its mesh. Words
    of what happened; raises LO.OwnError with the red checks' words."""
    it = S["item"]
    sync_fields()
    data = LO.item_data(it, refuse=True)
    copy = LO.project_copy(data)
    m = LO.merged_mesh(S["parts"], origin_world=LO.origin(it), up=it.up)
    L = scene.fresing.lifting
    row = next((g for g in L.own_gear if g.name == it.name), None)
    if row is None:
        row = L.own_gear.add()
        row.name = it.name
    me = row.mesh
    name = "FR gear " + it.name
    if me is None:
        me = bpy.data.meshes.new(name)
        row.mesh = me
    me.clear_geometry()
    pts, tris = m["points"], m["triangles"]
    me.vertices.add(len(pts))
    me.vertices.foreach_set("co", pts.ravel())
    me.loops.add(tris.size)
    me.loops.foreach_set("vertex_index", tris.ravel().astype(np.int32))
    me.polygons.add(len(tris))
    me.polygons.foreach_set("loop_start", np.arange(0, tris.size, 3, dtype=np.int32))
    me.update()
    row.data = json.dumps(copy, separators=(",", ":"))
    row.revision = int(copy.get("revision", 1))
    return f"'{it.name}' is kept in this project: pick it in the Lifting gear window's cards (Use once)"


def save_library(folder: str) -> str:
    from ..core import lifting_library as LL
    it = S["item"]
    sync_fields()
    data = LO.item_data(it, refuse=True)
    w = LL.write_item(data, folder)
    path = getattr(w, "path", "") or os.path.join(folder, LL.folder_name(data["name"]), LL.folder_name(data["name"]) + ".json")
    dst = os.path.dirname(path)
    if S["door"] == "FILE" and S["file"]:
        import shutil
        ext = os.path.splitext(S["file"])[1].lower()
        shutil.copy2(S["file"], os.path.join(dst, LL.folder_name(data["name"]) + ext))
    return f"Saved in your library: {dst}"


# --------------------------------------------------------------------------------------------------------------------
# the window

def window():
    wm = getattr(bpy.context, "window_manager", None)
    for w in (wm.windows if wm is not None else ()):
        try:
            if w.screen.get(MARK):
                return w
        except (AttributeError, ReferenceError):
            continue
    return None


def window_of(context):
    win = getattr(context, "window", None)
    try:
        return win if win is not None and win.screen.get(MARK) else None
    except (AttributeError, ReferenceError):
        return None


def parts(win) -> dict:
    """{'page', 'view'} areas of the window (None while it is laid out)."""
    out = {"page": None, "view": None}
    if win is None:
        return out
    areas = [a for a in win.screen.areas if a.type == "VIEW_3D"]
    if len(areas) != 2:
        return out
    out["page"] = min(areas, key=lambda a: a.x)
    out["view"] = max(areas, key=lambda a: a.x)
    return out


def is_view(context) -> bool:
    area = getattr(context, "area", None)
    return area is not None and S["view"] and area.as_pointer() == S["view"] and window_of(context) is not None


def is_page(context) -> bool:
    win = window_of(context)
    a = parts(win)["page"] if win is not None else None
    return a is not None and context.area is not None and a.as_pointer() == context.area.as_pointer()


def redraw() -> None:
    win = window()
    if win is not None:
        for a in win.screen.areas:
            a.tag_redraw()


def fit_size(size, scale: float, screen) -> tuple:
    """The window's size at UI scale 1, made smaller where it would not fit the main window (the screen less the
    taskbar: a maximised main window) at this UI scale – 1080p at 125 % too."""
    w = min(float(size[0]), (screen[0] - 40) / scale)
    h = min(float(size[1]), (screen[1] - 40) / scale)
    return int(max(900, w)), int(max(600, h))


def open_window(context) -> str:
    from . import ops_make, ops_setup
    there = window()
    if there is not None:
        from .. import winplace
        winplace.raise_window(there, PLACE)
        return ""
    if bpy.app.background:
        return "The Make lifting gear window opens only in the app's own window, not in a background run"
    if ops_setup.busy():
        return "A window is opening: a moment, then press again"
    win, area, _region = ops_setup.main_view(context)
    if area is None:
        return "The Make lifting gear window needs a 3D view in the main window"
    if win.screen.show_fullscreen:
        return "The 3D view fills the whole window: go back to the normal layout first (Ctrl+Space)"
    S.update(laid=False, layout_s=None, t_open=time.perf_counter(), tries=0, view=0, hover=None, scene=context.scene.name)
    size = fit_size(ops_make.kept_size(PLACE) or SIZE, bpy.context.preferences.system.ui_scale or 1.0,
                    (win.width, win.height))
    ops_setup.open_window(win, area, mark=MARK, value=PLACE, done=_opened, size=size)
    return ""


def _opened(win) -> None:
    from . import ops_make
    try:
        ops_make._placed(win)
    finally:
        bpy.app.timers.register(_layout_timer, first_interval=0.15)


def _layout_timer():
    S["tries"] += 1
    try:
        done = layout_step()
    except (ReferenceError, RuntimeError, AttributeError) as exc:
        print("Fresing Render: the Make lifting gear window was not laid out:", exc)
        return None
    if done:
        S["laid"] = True
        S["layout_s"] = time.perf_counter() - S["t_open"]
        return None
    return 0.1 if S["tries"] < 150 else None


def layout_step() -> bool:
    from . import editors, ui_left
    win = window()
    if win is None:
        return True
    if not editors.settled():
        return False
    scale = bpy.context.preferences.system.ui_scale or 1.0
    areas = list(win.screen.areas)
    if len(areas) == 1:
        a = areas[0]
        if a.width < 600:
            return False
        with bpy.context.temp_override(window=win, screen=win.screen, area=a):
            bpy.ops.screen.area_split(direction="VERTICAL", factor=max(0.2, min(0.6, PAGE_W * scale / a.width)))
        return False
    p = parts(win)
    page, view = p["page"], p["view"]
    if page is None or view is None:
        return False
    S["view"] = view.as_pointer()
    dress_view(view)
    ok = True
    sp = page.spaces.active
    if not sp.show_region_toolbar:
        sp.show_region_toolbar = True
        ok = False
    for name in ("show_region_ui", "show_region_header"):
        if getattr(sp, name):
            setattr(sp, name, False)
    tools = next((r for r in page.regions if r.type == "TOOLS"), None)
    if tools is None or tools.width <= 1:
        ok = False
    elif abs(tools.width - (page.width - 4)) > 6:
        ui_left.fit_width(page, page.width - 4)
        ok = False
    if ok and not S["framed"]:
        frame()
    return ok


TYPES = ("mesh", "curve", "surf", "meta", "font", "pointcloud", "volume", "grease_pencil", "armature", "lattice",
         "empty", "light", "light_probe", "camera", "speaker")


def dress_view(view) -> None:
    """The gear's own view: no object of the project is drawn in it (object types off, in THIS view only)."""
    sp = view.spaces.active
    for name, value in (("show_region_toolbar", False), ("show_region_ui", False), ("show_region_header", False),
                        ("show_gizmo", False)):
        if getattr(sp, name, value) != value:
            setattr(sp, name, value)
    for t in TYPES:
        for kind in ("viewport", "select"):
            n = f"show_object_{kind}_{t}"
            if getattr(sp, n, False):
                setattr(sp, n, False)
    ov = sp.overlay
    if not ov.show_overlays:
        ov.show_overlays = True
    for name in ("show_floor", "show_axis_x", "show_axis_y", "show_cursor", "show_text", "show_stats",
                 "show_object_origins", "show_relationship_lines", "show_extras", "show_annotation"):
        if getattr(ov, name, False):
            setattr(ov, name, False)


def frame() -> None:
    from mathutils import Euler
    win = window()
    view = parts(win)["view"] if win is not None else None
    it = S["item"]
    if view is None or it is None:
        return
    lo, hi = Vector(it.lo), Vector(it.hi)
    rv = view.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(VIEW_TURN).to_quaternion()
    rv.view_location = (lo + hi) / 2
    rv.view_distance = max(0.5, (hi - lo).length * 1.3)
    S["framed"] = True
    view.tag_redraw()


def close() -> None:
    from . import ops_make
    win = window()
    if win is None:
        return
    try:
        ops_make.remember(win)
    except Exception:  # noqa: BLE001
        pass
    with bpy.context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
        bpy.ops.wm.window_close()
    S.update(view=0, hover=None, laid=False, framed=False)


# --------------------------------------------------------------------------------------------------------------------
# drawing in the gear's view

_SH: dict = {}
COLOURS = {"top": (0.24, 0.75, 0.35, 1.0), "bottom": (0.25, 0.55, 0.95, 1.0), "": (0.55, 0.55, 0.55, 1.0),
           "off": (0.85, 0.85, 0.85, 1.0), "cog": (0.95, 0.55, 0.15, 1.0), "lit": (1.0, 0.78, 0.2, 1.0)}


def _shader(name):
    import gpu
    if name not in _SH:
        _SH[name] = gpu.shader.from_builtin(name)
    return _SH[name]


def _batch():
    """The model, lit once from the view's side (per-vertex colour from its normal), made once per model."""
    if S["batch"] is not None or S["mesh"] is None:
        return S["batch"]
    from gpu_extras.batch import batch_for_shader
    pts, tris = S["mesh"]
    tri_pts = pts[tris]                                         # (m, 3, 3)
    n = np.cross(tri_pts[:, 1] - tri_pts[:, 0], tri_pts[:, 2] - tri_pts[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.array([0.35, -0.55, 0.75])
    light /= np.linalg.norm(light)
    k = 0.35 + 0.65 * np.abs(n @ light)
    base = np.array([0.72, 0.52, 0.18])
    col = np.repeat((k[:, None] * base[None, :]), 3, axis=0)
    col = np.concatenate([col, np.ones((len(col), 1))], axis=1).astype(np.float32)
    S["batch"] = batch_for_shader(_shader("SMOOTH_COLOR"), "TRIS",
                                  {"pos": tri_pts.reshape(-1, 3).astype(np.float32), "color": col})
    return S["batch"]


def draw_view() -> None:
    ctx = bpy.context
    if not is_view(ctx) or S["mesh"] is None:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    b = _batch()
    if b is not None:
        b.draw(_shader("SMOOTH_COLOR"))
    h = S["hover"]
    if h is not None and h[1] >= 0:
        pts, tris = S["mesh"]
        sel = pts[tris[S["tri_axis"] == h[1]]].reshape(-1, 3)
        sh = _shader("UNIFORM_COLOR")
        gpu.state.depth_test_set("LESS_EQUAL")
        sh.uniform_float("color", COLOURS["lit"])
        batch_for_shader(sh, "TRIS", {"pos": sel.astype(np.float32)}).draw(sh)
    gpu.state.depth_mask_set(False)
    gpu.state.depth_test_set("NONE")


def markers(region) -> list:
    """[(Point or None, where, number, (x, y))]: every point and the centre of gravity as seen in ``region``."""
    from bpy_extras import view3d_utils
    it = S["item"]
    if it is None or region is None or region.data is None:
        return []
    out = []
    n = 0
    for q, where in all_points():
        if where:
            n += 1
        xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(q.p))
        if xy is not None:
            out.append((q, where, n if where else 0, (float(xy.x), float(xy.y))))
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(it.cog))
    if xy is not None:
        out.append((None, "cog", 0, (float(xy.x), float(xy.y))))
    return out


def _disc(cx, cy, r, n=20):
    pts = [(cx, cy)]
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def draw_pixel() -> None:
    ctx = bpy.context
    if not is_view(ctx) or S["item"] is None:
        return
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    scale = ctx.preferences.system.ui_scale or 1.0
    sh = _shader("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    for q, where, num, (x, y) in markers(ctx.region):
        col = COLOURS["cog"] if where == "cog" else (COLOURS[where] if (q is not None and q.sure) else
                                                       (COLOURS[""] if where == "" else COLOURS["off"]))
        it = S["item"]
        if where == "bottom" and it.positions and q.sure and q not in it.position_points():
            col = (0.25, 0.4, 0.6, 1.0)                 # a load point of another position: dimmed
        r = (6 if where in ("", "cog") else 9) * scale
        sh.uniform_float("color", (0.05, 0.05, 0.05, 0.9))
        batch_for_shader(sh, "TRI_FAN", {"pos": _disc(x, y, r + 2 * scale)}).draw(sh)
        sh.uniform_float("color", col)
        batch_for_shader(sh, "TRI_FAN", {"pos": _disc(x, y, r)}).draw(sh)
        blf.size(0, 12 * scale)
        blf.color(0, 1, 1, 1, 1)
        text = "CoG" if where == "cog" else (q.label if q is not None else "")
        blf.position(0, x + r + 4 * scale, y - 4 * scale, 0)
        blf.draw(0, text)
    if S["msg"]:
        blf.size(0, 13 * scale)
        blf.color(0, *((1.0, 0.45, 0.4, 1.0) if S["bad"] else (0.9, 0.9, 0.9, 1.0)))
        blf.position(0, 14 * scale, 14 * scale, 0)
        blf.draw(0, S["msg"])
    gpu.state.blend_set("NONE")


def hover_event(context, event) -> None:
    from . import hover
    old = S["hover"]
    S["hover"] = None
    if is_view(context) and S["bvh"] is not None:
        ray = hover._region_ray(context, event)
        if ray is not None:
            S["hover"] = look(ray[1], ray[2])
    if (old is None) != (S["hover"] is None) or (old is not None and S["hover"] is not None and old[1] != S["hover"][1]):
        redraw()


def click(context, event) -> bool:
    from . import hover
    ray = hover._region_ray(context, event)
    if ray is None:
        return False
    words = click_ray(ray[1], ray[2])
    say(words, words.startswith("Not"))
    return True


def hole_rays() -> list:
    """[(origin, direction, Ø mm, part)] – a ray into every round face of the model (tests, the tour, the PC check)."""
    out = []
    if S["axes"] is None:
        return out
    pts, tris = S["mesh"]
    for k, (o, d, r) in enumerate(S["axes"]):
        sel = tris[S["tri_axis"] == k]
        if not len(sel):
            continue
        c = pts[sel[len(sel) // 2]].mean(axis=0).astype(float)
        foot = o + d * float((c - o) @ d)
        v = c - foot
        if np.linalg.norm(v) < 1e-6:
            continue
        out.append((foot, v / np.linalg.norm(v), 2000.0 * r, S["parts"][S["axis_part"][k]].name))
    return out


_H: list = []
_KEYS: list = []


@bpy.app.handlers.persistent
def _on_load(_d=None):
    _reset()
    S.update(view=0, laid=False, scene="", msg="")


def register():
    from . import ops_own_gear, ui_own_gear
    for c in ops_own_gear.CLASSES + ui_own_gear.CLASSES:
        if c.__doc__:
            c.__doc__ = " ".join(c.__doc__.split())
        bpy.utils.register_class(c)
    bpy.types.WindowManager.fr_own_gear = bpy.props.PointerProperty(type=ops_own_gear.FROwnGearFields)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if bpy.app.background:
        return
    V = bpy.types.SpaceView3D
    _H.append(V.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(V.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="Window", space_type="EMPTY")
        _KEYS.append((km, km.keymap_items.new("frowngear.hover", "MOUSEMOVE", "ANY", head=True)))
        _KEYS.append((km, km.keymap_items.new("frowngear.undo", "Z", "PRESS", ctrl=True, head=True)))
        km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
        for value in ("PRESS", "DOUBLE_CLICK"):
            _KEYS.append((km, km.keymap_items.new("frowngear.pick", "LEFTMOUSE", value, head=True)))


def unregister():
    from . import ops_own_gear, ui_own_gear
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    try:
        del bpy.types.WindowManager.fr_own_gear
    except AttributeError:
        pass
    for c in reversed(ops_own_gear.CLASSES + ui_own_gear.CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
    _SH.clear()
