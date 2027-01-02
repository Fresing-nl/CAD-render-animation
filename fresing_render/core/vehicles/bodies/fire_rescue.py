"""Rescue truck (task 0894d): lockers full of tools on both sides, large boxes on the roof, a light mast, a rack behind the rear shutter; a loader crane (the truck's own
choice "Crane") lifts what has fallen over.

Sizes, photographs and rules: ``tasks/0894/REF-special.md``; how it is drawn: ``_fire.py``. A rescue truck on two driven axles: 7.5 to 8 m long, 3.3 m high."""
from __future__ import annotations

from ..spec import Field, Option
from ..truck_frame import Body
from ._fire import ASKS, LOCKERS, SIGNS, W, YES, Fire, open_sides, plan, ready

O = Option
FRONT = .42                                                        # what stands between the cab and the lockers
LEFT = ("power", "tools", "drawers", "rescue")
RIGHT = ("wood", "road", "drawers", "rescue")


def shape(v):
    return plan(v, 0.0, front=FRONT, wide=1.12)


def make(v):
    b, g = Fire(v), shape(v)
    b.keep = ("SHUTTER", "FLAP", "WHEEL ARCH", "CORNER POST", "SIDE EDGE", "MARK", "MARK FILM", "HATCHED REAR", "REAR PANEL", "LADDER", "LADDER RUNG", "WINCH FRAME", "FRONT PIECE", "ROOF LOCKER", "ROOF LOCKER LID") if v.near else ()
    if b.close:
        b.subframe(.06, g.L - .20, mat="chassis")
    b.front_piece(g, FRONT)
    left, right = open_sides(v.shutters)
    how = (v.lift or 100) / 100
    for on, side, fill in ((left, 1, LEFT), (right, -1, RIGHT)):
        b.side(g, on, on and v.flaps == "down", v.shutter_look, fill, v.marks, v.scene == "yes", side, how=how)
    b.rear(g, v.back == "open", v.hatch, v.climb == "yes", False, v.blue == "yes", v.bar == "yes", how=how, mat="body" if v.shutter_look == "paint" else "slats")
    if v.steps == "yes":
        b.folded_steps(g, sides=(1,) if v.climb == "yes" else (1, -1), winch=True)
    b.fixed_markers(g)
    b.deck(g, rail=v.boxes == "none")
    if v.edge == "yes":
        b.blue_edge(g)
    d0, d1 = FRONT + .75, g.L - .75
    if v.boxes != "none":
        b.big_boxes(g, d0, d1, sides=(1, -1) if v.boxes == "two" else (1,), open_=v.lids == "open")
    if v.boxes != "two":
        b.flat_ladder(d0, d1 + .3, -.87 if v.boxes == "one" else -.45, g.T + .06, ends="red_hose")
    if v.mast != "none":
        b.mast(FRONT + .22, 0.0, g, 1.0 if v.mast == "up" else 0.0)
    return b.finish(g)


def high(v):
    return 2.10 + max(.09, .43 if v.boxes != "none" else 0, .29 if v.climb == "yes" else 0, .27 if v.boxes != "two" else 0)


def letters(v):
    g = shape(v)
    return [["side", -(g.L - .25), -(g.D + .10), g.head + .085, g.T - .035, W - .012]]


def check(v, lay):
    if v.flaps == "down" and v.shutters == "shut":
        return (("The footboards fold down where the shutters are open", ("body_flaps", "body_shutters")),)
    if v.lids == "open" and v.boxes == "none":
        return (("Without boxes on the roof there are no lids to open", ("body_lids", "body_boxes")),)
    if lay is not None and v.wheels:
        g = shape(v)
        if g.end - g.wheel[1] < .40:
            return ((f"Behind the rear wheels {max(0, g.end - g.wheel[1]):.2f} m are left: no room for the rear lockers", ("body_length", "wheelbase", "overhang", "axles")),)
    return ()


READY = (
    ready("german", "German: day-glow red, white below", "fire_line", "RAL 3024", "RAL 9010", name="FEUERWEHR", marks="line", hatch="yellow"),
    ready("german_red", "German: red with a yellow line", "fire_line", "RAL 3000", "RAL 1026", low="", works="RAL 3000", name="FEUERWEHR", marks="line", hatch="yellow"),
    ready("dutch", "Dutch: red with blue and white stripes", "fire_slant", "RAL 3000", "RAL 9010", works="RAL 3000", low="", name="BRANDWEER", marks="slant", hatch="blue"),
    ready("british", "British: red with yellow squares", "rescue", "RAL 3020", "RAL 1026", works="RAL 3020", low="", name="RESCUE", marks="squares", hatch="yellow"),
    ready("blue", "Blue and white: disaster relief", "broad", "RAL 5002", "RAL 9010", works="RAL 5002", low="", name="RESCUE", marks="none", hatch="white"),
    ready("plain", "All red, no marks", "one", "RAL 3000", works="RAL 3000", low="", marks="none", hatch="none"),
)
MODULE = Body("fire_rescue", "Rescue truck", make, weight=0, version=2, length=(4.2, 6.8, .05, 5.0), high=high, needs=(("-4_axles", "A truck of the fire service stands on two or three axles"),), gives=("low_tail", "emergency"), least=lambda v: 2.5,
              fields=(*LOCKERS, Field("boxes", "Boxes on the roof", (O("two", "On both sides", 5), O("one", "On the left, a ladder beside", 3), O("none", "None, two ladders", 2))),
                      Field("lids", "Their lids", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("mast", "Light mast", (O("low", "Folded down", 6), O("up", "Up, lit", 0), O("none", "None", 3))),
                      Field("climb", "Ladder at the rear", YES), Field("steps", "Folding steps, winch and shackle at the rear", YES), Field("edge", "Blue lamps along the roof", (O("no", "No", 5), O("yes", "Yes", 4))), *SIGNS),
              usual={"left": (), "right": (), "roof": ("blue_bar",), "front": ("blue_grille",)}, check=check, mass=lambda v: 3.6 + .40 * v.bed, asks=(*ASKS, "bed"), letters=letters, ready=READY,
              beside=lambda v: ((0.0, 99.0),), standing=lambda v: v.mast == "up", painted={"second": "Marks on the shutters", "works": "Frames and wheel arches"})
