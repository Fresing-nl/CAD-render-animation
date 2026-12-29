"""Tank engine for rough ground (task 0894d): much water and few people – the tank stands between the lockers, a large water cannon on the roof, the pump at the rear.

Sizes, photographs and rules: ``tasks/0894/REF-special.md``; how it is drawn: ``_fire.py``. On two driven axles with single tyres: 7.9 m long, wheelbase 4.2 m, 3.3 m high,
4,000 to 6,000 l of water."""
from __future__ import annotations

from ..spec import Field, Number, Option
from ..truck_frame import Body
from ._fire import ASKS, LOCKERS, SIGNS, W, YES, Fire, math, np, open_sides, plan, ready

O = Option
FRONT = .50
LEFT = ("hoses", "power", "tools", "water")
RIGHT = ("air", "water", "road", "hoses")
WATER = {"w4": 4.0, "w5": 5.0, "w6": 6.0}


def shape(v):
    return plan(v, 0.0, front=FRONT, wide=1.36)


def make(v):
    b, g = Fire(v), shape(v)
    b.keep = ("SHUTTER", "FLAP", "WHEEL ARCH", "CORNER POST", "SIDE EDGE", "MARK", "MARK FILM", "HATCHED REAR", "REAR PANEL", "LADDER", "LADDER RUNG", "FRONT PIECE", "MONITOR BARREL", "MONITOR PIPE") if v.near else ()
    if b.close:
        b.subframe(.06, g.L - .20, mat="chassis")
    b.front_piece(g, FRONT)
    left, right = open_sides(v.shutters)
    how = (v.lift or 100) / 100
    for on, side, fill in ((left, 1, LEFT), (right, -1, RIGHT)):
        b.side(g, on, on and v.flaps == "down", v.shutter_look, fill, v.marks, v.scene == "yes", side, how=how)
    b.rear(g, v.back == "open", v.hatch, v.climb == "yes", True, v.blue == "yes", v.bar == "yes", how=how, mat="body" if v.shutter_look == "paint" else "slats")
    if v.steps == "yes":
        b.folded_steps(g, sides=(1,) if v.climb == "yes" else (1, -1))
    if v.bumper == "yes":
        b.bumper_monitor(v, v.bumper_turn or 0.0, v.bumper_up or 0.0)
    b.fixed_markers(g)
    b.deck(g)
    z, d0, d1 = g.T - .02, FRONT + .35, g.L - .45
    # the tank's hatches in the roof, the gauge of what is in it beside the rear shutter
    for k, d in enumerate((d0 + 1.75, d0 + 2.35)[:2 if d1 - d0 > 3.0 else 1]):
        b.lathe("TANK HATCH", "alu", [(0, 0), (.24, 0), (.24, .045), (.20, .075), (0, .085)], (d, 0, z), "z", 24)
        if b.near:
            b.box("HATCH HINGE", "steel", (d + .20, d + .29), (-.07, .07), (z, z + .055), .006)
            for t in (100, 180, 260) if b.close else ():
                c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
                b.pipe("HATCH CLAMP", "steel", [(d + .27 * c, .27 * s, z), (d + .27 * c, .27 * s, z + .075), (d + .18 * c, .18 * s, z + .078)], .011, 6)
            b.pipe("HATCH GRIP", "steel", [(d - .09, 0, z + .08), (d - .07, 0, z + .13), (d + .07, 0, z + .13), (d + .09, 0, z + .08)], .010, 6, bend=.02)
    if v.gauge == "yes" and b.near:
        for s in (1, -1):
            d = g.D - .10
            b.box("WATER GAUGE", "black", (d - .035, d + .035), tuple(sorted((s * (W - .008), s * (W + .010)))), (1.22, 1.62), .008)
            for i in range(5):
                b.box("WATER GAUGE", "mark_blue" if i else "red_hose", (d - .018, d + .018), tuple(sorted((s * (W + .008), s * (W + .014)))), (1.25 + .072 * i, 1.30 + .072 * i), .003)
    if v.ladder == "yes":
        b.flat_ladder(d0 + .4, d1 + .2, .76, z + .09, ends="red_hose")
    if v.suction == "yes":
        b.suction(d1 - min(2.5, d1 - d0 - .5), d1, -.80, g.T)
    if v.monitor == "yes":
        b.box("MONITOR BASE PLATE", "alu", (d0 + .32, d0 + .98), (-.33, .33), (z, z + .05), .006)
        if b.near:                                                                             # its water comes up beside it
            b.pipe("CANNON PIPE", "red_hose", [(d0 + 1.12, .0, z - .02), (d0 + 1.12, .0, z + .11), (d0 + .78, 0.0, z + .11)], .055, 10, bend=.07)
        b.monitor(d0 + .65, 0.0, z + .05, v.monitor_turn or 0.0, v.monitor_up or 0.0, size=1.25)
    if v.mast != "none":
        b.mast(d0 + .02, -.55, g, 1.0 if v.mast == "up" else 0.0)
    return b.finish(g)


def high(v):
    return 2.10 + max(.29 if v.climb == "yes" else 0, .25 if v.ladder == "yes" else 0, .19 if v.mast == "low" else 0, .09, .50 + .97 * max(0.0, math.sin(math.radians(v.monitor_up or 0))) if v.monitor == "yes" else 0)


def letters(v):
    g = shape(v)
    return [["side", -(g.L - .25), -(g.D + .10), g.head + .085, g.T - .035, W - .012]]


def check(v, lay):
    if v.flaps == "down" and v.shutters == "shut":
        return (("The footboards fold down where the shutters are open", ("body_flaps", "body_shutters")),)
    if WATER.get(v.water, 4.0) > 1.05 * v.bed:
        return ((f"{WATER[v.water] * 1000:,.0f} l need a body of {WATER[v.water] / 1.05:.2f} m or longer", ("body_water", "body_length")),) if v.bed else ()
    if v.bumper == "yes" and lay is not None and any(p.thing.id in ("bull_bar", "plough", "crash_cushion") for p in getattr(lay, "puts", ())):
        return (("The water cannon stands on the bumper: no bull bar or plough there", ("body_bumper", "front")),)
    if lay is not None and v.wheels:
        g = shape(v)
        if g.end - g.wheel[1] < .40:
            return ((f"Behind the rear wheels {max(0, g.end - g.wheel[1]):.2f} m are left: no room for the rear lockers and the pump", ("body_length", "wheelbase", "overhang", "axles")),)
    return ()


READY = (
    ready("german", "German: red, white frames, a yellow line", "fire_line", "RAL 3000", "RAL 1003", name="FEUERWEHR", marks="line", hatch="yellow"),
    ready("german_day", "German: day-glow red, a white line", "fire_line", "RAL 3024", "RAL 9010", works="RAL 3024", low="", name="FEUERWEHR", marks="line", hatch="white"),
    ready("dutch", "Dutch: red with blue and white stripes", "fire_slant", "RAL 3000", "RAL 9010", works="RAL 3000", low="", name="BRANDWEER", marks="slant", hatch="blue"),
    ready("british", "British: red with yellow squares", "rescue", "RAL 3020", "RAL 1026", works="RAL 3020", low="", name="FIRE", marks="squares", hatch="yellow"),
    ready("forest", "Yellow, for forest fires", "fire_line", "RAL 1026", "RAL 3000", works="RAL 1026", low="", name="FIRE", marks="line", hatch="yellow"),
    ready("plain", "All red, no marks", "one", "RAL 3000", works="RAL 3000", low="", marks="none", hatch="none"),
)
MODULE = Body("fire_tank", "Tank engine for rough ground", make, weight=0, length=(4.4, 6.9, .05, 5.5), high=high, needs=(("-4_axles", "A truck of the fire service stands on two or three axles"),), gives=("closed", "low_tail", "emergency"), least=lambda v: WATER.get(v.water, 4.0) + .6,
              fields=(Field("water", "Water", (O("w4", "4,000 l", 5), O("w5", "5,000 l", 4), O("w6", "6,000 l", 3))), *LOCKERS,
                      Field("monitor", "Water cannon on the roof", YES), Number("monitor_turn", "It is turned", -180, 180, 5, "°", True), Number("monitor_up", "It is raised", -15, 75, 5, "°", True),
                      Field("gauge", "Water gauge at the front", YES), Field("ladder", "Ladder on the roof", YES), Field("suction", "Suction hoses on the roof", YES),
                      Field("mast", "Light mast", (O("none", "None", 5), O("low", "Folded down", 4), O("up", "Up, lit", 0))), Field("climb", "Ladder at the rear", YES), Field("steps", "Folding steps and shackles at the rear", YES),
                      Field("bumper", "Small water cannon on the bumper", (O("no", "No", 5), O("yes", "Yes", 4))), Number("bumper_turn", "It is turned", -50, 50, 5, "°", True), Number("bumper_up", "It is raised", -10, 60, 5, "°", True), *SIGNS),
              usual={"left": (), "right": (), "roof": ("blue_beacons",), "front": ("blue_grille",)}, check=check, mass=lambda v: 3.0 + .30 * v.bed, asks=(*ASKS, "bed", "nose"), letters=letters, ready=READY,
              ahead=lambda v: (v.nose or 2.1) + .62 if v.bumper == "yes" else 0.0, beside=lambda v: ((0.0, 99.0),), standing=lambda v: v.mast == "up" or (v.monitor == "yes" and (v.monitor_up or 0) > 0), painted={"second": "Marks on the shutters", "works": "Frames and wheel arches"})
