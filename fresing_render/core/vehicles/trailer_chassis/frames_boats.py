"""Frames that carry a boat by its keel (task 0884h): two beams beside it, open between them, wheels on arms of their own, so that the hull hangs low.

``boat_low`` for motor boats, ``boat_well`` with a deep well for a fin, both also pulled out; ``boat_slip`` goes into the water with a tractor; ``boat_yard`` = a U
that is open at the rear: it sinks, drives under a boat, lifts it. The boat's keel stands on ``floor``; how high that is follows from the hull (``boat_fit.rests``).
"""
from __future__ import annotations

import math

import numpy as np

from .. import boat_fit
from ..spec import Field, Option
from ..trailer_frame import Axle, Chassis, Coupling, Deck, Front, Lay
from ._kit import SIDE, Bench, Door, opened, plate
from .couplings import _eye

SMALL = ("445/45R19.5", "385/55R22.5")
DOWN = .34                               # how far the yard trailer sinks
ARM = .62                                # its wheel arms, pivot to hub …
TURN = math.asin(DOWN / 2 / ARM)         # … as far below level as above it
_PAINT = Field("skin", "Finish of the frame", (Option("painted", "Painted", 2), Option("galv", "Hot-dip galvanised", 1)))
_TUBE = Field("tubes", "How often it pulls out", (Option("1", "Once", 1),))


def lay_semi(q):
    rear, n = q.whole - q.ahead + q.pull, q.neck
    split = (round(n + min(2.4, .3 * (q.whole - q.ahead - n)), 3),)
    return Lay((Deck(n, rear, q.F.beams, "bogie"),), rear, q.group(rear), ((n + .15, rear - .50),), split=split if q.F.pull else (), seat=(round(n + .06, 4), round(rear - .10, 4)))


def lay_bar(q):
    a, rear = q.front_d, q.whole - q.ahead
    return Lay((Deck(a, rear, q.F.beams, "bogie"),), rear, q.group(rear), ((a + .10, rear - .50),), seat=(round(a + .16, 4), round(rear - .06, 4)))


def ties(v, a, r):
    """Where the hoops under the keel are: about every 1.7 m, none in the part that is pulled out."""
    out = np.linspace(a + .25, r - .25, max(3, round((r - a) / 1.7) + 1))
    if v.pull and v.joint:
        c = v.joint[0]
        out = [d for d in out if not c - .15 < d < c + v.pull + .15] + [c - .20, c + v.pull + .20]
    return sorted(round(float(d), 3) for d in out)


def frame(kind):
    yard, semi = kind == "yard", kind in ("low", "well")

    def make(v):
        look = "galv" if v.skin == "galv" else "body"
        s = Bench(v, look)
        w, r, z, t = v.wide / 2, v.rear, v.floor, v.beams
        y0, y1, a = w - .655, w - .535, (v.neck - .02 if semi else -v.ahead)
        h = .24 if kind != "well" else .28
        node = "deck_down" if yard else "body"
        parts = [(a, r)]
        if v.pull and v.joint:
            c, e = v.joint[0], v.joint[0] + v.pull
            parts = [(a, c), (e, r)]
            for y in (1, -1):                                         # the inner beams, their marks and locks
                s.box("INNER BEAM", look, (c - .3, e + .3), (y * (y0 + .022), y * (y1 - .022)), (t - h + .022, t - .022), .006)
                for d in np.arange(c + .5, e, .5) if s.near else ():
                    s.box("PIN HOLE", "dark", (d - .03, d + .03), (y * (y1 - .023), y * (y1 - .020)), (t - h / 2 - .03, t - h / 2 + .03), 0, 0)
            s.box("INNER KEEL BEAM", look, (c - .3, e + .3), (-.075, .075), (z - .165, z - .075), .006)
            for d in (c, e):
                s.box("BEAM COLLAR", look, (d - .07, d + .07), (y0 - .018, y1 + .018), (t - h - .018, t + .012), .008, both=True)
        for p, q in parts:
            s.box("SIDE BEAM", look, (p, q), (y0, y1), (t - h, t), .014, 2, both=True, node=node)
            if s.near:
                s.box("BEAM FLANGE", look, (p, q), (y0 - .018, y1 + .018), (t - .002, t + .010), .003, both=True, node=node)
            if not yard:
                s.box("KEEL BEAM", look, (p, q), (-.10, .10), (z - .19, z - .05), .010, node=node)
        free = lambda d: all(abs(d - q) > .10 for q in v.axles)       # noqa: E731
        for d in () if yard else ties(v, a, r) if s.near else (a + .4, r - .4):
            s.box("KEEL TIE", look, (d - .05, d + .05), (-y1 + .02, y1 - .02), (z - .20, z - .10), .008)
            s.side_plate("TIE HANGER", look, [(d - .05, z - .11), (d + .05, z - .11), (d + .07, t - .03), (d - .07, t - .03)], (y0 - .022, y0 - .002))
            if v.close and free(d):
                s.side_plate("TIE GUSSET", look, [(d - .006, z - .11), (d + .006, z - .11), (d + .006, min(t - .05, z + .22)), (d - .006, min(t - .05, z + .22))], (y0 - .20, y0 - .02))
        if yard:
            s.box("FRONT BEAM", look, (a, a + .26), (-y1, y1), (t - h, t + .10), .018, 2, node=node)
            for y in (1, -1):
                s.side_plate("CORNER PLATE", look, [(a + .20, t - .02), (a + 1.0, t - .02), (a + .20, t + .10)], (y * y1 - .02 * (y > 0), y * y1 + .02 * (y < 0)), both=False, node=node)
            s.box("POWER PACK", "black", (a + .02, a + .24), (-.42, .30), (t + .10, t + .52), .025, 2, node=node)
            s.box("POWER PACK DOOR", "grey", (a + .008, a + .021), (-.36, .24), (t + .15, t + .47), .010, node=node)
            s.box("CONTROL BOX", "black", (a + .05, a + .22), (.40, .62), (t + .10, t + .38), .015, node=node)
            if s.near:
                for k in range(5):
                    s.tube("LEVER", "chrome", [(a + .13, .43 + .04 * k, t + .38), (a + .10, .43 + .04 * k, t + .47)], .006, 6, node=node)
                    s.tube("LEVER KNOB", "lens_red" if k == 0 else "black", [(a + .10, .43 + .04 * k, t + .465), (a + .097, .43 + .04 * k, t + .49)], .013, 8, node=node)
                for k in range(3):
                    s.tube("HYDRAULIC LINE", "steel", [(a + .24, y0 - .03 - .02 * k, t - .06), (r - .4, y0 - .03 - .02 * k, t - .06)], .008, 6, both=True, node=node)
            for k, d in enumerate(v.axles):                           # every pair of wheels on arms under the beams: they turn, the frame goes up and down
                n, z0, y = f"wheel_arm_{k + 1}", v.tyre_r - .012, w - .595
                p = (d - ARM * math.cos(TURN), z0 + ARM * math.sin(TURN))
                s.side_plate("ARM HANGER", look, [(p[0] - .20, t - h + .01), (p[0] + .20, t - h + .01), (p[0] + .08, p[1] - .08), (p[0] - .08, p[1] - .08)], (y - .085, y - .065), node=node)
                s.side_plate("ARM HANGER", look, [(p[0] - .20, t - h + .01), (p[0] + .20, t - h + .01), (p[0] + .08, p[1] - .08), (p[0] - .08, p[1] - .08)], (y + .035, y + .055), node=node)
                s.side_plate("LIFT ARM", look, [(p[0] - .08, p[1] + .07), (p[0] + .10, p[1] + .10), (d + .08, z0 + .07), (d + .08, z0 - .07), (p[0] + .06, p[1] - .07), (p[0] - .08, p[1] - .06)], (y - .06, y + .03), node=n, bevel=.006 if s.near else 0)
                s.tube("AXLE STUB", "castiron", [(d, y - .06, z0), (d, w - .30, z0)], .055, v.pick(16, 10, 5), both=True, node=n)
                if s.near:
                    s.tube("ARM PIN", "steel", [(p[0], y - .10, p[1]), (p[0], y + .07, p[1])], .045, 14, both=True, node=node)
                    s.tube("LIFT RAM", "black", [(p[0] + .42, y - .015, t - h - .02), (p[0] + .30, y - .015, p[1] + .10)], .04, 12, both=True, node=node)
                s.m.doors[n] = Door((s.x(p[0]), 0.0, p[1]), "y", -round(math.degrees(2 * TURN), 3), "deck_down")
            s.box("BEAM END", "black", (r, r + .012), (y0 + .004, y1 - .004), (t - h + .004, t - .004), .004, both=True, node=node)
            up = v.set_down == "low"
            s.m.doors["deck_down"] = Door((s.x(a), 0, t), "slide", (0.0, 0.0, -DOWN))
            if up:
                s.m.parts = opened(s.m.parts, s.m.doors, {n: 1.0 for n in s.m.doors})
            k = DOWN if up else 0
            return s.ready([(a, a + .26, y1, t - h - k, t + .1 - k), *((d0, d1, w, t - h - k, t - k) for d0, d1 in ())], [
                plate("w", look, [(-a, t - h - k), (-r, t - h - k), (-r, t - k), (-a, t - k)], SIDE, y0, y1), plate("w", look, [(-a, t - h - k), (-r, t - h - k), (-r, t - k), (-a, t - k)], SIDE, -y1, -y0)])
        s.box("REAR BEAM", look, (r - .14, r - .01), (-y1, y1), (max(.40, z - .19), max(.62, z - .05)), .012)
        s.side_plate("REAR POST", look, [(r - .14, max(.42, z - .17)), (r - .01, max(.42, z - .17)), (r - .01, t - .01), (r - .14, t - .01)], (y0 - .001, y1 - .02))
        if semi:
            pass
        else:
            s.box("FRONT BEAM", look, (a - .01, a + .15), (-y1, y1), (min(z - .19, t - h), t), .014, 2)
        if s.near:
            for d in np.arange(a + .6, r - .3, 1.45):
                if free(d):
                    s.tube("LASHING RING", "steel", [(d - .04, y1 + .002, t - .10), (d - .04, y1 + .035, t - .12), (d + .04, y1 + .035, t - .12), (d + .04, y1 + .002, t - .10)], .009, 6, both=True)
            if kind == "slip":
                s.box("WALKWAY", "galv", (a + .4, r - .4), (y1 + .02 - .01, y1 + .02), (t - .02, t), .002, 0, both=True)
        far = [plate("w", look, [(-a, t - h), (-r, t - h), (-r, t), (-a, t)], SIDE, sg * y0 if sg > 0 else -y1, sg * y1 if sg > 0 else -y0) for sg in (1, -1)]
        return s.ready([(a, r, .12, z - .2, z - .05)], far)
    return make


# --------------------------------------------------------------------------------------------- the neck of a road trailer
def neck(v):
    """Two arms over the truck, a strong box across, down to the two beams; nothing stands on it, so a bow may."""
    s = Bench(v, "body")
    a, n, p, w = -v.ahead, v.neck, v.pin + .016, v.wide / 2
    y1, t = w - .535, v.beams
    out = [(a, p), (n - .02, p), (n - .02, p + .24), (.2, p + .24), (a, p + .15)]
    s.side_plate("NECK ARM", "body", out, (.40, .56), bevel=.010)
    for d in (a + .08, .75, 1.55):
        s.box("NECK BEAM", "body", (d - .07, d + .07), (-.41, .41), (p + .01, p + .14), .010)
    s.box("NECK BOX", "body", (n - .34, n), (-y1, y1), (t - .26, p + .24), .020, 2)
    s.side_plate("NECK GUSSET", "body", [(n - .02, t), (n + .55, t), (n - .02, p + .20)], (y1 - .12, y1 - .09))
    s.box("NECK FRONT", "body", (a - .005, a + .05), (-1.12, 1.12), (p + .02, p + .14), .010)
    if s.near:
        s.box("NECK WALK", "alu", (a + .25, n - .4), (-.40, .40), (p + .14, p + .155), .002, 0)
        s.box("TOOL BOX", "black", (n - 1.15, n - .42), (.62, 1.10), (p + .02, p + .30), .02, 2)
        s.box("POWER PACK", "black", (n - 1.15, n - .42), (-1.10, -.62), (p + .02, p + .34), .02, 2)
        s.box("BOX BEARER", "body", (n - 1.0, n - .55), (.55, 1.08), (p + .0, p + .02), .002, both=True)
    return s.ready([(n - .34, n, y1, t - .26, p + .24)], [plate("w", "body", [(-d, z) for d, z in out], SIDE, -.56, .56)])


# --------------------------------------------------------------------------------------------- the yard trailer's wheels and drawbar
def lifted(v):
    """The hub of a wheel whose arm belongs to the frame (it lifts the frame): only the brake is its own."""
    s = Bench(v, "body")
    y0, z = v.track - v.tyre_w / 2, v.tyre_r - .012
    if s.near:
        s.tube("BRAKE", "castiron", [(0, y0 + .02, z), (0, y0 + .16, z)], .19, 20, both=True)
    return s.ready()


def yard_bar(v):
    """A stiff drawbar with a post the frame slides on."""
    s = Bench(v, "body")
    z, L = v.pin, v.bar_long
    _eye(s, z, r=.055)
    s.tube("DRAWBAR", "body", [(.30, .0, z), (L * .45, .02, z), (L - .06, .52, z - .10)], .070, 10)
    s.tube("DRAWBAR", "body", [(L * .45, -.02, z), (L - .06, -.52, z - .10)], .070, 10)
    s.box("LIFT POST", "body", (L - .16, L - .02), (.42, .62), (.30, v.beams + .22), .012, 2, both=True)
    s.box("LIFT POST BEAM", "body", (L - .14, L - .04), (-.42, .42), (z - .18, z - .04), .010)
    return s.ready([(L * .3, L, .3, z - .12, z)])




_ASK = ("ahead", "rear", "floor", "wide", "neck", "axles", "beams", "pull", "joint")
_WANT = dict(axle=("arm",), tyres=SMALL, over=.0, girder=.49, close=True)
_NOSE = lambda q: {"head_z": q.pin + .10, "lamp_z": q.pin + .10, "lamp_y": 1.06, "bar": False}           # noqa: E731
_MARK = lambda q, d: (q.pin + .10, .56) if q.semi and d < q.neck else (q.F.beams - .10, q.width / 2 - .535)          # noqa: E731
_ROAD = {"body": "boat_arms", "axle": "arm", "front": "boat_neck", "lamps": "apart", "tyre": "445/45R19.5", "spacing": 1.31, "frame_paint": "body", "guards": "none", "ahead": 1.05, "coupling_z": 1.15, "neck": 3.0, "legs_at": 2.45, "steering": "self",
         "overhang": 1.85, "axles": 3}
MODULES = (
    Chassis("boat_low", "Two beams beside a keel, for motor boats", frame("low"), weight=.5, asks=_ASK, fields=(_PAINT, _TUBE), lay=lay_semi, numbers={"length": (8.0, 15.5, .01, 13.2), "floor": (.42, 1.30, .01, .60)}, fronts=("boat_neck",),
            lines=(1, 4), pull=(6.0, 0.0, .5), over_pin=-9.0, legs=lambda q: q.pin + .03, under=lambda q: .35, nose=_NOSE, marks=_MARK, gives=("keel", "well", "spine", "narrow_nose", "pulls"), top=lambda q: q.pin + .27,
            usual={**_ROAD, "load": "boat_motor"}, beams=.86, pulls=boat_fit.pulls, neck_top=lambda q: q.pin + .26, behind=1.9, rests=boat_fit.rests, **_WANT),
    Chassis("boat_well", "Two beams with a deep well for a keel", frame("well"), weight=.5, asks=_ASK, fields=(_PAINT, _TUBE), lay=lay_semi, numbers={"length": (8.0, 15.5, .01, 13.6), "floor": (.28, .90, .01, .34)}, fronts=("boat_neck",),
            lines=(1, 4), pull=(6.0, 0.0, .5), over_pin=-9.0, legs=lambda q: q.pin + .03, under=lambda q: .35, nose=_NOSE, marks=_MARK, gives=("keel", "well", "spine", "narrow_nose", "pulls"), top=lambda q: q.pin + .27,
            usual={**_ROAD, "load": "boat_sail"}, beams=1.02, pulls=boat_fit.pulls, neck_top=lambda q: q.pin + .26, behind=1.9, rests=boat_fit.rests, **_WANT),
    Chassis("boat_slip", "Slipway frame, goes into the water", frame("slip"), weight=.4, asks=_ASK, fields=(_PAINT, _TUBE), lay=lay_bar, numbers={"length": (4.5, 13.0, .01, 8.0), "floor": (.40, 1.20, .01, .55)}, fronts=("level",),
            lines=(1, 3), over_pin=-9.0, legs=lambda q: .7, under=lambda q: .35, nose=lambda q: {"lamp_z": .74, "lamp_y": .9, "bar": False}, marks=_MARK, gives=("keel", "well", "spine", "wet"),
            usual={"body": "boat_bunks", "load": "boat_rib", "axle": "arm", "tyre": "445/45R19.5", "front": "level", "coupling": "bar", "lamps": "apart", "stand": "support", "frame_paint": "body", "guards": "none", "coupling_z": .62, "ahead": 2.6, "axles": 2, "spacing": 1.31}, beams=.86, behind=1.6,
            rests=boat_fit.rests, **_WANT),
    Chassis("boat_yard", "Yard frame, open at the rear, goes up and down", frame("yard"), weight=.4, asks=(*_ASK, "set_down", "tyre_r"), fields=(_PAINT,), lay=lay_bar, numbers={"length": (7.0, 18.0, .01, 12.0), "floor": (.42, 1.40, .01, .48)}, fronts=("level",),
            lines=(1, 3), over_pin=-9.0, legs=lambda q: .7, under=lambda q: .35, nose=lambda q: {"lamp_z": .74, "lamp_y": .9, "bar": False}, marks=_MARK, gives=("keel", "well", "spine", "yard"), top=lambda q: q.F.beams + .52,
            usual={"body": "boat_yard", "load": "boat_motor", "lamps": "apart", "coupling": "yard_bar", "stand": "support", "axle": "lifted", "frame_paint": "body", "guards": "none", "coupling_z": .62, "ahead": 2.2, "axles": 2, "spacing": 1.31,
                   "width": 3.4, "permit": "yes", "tyre": "445/45R19.5", "front": "level"}, beams=.98, behind=2.2, rests=boat_fit.rests, states=(Field("set_down", "The frame", (Option("up", "Up, on the road", 1), Option("low", "Low, to drive under a boat", 0))),),
            away={("set_down", "low"): {"deck_down": 1.0, **{f"wheel_arm_{k}": 1.0 for k in (1, 2, 3)}}}, rides="deck_down", sinks=lambda q: DOWN if q.states.get("set_down") == "low" else 0.0, moving={"deck_down": "The frame, down and up", **{f"wheel_arm_{k}": f"Wheel arms {k}" for k in (1, 2, 3)}}, **{**_WANT, "axle": ("lifted",)}),
    Front("boat_neck", "Neck that a bow stands out over", neck, weight=.5, asks=("ahead", "neck", "pin", "wide", "beams"), length=(2.80, 4.20, .01, 3.0), clear=lambda q: q.neck - .35, legs_to=.35, high=lambda q: q.pin + .35, close=False),
    Axle("lifted", "Wheels on arms that lift the frame", lifted, weight=.2, asks=("tyre_r", "tyre_w", "track"), track=lambda t, w: (round(w / 2 - t.w / 2 - .045, 4), 0.0), apart=True, close=True,
         needs=(("yard", "Wheels on lifting arms are for a yard trailer"),)),
    Coupling("yard_bar", "Drawbar of a yard trailer", yard_bar, weight=.2, asks=("pin", "bar_long", "beams"), how="drawbar", height=(.40, 1.05, .62), ahead=(1.40, 5.00, 2.2), fold=80.0, wide=(2.40, 5.20), needs=(("yard", "That drawbar is for a yard trailer"),),
             close=False),
)
