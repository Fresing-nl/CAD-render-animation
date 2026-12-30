"""A train driven by hand (task 0905e2): what ``ops_drive_live``'s screen, keys, controllers and view drive, on ``core/rail_hand.Driver``.

Up and Down as with a car, Left and Right set the turnout ahead. The train itself goes along the tracks while it is driven; nothing of the project is
changed before Enter (``keep``: the item's ``hand``), a save or an undo puts it back for that moment (``drive_live``'s handlers).
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import drive as D
from ..core import drive_take
from ..core import rail_hand as H
from ..core import rail_pose as RP
from ..core.drive_controls import ControlsMap
from . import drive_live as L
from . import drive_view as V
from . import ops_drive_live as OL
from . import rail_drive as T
from . import rail_drive_view as TV

LEAST = 1.0                          # m it has to go to be a drive
SEEN = 90.0                          # m of the way behind the turnout ahead that are drawn


class _Shown:
    drawn = False                    # the train itself moves: nothing is drawn beside it


class Live:
    """One drive by hand that runs."""
    towed = wheels = None

    def __init__(self, scene, item):
        from . import ground_drag as GD
        self.scene, self.item_name, self.ob = scene, item.name, T.cars(scene, item)[0]
        self.w = T.worked(scene)
        train = T.train_of(scene, item)
        trip = T.read(item)
        self.model = H.Driver(self.w, train, trip.at, trip.sway)
        self.rec = D.Recorder(self.model, self.model.begin(), None)
        self.keys = ControlsMap(self.model.axes)
        self.device = None
        self.waiting, self.ended = True, False
        self.ground = GD.Ground(scene, T.names(scene))
        self.nodes = {} if item.own else T._nodes(scene, T.cars(scene, item))
        v = train.vehicles[0]
        self.numbers = {"size": (min(v.length, 25.0), 3.0, 4.3)}
        self.trail = [0.0]
        self.ahead, self.move = None, _Shown()
        self.show()

    # ---- what the screen asks
    def shown(self) -> list:
        return [self.move]

    def lead_words(self) -> list:
        return []

    def pick_lead(self, _i) -> bool:
        return False

    def caps(self) -> list:
        words = {"UP": "go", "DOWN": "brake, back", "LEFT": "turnout ahead: left", "RIGHT": "turnout ahead: right"}
        return [(k, cap, words.get(k, w)) for k, cap, w in drive_take.caps(self.model.axes)]

    @property
    def seconds(self) -> float:
        return self.rec.seconds

    @property
    def metres(self) -> float:
        return self.trail[-1]

    @property
    def speed(self) -> float:
        return float(self.rec.state.u)

    def head(self) -> list:
        one, unit = T._unit()
        v = 3.6 * self.speed / one
        return [f"{abs(v):.{0 if abs(v) >= 20 else 1}f} {unit}" + ("  backwards" if v < -0.05 else ""),
                f"{self.seconds:.1f} s · {D.length_text(self.metres)}"]

    def said(self) -> str:
        if self.waiting:
            return "An arrow key" + (f" or {self.device.name}" if getattr(self.device, "name", "") else "") + ": it starts"
        if self.ahead is None:
            return ""
        fork, at = self.ahead
        n, side = len(fork.ways), fork.now
        way = ("left", "right")[side] if n == 2 else ("left", "straight on", "right")[side] if n == 3 else f"way {side + 1} of {n}"
        return f"{self.w.name(fork.node)} in {max(fork.m, 0.0):.0f} m: {way}"

    def line(self) -> np.ndarray:
        """The track ahead, through the next turnout as it stands."""
        s = self.rec.state
        line, m = s.own["line"], self.model.metre(s)
        way = -1 if s.own["reverse"] else 1
        lead = m if way > 0 else m - self.model.length
        far = (abs(self.ahead[1] - lead) if self.ahead is not None else 60.0) + SEEN
        lo, hi = (lead, min(lead + far, line.last)) if way > 0 else (max(lead - far, line.first), lead)
        if hi - lo < 1.0:
            return np.zeros((0, 3))
        P = np.asarray(line.pos(np.linspace(lo, hi, min(int(far / 1.5) + 2, 400))), float) + (0.0, 0.0, TV.LIFT)
        return P if way > 0 else P[::-1]

    def dots(self) -> list:
        if self.ahead is None:
            return []
        fork, _at = self.ahead
        n = self.w.nodes[fork.node]
        return [V.Dot(("node", fork.node), "heading", TV.spot(self.w, n.track, n.m), 0.0, self.w.name(fork.node))]

    # ---- driving
    def tick(self, held, pressed=(), dt: float = 1.0 / 60.0) -> bool:
        """One timer tick with the keys that are down. False = nothing moved."""
        if self.ended:
            return False
        held, pressed = set(held), list(pressed)
        if self.waiting:
            if not (held | set(pressed)) & drive_take.DRIVING and not self.keys.touched(self.device, False):
                return False
            self.waiting = False
        dt = min(max(float(dt), 0.0), D.HITCH)
        a = self.model.metre(self.rec.state)
        self.rec.tick(self.keys.tick(held, pressed, self.device, dt), dt)
        self.trail.append(self.trail[-1] + abs(self.model.metre(self.rec.state) - a))
        self.show()
        return True

    def back(self, seconds: float = drive_take.BACK_S) -> None:
        _s, c = self.rec.back(seconds)
        self.keys.set(c)
        x = np.array([self.model.metre(q) for q in self.rec.states])
        self.trail = [0.0, float(np.abs(np.diff(x)).sum())]
        self.show()

    def show(self) -> None:
        """The train where the drive has it."""
        s = self.rec.state
        m = self.model.metre(s)
        try:
            self.ahead = self.model.ahead(s)
        except ValueError:
            self.ahead = None
        item = T.get(self.scene, self.item_name)
        got = RP.Stood(self.model.train, s.own["line"], np.array([m]))
        self.G = np.eye(4)
        self.G[:3, 3] = s.x, s.y, float(np.asarray(s.own["line"].pos(np.array([m])))[0][2])
        if item is not None:
            T.pose(self.scene, item, got, 0, self.nodes)
            L._update(self.scene)

    # ---- the end
    def keep(self) -> tuple:
        """The drive goes into the project -> (item, words). ValueError in words: then it goes on driving."""
        if self.metres < LEAST:
            raise ValueError("It did not move: there is nothing to keep")
        text = H.take(self.model, self.rec)
        self.close()
        item = T.get(self.scene, self.item_name)
        if item is None:
            raise ValueError("This train is gone")
        item.hand = text
        item["plays"] = 1
        T.changed(self.scene, item, stands=True)
        a, _b = T.add_step(self.scene, item)
        return item, f"{item.name}: {T.summary(self.scene, item)}. It is in '{a.name}': press Build & play"

    def put_back(self) -> None:
        from . import handlers
        item = T.get(self.scene, self.item_name)
        if item is not None:
            with handlers.pause_live():
                try:
                    T.stand(self.scene, item)
                except ValueError:
                    pass
                L._update(self.scene)

    def again_now(self) -> None:
        self.show()

    def close(self, kept: bool = False) -> None:
        if self.ended:
            return
        self.ended = True
        self.put_back()
        if L.RUN["live"] is self:
            L.RUN["live"] = None


TEST_KEYS = ((0.3, ("LEFT",)), (22.0, ("UP",)), (4.0, ("SPACE",)))      # the turnout ahead to the left, go, stop


def test_check(scene, item) -> dict:
    """The train driven with made keys and thrown away (the test tour, the PC check): m, s, did it take the turnout to the left, ms a tick, how far
    it stands beside its old place afterwards."""
    ob = T.cars(scene, item)[0]
    was = np.array(ob.matrix_world)
    live = Live(scene, item)
    try:
        ticks = L.drive_with(live, TEST_KEYS, 1.0 / 30.0)
        legs = {str(g[0]).partition("/")[0] for g in live.rec.state.own["line"].legs}
        got = {"seconds": live.seconds, "metres": live.metres, "branch": len(legs) > 1, "ms": 1000.0 * float(np.median(ticks)), "head": live.head()}
    finally:
        live.close()
    L._update(scene)
    got["back"] = float(np.abs(np.array(ob.matrix_world) - was).max())
    return got


_O = OL.FRESING_OT_drive_live


class FRESING_OT_train_live(bpy.types.Operator):
    """Drive the picked train yourself with the arrow keys or a game controller; the view goes with it. Left and Right set the turnout ahead. Enter keeps
    the drive and puts it in the animation, Esc throws it away. The keys are shown on the screen"""

    bl_idname = "fresing.train_live"
    bl_label = "Drive the train yourself"
    bl_options = set()                       # no UNDO: its end pushes one step (task 0565)

    @classmethod
    def poll(cls, context):
        from .ops_rail_drive import _poll
        return _poll(cls, context, need=True)

    def invoke(self, context, event):
        from . import drive
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None or L.RUN["live"] is not None:
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.train_live("INVOKE_DEFAULT")
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        if context.screen is not None and context.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        if drive.still(context.scene):                            # (a step of its own: Esc leaves the animation off)
            from .ops_panels import undo_step
            undo_step("Stop animation")
            self.report({"INFO"}, "The built animation was taken off. Build & play builds it again")
        try:
            live = Live(context.scene, T.active(context.scene))
        except (ValueError, RuntimeError, KeyError) as exc:
            self.report({"WARNING"}, str(exc.args[0]) if exc.args else "It cannot drive")
            return {"CANCELLED"}
        return self._start(context, live, area)

    _start, _end, cancel, modal, _say, _device = _O._start, _O._end, _O.cancel, _O.modal, _O._say, _O._device
    _event, _picture, _tick, _keep = _O._event, _O._picture, _O._tick, _O._keep


CLASSES = (FRESING_OT_train_live,)
