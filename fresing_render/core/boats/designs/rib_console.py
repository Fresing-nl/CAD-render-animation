"""RIB, 9 m: a deep V hull with a rubber tube round it, a console with a windscreen, four jockey seats, two outboards (task 0837c1)."""
from dataclasses import replace

import numpy as np

from ...vehicles.kit import LEVEL, rbox, tube
from ...vessel_kinds import BY_KEY
from .. import fit as F, hull as H, shared as S
from ..cabin import Cabin, Ring
from ..model import Model
from ..spec import Design, Size

STERN, BOW, FLOOR = -3.95, 4.35, .26
HULL = (
    H.Line(((STERN, .0, -.50), (-1, .0, -.50), (1.4, .0, -.46), (3.0, .0, -.18), (4.0, .0, .30), (4.42, .0, .78)), 0, 3),
    H.Line(((STERN, .95, .0), (-1, .97, .0), (1.4, .84, .10), (3.0, .48, .36), (4.0, .16, .64), (4.44, .0, .84)), 0, 1),
    H.Line(((STERN, 1.02, .02), (-1, 1.04, .02), (1.4, .90, .12), (3.0, .54, .38), (4.0, .20, .66), (4.45, .0, .85)), 0, 1),
    H.Line(((STERN, 1.06, .46), (-1, 1.08, .46), (1.4, .96, .50), (3.0, .60, .66), (4.0, .24, .86), (4.47, .0, .98))),
)


def ring(n=60):
    """The tube's middle from the port cone round the bow to the starboard one."""
    P = np.array([(-4.20, 1.21, .40), (-2, 1.23, .40), (0, 1.21, .42), (1.6, 1.10, .47), (2.9, .82, .60), (3.8, .47, .76), (4.25, .20, .87)])
    x = P[:, 0]
    q = -4.2 + (4.25 + 4.2) * np.linspace(0, 1, n) ** .8
    a = np.stack([q, H.curve(x, P[:, 1], q), H.curve(x, P[:, 2], q)], 1)
    nose = [(4.37, .10, .905), (4.42, 0, .92), (4.37, -.10, .905)]
    return np.concatenate([a, nose, a[::-1] * [1, -1, 1]])


def make(sp, level="near"):
    M = H.solid(*H.loft(HULL, 0, 1, 22 if F.light() else 44))
    well = H.prism([(-3.35, -.93), (1.3, -.88), (2.7, -.52), (3.4, -.22), (3.4, .22), (2.7, .52), (1.3, .88), (-3.35, .93)], FLOOR, 3)
    M = M - well - S.box((-5, -3.42), (-.55, .55), (.36, 3))
    V, T = H.arrays(M)

    def inside(c, n, k):
        k[(np.abs(c[:, 1]) < .95) & (c[:, 2] > FLOOR - .02) & (c[:, 0] < 3.45) & (n[:, 2] < .5) & (c[:, 0] > -3.5)] = "house"
    parts = S.hull_parts(M, FLOOR, plain=inside)
    moves, lamps = {}, []
    R = ring(16 if F.light() else 60)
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
    parts += F.fender(R[band] + out[band] * .265, .05, .13, name="RUBBING BAND")
    # seams of the tube, patches with handles, a grab line
    if not F.light():
        for i in (12, 24, 38, 52, n - 13, n - 25, n - 39, n - 53):
            t = R[i + 1] - R[i]
            parts += [F.cyl("TUBE SEAM", "black", R[i] - t / np.linalg.norm(t) * .035, R[i] + t / np.linalg.norm(t) * .035, .289, 28)]
        for s in (0, 1):
            ii = [int(k) if s == 0 else n - 1 - int(k) for k in np.linspace(8, 50, 9)]
            pts = []
            for a, b in zip(ii, ii[1:]):
                pa, pb = (R[k] + out[k] * -.13 + [0, 0, .262] for k in (a, b))
                pts += [pa, (pa + pb) / 2 + [0, 0, -.0] + out[a] * .06]
            parts += [tube("GRAB LINE", "rope", pts, .012, 6)] + [rbox("GRAB PATCH", "black", (.12, .10, .03), p, .012, 1) for p in pts[::2]]
    # console and seats
    c = Cabin([Ring(FLOOR, ((-.35, -.52), (.62, -.52), (.80, -.36), (.80, .36), (.62, .52), (-.35, .52))), Ring(FLOOR + .72, ((-.35, -.52), (.58, -.52), (.74, -.36), (.74, .36), (.58, .52), (-.35, .52))),
               Ring(FLOOR + 1.12, ((-.02, -.50), (.36, -.50), (.48, -.36), (.48, .36), (.36, .50), (-.02, .50)))], .06, thick=.03)
    parts += c.parts()
    scr = [(.46, .50, 1.36), (.60, .30, 1.36), (.60, -.30, 1.36), (.46, -.50, 1.36)]
    tp = [(.10, .46, 1.86), (.22, .28, 1.90), (.22, -.28, 1.90), (.10, -.46, 1.86)]
    for a, b, d, e in zip(scr, scr[1:], tp[1:], tp):
        nn = np.cross(np.subtract(b, a), np.subtract(e, a))
        nn = nn / np.linalg.norm(nn) * .006
        VV = np.array([np.add(p, k * nn) for k in (-1, 1) for p in (a, b, d, e)])
        parts += H.faces(H.m3.Manifold.hull_points(VV.tolist()), "WINDSCREEN", lambda q, m: np.full(len(q), "clear", object), 20)
    parts += [tube("SCREEN FRAME", "alu", F._soft([(.30, .56, 1.30), (.02, .52, 1.96), (.14, .30, 2.00), (.14, -.30, 2.00), (.02, -.52, 1.96), (.30, -.56, 1.30)], .08), .017, 8)]
    parts += F.turned(F.wheel((0, 0, 0), .18, 25), t=(-.24, .22, 1.14)) + [rbox("THROTTLE", "black", (.12, .10, .10), (-.12, -.16, 1.36), .02, 1), F.cyl("THROTTLE", "chrome", (-.12, -.16, 1.38), (-.16, -.16, 1.55), .012, 8)]
    parts += [rbox("SCREEN", "screen", (.03, .36, .23), (.02, .14, 1.52), .01, 1), rbox("SCREEN", "screen", (.03, .22, .18), (.02, -.24, 1.49), .01, 1)]
    for x in (-.95, -2.0):
        for y in (.36, -.36):
            parts += F.turned(F.jockey((0, 0, 0), l=.88), t=(x, y, FLOOR))
    # a roll bar with lamps and radar at the stern
    parts += [tube("ROLL BAR", "alu", F._soft([(-3.15, .84, .30), (-3.30, .80, 1.90), (-3.42, .50, 2.22), (-3.42, -.50, 2.22), (-3.30, -.80, 1.90), (-3.15, -.84, .30)], .18), .032, 10)]
    parts += [tube("ROLL BAR", "alu", [(-2.70, s * .84, .30), (-3.32, s * .77, 1.80)], .024, 8) for s in (-1, 1)] + [rbox("RADAR SHELF", "alu", (.42, .50, .02), (-3.38, 0, 2.26), .006, 1)]
    parts += F.dome((-3.36, 0, 2.27), .22, .20) + F.whip((-3.42, .46, 2.24), 1.7, lean=.35) + F.whip((-3.42, -.46, 2.24), 1.1, lean=.2)
    parts += [tube("MAST", "alu", [(-3.44, .26, 2.2), (-3.46, .26, 2.74)], .016, 8)]
    lamps += [F.nav(parts, "side.L", "side_red", (.10, .34, 2.03), d=.06, h=.07), F.nav(parts, "side.R", "side_green", (.10, -.34, 2.03), d=.06, h=.07),
              F.nav(parts, "around", "round_white", (-3.46, .26, 2.80), function="mast", d=.07, h=.09)]
    lamps += [F.flood(parts, "flood.aft", (-3.44, -.30, 2.30), (-1, 0, -.6), .14, .09)]
    p, mv = F.search(parts, "search", (-3.38, -.12 + .5, 2.24), .07)
    lamps.append(p)
    moves.update(mv)
    # the ends: engines on the transom, a towing eye, the anchor locker, cleats
    for s in (1, -1):
        got, mv = F.outboard((STERN + .02, s * .34, .42), "engine_" + "ps"[s < 0], .95)
        parts += got
        moves.update(mv)
        parts += F.cleat((-3.62, s * .80, .47))
    parts += [rbox("BOW LOCKER", "house", (.95, .62, .36), (2.35, 0, FLOOR + .17), .06, 2), rbox("BOW LID", "grit", (.80, .52, .02), (2.35, 0, FLOOR + .36), .008, 1)] + F.cleat((3.05, 0, FLOOR + .36), 90)
    parts += F.hatch((1.45, 0, FLOOR - .03), .5, .5)
    if sp["load"] == "gear":
        parts += [rbox("GEAR BOX", "orange", (.80, .55, .42), (1.50, 0, FLOOR + .23), .05, 2), rbox("GEAR LID", "black", (.82, .57, .05), (1.50, 0, FLOOR + .45), .02, 1), rbox("GEAR BAG", "canvas", (.75, .42, .34), (-2.85, 0, FLOOR + .17), .13, 3)]
    if not F.light():
        for s in (1, -1):
            place = lambda a, b, s=s: ((-1.6 - s * a, s * (1.225 + .297 * np.cos(.55 + b / .29)), .405 + .297 * np.sin(.55 + b / .29)), (0, s * np.cos(.55 + b / .29), np.sin(.55 + b / .29)))   # noqa: E731
            parts += F.letters(sp["name"], .13, place, name="NAME")
    return Model(parts, (V, T), lamps, moves, logo=[((.12, s * .53, .62), (0, s, 0), .5, .25) for s in (-1, 1)], deck=(1.0, 2.0, -.6, .6, FLOOR))


def floats(sp):
    return replace(BY_KEY["RIB"], length=8.7, beam=3.0, depth=1.0, lwl=7.4, bwl=1.95, draught=.5, below=.35, weight=2.9)


DESIGN = Design("rib_console", "RIB with a console", "small", lambda sp: Size(-4.9, 4.72, 3.05, 4.0, .85), make, floats, weight=3, scheme="ORANGE",
                about="The fast one beside every working ship: a rubber tube round a deep V hull, everybody astride a seat.")
