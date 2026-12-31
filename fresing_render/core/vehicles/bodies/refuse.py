"""Refuse collector (task 0894b; the first one: 0883i): a rear loader. The container with its frames, the tail on hinge pins at the roof's rear edge, the hopper
trough with the slide wall and the blade that pack, the bin lifter with its comb and arms, footboards, control panels, hoses.

Sizes and angles: makers' sheets, ``tasks/0894/REF-special.md``. The seam between container and tail leans 18 degrees, its top further forward; the tail's belly
hangs behind the frame, which ends just behind the last wheel (``over``); lamps and number plate stand on the tail and go up with it. ``shape(v)`` = the places everything else is worked out from; e = metres forward of the rear end.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..parts import lamp_box, number_plate
from ..truck_frame import Body, Field, Option
from ._special import SUB, loft
from ._works import Works, math, normals, np, rect, rounded, skin, turn, up_lathe

TALL = {"low": 1.95, "usual": 2.20, "high": 2.40}                                   # the container alone, metres
BROAD = {"wide": 2.50, "narrow": 2.30}
FOOT = 1.42                                                                         # the seam's foot is this far before the rear end
OVER = 1.34                                                                         # what reaches behind the truck's frame
LEAN = math.tan(math.radians(18))
UP = 88.0                                                                           # the tail when it empties, degrees


def shape(v):
    L, H, W = v.length, TALL[v.tall], BROAD[v.broad]
    z0 = SUB + .02
    T = z0 + H
    seam = lambda z: L - FOOT - (z - z0) * LEAN                                     # noqa: E731
    return SimpleNamespace(L=L, H=H, W=W, h=W / 2, w=W / 2 - .097, z0=z0, T=T, seam=seam, d0=.34, hinge=(seam(T) - .02, 0.0, T + .045), top=T - .43 if v.tail == "slant" else T - .03)


def cubes(v):
    """What it holds (m3), pressed."""
    g = shape(v)
    return .92 * (g.W - .12) * (g.H - .12) * ((g.seam(g.z0) + g.seam(g.T)) / 2 - g.d0 - .25)


# --------------------------------------------------------------------------------------------- the container
def side_line(v, g):
    """One side from the sill up to the roof's middle: [(y, z)]. The usual side bulges a little and leans in at the top, a ribbed one is flat."""
    r, z0, T, h = .13, g.z0, g.T, g.h - .064
    n = v.pick(7, 3, 1)
    if v.style == "square":
        side = [(h, z0), (h, T - r)]
        yt = h
    else:
        side = [(h - .035 * (2 * t - .75) ** 2, z0 + t * (g.H - r)) for t in np.linspace(0, 1, v.pick(9, 4, 2))]
        yt = side[-1][0]
    a = np.linspace(0, math.pi / 2, n + 1)[1:]
    corner = [(yt - r + r * math.cos(t), T - r + r * math.sin(t)) for t in a]
    return np.array([*side, *corner, (yt - .45, T + .012), (0.0, T + .02)])


def container(b, v, g):
    half = side_line(v, g)
    ring = np.concatenate([half, (half * [-1, 1])[:-1][::-1]])
    G = np.array([[(-(g.d0 + .02), y, z) for y, z in ring], [(-g.seam(z) + .03, y, z) for y, z in ring]])
    b.add(skin("CONTAINER", "body", G, normals(G, (-(g.d0 + 2), 0, g.z0 + g.H / 2)), angle=28))
    b.sheet("CONTAINER FLOOR", "body", [(g.d0, -g.h + .05), (g.seam(g.z0), -g.h + .05), (g.seam(g.z0), g.h - .05), (g.d0, g.h - .05)], "top", g.z0 - .012, g.z0)
    front = np.concatenate([half, (half * [-1, 1])[::-1]])
    b.sheet("FRONT WALL", "body", front, "front", g.d0 + .02, g.d0 + .03)
    y_at = lambda z: float(np.interp(z, half[:-2, 1], half[:-2, 0]))                                        # noqa: E731
    # the front frame: a box section all round
    out = lambda k: np.concatenate([half + [k, 0], (half * [-1, 1] + [-k, 0])[::-1]]) * [1, 1]              # noqa: E731
    frame = out(.044)
    frame[:, 1] = np.where(frame[:, 1] > g.T - .14, frame[:, 1] + .035, frame[:, 1])
    frame[0, 1] = frame[-1, 1] = g.z0 - .07
    if b.near:
        for s in (1, -1):
            b.box("FRONT FRAME", "body", (g.d0, g.d0 + .125), tuple(sorted((s * (g.h - .125), s * (g.h - .002)))), (g.z0 - .07, g.T + .055), .014, 2)
        b.box("FRONT FRAME", "body", (g.d0 + .005, g.d0 + .12), (-g.h + .12, g.h - .12), (g.T - .05, g.T + .040), .012)
        b.box("FRONT FRAME", "body", (g.d0 + .005, g.d0 + .12), (-g.h + .12, g.h - .12), (g.z0 - .07, g.z0 + .05), .012)
    if not b.near:
        b.sheet("FRONT FRAME", "body", frame, "front", g.d0, g.d0 + .15)
    # the rear frame leans with the seam: two posts, the beam over the roof, the sill
    zt, zb = g.T + .07, g.z0 - .06
    for s in (1, -1):
        b.beam("REAR FRAME", "body", (g.seam(zb) - .105, s * (g.h - .064), zb), (g.seam(zt) - .105, s * (g.h - .064), zt), .128, .195, .012)
        if b.near:                                                          # its folded edge towards the tail, the plate it is stiffened with
            b.beam("REAR FRAME EDGE", "body", (g.seam(zb) - .008, s * (g.h - .05), zb), (g.seam(g.T - .1) - .008, s * (g.h - .05), g.T - .1), .096, .012, .003)
            b.sheet("HINGE EYE", "body", rounded([(g.hinge[0] - .17, g.T - .06), (g.hinge[0] + .07, g.T - .06), (g.hinge[0] + .075, g.T + .11), (g.hinge[0] - .06, g.T + .13)], .05, 4), "side", s * (g.h - .30), s * (g.h - .27))
            b.sheet("HINGE EYE", "body", rounded([(g.hinge[0] - .17, g.T - .06), (g.hinge[0] + .07, g.T - .06), (g.hinge[0] + .075, g.T + .11), (g.hinge[0] - .06, g.T + .13)], .05, 4), "side", s * (g.h - .13), s * (g.h - .10))
            b.lathe("HINGE PIN", "steel", [(0, -.13), (.040, -.13), (.040, .13), (0, .13)], (g.hinge[0], s * (g.h - .20), g.hinge[2]), "y", 16)
    b.beam("REAR FRAME ROOF", "body", (g.seam(g.T) - .10, -g.h + .10, g.T + .03), (g.seam(g.T) - .10, g.h - .10, g.T + .03), .15, .085, .012)
    # the sill along the foot, its drain holes and rubber plugs, the lines where its plates meet
    b.box("SIDE SILL", "body", (g.d0 + .12, g.seam(g.z0) - .12), (g.h - .10, g.h - .008), (g.z0 - .055, g.z0 + .125), .016, 2, both=True)
    if b.near:
        for d in np.arange(g.d0 + .7, g.seam(g.z0) - .5, 1.1):
            b.lathe("PLUG", "black", [(0, .006), (.020, .004), (.024, 0), (0, 0)], (d, g.h - .008, g.z0 + .035), "y", 10, both=True)
    ribs = []
    if v.style == "square":                                                 # pressed channels, their foot on the sill, their head bent over the roof's edge
        n = max(3, round((g.seam(g.T) - g.d0 - .5) / .62))
        ribs = list(np.linspace(g.d0 + .15, g.seam(g.T) - .17, n + 2)[1:-1])
        end = g.seam(g.z0 + .8) - .30
        ribs += [d for d in (ribs[-1] + (ribs[1] - ribs[0]) * k for k in (1, 2)) if d < end]
        for d in ribs:
            top = min(g.T + .02, g.z0 + (g.L - FOOT - .20 - d) / LEAN)
            line = half[half[:, 1] < top]
            line = np.concatenate([line, [[y_at(top), top]]]) if top < g.T - .14 else half
            whole = line if len(line) < len(half) else np.concatenate([half, (half * [-1, 1])[:-1][::-1]])
            for s in (1, -1) if len(line) < len(half) else (1,):
                rib(b, v, g, d, whole * [s, 1])
    else:                                                                   # one lengthwise fold under the roof's edge and a strip on the roof
        b.box("ROOF RAIL", "body", (g.d0 + .15, g.seam(g.T) - .16), (g.h - .28, g.h - .20), (g.T, g.T + .030), .012, both=True)
        for y in (-.40, 0, .40) if b.near else ():
            b.box("ROOF RIB", "body", (g.d0 + .15, g.seam(g.T) - .17), (y - .04, y + .04), (g.T + .006, g.T + .034), .010)
    if v.sign == "yes":                                                     # a board for the town's own words, in its frame of aluminium
        a, c, lo, hi = place(v, g)
        y0 = max(y_at(z) for z in (lo, (lo + hi) / 2, hi)) + (.042 if ribs else .002)
        b.box("SIGN BOARD", "body", (a, c), (y0 - .03, y0 + .012), (lo, hi), .004, both=True, far=True)
        if b.near:
            for d in ((a - .025, a + .006), (c - .006, c + .025)):
                b.box("SIGN FRAME", "alu", d, (y0 - .03, y0 + .020), (lo - .025, hi + .025), .004, both=True)
            for z in ((lo - .025, lo + .006), (hi - .006, hi + .025)):
                b.box("SIGN FRAME", "alu", (a, c), (y0 - .03, y0 + .020), z, .004, both=True)
    # the way in: a door on the left, a bolted hatch on the right
    if b.near:
        a, c, lo, hi = g.d0 + .27, g.d0 + .92, g.z0 + .36, g.z0 + 1.40
        y = y_at((lo + hi) / 2) + (.044 if ribs else .012)
        if not (v.sign == "yes" or ribs):
            with b.move("side_door", (a, y, (lo + hi) / 2), "z", -110.0, -100.0 if v.doors == "open" else 0.0):
                b.leaf("SERVICE DOOR", "body", a, c, lo, hi, y, thick=.026, handle="mid", r=.05)
            if v.doors == "open":
                b.box("SERVICE OPENING", "dark", (a + .03, c - .03), (y - .030, y - .008), (lo + .03, hi - .03), 0)       # on the skin, dark; its frame stands round it
                rim = rounded(rect(a + .01, lo + .01, c - .01, hi - .01, 0), .05, 4 if b.close else 1)
                b.sheet("SERVICE FRAME", "body", rim, "side", y - .030, y + .004, holes=[rounded(rect(a + .045, lo + .045, c - .045, hi - .045, 0), .03, 4 if b.close else 1)])
            for z in (lo + .16, hi - .16):
                b.pipe("DOOR HINGE", "steel", [(a - .006, y - .004, z - .05), (a - .006, y - .004, z + .05)], .011, 8)
            o = rounded([(a, lo), (c + .05, lo), (c - .10, hi), (a, hi)], .05, 4)
            b.sheet("SERVICE HATCH", "body", o, "side", -y + .002, -y - .010, .003)
            for z in np.linspace(lo + .08, hi - .08, 4) if b.close else ():
                for d in (a + .035, c + .015 - .15 * (z - lo) / (hi - lo)):
                    b.sheet("BOLT", "steel", [(d + .009 * math.cos(t), z + .009 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]], "side", -y - .009, -y - .017)
    b.tape(g.d0 + .2, g.seam(g.z0) - .2, g.h - .006, g.z0 + .085, .045)
    b.side_markers(g.h - .004, g.z0 - .02, g.d0 + .25, g.seam(g.z0) - .3)
    # what pushes the load out: a wall on two rails, leaning as the seam does
    tipped = v.pose == "tipped"
    far = g.seam(g.z0 + .3) - g.d0 - .75
    with b.move("push_plate", (0, 0, 0), "slide", (-far, 0, 0), 1.0 if tipped else 0.0):
        at = lambda z: g.d0 + .62 - (z - g.z0) * LEAN * .55                                                 # noqa: E731
        lo, hi, w = g.z0 + .05, g.T - .10, g.h - .13
        b.sheet("PUSH PLATE", "panel_grey", [(at(lo), lo), (at(lo) + .03, lo), (at(hi) + .03, hi), (at(hi), hi)], "side", -w, w)
        if tipped and b.near:
            for y in (-.8, -.4, 0, .4, .8):
                b.beam("PUSH PLATE RIB", "panel_grey", (at(lo) + .045, y, lo + .05), (at(hi) + .045, y, hi - .05), .07, .035, .006)
            for z in (lo + .07, hi - .07):
                b.box("PUSH PLATE EDGE", "rubber", (at(z), at(z) + .05), (-w - .03, w + .03), (z - .05, z + .05), .012)
    if tipped:
        b.sheet("CONTAINER DARK", "dark", front * [.96, 1], "front", g.d0 + .30, g.d0 + .31)


def rib(b, v, g, d, line):
    """A channel pressed from plate that follows the side: its flanks slant, its ends run out."""
    n = len(line)
    out = np.stack([line - np.array([0, g.z0 + g.H / 2])], 0)[0]
    out = np.array([(math.copysign(1.0, p[0]) if abs(p[0]) > g.h - .20 else 0.0, 1.0 if q[1] > g.T - .10 else 0.0) for p, q in zip(line, line)]) if b.near else out / np.linalg.norm(out, axis=1)[:, None]
    out /= np.maximum(np.linalg.norm(out, axis=1)[:, None], 1e-9)
    deep = np.full(n, .046)
    deep[0] = .002
    if abs(line[-1][0]) > .1:
        deep[-1] = .002
    sec = [(-.075, -.004), (-.045, 1), (.045, 1), (.075, -.004)]
    G = np.array([[(-(d + a), p[0] + o[0] * (k if k < .5 else h), p[1] + o[1] * (k if k < .5 else h)) for a, k in sec] for p, o, h in zip(line, out, deep)])
    b.add(skin("SIDE RIB", "body", G, normals(G, (-d, 0, g.z0 + g.H / 2)), angle=25))


def place(v, g):
    """Where the board for words hangs on a side: (from, to, bottom, top)."""
    return g.d0 + .32, g.seam(g.T - .35) - .42, g.z0 + .30, g.T - .34


def front_gap(b, v, g):
    """Between the cab and the container: the oil tank with its cooler, pipes, the crew's broom and shovel."""
    f = "galv"
    b.box("GAP FRAME", f, (.04, .30), (-.86, .86), (SUB, SUB + .05), .008)
    b.box("OIL TANK", "panel_grey", (.05, .32), (-1.02, -.20), (SUB + .05, SUB + .86), .035, 2, far=True)
    b.box("OIL COOLER", "black", (.06, .30), (-.10, .52), (SUB + .05, SUB + .64), .02, 1)
    if not b.near:
        return
    for k in range(10 if b.close else 4):
        z = SUB + .11 + k * (.48 / (10 if b.close else 4))
        b.box("COOLER FIN", "dark", (.052, .062), (-.07, .49), (z, z + .018), 0)
    b.lathe("TANK CAP", "black", [(0, .05), (.05, .05), (.055, 0), (0, 0)], (.18, -.80, SUB + .86), "z", 14)
    b.box("TANK GLASS", "clear", (.044, .052), (-.30, -.27), (SUB + .25, SUB + .70), .004)
    for y, r in ((-.55, .022), (-.46, .022), (-.38, .016)):
        b.pipe("OIL PIPE", "steel", [(.18, y, SUB + .84), (.18, y, SUB + 1.05), (.27, y, SUB + 1.18), (.27, y, g.T - .10), (.42, y, g.T + .05), (.60, y, g.T + .05)], r, 8, bend=.07)
    if v.tools == "yes":                                                    # broom and shovel stand upright in their clips, seen from the side
        y = g.h - .12
        b.box("TOOL RAIL", f, (.27, .31), (y - .02, y + .02), (SUB, 1.50), .004)
        b.box("TOOL RAIL", f, (.27, .31), (.80, y), (SUB, SUB + .05), .004)
        b.box("TOOL RAIL", f, (.20, .32), (y - .02, y + .02), (.62, .66), .004)
        b.box("TOOL RAIL", f, (.20, .32), (y - .02, y + .02), (1.42, 1.46), .004)
        b.pipe("BROOM STICK", "wood", [(.24, y + .035, .40), (.24, y + .035, 1.86)], .014, 8)
        b.box("BROOM HEAD", "wood", (.10, .30), (y + .010, y + .060), (1.86, 1.90), .006)
        b.box("BROOM BRISTLES", "orange_plate", (.105, .295), (y + .006, y + .064), (1.90, 1.98), .010)
        b.pipe("SHOVEL STICK", "wood", [(.16, y - .02, .34), (.16, y - .02, 1.50)], .015, 8)
        b.sheet("SHOVEL", "worn_steel", rounded([(.05, 1.50), (.27, 1.50), (.25, 1.80), (.07, 1.80)], .05, 3), "side", y - .024, y - .018)
        for z in (.64, 1.44):
            for d, q in ((.24, .035), (.16, -.02)):
                b.pipe("CLIP", "rubber", [(d - .022, y + q - .012, z), (d, y + q + .024, z), (d + .022, y + q - .012, z)], .006, 6)


# --------------------------------------------------------------------------------------------- the tail
def cheek(v, g):
    """The tail's side, seen from the left: [(d, z)] from the seam's foot on, and how round each corner is."""
    L, s = g.L, g.seam
    head = [(L - .74, g.T + .01), (s(g.T) + .05, g.T + .01)] if v.tail == "slant" else [(s(g.T) + .05, g.T + .01)]
    return [(s(-.40) + .02, -.40), (L - .50, -.47), (L - .14, -.36), (L, -.10), (L, g.top), *head], [.05, .22, .10, .04, .05, *([.12] if v.tail == "slant" else []), .03]


def curve(P, n, a=0.0, c=1.0):
    """``n`` points of a smooth line through ``P``, from the share ``a`` of its length to ``c``."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for t in np.linspace(a, c, n) * (len(P) - 1):
        i = min(int(t), len(P) - 2)
        f = t - i
        p0, p1, p2, p3 = Q[i:i + 4]
        out.append(.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    return np.array(out)


def inset(o, k):
    """An outline drawn ``k`` metres further in; ``k`` one number, or one per side."""
    o = np.asarray(o, float)
    n = len(o)
    k = np.broadcast_to(k, n)
    e = np.roll(o, -1, 0) - o
    nrm = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1)[:, None]
    if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]) > 0:
        nrm = -nrm
    c = np.einsum("ij,ij->i", nrm, o + nrm * k[:, None])
    return [tuple(np.linalg.solve(np.array([nrm[i - 1], nrm[i]]), [c[i - 1], c[i]])) for i in range(n)]


def head(v, g):
    """Where the plate over the opening stands: (front, rear), (bottom, top)."""
    return ((g.L - .80, g.L - .60), (g.T - .06, g.T + .13)) if v.tail == "slant" else ((g.L - .13, g.L + .012), (g.top - .30, g.top + .035))


def tail(b, v, g):
    L, w, s = g.L, g.w, g.seam
    o, r = cheek(v, g)
    n = 4 if b.close else 2 if b.near else 1
    b.sheet("TAIL SIDE", "body", rounded(o, r, n), "side", w - .012, w, both=True)
    wide = [.075, .07, .06, .105, *([.09, .08] if v.tail == "slant" else [.08]), .15]            # the frame: its width along each side of the outline
    if b.near:
        q = inset(o, wide)
        b.sheet("TAIL FRAME", "body", rounded(o, r, n), "side", w - .002, w + .036, .006, both=True, holes=[rounded(q, [max(.02, .7 * a) for a in r], n)])
        a, c = q[-1 if v.tail == "box" else -1], q[1]
        b.beam("TAIL BRACE", "body", (a[0] + .10, w + .009, a[1] - .08), (L - .42, w + .009, .62), .040, .12, .010, both=True)
        b.beam("TAIL BRACE", "body", (L - .165, w + .012, .64), (L - .165, w + .012, g.top - .10), .036, .12, .010, both=True)
        b.beam("TAIL BRACE", "body", (L - .46, w + .006, .60), (L - .09, w + .006, .60), .040, .12, .010, both=True)
        b.sheet("TAIL SEAM FOOT", "body", [(s(.06) + .03, .06), (s(.06) + .46, .06), (s(.02) + .46, .02), (s(.02) + .03, .02)], "side", w, w + .06, .004, both=True)
    else:
        b.box("TAIL POST", "body", (L - .10, L), (w, w + .034), (-.10, g.top), 0, both=True)
    # the posts beside the opening, the roof, the plate over the opening
    b.box("REAR POST", "body", (L - .11, L), (w - .075, w - .002), (-.12, g.top - .01), .010, both=True)
    if v.tail == "slant":
        roof = [(s(g.T), g.T + .012), (L - .76, g.T + .012), (L - .76, g.T), (s(g.T), g.T)]
        for k in (1, -1):
            b.beam("TAIL EDGE", "body", (L - .76, k * (w - .04), g.T - .03), (L - .006, k * (w - .04), g.top - .035), .07, .07, .008)
    else:
        roof = [(s(g.T), g.T + .012), (L - .06, g.T - .018), (L - .06, g.T - .030), (s(g.T), g.T)]
    front, high = head(v, g)
    b.sheet("TAIL ROOF", "body", roof, "side", -w, w)
    b.box("HEADER", "galv", front, (-w + .06, w - .06), high, .018, 2, far=True)
    if b.near:
        d = front[1]
        zm = (high[0] + high[1]) / 2
        b.box("HEADER LIP", "galv", (front[0], d + .035), (-w + .06, w - .06), (high[0] - .012, high[0] + .012), .004)
        for k in np.linspace(-w + .16, w - .16, 9) if b.close else ():
            b.sheet("BOLT", "steel", [(k + .010 * math.cos(t), high[1] - .025 + .010 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]], "front", d - .002, d + .008)
    b.tape_rear(front[1] + .001, .36, w - .30, (high[0] + high[1]) / 2 - .01, .055)
    lamps(b, v, g, front, high)
    # the trough: a plate bent through half a turn, polished inside, its back wall what one sees from behind
    P = [(L - .035, .215), (L - .045, .02), (L - .13, -.18), (L - .33, -.335), (L - .60, -.385), (L - .90, -.33), (L - 1.16, -.155), (s(g.z0) + .02, g.z0 - .02)]
    c = curve(P, v.pick(22, 10, 5))
    m = v.pick(7, 3, 2)
    G = np.array([[(-a, y, z) for y in np.linspace(-w + .012, w - .012, m)] for a, z in c])
    inner, N = b.bent_plate("HOPPER TROUGH", G, .010, "body", "hopper_steel", away=(-(L - .65), 0, .6), angle=35)
    b.pipe("SILL", "body" if v.lift_look == "body" else "frame_grey", [(L - .02, -w + .06, .225), (L - .02, w - .06, .225)], .036, 12)
    b.box("SILL PLATE", "body", (L - .055, L - .012), (-w + .07, w - .07), (.10, .222), .006)
    if b.near:
        b.box("TROUGH RIB", "body", (L - .06, L - .012), (-w + .07, w - .07), (-.115, -.075), .008)
        b.box("SILL TAPE", "lens_red", (L - .011, L - .009), (.03, w - .10), (.005, .055), 0, both=True)
        b.lathe("DRAIN", "steel", [(0, 0), (.036, 0), (.036, .03), (0, .03)], (L - .98, w, -.27), "y", 12)
        b.tap((L - .98, w + .031, -.27), (0, 1, 0), .022, "red_hose")
        b.pipe("DRAIN HOSE", "rubber", [(L - .98, w + .033, -.30), (L - .98, w + .033, -.44)], .022, 8)
    if getattr(g, "packs", True):                                           # the drum has its own mouth there (``refuse_more``)
        packer(b, v, g)
    if b.near:                                                              # inside: the sides' ribs, white and soiled
        for y in (1, -1):
            b.beam("TAIL INNER RIB", "body", (L - .13, y * (w - .02), 1.32), (L - .95, y * (w - .02), 1.32), .018, .09, .006)
            b.beam("TAIL INNER RIB", "body", (L - .48, y * (w - .02), 1.37), (L - .48, y * (w - .02), g.top - .08 if v.tail == "box" else g.top + .10), .018, .08, .006)
    if v.used != "new":
        much = .34 if v.used == "worked" else .72
        b.crust(inner, N, much, .006, 3, .16, lambda a, c: np.clip(1.6 - abs(a - .5) * 2.6, 0, 1), "soil", name="REFUSE JUICE", near=True)
        run = np.array([[(-a - .001, y, z - .001) for y in np.linspace(-w + .06, w - .06, 14)] for a, z in curve(P, 9, .04, .55)])
        N = normals(run, (-(L - .7), 0, .4))
        b.crust(run, N, much * .95, .0006, 7, .030, lambda a, c: np.clip(1.1 - .8 * a, 0, 1), "stain", name="REFUSE JUICE RUN", run=14, near=True)
        b.crust(run, N, much * .50, .0010, 8, .016, lambda a, c: np.clip(1.1 - a, 0, 1), "stain_dark", name="REFUSE JUICE RUN", run=18)
        for y in (1, -1):
            X = np.array([[(-d, y * (w + .0005), z) for d in np.linspace(L - 1.12, L - .14, 12)] for z in np.linspace(.30, -.36, 7)])
            b.crust(X, np.tile([0, y, 0.0], (*X.shape[:2], 1)), much * .9, .0006, 11 + y, .034, lambda a, c: np.clip(.15 + a, 0, 1), "stain", name="REFUSE JUICE RUN", run=12)
            b.crust(X, np.tile([0, y, 0.0], (*X.shape[:2], 1)), much * .45, .0010, 21 + y, .020, lambda a, c: np.clip(.1 + a, 0, 1), "stain_dark", name="REFUSE JUICE RUN", run=16)
            I = np.array([[(-d, y * (w - .0125), z) for d in np.linspace(L - 1.0, L - .13, 9)] for z in np.linspace(1.25, .05, 9)])
            b.crust(I, np.tile([0, -y, 0.0], (*I.shape[:2], 1)), much * 1.3, .0007, 31 + y, .070, lambda a, c: np.clip(a * 1.2, 0, 1), "stain", name="REFUSE JUICE", run=6)
            b.crust(I, np.tile([0, -y, 0.0], (*I.shape[:2], 1)), much * .9, .0010, 41 + y, .050, lambda a, c: np.clip(a * 1.3 - .2, 0, 1), "stain_dark", name="REFUSE JUICE", run=8)
    corners(b, v, g)
    hoses(b, v, g, front, high)


def packer(b, v, g):
    """The slide wall runs down its rails, the blade swings on the pin at its foot: the cylinders of both stand in the opening."""
    L, w = g.L, g.w - .02
    u = np.array([math.sin(math.radians(36)), 0, -math.cos(math.radians(36))])                     # down the rails (d, y, z)
    q = np.array([math.cos(math.radians(36)), 0, math.sin(math.radians(36))])                      # off them, towards the rear
    foot = np.array([L - .74, 0, .74])
    top = foot - u * min(1.55, (g.T - .20 - foot[2]) / -u[2])
    at = lambda a, y=0.0, c=0.0: tuple(foot + u * a + q * c + np.array([0, y, 0]))                         # noqa: E731
    p2 = lambda a, c: (at(a, 0, c)[0], at(a, 0, c)[2])                                              # noqa: E731
    long = float(np.linalg.norm(top - foot))
    for s in (1, -1):
        b.beam("PACKER RAIL", "black", at(-long - .02, s * (w - .025)), at(.42, s * (w - .025)), .05, .15, .010)
    b.sheet("PACKER DARK", "dark", [p2(-long, -.10), p2(.0, -.10), p2(.0, -.11), p2(-long, -.11)], "side", -w, w)
    down = 0.0
    with b.move("packer_slide", (0, 0, 0), "slide", tuple(float(c) for c in (-u[0] * 1.05, 0, u[2] * 1.05)), down):
        W = w - .06
        b.sheet("PACKER SLIDE", "black", [p2(-long, -.05), p2(.02, -.05), p2(.02, .03), p2(-long, .03)], "side", -W, W, .006)
        if b.near:
            for y in np.linspace(-W + .08, W - .08, 5):
                b.beam("PACKER SLIDE RIB", "black", at(-long + .05, y, .055), at(-.10, y, .055), .06, .05, .008)
            b.beam("PACKER SLIDE BEAM", "black", at(-.55, -W, .06), at(-.55, W, .06), .09, .10, .010)
            for s in (1, -1):
                b.sheet("PACKER HORN", "black", rounded([p2(-.20, 0), p2(.10, -.02), p2(.10, .10), p2(-.05, .20), p2(-.18, .16)], .04, 3), "side", s * (W * .62) - .02, s * (W * .62) + .02)
        b.lathe("PACKER PIN", "steel", [(0, -W), (.055, -W), (.055, W), (0, W)], at(.03, 0, 0), "y", 18)
        with b.move("packer", at(.03, 0, 0), "y", 60.0, 0.0):
            c = foot + u * .03
            pts = [(0.0, 0.0), (.07, .02), (.12, -.20), (.10, -.42), (.02, -.63), (-.10, -.80), (-.17, -.87)]          # its face towards the load is hollow
            back = [(-.21, -.85), (-.15, -.76), (-.05, -.60), (.02, -.41), (.03, -.20), (-.03, -.02)]
            o = [(c[0] - x, c[2] + z) for x, z in pts + back]
            o = o if b.near else o[1:7:2] + o[7::2]
            b.sheet("PACKER BLADE", "hopper_steel", o, "side", -W + .01, W - .01, .004)
            if b.near:
                b.lathe("BLADE TUBE", "black", [(0, -W + .01), (.078, -W + .01), (.078, W - .01), (0, W - .01)], tuple(c), "y", 18)
                for y in np.linspace(-W + .14, W - .14, 6):
                    b.sheet("BLADE RIB", "black", [(c[0] + .02, c[2] - .02), (c[0] + .13, c[2] - .10), (c[0] + .15, c[2] - .34), (c[0] + .09, c[2] - .58), (c[0] + .0, c[2] - .60), (c[0] - .06, c[2] - .40), (c[0] - .08, c[2] - .20)], "side", y - .008, y + .008)
                b.beam("BLADE EDGE", "worn_steel", (c[0] + .185, -W, c[2] - .845), (c[0] + .185, W, c[2] - .845), .05, .02, .004)
        if b.near:                                                          # the blade's cylinders ride on the slide
            for s in (1, -1):
                b.ram(at(-long * .74, s * .40, .13), at(-.06, s * .40, .17), .048, .40, "black")
                fork(b, [p2(-.17, .03), p2(.06, .03), p2(.0, .235), p2(-.11, .235)], s * .40, .046)
                fork(b, [p2(-long * .74 - .09, .03), p2(-long * .74 + .09, .03), p2(-long * .74 + .05, .19), p2(-long * .74 - .05, .19)], s * .40, .046)
                b.lathe("RAM PIN", "steel", [(0, -.082), (.026, -.082), (.026, .082), (0, .082)], at(-.06, s * .40, .17), "y", 12)
    if b.near:                                                              # those of the slide hang from the roof beside it
        a0 = at(-long + .02, 0, .17)
        for s in (1, -1):
            y = s * (w - .20)
            b.ram((a0[0], y, a0[2]), at(-.30 + down * 1.05, y, .13), .055, .34, "black")
            fork(b, [p2(-.42, .03), p2(-.18, .03), p2(-.25, .20), p2(-.35, .20)], y, .052)
            b.lathe("RAM PIN", "steel", [(0, -.09), (.028, -.09), (.028, .09), (0, .09)], at(-.30, y, .13), "y", 12)
            b.pipe("PACKER HOSE", "rubber", [(a0[0] + .04, y - s * .10, a0[2] + .02), (a0[0] + .20, y - s * .13, a0[2] - .20), at(-.98, s * .53, .30), at(-long * .74 + .42, s * .43, .20), at(-long * .74 + .36, s * .40, .175)], .015, 8, spline=5 if b.close else 2)
        b.beam("PACKER HEAD BEAM", "black", (a0[0], -w, a0[2]), (a0[0], w, a0[2]), .10, .10, .012)


def fork(b, outline, y, half, mat="black"):
    """Two lugs welded on, one on each side of a ram's eye."""
    if b.near:
        for k in (1, -1):
            b.sheet("RAM LUG", mat, rounded(outline, .035, 3 if b.close else 1), "side", y + k * half, y + k * (half + .024))


def corners(b, v, g):
    """What stands at the tail's two rear corners: control panels, handles, warning stripes, footboards, the rams that lift the whole tail are drawn with the container."""
    L, w = g.L, g.w
    look = {"yellow": "yellow_hose", "black": "black", "steel": "stainless"}[v.handles]
    for s in (1, -1):
        if v.stripes == "yes" and b.near:
            b.stripes("front", tuple(sorted((s * (w - .070), s * (w + .030)))), (.42, g.top - .34 if v.tail == "box" else g.top - .10), L + .001, step=.10 if b.close else .16, lean=s, out=1)
            f = g.seam(-.12) + .06
            b.stripes("side", (f + .03, f + .20), (-.33, -.02), s * (w + .037), step=.08, lean=s, out=s)
        # the handle on the post, on two rubber feet
        z0, z1, d, y = .92, 1.40, L - .05, s * (w + .10)
        if b.near:
            b.pipe("GRAB HANDLE", look, [(d, s * (w + .035), z0), (d, y, z0 + .03), (d, y, z1 - .03), (d, s * (w + .035), z1)], .016, 10, bend=.05)
            for z in (z0, z1):
                b.lathe("HANDLE FOOT", "black", [(0, .012), (.032, .010), (.034, 0), (0, 0)], (d, s * (w + .034), z), "y" if s > 0 else (0, -1, 0), 12)
        # the control panel on the tail's side
        if v.lifter == "none":                                              # a column of plastic round the whole post, as town trucks have it
            column(b, v, g, s)
        elif b.near:
            b.push_buttons(L - .60, s * (w + .080), .83, "y" if s > 0 else "-y", 4, 2, "dark", .042)
        else:
            b.box("CONTROL BOX", "black", (L - .67, L - .53), tuple(sorted((s * w, s * (w + .08)))), (.70, .96), 0)
        if v.step == "yes":
            footboard(b, v, g, s)
    if b.near:
        b.lathe("REAR REFLECTOR", "lens_red", [(0, .008), (.034, .006), (.040, 0), (0, 0)], (L + .002, w - .035, -.05), (-1, 0, 0), 14, both=True)


def column(b, v, g, s):
    L, w = g.L, g.w
    y = lambda q: s * (w + q)                                              # noqa: E731
    rings = []
    for z, d1, k in ((.16, .255, .050), (.22, .27, .070), (.34, .27, .075), (.86, .27, .075), (1.00, .20, .055), (g.top - .16, .17, .045), (g.top - .10, .15, .030)):
        rings.append([(-(L - .012), y(0), z), (-(L - .004), y(k * .8), z), (-(L - .03), y(k), z), (-(L - d1 + .02), y(k), z), (-(L - d1), y(k * .5), z), (-(L - d1), y(0), z)])
    b.add(loft("COLUMN", "van_trim", [np.array(q if s < 0 else q[::-1], float) for q in rings], True, 28))
    if b.near:
        for i in range(5):
            for j in range(2):
                at = (L - .11 - .07 * j, y(.075), .76 - .062 * i)
                with b.set_at(at, turn("z", 90 * s)):
                    b.add(up_lathe("BUTTON COLLAR", "black", [(0, .008), (.018, .008), (.020, 0), (0, 0)], 14 if b.close else 6))
                    if b.close:
                        b.add(up_lathe("BUTTON", ("mark_green", "red_hose", "yellow_hose", "black", "black", "plate_white", "black", "black", "mark_blue", "black")[2 * i + j], [(0, .014), (.012, .013), (.0135, .008), (0, .008)], 12))
        with b.set_at((L - .145, y(.075), .42), turn("z", 90 * s)):
            b.add(up_lathe("STOP RING", "yellow_hose", [(0, .004), (.036, .004), (.037, 0), (0, 0)], 20 if b.close else 8))
            b.add(up_lathe("STOP BUTTON", "red_hose", [(0, .046), (.022, .044), (.028, .036), (.028, .028), (.014, .022), (.014, 0), (0, 0)], 18 if b.close else 8))


def footboard(b, v, g, s):
    """A grating a man stands on, on a hinged arm at the tail's foot; folded up it stands upright."""
    L, w = g.L, g.w
    look = {"blue": "mark_blue", "black": "black", "galv": "galv"}[v.step_look]
    y, z = s * (g.h - .20), -.62
    side = "L" if s > 0 else "R"
    b.box("STEP CARRIER", "galv", (L - .16, L - .01), (y - .055, y + .055), (z - .03, -.20), .010)
    b.box("STEP CARRIER", "galv", (L - .32, L - .02), (y - .075, y + .075), (z - .055, z + .055), .012, 2)
    if b.near:
        b.lathe("STEP DRUM", "steel", [(0, -.085), (.052, -.085), (.052, .085), (0, .085)], (L + .012, y, z), "y", 16)
        b.bolts([(L - .10, y + .077, z), (L - .22, y + .077, z)])
    with b.move(f"step.{side}", (L + .012, y, z), "y", 92.0, 90.0 if v.step_now == "up" else 0.0):
        a, c, h = L + .035, L + .315, z + .030
        x0, x1 = y - .19, y + .19
        if not b.near:
            b.box("FOOTBOARD", look, (a, c), (x0, x1), (h - .02, h + .01), .004)
        else:
            b.box("FOOTBOARD", look, (a, a + .018), (x0, x1), (h - .024, h + .010), .004)
            b.box("FOOTBOARD", look, (c - .018, c), (x0, x1), (h - .024, h + .010), .004)
            for q in (x0, x1 - .018):
                b.box("FOOTBOARD", look, (a, c), (q, q + .018), (h - .024, h + .010), .004)
            nx, ny = (9, 10) if b.close else (4, 4)
            for d in np.linspace(a + .018, c - .018, nx + 2)[1:-1]:
                b.box("FOOTBOARD BAR", look, (d - .003, d + .003), (x0 + .01, x1 - .01), (h - .018, h + .008), 0)
            for q in np.linspace(x0 + .018, x1 - .018, ny + 2)[1:-1]:
                b.box("FOOTBOARD BAR", look, (a + .01, c - .01), (q - .003, q + .003), (h - .018, h + .006), 0)
        b.box("STEP ARM", "galv", (L - .01, c - .05), (y - .055, y - .030), (h - .070, h - .022), .006)
        b.box("STEP ARM", "galv", (L - .01, c - .05), (y + .030, y + .055), (h - .070, h - .022), .006)
        if b.near:
            for d in (a + .07, c - .07):
                b.box("STEP CLAMP", "galv", (d - .018, d + .018), (y - .15, y + .15), (h - .034, h - .022), .003)


def lamps(b, v, g, head, high):
    """High up: stop and turn lights, beacons, lamps over the hopper, camera and mirrors on their arms."""
    L, w = g.L, g.w
    d, z = head[1], (high[0] + high[1]) / 2
    for y, nm, kind, mat, fn in ((w - .13, "high_turn.L", "indicator", "lens_amber", "left"), (w - .25, "high_stop.L", "stop", "lens_red", "")):
        b.box("LAMP CAGE", "black", (d - .01, d + .020), (y - .062, y + .062), (z - .062, z + .062), .012, both=True)
        b.lamp("HIGH LAMP", nm, kind, (.026, .10, .10), (-(d + .022), y, z), (-1, 0, 0), .016 if b.close else 0, mat, both=True, function=fn)
    b.add(*number_plate(np.array([-(d + .012), 0.0, z]), np.array([-1.0, 0, 0])))
    b.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-(d + .05), 0, z + .075), (0, 0, -1), .002 if b.close else 0, "white_lamp")
    b.box("PLATE LAMP HOUSING", "black", (d, d + .065), (-.09, .09), (z + .078, z + .10), .006)
    rear_lamps(b, v, g)
    if v.lights in ("both", "beacon"):
        b.beacon((head[0] + head[1]) / 2, w - .30, high[1], "body_beacon", both=True)
    if v.lights in ("both", "work"):
        b.work_lamp(d - .02 if v.tail == "box" else d + .02, .55, high[0] - .075, "hopper_work", (-.35, 0, -1), both=True, size=.09)
    if not b.near:
        return
    if v.eyes in ("mirrors", "both"):                                       # a lamp-black arm bent outwards and down, the mirror at its end
        for s in (1, -1):
            y0, q = s * (w - .10), s * (w + .02)
            zt = g.top + (.02 if v.tail == "slant" else .05)
            b.pipe("MIRROR ARM", "black", [(L - .06, y0, zt - .04), (L + .02, y0, zt + .07), (L + .22, q, zt + .10), (L + .28, q, zt + .02)], .013, 8, bend=.06)
            with b.set_at((L + .28, q, zt - .07), turn("y", 24)):
                b.block("MIRROR HOUSING", "black", (.045, .15, .17), (0, 0, 0), .022, 3)
                b.block("MIRROR GLASS", "mirror", (.004, .13, .15), (.024, 0, 0), .016, 2)
    if v.eyes in ("camera", "both"):
        z1 = high[1]
        b.box("CAMERA FOOT", "black", (d - .06, d + .03), (-.035, .035), (z1, z1 + .02), .004)
        b.box("CAMERA", "black", (d - .02, d + .10), (-.045, .045), (z1 + .015, z1 + .085), .014, 2)
        b.lathe("CAMERA EYE", "glass", [(0, .012), (.022, .008), (.026, 0), (0, 0)], (d + .10, 0, z1 + .05), (-1, 0, -.4), 14)


def rear_lamps(b, v, g):
    """The road lamps under the hopper, in a housing on a plate that hangs from the tail."""
    L, z, d = g.L, -.335, g.L - .02
    b.box("REAR LAMP PLATE", "galv", (d - .066, d - .058), (.42, g.h - .16), (z - .085, z + .16), .010, both=True)
    b.box("REAR LAMP HOUSING", "black", (d - .06, d), (.44, .93), (z - .068, z + .068), .016, 2, both=True)
    for y, nm, kind, mat, fn in ((.50, "stop.L", "stop", "lens_red", ""), (.62, "reverse.L", "reversing", "lens_white", ""), (.74, "tail.L", "tail", "lens_red", ""), (.86, "turn_rear.L", "indicator", "lens_amber", "left")):
        b.lamp("REAR LAMP", nm, kind, (.012, .104, .104), (-(d + .005), y, z), (-1, 0, 0), .004 if b.close else 0, mat, both=True, function=fn)
        if b.close:
            for k in (-.032, -.016, 0, .016, .032):
                b.box("REAR LAMP LINE", mat, (d + .010, d + .0135), (y - .042, y + .042), (z + k - .0025, z + k + .0025), .001, both=True)
    b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.03, .11, .08), (-(d - .01), .34, z), (-1, 0, 0), .006 if b.close else 0, "lens_red")
    p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .10, .05), (-(d - .02), .86, z - .10), (-1, 0, 0), .004 if b.close else 0)
    b.pair([p], [q])


def hoses(b, v, g, head, high):
    """Two bundles from the container's roof over the hinge into the tail: open loops in a spiral, or under covers."""
    if not b.near:
        return
    dh, T = g.hinge[0], g.T
    R = turn("y", -(UP if v.pose == "tipped" else 0.0))

    def held(d, y, z):                                                      # a place on the container, as the tail sees it
        q = R @ np.array([g.hinge[0] - d, 0, z - g.hinge[2]])
        return g.hinge[0] - q[0], y, g.hinge[2] + q[2]
    for s in (1, -1):
        if v.hoses == "covered":
            b.box("HOSE COVER", "van_trim", (dh - .10, dh + .62), (s * .52 - .17, s * .52 + .17), (T + .005, T + .095), .035, 3)
            continue
        for k in range(4 if b.close else 1):
            y = s * (.40 + .048 * k)
            b.pipe("HOSE", "rubber", [held(dh - .34, y, T + .055), held(dh - .16, y, T + .07), (dh + .02, y, T + .19 + .012 * (k % 2)), (dh + .24, y, T + .15), (dh + .42, y, T + .045), (dh + .60, y, T + .035)], .016, 8, spline=5 if b.close else 2)
        b.box("HOSE CLAMP", "steel", (dh + .50, dh + .54), (s * .47 - .12, s * .47 + .12), (T + .005, T + .062), .004)
        a, z = g.seam(T - .22) + .10, T - .22
        for q in (0, 1) if b.close else ():                                 # its fittings on the frame, and on the tail's valve
            f = held(a - .10, s * (g.w + .055), z + .05)
            b.lathe("HOSE FITTING", "steel", [(0, -.03), (.024, -.03), (.024, .03), (0, .03)], f, "x", 10) if q == 0 else b.box("HOSE BLOCK", "steel", (a + .27, a + .37), tuple(sorted((s * g.w, s * (g.w + .03)))), (z - .67, z - .59), .006)
        # beside the seam: from the container down to the tail's own valve
        y = s * (g.w + .055)
        a, z = g.seam(T - .22) + .10, T - .22
        for k in range(2 if b.close else 1):
            b.pipe("HOSE", "rubber", [held(a - .10, y, z + .05), held(a + .02, y, z + .07), (a + .10 + .05 * k, y, z + .02), (a + .22 + .05 * k, y, z - .20), (a + .20 + .04 * k, y - s * .01, z - .48), (a + .30 + .04 * k, y - s * .05, z - .62)], .017, 8, spline=5 if b.close else 2)


# --------------------------------------------------------------------------------------------- the bin lifter
def lifter(b, v, g):
    """Two arms outside the tail's sides lift the comb over the sill; there it tips. Rest: the comb hangs behind the sill, where a bin rolls under its teeth."""
    if v.lifter == "none":
        return
    L, w = g.L, g.w
    paint = {"grey": "frame_grey", "galv": "galv", "body": "body"}[v.lift_look]
    up = v.pose == "lift"
    A, C = (L - .26, 0, .47), (L + .198, 0, .03)
    yb = w - .32                                                            # half the comb's beam: the footboards stand beside it
    # the flaps over the sill that keep the refuse in, their ribs, the stripes on them
    with b.move("flap", (L - .03, 0, .25), "y", 60.0, 0.0):
        p, q = (L - .03, .25), (L + .085, .60)
        b.sheet("SILL FLAP", paint, [p, q, (q[0] - .012, q[1] + .004), (p[0] - .012, p[1] + .004)], "side", -w + .09, w - .09)
        if b.near:
            b.pipe("FLAP EDGE", paint, [(q[0], -w + .09, q[1]), (q[0], w - .09, q[1])], .014, 8)
            for y in np.linspace(-w + .16, w - .16, 6):
                b.beam("FLAP RIB", paint, (p[0] + .012, y, p[1] + .02), (q[0] + .012, y, q[1] - .01), .012, .035, .003)
            if v.stripes == "yes":
                n = np.array([q[1] - p[1], 0, -(q[0] - p[0])])
                n0 = len(b.out)
                b.stripes("front", (-w + .20, w - .20), (.08, .25), 0.0, step=.10)
                R = turn("y", -math.degrees(math.atan2(q[0] - p[0], q[1] - p[1])))
                at = np.array([-p[0] - .001, 0, p[1]]) + np.array([-n[0], 0, 0]) * 0
                b.out[n0:] = [x.moved(R, at) for x in b.out[n0:]]
    bin_stop(b, v, g, head(v, g)[1])
    if b.near:                                                              # 9: the cheeks beside the flap, its struts and hinges
        for s in (1, -1):
            y = s * (w - .075)
            o = [(L - .06, .10), (L + .045, .13), (L + .085, .24), (L + .175, .50), (L + .185, .60), (L + .120, .69), (L + .02, .71), (L - .06, .80)]
            b.sheet("SILL CHEEK", "body", rounded(o, [.01, .04, .05, .06, .05, .05, .04, .01], 4 if b.close else 2), "side", y - .008, y + .008, .003)
            b.pipe("GAS STRUT", "black", [(L + .035, s * (w - .115), .13), (L + .075, s * (w - .115), .33)], .012, 8)
            b.pipe("GAS STRUT", "chrome", [(L + .075, s * (w - .115), .33), (L + .105, s * (w - .115), .49)], .006, 6)
        for y in np.linspace(-w + .30, w - .30, 4):
            b.lathe("FLAP HINGE", "steel", [(0, -.045), (.016, -.045), (.016, .045), (0, .045)], (L + .018, y, .255), "y", 10)
    for s in (1, -1):
        b.lathe("ARM PIVOT", "steel", [(0, 0), (.075, 0), (.075, .055), (0, .055)], (A[0], s * (w - .002), A[2]), (0, s, 0), 18)
    turned, tip = (100.0 if up else 0.0), (36.0 if up else 0.0)
    yo = w + .045
    with b.move("bin_lift", A, "y", 105.0, turned):
        for s in (1, -1):
            y = s * yo
            b.beam("LIFT ARM", paint, (A[0], y, A[2]), (C[0], y, C[2]), .045, .13, .012)
            if b.near:                                                      # the plastic shield round the arm, its pressed field
                o = np.array(tear(A, C, .165, .118, 9 if b.close else 4))
                m = o.mean(0)
                R = [[(-(m[0] + (p[0] - m[0]) * k), y + s * q, m[1] + (p[1] - m[1]) * k) for p in o] for q, k in ((.012, 1.0), (.038, .995), (.053, .955), (.062, .86), (.066, .60))]
                b.add(loft("ARM SHIELD", "van_trim", [np.array(q if s > 0 else q[::-1], float) for q in R], True, 40))
                e = (np.array(C) - np.array(A))[[0, 2]]
                for a, wide in ((.18, .17), (.40, .15), (.62, .13), (.82, .11)) if b.close else ():          # pressed slots across it, and its bolts
                    c = np.array([A[0], A[2]]) + e * a
                    n = np.array([-e[1], e[0]]) / np.linalg.norm(e)
                    b.beam("SHIELD SLOT", "black", (*(c - n * wide * .5)[:1], y + s * .0655, (c - n * wide * .5)[1]), (*(c + n * wide * .5)[:1], y + s * .0655, (c + n * wide * .5)[1]), .005, .026, .002)
                b.lathe("ARM BOLT", "steel", [(0, .016), (.024, .014), (.026, 0), (0, 0)], (A[0], y + s * .060, A[2]), (0, s, 0), 12)
        b.lathe("COMB AXLE", paint, [(0, -yo), (.042, -yo), (.042, yo), (0, yo)], (C[0], 0, C[2]), "y", 16)
        with b.move("comb", C, "y", 140.0, tip):
            comb(b, v, g, C, yb, paint, up)
        if b.near:                                                          # the cylinder that tips the comb
            for s in (1, -1):
                b.ram((A[0] + .10, s * (w - .005 + .02), A[2] - .16), (C[0] - .10, s * (w - .005 + .02), C[2] - .07), .026, .40, "black") if not up else None
    if b.near:                                                              # those that turn the arms, from the tail's side
        R = turn("y", turned)
        for s in (1, -1):
            b.box("LIFT RAM FOOT", "body", (L - .76, L - .64), tuple(sorted((s * (w - .002), s * (w + .030)))), (-.16, -.04), .010)
        e = R @ np.array([-.11, 0, -.20]) if not up else R @ np.array([.02, 0, .20])
        for s in (1, -1):
            b.ram((L - .70, s * (w + .062), -.10), (A[0] - e[0], s * (w + .062), A[2] + e[2]), .036, .45, "black")
            b.pipe("HOSE", "rubber", [(L - .52, s * (w + .05), .70), (L - .56, s * (w + .080), .42), (L - .68, s * (w + .075), .16), (L - .70, s * (w + .072), -.02), (L - .685, s * (w + .066), -.075)], .016, 8, spline=5 if b.close else 2)


def bin_stop(b, v, g, high):
    """What a tipped bin comes to lie against: under an upright tail's header two rubber rolls, over a slanting one a bar with two bent horns."""
    if not b.near:
        return
    L, w = g.L, g.w
    paint = {"grey": "frame_grey", "galv": "galv", "body": "body"}[v.lift_look]
    if v.tail == "box":
        z, d = high[0] - .15, L - .12
        b.pipe("BIN STOP BAR", paint, [(d, -w + .07, z), (d, w - .07, z)], .022, 10)
        for s in (1, -1):
            b.lathe("BIN STOP ROLL", "rubber", [(0, -.26), (.044, -.26), (.050, -.24), (.050, .24), (.044, .26), (0, .26)], (d, s * .36, z), "y", 20)
            b.sheet("BIN STOP PLATE", paint, rounded([(d - .06, z + .08), (d + .06, z + .08), (d + .06, z - .05), (d - .06, z - .05)], .03, 3), "side", s * (w - .072) - .006, s * (w - .072) + .006)
        return
    z, d = g.top + .08, L + .10
    b.pipe("BIN STOP BAR", paint, [(d, -w + .12, z), (d, w - .12, z)], .026, 10)
    b.lathe("BIN STOP ROLL", "rubber", [(0, -.40), (.036, -.40), (.042, -.38), (.042, .38), (.036, .40), (0, .40)], (d, 0, z), "y", 20)
    for s in (1, -1):
        y = s * (w - .11)
        b.beam("BIN STOP ARM", paint, (L - .06, y, g.top - .10), (d, y, z), .030, .055, .008)
        b.box("BIN STOP PLATE", paint, (L - .11, L - .005), tuple(sorted((s * (w - .078), s * (w - .125)))), (g.top - .17, g.top - .05), .008)
        q = s * .60
        b.sheet("BIN STOP HORN", paint, rounded([(d - .035, z + .03), (d + .035, z + .03), (d + .050, z - .10), (d + .120, z - .20), (d + .095, z - .215), (d + .015, z - .13), (d - .035, z - .03)], .012, 3), "side", q - .022, q + .022)
        b.sheet("BIN STOP HORN", paint, rounded([(d - .035, z), (d + .035, z), (d + .060, z + .10), (d + .030, z + .115), (d - .030, z + .06)], .012, 3), "side", q - .022, q + .022)


def tear(a, c, ra, rc, n):
    """A drop's outline round two points (d, y, z), ``ra`` and ``rc`` metres round them."""
    p, q = np.array([a[0], a[2]]), np.array([c[0], c[2]])
    t = math.atan2(q[1] - p[1], q[0] - p[0])
    k = math.acos((ra - rc) / np.linalg.norm(q - p))
    return [tuple(p + ra * np.array([math.cos(x), math.sin(x)])) for x in np.linspace(t + k, t + 2 * math.pi - k, n)] + [tuple(q + rc * np.array([math.cos(x), math.sin(x)])) for x in np.linspace(t - k, t + k, n)]


def comb(b, v, g, C, yb, paint, up):
    """A row of teeth that go under the bin's edge, the plate and the rubber rolls its belly leans on; arms that take a large bin by its pins."""
    d, z = C[0], C[2]
    b.box("COMB BEAM", paint, (d - .055, d + .055), (-yb, yb), (z - .055, z + .055), .012, 2, far=True)
    n = 15 if b.close else 7
    if b.near:
        for y in np.linspace(-yb + .06, yb - .06, n):
            b.sheet("COMB TOOTH", "worn_steel", rounded([(d + .030, z + .045), (d + .070, z + .035), (d + .098, z + .075), (d + .104, z + .128), (d + .086, z + .140), (d + .070, z + .098), (d + .030, z + .100)], [.004, .012, .015, .005, .005, .015, .004], 3 if b.close else 1), "side", y - .020, y + .020)
            if b.close:
                b.sheet("TOOTH HINGE", paint, rounded([(d - .04, z + .05), (d + .035, z + .05), (d + .030, z + .11), (d - .01, z + .125)], .012, 2), "side", y + .024, y + .032)
        b.pipe("TOOTH PIN", "steel", [(d + .014, -yb + .03, z + .082), (d + .014, yb - .03, z + .082)], .010, 8)
        # the flap that shuts over the bin's edge: one piece, hinged behind the beam, its springs
        b.sheet("COMB CLAMP", paint, rounded([(d - .080, z + .110), (d - .070, z + .150), (d + .035, z + .182), (d + .060, z + .172), (d + .062, z + .160), (d + .036, z + .168), (d - .060, z + .138), (d - .070, z + .105)], .008, 2), "side", -yb + .10, yb - .10)
        for y in (-yb + .16, -.27, .27, yb - .16):
            b.sheet("COMB CLAMP ARM", paint, rounded([(d - .095, z - .02), (d - .040, z - .02), (d - .030, z + .10), (d + .020, z + .166), (d - .060, z + .150), (d - .095, z + .09)], .012, 2), "side", y - .009, y + .009)
            b.lathe("CLAMP PIN", "steel", [(0, -.022), (.013, -.022), (.013, .022), (0, .022)], (d - .066, y, z + .055), "y", 10)
        b.pipe("CABLE LOOM", "black", [(d - .062, -yb - .10, z + .005), (d - .070, -yb + .05, z - .065), (d - .066, 0, z - .070), (d - .070, yb - .05, z - .065), (d - .062, yb + .10, z + .005)], .013, 8, spline=4 if b.close else 2)
    for s in (1, -1):
        o = rounded(rect(s * (yb + .06) / 2 - .33, z - .34, s * (yb + .06) / 2 + .33, z - .05, 0), .03, 3 if b.close else 1)
        m = s * (yb + .06) / 2
        b.sheet("BIN PLATE", paint, o, "front", d + .010, d + .028, .003, holes=[rounded(rect(m + q - .085, z - .27, m + q + .085, z - .12, 0), .04, 4 if b.close else 1) for q in (-.20, 0.0, .20)] if b.near else ())
        if b.near:
            b.sheet("BIN PLATE LIP", paint, [(d + .028, z - .34), (d - .03, z - .37), (d - .03, z - .36), (d + .024, z - .33)], "side", m - .32, m + .32)
    if b.near:                                                              # the valve and the pipes that shut the clamps
        b.box("COMB VALVE", "steel", (d - .06, d + .03), (-.075, .075), (z - .22, z - .07), .010)
        for s in (1, -1):
            b.pipe("COMB PIPE", "steel", [(d - .02, s * .07, z - .10), (d - .03, s * .20, z - .085), (d - .03, s * (yb - .10), z - .085)], .009, 6, bend=.03)
            b.pipe("HOSE", "rubber", [(d - .02, s * .06, z - .20), (d - .06, s * .18, z - .30), (d - .06, s * (yb - .22), z - .24), (d - .04, s * (yb + .02), z - .02)], .012, 8, spline=5 if b.close else 2)
    for s in (1, -1):
        b.beam("BIN PLATE ARM", paint, (d - .01, s * (yb - .16), z - .03), (d - .02, s * (yb - .16), z - .44), .05, .05, .008)
        if b.near:
            b.lathe("BIN ROLL", "rubber", [(0, -.32), (.040, -.32), (.045, -.30), (.045, .30), (.040, .32), (0, .32)], (d + .015, s * .41, z - .43), "y", 18)
    if v.lifter == "arms":                                                  # swung in against the tail at rest; open for a large bin
        big = up and v.bins == "large"
        for s in (1, -1):
            nm = f"bin_arm.{'L' if s > 0 else 'R'}"
            y, zq = s * .82, z - .125
            b.box("BIN ARM FOOT", paint, (d - .135, d - .03), tuple(sorted((y - s * .045, y + s * .045))), (z - .075, z - .045), .006)
            b.lathe("BIN ARM PIVOT", "steel", [(0, -.055), (.026, -.055), (.026, .055), (0, .055)], (d - .105, y, zq), "z", 12)
            with b.move(nm, (d - .105, y, zq), "z", s * 90.0, 0.0 if big else s * 90.0):
                e = d + .055 + .49
                b.beam("BIN ARM", paint, (d - .13, y, zq), (e - .05, y, zq), .034, .070, .008)
                b.sheet("BIN ARM HOOK", paint, rounded([(e - .09, zq - .038), (e + .06, zq - .030), (e + .065, zq + .075), (e + .035, zq + .078), (e + .028, zq + .040), (e - .028, zq + .040), (e - .035, zq + .060), (e - .09, zq + .036)], .010, 3 if b.close else 1), "side", y - .016, y + .016)
                b.box("BIN ARM STOP", "rubber", (e - .30, e - .20), tuple(sorted((y - s * .017, y - s * .045))), (zq - .035, zq + .035), .010)
    if up:
        look = {"grey": "grey", "green": "mark_green", "blue": "mark_blue", "black": "black"}[v.bin_look]
        if v.bins == "large" and v.lifter == "arms":
            bin_large(b, d + .055, z + .10, look)
        else:
            for y, lid in ((-.42, look), (.42, look)):
                bin_small(b, d + .055, y, z + .10, look, lid)


def bin_small(b, d, y, top, mat, lid):
    """A wheeled bin of 240 litres hanging by its edge, its lid swung open behind it."""
    w, dp, h = .575, .60, .98
    n = b.v.pick(4, 1, 1)
    ring = lambda k, e, z: np.array([(-(d + e * .5 + a), y + c, z) for a, c in rounded(rect(0, -(w / 2 - k), dp - e, w / 2 - k, 0), .05, n)])                # noqa: E731
    b.add(loft("WASTE BIN", mat, [ring(.055, .13, top - h), ring(.045, .11, top - h + .05), ring(.012, .03, top - .06), ring(-.014, -.03, top - .055), ring(-.014, -.03, top - .012), ring(0, .0, top), ring(.03, .05, top - .002)], True, 34))
    if b.near:
        for q in (-.12, 0, .12) if b.close else ():
            b.box("BIN RIB", mat, (d + dp - .035, d + dp - .010), (y + q - .012, y + q + .012), (top - .70, top - .12), .005)
        b.lathe("BIN AXLE", "steel", [(0, -w / 2 + .02), (.010, -w / 2 + .02), (.010, w / 2 - .02), (0, w / 2 - .02)], (d + dp - .10, y, top - h + .06), "y", 8)
    for s in (1, -1):
        b.lathe("BIN WHEEL", "rubber", [(0, -.022), (.085, -.024), (.10, -.018), (.10, .018), (.085, .024), (0, .022)], (d + dp - .08, y + s * (w / 2 - .015), top - h + .08), "y", 16)
    # the lid hangs back from its hinge as the bin is turned over
    c = (d + dp + .03, y, top - .01)
    with b.set_at(c, turn("y", -96)):
        b.add(b_lid(w + .04, dp + .04, lid))
        b.add(*(p for s in (1, -1) if b.near for p in [up_grip(b, s, w, mat)]))


def b_lid(w, dp, mat):
    G = np.array([[(x, yy, .045 * (1 - (2 * x / dp - 1) ** 2) + .02 * (1 - (2 * yy / w) ** 2)) for yy in np.linspace(-w / 2, w / 2, 7)] for x in np.linspace(0, dp, 7)])
    N = normals(G, (dp / 2, 0, -1))
    return skin("BIN LID", mat, G, N, angle=40)


def up_grip(b, s, w, mat):
    from ..kit import rbox
    return rbox("BIN GRIP", mat, (.045, .13, .03), (-.03, s * w * .28, .0), .01, 1)


def bin_large(b, d, top, mat):
    """A container of 1,100 litres on four castors, its lid open."""
    w, dp, h = 1.36, .98, 1.06
    n = b.v.pick(4, 1, 1)
    ring = lambda k, e, z: np.array([(-(d + e * .5 + a), c, z) for a, c in rounded(rect(0, -(w / 2 - k), dp - e, w / 2 - k, 0), .07, n)])                    # noqa: E731
    b.add(loft("WASTE BIN", mat, [ring(.09, .24, top - h + .02), ring(.075, .20, top - h + .08), ring(.02, .05, top - .09), ring(-.018, -.03, top - .085), ring(-.018, -.03, top - .015), ring(.0, .0, top), ring(.04, .06, top - .002)], True, 34))
    if b.near:
        for s in (1, -1):
            for e in (.10, dp - .14):
                b.box("CASTOR", "galv", (d + e - .03, d + e + .03), (s * .44 - .03, s * .44 + .03), (top - h - .10, top - h + .03), .006)
                b.lathe("BIN WHEEL", "rubber", [(0, -.02), (.09, -.022), (.10, -.015), (.10, .015), (.09, .022), (0, .02)], (d + e, s * .44, top - h - .10), "y", 16)
            b.pipe("BIN PIN", "galv", [(d + dp / 2, s * (w / 2 + .0), top - .16), (d + dp / 2, s * (w / 2 + .165), top - .16)], .020, 10)
    with b.set_at((d + dp + .03, 0, top - .01), turn("y", -100)):
        b.add(b_lid(w + .04, dp + .02, mat))


# --------------------------------------------------------------------------------------------- the whole
def make(v):
    b, g = Works(v), shape(v)
    b.keep = ("RAM BARREL", "RAM ROD", "LIFT ARM", "COMB BEAM", "BIN PLATE", "ARM SHIELD", "GRAB HANDLE", "CONTROL BOX", "HINGE PIN", "FOOTBOARD", "HOPPER TROUGH", "SILL FLAP", "PACKER BLADE") if v.near else ()
    tipped = v.pose == "tipped"
    b.subframe(.04, g.L - OVER - .02, mat="galv")
    front_gap(b, v, g)
    container(b, v, g)
    now = UP if tipped else 0.0
    with b.move("tailgate", g.hinge, "y", UP, now):
        tail(b, v, g)
        lifter(b, v, g)
        b.logo = []
    # the cylinders that lift the tail lie outside along the seam, from the container's rear frame to a boss on the tail's side
    R = turn("y", now)
    a = np.array([g.seam(g.T - .30) + .03, 0, g.T - .30])
    c = np.array([g.seam(g.T - .30) + .70, 0, g.T - .97])
    h = np.array([-g.hinge[0], 0, g.hinge[2]])
    q = R @ (np.array([-c[0], 0, c[2]]) - h) + h
    y = g.w + .055
    for s in (1, -1):
        b.box("TAIL RAM FOOT", "body", (a[0] - .10, a[0] + .02), (s * (g.h - .10) - .024, s * (g.h - .10) + .024), (a[2] - .06, a[2] + .06), .012)
        b.ram((a[0], s * y, a[2]), (-q[0], s * y, q[2]), .052, .40 if tipped else .09, "black")
        fork(b, [(a[0] - .07, a[2] - .06), (a[0] + .06, a[2] - .06), (a[0] + .06, a[2] + .07), (a[0] - .07, a[2] + .07)], s * (y - .012), .034, "body")
        b.lathe("TAIL BOSS", "stainless", [(0, 0), (.085, 0), (.085, .010), (.05, .014), (0, .014)], (-q[0], s * (g.w - .001), q[2]), (0, s, 0), 20)
        if b.near:                                                          # the lock at the seam's foot, with its own rod
            z = g.z0 + .26
            b.beam("TAIL LOCK", "galv", (g.seam(z + .62) + .05, s * (g.w + .062), z + .62), (g.seam(z) + .05, s * (g.w + .062), z), .05, .07, .006) if not tipped else None
            b.lathe("LOCK PIN", "steel", [(0, 0), (.034, 0), (.034, .03), (0, .03)], (g.seam(z - .08) + .05, s * (g.w + .03), z - .08), (0, s, 0), 12) if not tipped else None
    m = b.done(1)
    for p in m.parts:                                                       # each in a colour of its own, when one is chosen
        if p.mat == "body":
            if p.node != "body" and p.node not in ("side_door", "push_plate"):
                p.zone = 6
            elif p.name in ("FRONT FRAME", "REAR FRAME", "REAR FRAME EDGE", "REAR FRAME ROOF", "SIDE RIB", "SIDE SILL", "HINGE EYE", "TAIL RAM FOOT", "ROOF RAIL", "ROOF RIB"):
                p.zone = 5
            else:
                p.zone = 4
    m.boxes = [((g.seam(g.T) - g.d0, g.W, g.H), (-(g.seam(g.T) + g.d0) / 2, 0, g.z0 + g.H / 2)), ((FOOT + .5, 2 * g.w, 2.3), (-(g.L - (FOOT + .5) / 2), 0, g.T - 1.2))]
    return m


def high(v):
    g = shape(v)
    top = g.T + .13 if v.tail == "slant" else g.top + .035
    return max(top + (.16 if v.lights in ("both", "beacon") else .09), g.T + .23)


def letters(v):
    """A name stands on the container's side, clear of the door and the rear frame; on ribs only where a board covers them."""
    g = shape(v)
    if v.style == "square" and v.sign == "no":
        return []
    a, c, lo, hi = place(v, g)
    if v.sign == "no":
        a, lo, hi = a + .72, lo + .10, hi + .06
    else:
        a, c, lo, hi = a + .10, c - .10, lo + .08, hi - .08
    return [["side", -c, -a, lo, hi, 0.0]]


def check(v, lay):
    """A large bin hangs on arms; a wall of ribs has no place for a door."""
    if v.pose == "lift" and v.lifter == "none":
        return (("Lifting bins needs a bin lifter", ("body_lifter", "body_pose")),)
    if v.pose == "lift" and v.bins == "large" and v.lifter != "arms":
        return (("A large bin needs the lifter with arms", ("body_lifter", "body_bins")),)
    if v.doors == "open" and (v.style == "square" or v.sign == "yes"):
        return (("The service door stands on smooth sides without a board", ("body_doors", "body_style", "body_sign")),)
    if lay is not None and lay.over < OVER - .02:
        return ((f"A refuse collector of {v.length:.2f} m does not reach past the last wheel of this truck, where its tail hangs", ("body_length", "axles", "wheelbase", "overhang")),)
    return ()


def _ready(key, label, cab, body, tail=None, frame=None, **more):
    p = {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": more.pop("second", body), "works": tail or body}
    return Ready(key, label, {**p, **({"frame": frame} if frame else {}), **more}, {})


READY = (
    _ready("white", "All white", "RAL 9016", "RAL 9016", frame="RAL 7021"),
    _ready("white_green", "White, frames and tail green", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 7021", second="RAL 6018"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", frame="RAL 7043"),
    _ready("blue_white", "Blue cab, white container, blue tail", "RAL 5010", "RAL 9016", "RAL 5010", "RAL 7021"),
    _ready("green_cream", "Green, cream container", "RAL 6005", "RAL 9001", "RAL 6005", "RAL 6005", second="RAL 6005"),
    _ready("red_white", "White with a red tail", "RAL 9010", "RAL 9010", "RAL 3020", "RAL 3020"),
    _ready("yellow_grey", "Yellow, grey frames", "RAL 1023", "RAL 1023", "RAL 7016", "RAL 7016", second="RAL 7016"),
    _ready("grey_lime", "Grey, lime tail", "RAL 7016", "RAL 7035", "RAL 6018", "RAL 7016", second="RAL 7016"),
)

O = Option
MODULE = Body("refuse", "Refuse collector", make, weight=0, version=3, hangs=.05, over=OVER, length=(5.0, 8.0, .05, 7.0), high=high, width=lambda v: BROAD[v.broad] + .05, gives=("closed", "refuse", "low_tail"), least=lambda v: 4.0,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("lift", "Lifting bins", 0), O("tipped", "Tail up, emptied", 0))),
                      Field("style", "Sides", (O("round", "Smooth", 7), O("square", "With ribs", 3))),
                      Field("tall", "Height", (O("usual", "Usual", 6), O("low", "Low", 2), O("high", "High", 2))),
                      Field("broad", "Width", (O("wide", "2.50 m", 7), O("narrow", "2.30 m, for narrow streets", 3))),
                      Field("tail", "Tail", (O("box", "Upright", 5), O("slant", "Slanting at the top", 5))),
                      Field("sign", "Board for words on the sides", (O("no", "None", 7), O("yes", "Yes", 2))),
                      Field("lifter", "Bin lifter", (O("arms", "Comb and arms, all bins", 6), O("comb", "Comb, small bins", 3), O("none", "None: loaded by hand", 1))),
                      Field("lift_look", "Lifter's look", (O("grey", "Grey", 6), O("galv", "Galvanised", 2), O("body", "The tail's colour", 2))),
                      Field("bins", "Bins on it", (O("small", "Two of 240 litres", 6), O("large", "One of 1,100 litres", 3))),
                      Field("bin_look", "Bins' colour", (O("grey", "Grey", 5), O("green", "Green", 4), O("blue", "Blue", 3), O("black", "Black", 2))),
                      Field("step", "Footboards for the crew", (O("yes", "Yes", 7), O("no", "No", 3))),
                      Field("step_now", "Footboards stand", (O("down", "Down", 5), O("up", "Folded up", 5))),
                      Field("step_look", "Footboards' look", (O("blue", "Blue", 5), O("black", "Black", 3), O("galv", "Galvanised", 2))),
                      Field("handles", "Handles", (O("yellow", "Yellow", 5), O("black", "Black", 4), O("steel", "Stainless steel", 1))),
                      Field("stripes", "Red and white stripes", (O("yes", "Yes", 7), O("no", "No", 2))),
                      Field("eyes", "Seen from the cab", (O("camera", "Camera", 5), O("mirrors", "Mirrors on arms", 1), O("both", "Camera and mirrors", 3), O("none", "Nothing", 1))),
                      Field("lights", "Lights", (O("both", "Beacons and work lights", 7), O("beacon", "Beacons", 2), O("work", "Work lights", 1), O("none", "None", 0))),
                      Field("hoses", "Hoses over the hinge", (O("open", "Open", 6), O("covered", "Under covers", 3))),
                      Field("tools", "Broom and shovel", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("doors", "Service door", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("used", "Dirt of work", (O("worked", "Some", 6), O("new", "None: new", 2), O("dirty", "Much", 2)))),
              usual={"left": ("side_guard",), "right": ("side_guard",)}, check=check, mass=lambda v: 2.6 + .50 * v.bed, asks=("bed",), letters=letters, logo_at=(), ready=READY,
              painted={"vessel": "Container", "second": "Frames and ribs", "works": "Tail"})
