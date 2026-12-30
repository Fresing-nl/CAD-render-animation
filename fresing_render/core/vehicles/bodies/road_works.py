"""Road works (task 0894f; first version 0883i): a deck with drop sides, a cabinet or a headboard behind the cab, cones, signs and barriers, a place to set cones from at the
side, the arrow board that folds down over the load – and the crash cushion, a thing of its own at the truck's rear, that folds up whole or in two halves on itself.
"""
from __future__ import annotations

from dataclasses import replace

from ..paint import Ready
from ..truck_frame import Body, Field, Option, Thing
from ._booms import SUB, Rig, circle, hull, math, np, rounded, turn
from ._special import floor, rails_strong, tagged_lamp

DECK = SUB + .14
Y = 1.25
C = Y - .03                                                  # its side: the drip edge over its doors is what stands out most
TALL = 1.72                                                 # the cabinet above the deck
LOCK = .95                                                  # ... and how long
WELL = (.90, .14, .60, -.26)                                # the cone setter's place: from, to (before the rear end), how wide, its floor
MATRIX = [(y, 0.0) for y in (-.44, -.22, 0.0, .22, .44)]    # the arrow's shaft; the heads left and right
HEAD = [(.86, 0.0), (.68, .18), (.68, -.18), (.50, .36), (.50, -.36)]


def stand(v):
    """(how far the arrow board is up 0 … 1, what it shows)."""
    got = getattr(v, "stand", None)
    return got if got else (0.0 if v.board in ("folded", "none") else 1.0, v.board if v.board in ("left", "right", "corners") else "off")


# ------------------------------------------------------------------------------------------------ the arrow board
def lamps_on(show):
    """[(y, z, lit)] of the board's lamps: a shaft that both arrows share and a head on either side; "corners" = the outer corners only (take care, no side said)."""
    out = [(y, z, show in ("left", "right")) for y, z in MATRIX]
    for s, name in ((1, "left"), (-1, "right")):
        out += [(s * y, z, show == name or (show == "corners" and abs(z) > .3)) for y, z in HEAD]
    return out


def arrow(b, v, d, z, up, show):
    """The board: stripes along its foot, the blue disc with its arrow, the lamps in a black field, two large flashing lamps above; its back has ribs and a cable box."""
    w, h = 2.24, 2.10
    with b.move("arrow_board", (d, 0, z), "y", 90.0, 90.0 * (1 - up)):
        b.box("ARROW BOARD", "yellow_hose" if v.back == "yellow" else "plate_white" if v.back == "white" else "grey", (d, d + .030), (-w / 2, w / 2), (z, z + h), .006)
        for y in (-w / 2 + .012, w / 2 - .012):
            b.beam("BOARD FRAME", "alu", (d + .012, y, z), (d + .012, y, z + h), .05, .064, .008)
        for q in (z + .012, z + h - .012):
            b.beam("BOARD FRAME", "alu", (d + .012, -w / 2, q), (d + .012, w / 2, q), .05, .064, .008)
        b.stripes("front", (-w / 2 + .04, w / 2 - .04), (z + .05, z + .40), d + .031, step=.17 if b.near else .42, out=1)
        c = z + .80
        n = 40 if b.close else 20
        b.sheet("DISC RIM", "plate_white", circle(0, c, .345, n), "front", d + .031, d + .036)
        b.sheet("DISC", "mark_blue", circle(0, c, .325, n), "front", d + .036, d + .0385)
        a = math.radians({"right": 45, "left": -45, "corners": 0}.get(show, -45))
        R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        o = [(-.042, .22), (.042, .22), (.042, -.06), (.145, .045), (.145, -.075), (0, -.225), (-.145, -.075), (-.145, .045), (-.042, -.06)]
        b.sheet("DISC ARROW", "plate_white", [(p[0], c + p[1]) for p in (R @ np.array(q) for q in o)], "front", d + .0385, d + .041)
        b.box("ARROW FIELD", "black", (d + .030, d + .040), (-w / 2 + .05, w / 2 - .05), (z + 1.18, z + h - .05), 0)
        m = z + 1.615
        for k, (y, zz, lit) in enumerate(lamps_on(show)):
            if lit or b.near:
                tagged_lamp(b, "ARROW LAMP", f"arrow_{k + 1}", .072, (d + .040, y, m + zz), lit)
                if not lit:                                               # a dark lens
                    b.out[-1 if not b.close else -2] = replace(b.out[-1 if not b.close else -2], mat="lens_off")
        for s in (1, -1):
            zf = z + h + .19
            b.lathe("FLASH LAMP HOUSING", "black", [(0, 0), (.14, .0), (.172, .03), (.172, .085), (.150, .085), (.150, .060), (0, .060)], (d - .035, s * .82, zf), (-1, 0, 0), 28)
            tagged_lamp(b, "FLASH LAMP", "arrow_flash." + ("L" if s > 0 else "R"), .148, (d + .028, s * .82, zf), show != "off")
            b.sheet("FLASH LAMP FOOT", "alu", [(s * .82 - .06, z + h - .02), (s * .82 + .06, z + h - .02), (s * .82 + .035, zf - .13), (s * .82 - .035, zf - .13)], "front", d - .01, d + .0)
        if b.near:
            for y in (-.70, 0, .70):
                b.beam("BOARD RIB", "alu", (d - .020, y, z + .03), (d - .020, y, z + h - .03), .05, .035, .004)
            for q in (.55, 1.15, 1.75) if b.close else ():
                b.beam("BOARD RIB", "alu", (d - .012, -w / 2 + .03, z + q), (d - .012, w / 2 - .03, z + q), .04, .022, .003)
        if b.close:
            b.box("CABLE BOX", "grey", (d - .085, d - .035), (.12, .34), (z + 1.30, z + 1.52), .008)
            for k, (y, zz, _lit) in enumerate(lamps_on(show)[:15:2]):
                b.pipe("LAMP CABLE", "rubber", [(d - .04, .22, z + 1.52), (d - .012, .22 + (y - .22) * .4, z + 1.62), (d - .004, y, m + zz)], .005, 5, bend=.03)
        for s in (1, -1):                                                 # its hinges, the ears its rams pull at
            b.lugs("RAM EAR", "alu", (d - .045, z + .40), [(d + .002, z + .32), (d + .002, z + .48)], .034, .072, .010, y=s * .55, pin=False)
            b.box("EAR PLATE", "alu", (d - .008, d + .001), (s * .55 - .09, s * .55 + .09), (z + .28, z + .52), .003)
            b.lugs("BOARD HINGE", "alu", (d, z), [(d - .01, z + .16), (d + .02, z + .16)], .035, .05, .008, y=s * .70)


def mast(b, v, L):
    """The frame the board stands on, two rams that turn it up, the catch it lies on when folded."""
    if v.board == "none":
        return
    up, show = stand(v)
    d, z = L - .24, DECK + 1.00
    for s in (1, -1):
        b.beam("BOARD MAST", "second", (d - .04, s * .92, DECK), (d - .04, s * .92, z - .055), .08, .08, .008)
        b.beam("BOARD STRUT", "second", (d - .62, s * .92, DECK), (d - .07, s * .92, z - .30), .06, .06, .006)
        b.box("MAST FOOT", "second", (d - .74, d + .06), (s * .92 - .07, s * .92 + .07), (DECK, DECK + .014), .003)
        b.bolts([(d - .68, s * .92 + q, DECK + .014) for q in (-.045, .045)] + [(d + .035, s * .92 + q, DECK + .014) for q in (-.045, .045)], "z", .010)
        f, r = (d - .55, z - .50), .40                                    # the ram stands with its foot on a post of the table and pulls at an ear on the board's back
        b.beam("RAM POST", "second", (f[0], s * .55, DECK), (f[0], s * .55, f[1] - .06), .07, .07, .006)
        b.beam("RAM POST", "second", (f[0], s * .55, f[1] - .09), (d - .05, s * .55, z - .07), .05, .05, .005)
        b.box("MAST FOOT", "second", (f[0] - .08, f[0] + .08), (s * .55 - .08, s * .55 + .08), (DECK, DECK + .014), .003)
        b.lugs("RAM EAR", "second", f, [(f[0] - .035, f[1] - .07), (f[0] + .035, f[1] - .07)], .036, .072, .012, y=s * .55, pin=False)
        a = math.radians(90 * up)
        b.cylinder((f[0], s * .55, f[1]), (d - r * math.cos(a) - .045 * math.sin(a), s * .55, z + r * math.sin(a) - .045 * math.cos(a)), .032, .5, stroke=.42, stages=2 if up > .6 else 1, mat="steel_grey")
    b.beam("BOARD MAST", "second", (d - .04, -.96, z - .055), (d - .04, .96, z - .055), .08, .08, .008)
    if L > 4.0:                                                           # what it lies on
        e = d - 1.75
        for s in (1, -1):
            b.beam("BOARD REST", "second", (e, s * 1.05, DECK), (e, s * 1.05, z - .07), .06, .06, .006)
        b.beam("BOARD REST", "second", (e, -1.05, z - .075), (e, 1.05, z - .075), .05, .05, .006)
        b.box("REST PAD", "rubber", (e - .03, e + .03), (-1.0, 1.0), (z - .05, z - .036), 0)
    arrow(b, v, d, z, up, show)
    if b.near:
        b.hose([(d - .30, .60, DECK + .02), (d - .42, .57, z - .72), (d - .54, .52, z - .44)], .010)


# ------------------------------------------------------------------------------------------------ the load
def sign(b, d, y, z, kind):
    """A folding sign upright in its rack: a triangle, a round or a board on a post, with a rubber foot."""
    b.box("SIGN FOOT", "rubber", (d, d + .80), (y - .045, y + .045), (z, z + .09), .010)
    m = d + .40
    b.beam("SIGN POST", "galv", (m, y - .022, z + .05), (m, y - .022, z + 1.02), .040, .024, .003)
    if kind == "round":
        a, i, c = circle(m, z + .80, .30, 32), circle(m, z + .80, .235, 32), (m, z + .80)
    elif kind == "triangle":
        a, i, c = rounded([(m - .37, z + .50), (m + .37, z + .50), (m, z + 1.14)], .05, 4), rounded([(m - .255, z + .565), (m + .255, z + .565), (m, z + 1.005)], .03, 3), (m, z + .69)
    else:
        b.box("SIGN", "plate_white", (m - .40, m + .40), (y - .006, y + .001), (z + .42, z + .72), .003)
        b.stripes("side", (m - .39, m + .39), (z + .43, z + .71), y + .001, step=.12, out=1)
        return
    b.sheet("SIGN", "galv", a, "side", y - .006, y - .002)
    b.sheet("SIGN", "red_hose", a, "side", y - .002, y + .001)
    b.sheet("SIGN", "plate_white", i, "side", y + .001, y + .0022)
    if kind == "round" and b.close:                                       # a bar across, a black figure
        b.box("SIGN MARK", "black", (c[0] - .15, c[0] + .15), (y + .0022, y + .0032), (c[1] - .03, c[1] + .03), 0)
    elif b.close:
        b.sheet("SIGN MARK", "black", rounded([(c[0] - .022, c[1] + .16), (c[0] + .022, c[1] + .16), (c[0] + .012, c[1] - .01), (c[0] - .012, c[1] - .01)], .006, 2), "side", y + .0022, y + .0032)
        b.sheet("SIGN MARK", "black", circle(c[0], c[1] - .05, .018, 12), "side", y + .0022, y + .0032)


def barrier(b, d, y, z):
    """A barrier of red and white boards on two feet, lying upright in the rack."""
    b.beam("BARRIER", "plate_white", (d, y, z + .60), (d + 1.45, y, z + .60), .030, .25, .010)
    for k in range(4):
        b.box("BARRIER RED", "red_hose", (d + .02 + .37 * k, d + .20 + .37 * k), (y - .0165, y + .0165), (z + .476, z + .724), .003)
    for q in (.12, 1.33):
        b.beam("BARRIER POST", "plate_white", (d + q, y, z + .02), (d + q, y, z + .50), .025, .05, .004)
        b.box("BARRIER FOOT", "rubber", (d + q - .10, d + q + .10), (y - .04, y + .04), (z, z + .06), .008)


def load(b, v, a, e):
    """Cones in stacks between bars, signs and barriers in a rack, foot plates, flashing lamps in their crate, a generator."""
    if v.carries == "empty" or e - a < 1.0:
        return
    z = DECK + .003
    left, right = v.carries in ("cones", "mixed"), v.carries in ("signs", "mixed")
    k = 0
    if left:
        for d in np.arange(a + .30, e - .24, .46):
            for y in (.92, .46) + (() if right else (.0, -.46)):
                b.cone(float(d), y, z, .75, 5 - k % 3 if d < a + 1.7 else 3 + k % 2)
                k += 1
                if k >= (6 if right else 12):
                    break
            if k >= (6 if right else 12):
                break
        for y in (1.16, .22 if right else -.70):
            b.pipe("CONE RAIL", "galv", [(a + .05, y, z), (a + .05, y, z + .42), (min(e, a + 1.75), y, z + .42), (min(e, a + 1.75), y, z)], .017, 8, bend=.07)
    if right or v.carries == "cones":
        ys = (-1.10, -.98, -.86, -.74) if v.carries == "cones" else (-1.10, -.98, -.86, -.74, -.62, -.50, -.38) if v.carries == "mixed" else (-1.10, -.98, -.86, -.74, -.62, -.50, -.38, 1.10, .98, .86, .74)
        for j, y in enumerate(ys):
            sign(b, a + .12 + .03 * (j % 3), y, z, ("triangle", "round", "triangle", "board")[j % 4])
        for d in (a + .09, a + 1.02):
            for s in ((-1, 1) if v.carries == "signs" else (-1,)):
                y1 = s * .30 if s < 0 and v.carries != "cones" else s * .66
                b.pipe("SIGN RACK", "galv", [(d, s * 1.16, z), (d, s * 1.16, z + .48), (d, y1, z + .48), (d, y1, z)], .018, 8, bend=.05)
        if e - a > 2.9 and right:
            for j in range(4):
                barrier(b, a + 1.20, -1.08 + .10 * j, z)
            for q in (a + 1.17, a + 2.68):
                b.pipe("SIGN RACK", "galv", [(q, -1.16, z), (q, -1.16, z + .40), (q, -.70, z + .40), (q, -.70, z)], .018, 8, bend=.05)
    if v.carries in ("signs", "mixed") and e - a > 1.9 and b.near:       # a generator and a crate of lamps in the middle
        d = a + 1.30 if v.carries == "signs" else a + 1.95 if e - a > 2.7 else None
        if d is not None:
            y = .55
            b.box("GENERATOR TANK", "orange_plate", (d, d + .52), (y - .17, y + .17), (z + .30, z + .45), .05, 3)
            b.box("GENERATOR", "black", (d + .02, d + .50), (y - .16, y + .16), (z + .05, z + .30), .03, 2)
            for s in (1, -1):
                b.pipe("GENERATOR FRAME", "black", [(d - .03, y + s * .20, z + .02), (d - .03, y + s * .20, z + .47), (d + .55, y + s * .20, z + .47), (d + .55, y + s * .20, z + .02), (d - .03, y + s * .20, z + .02)], .014, 8, bend=.05)
            b.lathe("STARTER", "grey", [(0, 0), (.08, 0), (.08, .03), (.05, .05), (0, .05)], (d + .26, y + .16, z + .18), "y", 20)


def shelves(b, k, d0, d1, z0, z1, y0, y1):
    """The inside of a cabinet: shelves with crates, lamps for the cones, a coil of rope, coats on their hook."""
    s = 1 if y1 > 0 else -1
    lo, hi = sorted((abs(y0), abs(y1)))
    Yb = lambda p, q: tuple(sorted((s * p, s * q)))                       # noqa: E731
    for q, z in enumerate((z0 + .42, z0 + .84, z0 + 1.22)):
        b.box("SHELF", "galv", (d0, d1), Yb(hi - .55, hi - .04), (z, z + .018), 0)
        for j in range(2):
            d = d0 + .05 + j * (d1 - d0) / 2
            b.box("CRATE", ("orange_plate", "grey", "yellow_hose")[(q + j) % 3], (d, d + (d1 - d0) / 2 - .10), Yb(hi - .48, hi - .08), (z + .02, z + .22), .012)
            for m in range(3) if q == 1 and b.close else ():
                b.lathe("CONE LAMP", "lens_amber", [(.045, 0), (.045, .06), (.02, .09), (0, .09)], (d + .06 + .10 * m, s * (hi - .20), z + .22), "z", 12)
    b.lathe("ROPE", "yellow_hose", [(.10, 0), (.20, .02), (.20, .14), (.10, .16)], ((d0 + d1) / 2, s * (hi - .28), z0 + .01), "z", 22)


# ------------------------------------------------------------------------------------------------ the deck
def well(b, v, L):
    """The cone setter's place: a low floor at the rear corner with a seat, a bar before it, a lamp and a bell; cones stand within reach."""
    if v.well == "none":
        return
    s = 1 if v.well == "left" else -1
    d0, d1, w, z = L - WELL[0], L - WELL[1], WELL[2], WELL[3]
    yy = lambda a, c: tuple(sorted((s * a, s * c)))                       # noqa: E731
    b.box("WELL FLOOR", "alu", (d0, d1), yy(Y - w, Y - .02), (z, z + .012), 0)
    b.chequer((d0 + .02, d1 - .02), yy(Y - w + .02, Y - .04), z + .012, pitch=.05)
    b.box("WELL WALL", "galv", (d0 - .010, d0), yy(Y - w, Y - .02), (z, DECK), 0)
    b.box("WELL WALL", "galv", (d1, d1 + .010), yy(Y - w, Y - .02), (z, DECK), 0)
    b.box("WELL WALL", "galv", (d0, d1), yy(Y - w - .010, Y - w), (z, DECK), 0)
    b.box("WELL EDGE", "yellow_hose", (d0, d1), yy(Y - .028, Y - .006), (z - .03, z + .05), .006)
    m = d1 - .20
    b.box("SEAT", "black", (m - .17, m + .17), yy(Y - w + .06, Y - w + .42), (.24, .30), .025, 2)
    b.box("SEAT BACK", "black", (m + .13, m + .18), yy(Y - w + .08, Y - w + .40), (.36, .66), .02, 2)
    b.pipe("SEAT FRAME", "yellow_hose", [(m, s * (Y - w + .24), z), (m, s * (Y - w + .24), .24)], .030, 10)
    b.pipe("SEAT FRAME", "yellow_hose", [(m + .15, s * (Y - w + .24), .26), (m + .17, s * (Y - w + .24), .42)], .018, 8)
    for q in (d0 + .03, d1 - .03):
        b.pipe("WELL POST", "yellow_hose", [(q, s * (Y - .05), z + .01), (q, s * (Y - .05), DECK + .62)], .021, 10)
    b.pipe("WELL BAR", "yellow_hose", [(d0 + .03, s * (Y - .05), DECK + .60), (d1 - .03, s * (Y - .05), DECK + .60)], .021, 10)
    b.pipe("WELL BAR", "yellow_hose", [(d0 + .03, s * (Y - .05), DECK + .25), (d1 - .03, s * (Y - .05), DECK + .25)], .016, 9)
    if b.near:
        b.box("BELL BOX", "yellow_hose", (d0 + .02, d0 + .05), yy(Y - .30, Y - .20), (.35, .50), .008)
        b.lathe("STOP BUTTON", "red_hose", [(0, .03), (.022, .026), (.022, .015), (.012, .012), (.012, 0), (0, 0)], (d0 + .05, s * (Y - .25), .43), (-1, 0, 0), 14)


def make(v):
    b, L = Rig(v), v.length
    b.keep = ("DROP SIDE", "TAIL BOARD", "SIDE POST", "EDGE BEAM", "REAR BEAM", "DECK", "ARROW BOARD", "ARROW FIELD", "BOARD FRAME", "BOARD MAST", "DISC", "DISC RIM", "SIGN", "CONE", "BARRIER", "HEADBOARD", "HEADBOARD POST", "SIGN RACK", "CONE RAIL", "WELL BAR", "WELL POST", "SEAT",
              "WELL FLOOR", "RAM BARREL", "RAM ROD") if v.near else ()
    y = Y
    b.subframe()
    lock = LOCK if v.style == "lockers" else 0.0                         # a cabinet across behind the cab
    s0 = {"left": 1, "right": -1}.get(v.well, 0)
    w0 = L - WELL[0]
    if s0:                                                                # the deck leaves the setter's place open
        b.box("DECK", "plywood", (.05, w0 - .01), (-y + .06, y - .06), (DECK - .03, DECK), 0)
        b.box("DECK", "plywood", (w0 - .01, L - .04), tuple(sorted((-s0 * (y - .06), s0 * (y - WELL[2] - .01)))), (DECK - .03, DECK), 0)
        b.box("DECK", "plywood", (L - WELL[1] + .01, L - .04), tuple(sorted((s0 * (y - WELL[2] - .01), s0 * (y - .06)))), (DECK - .03, DECK), 0)
    else:
        b.box("DECK", "plywood", (.05, L - .04), (-y + .06, y - .06), (DECK - .03, DECK), 0)
    for d in np.arange(.3, L - .1, .55) if b.near else ():
        cut = s0 and d > w0 - .05
        b.box("CROSS BEARER", "chassis", (d - .025, d + .025), (-y + .05 if not (cut and s0 < 0) else -y + WELL[2] + .02, y - .05 if not (cut and s0 > 0) else y - WELL[2] - .02), (SUB, DECK - .03), 0)
    for s in (1, -1):
        for q0, q1 in ((0.0, w0 - .012), (L - WELL[1] + .012, L)) if s == s0 else ((0.0, L),):
            b.box("EDGE BEAM", "second", (q0, q1), tuple(sorted((s * (y - .055), s * y))), (DECK - .13, DECK + .012), .010)
    b.box("REAR BEAM", "second", (L - .05, L), (-y, y), (DECK - .13, DECK + .012), .010)
    if lock:
        shut = "roller" if v.shutters == "roller" else "flap"
        for s in (1, -1):
            b.lockers("CABINET", "body", .04, .04 + lock, DECK, DECK + TALL, C, 1.2, 1, s, v.doors == "open", "cabinet", hinge="front", inside=shelves, shut=shut)
        for s in (1, -1) if b.near else ():
            for z in (DECK + .22, DECK + .86, DECK + 1.50):
                b.pipe("CABINET HINGE", "galv", [(.052, s * (C + .010), z - .05), (.052, s * (C + .010), z + .05)], .011, 9)
            b.box("CABINET DRIP", "galv", (.03, .05 + lock), tuple(sorted((s * C, s * (C + .030)))), (DECK + TALL - .012, DECK + TALL), .003)
            if v.doors != "open" and shut == "flap" and b.close:
                for z in np.arange(DECK + .16, DECK + .36, .035):
                    b.box("CABINET VENT", "black", (.30, .72), tuple(sorted((s * (C - .001), s * (C + .004)))), (z, z + .014), 0)
                b.stickers(.24, s * (C + .0005), DECK + .66, "y", s, "wpb")
            b.pipe("CABINET STEP", "galv", [(.22, s * (y - .06), SUB), (.22, s * (y - .06), -.34), (.80, s * (y - .06), -.34), (.80, s * (y - .06), SUB)], .016, 9, bend=.05)
            b.box("STEP TREAD", "galv", (.24, .78), tuple(sorted((s * (y - .16), s * (y - .02)))), (-.36, -.335), .004)
        b.box("CABINET ROOF", "body", (.02, .06 + lock), (-C - .004, C + .004), (DECK + TALL, DECK + TALL + .04), .015)
        b.sheet("CABINET BACK", "body", rounded([(-C + .03, DECK + .01), (C - .03, DECK + .01), (C - .03, DECK + TALL), (-C + .03, DECK + TALL)], .02, 2), "front", lock + .04, lock + .052)
        if b.near:
            for q in (-.95, -.60):
                b.pipe("ROOF LADDER", "galv", [(lock + .16, q, DECK + .16), (lock + .16, q, DECK + TALL + .10), (lock - .08, q, DECK + TALL + .16), (lock - .16, q, DECK + TALL + .04)], .016, 9, bend=.08)
            for z in np.arange(DECK + .35, DECK + TALL + .02, .28):
                b.pipe("ROOF LADDER", "galv", [(lock + .16, -.95, z), (lock + .16, -.60, z)], .013, 8)
    else:
        for q in (-1.18, -.4, .4, 1.18):
            b.beam("HEADBOARD POST", "second", (.05, q, SUB), (.05, q, DECK + 1.24), .07, .06, .006)
        for z in np.arange(DECK + .03, DECK + .75, .20):
            b.box("HEADBOARD", "body", (.02, .045), (-y + .02, y - .02), (z, z + .194), .008)
        b.beam("HEADBOARD POST", "second", (.05, -y + .04, DECK + 1.24), (.05, y - .04, DECK + 1.24), .06, .06, .006)
        if b.near:                                                        # a grid before the cab's window
            for q in np.linspace(-1.12, 1.12, 29 if b.close else 9):
                b.pipe("HEADBOARD GRID", "galv", [(.05, float(q), DECK + .82), (.05, float(q), DECK + 1.22)], .0045, 5)
            for z in (DECK + .92, DECK + 1.02, DECK + 1.12) if b.close else ():
                b.pipe("HEADBOARD GRID", "galv", [(.057, -1.15, z), (.057, 1.15, z)], .0045, 5)
    a = lock + .12 if lock else .10
    # ---- drop sides between posts
    for s in (1, -1):
        end = (w0 - .02) if s == s0 else L - .08
        m = max(1, round((end - a) / 1.9))
        w = (end - a) / m
        if w < .5:
            continue
        for k in range(m + 1):
            d = a + k * w
            b.beam("SIDE POST", "second", (d, s * (y - .034), DECK - .02), (d, s * (y - .034), DECK + .43), .06, .055, .006)
        for k in range(m):
            nm = f"side_{k + 1}" + (".L" if s > 0 else ".R")
            d0, d1 = a + k * w + .036, a + (k + 1) * w - .036
            with b.move(nm, ((d0 + d1) / 2, s * (y - .03), DECK + .015), "x", s * 175.0, 0.0):
                for q in range(2):
                    z = DECK + .02 + q * .20
                    b.sheet("DROP SIDE", "body", rounded([(d0, z), (d1, z), (d1, z + .196), (d0, z + .196)], .010, 2), "side", *sorted((s * (y - .045), s * (y - .020))), .004)
                    for zz in (.05, .10, .15) if b.close else ():
                        b.box("SIDE GROOVE", "body", (d0 + .02, d1 - .02), tuple(sorted((s * (y - .024), s * (y - .016)))), (z + zz - .005, z + zz + .005), .002)
                for d in (d0 + .06, d1 - .06):
                    b.box("SIDE CATCH", "galv", (d - .030, d + .030), tuple(sorted((s * (y - .022), s * (y - .006)))), (DECK + .29, DECK + .40), .004)
                    if b.close:
                        b.pipe("CATCH LEVER", "steel", [(d, s * (y - .004), DECK + .38), (d, s * (y - .001), DECK + .30)], .006, 8)
                for d in np.linspace(d0 + .18, d1 - .18, 3) if b.near else ():
                    b.pipe("SIDE HINGE", "galv", [(d - .035, s * (y - .012), DECK + .012), (d + .035, s * (y - .012), DECK + .012)], .009, 8)
    for s in (1, -1):
        with b.move("tail" + (".L" if s > 0 else ".R"), (L - .02, s * .6, DECK + .015), "y", -175.0, 0.0):
            o = (.01, y - .07) if s > 0 else (-y + .07, -.01)
            for q in range(2):
                b.box("TAIL BOARD", "body", (L - .045, L - .018), o, (DECK + .02 + .2 * q, DECK + .216 + .2 * q), .006)
            for q in (o[0] + .08, o[1] - .08):
                b.box("SIDE CATCH", "galv", (L - .020, L - .006), (q - .03, q + .03), (DECK + .29, DECK + .40), .004)
    if v.stripes == "yes" and b.near:
        for s in (1, -1):
            b.stripes("front", tuple(sorted((s * .55, s * 1.13))), (DECK + .05, DECK + .27), L - .0175, step=.13, lean=s, out=1)
    well(b, v, L)
    e = min(L - .75, w0 - .08 if s0 else L) if v.board != "none" else (w0 - .08 if s0 else L - .15)
    load(b, v, a + .04, e)
    mast(b, v, L)
    b.side_markers(y + .002, DECK - .06)
    b.tape(.2, (w0 if s0 else L) - .1, y + .002, DECK - .11, .025)
    b.tape_rear(L + .001, .3, 1.2, DECK - .06)
    top = DECK + TALL + .04 if lock else DECK + 1.27
    b.beacon(.12 if not lock else .5, 1.0, top, "body_beacon", both=True)
    b.work_lamp(.10 if not lock else lock + .09, .70, top - .14, "deck_work", both=True)
    if v.level == "light":
        names = ("DECK", "EDGE BEAM", "REAR BEAM", "DROP SIDE", "TAIL BOARD", "ARROW BOARD", "ARROW FIELD", "BOARD MAST", "CABINET ROOF", "CABINET BACK", "HEADBOARD", "SIGN", "DISC", "WARNING BOARD", "WELL FLOOR", "WELL BAR", "SEAT")
        cones = [p for p in b.out if p.name == "CONE"][:8]
        b.out = [p for p in b.out if p.lamp or p.name in names or p.name.startswith("CABINET")] + cones
        b.out = [p for p in b.out if p.name != "SIGN" or p.mat == "red_hose"]
        if v.board != "none" and stand(v)[0] > .5:                        # its lamps count more than its stripes from far away
            b.out = [p for p in b.out if p.lamp or p.name not in ("WARNING BOARD", "CABINET POST", "CABINET BACK", "TAIL BOARD", "EDGE BEAM", "DISC")]
    b.boxes = [((L, 2 * y, .55), (-L / 2, 0, DECK + .14)), *([((lock, 2 * C, 1.7), (-lock / 2 - .04, 0, DECK + .86))] if lock else [((.06, 2 * y, 1.2), (-.04, 0, DECK + .6))])]
    if v.board != "none" and stand(v)[0] > .5:
        b.boxes.append(((.08, 2.24, 2.2), (-(L - .23), 0, DECK + 2.1)))
    if lock:
        b.logo = [(s, -.04 - lock / 2, DECK + 1.25, .84 * lock, .4, C - .002) for s in (1, -1)]
    m = b.done(1)
    for p in m.parts:
        if p.mat == "second":
            p.zone, p.mat = 5, "body"
        elif p.mat == "steel_grey":
            p.mat = "panel_grey"
        elif p.mat == "body":
            p.zone = 4
    return m


# ------------------------------------------------------------------------------------------------ the crash cushion
H, W = .86, 2.36                                            # of the sheet: 1,190 high when down, 2,360 wide, 3,970 long; up 4,010 × 1,020 or 2,080 × 2,390


def lattice(b, d0, d1, z0, z1, y, mat, bays):
    """One side of the frame: two rails, posts and crossing flat bars that fold when it is hit."""
    for z in (z0 + .03, z1 - .03):
        b.beam("CUSHION RAIL", mat, (d0, y, z), (d1, y, z), .06, .06, .005)
    q = np.linspace(d0 + .03, d1 - .03, bays + 1)
    for d in q:
        b.beam("CUSHION POST", mat, (d, y, z0 + .05), (d, y, z1 - .05), .055, .05, .004)
    for a, c in zip(q[:-1], q[1:]) if b.near else ():
        for u, w in ((z0 + .07, z1 - .07), (z1 - .07, z0 + .07)):
            b.beam("CUSHION BRACE", mat, (a + .03, y + (.012 if u < w else -.012) * (1 if y > 0 else -1), u), (c - .03, y + (.012 if u < w else -.012) * (1 if y > 0 else -1), w), .012, .05, 0)
        if b.close:
            m = ((a + c) / 2, (z0 + z1) / 2)
            b.pipe("BRACE BOLT", "steel", [(m[0], y - .03, m[1]), (m[0], y + .03, m[1])], .012, 8)


def cartridge(b, d0, d1, z0, z1, mat):
    """A box of aluminium honeycomb: folded sheet with edges, seams, a plate with holes to lift it by."""
    w = W / 2 - .14
    b.box("CARTRIDGE", mat, (d0, d1), (-w, w), (z0, z1), .012)
    if not b.near:
        return
    for z in (z0, z1):
        for y in (-w, w):
            b.beam("CARTRIDGE EDGE", mat, (d0, y, z), (d1, y, z), .035, .035, .004)
    for d in np.linspace(d0, d1, 4)[1:-1]:
        b.box("CARTRIDGE SEAM", mat, (d - .012, d + .012), (-w - .004, w + .004), (z0 - .004, z1 + .004), .002)
    if b.close:
        b.bolts([(float(d), w + .0005, float(z)) for d in np.linspace(d0 + .06, d1 - .06, 9) for z in (z0 + .035, z1 - .035)], "y", .008, both=True)
        b.stickers(d0 + .16, w + .0005, (z0 + z1) / 2, "y", 1, "pwl")
        b.bolts([(float(d), float(y), z1 + .0005) for d in np.linspace(d0 + .06, d1 - .06, 8) for y in (-w + .035, w - .035)], "z", .008)
        for s in (1, -1):
            b.pipe("LIFTING EYE", "steel", [(d0 + .25, s * .5 - .04, z1), (d0 + .25, s * .5 - .04, z1 + .05), (d0 + .25, s * .5 + .04, z1 + .05), (d0 + .25, s * .5 + .04, z1)], .008, 8, bend=.02)


def cables(b, d0, d1, z, y):
    """The trigger cables that hold the frame straight until it is hit."""
    if b.close:
        for s in (1, -1):
            b.pipe("TRIGGER CABLE", "steel", [(d0 + .05, s * y, z), (d1 - .05, -s * y, z)], .006, 6)


def castor(b, d, y, z, ground, mat, down=True):
    """A wheel it is pushed about on: down when it lies on the road, folded up under the rail for the drive."""
    h = z - .045
    b.sheet("CASTOR EAR", mat, hull([(d, h)], .045, [(d - .06, z + .01), (d + .06, z + .01)]), "side", y - .040, y - .028)
    b.sheet("CASTOR EAR", mat, hull([(d, h)], .045, [(d - .06, z + .01), (d + .06, z + .01)]), "side", y + .028, y + .040)
    with b.move("castor." + ("L" if y > 0 else "R"), (d, y, h), "y", 90.0, 0.0 if down else 90.0):
        b.pipe("CASTOR PIN", "steel", [(d, y - .055, h), (d, y + .055, h)], .014, 10)
        b.beam("CASTOR POST", mat, (d, y, h + .02), (d, y, ground + .19), .05, .05, .005)
        for q in (-.032, .032):
            b.sheet("CASTOR FORK", "steel", hull([(d + .03, ground + .075)], .025, [(d - .04, ground + .20), (d + .04, ground + .20)]), "side", y + q - .003, y + q + .003)
        b.lathe("CASTOR WHEEL", "rubber", [(.0, -.022), (.066, -.022), (.075, -.012), (.075, .012), (.066, .022), (0, .022)], (d + .03, y, ground + .076), "y", 20)


def face(b, d, z0, z1, mats):
    """The impact face: a frame with a plate, stripes that slope down to the free sides."""
    b.box("IMPACT FACE", "galv", (d - .05, d), (-W / 2, W / 2), (z0, z1), .008)
    for s in (1, -1):
        b.stripes("front", tuple(sorted((s * .004, s * (W / 2 - .02)))), (z0 + .02, z1 - .02), d + .001, mats, step=.16 if b.near else .5, lean=s, out=1)


def tail_lamps(b, tag, d, z, y=1.02):
    for nm, kind, q, mat, fn in ((f"cushion_tail{tag}.L", "tail", y - .24, "lens_red", ""), (f"cushion_stop{tag}.L", "stop", y - .12, "lens_red", ""), (f"cushion_turn{tag}.L", "indicator", y, "lens_amber", "left")):
        b.lamp("CUSHION LAMP", nm, kind, (.022, .10, .10), (-(d + .012), q, z), (-1, 0, 0), .008 if b.close else 0, mat, both=True, function=fn)
    b.box("CUSHION LAMP BOX", "black", (d - .004, d + .006), (y - .31, y + .07), (z - .065, z + .065), .008, both=True)


def cushion(v):
    """Down it lies in line behind the truck; ``whole`` stands up on end (90 degrees), ``halves`` folds its rear half over the front one (180 degrees). ``v.stand`` = 0 up … 1 down."""
    b = Rig(v)
    now = getattr(v, "stand", None)
    now = (1.0 if v.pose == "down" else 0.0) if now is None else now
    g = -v.frame_z
    z0 = g + .30
    z1 = z0 + (H if v.kind == "whole" else H - .03)                      # (folded on itself it is twice that)
    mat = {"yellow": "yellow_hose", "orange": "orange_plate", "alu": "alu"}[v.boxes]
    fr = {"galv": "galv", "black": "black"}[v.frame]
    mats = ("lens_red", "plate_white") if v.marks == "red_white" else ("black", "yellow_hose")
    w = W / 2 - .06
    # what holds it: a frame on the truck's rails, a bar across, the pump box
    for s in (1, -1):
        b.box_beam("CUSHION ARM", fr, [(-.46, -.02), (-.46, -.20), (.02, g + .32), (.10, g + .32), (.10, -.02)], *sorted((s * .46, s * .54)))
        b.beam("BACK FRAME", fr, (.10, s * 1.05, z0), (.10, s * 1.05, z1), .08, .08, .006)
    for z in (z0 + .04, z1 - .04):
        b.beam("BACK FRAME", fr, (.10, -1.09, z), (.10, 1.09, z), .08, .08, .006)
    if v.kind == "whole":
        p = (.60, g + .60)
        end = 3.93
        for s in (1, -1):                                                 # arms from the back frame to the pins
            b.beam("PIN ARM", fr, (.12, s * .80, z0 + .06), (p[0], s * .80, p[1]), .07, .09, .006)
            b.beam("PIN ARM", fr, (.12, s * .80, p[1]), (p[0], s * .80, p[1]), .07, .09, .006) if b.near else None
            b.sheet("PIN PLATE", fr, hull([p], .075, [(p[0] - .16, p[1] - .06), (p[0] - .16, p[1] + .06)]), "side", *sorted((s * .765, s * .835)))
            b.lathe("CUSHION PIN", "steel", [(0, 0), (.036, 0), (.036, .30), (.058, .30), (.058, .325), (0, .325)], (p[0], s * .70, p[1]), (0, s, 0), 18)
            b.lugs("RAM EAR", fr, (.20, z0 + .02), [(.13, z0 - .02), (.13, z0 + .09)], .040, .085, .014, y=s * .62, pin=False)
        up = 90.0 * (1 - now)
        t = math.radians(up)
        for s in (1, -1):                                                 # the rams pull at a lever under the box
            q = (.42, -.36)
            h = (p[0] + q[0] * math.cos(t) - q[1] * math.sin(t), p[1] + q[0] * math.sin(t) + q[1] * math.cos(t))
            b.cylinder((.20, s * .62, z0 + .02), (h[0], s * .62, h[1]), .038, .55, stroke=.74, mat="black")
        with b.move("cushion", (p[0], 0, p[1]), "y", 90.0, up):
            m = (p[0] + end) / 2
            for s in (1, -1):                                             # the ears it turns on, the ears its rams push at
                for y0 in (.735, .855):
                    b.sheet("TURN EAR", fr, hull([p], .070, [(p[0] + .06, z0 + .03), (p[0] + .06, z1 - .05), (p[0] + .12, z0 + .03)]), "side", *sorted((s * y0, s * (y0 + .020))))
                q = (p[0] + .42, p[1] - .36)
                b.lugs("RAM EAR", fr, q, [(q[0] - .08, z0 + .012), (q[0] + .08, z0 + .012)], .040, .085, .014, y=s * .62, pin=False)
            b.beam("CUSHION CROSS", fr, (p[0] + .42, -w, z0 + .035), (p[0] + .42, w, z0 + .035), .12, .045, .004)
            for s in (1, -1):
                lattice(b, p[0] + .02, end - .05, z0, z1, s * w, fr, 6)
            for d in (p[0] + .05, m, end - .08):
                for z in (z0 + .03, z1 - .03):
                    b.beam("CUSHION CROSS", fr, (d, -w, z), (d, w, z), .055, .055, .004)
            cartridge(b, p[0] + .10, m - .05, z0 + .08, z1 - .08, mat)
            cartridge(b, m + .05, end - .13, z0 + .08, z1 - .08, mat)
            cables(b, p[0], m, z1 - .02, w)
            cables(b, m, end, z1 - .02, w)
            face(b, end, z0 - .06, z1 + .03, mats)
            for s in (1, -1):
                castor(b, p[0] + .45, s * w, z0, g + .06, fr, now > .5)
            tail_lamps(b, "", end, z1 - .10)
            with b.set_at((0, 0, 0)):                                     # what drivers behind see while it stands up: lamps and stripes on its underside
                R = turn("y", -90.0)
                n0, l0 = len(b.out), len(b.lamps)
                d = z0 - .0
                tail_lamps(b, "_up", 0.0, 0.0)
                for s in (1, -1):
                    b.stripes("front", tuple(sorted((s * .30, s * 1.10))), (.14, .42), .002, ("lens_red", "plate_white"), step=.12, lean=s, out=1)
                    b.box("REAR SIGN", "alu", (-.012, .0), tuple(sorted((s * .29, s * 1.11))), (.13, .43), .003)
                at = np.array([-(p[0] + .55), 0, d - .004])
                b.out[n0:] = [q.moved(R, at) for q in b.out[n0:]]
                b.lamps[l0:] = [replace(q, at=tuple(float(c) for c in R @ np.asarray(q.at) + at), aim=tuple(float(c) for c in R @ np.asarray(q.aim))) for q in b.lamps[l0:]]
        b.boxes = [((end, W, H), (-end / 2, 0, (z0 + z1) / 2))] if now > .5 else [((.95, W, 3.6), (-.5, 0, g + 2.2))]
    else:
        end, m = 3.93, 2.06
        for s in (1, -1):
            lattice(b, .15, m, z0, z1, s * w, fr, 3)
        for d in (.18, m - .03):
            for z in (z0 + .03, z1 - .03):
                b.beam("CUSHION CROSS", fr, (d, -w, z), (d, w, z), .055, .055, .004)
        cartridge(b, .24, m - .10, z0 + .08, z1 - .08, mat)
        cables(b, .15, m, z1 - .02, w)
        tail_lamps(b, "_up", m + .001, z0 + .14)
        for s in (1, -1):
            b.beam("CUSHION BRACE", fr, (m - .02, s * .1, z0 + .08), (m - .02, s * (w - .05), z1 - .08), .012, .05, 0)
            b.beam("CUSHION BRACE", fr, (m - .034, s * (w - .05), z0 + .08), (m - .034, s * .1, z1 - .08), .012, .05, 0)
            castor(b, m - .55, s * w, z0, g + .06, fr, now > .5)
            b.lugs("FOLD LUG", fr, (m, z1 + .035), [(m - .16, z1 - .01), (m - .03, z1 - .01)], .040, .09, .012, y=s * .85)
        up = 178.0 * (1 - now)
        for s in (1, -1):
            t = math.radians(up)
            q = (.34, .0)
            h = (m + q[0] * math.cos(t) - q[1] * math.sin(t), z1 + .035 + q[0] * math.sin(t) + q[1] * math.cos(t))
            f = (m - .80, z1 + .035)
            b.lugs("RAM EAR", fr, f, [(f[0] - .05, z1 - .055), (f[0] + .05, z1 - .055)], .030, .066, .010, y=s * .60, pin=False)
            b.cylinder((f[0], s * .60, f[1]), (h[0], s * .60, h[1]), .029, .6, stroke=.46, stages=2 if now > .5 else 1, mat="black")
            b.lugs("FOLD LINK", "steel", (m, z1 + .035), [(m - .10, z1 - .03), (m + .0, z1 - .03)], .036, .10, .010, y=s * .60)
        b.beam("CUSHION CROSS", fr, (m - .80, -w, z1 - .035), (m - .80, w, z1 - .035), .11, .045, .004)
        b.beam("CUSHION CROSS", fr, (m - .06, -w, z1 - .035), (m - .06, w, z1 - .035), .09, .045, .004)
        with b.move("cushion_2", (m, 0, z1 + .035), "y", 178.0, up):
            for s in (1, -1):
                lattice(b, m + .02, end - .05, z0, z1, s * w, fr, 3)
                b.lugs("RAM EAR", fr, (m + .34, z1 + .035), [(m + .29, z1 - .055), (m + .39, z1 - .055)], .030, .066, .010, y=s * .60, pin=False)
                b.sheet("FOLD EAR", fr, hull([(m, z1 + .035)], .040, [(m + .03, z1 - .01), (m + .16, z1 - .01)]), "side", s * .85 - .03, s * .85 + .03)
            for d in (m + .05, end - .08):
                for z in (z0 + .03, z1 - .03):
                    b.beam("CUSHION CROSS", fr, (d, -w, z), (d, w, z), .055, .055, .004)
            b.beam("CUSHION CROSS", fr, (m + .34, -w, z1 - .035), (m + .34, w, z1 - .035), .11, .045, .004)
            cartridge(b, m + .12, end - .13, z0 + .08, z1 - .08, mat)
            cables(b, m, end, z1 - .02, w)
            face(b, end, z0 - .02, z1, mats)
            tail_lamps(b, "", end, z1 - .10)
            for s in (1, -1):                                             # stripes that look back when it lies folded
                b.stripes("front", tuple(sorted((s * .45, s * 1.05))), (z0 + .30, z0 + .58), m + .012, ("lens_red", "plate_white"), step=.12, lean=-s, out=-1)
        b.boxes = [((end, W, H), (-end / 2, 0, (z0 + z1) / 2))] if now > .5 else [((m + .1, W, 1.75), (-m / 2, 0, g + 1.18))]
    if b.near:                                                            # the pump with its tank, the hoses, the button that lets it down
        b.box("PUMP BOX", "black", (-.10, .05), (.60, .98), (-.10, .14), .015)
        b.lathe("PUMP TANK", "black", [(0, 0), (.06, 0), (.065, .01), (.065, .29), (.06, .30), (0, .30)], (-.03, .62, .21), "y", 18)
        for s in (1, -1):                                                 # to each ram
            f = (.24, s * .66, z0 + .10) if v.kind == "whole" else (1.30, s * .64, z1 + .07)
            path = [(-.02, .70, -.08), (.02, .62, z1 + .02), (.10, .62, z1 - .02)] + ([(.10, -.62, z1 - .02)] if s < 0 else []) + ([(.16, s * .66, z0 + .35), f] if v.kind == "whole" else [(.40, s * .66, z1 + .02), f])
            b.hose(path, .010)
            b.hose([(q[0] + .03, q[1] - .025, q[2]) for q in path], .010)
        b.box("PUSH BUTTONS", "yellow_hose", (.05, .09), (-.98, -.90), (-.08, .10), .006)
    if v.level == "light":
        b.out = [p for p in b.out if p.lamp or p.name in ("CARTRIDGE", "IMPACT FACE")] + [p for p in b.out if p.name == "CUSHION RAIL"][::4]
    return b.done(2)


def room(v):
    if v.pose == "down":
        return 3.96
    return 1.06 if v.kind == "whole" else 2.16


# ------------------------------------------------------------------------------------------------
def floors(v):
    a = 1.12 if v.style == "lockers" else .10
    e = v.length - (WELL[0] + .06 if v.well != "none" else .45 if v.board != "none" else .08)
    return [floor(DECK, a, e, 2.34, rails_strong(a, e, 1.5), 2.0)]


def high(v):
    return DECK + (TALL + .24 if v.style == "lockers" else 1.47)          # as on the road, the board folded


def check(v, lay):
    if v.well != "none" and v.length - WELL[0] - (LOCK + .12 if v.style == "lockers" else .1) < .8:
        return (("No room left on the deck: take it longer, or leave out the cabinet or the cone setter's place", ("body_length", "body_style", "body_well")),)
    return ()


def _ready(key, label, cab, body, posts, frame="RAL 7021", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": posts, "frame": frame}, more)


READY = (
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 7021"),
    _ready("yellow", "All yellow", "RAL 1003", "RAL 1003", "RAL 7021"),
    _ready("orange_grey", "Orange, grey sides", "RAL 2011", "RAL 9006", "RAL 7016"),
    _ready("white_orange", "White, orange body", "RAL 9016", "RAL 2011", "RAL 9006"),
    _ready("white_grey", "White, grey posts", "RAL 9016", "RAL 9016", "RAL 7016"),
    _ready("yellow_grey", "Yellow, grey sides", "RAL 1021", "RAL 7038", "RAL 7016"),
    _ready("blue_white", "Blue, white body", "RAL 5017", "RAL 9016", "RAL 5017"),
    _ready("green_orange", "Green, orange body", "RAL 6018", "RAL 2011", "RAL 7021"),
)
FLOORS = {"road_works": floors}
O = Option
MODULES = (
    Body("road_works", "Road works, with an arrow board", make, weight=1, version=2, hangs=.94, length=(3.6, 6.6, .05, 5.2), high=high, width=lambda v: 2.52, usual={"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}, gives=("open", "works"), least=lambda v: 3.0,
         fields=(Field("style", "Behind the cab", (O("lockers", "Cabinet", 6), O("board", "Headboard with a grid", 4))),
                 Field("carries", "Load", (O("cones", "Cones and signs", 5), O("empty", "Empty", 2), O("signs", "Signs, barriers and a generator", 3), O("mixed", "Cones, signs and barriers", 5))),
                 Field("board", "Arrow board", (O("folded", "Folded down", 8), O("left", "Up, pointing left", 0), O("right", "Up, pointing right", 0), O("none", "None", 2), O("corners", "Up, the corners flashing", 0))),
                 Field("back", "The board's colour", (O("yellow", "Yellow", 5), O("white", "White", 3), O("grey", "Grey", 3))),
                 Field("well", "Cone setter's place", (O("none", "None", 5), O("left", "Left", 2), O("right", "Right", 3))),
                 Field("shutters", "Cabinet with", (O("flap", "Doors", 5), O("roller", "Roller shutters", 5))),
                 Field("doors", "Cabinet", (O("shut", "Shut", 9), O("open", "Open", 0))),
                 Field("stripes", "Red and white stripes", (O("yes", "Yes", 8), O("no", "No", 2)))),
         check=check, mass=lambda v: 1.0 + .26 * v.bed, asks=("bed",), ready=READY, painted={"vessel": "Cabinet and sides", "second": "Posts and mast"}),
    Thing("crash_cushion", "Crash cushion", cushion, weight=1, version=2, where="rear", slots=("low", "floor"), asks=("frame_z",), room=room, mass=.93, gives=("works",),
          needs=(("works", "A crash cushion belongs on a truck for road works"),),
          fields=(Field("pose", "Stands", (O("up", "Folded up", 9), O("down", "Down, at work", 0))), Field("kind", "Folds", (O("halves", "In two halves on itself, low", 5), O("whole", "Whole, standing up high", 5))),
                  Field("boxes", "Its boxes", (O("yellow", "Yellow", 6), O("alu", "Bare metal", 3), O("orange", "Orange", 2))), Field("frame", "Its frame", (O("galv", "Zinc", 6), O("black", "Black", 4))),
                  Field("marks", "Stripes", (O("red_white", "Red and white", 6), O("yellow_black", "Black and yellow", 4))))),
)
