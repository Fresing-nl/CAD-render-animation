"""The Water step's **drops** (task 0850b): where a picked river drops, what stands there – Nothing · Rapid · Waterfall ·
Weir – with how much water, Simple / Detailed, stones, mist, a weir's gate, Shuffle; and **Make a drop**, a click on a
river where there is none. The falls themselves are 0850a's (``maker_falls``, ``tasks/0850/FALLS-API.md``), the river's
new step ``core/water.with_drop``; this file only turns clicks into those calls. The rows are ``ui_maker_falls.py``, the
marks in the view ``maker_falls_view.py``.

**The app only proposes:** a river's drop shows "a waterfall fits" and stays the river until the user picks a kind.

**Choices, no sliders:** a fall is worked out again at every change (1 – 4 s), and a slider would do that at every mouse
move. Every setting is a row of a few buttons (``STEPS``): one click, one working-out, one undo step.

**Which drop is picked** (``FRMaker.fall_at``) is a place, not a number: another drop made up the river does not move it."""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatProperty, FloatVectorProperty, IntProperty

from ..core import falls as F
from ..core import terrain as T
from ..core import units
from ..core import water as W
from . import maker_window, units_fields
from . import ops_maker_water as OW

NAMES = {"waterfall": "Waterfall", "weir": "Weir", "rapid": "Rapid"}
KINDS = ("NOTHING", "RAPID", "WATERFALL", "WEIR")
BESIDE = 1.0                     # m: a click this far beside the river's water still means the river
NEAR_PX, NEAR_M = 12.0, 15.0     # … or this many pixels, where that is more, but never more than this (m)
# the settings with a few values: {setting: ((identifier, label, value, tooltip) …)}
STEPS = {
    "water": (("LITTLE", "Little", 0.5, "Half the river's own water: thin threads, more holes"),
              ("NORMAL", "Normal", 1.0, "The river's own water"),
              ("MUCH", "Much", 1.5, "One and a half times the river's water: a fuller fall, more foam"),
              ("FLOOD", "Flood", 2.0, "Twice the river's water: as after days of rain")),
    "detail": (("SIMPLE", "Simple", "simple", "Quicker to render, for a fall far off or a first look"),
               ("FULL", "Detailed", "full", "Every thread, drop and stone, for a fall near the camera")),
    "stones": (("NONE", "None", 0.0, "No loose stones"), ("FEW", "Few", 0.5, "A few stones"),
               ("NORMAL", "Normal", 1.0, "Stones in the edge, at the foot and on the banks"),
               ("MANY", "Many", 2.0, "Twice as many stones")),
    "mist": (("NONE", "None", 0.0, "No mist"), ("LITTLE", "Little", 0.5, "A thin haze at the foot"),
             ("NORMAL", "Normal", 1.0, "The mist a fall this high throws up"), ("MUCH", "Much", 2.0, "Twice as much")),
    "gate": (("NONE", "None", -1.0, "No gate: the water runs over the wall"),
             ("SHUT", "Shut", 0.0, "The gate is down: only a little water comes over it"),
             ("HALF", "Half", 0.5, "The gate is half open"), ("OPEN", "Open", 1.0, "The gate is all the way up")),
}
DEFAULT = {"water": 1, "detail": 1, "stones": 2, "mist": 2, "gate": 0}


def _mf():
    from . import maker_falls
    return maker_falls


def show(v: float) -> str:
    try:
        return units.show(v, "distance")
    except Exception:  # noqa: BLE001
        return f"{v:.2f} m"


# --------------------------------------------------------------------------------------------------------------------
# what is there, what is picked

def places(scene, river: str | None = None) -> list:
    """Every place where the scene's rivers (or this one) drop (``maker_falls.Place``), down each river."""
    if OW.terrain(scene) is None:
        return []
    try:
        return [p for p in _mf().places(scene) if river is None or p.fall.river == river]
    except Exception:  # noqa: BLE001 – a project that cannot be read has no rows; the river stays
        return []


def picked(scene, river: str | None = None):
    """The picked drop of the picked river (or of ``river``): the nearest to where the user picked one; None without."""
    if river is None:
        st = OW.picked(scene)
        river = st.id if isinstance(st, W.River) else None
    ps = places(scene, river) if river else []
    at = tuple(scene.fresing.maker.fall_at)
    return min(ps, key=lambda p: math.dist((p.fall.x, p.fall.y), at)) if ps else None


def pick(scene, place) -> None:
    OW.pick(scene, place.fall.river)
    scene.fresing.maker.fall_at = (place.fall.x, place.fall.y)


def name(scene, place) -> str:
    """"Drop 2 of river 1"."""
    ps = places(scene, place.fall.river)
    n = next((i for i, p in enumerate(ps) if abs(p.fall.s - place.fall.s) < 1e-6), 0) + 1
    return f"drop {n} of {place.fall.river}"


def label(place, n: int) -> str:
    """One row of the list: "Drop 1 · 2.00 m · Waterfall", or "… · nothing (a waterfall fits)"."""
    what = NAMES[place.choice.kind] if place.choice is not None else f"nothing (a {place.proposed} fits)"
    return f"Drop {n} · {show(place.fall.height)} · {what}"


# --------------------------------------------------------------------------------------------------------------------
# the changes – one plain function each (the page, the tool, tests, the PC check and the tour call these)

def set_kind(scene, place, kind: str) -> None:
    """What stands at a drop: "NOTHING", "RAPID", "WATERFALL" or "WEIR"; the other settings stay. No undo step."""
    if kind == "NOTHING":
        if place.choice is not None:
            _mf().remove(scene, place.choice.id)
    elif place.choice is None:
        _mf().add(scene, place.fall, kind.lower())
    elif place.choice.kind != kind.lower():
        _mf().change(scene, place.choice.id, kind=kind.lower())
    pick(scene, place)


def make_drop(scene, sid: str, x: float, y: float, height: float):
    """A step of ``height`` m in river ``sid`` where (x, y) is nearest to it, picked; returns its ``Place``. Nothing is
    put there: the app proposes, the user picks. No undo step."""
    t = OW.terrain(scene)
    r = t.stamp(sid) if t is not None else None
    if not isinstance(r, W.River):
        raise W.WaterError("Draw a river first, then make a drop in it")
    s, _d = W.nearest(r, x, y)
    if there(scene, r, s) is not None:
        raise W.WaterError("The river already drops there")
    from . import maker_water
    maker_water.move(scene, sid, **W.with_drop(r, s, height))
    now = places(scene, sid)
    if not now:
        raise W.WaterError("The river has no drop there: its water stands too high below it")
    got = min(now, key=lambda p: math.dist((p.fall.x, p.fall.y), (x, y)))
    pick(scene, got)
    return got


def there(scene, r, s: float):
    """The step (not a long slope) the river already has at ``s`` m along it, or None."""
    near = [p for p in places(scene, r.id) if abs(p.fall.s - s) < max(2.0, r.width / 2)
            and not F.is_slope(p.fall.height, p.fall.length)]
    return min(near, key=lambda p: abs(p.fall.s - s)) if near else None


def lower_now(scene, before: list) -> str:
    """What became of the river's other drops when one was made below them (a river that ends in a lake is raised, and its
    water backs up): "drop 1 of the Beck is 0.51 m now", or ""."""
    bits, now = [], places(scene)
    for p in before:
        f = p.fall
        q = min((q for q in now if q.fall.river == f.river and math.dist((q.fall.x, q.fall.y), (f.x, f.y)) < 1.0),
                key=lambda q: math.dist((q.fall.x, q.fall.y), (f.x, f.y)), default=None)
        if q is None:
            bits.append(f"the drop of {show(f.height)} above it is under water")
        elif q.fall.height < f.height - 0.05:
            bits.append(f"{name(scene, q)} is {show(q.fall.height)} now, not {show(f.height)}")
    return "; ".join(bits)


def no_river(scene, x: float, y: float) -> str:
    """Why a click makes no drop: beside the water, or in water that has one level (a real place draws wide rivers so)."""
    from . import maker_water
    water = maker_water.water(scene)
    b = W._still_at(OW.terrain(scene), water, x, y) if water is not None else None
    if b is not None:
        return f"{b.id[:1].upper() + b.id[1:]} has one level all over: a drop needs a river drawn as a line"
    return "Click on a river's water"


def river_at(scene, x: float, y: float, beside: float = BESIDE):
    """(river, m along it) of the river whose water is at (x, y) or within ``beside`` m of it, the picked one first, or None."""
    st, best = OW.picked(scene), None
    for r in OW.bodies(scene):
        if isinstance(r, W.River):
            s, d = W.nearest(r, x, y)
            if d <= r.width / 2 + beside:
                key = (r is not st, d)
                if best is None or key < best[0]:
                    best = (key, r, s)
    return best[1:] if best else None


def set_up_test(scene, kinds=("WATERFALL", "WEIR")) -> list:
    """A stream down a slope behind the machine with two drops made as a user makes them – 2 m and 1 m – and these kinds
    put there: the same numbers every time (tests, the PC check, the tour). Returns its ``places``."""
    import numpy as np

    from . import maker_terrain as MT
    t = MT.make(scene, 80.0, 60.0, 0.5)
    MT.take_the_floor(scene)
    cx, cy = MT._middle(t)
    X, Y = t.grid(t._all())
    up = np.clip((cx + 26.0 - X) / 52.0, 0.0, 1.0) * 4.0           # 4 m over 52 m, behind the machine only
    k = np.clip((Y - cy - 8.0) / 8.0, 0.0, 1.0)
    beside = np.abs(Y - np.interp(X, (cx - 38.0, cx - 8.0, cx + 38.0), (cy + 21.0, cy + 19.0, cy + 21.0)))
    up = up + np.clip((beside - 2.0) * 0.3, 0.0, 1.2)              # in a shallow valley, as a stream lies
    t.base += (up * k * k * (3.0 - 2.0 * k)).astype(np.float32)
    t._changed(t._all())
    MT.update(scene)
    rid = OW.draw_river(scene, ((cx - 38.0, cy + 21.0), (cx - 8.0, cy + 19.0), (cx + 38.0, cy + 21.0)), width=5.0, depth=0.8)
    for (x, h), kind in zip(((-10.0, 2.0), (14.0, 1.0)), kinds):
        set_kind(scene, make_drop(scene, rid, cx + x, cy + 19.5, h), kind)
    return places(scene, rid)


def look_up_the_stream(cam, place, back: float = 13.0, side: float = 6.5, up: float = 3.6) -> None:
    """The camera on the bank below a fall, looking up at it (the PC check, the tour)."""
    from mathutils import Vector
    f = place.fall
    a = math.radians(f.toward)
    u, v = Vector((math.cos(a), math.sin(a), 0.0)), Vector((math.sin(a), -math.cos(a), 0.0))      # downstream, its right bank
    foot = Vector((f.x, f.y, f.bottom))
    eye = foot + u * back + v * side + Vector((0.0, 0.0, up))
    cam.matrix_world = (foot + u * 1.5 + Vector((0.0, 0.0, 0.35 * f.height)) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.location = eye
    cam.data.dof.use_dof = False


def check_text(scene) -> str:
    """The test stream's drops in plain words; raises when one is missing or not drawn (the tour, the PC check)."""
    ps, obs = places(scene), _mf().objects(scene)
    if [round(p.fall.height, 2) for p in ps] != [2.0, 1.0]:
        raise RuntimeError(f"the stream should drop 2 m and 1 m, it drops {[round(p.fall.height, 2) for p in ps]}")
    for p in ps:
        ob = obs.get((p.choice.id, "water")) if p.choice is not None else None
        if ob is None or not len(ob.data.polygons):
            raise RuntimeError(f"nothing falls at {name(scene, p)}")
    return " · ".join(label(p, n + 1) for n, p in enumerate(ps))


# --------------------------------------------------------------------------------------------------------------------
# the settings of the picked drop: read from its choice, nothing kept twice

def step_get(scene, setting: str) -> int:
    p = picked(scene)
    if p is None or p.choice is None:
        return DEFAULT[setting]
    v = getattr(p.choice, setting)
    vals = [row[2] for row in STEPS[setting]]
    return vals.index(v) if v in vals else min(range(len(vals)), key=lambda i: abs(vals[i] - v))


def step_set(scene, setting: str, i: int) -> None:
    """Blender pushes the field's undo step itself, after this."""
    p = picked(scene)
    if p is None or p.choice is None:
        return
    v = STEPS[setting][i][2]
    if getattr(p.choice, setting) != v:
        try:
            _mf().change(scene, p.choice.id, **{setting: v})
            OW.say("")
        except (F.FallError, T.TerrainError) as exc:
            OW.say(str(exc), bad=True)
    maker_window.redraw()


def _choice(setting: str, label_: str, description: str):
    return EnumProperty(name=label_, description=description,
                        items=[(i, n, tip, k) for k, (i, n, _v, tip) in enumerate(STEPS[setting])],
                        get=lambda self: step_get(self.id_data, setting),
                        set=lambda self, value: step_set(self.id_data, setting, value))


MAKER_PROPS = {
    "fall_at": FloatVectorProperty(
        name="Picked drop", size=2, default=(0.0, 0.0), options={"HIDDEN"},
        description="Where the drop picked on the Water step lies: the picked river's nearest one shows its settings"),
    "fall_height": units_fields.shown_in(FloatProperty(
        name="Height", default=1.5, min=W.DROP_HEIGHT[0], max=W.DROP_HEIGHT[1], subtype="DISTANCE", unit="LENGTH", precision=2,
        description="How high the drop is that Make a drop puts in the river (0.3 – 10 m). Set it first, then click on "
                    "the river; drops that are there keep their height"), "distance"),
    "fall_water": _choice("water", "Water", "How much water comes down here, against the river's own"),
    "fall_detail": _choice("detail", "Detail", "How finely the falling water is made: Simple renders quicker, Detailed is "
                                               "for a fall near the camera"),
    "fall_stones": _choice("stones", "Stones", "How many stones lie in the edge, at the foot and on the banks"),
    "fall_mist": _choice("mist", "Mist", "How much mist hangs over the foot"),
    "fall_gate": _choice("gate", "Gate", "A weir's gate and how far it is open. A waterfall and a rapid have none"),
}


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

class FRESING_OT_fall_pick(bpy.types.Operator):
    """Picks this drop of the river: below it you choose what stands there – nothing, a rapid, a waterfall or a weir"""

    bl_idname = "fresing.fall_pick"
    bl_label = "Pick drop"
    bl_options = {"REGISTER", "UNDO"}

    n: IntProperty(name="Drop", default=0, min=0, options={"SKIP_SAVE", "HIDDEN"},
                   description="Which of the picked river's drops, counted downstream from 0")

    def execute(self, context):
        st = OW.picked(context.scene)
        ps = places(context.scene, st.id) if st is not None else []
        if self.n >= len(ps):
            return {"CANCELLED"}
        pick(context.scene, ps[self.n])
        OW.say("")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_fall_kind(bpy.types.Operator):
    """Puts a rapid, a waterfall or a weir at the picked drop, or takes it away"""

    bl_idname = "fresing.fall_kind"
    bl_label = "What stands at the drop"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(
        name="Kind", default="WATERFALL", options={"SKIP_SAVE"}, description="What stands at the picked drop",
        items=[("NOTHING", "Nothing", "Only the river's own water, as it was drawn", 0),
               ("RAPID", "Rapid", "White water running down between stones, for a low drop or a slope", 1),
               ("WATERFALL", "Waterfall", "Water falling over a ledge of rock, with foam and mist at its foot. Under "
                "0.8 m it is drawn as a rapid", 2),
               ("WEIR", "Weir", "A concrete wall across the river with the water running over it; it can have a gate "
                "(More)", 3)])

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    @classmethod
    def description(cls, context, properties):
        item = cls.bl_rna.properties["kind"].enum_items.get(getattr(properties, "kind", "")) if hasattr(cls, "bl_rna") else None
        if item is None:
            return " ".join(cls.__doc__.split())
        return f"{item.description}. It moves in the film by itself; Ctrl+Z takes the choice back"

    def execute(self, context):
        scene = context.scene
        p = picked(scene)
        win = context.window
        try:
            if win is not None:
                win.cursor_set("WAIT")
            set_kind(scene, p, self.kind)
        except (F.FallError, T.TerrainError) as exc:
            return OW._report(self, exc)
        finally:
            if win is not None:
                win.cursor_set("DEFAULT")
        where = name(scene, p)
        OW.say(f"{where[:1].upper() + where[1:]}: {'nothing, only the river' if self.kind == 'NOTHING' else 'a ' + self.kind.lower()}")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_fall_shuffle(bpy.types.Operator):
    """Lays the stones and the rock of the picked fall another way; click again for the next one. Ctrl+Z brings the last
    ones back"""

    bl_idname = "fresing.fall_shuffle"
    bl_label = "Shuffle"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        p = picked(context.scene) if context.scene is not None else None
        return p is not None and p.choice is not None

    def execute(self, context):
        try:
            _mf().shuffle(context.scene, picked(context.scene).choice.id)
        except (F.FallError, T.TerrainError) as exc:
            return OW._report(self, exc)
        OW.say("")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_fall_drop(OW._WaterTool, bpy.types.Operator):
    """Makes a drop in a river: set the height, click this, then click on the river. Its water stands level above the
    drop and lower below it; then pick a waterfall, a weir or a rapid. Esc stops, Ctrl+Z takes the drop away"""

    bl_idname = "fresing.fall_drop"
    bl_label = "Make a drop"
    bl_options = set()                   # no UNDO: every drop pushes its own step (task 0565)
    _beside = BESIDE

    @classmethod
    def poll(cls, context):
        return context.scene is not None and any(isinstance(b, W.River) for b in OW.bodies(context.scene))

    def _words(self, scene) -> str:
        return f"Click on the river: it drops {show(scene.fresing.maker.fall_height)} there · Esc stops"

    def invoke(self, context, event):
        self._made = 0
        OW._TOOL["kind"] = "DROP"
        OW.say("")
        return self.begin(context, self._words(context.scene))

    def near(self, g) -> float:
        """How far beside a river a click may be (m): 1 m, or ``NEAR_PX`` where that is more – a stream of 2 m is a few
        pixels wide when a whole real place is in the view."""
        px = [self.pixels(g, q) for q in ((g[0] + 1.0, g[1], g[2]), (g[0], g[1] + 1.0, g[2]))]     # pixels a metre
        px = max((v for v in px if math.isfinite(v)), default=NEAR_PX)
        return max(BESIDE, min(NEAR_PX / max(px, 1e-6), NEAR_M))

    def click(self, scene, x: float, y: float) -> bool:
        """One click on the ground; True when the project changed (one undo step)."""
        got = river_at(scene, x, y, self._beside)
        try:
            if got is None:
                raise W.WaterError(no_river(scene, x, y))
            r, s = got
            old = there(scene, r, s)
            if old is not None:
                pick(scene, old)
                OW._push("Pick drop")
                OW.say(f"The river already drops {show(old.fall.height)} there: it is picked")
            else:
                before = places(scene, r.id)
                p = make_drop(scene, r.id, x, y, scene.fresing.maker.fall_height)
                OW._push("Make a drop")
                self._made += 1
                less = lower_now(scene, before)
                OW.say(f"Made: a drop of {show(p.fall.height)}" + (f", but {less}" if less else ". Pick what stands there"))
        except (F.FallError, T.TerrainError) as exc:
            OW.say(str(exc), bad=True)
            maker_window.say(f"{OW.SAID['text']} · Esc stops", bad=True)
            return False
        maker_window.say(f"{OW.SAID['text']} · click for another · Esc stops")
        return True

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or self._end_asked or OW.terrain(scene) is None:
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if OW._undo_key(event):
            OW.say("")
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"} if self.ground(event) is not None else {"PASS_THROUGH"}
        g = self.ground(event)
        if g is None:
            return {"PASS_THROUGH"}                     # the page (the height typed there), another area
        self._beside = self.near(g)
        if event.type == "LEFTMOUSE":
            if event.value == "PRESS":
                self.click(scene, g[0], g[1])
            return {"RUNNING_MODAL"}
        got = river_at(scene, g[0], g[1], self._beside)
        dots = []
        if got is not None:
            r, s = got
            P = r._P()
            import numpy as np
            L = W._arc(P)
            z = float(np.interp(s, L, r.water_levels())) + OW.LIFT
            dots = [(float(np.interp(s, L, P[:, 0])), float(np.interp(s, L, P[:, 1])), z)]
        if dots != OW._TOOL.get("dots"):
            OW._TOOL.update(dots=dots, line=dots)
            maker_window.redraw()
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_fall_pick, FRESING_OT_fall_kind, FRESING_OT_fall_shuffle, FRESING_OT_fall_drop)
