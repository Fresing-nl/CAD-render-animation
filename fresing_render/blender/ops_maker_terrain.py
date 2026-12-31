"""The Outdoor tab's buttons (task 0627b): Make terrain, Remove, Grow…, Hills…, Fit the pad to the machine, a ground
kind's swatch, and **the brush tool**.

**The brush tool** (``fresing.terrain_brush``, DESIGN §3.5) is a modal that works in the Surroundings maker's view
(``maker_window``): the ring under the mouse lies on the ground (``Terrain.circle``, drawn by a POST_VIEW handler of
its own); a press starts a stroke, every mouse move places the dabs the path has reached (``T.Stroke``), the changed
tiles are written (``maker_terrain.update`` – on a big model only when the mouse stops, with an overlay until then:
``maker_terrain_overlay``, task 0732), and the release pushes ONE undo step ("Terrain stroke"; CLAUDE.md 8,
task 0565 – the modal has no UNDO flag of its own). Ctrl while Raise = Lower (and the other way round; Paint ↔ Erase),
Shift = Smooth, [ and ] make the brush smaller / larger, the wheel and the middle mouse button move the view, Esc or a
right click end the tool. Over the page (and anywhere outside the view) every event passes, so the brush's settings
can be changed while it runs. Never ``GRAB_CURSOR`` / ``BLOCKING`` (task 0600).

**One plain function** does a stroke: ``brush_stroke(scene, points, …)`` – the modal's strokes go through the same
``Painter``, so tests and the PC check run the very code a mouse runs.

**Strength → the core's amount per dab** (``Painter.amount``; ``spacing`` = metres between dabs = the Spacing share ×
the radius; ``p`` = the pen's pressure, 1 with a mouse):

- Raise / Lower: ``strength × p × RAISE_PER_M × spacing`` metres at the brush's middle – a stroke lifts the ground by
  the same amount per metre of path whatever the spacing. Default (8 m brush, strength 0.5, spacing 0.25): 0.2 m a dab,
  an 8 m stroke lifts its middle line by about 0.7 m.
- Roughen: the same with ``ROUGHEN_PER_M``.
- Flatten / Reset: a share ``strength × p × spacing / radius`` (at most 1) per dab – default 0.125: one stroke takes
  the ground about half way to level / the floor, strength 1 most of the way.
- Smooth: a share ``strength × p × SMOOTH_PER_RADIUS × spacing / radius`` (at most 1) – default 0.5 a dab. The core's
  smooth is one small averaging step per dab (its 4 neighbours), so it needs the larger share: one stroke at the
  default takes bumps a few points wide down to about a third, hills of several metres a little.
- Paint / Erase: a share ``strength × p × PAINT_PER_RADIUS × spacing / radius`` (at most 1) – default 0.5 a dab: a
  stroke at strength 0.5 paints its middle fully, its edge partly. Hardness: paint is never softer than
  ``PAINT_HARDNESS`` (a ragged but solid edge, as the core's default).

No ``hypot`` / ``exp`` / ``pow`` in what decides a dab (CLAUDE.md 8, task 0184): the same strokes give the same ground.
"""

from __future__ import annotations

from dataclasses import dataclass

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty, StringProperty

from ..core import terrain as T
from ..core import units
from . import maker_terrain_overlay as overlay
from . import maker_window

RAISE_PER_M = 0.2                # metres of height per metre of stroke at strength 1 (Raise / Lower)
ROUGHEN_PER_M = 0.1              # the same for Roughen's noise
PAINT_PER_RADIUS = 4.0           # Paint / Erase: a share per dab = strength × this × spacing / radius
SMOOTH_PER_RADIUS = 4.0          # Smooth: the same (Flatten / Reset: 1)
PAINT_HARDNESS = 0.75            # paint is never softer than this
SIZE_STEP = 1.25                 # [ and ]
SIZES = {"SMALL": 120.0, "MEDIUM": 250.0, "LARGE": 500.0}
SHAPE = {"RAISE": "raise", "LOWER": "lower", "SMOOTH": "smooth", "FLATTEN": "flatten", "ROUGHEN": "roughen",
         "RESET": "reset"}
BRUSHES = tuple(SHAPE) + ("PAINT", "ERASE")
SIMPLE_BRUSHES = ("RAISE", "LOWER", "SMOOTH", "FLATTEN")
MORE_BRUSHES = ("ROUGHEN", "RESET")
NAVIGATE = {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE", "TRACKPADPAN",
            "TRACKPADZOOM", "MOUSEROTATE", "MOUSESMARTZOOM"}
MOVES = {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}
RING = {"raise": (1.0, 0.6, 0.15), "lower": (0.25, 0.6, 1.0), "smooth": (0.6, 1.0, 0.6),
        "flatten": (1.0, 1.0, 0.45), "roughen": (0.85, 0.55, 1.0), "reset": (0.85, 0.85, 0.85)}

_TOOL = {"op": None, "ring": None, "colour": (1.0, 1.0, 1.0), "handle": None, "stroking": False}
STROKE_END: list = []            # task 0631b: hooks fn(scene) at a stroke's end, before its undo step (the water;
#                                 0629c's roads refit)


def _mt():
    from . import maker_terrain
    return maker_terrain


def terrain(scene):
    """The scene's terrain (the core's ``T.Terrain``) or None."""
    try:
        return _mt().current(scene)
    except ImportError:
        return None


# --------------------------------------------------------------------------------------------------------------------
# plain helpers (no window, no mouse)

def size_of(o) -> tuple[float, float]:
    """(width, depth) in metres of the Size picked on the page."""
    if o.size in SIZES:
        return SIZES[o.size], SIZES[o.size]
    return float(o.width), float(o.depth)


def planned_points(width: float, depth: float, step: float) -> int:
    """How many points a terrain of width × depth at ``step`` has (as ``T.Terrain.new`` covers it round 0, 0 – the
    machine's middle can shift it by a row of tiles), worked out without making it."""
    import math
    t = T.TILE * step
    nx = math.ceil(width / 2 / t) + math.ceil(width / 2 / t)
    ny = math.ceil(depth / 2 / t) + math.ceil(depth / 2 / t)
    return (nx * T.TILE + 1) * (ny * T.TILE + 1)


def planned_size(width: float, depth: float, step: float) -> tuple[float, float]:
    """The (width, depth) in metres a terrain of width × depth at ``step`` really covers: whole tiles round 0, 0 (Small,
    120 m, becomes 128 m at 0.5 m) – what the page says it will make."""
    import math
    t = T.TILE * step
    return (2 * math.ceil(width / 2 / t) * t, 2 * math.ceil(depth / 2 / t) * t)


def planned_warning(points: int) -> str:
    """The core's warning for a terrain of that many points ('' below ``T.POINT_BUDGET``) – never a block."""
    from types import SimpleNamespace
    return T.Terrain.warning(SimpleNamespace(points=int(points)))


def brush_for(base: str, ctrl: bool, shift: bool) -> str:
    """The brush a drag uses with the keys held: Shift = Smooth (a shape brush), Ctrl = the opposite (Raise ↔ Lower,
    Paint ↔ Erase); other brushes stay."""
    if shift and base in SHAPE:
        return "SMOOTH"
    if ctrl:
        return {"RAISE": "LOWER", "LOWER": "RAISE", "PAINT": "ERASE", "ERASE": "PAINT"}.get(base, base)
    return base


def resized(radius: float, key: str) -> float:
    """The brush's radius after [ (smaller) or ] (larger), kept within the setting's range."""
    r = radius * SIZE_STEP if key == "RIGHT_BRACKET" else radius / SIZE_STEP
    return min(200.0, max(0.25, r))


class Painter:
    """One stroke's dabs: ``dab(x, y, pressure)`` changes the terrain once; ``stroke`` places the dabs along a path
    (``T.Stroke``). The modal and ``brush_stroke`` both use it."""

    def __init__(self, t, brush: str, radius: float, strength: float, hardness: float = 0.0, spacing: float = 0.25,
                 slot: int = 1, edge_noise: float = 0.35, target: float | None = None):
        if brush not in BRUSHES:
            raise T.TerrainError(f"There is no brush '{brush}'")
        self.t, self.brush, self.radius = t, brush, float(radius)
        self.strength, self.hardness = float(strength), float(hardness)
        self.spacing = max(1e-3, float(spacing) * self.radius)          # metres between two dabs
        self.slot, self.edge_noise, self.target = int(slot), float(edge_noise), target
        self.dabs = 0
        self.stroke = T.Stroke(self.dab, self.radius, self.spacing)

    def amount(self, pressure: float = 1.0) -> float:
        """The core's ``amount`` of one dab (the top of this file)."""
        s = self.strength * max(0.0, float(pressure))
        if self.brush in ("RAISE", "LOWER"):
            return s * RAISE_PER_M * self.spacing
        if self.brush == "ROUGHEN":
            return s * ROUGHEN_PER_M * self.spacing
        if self.brush in ("PAINT", "ERASE"):
            return min(1.0, s * PAINT_PER_RADIUS * self.spacing / self.radius)
        if self.brush == "SMOOTH":
            return min(1.0, s * SMOOTH_PER_RADIUS * self.spacing / self.radius)
        return min(1.0, s * self.spacing / self.radius)

    def dab(self, x: float, y: float, pressure: float = 1.0) -> None:
        a = self.amount(pressure)
        if self.brush in ("PAINT", "ERASE"):
            slot = self.slot if self.brush == "PAINT" else 0
            hit = self.t.paint_dab(slot, x, y, self.radius, amount=a, edge_noise=self.edge_noise,
                                   hardness=max(PAINT_HARDNESS, self.hardness))
        else:
            hit = self.t.dab(SHAPE[self.brush], x, y, self.radius, a,
                             target=self.target if self.brush == "FLATTEN" else None, hardness=self.hardness)
        self.dabs += int(bool(hit))


def painter(scene, t, brush: str | None = None, radius: float | None = None, strength: float | None = None,
            press=None, target: float | None = None) -> Painter:
    """A ``Painter`` with the page's settings (each can be given instead). ``press`` = the stroke's first point:
    Flatten's height is read there (unless Typed height is on, or ``target`` is given)."""
    o = scene.fresing.maker.outdoor
    brush = brush or o.brush
    if brush == "FLATTEN" and target is None:
        if o.flatten_typed:
            target = float(o.flatten_height)
        elif press is not None:
            target = float(t.height(float(press[0]), float(press[1])))
    return Painter(t, brush, o.radius if radius is None else radius, o.strength if strength is None else strength,
                   hardness=o.hardness, spacing=o.spacing, slot=o.slot, edge_noise=o.edge_noise, target=target)


def writing(scene, t, brush: str, live: bool | None = None) -> overlay.Writing:
    """The stroke's ``Writing``: when its tiles are written, and the overlay until then."""
    return overlay.Writing(scene, t, brush in ("PAINT", "ERASE"), ring_colour(scene, brush), live)


@dataclass
class StrokeTimes:
    """What ``timed_stroke`` measured (ms)."""
    dabs: int
    point: float                 # a mouse point, the mean: dabs, ring, and its write (live) or its overlay
    worst: float                 # the slowest mouse point
    write: float                 # the write at the end, with the scene update (live: nothing was left to write)
    live: bool                   # every point was written


def timed_stroke(scene, points, brush=None, radius=None, strength=None, live: bool | None = None) -> StrokeTimes:
    """A stroke as the brush tool makes it, one mouse point at a time, each with the scene update it causes; then the
    write at its end, apart. For the PC check. ``live``: every point written (True) or the overlay (False); None as the
    tool decides. No undo step."""
    import time as _time
    t = terrain(scene)
    if t is None:
        raise T.TerrainError("There is no terrain yet: Make terrain first")
    pts = [(float(p[0]), float(p[1])) for p in points]
    pa = painter(scene, t, brush, radius, strength, press=pts[0] if pts else None)
    wr = writing(scene, t, pa.brush, live)
    per = []
    try:
        for x, y in pts:
            t0 = _time.perf_counter()
            wr.point(lambda x=x, y=y: pa.stroke.to(x, y, 1.0), (x, y))
            t.circle(x, y, pa.radius)
            bpy.context.view_layer.update()
            per.append((_time.perf_counter() - t0) * 1000.0)
        was_live = wr.skin is None
        t0 = _time.perf_counter()
        wr.end()
        bpy.context.view_layer.update()
        end = (_time.perf_counter() - t0) * 1000.0
    finally:
        wr.close()
    return StrokeTimes(pa.dabs, sum(per) / len(per) if per else 0.0, max(per, default=0.0), end, was_live)


def brush_stroke(scene, points, brush=None, radius=None, strength=None, pressures=None, target=None) -> int:
    """One stroke along ``points`` [(x, y), …] in metres, as the brush tool does it with a mouse; the page's settings
    unless given (``brush`` one of ``BRUSHES``; ``pressures`` one per point, 0 … 1). The dabs lie every Spacing × radius
    along the path, so a path cut into more points gives the same ground. Writes the changed tiles once at the end
    (``maker_terrain.update``); returns how many dabs touched the terrain. No undo step (the caller's)."""
    t = terrain(scene)
    if t is None:
        raise T.TerrainError("There is no terrain yet: Make terrain first")
    pts = [(float(p[0]), float(p[1])) for p in points]
    if not pts:
        return 0
    pr = [1.0] * len(pts) if pressures is None else [float(p) for p in pressures]
    if len(pr) != len(pts):
        raise T.TerrainError("A stroke needs one pressure per point")
    pa = painter(scene, t, brush, radius, strength, press=pts[0], target=target)
    for (x, y), p in zip(pts, pr):
        pa.stroke.to(x, y, p)
    _mt().update(scene)
    return pa.dabs


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

def _report_error(op, exc) -> set:
    op.report({"ERROR"}, " ".join(str(exc).split()) or type(exc).__name__)
    return {"CANCELLED"}


def frame_on_terrain(scene) -> None:
    """The maker window's view looks at the whole terrain (keeping its direction)."""
    from mathutils import Vector
    t = terrain(scene)
    area = maker_window.area_of(maker_window.window())
    if t is None or area is None:
        return
    x0, y0, x1, y1 = t.rect
    rv = area.spaces.active.region_3d
    rv.view_location = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0.0))
    rv.view_distance = max(5.0, max(x1 - x0, y1 - y0) * 0.8)
    area.tag_redraw()


class FRESING_OT_terrain_make(bpy.types.Operator):
    """Makes the ground round the machine at the Size and Detail picked above, flat at the machine's floor with a level
    pad under the machine; the background's own floor goes (a studio background becomes the sky – Remove puts both
    back). Then shape it with Hills… and the brushes, and paint it. Making it again replaces it (Ctrl+Z brings the old one back)"""

    bl_idname = "fresing.terrain_make"
    bl_label = "Make terrain"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        o = scene.fresing.maker.outdoor
        w, d = size_of(o)
        try:
            t = _mt().make(scene, w, d, float(o.step))
            from . import maker_rails
            maker_rails.into_ground(scene)              # task 0904c: tracks drawn before there was a terrain
        except T.TerrainError as exc:
            return _report_error(self, exc)
        floor = _mt().take_the_floor(scene)
        text = _mt().summary(scene) or f"{units.show(w, 'distance')} × {units.show(d, 'distance')}"
        warn = t.warning() if t is not None else ""
        self.report({"WARNING"} if warn else {"INFO"}, f"Terrain made: {text}" + (f"; {floor}" if floor else "")
                    + (f". {warn}" if warn else ""))
        if maker_window.window() is not None:
            frame_on_terrain(scene)
        if floor:
            maker_window.say(f"Terrain made: {floor}")   # task 0701: in the window too, not only the status bar
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_terrain_remove(bpy.types.Operator):
    """Takes the ground away: its heights, paint and pad. The background's floor and a studio background that Make
    terrain switched off come back. Ctrl+Z brings the ground back"""

    bl_idname = "fresing.terrain_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and terrain(context.scene) is not None

    def execute(self, context):
        end_tool()
        _mt().remove(context.scene)
        back = getattr(_mt(), "SAID", {}).get("remove", "")
        if back:
            maker_window.say(f"The terrain was removed; {back}")
        self.report({"INFO"}, "The terrain was removed" + (f"; {back}" if back else ""))
        return {"FINISHED"}


class FRESING_OT_terrain_grow(bpy.types.Operator):
    """Makes the ground larger on every side. The new ground carries on from the edge's heights; everything you made
    stays where it is"""

    bl_idname = "fresing.terrain_grow"
    bl_label = "Grow…"
    fr_form = "window"
    bl_options = {"REGISTER", "UNDO"}

    metres: FloatProperty(
        name="On every side", default=50.0, min=1.0, max=5000.0, subtype="DISTANCE", unit="LENGTH",
        description="How much ground is added on each of the four sides (it grows in whole tiles of 32 m at 0.5 m)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and terrain(context.scene) is not None

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=400, height=200, title="Grow the terrain", confirm="Grow",
                                icon="FULLSCREEN_ENTER")

    def draw(self, context):
        lay = self.layout
        lay.label(text="Now: " + (_mt().summary(context.scene) or "no terrain"))
        lay.prop(self, "metres")

    def execute(self, context):
        try:
            _mt().grow(context.scene, float(self.metres))
        except T.TerrainError as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, "Terrain grown: " + (_mt().summary(context.scene) or ""))
        if maker_window.window() is not None:
            frame_on_terrain(context.scene)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_terrain_hills(bpy.types.Operator):
    """Lays gentle hills over the whole ground. Your brush work stays on top of them; the machine's pad stays level.
    Ctrl+Z takes them off again"""

    bl_idname = "fresing.terrain_hills"
    bl_label = "Hills…"
    fr_form = "window"
    bl_options = {"REGISTER", "UNDO"}

    height: FloatProperty(
        name="Height", default=6.0, min=0.0, max=200.0, subtype="DISTANCE", unit="LENGTH",
        description="How high the hills rise and how deep the hollows go, from the machine's floor")
    spacing: FloatProperty(
        name="Spacing", default=70.0, min=5.0, max=5000.0, subtype="DISTANCE", unit="LENGTH",
        description="How far apart the hills are: larger gives wide rolling land, smaller gives bumpy ground")
    seed: IntProperty(
        name="Variation", default=3, min=0, max=100000,
        description="Another number gives other hills of the same height and spacing")
    keep_flat: BoolProperty(
        name="Keep flat round the machine", default=True,
        description="No hills near the machine: the ground stays at the floor's level round it")
    flat: FloatProperty(
        name="Flat for", default=25.0, min=0.0, max=1000.0, subtype="DISTANCE", unit="LENGTH",
        description="How far from the machine's middle the ground stays flat")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and terrain(context.scene) is not None

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=420, height=290, title="Hills", confirm="Make hills",
                                icon="RNDCURVE")

    def draw(self, context):
        lay = self.layout
        lay.prop(self, "height")
        lay.prop(self, "spacing")
        lay.prop(self, "seed")
        lay.prop(self, "keep_flat")
        row = lay.row()
        row.active = self.keep_flat
        row.prop(self, "flat")

    def execute(self, context):
        keep = float(self.flat) if self.keep_flat else 0.0
        try:
            _mt().hills(context.scene, float(self.height), float(self.spacing), int(self.seed), keep)
            from . import maker_roads
            maker_roads.fit_stale(context.scene)        # task 0629c: the roads follow the new ground in the same step
            from . import maker_rails
            maker_rails.refit(context.scene)            # task 0904c: … and the railway tracks
        except T.TerrainError as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, f"Hills of up to {units.show(self.height, 'distance')} laid over the ground")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_terrain_fit_pad(bpy.types.Operator):
    """Puts the level pad under the machine where the machine stands now, after the machine was moved. The ground
    round it blends back to yours"""

    bl_idname = "fresing.terrain_fit_pad"
    bl_label = "Fit the pad to the machine"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and terrain(context.scene) is not None

    def execute(self, context):
        if not _mt().fit_pad(context.scene):
            self.report({"INFO"}, "There is no machine in the project to put a pad under")
            return {"CANCELLED"}
        self.report({"INFO"}, "The pad lies under the machine again")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_terrain_slot(bpy.types.Operator):
    """Picks this ground kind for painting and starts the brush on Paint: drag over the ground to paint it.
    Esc ends the brush"""

    bl_idname = "fresing.terrain_slot"
    bl_label = "Pick a ground kind"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty(name="Ground kind", default=1, min=0, max=T.SLOTS - 1, options={"SKIP_SAVE"},
                       description="Which of the 8 ground kinds")

    def execute(self, context):
        o = context.scene.fresing.maker.outdoor
        o.slot = self.index
        o.brush = "PAINT"
        maker_window.redraw()
        return {"FINISHED"}

    def invoke(self, context, event):
        self.execute(context)
        if not running() and maker_window.window_of(context) is not None \
                and terrain(context.scene) is not None:
            bpy.ops.fresing.terrain_brush("INVOKE_DEFAULT")
        return {"FINISHED"}


class FRESING_OT_terrain_app_look(bpy.types.Operator):
    """Gives this ground swatch the app's own look of its kind again, and its kind's name. The photo stays in the
    project, so Ctrl+Z or another swatch can still use it"""

    bl_idname = "fresing.terrain_app_look"
    bl_label = "App look"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty(name="Ground swatch", default=0, min=0, max=T.SLOTS - 1, options={"SKIP_SAVE"},
                       description="Which of the 8 ground swatches")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and terrain(context.scene) is not None

    def execute(self, context):
        if not _mt().app_look(context.scene, self.index):
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_terrain_make_kind(bpy.types.Operator):
    """Makes this ground swatch the kind its photo looks like – how vehicles grip it, what grows on it and its colour on
    the Map follow. The photo and the paint stay"""

    bl_idname = "fresing.terrain_make_kind"
    bl_label = "Make it this kind"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty(name="Ground swatch", default=0, min=0, max=T.SLOTS - 1, options={"SKIP_SAVE"},
                       description="Which of the 8 ground swatches")
    kind: StringProperty(name="Kind", options={"SKIP_SAVE"}, description="The ground kind it becomes")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and terrain(context.scene) is not None

    def execute(self, context):
        if self.kind not in T.KINDS or not _mt().set_kind(context.scene, self.index, self.kind):
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


# --------------------------------------------------------------------------------------------------------------------
# the brush tool

def running() -> bool:
    """The brush tool runs (a finished operator is freed: reading it then raises)."""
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
    """Ask a running brush tool to end at its next event (Remove, another project)."""
    if running():
        _TOOL["op"]._end_asked = True
        overlay.hide()
    _TOOL["ring"] = None


def _draw_ring() -> None:
    pts = _TOOL.get("ring")
    if pts is None or not maker_window.is_view(bpy.context):
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        vp = gpu.state.viewport_get()
        sh.uniform_float("viewportSize", (vp[2], vp[3]))
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        batch = batch_for_shader(sh, "LINE_STRIP", {"pos": pts})
        for width, col in ((4.0, (0.0, 0.0, 0.0, 0.6)), (2.0, (*_TOOL["colour"], 1.0))):
            sh.uniform_float("lineWidth", width)
            sh.uniform_float("color", col)
            batch.draw(sh)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def _add_ring_handler() -> None:
    if _TOOL["handle"] is None and not bpy.app.background:
        _TOOL["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_ring, (), "WINDOW", "POST_VIEW")


def _remove_ring_handler() -> None:
    h = _TOOL.get("handle")
    _TOOL["handle"] = None
    _TOOL["ring"] = None
    if h is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass


def ring_colour(scene, brush: str) -> tuple:
    if brush in SHAPE:
        return RING[SHAPE[brush]]
    if brush == "ERASE":
        return (1.0, 0.35, 0.35)
    try:
        c = tuple(float(v) for v in _mt().slot_colour(scene, scene.fresing.maker.outdoor.slot))[:3]
        return tuple(v / 255.0 for v in c) if max(c) > 1.0 else c
    except Exception:  # noqa: BLE001
        return (1.0, 1.0, 1.0)


def help_text(scene, brush: str) -> str:
    o = scene.fresing.maker.outdoor
    size = units.show(o.radius, "distance")
    name = {"PAINT": "paint", "ERASE": "erase", "RAISE": "raise", "LOWER": "lower", "SMOOTH": "smooth",
            "FLATTEN": "flatten", "ROUGHEN": "roughen", "RESET": "reset"}[brush]
    keys = {"RAISE": " · Ctrl: lower · Shift: smooth", "LOWER": " · Ctrl: raise · Shift: smooth",
            "PAINT": " · Ctrl: erase", "ERASE": " · Ctrl: paint"}.get(brush, " · Shift: smooth" if brush in SHAPE
                                                                       else "")
    return f"Drag on the ground to {name} it (size {size}){keys} · [ ]: size · Esc ends"


def _timers():
    return bpy.app.timers


def _stop_timer(op, context) -> None:
    tm = getattr(op, "_timer", None)
    op._timer = None
    if tm is not None:
        context.window_manager.event_timer_remove(tm)


def _stroke_done(scene, pa, wr) -> None:
    """A stroke's end: the rest written, the hooks, ONE undo step. Nothing when the ground it was made on is gone (the
    terrain removed, an undo, another project)."""
    if wr is not None and wr.gone():
        wr.give_up()
        pa = None
    elif wr is not None:
        wr.end()                                        # still "stroking": the water and the open ground wait
    _TOOL["stroking"] = False
    if pa is None or not pa.dabs:
        return
    for fn in list(STROKE_END):                         # task 0631b (0629c's roads too): inside the stroke's undo step
        try:
            fn(scene)
        except Exception as e:  # noqa: BLE001 – a hook's fault never stops the brush
            print(f"Fresing Render: a stroke-end hook failed ({e})")
    from . import ops_panels
    ops_panels.undo_step("Terrain stroke")


class FRESING_OT_terrain_brush(bpy.types.Operator):
    """Shapes or paints the ground with the mouse in the window's view: press and drag over the ground. Ctrl does the
    opposite (Lower while Raise), Shift smooths, [ and ] change the size, the wheel zooms. Esc or a right click ends
    the brush"""

    bl_idname = "fresing.terrain_brush"
    bl_label = "Brush"
    bl_options = set()                       # no UNDO: each stroke pushes its own step (task 0565)

    brush: StringProperty(
        name="Brush", default="", options={"SKIP_SAVE", "HIDDEN"},
        description="Which brush to start with (Raise, Lower, Smooth, Flatten, Roughen, Reset, Paint, Erase); "
                    "empty: the one picked on the page")

    @classmethod
    def description(cls, context, properties):
        b = getattr(properties, "brush", "")
        try:
            from . import props
            item = props.FRMakerOutdoor.bl_rna.properties["brush"].enum_items.get(b)
        except Exception:  # noqa: BLE001
            item = None
        if item is None:
            return " ".join(cls.__doc__.split())
        return f"{item.name}: {item.description}. Click, then drag over the ground in the view. Esc ends the brush"

    def invoke(self, context, event):
        scene = context.scene
        o = scene.fresing.maker.outdoor
        if self.brush:
            if self.brush not in BRUSHES:
                self.report({"ERROR"}, f"There is no brush '{self.brush}'")
                return {"CANCELLED"}
            o.brush = self.brush
        if terrain(scene) is None:
            self.report({"INFO"}, "Make the terrain first")
            return {"CANCELLED"}
        if running():
            maker_window.say(help_text(scene, o.brush))
            return {"FINISHED"}                  # the running tool takes the new brush at its next press
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None or bpy.app.background:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        self._area = area
        self._painter = None
        self._writing = None
        self._timer = None
        self._end_asked = False
        _TOOL.update(op=self, ring=None, stroking=False)
        _add_ring_handler()
        maker_window.say(help_text(scene, o.brush))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    # ---- the mouse on the ground
    def _ray(self, event):
        """(origin, direction) of the view's ray under the mouse, or None outside the view (over the page …)."""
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
            return None                                       # over the page
        rv = area.spaces.active.region_3d
        o = region_2d_to_origin_3d(region, rv, (x, y))
        d = region_2d_to_vector_3d(region, rv, (x, y))
        return tuple(o), tuple(d)

    def _finish(self, context, how: str = "FINISHED") -> set:
        self._end_stroke(context)
        _TOOL.update(op=None, stroking=False)
        _remove_ring_handler()
        maker_window.done()
        return {how}

    def _end_stroke(self, context) -> None:
        pa, wr = self._painter, getattr(self, "_writing", None)
        self._painter = self._writing = None
        _stop_timer(self, context)
        _stroke_done(context.scene if wr is None else wr.scene, pa, wr)

    def _tick_timer(self, context) -> None:
        """Task 0732: an overlay stroke is written when the mouse stands still – a timer looks whether it does."""
        if self._timer is None and self._writing is not None and self._writing.skin is not None:
            self._timer = context.window_manager.event_timer_add(overlay.TICK_S, window=context.window)

    def cancel(self, context):
        """The window was closed, or another project opened: Blender ends the tool without an event. What the stroke did
        is written from a timer of its own (never while a window closes); after another project there is nothing left."""
        pa, wr = self._painter, self._writing
        self._painter = self._writing = self._timer = None         # (Blender takes the window's timers away itself)
        overlay.hide()
        _TOOL.update(op=None, ring=None)
        _remove_ring_handler()
        if wr is None:
            _TOOL["stroking"] = False
            return
        _timers().register(lambda: _stroke_done(wr.scene, pa, wr), first_interval=0.0)

    def modal(self, context, event):
        scene = context.scene
        try:
            self._area.as_pointer()
            alive = self._area.spaces.active is not None
        except (ReferenceError, AttributeError):
            alive = False
        if not alive or self._end_asked:
            return self._finish(context, "CANCELLED")
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self._finish(context)
        if event.type in NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        t = terrain(scene)
        if t is None:                                       # removed, or undone to before it was made
            return self._finish(context, "CANCELLED")
        if self._painter is not None and self._writing.gone():        # an undo or another scene came between
            self._end_stroke(context)
            maker_window.redraw()
        if event.type == "TIMER":
            if self._writing is not None and self._writing.tick():
                maker_window.redraw()
            return {"PASS_THROUGH"}
        ray = self._ray(event)
        if ray is None and self._painter is None:
            _TOOL["ring"] = None
            return {"PASS_THROUGH"}                         # the page, another area: the user's own clicks
        o = scene.fresing.maker.outdoor
        if event.type in {"LEFT_BRACKET", "RIGHT_BRACKET"}:
            if event.value == "PRESS":
                o.radius = resized(o.radius, event.type)
                maker_window.say(help_text(scene, o.brush))
            return {"RUNNING_MODAL"}
        if event.type == "Z" and event.ctrl and self._painter is None:
            return {"PASS_THROUGH"}                         # each stroke pushed its step: Blender's undo is right
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self._end_stroke(context)
            return {"RUNNING_MODAL"}
        if event.type not in MOVES and event.type != "LEFTMOUSE" and event.type not in {
                "LEFT_CTRL", "RIGHT_CTRL", "LEFT_SHIFT", "RIGHT_SHIFT"}:
            return {"RUNNING_MODAL"}                        # keys over the view do nothing else meanwhile
        brush = brush_for(o.brush, event.ctrl, event.shift) if self._painter is None else self._painter.brush
        hit = t.ray(*ray) if ray is not None else None
        if hit is None:
            _TOOL["ring"] = None
            maker_window.redraw()
            return {"RUNNING_MODAL"}
        x, y = float(hit[0]), float(hit[1])
        radius = self._painter.radius if self._painter is not None else o.radius
        _TOOL["ring"] = [tuple(p) for p in t.circle(x, y, radius)]
        _TOOL["colour"] = ring_colour(scene, brush)
        p = float(event.pressure) if o.pressure and event.pressure > 0 else 1.0
        if event.type == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"} and self._painter is None:
            self._painter = painter(scene, t, brush, press=(x, y))
            self._writing = writing(scene, t, brush)
            _TOOL["stroking"] = True
        if self._painter is not None and (event.type in MOVES or event.type == "LEFTMOUSE"):
            self._writing.point(lambda: self._painter.stroke.to(x, y, p), (x, y))
            self._tick_timer(context)
        maker_window.redraw()
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_terrain_make, FRESING_OT_terrain_remove, FRESING_OT_terrain_grow, FRESING_OT_terrain_hills,
           FRESING_OT_terrain_fit_pad, FRESING_OT_terrain_slot, FRESING_OT_terrain_brush, FRESING_OT_terrain_app_look,
           FRESING_OT_terrain_make_kind)
