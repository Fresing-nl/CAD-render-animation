"""What a person does at the keys, a game controller or a steering wheel -> the four axes of a drive (task 0846a).

No Blender, no make of any controller. ``tasks/0846/CORE-API.md`` is the hand-over note, ``tasks/0598/DRIVE-API.md`` §5
and §18 the design. Four axes, each -1 … 1: ``go`` (+ ahead), ``steer`` (+ left), ``side`` (+ left), ``spin`` (+ left,
anticlockwise). What a key does to an axis is said by the kind that is driven (``Axis.behaviour``):

- ``pedal``  follows the key and falls back to 0 (a car's throttle and brake);
- ``lever``  one press = one notch, held = it runs on, **it stays** when let go (a ship's lever);
- ``return`` goes to the key's side while held, back to the middle when let go (a steering wheel, a helm);
- ``hold``   on only while held (sideways thrust, a turn on the spot).

A **device** is anything with a ``name``, a ``kind`` ("keys", "pad", "wheel") and ``read()`` -> {name: raw number}, or
None when it is gone (pulled out); it may bring its own ``binding`` (``drive_devices.Devices``: the user's). A ``Binding``
says which raw number does what, with the rest, the end and the dead zone of each (a pedal may run backwards or never
reach its end). What a user set there is his, in the app's settings folder (``drive_devices.load``), never in a project.

A stick is a **wish** (``Controls.steer``): the vehicle's own steering rate and its smaller lock at speed apply. A
steering wheel is a **position** (``Controls.wheel``, radians it is turned, + left): the wheels stand where it stands.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

AXES = ("go", "steer", "side", "spin")
KEYS = {"go": ("UP", "DOWN"), "steer": ("LEFT", "RIGHT"), "side": ("Q", "E"), "spin": ("A", "D")}
STOP_KEY, FINE_KEY = "SPACE", "SHIFT"
BEHAVIOURS = ("pedal", "lever", "return", "hold")
DEVICE_KINDS = ("keys", "pad", "wheel")
FINE = 0.5                                   # Shift: half of everything
STICK_DEAD = 0.25                            # a stick's dead zone: Microsoft's own numbers for its controllers are 0.24 and 0.265
TOUCHED = 0.05                               # an axis of a device this far from its rest starts a drive


def _num(v) -> float:
    """A raw number made safe: not a number = 0."""
    try:
        v = float(v)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return v if math.isfinite(v) else 0.0


def _unit(v) -> float:
    return max(-1.0, min(1.0, _num(v)))


@dataclass
class Controls:
    """What the thing is told at one moment."""
    go: float = 0.0
    steer: float = 0.0
    side: float = 0.0
    spin: float = 0.0
    stop: bool = False              # brake to a stop (and hold the place when it can)
    fine: bool = False
    analog: bool = False            # ``steer`` comes from a stick: the model filters it, the map did not limit its rate
    wheel: float | None = None      # a steering wheel's angle (rad, + left): a position, not a wish

    def axes(self) -> tuple:
        return self.go, self.steer, self.side, self.spin


@dataclass
class Axis:
    """How one axis answers its keys. Rates are per second (1 = from the middle to the end in a second); a ``hold``
    axis with rate 0 is on at once."""
    behaviour: str
    rate: float | None = None       # towards the key's side while held (None = the behaviour's own)
    return_rate: float | None = None   # back when let go
    notch: float = 0.1              # lever: one press
    held_rate: float = 0.4          # lever: while held

    def __post_init__(self):
        if self.behaviour not in BEHAVIOURS:
            raise ValueError(f"An axis is one of {', '.join(BEHAVIOURS)}, not {self.behaviour!r}")
        std = {"pedal": (3.0, 5.0), "return": (2.0, 1.0), "hold": (0.0, 0.0), "lever": (0.0, 0.0)}[self.behaviour]
        self.rate = std[0] if self.rate is None else float(self.rate)
        if self.return_rate is None:
            self.return_rate = std[1] if self.behaviour != "pedal" else max(std[1], self.rate)
        self.return_rate = float(self.return_rate)

    @classmethod
    def of(cls, spec) -> "Axis":
        return spec if isinstance(spec, cls) else cls(**spec)


# ---------------------------------------------------------------------------------------------------------------------
# devices
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Channel:
    """One raw number of a device -> 0 … 1 (or -1 … 1 with ``both``). ``rest`` = its value when nobody touches it,
    ``end`` = when it is pressed all the way (smaller than ``rest``: it runs backwards)."""
    name: str
    rest: float = 0.0
    end: float = 1.0
    dead: float = 0.0               # share of the way that counts as nothing
    both: bool = False              # to both sides of the rest (a stick, a wheel)
    end_minus: float | None = None  # the other side's end when the two are not alike
    curve: float = 1.0              # 1 = straight, 2 = fine near the middle

    def value(self, raw: dict) -> float:
        if self.name not in raw:
            return 0.0
        v = _num(raw[self.name]) - self.rest
        span = self.end - self.rest
        if self.both and self.end_minus is not None and v * span < 0:
            span = self.rest - self.end_minus
        if abs(span) < 1e-9:
            return 0.0
        x = v / span
        x = max(-1.0 if self.both else 0.0, min(1.0, x))
        dead = max(0.0, min(0.95, self.dead))
        m = (abs(x) - dead) / (1.0 - dead)
        if m <= 0.0:
            return 0.0
        return math.copysign(m ** max(0.2, self.curve), x)


def _kept(name: str, v):
    """A stored value of a ``Channel``, None when it is not what belongs there."""
    if name in ("name", "both"):
        return v if isinstance(v, str if name == "name" else bool) else None
    try:
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None
    except OverflowError:                                         # (a whole number of 400 digits)
        return None


@dataclass
class Binding:
    """What each raw number of a device does. ``axes``: axis -> the channels that push it to + and to - (both may be
    pressed: throttle and brake), or one channel with ``both``. ``turn`` > 0: ``steer`` is a steering wheel that turns
    this far (rad) from the middle to its end – a position."""
    axes: dict = field(default_factory=dict)       # axis -> (Channel | None, Channel | None)
    stop: str = ""                                 # the button's name
    fine: str = ""
    turn: float = 0.0

    def value(self, axis: str, raw: dict) -> float:
        plus, minus = self.axes.get(axis, (None, None))
        return _unit((plus.value(raw) if plus else 0.0) - (minus.value(raw) if minus else 0.0))

    def to_dict(self) -> dict:
        return {"axes": {a: [asdict(c) if c else None for c in pair] for a, pair in self.axes.items()},
                "stop": self.stop, "fine": self.fine, "turn": self.turn}

    @classmethod
    def from_dict(cls, data) -> "Binding":
        """Reads what ``to_dict`` wrote; what it does not know is left out (a settings file never stops the app)."""
        out = cls()
        if not isinstance(data, dict):
            return out
        known = Channel.__dataclass_fields__
        axes = data.get("axes")
        for a, pair in (axes.items() if isinstance(axes, dict) else ()):
            if a not in AXES or not isinstance(pair, (list, tuple)) or len(pair) != 2:
                continue
            made = []
            for c in pair:
                ok = isinstance(c, dict) and isinstance(c.get("name"), str)
                made.append(Channel(**{k: _kept(k, v) for k, v in c.items() if k in known and _kept(k, v) is not None}) if ok else None)
            out.axes[a] = tuple(made)
        out.stop, out.fine = str(data.get("stop") or ""), str(data.get("fine") or "")
        out.turn = max(0.0, _num(data.get("turn")))
        return out


def pad_binding() -> Binding:
    """A game controller: left stick = steer, the triggers = go, right stick = side, the bumpers = spin."""
    return Binding(axes={"go": (Channel("right_trigger", dead=0.05), Channel("left_trigger", dead=0.05)),
                         "steer": (Channel("left_x", end=-1.0, dead=STICK_DEAD, both=True, curve=1.5), None),
                         "side": (Channel("right_x", end=-1.0, dead=STICK_DEAD, both=True), None),
                         "spin": (Channel("left_bumper"), Channel("right_bumper"))},
                   stop="a", fine="b")


def wheel_binding(lock_to_lock: float = math.radians(900.0)) -> Binding:
    """A steering wheel (``lock_to_lock`` = how far it turns in all) with a throttle and a brake pedal."""
    return Binding(axes={"go": (Channel("throttle", dead=0.03), Channel("brake", dead=0.03)),
                         "steer": (Channel("wheel", end=-1.0, both=True), None)},
                   turn=lock_to_lock / 2.0)


BINDINGS = {"pad": pad_binding, "wheel": wheel_binding}


# ---------------------------------------------------------------------------------------------------------------------
# keys + device -> controls
# ---------------------------------------------------------------------------------------------------------------------

class ControlsMap:
    """``ControlsMap(model.axes)``; every timer tick ``tick(held, pressed, device, dt)`` -> ``Controls``. Pure apart
    from its own axis values (a lever stays): a test plays keys like a person. ``lost`` = the device was gone at the
    last tick (its axes are 0, the keys go on)."""

    def __init__(self, axes: dict, binding: Binding | None = None):
        self.axes = {a: Axis.of(s) for a, s in axes.items()}
        for a in self.axes:
            if a not in AXES:
                raise ValueError(f"An axis is one of {', '.join(AXES)}, not {a!r}")
        self.binding = binding
        self.value = {a: 0.0 for a in self.axes}
        self.lost = False
        self._was: set = set()
        self._button = False
        # a lever's Space is one press (the lever goes to 0); a pedal's Space brakes for as long as it is held
        self.stop_is_press = "go" in self.axes and self.axes["go"].behaviour == "lever"

    def set(self, values) -> None:
        """Puts the axes where they were (a dict or ``Controls``): after going back, at the start of a re-drive."""
        for a in self.axes:
            v = getattr(values, a, None) if not isinstance(values, dict) else values.get(a)
            if v is not None:
                self.value[a] = _unit(v)

    def _raw(self, device):
        if device is None:
            self.lost = False
            return None
        try:
            raw = device.read()
        except Exception:                                         # pulled out, or its driver gave up: the keys go on
            raw = None
        if not isinstance(raw, dict):
            raw = None
        self.lost = raw is None
        return raw

    def _bound(self, device, raw) -> Binding | None:
        if raw is None:
            return None
        bind = self.binding or getattr(device, "binding", None)
        return bind if bind is not None else BINDINGS.get(getattr(device, "kind", ""), Binding)()

    def touched(self, device, stop: bool = False) -> bool:
        """Does somebody drive with the device now? Nothing is changed by asking. A steering wheel that merely stands
        turned does not count; ``stop``: its stop button does."""
        raw = self._raw(device)
        bind = self._bound(device, raw)
        if bind is None:
            return False
        if any(abs(bind.value(a, raw)) >= TOUCHED for a in self.axes if a != "steer" or bind.turn <= 0.0):
            return True
        return bool(stop and bind.stop and _num(raw.get(bind.stop)) > 0.5)

    def tick(self, held, pressed=None, device=None, dt: float = 1 / 60) -> Controls:
        """``held`` = the keys down now, ``pressed`` = every press since the last tick, in order (two quick taps in one
        slow tick are two notches); None = the keys that were not down at the last tick."""
        held = set(held)
        dt = max(0.0, _num(dt))
        presses = list(pressed) if pressed is not None else sorted(held - self._was)
        new = set(presses) | (held - self._was)
        self._was = held
        raw = self._raw(device)
        bind = self._bound(device, raw)
        fine = FINE_KEY in held or bool(bind and bind.fine and _num(raw.get(bind.fine)) > 0.5)
        k = FINE if fine else 1.0
        button = bool(bind and bind.stop and _num(raw.get(bind.stop)) > 0.5)
        press = STOP_KEY in new or (button and not self._button)
        self._button = button
        stop = press if self.stop_is_press else (press or STOP_KEY in held or button)
        out = {a: 0.0 for a in AXES}
        for a, ax in self.axes.items():
            up, down = KEYS[a]
            want = (up in held) - (down in held)
            d = bind.value(a, raw) if bind else 0.0
            v = self.value[a]
            if ax.behaviour == "lever":
                v = round(v + ax.notch * (presses.count(up) - presses.count(down)), 6)
                for key, sign in ((up, 1.0), (down, -1.0)):
                    if key in held and key not in new:
                        v += sign * ax.held_rate * k * dt
                v += d * ax.held_rate * k * dt                       # a trigger moves the lever, it does not set it
                v = 0.0 if press else _unit(v)
                out[a] = v
            else:
                goal = want * k
                rate = ax.rate if want else ax.return_rate
                if ax.behaviour == "hold" and rate <= 0.0:
                    v = goal
                else:
                    v += max(-rate * dt, min(rate * dt, goal - v))
                out[a] = _unit(v + d * k)
            self.value[a] = v
        c = Controls(out["go"], out["steer"], out["side"], out["spin"], stop, fine)
        if bind and "steer" in self.axes and "steer" in bind.axes and self.value["steer"] == 0.0:
            if bind.turn > 0.0:
                x = bind.value("steer", raw)
                c.steer, c.wheel = x, x * bind.turn
            else:
                c.analog = True
        return c
