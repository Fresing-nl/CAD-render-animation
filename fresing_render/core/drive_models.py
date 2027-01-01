"""Which kinds can be driven (task 0846a), and the plainest of them.

``register(kind, make, title, presets)`` – a lane's module says it once: ``make(preset)`` gives a ``Model`` (``core/drive.py``)
with that preset's numbers. ``kinds()``, ``title(kind)``, ``presets(kind)``, ``make(kind, preset)`` are what the panel, a stored
``Drive`` and the tests ask. Cars, trucks, forklifts, cranes and tracked machines are
``core/drive_car.py`` 's (0846b), a ship's is the Sea lane's (0843a).

``Glide`` – a thing without wheels: it goes where it is steered, turns on its circle, on the spot when the circle is 0. For
anything that has no model of its own yet (a dragged crate, a robot on rails), and the example of how a model is written.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .drive import CALM, Limits, Model, State
from .drive_controls import Axis, Controls

_KINDS: dict = {}


@dataclass
class _Kind:
    title: str
    make: object
    presets: tuple = ("",)
    own: bool = False


def register(kind: str, make, title: str = "", presets=("",), own: bool = False) -> None:
    """``make(preset)`` -> a Model. Registering a kind again replaces it (a module that is loaded twice). ``own``: only a thing
    that says so itself drives this way (a modular transporter, task 0889c); the panel's list leaves it out."""
    if not kind or not callable(make):
        raise ValueError("A kind needs a name and a function that makes its model.")
    _KINDS[kind] = _Kind(title or kind.capitalize(), make, tuple(presets) or ("",), own)


def kinds() -> list:
    return sorted(_KINDS)


def for_all() -> list:
    """The kinds anything can drive as."""
    return [k for k in kinds() if not _KINDS[k].own]


def _kind(kind: str) -> _Kind:
    if kind not in _KINDS:
        raise ValueError(f"This app does not know how {kind!r} drives – a newer version made it.")
    return _KINDS[kind]


def title(kind: str) -> str:
    return _kind(kind).title


def presets(kind: str) -> tuple:
    return _kind(kind).presets


def make(kind: str, preset: str = ""):
    """The model of a kind (``Drive.kind``, ``Drive.preset``). A preset it does not know: the kind's first one."""
    k = _kind(kind)
    return k.make(preset if preset in k.presets else k.presets[0])


class Glide(Model):
    """Keys: Up / Down = go (pedal), Left / Right = steer; Space brakes. Backwards when it stands and Down is held on."""

    kind = "glide"
    name = "Without wheels"

    def __init__(self, top: float = 3.0, back: float = 1.0, radius: float = 1.0, acc: float = 1.0, dec: float = 2.0,
                 lock_time: float = 0.6, length: float = 2.0):
        self.top, self.back, self.radius, self.acc, self.dec, self.length = top, back, radius, acc, dec, length
        self.rate = 1.0 / (radius * lock_time)                  # 1/(m s): how fast the curvature may change
        self.axes = {"go": Axis("pedal"), "steer": Axis("return", 4.0, 4.0)}

    def limits(self, u: float = 0.0) -> Limits:
        return Limits(r_min=self.radius, yaw_max=abs(u) / self.radius, steer_rate=self.rate, acc=self.acc, dec=self.dec,
                      u_max=self.top, u_reverse=self.back, a_lat=2.0)

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, own={"bend": 0.0, "stood": 0.0, "reverse": u < 0.0})

    def resume(self, state: State, controls: Controls) -> State:
        s = self.start(state.x, state.y, state.heading, state.u)
        s.own["bend"] = state.r / state.u if abs(state.u) > 0.05 else controls.steer / self.radius
        s.r, s.v, s.t = state.r, state.v, state.t
        return s

    def step(self, s: State, c: Controls, dt: float, env=CALM) -> State:
        o = s.own
        back, stood = o["reverse"], o["stood"]
        go = -c.go if back else c.go                            # on the pedal of the way it goes
        a = -self.dec if c.stop else (go * self.acc if go > 0 else go * self.dec) - 0.05 * abs(s.u)
        speed = min(max(abs(s.u) + a * dt, 0.0), self.back if back else self.top)
        stood = stood + dt if speed == 0.0 else 0.0
        if stood > 0.3 and go < -0.5 and not c.stop:
            back, stood = not back, 0.0
        u = -speed if back else speed
        want = max(-1.0, min(1.0, c.steer)) / self.radius
        bend = o["bend"] + max(-self.rate * dt, min(self.rate * dt, want - o["bend"]))
        r = u * bend
        h = s.heading + r * dt
        m = s.heading + 0.5 * r * dt
        return State(s.x + u * math.cos(m) * dt, s.y + u * math.sin(m) * dt, h, u, 0.0, r, s.t + dt,
                     {"bend": bend, "stood": stood, "reverse": back})


register("glide", lambda preset="": Glide(), "Without wheels")

from . import drive_car  # noqa: E402,F401  (registers car, truck, forklift, crane, tracked; it needs the functions above)
