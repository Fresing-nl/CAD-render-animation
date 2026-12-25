"""Landing craft, 11 m (task 0837c1, taken apart in 0890a): a flat well deck, a bow door that comes down on a beach, a small wheelhouse aft."""
import numpy as np

from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin
from ..model import Move
from ..ship_forms import Plan
from ...vehicles.kit import Part, rbox, tube
from ._boat import SMALL, house, hull

STERN, BOW, FLOOR, GUN = -5.95, 5.35, .42, 1.30
HULL = (
    H.Line(((STERN, .0, -.55), (0, .0, -.58), (2.6, .0, -.50), (4.4, .0, -.16), (BOW, .0, .16)), 0, 2),
    H.Line(((STERN, 1.62, -.28), (0, 1.62, -.30), (2.6, 1.58, -.20), (4.4, 1.46, .06), (BOW, 1.36, .28)), 0, 1),
    H.Line(((STERN, 1.80, .10), (0, 1.80, .10), (2.6, 1.77, .16), (4.4, 1.66, .34), (BOW, 1.54, .52)), 0, 1),
    H.Line(((STERN, 1.88, GUN), (0, 1.88, GUN), (2.6, 1.87, 1.34), (4.4, 1.82, 1.46), (BOW, 1.76, 1.56))),
)


def _cut(f, M):
    X, w = f.X, f.kb
    M = M - H.prism([(X(-5.05), -1.66 * w), (X(4.4), -1.52 * w), (X(6.5), -1.40 * w), (X(6.5), 1.40 * w), (X(4.4), 1.52 * w), (X(-5.05), 1.66 * w)], f.Z(FLOOR), 5)
    M = M - H.side_prism([(X(4.0), f.Z(FLOOR)), (X(6.5), f.Z(FLOOR - .10)), (X(6.5), f.Z(FLOOR + .5)), (X(4.0), f.Z(FLOOR + .5))], -1.40 * w, 1.40 * w)
    return M - S.box((X(-7) - 1, X(-5.05)), (-1.30 * w, 1.30 * w), (f.Z(.95), 5))


def _bare(f, c, n, k):
    k[(k == "hull") & (np.abs(c[:, 1]) < 1.70 * f.kb) & (c[:, 2] > f.Z(FLOOR) - .05) & (n[:, 1] * c[:, 1] < -.2)] = "alu"                 # the well's walls
    k[(k == "deck") & (c[:, 2] > f.Z(1.2))] = "alu"


def _gear(v, f, t, parts, moves):
    edge, top = f.edge0, f.top0
    xs = np.linspace(STERN + .02, BOW - .05, 10 if F.light() else 24)
    parts += F.both(F.fender(t.P([(x, edge(x), top(x) - .09) for x in xs]), .11, .15)) + F.both(F.fender(t.P([(x, 1.80 + .015, .42) for x in np.linspace(STERN + .05, 1.6, 8)]), .07, .10))
    if not F.light():
        for x in np.linspace(-1.6, 4.14, t.n(8)):
            w = float(np.interp(x, [-5.05, 4.4], [1.66, 1.52]))
            parts += F.both([t.box("WELL FRAME", "alu", (.06, .07, top(x) - FLOOR - .06), (x, w - .03, (top(x) + FLOOR) / 2 - .02), .012, 1)])
        for x in np.linspace(-1.4, 3.4, t.n(4)):
            for y in (-1.05, 1.05):
                parts += [tube("LASHING RING", "steel", t.P([(x + .05 * np.cos(t), y + .05 * np.sin(t), FLOOR + .012) for t in np.linspace(0, 2 * np.pi, 13)[:-1]]), .009, 6, closed=True), F.cyl("LASHING POT", "dark", t.A(x, y, FLOOR - .001), t.A(x, y, FLOOR + .003), .075, 18)]
    # the bow door: hinged at the floor, held by two chains
    a, lean = np.array(t.A(BOW + .02, 0, FLOOR - .08)), np.radians(80)
    d, nn = np.array([np.cos(lean), 0, np.sin(lean)]), np.array([np.sin(lean), 0, -np.cos(lean)])
    L, W = 1.72, 2.76 + 2 * (f.edge(f.bow) - edge(BOW))

    def door(name, mat, u0, u1, y0, y1, t0, t1):
        p = rbox(name, mat, (u1 - u0, y1 - y0, t1 - t0), ((u0 + u1) / 2, (y0 + y1) / 2, (t0 + t1) / 2), .008, 1, node="bow_door")
        X = np.stack([d, [0, 1, 0], nn * -1], 1)
        f = np.linalg.det(X)
        q = Part(p.name, p.mat, p.V @ X.T + a, p.T if f > 0 else p.T[:, ::-1], None if p.N is None else (p.N if f > 0 else p.N[:, ::-1]) @ X.T, "bow_door")
        return q
    parts += [door("BOW DOOR", "hull", 0, L, -W / 2, W / 2, -.035, .035)]
    parts += [door("BOW DOOR BEAM", "hull", 0, L, y - .04, y + .04, -.10, -.03) for y in (-1.30, -.65, 0, .65, 1.30)] + [door("BOW DOOR BEAM", "hull", u - .04, u + .04, -W / 2, W / 2, -.10, -.03) for u in (.04, .86, L - .04)]
    parts += [door("BOW DOOR GRIP", "alu", u - .012, u + .012, -1.2, 1.2, .03, .055) for u in np.arange(.15, L, .21)] + [door("BOW DOOR LIP", "rubber", L, L + .07, -1.3, 1.3, -.05, .03)]
    moves["bow_door"] = Move(tuple(a), (0, 1, 0), "turn", 0, 100, title="Bow door")
    for s in (-1, 1):
        parts += [tube("DOOR HINGE", "steel", [a + [0, s * y, 0] for y in (.9, 1.25)], .035, 10)]
        parts += [t.box("DOOR POST", "alu", (.16, .16, .62), (4.95, s * 1.60, 1.78), .03, 2), F.cyl("DOOR SHEAVE", "steel", t.A(4.95, s * 1.50, 2.02), t.A(4.95, s * 1.56, 2.02), .09, 18)]
        e = a + d * (L - .12) + [0, s * 1.28, 0]
        parts += [tube("DOOR WIRE", "rope", [t.A(4.95, s * 1.53, 2.11), tuple(e)], .010, 6), tube("DOOR WIRE", "rope", t.P([(4.95, s * 1.53, 2.11), (1.5, s * 1.60, 1.42), (-1.2, s * 1.62, 1.36)]), .010, 6)]
        parts += F.rail(t.P([(2.0, s * 1.70, top(2.0)), (-1.6, s * 1.76, GUN)]), .55, (.28,), 1.2, .018)
        parts += F.bitts(t.A(4.2, s * 1.68, top(4.2)), 0, .24, .042) + F.bitts(t.A(-5.6, s * 1.62, GUN), 0, .24, .042)
    for s in (-1, 1):
        parts += [F.cyl("EXHAUST", "steel", t.A(STERN + .05, s * 1.35, .42), t.A(STERN - .10, s * 1.35, .41), .06, 14)]
    parts += F.hatch(t.A(-5.5, 0, .93), .9, .7) + F.anchor(t.A(-1.9, 1.35, FLOOR + .02), 70, .8)


def _house(v, t, parts, moves, lamps):
    z0, z1, z2 = FLOOR, 1.62, 2.72
    c = Cabin([t.ring(z0, ((-4.65, -1.12), (-2.35, -1.12), (-2.35, 1.12), (-4.65, 1.12))), t.ring(z1, ((-4.65, -1.12), (-2.35, -1.12), (-2.35, 1.12), (-4.65, 1.12))),
               t.ring(z2, ((-4.60, -1.04), (-2.62, -1.04), (-2.62, 1.04), (-4.60, 1.04)))], .07, thick=.045)
    c.row(1, 0, 2, .06, .88, .05, .05)
    c.row(1, 2, 2, .06, .88, .05, .05)
    c.row(1, 1, 2, .06, .88, .04, .04)
    c.window(1, 3, .08, .06, .40, .88)
    c.door(0, 3, .72, .72, 1.85, title="Wheelhouse door")
    parts += c.parts()
    moves.update(c.moves)
    parts += [t.box("WHEELHOUSE ROOF", "house", (2.45, 2.45, .09), (-3.55, 0, z2 + .03), .04, 2)]
    if not F.light():
        parts += F.helm(-2.52, .2, z0 + .02, 1.5, (0,), .8)
    r = z2 + .08
    parts += [tube("MAST", "alu", F._soft(t.P([(-4.35, .62, r), (-4.45, .5, r + .8), (-4.45, -.5, r + .8), (-4.35, -.62, r)]), .12), .03, 10), tube("MAST", "alu", t.P([(-4.45, 0, r + .8), (-4.47, 0, r + 1.75)]), .022, 8), t.box("RADAR SHELF", "alu", (.4, .46, .02), (-4.36, 0, r + .84), .006, 1)]
    parts += F.dome(t.A(-4.30, 0, r + .85), .22, .20) + F.whip(t.A(-4.45, .42, r + .8), 1.9, lean=.2) + F.horn(t.A(-2.75, .5, r + .08))
    lamps += S.lights(parts, t.A(-3.0, 1.22, z2 - .02), t.A(-4.36, .36, r + .90), t.A(-4.80, 0, z2 - .06), t.A(-4.47, 0, r + 1.84))
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.fore.{s}", t.A(-2.45, s * .95, r + .10), (1, 0, -.5), .18, .11)]
    lamps += [F.flood(parts, "flood.aft", t.A(-4.75, .5, r + .10), (-1, 0, -.6), .18, .11)]
    p, mv = F.search(parts, "search", t.A(-2.9, -.55, r), .10)
    lamps.append(p)
    moves.update(mv)
    parts += F.lifebuoy(t.A(-3.5, 1.19, 1.12), (0, 1, 0), .26) + F.lifebuoy(t.A(-3.5, -1.19, 1.12), (0, -1, 0), .26)


PLAN = Plan(HULL, GUN, cut=_cut, fine=(16, 30), spots={"jet": tuple((STERN + .02, s * .85, -.12, .207, .3) for s in (1, -1))}, main=(-4.9, 4.4), floor=FLOOR, bare=_bare)
MODULES = (
    hull("bow_door", "One hull with a bow door", PLAN, _gear, (.10, .42, .11, .9, 0), (2.7, .70), .50, (-5.2,), .30, .13, ships=SMALL, top=0.0),
    house("small_wheelhouse", "Small wheelhouse", _house, (-4.65, -2.35), 2.45, FLOOR, ((-4.95, -2.2, -1.32, 1.32, FLOOR, 3.0), (-4.95, -2.4, -1.25, 1.25, 3.0, 5.51)), .8, (-2.4, 2.2), ships=(8, 24), long=(2.0, 4.2, PLAN.size[0]), cut=-4.0,
          logo=[((-3.5, s * 1.13, 1.0), (0, s, 0), 1.3, .36) for s in (-1, 1)]),
)
