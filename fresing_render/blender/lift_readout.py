"""Task 0852o: beside the mouse while a crane is placed or a set-down point picked – the radius to the load, the
capacity there and the crane use, green / amber / red as in the plan; while the set-down point is picked also the
crane's reach as a circle on the ground.

A mouse move only notes where the mouse is and what is wanted (``move``, ``look``): the numbers are worked out on the
operator's timer (``tick``), at most one solve a tick, so the mouse never waits for them (Hook to here of a knuckle
boom takes over 20 ms). The draw handlers hold plain numbers and words only, never a Blender object."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Vector

from ..core import lift_place as core
from . import lifting, lifting_path

EVERY = 0.05                       # s: the timer
RING = 97                          # points of the reach circle

# what is drawn now (plain data); tests read it
SHOWN: dict = {"words": [], "spot": None, "at": None, "region": None, "ring": [], "reach": None}
_HANDLES: list = []


class Readout:
    """One for one placing or picking: ``start`` … ``move`` / ``look`` / ``tick`` … ``end``."""

    def __init__(self, context, crane, ground: float, set_down: bool = False):
        self.crane = crane.name
        self.set_down = set_down
        self.checks = None
        self.values: dict = {}
        self.boom = None
        self.note = ""
        self.target = None              # world, on a still sea: where the hook goes (placing)
        self.up = 0.0                   # hook above the picked point (set-down)
        self.hung = False
        self.asked = None               # what ``tick`` works out next
        self._ignore = frozenset()
        self._ground = float(ground)
        self.why = ""
        SHOWN.update(words=[], spot=None, at=None, region=None, ring=[], reach=None)
        try:
            self._read(context.scene, crane)
        except Exception as exc:  # noqa: BLE001 - the numbers never stop the placing: their line says why
            self.why = str(exc).rstrip(".")
        _draw_on()
        add = getattr(context.window_manager, "event_timer_add", None)     # (a script's stand-in has none)
        self.timer = add(EVERY, window=context.window) if add is not None else None

    def _read(self, scene, crane) -> None:
        lifting.check_joints(scene, crane)
        load = lifting.active_load(scene)
        if load is not None and load.kind == "PARTS" and not lifting.load_parts(load):
            load = None
        if load is None:
            self.why = core.NO_LOAD
            return
        self.checks = lifting_path.checks(scene, crane, load, clearance=False)
        poses = lifting.item_at(lifting.path_of(crane)).data["rig"].get("poses", [])
        pose = next((p.get("values", {}) for p in poses if p.get("name") == "Set up"), {})
        self.values, self.note = core.set_up(self.checks, lifting.values(scene, crane), pose)
        self.boom = lifting.boom_kept(crane)
        self.hung = load.rig_state == "HUNG" and load.hung_on == crane.name
        if self.set_down:
            self.up = float(lifting_path.hook_target(scene, crane, load, (0.0, 0.0, 0.0))[2])
            with lifting.on_still_sea(scene):
                self._ring(scene, crane, load)
        else:
            with lifting.on_still_sea(scene):
                p = lifting.above_load(scene, load, rigging=True, crane=crane)
            if p is None:
                self.checks, self.why = None, core.NO_LOAD
                return
            self.target = np.asarray(p, float)

    # -- the reach circle -------------------------------------------------------------------------------------------
    def _ring(self, scene, crane, load) -> None:
        """The furthest radius at which the hook can be put down on the crane's ground with a capacity in the chart."""
        rig = self.checks.rig
        if getattr(rig, "frame", False):               # an A-frame reaches along its tilt only: no circle
            return
        rows = [float(r) for c in self.checks.charts for r in c.radius]
        if not rows:
            return
        M = np.array(lifting._rest_matrix(crane.root))
        centre = np.array(self.checks.rig.slew_centre(self.values), float)           # model, mm
        c = (M @ np.r_[centre / 1000.0, 1.0])[:3]
        bottom = lifting.above_load(scene, load, rigging=False, crane=crane)
        d = bottom[:2] - c[:2] if bottom is not None else np.array((1.0, 0.0))
        first = math.atan2(d[1], d[0])
        z = self._ground + self.up

        def ok(a, r):
            p = np.array((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))
            got = core.at_point(self.checks, self.values, _model(M, p), self.boom)
            return got.why not in (core.OUT, core.NO_CAPACITY) and got.capacity is not None
        far = None
        for turn in range(8):                          # towards the load; a slew range (deck crane) may not go there
            a = first + turn * math.pi / 4.0
            far = core.reach(lambda r: ok(a, r), max(rows) + 2.0)
            if far is not None:
                break
        if far is None:
            return
        slew = rig.role.get("slew")
        lo, hi = rig.limits(slew) if slew else (-360.0, 360.0)
        limited = hi - lo < 359.0
        angles = np.linspace(0.0, 2.0 * math.pi, RING)
        pts = [(float(c[0] + far * math.cos(a)), float(c[1] + far * math.sin(a)), self._ground + 0.05)
               for a in angles]
        can = [not limited or ok(float(a), far) for a in angles]
        SHOWN["reach"] = far
        SHOWN["ring"] = [q for i in range(RING - 1) if can[i] and can[i + 1] for q in (pts[i], pts[i + 1])]

    # -- the mouse ----------------------------------------------------------------------------------------------------
    def move(self, context, event) -> None:
        """Note where the box belongs: the 3D view under the mouse."""
        from .ops_motion import _inside
        area = context.area
        region = None
        if area is not None and area.type == "VIEW_3D":
            region = next((r for r in area.regions if r.type == "WINDOW" and _inside(r, event)), None)
        if region is None:
            SHOWN.update(region=None, at=None)
        else:
            SHOWN.update(region=region.as_pointer(), at=(event.mouse_x - region.x, event.mouse_y - region.y))
            region.tag_redraw()

    def stands(self) -> None:
        """The crane stands somewhere else now (Place… / Move…)."""
        self.asked = ("crane",)

    def look(self, ray, ignore) -> None:
        """The set-down point under this ray is asked for."""
        self.asked = ("ray", tuple(ray[0]), tuple(ray[1]))
        self._ignore = ignore

    def tick(self, context) -> None:
        asked, self.asked = self.asked, None
        if asked is None:
            return
        try:
            spot = self._work_out(context, asked)
        except Exception as exc:  # noqa: BLE001 - as above
            SHOWN.update(spot=None, words=[(str(exc).rstrip("."), "")])
        else:
            if spot is not None:
                spot.note = self.note
            if spot is None:
                SHOWN.update(spot=None, words=[(self.why, "")] if self.why else [])
            else:
                SHOWN.update(spot=spot, words=core.words(spot))
        for area in context.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()

    def _work_out(self, context, asked):
        crane = lifting.plan(context.scene).cranes.get(self.crane)
        if self.checks is None or crane is None or crane.root is None:
            return None
        M = np.array(lifting._rest_matrix(crane.root))
        if asked[0] == "crane":
            if self.hung:                       # the load rides along: the pose is what it is
                return core.at_pose(self.checks, self.values)
            return core.at_point(self.checks, self.values, _model(M, self.target), self.boom)
        from .ops_lifting import surface_ob
        hit = surface_ob(context, asked[1], asked[2], self._ignore, self._ground)
        if hit is None:
            return None
        p = np.array(lifting.rest_point(context.scene, hit[0], hit[2]), float)
        p[2] += self.up
        return core.at_point(self.checks, self.values, _model(M, p), self.boom)

    def end(self, context) -> None:
        if self.timer is not None:
            try:
                context.window_manager.event_timer_remove(self.timer)
            except (ReferenceError, ValueError):
                pass
            self.timer = None
        SHOWN.update(words=[], spot=None, at=None, region=None, ring=[], reach=None)
        _draw_off()


def _model(M, world) -> np.ndarray:
    """A world point (m) in the crane's model frame (mm), by the crane's matrix ``M``."""
    return (np.linalg.inv(M) @ np.r_[np.asarray(world, float), 1.0])[:3] * 1000.0


# ---------------------------------------------------------------------------------------------------------------------
# drawing

def _draw_ring() -> None:
    ring = SHOWN["ring"]
    if not ring:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    under = lifting_path._under()
    batch = batch_for_shader(sh, "LINES", {"pos": ring})
    for width, colour in ((6.0, under), (2.5, lifting_path.MARK_RGB)):
        if colour is None:
            continue
        gpu.state.line_width_set(width)
        sh.uniform_float("color", colour)
        batch.draw(sh)
    gpu.state.line_width_set(1.0)
    gpu.state.blend_set("NONE")


def _draw_words() -> None:
    context = bpy.context
    region, rv3d, at, words = context.region, context.region_data, SHOWN["at"], SHOWN["words"]
    if SHOWN["ring"] and rv3d is not None:          # the circle's own name, at its furthest point towards the view
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        pts = [q for q in (location_3d_to_region_2d(region, rv3d, Vector(p)) for p in SHOWN["ring"]) if q is not None]
        if pts:
            top = max(pts, key=lambda q: q.y)
            _box(region, top.x, top.y + 4, [(f"Reach {_dist(SHOWN['reach'])}", "")])
    if words and at is not None and region.as_pointer() == SHOWN["region"]:
        _box(region, at[0] + 18, at[1] - 30, words, left_of=at[0] - 18)


def _dist(metres) -> str:
    from ..core import units_text as ut
    return ut.m(metres, 1)


def _box(region, x: float, y: float, words, left_of: float | None = None) -> None:
    """The pieces in a row on a dark box; near the right side left of the mouse."""
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    s = bpy.context.preferences.system.ui_scale
    size, pad, gap = 13 * s, 6 * s, 14 * s
    blf.size(0, size)
    widths = [blf.dimensions(0, text)[0] for text, _st in words]
    w = sum(widths) + gap * (len(words) - 1)
    h = size
    if left_of is not None and x + w + pad > region.width:
        x = left_of - w
    x = max(min(x, region.width - w - pad), pad)
    y = max(min(y, region.height - h - pad), pad)
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    x0, y0, x1, y1 = x - pad, y - pad, x + w + pad, y + h + pad
    batch = batch_for_shader(sh, "TRI_FAN", {"pos": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]})
    sh.uniform_float("color", (0.08, 0.08, 0.08, 0.92))
    batch.draw(sh)
    for (text, status), width in zip(words, widths):
        rgb = lifting_path.BAR_RGB.get(status, (1.0, 1.0, 1.0)) if status else (1.0, 1.0, 1.0)
        blf.color(0, rgb[0], rgb[1], rgb[2], 1.0)
        blf.position(0, x, y, 0)
        blf.draw(0, text)
        x += width + gap
    gpu.state.blend_set("NONE")


def _draw_on() -> None:
    if _HANDLES or bpy.app.background:
        return
    V = bpy.types.SpaceView3D
    _HANDLES.append(V.draw_handler_add(_draw_ring, (), "WINDOW", "POST_VIEW"))
    _HANDLES.append(V.draw_handler_add(_draw_words, (), "WINDOW", "POST_PIXEL"))


def _draw_off() -> None:
    while _HANDLES:
        bpy.types.SpaceView3D.draw_handler_remove(_HANDLES.pop(), "WINDOW")


def unregister() -> None:
    _draw_off()
