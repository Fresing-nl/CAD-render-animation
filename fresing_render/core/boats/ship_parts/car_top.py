"""What stands on a car carrier's top deck (task 0890b): the housings of the fans that blow the exhaust gas out of her car decks, in rows along both edges, the ways down, her funnel;
and the cars and louvres that are repeated inside and on her side."""
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..model import Model
from ..ship_frame import Deck, Field, Number, Option, Thing, Unit
from .deck_things import SIDE, X

E = np.array
G = "On deck"
KINDS = ("hatch", "saloon", "estate", "suv", "small")
TONES = ("white", "silver", "anthracite", "night_blue", "steel_blue", "red")


def _fan_box(v):
    """A fan's housing: louvres over the side, a hood, a door, a lifting eye, its foot on a coaming. It looks along +x."""
    l, w, h = 1.15, v.wide / 2, v.high
    if K.light():
        return Model([PL.slab("FAN HOUSING", "upper", -l, l, -w, w, 0, h, 0)])
    out = [PL.slab("FAN COAMING", "upper", -l + .08, l - .08, -w + .08, w - .08, 0, .25, 0)]
    if v.kind == "louvre":
        t, z0, z1 = .06, .55, h - .30
        out += [PL.slab("FAN HOUSING", "upper", -l, l - .30, -w, w, .22, h, .04), PL.slab("FAN HOUSING", "upper", l - .32, l, -w, w, .22, z0, .02), PL.slab("FAN HOUSING", "upper", l - .32, l, -w, w, z1, h, .02),
                *[PL.slab("FAN HOUSING", "upper", l - .32, l, *sorted((s * w, s * (w - .14))), z0, z1, .01) for s in (-1, 1)], PL.slab("FAN DARK", "dark", l - .31, l - .295, -w + .1, w - .1, z0, z1, 0)]
        n = 5 if PL.plain() else 9
        for i in range(n):
            z = z0 + (i + .5) / n * (z1 - z0)
            P = E([(l - .24, z + .09), (l - .03, z - .07), (l - .03, z - .07 - t / 2), (l - .24, z + .09 - t / 2)])
            out.append(K.side("FAN LOUVRE", "upper", [tuple(p) for p in P], -w + .13, w - .13))
    else:                                                               # a drum on its side with a mesh
        out += [PL.slab("FAN HOUSING", "upper", -l, l - .5, -w, w, .22, h * .72, .04), PL.cyl("FAN DRUM", "upper", (-.15, 0, h * .55), (l, 0, h * .55), min(w, h * .43), 28, bevel=.03), PL.cyl("FAN DARK", "dark", (l - .02, 0, h * .55), (l + .004, 0, h * .55), min(w, h * .43) - .09, 24)]
        r = min(w, h * .43) - .09
        out += [PL.slab("FAN MESH", "steel", l, l + .02, -np.sqrt(r * r - q * q), np.sqrt(r * r - q * q), h * .55 + q - .015, h * .55 + q + .015, 0) for q in np.linspace(-r * .85, r * .85, 5 if PL.plain() else 11)]
    out += [PL.slab("FAN HOOD", "upper", -l - .05, l + .12, -w - .05, w + .05, h if v.kind == "louvre" else h * .72, (h if v.kind == "louvre" else h * .72) + .07, .02), PL.slab("FAN HATCH", "upper", -.45, .35, w, w + .05, .5, 1.5, .02), PL.cyl("FAN CABLE", "gear", (-l + .2, -w - .04, .2), (-l + .2, -w - .04, 1.1), .03, 6)]
    if not PL.plain():
        out += [PL.slab("FAN CABLE BOX", "gear", -l + .06, -l + .36, -w - .16, -w, 1.05, 1.45, .02), *[PL.tube("FAN EYE", "steel", [(x + .09 * np.cos(a), 0, (h if v.kind == "louvre" else h * .72) + .07 + .09 * np.sin(a)) for a in np.linspace(0, np.pi, 6)], .018, 5) for x in (-.7, .5)]]
    return Model(out)


def _side_vent(_v):
    """A louvre in the plates, .7 m wide, looking along +x."""
    if K.light():
        return Model([PL.slab("SIDE VENT", "dark", 0, .012, -.33, .33, -.21, .21, 0)])
    out = [PL.slab("SIDE VENT", "dark", 0, .012, -.34, .34, -.22, .22, 0)] + [PL.slab("SIDE VENT FRAME", "upper", 0, .05, *y, *z, .0) for y, z in (((-.40, .40), (.22, .28)), ((-.40, .40), (-.28, -.22)), ((-.40, -.34), (-.22, .22)), ((.34, .40), (-.22, .22)))]
    return Model(out + [K.side("SIDE VENT BLADE", "upper", [(.012, z + .05), (.045, z - .01), (.045, z - .025), (.012, z + .035)], -.34, .34) for z in ((-.12, 0, .12) if PL.plain() else (-.165, -.10, -.035, .03, .095, .16))])


MATS = {"paint": None, "panel": "black", "glass": "frit", "tyre": "rubber", "rim": "alu", "lamp": "white", "plate": "white", "dark": "dark", "red": "red", "steel": "steel", "white": "white"}


def _parked_car(v):
    """A car of no make as it stands on her decks: ``core/car_park_cars``' until the vehicles' own passenger cars (task 0836e3) are chosen; then this one function changes."""
    from ... import car_park_cars as C, car_park_shapes as CS
    m = C.shape(v.kind, not K.light())
    got = {}
    for P, k, s in zip(m.co, m.mat, m.smooth):
        V, T = got.setdefault((CS.KINDS[k], bool(s)), ([], []))
        n = len(V)
        V += [tuple(p) for p in P]
        T += [(n, n + i, n + i + 1) for i in range(1, len(P) - 1)]
    out = []
    for (kind, smooth), (V, T) in got.items():
        mat = MATS.get(kind, "dark") or v.tone
        from ...vehicles.kit import weld
        V, T = weld(E(V, float), E(T, int), 1e-4)
        out.append(part("PARKED CAR", mat, V, T, 50 if smooth else 20))
    return Model(out)


# ------------------------------------------------------------------------------------------------- the deck
def _rows(v) -> list:
    """The fans along both edges, in groups as the decks below them lie: [(x, y, turn, kind)]."""
    l, w, out = v.bed / 2, v.wide / 2, []
    step = v.fan + .55
    for s in (1, -1):
        x, k = l - 1.6 - v.fan / 2, 0
        while x > -l + v.fan / 2 + .4:
            group = 2 + int(3 * S.pick(k, s, 11))
            for _i in range(group):
                if x < -l + v.fan / 2 + .4:
                    break
                out.append((x, s * (w - 1.55), s * np.pi / 2, "drum" if S.pick(k, s, 5) > .8 else "louvre"))
                x -= step
            x -= 1.4 + 3.6 * S.pick(k, s, 7)
            k += 1
    return out


def _top(v):
    l, w = v.bed / 2, v.wide / 2
    parts, many, lamps = [], [], []
    rows = _rows(v) if v.fans != "none" else []
    if v.fans == "one":
        rows = [q for q in rows if q[1] > 0]
    for x, y, a, kind in rows:
        many.append(("fan_box", {"wide": v.fan, "high": v.fan_high, "kind": kind}, [(x, y, 0.0, a)]))
    if K.light():
        return Model(parts, many=K.gather(many))
    # the ways down: houses with a door, one in every hundred metres and one more
    n = max(2, round(v.bed / 38))
    for i in range(n):
        x, s = -l + (i + .5) / n * v.bed, (1, -1)[i % 2]
        y = s * .42 * w
        parts += [PL.slab("STAIR HOUSE", "upper", x - 1.7, x + 1.7, y - 1.2, y + 1.2, 0, 2.45, .04), PL.slab("STAIR HOUSE ROOF", "upper", x - 1.8, x + 1.8, y - 1.3, y + 1.3, 2.45, 2.55, .02), PL.slab("DOOR LAMP", "white", x - 1.86, x - 1.7, y - .15, y + .15, 2.2, 2.3, 0)]
        many += K.door((x - 1.7, y, 0), np.pi)
        parts += S.cabinet((x + .4, y - s * 1.2, .9), (.7, .25, .8), -s * 90)
    # pipes along the middle on their feet, a cable tray, covers, a raft and lamps
    for y, r, mat in ((-.9, .11, "red"), (-.55, .07, "steel"), (-.30, .07, "steel")):
        parts.append(PL.tube("DECK PIPE", mat, F.deck_run([(-l + .4, y, .42), (l - .6, y, .42)]), r, 8))
    parts += [PL.slab("PIPE FOOT", "gear", x - .04, x + .04, -1.1, -.15, 0, .34, 0) for x in np.arange(-l + 1, l - .5, 3.6 if not PL.plain() else 9)]
    parts.append(PL.slab("CABLE TRAY", "steel", -l + .4, l - .6, .25, .65, .30, .36, 0))
    many += [("deck_cover", {}, [(x, y, 0, 0.0) for x in np.arange(-l + 4, l - 3, 11.0) for y in (-.62 * w, .62 * w)])]
    for x in np.arange(-l + 8, l - 5, 24.0):
        parts.append(PL.tube("LAMP POST", "upper", [(x, 1.4, 0), (x, 1.4, 5.25)], .07, 8))
        lamps.append(F.flood(parts, f"flood.top.{len(lamps) + 1}", (x, 1.4, 5.2), (0, 0, -1.0), .5, .35))
        for y in (-1, 1):
            parts += [PL.cyl("FIRE HYDRANT", "red", (x + 3, y * (.42 * w + 2.9), 0), (x + 3, y * (.42 * w + 2.9), .9), .07, 8), PL.rbox("HOSE BOX", "red", (.8, .35, .7), (x + 3.8, y * (.42 * w + 2.9), .55), .03, 1)]
    q = [(-l + 1, l - 1, s * (.42 * w + 2.2) - .05, s * (.42 * w + 2.2) + .05) for s in (-1, 1)]
    # rails along the edge where no fan stands, rafts on their cradles, a few tall ventilators and an aerial: no two stretches alike
    for s in (1, -1):
        at = sorted(x for x, y, _a, _k in rows if y * s > 0)
        for a, b in zip([-l - v.fan / 2, *at], [*at, l + v.fan / 2]):
            if b - a > v.fan + 1.2:
                many += K.guard([(a + v.fan / 2 + .1, s * (w - .22), 0), (b - v.fan / 2 - .1, s * (w - .22), 0)])
        for x in (-.55 * l, .30 * l):
            for d in (-.9, .9):
                parts += F.raft((x + s * 3 + d, s * .26 * w, .45), 90)
                parts.append(PL.slab("RAFT CRADLE", "gear", x + s * 3 + d - .3, x + s * 3 + d + .3, s * .26 * w - .5, s * .26 * w + .5, 0, .16, 0))
        for x, h in ((-.78 * l, 1.5), (-.12 * l, 1.85), (.62 * l, 1.25)):
            parts += F.vent((x, s * .66 * w, 0), h, .34, 0, "upper")
    parts += [PL.cyl("WHIP AERIAL", "upper", (.44 * l, 2.6, 0), (.44 * l, 2.6, 9.0), .06, 8, r2=.02), PL.slab("AERIAL FOOT", "gear", .44 * l - .3, .44 * l + .3, 2.3, 2.9, 0, .3, .02)]
    parts += [PL.slab("WALK LINE", "mark", a, b, c, d, .004, .008, 0) for a, b, c, d in q]
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, many=K.gather(many)))


# ------------------------------------------------------------------------------------------------- the funnel
def _casing(v):
    """The engine's casing at one edge: a broad foot with louvres and doors, the funnel on it with a band and pipes, ladders, rails."""
    l, w, h, foot = v.long / 2, v.wide / 2, v.high, .36 * v.high
    parts, many = [], []
    W = S.Walls([(-l, -w), (l, -w), (l, w), (-l, w)], 0, foot - .08, r=.25)
    if not K.light():
        W.door(3, .5 * v.wide, .04)
        for x in (.28, .62):
            W.louvre(2, 2 * l * x, .7, 2.0, foot * .5)
            W.louvre(0, 2 * l * (1 - x), .7, 1.6, foot * .45)
    parts += W.parts()
    many += W.many
    parts += S.deck_plate([(-l, -w), (l, -w), (l, w), (-l, w)], foot, .14)
    many += K.guard([(-l + .1, -w + .1, foot), (l - .1, -w + .1, foot), (l - .1, w - .1, foot), (-l + .1, w - .1, foot), (-l + .1, -w + .1, foot)])
    fl, fw = .62 * l, w - 1.0
    P = [(-fl - .1 * l, -fw), (fl - .1 * l, -fw), (fl - .1 * l, fw), (-fl - .1 * l, fw)]
    import manifold3d as m3
    from ..hull import arrays
    for a, b, mat in ((foot, foot + .58 * (h - foot), "funnel"), (foot + .58 * (h - foot), foot + .80 * (h - foot), "band"), (foot + .80 * (h - foot), h, "funnel")):
        r = .55
        c = m3.CrossSection([S.ccw(P)]).offset(-r, m3.JoinType.Miter).offset(r, m3.JoinType.Round, circular_segments=8 if K.light() else 12 if PL.plain() else 32)
        V, T = arrays(c.extrude(b - a).translate([0, 0, a]))
        parts.append(part("FUNNEL", mat, V, T, 30))
    x0 = -.1 * l
    parts.append(PL.slab("FUNNEL TOP", "black", x0 - fl + .25, x0 + fl - .25, -fw + .25, fw - .25, h - .02, h + .03, 0))
    for x, y, r, up in ((-.45, 0, .42, 1.5), (.15, -.4, .24, 1.2), (.15, .4, .24, 1.2), (.62, -.3, .16, .9), (.62, .35, .13, .8)):
        a = (x0 + x * fl, y * fw, h - .1)
        parts.append(PL.tube("EXHAUST", "black", [a, (a[0], a[1], h + up * .6), (a[0] - .35, a[1], h + up)], r, 8 if K.light() else 18))
    if not K.light():
        for s in (-1, 1):
            parts += F.louvre((x0 - .1 * fl, s * (fw + .02), foot + .22 * (h - foot)), 2.0, .8, 90 * s, 6)
        parts += F.ladder((x0 + fl + .05, .4 * fw, foot), (x0 + fl + .05, .4 * fw, h))
        many.append(("hoop", {}, []))
        parts += S.cabinet((l, -.4 * w, .9), (.7, .25, .9), 0) + F.lifebuoy((l + .02, .45 * w, 1.2), (1, 0, 0))
    return PL.trimmed(Model(S._joined(parts), logo=[((x0, s * (fw + .02), foot + .34 * (h - foot)), (0, s, 0), 1.3 * fl, .34 * (h - foot)) for s in (1, -1)], many=K.gather([q for q in many if q[2]])))


FANS = Field("fans", "Fan housings", (Option("both", "Along both edges"), Option("one", "Along one edge"), Option("none", "None")), True, G)
MODULES = (
    Deck("car_top", "Fan housings and ways down", _top, asks=("bed", "wide"), weight=0, least=14, centred=True, whole=True, ships=(100, 280), size=lambda v: (v.bed, v.wide, .5), rooms=lambda v: ((-v.bed / 2, v.bed / 2, -v.wide / 2, v.wide / 2, 0, max(v.fan_high + .3, 2.7)), (-v.bed / 2, v.bed / 2, 1.0, 1.8, 0, 5.4), (.22 * v.bed - .3, .22 * v.bed + .3, 2.3, 2.9, 0, 9.1)),
         floor=lambda v: None, posts=lambda v: (), mass=lambda v: .05 * v.bed * v.wide, fields=(FANS, Number("fan", "Breadth of a housing", 1.4, 4, .1, "m", True, G), Number("fan_high", "Height of a housing", 1.2, 4, .1, "m", True, G)),
         auto={"fan": lambda f: float(np.clip(.013 * f["length"], 1.8, 3.2)), "fan_high": lambda f: float(np.clip(.0125 * f["length"], 1.7, 2.9))}),
    Thing("car_casing", "Funnel at the edge of the top deck", _casing, normal=1.1, where="edge", most=2, likes=.06, ships=(90, 290), weight=0, size=lambda v: (v.long, v.wide, v.high), rooms=lambda v: ((-v.long / 2 - .1, v.long / 2 + .4, -v.wide / 2, v.wide / 2, 0, v.high + 1.7),),
          mass=lambda v: .10 * v.long * v.wide * v.high, far="funnel", fields=(SIDE, X, Number("long", "Length", 5, 16, .1, "m", True, G), Number("wide", "Breadth", 3, 9, .1, "m", True, G), Number("high", "Height", 4, 16, .1, "m", True, G)),
          auto={"long": lambda f: float(np.clip(.050 * f["length"], 6, 12)), "wide": lambda f: float(np.clip(.15 * f["beam"], 3.6, 6)), "high": lambda f: float(np.clip(.042 * f["length"], 5.5, 10))}),
    Unit("fan_box", "Fan housing", _fan_box, fields=(Number("wide", "Breadth", 1, 5, .05), Number("high", "Height", 1, 5, .05), Field("kind", "Kind", (Option("louvre", "Louvres"), Option("drum", "Drum")))), size=lambda v: (2.6, v.wide, v.high)),
    Unit("deck_tube", "Lamp under a car deck's ceiling", lambda v: Model([PL.slab("TUBE LIGHT", "tube_light", -.65, .65, -.07, .07, -.04, .04, 0)]), size=lambda v: (1.3, .14, .08)),
    Unit("side_vent", "Louvre in her side", _side_vent, size=lambda v: (.1, .8, .6)),
    Unit("parked_car", "Car on a car deck", _parked_car, fields=(Field("kind", "Model", tuple(Option(k, k) for k in KINDS)), Field("tone", "Colour", tuple(Option(k, k) for k in TONES))), size=lambda v: (4.8, 2.1, 1.7)),
)
