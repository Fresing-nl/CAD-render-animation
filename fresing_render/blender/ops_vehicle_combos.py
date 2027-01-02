"""The buttons of 4 Motion > Drive along a path > Trailer (task 0884c). The work: vehicle_combos.py, combo_room.py; the rows: ui_vehicle_combos.py.
Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``trailer`` / ``part`` = an object's name): the tour, the PC check and the tests
use them so."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatVectorProperty, StringProperty

from ..core import vehicle_combos as C
from . import build, drive as DR, hover
from . import combo_room as CR
from . import drive_view as V
from . import vehicle_combos as VC


def _redraw() -> None:
    from .ops_setup import redraw_all
    redraw_all()
    V._forget()


def top_of(scene, ob):
    """The vehicle a clicked part belongs to: its rig's or its library vehicle's top object, else its model's."""
    from . import vehicle_rig as VR, vehicles
    o = ob
    while o is not None:
        if VR.of_top(scene, o) is not None or vehicles.is_vehicle(o):
            return o
        o = o.parent
    return build.model_root_of(ob) or ob


def _own(ob) -> bool:
    """One of the app's own vehicles (a click takes it, though it is no part of a machine)."""
    from . import vehicles
    while ob is not None and not vehicles.is_vehicle(ob):
        ob = ob.parent
    return ob is not None


def _pulls(scene, ob) -> bool:
    """Has it something to pull with (and is no trailer by itself)?"""
    from . import vehicles
    rig = VC.rig_of(scene, ob)
    if rig is not None:
        return VC.coupling(rig) is not None and VC.hitch(rig) is None
    if vehicles.is_vehicle(ob):
        sp = vehicles.spec(ob)
        return vehicles.SP.trait(sp, "hitch") is None and bool(vehicles.SP.trait(sp, "couplings"))
    return False


def selected(context) -> tuple:
    """(what pulls, the trailer) out of what is selected; None where nothing says it."""
    scene = context.scene
    try:
        tops = []
        for o in context.view_layer.objects:
            if o.select_get():
                t = top_of(scene, o)
                if t not in tops:
                    tops.append(t)
    except (AttributeError, RuntimeError):
        return None, None
    pull = next((t for t in tops if _pulls(scene, t)), None)
    rest = [t for t in tops if t != pull]
    if pull is None and len(rest) > 1:                              # two trailers: the one that has a coupling pulls
        pull = next((t for t in rest if VC.rig_of(scene, t) is not None and VC.coupling(VC.rig_of(scene, t)) is not None), None)
        rest = [t for t in rest if t != pull]
    return pull, rest[0] if rest else None


def puller_of(context):
    """What pulls: selected, else the picked path's thing."""
    pull, trailer = selected(context)
    if pull is None:
        item = DR.active(context.scene)
        ob = DR.thing_of(context.scene, item) if item is not None else None
        pull = ob if ob is not None and ob != trailer else None
    if pull is not None:                                            # the end of its train
        cs = VC.chain(context.scene, pull)
        pull = cs[-1].trailer if cs and trailer is not None and trailer not in [c.trailer for c in cs] else pull
    return pull, trailer


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and hasattr(context.scene, "fresing")

    def execute(self, context):
        try:
            text = self.work(context, context.scene)
        except (RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        _redraw()
        return {"FINISHED"}


class _Click(_Op):
    """A button that takes what is selected, and asks for a click when that is not enough."""
    _TEXT, _NOTE = "", "{name}"

    def ask(self, context):
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                name = self.bl_idname.replace("FRESING_OT_", "fresing.").partition(".")[2]      # (Blender gives its own spelling here)
                r = getattr(bpy.ops.fresing, name)("INVOKE_DEFAULT", True, **self.again())
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, self._TEXT + "  Esc / right-click: cancel", point=True, note=lambda ob, name, *_a: self.note(context, ob, name),
                    also=_own)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def again(self) -> dict:
        return {}

    def note(self, context, ob, name) -> str:
        return self._NOTE.format(name=DR.shown_name(top_of(context.scene, ob)))

    def _end(self, context) -> None:
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        from .ops_motion import over_panel
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event, _own)
        if res is None or res[0] is None or res[2] is None:
            hover.prompt(context, "Missed it: " + self._TEXT[0].lower() + self._TEXT[1:] + "  Esc: cancel")
            return {"RUNNING_MODAL"}
        self._end(context)
        self.take(context, res[0], res[2])
        return self.execute(context)


class FRESING_OT_combo_couple(_Click, bpy.types.Operator):
    """Couples a trailer: select the truck, press this and click the trailer – it comes behind the truck, its legs go up and its hoses go on. With the truck
    and the trailer both selected it couples at once"""

    bl_idname = "fresing.combo_couple"
    bl_label = "Couple a trailer"
    _TEXT, _NOTE = "Click the trailer.", "Couple {name}"

    puller: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The object that pulls")
    trailer: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The trailer's top object")

    def invoke(self, context, event):
        pull, trailer = puller_of(context)
        self.puller = self.puller or (pull.name if pull is not None else "")
        self.trailer = self.trailer or (trailer.name if trailer is not None else "")
        if not self.puller:
            self.report({"WARNING"}, "Select the truck first, then press Couple a trailer…")
            return {"CANCELLED"}
        return self.execute(context) if self.trailer else self.ask(context)

    def again(self):
        return {"puller": self.puller}

    def take(self, context, ob, _loc):
        self.trailer = top_of(context.scene, ob).name

    def work(self, context, scene):
        a, b = scene.objects.get(self.puller), scene.objects.get(self.trailer)
        if a is None or b is None:
            raise RuntimeError("Select the truck, press Couple a trailer… and click the trailer")
        c = VC.couple(scene, a, b)
        text = C.said(VC.coupling(VC.rig_of(scene, c.puller)), VC.hitch(VC.rig_of(scene, c.trailer)))
        return f"'{DR.shown_name(c.trailer)}' hangs behind '{DR.shown_name(c.puller)}'" + (f". {text}" if text else "")


class FRESING_OT_combo_fetch(_Click, bpy.types.Operator):
    """The truck fetches a trailer that stands somewhere: select the truck, press this and click the trailer. It drives past its front, backs under it and
    couples – a path of its own at the end of the film"""

    bl_idname = "fresing.combo_fetch"
    bl_label = "Fetch a trailer"
    _TEXT, _NOTE = "Click the trailer it is to fetch.", "Fetch {name}"

    puller: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The object that pulls")
    trailer: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The trailer's top object")

    invoke = FRESING_OT_combo_couple.invoke
    again = FRESING_OT_combo_couple.again
    take = FRESING_OT_combo_couple.take

    def work(self, context, scene):
        a, b = scene.objects.get(self.puller), scene.objects.get(self.trailer)
        if a is None or b is None:
            raise RuntimeError("Select the truck, press Fetch a trailer… and click the trailer")
        item, c = VC.fetch(scene, a, b)
        from . import panels
        panels.open_to("FRESING_PT_drive")
        return f"{item.name}: it backs under '{DR.shown_name(c.trailer)}' and couples it. Build & play shows it"


class _OnPair(_Op):
    pair: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The trailer it is about; empty: the one the panel shows")

    def the(self, scene):
        c = VC.get(scene, self.pair) if self.pair else VC.active(scene)
        if c is None:
            raise RuntimeError("Select the trailer first")
        return c


class FRESING_OT_combo_uncouple(_OnPair, bpy.types.Operator):
    """Lets the trailer go: it stays where it stands, on its legs, and its hoses come off"""

    bl_idname = "fresing.combo_uncouple"
    bl_label = "Uncouple"

    def work(self, context, scene):
        c = self.the(scene)
        name = DR.shown_name(c.trailer)
        VC.uncouple(scene, c)
        return f"'{name}' stands by itself"


class FRESING_OT_combo_at_end(_Op, bpy.types.Operator):
    """What this path does with a trailer where it ends"""

    bl_idname = "fresing.combo_at_end"
    bl_label = "At the end of this path"

    what: EnumProperty(name="At its end", items=[("NONE", "Nothing", "The trailer stays behind it", 0),
                                                 ("PUT", "Puts the trailer down", "It stays there on its legs, the truck goes on alone", 1),
                                                 ("PICK", "Couples the nearest trailer", "The trailer whose king pin is nearest to where the truck stops", 2)],
                       options={"SKIP_SAVE"}, description="What happens to the trailer where this path ends")
    trailer: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The trailer it couples")

    @classmethod
    def description(cls, context, properties):
        return {"NONE": "Nothing happens to the trailer at the end of this path", "PUT": "At the end of this path the trailer is put down: its legs go down, "
                "its hoses come off, and the truck drives on alone", "PICK": "At the end of this path the truck couples the trailer it stands under: back it "
                "under the king pin first"}[properties.what]

    def work(self, context, scene):
        item = DR.active(scene)
        if item is None or DR.thing_of(scene, item) is None:
            raise RuntimeError("Pick a path first")
        ob = scene.objects.get(self.trailer) if self.trailer else None
        if self.what == "PICK" and ob is None:
            rig = VC.look(scene, item.thing)                       # (nothing is changed before a trailer is found: task 0938)
            line, cp, name = VC.V.turn_line(VC.VR.spec(rig)), VC.coupling(rig), rig.name
            VC.drop(scene, rig)
            if cp is None:
                raise RuntimeError(C.meets(None, None, name, ""))
            t = DR.track_of(scene, item)
            h = float(t.heading[-1])
            p = np.array([t.x[-1] + (cp["at"][0] - line) * math.cos(h), t.y[-1] + (cp["at"][0] - line) * math.sin(h)])
            on = VC.coupled_at(scene, item)
            got = [(float(np.hypot(*((F @ np.r_[np.array(q["at"], float), 1.0])[:2] - p))), o) for o, F, q in VC.hitches(scene)
                   if not C.meets(cp, q, "", "") and not any(c.trailer == o and on.get(c.name) for c in VC.living(scene))]
            if not got:
                raise RuntimeError("No trailer that fits this truck stands anywhere")
            far, ob = min(got, key=lambda q: q[0])
            if far > 1.0:
                raise RuntimeError(f"The path ends {DR.D.length_text(far)} beside the king pin of '{DR.shown_name(ob)}'. Fetch a trailer… draws the way under it")
        VC.at_end(scene, item, "" if self.what == "NONE" else self.what, ob)
        return ""


class FRESING_OT_combo_point(_OnPair, bpy.types.Operator):
    """Steer the trailer's rear axles by hand: a point says when they stand how"""

    bl_idname = "fresing.combo_point"
    bl_label = "Steer it by hand here"

    do: EnumProperty(items=[("ADD", "Add", "", 0), ("REMOVE", "Remove", "", 1), ("NEXT", "Next", "", 2), ("LAST", "Last", "", 3)], options={"HIDDEN", "SKIP_SAVE"},
                     description="Add a point, take the picked one out, or pick the next or the one before")

    @classmethod
    def description(cls, context, properties):
        return {"ADD": "Adds a point at the time the film shows now: say below how the trailer's rear axles stand then. Between two points they go softly from one "
                "to the other", "REMOVE": "Takes the picked point out", "NEXT": "Picks the next point", "LAST": "Picks the point before"}[properties.do]

    def work(self, context, scene):
        c = self.the(scene)
        item, rows, i = VC.picked(c)
        if item is None:
            raise RuntimeError("Pick the path first on which it is steered")
        if self.do in ("NEXT", "LAST"):
            VC.POINT[c.name] = min(max(i + (1 if self.do == "NEXT" else -1), 0), max(len(rows) - 1, 0))
            return ""
        if self.do == "REMOVE":
            rows = [q for k, q in enumerate(rows) if k != i]
            VC.set_hand(scene, item, c, rows)
            VC.POINT[c.name] = max(i - 1, 0)
            return ""
        q = VC.trailer_of(scene, c)
        if not C.can_steer(q):
            raise RuntimeError(f"The axles of '{DR.shown_name(c.trailer)}' do not steer" + ("" if c.steers != C.STIFF else ": they are held straight here"))
        if not q.steering.handed:
            raise RuntimeError("Its rear axle follows by itself. Pick 'By the king pin' or 'By hand only' under Its axles first")
        t = _seconds(scene, item)
        if not rows:
            rows = [[0.0, 0.0, 0.0]] if t > 0.05 else []
        old = float(np.interp(t, [r[0] for r in rows], [r[1] for r in rows])) if rows else 0.0
        rows = C.put_point(rows, t, old)
        VC.POINT[c.name] = min(range(len(rows)), key=lambda k: abs(rows[k][0] - t))
        VC.set_hand(scene, item, c, rows)
        return ""


def _seconds(scene, item) -> float:
    """Seconds into this path that the film shows now."""
    from . import animation
    a = animation.active(scene)
    b = next((b for b in a.blocks if b.kind == "DRIVE" and b.drive == item.name), None) if a is not None else None
    if b is None:
        return 0.0
    t = (scene.frame_current - animation.frame_of(a, b.start)) / animation.fps_of(a)
    return min(max(t, 0.0), float(b.duration))


class FRESING_OT_combo_room(_Op, bpy.types.Operator):
    """Shows on the ground the room this path needs with everything that hangs behind: blue under the wheels, orange under what hangs over them, red where
    something stands in it. Press it again after a change. It is a picture and no approval"""

    bl_idname = "fresing.combo_room"
    bl_label = "Show the room it needs"

    off: bpy.props.BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Take the strip away")

    @classmethod
    def description(cls, context, properties):
        return "Takes the coloured strip away" if properties.off else " ".join(cls.__doc__.split())

    def work(self, context, scene):
        item = DR.active(scene)
        if item is None:
            raise RuntimeError("Draw or pick a path first")
        if self.off:
            CR.remove(scene, item)
            return ""
        _ob, words = CR.make(scene, item)
        return " ".join(words)


class FRESING_OT_combo_hang(_Click, bpy.types.Operator):
    """Says where a vehicle of your own hangs: click its king pin or the eye of its drawbar (a trailer), or its fifth wheel or hook (a truck). It must stand on
    its wheels already: Set up a vehicle…"""

    bl_idname = "fresing.combo_hang"
    bl_label = "Where it hangs"
    bl_options = {"REGISTER", "UNDO"}
    _TEXT, _NOTE = "Click the king pin, the fifth wheel, the hook or the eye.", "Here '{name}' hangs"

    kind: EnumProperty(name="What it is", items=[("KING_PIN", "King pin", "Under the front of a semi-trailer", 0), ("PLATE", "Fifth wheel", "The plate on a truck that carries a semi-trailer", 1),
                                                 ("EYE", "Eye of a drawbar", "At the front of a trailer with a drawbar", 2), ("HOOK", "Hook", "At the rear of a truck, for a drawbar", 3),
                                                 ("CUP", "Ball coupling", "At the front of a trailer behind a car", 4), ("BALL", "Tow ball", "At the rear of a car", 5)],
                       options={"SKIP_SAVE"}, description="What you click")
    part: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The clicked part's object")
    point: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="Where it was clicked, in the world")

    def invoke(self, context, event):
        return self.ask(context)

    def again(self):
        return {"kind": self.kind}

    def take(self, context, ob, loc):
        self.part, self.point = ob.name, loc

    def work(self, context, scene):
        ob = scene.objects.get(self.part)
        if ob is None:
            raise RuntimeError("Click a part of the vehicle")
        rig = VC.ready(scene, top_of(scene, ob))
        F = VC._frame(rig)
        p = (np.linalg.inv(F) @ np.r_[np.array(self.point, float), 1.0])[:3]
        p[1] = 0.0 if abs(p[1]) < 0.35 else p[1]                    # (a king pin sits in the middle, a click on its side does not)
        what = "hitch" if self.kind in ("KING_PIN", "EYE", "CUP") else "coupling"
        kind = {"KING_PIN": C.FIFTH, "PLATE": C.FIFTH, "EYE": C.EYE, "HOOK": C.EYE, "CUP": C.BALL, "BALL": C.BALL}[self.kind]
        VC.set_hang(scene, rig, what, kind, p)
        return f"'{rig.name}' {'hangs' if what == 'hitch' else 'pulls'} here, {DR.D.length_text(float(p[2]))} over the ground"


# ------------------------------------------------------------------------------------------------- back it in

class Dock:
    """The way the trailer's rear is to go, being clicked: read by ``drive_view``'s drawing."""

    def __init__(self, context, area, region, ob):
        from . import ground_drag as GD
        self.scene, self.area, self.region, self.ob = context.scene, area, region, ob
        c = VC.chain(self.scene, ob, VC.end_on(self.scene, ob))
        if not c:
            raise RuntimeError("Couple a trailer first: there is nothing to back in")
        self.c = c[-1]
        self.name = DR.shown_name(self.c.trailer)
        self.ground = GD.Ground(self.scene, DR.moving(self.scene) | CR.moves(self.scene))
        rig = VC.rig_of(self.scene, self.c.trailer)
        self.wide = VC._ends(self.scene, rig)[2]
        self.level = float(VC._frame(rig)[2, 3])
        self.rear = self._rear()
        self.clicks: list = []
        self.mouse, self.wall, self.line, self.last = None, None, None, None

    def _rear(self) -> np.ndarray:
        """Where the trailer's rear is when it starts."""
        x, y, h, angles = VC.stands_at(self.scene, self.ob)
        q = VC.trailer_of(self.scene, self.c)
        m = VC._model(self.scene, self.ob)
        hx = m.hitch(q.kind == "semi")[0]
        a = h + (angles[0] if angles else 0.0)
        far = -min(b.x for b in q.axles) + q.rear
        return np.array([x + hx * math.cos(h) - far * math.cos(a), y + hx * math.sin(h) - far * math.sin(a), self.level])

    def aim(self, m) -> None:
        """What is under the mouse: a wall (a dock), else the ground."""
        from bpy_extras import view3d_utils
        rv3d = V.rv3d_of(self.area)
        o = np.array(view3d_utils.region_2d_to_origin_3d(self.region, rv3d, m), float)
        v = np.array(view3d_utils.region_2d_to_vector_3d(self.region, rv3d, m), float)
        self.wall = None if self.clicks else wall_at(self.scene, o, v, self.level)
        if self.wall is not None:
            self.mouse = (self.wall[0], self.wall[1], self.level)
        else:
            z = self.ground.ray(o, v)
            z = self.level if z is None else z
            t = (z - o[2]) / v[2] if abs(v[2]) > 1e-6 else -1.0
            self.mouse = tuple(float(q) for q in o + v * t) if 0.0 < t < 5000.0 else None
        self.show()

    def show(self) -> None:
        up = 0.04
        if self.wall is not None:                                   # the dock's edge and the way out of it
            x, y, h = self.wall
            s, c = math.sin(h) * self.wide / 2, math.cos(h) * self.wide / 2
            z = self.level + up
            way = np.array([(x + s, y - c, z), (x - s, y + c, z), (x, y, z), (x + 6 * math.cos(h), y + 6 * math.sin(h), z)])
            dots = [V.Dot(("new", 0), "point", (x, y, z), 0)]
        else:
            P = [tuple(self.rear), *self.clicks, *([self.mouse] if self.mouse is not None else [])]
            way = np.array(P, float) + (0, 0, up)
            dots = [V.Dot(("new", k), "point", p, k) for k, p in enumerate(way[:len(self.clicks) + 1])]
        self.line = V.Line("new", way, dots, True, self.name)

    def words(self) -> list:
        if self.wall is not None:
            return [f"{self.name}: its rear goes here", "Click the dock"]
        return [f"{self.name}: click the dock's wall, or the way its rear goes", "Enter ends it" if self.clicks else "The last click is where its rear stops"]

    def way(self) -> list:
        return [tuple(self.rear[:2]), *(p[:2] for p in self.clicks)]


def wall_at(scene, o, v, level: float, gap: float = 0.05):
    """(x, y, the way out of it) of an upright face under a ray; None = no wall there."""
    hit, loc, n, _i, ob, _m = hover.ray(scene, bpy.context.evaluated_depsgraph_get(), o, v)
    if not hit or ob is None or n is None or abs(n[2]) > 0.35 or loc[2] < level + 0.15:
        return None
    n = np.array(n[:2], float)
    n /= np.linalg.norm(n)
    n = n if n @ np.asarray(v, float)[:2] < 0.0 else -n             # out of the wall, towards who looks at it
    return float(loc[0] + n[0] * gap), float(loc[1] + n[1] * gap), math.atan2(n[1], n[0])


class FRESING_OT_combo_back_in(_Op, bpy.types.Operator):
    """Backs the trailer in: click the wall of a dock and its rear goes there, or click the way its rear goes along the ground and press Enter. The app works out
    how the truck has to steer, and says so when it cannot be done from here"""

    bl_idname = "fresing.combo_back_in"
    bl_label = "Back it in"
    bl_options = {"UNDO"}

    puller: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The object that pulls")
    dock: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="The dock: x, y, the way out of it")
    then: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="A ready sequence that goes on from there (task 0884j); empty: only back it in")

    @classmethod
    def description(cls, context, props):
        from ..core import vehicle_moves as M
        q = next((q for q in M.SEQUENCES if q.id == getattr(props, "then", "")), None)
        return " ".join((cls.__doc__ or "").split()) if q is None else f"{q.says}. Press it, then click the wall"

    def work(self, context, scene):
        ob = scene.objects.get(self.puller) if self.puller else _leader(context)
        if ob is None:
            raise RuntimeError("Select the truck first")
        return self._make(scene, ob, dock=tuple(self.dock))

    def _make(self, scene, ob, **more):
        if self.then:
            from . import ops_vehicle_moves as OM
            if more.get("dock") is None:
                raise RuntimeError("Click the wall it backs to")
            return OM.build(scene, self.then, ob, dock=more["dock"])
        item, why = VC.back_in(scene, ob, **more)
        from . import panels
        panels.open_to("FRESING_PT_drive")
        return f"{item.name}: {why}"

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        ob = _leader(context)
        if ob is None:
            self.report({"WARNING"}, "Select the truck or its trailer first")
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.combo_back_in("INVOKE_DEFAULT", True, then=self.then)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        try:
            if DR.still(context.scene):
                self.report({"INFO"}, "The built animation was taken off. Build & play builds it again")
            self.tool = Dock(context, area, region, ob)
        except (RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        V._forget()
        V.STATE["tool"] = self.tool
        self.tool.show()
        hover.watch(self)
        context.workspace.status_text_set("Click the dock's wall, or the way the trailer's rear goes along the ground · Enter: ends the way · Backspace: the last click · Esc: cancel")
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _end(self, context, how):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None
        V.say("")
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, ReferenceError):
            pass
        _redraw()
        return how

    def cancel(self, context):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked == "done" or V.STATE["tool"] is not self.tool:
            return self._end(context, {"CANCELLED"})
        try:
            return self._event(context, event, asked)
        except (RuntimeError, ValueError) as exc:                   # it cannot be: said, and another place can be clicked
            V.say(str(exc), bad=True)
            V.redraw()
            return {"RUNNING_MODAL"}
        except Exception as exc:  # noqa: BLE001 - nothing is written before the end
            print("Fresing Render (back it in):", exc)
            self.report({"WARNING"}, f"It was not worked out: {exc}")
            return self._end(context, {"CANCELLED"})

    def _event(self, context, event, asked):
        tl, t, press = self.tool, event.type, event.value == "PRESS"
        if press and t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        if t in {"MOUSEMOVE", "LEFTMOUSE"}:
            m = (event.mouse_x - tl.region.x, event.mouse_y - tl.region.y)
            inside = 0 <= m[0] < tl.region.width and 0 <= m[1] < tl.region.height
            if t == "MOUSEMOVE":
                V.STATE["mouse"] = m
                if inside:
                    tl.aim(m)
                V.redraw()
                return {"PASS_THROUGH"}
            if not press and event.value != "DOUBLE_CLICK" or not inside:
                return {"PASS_THROUGH"} if not inside else {"RUNNING_MODAL"}
            if tl.last is not None and math.dist(tl.last, m) < 4:
                return {"RUNNING_MODAL"}
            V.say("")
            tl.aim(m)
            if tl.wall is not None:
                self.report({"INFO"}, self._make(tl.scene, tl.ob, dock=tl.wall))
                return self._end(context, {"FINISHED"})
            if tl.mouse is None:
                raise ValueError("Click on the ground")
            tl.clicks.append(tl.mouse)
            tl.last = m
            tl.show()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t == "BACK_SPACE" or asked == "key":
            if tl.clicks:
                tl.clicks.pop()
            tl.last = None
            tl.show()
            V.redraw()
            return {"RUNNING_MODAL"}
        if press and t in {"RET", "NUMPAD_ENTER"}:
            if not tl.clicks:
                raise ValueError("Click where its rear is to go first")
            self.report({"INFO"}, self._make(tl.scene, tl.ob, way=tl.way()))
            return self._end(context, {"FINISHED"})
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith(("NDOF", "TIMER")):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}


def _leader(context):
    """The truck in front of what is selected, else of the picked path."""
    scene = context.scene
    pull, trailer = selected(context)
    ob = pull or trailer
    if ob is None or not VC.living(scene):
        item = DR.active(scene)
        ob = ob or (DR.thing_of(scene, item) if item is not None else None)
    if ob is None:
        return None
    c = VC.of_trailer(scene, ob)
    return VC.lead_of(scene, c.puller) if c is not None else ob


CLASSES = (FRESING_OT_combo_couple, FRESING_OT_combo_fetch, FRESING_OT_combo_uncouple, FRESING_OT_combo_at_end, FRESING_OT_combo_point, FRESING_OT_combo_room,
           FRESING_OT_combo_hang, FRESING_OT_combo_back_in)
