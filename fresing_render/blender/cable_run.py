"""A whole cable run along one drawn line, in the app (task 0879b): from the sea through the beach and the dunes inland, or the other way.

**One run per project**, ``scene.fresing.cable_run``. What is stored is what the user chose: the line with its points, the sections, the pit, the
film's pieces, how strong the marks are. All else is read when it is asked for: the machine is the thing its Drive moves, the digging part
the row of 4 Motion > Live ground that digs a narrow slot, its depth the joint that part sits on, the cables those that go down the
machine's guide (4 Motion > Cables). So a model update carries nothing over here.

``worked(scene)``   the line driven and checked (``core/cable_run``), kept until something of it changes; ``Worked``.
``apply(scene)``    after every change: the Drive item gets the run's own line (that item's line is not drawn: ``owns``).
``track_for``       Build asks this in place of the Drive's own plan (``drive.TRACKS``): the film's clock (``core/run_film``).
``after_drive``     the tool's joint, the camera and the caption's numbers, once the machine's places are keyed.
``ground_for``      what the run does to the live ground besides the slot (``soil.AFTER``): turning marks and the pit.

**It looks at shapes and it looks right. It is no calculation of forces, grip or strength.** Hand-over: ``tasks/0879/RUN-APP.md``."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass

import bpy
import numpy as np
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty,
                       StringProperty)

from ..core import cable_run as C
from ..core import drive as D
from ..core import land_lay as LL
from ..core import run_film as F
from ..core import run_ground as G
from ..core import units
from ..core import units_text as ut
from ..core.words import plural
from . import build, units_fields

MARK = "run"                       # in the Drive's ``extra``: this drive belongs to the cable run
PRESET = "Excavator"               # the tracks' speeds of a machine nobody chose one for
CLEAR = 0.30                       # m: the tool hangs this much over the ground when it is up
IN = 0.5                           # m of depth over which it comes down to its depth from there
DEPTHS = {"WATER": 2.0, "BEACH": 2.0, "GAP": 2.0, "INLAND": 1.5}
SPEEDS = {"WATER": 3.0, "BEACH": 3.0, "GAP": 2.0, "INLAND": 2.5}      # m/min
PLAN = 4.0                         # rows a second the run is planned at (an hour of work)
SINKS = 0.03                       # m its tracks sink into the live ground: standing on top of it they print dashes
LOOK = 1.0                         # m between two looks at the ground for the sections
CAMERA = "Cable run camera"
KINDS = [(G.WATER, "In the water", "The line lies under the sea here", 0), (G.BEACH, "Beach", "Dry sand", 1),
         (G.GAP, "Dune gap", "Between higher ground on both sides", 2), (G.INLAND, "Inland", "Land with a grass cover", 3)]
VIEWS = [(k, v, d, i) for i, (k, v, d) in enumerate((
    ("SIDE", "Beside it", "The camera goes along beside the machine"), ("BACK", "Behind it", "It follows behind the machine"),
    ("FRONT", "Before it", "It goes ahead and looks back at the machine"), ("TOP", "From above", "It looks down on the machine: good for a turn"),
    ("SLOT", "Along the slot", "It follows close behind, low over the slot"), ("FAR", "From far away", "The machine in its landscape"),
    ("PIT", "Into the pit", "It stands over the open pit at the inland end, with the machine beyond it"),
    ("ENDS", "Where the cables end", "It looks into the open pit: the guide comes up off the cables' ends, and the machine drives away")))]
_WORK: dict = {}                   # scene.session_uid -> Worked (the last one)
_FILM: dict = {}                   # scene.session_uid -> Film: what the last Build worked out
_BUSY = [False]
_TIMED: list = []
STATS: dict = {}


# ------------------------------------------------------------------------------------------------- what is stored

def _changed(self, _context) -> None:
    if not _BUSY[0]:
        apply(self.id_data)


def _typed(self, _context) -> None:
    """A section's own start or kind: it is the user's now."""
    if not _BUSY[0]:
        self.id_data.fresing.cable_run["own_sections"] = True
        apply(self.id_data)


def _start_typed(self, _context) -> None:
    """Between its neighbours, as in the view (``run_dots``): dragged past one it was gone, with the field still in the hand."""
    if _BUSY[0]:
        return
    scene = self.id_data
    s = settings(scene)
    i = next((i for i, r in enumerate(s.sections) if r == self), 0)
    if i == 0:
        self["start"] = 0.0                                      # the first one starts where the line starts
    else:
        try:
            q = read(scene)
            end = float(way(q["points"], q["marks"])[0][-1])
        except ValueError:
            end = math.inf
        lo = s.sections[i - 1].start + 1.0
        hi = s.sections[i + 1].start - 1.0 if i + 1 < len(s.sections) else end - 1.5
        self["start"] = round(min(max(self.start, lo), hi), 1) if hi > lo else 0.5 * (lo + hi)
    _typed(self, _context)


def _film_typed(self, _context) -> None:
    if not _BUSY[0]:
        self.id_data.fresing.cable_run["own_takes"] = True
        film_changed(self.id_data)


def _film_changed(self, _context) -> None:
    if not _BUSY[0]:
        film_changed(self.id_data)


def _camera_typed(self, _context) -> None:
    if _BUSY[0]:
        return
    scene = self.id_data
    item = item_of(scene)
    if self.camera and item is not None and not _no_steps_yet(scene, item):
        take_camera(scene)
    elif not self.camera:
        give_camera_back(scene)
    film_changed(scene)


class FRRunSection(bpy.types.PropertyGroup):
    """One stretch of the line: what ground it is, how deep the slot is there and how fast the machine goes."""
    start: FloatProperty(name="Starts at", unit="LENGTH", default=0.0, min=0.0, soft_max=2000.0, precision=1, update=_start_typed,
                         description="Metres along the line where this stretch begins; it ends where the next one begins")
    kind: EnumProperty(name="Ground", items=KINDS, default="BEACH", update=_typed,
                       description="What the line lies in here. It is read from the terrain and the sea; pick another when it is not right")
    depth: FloatProperty(name="Depth", unit="LENGTH", default=2.0, min=0.0, max=10.0, step=10, precision=2, update=_changed,
                         description="How deep the slot is here, from the ground down. 0 = the tool is up and the machine only drives. From one "
                                     "depth to the next it goes down or up on the way, on a slope of 1 in 10")
    speed: FloatProperty(name="Speed", default=3.0, min=0.1, soft_max=20.0, max=200.0, step=10, precision=1, update=_changed,
                         description="Metres per minute here. In a bend it goes slower when the outer track would run too fast")
    gives: FloatProperty(name="Walls give way", unit="LENGTH", default=0.0, min=0.0, soft_max=0.2, max=1.0, step=1, precision=3, update=_changed,
                         description="How far each wall of the slot lets itself be pushed aside. 0 = it stands like stone. A few "
                                     "centimetres allow much tighter bends; what is true for your soil only you know")


class FRRunTake(bpy.types.PropertyGroup):
    """A piece of the film: a stretch of the line, shown in some seconds by its own camera."""
    start: FloatProperty(name="From", unit="LENGTH", default=0.0, min=0.0, soft_max=2000.0, precision=1, update=_film_typed,
                         description="Metres along the line where this piece of the film begins")
    end: FloatProperty(name="To", unit="LENGTH", default=10.0, min=0.0, soft_max=2000.0, precision=1, update=_film_typed,
                       description="Metres along the line where it ends. What lies between two pieces is dug and laid, and not shown")
    seconds: FloatProperty(name="Seconds", default=6.0, min=0.5, soft_max=30.0, max=600.0, step=50, precision=1, update=_film_typed,
                           description="How long this piece is in the film. The machine is shown that much quicker than it really is")
    view: EnumProperty(name="Camera", items=VIEWS, default="SIDE", update=_film_typed, description="From where this piece is seen")


class FRCableRun(bpy.types.PropertyGroup):
    line: StringProperty()                                       # JSON: points, own, marks, back, z ('' = nothing drawn)
    sections: CollectionProperty(type=FRRunSection)
    sections_index: IntProperty(name="Section", default=0, min=0, description="Which section of the line is chosen")
    own_sections: BoolProperty(default=False)                    # the user set a start or a kind: they stay when the line changes
    takes: CollectionProperty(type=FRRunTake)
    takes_index: IntProperty(name="Piece of the film", default=0, min=0, description="Which piece of the film is chosen")
    own_takes: BoolProperty(default=False)
    pit: BoolProperty(name="Open pit inland", default=True, update=_changed,
                      description="At the inland end the slot opens into a plain pit with sloping sides: the cables come out there and lie "
                                  "ready for the land cable. The machine drives on without digging before it")
    pit_long: FloatProperty(name="Length", unit="LENGTH", default=8.0, min=1.0, soft_max=30.0, max=100.0, precision=1, update=_changed,
                            description="The pit's floor along the line. Its sides slope as the soil would lie")
    pit_wide: FloatProperty(name="Width", unit="LENGTH", default=3.0, min=0.5, soft_max=20.0, max=100.0, precision=1, update=_changed,
                            description="The pit's floor across the line")
    pit_deep: FloatProperty(name="Depth", unit="LENGTH", default=0.0, min=0.0, soft_max=5.0, max=10.0, precision=2, update=_changed,
                            description="0 = as deep as the cables come out, so they lie on its floor")
    marks: FloatProperty(name="Turning marks", default=100.0, min=0.0, max=200.0, step=500, precision=0, subtype="PERCENTAGE", update=_film_changed,
                         description="Tracks that run at different speeds push the ground sideways: low ridges beside them in a bend, a churned "
                                     "patch where the machine turned on the spot. 0 = none")
    turf: FloatProperty(name="Torn grass", default=100.0, min=0.0, max=200.0, step=500, precision=0, subtype="PERCENTAGE", update=_film_changed,
                        description="Pieces of the grass cover lie torn beside the slot, where the ground has grass. 0 = none")
    camera: BoolProperty(name="Its own camera", default=True, update=_camera_typed,
                         description="On: a camera of its own goes along in every piece. Off: the film's camera stays as you set it")
    caption: BoolProperty(name="Track speeds in the caption", default=False,
                          description="The video says how fast the left and the right track run and how deep the slot is")


units_fields.twins(FRRunSection, "distance", None, "start", "depth", "gives")
units_fields.twins(FRRunSection, "speed", "m/min", "speed")
units_fields.twins(FRRunTake, "distance", None, "start", "end")
units_fields.twins(FRCableRun, "distance", None, "pit_long", "pit_wide", "pit_deep")

SCENE_PROPS = {"cable_run": PointerProperty(type=FRCableRun)}


# ------------------------------------------------------------------------------------------------- the line

def settings(scene):
    return getattr(getattr(scene, "fresing", None), "cable_run", None)


def there(scene) -> bool:
    s = settings(scene)
    return s is not None and bool(s.line)


def read(scene) -> dict:
    """{"points": (n, 2) list, "own", "marks", "back", "z"}. ValueError when it is damaged."""
    s = settings(scene)
    try:
        q = json.loads(s.line)
        P = np.asarray(q["points"], float).reshape(-1, 2)
        n = len(P)
        own = [bool(v) for v in q.get("own", [True] * n)]
        marks = sorted({int(i) for i in q.get("marks", ())})
        if n < 2 or not np.isfinite(P).all() or len(own) != n or any(not 0 < i < n - 1 for i in marks):
            raise ValueError
        z = q.get("z")
        return {"points": P, "own": own, "marks": marks, "back": bool(q.get("back")), "z": None if z is None else float(z)}
    except (ValueError, KeyError, TypeError):
        raise ValueError("The line of the cable run is damaged. Draw it again.") from None


def put(scene, points, own=None, marks=(), back: bool = False, z: float | None = None) -> None:
    """The line into the project (nothing is worked out yet: ``apply``)."""
    P = np.asarray(points, float).reshape(-1, 2)
    own = [True] * len(P) if own is None else [bool(v) for v in own]
    settings(scene).line = json.dumps({"points": np.round(P, 4).tolist(), "own": [int(v) for v in own], "marks": sorted(int(i) for i in marks),
                                       "back": bool(back), "z": None if z is None else round(float(z), 4)}, separators=(",", ":"))


def of_route(scene, route: C.Route, z=None) -> None:
    put(scene, route.points, route.own, route.marks, route.backwards, z)


# ------------------------------------------------------------------------------------------------- the machine

def item_of(scene):
    """The Drive item that plays the run."""
    from . import drive as DR
    if getattr(scene, "fresing", None) is None:
        return None
    for it in DR.items(scene):
        if f'"{MARK}":1' in it.data:
            return it
    return None


def owns(item) -> bool:
    """This drive's line is the run's: it is changed there."""
    return item is not None and f'"{MARK}":1' in item.data


def machine_of(scene):
    from . import drive as DR
    it = item_of(scene)
    return DR.thing_of(scene, it) if it is not None else None


def _below(ob, top) -> bool:
    n = 0
    while ob is not None and n < 400:
        if ob == top:
            return True
        ob, n = build.above(ob), n + 1
    return False


def digging(scene, top=None) -> list:
    """The rows of 4 Motion > Live ground that dig a slot with this machine."""
    from . import soil
    top = top or machine_of(scene)
    return [row for row, ob in soil.entries(scene) if row.slot and top is not None and _below(ob, top)]


def lay_of(scene, top=None):
    """The guide with its cables that this machine lays, or None."""
    from . import paths_ground as PG
    top = top or machine_of(scene)
    for lay in PG.lays(scene):
        if lay.guide is not None and top is not None and PG.cables_of(scene, lay) and _below(lay.guide, top):
            return lay
    return None


def tool_joint(scene, top=None):
    """The joint that lets the digging part down: the nearest one it sits on, on the machine (not a track's or a wheel's own)."""
    from . import paths_ground as PG
    top = top or machine_of(scene)
    rows = digging(scene, top)
    if not rows:
        return None
    wheels = {w.joint for track in scene.fresing.tracks for w in track.wheels}
    return next((j for j in PG._joints_above(scene, rows[0].part)
                 if j.name not in wheels and j.motion is not None and _below(j.motion, top)), None)


def _points_of(scene, ob, into) -> np.ndarray:
    """A part's points in the numbers of ``into`` (4 x 4 from the world)."""
    from . import logic, soil
    got = []
    for o in soil._meshes(scene, ob) or ([ob] if ob.type == "MESH" else []):
        v = np.empty(3 * len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get("co", v)
        M = into @ np.array(logic.world(o), float)
        got.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(got) if got else np.zeros((0, 3))


class JointTool:
    """What ``core/cable_run`` asks of a tool, on a joint of the model: ``at(depth)``; and back: ``value(depth)`` = the joint's value there."""

    def __init__(self, blades, mouth, kind: str, origin, axis, now: float, lo: float, hi: float, name: str):
        self.blades, self.mouth, self.kind, self.now, self.name = blades, mouth, kind, now, name
        self.o, self.a = np.asarray(origin, float), np.asarray(axis, float)
        if kind == "ROTATE" and abs(self.a[1]) < 0.985:
            raise C.RunError(f"The joint '{name}' that lets the digging part down must turn about a pin across the machine, or slide.")
        v = np.linspace(lo, hi, 1201)
        digs = np.concatenate([b.outline for b in blades if b.cuts is not None])
        low = np.array([self._moved(digs, q)[:, 1].min() for q in v])
        deep = int(np.argmin(low))
        # the way from the deepest place up to the side where it comes highest without turning back
        sides = []
        for way in (-1, 1):
            i = deep
            while 0 <= i + way < len(v) and low[i + way] >= low[i] - 1e-9:
                i += way
            sides.append((float(low[i]), i))
        _top, up = max(sides)
        rows = np.arange(deep, up + (1 if up >= deep else -1), 1 if up >= deep else -1)
        self._low, keep = np.unique(np.round(low[rows], 7), return_index=True)
        self._v = v[rows][keep]
        self.most = float(max(-self._low[0], 0.0))
        self.top = float(self._low[-1])                       # as high as it comes

    def _moved(self, q, v: float):
        q, d = np.asarray(q, float), v - self.now
        if self.kind != "ROTATE":
            return q + self.a[[0, 2]] * d
        d *= math.copysign(1.0, -self.a[1])                   # about -y the x axis goes to z
        c, s = math.cos(d), math.sin(d)
        r = q - self.o[[0, 2]]
        return np.stack([r[..., 0] * c - r[..., 1] * s, r[..., 0] * s + r[..., 1] * c], axis=-1) + self.o[[0, 2]]

    def value(self, depth):
        """The joint's value with the tool this deep; 0 = up, ``CLEAR`` over the ground (or as high as it comes)."""
        d = np.asarray(depth, float)
        low = min(CLEAR, self.top) * np.clip(1.0 - d / IN, 0.0, 1.0) - d
        return np.interp(low, self._low, self._v)

    def at(self, depth: float):
        if depth > self.most + 1e-4:
            raise C.RunError(f"The tool goes {ut.m(self.most)} deep at most, not {ut.m(depth)}: '{self.name}' ends there.")
        v = float(np.interp(-depth, self._low, self._v))
        m = self.mouth
        if m is not None:
            m = (float(self._moved((m[0], m[2]), v)[0]), m[1])
        return [C.replace(b, outline=self._moved(b.outline, v)) for b in self.blades], m

    def mouth_at(self, depth: float) -> tuple:
        """(x, z) of the middle of the slot's bottom at the guide."""
        v = float(np.interp(-depth, self._low, self._v))
        return tuple(self._moved((self.mouth[0], self.mouth[2]), v)) if self.mouth is not None else (0.0, -depth)


def _frame(scene, item, ob) -> np.ndarray:
    """4 x 4: the world -> machine coordinates (x ahead, y left, z up from under its tracks), where it stands now."""
    from . import drive as DR
    from . import logic
    W = np.array(logic.world(ob), float)
    return DR.standing(item, W) @ np.linalg.inv(W)


def machine(scene) -> C.Machine:
    """What the core needs of the machine, read from the model. RunError / ValueError: a sentence that says what is missing."""
    from . import drive as DR
    from . import joints, paths, paths_sea, soil
    from . import paths_ground as PG
    item = item_of(scene)
    ob = DR.thing_of(scene, item) if item is not None else None
    if ob is None:
        raise C.RunError("The run has no machine: select it and press Use selected.")
    rows = digging(scene, ob)
    if not rows:
        raise C.RunError("Nothing digs yet: click the part that digs and press This part digs.")
    j = tool_joint(scene, ob)
    if j is None:
        raise C.RunError(f"'{soil.shown_name(rows[0].part)}' cannot go down: give it a joint that slides or turns (3 Joints).")
    into = _frame(scene, item, ob)
    blades = []
    for row in rows:
        blades.append(C.blade_from(_points_of(scene, row.part, into), soil.shown_name(row.part)))
        b = blades[-1]
        b.cuts = max(float(row.slot_width), b.thickness) if row.slot_width else b.thickness
        # what digs all round digs itself clear: it alone never needs a bend wider than ten times its own length
        x, z = b.outline.T
        long = 0.5 * abs(float(np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1)))) / max(float(np.ptp(z)), 1e-6)
        b.thickness = max(min(b.thickness, b.cuts - 0.1 * long), 0.1 * b.cuts)
    lay, mouth, cables = lay_of(scene, ob), None, []
    if lay is not None:
        from . import logic
        guide = C.blade_from(_points_of(scene, lay.guide, into), soil.shown_name(lay.guide))
        if any(q.name == j.name for q in PG._joints_above(scene, lay.guide)):
            blades.append(guide)
        M = into @ np.array(logic.world(lay.guide), float)
        mouth = tuple(float(v) for v in M[:3, :3] @ np.array(lay.mouth) + M[:3, 3])
        its = [it for it in PG.cables_of(scene, lay) if it.enabled]
        wide = sum(it.diameter for it in its) + float(lay.gap) * max(len(its) - 1, 0)
        side = 0.5 * wide
        fits = wide <= float(lay.width) + 1e-6
        for it in its:                                        # beside each other as they fit; else as if all lay in the middle
            r = 0.5 * float(it.diameter)
            cables.append(C.Cable(paths_sea.min_bend(it) or 0.0, f"cable '{paths.label(it)}'", 2 * r, (side - r) if fits else 0.0))
            side -= 2 * r + float(lay.gap)
    lo, hi = joints.limits(j) if j.use_limits else ((-0.5 * math.pi, 0.5 * math.pi) if j.kind == "ROTATE" else (-12.0, 12.0))
    now = joints.get_value(j)
    o, a = joints.axis_world(j)
    o = into[:3, :3] @ np.array(o) + into[:3, 3]
    a = into[:3, :3] @ np.array(a)
    tool = JointTool(blades, mouth, j.kind, o, a / max(np.linalg.norm(a), 1e-9), now, min(lo, now), max(hi, now), j.name)
    m = DR.measured(item)
    tracks = DR.model_of(item)
    if not isinstance(tracks, C.Tracked):
        from ..core import drive_models
        tracks = drive_models.make("tracked", PRESET)
    L, W = 0.5 * m["size"][0], 0.5 * m["size"][1]
    cx, cy = m["box"]
    out = [C.Outline("machine", [(cx + L, cy + W), (cx - L, cy + W), (cx - L, cy - W), (cx + L, cy - W)])]
    return C.Machine(tracks, tool, cables, out)


def _shoes(scene, item, ob) -> list:
    """Where its tracks stand on the ground, for the turning marks."""
    from . import drive as DR
    from . import track_ride as TR
    rig = TR.rig_of_thing(scene, ob)
    if rig is not None:
        sp = TR.spec(rig)
        out = []
        for s in sp["sets"]:
            for t in s["tracks"]:
                low = min(z for _x, z in t["shape"])
                x = [x for x, z in t["shape"] if z < low + 0.06]          # what of it lies on the ground
                out.append(G.Shoe(0.5 * (min(x) + max(x)), float(t["y"]), max(0.5 * (max(x) - min(x)), 0.2), float(t["half"])))
        if out:
            return out
    spec = DR.model_of(item).spec if isinstance(DR.model_of(item), C.Tracked) else None
    if spec is None:
        return []
    return [G.Shoe(0.0, y * 0.5 * spec.gauge, 0.5 * spec.length, 0.5 * spec.shoe) for y in (1, -1)]


# ------------------------------------------------------------------------------------------------- the sections, from the ground

def way(P, marks=(), step: float = LOOK) -> tuple:
    """(s, xy) along the line as it is driven, about every ``step`` metres."""
    cut = [0, *marks, len(P) - 1]
    ss, pts, at = [], [], 0.0
    for a, b in zip(cut[:-1], cut[1:]):
        cv = D.Curve(np.asarray(P, float)[a:b + 1])
        s = np.linspace(0.0, cv.length, max(int(math.ceil(cv.length / step)), 2) + 1)
        k = 1 if ss else 0
        ss.append(at + s[k:])
        pts.append(np.asarray(cv.point(s), float).reshape(-1, 2)[k:])
        at += cv.length
    return np.concatenate(ss), np.concatenate(pts)


def kinds_along(scene, P, marks=()) -> list:
    """[(start, kind)] as the terrain and the sea say it."""
    from . import maker_terrain, surroundings
    s, xy = way(P, marks)
    t = maker_terrain.current(scene)
    if t is None:
        return [(0.0, G.INLAND)]
    x, y = xy.T
    z = t.height(x, y)
    level = surroundings.waterline(scene)
    d = np.gradient(xy, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    beside = []
    for way_ in (1.0, -1.0):
        q = [t.height(x - way_ * o * d[:, 1], y + way_ * o * d[:, 0]) for o in np.linspace(0.4 * G.SIDE, G.SIDE, 5)]
        beside.append(np.max(q, axis=0) - z)
    return G.sections_at(s, z < level if level is not None else np.zeros(len(s), bool), t.kind_at(x, y) == "grass", np.minimum(*beside))


@dataclass
class Row:
    """A section as plain values: what an edit in the view works on."""
    start: float
    kind: str
    depth: float
    speed: float
    gives: float


def rows_of(scene) -> list:
    return sorted((Row(float(r.start), r.kind, float(r.depth), float(r.speed), float(r.gives)) for r in settings(scene).sections), key=lambda r: r.start)


def rows_for(scene, q: dict, old: list, own: bool, was: dict | None = None) -> list:
    """The sections of the line ``q``. What the user typed for a kind of ground stays with it. ``own``: the user's own starts and kinds stay at
    their places in the world (``was`` = the line they were set on)."""
    if own and old:
        s, xy = way(q["points"], q["marks"])
        if was is not None and not (len(was["points"]) == len(q["points"]) and np.allclose(was["points"], q["points"])):
            s0, xy0 = way(was["points"], was["marks"])
            for r in old[1:]:
                at = np.array([np.interp(r.start, s0, xy0[:, k]) for k in (0, 1)])
                r.start = float(s[np.argmin(np.hypot(*(xy - at).T))])
        out = [old[0]]
        for r in sorted(old[1:], key=lambda r: r.start):
            if out[-1].start + 0.5 < r.start < s[-1] - 1.0:
                out.append(r)
        return out
    left, out = list(old), []
    for start, kind in kinds_along(scene, q["points"], q["marks"]):
        same = next((o for o in left if o.kind == kind), None)
        if same is not None:
            left.remove(same)
        else:
            same = next((o for o in reversed(out) if o.kind == kind), None) or Row(0.0, kind, DEPTHS[kind], SPEEDS[kind], 0.0)
        out.append(C.replace(same, start=round(float(start), 1)))
    return out


def make_sections(scene, again: bool = False, was: dict | None = None) -> None:
    """The sections of the line as it lies now (``rows_for``) into the list; ``again``: also what the user set goes back to the ground's."""
    s = settings(scene)
    if again:
        s["own_sections"] = False
    keep_rows(scene, rows_for(scene, read(scene), rows_of(scene), s.own_sections, was))


def keep_rows(scene, rows: list) -> None:
    s = settings(scene)
    while len(s.sections) > len(rows):
        s.sections.remove(len(s.sections) - 1)
    while len(s.sections) < len(rows):
        s.sections.add()
    for r, q in zip(s.sections, rows):
        r.name = G.NAMES[q.kind]
        r["start"], r["kind"] = q.start, [k[0] for k in KINDS].index(q.kind)
        r["depth"], r["speed"], r["gives"] = q.depth, q.speed, q.gives
    s["sections_index"] = min(s.sections_index, max(len(s.sections) - 1, 0))


# ------------------------------------------------------------------------------------------------- the line driven and checked

class Worked:
    """The run as it is now. ``why`` = what is missing before it can be checked ("" = nothing); ``run`` None then."""

    def __init__(self):
        self.key = self.run = self.route = self.machine = self.pit = None
        self.why, self.inland, self.ends, self.opens = "", "", None, None
        self.s = self.xy = self.soil = self.units = None
        self.notes = []                                     # what is good to know, in words


def _key(scene) -> tuple:
    from . import drive as DR
    from . import joints, logic, soil
    s = settings(scene)
    item = item_of(scene)
    ob = DR.thing_of(scene, item) if item is not None else None
    out = [s.line, tuple((r.start, r.kind, r.depth, r.speed, r.gives) for r in s.sections), s.pit, s.pit_long, s.pit_wide, s.pit_deep, scene.fresing.soil.kind]
    if ob is None:
        return (*out, None)
    out += [ob.name, item.measured, tuple(item.front), DR.read(item).preset]
    j = tool_joint(scene, ob)
    rows = digging(scene, ob)
    out += [tuple((soil.shown_name(r.part), r.part.name, round(r.slot_width, 5)) for r in rows)]
    if j is not None:
        M = np.linalg.inv(np.array(logic.world(j.motion), float))
        parts = [r.part for r in rows]
        lay = lay_of(scene, ob)
        if lay is not None:
            from . import paths_ground as PG
            parts.append(lay.guide)
            out += [tuple(lay.mouth), round(lay.width, 5), round(lay.gap, 5),
                    tuple((it.name, round(it.diameter, 5), it.enabled, round(float(getattr(it, "mbr", 0.0)), 4)) for it in PG.cables_of(scene, lay))]
        out += [j.name, j.kind, j.use_limits, tuple(round(v, 6) for v in joints.limits(j)),
                tuple(np.round(M @ np.array(logic.world(p), float), 5).tobytes() for p in parts)]
    return tuple(out)


def _pit(s, m: C.Machine, depth: float, P, h: float, at_end: bool, soil: str):
    """(the pit, metres from its middle to the machine's point then) for a tool that stands at ``P``, heading ``h``, ``depth`` deep."""
    blades, mouth = m.tool.at(depth)
    dig = max(float(b.outline[:, 0].max()) for b in blades if b.cuts is not None)
    mx, mz = m.tool.mouth_at(depth) if mouth is not None else (min(float(b.outline[:, 0].min()) for b in blades), -depth)
    deep = float(s.pit_deep) or max(-mz, depth, 0.3)          # (they lie on the slot's bottom)
    # at the inland end the machine stands right at its upright end; at the start what was dug ahead of the cables' ends is inside it
    x = max(mx - 2.2 - 0.15 * float(s.pit_long), dig - 0.5 * float(s.pit_long) - 0.5 * deep) if not at_end else _wall(m) - 0.5 * float(s.pit_long)
    return G.Pit(float(P[0] + x * math.cos(h)), float(P[1] + x * math.sin(h)), h, float(s.pit_long), float(s.pit_wide), deep, soil, face=at_end), x


def _wall(m: C.Machine) -> float:
    """m along the machine of the pit's upright end: close behind it as it stands there, its tool still down."""
    return min(float(p[0]) for o in m.outlines for p in o.points) - 0.1


def _past(m: C.Machine, depth: float) -> float:
    """m the guide still goes on once the cables' ends are out of it: they lie in the pit, just before its upright end."""
    return max(float(m.tool.mouth_at(depth)[0]) - _wall(m), 0.0) + 0.4


def _soil_name(scene) -> str:
    from . import soil
    return soil.KINDS.get(scene.fresing.soil.kind, "Dry sand")


TURNS = math.radians(12.0)                                 # a turn on the spot by less than this is a corner the cables take as they are
UP, OFF = "Tool up", "Drives off"                          # the stretches the run puts in by itself


RISES = 0.065                                              # m the tool comes up per metre driven before a turn on the spot
STEEP = 0.15                                               # … and at most, where there is little room
SINKS_IN = 0.065                                           # … and goes in per metre: the guide behind it stands on the slot's bottom all the way


def _sinks(depth: float, room: float) -> float:
    """m the tool goes in per metre driven, with ``room`` metres for it: standing still it would press the cables behind it down through the ground."""
    return max(depth, 0.1) / min(max(depth, 0.1) / SINKS_IN, max(room, 1.0))


def _after_turns(P, marks, secs, m: C.Machine) -> list:
    """The sections with a turn on the spot as a crew does it: the tool comes up as the machine drives, far enough before the corner that the cables lie
    open there in a bow no tighter than they take (``land_lay.bow_room``); it turns; the tool goes down again as it drives on."""
    out, at = list(secs), 0.0
    cut = [0, *marks, len(P) - 1]
    legs = [D.Curve(np.asarray(P, float)[a:b + 1]) for a, b in zip(cut[:-1], cut[1:])]
    bend = max((c.bend + abs(c.side) for c in m.cables), default=0.0)
    free = 0.0                                               # from here on the line is not yet a turn's
    for a, b in zip(legs[:-1], legs[1:]):
        at += a.length
        turn = abs(float(D.wrap(float(b.heading(np.array([0.0]))[0]) - float(a.heading(np.array([a.length]))[0]))))
        here = [q for q in out if q.start <= at + 1e-6][-1]
        if turn < TURNS or here.depth <= 0.0 or not m.cables:
            free = at
            continue
        lies = LL.bow_room(turn, max(-m.tool.mouth_at(0.0)[0], 0.0), LL.WIDER * bend) + LL.FLAT * bend + 0.5
        room = 0.9 * (at - max(free, here.start if here.eases is None else 0.0))
        rise = min(here.depth / RISES, max(room - lies, here.depth / STEEP))        # (the open bow first, then how gently it comes up)
        less = min(room / (lies + rise), 1.0)                # (a short line: as far as it goes; Build says it when the bow gets too tight)
        up, down = at - less * (lies + rise), at + 0.5
        then = [q for q in out if q.start <= down][-1]
        eases = _sinks(then.depth, 0.65 * b.length)
        out = [q for q in out if q.start < up - 1e-6 or q.start > down]
        out += [C.Section(up, UP, 0.0, here.speed, eases=here.depth / max(less * rise, 0.1)),
                C.replace(then, start=down, eases=eases)]
        out.sort(key=lambda q: q.start)
        free = down + then.depth / eases
    return out


def _outside(scene, s, xy) -> str:
    """What of the line lies beside the terrain, in words ("" = nothing): the ground there is only taken on from its edge."""
    from . import maker_terrain
    t = maker_terrain.current(scene)
    if t is None:
        return ""
    x0, y0, x1, y1 = t.rect
    out = np.flatnonzero((xy[:, 0] < x0 - 0.1) | (xy[:, 0] > x1 + 0.1) | (xy[:, 1] < y0 - 0.1) | (xy[:, 1] > y1 + 0.1))
    if not len(out):
        return ""
    return f"From {ut.about(s[out[0]])} on the line leaves the ground that is there: make the terrain bigger, or move the line."


def work_out(scene, q: dict, rows: list) -> Worked:
    """The line ``q`` with the sections ``rows`` (the project's own, or a copy in the hand). ValueError in words."""
    w = Worked()
    s = settings(scene)
    P, marks = q["points"], q["marks"]
    w.s, w.xy = way(P, marks, 0.25)
    L = float(w.s[-1])
    secs = [C.Section(float(r.start), G.NAMES[r.kind], float(r.depth), float(r.speed) / 60.0, None, float(r.gives))
            for r in rows] or [C.Section(0.0, "Beach", 2.0)]
    kinds = [r.kind for r in rows] or [G.BEACH]
    w.machine = m = machine(scene)
    secs = _after_turns(P, marks, secs, m)
    w.route = C.Route(P, secs, tuple(marks), q["back"], q["own"])
    first, last = ((G.WATER, G.BEACH, G.GAP, G.INLAND).index(k) for k in (kinds[0], kinds[-1]))
    w.inland = "START" if last < first else "END"
    soil = w.soil = _soil_name(scene)
    out = _outside(scene, w.s, w.xy)
    if out:
        w.notes.append(out)
    if s.pit and first == last == 0:
        w.notes.append("No open pit: both ends of the line lie in the water.")
    elif s.pit:
        if float(s.pit_long) > 0.5 * L:
            raise C.RunError(f"The pit is {ut.m(s.pit_long)} long and the whole line only {ut.m(L)}: that is too short for the pit. Make the "
                             "pit shorter, or draw the line further.")
        back = -min(p[0] for p in m.outlines[0].points)                        # its tail
        first = secs[0] if w.inland == "START" else secs[-1]
        if first.depth > 0.0:
            if w.inland == "END":
                need = back + 2.5                              # it drives off by about its own length
                w.ends = L - need - 2.0
                goes = first.depth / first.eases if first.eases else 0.0       # (after a turn it is still going down there)
                if w.ends < max(first.start + goes + 2.0, 5.0):
                    raise C.RunError(f"The last section is too short for the pit: the machine needs {ut.m(need + 4.0)} of line behind where the "
                                     "digging starts there. Draw the line further, or take the pit off.")
                if secs[0].depth > 0.0 and secs[0].eases is None and m.cables:
                    end = min([q.start for q in secs[1:]] + [w.ends])
                    secs[0] = C.replace(secs[0], eases=_sinks(secs[0].depth, 0.9 * end))
                w.route = C.Route(P, [*secs, C.Section(w.ends, OFF, 0.0, first.speed)], tuple(marks), q["back"], q["own"])
                w.opens = w.ends
            else:
                w.opens = 0.0
        else:
            w.notes.append("No open pit: the tool is up at the inland end. Give that section a depth, then the cables come out there.")
    w.run = run = C.work_out(w.route, m)
    if w.opens is not None and float(s.pit_deep) > first.depth + 0.05:
        w.notes.append(f"The pit is {ut.m(float(s.pit_deep) - first.depth)} deeper than the slot: the cables' ends stand out over its floor. "
                       "Depth 0 puts the floor right under them.")
    if w.opens is not None:
        if w.inland == "END":
            i = int(np.searchsorted(run.s, w.ends, side="left"))
            i = min(i, len(run.s) - 1)
            w.pit, _x = _pit(s, m, float(run.route.sections[-2].depth), run.xy[i], float(run.heading[i]), True, soil)
        else:
            w.pit, x = _pit(s, m, float(run.depth[0]) or secs[0].depth, run.xy[0], float(run.heading[0]), False, soil)
            w.opens = x + 0.5 * float(s.pit_long) + w.pit.deep / w.pit.rise + back + 1.0
            if w.opens > run.length - 2.0:
                raise C.RunError(f"The line is too short for the pit: it is open when the machine has gone {ut.m(w.opens)}. Draw the line "
                                 "further, make the pit shorter, or take it off.")
    return w


def worked(scene) -> Worked | None:
    """The run driven and checked; kept until something of it changes. None: no line is drawn."""
    if not there(scene):
        return None
    try:
        key = _key(scene)
    except ValueError as exc:
        w = Worked()
        w.why = str(exc)
        return w
    got = _WORK.get(scene.session_uid)
    if got is not None and got.key == key and got.units is units.current():
        return got
    import time
    t0 = time.perf_counter()
    try:
        w = work_out(scene, read(scene), rows_of(scene))
    except ValueError as exc:                                 # (RunError too)
        w = Worked()
        w.why = str(exc)
        try:
            q = read(scene)
            w.s, w.xy = way(q["points"], q["marks"], 0.25)
        except ValueError:
            pass
    w.key, w.units = key, units.current()
    STATS["worked"] = time.perf_counter() - t0
    _WORK[scene.session_uid] = w
    return w


def known(scene) -> Worked | None:
    """What was worked out last, when it still is the run's (the panel: nothing is worked out while it is drawn)."""
    got = _WORK.get(getattr(scene, "session_uid", 0))
    try:
        return got if got is not None and there(scene) and got.key == _key(scene) else None
    except ValueError:
        return got


def words_again(scene) -> None:
    """The user reads other units now: the sentences are written again, from a timer (the panel only draws)."""
    got = _WORK.get(getattr(scene, "session_uid", 0))
    if got is None or got.units is units.current() or bpy.app.background:
        return
    name = scene.name

    def do():
        here = bpy.data.scenes.get(name)
        if here is not None and there(here):
            worked(here)
            for win in bpy.context.window_manager.windows:
                for area in win.screen.areas:
                    if area.type == "VIEW_3D":
                        area.tag_redraw()

    if not _TIMED or not bpy.app.timers.is_registered(_TIMED[0]):
        _TIMED[:] = [do]
        bpy.app.timers.register(do, first_interval=0.05)


def soil_changed(scene) -> None:
    """``soil.CHANGED``: another soil stands at another slope: the pit is another one, and the film is out of date."""
    got = _WORK.get(scene.session_uid)
    if got is not None and got.soil is not None and got.soil != _soil_name(scene) and there(scene):
        apply(scene, sections=False)


# ------------------------------------------------------------------------------------------------- after a change

def _drive(scene, w: Worked, q: dict, preset: str) -> D.Drive:
    d = w.run.drive("tracked", preset) if w.run is not None else D.drawn("tracked", q["points"], preset)
    d.extra = {**dict(d.extra), MARK: 1}
    if q["z"] is not None:
        d.extra["z"] = q["z"]
    return d


def _no_steps_yet(scene, item) -> bool:
    return not any(b.kind == "DRIVE" and b.drive == item.name for a in scene.fresing.animations for b in a.blocks)


def apply(scene, sections: bool = True, was: dict | None = None) -> None:
    """After every change of the run: its sections, its checks, its Drive, its film's pieces. ``was`` = the line before."""
    from . import drive as DR
    if _BUSY[0] or not there(scene):
        return
    _BUSY[0] = True
    try:
        q = read(scene)
        if sections:
            make_sections(scene, was=was)
        w = worked(scene)
        item = item_of(scene)
        if item is not None and w is not None:
            text = json.dumps(D.to_data(_drive(scene, w, q, DR.read(item).preset or PRESET)), separators=(",", ":"))
            if text != item.data:
                item.data = text
            if w.run is not None:
                make_takes(scene, w)
            _FILM.pop(scene.session_uid, None)
            if not _no_steps_yet(scene, item):
                DR.changed(scene, item)
    finally:
        _BUSY[0] = False
    _redraw()


def film_changed(scene) -> None:
    """Something only the film knows changed: its steps get their new length, a built animation is out of date."""
    from . import drive as DR
    if _BUSY[0] or not there(scene):
        return
    _BUSY[0] = True
    try:
        _FILM.pop(scene.session_uid, None)
        item = item_of(scene)
        if item is not None and not _no_steps_yet(scene, item):
            DR.changed(scene, item)
    finally:
        _BUSY[0] = False


def _redraw() -> None:
    from . import drive_view as V
    if not bpy.app.background:
        V.redraw()


def make_takes(scene, w: Worked, again: bool = False) -> None:
    """The film's pieces by themselves, unless the user changed one."""
    s = settings(scene)
    if again:
        s["own_takes"] = False
    if s.own_takes and len(s.takes):
        return
    got = F.takes_of(w.run)
    ways = [(q.start + (w.run.depth[int(np.searchsorted(w.run.s, q.start))] / q.eases if q.eases else 0.0), n.start)
            for q, n in zip(w.route.sections, w.route.sections[1:]) if q.name == UP]
    for a, b in ways:                                         # the tool comes out, the bow, the turn and the tool going in again are one piece
        one = next((t for t in got if t.view == "TOP" and a <= 0.5 * (t.s0 + t.s1) <= b + 1.0), None)
        if one is None:
            continue
        one.s0, one.s1 = max(a - 3.0, 0.0), min(b + 8.0, w.run.length)
        one.seconds = F._seconds(w.run, one.s0, one.s1) + 1.0
        got = [t for t in got if t is one or not one.s0 - 2.0 <= t.s0 < one.s1]
        for t in got:
            if t is not one and t.s0 < one.s0:
                t.s1 = min(t.s1, one.s0)
    if w.pit is not None and w.inland == "END":               # the cables' ends run over the machine and out; then the open pit with it beyond
        L, e = w.run.length, w.ends
        front = max(float(p[0]) for o in w.machine.outlines for p in o.points)
        long = 2.5 * (front - w.machine.tool.mouth_at(w.pit.deep)[0])      # (up from the ground before it, over the wheels, down the guide)
        at = min(max(e - long, 0.0, *(n + 3.0 for _a, n in ways if n + 11.0 < e)), e - 8.0)
        got = [t for t in got if t.s0 < at - 4.0]
        for t in got:
            t.s1 = min(t.s1, at)
        # (between the two the pit is dug behind it: a picture nobody sees)
        to = e - 3.0
        got += [F.Take(at, to, round(min(4.0 + 0.25 * (to - at), 12.0), 1), "SIDE"), F.Take(math.floor(10.0 * e) / 10.0, min(e + 3.0, L - 2.0), 5.0, "ENDS"), F.Take(L - 0.8, L, 4.0, "PIT")]
    s.takes.clear()
    for t in got:
        if t.s1 - t.s0 < 0.1:
            continue
        r = s.takes.add()
        r["start"], r["end"], r["seconds"] = round(t.s0, 1), round(t.s1, 1), t.seconds
        r["view"] = [v[0] for v in VIEWS].index(t.view)
    s["takes_index"] = min(s.takes_index, max(len(s.takes) - 1, 0))


def takes(scene) -> list:
    return [F.Take(t.start, t.end, t.seconds, t.view) for t in settings(scene).takes]


def film_words(scene) -> str:
    """What is wrong with the film's pieces as they are typed ("" = nothing)."""
    w = known(scene)
    return F.wrong(takes(scene), w.run.length) if w is not None and w.run is not None and len(settings(scene).takes) else ""


# ------------------------------------------------------------------------------------------------- the film

class Film:
    """What Build worked out. ``rows`` (n, 7) per picture of the Drive step: x, y, heading, the run's second, metre, the tool's depth, which piece
    (-1: none); ``f0`` = the step's first frame."""

    def __init__(self, track, sched, clock, w: Worked, takes_, fps):
        self.track, self.sched, self.clock, self.w, self.takes, self.fps = track, sched, clock, w, takes_, fps
        self.f0 = 1
        s = np.interp(sched.at, clock.t, clock.s)
        depth = np.interp(sched.at, clock.t, clock.depth)
        self.rows = np.stack([track.x, track.y, track.heading, sched.at, s, depth, sched.take], axis=1)

    def pit_opens(self) -> int | None:
        """The picture (from 0, of the step) from which the pit is open: the machine stands clear of it, and nobody sees it come if that can be."""
        if self.w.pit is None or self.w.opens is None:
            return None
        ok = np.flatnonzero(self.rows[:, 4] >= self.w.opens - 0.11)
        if not len(ok):
            return None
        if ok[0] and self.rows[ok[0], 6] != self.rows[ok[0] - 1, 6]:       # (a new piece begins with it)
            return int(ok[0])
        unseen = ok[self.rows[ok, 6] < 0]
        return int(unseen[0] if len(unseen) else ok[0])

    def way_out(self):
        """(x, y, heading, depth) of the guide's way out where the cables end – with its mouth as the machine stops there; None: they end nowhere."""
        w = self.w
        if w.ends is None or w.pit is None or w.inland != "END":
            return None
        i = min(int(np.searchsorted(w.run.s, w.ends, side="left")), len(w.run.s) - 1)
        x, y = w.run.xy[i]
        h, deep = float(w.run.heading[i]), float(w.run.route.sections[-2].depth)
        m = float(w.machine.tool.mouth_at(deep)[0])
        return float(x + m * math.cos(h)), float(y + m * math.sin(h)), h, deep

    def trench(self) -> list | None:
        """The slot stays open from the pit to where it was dug last, with the guide in it: ``run_ground.Trench``'s numbers, pictures from 0 of the
        step."""
        out, first = self.way_out(), self.pit_opens()
        if out is None or first is None:
            return None
        m = self.w.machine
        x0, x1 = _wall(m), max(float(b.outline[:, 0].max()) for b in m.tool.at(out[3])[0] if b.cuts is not None) + 0.3
        on = x1 - float(m.tool.mouth_at(out[3])[0])
        return [out[0] + on * math.cos(out[2]), out[1] + on * math.sin(out[2]), out[2], x1 - x0, 1.6, first, len(self.rows) + 1, out[3]]

    def lead(self) -> dict | None:
        """The guide's lower edge, for ``run_ground.Lead``: it opens the slot where the tool goes in and nothing is dug yet under it."""
        blades, _mouth = self.w.machine.tool.at(0.0)
        cuts, after = [b for b in blades if b.cuts is not None], [b for b in blades if b.cuts is None]
        if not cuts or not after:
            return None
        dig = max(float(b.outline[:, 0].max()) for b in cuts)
        u0, u1 = min(float(b.outline[:, 0].min()) for b in after), min(max(float(b.outline[:, 0].max()) for b in after), dig)
        if u1 - u0 < 0.05:
            return None
        u = np.linspace(u0 + 1e-3, u1 - 1e-3, max(int((u1 - u0) / 0.05), 2))
        low = np.full(len(u), 99.0)
        for b in after:
            p = np.asarray(b.outline, float)
            for a, c in zip(p, np.roll(p, -1, axis=0)):
                on = (u >= min(a[0], c[0])) & (u <= max(a[0], c[0]))
                if abs(c[0] - a[0]) > 1e-9:
                    low = np.where(on, np.minimum(low, a[1] + (u - a[0]) * (c[1] - a[1]) / (c[0] - a[0])), low)
        keep = low < 98.0
        if not keep.any():
            return None
        low = low - low[keep].min()
        return {"foot": np.c_[u, low][keep].round(4).tolist(), "dig": dig, "half": 0.5 * max(b.cuts for b in cuts)}

    def banks(self) -> list:
        """[(line, picture)]: where a turn on the spot left the cables open, covered as soon as the machine has gone and nobody looks."""
        w, out = self.w, []
        if not w.machine.cables:
            return out
        back = max(-float(w.machine.tool.mouth_at(0.0)[0]), 0.0)
        r = LL.WIDER * max(c.bend + abs(c.side) for c in w.machine.cables)
        tail = -min(float(p[0]) for o in w.machine.outlines for p in o.points)
        for g in w.run.gaps:
            if abs(g.turn) < TURNS or g.s1 - g.s0 < 1.0:
                continue
            at = next((float(w.run.point_s[i]) for i in w.route.marks if g.s0 - 1e-6 <= w.run.point_s[i] <= g.s1 + 1e-6), None)
            if at is None:
                continue
            i = int(np.searchsorted(w.run.s, at, side="left"))
            c = w.run.xy[i]
            h0 = float(w.run.heading[i])
            far = LL.bow_room(abs(g.turn), back, r) + 0.02
            h = h0 + np.array([0.0, g.turn])
            d = np.stack([np.cos(h), np.sin(h)], axis=1)
            p, _h, ok = LL._bow(c - (back + far) * d[0], h0, (c - back * d[1])[None], h[1:], r, 1.0 if g.turn > 0 else -1.0, 40)
            if not ok.all():
                continue
            line = np.concatenate([[p[0, 0] - 1.5 * d[0]], p[0], [p[0, -1] + 3.0 * d[1]]])
            k = np.flatnonzero((self.rows[:, 4] > at + back + 3.0 + tail) & (self.rows[:, 6] < 0))
            if len(k):
                out.append((line.round(4).tolist(), int(k[0])))
        return out


def _ground_key(ground):
    """What the drive can stand on, including a deck edited within its old bounding box."""
    t = ground.terrain
    key = [ground.floor, (id(t), t.version) if t is not None else None]
    meshes = {}
    for ob, instance in ground.objs:
        if instance is None:
            ev = ob.evaluated_get(ground.dg)
            mesh, matrix = ev.data, ob.matrix_world
        else:
            mesh, matrix = instance
        uid = mesh.as_pointer()
        if uid not in meshes:
            points = np.empty(3 * len(mesh.vertices), np.float32)
            mesh.vertices.foreach_get("co", points)
            faces = np.empty(3 * len(mesh.loop_triangles), np.int32)
            mesh.loop_triangles.foreach_get("vertices", faces)
            meshes[uid] = hash(points.tobytes()), hash(faces.tobytes())
        key.append((ob.name, np.asarray(matrix).tobytes(), meshes[uid]))
    return tuple(key)


def film_of(scene, item, fps: float, ground=None) -> Film:
    """The run's film at this frame rate. ValueError in words when there is none."""
    from ..core import drive_plan
    from . import drive as DR
    w = worked(scene)
    if w is None or w.run is None:
        raise ValueError(w.why if w is not None else "The cable run has no line.")
    ts = takes(scene) or F.takes_of(w.run)
    ground = ground or DR._ground(scene, item)
    key = (w.key, tuple((t.s0, t.s1, t.seconds, t.view) for t in ts), float(fps),
           item.speed, item.ride, DR.start_height(scene, item, ground=ground), _ground_key(ground))
    got = _FILM.get(scene.session_uid)
    if got is not None and got[0] == key:
        return got[1]
    import time
    t0 = time.perf_counter()
    d = _drive(scene, w, read(scene), DR.read(item).preset or PRESET)
    job = drive_plan.Planner(d, DR.model_of(item, d), PLAN, DR.surface_of(scene, item, ground, d), float(item.speed) or None)
    while not job.step(1.0):
        pass
    plan = job.track
    clock = F.doing(w.run, plan)
    sched = F.schedule(clock, plan.heading, ts, fps)
    film = Film(F.retimed(plan, sched.at, fps), sched, clock, w, ts, fps)
    _FILM[scene.session_uid] = (key, film)
    STATS["film"] = time.perf_counter() - t0
    return film


def track_for(scene, item, fps, ground=None):
    """``drive.TRACKS``: the track of the run's own drive (None: another drive)."""
    if not owns(item) or not there(scene):
        return None
    return film_of(scene, item, fps, ground).track


def after_drive(k, b, item, ob, track, f0) -> None:
    """``drive.BAKE_HOOKS["*"]``: the tool goes to its depth, the camera goes along; what the ground and the cables ask later is kept."""
    if not owns(item) or not there(k.scene):
        return
    from . import animation
    from . import drive as DR
    scene, s = k.scene, settings(k.scene)
    got = _FILM.get(scene.session_uid)
    if got is None or got[1].track is not track:
        return
    film = got[1]
    film.f0 = f0
    if (short := stays_open(scene, ob)):
        k.warnings.append(short)
    j = tool_joint(scene, ob)
    if j is not None:
        v = film.w.machine.tool.value(film.rows[:, 5])
        new = j.name not in k.jkeys
        if DR.joint_keys(k, j, animation.block_label(b), f0, v) and new and f0 > 1:
            k.jkeys[j.name][0] = (1, float(v[0]), "CONSTANT", "AUTO")
    keep(scene, film, _shoes(scene, item, ob), k.anim)
    if s.camera:
        _bake_camera(scene, film, item, ob)
    from . import run_turf
    run_turf.make(scene, film)


STORE, ROWS = "fr_run_film", "fr_run_rows"        # on the scene: what the last Build worked out (derived; gone with the film's keys)


def keep(scene, film: Film, shoes, anim) -> None:
    from . import idprops
    k = film.pit_opens()
    pit = film.w.pit
    scene[STORE] = json.dumps({
        "anim": anim.name, "f0": film.f0, "fps": film.fps, "pieces": film.sched.pieces, "shoes": [[q.x, q.y, q.half, q.wide] for q in shoes],
        "marks": round(settings(scene).marks / 100.0, 4), "ends": film.w.ends, "inland": film.w.inland,
        "pit": None if pit is None or k is None else [pit.x, pit.y, pit.along, pit.long, pit.wide, pit.deep, pit.soil, k],
        "trench": film.trench(), "banks": film.banks(), "lead": film.lead(), "face": bool(pit is not None and pit.face),
        "past": _past(film.w.machine, pit.deep) if pit is not None else 0.0})
    idprops.store_array(scene, ROWS, film.rows, np.float64)


def kept(scene) -> tuple | None:
    """({…}, rows) of the last Build, or None."""
    text, rows = scene.get(STORE), scene.get(ROWS)
    if not text or rows is None:
        return None
    try:
        return json.loads(text), np.array(rows, float).reshape(-1, 7)
    except (ValueError, TypeError):
        return None


def cleared(scene) -> None:
    """The film's keys are off: what belonged to it goes too."""
    for key in (STORE, ROWS):
        if key in scene:
            del scene[key]
    from . import run_turf
    run_turf.clear(scene)


def sand_look(scene) -> str:
    """``soil_look.ON_SAND``: along a run the soil dug from a beach looks as sand, inland as the soil that was picked."""
    return "Beach sand" if there(scene) else ""


def ground_for(scene, run):
    """``soil.AFTER``: turning marks and the pit, in the live ground's own numbers."""
    got = kept(scene)
    if got is None:
        return None
    q, rows = got
    h, k0 = run.shift(), q["f0"] - int(scene.frame_start)
    poses = np.c_[rows[:, 0] + h, rows[:, 1] + h, rows[:, 2], np.ones(len(rows))]
    poses = np.concatenate([np.repeat(poses[:1], max(k0, 0), axis=0), poses])
    pits = []
    if q["pit"]:
        x, y, along, long_, wide, deep, soil, k = q["pit"]
        pits.append(G.Pit(x + h, y + h, along, long_, wide, deep, soil if soil == run.sim.f.soil.name else run.sim.f.soil.name, k + max(k0, 0),
                          bool(q.get("face"))))
    marks = G.Marks([G.Shoe(*v) for v in q["shoes"]], poses, q["marks"]) if q["marks"] > 0 and q["shoes"] else None
    k0, t = max(k0, 0), q.get("trench")
    if t:
        t = G.Trench(t[0] + h, t[1] + h, *t[2:5], t[5] + k0, t[6] + k0, t[7])
    banks = [G.Bank(np.array(line) + h, 0.85, 0.34, k + k0) for line, k in q.get("banks") or ()]
    lead = q.get("lead")
    if lead:
        d, s = (np.concatenate([np.repeat(rows[:1, i], k0), rows[:, i]]) for i in (5, 4))
        lead = G.Lead(poses[:, :3], d, s, lead["foot"], lead["dig"], lead["half"])
    return G.After(marks, pits, t or None, banks, lead or None) if marks is not None or pits or banks or lead else None


def cable_ends(scene, lay, pictures: int):
    """``paths_ground.ENDS``: (picture at which the cables run out in the guide, m they lie behind the mouth at the first one) – None: as typed."""
    got = kept(scene)
    if got is None or pictures < 2 or lay != lay_of(scene):
        return None, None
    q, rows = got
    if q["pit"] is None:
        return None, None
    w = known(scene) or worked(scene)
    if q["inland"] == "START":
        return None, 0.5 * float(q["pit"][3]) + 1.0
    i = int(np.searchsorted(rows[:, 4], q["ends"] - q["past"]))
    return min(max(i + q["f0"] - int(scene.frame_start), 1), pictures - 1), None


def on_the_bottom(scene, lay, depth):
    """``paths_ground.BOTTOM``: a guide that ends over the slot's bottom lets the cables down onto it – as deep as the tool dug where the foot
    is now. None: no run of this machine."""
    got = kept(scene)
    if got is None or lay != lay_of(scene):
        return None
    q, rows = got
    tool = (known(scene) or worked(scene)).machine.tool
    if getattr(tool, "mouth", None) is None:
        return None
    row = rows[np.clip(np.arange(len(depth)) + int(scene.frame_start) - q["f0"], 0, len(rows) - 1)]
    at = {d: tool.mouth_at(d) for d in np.unique(row[:, 5]).tolist()}
    foot = np.array([at[d] for d in row[:, 5].tolist()])
    digs = np.concatenate([b.outline for b in tool.at(float(rows[:, 5].max()))[0] if b.cuts is not None])
    s, last = np.unique(rows[::-1, 4], return_index=True)              # (it stands still as the tool goes down: the last picture there counts)
    m = np.arange(s[0], s[-1] + 0.1, 0.1)
    slot, fall = np.interp(m, s, rows[::-1, 5][last]), 0.3 * m         # (where the tool went in or out the slot has a step: no cable lies
    slot = np.minimum.accumulate(slot - fall) + fall                   # down that, they come to the bottom 0.3 m a metre past it)
    slot = np.minimum.accumulate((slot + fall)[::-1])[::-1] - fall
    dug = np.minimum(np.interp(row[:, 4] + foot[:, 0] - float(digs[np.argmin(digs[:, 1]), 0]), m, slot), row[:, 5])    # (a tool that comes up lifts them)
    more = np.maximum(dug - depth, 0.0)                                # (over a crest the foot swings up as the machine tips)
    x = np.clip(depth, 0.0, 1.0)                                       # (a foot that comes up out of the ground takes them with it)
    return depth + more * x * x * (3.0 - 2.0 * x)


# ------------------------------------------------------------------------------------------------- the camera

def camera(scene, new: bool = True):
    ob = next((o for o in scene.objects if o.get("fr_run_camera")), None)
    if ob is None and new:
        ob = bpy.data.objects.new(CAMERA, bpy.data.cameras.new(CAMERA))
        ob["fr_run_camera"] = True
        ob.data.lens = 32.0
        ob.data.clip_end = 5000.0
        scene.collection.objects.link(ob)
    return ob


def take_camera(scene):
    """The run's camera (made when it is not there) becomes the film's; the one before it is remembered."""
    cam = camera(scene)
    if scene.camera is not cam:
        cam["fr_run_was"] = scene.camera.name if scene.camera is not None else ""
        scene.camera = cam
    return cam


def give_camera_back(scene) -> None:
    """The film is seen through the user's own camera again."""
    cam = camera(scene, new=False)
    if cam is not None and scene.camera is cam:
        was = scene.objects.get(cam.get("fr_run_was") or "")
        scene.camera = was if was is not None and was.type == "CAMERA" else \
            next((o for o in scene.objects if o.type == "CAMERA" and o is not cam), None)


def _places(item, track, surface, z=None):
    """``drive.PLACES``, before ``track_ride``'s own: the run's machine on its sets, sunk in a little where its tracks press the live ground."""
    from . import soil
    from . import track_ride as TR
    scene = item.id_data
    if not isinstance(scene, bpy.types.Scene) or not owns(item):
        return None
    top = machine_of(scene)
    if top is None or not any(row.press and _below(ob, top) for row, ob in soil.entries(scene)):
        return None
    got = TR.places(item, track, surface, z)
    if got is None:
        return None
    G = np.array(got[0], float)
    G[:, 2, 3] -= SINKS
    if item.name in TR.RIDES:
        TR.RIDES[item.name][1].place[:, 2, 3] -= SINKS
    return G, got[1]


def _bake_camera(scene, film: Film, item, ob) -> None:
    from mathutils import Vector

    from . import drive as DR
    from . import maker_terrain
    from . import track_ride as TR
    cam = camera(scene, new=False)
    if cam is None:                                           # (the user deleted it)
        cam = take_camera(scene)
    ride = TR.RIDES.get(item.name)
    if ride is not None and len(ride[1].place) == len(film.rows):
        P = np.asarray(ride[1].place, float)[:, :3, 3]
    else:
        xy = film.rows[:, :2]
        P = np.c_[xy, DR.surface_of(scene, item).line(xy)]
    t, pit, out = maker_terrain.current(scene), film.w.pit, film.way_out()
    eye, look = F.eyes(film.sched, P, film.rows[:, 2], film.takes, DR.measured(item)["size"], t.height if t is not None else None, film.fps,
                       None if pit is None else (pit.x, pit.y, float(t.height(pit.x, pit.y)) if t is not None else 0.0, pit.along, pit.long),
                       None if out is None else (out[0], out[1], float(t.height(out[0], out[1])) if t is not None else 0.0, out[2], out[3]))
    rot = np.empty((len(eye), 3))
    was = None
    for i, d in enumerate(look - eye):
        e = Vector(d).to_track_quat("-Z", "Y").to_euler("XYZ", was) if was is not None else Vector(d).to_track_quat("-Z", "Y").to_euler("XYZ")
        rot[i], was = e, e
    cam.rotation_mode = "XYZ"
    f = film.f0 + np.arange(len(eye), dtype=float)
    write_curves(cam, {"location": eye, "rotation_euler": rot}, f)


def write_curves(ob, values: dict, frames) -> None:
    """Plain keys, one a picture; what was keyed there before goes."""
    from . import animation
    ob.animation_data_clear()
    bag = animation._channelbag(ob, "OBJECT")
    for path, v in values.items():
        for i in range(v.shape[1]):
            fc = bag.fcurves.new(path, index=i)
            fc.keyframe_points.add(len(frames))
            fc.keyframe_points.foreach_set("co", np.stack([frames, v[:, i]], axis=1).astype(np.float32).ravel())
            fc.keyframe_points.foreach_set("interpolation", np.full(len(frames), 1, np.int32))       # linear
            fc.update()


# ------------------------------------------------------------------------------------------------- the caption

def captions(scene, anim) -> list:
    """[(text, start, end)] a second each: how fast the two tracks run and how deep the slot is, inside the film's pieces."""
    s = settings(scene)
    if s is None or not s.caption:
        return []
    got = kept(scene)
    w = worked(scene)
    if got is None or w is None or w.run is None or got[0]["anim"] != anim.name:
        return []
    q, rows = got
    v = w.run.speeds()
    out = []
    for a, b in q["pieces"]:
        i = a - 1
        while i < b:
            j = min(i + int(q["fps"]), b)
            m = (i + j) // 2
            row = rows[min(m, len(rows) - 1)]
            left, right = (float(np.interp(row[3], v.t, x)) for x in (v.left, v.right))
            what = f"slot {ut.m(row[5])} deep" if row[5] > 0.05 else "tool up"
            out.append((f"Left track {left:.1f} m/min · right track {right:.1f} m/min · {what}", (q["f0"] - 1 + i) / q["fps"], (q["f0"] - 1 + j) / q["fps"]))
            i = j
    return out


# ------------------------------------------------------------------------------------------------- what the buttons do

def start(scene, ob, points, z: float | None = None, preset: str = PRESET) -> object:
    """A new line for the machine ``ob`` (an old one is replaced). Returns the Drive item. RuntimeError / ValueError in words."""
    from . import drive as DR
    s = settings(scene)
    item = item_of(scene)
    if item is not None and DR.thing_of(scene, item) != ob:
        DR.take(scene, item, ob)
    if item is None:
        item = DR.add(scene, ob, points, z, "tracked", preset)
        d = DR.read(item)
        d.extra = {**dict(d.extra), MARK: 1}
        item.data = json.dumps(D.to_data(d), separators=(",", ":"))
    s["own_sections"] = s["own_takes"] = False
    put(scene, points, z=z)
    s.sections.clear()
    s.takes.clear()
    apply(scene)
    return item


def start_with(scene, ob) -> None:
    """Another machine for the line that is there."""
    from . import drive as DR
    q = read(scene)
    item = item_of(scene)
    if item is None:
        item = DR.add(scene, ob, q["points"], q["z"], "tracked", PRESET)
        d = DR.read(item)
        d.extra = {**dict(d.extra), MARK: 1}
        item.data = json.dumps(D.to_data(d), separators=(",", ":"))
    elif DR.thing_of(scene, item) != ob:
        DR.take(scene, item, ob)
    apply(scene)


_TURNS: dict = {}


def smallest_words(scene, r) -> str:
    """The smallest bend at a section's depth, in a few words (kept: it is asked while the panel is drawn)."""
    w = known(scene)
    if w is None or w.machine is None or r.depth <= 0.0:
        return "Tool up: it turns on the spot" if r.depth <= 0.0 else ""
    key = (w.key, round(r.depth, 3), round(r.gives, 4), units.current())
    if key not in _TURNS:
        if len(_TURNS) > 40:
            _TURNS.clear()
        try:
            t = C.smallest_turn(w.machine, float(r.depth), float(r.gives))
            _TURNS[key] = "Only straight on at this depth" if not math.isfinite(t.radius) else f"Smallest bend at this depth: {ut.about(t.radius)}"
        except ValueError as exc:
            _TURNS[key] = str(exc)
    return _TURNS[key]


_AT_THE_TURN = re.compile(r"Cable '.*' (bends to R .* (behind the machine|just behind the guide)|lies .* beside the way of its first wheel) at frame "
                          r"|The guide's (mouth stands .* beside the cables' line|foot stands .* above where the cables lie) at frame ")


def without_the_turn(scene, warnings: list) -> list:
    """Build's words less what a run that turns on the spot always says (the test tour shows that turn and explains it)."""
    if not there(scene) or not read(scene)["marks"]:
        return list(warnings)
    return [w for w in warnings if not _AT_THE_TURN.match(w)]


def queue_pieces(scene) -> int:
    """Every piece of the built film as a job of its own. ValueError in words."""
    got = kept(scene)
    if got is None:
        raise ValueError("Press Build & play first")
    q, _rows = got
    a = scene.fresing.animations.get(q["anim"])
    if a is None:
        raise ValueError("The animation of this run is gone: Add to animation, then Build & play")
    was = a.piece_on, a.piece_from, a.piece_to
    n = 0
    try:
        a.piece_on = True
        for i, j in q["pieces"]:
            a.piece_from, a.piece_to = (q["f0"] + i - 2) / q["fps"], (q["f0"] + j - 1) / q["fps"]
            if bpy.ops.fresing.queue_add("EXEC_DEFAULT", kind="ANIMATION", name=a.name, start=False) == {"FINISHED"}:
                n += 1
    finally:
        a.piece_on, a.piece_from, a.piece_to = was
    if not n:
        raise ValueError("Nothing was added: the pieces are in the render queue already")
    return n


def digs(scene, ob) -> None:
    """``ob`` digs the slot: ticked in 4 Motion > Live ground with its tracks, which press."""
    from . import ops_soil, soil
    top = machine_of(scene)
    if top is None or not _below(ob, top):
        raise ValueError("Select a part of the run's own machine")
    for track in scene.fresing.tracks:
        if any(w.part is not None and _below(ob, w.part) for w in track.wheels):
            raise ValueError(f"'{soil.shown_name(ob)}' is a wheel of '{track.name}'. Pick the arm that carries it and press This part digs.")
    rig_parts = _tracks(scene, top)
    if rig_parts:
        ops_soil.tick(scene, rig_parts, press=True)
    row = soil.row_of(scene, ob)
    if row is None:
        ops_soil.tick(scene, [ob])
        row = soil.row_of(scene, ob)
    if row is None:
        raise ValueError(f"'{soil.shown_name(ob)}' has no shape that could dig")
    for r in digging(scene, top):
        if r.part != ob:
            r.slot = False
    row.slot = True
    stays_open(scene, top)


def stays_open(scene, top) -> str:
    """The slot stays open as far as the back of the cable guide behind the part that digs: "Stays open" gets that number where the user gave none
    (also when the cables came later). His own number stays; when it is too small: the line that says so."""
    from . import soil
    lay = lay_of(scene, top)
    for row in digging(scene, top) if lay is not None and lay.guide is not None else ():
        need = soil.hold_for(scene, row, lay.guide)
        if not row.slot_hold:
            if need:
                row.slot_hold = need
        elif row.slot_hold < need - 0.005:
            return (f"The slot falls shut over {soil.shown_name(lay.guide)}: it stays open for {ut.m(row.slot_hold)} behind {soil.shown_name(row.part)}, "
                    f"the guide needs {ut.m(need)}. 4 Motion > Live ground > Stays open")
    return ""


def _tracks(scene, top) -> list:
    from . import track_ride as TR
    rig = TR.rig_of_thing(scene, top)
    if rig is None:
        return []
    by = {str(o.get(build.PROP_UID)): o for o in scene.objects if o.get(build.PROP_UID) is not None}
    sets = [[by[u] for u in dict.fromkeys([*s["parts"], *(u for t in s["tracks"] for u in t["parts"])]) if u in by] for s in TR.spec(rig)["sets"]]

    def above(ob) -> list:
        out = [ob]
        while (ob := build.logical_parent(ob)) is not None:
            out.append(ob)
        return out
    out = []
    for i, obs in enumerate(sets):
        if not obs:
            continue
        same = set(above(obs[0]))
        for o in obs[1:]:
            same &= set(above(o))
        # the smallest sub-assembly that holds the whole set, when no other set lies in it; else a part of each track
        whole = next((o for o in above(obs[0]) if o in same), None)
        if whole is not None and whole != top and not any(whole in above(o) for k, other in enumerate(sets) if k != i for o in other[:1]):
            out.append(whole)
        else:
            out += [by[t["parts"][0]] for t in TR.spec(rig)["sets"][i]["tracks"] if t["parts"] and t["parts"][0] in by]
    return out


def mend(scene, how: str, at: float | None = None) -> C.Mended:
    """Every tight place (or the one at ``at`` metres) rounded, or lifted over: through the user's own points where that can be, else they give
    way, and it is said how many."""
    w = worked(scene)
    if w.run is None:
        raise ValueError(w.why)
    q = read(scene)
    got = C.mend(w.route, w.machine, how=how, at=at, keep_points=True)
    if how == "round" and got.left:
        free = C.mend(w.route, w.machine, how=how, at=at)
        if len(free.left) < len(got.left):
            got = free
            n = sum(q["own"]) - sum(bool(v) for v in got.route.own)
            if n > 0:
                got.done.append(f"{plural(n, 'point')} of yours gave way to it.")
    if got.done:
        of_route(scene, got.route, q["z"])
        apply(scene, was=q)
    return got


def set_up_film(scene) -> tuple:
    """The Drive step in the active animation (or a new one), the run's camera. (animation, step)."""
    from . import animation
    from . import drive as DR
    item = item_of(scene)
    if item is None:
        raise ValueError("Draw the line first")
    w = worked(scene)
    if w.run is None:
        raise ValueError(w.why)
    a = animation.active(scene)
    b = next((b for b in a.blocks if b.kind == "DRIVE" and b.drive == item.name), None) if a is not None else None
    if b is None:
        a, b = DR.add_step(scene, item)
        a.tail = 0.0
    if settings(scene).camera:
        take_camera(scene)
    return a, b


def remove(scene) -> None:
    from . import drive as DR
    s = settings(scene)
    item = item_of(scene)
    if item is not None:
        DR.remove(scene, item)
    _BUSY[0] = True
    try:
        s.line = ""
        s.sections.clear()
        s.takes.clear()
        s["own_sections"] = s["own_takes"] = False
    finally:
        _BUSY[0] = False
    cleared(scene)
    cam = camera(scene, new=False)
    if cam is not None:
        give_camera_back(scene)
        data = cam.data
        bpy.data.objects.remove(cam)
        if data is not None and not data.users:
            bpy.data.cameras.remove(data)
    _WORK.pop(scene.session_uid, None)
    _FILM.pop(scene.session_uid, None)


@bpy.app.handlers.persistent
def _forget(_dummy=None) -> None:
    _WORK.clear()
    _FILM.clear()


def _hooks() -> list:
    from . import drive, paths_ground, soil, soil_look, video
    return [(drive.TRACKS, track_for), (drive.CLEARED, cleared), (drive.BAKE_HOOKS.setdefault("*", []), after_drive), (soil.AFTER, ground_for), (soil.CHANGED, soil_changed),
            (paths_ground.ENDS, cable_ends), (paths_ground.BOTTOM, on_the_bottom), (video.CAPTIONS, captions), (soil_look.ON_SAND, sand_look),
            (drive.PLACES, _places)]


def register():
    for lst, fn in _hooks():
        if fn not in lst:
            lst.insert(0 if fn is _places else len(lst), fn)           # (before the track sets' own)
    for name in ("load_post", "undo_post", "redo_post"):
        lst = getattr(bpy.app.handlers, name)
        if _forget not in lst:
            lst.append(_forget)


def unregister():
    for lst, fn in _hooks():
        if fn in lst:
            lst.remove(fn)
    for name in ("load_post", "undo_post", "redo_post"):
        lst = getattr(bpy.app.handlers, name)
        if _forget in lst:
            lst.remove(_forget)
    _forget()
