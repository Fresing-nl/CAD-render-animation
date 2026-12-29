"""The faces of city trains (task 0905d2, round 2), drawn after photographs of trains in service and no maker's: two panes with a painted door between them, a screen that stands to one side in a
dark mask, lamps as fields of small light points, ribbed blocks over the coupling, a wiper with two arms, a screen that runs up to the roof with dark corners round to the side window.
``cab_rail`` cuts the rest. A face first cuts its panels (``cut``), then puts on what stands before them (``dress``). Links to the photographs: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import machine_kit as M, words
from ..kit import bar, rbox, revolve, rounded, tube
from ..parts import both_sides, front_line, lamp_over, side_line, tagged
from ..train_frame import LAMPS
from . import cab_rail as R


# --------------------------------------------------------------------------------------------- small things
def wiper(s, q, c, v, foot, tip, blade, two=True):
    """``foot``, ``tip`` (y, z) of the arm, ``blade`` = its two ends; ``two`` = a second rod beside the arm keeps the blade upright."""
    P, N = front_line(q.S, c.yz([foot, *[(foot[0] + (tip[0] - foot[0]) * t, foot[1] + (tip[1] - foot[1]) * t) for t in (.10, .5, 1.0)]]))
    s.put(R.stand(M.turned("WIPER BEARING", "blackpaint", [(0, .045), (.020, .042), (.026, .030), (.030, 0), (0, 0)], v.pick(20, 10, 6)), M.against(P[0], N[0])))
    for k in range(2 if two else 1):
        a = P + N * np.array([.035, .042, .040, .032])[:, None] + [0, 0, -.045 * k]
        s.put(tube("WIPER ARM", "blackpaint", a, .0115 - .003 * k, v.pick(8, 5, 4), spline=v.pick(4, 0, 0)))
    b, n = front_line(q.S, c.yz([(blade[0][0] + (blade[1][0] - blade[0][0]) * t, blade[0][1] + (blade[1][1] - blade[0][1]) * t) for t in np.linspace(0, 1, v.pick(11, 6, 3))]))
    s.put(bar("WIPER BLADE", "black", b + n * .014, [(.024, -.009), (.024, .009), (.006, .015), (-.014, .003), (-.014, -.003), (.006, -.015)], n))
    if v.close:
        m = len(b) // 2
        s.put(M.laid(rbox("WIPER HOLDER", "blackpaint", (.05, .10, .022), (0, 0, .032), .006, 1), M.against(b[m], n[m])))


def points(s, q, v, name, colour, y0, y1, z0, z1, behind=.030):
    """A field of small light points behind the cover: rows and columns, on a dark plate."""
    mat = "lens_white" if colour == "white" else "lens_red"
    P, _n = front_line(q.S, [((y0 + y1) / 2, (z0 + z1) / 2), (y0, z0), (y1, z0), (y1, z1), (y0, z1)])
    back = lambda y, z: front_line(q.S, [(y, z)])[0][0] - [behind, 0, 0]                                               # noqa: E731
    face = []
    if v.close:
        n, m = max(2, round((y1 - y0) / .036)), max(2, round((z1 - z0) / .036))
        for y in y0 + (np.arange(n) + .5) * (y1 - y0) / n:
            for z in z0 + (np.arange(m) + .5) * (z1 - z0) / m:
                face.append(revolve("HEAD LAMP GLASS", mat, [(0, .009), (.0085, .006), (.0125, 0)], 8, "x").moved(t=back(y, z)))
    else:
        a = np.array([back(y, (z0 + z1) / 2) for y in np.linspace(y0, y1, v.pick(6, 4, 2))])
        h = (z1 - z0) / 2 - .012
        face.append(bar("HEAD LAMP GLASS", mat, a, [(-.004, -h), (.004, -h), (.004, h), (-.004, h)], (1, 0, 0)))
    plate = bar("HEAD LAMP CARRIER", "bezel", np.array([back(y, (z0 + z1) / 2) - [.004, 0, 0] for y in np.linspace(y0, y1, v.pick(6, 4, 2))]), [(-.01, z0 - (z0 + z1) / 2), (0, z0 - (z0 + z1) / 2), (0, (z1 - z0) / 2), (-.01, (z1 - z0) / 2)], (1, 0, 0))
    if v.near:
        rim = rounded([(y0 - .004, z0 - .004), (y1 + .004, z0 - .004), (y1 + .004, z1 + .004), (y0 - .004, z1 + .004)], .016, v.pick(4, 2, 1))
        A = np.array([back(y, z) + [.006, 0, 0] for y, z in rim])
        plate = [plate, tube("HEAD LAMP RIM", "zinc", A, .0055, v.pick(7, 4, 3), closed=True)]
    else:
        plate = [plate]
    face = [tagged(p, name + ".L", "face") for p in face]
    ls = [lamp_over(name + ".L", "front_position" if colour == "white" else "tail", face, (1, 0, 0), function=LAMPS["front", colour])]
    out, ls = both_sides([*face, *plate], ls)
    s.out += out
    s.lamps += ls


def slats(s, q, c, v, y0, y1, z0, z1, n, mat="blackpaint", deep=.016, both=True):
    """A small grille lying on the front: flat blades, a dark field behind them."""
    if not v.near:
        return
    ys = np.linspace(y0, y1, v.pick(7, 4, 2)) * c.k
    P, N = front_line(q.S, [(y, c.z((z0 + z1) / 2)) for y in ys])
    h = (c.z(z1) - c.z(z0)) / 2
    ps = [bar("GRILLE FIELD", "dark", P, [(-.01, -h), (.0015, -h), (.0015, h), (-.01, h)], N)]
    for z in np.linspace(z0, z1, 2 * n + 1)[1::2]:
        P, N = front_line(q.S, [(y, c.z(z)) for y in ys])
        d = (z1 - z0) / n * .30
        ps.append(bar("GRILLE SLAT", mat, P, [(0, -d), (deep * .5, -d), (deep, d * .2), (deep * .8, d), (0, d)], N))
    (s.both if both else s.put)(*ps)


def fitted(text, tall, weight, wide):
    ps = M.letters(text, tall, "white", weight=weight)
    w = max(p.V[:, 0].max() for p in ps) - min(p.V[:, 0].min() for p in ps)
    return tall * min(1.0, wide / w)


def sign(s, v, text, at, tall, name="sign_letters", mat="lens_amber", weight=.15, wide=9.0, q=None, behind=.030):
    """Letters that shine, standing upright at ``at`` = their middle, looking forward; smaller where they would be wider than ``wide``. With ``q`` they lean and bend with the front, ``behind`` its skin."""
    tall = fitted(text, tall, weight, wide)
    ps = M.letters(text, tall, mat, weight=weight, name="DISPLAY TEXT")
    m = (min(p.V[:, 0].min() for p in ps) + max(p.V[:, 0].max() for p in ps)) / 2
    K = np.stack([np.array([0, 1., 0]), np.array([0, 0, 1.]), np.array([1., 0, 0])], 1)
    ps = R.dots(ps, tall) if mat == "lens_amber" and v.close else ps
    ps = [tagged(p.moved(K, (at[0], at[1] - m, at[2] - tall / 2)), name, "face") for p in ps]
    for p in ps if q is not None else ():
        p.V = np.column_stack([front_line(q.S, p.V[:, 1:])[0][:, 0] - behind + p.V[:, 0] - at[0], p.V[:, 1:]])
    s.put(*ps)
    s.lamps.append(lamp_over(name, "train_sign", ps, (1, 0, 0)))


def flat(s, text, at, tall, mat, wide=9.0, weight=.17):
    """Letters on a plate that stands upright and looks forward."""
    tall = fitted(text, tall, weight, wide)
    ps = M.letters(text, tall, mat, weight=weight, name="PLATE TEXT")
    m = (min(p.V[:, 0].min() for p in ps) + max(p.V[:, 0].max() for p in ps)) / 2
    K = np.stack([np.array([0, 1., 0]), np.array([0, 0, 1.]), np.array([1., 0, 0])], 1)
    s.put(*[p.moved(K, (at[0], at[1] - m, at[2] - tall / 2)) for p in ps])


def warning(s, q, c, v, y, z, size=.045):
    """A small yellow triangle: high voltage."""
    if v.close:
        P, N = front_line(q.S, [(y * c.k, c.z(z))])
        for t, mat, k in ((0, "tap_yellow", 1.0), (.0012, "black", .45)):
            s.put(M.laid(M.slab("WARNING SIGN", mat, [(-size * k, -size * .8 * k), (size * k, -size * .8 * k), (0, size * k)], M.TOP, t, t + .0012, 0), M.against(P[0] + N[0] * .001, N[0])))


def camera(s, q, v, y, z):
    P, N = front_line(q.S, [(y, z)])
    s.put(R.stand(M.turned("FRONT CAMERA", "blackpaint", [(0, .030), (.020, .030), (.030, .018), (.034, 0), (0, 0)], v.pick(18, 9, 6)), M.against(P[0], N[0])),
          R.stand(M.turned("FRONT CAMERA LENS", "gloss", [(0, .036), (.010, .035), (.013, .029)], v.pick(12, 7, 5)), M.against(P[0], N[0])))


# --------------------------------------------------------------------------------------------- two panes and a door between them
def split(d):
    """``d`` = the numbers: panes (right half, z on the sheet), mask, low (a grey field under them), door / glass / board (half width, z from, z to), lamp field, rods to hold on to."""
    def cut(q, c, v, sh, out):
        near, deep = v.pick(9, 4, 3), sh.deep + out
        two = lambda pts, r: rounded(c.yz(pts), r, near)                                                               # noqa: E731
        a, z0, z1 = d["glass"]
        R.pane(q, "FRONT DOOR GLASS", two([(-a, z0), (a, z0), (a, z1), (-a, z1)], .045), "front", .022, deep)
        a, z0, z1 = d["door"]
        q.cut("FRONT DOOR", q.f(two([(-a, z0), (a, z0), (a, z1), (-a, z1)], .05), deep), "body", gap=.010, r=.006, depth=.03, lift=.012)
        a, z0, z1 = d["board"]
        q.cut("DISPLAY GLASS", q.f(two([(-a, z0), (a, z0), (a * .97, z1), (-a * .97, z1)], .03), deep), "clear", gap=.006, r=.003, depth=.018, lift=-.004)
        q.sunk("DISPLAY BOX", two([(-a, z0), (a, z0), (a * .97, z1), (-a * .97, z1)], .03), "front", .06, "dark", "gloss", deep=deep, shrink=.98, cut=False)
        R.pane(q, "WINDSCREEN", two(d["pane"], d["round"]), "pair", .040, deep)
        lamp = rounded(c.yz(sh.lamp), .05, near)
        q.cut("HEAD LAMP COVER", q.f2(lamp, 1.6), "clear", gap=.005, r=.003, depth=.020, lift=-.003)
        q.sunk("HEAD LAMP", lamp, "pair", .11, "dark", "dark", way=(-1, 0, 0), deep=1.6, shrink=.94, cut=False)
        q.cut("FRONT FIELD", q.f2(two(d["low"], d["low_round"]), deep), "chassis", gap=.004, r=.003, depth=.018)
        if v.mask != "slim":
            q.cut("FRONT MASK", q.f2(two(d["mask"], d["mask_round"]), deep), "gloss", gap=.005, r=.004, depth=.018)

    def dress(s, q, c, v, sh, mouth):
        z = c.z
        R.lamps(s, q, c, v, sh)
        # ---- the door: hinges and a rod on each side, a grip, the small sign in it
        a, z0, z1 = d["door"]
        for k in (1, -1):
            y = k * (a + .050)
            top = z0 + .62 * (z1 - z0)
            P, N = front_line(q.S, [(y, z(h)) for h in np.linspace(z0 + .02, top, 6)])
            s.put(bar("FRONT ROD", "blackpaint", P + N * .034, [(-.008, -.011), (.008, -.011), (.012, 0), (.008, .011), (-.008, .011)], N))
            for i in (0, 3, 5) if v.near else ():
                s.put(M.laid(rbox("ROD BRACKET", "blackpaint", (.034, .055, .036), (0, 0, .018), .006, 1), M.against(P[i], N[i])))
            for h in (z0 + .16, z1 - .16) if v.near else ():                               # its locks at the edge
                P, N = front_line(q.S, [(k * (a - .035), z(h))])
                s.put(R.stand(M.turned("FRONT DOOR LOCK", "zinc", [(0, .020), (.012, .019), (.016, .012), (.016, 0), (0, 0)], v.pick(14, 8, 5)), M.against(P[0], N[0])))
        g = d["glass"][0]
        P, N = front_line(q.S, [((g + a) / 2, z(d["glass"][1]) + .02 + .055 * i) for i in range(5)])
        s.put(tube("FRONT DOOR HANDLE", "stainless", P + N * np.array([.008, .040, .046, .040, .008])[:, None], .009, v.pick(8, 5, 3), spline=v.pick(3, 0, 0)))
        if v.near:
            zs = (z0 + d["glass"][1]) / 2
            P, N = front_line(q.S, [(0, z(zs))])
            s.put(M.laid(rbox("DOOR SIGN BOX", "gloss", (.26, .115, .016), (0, 0, .016), .010, 2), M.against(P[0], N[0])))
            text = R.SIGNS[v.sign][1].split(" ")[0]
            if v.close and text:
                sign(s, v, text if len(text) < 4 else "905", P[0] + N[0] * .026, .066, "door_letters")
        # ---- over it the display's letters
        a, z0, z1 = d["board"]
        if v.near and R.SIGNS[v.sign][1]:
            P, _N = front_line(q.S, [(0, z((z0 + z1) / 2))])
            text = R.SIGNS[v.sign][1]
            sign(s, v, text.partition(" ")[2] if len(text) > 12 else text, P[0], .56 * (z(z1) - z(z0)), wide=1.76 * a, q=q)
        # ---- behind the panes' lower edge a grille that keeps them clear; a wiper on each
        y0, y1 = min(y for y, _z in d["pane"]), max(y for y, _z in d["pane"])
        lo, hi = min(h for _y, h in d["pane"]), max(h for _y, h in d["pane"])
        if v.near:
            for i in range(v.pick(4, 2, 1)):
                P, N = front_line(q.S, [(y, z(lo + .085 + .022 * i)) for y in np.linspace((y0 + .08) * c.k, (y1 - .16) * c.k, 5)])
                s.both(bar("DEMIST GRILLE", "greypaint", P - N * .045, [(0, -.006), (.012, -.006), (.012, .006), (0, .006)], N))
            m = (y0 + y1) / 2
            for k in (1, -1):
                wiper(s, q, c, v, (k * (y0 + .06), hi - .02), (k * (m - .02), lo + .62 * (hi - lo)), ((k * (m + .02), lo + .13 * (hi - lo)), (k * (m - .06), lo + .80 * (hi - lo))), two=False)
        # ---- low down: a small lamp and a horn's slots, the number, the yellow edge of the step over the coupling
        y, zz = d["small"]
        if v.near:
            P, N = front_line(q.S, [(y * c.k, z(zz))])
            for p in (M.turned("MARKER RING", "blackpaint", [(.030, .002), (.034, .014), (.046, .014), (.052, 0), (.030, 0)], v.pick(24, 12, 6)), M.turned("MARKER GLASS", "gloss", [(0, .012), (.020, .009), (.032, .001)], v.pick(20, 10, 6))):
                s.both(R.stand(p, M.against(P[0], N[0])))
            slats(s, q, c, v, -y - .28, -y - .12, zz - .075, zz + .075, 5, both=False)
        P, N = front_line(q.S, [((y + .30) * c.k, z(zz))])
        skin = lambda Q: front_line(q.S, [(a, h) for _x, a, h in Q])                                                 # noqa: E731
        s.put(words.strip("number", .085, .40, P[0], N[0], "white", name="FRONT NUMBER", lift=.002, on=skin, bends=v.pick(6, 3, 1)))
        a, zs = d["step"]
        P, N = front_line(q.S, [(y, z(zs)) for y in np.linspace(-a, a, v.pick(9, 5, 3))])
        s.put(bar("FRONT STEP", "blackpaint", P, [(-.02, -.028), (.052, -.024), (.058, .014), (-.02, .018)], N))
        s.put(bar("FRONT STEP EDGE", "tap_yellow", P + N * .056, [(-.012, .014), (.004, .014), (.004, .018), (-.012, .021)], N))
        warning(s, q, c, v, .98, d["warn"])
        warning(s, q, c, v, -.98, d["warn"])
    return cut, dress, True


# --------------------------------------------------------------------------------------------- one screen to the side
ASIDE = -.315                                    # the middle of the screen; the line's sign has the other side


def aside():
    """The metro's: a dark mask with the screen on one side, the line's number on the other, light points low in the corners over a grille; below it the painted sill and two ribbed blocks."""
    screen, plate = [(-1.130, 1.930), (.500, 1.930), (.500, 3.330), (-1.030, 3.330)], [(.600, 2.790), (1.085, 2.790), (1.065, 3.170), (.600, 3.170)]

    def cut(q, c, v, sh, out):
        near, deep = v.pick(9, 4, 3), sh.deep + out
        R.pane(q, "WINDSCREEN", rounded(c.yz(screen), .06, near), "front", .050, deep)
        o = rounded(c.yz(plate), .035, near)
        q.cut("LINE SIGN GLASS", q.f(o, deep), "clear", gap=.006, r=.003, depth=.018, lift=-.004)
        q.sunk("LINE SIGN", o, "front", .05, "dark", "gloss", deep=deep, shrink=.98, cut=False)
        lamp = rounded(c.yz(sh.lamp), .032, near)
        q.cut("HEAD LAMP COVER", q.f2(lamp, 1.6), "clear", gap=.007, r=.004, depth=.020, lift=-.002)
        q.sunk("HEAD LAMP", lamp, "pair", .085, "dark", "dark", way=(-1, 0, 0), deep=1.6, shrink=.96, cut=False)
        for y0, y1 in ((-.70, -.27), (-.25, .18)):
            q.cut("FRONT HATCH", q.f(rounded(c.yz([(y0, 1.700), (y1, 1.700), (y1, 1.862), (y0, 1.862)]), .022, near), deep), "gloss", gap=.005, r=.004, depth=.02, lift=.002)
        if v.mask != "slim":
            q.cut("FRONT MASK", q.f(rounded(c.yz([(-1.215, 1.265), (1.215, 1.265), (1.215, 2.50), (1.095, 3.36), (.900, 4.2), (-.900, 4.2), (-1.095, 3.36), (-1.215, 2.50)]), [.17, .17, .3, .2, 0, 0, .2, .3], near), deep), "gloss", gap=.007, r=.005, depth=.02)

    def dress(s, q, c, v, sh, mouth):
        z = c.z
        y0, y1, z0, z1 = .690, 1.235, 1.478, 1.632
        if v.lamps == "round":
            R.lamps(s, q, c, v, sh)
        else:
            points(s, q, v, "head", "white", y0 * c.k, .985 * c.k, z(z0), z(z1))
            points(s, q, v, "tail", "red", 1.040 * c.k, y1 * c.k, z(z0), z(z1))
        slats(s, q, c, v, .700, 1.070, 1.310, 1.425, 3)
        wiper(s, q, c, v, (.02, 1.885), (.330, 2.40), ((.300, 2.03), (.330, 2.92)))
        if v.near:
            for y in (-.485, -.035):
                P, N = front_line(q.S, [(y * c.k, z(1.781))])
                s.put(R.stand(M.turned("HATCH LOCK", "zinc", [(0, .007), (.014, .006), (.018, 0), (0, 0)], v.pick(16, 8, 5)), M.against(P[0], N[0])))
            camera(s, q, v, .84 * c.k, z(2.62))
            P, N = front_line(q.S, [(.66 * c.k, z(3.30))])
            s.put(M.laid(rbox("FRONT SLOT", "dark", (.045, .10, .004), (0, 0, .001), .001, 0), M.against(P[0], N[0])))
        text = R.SIGNS[v.sign][1].split(" ")[0]
        if v.near and text:
            P, _N = front_line(q.S, [(.835 * c.k, z(2.98))])
            sign(s, v, text if len(text) < 3 else "-", P[0], .24, "line_letters", "lens_white", q=q)
        P, N = front_line(q.S, [(.80 * c.k, z(2.14))])
        skin = lambda Q: front_line(q.S, [(a, h) for _x, a, h in Q])                                                 # noqa: E731
        s.put(words.strip("number", .085, .50, P[0], N[0], "white" if v.mask != "slim" else "auto", name="FRONT NUMBER", lift=.002, on=skin, bends=v.pick(6, 3, 1)))
        blocks(s, q, c, v)
    return cut, dress, False


def blocks(s, q, c, v, z0=.52, z1=.90, y0=.80):
    """What meets the other train first: a grey beam round the front's foot, on each side a block of ribs."""
    m, h = (z0 + z1) / 2, (z1 - z0) / 2
    turn = np.linspace(0, 1, v.pick(15, 7, 3))
    P, N = front_line(q.S, [(y * c.k, z1 + .035) for y in np.linspace(y0 - .02, 1.36, v.pick(21, 9, 4))])
    s.both(bar("FRONT BEAM", "greypaint", P, [(-.03, -.045), (.058, -.045), (.070, -.030), (.070, .020), (.055, .040), (-.03, .045)], N))
    P, N = front_line(q.S, [((y0 + (1.36 - y0) * t) * c.k, m) for t in turn])
    o = [(-.03, -h), (.040, -h), (.060, -h + .02), (.060, h - .02), (.040, h), (-.03, h)]
    ps = [bar("FRONT BLOCK", "greypaint", P, o, N)]
    if v.near:
        i = slice(1, -1)
        ps.append(bar("BLOCK FIELD", "chassis", P[i] + N[i] * .058, [(0, -h + .035), (.004, -h + .035), (.004, h - .035), (0, h - .035)], N[i]))
        n = v.pick(6, 5, 3)
        for z in np.linspace(-h + .062, h - .062, n):
            ps.append(bar("BLOCK RIB", "greypaint", P[i] + N[i] * .060 + [0, 0, z], [(0, -.017), (.026, -.013), (.030, 0), (.026, .008), (0, .013)], N[i]))
    s.both(*ps)


# --------------------------------------------------------------------------------------------- the tram's: the screen up to the roof, dark round to the side window
def wrapped(corner, belt):
    """``corner`` = (x, z) of the dark field on the side, from the car to where the screen begins; ``belt`` = (z from, z to) of the dark band round the front under the lamps."""
    def cut(q, c, v, sh, out):
        near, deep = v.pick(9, 4, 3), sh.deep + out
        o = c.yz(sh.screen)
        R.pane(q, "WINDSCREEN", R.sym(rounded(o, [0, .13, 0, .10, 0], near)), "front", .040, deep)
        lamp = rounded(c.yz(sh.lamp), [.02, .05, .03, .03], near)
        q.cut("HEAD LAMP COVER", q.f2(lamp, 1.6), "clear", gap=.006, r=.004, depth=.018, lift=-.002)
        q.sunk("HEAD LAMP", lamp, "pair", .09, "dark", "dark", way=(-1, -.25, 0), deep=1.6, shrink=.92, cut=False)
        if sh.glass:
            q.pane("SIDE WINDOW", rounded(c.xz(sh.glass), .07, near), "side", .030, lift=-.006, rubber=.007)
        q.cut("FRONT CORNER", q.s2(rounded(c.xz(corner), .05, near), inner=.30), "gloss", gap=.005, r=.003, depth=.018)
        lo = min(h for _y, h in sh.screen)
        q.cut("FRONT FIELD", q.f(rounded(c.yz([(-1.19, 1.022), (1.19, 1.022), (1.19, lo + .10), (-1.19, lo + .10)]), .01, near), deep), "gloss", gap=.005, r=.003, depth=.018)
        a = v.wide / 2 - .02
        q.cut("BUMPER BAND", q.f([(-a, belt[0]), (a, belt[0]), (a, belt[1]), (-a, belt[1])], deep), "gloss", gap=.006, r=.004, depth=.02)
        if v.mask != "slim":
            q.cut("FRONT CAP", q.f(R.sym([(0, c.z(sh.cap[2])), (sh.cap[0] * c.k, c.z(sh.cap[2])), (sh.cap[1] * c.k, c.z(sh.cap[3])), (0, c.z(sh.cap[3]))]), sh.cap[4] + out), "gloss", gap=.006, r=.004, depth=.02)

    def dress(s, q, c, v, sh, mouth):
        z = c.z
        if v.lamps == "round":
            R.lamps(s, q, c, v, sh)
        else:
            (a, b, _r), (e, f, _q) = sh.lamps[0], sh.lamps[1]
            points(s, q, v, "head", "white", (a - .085) * c.k, (a + .075) * c.k, b - .036, b + .036, .025)
            points(s, q, v, "tail", "red", (e - .075) * c.k, (e + .060) * c.k, f - .034, f + .034, .025)
        lo = min(h for _y, h in sh.screen)
        wiper(s, q, c, v, (-.24, lo + .035), (.26, lo + .60), ((.235, lo + .10), (.330, lo + 1.06)))
        # ---- the cover over the coupling, standing a little out of the band
        ys = np.linspace(-.52, .52, v.pick(15, 7, 3)) * c.k
        m, h = (belt[0] + belt[1]) / 2, (belt[1] - belt[0]) / 2 + .012
        P, N = front_line(q.S, [(y, m) for y in ys])
        s.put(bar("COUPLING COVER", "blackpaint", P, [(-.03, -h), (.022, -h), (.040, -h + .018), (.044, 0), (.040, h - .018), (.022, h), (-.03, h)], N))
        if v.near:
            s.put(bar("COVER JOINT", "dark", P[1:-1] + N[1:-1] * .0425, [(0, -.004), (.0035, -.004), (.0035, .004), (0, .004)], N[1:-1]))
            for y in (-.44, .44):
                P, N = front_line(q.S, [(y * c.k, m + .03)])
                s.put(R.stand(M.turned("COVER LOCK", "zinc", [(0, .050), (.011, .049), (.014, .040), (0, .040)], v.pick(14, 8, 5)), M.against(P[0], N[0])))
            camera(s, q, v, 0.0, z(belt[1] + .115))
        zn = belt[1] + .115
        P, N = front_line(q.S, [(-.24, zn)])
        skin = lambda Q: front_line(q.S, [(a, h) for _x, a, h in Q])                                                 # noqa: E731
        s.put(words.strip("number", .070, .36, P[0], N[0], name="FRONT NUMBER", lift=.002, on=skin, bends=v.pick(4, 2, 1)))
    return cut, dress, False



# --------------------------------------------------------------------------------------------- an old tram's: a bent screen in a bright frame, two lamps low, a wide bumper
def bent():
    """Three panes that run round the front, two round lamps standing out low down, a flap over them, the line's number on a plate on the roof's edge, a grey bumper in two steps; below it the
    folded coupling in its opening."""
    zs, zt = 1.600, 2.520
    outer = lambda a, d: [(1.186 + d - .100 * t * t, zs - a + t * (zt - zs + 2 * a)) for t in np.linspace(0, 1, 11)]     # its outer edge, bent once from foot to top (noqa: E731)
    round_ = [.03, .16, *[.6] * 9, .16, .03]

    def cut(q, c, v, sh, out):
        near, deep = v.pick(9, 4, 3), sh.deep + out
        R.pane(q, "WINDSCREEN", rounded(c.yz([(-.665, zs), (.665, zs), (.665, zt), (-.665, zt)]), .03, near), "front", .022, deep)
        R.pane(q, "CORNER PANE", rounded(c.yz([(.690, zs), *outer(0, 0), (.690, zt)]), round_, near), "pair", .022, 1.35)
        q.sunk("COUPLER ROOM", R.sym(rounded([(0, .30), (.600, .30), (.640, .585), (0, .585)], [0, .03, .10, 0], near)), "front", .42, "dark", "dark", r=.010, gap=.002, way=(-1, 0, 0))

    def dress(s, q, c, v, sh, mouth):
        z, n = c.z, v.pick(28, 14, 8)
        # ---- the bright frame, and the two bright posts between the panes
        if v.near:
            o = [(-.678, zs - .012), (.678, zs - .012), (.678, zt + .012), (-.678, zt + .012)]
            P, N = q.ring(rounded(c.yz([*[(a, b) for a, b in o]]), .035, v.pick(6, 3, 1)), "front", v.pick(110, 50, 20))
            s.put(bar("SCREEN FRAME", "zinc", P + N * .003, [(-.006, -.011), (.004, -.010), (.007, 0), (.004, .010), (-.006, .011)], N, closed=True))
            P, N = q.ring(rounded(c.yz([(.680, zs - .012), *outer(.012, .010), (.680, zt + .012)]), round_, v.pick(6, 3, 1)), "pair", v.pick(90, 40, 16))
            s.both(bar("SCREEN FRAME", "zinc", P + N * .003, [(-.006, -.010), (.004, -.009), (.006, 0), (.004, .009), (-.006, .010)], N, closed=True))
        # ---- two lamps in round housings; at the corners an amber lamp over a red one
        y0, z0, r = .640, .990, .092
        P, N = front_line(q.S, [(y0 * c.k, z(z0))])
        at = P[0] + [.062, 0, 0]
        s.both(revolve("LAMP POT", "body", [(r + .012, .012), (r + .026, .004), (r + .034, -.02), (r + .044, -.20), (r + .006, -.20)], n + 8, "x").moved(t=at))
        R.round_lamp(s, _At(at), v, "head", "white", y0 * c.k, z(z0), r, .012)
        y1, z1 = 1.030, .930
        P, N = front_line(q.S, [(y1 * c.k, z(z1))])
        w = [M.laid(rbox("TAIL LAMP BODY", "blackpaint", (.075, .20, .020), (0, .045, .010), .006, 1), M.against(P[0], N[0])),
             tagged(M.laid(rbox("TAIL LAMP GLASS", "lens_red", (.060, .080, .026), (0, 0, .022), .010, 1), M.against(P[0], N[0])), "tail.L", "face")]
        ls = [lamp_over("tail.L", "tail", w[1:], (1, 0, 0), function=LAMPS["front", "red"])]
        out, ls = both_sides(w, ls)
        s.out += out
        s.lamps += ls
        a = [M.laid(rbox("TURN LAMP GLASS", "lens_amber", (.060, .085, .026), (0, .092, .022), .010, 1), M.against(P[0], N[0]))]
        tagged(a, "turn.L", "face")
        ls = [lamp_over("turn.L", "indicator", a, (1, 0, 0), function="left")]
        out, ls = both_sides(a, ls)
        s.out += out
        s.lamps += [replace(p, function="left" if p.at[1] > 0 else "right") for p in ls]
        # ---- the bumper: two steps of grey rubber round the front and on along the sides
        ys = np.linspace(-1.185, 1.185, v.pick(49, 19, 7)) * c.k
        for zz, h, d, m in ((.735, .040, .060, "greypaint"), (.655, .042, .040, "chassis")):
            P, N = front_line(q.S, [(y, zz) for y in ys])
            E, F = side_line(q.S, [(x, zz) for x in np.linspace(float(P[-1][0]) - .05, .06, v.pick(9, 4, 2))])           # it runs on along the sides, to the first door
            P, N = np.concatenate([(E * [1, -1, 1])[::-1], P, E]), np.concatenate([(F * [1, -1, 1])[::-1], N, F])
            o = [(-.03, -h), (d - .014, -h), (d, -h + .016), (d, h - .016), (d - .014, h), (-.03, h)]
            s.put(bar("BUMPER", m, P, o, N))
        if v.near:
            P, N = front_line(q.S, [(y, .735) for y in ys[1:-1]])
            s.put(bar("BUMPER TRIM", "zinc", P + N * .059, [(0, -.010), (.005, 0), (0, .010)], N))
        P, N = front_line(q.S, [(y * c.k, z(zt + .050 - .055 * max(0.0, abs(y) - .66) ** 2 / .16)) for y in np.linspace(-1.02, 1.02, v.pick(33, 13, 5))])
        s.put(bar("SCREEN BROW", "body", P, [(-.02, -.020), (.030, -.026), (.046, -.022), (.046, -.012), (-.02, .030)], N))
        # ---- a flap under the screen, a hook, the number; wipers standing on the frame
        if v.near:
            P, N = q.ring(rounded([(-.27, z(1.345)), (.27, z(1.345)), (.27, z(1.490)), (-.27, z(1.490))], .015, 2), "front", 60)
            s.put(bar("FRONT FLAP JOINT", "dark", P + N * .001, [(0, -.0045), (.0006, 0), (0, .0045)], N, closed=True))
            for k in (1, -1):
                P, N = front_line(q.S, [(k * .33, z(1.415))])
                s.put(R.stand(M.turned("FLAP LOCK", "zinc", [(0, .005), (.013, .004), (.017, 0), (0, 0)], v.pick(18, 9, 6)), M.against(P[0], N[0])))
            for k in (1, -1):
                wiper(s, q, c, v, (k * .44, zs - .035), (k * .22, 2.02), ((k * .30, 1.70), (k * .16, 2.33)), two=k > 0)
        P, N = front_line(q.S, [(0, z(.985))])
        skin = lambda Q: front_line(q.S, [(a_, h) for _x, a_, h in Q])                                               # noqa: E731
        s.put(words.strip("number", .150, .72, P[0], N[0], name="FRONT NUMBER", lift=.002, on=skin, bends=v.pick(8, 4, 1)))
        # ---- the line's number on the roof's edge, the destination on a card behind the pane
        text = R.SIGNS[v.sign][1].split(" ")
        P, _N = front_line(q.S, [(0, z(2.600))])
        x, h = float(P[0][0]) + .02, .150
        s.put(rbox("LINE BOARD", "wear_blue", (.030, .52, 2 * h), (x, 0, z(2.600) + h - .01), .008, 1))
        if v.near:
            for k in (1, -1):
                s.put(rbox("LINE BOARD FOOT", "chassis", (.20, .02, .03), (x - .11, k * .20, z(2.600) + .16), .004, 0))
            s.put(rbox("LINE BOARD RIM", "plate_white", (.031, .500, .012), (x + .001, 0, z(2.600) + .008), .002, 0), rbox("LINE BOARD RIM", "plate_white", (.031, .500, .012), (x + .001, 0, z(2.600) + 2 * h - .028), .002, 0))
        if v.near and text[0]:
            flat(s, text[0] if len(text[0]) < 4 else "905", (x + .0155, 0, z(2.600) + h - .01), .185, "plate_white", .42)
            if len(text) > 1:
                X = float(front_line(q.S, [(.36, z(zs + .16))])[0][0][0]) - .075
                s.put(rbox("ROUTE CARD", "plate_white", (.004, .46, .13), (X, 0, z(zs) + .115), .001, 0))
                flat(s, " ".join(text[1:]), (X + .0025, 0, z(zs) + .115), .07, "wear_blue", .40)
        # ---- the opening the coupling comes out of (the coupling is the end's own): two hoses with their heads
        if v.near:
            X = float(front_line(q.S, [(0, .60)])[0][0][0])
            s.close(M.hose([(X - .30, .28, .56), (X - .05, .30, .50), (X + .02, .30, .40), (X - .10, .28, .36)], .016),
                    M.hose([(X - .30, -.28, .56), (X - .05, -.30, .50), (X + .02, -.30, .40), (X - .10, -.28, .36)], .016))
        P, N = front_line(q.S, [(0, .90)])
        if v.close:
            s.put(M.laid(M.slab("TOW MARK", "tap_yellow", [(-.030, .022), (0, -.03), (.030, .022)], M.TOP, 0, .001, 0), M.against(P[0] + N[0] * .001, N[0])))
    return cut, dress, True


class _At:
    """A place given beforehand where ``cab_rail.round_lamp`` asks for the skin's."""
    def __init__(self, at):
        self.S, self.at = self, at

    def on(self, _p, _way):
        return self.at, np.array([1.0, 0, 0])
