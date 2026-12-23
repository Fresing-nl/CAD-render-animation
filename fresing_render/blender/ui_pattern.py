"""What Pattern… (task 0798) shows: its window, the outlines and arrows in the 3D view while the window is open, and
2 Structure > Patterns (every pattern: its numbers, Change…, a copy on its own). The rules: ``pattern.py``."""

from __future__ import annotations

import bpy
from mathutils import Matrix, Vector

from . import pattern, ui_colours
from . import units_fields as UF
from ..core import colours as C
from ..core import pattern as core
from ..core import ui_colours as U
from ..core import units_text as ut
from ..core.words import plural
from .ui import _Panel, big, gap, header_status, hint, missing, steps, wrap

PANEL = "FRESING_PT_patterns"
OUT_DARK, OUT_LIGHT = (1.0, 0.35, 0.3), (0.78, 0.1, 0.08)      # a copy left out: red
MAX_BOXES = 2000                                               # outlines drawn


# ---------------------------------------------------------------------------
# the window
# ---------------------------------------------------------------------------

def _measure_row(layout, d) -> None:
    row = layout.row(align=True)
    row.prop_enum(d, "measure", "MIDDLES")
    row.prop_enum(d, "measure", "GAP")
    row.prop_enum(d, "measure", "TOTAL", text="Spread evenly" if d.layout == "LINE" else "Total length")


def _direction(layout, d, text: str) -> None:
    row = layout.row(align=True)
    row.label(text=text)
    row.prop(d, "axis", expand=True)
    layout.prop(d, "angle")


DIST = {"MIDDLES": "Distance", "GAP": "Free space", "TOTAL": "Total length"}


def draw_window(layout, context, op) -> None:
    from . import ops_pattern
    d = op.properties
    scene = context.scene
    src = bpy.data.objects.get(d.source)
    if src is None:
        missing(layout, context, "The original is not there any more: close this window")
        return
    col = layout.column(align=True)
    col.label(text="What the copies are")
    row = col.row(align=True)
    row.scale_y = 1.2
    row.prop(d, "kind", expand=True)
    n = ops_pattern.number(d)
    if d.kind == "WORKING":
        text = (f"Own parts and joints: pose, paint and animate each. {plural(n * d.per_copy, 'object')} more "
                f"in the project ({d.per_copy} each).")
    else:
        text = (f"They show the original: its looks, its pose, what is hidden – also when its joints move. "
                f"{plural(n, 'object')} more in the project (working copies: {n * d.per_copy}).")
    hint(col, context, text)
    gap(layout)
    layout.row(align=True).prop(d, "layout", expand=True)
    col = layout.column(align=True)
    if d.layout == "LINE":
        col.operator_context = "INVOKE_DEFAULT"
        row = col.row(align=True)
        row.operator("fresing.pattern_line", text="Draw", icon="GREASEPENCIL",
                     depress=ops_pattern.PICKING[0] == "DRAW").way = "DRAW"
        row.operator("fresing.pattern_line", text="Pick an edge", icon="EYEDROPPER",
                     depress=ops_pattern.PICKING[0] == "EDGE").way = "EDGE"
        row.operator_menu_enum("fresing.pattern_line_from", "what", text="Road or curve")
        length = core.line_length(pattern.line_points(d.line))
        col.label(text=f"Line: {ut.m(length, 2)} long ({d.line_from})" if length else "No line yet", icon="CURVE_PATH")
    col.separator()
    if d.layout == "CIRCLE":
        col.prop(d, "count", text="Number (with the original)")
        UF.prop(col, d, "radius", text="Radius")
        col.prop(d, "sweep")
        col.prop(d, "angle", text="Middle lies at")
        col.prop(d, "turn_with")
    else:
        _measure_row(col, d)
        line = d.layout == "LINE"
        row = col.row(align=True)
        row.enabled = not line or d.measure == "TOTAL"
        row.prop(d, "count", text="Number of copies" if line else
                 "Number in a row" if d.layout == "GRID" else "Number (with the original)")
        row = col.row(align=True)
        row.enabled = not (line and d.measure == "TOTAL")
        UF.prop(row, d, "dist", text=DIST["MIDDLES" if line and d.measure == "TOTAL" else d.measure])
        if d.layout == "GRID":
            col.separator()
            col.prop(d, "count2")
            UF.prop(col, d, "dist2", text={"MIDDLES": "Between rows", "GAP": "Free space between rows",
                                           "TOTAL": "Total width"}[d.measure])
        col.separator()
        if line:
            UF.prop(col, d, "offset", text="Beside the line")
            col.prop(d, "turn_with", text="Turn with the line")
            col.prop(d, "turn")
        else:
            _direction(col, d, "Along")
    gap(layout)
    col = layout.column(align=True)
    col.prop(d, "on_ground")
    row = col.row(align=True)
    row.operator_context = "INVOKE_DEFAULT"
    out = len(ops_pattern.out_keys(d.out))
    row.operator("fresing.pattern_leave_out", text="Leave out by clicking" + (f" ({out} out)" if out else ""),
                 icon="RESTRICT_SELECT_OFF", depress=ops_pattern.PICKING[0] == "OUT")
    gap(layout)
    text, alert = result_line(scene, d, n)          # one place for the result and every warning: nothing moves
    wrap(layout, context, text, icon="ERROR" if alert else "CHECKMARK", alert=alert)
    if d.key:
        row = layout.row()
        row.prop(d, "remove_worked")


def result_line(scene, d, n: int) -> tuple:
    """(what the values make, is it a warning)."""
    s = pattern.settings_of(d)
    size = tuple(d.size)
    why = core.problem(s, size)
    if not why and d.kind == "WORKING" and d.no_working:
        why = f"No working copies: {d.no_working}. Choose Light copies"
    if why:
        return why, True
    if d.key and not d.remove_worked:
        from . import ops_pattern
        n_lost = _worked_lost(scene, d, s, ops_pattern.out_keys(d.out))
        if n_lost:
            return (f"{plural(n_lost, 'working copy', 'working copies')} with your own work would go: tick below that "
                    "they may, or keep the number"), True
    over = core.overlap(s, size)
    if over > 1e-3:
        return f"{plural(n, 'copy', 'copies')} – neighbours stand {ut.mm(over)} in each other", True
    text = plural(n, "copy", "copies")
    if d.layout == "ROW":
        ext = core.extent(size, core.direction(d.axis, d.angle))
        p = abs(core.pitch(d.dist, d.measure, d.count, ext))
        text += f", {ut.m(p * (d.count - 1) + ext, 2)} from end to end"
    return text, False


_LOST = {"key": None, "n": 0}


def _worked_lost(scene, d, s: dict, out: set) -> int:
    """How many worked-on copies a Change would take (kept per values: the drawing asks at every redraw)."""
    key = (d.key, repr(sorted((k, v) for k, v in s.items())), tuple(sorted(out)), len(bpy.data.objects))
    if _LOST["key"] != key:
        p = pattern.find(scene, d.key)
        lost = pattern.losing(scene, p, s, out=out) if p is not None else []
        _LOST.update(key=key, n=len(pattern.worked_on(scene, p, lost)) if lost else 0)
    return _LOST["n"]


# ---------------------------------------------------------------------------
# the outlines in the 3D view
# ---------------------------------------------------------------------------

_DRAW = {"handle": None, "key": None, "lines": None, "drawn": 0}


def preview(scene, d) -> dict:
    """What the view draws for the window's values: {"boxes": points of the copies, "out": of those left out,
    "original": …, "line": …} (pairs of points)."""
    from . import ops_pattern
    s = pattern.settings_of(d)
    size, foot = tuple(d.size), Vector(d.foot)
    out = ops_pattern.out_keys(d.out)
    res = {"boxes": [], "out": [], "original": core.box_lines(core.Slot("0", tuple(foot)), size), "line": []}
    pts = s["line"]
    if s["layout"] == "LINE":
        for a, b in zip(pts, pts[1:]):
            res["line"] += [a, b]
    if not core.problem(s, size):
        for sl in pattern.places_of(scene, s, foot, size, d.on_ground)[:MAX_BOXES]:
            res["out" if sl.key in out else "boxes"] += core.box_lines(sl, size)
    return res


def _draw_view() -> None:
    from . import ops_pattern
    d = ops_pattern.form()
    if d is None or not d.source:
        return
    context = bpy.context
    area = getattr(context, "area", None)
    if area is None or getattr(context, "window", None) is None:
        return
    from . import ops_setup
    if ops_setup.tab_of(context.window):               # the window's own 3D view shows its page
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        scene = context.scene
        key = tuple(repr(getattr(d, k)) for k in (*core.DEFAULTS, "out", "on_ground")) + (tuple(d.foot), tuple(d.size))
        if _DRAW["key"] != key:
            _DRAW["key"], _DRAW["lines"] = key, preview(scene, d)
        L = _DRAW["lines"]
        pal = ui_colours.palette()
        main = C.floats(pal.app.line)
        red = U.pick(pal.ground, OUT_DARK, OUT_LIGHT)
        shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        vp = gpu.state.viewport_get()
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("LESS_EQUAL")
        shader.bind()
        shader.uniform_float("viewportSize", (vp[2], vp[3]))
        for name, colour, width in (("original", (*main, 0.45), 1.5), ("line", (*main, 0.8), 3.0),
                                    ("boxes", (*main, 1.0), 2.0), ("out", (*red, 0.8), 1.5)):
            if L[name]:
                shader.uniform_float("lineWidth", width)
                shader.uniform_float("color", colour)
                batch_for_shader(shader, "LINES", {"pos": [tuple(p) for p in L[name]]}).draw(shader)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
        _DRAW["drawn"] += 1
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


# ---------------------------------------------------------------------------
# the arrows: the distance (at the first copy), the number (at the last one), the radius
# ---------------------------------------------------------------------------

_DRAG = {"acc": {}, "base": {}}       # metres each arrow was moved in this drag; the values when it began


def handles(d) -> dict:
    """{name: (where, direction)} of the arrows for the window's values."""
    s = core.full(pattern.settings_of(d))
    size, foot = tuple(d.size), Vector(d.foot)
    if core.problem(s, size) or s["layout"] == "LINE":
        return {}
    mid = Vector((0.0, 0.0, size[2] / 2.0))
    if s["layout"] == "CIRCLE":
        u = Vector(core.direction("X", s["angle"]))
        return {"radius": (foot + u * s["radius"] + mid, u)}
    u = Vector(core.direction(s["axis"], s["angle"]))
    out = {}
    lots = [("dist", "count", u, s["count"], s["dist"])]
    if s["layout"] == "GRID":
        lots.append(("dist2", "count2", Vector(core.side(s["axis"], s["angle"])), s["count2"], s["dist2"]))
    for dist, count, v, n, value in lots:
        ext = core.extent(size, v)
        p = core.pitch(value, s["measure"], n, ext)
        way = v if p >= 0 else -v
        end = foot + v * p * (n - 1) + way * (ext * 0.6) + mid
        if n > 1:
            out[dist] = (foot + v * p + mid, way)
        out[count] = (end, way)
    return out


def drag(d, name: str, base: dict, metres: float) -> None:
    """An arrow moved by ``metres`` from where the drag began (``base``: the values then)."""
    if name == "radius":
        d.radius = max(0.0, base["radius"] + metres)
        return
    second = name.endswith("2")
    dist, count = ("dist2", "count2") if second else ("dist", "count")
    u = core.side(d.axis, d.angle) if second else core.direction(d.axis, d.angle)
    ext = core.extent(tuple(d.size), u)
    n = base[count]
    p = core.pitch(base[dist], d.measure, n, ext)
    if name == dist:
        q = abs(p) + metres
        setattr(d, dist, core.value_of(max(q, 0.0) * (-1.0 if p < 0 else 1.0), d.measure, n, ext))
        return
    if abs(p) < 1e-6:
        return
    m = max(1, min(core.MAX_COPIES, n + round(metres / abs(p))))
    if m != getattr(d, count):
        setattr(d, count, m)
        if d.measure == "TOTAL":                      # more of them at the same distance: the row gets longer
            setattr(d, dist, core.value_of(p, "TOTAL", m, ext))


def _get(name: str):
    return lambda: _DRAG["acc"].get(name, 0.0)


def _set(name: str):
    def setter(value):
        from . import ops_pattern
        d = ops_pattern.form()
        if d is None or not _DRAG["base"]:
            return
        _DRAG["acc"][name] = value
        drag(d, name, _DRAG["base"], _DRAG["acc"][name])
    return setter


ARROW_LENGTH = 1.0                                   # of Blender's gizmo size (75 px): the same on the screen at any zoom
ARROWS = ("dist", "count", "dist2", "count2", "radius")


class FRESING_GGT_pattern(bpy.types.GizmoGroup):
    bl_idname = "FRESING_GGT_pattern"
    bl_label = "Pattern"
    bl_space_type = "VIEW_3D"
    bl_region_type = "WINDOW"
    bl_options = {"3D", "PERSISTENT"}

    @classmethod
    def poll(cls, context):
        try:
            from . import ops_pattern, ops_setup
            return (ops_pattern.form(context) is not None and not ops_pattern.PICKING[0]
                    and not ops_setup.tab_of(context.window))
        except Exception:  # noqa: BLE001 - a gizmo's poll must never fail
            return False

    def setup(self, context):
        self.items = {}
        for name in ARROWS:
            gz = self.gizmos.new("GIZMO_GT_arrow_3d")
            gz.draw_style = "BOX" if name.startswith("count") else "NORMAL"
            gz.length = ARROW_LENGTH
            gz.target_set_handler("offset", get=_get(name), set=_set(name))
            gz.alpha, gz.alpha_highlight = 0.9, 1.0
            gz.color_highlight = (1.0, 1.0, 1.0)
            gz.use_draw_modal = True
            self.items[name] = gz

    def draw_prepare(self, context):
        from . import ops_pattern
        if any(g.is_modal for g in self.items.values()):
            return
        d = ops_pattern.form(context)
        got = handles(d) if d is not None else {}
        _DRAG["acc"] = {}
        _DRAG["base"] = {k: getattr(d, k) for k in ARROWS} if d is not None else {}
        colour = C.floats(ui_colours.palette().app.line)
        for name, gz in self.items.items():
            gz.hide = name not in got
            if name in got:
                p, v = got[name]
                gz.color = colour
                gz.matrix_basis = Matrix.Translation(p) @ v.to_track_quat("Z", "Y").to_matrix().to_4x4()


# ---------------------------------------------------------------------------
# 2 Structure > Patterns
# ---------------------------------------------------------------------------

ICONS = {"ROW": "MOD_ARRAY", "GRID": "MESH_GRID", "CIRCLE": "MESH_CIRCLE", "LINE": "CURVE_PATH"}


def draw_copy(layout, context, p, c) -> None:
    """The buttons for one picked copy (the panel, the right-click menu)."""
    name = c.ob.name
    if c.kind == pattern.LIGHT:
        layout.operator("fresing.pattern_working", text="Make this one a working copy", icon="DUPLICATE").name = name
    layout.operator("fresing.pattern_take_out", text="Take it out of the pattern", icon="UNLINKED").name = name
    layout.operator("fresing.pattern_skip", text="Leave this one out", icon="X").name = name


class FRESING_PT_patterns(_Panel, bpy.types.Panel):
    bl_label = "Patterns"
    bl_parent_id = "FRESING_PT_structure"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_ARRAY")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.patterns)
        header_status(self.layout, str(n) if n else "none")

    def draw(self, context):
        from . import ops_pattern, place
        layout = self.layout
        s = context.scene.fresing
        steps(layout, context, ["Select a machine, sub-assembly or part, then press Pattern…",
                                "Type or drag the number and the distance: the outlines show where the copies come",
                                "Press Make. Change… opens it again later"],
              key="fr_how_patterns", used=bool(len(s.patterns)))
        layout.operator_context = "INVOKE_DEFAULT"
        src = place.target(context)
        big(layout, "fresing.pattern", "Pattern…" if src is None else f"Pattern of {pattern.name_of(src)}…",
            "MOD_ARRAY")
        if not len(s.patterns):
            return
        gap(layout)
        col = layout.column(align=True)
        cur = min(max(s.pattern_index, 0), len(s.patterns) - 1)
        for i, p in enumerate(s.patterns):
            col.operator("fresing.pattern_select", text=p.name, icon=ICONS[p.layout], depress=i == cur).key = p.key
        p = s.patterns[cur]
        box = layout.column(align=True)
        box.prop(p, "name", text="Name")
        t = pattern.tally(p)
        box.label(text=pattern.words(p) + (f", {t[pattern.OUT]} left out" if t[pattern.OUT] else ""))
        row = box.row(align=True)
        row.operator("fresing.pattern", text="Change…", icon="PREFERENCES").key = p.key
        sub = row.row(align=True)
        sub.enabled = bool(t[pattern.OUT])
        sub.operator("fresing.pattern_put_back", text="Put back", icon="LOOP_BACK").key = p.key
        row = box.row(align=True)
        row.enabled = bool(t[pattern.LIGHT])
        row.operator("fresing.pattern_working", text="Make all working copies", icon="DUPLICATE").key = p.key
        box.operator("fresing.pattern_remove", text="Remove pattern…", icon="TRASH").key = p.key
        gap(layout)
        q, c = ops_pattern.picked(context)
        if c is None:
            hint(layout, context, "Click a copy in the view to change only that one.")
        else:
            col = layout.column(align=True)
            col.label(text=f"Picked: {'light' if c.kind == pattern.LIGHT else 'working'} copy of "
                           f"{pattern.name_of(q.source)}")
            draw_copy(col, context, q, c)
        hint(layout, context, "Light copies follow the original in everything. They are not in the clash check, the web 3D "
                              "model and mesh exports, and are not copied to another project: use working copies there.")


PANELS = (FRESING_PT_patterns,)
CLASSES = (FRESING_GGT_pattern,)


def register():
    if _DRAW["handle"] is None and not bpy.app.background:
        _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_view, (), "WINDOW", "POST_VIEW")


def unregister():
    if _DRAW["handle"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        _DRAW["handle"] = None
