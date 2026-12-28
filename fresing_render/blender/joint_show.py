"""Show what a joint moves (task 0290, owner 23 Nov 2026).

A click on a joint in 4 Motion > Joints (or on a mechanism in 4 Motion > Mechanisms) shows, in the 3D view:

* the joint's **arrow** (its axis, drawn by this module: also when "Show joint arrows in the view" is off – the
  selected joint's only). Task 0502: in the user's style (Fresing Settings > Colours > Joint arrows; the shapes come
  from ``core/joint_arrows.py``) – by default a slide joint's arrow both ways with a bar at each limit and a dot at the
  value now, a rotate joint's ¾ curved arrow with its range as a see-through wedge and a line at the angle now; a dark
  edge under it, fainter where a part is in front, and a label "Boom · 35.0°" beside its tip (a POST_PIXEL handler
  added and removed with the show). Everything follows the joint's value at each redraw;
* the **parts it moves** tinted in the highlight colour (Fresing Settings > Colours, task 0477a: Fresing Green unless
  the user picked another); the parts of joints riding on it (a stack) in its lighter ``rider`` shade. Task 0477a:
  whole parts, no stripes – the tint is drawn by ``tint_draw`` a hair in front of the parts' own faces.

It is a picture over the view, never a selection: a following click or G acts on what the user selected. Hidden parts
stay hidden (the joint's box says "n parts hidden"). It goes away when another joint or mechanism is clicked, when the
selection in the view changes (a click elsewhere), when the list's panel is folded, while an animation plays and when
another project is opened; it never shows in renders, the web export or the PC check's timings (a draw handler of the
3D view, which draws only while the overlays are on).

Task 0469: a redraw never looks a part up by name – the parts are held as objects (taken again by one name map only when
the file changed under them: undo, a new file, objects made or removed), the arrow's size is worked out once per show,
the hidden count comes from the held lists, and the parts a joint moves by itself are drawn as ONE merged batch in the
joint's own frame with the joint's matrix (part by part above ``MAX_TRIS`` triangles). A part hidden or shown after the
show makes the batch again at the next redraw of the joint's panel.

Nothing runs until a joint is clicked: the draw handler is added then and removed when the show ends.

Task 0476a: the moved parts and the riders are drawn by ``part_show`` (kind "joints": the look the user chose in
Fresing Settings > Colours > Show a row's parts – Tint + edges by standard – with its label at the top of the view, its
pulse, Esc and size rules); this module keeps the arrow, its label beside the tip, the limits note, and what a joint
or a mechanism moves. The name map is ``part_show``'s (one for both).
"""

from __future__ import annotations

import math
from contextlib import contextmanager

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import StringProperty
from mathutils import Vector

from . import build, joint_sets

GREEN = (0.278, 0.608, 0.161)               # Fresing Green #479B29 – task 0477a: only without settings (``colours``)
LIGHT = (0.62, 0.85, 0.55)                  # the riders of a stack: a lighter shade
MAIN_ALPHA = 0.45
RIDER_ALPHA = 0.25
ARROW = (1.0, 0.78, 0.1, 1.0)               # the arrow: a warm yellow, seen on grey and green parts
# task 0502: the arrow's styles (Fresing Settings > Colours > Joint arrows; the shapes: core/joint_arrows.py)
ARROW_DARK = (0.72, 0.53, 0.04, 1.0)        # a solid arrow's second tone (faces away from the light)
WEDGE = (1.0, 0.78, 0.1, 0.22)              # the see-through range wedge
EDGE = (0.04, 0.04, 0.04, 0.85)             # the dark edge under every line and shape
FAINT = 0.33                                # "Fainter": the arrow where a part is in front of it
LINE, THICK, THIN, DOT, EDGE_PX = 3.0, 7.0, 1.5, 9.0, 4.0     # widths in px (dark edge: 2 px each side)
LABEL_PT = 12                               # the label's text size at UI scale 1
LABEL_BOX = (0.03, 0.03, 0.03, 0.9)
LABEL_TEXT = (1.0, 0.92, 0.62, 1.0)
STYLE_DEFAULTS = {"slide": "LIMITS", "rotate": "LIMITS", "edge": True, "behind": "FAINT", "label": "NAME_VALUE",
                  "size": "AUTO"}           # the owner's picks, 4 Dec 2026

MAX_TRIS = 2_500_000                        # ``merged_points`` (exploded views): above this None

# "obs" = what is held while a joint is shown (task 0469): the part objects themselves (never looked up by name at a
# redraw), their count in the file when taken, the arrow's size and the merged batch – each made once per show.
_S: dict = {"kind": "", "name": "", "main": [], "riders": [], "sel": None, "handle": None, "obs": None,
            "label": None, "label_box": {}}
from . import part_show  # noqa: E402 - task 0476a: the parts are drawn there

NAME_SCANS = part_show.NAME_SCANS           # + 1 per pass over bpy.data.objects (the name map, shared): the speed guard
_NAMES = part_show._NAMES


# ---------------------------------------------------------------------------
# what a joint / mechanism moves (no drawing: tests call these)
# ---------------------------------------------------------------------------

def _meshes(objs, maps=None) -> list:
    """The model's mesh parts of ``objs`` and below them. ``maps``: the operation's ``tree_maps.Maps`` (task 0431:
    ``children_recursive`` per member cost ~2.5 ms each on a big model, at every redraw of the joint's panel)."""
    from . import tree_maps
    maps = maps or tree_maps.Maps()
    out = []
    for ob in objs:
        if ob is None:
            continue
        for d in [ob, *maps.children_recursive(ob)]:
            if d.type == "MESH" and d.get(build.PROP_KIND) in build.MODEL_KINDS:
                out.append(d)
    return list(dict.fromkeys(out))


def joint_parts(scene, j, maps=None) -> tuple[list, list]:
    """(the parts ``j`` moves only by itself, the parts that also have a joint of their own: those of the joints
    riding on it – a stack – and those inside its subassembly that another joint moves): mesh objects, each once."""
    from . import joints, tree_maps
    maps = maps or tree_maps.Maps()      # task 0719: one map per redraw / action when the caller hands it down
    above = []
    for r in joints.all_riders(scene, j):
        above += joints.members(r)
    for other in scene.fresing.joints:
        if other.name != j.name:
            above += joints.members(other)
    own = _meshes(joints.members(j), maps)
    above_meshes = _meshes(above, maps)
    others = {o.name for o in above_meshes}
    riders_of = {o.name for r in joints.all_riders(scene, j) for o in _meshes(joints.members(r), maps)}
    main = [o for o in own if o.name not in others]
    riders = [o for o in own if o.name in others] + [o for o in above_meshes if o.name in riders_of]
    return main, list(dict.fromkeys(riders))


def mechanism_parts(scene, m) -> tuple[list, list]:
    """(the parts of the mechanism's moving links, [])."""
    from . import linkages
    return _meshes(linkages.all_link_objs(m)), []    # one map for all its links


def hidden_count(scene, j) -> int:
    """How many of the parts ``j`` moves (riders too) are hidden in the view now. Task 0469: while ``j`` is shown it
    counts from the lists the overlay holds – no search over every object of the file at a redraw of the panel."""
    try:
        if _S["kind"] == "joint" and _S["name"] == j.name:
            c = _held()
            if c is not None:
                n = sum(1 for o in c["main"] + c["riders"] if not o.visible_get())
                if n != c["hidden"]:                    # a part was hidden or shown: the picture is made again
                    c["hidden"] = n
                    part_show.refresh()
                return n
        from . import panel_cache                       # (31 ms a redraw on a 25,000-part ship, task 0875a)
        return sum(1 for o in panel_cache.joint_parts(scene, j) if not o.visible_get())
    except (ReferenceError, AttributeError):
        return 0


# ---------------------------------------------------------------------------
# the state
# ---------------------------------------------------------------------------

def _sel_sig(context=None) -> tuple:
    context = context or bpy.context
    try:
        act = context.view_layer.objects.active
        return (act.name if act is not None else "", len(context.selected_objects))
    except (AttributeError, ReferenceError):
        return ("", 0)


def active() -> dict:
    """What is shown now: {"kind": "joint" / "mechanism" / "", "name", "main", "riders"} (object names)."""
    c = _held() if _S["kind"] else None
    if c is not None:
        try:
            return {"kind": _S["kind"], "name": _S["name"], "main": [o.name for o in c["main"]],
                    "riders": [o.name for o in c["riders"]]}
        except ReferenceError:
            pass
    return {"kind": _S["kind"], "name": _S["name"], "main": list(_S["main"]), "riders": list(_S["riders"])}


def show(scene, kind: str, name: str) -> None:
    """Show a joint ("joint") or a mechanism ("mechanism") by name; '' or a name not there clears."""
    s = scene.fresing
    if kind == "joint":
        item = s.joints.get(name)
        parts = joint_parts(scene, item) if item is not None else None
    else:
        item = s.mechanisms.get(name)
        parts = mechanism_parts(scene, item) if item is not None else None
    if parts is None:
        clear()
        return
    motion = item.motion if kind == "joint" else None      # a joint's parts are rigid with its motion empty
    part_show.show(scene, parts[0], kind="joints", label=name, riders=parts[1], source=(kind, name), frame=motion,
                   still=lambda context: still_wanted(context), on_clear=_parts_cleared)   # (the row before ends)
    _S.update(kind=kind, name=name, main=[o.name for o in parts[0]], riders=[o.name for o in parts[1]],
              sel=_sel_sig(), obs=_hold(parts[0], parts[1]))
    if not bpy.app.background and _S["handle"] is None:
        _S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
    if not bpy.app.background and _S["label"] is None:
        _S["label"] = bpy.types.SpaceView3D.draw_handler_add(_draw_label, (), "WINDOW", "POST_PIXEL")
    _redraw()


def _parts_cleared() -> None:
    """``part_show`` ended the picture (Esc, a render, a lesson, another row …): the arrow goes with it."""
    if _S["kind"]:
        clear(parts=False)


def clear(parts: bool = True) -> None:
    had = bool(_S["kind"])
    source = (_S["kind"], _S["name"])
    _S.update(kind="", name="", main=[], riders=[], sel=None, obs=None)
    if parts and had and part_show._S["source"] == source:
        part_show.clear(quiet=True)
    if _S["handle"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_S["handle"], "WINDOW")
        except (ValueError, RuntimeError):
            pass
        _S["handle"] = None
    if _S["label"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_S["label"], "WINDOW")
        except (ValueError, RuntimeError):
            pass
        _S["label"] = None
    _S["label_box"] = {}
    if had:
        _redraw()


def redraw() -> None:
    """A joint-arrow setting changed (task 0502): the shown arrow is drawn again at once."""
    if _S["kind"]:
        _redraw()


def _redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


_PAUSED = [0]


@contextmanager
def paused():
    """Task 0835c: many joints made in one go (Use this set-up on…): each new one is picked in the list, and showing it
    looks through every joint and part – 19 of the 26 s for 499 copies. Nothing is shown inside; the last one after it."""
    _PAUSED[0] += 1
    try:
        yield
    finally:
        _PAUSED[0] -= 1
        if not _PAUSED[0]:
            scene = getattr(bpy.context, "scene", None)
            if getattr(scene, "fresing", None) is not None:
                joint_clicked(scene.fresing, bpy.context)


def joint_clicked(s, context) -> None:
    """``joints_index`` changed (a click on the list): show that joint."""
    if _PAUSED[0]:
        return
    j = joint_sets.picked(context.scene)
    if j is not None:
        show(context.scene, "joint", j.name)
    else:
        clear()


def mechanism_clicked(s, context) -> None:
    if 0 <= s.mechanisms_index < len(s.mechanisms):
        show(context.scene, "mechanism", s.mechanisms[s.mechanisms_index].name)
    else:
        clear()


def still_wanted(context=None) -> bool:
    """False once the show should end: the selection changed, the item is gone or no longer the list's own, its
    panel is folded, or the animation plays."""
    context = context or bpy.context
    if not _S["kind"]:
        return False
    scene = context.scene
    s = getattr(scene, "fresing", None)
    if s is None:
        return False
    if _sel_sig(context) != _S["sel"]:
        return False
    if _S["kind"] == "joint":
        ok = 0 <= s.joints_index < len(s.joints) and (
            s.joints[s.joints_index].name == _S["name"] or joint_sets.picked(scene).name == _S["name"])
        panel = "FRESING_PT_joints"
    else:
        ok = 0 <= s.mechanisms_index < len(s.mechanisms) and s.mechanisms[s.mechanisms_index].name == _S["name"]
        panel = "FRESING_PT_mechanisms"
    if not ok:
        return False
    from . import panels
    if not panels.is_open(panel) or not panels.is_open("FRESING_PT_motion"):
        return False
    screen = getattr(context, "screen", None)
    return not (screen is not None and screen.is_animation_playing)


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

def _name_map() -> dict:
    """Name -> object of the whole file (``part_show.name_map``: one map for both, task 0469's rules)."""
    return part_show.name_map()


def _lookup(name):
    """The object called ``name`` or None (``part_show.lookup``)."""
    return part_show.lookup(name)


def _objects(names) -> list:
    out = []
    for name in names:
        o = _lookup(name)
        if o is not None and o.type == "MESH":
            out.append(o)
    return out


def _hold(main, riders) -> dict:
    return {"main": list(main), "riders": list(riders), "n": len(bpy.data.objects), "size": None,
            "hidden": sum(1 for o in [*main, *riders] if not o.visible_get())}


def _valid(c) -> bool:
    """Are the held objects still the file's (undo and a new file free them; objects were made or removed)?"""
    try:
        if c["n"] != len(bpy.data.objects):
            return False
        for lst in (c["main"], c["riders"]):
            if lst:
                for o in (lst[0], lst[len(lst) // 2], lst[-1]):
                    o.name  # noqa: B018 - a freed object raises ReferenceError
        return True
    except ReferenceError:
        return False


def _held():
    """What is held for the shown joint, taken again by name only when the file changed under it."""
    c = _S["obs"]
    if c is not None and _valid(c):
        return c
    if not _S["kind"]:
        return None
    c = _hold(_objects(_S["main"]), _objects(_S["riders"]))
    _S["obs"] = c
    return c


def axis_lines(origin: Vector, direction: Vector, size: float, rotate: bool) -> list:
    """The arrow as line pieces (pairs of points): the shaft through the pivot, a head of four strokes at its tip and,
    for a rotate joint, a ring of 32 pieces round the axis."""
    d = direction.normalized()
    side = d.orthogonal().normalized()
    other = d.cross(side).normalized()
    a, b = origin - d * size * 0.6, origin + d * size
    out = [a, b]
    head = size * 0.15
    for v in (side, -side, other, -other):
        out += [b, b - d * head + v * head * 0.45]
    if rotate:
        r = size * 0.3
        pts = [origin + (side * math.cos(t) + other * math.sin(t)) * r
               for t in (2 * math.pi * k / 32 for k in range(33))]
        for p, q in zip(pts, pts[1:]):
            out += [p, q]
    return out


def style() -> dict:
    """The user's joint-arrow settings (Fresing Settings > Colours > Joint arrows, task 0502); the owner's picks when
    there are no settings (Blender as a module)."""
    out = dict(STYLE_DEFAULTS)
    try:
        from . import prefs
        p = prefs.get()
    except Exception:  # noqa: BLE001 - drawing never fails over a setting
        p = None
    if p is not None:
        for key in out:
            v = getattr(p, "joint_arrow_" + key, None)
            if v is not None:
                out[key] = v
    return out


def shown_joint():
    """The joint whose arrow is drawn: the shown joint, or a shown mechanism's drive joint; None when there is none."""
    from . import linkages
    scene = bpy.context.scene
    s = scene.fresing
    if _S["kind"] == "joint":
        j = s.joints.get(_S["name"])
    elif _S["kind"] == "mechanism":
        m = s.mechanisms.get(_S["name"])
        j = linkages.input_joint(scene, m) if m is not None else None
    else:
        return None
    if j is None or j.frame is None:
        return None
    return j


def _limits(j):
    """(lo, hi) when the joint has limits of its own (a motor has none), else None."""
    from . import joints
    if not j.use_limits or joints.is_motor(j):
        return None
    return joints.limits(j)


def _part_centre(motion, objs):
    """The centre of the moved parts' box in the joint's motion empty's own coordinates, or None. The parts are rigid
    with the empty, so this is the same at every value of the joint (task 0551h) – a box taken in the world moves its
    centre with the turn (the wedge turned 5° on the luffer, 23° on an L-shaped jib). At value 0 the empty lies on the
    joint's frame, so its coordinates are the frame's."""
    from . import logic
    inv = logic.world(motion).inverted()
    lo = hi = None
    for ob in objs:
        if ob.type != "MESH":
            continue
        m = inv @ logic.world(ob)
        for corner in ob.bound_box:
            p = m @ Vector(corner)
            if lo is None:
                lo, hi = Vector(p), Vector(p)
            else:
                for k in range(3):
                    lo[k] = min(lo[k], p[k])
                    hi[k] = max(hi[k], p[k])
    return None if lo is None else (lo + hi) * 0.5


def _ref(c, j, frame_m) -> float:
    """Task 0502 / 0551h: the moved parts' direction in the turning plane at the CAD position (radians from the frame's
    x), so the line "now" lies along the boom – worked out once per show, from a point fixed in the parts (their box
    in the joint's motion empty's coordinates), so the wedge is the same whatever the value was at the click."""
    from ..core import joint_arrows
    if c is None:
        return 0.0
    got = c.get("ref")
    if got is None or got[0] != j.name:
        r = 0.0
        if j.kind == "ROTATE" and j.motion is not None:
            centre = _part_centre(j.motion, c["main"])
            if centre is not None:
                r = joint_arrows.ref_angle(centre)
        got = c["ref"] = (j.name, r)
    return got[1]


def _arrow():
    """What one redraw draws for the shown joint's arrow (task 0502): ``core.joint_arrows.Shapes`` in the user's style
    from the joint's value now, or None. Its label text is ``label()``."""
    from ..core import joint_arrows
    from . import joints
    j = shown_joint()
    if j is None:
        return None
    st = style()
    m = j.frame.matrix_world
    axes = tuple(tuple(m.col[k][:3]) for k in range(3))
    lim = _limits(j)
    return joint_arrows.shapes(m.translation, axes, _arrow_size(), j.kind, joints.get_value(j), lim,
                               joint_arrows.Style(slide=st["slide"], rotate=st["rotate"], size=st["size"]),
                               ref=_ref(_held(), j, m) if j.kind == "ROTATE" else 0.0,
                               end_texts=limit_texts(j, lim))


def limit_texts(j, limits):
    """The two numbers at the limits' ends (task 0551h) in the user's unit – ("-10°", "60°") or ("0 mm", "450 mm") –;
    None without limits. Rotate: ``core/units`` "angle" (the joint's radians), slide: "size" (metres)."""
    if limits is None:
        return None
    from ..core import units
    kind = "angle" if j.kind == "ROTATE" else "size"
    lo, hi = min(limits), max(limits)
    if j.kind == "ROTATE":
        lo, hi = joint_arrows_clamp(lo, hi)
    return (units.show(lo, kind, mdec=1, trim=True), units.show(hi, kind, mdec=1, trim=True))


def joint_arrows_clamp(lo, hi):
    """The range as the wedge draws it (at most one whole turn): its ends are the numbers shown."""
    from ..core import joint_arrows
    return joint_arrows.clamp_range(lo, hi)


def label() -> str:
    """The label beside the arrow: "Boom · 35.0°" (the value as the joint's panel shows it); '' with the label off."""
    from ..core import joint_arrows
    j = shown_joint()
    if j is None or style()["label"] == "NONE":
        return ""
    from .ui_motion import value_text
    from . import joints, paths
    if paths.cable_of_joint(bpy.context.scene, j) is not None:     # task 0532d: a cable's speed joint moves nothing
        from ..core import units_text as ut
        return joint_arrows.label_text(j.name, f"{ut.m(joints.get_value(j), 2)} paid out")
    return joint_arrows.label_text(j.name, value_text(j))


def _arrow_size() -> float:
    """The arrow's size from the moved parts' bounds: worked out once per show (and again when the held parts are
    taken again), not at every redraw (task 0469)."""
    c = _held()
    if c is None:
        return 0.3
    if c["size"] is None:
        size = 0.3
        if c["main"]:
            mn, mx = build.world_bounds(c["main"])
            size = max(0.05, 0.35 * (Vector(mx) - Vector(mn)).length)
        c["size"] = size
    return c["size"]


def colours() -> tuple:
    """(main, riders): the highlight colour and its lighter shade, (r, g, b) screen values – read at every draw, so a
    change in Settings > Colours shows at once (task 0477a)."""
    try:
        from . import app_colour
        return app_colour.highlight()
    except Exception:  # noqa: BLE001 - drawing never fails over a colour
        return GREEN, LIGHT


def merged_points(motion, objs):
    """All triangles of ``objs`` as one (n, 3) float32 array in the frame of ``motion`` (a joint's motion empty: the
    parts it moves are rigid with it), or None when they are more than ``MAX_TRIS``. Parts that share a mesh read it
    once (task 0469)."""
    inv = motion.matrix_world.inverted()
    meshes: dict = {}
    parts, total = [], 0
    for ob in objs:
        me = ob.data
        key = me.as_pointer()
        pos = meshes.get(key)
        if pos is None:
            me.calc_loop_triangles()
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            tri = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", tri)
            pos = meshes[key] = co.reshape(-1, 3)[tri]
        total += len(pos) // 3
        if total > MAX_TRIS:
            return None
        m = np.array(inv @ ob.matrix_world, np.float64)
        parts.append(pos @ m[:3, :3].T.astype(np.float32) + m[:3, 3].astype(np.float32))
    if not parts:
        return np.empty((0, 3), np.float32)
    return np.concatenate(parts).astype(np.float32, copy=False)


def _passes(st) -> tuple:
    """(depth test, alpha factor) of each pass: "Fainter" = the arrow behind parts at a third, then in front at full
    strength; "Over all" = one pass over everything (task 0502)."""
    if st.get("behind") == "OVER":
        return (("NONE", 1.0),)
    return (("GREATER", FAINT), ("LESS_EQUAL", 1.0))


def draw_arrow(sh, st, region) -> None:
    """Draw ``sh`` (``core.joint_arrows.Shapes``) in the view's POST_VIEW stage: per pass the dark edge first (the same
    shapes wider and dark; only in the full-strength pass), then the wedge, the lines, the solid's two tones (back
    faces culled) and the dots. The
    depth buffer is never written (``depth_mask`` off), so the passes and the parts' tint never hide each other."""
    import gpu
    from gpu_extras.batch import batch_for_shader

    from ..core import joint_arrows
    line_sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    line_sh.uniform_float("viewportSize", (region.width, region.height))
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    point = gpu.shader.from_builtin("POINT_UNIFORM_COLOR")
    edge = bool(st.get("edge", True))
    solid = sh.light + sh.dark
    outline = joint_arrows.outline(solid) if (edge and solid) else []
    batches = {}

    def lines(key, pts):
        if key not in batches:
            batches[key] = batch_for_shader(line_sh, "LINES", {"pos": pts})
        return batches[key]

    def draw_lines(key, pts, width, rgba):
        if not pts:
            return
        line_sh.uniform_float("lineWidth", width)
        line_sh.uniform_float("color", rgba)
        lines(key, pts).draw(line_sh)

    def draw_tris(key, pts, rgba):
        if not pts:
            return
        if key not in batches:
            batches[key] = batch_for_shader(flat, "TRIS", {"pos": pts})
        flat.uniform_float("color", rgba)
        batches[key].draw(flat)

    def draw_dots(width, rgba):
        if not sh.dots:
            return
        if "dots" not in batches:
            batches["dots"] = batch_for_shader(point, "POINTS", {"pos": sh.dots})
        gpu.state.point_size_set(width)
        point.uniform_float("color", rgba)
        batches["dots"].draw(point)

    def faded(rgba, f):
        return (*rgba[:3], rgba[3] * f)

    gpu.state.blend_set("ALPHA")
    gpu.state.depth_mask_set(False)
    for test, f in _passes(st):
        gpu.state.depth_test_set(test)
        if edge and f >= 1.0:           # the dark edge only where the arrow is seen whole: behind a part its rim
            dk = EDGE                   # lines would show through the faint solid as a lattice
            draw_lines("thin", sh.thin, THIN + EDGE_PX, dk)
            draw_lines("lines", sh.lines, LINE + EDGE_PX, dk)
            draw_lines("thick", sh.thick, THICK + EDGE_PX, dk)
            draw_lines("outline", outline, EDGE_PX + 1.0, dk)
            draw_dots(DOT + EDGE_PX, dk)
        draw_tris("fill", sh.fill, faded(WEDGE, f))
        draw_lines("thin", sh.thin, THIN, faded(ARROW, f))
        draw_lines("lines", sh.lines, LINE, faded(ARROW, f))
        draw_lines("thick", sh.thick, THICK, faded(ARROW, f))
        if solid:
            gpu.state.face_culling_set("BACK")
            draw_tris("light", sh.light, faded(ARROW, f))
            draw_tris("dark", sh.dark, faded(ARROW_DARK, f))
            gpu.state.face_culling_set("NONE")
        draw_dots(DOT, faded(ARROW, f))
    gpu.state.point_size_set(1.0)
    gpu.state.depth_test_set("NONE")


def _draw_label() -> None:
    """POST_PIXEL: the label in a small dark box beside the arrow's tip, on the side away from the arrow (task 0502),
    and the limits' numbers at their ends (task 0551h; also with the label off)."""
    try:
        if not _S["kind"]:
            return
        context = bpy.context
        space, region = context.space_data, context.region
        if space is None or region is None or not space.overlay.show_overlays:
            return
        text = label()
        sh = _arrow()
        if sh is None or not (text or sh.numbers):
            return
        import blf
        import gpu
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        from gpu_extras.batch import batch_for_shader

        from ..core import joint_arrows
        rv3d = context.region_data
        at = location_3d_to_region_2d(region, rv3d, Vector(sh.label_at))
        mid = location_3d_to_region_2d(region, rv3d, Vector(sh.centre))
        if at is None:
            return
        scale = context.preferences.system.ui_scale or 1.0
        font = 0
        flat = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        if text:
            blf.size(font, LABEL_PT * scale)
            w, th = blf.dimensions(font, text)
            pad = 5 * scale
            x, y = joint_arrows.label_box(tuple(at), tuple(mid) if mid is not None else tuple(at), w + 2 * pad,
                                          th + 2 * pad, 4 * scale, 10 * scale, region.width, region.height)
            _S["label_box"][region.as_pointer()] = (x, y, w + 2 * pad, th + 2 * pad, text)   # per view: tests read it
            box = [(x, y), (x + w + 2 * pad, y), (x + w + 2 * pad, y + th + 2 * pad), (x, y + th + 2 * pad)]
            flat.uniform_float("color", LABEL_BOX)
            batch_for_shader(flat, "TRI_FAN", {"pos": box}).draw(flat)
            blf.color(font, *LABEL_TEXT)
            blf.position(font, x + pad, y + pad, 0)
            blf.draw(font, text)
        _draw_numbers(sh, region, rv3d, mid, scale, flat, joint_arrows)
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001 - drawing must never break the view
        print("Fresing Render (joint label):", e)


def _draw_numbers(sh, region, rv3d, mid, scale, flat, joint_arrows) -> None:
    """The limits' two numbers at the wedge's / bars' ends, small and on a dark box like the label (task 0551h);
    ``_S["number_boxes"]`` keeps what was drawn for the tests."""
    import blf
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from gpu_extras.batch import batch_for_shader
    boxes = _S.setdefault("number_boxes", {})
    boxes[region.as_pointer()] = []
    font = 0
    blf.size(font, (LABEL_PT - 1) * scale)
    pad = 3 * scale
    for point, text in sh.numbers:
        at = location_3d_to_region_2d(region, rv3d, Vector(point))
        if at is None:
            continue
        w, th = blf.dimensions(font, text)
        x, y = joint_arrows.label_box(tuple(at), tuple(mid) if mid is not None else tuple(at), w + 2 * pad,
                                      th + 2 * pad, 4 * scale, 6 * scale, region.width, region.height)
        boxes[region.as_pointer()].append((x, y, w + 2 * pad, th + 2 * pad, text))
        flat.uniform_float("color", LABEL_BOX)
        batch_for_shader(flat, "TRI_FAN", {"pos": [(x, y), (x + w + 2 * pad, y), (x + w + 2 * pad, y + th + 2 * pad),
                                                   (x, y + th + 2 * pad)]}).draw(flat)
        blf.color(font, *LABEL_TEXT)
        blf.position(font, x + pad, y + pad, 0)
        blf.draw(font, text)


def _draw() -> None:
    try:
        context = bpy.context
        space = context.space_data
        if space is None or not space.overlay.show_overlays:
            return
        if not still_wanted(context):
            bpy.app.timers.register(clear, first_interval=0.0)     # not from inside a draw handler
            return
        import gpu
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("LESS_EQUAL")
        gpu.state.depth_mask_set(False)
        if _held() is None:
            return
        arrow = _arrow()                    # task 0476a: the parts are part_show's (kind "joints")
        if arrow is not None:
            draw_arrow(arrow, style(), context.region)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001 - drawing must never break the view
        print("Fresing Render (joint show):", e)


# ---------------------------------------------------------------------------
# the warning on a value row (task 0290: the panel stays still)
# ---------------------------------------------------------------------------

FALLBACK = "The value is past the limits set for it now: check the ratio of the joint it follows, or the limits"


class FRESING_OT_limits_note(bpy.types.Operator):
    """The value is past the limits set for it now: check the ratio of the joint it follows, or the limits"""

    bl_idname = "fresing.limits_note"
    bl_label = "Beyond limits"
    bl_options = {"INTERNAL"}

    why: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return properties.why or FALLBACK

    def execute(self, context):
        self.report({"WARNING"}, self.why or FALLBACK)
        return {"FINISHED"}


CLASSES = (FRESING_OT_limits_note,)


@persistent
def _on_load(_dummy=None) -> None:
    clear()


def register() -> None:
    if _on_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_on_load)


def unregister() -> None:
    clear()
    while _on_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_on_load)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: the joint arrows' six preferences (task 0502) and Settings > Look > Joint arrows (order 40).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import BoolProperty, EnumProperty  # noqa: E402

from ..core.settings_pages import Section  # noqa: E402


def _arrow_changed(self, context):
    redraw()


PREFS = {
    "joint_arrow_slide": EnumProperty(
        name="Slide joint", default="LIMITS", update=_arrow_changed,
        description="How a clicked slide joint's arrow looks in the view. The arrow follows the joint's value live",
        items=[("LIMITS", "Both ways + limits", "A straight arrow with heads at both ends, a short bar at the lowest and "
                "the highest limit and a dot where the joint is now. Without limits: the two-way arrow round now"),
               ("LINE", "Line arrow", "A thin arrow along the axis, as before task 0502"),
               ("SOLID", "Solid 3D arrow", "A shaded shaft and cone from where the joint is now, like a CAD move "
                "handle"),
               ("BAR", "Travel bar", "A rail from the lowest to the highest limit, filled up to where the joint is "
                "now, a mark at now and a + at the positive end. Without limits: the two-way arrow")]),
    "joint_arrow_rotate": EnumProperty(
        name="Rotate joint", default="LIMITS", update=_arrow_changed,
        description="How a clicked rotate joint's arrow looks in the view. The arrow follows the joint's value live",
        items=[("LIMITS", "Curved + limits", "A three-quarter curved arrow round the axis, its head the positive way, "
                "a small cross at the pivot, a see-through wedge from the lowest to the highest angle and a line at "
                "the angle now. Without limits: the curved arrow alone"),
               ("CURVED", "Curved arrow", "The curved arrow round the axis and the cross at the pivot, no range"),
               ("RING", "Axis arrow + ring", "A straight arrow along the axis with a ring round it, as before task "
                "0502"),
               ("SOLID", "Solid curved arrow", "A shaded band with a head round the axis, like a CAD turn handle")]),
    "joint_arrow_edge": BoolProperty(
        name="Dark edge round it", default=True, update=_arrow_changed,
        description="A thin dark rim under every line and shape of the arrow, so the yellow arrow reads on yellow and "
                    "green paint. Untick it for the bare yellow"),
    "joint_arrow_behind": EnumProperty(
        name="Where it passes behind parts", default="FAINT", update=_arrow_changed,
        description="How the arrow looks where a part is in front of it",
        items=[("FAINT", "Fainter", "Full strength where nothing is in front of it, about a third where a part is in "
                "front: you see where the axis runs through the model"),
               ("OVER", "Over all", "Drawn over everything at full strength, as before task 0502")]),
    "joint_arrow_label": EnumProperty(
        name="Label beside it", default="NAME_VALUE", update=_arrow_changed,
        description="A small dark box near the arrow's tip with the joint's name and its value",
        items=[("NAME_VALUE", "Name + value", "\"Boom · 35.0°\", \"Trolley · 300.0 mm\" – the value as the joint's "
                "panel shows it, live"),
               ("NONE", "None", "No label")]),
    "joint_arrow_size": EnumProperty(
        name="Size", default="AUTO", update=_arrow_changed,
        description="How big the arrow is drawn",
        items=[("AUTO", "Auto", "About a third of the moved parts' size"),
               ("SMALL", "Small", "60 % of Auto"),
               ("LARGE", "Large", "160 % of Auto")]),
}

ARROW_SETTINGS = tuple(PREFS)


def draw_settings(layout, context, p) -> None:
    """Task 0502 (owner's picks 4 Dec 2026): how a clicked joint's arrow is drawn in the view – six settings, kept per
    user like the colours (also drawn in 4 Motion > Joints, ``ui_motion``: one source)."""
    from . import ui
    col = layout.column()
    col.label(text="Joint arrows", icon="EMPTY_SINGLE_ARROW")
    ui.hint(col, context, "The arrow of a joint you click in 4 Motion > Joints. It stays yellow: yellow means \"this "
                          "moves\"")
    sp = ui.split_props(col)
    for name in ARROW_SETTINGS:
        sp.prop(p, name)


SETTINGS_SECTIONS = (Section("colours", "joint_arrows", 40, draw_settings),)
