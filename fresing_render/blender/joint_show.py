"""Show what a joint moves (task 0290, owner 23 Nov 2026).

A click on a joint in 4 Motion > Joints (or on a mechanism in 4 Motion > Mechanisms) shows, in the 3D view:

* the joint's **arrow** (its axis, drawn by this module: also when "Show joint arrows in the view" is off – the
  selected joint's only), with a ring round it for a rotate joint;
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
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import StringProperty
from mathutils import Vector

from . import build

GREEN = (0.278, 0.608, 0.161)               # Fresing Green #479B29 – task 0477a: only without settings (``colours``)
LIGHT = (0.62, 0.85, 0.55)                  # the riders of a stack: a lighter shade
MAIN_ALPHA = 0.45
RIDER_ALPHA = 0.25
ARROW = (1.0, 0.78, 0.1, 1.0)               # the arrow: a warm yellow, seen on grey and green parts

MAX_TRIS = 2_500_000                        # the merged batch of one joint: above this the parts are drawn one by one
NAME_SCANS = [0]                            # + 1 per pass over bpy.data.objects (the name map): the speed guard of the tests

# "obs" = what is held while a joint is shown (task 0469): the part objects themselves (never looked up by name at a
# redraw), their count in the file when taken, the arrow's size and the merged batch – each made once per show.
_S: dict = {"kind": "", "name": "", "main": [], "riders": [], "sel": None, "handle": None, "obs": None}
_NAMES: dict = {"n": -1, "map": {}}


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


def joint_parts(scene, j) -> tuple[list, list]:
    """(the parts ``j`` moves only by itself, the parts that also have a joint of their own: those of the joints
    riding on it – a stack – and those inside its subassembly that another joint moves): mesh objects, each once."""
    from . import joints, tree_maps
    maps = tree_maps.Maps()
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
                if n != c["hidden"]:                    # a part was hidden or shown: the merged batch is made again
                    c["hidden"], c["batch"], c["tried"] = n, None, False
                return n
        main, riders = joint_parts(scene, j)
        return sum(1 for o in main + riders if not o.visible_get())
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
    _S.update(kind=kind, name=name, main=[o.name for o in parts[0]], riders=[o.name for o in parts[1]],
              sel=_sel_sig(), obs=_hold(parts[0], parts[1]))
    if not bpy.app.background and _S["handle"] is None:
        _S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
    _redraw()


def clear() -> None:
    had = bool(_S["kind"])
    _S.update(kind="", name="", main=[], riders=[], sel=None, obs=None)
    if _S["handle"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_S["handle"], "WINDOW")
        except (ValueError, RuntimeError):
            pass
        _S["handle"] = None
    if had:
        _redraw()


def _redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def joint_clicked(s, context) -> None:
    """``joints_index`` changed (a click on the list): show that joint."""
    if 0 <= s.joints_index < len(s.joints):
        show(context.scene, "joint", s.joints[s.joints_index].name)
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
        ok = 0 <= s.joints_index < len(s.joints) and s.joints[s.joints_index].name == _S["name"]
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
    """Name -> object of the whole file, made in ONE pass and made again only when the number of objects changed
    (``bpy.data.objects.get(name)`` searches the whole file at every call: ~0.4 ms on 80,000 objects, task 0469)."""
    n = len(bpy.data.objects)
    if _NAMES["n"] != n:
        NAME_SCANS[0] += 1
        _NAMES.update(n=n, map={o.name: o for o in bpy.data.objects})
    return _NAMES["map"]


def _lookup(name):
    """The object called ``name`` or None; a stale entry (undo freed it, it was renamed) is noticed and the map made
    again once."""
    for fresh in (False, True):
        ob = _name_map().get(name)
        try:
            if ob is not None and ob.name == name:
                return ob
        except ReferenceError:
            pass
        if fresh:
            return None
        _NAMES["n"] = -1


def _objects(names) -> list:
    out = []
    for name in names:
        o = _lookup(name)
        if o is not None and o.type == "MESH":
            out.append(o)
    return out


def _hold(main, riders) -> dict:
    return {"main": list(main), "riders": list(riders), "n": len(bpy.data.objects), "size": None, "batch": None,
            "tried": False, "hidden": sum(1 for o in [*main, *riders] if not o.visible_get())}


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


def _arrow():
    """(origin, direction, size, rotate) of the shown joint (a mechanism: its drive joint), or None."""
    from . import joints, linkages
    scene = bpy.context.scene
    s = scene.fresing
    if _S["kind"] == "joint":
        j = s.joints.get(_S["name"])
    else:
        m = s.mechanisms.get(_S["name"])
        j = linkages.input_joint(scene, m) if m is not None else None
    if j is None or j.frame is None:
        return None
    o, d = joints.axis_world(j)
    return o, d, _arrow_size(), j.kind == "ROTATE"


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


def _fill(obs, rgba) -> None:
    from . import highlight, tint_draw
    for ob in obs:
        batch = highlight._geo(ob, False)
        if not batch:
            continue
        tint_draw.draw(batch, ob.matrix_world, rgba)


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


def _joint_motion():
    """The shown joint's motion empty when the parts it moves are rigid with it (a joint, not a mechanism)."""
    if _S["kind"] != "joint":
        return None
    j = bpy.context.scene.fresing.joints.get(_S["name"])
    return j.motion if j is not None else None


def _draw_main(c, rgb) -> None:
    """The moved parts: one merged batch drawn with the joint's matrix; part by part when there is no batch."""
    from . import tint_draw
    motion = _joint_motion()
    if c["batch"] is None and not c["tried"]:
        c["tried"] = True
        pos = None
        if motion is not None:
            pos = merged_points(motion, [o for o in c["main"] if o.visible_get()])
        if pos is not None and len(pos):
            c["batch"] = tint_draw.batch(pos)
    if c["batch"] is None or motion is None:
        _fill([o for o in c["main"] if o.visible_get()], (*rgb, MAIN_ALPHA))
        return
    tint_draw.draw(c["batch"], motion.matrix_world, (*rgb, MAIN_ALPHA))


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
        from gpu_extras.batch import batch_for_shader
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("LESS_EQUAL")
        gpu.state.depth_mask_set(False)
        c = _held()
        if c is None:
            return
        main_rgb, rider_rgb = colours()
        _fill([o for o in c["riders"] if o.visible_get()], (*rider_rgb, RIDER_ALPHA))
        _draw_main(c, main_rgb)
        arrow = _arrow()
        if arrow is not None:
            gpu.state.depth_test_set("NONE")
            sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            region = context.region
            sh.uniform_float("viewportSize", (region.width, region.height))
            sh.uniform_float("lineWidth", 3.0)
            sh.uniform_float("color", ARROW)
            lines = [tuple(p) for p in axis_lines(*arrow)]
            batch_for_shader(sh, "LINES", {"pos": lines}).draw(sh)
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

