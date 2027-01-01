"""What the self-propelled carriers share (task 0889b; no Blender): a table on wheel pairs that steer, a tractor head with a rear half that bends.

A carrier's file says its sizes in a ``Carrier`` of its own: ``work(got)`` calls ``pairs`` or ``wheel`` for what it rolls on, ``moves`` for what moves and
``put`` for every shape. x = 0 is its front line of wheels, x points ahead; y = 0 its middle; the ground is z = 0. ``tasks/0889/CARRIER-API.md``.
"""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

from .. import kit, spmt
from ..modular import Turned, joined, plain_number, values
from ..spec import Design, Kind, Number, Size
from ..spmt import SAID, TYPES, Type
from ..spmt_frame import BUDGET as PAIRS
from ..spmt_frame import SHELF as TRANSPORTER
from ._straddle import CRAB, RADIUS, SHELF, STEER, Corner, Straddle, StraddleFrame, one, shape

# triangles: close, near, light
BUDGET = {"pair": PAIRS["pair"], "pair4": PAIRS["pair4"], "table": (130000, 26000, 2600), "head": (120000, 24000, 2400), "frame": (90000, 20000, 1800), "arm": (30000, 7000, 600), "cab": (45000, 9000, 700),
          "power": (30000, 7000, 420), "wheel_big": (12000, 2200, 200), "corner": (11500, 1850, 150), "small": (9000, 1800, 160), "load": (90000, 16000, 1800)}
FAR = {"pair": 12, "pair4": 12, "table": 60, "head": 60, "frame": 60, "arm": 12, "cab": 12, "power": 12, "wheel_big": 22, "corner": 12, "small": 0, "load": 48, "most": 600}

# wheel pairs of their own, on the transporter's bent arm. "yard": 310/80 R 22.5; "works": solid rubber (tasks/0889/REF-heavy.md part 2)
TYPES["yard"] = Type("yard", "Yard transporter", 5.0, 2.0, 1.950, .350, 1.75, .535, .31, 1.06, 80.0, 9.0, ahead=.66, lean=7.0)
TYPES["works"] = Type("works", "Steel works", 3.5, 1.75, 1.500, .300, 1.10, .450, .33, 1.00, 80.0, 8.0, ahead=.60, lean=7.0, solid=True)
TURN = 135.0

LOOKS = one("look", "Look", "Look", ("ribbed", "Ribbed steel, square cab", 3), ("smooth", "Smooth sides, round corners", 2))


def wheels_of(*ids):
    return one("wheels", "Wheels", "How it stands", *((i, *STEER[i]) for i in ids))


WHEELS = wheels_of("straight", "left", "right", "crab", "cross", "spot")
BEND = Number("bend", "Bent to the left", -40.0, 40.0, 5.0, "degrees", True, "How it stands")


def turned(x, y, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return x * c - y * s, x * s + y * c


@lru_cache(None)
def clear(type_, deep=.80) -> float:
    """How far from its turntable's middle a turning wheel pair needs room, at any height, down to ``deep`` below the table's top."""
    t = TYPES[type_]
    return round(max(spmt.reach(type_, t.edge + (deep - t.edge) * k / 8) for k in range(9)) + .03, 3)


class Carrier(Straddle):
    """One carrier worked out. ``t`` = the row of ``spmt.TYPES`` its wheel pairs are, ``height`` = its table above the ground."""
    limit = TURN
    t = None
    height = 0.0
    own = 10.0                          # its own weight, tonnes
    bends = ()                          # (the joint's x, degrees): what is put in "rear" stands behind it
    rest: dict = {}                     # the choices that ``pose`` moves, as they are when it stands at rest

    def __init__(self, sp, fields):
        self.alone, self.ups, self.box, self.shares = [], {}, [1e9, -1e9, 0.0, 0.0], {}
        super().__init__(sp, fields)
        self.x0, self.x1, self.wide, self.high = round(self.box[0], 3), round(self.box[1], 3), round(2 * self.box[2], 3), round(self.box[3], 3)

    # ---- shapes
    def put(self, i, kind, at, /, turn=(1, 1), node="body", spin=0.0, on="", **d):
        """A shape at a place; ``node`` = what it moves with. In "rear" ``at`` is said as if nothing were bent."""
        m = SHELF.get("shape", i)
        self._stand_piece(m, {"d": tuple(sorted((k, plain_number(v)) for k, v in d.items())), "tyre_r": d.get("r")}, kind, at, turn, node, spin, on)

    def _stand_piece(self, m, facts, kind, at, turn, node, spin, on):
        x, y, z = (float(c) for c in at)
        if self.bends and "rear" in (node, on, self._under(node)):
            jx, deg = self.bends
            a, b = turned(x - jx, y, deg)
            x, y, spin = jx + a, b, spin + deg
        hinge = self.nodes_.get(node)
        # Layout angles are right-handed. The app's string "y" lifts the front
        # (negative Y), so give the arm and its load an explicit positive axis.
        if hinge and hinge.how == "y" and node in ("arms", "pot"):
            hinge = replace(hinge, how=(0., 1., 0.))
        self.pieces_.append(Turned(m, values(m, {}, facts), (round(x, 4), round(y, 4), round(z, 4)), turn, node, kind, spin=math.radians(spin), hinge=hinge, on=on))

    def _under(self, node):
        d = self.nodes_.get(node)
        while d is not None and d.on:
            if d.on == "rear":
                return "rear"
            d = self.nodes_.get(d.on)
        return ""

    def turns(self, node, at, how, now, lo, hi, on=""):
        """A part that turns about ``at``: ``how`` = the axis ("x", "y", "z"), degrees now, least and most. Only at rest (0) its hinge is where ``at`` says."""
        far = hi if abs(hi) >= abs(lo) else lo
        self.nodes_[node] = kit.Door(tuple(round(float(c), 4) for c in at), how, float(far), on)
        self.extra[node] = (how, lo, hi)
        self.shares[node] = now / far

    def slides(self, node, at, axis, now, hi, on=""):
        """A part that slides from ``at`` (its lowest place) ``now`` metres; at most ``hi``."""
        far = [0.0, 0.0, 0.0]
        far["xyz".index(axis)] = round(hi, 4)
        self.nodes_[node] = kit.Door(tuple(round(float(c), 4) for c in at), "slide", tuple(far), on)
        self.extra[node] = (axis, 0.0, hi)
        self.shares[node] = now / hi

    def takes(self, x0, x1, half, top):
        """It reaches this far."""
        b = self.box
        self.box = [min(b[0], x0), max(b[1], x1), max(b[2], half), max(b[3], top)]

    # ---- what it rolls on
    def pairs(self, type_, places, got, driven=lambda k: k % 2 == 1, low=None):
        """Wheel pairs of the transporter's kind: ``places`` = [(line from 1, row from the left from 1, side, x, y)]. Sets each square to one point."""
        t = self.t = TYPES[type_]
        self.height = H = got["height"] if got.get("height") is not None else t.mid
        got["height"] = H
        for n, r, s, x, y in places:
            self.corners.append(Corner(f"pair_{r}_{n}{'L' if s > 0 else 'R'}", round(x, 4), round(y, 4), s, 0.0, driven(n)))
        self._steer(got, t.r + .4)
        self._meet(got, lambda a, b: spmt.touch(t, H, a, b), "height")
        m = TRANSPORTER.get("pair", "pair")
        for c in self.corners:
            self._stand_piece(m, {"type": t.id, "height": plain_number(H), "driven": c.driven, "arms": "dark"}, "pair", (c.x, c.y, H), (1, c.side), c.node, c.turn, "")
        self.tyre = (t.r, t.tw, t.over)

    def sets(self, places, got, r, w, gap, ring, solid=1, driven=lambda n: True):
        """Small wheel sets, two wheels on a post under a ring (``_wheels``): ``places`` as for ``pairs``."""
        for n, row, s, x, y in places:
            self.corners.append(Corner(f"set_{row}_{n}{'L' if s > 0 else 'R'}", round(x, 4), round(y, 4), s, 0.0, driven(n)))
        self._steer(got, r + .3)
        reach = math.hypot(r, (gap + w) / 2)
        self._meet(got, lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]) < 2 * reach and (a[2] or b[2]), "wheels")
        for c in self.corners:
            if r < .16:
                self.put("castor", "corner", (c.x, c.y, 0), (1, c.side), c.node, c.turn, r=r, w=w, gap=gap, ring=ring, limit=TURN)
                continue
            self.put("wheel_set", "corner", (c.x, c.y, 0), (1, c.side), c.node, c.turn, r=r, w=w, n=2, gap=gap, ring=ring, rr=round(min(.40, r * .9), 3), solid=solid, guard=0, driven=c.driven, limit=TURN)
        self.tyre = (r, w, gap + w)

    def wheel(self, node, x, y, r, w, on="", driven=True, up=None):
        """One big wheel on a fixed axle; ``y`` its middle, the dish looks out."""
        s = 1 if y > 0 else -1
        self.put("big_wheel", "wheel_big", (x, y, r if up is None else up), (1, s), node, 0.0, on, r=r, w=w, driven=driven)
        self.alone.append((node, x, y, r, w, on, driven))

    def _steer(self, got, room):
        how = got["wheels"]
        xs, w = [c.x for c in self.corners], max(abs(c.y) for c in self.corners)
        mid = self.middle = (round((max(xs) + min(xs)) / 2, 4), 0.0)
        long = max(xs) - min(xs)
        r = 0.0
        if how in ("left", "right"):
            r = self.auto("radius", round(max(w + 4.0, 1.1 * long + w), 1))
            if r < w + room:
                self.clash(f"A bend round a point {r:g} m beside its middle: that point lies between its own wheels; from {math.ceil((w + room) * 2) / 2:g} m it works", "radius")
        crab = self.auto("crab", 25.0) if how == "crab" else 0.0
        for c, a in zip(self.corners, spmt.angles([(c.x, c.y, c.side) for c in self.corners], how, r, crab, mid, w > 3.0)):
            c.turn = round(a, 3)

    def _meet(self, got, touch, gives):
        if got["wheels"] == "straight":
            return
        cs = self.corners
        for i, a in enumerate(cs):
            for b in cs[i + 1:]:
                if abs(a.x - b.x) < 2.6 and abs(a.y - b.y) < 2.6 and touch((a.x, a.y, a.turn), (b.x, b.y, b.turn)):
                    how = {"spot": "Turning on the spot", "crab": "Slanting like this", "cross": "Crosswise"}.get(got["wheels"], "In this bend")
                    self.clash(f"{how} the wheels of {a.node[5:].replace('_', '-')} and {b.node[5:].replace('_', '-')} touch", *(("radius",) if got["wheels"] in ("left", "right") else ("crab",) if got["wheels"] == "crab" else ()), gives, "wheels")
                    return

    # ---- what others ask
    def per_pair(self, load: float) -> tuple:
        """(tonnes on each wheel pair, or each big wheel, with this load spread evenly; a sentence that says what that is worth)."""
        n = len(self.corners) or len(self.alone)
        got = (self.own + load) / max(1, n)
        what = "wheel pairs" if self.corners else "wheels"
        return round(got, 1), f"About {got:.0f} t on each of its {n} {what}. {SAID}"

    per_wheel = per_pair

    def size(self) -> Size:
        return Size(self.x0, self.x1, self.wide, self.high, special=True)

    def nodes(self) -> dict:
        return self.nodes_

    def axle_list(self) -> list:
        out, by = [], {}
        for c in self.corners:
            by.setdefault((round(c.x, 3), c.node.split("_")[1]), {})[c.side] = c
        if self.corners:
            r, w, over = self.tyre
            back = spmt.swing(self.t, self.height)[1] if self.t else 0.0
            two = ("wheel_l", "wheel_r") if self.t else ("wheel_1", "wheel_2")
            for (x, _row), p in sorted(by.items(), key=lambda q: -q[0][0]):
                le, ri = p.get(1), p.get(-1)
                if le is None or ri is None or abs(le.y + ri.y) > 1e-3:
                    continue
                for s, a, b in ((1, *two), (-1, *two[::-1])):
                    out.append(kit.Axle(x + back, le.y + s * (over - w) / 2, r, w, {"L": f"{le.node}.{a}", "R": f"{ri.node}.{b}"}, True, le.driven, False))
        pair = {}
        for node, x, y, r, w, on, driven in self.alone:
            pair.setdefault((round(x, 3), round(abs(y), 3)), {})["L" if y > 0 else "R"] = (node, r, w, driven)
        for (x, y), p in sorted(pair.items(), reverse=True):
            if len(p) == 2:
                out.append(kit.Axle(x, y, p["L"][1], p["L"][2], {k: q[0] for k, q in p.items()}, False, p["L"][3], False))
        return out

    def pose(self) -> dict:
        """In parts: how far everything stands from its rest, as a share of its hinge's reach."""
        return {**{c.node: c.turn / TURN for c in self.corners}, **{n: s for n, s in self.shares.items() if s}}


class CarrierFrame(StraddleFrame):
    limits = (BUDGET, FAR)

    def drawn(self, sp, split=False):
        """In parts what ``pose`` moves is drawn at rest."""
        rest = self._layout.rest
        return self.layout({**sp, **{k: v for k, v in rest.items() if self.field(sp, k) is not None}}) if split and rest else self.layout(sp)


def machine(i: str, title: str, about: str, layout, fields, name, colour: str, order=(), lead=(), lucky=None) -> tuple:
    """(its kind, its design, its frame): one of each a carrier."""
    frame = CarrierFrame(layout, fields, name, order, lead, lucky)

    def make(sp, level="near", split=False):
        lay = frame.drawn(sp, split)
        return joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)
    return (Kind(i, title, "machine", (), weight=0.0, plates=False, waist=lambda sp: -9.0, pose=lambda sp: frame.layout(sp).pose()),
            Design(i, title, i, lambda sp: frame.layout(sp).size(), make, weight=0.0, offered=False, colour=colour, about=about, zones=lambda sp: False, fields=(), frame=frame), frame)


def steer_fields(sp) -> tuple:
    return (RADIUS,) if sp.get("wheels") in ("left", "right") else (CRAB,) if sp.get("wheels") == "crab" else ()


def height_field(type_: str) -> Number:
    t = TYPES[type_]
    return Number("height", "Height of the table", t.low, t.high, .05, "m", True, "How it stands")


__all__ = ["BEND", "BUDGET", "Carrier", "FAR", "LOOKS", "Number", "SAID", "TYPES", "WHEELS", "clear", "height_field", "machine", "one", "shape", "steer_fields", "turned", "wheels_of"]
