"""RIB, 9 m (task 0837c1, taken apart in 0890a): a deep V hull with a rubber tube round it; a console with jockey seats; a roll bar with radar and lamps."""
import numpy as np

from .. import fit as F, hull as H
from ..cabin import Cabin
from ..model import Model
from ..ship_forms import Plan
from ..ship_frame import Number, Thing, shifted
from ...vehicles.kit import LEVEL, rbox, tube
from ._boat import SMALL, Tools, house, hull

STERN, BOW, FLOOR = -3.95, 4.35, .26
HULL = (
    H.Line(((STERN, .0, -.50), (-1, .0, -.50), (1.4, .0, -.46), (3.0, .0, -.18), (4.0, .0, .30), (4.42, .0, .78)), 0, 3),
    H.Line(((STERN, .95, .0), (-1, .97, .0), (1.4, .84, .10), (3.0, .48, .36), (4.0, .16, .64), (4.44, .0, .84)), 0, 1),
    H.Line(((STERN, 1.02, .02), (-1, 1.04, .02), (1.4, .90, .12), (3.0, .54, .38), (4.0, .20, .66), (4.45, .0, .85)), 0, 1),
    H.Line(((STERN, 1.06, .46), (-1, 1.08, .46), (1.4, .96, .50), (3.0, .60, .66), (4.0, .24, .86), (4.47, .0, .98))),
)


def _ring(n=60):
    """The tube's middle from the port cone round the bow to the starboard one."""
    P = np.array([(-4.20, 1.21, .40), (-2, 1.23, .40), (0, 1.21, .42), (1.6, 1.10, .47), (2.9, .82, .60), (3.8, .47, .76), (4.25, .20, .87)])
    x = P[:, 0]
    q = -4.2 + (4.25 + 4.2) * np.linspace(0, 1, n) ** .8
    a = np.stack([q, H.curve(x, P[:, 1], q), H.curve(x, P[:, 2], q)], 1)
    nose = [(4.37, .10, .905), (4.42, 0, .92), (4.37, -.10, .905)]
    return np.concatenate([a, nose, a[::-1] * [1, -1, 1]])


def _cut(f, M):
    X, k = f.X, f.kb
    well = H.prism([(X(-3.35), -.93 * k), (X(1.3), -.88 * k), (X(2.7), -.52 * k), (X(3.4), -.22 * k), (X(3.4), .22 * k), (X(2.7), .52 * k), (X(1.3), .88 * k), (X(-3.35), .93 * k)], f.Z(FLOOR), 3)
    return M - well - H.prism([(X(-5) - 1, -.55), (X(-3.42), -.55), (X(-3.42), .55), (X(-5) - 1, .55)], f.Z(.36), 3)


def _bare(f, c, n, k):
    k[(np.abs(c[:, 1]) < .95 * f.kb) & (c[:, 2] > f.Z(FLOOR) - .02) & (c[:, 0] < f.X(3.45)) & (n[:, 2] < .5) & (c[:, 0] > f.X(-3.5))] = "house"


def _gear(v, f, t, parts, moves):
    R = np.array(t.P(_ring(16 if F.light() else 60)))
    n = len(R)
    r = np.full(n, .285)
    q = 2 if F.light() else 5
    r[:q] = np.linspace(.05, .27, q)
    r[-q:] = r[:q][::-1]
    keep, LEVEL[0] = LEVEL[0], "near"
    parts += [tube("TUBE", "tube", R, r, 10 if keep == "light" else 28)]
    out = np.gradient(R, axis=0)
    out = np.stack([out[:, 1], -out[:, 0], 0 * out[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    out *= np.sign(np.einsum("ij,ij->i", out, R * [1, 1, 0] - [-1.5, 0, 0]))[:, None]
    LEVEL[0] = keep
    band = slice(q + 2, n - q - 2)
    parts += F.fender(R[band] + out[band] * .265, .05, .13, out=out[band], name="RUBBING BAND")
    # seams of the tube, patches with handles, a grab line
    if not F.light():
        for i in (12, 24, 38, 52, n - 13, n - 25, n - 39, n - 53):
            d = R[i + 1] - R[i]
            parts += [F.cyl("TUBE SEAM", "black", R[i] - d / np.linalg.norm(d) * .035, R[i] + d / np.linalg.norm(d) * .035, .289, 28)]
        for s in (0, 1):
            ii = [int(k) if s == 0 else n - 1 - int(k) for k in np.linspace(8, 50, 9)]
            pts = []
            for a, b in zip(ii, ii[1:]):
                pa, pb = (R[k] + out[k] * -.13 + [0, 0, .262] for k in (a, b))
                pts += [pa, (pa + pb) / 2 + [0, 0, -.0] + out[a] * .06]
            parts += [tube("GRAB LINE", "rope", pts, .012, 6)] + [rbox("GRAB PATCH", "black", (.12, .10, .03), tuple(p), .012, 1) for p in pts[::2]]
    # the ends: a towing eye, the anchor locker, cleats
    for s in (1, -1):
        parts += F.cleat(t.A(-3.62, s * .80, .47))
    parts += [t.box("BOW LOCKER", "house", (.95, .62, .36), (2.35, 0, FLOOR + .17), .06, 2), t.box("BOW LID", "grit", (.80, .52, .02), (2.35, 0, FLOOR + .36), .008, 1)] + F.cleat(t.A(3.05, 0, FLOOR + .36), 90)
    parts += F.hatch(t.A(1.45, 0, FLOOR - .03), .5, .5)
    if not F.light():
        for s in (1, -1):
            place = lambda a, b, s=s, y=f.edge(f.X(-1.6)) - f.edge0(-1.6): ((f.X(-1.6) - s * a, s * (1.225 + y + .297 * np.cos(.55 + b / .29)), .405 + f.top(f.X(-1.6)) - f.top0(-1.6) + .297 * np.sin(.55 + b / .29)), (0, s * np.cos(.55 + b / .29), np.sin(.55 + b / .29)))   # noqa: E731
            parts += F.letters(v.name, .13, place, name="NAME")


def _console(v, t, parts, moves, lamps):
    c = Cabin([t.ring(FLOOR, ((-.35, -.52), (.62, -.52), (.80, -.36), (.80, .36), (.62, .52), (-.35, .52))), t.ring(FLOOR + .72, ((-.35, -.52), (.58, -.52), (.74, -.36), (.74, .36), (.58, .52), (-.35, .52))),
               t.ring(FLOOR + 1.12, ((-.02, -.50), (.36, -.50), (.48, -.36), (.48, .36), (.36, .50), (-.02, .50)))], .06, thick=.03)
    parts += c.parts()
    scr = [(.46, .50, 1.36), (.60, .30, 1.36), (.60, -.30, 1.36), (.46, -.50, 1.36)]
    tp = [(.10, .46, 1.86), (.22, .28, 1.90), (.22, -.28, 1.90), (.10, -.46, 1.86)]
    for a, b, d, e in zip(scr, scr[1:], tp[1:], tp):
        nn = np.cross(np.subtract(b, a), np.subtract(e, a))
        nn = nn / np.linalg.norm(nn) * .006
        VV = np.array([np.add(p, k * nn) for k in (-1, 1) for p in (a, b, d, e)])
        parts += H.faces(H.m3.Manifold.hull_points(VV.tolist()), "WINDSCREEN", lambda q, m: np.full(len(q), "clear", object), 20)
    parts += [tube("SCREEN FRAME", "alu", F._soft(t.P([(.30, .56, 1.30), (.02, .52, 1.96), (.14, .30, 2.00), (.14, -.30, 2.00), (.02, -.52, 1.96), (.30, -.56, 1.30)]), .08), .017, 8)]
    parts += F.turned(F.wheel((0, 0, 0), .18, 25), t=(-.24, .22, 1.14)) + [t.box("THROTTLE", "black", (.12, .10, .10), (-.12, -.16, 1.36), .02, 1), F.cyl("THROTTLE", "chrome", t.A(-.12, -.16, 1.38), t.A(-.16, -.16, 1.55), .012, 8)]
    parts += [t.box("SCREEN", "screen", (.03, .36, .23), (.02, .14, 1.52), .01, 1), t.box("SCREEN", "screen", (.03, .22, .18), (.02, -.24, 1.49), .01, 1)]
    for k in range(int(v.seats)):
        for y in (.36, -.36):
            parts += F.turned(F.jockey((0, 0, 0), l=.88), t=(-.95 - 1.05 * k, y, FLOOR))
    lamps += [F.nav(parts, "side.L", "side_red", t.A(.10, .34, 2.03), d=.06, h=.07), F.nav(parts, "side.R", "side_green", t.A(.10, -.34, 2.03), d=.06, h=.07)]


def _bar(v):
    t, parts, moves, lamps = Tools(lambda x, y, z: (x, y, z)), [], {}, []
    parts += [tube("ROLL BAR", "alu", F._soft(t.P([(-3.15, .84, .30), (-3.30, .80, 1.90), (-3.42, .50, 2.22), (-3.42, -.50, 2.22), (-3.30, -.80, 1.90), (-3.15, -.84, .30)]), .18), .032, 10)]
    parts += [tube("ROLL BAR", "alu", t.P([(-2.70, s * .84, .30), (-3.32, s * .77, 1.80)]), .024, 8) for s in (-1, 1)] + [t.box("RADAR SHELF", "alu", (.42, .50, .02), (-3.38, 0, 2.26), .006, 1)]
    parts += F.dome(t.A(-3.36, 0, 2.27), .22, .20) + F.whip(t.A(-3.42, .46, 2.24), 1.7, lean=.35) + F.whip(t.A(-3.42, -.46, 2.24), 1.1, lean=.2)
    parts += [tube("MAST", "alu", t.P([(-3.44, .26, 2.2), (-3.46, .26, 2.74)]), .016, 8)]
    lamps += [F.nav(parts, "around", "round_white", t.A(-3.46, .26, 2.80), function="mast", d=.07, h=.09)]
    lamps += [F.flood(parts, "flood.aft", t.A(-3.44, -.30, 2.30), (-1, 0, -.6), .14, .09)]
    p, mv = F.search(parts, "search", t.A(-3.38, -.12 + .5, 2.24), .07)
    lamps.append(p)
    moves.update(mv)
    return shifted(Model(parts, (), lamps, moves), (3.1, 0, -FLOOR))


PLAN = Plan(HULL, .46, cut=_cut, fine=(22, 44), spots={"engine": ((STERN + .02, .34, .42, .95, .42), (STERN + .02, -.34, .42, .95, .42))}, main=(-3.5, 3.2), floor=FLOOR, bare=_bare)
MODULES = (
    hull("rubber_tube", "Rubber boat: a V hull in a rubber tube", PLAN, _gear, (.26, .27, .47, .73, 0), None, 0, family="tube", ships=(5, 14), rooms=lambda v: ((v.length / 2 - 2.33, v.length / 2 - 1.36, -.33, .33, .0, .7),)),
    house("console", "Console with a windscreen and jockey seats", _console, (-2.5, .82), 1.2, FLOOR, lambda v: ((-.4 - 1.05 * (v.seats if v else 2), -.4, -.62, .62, FLOOR, 1.35), (-.4, .82, -.6, .6, FLOOR, 2.12)), .45, (.3, 1.75), ships=(5, 14),
          fields=(Number("seats", "Pairs of seats", 1, 4, 1, "", True, "House"),), extra=lambda v: 1.05 * (v.seats - 2), auto={"seats": lambda f: max(1, min(4, int((f["length"] - 4.3) / 1.9)))},
          logo=[((.12, s * .53, .62), (0, s, 0), .5, .25) for s in (-1, 1)]),
    Thing("roll_bar", "Roll bar with radar and lamps", _bar, where="aft", ships=(5, 14), close=False, mass=.06, size=lambda v: (.85, 1.76, 3.7), rooms=lambda v: ((-.45, .45, -.88, .88, 0, 2.05), (-.75, .1, -.6, .6, 2.05, 3.69))),
)
