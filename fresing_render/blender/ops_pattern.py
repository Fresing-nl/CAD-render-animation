"""Pattern… (task 0798): the window, what is clicked in the view for it (left-out copies, the line) and the buttons on
a pattern's copies. The rules: the top of ``pattern.py``; the window's outlines and arrows: ``ui_pattern.py``."""

from __future__ import annotations

import json

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatVectorProperty, IntProperty, StringProperty
from bpy_extras import view3d_utils
from mathutils import Vector

from . import build, form_window, pattern, place
from . import units_fields as UF
from ..core import pattern as core
from ..core import units_text as ut
from ..core.words import plural
from .props import pattern_props

FORM = "fresing.pattern"
GROUP = "FRESING_PG_form_fresing_pattern"        # the window's values (form_window.make_group)
PICKING = [""]                                   # "OUT", "DRAW" or "EDGE" while clicks in the view belong to the window
_LIVE = [0]


def _poll(cls, context) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None:
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    return True


def _say(op, context, msg: str, kind: str = "INFO") -> None:
    context.scene.fresing.last_message = msg
    op.report({kind}, msg)


def form(context=None):
    """The window's values while it is open, else None."""
    try:
        return form_window.data(FORM, context) if form_window.is_open(FORM) else None
    except (AttributeError, ReferenceError):
        return None


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in (wm.windows if wm is not None else ()):
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                a.tag_redraw()


def out_keys(text: str) -> set:
    return {k for k in (text or "").split(" ") if k}


def _typed(self, _context) -> None:
    """A value of the window changed: the outlines follow; the distance keeps its meaning when Measured changes; the
    kind follows the number until the user picks one."""
    if _LIVE[0]:
        return
    _LIVE[0] += 1
    try:
        if self.measure != self.measure_was:
            size = tuple(self.size)
            u = core.direction(self.axis, self.angle)
            for name, n, d in (("dist", self.count, u), ("dist2", self.count2, core.side(self.axis, self.angle))):
                ext = float(size[0]) if self.layout == "LINE" else core.extent(size, d)
                p = core.pitch(getattr(self, name), self.measure_was, n, ext)
                setattr(self, name, core.value_of(p, self.measure, n, ext))
            self.measure_was = self.measure
        if not self.kind_set and self.key == "":
            want = pattern.proposed({"objects": self.per_copy, "why": self.no_working}, number(self))
            if self.kind != want:
                self.kind = want
    finally:
        _LIVE[0] -= 1
    redraw()


def _kind_picked(self, _context) -> None:
    if not _LIVE[0]:
        self.kind_set = True
        redraw()


def number(d) -> int:
    """How many copies the values make (left-out ones not counted)."""
    if core.problem(pattern.settings_of(d), tuple(d.size)):
        return 0
    out = out_keys(d.out)
    return sum(1 for s in core.slots(pattern.settings_of(d), tuple(d.foot), tuple(d.size)) if s.key not in out)


class FRESING_OT_pattern(bpy.types.Operator):
    """Makes copies of the selected machine, sub-assembly or part in a row, a grid, a circle or along a line. You see
    where they come at once and can type or drag the number and the distance; press Make when it is right. The pattern
    stays changeable in 2 Structure > Patterns"""

    bl_idname = "fresing.pattern"
    fr_form = "window"
    bl_label = "Pattern…"
    bl_options = {"REGISTER", "UNDO"}

    source: StringProperty(options={"SKIP_SAVE", "HIDDEN"})          # the original (else the selection)
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})             # the pattern to change ("" = a new one)
    foot: FloatVectorProperty(size=3, options={"SKIP_SAVE", "HIDDEN"})
    size: FloatVectorProperty(size=3, options={"SKIP_SAVE", "HIDDEN"})
    per_copy: IntProperty(options={"SKIP_SAVE", "HIDDEN"})           # objects one working copy adds
    per_joints: IntProperty(options={"SKIP_SAVE", "HIDDEN"})
    no_working: StringProperty(options={"SKIP_SAVE", "HIDDEN"})      # why there can be no working copy
    kind_set: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})          # the user picked the kind
    measure_was: StringProperty(default="MIDDLES", options={"SKIP_SAVE", "HIDDEN"})
    out: StringProperty(options={"SKIP_SAVE", "HIDDEN"})             # the places left out, with spaces between
    kind: EnumProperty(name="Kind", default="WORKING", update=_kind_picked, items=[
        ("LIGHT", "Light copies", "Each shows the original: its looks, its pose, what is hidden. No parts or joints of its "
                                  "own, so a hundred cost next to nothing. One can become a working copy later", 0),
        ("WORKING", "Working copies", "Each has its own parts and joints, as Copy and Paste makes them: pose, paint and "
                                      "animate every one by itself", 1)],
        description="What the copies are")
    remove_worked: BoolProperty(name="Remove copies with my work too", default=False, options={"SKIP_SAVE"},
                                description="Working copies you changed since (posed, painted, labelled) may go when their "
                                            "place in the pattern goes")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        scene = context.scene
        p = pattern.find(scene, self.key)
        if self.key and p is None:
            _say(self, context, "This pattern is not there any more", "WARNING")
            return {"CANCELLED"}
        src = p.source if p is not None else pattern.source_of(context, self.source)
        if src is None:
            _say(self, context, "Select one model, sub-assembly or part first: click it in the view or a row of "
                                "2 Structure", "WARNING")
            return {"CANCELLED"}
        now = form(context)
        _LIVE[0] += 1
        try:
            if now is not None and now.source == src.name and now.key == self.key:     # open already: as it is
                form_window._copy(now, self, form_window.prop_names(type(self)))
            else:
                foot, size = pattern.box(scene, src)
                self.source, self.foot, self.size = src.name, foot, size
                c = pattern.counts(scene, src)
                self.per_copy, self.per_joints, self.no_working = c["objects"], c["joints"], c["why"]
                if p is not None:
                    pattern.write_settings(self, pattern.settings_of(p))
                    self.line_from, self.on_ground, self.kind = p.line_from, p.on_ground, p.kind
                    self.out = " ".join(k.key for k in p.copies if k.kind == pattern.OUT)
                    self.kind_set = True
                else:
                    start(self, size)
                self.measure_was = self.measure
        finally:
            _LIVE[0] -= 1
        name = pattern.name_of(src)
        return form_window.open(self, context, width=390, height=640,
                                title=f"Change the pattern of {name}" if p is not None else f"Pattern of {name}",
                                confirm="Change" if p is not None else "Make", icon="MOD_ARRAY", min_width=330)

    def draw(self, context):
        from . import ui_pattern
        ui_pattern.draw_window(self.layout, context, self)

    def execute(self, context):
        scene = context.scene
        settings = pattern.settings_of(self)
        p = pattern.find(scene, self.key)
        if self.key and p is None:
            _say(self, context, "This pattern is not there any more", "WARNING")
            return {"CANCELLED"}
        src = p.source if p is not None else pattern.source_of(context, self.source)
        if src is None:
            _say(self, context, "Select one model, sub-assembly or part first", "WARNING")
            return {"CANCELLED"}
        try:
            if p is None:
                p = pattern.make(scene, src, settings, self.kind, out_keys(self.out), self.on_ground)
            else:
                p = pattern.change(scene, p, settings, self.kind, out_keys(self.out), self.on_ground,
                                   self.remove_worked)
        except RuntimeError as exc:
            _say(self, context, f"Pattern: {exc}", "WARNING")
            return {"CANCELLED"}
        p.line_from = self.line_from
        scene.fresing.pattern_index = next(i for i, x in enumerate(scene.fresing.patterns) if x.key == p.key)
        _select_only(context, p.source)
        _say(self, context, f"{pattern.words(p)} of '{pattern.name_of(p.source)}' "
                            f"({pattern.LAYOUT_WORDS[p.layout]}). Change it in 2 Structure > Patterns; Ctrl+Z takes it back")
        return {"FINISHED"}


FRESING_OT_pattern.__annotations__.update(pattern_props(update=_typed))
UF.twins(FRESING_OT_pattern, "distance", None, "dist", "dist2", "radius", "offset")
for _k in ("dist", "dist2", "radius", "offset"):      # the window's values are a group of their own with the same fields
    UF._NAMES[(GROUP, _k)] = UF._NAMES[("FRESING_OT_pattern", _k)]
    for _t in ("_u", "_u_i"):
        UF.TWINS[f"{GROUP}.{_k}{_t}"] = UF.TWINS[f"FRESING_OT_pattern.{_k}{_t}"]


def start(d, size) -> None:
    """The first values for a machine of this size: five in a row with half a width between them."""
    sx, sy = max(float(size[0]), 1e-3), max(float(size[1]), 1e-3)

    def nice(v):                                      # 1.5 x the size on a round number (two digits)
        from math import floor, log10
        step = 10.0 ** (floor(log10(v)) - 1)
        return round(round(v / step) * step, 6)
    d.dist, d.dist2 = nice(1.5 * sx), nice(1.5 * sy)
    d.radius = nice(2.0 * max(sx, sy))
    d.kind = pattern.proposed({"objects": d.per_copy, "why": d.no_working}, d.count - 1)


def _select_only(context, ob) -> None:
    if ob is None:
        return
    for o in list(context.selected_objects):
        o.select_set(False)
    try:
        if ob.visible_get():
            ob.select_set(True)
            context.view_layer.objects.active = ob
    except RuntimeError:
        pass


# ---------------------------------------------------------------------------
# clicks in the view for the window
# ---------------------------------------------------------------------------

class _Picker:
    """A click picker started from the window: it runs in the main 3D view until Esc, Enter or a right-click. It only
    writes the window's own values (nothing of the project)."""

    prompt = ""
    mode = ""

    def _start(self, context):
        from . import ops_setup
        if form(context) is None:
            self.report({"WARNING"}, "Open Pattern… first")
            return {"CANCELLED"}
        win, area, region = ops_setup.main_view(context)
        if area is None:
            self.report({"WARNING"}, "This needs a 3D view in the main window")
            return {"CANCELLED"}
        if win != context.window or context.area != area:
            with context.temp_override(window=win, area=area, region=region):
                cat, name = self.bl_idname.split(".")
                getattr(getattr(bpy.ops, cat), name)("INVOKE_DEFAULT", **self._again())
            return {"FINISHED"}
        self._area, self._region = area, region
        PICKING[0] = self.mode
        context.window_manager.modal_handler_add(self)
        context.workspace.status_text_set(self.prompt)
        redraw()
        return {"RUNNING_MODAL"}

    def _again(self) -> dict:
        return {}

    def _end(self, context) -> set:
        PICKING[0] = ""
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, RuntimeError):
            pass
        redraw()
        return {"FINISHED"}

    def cancel(self, context):
        self._end(context)

    def _ray(self, event):
        r = self._region
        m = (event.mouse_x - r.x, event.mouse_y - r.y)
        if not (0 <= m[0] < r.width and 0 <= m[1] < r.height):
            return None
        rv3d = self._area.spaces.active.region_3d
        return (view3d_utils.region_2d_to_origin_3d(r, rv3d, m), view3d_utils.region_2d_to_vector_3d(r, rv3d, m))

    def modal(self, context, event):
        d = form(context)
        if d is None or event.type in {"ESC", "RET", "NUMPAD_ENTER", "RIGHTMOUSE"} and event.value == "PRESS":
            return self._end(context)
        if event.type in {"BACK_SPACE", "DEL"} and event.value == "PRESS":
            self._back(d)
            redraw()
            return {"RUNNING_MODAL"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"PASS_THROUGH"} if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "MOUSEMOVE",
                                                      "INBETWEEN_MOUSEMOVE", "TIMER"} else {"RUNNING_MODAL"}
        ray = self._ray(event)
        if ray is None:                               # a click beside the view (the window itself): not ours
            return {"PASS_THROUGH"}
        done = self._click(context, d, *ray)
        redraw()
        return self._end(context) if done else {"RUNNING_MODAL"}

    def _back(self, d) -> None:
        pass


def toggle_at(d, origin, direction) -> str:
    """The copy of the preview a ray meets first: left out, or taken in again. Its key ('' = none met)."""
    best = None
    for s in pattern.places_of(bpy.context.scene, pattern.settings_of(d), Vector(d.foot), tuple(d.size), d.on_ground):
        t = core.hit(s, tuple(d.size), origin, direction)
        if t is not None and (best is None or t < best[0]):
            best = (t, s.key)
    if best is None:
        return ""
    out = out_keys(d.out)
    out ^= {best[1]}
    d.out = " ".join(sorted(out))
    return best[1]


class FRESING_OT_pattern_leave_out(_Picker, bpy.types.Operator):
    """Click copies in the view to leave them out (their outline turns red); click one again to take it in. Enter, Esc or
    a right-click ends it"""

    bl_idname = "fresing.pattern_leave_out"
    bl_label = "Leave out by clicking"

    prompt = "Click a copy's outline to leave it out, again to take it in (Enter ends)"
    mode = "OUT"

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        return self._start(context)

    def _click(self, context, d, o, v) -> bool:
        toggle_at(d, o, v)
        return False


def _floor_hit(scene, o, v):
    z = place.floor_z(scene)
    if abs(v.z) < 1e-9 or (z - o.z) / v.z <= 0:
        return None
    return o + v * ((z - o.z) / v.z)


def set_line(d, points, where: str) -> None:
    d.line = json.dumps([[round(float(c), 6) for c in p] for p in points])
    d.line_from = where
    d.layout = "LINE"
    redraw()


def edge_points(context, ob, face: int, point) -> list:
    """The two ends (world) of the straight edge nearest the click."""
    from mathutils import geometry
    ev = ob.evaluated_get(context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        if face < 0 or face >= len(me.polygons):
            return []
        W = ev.matrix_world
        edges = place._outline(ob, me, face)
        best = None
        for a, b in edges:
            va, vb = W @ me.vertices[a].co, W @ me.vertices[b].co
            if (vb - va).length < 1e-9:
                continue
            q, t = geometry.intersect_point_line(Vector(point), va, vb)
            q = va if t < 0 else vb if t > 1 else q
            far = (Vector(point) - q).length
            if best is None or far < best[0]:
                best = (far, (a, b))
        if best is None:
            return []
        a, b = place._straight(me, edges, best[1])
        va, vb = W @ me.vertices[a].co, W @ me.vertices[b].co
        return [va, vb] if tuple(va) <= tuple(vb) else [vb, va]
    finally:
        ev.to_mesh_clear()


class FRESING_OT_pattern_line(_Picker, bpy.types.Operator):
    """The line the copies stand on: draw it by clicking points on the ground, or click a straight edge of a part (a
    quay's or deck's side, a rail). Backspace takes the last point off; Enter, Esc or a right-click ends it"""

    bl_idname = "fresing.pattern_line"
    bl_label = "Draw the line"

    way: EnumProperty(items=[("DRAW", "Draw", "Click points on the ground"),
                             ("EDGE", "Edge", "Click a straight edge of a part")], options={"SKIP_SAVE"},
                      description="Draw the line, or take an edge")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    @classmethod
    def description(cls, context, properties):
        if properties.way == "EDGE":
            return ("Click a straight edge of a part in the view (a quay's or deck's side, a rail): the copies stand along "
                    "it. Esc or a right-click cancels")
        return ("Click points on the ground in the view: the copies stand along the line through them. Backspace takes the "
                "last point off; Enter or a right-click ends it")

    def _again(self) -> dict:
        return {"way": self.way}

    def invoke(self, context, event):
        self.mode = self.way
        self.prompt = ("Click a straight edge of a part (Esc cancels)" if self.way == "EDGE" else
                       "Click the points of the line on the ground (Backspace: one back, Enter: done)")
        self._points = []
        return self._start(context)

    def _back(self, d) -> None:
        if self.way == "DRAW" and self._points:
            self._points.pop()
            set_line(d, self._points, "drawn")

    def _click(self, context, d, o, v) -> bool:
        scene = context.scene
        hit, loc, _n, face, ob, _m = pattern.cast(scene, context.evaluated_depsgraph_get(), o, v)
        if self.way == "EDGE":
            real = bpy.data.objects.get(ob.name) if hit and ob is not None and ob.type == "MESH" else None
            pts = edge_points(context, real, face, loc) if real is not None else []
            if not pts:
                self.report({"INFO"}, "No part there: click a straight edge of a part (Esc cancels)")
                return False
            set_line(d, pts, f"edge of {pattern.name_of(real)}, {ut.m((pts[1] - pts[0]).length, 2)}")
            return True
        p = Vector(loc) if hit else _floor_hit(scene, o, v)
        if p is None:
            self.report({"INFO"}, "No ground there")
            return False
        self._points.append(tuple(p))
        set_line(d, self._points, "drawn")
        return False


_ITEMS: list = []


def line_choices(scene) -> list:
    """[(id, name, how to get its points)] of the lines this scene has: roads and curves."""
    out = []
    try:
        from . import maker_roads
        for k, r in enumerate(maker_roads.roads(scene)):
            out.append((f"ROAD:{k}", str(r.id or f"road {k + 1}").capitalize(),
                        lambda r=r: _road_points(scene, r)))
    except Exception as exc:  # noqa: BLE001 - no terrain here
        print("Fresing Render: pattern: roads not listed:", exc)
    for ob in scene.objects:
        if ob.type == "CURVE" and ob.visible_get():
            out.append((f"CURVE:{ob.name}", ob.name, lambda ob=ob: curve_points(ob)))
    return out


def _road_points(scene, r) -> list:
    """A road's middle line with its own heights, a point about every metre."""
    import numpy as np
    from ..core import roads
    xy = np.asarray(r.line().xy, dtype=float)
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    z = roads._cr(np.asarray(r.levels, dtype=float), far / max(far[-1], 1e-9) * (len(r.levels) - 1))
    keep = sorted(set(range(0, len(xy), 4)) | {len(xy) - 1})
    return [(float(xy[k][0]), float(xy[k][1]), float(z[k])) for k in keep]


def curve_points(ob) -> list:
    """The points of a curve's first spline as it is drawn (world; a NURBS one: its control points)."""
    from mathutils.geometry import interpolate_bezier
    if not len(ob.data.splines):
        return []
    sp = ob.data.splines[0]
    if sp.type == "BEZIER":
        bp = list(sp.bezier_points)
        out = [bp[0].co.copy()] if bp else []
        for a, b in list(zip(bp, bp[1:])) + ([(bp[-1], bp[0])] if sp.use_cyclic_u and len(bp) > 1 else []):
            out += interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, max(2, sp.resolution_u + 1))[1:]
    else:
        out = [Vector(p.co[:3]) for p in sp.points]
        if sp.use_cyclic_u and len(out) > 2:
            out.append(out[0].copy())
    return [ob.matrix_world @ p for p in out]


def _choice_items(_self, context):
    _ITEMS[:] = [(i, n, f"The copies stand along '{n}'") for i, n, _p in line_choices(context.scene)] \
        or [("NONE", "No road or curve in this project", "Draw a line or pick an edge instead")]
    return _ITEMS


class FRESING_OT_pattern_line_from(bpy.types.Operator):
    """Takes a road of the ground or a curve in the project as the line the copies stand on"""

    bl_idname = "fresing.pattern_line_from"
    bl_label = "Road or curve"
    bl_property = "what"

    what: EnumProperty(name="Line", items=_choice_items, description="The road or curve")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        d = form(context)
        got = next((c for c in line_choices(context.scene) if c[0] == self.what), None)
        if d is None or got is None:
            return {"CANCELLED"}
        pts = got[2]()
        if len(pts) < 2:
            self.report({"WARNING"}, f"'{got[1]}' has no line in it")
            return {"CANCELLED"}
        set_line(d, pts, got[1])
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# a pattern's copies
# ---------------------------------------------------------------------------

def picked(context) -> tuple:
    """(pattern, copy) of the selected copy, or (None, None)."""
    ob = context.view_layer.objects.active
    if ob is None or not ob.select_get():
        ob = next(iter(context.selected_objects), None)
    return pattern.of_copy(context.scene, ob)


def _named(context, name: str) -> tuple:
    return pattern.of_copy(context.scene, bpy.data.objects.get(name)) if name else picked(context)


class FRESING_OT_pattern_select(bpy.types.Operator):
    """Shows this pattern's settings below and selects its original in the view"""

    bl_idname = "fresing.pattern_select"
    bl_label = "Pick this pattern"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        s = context.scene.fresing
        i = next((i for i, p in enumerate(s.patterns) if p.key == self.key), None)
        if i is None:
            return {"CANCELLED"}
        s.pattern_index = i
        _select_only(context, s.patterns[i].source)
        return {"FINISHED"}


class FRESING_OT_pattern_working(bpy.types.Operator):
    """Makes this light copy a working copy: it gets its own parts and joints where it stands, and stays in the pattern"""

    bl_idname = "fresing.pattern_working"
    bl_label = "Make this one a working copy"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})            # the copy (else the selected one)
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})             # a pattern: all its light copies

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    @classmethod
    def description(cls, context, properties):
        if properties.key:
            return "Makes every light copy of this pattern a working copy with its own parts and joints, where it stands"
        return cls.__doc__

    def execute(self, context):
        scene = context.scene
        p, c = (pattern.find(scene, self.key), None) if self.key else _named(context, self.name)
        if p is None or (c is not None and c.kind != pattern.LIGHT):
            _say(self, context, "Select a light copy first", "WARNING")
            return {"CANCELLED"}
        keys = [c.key] if c is not None else [x.key for x in p.copies if x.kind == pattern.LIGHT]
        pk = p.key
        try:
            n = pattern.make_working(scene, p, keys)
        except RuntimeError as exc:
            _say(self, context, str(exc), "WARNING")
            return {"CANCELLED"}
        p = pattern.find(scene, pk)
        if len(keys) == 1:
            _select_only(context, next(x.ob for x in p.copies if x.key == keys[0]))
        _say(self, context, f"{plural(n, 'working copy', 'working copies')} made: own parts and joints now")
        return {"FINISHED"}


class FRESING_OT_pattern_take_out(bpy.types.Operator):
    """Takes this copy out of the pattern: it stays where it is as a model of its own (a light copy gets its own parts and
    joints first), and changing the pattern leaves it alone"""

    bl_idname = "fresing.pattern_take_out"
    bl_label = "Take it out of the pattern"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        p, c = _named(context, self.name)
        if c is None:
            _say(self, context, "Select a copy of a pattern first", "WARNING")
            return {"CANCELLED"}
        try:
            ob = pattern.take_out(context.scene, p, c.key)
        except RuntimeError as exc:
            _say(self, context, str(exc), "WARNING")
            return {"CANCELLED"}
        from . import ops_place
        if ob is not None:
            ops_place.set_lock(ob, False)
            _select_only(context, ob)
            _say(self, context, f"'{pattern.name_of(ob)}' is a model of its own now")
        return {"FINISHED"}


class FRESING_OT_pattern_skip(bpy.types.Operator):
    """Removes this copy and keeps its place in the pattern empty. Put back in 2 Structure > Patterns brings it back"""

    bl_idname = "fresing.pattern_skip"
    bl_label = "Leave this one out"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        p, c = _named(context, self.name)
        if c is None:
            _say(self, context, "Select a copy of a pattern first", "WARNING")
            return {"CANCELLED"}
        try:
            pattern.leave_out(context.scene, p, [c.key])
        except RuntimeError:
            _say(self, context, "This copy has your own work on it (a pose, a colour, a label): take it out of the pattern, "
                                "or remove it with Remove…", "WARNING")
            return {"CANCELLED"}
        _say(self, context, "Left out: Put back in 2 Structure > Patterns brings it back")
        return {"FINISHED"}


class FRESING_OT_pattern_put_back(bpy.types.Operator):
    """Puts a copy on every place of this pattern that was left out"""

    bl_idname = "fresing.pattern_put_back"
    bl_label = "Put back"
    bl_options = {"REGISTER", "UNDO"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        p = pattern.find(context.scene, self.key)
        if p is None:
            return {"CANCELLED"}
        try:
            n = pattern.put_back(context.scene, p)
        except RuntimeError as exc:
            _say(self, context, str(exc), "WARNING")
            return {"CANCELLED"}
        _say(self, context, f"{plural(n, 'copy', 'copies')} put back")
        return {"FINISHED"}


class FRESING_OT_pattern_remove(bpy.types.Operator):
    """Removes this pattern: its light copies go. Working copies go too, or stay as models of their own – the window asks
    which. The original stays"""

    bl_idname = "fresing.pattern_remove"
    fr_form = "popup"                         # one question with one click
    bl_label = "Remove pattern…"
    bl_options = {"REGISTER", "UNDO"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    keep_working: BoolProperty(name="Keep the working copies as models of their own", default=True,
                               description="Off: the working copies are removed too, with the work done on them")

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        p = pattern.find(context.scene, self.key)
        if p is None:
            return {"CANCELLED"}
        if not pattern.tally(p)[pattern.WORKING]:
            return self.execute(context)
        return context.window_manager.invoke_props_dialog(self, width=360, title="Remove this pattern?",
                                                          confirm_text="Remove")

    def draw(self, context):
        p = pattern.find(context.scene, self.key)
        if p is not None:
            self.layout.label(text=f"{p.name}: {pattern.words(p)}")
        self.layout.prop(self, "keep_working")

    def execute(self, context):
        p = pattern.find(context.scene, self.key)
        if p is None:
            return {"CANCELLED"}
        name = p.name
        pattern.remove_pattern(context.scene, p, self.keep_working)
        _say(self, context, f"Pattern '{name}' removed")
        return {"FINISHED"}


CLASSES = (FRESING_OT_pattern, FRESING_OT_pattern_leave_out, FRESING_OT_pattern_line, FRESING_OT_pattern_line_from,
           FRESING_OT_pattern_select, FRESING_OT_pattern_working, FRESING_OT_pattern_take_out, FRESING_OT_pattern_skip,
           FRESING_OT_pattern_put_back, FRESING_OT_pattern_remove)
