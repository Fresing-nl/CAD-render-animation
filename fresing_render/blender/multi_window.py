"""The "Multi-crane lift…" window (task 0611; study 0573 picks 2, 4, 6, 7) on 0610's lift (``lifting_multi``, ``ML``).

One window of the app's own (screen mark ``MARK``, made like the Make lifting gear window, ``ops_setup.open_window``),
laid out in timer steps (``layout_step``: never a 3D view's setting before it was drawn, CLAUDE.md 8) into three areas:

* **the page** (left, top) – the toolbar region of a 3D view (``ops_multi_window.FRESING_PT_multi_page``): the lift,
  which crane holds which lift point, the load's way (a recipe or poses by hand), the limits + who, Propose / Check,
  the events. Its sections are ``SECTIONS`` – a later task adds one there;
* **the lift's view** (right, top) – a 3D view of the project framed on the cranes and the load; the **pose handle**
  (an Arrows empty tagged with the lift's uid, so 0610's Delete takes it too) is moved with Blender's own gizmo or G /
  R, and the load is drawn as a ghost at it (one batch, POST_VIEW) – "Add pose" keeps where it stands;
* **the strip** (bottom) – an empty Text editor (0572c's way), drawn by ``multi_strip``: each crane's share over the
  whole slider (played solid, planned dashed), the hand-over band, the events as chips, "Now", and one lane per crane
  with its phases' bars, which a drag touches up.

The **draft** – the recipe, its numbers, the poses – is the user's work before Propose: ``FRMultiLift.draft`` (saved,
a choice). Propose works the lift out from it (0610's ``propose``), which then stores the poses it used in
``FRMultiLift.poses``. Nothing the window keeps outside the project (``W``) holds a Blender datablock: names only, looked
up again (undo frees datablocks). The handle is made only by the page's buttons (each one undo step), never by a
drawing or a timer.
"""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .areas import set_regions
from ..core import lifting_multi as MM
from . import lifting, lifting_multi as ML
from . import lifting_multi_table as T

MARK = "fr_multi"
PLACE = "multi"
TITLE = "Multi-crane lift"
SIZE = (1600, 960)                # px at UI scale 1 (``own_gear_view.fit_size`` keeps it inside the screen)
PAGE_W = 470                      # the page's width
STRIP_TYPE = "TEXT_EDITOR"
GHOST = "FR multi pose "          # + the lift's name: the pose handle
VIEW_TURN = (1.15, 0.0, 0.75)
MAX_CRANES = 3                    # the strip's colours and 0609's hang take three; a fourth is refused in words

# the page's sections in order (key, title, icon) – ``ops_multi_window`` draws each by its key; a later task (0744's
# split) adds its own here
SECTIONS = [("lift", "Lift", "CON_TRACKTO"), ("hooks", "Hooks: which crane holds which lift point", "EMPTY_SINGLE_ARROW"),
            ("way", "The load's way", "CURVE_PATH"), ("limits", "Limits (entered by you, never by the app)",
                                                         "CHECKMARK"),
            ("go", "", "PLAY"), ("events", "Events", "MARKER_HLT")]

RECIPES = (("UPEND", "Upend with a tailing crane", "The main crane lifts the load's top end, the tailing crane holds its "
                                                  "foot until it hangs upright, then lets go"),
           ("TANDEM", "Tandem: lift, travel, set down", "Both cranes lift the load level, it travels and comes down"),
           ("HAND", "Poses by hand", "Move the pose handle in the lift's view, then Add pose: each pose is where the load "
                                     "is at the end of a phase"))

W = {"lift": "", "load": "", "laid": False, "framed": False, "t_open": 0.0, "layout_s": None, "tries": 0, "view": 0,
     "said": "", "said_bad": False, "ghost_tris": None, "ghost_key": None, "exact": None, "exact_at": None,
     "page_ms": [], "view_ms": []}


# --------------------------------------------------------------------------------------------------------------------
# the lift the window shows

def the_lift(scene=None):
    """The lift the window shows: the one it was opened on (by name), else the load's (opened from the gear window),
    else the plan's active one; None when there is none yet."""
    scene = scene if scene is not None else bpy.context.scene
    L = ML.lifts(scene)
    it = ML.find(scene, W["lift"]) if W["lift"] else None
    if it is None and W["load"]:
        it = ML.of_load(scene, W["load"])
    if it is None and not W["load"] and len(L):
        it = L[min(max(lifting.plan(scene).multi_index, 0), len(L) - 1)]
    return it


def show(it) -> None:
    """The window shows this lift from now on."""
    W["lift"] = it.name if it is not None else ""
    W["load"] = it.load if it is not None else W["load"]
    W.update(exact=None, ghost_tris=None, ghost_key=None)


def master(scene, it):
    return ML.master_of(scene, it) if it is not None else None


def say(text: str, bad: bool = False) -> None:
    """The window's message line (the page's foot, the strip's hint line)."""
    W["said"], W["said_bad"] = text or "", bool(text) and bad
    redraw()


# --------------------------------------------------------------------------------------------------------------------
# the draft: recipe + numbers + poses (the user's work before Propose)

def draft(it) -> dict:
    try:
        d = json.loads(it.draft or "{}")
    except (TypeError, ValueError):
        d = {}
    if not isinstance(d, dict):
        d = {}
    for k, kind, empty in (("recipe", str, "TANDEM"), ("args", dict, None), ("poses", list, None)):
        if not isinstance(d.get(k), kind):           # a damaged draft: read what is right, never raise
            d[k] = empty if empty is not None else kind()
    return d


def set_draft(it, d: dict) -> None:
    text = json.dumps(d, default=float)
    if it.draft != text:
        it.draft = text


def draft_poses(it) -> list:
    try:
        return MM.plan_from_data(draft(it)["poses"])
    except (TypeError, ValueError, KeyError, AttributeError):
        return []


def use_recipe(scene, it, recipe: str, **args) -> list:
    """Fill the draft's poses from a recipe (0609's ``upend_poses`` / ``tandem_poses``) on the lift's own load and
    holds; the user may touch them up. Raises ``MM.LiftError`` in words."""
    lift = ML.core_lift(scene, it, with_motions=False)
    cranes = [r.crane for r in it.cranes]
    if recipe == "UPEND":
        if len(cranes) < 2:
            raise MM.LiftError("Upending needs two cranes: a main crane and a tailing crane.")
        main = args.get("main") or cranes[0]
        tail = args.get("tail") or next(c for c in cranes if c != main)
        if main not in cranes or tail not in cranes or main == tail:
            raise MM.LiftError("Pick the main crane and the tailing crane among the lift's cranes (two different).")
        args.update(main=main, tail=tail)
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
    """[(index in the draft, pose)] the page lists – a recipe's curve was written out as via poses: not listed."""
    return [(i, p) for i, p in enumerate(draft_poses(it)) if not p.via]


def others_on(scene, it) -> list:
    """[(crane, the other lift's name)] for each crane of ``it`` that is in another lift too (finding 6: two lifts on one
    crane share its joints – Propose on one rewrites the other's motions)."""
    mine = {r.crane for r in it.cranes}
    out = []
    for x in ML.lifts(scene):
        if x.uid == it.uid:
            continue
        for r in x.cranes:
            if r.crane in mine:
                out.append((r.crane, x.name))
    return out


def shared_words(scene, it) -> str:
    o = others_on(scene, it)
    if not o:
        return ""
    crane, other = o[0]
    return (f"{crane} is also in the lift “{other}”: one crane can be in one lift at a time – place another crane, or "
            f"delete “{other}”.")


def propose(scene, it):
    """Propose from the draft (0610's ``propose``); the draft's poses become the lift's poses. ``MM.LiftError`` in
    words: no way yet, a crane in another lift, a crane gone, or 0609's own refusal."""
    why = shared_words(scene, it)
    if why:
        raise MM.LiftError(why)
    gone = [r.crane for r in it.cranes if ML._crane(scene, r.crane) is None]
    if gone:
        raise MM.LiftError(ML.gone_words(gone[0]))
    if ML._load(scene, it) is None:
        raise MM.LiftError(f"The load “{it.load}” is no longer in the lifting plan: delete the lift.")
    poses = draft_poses(it)
    if not any(not p.via for p in poses):
        raise MM.LiftError("The load has no way yet: use a recipe or add a pose.")
    if any(not h.crane for h in it.holds) or not len(it.holds):
        raise MM.LiftError("Hook the load first: each lift point needs a crane (Nearest crane does it for you).")
    pr = ML.propose(scene, it, poses)
    W["exact"] = None
    return pr


# --------------------------------------------------------------------------------------------------------------------
# the pose handle: an empty moved with Blender's gizmo; the load drawn as a ghost at it

def _rest_cog(scene, it) -> np.ndarray:
    return np.asarray(ML.core_load(scene, it).cog, float)


def ghost(scene, it, make: bool = True):
    """The lift's pose handle (by name – never a pass over every object: it is asked at every view draw). ``make``:
    one is made where there is none, standing on the load's CoG at rest (only from a button: one undo step)."""
    ob = bpy.data.objects.get(_HANDLES.get(it.uid) or GHOST + it.name)
    if ob is not None and ob.get(T.TAG) != it.uid:
        ob = None
    if ob is None and (make or time.monotonic() - _HANDLES.get("_looked", 0.0) > 2.0):
        _HANDLES["_looked"] = time.monotonic()       # renamed lift / renamed handle: one look at most every 2 s
        ob = next((o for o in bpy.data.objects if o.name.startswith(GHOST) and o.get(T.TAG) == it.uid), None)
    if ob is None and make:
        ob = bpy.data.objects.new(GHOST + it.name, None)
        ob.empty_display_type = "ARROWS"
        ob.empty_display_size = 1.5
        ob.hide_render = True
        ob[T.TAG] = it.uid
        ob["fr_no_clash"] = True
        scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(Vector(_rest_cog(scene, it).tolist()))
    if ob is not None:
        _HANDLES[it.uid] = ob.name
    return ob


_HANDLES: dict = {}                    # lift uid -> its handle's name (names only: undo frees datablocks)


def remove_ghost(scene, it) -> bool:
    obs = [o for o in bpy.data.objects if o.name.startswith(GHOST) and o.get(T.TAG) == it.uid]
    for ob in obs:                                    # every handle of this lift, whatever it is called now
        bpy.data.objects.remove(ob, do_unlink=True)
    _HANDLES.pop(it.uid, None)
    return bool(obs)


def _G0(scene, it) -> np.ndarray:
    G0 = np.eye(4)
    G0[:3, 3] = _rest_cog(scene, it)
    return G0


def ghost_pose(scene, it) -> np.ndarray:
    """4 x 4: the load at rest -> where the handle stands (the handle sits on the CoG at rest)."""
    ob = ghost(scene, it)
    return np.array(ob.matrix_world) @ np.linalg.inv(_G0(scene, it))


def ghost_to(scene, it, pose) -> None:
    ob = ghost(scene, it)
    ob.matrix_world = Matrix((np.asarray(pose, float) @ _G0(scene, it)).tolist())


def add_pose(scene, it, name: str = "", span: float = 25.0, release=()) -> int:
    """Keep where the handle stands as the next pose of the draft (the recipe becomes "by hand"). Its index."""
    d = draft(it)
    poses = draft_poses(it)
    n = len([p for p in poses if not p.via]) + 1
    poses.append(MM.Pose(name or f"Pose {n}", ghost_pose(scene, it), span, release=tuple(release)))
    d.update(recipe="HAND", poses=MM.plan_to_data(poses))
    set_draft(it, d)
    return len(poses) - 1


def _poses_with(it, fn) -> None:
    d = draft(it)
    poses = draft_poses(it)
    fn(poses)
    d.update(recipe="HAND", poses=MM.plan_to_data(poses))
    set_draft(it, d)


def set_pose(scene, it, i: int) -> None:
    M = ghost_pose(scene, it)

    def fn(poses):
        poses[i].matrix = M
    _poses_with(it, fn)


def remove_pose(it, i: int) -> None:
    """Take a pose out – with the via poses that lead to it (a recipe's curve)."""
    def fn(poses):
        j = i
        while j - 1 >= 0 and poses[j - 1].via:
            j -= 1
        del poses[j:i + 1]
    _poses_with(it, fn)


def go_pose(scene, it, i: int) -> None:
    p = draft_poses(it)[i]
    if p.matrix is not None:
        ghost_to(scene, it, np.asarray(p.matrix, float))


def pose_words(p) -> str:
    """A pose in numbers: what the matrix does to the CoG – lift, move in plan, turn, tilt."""
    if p.matrix is None:
        return "stays" + (f" · {', '.join(p.release)} lets go" if p.release else "")
    M = np.asarray(p.matrix, float)
    R = M[:3, :3]
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(R[2, 2])))))
    yaw = math.degrees(math.atan2(float(R[1, 0]), float(R[0, 0])))
    t = M[:3, 3]
    out = f"up {t[2]:+.2f} m · plan {math.hypot(t[0], t[1]):.2f} m · turn {yaw:+.0f}° · tilt {tilt:.0f}°"
    return out + (f" · {', '.join(p.release)} lets go" if p.release else "")


def _ghost_tris(scene, it):
    """The load's triangles at rest (world, m), n x 3 x 3 – read once per load (its parts' evaluated meshes)."""
    load = ML._load(scene, it)
    if load is None:
        return None
    key = (it.uid, it.load)
    if W["ghost_key"] == key:
        return W["ghost_tris"]
    out = []
    dg = bpy.context.evaluated_depsgraph_get()
    try:
        objs = [o for objs in ML.body_objects(scene, it)[:1] for o in objs]
    except Exception:  # noqa: BLE001 - a load that cannot be read: no ghost
        objs = []
    for o in objs:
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
        if sum(len(x) for x in out) > 200_000:            # a big load: its first parts are enough for a ghost
            break
    tris = np.concatenate(out) if out else None
    W["ghost_tris"] = tris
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
    try:
        areas = list(win.screen.areas)
    except (AttributeError, ReferenceError):
        return out
    out["strip"] = next((a for a in areas if a.type == STRIP_TYPE), None)
    views = [a for a in areas if a.type == "VIEW_3D"]
    if len(views) == 2:
        out["page"] = min(views, key=lambda a: a.x)
        out["view"] = max(views, key=lambda a: a.x)
    return out


def is_page(context) -> bool:
    win = window_of(context)
    if win is None:
        return False
    a = parts(win)["page"]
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
    if bpy.app.background:
        return
    win = window()
    if win is not None:
        try:
            for a in win.screen.areas:
                a.tag_redraw()
        except (AttributeError, ReferenceError):
            pass


def open_window(context, it=None, load: str = "") -> str:
    """Open the window on ``it`` (or on ``load`` when it has no lift yet), or bring it to the front. '' or why not."""
    from . import ops_make, ops_setup, own_gear_view
    if it is not None:
        show(it)
    elif load:
        W.update(lift="", load=load)
    there = window()
    if there is not None:
        from .. import winplace
        winplace.raise_window(there, PLACE)
        W["framed"] = False
        bpy.app.timers.register(_layout_timer, first_interval=0.1)
        redraw()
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
        if not W["laid"]:
            W["layout_s"] = time.perf_counter() - W["t_open"]
        W["laid"] = True
        return None
    return 0.1 if W["tries"] < 150 else None


def _split(win, area, direction, factor):
    from . import areas
    areas.split(win, area, direction, max(0.05, min(0.95, factor)))


def strip_px(n_cranes: int) -> float:
    """The strip's height at UI scale 1 for this many cranes (ruler, chips' second row, curves, lanes, hint)."""
    from . import multi_strip
    return multi_strip.height_for(max(2, n_cranes))


def layout_step() -> bool:
    """One step: the strip off the bottom (an empty Text editor), the page off the top's left, the page fitted into
    its toolbar region, the view dressed and framed. True when done."""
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
        it = the_lift(bpy.context.scene)
        _split(win, a, "HORIZONTAL", strip_px(len(it.cranes) if it is not None else 2) * sc / a.height)
        return False
    if len(areas) == 2:
        low = min(areas, key=lambda x: x.y)
        if low.type != STRIP_TYPE:
            low.type = STRIP_TYPE
            sp = low.spaces.active
            if getattr(sp, "show_region_header", False):
                set_regions(low, show_region_header=False)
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
            set_regions(strip, **{name: False})
    W["view"] = view.as_pointer()
    dress_view(view)
    ok = True
    sp = page.spaces.active
    if not sp.show_region_toolbar:
        set_regions(page, show_region_toolbar=True)
        ok = False
    for name in ("show_region_ui", "show_region_header", "show_region_tool_header"):
        if getattr(sp, name, False):
            set_regions(page, **{name: False})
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
    is moved with it), floor and axes off. Sets only what differs (each set redraws)."""
    sp = view.spaces.active
    for name, value in (("show_region_toolbar", False), ("show_region_ui", False), ("show_region_header", False),
                        ("show_region_tool_header", False), ("show_gizmo", True)):
        if getattr(sp, name, value) != value:
            set_regions(view, **{name: value})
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
    if view is None:
        return
    pts = []
    for r in (it.cranes if it is not None else lifting.plan(scene).cranes):
        c = ML._crane(scene, getattr(r, "crane", None) or getattr(r, "name", ""))
        if c is not None and c.root is not None:
            pts.append(np.array(c.root.matrix_world.translation))
    try:
        load = ML._load(scene, it) if it is not None else lifting.active_load(scene)
        pts += list(ML._rest_box(load))
    except Exception:  # noqa: BLE001 - no load: the cranes alone
        pass
    W["framed"] = True
    if not pts:
        return
    P = np.array(pts)
    lo, hi = P.min(axis=0), P.max(axis=0)
    rv = view.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(VIEW_TURN).to_quaternion()
    rv.view_location = Vector(((lo + hi) / 2 + np.array([0, 0, 6.0])).tolist())
    rv.view_distance = max(5.0, float(np.linalg.norm(hi - lo)) * 1.4 + 20.0)
    view.tag_redraw()


def close() -> None:
    """Close the window (its size and place kept for the next time)."""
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
    W.update(view=0, laid=False, framed=False, said="", said_bad=False)


# --------------------------------------------------------------------------------------------------------------------
# what the strip and the page read of the lift (never worked out while drawing)

def events_of(it) -> list:
    """[(at %, name, id)] of the last Check under the user's names."""
    try:
        found = json.loads(it.found or "{}")
    except (TypeError, ValueError):
        return []
    names = {e.event: e.name for e in it.events}
    out = []
    for e in found.get("events", []) if isinstance(found, dict) else ():
        try:
            out.append((float(e["at"]), names.get(e.get("id", ""), e.get("name", "")), str(e.get("id", ""))))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def bands_of(it) -> list:
    """[(start %, end %, words)] of the hand-over bands of the last Check (pick 7)."""
    try:
        bands = json.loads(it.found or "{}").get("bands", [])
    except (TypeError, ValueError, AttributeError):
        return []
    out = []
    for b in bands:
        try:
            out.append((float(b[0]), float(b[1]), str(b[3]) if len(b) > 3 else ""))
        except (TypeError, ValueError, IndexError):
            continue
    return out


def lift_off_at(it):
    """The slider % of the first lift-off event (the plan's share means "if it hangs": drawn from here on – finding
    3), or None before a Check."""
    return next((at for at, _name, eid in events_of(it) if eid == "off"), None)


# --------------------------------------------------------------------------------------------------------------------
# Now = the master slider

def set_now(scene, it, pct: float) -> float:
    """Now = the master slider (``lead_motions``' own update: the cranes and the load follow). Returns ms."""
    m = master(scene, it)
    if m is None:
        return 0.0
    t0 = time.perf_counter()
    v = float(min(max(pct, 0.0), 100.0))
    if abs(m.position - v) > 1e-6:
        m.position = v
    W["exact"] = None
    return (time.perf_counter() - t0) * 1000.0


def exact_now(scene, it):
    """Pick 4: the 3-D hang at rest (the mouse let go) – shown beside the played share."""
    m = master(scene, it)
    if m is None:
        return None
    W["exact"] = ML.moment(scene, it, float(m.position))
    W["exact_at"] = float(m.position)
    return W["exact"]


def touched_up(scene, it) -> str:
    """After a crane's bar was dragged (pick 2's touch-up): the table is made again for the new rows and Check runs
    again; returns what the lift now says ('' = nothing wrong)."""
    T.refresh_if_stale(scene, it)
    try:
        ML.check(scene, it)
    except MM.LiftError as e:
        return str(e)
    probs = ML.problems(scene, it)
    return probs[0] if probs else ""


# --------------------------------------------------------------------------------------------------------------------
# drawing in the lift's view: the ghost of the load at the pose handle

_SH: dict = {}
_H: list = []


def draw_view() -> None:
    ctx = bpy.context
    if not is_view(ctx):
        return
    t0 = time.perf_counter()
    try:
        scene = ctx.scene
        it = the_lift(scene)
        ob = ghost(scene, it, make=False) if it is not None and ML._load(scene, it) is not None else None
        tris = _ghost_tris(scene, it) if ob is not None else None
        if tris is None:
            return
        import gpu
        from gpu_extras.batch import batch_for_shader
        M = np.array(ob.matrix_world) @ np.linalg.inv(_G0(scene, it))
        P = tris.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        if "u" not in _SH:
            _SH["u"] = gpu.shader.from_builtin("UNIFORM_COLOR")
        sh = _SH["u"]
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("LESS_EQUAL")
        sh.uniform_float("color", (0.35, 0.75, 1.0, 0.35))
        batch_for_shader(sh, "TRIS", {"pos": P.astype(np.float32)}).draw(sh)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 - a drawing never stops the window
        print("Fresing Render: multi-crane lift view:", exc)
    finally:
        W["view_ms"].append((time.perf_counter() - t0) * 1000.0)
        del W["view_ms"][:-50]


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    """Another project: nothing of the last one's lift is kept (names, the ghost's triangles, the exact numbers)."""
    W.update(lift="", load="", exact=None, exact_at=None, ghost_tris=None, ghost_key=None, said="", said_bad=False)


def register():
    from . import multi_strip, ops_multi_window
    bpy.types.WindowManager.fresing_multi_window = bpy.props.PointerProperty(type=ops_multi_window.FRMultiWindowFields)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    multi_strip.register()
    if bpy.app.background:
        return
    _H.append(bpy.types.SpaceView3D.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))


def unregister():
    from . import multi_strip
    multi_strip.unregister()
    while _H:
        h = _H.pop()
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    _SH.clear()
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    try:
        del bpy.types.WindowManager.fresing_multi_window
    except AttributeError:
        pass
