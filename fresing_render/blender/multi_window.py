"""PREP 0611 PROTOTYPE (branch prep/0611-multi-crane-window, never merged): the "Multi-crane lift…" window.

Study 0573 picks 2, 4, 6, 7 on 0610's lift (``lifting_multi``). One window of the app's own (screen mark ``MARK``,
made like the Make lifting gear window, ``ops_setup.open_window``) laid out in timer steps into three areas:

* **the page** (left, top) – the toolbar region of a 3D view (``FRESING_PT_multi_page``): the lift, each crane's
  lift points, the load's way (a recipe or poses by hand), the limits + who, Propose / Check, the events;
* **the lift's view** (right, top) – a 3D view of the project, framed on the cranes and the load; the **pose
  handle** (an empty, tagged with the lift's uid) is moved with Blender's own gizmo, the load is drawn as a ghost at
  it (one batch, POST_VIEW) – "Add pose" keeps where it stands;
* **the strip** (bottom) – an empty Text editor (0572c's way: its WINDOW region is a canvas, its "Text" keymap takes
  our press first): the ruler with the events as chips, each crane's share over the whole slider (played solid, plan
  dashed – from the lift's table, never worked out while drawing), the hand-over band shaded, "Now" (drag it = the
  lift's master slider), and one lane per crane with its phases' bars (the master's child rows).

The draft of the load's way (recipe, its numbers, the poses) is kept on the lift item (prototype: an ID property
``fr_draft`` – the build makes it a saved choice field) and copied to ``it.poses`` by Propose.
"""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting_multi as MM
from . import lifting, lifting_multi as ML
from . import lifting_multi_table as T

MARK = "fr_multi"
PLACE = "multi"
TITLE = "Multi-crane lift"
SIZE = (1600, 960)                # px at UI scale 1 (fits 1920 x 1080 with its title bar and the taskbar)
PAGE_W = 470                      # the page's width
STRIP_PX = 250                    # the strip's height
STRIP_TYPE = "TEXT_EDITOR"
GHOST = "FR multi pose "          # + the lift's name: the pose handle
DRAFT = "fr_draft"                # prototype: the draft on the item (the build: a StringProperty, kind choice)
VIEW_TURN = (1.15, 0.0, 0.75)

# strip sizes (px at UI scale 1)
RULER_H, CURVE_H, LANE_H, HINT_H, GUTTER, PAD = 24, 112, 18, 18, 190, 10
CRANE_COLOURS = ((0.95, 0.62, 0.20, 1.0), (0.30, 0.65, 0.95, 1.0), (0.55, 0.85, 0.40, 1.0))
EVENT_COLOUR = (0.98, 0.55, 0.15, 1.0)

W = {"lift": "", "laid": False, "framed": False, "t_open": 0.0, "layout_s": None, "tries": 0, "view": 0,
     "draw_ms": [], "drag": None, "said": "", "hover_x": None, "ghost_tris": None, "ghost_key": None,
     "exact": None, "exact_at": None}


# --------------------------------------------------------------------------------------------------------------------
# the lift the window shows

def the_lift(scene=None):
    scene = scene if scene is not None else bpy.context.scene
    it = ML.find(scene, W["lift"]) if W["lift"] else None
    if it is None and len(ML.lifts(scene)):
        L = ML.lifts(scene)
        it = L[min(max(lifting.plan(scene).multi_index, 0), len(L) - 1)]
    return it


def master(scene, it):
    return ML.master_of(scene, it) if it is not None else None


# --------------------------------------------------------------------------------------------------------------------
# the draft: recipe + numbers + poses (the user's work before Propose)

RECIPES = (("UPEND", "Upend with a tailing crane"), ("TANDEM", "Tandem: lift, travel, set down"),
           ("HAND", "Poses by hand"))


def draft(it) -> dict:
    try:
        d = json.loads(it.get(DRAFT, "") or "{}")
    except (TypeError, ValueError):
        d = {}
    d.setdefault("recipe", "TANDEM")
    d.setdefault("args", {})
    d.setdefault("poses", [])
    return d


def set_draft(it, d: dict) -> None:
    it[DRAFT] = json.dumps(d)


def draft_poses(it) -> list:
    d = draft(it)
    return MM.plan_from_data(d["poses"]) if d["poses"] else []


def use_recipe(scene, it, recipe: str, **args) -> list:
    """Fill the draft's poses from a recipe (0609's ``upend_poses`` / ``tandem_poses``); the user may touch them up."""
    lift = ML.core_lift(scene, it, with_motions=False)
    if recipe == "UPEND":
        cr = [r.crane for r in it.cranes]
        main = args.get("main") or cr[0]
        tail = args.get("tail") or next(c for c in cr if c != main)
        poses = MM.upend_poses(lift, main, tail, move=float(args.get("move", 0.0)),
                               lift_off=float(args.get("lift_off", 0.5)), set_down=float(args.get("set_down", 0.0)))
    elif recipe == "TANDEM":
        poses = MM.tandem_poses(lift, lift_by=float(args.get("lift_by", 1.0)),
                                travel=(float(args.get("dx", 0.0)), float(args.get("dy", 0.0))),
                                turn_deg=float(args.get("turn", 0.0)), set_down=args.get("set_down"))
    else:
        raise MM.LiftError("Pick a recipe, or add poses by hand.")
    d = draft(it)
    d.update(recipe=recipe, args={k: v for k, v in args.items() if v is not None}, poses=MM.plan_to_data(poses))
    set_draft(it, d)
    return poses


def shown_poses(it) -> list:
    """The draft's poses the page lists (a recipe's curve was written out as via poses: they are not listed)."""
    return [(i, p) for i, p in enumerate(draft_poses(it)) if not p.via]


def propose(scene, it):
    """Propose from the draft (0610's ``propose``); the draft's poses become the lift's poses."""
    poses = draft_poses(it)
    if not poses:
        raise MM.LiftError("The load has no way yet: use a recipe or add a pose.")
    pr = ML.propose(scene, it, poses)
    W["exact"] = None
    return pr


# --------------------------------------------------------------------------------------------------------------------
# the pose handle: an empty moved with Blender's gizmo; the load drawn as a ghost at it

def _rest_cog(scene, it) -> np.ndarray:
    return np.asarray(ML.core_load(scene, it).cog, float)


def ghost(scene, it, make: bool = True):
    ob = next((o for o in T.tagged(it) if o.name.startswith(GHOST)), None)
    if ob is None and make:
        ob = bpy.data.objects.new(GHOST + it.name, None)
        ob.empty_display_type = "ARROWS"
        ob.empty_display_size = 1.0
        ob.hide_render = True
        ob[T.TAG] = it.uid
        scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(Vector(_rest_cog(scene, it).tolist()))
    return ob


def ghost_pose(scene, it) -> np.ndarray:
    """4 x 4: the load at rest -> where the handle stands (the handle sits on the CoG at rest)."""
    ob = ghost(scene, it)
    G0 = np.eye(4)
    G0[:3, 3] = _rest_cog(scene, it)
    return np.array(ob.matrix_world) @ np.linalg.inv(G0)


def ghost_to(scene, it, pose: np.ndarray) -> None:
    ob = ghost(scene, it)
    G0 = np.eye(4)
    G0[:3, 3] = _rest_cog(scene, it)
    ob.matrix_world = Matrix((np.asarray(pose, float) @ G0).tolist())


def add_pose(scene, it, name: str = "", span: float = 25.0, release=()) -> int:
    """Keep where the handle stands as the next pose of the draft (the recipe becomes "by hand")."""
    d = draft(it)
    poses = draft_poses(it)
    poses.append(MM.Pose(name or f"Pose {len([p for p in poses if not p.via]) + 1}", ghost_pose(scene, it), span,
                         release=tuple(release)))
    d.update(recipe="HAND", poses=MM.plan_to_data(poses))
    set_draft(it, d)
    return len(poses) - 1


def set_pose(scene, it, i: int) -> None:
    d = draft(it)
    poses = draft_poses(it)
    poses[i].matrix = ghost_pose(scene, it)
    d.update(recipe="HAND", poses=MM.plan_to_data(poses))
    set_draft(it, d)


def go_pose(scene, it, i: int) -> None:
    p = draft_poses(it)[i]
    if p.matrix is not None:
        ghost_to(scene, it, np.asarray(p.matrix, float))


def pose_words(p) -> str:
    """A pose in numbers: lift, move in plan, turn, tilt – what the matrix does to the CoG."""
    if p.matrix is None:
        return "stays" + (f" · {', '.join(p.release)} let go" if p.release else "")
    M = np.asarray(p.matrix, float)
    R = M[:3, :3]
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(R[2, 2])))))
    yaw = math.degrees(math.atan2(float(R[1, 0]), float(R[0, 0])))
    t = M[:3, 3]
    return f"up {t[2]:+.2f} m · plan {math.hypot(t[0], t[1]):.2f} m · turn {yaw:+.0f}° · tilt {tilt:.0f}°"


def _ghost_tris(scene, it) -> np.ndarray | None:
    """The load's triangles at rest (world, m), n x 3 x 3 – read once per load (its parts' evaluated meshes)."""
    from . import lifting_rig as RG
    load = ML._load(scene, it)
    if load is None:
        return None
    key = (it.uid, it.load, len(load.parts) if hasattr(load, "parts") else 0)
    if W["ghost_key"] == key and W["ghost_tris"] is not None:
        return W["ghost_tris"]
    out = []
    dg = bpy.context.evaluated_depsgraph_get()
    for top in RG.top_objects(load):
        for o in [top] + [x for x in top.children_recursive]:
            if o.type != "MESH":
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            try:
                me.calc_loop_triangles()
                n = len(me.loop_triangles)
                if not n:
                    continue
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                tri = np.empty(n * 3, np.int32)
                me.loop_triangles.foreach_get("vertices", tri)
                M = np.array(ML._rest_world(o), float)
                P = co @ M[:3, :3].T + M[:3, 3]
                out.append(P[tri.reshape(-1, 3)])
            finally:
                ev.to_mesh_clear()
    W["ghost_tris"] = np.concatenate(out) if out else None
    W["ghost_key"] = key
    return W["ghost_tris"]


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
    """{'page', 'view', 'strip'} areas (None while the window is laid out)."""
    out = {"page": None, "view": None, "strip": None}
    if win is None:
        return out
    areas = list(win.screen.areas)
    out["strip"] = next((a for a in areas if a.type == STRIP_TYPE), None)
    views = [a for a in areas if a.type == "VIEW_3D"]
    if len(views) == 2:
        out["page"] = min(views, key=lambda a: a.x)
        out["view"] = max(views, key=lambda a: a.x)
    return out


def is_page(context) -> bool:
    win = window_of(context)
    a = parts(win)["page"] if win is not None else None
    area = getattr(context, "area", None)
    return a is not None and area is not None and a.as_pointer() == area.as_pointer()


def is_view(context) -> bool:
    area = getattr(context, "area", None)
    try:
        return area is not None and bool(W["view"]) and area.as_pointer() == W["view"] and \
            window_of(context) is not None
    except ReferenceError:
        return False


def is_strip(context) -> bool:
    area = getattr(context, "area", None)
    return area is not None and area.type == STRIP_TYPE and window_of(context) is not None


def redraw() -> None:
    win = window()
    if win is not None:
        for a in win.screen.areas:
            a.tag_redraw()


def open_window(context, it=None) -> str:
    from . import ops_make, ops_setup, own_gear_view
    if it is not None:
        W["lift"] = it.name
    there = window()
    if there is not None:
        from .. import winplace
        winplace.raise_window(there, PLACE)
        return ""
    if bpy.app.background:
        return "The Multi-crane lift window opens only in the app's own window, not in a background run"
    if ops_setup.busy():
        return "A window is opening: a moment, then press again"
    win, area, _region = ops_setup.main_view(context)
    if area is None:
        return "The Multi-crane lift window needs a 3D view in the main window"
    W.update(laid=False, layout_s=None, t_open=time.perf_counter(), tries=0, view=0, framed=False)
    size = own_gear_view.fit_size(ops_make.kept_size(PLACE) or SIZE, bpy.context.preferences.system.ui_scale or 1.0,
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
    W["tries"] += 1
    try:
        done = layout_step()
    except (ReferenceError, RuntimeError, AttributeError) as exc:
        print("Fresing Render: the Multi-crane lift window was not laid out:", exc)
        return None
    if done:
        W["laid"] = True
        W["layout_s"] = time.perf_counter() - W["t_open"]
        return None
    return 0.1 if W["tries"] < 150 else None


def _split(win, area, direction, factor):
    with bpy.context.temp_override(window=win, screen=win.screen, area=area):
        bpy.ops.screen.area_split(direction=direction, factor=max(0.05, min(0.95, factor)))


def layout_step() -> bool:
    """One step: the strip off the bottom (an empty Text editor), the page off the top's left, the page fitted into
    its toolbar region, the view dressed and framed."""
    from . import editors, ui_left
    win = window()
    if win is None:
        return True
    if not editors.settled():
        return False
    sc = bpy.context.preferences.system.ui_scale or 1.0
    areas = list(win.screen.areas)
    if len(areas) == 1:
        a = areas[0]
        if a.height < 400 or a.width < 600:
            return False
        _split(win, a, "HORIZONTAL", STRIP_PX * sc / a.height)
        return False
    if len(areas) == 2:
        low = min(areas, key=lambda x: x.y)
        if low.type != STRIP_TYPE:
            low.type = STRIP_TYPE
            sp = low.spaces.active
            if getattr(sp, "show_region_header", False):
                sp.show_region_header = False
            return False
        top = max(areas, key=lambda x: x.y)
        _split(win, top, "VERTICAL", PAGE_W * sc / max(1, top.width))
        return False
    p = parts(win)
    page, view, strip = p["page"], p["view"], p["strip"]
    if page is None or view is None or strip is None:
        return False
    sp = strip.spaces.active
    for name in ("show_region_header", "show_region_ui", "show_region_footer", "show_line_numbers",
                 "show_syntax_highlight", "show_word_wrap"):
        if getattr(sp, name, False):
            setattr(sp, name, False)
    W["view"] = view.as_pointer()
    dress_view(view)
    ok = True
    sp = page.spaces.active
    if not sp.show_region_toolbar:
        sp.show_region_toolbar = True
        ok = False
    for name in ("show_region_ui", "show_region_header", "show_region_tool_header"):
        if getattr(sp, name, False):
            setattr(sp, name, False)
    tools = next((r for r in page.regions if r.type == "TOOLS"), None)
    if tools is None or tools.width <= 1:
        ok = False
    elif abs(tools.width - (page.width - 4)) > 6:
        ui_left.fit_width(page, page.width - 4)
        ok = False
    if ok and not W["framed"]:
        frame()
    return ok


def dress_view(view) -> None:
    """The lift's view: the project as it is, no header / toolbar / side panel; Blender's gizmo on (the pose handle
    is moved with it), floor and axes off."""
    sp = view.spaces.active
    for name, value in (("show_region_toolbar", False), ("show_region_ui", False), ("show_region_header", False),
                        ("show_region_tool_header", False), ("show_gizmo", True)):
        if getattr(sp, name, value) != value:
            setattr(sp, name, value)
    for name in ("show_gizmo_object_translate", "show_gizmo_object_rotate"):
        if not getattr(sp, name, True):
            setattr(sp, name, True)
    ov = sp.overlay
    if not ov.show_overlays:
        ov.show_overlays = True
    for name in ("show_floor", "show_axis_x", "show_axis_y", "show_cursor", "show_text", "show_stats"):
        if getattr(ov, name, False):
            setattr(ov, name, False)


def frame() -> None:
    """The view looks at the cranes and the load from the side."""
    from mathutils import Euler
    win = window()
    view = parts(win)["view"] if win is not None else None
    scene = bpy.context.scene
    it = the_lift(scene)
    if view is None or it is None:
        return
    pts = []
    for r in it.cranes:
        c = ML._crane(scene, r.crane)
        if c is not None and c.root is not None:
            pts.append(np.array(c.root.matrix_world.translation))
    try:
        P = ML._rest_box(ML._load(scene, it))
        pts += list(P)
    except Exception:  # noqa: BLE001
        pass
    if not pts:
        return
    P = np.array(pts)
    lo, hi = P.min(axis=0), P.max(axis=0)
    rv = view.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(VIEW_TURN).to_quaternion()
    rv.view_location = Vector(((lo + hi) / 2 + np.array([0, 0, 6.0])).tolist())
    rv.view_distance = max(5.0, float(np.linalg.norm(hi - lo)) * 1.4 + 20.0)
    W["framed"] = True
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
    W.update(view=0, laid=False, framed=False)


# --------------------------------------------------------------------------------------------------------------------
# the strip: geometry (no Blender drawing – tests use it)

class Strip:
    """Where things are in the strip's region (px)."""

    def __init__(self, width: float, height: float, scale: float, cranes: list):
        s = scale
        self.s = s
        self.w, self.h = float(width), float(height)
        self.x0, self.x1 = GUTTER * s, self.w - PAD * s
        self.ruler = (self.h - RULER_H * s, self.h)
        self.curve = (self.ruler[0] - CURVE_H * s, self.ruler[0] - 4 * s)
        self.lanes = {}
        y = self.curve[0] - 4 * s
        for k in cranes:
            self.lanes[k] = (y - LANE_H * s, y - 2 * s)
            y -= LANE_H * s
        self.hint = (0.0, HINT_H * s)

    def x_of(self, pct: float) -> float:
        return self.x0 + (self.x1 - self.x0) * min(max(pct, 0.0), 100.0) / 100.0

    def pct_of(self, x: float) -> float:
        return min(max((x - self.x0) / max(1.0, self.x1 - self.x0) * 100.0, 0.0), 100.0)

    def y_of(self, frac: float) -> float:
        a, b = self.curve
        return a + (b - a) * min(max(frac, 0.0), 1.05) / 1.05

    def hit(self, x: float, y: float) -> str | None:
        if x < self.x0 - 6 * self.s or x > self.x1 + 6 * self.s:
            return None
        if self.ruler[0] <= y <= self.ruler[1]:
            return "ruler"
        if self.curve[0] <= y <= self.curve[1]:
            return "curve"
        for k, (a, b) in self.lanes.items():
            if a <= y <= b:
                return "lane:" + k
        return None


def events_of(it) -> list:
    """[(at %, name)] of the last Check under the user's names."""
    try:
        found = json.loads(it.found or "{}")
    except (TypeError, ValueError):
        return []
    names = {e.event: e.name for e in it.events}
    return [(float(e["at"]), names.get(e.get("id", ""), e["name"])) for e in found.get("events", [])]


def bands_of(it) -> list:
    try:
        return [(float(b[0]), float(b[1])) for b in json.loads(it.found or "{}").get("bands", [])]
    except (TypeError, ValueError):
        return []


def curve_points(strip: Strip, xs, ys, total: float) -> list:
    """Screen points of a share curve (kg -> share of the load)."""
    return [(strip.x_of(float(x)), strip.y_of(float(y) / total)) for x, y in zip(xs, ys) if not math.isnan(float(y))]


def dashed(points: list, dash: float = 6.0, gap: float = 4.0) -> list:
    """Segments of a dashed polyline."""
    out, on, left = [], True, dash
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        L = math.hypot(bx - ax, by - ay)
        t = 0.0
        while L > 1e-9 and t < L:
            step = min(left, L - t)
            if on:
                u0, u1 = t / L, (t + step) / L
                out.append(((ax + (bx - ax) * u0, ay + (by - ay) * u0), (ax + (bx - ax) * u1, ay + (by - ay) * u1)))
            t += step
            left -= step
            if left <= 1e-9:
                on = not on
                left = dash if on else gap
    return out


# --------------------------------------------------------------------------------------------------------------------
# drawing

_SH: dict = {}
_H: list = []


def _shader(name):
    import gpu
    if name not in _SH:
        _SH[name] = gpu.shader.from_builtin(name)
    return _SH[name]


def _boxes(boxes) -> None:
    if not boxes:
        return
    from gpu_extras.batch import batch_for_shader
    sh = _shader("FLAT_COLOR")
    pos, col, idx = [], [], []
    for (x0, y0, x1, y1), c in boxes:
        n = len(pos)
        pos += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        col += [c] * 4
        idx += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    batch_for_shader(sh, "TRIS", {"pos": pos, "color": col}, indices=idx).draw(sh)


def _segs(segs, colour, width: float = 1.0) -> None:
    if not segs:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = _shader("POLYLINE_UNIFORM_COLOR")
    batch = batch_for_shader(sh, "LINES", {"pos": [p for s in segs for p in s]})
    sh.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
    sh.uniform_float("lineWidth", width)
    sh.uniform_float("color", colour)
    batch.draw(sh)


def _text(x, y, text, size, colour=(0.9, 0.9, 0.9, 1.0)) -> None:
    import blf
    blf.size(0, size)
    blf.color(0, *colour)
    blf.position(0, x, y, 0)
    blf.draw(0, text)


def draw_strip() -> None:
    ctx = bpy.context
    if not is_strip(ctx):
        return
    t0 = time.perf_counter()
    try:
        _draw_strip(ctx.region, ctx.scene)
    except Exception as exc:  # noqa: BLE001 - a drawing never stops the window
        print("Fresing Render: multi-crane strip:", exc)
    ms = W["draw_ms"]
    ms.append((time.perf_counter() - t0) * 1000.0)
    del ms[:-50]


def _draw_strip(region, scene) -> None:
    import gpu
    sc = bpy.context.preferences.system.ui_scale or 1.0
    gpu.state.blend_set("ALPHA")
    it = the_lift(scene)
    m = master(scene, it)
    if it is None or m is None:
        _text(PAD * sc, region.height / 2, "Propose the lift above: its slider and each crane's share show here.",
              13 * sc)
        return
    cranes = [r.crane for r in it.cranes]
    st = Strip(region.width, region.height, sc, cranes)
    got = T.curves(it)
    boxes, lines = [], []
    boxes.append(((0, st.ruler[0], region.width, st.ruler[1]), (0.0, 0.0, 0.0, 0.25)))
    boxes.append(((st.x0, st.curve[0], st.x1, st.curve[1]), (1.0, 1.0, 1.0, 0.03)))
    for a, b in bands_of(it):                                         # pick 7: the hand-over band
        boxes.append(((st.x_of(a), st.curve[0], st.x_of(b), st.curve[1]), (0.95, 0.45, 0.15, 0.18)))
    for q in (0, 25, 50, 75, 100):
        x = st.x_of(q)
        lines.append(((x, st.hint[1]), (x, st.ruler[0])))
    for k, (a, b) in st.lanes.items():                                 # each crane's phases (the master's child rows)
        col = CRANE_COLOURS[cranes.index(k) % 3]
        for r in m.rows:
            if r.kind != "LEAD" or not r.child.startswith(k + " · "):
                continue
            boxes.append(((st.x_of(r.start), a, st.x_of(r.end), b), (col[0], col[1], col[2], 0.55)))
    _boxes(boxes)
    _segs(lines, (1.0, 1.0, 1.0, 0.12))
    for i, k in enumerate(cranes):
        a, b = st.lanes[k]
        _text(PAD * sc, a + 4 * sc, k, 11 * sc, CRANE_COLOURS[i % 3])
        for r in m.rows:
            if r.kind == "LEAD" and r.child.startswith(k + " · ") and st.x_of(r.end) - st.x_of(r.start) > 60 * sc:
                _text(st.x_of(r.start) + 4 * sc, a + 4 * sc, r.child.split(" · ", 1)[1], 10 * sc)
    total = 1.0
    if got is not None:
        xs, per = got
        total = max(1.0, max(float(np.nansum([per[k][j, 0] for k in per])) for j in range(len(xs))))
        for i, k in enumerate(cranes):
            if k not in per:
                continue
            col = CRANE_COLOURS[i % 3]
            pts = curve_points(st, xs, per[k][:, 0], total)
            _segs(list(zip(pts, pts[1:])), col, 2.0)                    # played: solid
            plan = curve_points(st, xs, per[k][:, 4], total)
            _segs(dashed(plan), (col[0], col[1], col[2], 0.8), 1.4)     # plan: dashed
    else:
        _text(st.x0 + 8 * sc, st.curve[0] + 40 * sc, "Working out the lift…", 12 * sc)
    chips = []                                                          # pick 6: the events as chips
    for at, name in events_of(it):
        x = st.x_of(at)
        chips.append(((x - 2 * sc, st.ruler[0], x + 2 * sc, st.ruler[1]), EVENT_COLOUR))
        lines.append(((x, st.curve[0]), (x, st.curve[1])))
    _boxes(chips)
    for at, name in events_of(it):
        _text(st.x_of(at) + 4 * sc, st.ruler[0] + 7 * sc, name, 10 * sc, EVENT_COLOUR)
    for q in (0, 50, 100):
        _text(min(st.x_of(q) + 3 * sc, region.width - 34 * sc), st.ruler[0] + 7 * sc if not events_of(it) else
              st.hint[1] + 2 * sc, f"{q} %", 10 * sc, (0.7, 0.7, 0.7, 1.0))
    now = float(m.position)
    x = st.x_of(now)
    _segs([((x, st.hint[1]), (x, st.ruler[1]))], (0.95, 0.30, 0.25, 0.95), 2.0)
    rows = T.readout(scene, it, now)                                    # the gutter: each crane at Now
    y = st.curve[1] - 14 * sc
    _text(PAD * sc, y, f"Now {now:.0f} %", 12 * sc)
    for i, (k, kg, use, deg, status) in enumerate(rows):
        y -= 16 * sc
        use_t = "–" if math.isnan(use) else f"{use * 100:.0f} %"
        colour = (0.95, 0.35, 0.3, 1.0) if status == "red" else CRANE_COLOURS[i % 3]
        _text(PAD * sc, y, f"{k}: {kg / 1000:.1f} t · use {use_t} · {deg:.1f}°", 11 * sc, colour)
    said = W["said"] or ("Drag Now to try the lift. Solid: each crane's share as played, dashed: as planned. "
                         "The shaded band: a few cm move tonnes.")
    _text(PAD * sc, 4 * sc, said, 11 * sc, (0.8, 0.8, 0.8, 1.0))


def draw_view() -> None:
    """The ghost of the load at the pose handle (only in the window's view)."""
    ctx = bpy.context
    if not is_view(ctx):
        return
    scene = ctx.scene
    it = the_lift(scene)
    if it is None:
        return
    ob = ghost(scene, it, make=False)
    if ob is None:
        return
    tris = _ghost_tris(scene, it)
    if tris is None:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    G0 = np.eye(4)
    G0[:3, 3] = _rest_cog(scene, it)
    M = np.array(ob.matrix_world) @ np.linalg.inv(G0)
    P = tris.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    sh = _shader("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("LESS_EQUAL")
    sh.uniform_float("color", (0.35, 0.75, 1.0, 0.35))
    batch_for_shader(sh, "TRIS", {"pos": P.astype(np.float32)}).draw(sh)
    gpu.state.depth_test_set("NONE")


# --------------------------------------------------------------------------------------------------------------------
# the master slider from the strip

def set_now(scene, it, pct: float) -> float:
    """Now = the master slider (``lead_motions``' own update: the cranes and the load follow). Returns ms."""
    m = master(scene, it)
    if m is None:
        return 0.0
    t0 = time.perf_counter()
    m.position = float(min(max(pct, 0.0), 100.0))
    return (time.perf_counter() - t0) * 1000.0


def exact_now(scene, it) -> object:
    """Pick 4: the 3-D hang at rest (the mouse stopped) – shown beside the played share."""
    m = master(scene, it)
    if m is None:
        return None
    W["exact"] = ML.moment(scene, it, float(m.position))
    W["exact_at"] = float(m.position)
    return W["exact"]


class FRESING_OT_multi_strip_press(bpy.types.Operator):
    """Drag Now along the lift's slider: the cranes and the load follow; release to see the exact numbers"""

    bl_idname = "fresing.multi_strip_press"
    bl_label = "Multi-crane lift strip"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return is_strip(context)

    def _pct(self, context, event):
        sc = context.preferences.system.ui_scale or 1.0
        it = the_lift(context.scene)
        st = Strip(context.region.width, context.region.height, sc, [r.crane for r in it.cranes])
        return st, st.pct_of(event.mouse_region_x)

    def invoke(self, context, event):
        it = the_lift(context.scene)
        if it is None or master(context.scene, it) is None:
            return {"PASS_THROUGH"}
        st, pct = self._pct(context, event)
        part = st.hit(event.mouse_region_x, event.mouse_region_y)
        if part is None:
            return {"PASS_THROUGH"}
        if part == "ruler":                                            # an event chip: go there
            ev = events_of(it)
            near = min(ev, key=lambda e: abs(st.x_of(e[0]) - event.mouse_region_x), default=None)
            if near is not None and abs(st.x_of(near[0]) - event.mouse_region_x) < 8 * st.s:
                pct = near[0]
        self.start = float(master(context.scene, it).position)
        W["drag"] = []
        W["drag"].append(set_now(context.scene, it, pct))
        context.area.tag_redraw()
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        it = the_lift(context.scene)
        if event.type == "MOUSEMOVE":
            _st, pct = self._pct(context, event)
            W["drag"].append(set_now(context.scene, it, round(pct)))
            redraw()
            return {"RUNNING_MODAL"}
        if event.type == "ESC":
            set_now(context.scene, it, self.start)
            redraw()
            return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            try:
                exact_now(context.scene, it)
            except Exception as exc:  # noqa: BLE001
                W["said"] = str(exc)
            redraw()
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


_KEYS: list = []


def register():
    from . import ops_multi_window
    bpy.types.WindowManager.fresing_multi_window = bpy.props.PointerProperty(type=ops_multi_window.FRMultiWindowFields)
    if bpy.app.background:
        return
    _H.append(("T", bpy.types.SpaceTextEditor.draw_handler_add(draw_strip, (), "WINDOW", "POST_PIXEL")))
    _H.append(("V", bpy.types.SpaceView3D.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW")))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="Text", space_type="TEXT_EDITOR")
        _KEYS.append((km, km.keymap_items.new("fresing.multi_strip_press", "LEFTMOUSE", "PRESS", head=True)))


def unregister():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        kind, h = _H.pop()
        try:
            (bpy.types.SpaceTextEditor if kind == "T" else bpy.types.SpaceView3D).draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    _SH.clear()
    try:
        del bpy.types.WindowManager.fresing_multi_window
    except AttributeError:
        pass


CLASSES = (FRESING_OT_multi_strip_press,)
