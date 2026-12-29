"""How the machines that look after the track work (task 0907b; no Blender): the ready move of each, never from a clock.

Every machine is a small table of its sizes; ``pose("travel" | "work")`` = how far each moving part is out (0 … 1) for a still. Its move says the same for a moment of its work:

- from the metres it has driven: ``tamper``, ``regulator``, ``ballast``, ``grinder`` – driving backwards or standing still, the parts do too
- from 0 … 1 for what is done standing still (a step of the animation): ``crane``, ``wire``

The names are those of the moving parts in ``core/vehicles/trains/work_*.py``; ``shares`` turns a move into one share for each of them. Numbers: ``tasks/0907/REF-work.md`` part 2;
how to use it: ``tasks/0907/WORK-API.md``."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

SLEEPER = .60                                   # metres from sleeper to sleeper


def ease(x):
    """0 … 1, soft at both ends."""
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# --------------------------------------------------------------------------------------------- the tamper
@dataclass(frozen=True)
class Tamper:
    step: float = 1.30                          # metres the frame can go to and fro under the machine
    dive: float = .60                           # … the tines go down
    rest: float = .14                           # their tips above the rail when they are up
    arm: float = 1.02                           # from an arm's bearing to its tines' tips
    open: float = .245                          # from the sleeper's middle to the tines when they dive
    squeeze: float = .075                       # … how much nearer they come
    grip: float = .09                           # metres the rollers come down to the rail

    @property
    def turn(self) -> float:
        """Degrees an arm swings."""
        return math.degrees(math.asin(self.squeeze / self.arm))

    def pose(self, name: str) -> dict:
        return {"frame": .45, "lift": 1.0, "tines": 1.0, "squeeze": .7} if name == "work" else {"frame": 0.0, "lift": 0.0, "tines": 0.0, "squeeze": 0.0}


TAMPER = Tamper()
GO = .32                                        # share of a sleeper group's way in which the frame springs ahead (0.8 of 2.5 s); the rest of it stands still over the ground
DOWN, PRESS, OPEN = .48, .84, .92               # … until then the tines are down, have pressed, are open again; at 1 they are up


def groups(sleepers, per: int = 3) -> list:
    """The middles of ``per`` sleepers at a time along the track. A rest that is too few for a whole block is left out (it needs a block with fewer arms)."""
    q = sorted(float(x) for x in sleepers)
    return [sum(q[i:i + per]) / per for i in range(0, len(q) - per + 1, per)]


def tamper(place: float, at) -> dict:
    """What the frame under the tamper and its tines do when the tines' middle – the frame at the back of its way – stands at ``place`` (metres along the track); ``at`` = ``groups``
    of the sleepers. While the tines are down, ``place`` + the frame's way is the same place over the ground."""
    G = TAMPER
    i = int(np.searchsorted(at, place, side="right"))
    if i == 0 or i >= len(at):                  # before the first, behind the last: up
        return {"frame": 0.0, "lift": 0.0 if not len(at) or place < at[0] - 2 * G.step or place > at[-1] + G.step else 1.0, "tines": 0.0, "squeeze": 0.0}
    a, b = at[i - 1], at[i]
    D = b - a
    u = (place - a) / D
    go = max(GO, 1 - .98 * G.step / D)          # (sleepers far apart: the frame's way is all it has)
    frame = (1 - go) * D * ease(u / go) if u < go else b - place
    down = ease((u - go) / (DOWN - GO)) * (1 - ease((u - OPEN) / (1 - OPEN)))
    press = ease((u - DOWN - go + GO) / .14) * (1 - ease((u - PRESS) / (OPEN - PRESS)))
    return {"frame": float(frame / G.step), "lift": 1.0, "tines": float(down), "squeeze": float(press)}


def raised(x, rollers: float, lift: float = .03, over: float = 10.0):
    """How much higher the track lies at ``x`` while the machine works towards larger x: nothing far ahead of the rollers, the whole lift behind them."""
    return lift * ease((rollers + over - np.asarray(x, float)) / over)


# --------------------------------------------------------------------------------------------- the regulator
@dataclass(frozen=True)
class Regulator:
    plough: float = .36                         # metres the middle plough comes down
    brush: float = .33                          # … the brush
    arm: float = 132.0                          # degrees a side plough's arm swings out
    blade: float = -118.0                       # … its plate turns back meanwhile, so that it stands on the slope
    wing: float = 38.0                          # … its two wings open

    def pose(self, name: str) -> dict:
        return dict.fromkeys(("plough", "brush_box", "arm", "blade", "wing"), 1.0 if name == "work" else 0.0)


REGULATOR = Regulator()


def between(place: float, begin: float, end: float, over: float) -> float:
    """0 before ``begin``, 1 ``over`` metres later, 0 again at ``end``."""
    return float(ease((place - begin) / over) * ease((end - place) / over))


def regulator(place: float, begin: float, end: float) -> dict:
    """The side ploughs come out first, then the middle plough and the brush go down; the brush turns with the metres."""
    a, b = between(place, begin, end, 5.0), between(place, begin + 2.0, end - 2.0, 3.0)
    return {"arm": a, "blade": a, "wing": float(ease(2 * a - 1)), "plough": b, "brush_box": b, "brush": (place - begin) * 1.4 if b > 0 else 0.0}


# --------------------------------------------------------------------------------------------- the rail crane
@dataclass(frozen=True)
class Crane:
    up: float = 60.0                            # degrees the boom rises at most
    section: float = 5.6                        # metres each of the boom's two inner sections comes out
    leg: float = 78.0                           # degrees a supporting arm swings out
    foot: float = 1.02                          # metres its foot comes down

    def pose(self, name: str) -> dict:
        if name == "work":
            return {"turn": -62 / 360, "boom": .62, "boom_2": .55, "boom_3": .55, "leg": 1.0, "foot": 1.0, "rope": 6.5}
        return {"turn": 0.0, "boom": 0.0, "boom_2": 0.0, "boom_3": 0.0, "leg": 0.0, "foot": 0.0, "rope": .42}


CRANE = Crane()


def crane(u: float, to: dict) -> dict:
    """From travelling (0) to ``to`` (1; such as ``CRANE.pose("work")``): legs out, feet down, the boom up, the sections out, last the turn – so that nothing turns before it stands."""
    at = lambda a, b: float(ease((u - a) / (b - a)))                                                                    # noqa: E731
    k = {"leg": at(0, .20), "foot": at(.20, .35), "boom": at(.35, .60), "boom_2": at(.55, .80), "boom_3": at(.55, .80), "turn": at(.62, 1.0), "rope": at(.70, 1.0)}
    was = CRANE.pose("travel")
    return {n: was[n] + (to.get(n, was[n]) - was[n]) * k[n] for n in was}


# --------------------------------------------------------------------------------------------- the wagon that empties itself
@dataclass(frozen=True)
class Hopper:
    flap: float = 52.0                          # degrees a flap opens

    def pose(self, name: str) -> dict:
        return {"flap": 1.0 if name == "work" else 0.0}


HOPPER = Hopper()


def ballast(place: float, begin: float, end: float, which=(1, 2, 3, 4)) -> dict:
    """The flaps open within a metre and shut again; ``which`` of the four streams run."""
    a = between(place, begin, end, .8)
    return {f"flap_{i}": a if i in which else 0.0 for i in (1, 2, 3, 4)}


# --------------------------------------------------------------------------------------------- the grinder
@dataclass(frozen=True)
class Grinder:
    down: float = .16                           # metres its frames come down on the rails
    press: float = .035                         # … then the stones

    def pose(self, name: str) -> dict:
        return dict.fromkeys(("frames", "stones", "sparks"), 1.0 if name == "work" else 0.0)


GRINDER = Grinder()


def grinder(place: float, begin: float, end: float) -> dict:
    """First the frames come down, then the stones; sparks only while they press."""
    a, b = between(place, begin, end, 2.0), between(place, begin + 2.0, end - 2.0, .5)
    return {"frames": a, "stones": b, "sparks": float(b > .9)}


# --------------------------------------------------------------------------------------------- the overhead-line car
@dataclass(frozen=True)
class Wire:
    lift: float = 1.75                          # metres the platform rises
    aside: float = 38.0                         # degrees it swings to the side
    mast: float = 180.0                         # degrees the crane's mast turns
    arm: float = 74.0                           # … its lower arm rises
    fore: float = -152.0                        # … its upper arm folds out
    pan: float = 1.0                            # the measuring bow: share of its way up

    def pose(self, name: str) -> dict:
        return wire(1.0, {"platform": 1.0, "aside": .8, "mast": -.34, "arm": .78, "fore": .74, "pan": 1.0}) if name == "work" else wire(0.0, {})


WIRE = Wire()


def wire(u: float, to: dict) -> dict:
    """From the roof (0) to ``to`` (1): first up – platform, arms –, then aside, so that nothing swings through the railing. ``basket`` keeps level: it turns back what both arms turn."""
    at = lambda a, b: float(ease((u - a) / (b - a)))                                                                    # noqa: E731
    k = {"platform": at(0, .5), "aside": at(.5, 1.0), "arm": at(0, .5), "fore": at(.35, .85), "mast": at(.45, 1.0), "pan": at(0, .4)}
    out = {n: to.get(n, 0.0) * q for n, q in k.items()}
    out["basket"] = -(out["arm"] * WIRE.arm + out["fore"] * WIRE.fore) / 360.0
    return out


# --------------------------------------------------------------------------------------------- one share for each moving part
def shares(body: str, now: dict) -> dict:
    """What a move says, by the names of the parts that move in the shape ``body`` (``train_frame``'s body ids)."""
    if body == "tamper":
        return {"frame": now["frame"], "lift": now["lift"], "tines": now["tines"], **{f"{a}_{i}": now["squeeze"] for a in ("close", "shut") for i in (1, 2, 3)}}
    if body == "regulator":
        out = {k: now[k] for k in ("plough", "brush_box", "brush") if k in now}
        return {**out, **{f"{a}_{k}": now[a] for a in ("arm", "blade") for k in "lr"}, **{f"wing_{k}{i}": now["wing"] for k in "lr" for i in (1, 2)}}
    if body == "rail_crane":
        return {"turn": now["turn"], "boom": now["boom"], "boom_2": now["boom_2"], "boom_3": now["boom_3"], "hang": now["boom"], "hook": now["rope"] - CRANE.pose("travel")["rope"], **{f"{a}_{e}{k}": now[a] for a in ("leg", "foot") for e in "fr" for k in "lr"}}
    if body == "grinder":
        return {f"{a}_{i}": now[b] for a, b in (("grind", "frames"), ("stones", "stones")) for i in (1, 2)}
    if body == "wire_car":
        return {"lift": now["platform"], "rails": now["platform"], "platform": now["aside"], **{k: now[k] for k in ("mast", "arm", "fore", "basket")}, "pan_low": now["pan"], "pan_up": now["pan"], "pan_head": now["pan"]}
    return dict(now)
