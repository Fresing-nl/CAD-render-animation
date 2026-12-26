"""What the fast boats carry (task 0892c): a survey boat's sonar on a pole that swings down over her side, a mast with two satellite aerials for her place,
and the cargo on a crew vessel's working deck."""
import numpy as np

from .. import boat_kit as K, fit as F
from ..boat_kit import box, by, cyl, light
from ..model import Model, Move
from ..ship_frame import Field, Load, Number, Option, Thing
from ...vehicles import kit
from ...vehicles.kit import tube

E = np.array


def _pole(v):
    """Seen from amidships: +y = over the side. Its hinge lies at the deck's edge; at rest the pole lies along the rail, at work it stands in the water."""
    n, L = "sonar_pole", v.tall + v.deep + .42
    y, z = .62, .34
    down = v.rest == "work"
    out = [box("SONAR POLE BRACKET", "hull", (.46, .74, .04), (0, .30, .02), .006), box("SONAR POLE BRACKET", "hull", (.05, .70, .30), (-.17, .30, .19), .01), box("SONAR POLE BRACKET", "hull", (.05, .70, .30), (.17, .30, .19), .01),
           cyl("SONAR POLE PIN", "steel", (-.24, y, z), (.24, y, z), .035, by(20, 12, 6))]
    P = [cyl("SONAR POLE HUB", "steel", (0, y - .10, z), (0, y + .10, z), .11, by(28, 14, 8), node=n), cyl("SONAR POLE", "steel", (0, y, z + .55), (0, y, z - L + .35), .075, by(28, 14, 7), node=n),
         cyl("SONAR POLE FLANGE", "steel", (0, y, z - L + .33), (0, y, z - L + .37), .15, by(28, 14, 7), node=n), box("SONAR HEAD", "black", (.52, .26, .24), (0, y, z - L + .20), .05, node=n), box("SONAR FACE", "signal", (.46, .20, .03), (0, y, z - L + .07), .008, node=n),
         cyl("SONAR POLE GRIP", "signal", (0, y - .22, z + .50), (0, y + .22, z + .50), .022, by(14, 8, 5), node=n)]
    if not light():
        P += [tube("SONAR CABLE", "black", [(.085, y, z - L + .33), (.085, y, z - .2), (.10, y, z + .45), (.16, y - .10, z + .58)], .012, 6, node=n)]
        P += [cyl("SONAR POLE CLAMP", "steel", (0, y, z - L * q), (0, y, z - L * q + .03), .095, by(20, 12, 6), node=n) for q in (.25, .5, .75)]
    if not down:                                                                                  # swung up about the pin that lies across the boat's side
        out.append(box("SONAR POLE REST", "hull", (.06, .16, z - .06), (-L * .72, y - .10, (z - .06) / 2), .01))
        a = E([[0, 0, 1.], [0, 1., 0], [-1., 0, 0]])
        P = [q.moved(np.eye(3), (0, -y, -z), node=q.node).moved(a, (0, y, z), node=q.node) for q in P]
    return Model(K.dressed(K.seen(out + P)), moves={n: Move((0, y, z), (0, 1, 0), "turn", *((0.0, 90.0) if down else (-90.0, 0.0)), title="Sonar pole, up and down")})


def _pole_rooms(v):
    L = v.tall + v.deep + .42
    if v.rest == "work":
        return ((-.3, .3, -.10, .95, 0, 1.0), (-.32, .32, .42, .92, .34 - L, 0.0))
    return ((-L + .1, .95, .28, .95, 0.0, .62), (-.3, .3, -.10, .95, 0, .62))


def _aerials(v):
    """Two aerials far apart on one beam across a post: from them she knows where she is and where she heads."""
    h, w = v.high, .95
    out = [tube("AERIAL POST", "house", [(0, 0, 0), (0, 0, h)], .045, by(16, 9, 5)), box("AERIAL FOOT", "house", (.26, .26, .02), (0, 0, .01), .004), box("AERIAL BEAM", "house", (.07, 2 * w, .06), (0, 0, h), .01)]
    for s in (1, -1):
        out += [cyl("AERIAL", "white", (0, s * w, h + .03), (0, s * w, h + .11), .15, by(36, 18, 8), r2=.11), cyl("AERIAL", "white", (0, s * w, h - .02), (0, s * w, h + .03), .035, by(12, 8, 5))]
        out += [tube("AERIAL STAY", "house", [(0, s * .55, h - .02), (0, 0, h - .55)], .016, by(9, 6, 4))]
    return Model(K.dressed(K.seen(out)))


# --------------------------------------------------------------------------------------------- the crew vessel's cargo
def _rows(v):
    """[(kind, x, y)] from the fore end aft: containers side by side, then crates, then a rack of bottles."""
    out, x, k = [], v.bed / 2, 0
    n = max(1, int((v.wide + .1) / 2.64))
    while x + v.bed / 2 >= 3.3 and k < v.rows:
        kind = ("box", "crates", "box", "crates", "box")[k % 5]
        l = 3.0 if kind == "box" else 1.3
        out.append((kind, x - l / 2, n))
        x -= l + (.65 if kind == "box" else 1.0)
        k += 1
    return out


def _supply(v):
    out = []
    for r, (kind, x, n) in enumerate(_rows(v)):
        for i in range(n):
            y = (i - (n - 1) / 2) * 2.64
            if kind == "box":
                out += K.blocky(F.container((x, y, .09), turn=180, mat=("orange", "box", "white")[(i + r) % 3]), "CONTAINER CASTING", "CONTAINER POST")
                if not light():
                    out += [box("CONTAINER FOOT", "steel", (.18, .18, .055), (x + a * 1.40, y + b * 1.13, .062), .004) for a in (-1, 1) for b in (-1, 1)]
                    out += [tube("LASHING", "steel", [(x + a * 1.38, y + 1.24, 1.5), (x + a * .75, y + 1.32, .04)], .012, 6) for a in (-1, 1)] if n == 1 else []
            else:
                for j, q in enumerate((-.62, .62)):
                    out += K.crate((x, y + q, .035), 1.2, 1.0, .76, ("crate_blue", "crate_tan", "crate")[(i + j) % 3])
    return Model(K.dressed(K.seen(out)))


def _supply_size(v):
    R = _rows(v)
    return (v.bed if R else 0.0, 2.64 * max([n for *_q, n in R] or [0]) - .2, 2.72)


MODULES = (
    Thing("sonar_pole", "Sonar on a pole over the side", _pole, where="edge", asks=("tall", "draught"), ships=(12, 30), weight=0, likes=.95, over=True, size=lambda v: (.7, .75, 1.0), rooms=_pole_rooms, mass=lambda v: .12, high=lambda v: .2, limits=(9000, 3000, 300),
          far="gear", fields=(Field("rest", "It is", (Option("stowed", "Swung up along the rail"), Option("work", "Down in the water", .5)), True, "On deck"), Field("side", "Side", (Option("port", "Port"), Option("starboard", "Starboard")), True, "On deck"),
                              Number("deep", "How deep its head hangs", .8, 3.0, .05, "m", True, "On deck")), auto={"deep": lambda f: round(f["draught"] + .35, 2)}),
    Thing("survey_aerials", "Two satellite aerials on a beam", _aerials, where="aft", ships=(12, 30), weight=0, size=lambda v: (.35, 2.2, v.high + .15), mass=lambda v: .05, high=lambda v: v.high * .7, limits=(4000, 1500, 200), far="house",
          fields=(Number("high", "Height", 1.5, 4.0, .05, "m", True, "On deck"),), auto={"high": lambda f: 2.6}),
    Load("supply_cargo", "Containers and crates on the working deck", _supply, ships=(30, 80), weight=0, once=True, asks=("bed", "wide"), fields=(Number("rows", "Rows", 1, 8, 1, "", True, "Load"),), auto={"rows": lambda f: 3},
         size=_supply_size, mass=lambda v: sum(n * (2.6 if k == "box" else 1.0) for k, _x, n in _rows(v)), limits=(40000, 14000, 600)),
)
