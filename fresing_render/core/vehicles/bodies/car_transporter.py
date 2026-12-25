"""Car transporter: decks in pieces that tilt for the cars on them, worked out from numbers (task 0894c).

Which car stands where and how each piece is tilted: ``core/vehicles/car_decks.py``. The decks as they are built: ``car_deck_parts.py`` (the trailer and the
semi-trailer of 0884h use both). Here: what is chosen, the body's own rear with its lamps, the cover.
"""
from __future__ import annotations

from functools import lru_cache

from .. import car_decks as C
from ..car_deck_parts import ARM, BEAM, METAL, Works
from ..parts import number_plate
from ..truck_frame import Body, Field, Number, Option, Several
from ._special import Shop, floor, math, np, rounded

PAINTS = ("plate_white", "rim", "gloss", "plate_white", "red_hose")
# what a load is made of, the first cars first: as many of them as find a place
LOADS = {"mixed": ("sports", "small", "hatch", "small", "small"), "small": ("small",) * 5, "hatch": ("hatch",) * 5, "estate": ("estate",) * 5, "electric": ("electric",) * 5,
         "offroad": ("suv",) * 5, "vans": ("van",) * 5, "low": ("sports",) * 5, "high_below": ("sports", "saloon", "suv_large", "suv", "small")}
COUNTS = {"auto": 9, "two": 2, "three": 3, "four": 4, "five": 5}
ROOM = 2.24
NOSE = .40                               # a car over the cab may reach so far ahead of it


def _wheels(v) -> tuple:
    """((metres behind the body's front, tyre radius), …); before the axles have their places: where they usually stand."""
    return tuple(tuple(q) for q in v._got.get("wheels_at") or ()) or ((round(.68 * v.length, 3), v.frame_z / 2),)


def carrier(v) -> C.Carrier:
    """This truck as the decks see it."""
    g = v._got
    gap, back = g.get("gap") or .10, g.get("cab_back") or -.50
    x0 = back - gap                                                        # the body's front wall
    front = -((g.get("cab_front") or 1.34) - x0)
    roof = v.cab_roof or 9.9
    over = v.decks == "two" and v.over == "yes" and roof + C.ABOVE_CAB + C.PLATE + 1.05 < C.TOP and v.top != "cover"
    most = v.length if v.top == "cover" else min(v.length + 1.6, C.LONG + front - (NOSE if over else 0))
    return C.Carrier(v.length, v.frame_z, _wheels(v), (front, -gap, roof) if over else None, front - NOSE if over else .54 if v.decks == "one" and v.top != "cover" else .06, round(max(v.length, most), 3),
                     top=C.TOP - (.07 if v.top == "cover" else 0), decks=2 if v.decks == "two" else 1, room=ROOM)


def cars(v) -> tuple:
    """The cars that are to stand on it, in the order they are given: chosen one by one, or a load of one sort."""
    if v.cars:
        out = []
        for e in v.cars:
            i, own = (e, {}) if isinstance(e, str) else (e[0], e[1] if len(e) > 1 else {})
            own = dict(own) if isinstance(own, dict) else {k: x for k, x in own}
            c = C.CARS["hatch"] if i == "own" else C.CARS.get(i)
            if c is None:
                continue
            if i == "own":
                c = c.sized(**{k: own[k] for k in ("length", "width", "height") if own.get(k)})
                c = C.replace(c, id="own", label="Your own car", weight=round(95 * c.length * c.width * c.height + 350, -1))
            out.append(c)
        return tuple(out)
    row = LOADS.get(v.load, LOADS["mixed"])
    return tuple(C.CARS[i] for i in row[:COUNTS.get(v.places, 9)])


@lru_cache(128)
def _bare(c: C.Carrier) -> C.Load:
    return C.arrange(c, (C.CARS["hatch"],) * 4)


def load_of(v) -> C.Load:
    """The cars in their places and the pieces under them, on this truck."""
    return C.arrange(carrier(v), cars(v))


def refuses(v):
    if not v.cars and v.places == "auto" and load_of(v).stands:            # (as many as fit was the question)
        return ()
    names = ("body_length", "body_decks", "body_top", "body_places", "body_load", "body_cars")
    return tuple((w, *names) for w in load_of(v).words)


def shown(v, load) -> tuple:
    """Which places have a car on them now."""
    n = range(len(load.stands))
    if v.carries == "none":
        return ()
    if v.pose == "loading":                                                # the first one is up, the next ones wait
        return tuple(k for k in n if load.stands[k].upper)[:1] if load.upper else (0,)[:len(load.stands)]
    if v.carries == "half":                                                # above first: what is below goes on last and off first
        up = tuple(k for k in n if load.stands[k].upper)
        return up or tuple(n)[:max(1, len(n) // 2)]
    return tuple(n)


class _Shop(Shop):
    def lamp(self, name, lamp, kind, size, at, aim, r=.008, mat="lens_red", both=False, **kw):
        super().lamp(name, lamp, kind, size, at, aim, r if self.close else 0, mat, both, **kw)


def works(b, v) -> Works:
    load = load_of(v)
    work = v.pose == "loading"
    return Works(b, load, v.frame_z, flat=1.0 if work or v.carries == "none" else 0.0, down=1.0 if work and load.upper else 0.0, out=work, metal="body" if v.steel == "painted" else METAL, empty=v.carries == "none", style=v.lift)


def make(v):
    b, L = _Shop(v), v.length
    w = works(b, v)
    load, two = w.load, bool(w.load.upper)
    w.lower()
    if two:
        w.posts()
        w.upper(ropes=v.top != "cover")
        w.arms(v.lift)
        w.ladder(w.rig.a[0], load.floor[0][1] + .12, w.rig.a[1] - .10)
        w.cable_chain()
    else:
        board(w)
    w.ramps(two)
    tail = w.c.tail()
    at = min(tail + .10, L - .55) if not two else w.beside_the_arm()
    w.levers(at)
    w.spare_chocks(at)
    for k in shown(v, load):
        w.car(k, v.look == "covers", PAINTS[k % len(PAINTS)], bare=v.look == "yours")
    if v.top == "cover":
        cover(w, v)
    rear(w, v)
    b.boxes = boxes(w, v)
    return b.done(1)


def board(w):
    """One deck: a front board with a net keeps the first car off the cab, the winch that draws a car up stands before it."""
    b, z = w.b, w.load.floor[0][1] - w.frame
    for s in (1, -1):
        b.box("FRONT BOARD POST", w.metal, (.02, .10), (s * 1.18 - .04, s * 1.18 + .04), (z - .10, z + .95), .008)
    for q in (.18, .55, .92):
        b.box("FRONT BOARD", w.metal, (.03, .08), (-1.15, 1.15), (z + q - .025, z + q + .025), .006)
    if b.near:
        for y in np.arange(-1.05, 1.06, .15 if b.close else .35):
            b.pipe("FRONT BOARD BAR", w.metal, [(.055, y, z + .18), (.055, y, z + .92)], .008, 6)
        from .recovery import winch
        if min((s.ends()[0] for s in w.load.lower), default=9.0) > .50:    # (under a cover the first car may stand where it would be)
            winch(b, .30, 0, z - .02, .30, .06, w.metal)


# --------------------------------------------------------------------------------------------- the rear: the truck's own frame ended behind the axle
def rear(w, v):
    b, L = w.b, w.L
    e = w.under
    z0, z1 = e - .13 - w.frame, e - .005 - w.frame
    zc, d = (z0 + z1) / 2 - .005, L - .028
    rows = (("stop.L", "stop", "lens_red", "", 1.01), ("tail.L", "tail", "lens_red", "", .90), ("turn_rear.L", "indicator", "lens_amber", "left", 1.12), ("reverse.L", "reversing", "lens_white", "", .79))
    b.box("REAR LAMP HOUSING", "black", (d - .01, d + .012), (.725, 1.185), (zc - .055, zc + .055), .008, both=True)
    for nm, kind, mat, fn, y in rows:
        b.lamp("REAR LAMP", nm, kind, (.020, .096, .088), (-(d + .020), y, zc), (-1, 0, 0), .006, mat, both=True, **({"function": fn} if fn else {}))
    b.lamp("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .090, .045), (-(d + .008), .63, zc), (-1, 0, 0), .003, both=True)
    b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.022, .10, .075), (-(d + .014), -.45, zc), (-1, 0, 0))
    b.add(*number_plate(np.array([-(d + .008), 0.0, zc]), np.array([-1.0, 0, 0])))
    if b.near:
        b.box("PLATE LAMP", "black", (d, d + .040), (-.10, .10), (zc + .058, zc + .075), .004)
    b.lamp("PLATE LAMP", "plate", "plate", (.012, .09, .006), (-(d + .028), 0, zc + .055), (0, 0, -1), .001, "white_lamp")
    if b.near:
        b.box("UNDERRUN END", "black", (L - .15, L - .02), (1.237, 1.250), (z0 + .005, z1 - .005), .006, both=True)
    X, Z = np.array(w.load.floor).T
    zs = lambda q: float(np.interp(q, X, Z)) - .02 - w.frame               # noqa: E731
    from ..chassis._kit import markers
    for k, q in enumerate(np.linspace(.45, L - .55, max(3, math.ceil(L / 2.8)))):
        markers(b, (-q,), 1.252, zs(q), 4 + k)
    F = w.load.floor
    for a, q in zip(F, F[1:]):                                             # the reflecting line follows the sill where that lies level
        if abs(a[1] - q[1]) < .02 and q[0] - a[0] > 1.2:
            b.tape(a[0] + .10, q[0] - .10, 1.251, a[1] + .035 - w.frame, .025)
            break
    if v.hitch == "drawbar":
        z = min(e - .09, .46) - w.frame
        b.block("TOW COUPLING", "castiron", (.22, .20, .16), (-(L - .23), 0, z), .035, 2)
        b.box("TOW COUPLING BRACKET", "chassis", (L - .62, L - .13), (-.17, .17), (z + .07, z + .10), .006)
        for s in (1, -1):
            b.beam("TOW COUPLING BRACE", "chassis", (L - .60, s * .60, e - .13 - w.frame), (L - .22, s * .10, z), .05, .08, .004)
        if b.near:
            b.lathe("TOW JAW", "steel", [(0, -.05), (.06, -.05), (.075, -.02), (.075, .02), (.06, .05), (0, .05)], (L - .11, 0, z), "x", 16)
    if w.rig and v.pose != "loading" and v.top != "cover":                 # up at the end of the upper deck
        s = w.on_beam(w.rig.end, -.11)
        b.lamp("END MARKER", "outline_rear.L", "outline_rear", (.03, .035, .08), (-(s[0] + .012), sum(BEAM) / 2, s[1] - w.frame), (-1, 0, 0), .006, "lens_red", both=True)
    elif v.top == "cover":
        b.lamp("END MARKER", "outline_rear.L", "outline_rear", (.03, .05, .08), (-(L + .003), 1.18, C.TOP - .13 - w.frame), (-1, 0, 0), .006, "lens_red", both=True)
    if w.rig and v.top != "cover":
        d, y, z = w.rig.a[0], sum(ARM) / 2 + .005, w.post_top - w.frame - .22
        b.box("BEACON HOLDER", w.metal, (d + .06, d + .25), (y - .045, y + .045), (z - .012, z + .004), .003, both=True)
        b.beacon(d + .17, y, z, "body_beacon", both=True)


# --------------------------------------------------------------------------------------------- the cover
def cover(w, v):
    """A frame with curtains at the sides, a roof and doors of canvas at the rear; open at the rear while it is loaded."""
    b, L = w.b, w.L
    X, Z = np.array(w.load.floor).T
    top, y = C.TOP - .012 - w.frame, 1.264
    low = lambda d: float(np.interp(d, X, Z)) + .05 - w.frame              # noqa: E731
    for d in (.03, L - .03):
        b.box("COVER POST", "alu", (d - .03, d + .03), (y - .075, y + .006), (low(d), top - .09), .010, both=True)
    b.box("COVER RAIL", "alu", (0, L), (y - .06, y + .008), (top - .11, top), .012, both=True)
    b.box("COVER RAIL", "alu", (0, .06), (-y + .02, y - .02), (top - .10, top), .010)
    b.box("COVER RAIL", "alu", (L - .06, L), (-y + .02, y - .02), (top - .10, top), .010)
    b.box("COVER ROOF", "tarp", (.02, L - .02), (-y + .03, y - .03), (top - .012, top + .004), 0)
    for d in np.linspace(.9, L - .9, max(3, round(L / 1.1))) if b.near else ():
        b.box("ROOF BOW", "alu", (d - .02, d + .02), (-y + .04, y - .04), (top - .055, top - .014), 0)
    b.box("COVER FRONT", "alu", (.0, .03), (-y + .06, y - .06), (low(0), top - .08), .004)
    if b.near:
        for q in np.arange(-1.0, 1.01, .25):
            b.box("COVER FRONT RIB", "alu", (-.012, .002), (q - .02, q + .02), (low(0) + .05, top - .12), .004)
    # a curtain: hangs in folds between its straps
    n = round(L / (.09 if b.close else .28)) if b.near else 1
    ds = np.linspace(.055, L - .055, n + 1)
    amp = .007 if b.near else 0
    line = [(float(d), y - .001 + amp * math.sin(2 * math.pi * d / .55) * .6 + amp * .4 * math.sin(2 * math.pi * d / .31)) for d in ds]
    z1 = top - .10
    pts = np.array([[(-d, q, low(d)) for d, q in line], [(-d, q, z1) for d, q in line]])
    from ..kit import part
    m = len(line)
    V = pts.reshape(-1, 3)
    T = [(k, m + k, k + 1) for k in range(m - 1)] + [(k + 1, m + k, m + k + 1) for k in range(m - 1)]
    s = part("CURTAIN", "tarp", V, np.array(T), 60)
    if s.N[:, 1].mean() < 0:
        s = part("CURTAIN", "tarp", V, np.array(T)[:, ::-1], 60)
    b.pair([s])
    hem = [.055, *(float(q) for q in X if .06 < q < L - .06), L - .055]
    for p, q in zip(hem, hem[1:]):
        b.beam("CURTAIN HEM", "black", (p, y - .001, low(p) + .005), (q, y - .001, low(q) + .005), .016, .035, 0, both=True)
    for d in np.arange(.35, L - .2, .62) if b.near else ():
        b.box("CURTAIN STRAP", "black", (d - .022, d + .022), (y + .006, y + .009), (low(d) - .06, low(d) + .55), 0, both=True)
        b.box("CURTAIN BUCKLE", "steel", (d - .03, d + .03), (y + .006, y + .011), (low(d) + .02, low(d) + .09), .002, both=True)
    if v.pose != "loading":
        for s in (1, -1):
            b.box("REAR CANVAS", "tarp", (L - .022, L - .008), tuple(sorted((s * .004, s * (y - .08)))), (low(L), top - .10), .003)
            for z in np.linspace(low(L) + .25, top - .45, 4) if b.near else ():
                b.box("REAR CANVAS STRAP", "black", (L - .008, L - .003), tuple(sorted((s * .02, s * (y - .10)))), (z - .02, z + .02), 0)


# --------------------------------------------------------------------------------------------- what it says of itself
@lru_cache(512)
def _ends(load: C.Load, frame, flat, look, carries, top, length) -> tuple:
    """(how high, how far ahead of the front wall, how far behind the rear end) as it is drawn on the road; with its rear down it does not drive."""
    w = Works(None, load, frame, flat=flat, empty=carries == "none")
    high, ahead, behind = [load.floor[0][1] + .96], [0.0], [.045]

    class V:
        pass
    v = V()
    v.carries, v.pose = carries, "road"
    if w.rig:
        w.post_top = w.top_of_posts()
        high += [w.post_top + .03]
        if top != "cover":
            high += [q[1] for q in w.rope_tops()]
        for k in range(len(load.pans)):
            d, z, q = w.pan(k)
            h = w.rig.halves[k] * math.cos(math.radians(q)) / math.cos(math.radians(load.pans[k].pitch))
            ahead.append(-(d - h)), behind.append(d + h - length)
            high.append(z + h * abs(math.tan(math.radians(q))) + .04)
    for k in shown(v, load) if look != "yours" else ():
        M = w.car_matrix(k)
        c = load.stands[k].car
        P = np.array([(c.axle - u * c.length, 0, z) for u, z in ((0, c.under[0]), *c.line, (1, c.under[2]))]) @ M[:3, :3].T + M[:3, 3]
        high.append(P[:, 2].max() + frame), ahead.append(P[:, 0].max()), behind.append(-P[:, 0].min() - length)
    if top == "cover":
        high = [C.TOP]
    return tuple(round(float(q), 4) for q in (max(high) - frame, max(ahead), max(behind)))


def ends(v) -> tuple:
    return _ends(load_of(v), v.frame_z, 1.0 if v.carries == "none" else 0.0, v.look, v.carries, v.top, v.length)


def boxes(w, v) -> list:
    """The simplest form of it, for far away."""
    L, F = w.L, np.array(w.load.floor)
    z = float(F[:, 1].mean()) - w.frame
    out = [((L, 2.5, .14), (-L / 2, 0, z - .05))]
    if v.top == "cover":
        return [((L, 2.5, C.TOP - w.frame - z), (-L / 2, 0, (C.TOP - w.frame + z) / 2))]
    if w.rig:
        a, e = w.on_beam(w.rig.a[0] - .16, -.08), w.on_beam(w.rig.end, -.08)
        out.append(((e[0] - a[0], 2.3, .14), (-(a[0] + e[0]) / 2, 0, (a[1] + e[1]) / 2 - w.frame)))
        out += [((.14, .1, w.post_top - w.load.floor[0][1]), (-w.rig.a[0], s * 1.22, (w.post_top + w.load.floor[0][1]) / 2 - w.frame)) for s in (1, -1)]
    for k in shown(v, w.load) if v.look != "yours" else ():
        c = w.load.stands[k].car
        M = w.car_matrix(k)
        p = M[:3, :3] @ np.array([c.axle - c.length / 2, 0, c.height * .52]) + M[:3, 3]
        out.append(((c.length * .94, c.width * .96, c.height * .80), tuple(float(q) for q in p)))
    return out


def floors(v):
    """Where something may stand on the lower deck (task 0861's way of saying it)."""
    F, L = load_of(v).floor, v.length
    z = max(q[1] for q in F) - v.frame_z
    return [floor(z, .10, L - .10, 2.24, [(d, s * .77, .9) for d in (.25 * L, .75 * L) for s in (1, -1)], 1.0)]


def site(v, x0=0.0, name="Car transporter"):
    """Its places for the planner (``core/park_slots``), in the truck's frame; ``x0`` = x of the body's front wall."""
    return C.places(load_of(v), x0, name)


def tonnes_on(v) -> float:
    return max(1.5, sum(s.car.weight for s in load_of(v).stands) / 1000)


FLOORS = {"car_transporter": floors}
SIZE = (Number("length", "Length", 2.50, 6.00, .05), Number("width", "Width", 1.45, 2.30, .01), Number("height", "Height", 1.00, 2.60, .01))
FIELDS = (
    Field("carries", "On it now", (Option("full", "Every place taken", 6), Option("half", "Upper deck only", 2), Option("none", "Empty", 2))),
    Field("load", "Cars", (Option("mixed", "Mixed, low ones above", 6), Option("small", "Small cars", 2), Option("hatch", "Hatchbacks", 4), Option("estate", "Estate cars", 2), Option("electric", "Electric cars", 2),
                           Option("offroad", "Off-road cars", 2), Option("vans", "Small vans", 1), Option("low", "Sports cars", 1), Option("high_below", "Low above, high below", 2))),
    Field("places", "How many", (Option("auto", "As many as fit", 9), *(Option(i, f"{n} cars", 1) for i, n in COUNTS.items() if n < 9))),
    Several("cars", "Car by car, the front one above first", (*(Option(c.id, c.label) for c in C.CARS.values()), Option("own", "Your own size", 1, SIZE)), most=6),
    Field("look", "Shown as", (Option("cars", "Cars, plain", 5), Option("covers", "Cars in their transport covers", 3), Option("yours", "Free places, for your own vehicles", 0))),
    Field("pose", "Decks", (Option("road", "On the road", 9), Option("loading", "Rear down, ramps out", 0))),
    Field("decks", "Number of decks", (Option("two", "Two", 8), Option("one", "One", 2))),
    Field("over", "A car over the cab", (Option("yes", "Yes, when the cab is low enough", 8), Option("no", "No", 1))),
    Field("lift", "The upper deck stands on", (Option("arm", "Arms with a ram", 5), Option("scissor", "Scissors with a ram", 3))),
    Field("top", "Cover", (Option("open", "Open", 9), Option("cover", "Curtains and a roof", 1))),
    Field("steel", "Decks", (Option("galvanised", "Galvanised", 7), Option("painted", "In the body's colour", 2))),
    Field("hitch", "For a trailer", (Option("none", "No coupling", 5), Option("drawbar", "Low coupling under the deck", 2))))
MODULE = Body("car_transporter", "Car transporter", make, weight=0, version=2, length=(5.0, 9.4, .05, 8.4), high=lambda v: ends(v)[0], width=lambda v: 2.55, hangs=.45,
              usual={"left": ("skirts",), "right": ("skirts",)}, gives=("closed", "cars", "own_tail"), least=tonnes_on, mass=lambda v: (.48 if v.decks == "two" else .28) * v.length + (.5 if v.top == "cover" else 0), fields=FIELDS,
              asks=("bed", "cab_roof", "cab_front", "cab_back", "gap", "frame_z", "wheels_at"), rails=lambda v: .30 * _wheels(v)[-1][1], ahead=lambda v: ends(v)[1], behind=lambda v: ends(v)[2], refuses=refuses,
              couplings=lambda v: {"drawbar": (-(v.length - .11), 0.0, round(min(load_of(v).floor[-1][1] - .165, .46) - v.frame_z, 4))} if v.hitch == "drawbar" else {})
