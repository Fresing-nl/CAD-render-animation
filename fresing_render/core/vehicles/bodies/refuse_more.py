"""Other refuse collectors (0894e; the owner's wish of 29 Dec 2026): the side loader whose arm takes bins from the kerb, the front loader that swings its container over the cab, the
one with a loader crane for underground containers, the turning drum. The rear loader and the tail the last two share: ``refuse.py``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..modular import Fact, Values
from ..paint import Ready
from ..truck_frame import Body, Field, Option
from . import refuse as RF
from ._open import GUARDED, OVER_THE_REAR
from ._special import SUB, bar, loft
from ._vessel import section, within, wrapped, zones
from ._works import Part, auto_smooth, facing, math, noise, np, rect, rounded, turn
from .glass_bank import TALL as BANK, pit, rigging

O = Option
FACTS = {"nose": Fact("how far the cab's front stands before the body's front wall, metres", lambda lay: lay.seam.front - lay.body_front, 2.2)}
BIN = {"green": "mark_green", "grey": "grey", "blue": "mark_blue", "brown": "bin_brown"}
USED = Field("used", "Dirt of work", (O("worked", "Some", 6), O("new", "None: new", 2), O("dirty", "Much", 2)))


def bag(b, at, r, seed, mat="black"):
    """A tied rubbish bag: a lump with folds."""
    rng = np.random.default_rng(seed)
    n, m = b.v.pick(12, 6, 4), b.v.pick(7, 4, 3)
    a, h = np.meshgrid(np.linspace(0, 2 * math.pi, n + 1)[:-1], np.linspace(.06, 1, m) * math.pi * .97, indexing="xy")
    k = r * (1 + .22 * (noise(np.cos(a) * 1.7 + seed, h * 1.6 + np.sin(a), seed) - .5) * 2)
    P = np.stack([k * np.sin(h) * np.cos(a), k * np.sin(h) * np.sin(a), k * np.cos(h) * .82], 2)
    t = rng.uniform(0, 6.28)
    with b.set_at(at, turn("z", math.degrees(t)) @ turn("x", rng.uniform(-50, 50))):
        b.add(loft("RUBBISH BAG", mat, P[::-1], True, 70))
        b.pipe("BAG NECK", mat, [(0, 0, r * .72), (0, .01, r * 1.02)], r * .13, 6) if b.close else None


def pile(b, d, y, z, seed=1, bags=14, amount=1.0):
    """Rubbish in a hopper: a rough heap, bags and boxes on it."""
    n, k = b.v.pick(24, 9, 3), b.v.pick(24, 9, 3)
    D, Y = np.meshgrid(np.linspace(*d, n), np.linspace(*y, k), indexing="ij")
    H = z + amount * (.16 * np.exp(-((D - sum(d) / 2) / (d[1] - d[0]) * 2.2) ** 2 - (Y / 1.0) ** 2) + (noise(D * 4, Y * 4, seed) - .5) * .20)
    P = np.stack([-D, Y, H], 2)
    low = P.copy()
    low[..., 2] = z - .25
    b.add(loft("RUBBISH", "soil", np.concatenate([P, low[:, ::-1]], 1), True, 60))
    rng = np.random.default_rng(seed)
    for q in range(bags if b.close else bags // 3 if b.near else 0):
        r = rng.uniform(.12, .21)
        at = (rng.uniform(d[0] + .2, d[1] - .2), rng.uniform(y[0] + .22, y[1] - .22), z + .12 * amount + rng.uniform(0, .10))
        if q % 4 == 3:
            with b.set_at(at, turn("z", rng.uniform(0, 90)) @ turn("x", rng.uniform(-30, 30))):
                b.box("BOX", ("carton" if q % 8 == 3 else "linen"), (-.17, .17), (-.12, .12), (-.08, .10), .004)
        else:
            bag(b, at, r, seed + q, ("black", "black", "mark_blue", "linen", "black")[q % 5])


def thrown(b, n, seed, place):
    """What falls: tied bags pressed out of shape, boxes, sheets of carton, a few loose things. ``place(rng)`` -> (d, y, z)."""
    rng = np.random.default_rng(seed)
    for q in range(n):
        at, k = place(rng), q % 7
        R = turn("z", rng.uniform(0, 360)) @ turn("x", rng.uniform(-60, 60)) @ turn("y", rng.uniform(-60, 60))
        if k in (0, 2, 5):
            n0 = len(b.out)
            bag(b, (0, 0, 0), rng.uniform(.13, .20), seed * 7 + q, ("black", "linen", "mark_blue")[(q // 2) % 3])
            m = R @ np.diag([1.25, .95, .62])                                           # it bulges to one side, flat on the other
            b.out[n0:] = [p.moved(m, np.array([-at[0], at[1], at[2]])) for p in b.out[n0:]]
            continue
        with b.set_at(at, R):
            if k in (1, 4):
                u, w, h = rng.uniform(.12, .21), rng.uniform(.09, .15), rng.uniform(.07, .13)
                mat = "carton" if k == 1 else ("linen", "mark_blue", "carton")[q % 3]
                b.box("BOX", mat, (-u, u), (-w, w), (-h, h), .004)
                for e in (1, -1) if b.close else ():                                    # its flaps stand open
                    b.quad("BOX FLAP", mat, [(-u, e * w, h), (u, e * w, h), (u - .01, e * (w + .07), h + .09), (-u + .01, e * (w + .07), h + .09)], .004)
            elif k == 3:
                u, w = rng.uniform(.18, .30), rng.uniform(.12, .20)
                b.quad("CARTON SHEET", "carton", [(-u, -w, 0), (0, -w, .05), (0, w, .05), (-u, w, 0)], .006)
                b.quad("CARTON SHEET", "carton", [(0, -w, .05), (u, -w, 0), (u, w, 0), (0, w, .05)], .006)
            else:
                b.lathe("PLASTIC BOTTLE", "clear", [(0, -.13), (.042, -.13), (.045, -.05), (.040, .0), (.045, .05), (.030, .10), (.013, .125), (.013, .145), (0, .145)], (0, 0, 0), "z", 10)


def flat_lid(b, d, y, z, w, dp, mat):
    """A shut lid: a cushion whose four edges reach down over the rim."""
    u, t = np.linspace(-1, 1, b.v.pick(13, 7, 3)), np.linspace(-1, 1, b.v.pick(11, 5, 3))
    G = np.array([[(-(d + dp / 2 + a * dp / 2), y + c * w / 2, z + .014 + .040 * ((1 - a ** 6) * (1 - c ** 6)) - (.035 if max(abs(a), abs(c)) > .999 else 0)) for c in t] for a in u])
    b.bent_plate("BIN LID", G, .004, mat, away=(-(d + dp / 2), y, z - 1.0), angle=50)
    for q in (-.16, .16) if b.near else ():
        b.pipe("LID GRIP", mat, [(d - .005, y + q - .06, z + .005), (d - .040, y + q - .05, z + .005), (d - .040, y + q + .05, z + .005), (d - .005, y + q + .06, z + .005)], .011, 7, bend=.02)


def dressed(b, W, FL, T, a, c, crown, o, up, deg):
    """What the domed rear door carries, drawn in its frame: stiffeners that follow its dome, lugs its cylinders push, locks at its foot, the working lamp, a camera, signs."""
    if not b.near:
        return
    G, _N = b.pressed(o, c + .06, 1, crown)
    k0 = 5 if b.close else 2
    e, x = G[k0], float(-G[k0][:, 0].mean()) - c - .06
    ey, ez, cz = np.abs(e[:, 1]).max(), np.ptp(e[:, 2]) / 2, (FL + T) / 2
    at = lambda y, z: c + .06 + x + crown * (1 - min(1.0, max(abs(y) / ey, abs(z - cz) / ez)) ** 2)                                                              # noqa: E731
    for s in (1, -1):
        P = [(-at(s * .44, z), s * .44, z) for z in np.linspace(FL + .13, T - .13, 15 if b.close else 6)]
        b.add(bar("DOOR RIB", "body", P, [(-.02, -.05), (.035, -.035), (.035, .035), (-.02, .05)], up=(-1.0, 0, 0)))
    for z in (cz - .52, cz + .46):
        P = [(-at(y, z), y, z) for y in np.linspace(-W + .16, W - .16, 15 if b.close else 6)]
        b.add(bar("DOOR RIB", "body", P, [(-.02, -.05), (.030, -.035), (.030, .035), (-.02, .05)], up=(-1.0, 0, 0)))
    for s in (1, -1):
        b.sheet("DOOR LEVER", "body", rounded([(c - .055, T + .02), (c + .095, T + .02), (c + .05, T + .245), (c - .03, T + .245)], .03, 3), "side", s * .62 - .016, s * .62 + .016)
        b.box("DOOR LOCK", "steel", (c - .10, c + .10), (s * .74 - .035, s * .74 + .035), (FL - .085, FL - .034), .010)
        b.box("DOOR LOCK", "body", (c + .01, c + .095), (s * .74 - .07, s * .74 + .07), (FL - .055, FL + .05), .008)
        b.box("SIGN", "plate_white", (at(s * .80, cz - .20), at(s * .80, cz - .20) + .006), tuple(sorted((s * .72, s * .86))), (cz - .27, cz - .13), .004)
        b.box("SIGN MARK", "lens_red", (at(s * .80, cz - .20) + .004, at(s * .80, cz - .20) + .008), tuple(sorted((s * .74, s * .84))), (cz - .21, cz - .19), 0)
    d = at(0, T - .22)
    b.box("CAMERA", "black", (d - .02, d + .055), (-.05, .05), (T - .25, T - .17), .012, 2)
    b.lathe("CAMERA LENS", "gloss", [(0, 0), (.020, 0), (.020, .008), (0, .010)], (d + .055, 0, T - .215), (-1, 0, 0), 12)


def door_rams(b, a, T, c, hinge, now):
    """Two cylinders on the roof push the levers of the rear door."""
    h = np.array([-hinge[0], 0, hinge[2]])
    e = turn("y", now) @ (np.array([-(c + .01), 0, T + .215]) - h) + h
    for s in (1, -1):
        b.ram((a, s * .62, T + .075), (-float(e[0]), s * .62, float(e[2])), .040, .12 if now else .30, "black")
        if b.near:
            for q in (.055, -.055):
                b.sheet("RAM LUG", "body", rounded([(a - .10, T - .01), (a + .10, T - .01), (a + .04, T + .125), (a - .04, T + .125)], .025, 3), "side", s * .62 + q - .008, s * .62 + q + .008)


def high_lamps(b, d, y, z):
    """Stop and turn lamps once more, high up at the rear, each on its foot."""
    b.box("LAMP CAGE", "black", (d - .05, d), (y - .13, y + .13), (z - .01, z + .115), .012, both=True)
    b.lamp("HIGH LAMP", "high_stop.L", "stop", (.018, .10, .085), (-(d + .003), y - .06, z + .055), (-1, 0, 0), .006 if b.close else 0, "lens_red", both=True)
    b.lamp("HIGH LAMP", "high_turn.L", "indicator", (.018, .10, .085), (-(d + .003), y + .06, z + .055), (-1, 0, 0), .006 if b.close else 0, "lens_amber", both=True, function="left")


def wheeled(b, d, y, top, mat, shut):
    """A bin of 240 litres; its lid lies shut, or hangs open as it is turned over."""
    n0 = len(b.out)
    RF.bin_small(b, d, y, top, mat, mat)
    if shut:
        b.out[n0:] = [p for p in b.out[n0:] if p.name != "BIN LID"]
        flat_lid(b, d - .035, y, top, .645, .70, mat)


# ============================================================================================= the side loader
S_FL, S_T, S_W = SUB + .12, SUB + 2.22, 1.25                                                # the container's floor and roof, half its width
H0, H1, SILL = .22, 1.62, 1.52                                                             # the hopper from … to, the edge the bins empty over
P0 = (.92, 1.02, .22)                                                                      # the arm's pin at rest: (d, y, z)
BOOM, OUT = 1.02, .80


def side_shape(v):
    g = SimpleNamespace(L=v.length, c=v.length - .34, up=v.pose == "tipped")
    g.o = np.array(rounded(rect(-S_W, S_FL, S_W, S_T, 0), .20 if v.style == "round" else .07, v.pick(7, 3, 1)))
    g.pivot = (g.L - .55, 0.0, SUB + .06)
    n = max(3, round((g.c - H1) / .72))
    g.ribs = np.linspace(H1 + .10, g.c - .10, n + 1)
    return g


def side_box(b, v, g):
    """Container, hopper with its hood, domed rear door on two pins."""
    a, c, o = H1, g.c, g.o
    b.hull("CONTAINER", "body", o, a, c, 0, bead=False)
    b.sheet("CONTAINER END", "body", [tuple(p) for p in o], "front", a, a + .008)
    if v.style == "ribs":
        for d in g.ribs[1:-1]:
            k = (o - [0, (S_FL + S_T) / 2]) * [1 + .020 / S_W, 1 + .034 / 1.05] + [0, (S_FL + S_T) / 2]
            b.sheet("SIDE RIB", "body", [tuple(p) for p in k], "front", d - .035, d + .035, holes=[[tuple(p) for p in o * [.995, 1]]] if b.near else ())
    for d in (a + .05, c - .06):
        k = (o - [0, (S_FL + S_T) / 2]) * [1 + .023 / S_W, 1 + .036 / 1.05] + [0, (S_FL + S_T) / 2]
        b.sheet("END FRAME", "body", [tuple(p) for p in k], "front", d - .05, d + .05, holes=[[tuple(p) for p in o * [.995, 1]]] if b.near else ())
    b.box("SIDE SILL", "body", (a, c), (S_W - .09, S_W + .010), (S_FL - .06, S_FL + .11), .014, 2, both=True)
    b.box("SILL END", "body", (a - .012, a + .10), (S_W - .26, S_W + .012), (S_FL - .06, S_FL + .22), .012, 2, both=True)
    if v.style != "ribs":                                                             # the smooth side: two long swages, one plate over the pump with its lock
        for z, w in ((S_FL + .52, .05), (S_T - .34, .05)):
            b.beam("SWAGE", "body", (a + .20, S_W + .002, z), (c - .20, S_W + .002, z), .022, w, .010, both=True)
    if b.near:
        b.sheet("SERVICE PLATE", "body", rounded(rect(a + .22, S_FL + .16, a + .82, S_FL + .44, 0), .04, 3), "side", S_W, S_W + .010, .003, both=True)
        for q in (a + .28, a + .76):
            b.lathe("PLATE LOCK", "steel", [(0, 0), (.020, 0), (.020, .016), (0, .018)], (q, S_W + .006, S_FL + .30), (0, 1, 0), 12)
            b.lathe("PLATE LOCK", "steel", [(0, 0), (.020, 0), (.020, .016), (0, .018)], (q, -S_W - .006, S_FL + .30), (0, -1, 0), 12)
        b.box("SIGN", "yellow_hose", (a + .92, a + 1.06), (S_W + .001, S_W + .004), (S_FL + .24, S_FL + .38), 0, both=True)
        b.box("SIGN MARK", "black", (a + .945, a + 1.035), (S_W + .003, S_W + .006), (S_FL + .27, S_FL + .29), 0, both=True)
    # the hopper: its wall at the kerb steps in to leave room for the arm; the other one rises to a hood
    ki, hi = .90, S_T + .34
    b.sheet("HOPPER WALL", "body", [(H0, S_FL), (H1, S_FL), (H1, SILL), (H0, SILL)], "side", ki - .012, ki)
    b.beam("HOPPER SILL", "body", (H0, ki, SILL), (H1, ki, SILL), .10, .08, .016)
    b.quad("SILL LINING", "steel", [(H0 + .03, ki - .05, SILL + .042), (H1 - .02, ki - .05, SILL + .042), (H1 - .02, ki + .05, SILL + .042), (H0 + .03, ki + .05, SILL + .042)], .003)
    for d0, d1 in ((H0, H0 + .014), (H1 - .014, H1)):                                         # front and rear wall, cut out towards the kerb
        b.sheet("HOPPER END", "body", [(-S_W + .02, S_FL), (ki, S_FL), (ki, SILL + .05), (ki + .22, SILL + .42), (ki + .22, S_T - .02), (.28, hi), (-S_W + .22, hi), (-S_W + .02, hi - .18)], "front", d0, d1)
    line = [(-S_W + .012, S_FL), (-S_W + .012, hi - .18), (-S_W + .06, hi - .08), (-S_W + .22, hi), (.28, hi)]
    G = np.array([[(-d, y, z) for y, z in line] for d in (H0, H1)])
    b.bent_plate("HOPPER HOOD", G, .008, "body", away=(-(H0 + H1) / 2, 0, S_FL + 1), angle=50)
    b.beam("HOOD EDGE", "body", (H0 - .01, .28, hi), (H1 + .01, .28, hi), .07, .06, .012)
    for d in (H0 + .01, H1 - .01):
        b.beam("HOOD EDGE", "body", (d, .28, hi), (d, ki + .22, S_T - .02), .06, .05, .010)
        b.beam("HOOD EDGE", "body", (d, ki + .22, S_T - .02), (d, ki + .22, SILL + .42), .06, .05, .010)
        b.beam("HOOD EDGE", "body", (d, ki + .22, SILL + .42), (d, ki, SILL + .05), .06, .05, .010)
    b.box("HOPPER FLOOR", "panel_grey", (H0, H1), (-S_W + .02, ki), (S_FL - .008, S_FL), 0)
    if b.near:
        b.box("PADDLE", "panel_grey", (H0 + .30, H0 + .36), (-S_W + .10, ki - .06), (S_FL + .03, S_FL + .72), .010)
        for d in (H0 + .35, (H0 + H1) / 2, H1 - .35):
            b.box("HOPPER RIB", "body", (d - .035, d + .035), (-S_W - .012, -S_W + .014), (S_FL + .05, hi - .22), .008)
    pile(b, (H0 + .06, H1 - .06), (-S_W + .10, ki - .05), S_FL + .62, 4, 12) if v.carries == "waste" else None
    # the rear door, domed, hung from two pins at the roof
    cz = (S_FL + S_T) / 2
    with b.move("rear_door", (c + .02, 0, S_T + .05), "y", 95.0, 66.0 if g.up else 0.0):
        G, M = b.pressed(o, c + .06, 1, .20)
        b.add(Part("REAR DOOR", "body", *auto_smooth(G.reshape(-1, 3), facing(G.reshape(-1, 3), wrapped(*G.shape[:2]), M.reshape(-1, 3)), 50)))
        k = (o - [0, cz]) * [1 + .023 / S_W, 1 + .036 / 1.05] + [0, cz]
        b.sheet("DOOR FRAME", "body", [tuple(p) for p in k], "front", c + .002, c + .085, holes=[[tuple(p) for p in (o - [0, cz]) * .93 + [0, cz]]])
        for y in (-.62, .62):
            b.sheet("DOOR ARM", "body", rounded([(c - .06, S_T + .02), (c + .10, S_T - .03), (c + .10, S_T + .06), (c + .02, S_T + .12), (c - .06, S_T + .10)], .03, 3), "side", y - .02, y + .02)
        for s in (1, -1):
            b.stripes("front", tuple(sorted((s * (S_W - .36), s * (S_W - .05)))), (S_FL + .005, S_FL + .095), c + .0868, lean=s, out=-1)
        dressed(b, S_W, S_FL, S_T, a, c, .20, o, g.up, 66.0)
    door_rams(b, c - 1.05, S_T, c, (c + .02, 0, S_T + .05), 66.0 if g.up else 0.0)
    for y in (-.62, .62):
        for q in (-.045, .045):
            b.sheet("HINGE EYE", "body", rounded([(c - .16, S_T - .02), (c + .06, S_T - .02), (c + .06, S_T + .09), (c - .04, S_T + .10)], .03, 3), "side", y + q - .010, y + q + .010)
        b.pipe("HINGE PIN", "steel", [(c + .02, y - .07, S_T + .05), (c + .02, y + .07, S_T + .05)], .024, 12)


def side_arm(b, v, g):
    """The arm: a pin under the hopper, a boom that turns out and slides, a hand of two fingers that keeps the bin upright, then turns it over the edge."""
    d, y, z = P0
    turned, out, hand = {"road": (0.0, 0.0, 90.0), "tipped": (0.0, 0.0, 90.0), "grab": (-107.5, 1.0, 107.5), "lift": (-15.0, 1.0, 146.0)}[v.pose]
    for q in (.34, -.34):                                                              # a frame of its own, out from the truck's, over the tanks
        b.beam("ARM FRAME", "chassis", (d + q, .30, .05), (d + q, y + .10, .05), .10, .12, .010)
    b.beam("ARM FRAME", "chassis", (d - .39, y + .07, .05), (d + .39, y + .07, .05), .09, .12, .010)
    b.beam("ARM FRAME", "chassis", (d - .39, .60, .05), (d + .39, .60, .05), .09, .10, .010)
    for q in (.165, -.165):
        b.sheet("ARM LUG", "body", rounded([(y - .22, .10), (y + .10, .10), (y + .10, z), (y + .04, z + .10), (y - .06, z + .10), (y - .20, .18)], .04, 3), "front", d + q - .014, d + q + .014)
    b.pipe("ARM PIN", "steel", [(d - .20, y, z), (d + .20, y, z)], .038, 14)
    if b.near:                                                                         # what turns it: a cylinder lying in the frame
        b.ram((d + .235, .34, .15), (d + .235, y - .13, .24), .036, .35, "black")
    holds = v.pose in ("grab", "lift")
    with b.move("arm_turn", P0, "x", -115.0, turned):
        za, ze = z + .12, z + BOOM - .06                                               # a box of four plates with three-cornered windows
        if b.near:
            n = 5
            cut = lambda m, w: [[(m - w + .028, p + .02), (m + w - .028, p + .02), ((m + w - .028) if i % 2 else (m - w + .028), p + (ze - za) / n - .025)] for i, p in enumerate(np.linspace(za, ze, n + 1)[:-1])]      # noqa: E731
            for q in (-.13, .13):
                b.sheet("ARM BOOM", "galv", rounded([(y - .095, z - .10), (y + .095, z - .10), (y + .095, ze), (y - .095, ze)], .03, 3), "front", d + q - .007, d + q + .007, .002, holes=cut(y, .095))
            for q in (-.088, .088):
                b.sheet("ARM BOOM", "galv", [(d - .13, za - .02), (d + .13, za - .02), (d + .13, ze), (d - .13, ze)], "side", y + q - .006, y + q + .006, .002, holes=cut(d, .13))
        else:
            b.beam("ARM BOOM", "galv", (d, y, z - .06), (d, y, ze), .26, .18, .012)
        for zz in (za, ze - .03) if b.near else ():
            b.box("BOOM BAND", "galv", (d - .142, d + .142), (y - .100, y + .100), (zz - .03, zz + .03), .006)
        b.lathe("ARM HUB", "galv", [(0, -.145), (.10, -.145), (.10, .145), (0, .145)], (d, y, z), "x", 20)
        b.ram((d + .195, y, z + .14), (d + .195, y, z + BOOM - .14), .034, .22, "black")
        if b.near:
            b.box("RAM LUG", "galv", (d + .14, d + .235), (y - .035, y + .035), (z + .08, z + .16), .008)
        for q in (-.06, -.02, .02, .06) if b.near else ():                             # hoses in free loops from the frame to the hand
            b.hose([(d - .22, y - .30, .12), (d - .20, y + q - .10, z + .02), (d - .165, y + q, z + .22), (d - .160, y + q, z + BOOM - .22), (d - .19, y + q + .03, z + BOOM + .02 + abs(q)), (d - .15, y + q, z + BOOM - .16)], .010, "rubber", 6)
        with b.move("arm_out", (0, 0, 0), "slide", (0, 0, OUT), out):
            b.beam("ARM INNER", "stainless", (d, y, z + .20), (d, y, z + BOOM + .06), .19, .125, .010)
            E = (d, y, z + BOOM + .06)
            b.pipe("HAND PIN", "steel", [(d - .17, E[1], E[2]), (d + .17, E[1], E[2])], .032, 12)
            with b.move("hand", E, "x", 160.0, hand):
                b.box("HAND PLATE", "galv", (d - .27, d + .27), (y + .035, y + .065), (E[2] - .10, E[2] + .12), .010)
                b.box("HAND PLATE", "galv", (d - .09, d + .09), (y - .05, y + .05), (E[2] - .07, E[2] + .07), .010)
                b.stripes("side", (d - .26, d + .26), (E[2] + .13, E[2] + .28), y + .067, lean=1) if b.near else None
                b.box("HAND BOARD", "galv", (d - .27, d + .27), (y + .050, y + .064), (E[2] + .11, E[2] + .29), .004)
                b.box("HAND BUFFER", "rubber", (d - .22, d + .22), (y + .065, y + .095), (E[2] - .08, E[2] + .08), .012)
                for s in (1, -1):                                                              # a finger: a curved flat bar with a rubber face
                    f = "finger.L" if s > 0 else "finger.R"
                    with b.move(f, (d + s * .27, y + .05, E[2]), "z", s * 60.0, 0.0 if holds else s * 14.0):
                        t = np.linspace(0, 1, 11 if b.close else 4)
                        P = [(d + s * (.29 + .085 * math.sin(math.pi / 2 * min(1, q * 2.2))), y + .05 + .50 * q) for q in t]       # beside the bin, not through it
                        for zz in (E[2] - .055, E[2] + .055):
                            b.pipe("FINGER", "galv", [(p[0], p[1], zz) for p in P], .022, 8)
                        b.pipe("FINGER PAD", "rubber", [(p[0] - s * .022, p[1], E[2]) for p in P[4:]] if b.close else [(p[0] - s * .022, p[1], E[2]) for p in P[1:]], .032, 8)
                        b.lathe("FINGER HUB", "galv", [(0, -.09), (.035, -.09), (.035, .09), (0, .09)], (P[0][0], P[0][1], E[2]), "z", 12) if b.near else None
                if holds:
                    with b.set_at((d, y + .105, 0), turn("z", -90)):
                        wheeled(b, 0, 0, E[2] + .40, BIN[v.bin_look], v.pose == "grab")


@within
def side_make(b, v):
    g = side_shape(v)
    b.keep = ("CONTAINER", "HOPPER HOOD", "HOPPER WALL", "HOPPER END", "REAR DOOR", "ARM BOOM", "ARM INNER", "WASTE BIN") if b.near else ()
    b.subframe(.05, g.L - .12, mat="galv")
    n0, had = len(b.out), dict(b.doors)
    now = -40.0 if g.up else 0.0
    with b.move("body_tip", g.pivot, "y", -40.0, now):
        side_box(b, v, g)
        if v.livery == "band":
            for s in (1, -1):
                y0, y1 = sorted((s * (S_W + .001), s * (S_W + .004)))
                b.box("SECOND BAND", "body", (H1 + .11, g.c - .12), (y0, y1), (S_FL + .16, S_FL + .46), 0)
        if v.used != "new":
            side_dirt(b, v, g)
    side_arm(b, v, g)
    if v.kerb == "right":                                                                     # drawn with the kerb at the left
        b.flip(n0, had)
    with b.move("body_tip", g.pivot, "y", -40.0, now):                                        # lamps know their side: after the turning round
        b.beacon(H0 + .14, (S_W - .40) * (1 if v.kerb == "right" else -1), S_T + .34, "body_beacon")
        b.beacon(g.c - .32, S_W - .20, S_T + .0, "rear_beacon", both=True)
        high_lamps(b, g.c - .03, S_W - .25, S_T + .035)
        b.tape(H1 + .12, g.c - .14, S_W + .0115, S_FL + .06, .045)
    e = turn("y", now) @ np.array([-(H1 + .3 - g.pivot[0]), 0, S_FL - .06 - g.pivot[2]]) + [-g.pivot[0], 0, g.pivot[2]]
    for s in (1, -1):
        if g.up:
            b.ram_stages((2.35, s * .62, SUB - .10), (-float(e[0]), s * .62, float(e[2])), True, (.075, .062, .050), "chassis")
        else:
            b.lathe("TIP RAM", "chassis", [(0, -.4), (.075, -.4), (.075, .4), (0, .4)], (2.6, s * .60, SUB + .015), "x", 16)
        b.sheet("PIVOT LUG", "chassis", rounded([(g.pivot[0] - .14, SUB - .14), (g.pivot[0] + .10, SUB - .14), (g.pivot[0] + .06, g.pivot[2] + .06), (g.pivot[0] - .06, g.pivot[2] + .06)], .04, 4), "side", s * .53 - .01, s * .53 + .01)
    b.pipe("PIVOT", "steel", [(g.pivot[0], -.57, g.pivot[2]), (g.pivot[0], .57, g.pivot[2])], .036, 14)
    b.end_lamps(g.L - .02, 1.05, .0)
    b.side_markers(S_W + .0105, S_FL - .02, H1 + .4, g.c - .4) if not g.up else None
    if not g.up:
        b.boxes = [((g.c - H0, 2 * S_W, S_T - S_FL), (-(g.c + H0) / 2, 0, (S_T + S_FL) / 2))]
        b.logo = [(s, -(H1 + g.c) / 2, 1.4, .6 * (g.c - H1), .8, S_W + .002) for s in (1, -1)]
    hood = 5 if v.livery == "hopper" else 4
    return zones(b.done(1), [("SECOND BAND", 5), ("HOPPER", hood), ("HOOD EDGE", hood), ("REAR DOOR", 5 if v.livery == "hopper" else 4), ("DOOR FRAME", 5 if v.livery == "hopper" else 4), ("ARM LUG", 6), ("", 4)])


def side_dirt(b, v, g):
    much = .32 if v.used == "worked" else .62
    G = np.array([[(-d, .9012, z) for d in np.linspace(H0 + .05, H1 - .04, 31)] for z in np.linspace(SILL - .05, S_FL + .35, 9)])
    b.runs(G, np.full(G.shape, [0, 1.0, 0]), much, 5, name="REFUSE JUICE RUN")
    for s in (1, -1):
        G = np.array([[(-d, s * (S_W + .0108), z) for d in np.linspace(H1 + .02, g.c - .05, 51)] for z in np.linspace(S_FL + .10, S_FL - .05, 4)])
        b.runs(G, np.full(G.shape, [0, s, 0], float), much, 9 + s, None, "stain", name="REFUSE JUICE RUN", width=.03)


def side_letters(v):
    g = side_shape(v)
    if v.style == "ribs":
        return []
    return [["side", -(g.c - .35), -(H1 + .30), S_FL + .62, S_T - .42, .002]]


def _ready(key, label, cab, box, second, works, livery="plain", **more):
    own = {"livery": livery, **{k: more.pop(k) for k in list(more) if k in ("style",)}}
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": box, "vessel": box, "second": second, "works": works, **more}, own)


SIDE_READY = (
    _ready("white_orange", "White, orange band", "RAL 9016", "RAL 9016", "RAL 2004", "RAL 2004", "band", frame="RAL 7021"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "RAL 2011", frame="RAL 7043"),
    _ready("green_white", "Green, white container", "RAL 6018", "RAL 9016", "RAL 6018", "RAL 7016", "hopper", frame="RAL 7021"),
    _ready("white", "All white", "RAL 9016", "RAL 9016", "RAL 5010", "RAL 7016", frame="RAL 7021"),
    _ready("yellow_grey", "Yellow cab and hopper, grey container", "RAL 1023", "RAL 7035", "RAL 1023", "RAL 7016", "hopper", frame="RAL 7016", style="ribs"),
    _ready("blue", "Blue, a white band", "RAL 5005", "RAL 5005", "RAL 9016", "RAL 9016", "band", frame="RAL 7021"),
)
SIDE = Body("refuse_side", "Refuse, side loader with arm", side_make, weight=1, length=(5.4, 7.8, .05, 6.6), high=lambda v: S_T + .57, width=lambda v: 2.55, usual=GUARDED, gives=("closed", "refuse"), least=lambda v: 4.0,
            standing=lambda v: v.pose != "road", letters=side_letters, ready=SIDE_READY, painted={"vessel": "Container", "second": "Second colour", "works": "The arm's foot"},
            fields=(Field("kerb", "The arm is at", (O("right", "The right: traffic keeps right", 7), O("left", "The left: traffic keeps left", 3))),
                    Field("pose", "Stands", (O("road", "On the road", 9), O("grab", "Arm out, takes a bin", 0), O("lift", "Emptying a bin", 0), O("tipped", "Tipped, rear door up", 0))),
                    Field("style", "Sides", (O("round", "Smooth", 7), O("ribs", "With ribs", 4))), Field("livery", "Paint", (O("plain", "One colour", 6), O("band", "A band low on the sides", 4), O("hopper", "Hopper and rear door in the second colour", 3))),
                    Field("bin_look", "Bins' colour", (O("green", "Green", 6), O("grey", "Grey", 5), O("blue", "Blue", 4), O("brown", "Brown", 3))), Field("carries", "In the hopper", (O("waste", "Rubbish", 6), O("empty", "Nothing", 4))), USED), mass=lambda v: 3.4 + .55 * v.bed, asks=("bed",))


# ============================================================================================= the front loader
F_FL, F_T, F_W = SUB + .12, SUB + 2.26, 1.24
PF = (1.20, 1.198, SUB + .72)                                                               # the big arms' pin
F0, F1 = .30, 2.82                                                                         # the hopper


def front_shape(v):
    g = SimpleNamespace(L=v.length, c=v.length - .30, up=v.pose == "tipped", roof=v.cab_roof - v.frame_z)
    g.o = section("case", 2 * F_W, F_FL, F_T - F_FL, v.pick(48, 24, 12), 2.0) if v.style == "round" else np.array(rounded(rect(-F_W, F_FL, F_W, F_T, 0), .07, v.pick(3, 2, 1)))
    g.over = max(F_T - .10, g.roof + .22)                                                     # the arms cross over the cab here
    g.x = -(v.nose + .58)                                                                     # their front end: d
    g.zf = -.08                                                                               # the forks' pin
    g.hinge = (g.c + .02, 0.0, F_T + .05)
    return g


def strip(P, w):
    """A line of points as a plate ``w`` wide, its corners mitred."""
    P = np.asarray(P, float)
    t = np.diff(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0]])
    m = np.concatenate([n[:1], [(a + e) / (1 + a @ e) for a, e in zip(n, n[1:])], n[-1:]])
    w = np.broadcast_to(np.asarray(w, float), len(P))[:, None] / 2
    return [tuple(p) for p in np.concatenate([P + m * w, (P - m * w)[::-1]])]


def front_box(b, v, g):
    a, c, o = F1, g.c, g.o
    cz = (F_FL + F_T) / 2
    grow = lambda k: [tuple(p) for p in (o - [0, cz]) * [1 + k / F_W, 1 + k / 1.07] + [0, cz]]                    # noqa: E731
    b.hull("CONTAINER", "body", o, a, c, 0, bead=False)
    b.sheet("CONTAINER END", "body", grow(0), "front", a, a + .008)
    n = max(3, round((c - a) / .85))
    for d in np.linspace(a + .06, c - .06, n + 1) if v.style == "ribs" else (a + .06, c - .06):
        b.sheet("END FRAME", "body", grow(.030), "front", d - .05, d + .05, holes=[grow(-.004)] if b.near else ())
    # the hopper: narrower, so that the arms pass; open on top, its lid slides back on the roof
    y, top = 1.04, F_T + .10
    for s in (1, -1):
        b.sheet("HOPPER WALL", "body", [(F0, F_FL), (F1, F_FL), (F1, top), (F0, top)], "side", s * y - .008, s * y + .008)
        b.beam("HOPPER RIM", "body", (F0 - .03, s * y, top), (F1, s * y, top), .10, .08, .016)
        for d in np.linspace(F0 + .30, F1 - .30, 5) if b.near else ():                          # flat, the arms and their cylinders pass here
            b.box("HOPPER RIB", "body", (d - .04, d + .04), tuple(sorted((s * y, s * (y + .014)))), (F_FL + .06, top - .06), .004)
    b.box("HOPPER END", "body", (F0, F0 + .014), (-y, y), (F_FL, top + .30), 0)
    b.beam("HOPPER RIM", "body", (F0, -y, top + .30), (F0, y, top + .30), .08, .06, .014)
    for s in (1, -1):
        b.sheet("HOPPER CHEEK", "body", [(F0, top), (F0 + .62, top), (F0, top + .30)], "side", s * y - .008, s * y + .008)
    b.box("HOPPER FLOOR", "panel_grey", (F0, F1), (-y, y), (F_FL - .008, F_FL), 0)
    shut = v.pose == "road"
    with b.move("hopper_lid", (0, 0, 0), "slide", (-(F1 - F0 - .3), 0, 0), 0.0 if shut else 1.0):
        b.box("HOPPER LID", "body", (F0 + .64, F1 + .02), (-y + .03, y - .03), (top + .045, top + .075), .010)
        for d in np.linspace(F0 + .9, F1 - .2, 4) if b.near else ():
            b.box("LID RIB", "body", (d - .03, d + .03), (-y + .06, y - .06), (top + .074, top + .10), .006)
    pile(b, (F0 + .04, F1 - .04), (-y + .05, y - .05), F_T - .72, 7, 14) if v.carries == "waste" and not shut else None
    with b.move("rear_door", g.hinge, "y", 95.0, 72.0 if g.up else 0.0):
        G, M = b.pressed(o, c + .06, 1, .26)
        b.add(Part("REAR DOOR", "body", *auto_smooth(G.reshape(-1, 3), facing(G.reshape(-1, 3), wrapped(*G.shape[:2]), M.reshape(-1, 3)), 50)))
        b.sheet("DOOR FRAME", "body", grow(.030), "front", c + .002, c + .085, holes=[grow(-.09)])
        for q in (-.62, .62):
            b.sheet("DOOR ARM", "body", rounded([(c - .06, F_T + .02), (c + .10, F_T - .03), (c + .10, F_T + .06), (c + .02, F_T + .12), (c - .06, F_T + .10)], .03, 3), "side", q - .02, q + .02)
        for s in (1, -1):
            b.stripes("front", tuple(sorted((s * .55, s * .86))), (F_FL + .03, F_FL + .09), c + .0868, lean=s, out=-1)
        dressed(b, F_W, F_FL, F_T, a, c, .26, o, g.up, 72.0)
    door_rams(b, c - 1.05, F_T, c, g.hinge, 72.0 if g.up else 0.0)
    for q in (-.62, .62):
        for k in (-.045, .045):
            b.sheet("HINGE EYE", "body", rounded([(c - .16, F_T - .04), (c + .06, F_T - .04), (c + .06, F_T + .09), (c - .04, F_T + .10)], .03, 3), "side", q + k - .010, q + k + .010)
        b.pipe("HINGE PIN", "steel", [(c + .02, q - .07, F_T + .05), (c + .02, q + .07, F_T + .05)], .024, 12)


def dumpster(b, v, d1, zb, open_):
    """The steel container of shops and flats: sloping front, side pockets for the forks, two plastic lids."""
    w, deep, h, back = .90, 1.38, 1.22, d1
    f = back - deep                                                                            # its front, away from the truck
    mat = "body"
    side = [(back, zb), (f + .12, zb), (f, zb + .20), (f, zb + h - .22), (back, zb + h)]
    for s in (1, -1):
        b.sheet("DUMPSTER SIDE", mat, side, "side", s * w - .004, s * w + .004)
        b.box("FORK POCKET", mat, (f + .16, back - .10), tuple(sorted((s * w, s * (w + .13)))), (zb + .52, zb + .72), .008, far=True)
        b.box("FORK POCKET", "dark", (f + .158, back - .098), tuple(sorted((s * (w + .025), s * (w + .105)))), (zb + .545, zb + .695), 0)
        for d in (f + .30, back - .28) if b.near else ():
            b.box("DUMPSTER RIB", mat, (d - .03, d + .03), tuple(sorted((s * w, s * (w + .03)))), (zb + .03, zb + .50), .006)
    b.box("DUMPSTER WALL", mat, (back - .008, back), (-w, w), (zb, zb + h), 0)
    b.box("DUMPSTER WALL", mat, (f, f + .008), (-w, w), (zb + .20, zb + h - .22), 0)
    b.quad("DUMPSTER WALL", mat, [(f + .12, -w, zb), (f + .12, w, zb), (f, w, zb + .20), (f, -w, zb + .20)], .006)
    b.box("DUMPSTER FLOOR", mat, (f + .12, back), (-w, w), (zb, zb + .008), 0)
    for p, q in (((back, zb + h), (f, zb + h - .22)),):
        for s in (1, -1):
            b.beam("DUMPSTER RIM", mat, (p[0], s * w, p[1]), (q[0], s * w, q[1]), .05, .04, .008)
    b.beam("DUMPSTER RIM", mat, (f, -w, zb + h - .22), (f, w, zb + h - .22), .05, .04, .008)
    b.pipe("LID ROD", "steel", [(back + .03, -w, zb + h + .02), (back + .03, w, zb + h + .02)], .014, 8)
    slope = math.degrees(math.atan2(.22, deep))
    for s in (1, -1):
        with b.move("dumpster_lid" + (".L" if s > 0 else ".R"), (back + .03, 0, zb + h + .02), "y", -250.0, -152.0 if open_ else 0.0):
            with b.set_at((back + .03, s * .455, zb + h + .035), turn("y", slope)):
                b.box("DUMPSTER LID", "black", (-deep - .05, 0), (-.44, .44), (0, .018), .008)
                for q in (-.25, 0, .25) if b.near else ():
                    b.box("LID FOLD", "black", (-deep + .05, -.08), (q - .05, q + .05), (.017, .034), .006)


def front_arms(b, v, g):
    d, y, z = PF
    a, tilt = {"road": (0.0, -86.0), "tipped": (0.0, -86.0), "grab": (0.0, 0.0), "lift": (-92.0, -46.0)}[v.pose]
    line = [(d + .02, z - .04), (d - .34, g.over - .10), (d - .62, g.over + .02), (g.x + .44, g.over + .02), (g.x + .06, g.over - .30), (g.x, g.zf - .06)]
    for s in (1, -1):
        b.box("ARM POST", "body", (d - .14, d + .14), tuple(sorted((s * .96, s * 1.058))), (-.05, z + .12), .012, 2)
        b.pipe("ARM PIN", "steel", [(d, s * .94, z), (d, s * 1.262, z)], .05, 18)
    pin = (d, 0.0, z)
    A = turn("y", a) @ np.array([.17, 0, .62]) + [-d, 0, z]
    for s in (1, -1):
        b.ram((d + .95, s * 1.108, SUB + .05), (-float(A[0]), s * 1.108, float(A[2])), .044, .46 if a == 0 else .08, "black")        # beside the arm, on its inner face
        b.box("RAM FOOT", "body", (d + .86, d + 1.04), tuple(sorted((s * .98, s * 1.055))), (-.04, SUB + .12), .010)
        b.pipe("RAM PIN", "steel", [(d + .95, s * 1.04, SUB + .05), (d + .95, s * 1.17, SUB + .05)], .024, 12)
    with b.move("front_arms", pin, "y", -92.0, a):
        for s in (1, -1):
            y0, y1 = sorted((s * 1.156, s * 1.244))
            b.box_beam("FRONT ARM", "body", strip(line, [.30, .26, .24, .22, .22, .17]), y0, y1)
            b.lathe("ARM BOSS", "body", [(0, -.052), (.17, -.052), (.17, .052), (0, .052)], (d, s * 1.200, z), "y", 24)
            b.lathe("ARM BOSS", "body", [(0, -.052), (.12, -.052), (.12, .052), (0, .052)], (g.x, s * 1.200, g.zf), "y", 20)
            b.lathe("RAM EYE", "body", [(0, -.05), (.07, -.05), (.07, .05), (0, .05)], (d - .17, s * 1.115, z + .62), "y", 16)
            b.ram((g.x + .25, s * 1.09, g.over - .20), (g.x + .03, s * 1.02, g.zf + .19), .036, .4, "black")
            b.sheet("RAM LUG", "body", rounded([(g.x + .10, g.over - .16), (g.x + .34, g.over + .05), (g.x + .40, g.over - .06), (g.x + .30, g.over - .27), (g.x + .20, g.over - .27)], .03, 3), "side", s * 1.142 - .014, s * 1.142 + .014)
            b.pipe("RAM PIN", "steel", [(g.x + .25, s * 1.04, g.over - .20), (g.x + .25, s * 1.16, g.over - .20)], .022, 12)
            if b.near:
                for q in (.0, .035):
                    b.pipe("ARM PIPE", "steel", [(d - .30, s * 1.145 - s * q, g.over - .22), (d - .62, s * 1.145 - s * q, g.over + .0), (g.x + .46, s * 1.145 - s * q, g.over + .0)], .010, 6)
        b.pipe("CROSS TUBE", "body", [(g.x, -1.13, g.zf), (g.x, 1.13, g.zf)], .075, 20)
        with b.move("forks", (g.x, 0, g.zf), "y", -90.0, tilt):
            drop = g.zf - .34
            for s in (1, -1):
                b.sheet("FORK CARRIER", "body", rounded([(g.x + .10, g.zf + .12), (g.x - .10, g.zf + .12), (g.x - .12, drop - .07), (g.x + .10, drop - .07)], .04, 3), "side", s * .965 - .022, s * .965 + .022)
                b.beam("FORK", "worn_steel", (g.x - .04, s * .965, drop), (g.x - 1.36, s * .965, drop + .01), .055, .13, .012)
            if v.pose in ("grab", "lift"):
                dumpster(b, v, g.x - .16, drop - .62, v.pose == "lift")


@within
def front_make(b, v):
    g = front_shape(v)
    b.keep = ("CONTAINER", "HOPPER WALL", "REAR DOOR", "FRONT ARM", "DUMPSTER SIDE", "DUMPSTER WALL", "DUMPSTER LID", "FORK") if b.near else ()
    b.subframe(.05, g.L - .10)
    front_box(b, v, g)
    front_arms(b, v, g)
    if v.pose == "lift" and b.near:                                                             # what falls out of it
        thrown(b, 26 if b.close else 6, 3, lambda r: (r.uniform(.9, 1.9), r.uniform(-.6, .6), r.uniform(F_T + .1, F_T + 1.5)))
    if g.up:                                                                                    # the plate has pushed the load to the door
        b.box("PUSH PLATE", "panel_grey", (g.c - .5, g.c - .46), (-F_W + .06, F_W - .06), (F_FL + .05, F_T - .08), .01)
    for s in (1, -1):
        b.box("SIDE SILL", "body", (F1, g.c), tuple(sorted((s * (F_W - .10), s * (F_W - .005)))), (F_FL - .07, F_FL + .08), .014, 2)
    b.tape(F1 + .10, g.c - .10, F_W - .0035, F_FL + .005, .045)
    b.side_markers(F_W - .004, F_FL - .045, F1 + .3, g.c - .4)
    b.end_lamps(g.L - .02, 1.02, .0)
    b.beacon(g.c - .34, .98, F_T + .0, "body_beacon", both=True)
    high_lamps(b, g.c - .03, F_W - .27, F_T + .035)
    if v.livery == "band":
        for s in (1, -1):
            y0, y1 = sorted((s * (F_W + .000), s * (F_W + .0035)))
            b.box("SECOND BAND", "body", (F1 + .12, g.c - .12), (y0, y1), (1.02, 1.34), 0)
    if v.used != "new":
        much = .30 if v.used == "worked" else .60
        for s in (1, -1):
            G = np.array([[(-d, s * 1.0492, z) for d in np.linspace(F0 + .05, F1 - .05, 41)] for z in np.linspace(F_T, F_FL + .5, 11)])
            b.runs(G, np.full(G.shape, [0, s, 0], float), much, 5 + s, name="REFUSE JUICE RUN")
    b.boxes = [((g.c - F0, 2 * F_W, F_T - F_FL), (-(g.c + F0) / 2, 0, (F_T + F_FL) / 2))]
    b.logo = [(s, -(F1 + g.c) / 2, 1.6, .6 * (g.c - F1), .7, F_W + .002) for s in (1, -1)]
    arm = 5 if v.livery == "arms" else 4
    return zones(b.done(1), [("SECOND BAND", 5), ("FRONT ARM", arm), ("ARM", arm), ("CROSS", arm), ("FORK CARRIER", arm), ("RAM EYE", arm), ("FORK POCKET", 6), ("DUMPSTER", 6), ("", 4)])


def front_letters(v):
    g = front_shape(v)
    if v.style == "ribs":
        return []
    return [["side", -(g.c - .30), -(F1 + .30), 1.44, 1.90, .002] if v.livery == "band" else ["side", -(g.c - .30), -(F1 + .30), 1.05, 1.75, .002]]


FRONT_READY = (
    _ready("green", "All green", "RAL 6002", "RAL 6002", "RAL 6002", "RAL 6002", frame="RAL 9005"),
    _ready("white_green", "White, green arms", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 6005", "arms", frame="RAL 7021"),
    _ready("blue_white", "Blue, a white band", "RAL 5005", "RAL 5005", "RAL 9016", "RAL 5005", "band", frame="RAL 9005"),
    _ready("orange", "Orange, black arms", "RAL 2004", "RAL 2004", "RAL 9005", "RAL 6005", "arms", frame="RAL 9005", style="ribs"),
    _ready("white_blue", "White, a blue band", "RAL 9016", "RAL 9016", "RAL 5010", "RAL 5010", "band", frame="RAL 7021"),
    _ready("yellow", "All yellow", "RAL 1023", "RAL 1023", "RAL 1023", "RAL 6002", frame="RAL 9005", style="ribs"),
)


def front_check(v, lay):
    if v.cab_roof - v.frame_z > 2.42 and v.pose == "road":
        return (("The arms pass over the cab: this cab is too high for them", ("cab", "body")),)
    return ()


FRONT = Body("refuse_front", "Refuse, front loader", front_make, weight=1, length=(5.8, 8.2, .05, 7.0), high=lambda v: max(F_T + .52, front_shape(v).over + .15), width=lambda v: 2.55, usual=GUARDED, gives=("closed", "refuse"), least=lambda v: 4.0,
             standing=lambda v: v.pose != "road", letters=front_letters, check=front_check, ready=FRONT_READY, painted={"vessel": "Container", "second": "Second colour", "works": "The steel container it lifts"},
             fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("grab", "Forks in a container", 0), O("lift", "Emptying it over the cab", 0), O("tipped", "Rear door up, emptied", 0))),
                     Field("style", "Sides", (O("round", "Curved", 6), O("ribs", "Flat, with ribs", 4))), Field("livery", "Paint", (O("plain", "One colour", 6), O("band", "A band along the sides", 4), O("arms", "Arms in the second colour", 4))),
                     Field("carries", "In the hopper", (O("waste", "Rubbish", 6), O("empty", "Nothing", 4))), USED), mass=lambda v: 3.6 + .60 * v.bed, asks=("bed", "cab_roof", "frame_z", "nose"))


# ============================================================================================= with a crane, and the drum: both on the rear loader's tail
def rear_own(v, **own):
    """The rear loader's choices for a body that has fewer of its own."""
    got = {f.id: f.options[0].id for f in RF.MODULE.fields}
    got |= {"pose": {"work": "road", "lift": "lift", "tipped": "tipped"}.get(v.pose, "road"), "used": v.used, "length": v.length, "bed": v.bed, **own}
    return Values(RF.MODULE, got, v.level)


def taken(b, m):
    """Another body's pieces in this one's."""
    b.out += m.parts
    b.lamps += m.lamps
    b.doors.update(m.doors)


REAR_ZONES = {"FRONT FRAME", "REAR FRAME", "REAR FRAME EDGE", "REAR FRAME ROOF", "SIDE RIB", "SIDE SILL", "HINGE EYE", "TAIL RAM FOOT", "ROOF RAIL", "ROOF RIB", "DRUM FRAME", "DRUM RING"}


def rear_zones(m, frames, tail=6):
    for p in m.parts:
        if p.mat == "body":
            p.zone = 6 if p.name.startswith("PIT") else 5 if p.name in REAR_ZONES and frames else 4 if p.node in ("body", "side_door", "push_plate", "drum") else tail
    return m


def crane_place(v):
    r = rear_own(v, tail="slant", lifter=v.lifter, tall="low", lights="work", hoses="covered", step="no", eyes="camera")
    g = RF.shape(r)
    g.f0, g.f1, g.ft = g.seam(g.T) + .10, g.L - .62, g.T + .46                                 # the funnel on the tail's roof
    return r, g


@within
def crane_make(b, v):
    r, g = crane_place(v)
    b.keep = ("CONTAINER", "FUNNEL", "TAIL SIDE", "PIT BOX", "PIT PILLAR", "RAM BARREL", "LIFT ARM", "BIN PLATE", "FRONT FRAME", "REAR FRAME") if b.near else ()
    taken(b, RF.make(r))
    w, z0, zt = g.w - .04, g.T + .02, g.ft
    with b.move("tailgate", g.hinge, "y", RF.UP, RF.UP if v.pose == "tipped" else 0.0):
        a, e, k = g.f0, g.f1, .13
        low = [(a + k, -w + k), (e - k * .3, -w + k), (e - k * .3, w - k), (a + k, w - k)]
        top = [(a, -w), (e, -w), (e, w), (a, w)]
        for i in range(4):                                                                       # four sloping plates and a rim
            j = (i + 1) % 4
            b.quad("FUNNEL", "body", [(*low[i], z0), (*low[j], z0), (*top[j], zt), (*top[i], zt)], .008)
            b.beam("FUNNEL RIM", "body", (*top[i], zt), (*top[j], zt), .06, .06, .012)
        b.box("FUNNEL DARK", "dark", (a + k, e - k * .3), (-w + k, w - k), (z0 + .002, z0 + .006), 0)
        for s in (1, -1):                                                                        # screens beside it keep the rubbish off the road
            b.sheet("FUNNEL SCREEN", "galv", [(a + .06, zt), (e - .04, zt), (e - .04, zt + .36), (a + .30, zt + .36)], "side", s * w - .006, s * w + .006)
            for d in np.linspace(a + .30, e - .06, 3) if b.near else ():
                b.box("SCREEN POST", "body", (d - .02, d + .02), tuple(sorted((s * (w + .006), s * (w + .04)))), (zt - .10, zt + .36), .004)
        for y in (-.7, 0, .7) if b.near else ():
            b.beam("FUNNEL STAY", "body", (e - .02, y, zt - .03), (e + .02, y, z0), .05, .05, .006)
        if v.pose == "work" and b.near:
            rng = np.random.default_rng(5)
            for q in range(12 if b.close else 5):
                bag(b, (rng.uniform(a + .3, e - .25), rng.uniform(-w + .35, w - .35), zt - .22 + rng.uniform(0, .12)), rng.uniform(.13, .20), 70 + q, ("black", "linen", "black", "mark_blue")[q % 4])
    c = RF.FOOT + .5
    b.boxes = [((g.seam(g.T) - g.d0, g.W, g.H), (-(g.seam(g.T) + g.d0) / 2, 0, g.z0 + g.H / 2)), ((c, 2 * g.w, 2.3), (-(g.L - c / 2), 0, g.T - 1.2)), ((e - a, 2 * w, zt + .36 - z0), (-(a + e) / 2, 0, (z0 + zt + .36) / 2))]
    if v.pose == "work":
        d, y, z = v.hook
        drop = max(.66, z - (g.ft + .14 + sum(BANK["pit"])))                                      # let down until its open floor just clears the funnel
        rigging(b, (d, y, z), drop)
        pit(b, v, (d, y, z - drop + .04))
        if b.near:
            zb = z - drop + .04 - BANK["pit"][0]
            thrown(b, 16 if b.close else 4, 9, lambda r: (d + r.normal(0, .20), y + r.normal(0, .18), r.uniform(zt + .1, max(zt + .2, zb - .1))))
    return rear_zones(b.done(1), v.livery == "frames")


def crane_check(v, lay):
    bad = tuple((w, tuple({"body_tail": "body_length"}.get(f, f) for f in fs)) for w, fs in RF.check(rear_own(v, lifter=v.lifter), lay))
    if bad or v.pose != "work":
        return bad
    if not v.hook:
        return (("The underground container hangs from the truck's own crane: it needs a loader crane at work with a hook on its boom", ("body_pose", "crane", "crane_pose", "crane_tool")),)
    _r, g = crane_place(v)
    d, y, z = v.hook
    if not g.f0 + .35 < d < g.f1 - .25 or abs(y) > .35:
        return ((f"The crane's hook hangs {d - (g.f0 + g.f1) / 2:+.1f} m from the middle of the hopper on the tail: turn it to 0° and set its reach", ("body_pose", "crane_turn", "crane_reach", "crane_size", "body_length")),)
    need = g.ft + .10 + sum(BANK["pit"]) + .62
    if z < need:
        return ((f"The container would stand in the hopper: the crane's hook must hang at least {math.ceil((need + v.frame_z) * 2) / 2:.1f} m above the road; this one gets to {z + v.frame_z:.1f} m", ("body_pose", "crane_lift", "crane_size", "crane_reach")),)
    return ()


CRANE_READY = (
    _ready("white_orange", "White, orange pillar", "RAL 9016", "RAL 9016", "RAL 9016", "RAL 9016", frame="RAL 7021"),
    _ready("white_green", "White, green frames", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 9016", "frames", frame="RAL 7021"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "RAL 2011", frame="RAL 7043"),
    _ready("blue_white", "Blue, white container", "RAL 5010", "RAL 9016", "RAL 5010", "RAL 5010", "frames", frame="RAL 7021"),
    _ready("green", "All green", "RAL 6018", "RAL 6018", "RAL 6018", "RAL 6018", frame="RAL 7021"),
    _ready("grey_lime", "Grey, lime frames", "RAL 7016", "RAL 7035", "RAL 6018", "RAL 7016", "frames", frame="RAL 7016"),
)
CRANE = Body("refuse_crane", "Refuse, with crane for underground containers", crane_make, weight=1, hangs=.05, over=RF.OVER, length=(5.0, 7.0, .05, 6.0), high=lambda v: crane_place(v)[1].ft + .39, width=lambda v: 2.55,
             usual={"left": ("side_guard",), "right": ("side_guard",)}, gives=("refuse", "low_tail"), needs=OVER_THE_REAR, least=lambda v: 3.0, standing=lambda v: v.pose != "road", check=crane_check, ready=CRANE_READY,
             letters=lambda v: RF.letters(crane_place(v)[0]), painted={"vessel": "Container", "second": "Frames", "works": "Tail and hopper"},
             fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("work", "Emptying an underground container with its crane", 0), O("tipped", "Tail up, emptied", 0))),
                     Field("lifter", "Bin lifter at the tail", (O("arms", "Comb and arms", 5), O("comb", "Comb, small bins", 4), O("none", "None", 4))),
                     Field("livery", "Paint", (O("plain", "One colour", 6), O("frames", "Frames in the second colour", 4))), USED), mass=lambda v: 2.8 + .50 * v.bed, asks=("bed", "frame_z", "hook"))


# --------------------------------------------------------------------------------------------- the drum
def drum_place(v):
    r = rear_own(v, bins="small", bin_look=v.bin_look)
    g = RF.shape(r)
    g.R = 1.17
    g.zm = SUB + .16 + g.R
    g.a, g.c = .52, g.seam(g.zm + g.R) - .16
    g.packs, g.mouth = False, .80                                                              # a screw instead of blade and slide; the mouth's radius
    return r, g


def mouth_plate(b, g, name, mat, o, off, r):
    """A plate that leans with the seam, ``off`` behind it, with a round mouth."""
    n0 = len(b.out)
    t = np.linspace(0, 2 * math.pi, b.v.pick(49, 21, 13))[:-1]
    b.sheet(name, mat, o, "front", -.005, .005, holes=[[(r * math.cos(k), g.zm + r * math.sin(k)) for k in t]])
    lean = (g.seam(0) - g.seam(1.0))
    M = np.array([[1.0, 0, lean], [0, 1.0, 0], [0, 0, 1.0]])
    b.out[n0:] = [p.moved(M, np.array([-(g.seam(0) + off), 0, 0])) for p in b.out[n0:]]


@within
def drum_make(b, v):
    r, g = drum_place(v)
    b.keep = ("DRUM", "TAIL SIDE", "LIFT ARM", "BIN PLATE", "RAM BARREL", "RAM ROD", "WASTE BIN", "HOPPER TROUGH", "DRUM FRAME") if b.near else ()
    now = RF.UP if v.pose == "tipped" else 0.0
    b.v = r
    b.subframe(.04, g.L - RF.OVER - .02, mat="galv")
    with b.move("tailgate", g.hinge, "y", RF.UP, now):
        RF.tail(b, r, g)
        RF.lifter(b, r, g)
        mouth_plate(b, g, "FEED PLATE", "hopper_steel", [(-g.w + .02, g.z0 + .02), (g.w - .02, g.z0 + .02), (g.w - .02, g.T - .05), (-g.w + .02, g.T - .05)], .05, g.mouth)
        for s in (1, -1) if b.near else ():                                                          # it leads what falls in towards the mouth
            b.quad("FEED CHEEK", "hopper_steel", [(g.seam(.45) + .06, s * .70, .45), (g.seam(1.7) + .06, s * .84, 1.7), (g.seam(1.7) + .46, s * (g.w - .02), 1.7), (g.seam(.45) + .46, s * (g.w - .02), .45)], .008)
    b.logo = []
    # the plate frame between drum and tail leans with the seam
    zt, zb = g.T + .07, g.z0 - .06
    for s in (1, -1):
        b.beam("DRUM FRAME", "body", (g.seam(zb) - .105, s * (g.h - .064), zb), (g.seam(zt) - .105, s * (g.h - .064), zt), .128, .195, .012)
        b.ram((g.seam(g.T - .30) + .03, s * (g.w + .055), g.T - .30), _tail_boss(g, now, s), .052, .40 if now else .09, "black")
        for q in (.30, .11):
            b.sheet("HINGE EYE", "body", rounded([(g.hinge[0] - .17, g.T - .06), (g.hinge[0] + .07, g.T - .06), (g.hinge[0] + .075, g.T + .11), (g.hinge[0] - .06, g.T + .13)], .05, 4), "side", s * (g.h - q) - .015, s * (g.h - q) + .015)
        b.lathe("HINGE PIN", "steel", [(0, -.13), (.040, -.13), (.040, .13), (0, .13)], (g.hinge[0], s * (g.h - .20), g.hinge[2]), "y", 16)
    b.beam("DRUM FRAME", "body", (g.seam(g.T) - .10, -g.h + .10, g.T + .03), (g.seam(g.T) - .10, g.h - .10, g.T + .03), .15, .085, .012)
    b.beam("DRUM FRAME", "body", (g.seam(g.z0) - .10, -g.h + .10, g.z0), (g.seam(g.z0) - .10, g.h - .10, g.z0), .15, .12, .012)
    c_ = lambda z: g.seam(z) - .10                                                                  # noqa: E731
    P = [(-g.h + .10, g.z0), (g.h - .10, g.z0), (g.h - .10, g.T), (-g.h + .10, g.T)]
    mouth_plate(b, g, "DRUM SHIELD", "body", P, -.10, g.mouth + .06)
    t = np.linspace(0, 2 * math.pi, b.v.pick(61, 25, 13))                                            # a collar closes the wedge between the upright end of the drum and the leaning frame
    ring = lambda q, d=None: [(-(d if d is not None else c_(g.zm + q * math.sin(k))), q * math.cos(k), g.zm + q * math.sin(k)) for k in t]                     # noqa: E731
    b.bent_plate("DRUM COLLAR", np.array([ring(g.R - .035, g.c - .08), ring(g.R - .035)]), .008, "galv", away=(-g.c, 0, g.zm), angle=40)
    if b.near:
        b.lathe("DRUM SEAL", "rubber", [(g.R - .045, -.035), (g.R - .012, -.035), (g.R - .012, .035), (g.R - .045, .035)], (g.c - .085, 0, g.zm), "x", 60 if b.close else 24)
    # the drum: a cylinder with a dished front, a cone that runs into the frame; the screw inside shows as a weld that winds round it
    R, a, c = g.R, g.a, g.c
    prof = [(0, -.13), (.42, -.12), (.80, -.075), (1.04, -.01), (1.13, .06), (R, .16), (R, c - a - .30), (R - .05, c - a - .10), (R - .10, c - a), (g.mouth + .10, c - a), (g.mouth + .10, c - a - .02)]
    with b.move("drum", (a, 0, g.zm), "x", 360.0, 0.0):
        b.lathe("DRUM", "body", prof, (a, 0, g.zm), (-1, 0, 0), 72, angle=32)
        m, deep = g.mouth + .10, 1.1                                                              # what one sees through the mouth: the cone's inside, the screw's two blades
        b.lathe("DRUM INSIDE", "hopper_steel", [(m, 0), (m + .10, -deep)], (c, 0, g.zm), (-1, 0, 0), b.v.pick(48, 20, 10))
        b.lathe("DRUM DARK", "dark", [(0, 0), (m + .10, 0)], (c - deep, 0, g.zm), (-1, 0, 0), b.v.pick(40, 16, 10))
        for k in (0, 1) if b.near else ():
            q = np.linspace(0, 1, 31 if b.close else 9)
            G = np.array([[(-(c + .10 - deep * u), r * math.cos(math.pi * (k + 1.9 * u)), g.zm + r * math.sin(math.pi * (k + 1.9 * u))) for r in np.linspace(m - .34, m + .07 * u, 4)] for u in q])
            b.bent_plate("DRUM SCREW", G, .010, "worn_steel", away=(-(c - 5), 0, g.zm), angle=50)
        if b.near:
            turns, n = (c - a - .5) / 1.15, 40
            for k in (0, 1) if b.close else ():
                t = np.linspace(0, 2 * math.pi * turns, round(n * turns) + 1)
                b.pipe("DRUM WELD", "body", [(a + .20 + (c - a - .52) * q / t[-1], (R + .003) * math.cos(q + math.pi * k), g.zm + (R + .003) * math.sin(q + math.pi * k)) for q in t], .010, 4)
            for x in (a + .24, c - .42):
                b.lathe("DRUM RING", "body", [(R - .002, -.055), (R + .022, -.055), (R + .022, .055), (R - .002, .055)], (x, 0, g.zm), "x", 72)
    for s in (1, -1):                                                                               # rollers under the rear ring, the gearbox in front
        q = math.radians(-58)
        y, z = (R + .115) * math.cos(q), g.zm + (R + .115) * math.sin(q)
        b.lathe("DRUM ROLLER", "steel", [(0, -.06), (.09, -.06), (.09, .06), (0, .06)], (c - .42, s * y, z), "x", 20)
        b.sheet("ROLLER STAND", "chassis", rounded([(s * y - .13, SUB), (s * y + .13, SUB), (s * y + .06, z + .05), (s * y - .06, z + .05)], .03, 2), "front", c - .33, c - .31)
        b.sheet("ROLLER STAND", "chassis", rounded([(s * y - .13, SUB), (s * y + .13, SUB), (s * y + .06, z + .05), (s * y - .06, z + .05)], .03, 2), "front", c - .53, c - .51)
        b.beam("DRUM STAND", "chassis", (.22, s * .46, SUB), (.30, s * .22, g.zm - .10), .12, .10, .008)
    b.box("GEARBOX PLATE", "chassis", (.22, .36), (-.34, .34), (g.zm - .34, g.zm + .10), .02)
    b.lathe("GEARBOX", "castiron", [(0, 0), (.27, 0), (.27, .10), (.20, .13), (.20, .24), (0, .24)], (.30, 0, g.zm), (-1, 0, 0), 28)
    b.lathe("DRUM MOTOR", "black", [(0, 0), (.10, 0), (.10, .20), (0, .22)], (.24, .0, g.zm), "x", 18)
    b.box("SIDE SILL", "body", (.10, g.seam(g.z0) - .20), (1.12, 1.18), (SUB - .055, SUB + .055), .012, 2, both=True)
    for d in np.linspace(.35, g.seam(g.z0) - .5, 5) if b.near else ():
        b.beam("SILL ARM", "chassis", (d, .46, SUB - .04), (d, 1.13, SUB - .04), .05, .06, .004, both=True)
    b.tape(.14, g.seam(g.z0) - .25, 1.182, SUB + .022, .045)
    b.side_markers(1.182, SUB - .025, .4, g.seam(g.z0) - .5)
    if v.livery == "ring":
        with b.move("drum", (a, 0, g.zm), "x", 360.0, 0.0):
            m = .5 * (a + c)
            b.lathe("SECOND RING", "body", [(R - .002, -.42), (R + .015, -.42), (R + .015, .42), (R - .002, .42)], (m, 0, g.zm), "x", 72)
    b.boxes = [((c - a, 1.6 * R, 1.8 * R), (-(a + c) / 2, 0, g.zm)), ((RF.FOOT + .5, 2 * g.w, 2.3), (-(g.L - (RF.FOOT + .5) / 2), 0, g.T - 1.2))]
    m = rear_zones(b.done(1), v.livery == "frames")
    for p in m.parts:
        if p.name.startswith("SECOND"):
            p.zone = 5
    return m


def _tail_boss(g, now, s):
    c = np.array([-(g.seam(g.T - .30) + .70), 0, g.T - .97])
    h = np.array([-g.hinge[0], 0, g.hinge[2]])
    q = turn("y", now) @ (c - h) + h
    return (-float(q[0]), s * (g.w + .055), float(q[2]))


DRUM_READY = (
    _ready("white", "All white", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 9016", frame="RAL 7021"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "RAL 2011", frame="RAL 7043"),
    _ready("white_ring", "White, a green ring round the drum", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 6018", "ring", frame="RAL 7021"),
    _ready("blue_white", "Blue, white drum", "RAL 5010", "RAL 9016", "RAL 5010", "RAL 5010", "frames", frame="RAL 7021"),
    _ready("green_cream", "Green, cream drum", "RAL 6005", "RAL 9001", "RAL 6005", "RAL 6005", "frames", frame="RAL 6005"),
    _ready("brown", "Cream, a brown ring: kitchen waste", "RAL 9001", "RAL 9001", "RAL 8002", "RAL 8002", "ring", frame="RAL 7021"),
)
DRUM = Body("refuse_drum", "Refuse, turning drum", drum_make, weight=1, hangs=.05, over=RF.OVER, length=(5.0, 8.0, .05, 7.0), high=lambda v: max(RF.high(drum_place(v)[0]), 2.63), width=lambda v: 2.55,
            usual={"left": ("side_guard",), "right": ("side_guard",)}, gives=("closed", "refuse", "low_tail"), least=lambda v: 4.0, standing=lambda v: v.pose != "road", ready=DRUM_READY,
            check=lambda v, lay: RF.check(rear_own(v), lay), letters=lambda v: [], painted={"vessel": "Drum", "second": "Second colour", "works": "Tail"},
            fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("lift", "Lifting bins", 0), O("tipped", "Tail up, emptied", 0))), Field("livery", "Paint", (O("plain", "One colour", 6), O("ring", "A ring round the drum", 4), O("frames", "Frames in the second colour", 3))),
                    Field("bin_look", "Bins' colour", (O("grey", "Grey", 5), O("green", "Green", 4), O("blue", "Blue", 3), O("black", "Black", 2))), USED), mass=lambda v: 2.7 + .52 * v.bed, asks=("bed",))
MODULES = (SIDE, FRONT, CRANE, DRUM)
