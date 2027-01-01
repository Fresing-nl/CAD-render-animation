"""The wagon for steel coils (task 0905c2): a frame that is deeper between the bogies, five cradles across, a fixed wall at each end and three hoods of folded sheet that slide over each other.
Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.wagons import FULL, OVER, W
from . import _wagon as G
from ._kit import sized
from ._look import LIMITS, Look, drawn
from .gear_goods import along

C = "body"


def section(w, z, h, d=0.0):
    """Half of a hood's cross-section, ``d`` metres larger all round: foot, eaves, top's edge."""
    eave = z + .60 * (h - z)
    return [(w + d, z + .06 - d), (w + d, eave + .4 * d), (w - .56 + .7 * d, h - .06 + d)]


@drawn
def coils(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT",))
    L, z, h, w = v.length / 2, v.floor, v.high, v.wide / 2 - .055
    r, n = v.pick(.003, 0, 0), v.pick(9, 5, 4)
    mid, free = (v.front_x + v.rear_x) / 2, v.low / 2
    deep = min(.68, z - .45)
    low = [(-L, z - .30), (L, z - .30)]
    if free > 1.3:
        low[1:1] = [(mid - free - .35, z - .30), (mid - free + .75, z - deep), (mid + free - .75, z - deep), (mid + free + .35, z - .30)]
    Y = w - .06
    G.frame(s, v, Y, z, .3, low=low, cross=np.linspace(-L + .8, L - .8, 6), hang=.10)
    a = L - .26                                                          # the hoods reach from one end wall to the other
    long = 2 * a / 3
    roof = section(w, z, h - .05, .045)[-1][1] + .018    # uppermost sliding hood
    s.boxes.append(((2 * a, 2 * w, roof - z), (0, 0, (roof + z) / 2)))
    under = lambda x: float(np.interp(x, *np.array(low).T))                                                            # noqa: E731
    if v.near:
        for x in np.linspace(-L + .55, L - .55, max(5, round(2 * L / .95))):
            s.both(M.slab("SOLE BAR RIB", C, rect(x - .005, under(x) + .01, x + .005, z - .01, 0), SIDE, Y, Y + .075, 0))
        s.both(*[q.moved(t=(0, .040, 0)) for q in along(low, Y, .08, .012, "SOLE BAR FLANGE", C)])
    for k in (1, -1):
        wall(s, v, k, a, L, w, z, h, r, n)
    # ---- where the three hoods stand: (its middle, larger by)
    closed = v.hoods == "closed"
    at = {"closed": ((long, 0.0), (0.0, .045), (-long, 0.0)), "front": ((-long + .16, .045), (-long + .08, 0.0), (-long, -.045)), "rear": ((long - .16, .045), (long - .08, 0.0), (long, -.045))}[v.hoods]
    for i, (x, d) in enumerate(at):
        e = long / 2 + (.09 if closed and d else .0)
        hood(s, v, max(-a, x - e), min(a, x + e), w, z, h - .05, d, r, whole=closed or i == 0, seed=i)
    if v.near:                                                        # the rail the hoods run on
        s.both(M.slab("HOOD RAIL", C, rect(-L + .05, z - .015, L - .05, z + .035, 0), SIDE, w - .10, w + .085, r, seg=1), M.slab("HOOD RAIL", "castiron", rect(-L + .30, z + .035, L - .30, z + .055, 0), SIDE, w + .010, w + .030, 0))
    s.put(M.slab("DECK", "chassis", rect(-L + .05, -w + .05, L - .05, w - .05, 0), TOP, z - .03, z - .005, 0))
    if not closed:
        inside(s, v, a, w, z, h, -1 if v.hoods == "front" else 1, long, r, n)
    if v.near:
        letter(s, v, at, long, a, w, z, h, L, Y, under, closed)
    return s.ready()


def hood(s, v, x0, x1, w, z, h, d, r, whole=True, seed=0):
    """One hood: folded sheet on the sides, on the slope and on the flat top, a bow of flat steel at each end, a beam with rollers along its foot. Not ``whole``: only what shows of one inside another."""
    P = section(w, z, h, d)
    (y0, z0), (y1, z1), (y2, z2) = P
    foot = z0 + .16
    if whole or not v.near:
        for sgn in (1, -1):
            s.put(G.ribbed(v, "HOOD SIDE", C, x0 + .02, x1 - .02, (sgn * y0, foot), (sgn * y1, z1), .245, .050, .44, .13),
                  G.ribbed(v, "HOOD SLOPE", C, x0 + .02, x1 - .02, (sgn * y1, z1), (sgn * y2, z2), .150, .030, .36, .10))
        s.put(M.slab("HOOD TOP", C, [(-y2, z2 - .012), (y2, z2 - .012), (y2 * .5, z2 + .018), (-y2 * .5, z2 + .018)], FRONT, x0 + .02, x1 - .02, 0))
        s.both(M.slab("HOOD FOOT", C, rect(x0, z0 - .01, x1, foot + .02, 0), SIDE, y0 - .035, y0 + .012, r, seg=1), M.slab("HOOD EAVES", C, [(y1 + .010, z1 - .035), (y1 + .010, z1 + .012), (y1 - .02, z1 + .045), (y1 - .02, z1 - .035)], FRONT, x0, x1, 0))
        if v.near:
            for x in np.linspace(x0 + .5, x1 - .5, 3):
                s.both(M.slab("ROLLER COVER", C, rect(x - .11, z0 + .01, x + .11, z0 + .11, .008, 1), SIDE, y0 + .012, y0 + .034, r, seg=1))
    if v.near:
        o = [*P, *((-y, q) for y, q in P[::-1])]
        inner = [(y0 - .07, z0), (y1 - .07, z1 - .03), (y2 - .03, z2 - .07)]
        i = [*inner, *((-y, q) for y, q in inner[::-1])]
        o = [(y + np.sign(y) * .016, q + (.016 if k in (2, 3) else 0)) for k, (y, q) in enumerate(o)]
        for x in (x0, x1 - .055):
            s.put(M.slab("HOOD BOW", C, [*o, *i[::-1]], FRONT, x, x + .055, 0))


def wall(s, v, k, a, L, w, z, h, r, n):
    """The fixed wall at one end: a sheet with the hoods' outline, a post in the middle, ribs across, outside; a frame of shelves for the lashings beside it."""
    P = section(w - .02, z, h - .05, -.045)
    o = [*P, *((-y, q) for y, q in P[::-1])]
    x = k * (a - .02)
    s.put(M.slab("END WALL", C, o, FRONT, *sorted((x, x - k * .012)), 0), M.slab("END WALL", C, rect(-w + .06, z - .03, w - .06, z + .13, 0), FRONT, *sorted((x - k * .012, x - k * .020)), 0))
    if not v.near:
        return
    e = x + k * .15
    s.put(M.slab("END POST", C, rect(min(x, e), -.055, max(x, e), .055, 0), TOP, z, h - .08, r, seg=1, both=False))
    y1, z1 = P[1]
    for sgn in (1, -1):
        s.put(M.slab("CORNER POST", C, rect(min(x, x + k * .13), min(sgn * (w - .13), sgn * (w - .02)), max(x, x + k * .13), max(sgn * (w - .13), sgn * (w - .02)), 0), TOP, z, z1, r, seg=1, both=False),
              M.slab("SLOPE POST", C, [(sgn * y1, z1 - .02), (sgn * P[2][0], P[2][1]), (sgn * (P[2][0] - .10), P[2][1] - .02), (sgn * (y1 - .11), z1 - .06)], FRONT, *sorted((x, x + k * .13)), r, seg=1))
        for q in (z + .34, z1 - .02):
            s.put(M.slab("END RIB", C, [(x, q - .05), (x + k * .10, q - .05), (x + k * .10, q + .05), (x, q + .05)], SIDE, *sorted((sgn * .055, sgn * (w - .12))), r, seg=1))
        s.put(M.slab("LASH BOX", C, rect(min(sgn * (w - .55), sgn * (w - .13)), z + .40, max(sgn * (w - .55), sgn * (w - .13)), z + .60, 0), FRONT, *sorted((x + k * .10, x + k * .115)), 0))
        # the lever that locks the hood at the corner, yellow, its rod down to the foot
        y = sgn * (w + .035)
        X = k * (a + .02)
        s.put(tube("HOOD LEVER", "tap_yellow", [(X, y, z + .10), (X, y, z + .52), (X - k * .03, y + sgn * .02, z + .60)], .016, n), tube("HOOD LEVER", "tap_yellow", [(X - k * .03, y + sgn * .02, z + .58), (X - k * .16, y + sgn * .03, z + .62), (X - k * .40, y + sgn * .03, z + .80)], .017, n),
              M.slab("HOOD LOCK", "tap_yellow", rect(X - .05, z + .44, X + .05, z + .62, .02, 2), SIDE, *sorted((y - sgn * .02, y + sgn * .022)), v.pick(.005, 0, 0), seg=1), M.slab("HOOD LOCK", "castiron", rect(X - .05, z1 - .55, X + .05, z1 - .40, .015, 1), SIDE, *sorted((y - sgn * .03, y + sgn * .03)), r, seg=1))
    y = -k * (w - .30)
    s.put(tube("END HANDLE", "tap_yellow", [(x, y, z + .75), (k * (L - .05), y, z + .72), (k * (L - .05), y, z + .06)], .014, n))



def inside(s, v, a, w, z, h, k, long, r, n):
    """What shows when two of the three hoods' places are open: the cradles (wedges with wood on them), coils in some, the arms that hold them from the side."""
    five = [(2 * a - .5) * ((i + .5) / 5 - .5) for i in range(5)]
    g = np.random.default_rng(12)
    for i, x in enumerate(five):
        if k * x > a - long - .45:                                    # it is under the hoods
            continue
        d = .60
        for sgn in (1, -1):
            s.put(M.slab("CRADLE", C, [(x + sgn * .20, z), (x + sgn * (.20 + d), z + .34), (x + sgn * (.32 + d), z + .34), (x + sgn * (.32 + d), z)], SIDE, -w + .16, w - .16, r, seg=1))
            if v.near:
                t = np.arctan2(.34, d)
                off = np.array([-np.sin(t) * sgn, np.cos(t)]) * .03
                A, B = np.array([x + sgn * .24, z + .023]), np.array([x + sgn * (.18 + d), z + .33])
                for y in (-.80, -.27, .27, .80):
                    s.put(M.slab("CRADLE PAD", "rubber", [tuple(A), tuple(B), tuple(B + off), tuple(A + off)], SIDE, y - .16, y + .16, 0))
                    # (dark rubber on the slope)
        q, wide = g.uniform(.72, .92), g.uniform(1.25, 1.62)
        if v.near:
            s.put(M.slab("ARM RAIL", "chassis", rect(x + .80, -w + .17, x + .86, w - .17, 0), TOP, z + .338, z + .348, 0))
            for sgn in (1, -1):                                       # arms that swing against the coil's faces
                y = sgn * (wide / 2 + .005 if v.coils == "yes" else w - .42)
                s.put(M.slab("COIL ARM", "tap_yellow", [(x + .80, z + .35), (x + .90, z + .35), (x + .90, z + .62), (x + .86, z + 1.02), (x + .76, z + 1.02), (x + .76, z + .62)], SIDE, *sorted((y + sgn * .045, y + sgn * .115)), r, seg=1), M.slab("COIL PAD", "rubber", rect(x + .64, z + .72, x + .90, z + .96, .02, 1), SIDE, *sorted((y, y + sgn * .045)), r, seg=1),
                      M.slab("ARM FOOT", "tap_yellow", rect(x + .74, z + .34, x + .92, z + .37, .01, 1), SIDE, *sorted((y + sgn * .02, y + sgn * .26)), 0), M.slab("ARM FOOT", "tap_yellow", [(y + sgn * .115, z + .37), (y + sgn * .24, z + .37), (y + sgn * .115, z + .62)][::sgn], FRONT, x + .84, x + .86, 0))
        if v.coils == "yes":
            # it lies between the two slopes: how deep it sinks into the V
            t = np.arctan2(.34, d)
            zc = z + q / np.cos(t) - .20 * np.tan(t) + .03
            s.put([p.moved(t=(x, 0, zc)) for p in G.coil(v, q, wide, i, bare=("steel", "alu", "steel", "galv", "steel")[i])])


def letter(s, v, at, long, a, w, z, h, L, Y, under, closed):
    """Plates on the hoods' folds with number, tables and the owner's mark; small lines on the frame."""
    d = at[0][1]
    z1 = section(w, z, h - .05, d)[1][1]
    wide = min(1.5, long * .46)
    for k in (1, -1):
        hx, hd = (at[0] if k > 0 else at[2]) if closed else at[0]
        y = w + hd + .004
        for name, c, half, z0, zt in (("NUMBER PLATE", hx + k * (long / 2 - .20 - wide / 2), wide / 2, z + .36, z1 - .14), ("MARK PLATE", hx - k * (long / 2 - .22 - .55), .55, z + .72, z1 - .14)):
            s.put(M.slab(name, C, rect(c - half, z0, c + half, zt, .012, 1), SIDE, *sorted((k * (y - .05), k * y)), 0))
            if name == "MARK PLATE":
                s.logo.append((k, c, (z0 + zt) / 2 + .09, 2 * half - .12, min(.62, zt - z0 - .26), y + .002))
                G.owner(s, k, c, z0 + .12, y, high=(2 * half - .08) / 9, wide=2 * half - .08)
                continue
            left = c + k * (half - .07)
            G.load_table(s, k, left, zt - .33, y, (41, 50, 58, 67))
            G.number(s, k, c, zt - .50, y, high=min(.105, (2 * half - .14) / 8.6), wide=2 * half - .14)
            G.write(s, k, left, zt - .72, y, (0, .02, "SHIMMNS", .065), (.62, .02, f"{v.length + 1.24:.2f} M", .046))
            G.write(s, k, left, zt - .86, y, (0, 0, "22.0 T   5 COILS", .046))
            if z0 + .22 < zt - .90:
                G.inspection(s, k, left, z0 + .05, y)


MODULES = (
    Body("coils", "Coils under hoods", coils, version=2, says=("number", "name", "mark"), zone=0, weight=2, length=(9.0, 16.0, .01, 12.04), over=2.52, holds=lambda v: 6.2 * v.length, mass=lambda v: 1.05 * v.length, usual={**W, "body_across": 2.9, "body_bed": 1.17, "body_top": 3.95}, **OVER,
         **{**sized(FULL[:-1], fields=(Field("hoods", "Hoods", (Option("closed", "Closed"), Option("front", "Open at the front"), Option("rear", "Open at the rear"))), Field("coils", "Coils in it", (Option("yes", "Yes"), Option("no", "No"))))), "close": True}),
)
