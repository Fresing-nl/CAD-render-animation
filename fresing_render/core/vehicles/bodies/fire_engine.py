"""Fire engine (task 0894d): a crew cabin, lockers with shutters on both sides, flaps below them that fold down as footboards, the pump behind the rear shutter,
roof with its ladder, monitor and light mast, trolleys with hose at the rear.

Sizes, photographs and rules: ``tasks/0894/REF-special.md``; how it is drawn: ``_fire.py``. A pumper of a town with a crew of nine: 8.6 m long, wheelbase about
4.2 m, 3.3 m high over the body."""
from __future__ import annotations

from ..spec import Field, Number, Option
from ..paint import Ready
from ..truck_frame import Body
from ._fire import ASKS, CREW, W, Fire, open_sides, plan

LEFT = ("rescue", "tools", "power", "drawers")
RIGHT = ("air", "drawers", "hoses", "water")


def shape(v):
    return plan(v, CREW if v.crew == "yes" else 0.0, front=CREW if v.crew == "yes" else .10)


def make(v):
    b, g = Fire(v), shape(v)
    b.keep = ("SHUTTER", "FLAP", "WHEEL ARCH", "CORNER POST", "CREW DOOR", "SIDE EDGE", "SLANTING STRIPES", "MARK", "HATCHED REAR", "REAR PANEL", "TROLLEY WHEEL", "TROLLEY TYRE") if v.near else ()
    b.subframe(.06, g.L - .20, mat="chassis")
    if g.C:
        b.crew(g, v.crew_door == "open", seats=4)
    left, right = open_sides(v.shutters)
    for on, side, fill in ((left, 1, LEFT), (right, -1, RIGHT)):
        b.side(g, on, on and v.flaps == "down", v.shutter_look, fill, v.marks, v.scene == "yes", side, how=(v.lift or 100) / 100)
    b.rear(g, v.back == "open", v.hatch, v.climb == "yes", v.pump == "rear", v.blue == "yes", v.bar == "yes", how=(v.lift or 100) / 100, mat="body" if v.shutter_look == "paint" else "slats")
    b.fixed_markers(g)
    b.deck(g)
    on_roof(b, v, g)
    if v.trolleys != "none":
        b.trolleys(g, 2 if v.trolleys == "two" else 1)
    return b.finish(g)


def on_roof(b, v, g):
    z, d0, d1 = g.T, g.D + .35, g.L - .45
    if v.ladder == "yes":
        b.flat_ladder(d0 - .3, d1 + .25, .72, z + .07, ends="red_hose")
    if v.suction == "yes":
        b.suction(d1 - min(2.5, d1 - d0 - .2), d1, -.80, z)
    if v.box == "yes":
        b.roof_box(d1 - 1.55, d1 - .15, .10, z - .02, .56, .30)
    if v.monitor == "yes":
        b.monitor(d0 + .95, -.12, z - .02, v.monitor_turn or 0.0, v.monitor_up or 0.0)
    if v.mast != "none":
        b.mast(d0 + .02, -.20, g, 1.0 if v.mast == "up" else 0.0)


def high(v):
    return 2.10 + max(.09, .29 if v.climb == "yes" else 0, .24 if v.ladder == "yes" else 0, .29 if v.box == "yes" else 0, .19 if v.mast == "low" else 0,
                      .36 + .78 * _sin(v.monitor_up) if v.monitor == "yes" else 0)


def _sin(a):
    import math
    return max(0.0, math.sin(math.radians(a or 0.0)))


def letters(v):
    g = shape(v)
    return [["side", -(g.L - .25), -(g.D + .10), g.head + .085, g.T - .035, W - .012]]


def check(v, lay):
    if v.crew_door == "open" and v.crew == "no":
        return (("Without a crew cabin there is no door to open", ("body_crew_door", "body_crew")),)
    if v.flaps == "down" and v.shutters == "shut":
        return (("The footboards fold down where the shutters are open", ("body_flaps", "body_shutters")),)
    if lay is not None and v.wheels:
        g = shape(v)
        if g.end - g.wheel[1] < .40:
            return ((f"Behind the rear wheels {max(0, g.end - g.wheel[1]):.2f} m are left: no room for the rear lockers and the pump", ("body_length", "wheelbase", "overhang")),)
    return ()


def ready(key, label, scheme, c1, c2="RAL 9010", works="RAL 9010", second=None, low="RAL 9010", wheels="RAL 9005", name="", **choose):
    """A ready paint of a fire truck: ground, mark, frames and wheel arches, the cab's lower part."""
    p = {"scheme": scheme, "c1": c1, "works": works, "second": second or c2, "wheels": wheels}
    if scheme in ("fire_line", "rescue", "cab", "line", "broad"):
        p["c2"] = c2
    if low:
        p["low"] = low
    if name:
        p["name"] = name
    return Ready(key, label, p, choose)


READY = (
    ready("german", "German: red, white frames, a yellow line", "fire_line", "RAL 3000", "RAL 1003", name="FEUERWEHR", marks="line", hatch="yellow"),
    ready("german_day", "German: day-glow red, a white line", "fire_line", "RAL 3024", "RAL 9010", works="RAL 3024", low="", name="FEUERWEHR", marks="line", hatch="white"),
    ready("dutch", "Dutch: red with blue and white stripes", "fire_slant", "RAL 3000", "RAL 9010", works="RAL 3000", low="", name="BRANDWEER", marks="slant", hatch="blue"),
    ready("british", "British: red with yellow squares", "rescue", "RAL 3020", "RAL 1026", works="RAL 3020", low="", name="FIRE", marks="squares", hatch="yellow"),
    ready("red_white", "Red below, white above", "broad", "RAL 3000", "RAL 9010", low="", marks="none", hatch="white"),
    ready("yellow", "Yellow with red squares", "rescue", "RAL 1026", "RAL 3020", works="RAL 1026", low="", name="RESCUE", marks="squares", hatch="yellow"),
    ready("plain", "All red, no marks", "one", "RAL 3000", works="RAL 3000", low="", marks="none", hatch="none"),
)
O = Option
YES = (O("yes", "Yes", 6), O("no", "No", 3))
# choices every body with shutters has
LOCKERS = (Field("shutters", "Shutters", (O("shut", "Shut", 9), O("left", "Open on the left", 0), O("right", "Open on the right", 0), O("open", "Open on both sides", 0))),
           Number("lift", "How far they are open", 10, 100, 5, "%", True),
           Field("flaps", "Footboards", (O("up", "Folded up", 9), O("down", "Folded down", 0))),
           Field("back", "Rear shutter", (O("shut", "Shut", 9), O("open", "Open", 0))),
           Field("shutter_look", "Shutters' look", (O("alu", "Aluminium", 7), O("paint", "In the body's colour", 3))))
SIGNS = (Field("marks", "Marks on the shutters", (O("line", "A bright line", 4), O("slant", "Slanting blue and white stripes", 2), O("squares", "Squares", 2), O("none", "None", 2))),
         Field("hatch", "Hatched rear", (O("yellow", "Yellow and red", 6), O("white", "White and red", 3), O("blue", "Blue and white", 2), O("none", "None", 1))),
         Field("blue", "Blue lights at the rear", YES), Field("bar", "Amber warning bar at the rear", YES), Field("scene", "Lamps along the sides", YES))
USUAL = {"left": (), "right": (), "roof": ("blue_bar",), "front": ("blue_grille",)}

MODULE = Body("fire_engine", "Fire engine with pump", make, weight=0, length=(4.6, 7.0, .05, 5.45), high=high, gives=("closed", "low_tail", "emergency"), least=lambda v: 3.5,
              fields=(*LOCKERS,
                      Field("crew", "Crew cabin", (O("yes", "Yes, for seven more", 8), O("no", "None", 2))),
                      Field("crew_door", "Its door", (O("shut", "Shut", 9), O("open", "Open on the left", 0))),
                      Field("pump", "Behind the rear shutter", (O("rear", "The pump", 8), O("rack", "A rack with tools", 2))),
                      Field("monitor", "Water cannon on the roof", YES), Number("monitor_turn", "It is turned", -180, 180, 5, "°", True), Number("monitor_up", "It is raised", -15, 75, 5, "°", True),
                      Field("mast", "Light mast", (O("low", "Folded down", 6), O("up", "Up, lit", 0), O("none", "None", 3))),
                      Field("ladder", "Ladder on the roof", YES), Field("suction", "Suction hoses on the roof", YES), Field("box", "Box on the roof", YES),
                      Field("climb", "Ladder at the rear", YES),
                      Field("trolleys", "Hose trolleys at the rear", (O("two", "Two", 5), O("one", "One", 3), O("none", "None", 4))),
                      *SIGNS),
              usual=USUAL, check=check, mass=lambda v: 3.4 + .35 * v.bed, asks=(*ASKS, "bed"), letters=letters, ready=READY, beside=lambda v: ((0.0, 99.0),),
              reach=lambda v: .95 if v.trolleys != "none" else 0.0, standing=lambda v: v.mast == "up", painted={"second": "Marks on the shutters", "works": "Frames and wheel arches"})
