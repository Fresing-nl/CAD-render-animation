"""The Outdoor tab's **Water** step (task 0631c; brief ``tasks/0631-water.md``): draw a pond, draw a river, fill a lake,
pick a body and change it, drag a lake's or pond's level. The numbers are ``core/water.py``'s
(``tasks/0631/WATER-API.md``), the scene's objects 0631b's (``maker_water.add`` / ``move`` / ``remove``); this file only
turns clicks into those calls. The page is ``ui_maker_water.py``.

**The tools** work in the Surroundings maker's view (``maker_window``), on the ground (``Terrain.ray``):

| Tool | Id | Clicks |
| --- | --- | --- |
| Draw a pond | ``fresing.water_draw`` kind POND | the outline's corners; the first point again, or Enter, closes it (3 points at least) |
| Draw a river | ``fresing.water_draw`` kind RIVER | points along its way, downstream; Enter ends it (2 points at least) |
| Fill a lake | ``fresing.water_draw`` kind LAKE | one click in a hollow: it fills to ``FILL`` of the way up to where it would run over |
| Drag the level | ``fresing.water_level_drag`` | press near the picked lake / pond and drag: the water stands at the height of the ground under the mouse |

Backspace takes the last point back; Esc (or a right click) drops the points, a second Esc stops; the view's
navigation passes through; a click on the page passes too. **Undo** (CLAUDE.md 8, task 0565): the tools change the
project on their own clicks and let Ctrl+Z through, so each pushes ONE undo step after a finished change
(``ops_panels.undo_step``) and has no ``UNDO`` flag. While points are half drawn or a level is being dragged, Ctrl+Z
is swallowed.

**One plain function per change** (``draw_pond``, ``draw_river``, ``fill_lake``, ``set_level``, ``remove``): the tools,
the page's fields, tests and the PC check (0631d) run the very same code. A refusal is a ``water.WaterError`` with a
plain sentence; the page shows the last one on its message row (``said``).
"""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import terrain as T
from ..core import units
from ..core import water as W
from . import maker_window

FILL = 0.75                      # a new lake fills this share of the way from the click's ground to its spill level
SPILL_MARGIN = 0.02              # m: a dragged lake stays this much under the level where it would run over
CLOSE_PX = 14                    # a pond's click this near its first point (pixels) closes it
LIFT = 0.15                      # m: the drawn line stands this much over the ground
STEP_M = 0.01                    # m: a dragged level moves in whole centimetres
NAVIGATE = {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE", "TRACKPADPAN",
            "TRACKPADZOOM", "MOUSEROTATE", "MOUSESMARTZOOM"}
MOVES = {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}
UNDO_KEYS = {"Z", "Y"}
WORDS = {
    "POND": "Click the pond's outline, corner by corner · the first point again or Enter closes it · "
            "Backspace: back · Esc stops",
    "RIVER": "Click along the river's way, downstream · Enter ends it · Backspace: back · Esc stops",
    "LAKE": "Click in a hollow of the ground: it fills with water · Esc stops",
}
NAMES = {"pond": "Pond", "lake": "Lake", "river": "River"}
ICONS = {"pond": "MESH_CIRCLE", "lake": "MOD_FLUIDSIM", "river": "MOD_OCEAN"}
COLOURS = {"POND": (0.35, 0.75, 1.0), "RIVER": (0.25, 0.55, 1.0), "LAKE": (0.3, 0.65, 1.0)}

_TOOL = {"op": None, "line": [], "closed": False, "kind": "", "handle": None}
SAID = {"text": "", "bad": False, "t": 0}   # the page's message row: the last change's words (and on which terrain)


def _mw():
    from . import maker_water
    return maker_water


def _mt():
    from . import maker_terrain
    return maker_terrain


def _push(message: str) -> None:
    from . import ops_panels
    ops_panels.undo_step(message)


def say(text: str, bad: bool = False, scene=None) -> None:
    """The page's message row (always drawn: the panel stays still). Kept for the terrain it was said about: another
    project (or the terrain made again) shows its own state (``said``)."""
    t = terrain(scene if scene is not None else bpy.context.scene) if text else None
    SAID.update(text=" ".join(str(text).split()), bad=bool(bad), t=id(t) if t is not None else 0)


def said(scene) -> tuple[str, bool]:
    """(the last change's words, red) when they were said about this scene's terrain, else ("", False)."""
    if not SAID["text"]:
        return "", False
    t = terrain(scene)
    if t is None or id(t) != SAID["t"]:
        return "", False
    return SAID["text"], SAID["bad"]


def _show(v: float, kind: str = "distance") -> str:
    try:
        return units.show(v, kind)
    except Exception:  # noqa: BLE001
        return f"{v:.2f} m"


# --------------------------------------------------------------------------------------------------------------------
# what is there, what is picked

def terrain(scene):
    try:
        return _mt().current(scene)
    except Exception:  # noqa: BLE001 – a terrain that cannot be read: no water step
        return None


def bodies(scene) -> list:
    """The scene's water stamps in the terrain's order ([] without a terrain)."""
    t = terrain(scene)
    return [st for st in t.stamps if isinstance(st, W._Body)] if t is not None else []


def picked(scene):
    """The picked water stamp (``FRMaker.water_pick``), or None (nothing picked, or it went – undo, Remove)."""
    sid = scene.fresing.maker.water_pick
    if not sid:
        return None
    t = terrain(scene)
    st = t.stamp(sid) if t is not None else None
    return st if isinstance(st, W._Body) else None


def pick(scene, sid: str) -> None:
    mk = scene.fresing.maker
    if mk.water_pick != sid:
        mk.water_pick = sid


def counts(scene) -> str:
    """"2 ponds · 1 river" – the step's state; "" with none."""
    from ..core.words import plural
    n = {}
    for st in bodies(scene):
        n[st.KIND] = n.get(st.KIND, 0) + 1
    return " · ".join(plural(n[k], k) for k in W.KINDS if k in n)


def level_of(st) -> float:
    """A lake's / pond's level; a river's water at its first point (its top)."""
    if isinstance(st, W.River):
        return float(st.water_levels()[0])
    return float(st.level)


def label(st) -> str:
    """One row of the list: "Pond 1 · level 2.40 m"; a river: "River 1 · 64 m, falls 1.2 m"."""
    name = st.id[:1].upper() + st.id[1:]
    if isinstance(st, W.River):
        lv = st.water_levels()
        import numpy as np
        P = np.asarray(st.points, float)
        length = float(np.hypot(*np.diff(P, axis=0).T).sum())
        return f"{name} · {_show(length)}, falls {_show(float(lv[0] - lv[-1]))}"
    return f"{name} · level {_show(float(st.level))}"


def problems(scene, st=None) -> list:
    """Plain words: the picked body's warnings (those that start with its id), else every body's."""
    try:
        words = _mw().warnings(scene)
    except Exception:  # noqa: BLE001
        return []
    if st is None:
        return list(words)
    return [w for w in words if w.startswith(st.id) or f"'{st.id}'" in w]


def sea_words(scene) -> tuple[str, bool]:
    """(the line that says where the sea is, is there a sea) – the sea is set in 5 Scene & Render > Background &
    surroundings, never here (lead item L6: one sea)."""
    try:
        z = _mw().sea_level(scene)
    except Exception:  # noqa: BLE001
        z = None
    if z is None:
        return "No sea – pick Sea or Quay in 5 Scene & Render > Background & surroundings", False
    return f"The sea stands at {_show(float(z))} – set in 5 Scene & Render > Background & surroundings", True


# --------------------------------------------------------------------------------------------------------------------
# the changes – one plain function each (the tools, the page, tests and the PC check call these)

def _need(scene):
    t = terrain(scene)
    if t is None:
        raise W.WaterError("Make the terrain first (Outdoor > 1 Ground area)")
    return t


def draw_pond(scene, points, dig: bool = True, level: float | None = None) -> str:
    """A pond with the clicked outline: its level ``POND_UNDER`` under the lowest ground along it (``pond_level``), dug
    unless ``dig`` is False ("Leave the ground as it is"). Picked; returns its id. No undo step (the caller's)."""
    t = _need(scene)
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) < 1e-6:
        pts = pts[:-1]
    if len(pts) < 3:
        raise W.WaterError("A pond's outline needs at least 3 points")
    lv = W.pond_level(t, pts) if level is None else float(level)
    st = _mw().add(scene, W.Pond(id=W.new_id(t, "pond"), outline=tuple(pts), level=round(lv, 3), dig=bool(dig)))
    pick(scene, st.id)
    return st.id


def draw_river(scene, points, width: float = 6.0, depth: float = 1.0) -> str:
    """A river along the clicked points (downstream), its levels fitted to the ground (``fit_river``: never rising,
    ``BELOW`` under it); one that ends in a lake or pond ends at its level. Picked; returns its id. No undo step."""
    t = _need(scene)
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        raise W.WaterError("A river needs at least 2 points")
    r = W.fit_river(t, pts, width=float(width), depth=float(depth), water=_mw().water(scene))
    st = _mw().add(scene, r)
    pick(scene, st.id)
    return st.id


def fill_lake(scene, x: float, y: float, share: float = FILL) -> str:
    """A lake round (x, y): the hollow there filled ``share`` of the way up to where it would run over
    (``spill_level``). Refused in words when the point is no hollow. Picked; returns its id. No undo step."""
    t = _need(scene)
    lo, hi = W.spill_level(t, float(x), float(y))
    if hi - lo < 0.05:
        raise W.WaterError("There is no hollow here – the water would run away. Lower the ground first (2 Shape, "
                           "the Lower brush), or draw a pond")
    level = round(lo + float(share) * (hi - lo), 3)
    st = _mw().add(scene, W.Lake(id=W.new_id(t, "lake"), seed=(float(x), float(y)), level=level))
    pick(scene, st.id)
    return st.id


def set_level(scene, sid: str, level: float) -> None:
    """A lake's or pond's level (its rivers follow); a river's water at its first point – its whole profile moves by
    the same amount. No undo step."""
    t = _need(scene)
    st = t.stamp(sid)
    if not isinstance(st, W._Body):
        raise W.WaterError(f"There is no water called '{sid}'")
    if isinstance(st, W.River):
        d = float(level) - float(st.levels[0])
        _mw().move(scene, sid, levels=tuple(round(float(v) + d, 4) for v in st.levels))
    else:
        _mw().move(scene, sid, level=round(float(level), 4))


def change(scene, sid: str, **settings) -> None:
    """Any other setting (depth, width, bank, berm, dig) – ``water.move_body``'s rules. No undo step."""
    _need(scene)
    _mw().move(scene, sid, **settings)


def remove(scene, sid: str) -> None:
    """Takes the body away (its object and material too); rivers that ended in it keep their own levels."""
    _need(scene)
    _mw().remove(scene, sid)
    if scene.fresing.maker.water_pick == sid:
        scene.fresing.maker.water_pick = ""


def dragged_level(t, st, x: float, y: float, spill: tuple | None = None) -> float:
    """The level a drag to (x, y) gives: the ground's height there, in whole centimetres; a lake kept between its
    ground and just under its spill level (above it the water would run off the edge). ``spill`` = the lake's
    ``water.spill_level`` read once when the drag starts (it costs ~0.3 s: never per mouse move)."""
    z = round(float(t.height(float(x), float(y))) / STEP_M) * STEP_M
    if isinstance(st, W.Lake):
        if spill is None:
            try:
                spill = W.spill_level(t, *st.seed)
            except W.WaterError:
                return round(z, 4)
        lo, hi = spill
        z = min(max(z, lo + STEP_M), max(lo + STEP_M, hi - SPILL_MARGIN))
    return round(z, 4)


def field_set(scene, setting: str, value) -> None:
    """A field of the picked body changed on the page (``props.FRMaker`` water_* set): the change, or its refusal on
    the message row. Blender pushes the field's undo step itself."""
    st = picked(scene)
    if st is None:
        return
    try:
        if setting == "level":
            set_level(scene, st.id, float(value))
        else:
            change(scene, st.id, **{setting: value})
        say("")
    except T.TerrainError as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

def _report(op, exc) -> set:
    text = " ".join(str(exc).split()) or type(exc).__name__
    say(text, bad=True)
    op.report({"ERROR"}, text)
    return {"CANCELLED"}


class FRESING_OT_water_pick(bpy.types.Operator):
    """Picks this water: its settings show below it (level, depth, width, banks) and its warnings"""

    bl_idname = "fresing.water_pick"
    bl_label = "Pick water"
    bl_options = {"REGISTER", "UNDO"}

    sid: StringProperty(name="Water", default="", options={"SKIP_SAVE", "HIDDEN"},
                        description="The id of the pond, lake or river to pick")

    def execute(self, context):
        pick(context.scene, self.sid)
        say("")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_water_remove(bpy.types.Operator):
    """Takes the picked pond, lake or river away; the ground comes back as it was under it. Rivers that ran into it
    keep their own water. Ctrl+Z brings it back"""

    bl_idname = "fresing.water_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def execute(self, context):
        st = picked(context.scene)
        try:
            remove(context.scene, st.id)
        except T.TerrainError as exc:
            return _report(self, exc)
        say(f"{st.id[:1].upper() + st.id[1:]} was removed")
        maker_window.redraw()
        return {"FINISHED"}


# --------------------------------------------------------------------------------------------------------------------
# the tools in the view

def running() -> bool:
    op = _TOOL.get("op")
    if op is None:
        return False
    try:
        op.bl_idname
        return True
    except ReferenceError:
        _TOOL["op"] = None
        return False


def end_tool() -> None:
    """Ask a running water tool to end at its next event (another project, the terrain removed)."""
    if running():
        _TOOL["op"]._end_asked = True
    _TOOL["line"] = []


def _draw_line() -> None:
    pts = _TOOL.get("line") or []
    if len(pts) < 1 or not maker_window.is_view(bpy.context):
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        vp = gpu.state.viewport_get()
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        col = (*COLOURS.get(_TOOL.get("kind"), (0.3, 0.6, 1.0)), 1.0)
        if len(pts) > 1:
            sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            sh.uniform_float("viewportSize", (vp[2], vp[3]))
            line = list(pts) + ([pts[0]] if _TOOL.get("closed") and len(pts) > 2 else [])
            batch = batch_for_shader(sh, "LINE_STRIP", {"pos": line})
            for width, c in ((5.0, (0.0, 0.0, 0.0, 0.6)), (2.5, col)):
                sh.uniform_float("lineWidth", width)
                sh.uniform_float("color", c)
                batch.draw(sh)
        dots = _TOOL.get("dots") or []
        if dots:
            sh = gpu.shader.from_builtin("POINT_UNIFORM_COLOR")
            gpu.state.point_size_set(9.0)
            sh.uniform_float("color", (1.0, 1.0, 1.0, 1.0))
            batch_for_shader(sh, "POINTS", {"pos": dots}).draw(sh)
            gpu.state.point_size_set(6.0)
            sh.uniform_float("color", col)
            batch_for_shader(sh, "POINTS", {"pos": dots}).draw(sh)
            gpu.state.point_size_set(1.0)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def _add_handler() -> None:
    if _TOOL["handle"] is None and not bpy.app.background:
        _TOOL["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_line, (), "WINDOW", "POST_VIEW")


def _remove_handler() -> None:
    h = _TOOL.get("handle")
    _TOOL.update(handle=None, line=[], dots=[], closed=False)
    if h is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass


def _undo_key(event) -> bool:
    return event.type in UNDO_KEYS and (event.ctrl or event.oskey) and event.value == "PRESS"


class _WaterTool:
    """A click tool on the ground in the maker window's view (the brush tool's way of finding the ground)."""

    def begin(self, context, words: str) -> set:
        scene = context.scene
        if terrain(scene) is None:
            self.report({"INFO"}, "Make the terrain first")
            return {"CANCELLED"}
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None or bpy.app.background:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        if running():
            end_tool()
        from . import ops_maker_terrain
        ops_maker_terrain.end_tool()                     # one tool in the view at a time
        self._area = area
        self._end_asked = False
        _TOOL.update(op=self, line=[], dots=[], closed=False)
        _add_handler()
        maker_window.say(words)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def finish(self, how: str = "CANCELLED") -> set:
        if _TOOL["op"] is not None and not (_TOOL["op"] is self or _TOOL["op"] == self):
            return {how}                                 # task 0629c: another tool took over – the lines are its own
        _TOOL["op"] = None
        _remove_handler()
        maker_window.done()
        maker_window.redraw()
        return {how}

    def gone(self) -> bool:
        try:
            self._area.as_pointer()
            return self._area.spaces.active is None or maker_window.window() is None
        except (ReferenceError, AttributeError):
            return True

    def ground(self, event):
        """(x, y, z) on the ground under the mouse, or None (outside the view, over the page, off the ground)."""
        from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
        area = self._area
        region = maker_window.view_region(area)
        if region is None:
            return None
        x, y = event.mouse_x - region.x, event.mouse_y - region.y
        if not (0 <= x < region.width and 0 <= y < region.height):
            return None
        tools = next((r for r in area.regions if r.type == "TOOLS"), None)
        if tools is not None and tools.width > 1 and tools.x <= event.mouse_x < tools.x + tools.width \
                and tools.y <= event.mouse_y < tools.y + tools.height:
            return None
        t = terrain(bpy.context.scene)
        if t is None:
            return None
        rv = area.spaces.active.region_3d
        hit = t.ray(tuple(region_2d_to_origin_3d(region, rv, (x, y))), tuple(region_2d_to_vector_3d(region, rv, (x, y))))
        if hit is None:
            return None
        return float(hit[0]), float(hit[1]), float(hit[2])

    def pixels(self, a, b) -> float:
        """How far apart two ground points are on the screen (pixels); inf when one is behind the view."""
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        from mathutils import Vector
        region = maker_window.view_region(self._area)
        rv = self._area.spaces.active.region_3d
        p = location_3d_to_region_2d(region, rv, Vector(a))
        q = location_3d_to_region_2d(region, rv, Vector(b))
        if p is None or q is None:
            return float("inf")
        return (p - q).length


def _lifted(t, pts) -> list:
    return [(x, y, float(t.height(x, y)) + LIFT) for x, y in pts]


class FRESING_OT_water_draw(_WaterTool, bpy.types.Operator):
    """Draws water on the ground in the window's view: a pond (click its outline, the first point again closes it), a
    river (click along its way downstream, Enter ends it) or a lake (one click in a hollow fills it). Backspace takes
    the last point back, Esc stops. Ctrl+Z takes the water away again"""

    bl_idname = "fresing.water_draw"
    bl_label = "Draw water"
    bl_options = set()                   # no UNDO: every finished body pushes its own step (task 0565)

    kind: EnumProperty(
        name="Kind", default="POND", options={"SKIP_SAVE"},
        description="What the clicks make",
        items=[("POND", "Draw a pond", "Click the pond's outline corner by corner; the first point again or Enter "
                "closes it. Its banks are dug into the ground", "MESH_CIRCLE", 0),
               ("RIVER", "Draw a river", "Click along the river's way, downstream; Enter ends it. Its water follows "
                "the ground and never runs uphill", "MOD_OCEAN", 1),
               ("LAKE", "Fill a lake", "Click in a hollow of the ground: it fills with water up to just under where "
                "it would run over", "MOD_FLUIDSIM", 2)])

    @classmethod
    def description(cls, context, properties):
        k = getattr(properties, "kind", "POND")
        item = cls.bl_rna.properties["kind"].enum_items.get(k) if hasattr(cls, "bl_rna") else None
        if item is None:
            return " ".join(cls.__doc__.split())
        return f"{item.description}. Backspace takes the last point back, Esc stops. Ctrl+Z takes it away again"

    def invoke(self, context, event):
        self._pts = []
        self._made = 0
        _TOOL["kind"] = self.kind
        say("")
        return self.begin(context, WORDS[self.kind])

    def _show(self, scene, mouse=None) -> None:
        t = terrain(scene)
        if t is None:
            return
        pts = list(self._pts) + ([mouse[:2]] if mouse is not None and self.kind != "LAKE" else [])
        _TOOL["line"] = _lifted(t, pts)
        _TOOL["dots"] = _lifted(t, self._pts)
        _TOOL["closed"] = self.kind == "POND"
        maker_window.redraw()

    def _make(self, context) -> bool:
        scene = context.scene
        what = {"POND": "pond", "RIVER": "river", "LAKE": "lake"}[self.kind]
        try:
            if self.kind == "POND":
                sid = draw_pond(scene, self._pts)
            elif self.kind == "RIVER":
                sid = draw_river(scene, self._pts)
            else:
                sid = fill_lake(scene, *self._pts[0])
        except T.TerrainError as exc:
            text = " ".join(str(exc).split())
            say(text, bad=True)
            if self.kind == "LAKE":
                self._pts = []
            maker_window.say(text + " · " + ("Backspace: back · " if self._pts else "") + "Esc stops", bad=True)
            return False
        self._made += 1
        _push({"POND": "Draw a pond", "RIVER": "Draw a river", "LAKE": "Fill a lake"}[self.kind])
        st = terrain(scene).stamp(sid)
        words = problems(scene, st)
        say(f"Made: {label(st)}" + (f" – {words[0]}" if words else ""), bad=bool(words))
        self._pts = []
        self._show(scene)
        maker_window.say(f"The {what} was made · click to draw another · Esc stops")
        return True

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or self._end_asked or terrain(scene) is None:
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type in NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            if self._pts:
                maker_window.say("Backspace takes the last point back; Esc drops these points · " + WORDS[self.kind])
                return {"RUNNING_MODAL"}
            say("")                                     # the last change's words no longer hold after an undo
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            if self._pts:
                self._pts = []
                self._show(scene)
                maker_window.say("The points were dropped · " + WORDS[self.kind])
                return {"RUNNING_MODAL"}
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type == "BACK_SPACE" and event.value == "PRESS":
            if self._pts:
                self._pts.pop()
            self._show(scene)
            maker_window.say(WORDS[self.kind])
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS":
            need = {"POND": 3, "RIVER": 2, "LAKE": 1}[self.kind]
            if len(self._pts) >= need:
                self._make(context)
            else:
                maker_window.say(f"{'A pond needs 3 points' if self.kind == 'POND' else 'A river needs 2 points'} · "
                                 + WORDS[self.kind], bad=bool(self._pts))
            return {"RUNNING_MODAL"}
        if event.type not in MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:
            if event.type == "LEFTMOUSE":
                return {"PASS_THROUGH"}                 # the page, another area: the user's own clicks
            return {"RUNNING_MODAL"}
        p = (g[0], g[1])
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if self.kind == "LAKE":
                self._pts = [p]
                self._make(context)
                return {"RUNNING_MODAL"}
            if self.kind == "POND" and len(self._pts) >= 3:
                t = terrain(scene)
                first = _lifted(t, [self._pts[0]])[0]
                if self.pixels(first, (g[0], g[1], g[2] + LIFT)) <= CLOSE_PX:
                    self._make(context)
                    return {"RUNNING_MODAL"}
            if not self._pts or math.dist(self._pts[-1], p) > 1e-3:
                self._pts.append(p)
            n = len(self._pts)
            maker_window.say(f"{n} {'point' if n == 1 else 'points'} · " + WORDS[self.kind])
        self._show(scene, p)
        return {"RUNNING_MODAL"}


class FRESING_OT_water_level_drag(_WaterTool, bpy.types.Operator):
    """Sets the picked lake's or pond's water level with the mouse: press on the ground near its edge and drag – the
    water stands at the height of the ground under the mouse (a lake never above where it would run over). Esc puts
    the old level back"""

    bl_idname = "fresing.water_level_drag"
    bl_label = "Drag the level"
    bl_options = set()                   # no UNDO: the release pushes the step (task 0565)

    @classmethod
    def poll(cls, context):
        st = picked(context.scene) if context.scene is not None else None
        return isinstance(st, (W.Lake, W.Pond))

    def invoke(self, context, event):
        st = picked(context.scene)
        if not isinstance(st, (W.Lake, W.Pond)):
            self.report({"INFO"}, "Pick a lake or a pond first")
            return {"CANCELLED"}
        self._sid = st.id
        self._start = float(st.level)
        self._dragging = False
        self._changed = False
        _TOOL["kind"] = "LAKE"
        return self.begin(context, self._words(st))

    def _words(self, st) -> str:
        return (f"Press on the ground at the edge of {st.id} and drag: the water follows the ground's height · "
                f"now {_show(float(st.level))} · Esc stops")

    def _set(self, scene, level: float) -> None:
        st = terrain(scene).stamp(self._sid)
        if st is None or abs(float(st.level) - level) < 1e-6:
            return
        try:
            set_level(scene, self._sid, level)
            self._changed = True
            say("")
        except T.TerrainError as exc:
            say(str(exc), bad=True)

    def modal(self, context, event):
        scene = context.scene
        t = terrain(scene)
        st = t.stamp(self._sid) if t is not None else None
        if self.gone() or self._end_asked or not isinstance(st, (W.Lake, W.Pond)):
            return self.finish("CANCELLED")
        if event.type in NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            if self._dragging:
                return {"RUNNING_MODAL"}
            say("")
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            if self._dragging:
                self._set(scene, self._start)
                self._dragging = False
                if self._changed:                       # memory is not the last step any more: one step (task 0565)
                    _push("Water level put back")
                    self._changed = False
                maker_window.say(self._words(st))
                return {"RUNNING_MODAL"}
            return self.finish("FINISHED")
        if event.type == "LEFTMOUSE" and event.value == "RELEASE" and self._dragging:
            self._dragging = False
            if self._changed:
                _push("Water level")
                self._changed = False
                self._start = float(st.level)
            maker_window.say(self._words(t.stamp(self._sid)))
            return {"RUNNING_MODAL"}
        if event.type not in MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" and not self._dragging else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            self._dragging = True
            self._start = float(st.level)
            self._spill = None
            if isinstance(st, W.Lake):
                try:
                    self._spill = W.spill_level(t, *st.seed)
                except W.WaterError:
                    self._spill = None
        if self._dragging:
            self._set(scene, dragged_level(t, st, g[0], g[1], self._spill))
            st = t.stamp(self._sid)
            maker_window.say(f"{st.id}: level {_show(float(st.level))} · release to keep it · Esc: back")
            maker_window.redraw()
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_water_pick, FRESING_OT_water_remove, FRESING_OT_water_draw, FRESING_OT_water_level_drag)
