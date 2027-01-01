"""What drives a truck, and which engine belongs in which (task 0896a; no Blender). ``tasks/0896/DRIVE-API.md``.

Modules in ``drivelines/``: ``Engine`` (or what stands in its place on an electric truck), ``Gearbox`` (or the motor), coolers, propeller shafts.
``Drive(layout)`` works them out for a truck: ``engine``, ``gearbox``, ``pieces()``; what does not go together it says in a sentence.

**The rule** (``Drive.usual``), when nothing is chosen: batteries on the frame -> a motor in the frame, hydrogen bottles -> a fuel cell, gas
bottles -> the engine on gas. Else by the truck: small tyres 5 l; two axles without a fifth wheel 9 l, three 11 l; four axles and more 13 l; a tractor 13 l;
with a permit for wide or long loads the V8, where the cab has room for it, or the largest that fits; a cab says its own with ``usual={"motor": id}`` (the old bonnet: the older engine).
Of the gearboxes the first of the engine's list; on 28 t and more the one with a retarder; small bodies in town the automatic.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .modular import Module, Piece, small, values
from .spec import Field, Option

AT, TILT = (-.62, 0.0, -.235), 3.0      # the joint of engine and gearbox from the first axle and the frame's upper edge (under a short cab further
                                        # forward: ``Drive.joint``); the driveline leans this much
RAIL = .417                             # half the clear width between the rails
BOXED = .195                            # what a transfer box adds behind the gearbox (``drivelines/gears.transfer``)
LOWEST = -.32                           # a cooler reaches down to here: the front cross member runs below it


@dataclass(frozen=True)
class Engine(Module):
    """``sort``: diesel, gas, electric, fuel_cell. ``top``, ``deep`` = metres above and below the crankshaft, ``long`` its block, ``half`` half its
    width. ``boxes`` = the gearboxes that fit, the usual one first; ``unit`` = the motor that belongs to it instead; ``tyre`` = the smallest tyre radius
    of a truck it goes into."""
    sort: str = "diesel"
    top: float = .6
    deep: float = .35
    long: float = 1.2
    half: float = .22
    fan_r: float = 0.0
    boxes: tuple = ()
    unit: str = ""
    tyre: float = 0.0
    up: float = 0.0                     # it stands this much higher between the rails than the others: a V8's banks
    role = "engine"


@dataclass(frozen=True)
class Gearbox(Module):
    """``length`` = from the engine to the flange the shaft is bolted to."""
    length: float = .84
    electric: bool = False
    low: float = 0.0                    # how far its flange lies below the engine's crankshaft
    role = "gearbox"


@dataclass(frozen=True)
class Support(Module):
    """What a driveline by itself stands on; ``height`` = its lowest point above the floor."""
    height: float = .2
    role = "support"


# ------------------------------------------------------------------ what the engine's pipes and eyes are
_PORTS = {}


def ports(engine: Module, low_elbow=False) -> tuple:
    """((name, x, y, z), …) of an engine or a gearbox in its own coordinates, upright: charge_in, charge_out, water_in, water_out, air, exhaust, fan,
    foot_1 …, eye_1 …"""
    # Modules include mutable motion metadata. Keep the instance alongside its
    # measurement so a replacement on the shelf cannot reuse stale ports.
    key = engine.role, engine.id, engine.version, low_elbow
    if key in _PORTS and _PORTS[key][0] is engine:
        return _PORTS[key][1]
    from . import kit
    with kit.at_level("near"):
        engine.make(values(engine, {}, {"colour": "grey", "condition": "clean", "rail": RAIL, "lever": True, "low_elbow": low_elbow}).at("near", False))
    measured = tuple((k, *(round(float(q), 4) for q in p)) for k, p in sorted(getattr(engine.make, "ports", {}).items()))
    _PORTS[key] = engine, measured
    return measured


def pipes(ps: tuple) -> tuple:
    """What the coolers ask of them: where the pipes end, and the fan."""
    return tuple(q for q in ps if not q[0].startswith(("foot", "eye")))


def leaned(ps: tuple) -> tuple:
    """The same on a truck, where the engine leans."""
    c, s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    return tuple((k, round(x * c - z * s, 4), y, round(x * s + z * c, 4)) for k, x, y, z in ps)


# ------------------------------------------------------------------ the choices
COLOURS = Field("engine_colour", "Engine's colour", (Option("grey", "Grey green", 1), Option("blue", "Blue", 0), Option("green", "Green", 0), Option("bare", "Bare aluminium", 0)), True, "Drive")
STATES = Field("engine_state", "Engine", (Option("clean", "Clean", 1), Option("used", "Used", 0), Option("oily", "Oily", 0)), True, "Condition")
SEEN = Field("engine_seen", "Under the cab", (Option("outside", "What shows from outside", 1), Option("whole", "The whole engine, for a tilted cab", 0)), True, "Condition")
TAKE_OFF = Field("take_off", "Power take-off", (Option("auto", "When the body or a crane needs it", 1), Option("none", "None", 0), Option("pump", "With a pump", 0)), True, "Drive")


def fields(shelf) -> tuple:
    """(the choices of the group "Drive", those of "Condition")."""
    usual = Option("auto", "As usual for this truck", 1)
    return ((Field("engine", "Engine", (usual, *(Option(m.id, m.label, 0) for m in _in_order(shelf, "engine"))), True, "Drive"),
             Field("gearbox", "Gearbox", (usual, *(Option(m.id, m.label, 0) for m in _in_order(shelf, "gearbox") if not m.electric)), True, "Drive"), TAKE_OFF, COLOURS), (SEEN, STATES))


def _in_order(shelf, role) -> list:
    return list(shelf.all.get(role, {}).values())


# ------------------------------------------------------------------ worked out
class Drive:
    def __init__(self, lay, shelf):
        self.lay, self.shelf = lay, shelf
        # Raise the whole power unit together over the first differential.
        # The second front of an 8x6 is already behind the sump.
        self.rise = .075 if lay.axles.pulls[0] else 0.
        said, box = lay.one("engine"), lay.one("gearbox")
        E = lambda i: shelf.get("engine", i)                                                           # noqa: E731
        standard = E(self.usual())
        self.engine = E(said) or standard
        e = self.engine
        if E(said) is not None:
            self.check(e)
        wants = "axles" if lay.axles.front_driven else ""
        if e.unit:
            self.gearbox = shelf.get("gearbox", e.unit)
            if box not in ("", "auto"):
                lay.clash("An electric drive has its own gears", "gearbox", "engine")
            if wants:
                lay.clash("There is no electric drive for a driven front axle", "engine", "axles", "left", "right", "behind")
        else:
            self.gearbox = shelf.get("gearbox", box) or shelf.get("gearbox", self.usual_box(e))
            if self.gearbox.id not in e.boxes:
                lay.clash(f"{self.gearbox.label}: not behind this engine ({small(e.label)})", "gearbox", "engine")
        said = lay.one("take_off")
        self.pump = said == "pump" or said == "auto" and not e.unit and bool({"tips", "pump"} & lay.tags or lay.crane)
        if self.pump and e.unit:
            lay.clash("An electric truck drives its pumps with motors of their own", "take_off", "engine")
        self.transfer = bool(wants) and not e.unit
        # A second driven front needs a separate transfer behind that axle.
        self.remote = self.transfer and any(lay.axles.pulls[1:])
        self.more = 0.0 if e is standard or e.unit == "axle_motors" else e.tonnes(None) - standard.tonnes(None)

    # ---- the rule
    def fits(self, e) -> str:
        """Why this engine does not go under this cab, "" = it does."""
        lay = self.lay
        if e.tyre > lay.tyre[0]:
            return f"{e.label}: too large for a truck on {lay.one('tyre')} tyres"
        have, need = lay.cab.engine_room, e.top + self.height(e) + .035
        if need > have + 1e-6 and lay.one("engine_seen") != "whole":
            return f"{e.label}: it stands {need:.2f} m above the frame, under this cab there are {have:.2f} m"
        return ""

    def usual(self) -> str:
        lay = self.lay
        t, n = lay.tags, lay.axles.count
        if "hydrogen" in t:
            return "fuel_cell"
        if "traction" in t:
            return "electric"
        if "gas" in t and self.shelf.get("engine", "gas_13") and not self.fits(self.shelf.get("engine", "gas_13")):
            return "gas_13"
        own = lay.cab.usual.get("motor")
        if own:
            return own
        want = "v8_16" if lay.one("permit") == "yes" else "six_13" if lay.tractor or n >= 4 else "six_11" if n == 3 else "six_9"
        if lay.tyre[0] < .42:
            want = "four_5"
        row = ("v8_16", "six_16", "six_13", "six_11", "six_9", "four_5")
        return next((i for i in row[row.index(want):] if not self.fits(self.shelf.get("engine", i))), "four_5")

    def usual_box(self, e) -> str:
        lay = self.lay
        if lay.axles.rated >= 28 and "auto_12_retarder" in e.boxes:
            return "auto_12_retarder"
        return e.boxes[0]

    def check(self, e) -> None:
        """What was chosen by hand."""
        t, on = self.lay.tags, ("left", "right", "behind")
        has = "fuel_cell" if "hydrogen" in t else "electric" if "traction" in t else ""
        if e.sort in ("diesel", "gas") and has:
            self.lay.clash(f"{e.label}: this truck drives with {'hydrogen' if has == 'fuel_cell' else 'batteries'}", "engine", *on)
        elif e.sort == "electric" and has != "electric":
            self.lay.clash("An electric motor needs traction batteries on the frame", "engine", *on)
        elif e.sort == "fuel_cell" and has != "fuel_cell":
            self.lay.clash("A fuel cell needs hydrogen bottles", "engine", *on)
        elif e.sort == "gas" and "gas" not in t:
            self.lay.clash("An engine on gas needs gas bottles on the frame", "engine", *on)
        elif e.sort == "diesel" and "gas" in t:
            self.lay.clash(f"{e.label}: this truck carries gas bottles", "engine", *on)
        why = self.fits(e)
        if why:
            self.lay.clash(why, "engine", "tyre", "cab")

    # ---- where it all stands, in the frame's coordinates
    def height(self, engine) -> float:
        """Crankshaft at the gearbox joint, relative to the frame top."""
        return AT[2] + engine.up + self.rise

    def joint(self) -> float:
        """x of the joint: the engine's housing stands higher than the frame, so it ends before the cab does."""
        return round(max(AT[0], self.lay.seam.back + .04), 4)

    def flange(self) -> tuple:
        """(x, z) where the propeller shaft begins."""
        L = self.gearbox.length + (BOXED if self.transfer and not self.remote else 0.0)
        a = math.radians(TILT if not self.engine.unit else 0.0)
        return round(self.joint() - L * math.cos(a), 4), round(self.height(self.engine) - L * math.sin(a) - self.gearbox.low, 4)

    def run(self) -> tuple:
        """Where the exhaust goes on to: the upright one behind the cab, the box that is the first thing on the right; () = nothing there."""
        end = next((q[1:] for q in leaned(ports(self.engine)) if q[0] == "exhaust"), None)
        right = sorted((p for p in self.lay.puts if p.field == "right"), key=lambda p: -p.at[0])
        up = next((p for p in self.lay.puts if p.thing.id == "stack"), None)
        if end is None:
            return ()
        if up is not None:
            to = (up.at[0] - .147, -.535, -.171)
        elif right and right[0].thing.id == "silencer":
            to = (right[0].at[0] - .005, -.655, -.222)
        else:
            return ()
        return tuple(round(float(q), 4) for q in (self.joint() + end[0], end[1], self.height(self.engine) + end[2], *to))

    def pieces(self, full=False) -> list:
        lay, e, g, z = self.lay, self.engine, self.gearbox, self.lay.frame_z
        own = {"colour": lay.one("engine_colour"), "condition": lay.one("engine_state"), "rail": RAIL, "lever": False, "open": False, "under": not full and lay.one("engine_seen") != "whole", "tilt": 0.0 if e.unit else TILT}
        stepped = full and lay.room.kind in ("town", "site", "long_square")
        if stepped:
            own["low_elbow"] = True
        at = (self.joint(), 0.0, round(z + self.height(e), 4))
        out = [Piece(e, values(e, {}, {**own, "transfer": bool(lay.axles.pulls[0])}), at, kind="engine_below" if own["under"] else "engine")]
        # An electric axle draws its own motors on the beam. The electronics
        # and radiator still belong to the frame, as on a central drive.
        if g.id != "axle_motors":
            driven = [(x, lay.wheel_z(k)) for k, (x, _s, d, _t, _l) in enumerate(lay.xs) if d and k >= len(lay.axles.front)]
            out.append(Piece(g, values(g, {}, {**own, "pump": self.pump, "transfer": self.transfer and not self.remote}), at, kind="gearbox"))
            front = ()
            if self.transfer:
                from .drivelines import gears, shafts
                c, s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
                x, u = -g.length + .040, -gears.DROP
                source = (at[0] + x * c - u * s, gears.ASIDE, at[2] - z + x * s + u * c)
                front = (source, tuple((x, round(lay.wheel_z(k) - z, 4)) for k, (x, pull) in enumerate(zip(lay.axles.front, lay.axles.pulls)) if pull))
            m = self.shelf.get("shape", "shafts")
            out.append(Piece(m, values(m, {}, {"shafts_from": self.flange(), "shafts_to": tuple((x, round(wz - z, 4)) for x, wz in driven), "shaft_front": front, "condition": own["condition"]}), (0.0, 0.0, z), kind="shafts"))
        run = self.run()
        if run:
            m = self.shelf.get("shape", "exhaust")
            out.append(Piece(m, values(m, {}, {"run": run, "condition": own["condition"]}), (0.0, 0.0, z), kind="exhaust"))
        if e.fan_r:
            m = self.shelf.get("shape", "cooling")
            top = min(lay.cab.engine_room - .03, 2 * e.fan_r + .10 + LOWEST) if own["under"] else 2 * e.fan_r + .12 + LOWEST
            if not full and lay.cab.id == "site":
                # The closed site cab has a low, solid hatch above the grille.
                # Keep the second bank below its lower return.
                top = min(top, .185)
            if full and lay.room.dash > 0:
                # Cab over engine. Above the radiator allow for the header tank
                # with its cap (193 mm), the tunnel lid (36 mm) and 11 mm play.
                top = min(top, lay.drop + lay.room.tunnel_top - z - .240)
            out.append(Piece(m, values(m, {}, {**own, "ports": pipes(ports(e)) if e.unit else leaned(pipes(ports(e, stepped))), "fan_r": e.fan_r, "cooler_w": .68, "cooler_x": round(.93 - at[0], 4), "cooler_z": (round(LOWEST - self.height(e), 4), round(top - self.height(e), 4))}), at, kind="cooling_below" if own["under"] else "cooling"))
        return out
