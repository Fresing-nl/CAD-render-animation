"""The devices one can drive with beside the keyboard, and what each of their parts does (task 0846e). No Blender, no Windows.

A **device** has ``name`` (on the screen), ``kind`` ("pad", "wheel" – ``drive_controls.BINDINGS`` has its standard), ``key`` (what
the user set is kept under it: all controllers of one sort share it), ``id`` (this one) and ``parts``. A **source** is a function
-> [(device, its raw numbers)] of what is plugged in now (``gamepad.Pads().look``); a steering wheel is one more source.

- ``Devices(sources, binding_of, in_front)`` is what the drive reads as its ``device``: all of them as one. The one that is
  **touched** counts; pulled out, its axes are 0 (``read`` -> None) until it is back or another one is touched. Each part counts only
  after it was seen at rest once, and from where it rests: a controller that lies on its trigger, or a trigger that does not come
  back all the way, never drives off by itself. While another program is in front nothing counts (a controller, unlike the keys,
  is heard there too), and afterwards every part has to be let go first.
- ``FUNCTIONS`` = what can be done, each a direction of its own ("go+" = go, "go-" = brake, back …); a **half** = one direction of
  one part: "left_x-" = the left stick to the left. ``used`` / ``put`` read and change a ``Binding`` that way, ``level`` = how far
  it is pressed now.
- ``load`` / ``text``: the user's own settings, ``<config>/fresing_devices.json``, only what is not standard. Never in a project.
"""

from __future__ import annotations

import copy
import json
import os
from dataclasses import dataclass

from .drive_controls import AXES, BINDINGS, STICK_DEAD, Binding, Channel, _num

FILE_NAME = "fresing_devices.json"
FORMAT, VERSION = "fresing-devices", 1
PRESSED = 0.1                                # share of the way (after the dead zone) from which a thing counts as touched
REST = 0.35                                  # a raw number nearer to 0 than this may be where a worn part rests
MOVED = 0.3                                  # … of a raw number, for "You move:"
DEAD_STEP, DEAD_MAX = 0.05, 0.6
TRIGGER_DEAD = 0.05
STEER_CURVE = 1.5                            # a stick is finer near its middle


@dataclass(frozen=True)
class Part:
    """One thing on a device that moves: ``plus`` / ``minus`` = its two directions in words (a stick), none = a button, a
    pedal. ``settles`` = it goes back to 0 by itself; False (a steering wheel): its number is passed on as it is."""
    name: str
    title: str
    plus: str = ""
    minus: str = ""
    settles: bool = True


FUNCTIONS = (("go+", "Go"), ("go-", "Brake, back"), ("steer+", "Steer left"), ("steer-", "Steer right"),
             ("side+", "Sideways left"), ("side-", "Sideways right"), ("spin+", "Turn left on the spot"),
             ("spin-", "Turn right on the spot"), ("stop", "Stop"), ("fine", "Slow"))
TITLES = dict(FUNCTIONS)


# ------------------------------------------------------------------------------------------------ what does what

def halves(parts, function: str = "") -> list:
    """[(half, title)] that can be picked for a function: Stop and Slow are buttons, so no stick."""
    out = []
    for p in parts:
        if not p.plus:
            out.append((p.name + "+", p.title))
        elif function not in ("stop", "fine"):
            out += [(p.name + "-", f"{p.title} {p.minus}"), (p.name + "+", f"{p.title} {p.plus}")]
    return out


def _pair(binding: Binding, function: str) -> tuple:
    """(the channel of this direction, the one of the other, + or -)."""
    plus, minus = binding.axes.get(function[:-1], (None, None))
    return (plus, minus, "+") if function.endswith("+") else (minus, plus, "-")


def used(binding: Binding, function: str) -> str:
    """The half that does it, "" = nothing does."""
    if function in ("stop", "fine"):
        name = getattr(binding, function)
        return name + "+" if name else ""
    c, other, _s = _pair(binding, function)
    if c is not None:
        return c.name + ("+" if c.end >= c.rest else "-")
    if other is not None and other.both:
        return other.name + ("-" if other.end >= other.rest else "+")
    return ""


def _halved(c: Channel | None, other: Channel | None) -> Channel | None:
    """A direction as a channel of its own: a stick that did both directions is taken apart."""
    if c is not None:
        return Channel(c.name, c.rest, c.end, c.dead, curve=c.curve) if c.both else c
    if other is not None and other.both:
        end = other.end_minus if other.end_minus is not None else 2.0 * other.rest - other.end
        return Channel(other.name, other.rest, end, other.dead, curve=other.curve)
    return None


def put(binding: Binding, function: str, half: str, parts) -> Binding:
    """A new ``Binding`` in which this half does it ("" = nothing does). ValueError when the device has no such half."""
    if function not in TITLES:
        raise ValueError(f"There is nothing called {function!r} to do")
    if half and half not in {h for h, _t in halves(parts, function)}:
        raise ValueError(f"{TITLES[function]} cannot be done with that")
    out = copy.deepcopy(binding)
    if function in ("stop", "fine"):
        setattr(out, function, half[:-1])
        return out
    axis = function[:-1]
    a, b, sign = _pair(out, function)
    a, b = _halved(a, b), _halved(b, a)
    if not half:
        a = None
    else:
        name, stick = half[:-1], next(p for p in parts if p.name == half[:-1]).plus
        dead = dead_zone(binding, parts) if stick else TRIGGER_DEAD if "trigger" in name else 0.0
        a = Channel(name, end=1.0 if half.endswith("+") else -1.0, dead=dead, curve=STEER_CURVE if stick and axis == "steer" else 1.0)
    out.axes[axis] = (a, b) if sign == "+" else (b, a)
    if out.axes[axis] == (None, None):
        del out.axes[axis]
    return out


def _sticks(binding: Binding, parts) -> list:
    names = {p.name for p in parts if p.plus}
    return [c for a in AXES for c in binding.axes.get(a, ()) if c is not None and c.name in names]


def has_stick(binding: Binding, parts) -> bool:
    return bool(_sticks(binding, parts))


def dead_zone(binding: Binding, parts) -> float:
    """How far a stick moves before it counts (share of its way)."""
    got = _sticks(binding, parts)
    return got[0].dead if got else STICK_DEAD


def same(a: Binding, b: Binding) -> bool:
    """Do both do the same? A stick that steers both ways, or each way picked by itself, is one thing said in two ways."""
    def flat(x):
        out = {}
        for axis, (plus, minus) in x.axes.items():
            pair = _halved(plus, minus), _halved(minus, plus)
            if pair != (None, None):
                out[axis] = pair
        return out, x.stop, x.fine, x.turn
    return flat(a) == flat(b)


def with_dead_zone(binding: Binding, parts, share: float) -> Binding:
    out = copy.deepcopy(binding)
    for c in _sticks(out, parts):
        c.dead = round(max(0.0, min(DEAD_MAX, _num(share))), 3)
    return out


def level(binding: Binding, function: str, raw: dict) -> float:
    """How far it is pressed now, 0 … 1."""
    if function in ("stop", "fine"):
        name = getattr(binding, function)
        return 1.0 if name and _num(raw.get(name)) > 0.5 else 0.0
    c, other, _s = _pair(binding, function)
    if c is not None:
        return max(0.0, c.value(raw))
    return max(0.0, -other.value(raw)) if other is not None and other.both else 0.0


def moved(parts, raw: dict) -> list:
    """The halves that are moved now, in words – also those that do nothing."""
    out = []
    for p in parts:
        v = _num(raw.get(p.name))
        if abs(v) > MOVED:
            out.append(f"{p.title} {p.plus if v > 0 else p.minus}" if p.plus else p.title)
    return out


def caps(device, binding: Binding, raw: dict, axes) -> list:
    """[(the part, what it does, pressed now)] of the axes a vehicle has, for the drive's screen."""
    parts = {p.name: p for p in device.parts}
    out = []

    def cap(half, two=False):
        p = parts.get(half[:-1])
        if p is None:
            return half[:-1]
        return p.title if two or not p.plus else f"{p.title} {p.plus if half.endswith('+') else p.minus}"
    for a in [a for a in AXES if a in axes]:
        ways = [(f, used(binding, f), level(binding, f, raw) > PRESSED) for f in (a + "+", a + "-")]
        words = [TITLES[f].lower() for f, _h, _on in ways]
        if a == "steer" and all(h for _f, h, _on in ways) and ways[0][1][:-1] == ways[1][1][:-1]:
            out.append((cap(ways[0][1], True), "steer", ways[0][2] or ways[1][2]))
            continue
        out += [(cap(h), w, on) for (_f, h, on), w in zip(ways, words) if h]
    return out + [(cap(h), TITLES[f].lower(), level(binding, f, raw) > PRESSED) for f in ("stop", "fine") if (h := used(binding, f))]


# ------------------------------------------------------------------------------------------------ all of them as one

class Devices:
    """What a drive reads: the device that is touched. ``name``, ``kind``, ``binding`` are the ones of ``current``."""

    def __init__(self, sources, binding_of=None, in_front=None):
        self.sources = sources                                     # a list that may grow (0846f's wheel)
        self.binding_of = binding_of or standard
        self.in_front = in_front or (lambda: True)
        self.begin()

    def begin(self) -> None:
        """A new drive: every device has to be seen at rest first."""
        self.current = None
        self.raw: dict = {}
        self._gone = ""                                            # the id of the one that was pulled out
        self._forget()

    def _forget(self) -> None:
        self._zero: dict = {}                                      # id -> {part: where it rests}; not in it = not seen at rest yet
        self._down: dict = {}                                      # id -> touched at the last look

    def look(self) -> list:
        """[(device, raw)] that are plugged in now. A source that fails has none."""
        out = []
        for s in self.sources:
            try:
                out += [(d, raw) for d, raw in s() if isinstance(raw, dict)]
            except Exception as exc:  # noqa: BLE001 - a controller is an extra, never a reason to stop
                if s not in _SAID:
                    _SAID.append(s)
                    print("Fresing Render: a controller could not be read:", exc)
        return out

    def _settled(self, device, raw: dict) -> dict:
        """The numbers counted from where each part rests; 0 for a part that was not let go yet."""
        zero = self._zero.setdefault(device.id, {})
        loose = {p.name for p in device.parts if p.settles}
        out = dict(raw)
        for n in loose & set(raw):
            v, z = _num(raw[n]), zero.get(n)
            if z is None:
                if abs(v) > REST:
                    out[n] = 0.0
                    continue
                z = v
            elif z * v <= 0.0:
                z = 0.0
            elif abs(v) < abs(z):                                  # it was held a little: it rests nearer to 0
                z = v
            zero[n] = z
            out[n] = (v - z) / (1.0 - abs(z))
        return out

    def touched(self, device, raw: dict) -> bool:
        b = self.binding_of(device)
        return any(level(b, f, raw) > PRESSED for f in TITLES if not (b.turn > 0.0 and f.startswith("steer")))

    def read(self) -> dict | None:
        if not self.in_front():                                    # another program: as if nobody touched it
            self._forget()
            self.raw = {}
            return {} if self.current is not None else None
        now = {d.id: (d, self._settled(d, raw)) for d, raw in self.look()}
        new = None
        for i, (d, raw) in now.items():
            on = self.touched(d, raw)
            if on and self._down.get(i) is False:
                new = d
            self._down[i] = on
        for i in [i for i in self._down if i not in now]:          # pulled out: it starts anew when it is back
            self._down.pop(i)
            self._zero.pop(i, None)
        if new is not None:
            self.current = new
        elif self.current is not None and self.current.id not in now:
            self._gone, self.current = self.current.id, None
        elif self.current is None and now:
            i = self._gone if self._gone else next(iter(now))
            self.current = now[i][0] if i in now else None
        if self.current is None:
            self.raw = {}
            return None
        self._gone = ""
        self.raw = now[self.current.id][1]
        return self.raw

    @property
    def name(self) -> str:
        return self.current.name if self.current is not None else ""

    @property
    def kind(self) -> str:
        return self.current.kind if self.current is not None else ""

    @property
    def binding(self) -> Binding | None:
        return self.binding_of(self.current) if self.current is not None else None


_SAID: list = []


class MadeUp:
    """A device that is not there: tests, the test tour, the PC check. ``raw`` is set by hand; None = pulled out."""

    def __init__(self, parts, raw=None, name="Made-up controller", kind="pad", key="pad", id="made-up"):
        self.parts, self.raw, self.name, self.kind, self.key, self.id = parts, raw, name, kind, key, id

    def look(self) -> list:
        return [] if self.raw is None else [(self, dict(self.raw))]


# ------------------------------------------------------------------------------------------------ the user's settings

def standard(device) -> Binding:
    return BINDINGS.get(getattr(device, "kind", ""), Binding)()


def load(path: str) -> tuple:
    """({key: ``Binding``}, a sentence or ""). Never fails: a broken file is copied aside and the standard is used."""
    from .settings_file import keep_broken
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}, ""
    except (OSError, ValueError, RecursionError):
        data = None
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("devices"), dict):
        keep_broken(path)
        return {}, "Your controller settings could not be read: the standard ones are used"
    out = {k: Binding.from_dict(v) for k, v in data["devices"].items() if isinstance(v, dict) and isinstance(v.get("axes"), dict)}
    return out, ""


def save(path: str, own: dict) -> None:
    """Writes them (a temporary file, then a rename); nothing of his own = no file. OSError or ValueError when it cannot be written."""
    if not own:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        return
    body = json.dumps({"format": FORMAT, "version": VERSION, "devices": {k: b.to_dict() for k, b in sorted(own.items())}},
                      indent=1, ensure_ascii=False, allow_nan=False) + "\n"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
