"""Metro cars (task 0905d2): the coach's shell (``body_car``) with a door of two leaves every few metres, one or two large panes between them, no steps, and what a city car has inside
(``_city``). Low and round it is the car of a small tunnel, its doors reaching round into the roof. Sizes and links: ``tasks/0905/REF-looks.md``.

x = 0 its middle, z from the rail. The plain one of ``trains_plain/cars.py`` gives the choices and the names; the heads are ``cab_metro``'s."""
from __future__ import annotations

from ..train_frame import Body, Field, Number, Option
from ..trains_plain.cars import IN, METRO, carriage
from .body_tram import band
from . import body_car as C, side_city
from ._city import City, Say, screens, seating
from ._look import LIMITS, Look, drawn
from ._side import Side, box


class Metro(City):
    def __init__(self, v):
        super().__init__(v)
        self.tube = v.high < 3.2
        self.style = "bench" if self.tube else "shell"
        self.door_z = (self.bed - .03, min(self.bed + 2.02, v.high - .245))
        self.glass = (.50, .13, .36, .36) if not self.tube else (.70, .17, .33, .33)
        a, b = max(side_city.bays(self, .10), key=lambda q: (round(q[1] - q[0], 1), -q[0]), default=(-1, 1))
        self.number = ((a + b) / 2, self.bed + (.36 if not self.tube else .30) - .0375)           # in the middle of its longest wall, over the sill

    sill = property(lambda self: .74)
    head = property(lambda self: min(1.92, self.v.high - .30 - self.v.floor - .22 * (self.v.high < 3.2)))


def rails(s, A, P, v):
    """Doors that slide outside before the wall: a rail in a cover over them, a guide under them, on both sides as far as the leaves go."""
    S = P.S
    for x, h in P.doors:
        z0, z1 = S.at_z(P.door_z[0]), S.at_z(P.door_z[1])
        a, b = max(-P.L + .03, x - 2 * h - .04), min(P.L - .03, x + 2 * h + .04)
        A.panel("DOOR RAIL COVER", "body", box(a, z1 + .012, b, z1 + .105, .02), d=.052, r=.012 if v.near else 0, deep=.054, zone=1)
        A.panel("DOOR GUIDE", "stainless", box(a, z0 - .035, b, z0 - .008), d=.034, r=.004 if v.near else 0, deep=.036)


@drawn
def metro(v):
    w = Say(v, toilet="no", decks="one", panes="band" if v.panes == "band" else "single", entry=None)
    s = Look(v, LIMITS["body"], 1, drop=("PERSON BOOK", "STRAP", "RAIL HANGER", "POST RING", "SEAT FOOT", "SOLE RIB", "DOOR BACK"))
    P = Metro(w)
    P.proud = .046 if v.leaves == "outside" else 0.0
    A = Side(P.S, v, s.put)
    A.many = len(P.panes) > 12
    L = P.L
    s.boxes.append(((2 * L, v.wide, v.high - .30 - P.top_low), (0, 0, (v.high - .30 + P.top_low) / 2)))
    s.boxes.append(((2 * L, v.wide - (.70 if not P.tube else 1.0), .30), (0, 0, v.high - .15)))
    if P.top_low - P.foot > .05:
        s.boxes.append(((2 * P.a - .3, v.wide - .04, P.top_low - P.foot), (P.mid, 0, (P.top_low + P.foot) / 2)))
    C.outside(s, A, P, w)
    if v.leaves == "outside":
        rails(s, A, P, v)
    if v.panes == "band" and not P.tube:
        band(A, P, w)
    C.ends(s, A, P, w)
    if v.near:
        C.inside(s, A, P, w, seating, screens)
        C.roof(s, A, P, w)
    C.under(s, A, P, w)
    C.writing(s, A, P, w)
    side_city.metro(s, A, P, v, P.tube)
    if v.close:
        signs(s, A, P)
    return s.ready()


def signs(s, A, P):
    """By every second door a blue sign: room for a wheelchair or a pram."""
    for k, (x, h) in enumerate(P.doors):
        if k % 2:
            continue
        q, z = x + h + .09, P.S.at_z(P.bed + 1.38)
        if q + .06 > P.L - .1:
            continue
        A.panel("ROOM SIGN", "wear_blue", box(q - .055, z - .055, q + .055, z + .055, .012), d=.0012, r=.0006, deep=.001)
        for a, b, c, d in ((-.010, .022, .008, .040), (-.012, -.012, .004, .018), (.004, -.020, .026, -.010), (-.030, -.034, .012, -.026)):
            A.panel("ROOM SIGN MARK", "rail_linen", box(q - a, z + b, q - c, z + d, .003), d=.0022, r=0)


LOOK = (
    Field("panes", "Its windows", (Option("single", "Separate windows"), Option("band", "One dark band of glass"))),
    Number("pane_wide", "Windows' width", .55, 2.6, .05),
    Field("leaves", "Its doors", (Option("pocket", "Slide into the wall"), Option("outside", "Slide outside the wall"))),
    Field("skirt", "Under the floor", (Option("open", "Open: boxes and tanks"), Option("full", "Smooth skirts"))),
    Field("inside", "Inside", (Option("along", "Benches along the walls"), Option("mixed", "Benches and seats in fours"), Option("across", "Seats in fours"), Option("empty", "Empty"))),
    Field("people", "People in it", (Option("few", "A few"), Option("many", "Many"), Option("none", "Nobody"))),
)


def made(own):
    return {**own, "asks": (*own["asks"], "gear_half"), "fields": (*own["fields"], *LOOK), "doors": C.doors, "close": True, "full": True, "says": ("number", "name", "mark"), "version": 2}


MODULE = Body("metro_car", "Metro car", metro, weight=5, mass=lambda v: .85 * v.length,
              **made(carriage(METRO, length=(8.0, 24.0, .01, 18.89), over=3.1, ranges={"top": (2.4, 4.2), "bed": (.4, 1.4)},
                              usual={"body_across": 3.0, "body_bed": 1.1, "body_top": 3.77, "body_doors": "4", "body_pane_wide": 2.0, "gear": "metro", **IN})))
