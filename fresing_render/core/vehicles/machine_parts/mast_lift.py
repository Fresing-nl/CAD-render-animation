"""The small lift with a mast (task 0891d): one person goes up on nested aluminium sections; it drives like the narrow scissor lift, on the same solid wheels.

Measured from the maker's side, front and top drawings (``tasks/0891/REF-scissors.md``): all sections have one profile, a box with two wings that hold the next one's
rollers; the cylinder behind the fixed one pushes the second, a chain over the wheel at the top of each pulls the next, so that every section goes the same way.
"""
from __future__ import annotations

import math

import numpy as np

from ..machine_arm import over
from . import _lift as D
from . import _people as P
from . import _scissor_fit as Q
from . import runs
from . import scissor_cable as C
from ._kit import Arm, Body, Line, Move, Node, Put, Ram, Rig, Run, Shape
from ._lift import FRONT, K, SIDE, TOP, badge, bent, bolt, circle, drawn, few, rbox, rounded, signs, slab, tube
from ._people import revolve
from .scissor_electric import BODY, BOTH, OUTR, loop, rails_far
from .scissors import DECK, FIELDS, steered

STEP, FRONT_Z, FOOT, OVERLAP = .0625, .0585, .356, .36                 # from section to section; a section's front; what they stand on; how far two stay in each other
SHEAVE, AT, CHAIN_Y, CABLE_Y = .034, .030, .131, .146                  # the chain's wheel: its radius, its place on the section, the chain's and the cable's line
CABLE_IN, KEEP = .26, .15                                               # the line of the cable to the end that slides out (on the right); how far that end's side sheets go on behind its floor
BODY_MOST = (30000, 8000, 700)
GREY = "trim"


class geo:
    """The numbers of one mast lift: ``xm`` the front of its foremost section, ``zf`` its floor when it is down, ``L`` how long a section is."""

    def __init__(self, v):
        n = self.n = dict(v.n)
        self.xm, self.zf, self.L = v.rear + .378, n["z0"], round(n["mast"] - FOOT - .016, 4)
        self.half, self.x1 = round(v.width / 2 - .028, 4), v.nose + .025

    def per(self) -> float:
        return self.L - OVERLAP


def work(v):
    g = geo(v)
    bad, want = [], v.height or g.n["lift"]
    n = math.ceil((want - g.zf) / g.per() - 1e-6)
    if n > 5:
        most = math.floor((g.zf + 5 * g.per()) * 10) / 10
        bad.append((f"With sections of {g.L:.2f} m this one goes up to {most:g} m, not {want:g}", ("height",)))
        n, want = 5, most
    return {"height": want, "pairs": max(n, 3)}, bad


def high(v) -> float:
    return max(dict(v.n)["mast"], geo(v).zf + P.HIGH)


def cable_end(g, n) -> tuple:
    """Where the cable over the last wheel ends on the carriage: x behind the platform's front edge, y, z over its floor."""
    return round(g.xm - FRONT_Z + AT + SHEAVE - g.x1, 4), (1 if (n - 1) % 2 else -1) * CABLE_Y, round(FOOT + .10 - .020 - g.zf, 4)


def rig(v, base) -> Rig:
    g, n = geo(v), work(v)[0]["pairs"]
    most = round(v.height - g.zf, 4)
    share = lambda p, at: p["lift"] / n                                                                              # noqa: E731
    name = lambda k: base if k == 0 else f"mast_{k + 1}" if k < n else "platform"                                     # noqa: E731
    back = lambda k: round(g.xm - FRONT_Z - (n - 1 - k) * STEP, 4)                                                    # noqa: E731
    nodes = [Node(name(k), f"Mast, section {k + 1}", name(k - 1), (back(k), 0.0, FOOT), "slide", share) for k in range(1, n)]
    nodes += [Node("platform", "Platform", name(n - 1), (g.xm, 0.0, g.zf), "slide", share), Node("deck_out", "Platform's end that slides out", "platform", (g.x1, 0.0, g.zf), "slide", lambda p, at: p["deck"], (1.0, 0.0, 0.0))]
    puts = [Put("mast_section", {"high": g.L, "part": k, "count": n}, name(k), (back(k), 0.0, FOOT), "arm") for k in range(n)]
    slide = g.n["slide"]
    plain = {"long": round(g.x1 - g.xm - .143, 4), "wide": round(2 * g.half, 4), "ahead": slide, "count": round(v.height * 3.2808)}
    puts += [Put("mast_deck", {**plain, "high": round(g.L * .56, 4), "sizes": (round(g.x1 - g.xm, 4), round(FOOT + .012 - g.zf, 4), *cable_end(g, n))}, "platform", (g.x1, 0.0, g.zf), "arm"), Put("mast_deck_out", plain, "deck_out", (g.x1, 0.0, g.zf), "arm")]
    lines, top = [], FOOT + g.L
    zs, za, zb = round(top - .10, 4), round(top - .27, 4), FOOT + .10
    for k in range(1, n):                                              # the wheel on section k: from the one before it, over it, to the one after it
        s, xw, t = (1 if k % 2 else -1), round(back(k) + AT, 4), "left" if k % 2 else "right"
        puts += [Put("mast_sheave", {"r": SHEAVE}, name(k), (xw, s * .120, zs), "arm", (1, s)), Put("mast_anchor", {"back": 1.0}, name(k - 1), (xw - SHEAVE, s * .120, za), "arm", (1, s)), Put("mast_anchor", {"back": 0.0}, name(k + 1), (xw + SHEAVE, s * .120, zb), "arm", (1, s))]
        for i, label, y, kind, more in (("chain", "Chain", CHAIN_Y, "chain", {"wide": .013, "thick": .010}), ("mast_cable", "Cable", CABLE_Y, "hose", {"r": .0055})):
            a, w, b = (name(k - 1), (xw - SHEAVE, s * y, za)), (name(k), (xw, s * y, zs)), (name(k + 1), (xw + SHEAVE, s * y, zb))
            lines.append(Line(f"{i}_{k}", f"{label} over section {k + 1}, {t}", a[0], lambda at, p, a=a, b=b, w=w: over(tuple(at(a[0], a[1], a[0])), [(tuple(at(w[0], w[1], a[0])[[0, 2]]), SHEAVE, 1)], tuple(at(b[0], b[1], a[0]))), kind, more))
    lines.append(C.loop_line(g.x1, g.zf, CABLE_IN, slide, -1))
    xc = round(back(0) - .0245, 4)
    rams = [Ram("lift", "Lifting cylinder", (base, (xc, 0.0, FOOT + .040)), ("mast_2", (xc, 0.0, top - .050)), .021)]
    puts.append(Put("mast_head", {"long": round(back(1) - xc, 4)}, "mast_2", (xc, 0.0, top - .050), "arm"))
    steered(v, base, nodes, puts, "mast_guard")
    marks = [("mast_2", (back(1), 0.0, top + .016)), (name(n - 1), (back(n - 1), 0.0, top + .004)), ("platform", (g.x1, 0.0, g.zf + P.HIGH)), ("platform", (g.xm, 0.0, g.zf + 1.256)), ("deck_out", (g.x1 + .042, g.half * .9, g.zf + P.HIGH))]
    feels = [("platform", (g.x1 - e * plain["long"], g.half * q, g.zf - .03)) for e in (0, 1) for q in (1, -1)]
    return Rig([Move("lift", "Platform up", 0.0, most, "m", .05), Move("deck", "End slid out", 0.0, slide, "m", .01)], nodes, puts, rams, lines, ("platform", (g.x1 - plain["long"] / 2, 0.0, g.zf)), marks, feels, look=v.look)


# --------------------------------------------------------------------------------------------- the mast
@drawn("arm", limits=(4200, 1100, 60))
def section(m, v):
    """One section, x = 0 its back, z = 0 its foot: the profile, its cap, two rollers a side at the top and at the foot."""
    L = v.high
    half = [(0, .120), (.024, .120), (.024, .109), (.011, .109), (.011, .066), (.0585, .066), (.0585, .050), (.0525, .046), (.0525, .020), (.0585, .016)]
    if m.light:
        m.add(rbox("MAST SECTION", "alu", (.0585, .132, L), (.02925, 0, L / 2), 0, 0), rbox("MAST SECTION", "alu", (.012, .240, L), (.006, 0, L / 2), 0, 0))
    else:
        o = half + [(x, -y) for x, y in half[::-1]]
        m.add(slab("MAST SECTION", "alu", o[::-1], TOP, 0, L, .0012 if m.close else 0), slab("MAST CAP", "black", rounded([(.001, .064), (.057, .064), (.057, -.064), (.001, -.064)], .006, 3), TOP, L - .001, L + .003, .001))
        m.two(slab("MAST CAP", "black", [(.001, .062), (.0105, .062), (.0105, .1092), (.023, .1092), (.023, .118), (.001, .118)], TOP, L - .001, L + .003, .001))
    m.box(0, .0585, .066, 0, L)
    if m.light:
        return
    last = v.part == v.count - 1
    for z in np.arange(L - .348, .05, -.28).tolist() * last + [L - .068, L - .030]:              # (the last one's all the way up: what rides on it is shorter)
        m.two(revolve("MAST ROLLER", "white", [(0, .034), (.0125, .034), (.0145, .032), (.0145, 0), (0, 0)], 20 if m.close else 10, "z").moved(OUTR, (.0415, .065, z)), few(revolve("MAST PIN", "zinc", [(0, .0372), (.005, .0372), (.006, .036), (.006, .033), (0, .033)], 12, "z").moved(OUTR, (.0415, .065, z))))
    if v.part:
        guides(m, 0.0, .15, L - .004)
        # its heel: a shoe at its foot against the outer edge of the one behind
        m.two(rbox("HEEL SHOE", "white", (.0375, .0100, .080), (-.0195, .1145, .065), .0015, 1), rbox("HEEL PLATE", "zinc", (.004, .012, .100), (-.0022, .1140, .065), 0, 0), few([bolt((-.020, .1195, .065 + d), (0, 1, 0), .005, washer=False) for d in (-.022, .022)]))
    if v.part == 0:
        m.two(rbox("MAST FOOT", "body", (.075, .10, .006), (.030, .175, .003), .001, 1), few(bolt((x, .20, .006), (0, 0, 1), .010) for x in (.010, .050)))


def guides(m, x, z0, z1):
    """What the rollers of the section behind run in, on the back (``x``) of a section or the carriage: a steel strip a side the rollers press on, an angle that reaches round behind them, so
    that neither can lean away from the other."""
    face = .0560 - STEP                                                # the rollers' front, seen from the next section
    m.two(rbox("GUIDE STRIP", "worn", (x - face, .026, z1 - z0), ((x + face) / 2, .083, (z0 + z1) / 2), 0, 0),
          slab("GUIDE ANGLE", "zinc", [(face - .037, .085), (face - .037, .108), (x, .108), (x, .104), (face - .0305, .104), (face - .0305, .085)][::-1], TOP, z0, z1, 0))


@drawn("arm", limits=(2600, 800, 40))
def sheave(m, v):
    """The chain's wheel on the left side of a section, 0 = its middle at the section's side; the cable's groove beside it."""
    r, n = v.r, 32 if m.close else 14
    if m.light:
        m.add(revolve("CHAIN WHEEL", "blackpaint", [(0, .030), (r, .030), (r, .004), (0, .004)], 8, "z").moved(OUTR))
        return
    m.add(rbox("WHEEL BRACKET", "zinc", (.052, .004, .10), (0, .002, .006), .001, 1), revolve("CHAIN WHEEL", "blackpaint", [(0, .034), (.010, .034), (.012, .029), (r * .62, .029), (r * .70, .033), (r + .003, .033), (r - .006, .0318), (r - .006, .0202), (r + .002, .0190), (r - .004, .017), (r - .004, .006), (r + .003, .005), (0, .005)], n, "z").moved(OUTR),
          tube("CHAIN PIN", "zinc", [(0, 0, 0), (0, .037, 0)], .007, 12 if m.close else 8))
    # its cap, on the section that carries it: a dark hood over the wheel, 42 high, with a slot to look at the chain through
    z0, z1, a, y1 = r - .010, r + .032, .0465, .0400
    ring = [(-a, z0), (a, z0), (a, z1 - .012), (a - .012, z1), (-a + .012, z1), (-a, z1 - .012)]
    shell = [(-a, z0), (-a, z1 - .012), (-a + .012, z1), (a - .012, z1), (a, z1 - .012), (a, z0), (a - .003, z0), (a - .003, z1 - .0135), (a - .0135, z1 - .003), (-a + .0135, z1 - .003), (-a + .003, z1 - .0135), (-a + .003, z0)]
    m.add(slab("WHEEL CAP", "black", shell[::-1], SIDE, .0005, y1, 0), slab("WHEEL CAP", "black", ring, SIDE, y1 - .0005, y1 + .0025, .001, holes=[rounded([(-.0375, z0 + .009), (.0375, z0 + .009), (.0375, z0 + .031), (-.0375, z0 + .031)], .010, 4)]),
          *(rbox("CAP TAB", "black", (.016, .0025, .018), (q * (a + .007), .0015, z0 + .012), .0005, 0) for q in (1, -1)), few([bolt((q * (a + .008), .0028, z0 + .012), (0, 1, 0), .005, washer=False) for q in (1, -1)]))
    m.add(few(rbox("WHEEL SPOKE", GREY, (.004, .002, r * 1.15), (0, .0296, 0), 0, 0).moved(R) for R in (turned(45), turned(-45))))


def turned(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


@drawn("arm", limits=(700, 260, 24))
def anchor(m, v):
    """Where a chain and the cable end on a section's left side, 0 = under the chain at the section's side; ``back`` 1 = the end behind its wheel."""
    d = -.030 if v.back else .008
    m.add(rbox("CHAIN ANCHOR", "zinc", (.050, .004, .050), (d, .002, -.012), .001, 1 if m.near else 0), rbox("CHAIN ANCHOR", "zinc", (.018, .034, .014), (0, .017, -.008), .002, 1 if m.near else 0))
    m.add(few([bolt((0, CHAIN_Y - .120, -.015), (0, 0, -1), .007), bolt((0, CABLE_Y - .120, -.015), (0, 0, -1), .006)]))


@drawn("arm", limits=(1200, 400, 40))
def head(m, v):
    """What the cylinder pushes the second section with, 0 = the rod's pin: a plate over the fixed section, two ears down behind it."""
    a = v.long
    m.add(rbox("CYLINDER BRACKET", "body", (a + .068, .110, .008), ((a + .044) / 2 - .012, 0, .0585), .002, 1 if m.near else 0))
    m.two(rbox("CYLINDER EAR", "body", (.034, .007, .082), (.002, .024, .018), .002, 1 if m.near else 0))
    m.add(few(bolt((a + x, y, .0625), (0, 0, 1), .009) for x in (.012, .042) for y in (-.035, .035)))


# --------------------------------------------------------------------------------------------- the platform
@drawn("arm", limits=(20000, 4400, 320))
def deck(m, v):
    """What rides on the foremost section and the platform on it, 0 = the middle of the platform's front edge at the floor. ``sizes`` = (how far the mast's front is behind it, the carriage's foot)."""
    L, hw, (am, zc, xk, yk, zk) = v.long, v.wide / 2, v.sizes
    xm, x0, top, mid, H = -am, -L, P.HIGH - .012, P.MID, v.high
    near = 1 if m.near else 0
    # the carriage: a profile that runs on the section's front, two posts, plates across, a cover over the middle
    m.add(slab("CARRIAGE", "alu", [(xm + .005, .118), (xm + .048, .118), (xm + .048, -.118), (xm + .005, -.118)][::-1], TOP, zc, zc + H, .002 if m.near else 0))
    m.box(xm + .005, xm + .05, .118, zc, zc + H)
    if m.near:                                                         # it holds itself on the rollers of the last section, three of them a side at any height
        n0 = len(m.parts)
        guides(m, .001, zc + .004, zc + H - .004)
        m.parts[n0:] = [p.moved(t=(xm + .004, 0, 0)) for p in m.parts[n0:]]
    m.two(rbox("CARRIAGE POST", GREY, (.050, .036, 1.62 - .41 - zc), (xm + .073, .096, (1.62 - .41 + zc) / 2), .006, near))
    m.box(xm + .05, xm + .10, .12, zc, 1.21)
    for z in (.02, .46, zc + H - .05):
        m.add(slab("CARRIAGE PLATE", GREY, rounded([(-.235, z - .038), (.235, z - .038), (.235, z + .038), (-.235, z + .038)], .010, 3) if m.near else [(-.235, z - .038), (.235, z - .038), (.235, z + .038), (-.235, z + .038)], FRONT, xm + .098, xm + .106, .0015, holes=[circle(q * .185, z, .012, 14) for q in BOTH] if m.close else []))
        m.two(few(bolt((xm + .106, .096, z + d), (1, 0, 0), .011) for d in (-.020, .020)))
    m.add(rbox("MAST COVER", GREY, (.030, .116, H - .10), (xm + .121, 0, zc + H / 2 + .02), .010, 2 if m.near else 0))
    # the platform: folded sides, ribbed floor, a beam to the carriage at each side
    q = [(hw, -.030), (hw, .142), (hw - .004, .147), (hw - .022, .147), (hw - .022, .1435), (hw - .0055, .1435), (hw - .0045, .140), (hw - .0045, -.0265), (hw - .06, -.0265), (hw - .06, -.030)]
    m.two(slab("PLATFORM SIDE", GREY, q[::-1], FRONT, x0, 0, 0))
    P.tread(m, x0 + .002, -.002, -hw + .005, hw - .005, 0.0, pitch=.045)
    m.two(rbox("PLATFORM BEAM", GREY, (L + .045, .040, .024), (x0 / 2 - .0225, .185, -.014), .003, near))
    m.box(x0, 0, hw, -.03, .147)
    m.add(slab("TOE BOARD", GREY, rounded([(-hw + .004, 0), (hw - .004, 0), (hw - .004, .147), (-hw + .004, .147)], .004, 1), FRONT, x0, x0 + .003, 0))
    # its railing: a bent tube a side, a rail and the uprights behind
    r, y = .0170, hw - .0185
    n0 = len(m.parts)
    loop(m, "RAILING", GREY, [(x0 + .024, y, .03), (x0 + .024, y, top - r), (-.070, y, top - r), (-.070, y, .03)], r, .095)
    m.add(tube("RAILING", GREY, [(x0 + .024, y, mid), (-.070, y, mid)], r * .92, 12 if m.close else 7))
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    for z in (mid + .055, top - .115):
        m.add(tube("RAILING", GREY, [(x0 + .024, -y, z), (x0 + .024, y, z)], r * .85, 12 if m.close else 7))
    # the tray for tools round the mast
    zt, w, s0, a, b = 1.225, min(hw - .040, .33), .170, xm + .200, xm - .108
    o = [(a, -w + .045), (a, w - .045), (a - .045, w), (b, w), (b, s0), (xm + .035, s0), (xm + .035, -s0), (b, -s0), (b, -w), (a - .045, -w)]
    m.add(slab("TOOL TRAY", "body", rounded(o, [.012, .012, .012, .012, .012, .03, .03, .012, .012, .012], 4) if m.near else o, TOP, zt, zt + .005, .0015))
    lip = [(a, -w + .045), (a, w - .045), (a - .045, w), (b, w)]
    for (xa, ya), (xb, yb) in zip([(b, -w), (a - .045, -w), *lip[:1], *lip[1:]], [(a - .045, -w), lip[0], *lip[1:]]):
        t = np.array([xb - xa, yb - ya])
        k = float(np.hypot(*t))
        c, s = t / k
        m.add(rbox("TOOL TRAY", "body", (k, .005, .032), (0, 0, 0), .001, near).moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), ((xa + xb) / 2 - s * .0025, (ya + yb) / 2 + c * .0025, zt + .014)))
    g = [(-.225, zt - .255), (-.165, zt - .275), (.165, zt - .275), (.225, zt - .255), (.225, zt + .001), (-.225, zt + .001)]
    m.add(slab("TOOL TRAY", "body", rounded(g, [.02, .03, .03, .02, .004, .004], 5) if m.near else g, FRONT, xm + .099, xm + .104, .001, holes=[rounded([(-.055, zt - .22), (.055, zt - .22), (.055, zt - .02), (-.055, zt - .02)], .025, 5)] if m.near else []))
    m.box(b, a, w, zt - .27, zt + .03)
    if m.light:
        return
    m.two(few(bolt((xm + .104, .096, z), (1, 0, 0), .012) for z in (zt - .06, zt - .20)))
    m.two(few(bolt((x, hw, z), (0, 1, 0), .012) for x, z in ((-.070, .105), (-.070, .045), (x0 + .024, .105), (x0 + .024, .030), (-.012, -.008))))
    m.add(rbox("PAPER BOX", GREY, (.042, .215, .300), (x0 + .0590, -.205, mid + .20), .010, 2), rbox("PAPER BOX LID", GREY, (.048, .225, .030), (x0 + .0620, -.205, mid + .355), .008, 2))
    P.paper_mark(m, (x0 + .0801, -.205, mid + .20), (1, 0, 0))
    # the harness eye, bolted through the middle plate of the carriage; the way the cable goes from the mast to the end that slides out
    P.anchor(m, (xm + .106, .175, .46), (0, 0, 1), back=.008, up=(1, 0, 0))
    P.hook_mark(m, (xm + .1062, -.175, .46), (1, 0, 0), .045)
    Q.ways_fixed(m, hw - .058 + .022, .120, .026, mat=GREY)
    Q.lock_strip(m, v.ahead, hw - .150)
    m.add(tube("CABLE", "hose", bent([(xk, yk, zk), (xk, yk, -.036), (x0 + .05, yk, -.036), (x0 + .10, yk, -.012), (-.31, yk, -.012), (-.27, yk, -.034), (-.21, -CABLE_IN, -.034), (C.XG, -CABLE_IN, -.030), (C.XG, -CABLE_IN, .003)], .022, 4), .0055, 8 if m.close else 5),
          few(rbox("CABLE CLIP", "plastic", (.018, .017, .014), (x, yk, -.0105), .002, 1) for x in (x0 + .13, x0 + .34)))
    right(m, lambda: C.elbow(m, CABLE_IN))
    signs(m, [(f"FR {v.count}", .085, (-.30, s * hw, .060), (0, s, 0)) for s in BOTH] + [("warn", .055, (-.52, s * hw, .060), (0, s, 0)) for s in BOTH] + [("load", .075, (xm + .1045, .140, zt - .14), (1, 0, 0))])


def right(m, draw):
    """What ``draw`` puts on the left is put on the right instead."""
    n0 = len(m.parts)
    draw()
    m.parts[n0:] = [p.mirrored() for p in m.parts[n0:]]


@drawn("arm", limits=(17000, 3400, 260))
def deck_out(m, v):
    """The front half that slides out with the way in and the controls, 0 = the middle of the platform's front edge at the floor."""
    hw = v.wide / 2
    y, back, zf, top, mid, near = hw - .058, -(v.ahead + C.TAIL), .030, P.HIGH - .034, P.MID, 1 if m.near else 0
    P.tread(m, back, .028, -y - .012, y + .012, zf, pitch=.045)
    Q.sheets(m, y + .022, v.ahead, .024, .120, .006, KEEP, GREY)
    m.two(rbox("PLATFORM SLIDE", GREY, (.036, .010, .096), (.012, y + .017, .072), .002, near))
    r = .0145
    n0 = len(m.parts)
    loop(m, "RAILING", GREY, [(back + .02, y, .02), (back + .02, y, top - .15), (back + .16, y, top - r), (-.02, y, top - r)], r, .07)
    m.add(tube("RAILING", GREY, [(back + .02, y, mid - .045), (-.02, y, mid - .045)], r * .95, 12 if m.close else 7), rbox("GATE POST", GREY, (.050, .024, P.HIGH - .022), (.004, y - .002, P.HIGH / 2 + .017), .003, near))
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    face = [(-hw + .012, -.022), (hw - .012, -.022), (hw - .012, .155), (hw - .070, .155), (hw - .080, .085), (-hw + .080, .085), (-hw + .070, .155), (-hw + .012, .155)]
    m.add(slab("FRONT TOE PLATE", GREY, rounded(face, [.012, .012, .015, .015, .03, .03, .015, .015], 5) if m.near else face, FRONT, .028, .034, .0015))
    m.box(-.02, .034, hw - .012, -.022, .155)
    rails_far(m, back, 0, hw - .05)
    # the way in: two bars that lift together, a gas spring, a knob
    for z in (top - .045, mid):
        m.add(rbox("GATE", GREY, (.010, 2 * y + .040, .042), (.036, 0, z), .002, near))
    m.add(rbox("GATE", GREY, (.006, .034, top - mid + .010), (.044, -y + .055, (top + mid) / 2 - .022), .002, near))
    # the sheet on the left, the controls on their shelf before it
    ys = y - r - .004
    o = [(-.050, .55), (back + .10, .55), (back + .10, .84), (back + .14, .88), (back + .17, .90), (back + .17, top - .010), (-.34, top - .010), (-.31, top - .035), (-.050, top - .035)]
    m.add(slab("CONTROL SHEET", GREY, rounded(o, [.012, .02, .02, .02, .03, .012, .01, .01, .012], 4) if m.near else o, SIDE, ys - .003, ys + .001, .001))
    if m.light:
        m.add(rbox("CONTROL BOX", "plastic", (.21, .13, .13), (-.20, ys - .085, .86), 0, 0))
        return
    m.add(few([tube("GAS SPRING", "blackpaint", [(.010, y - .022, top - .07), (.010, y - .022, top - .28)], .0095, 14), tube("GAS SPRING ROD", "chrome", [(.010, y - .022, top - .275), (.010, y - .022, mid + .04)], .004, 8), rbox("GAS SPRING EAR", "zinc", (.010, .020, .016), (.010, y - .016, top - .068), .002, 1), rbox("GAS SPRING EAR", "zinc", (.030, .020, .016), (.020, y - .016, mid + .035), .002, 1)]))
    m.add(revolve("KNOB", "black", [(0, .034), (.020, .034), (.025, .029), (.025, .016), (.010, .012), (.008, 0), (0, 0)], 20, "z").moved([[0, 0, 1], [1, 0, 0], [0, 1, 0]], (.029, -y, .80)))
    m.two(few(bolt((.034, hw - .030, z), (1, 0, 0), .010) for z in (.02, .125)), few(bolt((.029, y, z), (1, 0, 0), .010) for z in (top - .10, mid - .045)))
    m.add(rbox("CONTROL SHELF", GREY, (.250, .155, .005), (-.205, ys - .080, .7925), .001, 1), rbox("CONTROL SHELF", GREY, (.250, .005, .050), (-.205, ys - .0055, .770), .001, 1))
    P.control_box(m, (-.205, ys - .085, .795), 90.0, .215, .130, .095, 1, guard="", feet=False, pendant=True)
    m.add(tube("CABLE", "hose", bent([(-.30, ys - .06, .82), (-.36, ys - .03, .80), (-.375, ys - .02, .62), (-.375, ys - .012, .14), (-.375, ys - .035, zf + .06), (-.375, ys - .035, zf + .010)], .030, 4), .0055, 8 if m.close else 5), few(rbox("CABLE CLIP", "plastic", (.020, .018, .014), (-.375, ys - .010, z), .002, 1) for z in (.26, .46)))
    right(m, lambda: C.tray_under(m, CABLE_IN, v.ahead, zf, sheet=.004, to=(-.375, -(ys - .035))))
    Q.lock(m, v.ahead, hw - .150, zf, GREY)
    m.add(few(bolt((x, ys - .003, z), (0, -1, 0), .008) for x, z in ((-.07, .62), (-.07, 1.0), (back + .13, .62), (-.45, .62))))
    signs(m, [("load", .080, (-.47, ys - .0032, .80), (0, -1, 0)), ("round", .055, (-.13, ys - .0032, .98), (0, -1, 0)), ("warn", .042, (.0342, .0, .030), (1, 0, 0))])
    badge(m, (.0342, -.14, .030), (1, 0, 0), .040)


# --------------------------------------------------------------------------------------------- the driving base
@drawn("body", limits=BODY_MOST)
def base(m, v):
    g, wb, n = geo(v), v.wheelbase, dict(v.n)
    x1, x0, hw, xm = v.nose, v.rear, v.width / 2 - .030, geo(v).xm
    zt, r, zw, near = n["rim"], v.tyre_r, v.tyre_r * .985, 1 if m.near else 0
    a, b = -r - .045, -wb + r + .030                                   # the tub between the wheels
    arch = [(-wb + (r + .030) * math.cos(t), zw + (r + .030) * math.sin(t)) for t in np.linspace(math.radians(24), math.radians(90), 9 if m.near else 4)]
    side = [(x1, .326), (x1, zt), (x0, zt), (x0, zw + r + .030), *arch[::-1], (b, .135), (b, .112), (a, .112), (a, .326)]                    # (in front high enough for the yokes and what turns them)
    s_ = rounded(side, [.004, .004, .004, .01, *[0] * len(arch), .01, .012, .012, .020], 6) if m.near else side
    m.two(slab("BASE SIDE", "body", s_, SIDE, hw - .008, hw, .002))
    m.add(rbox("BASE TOP", "body", (x1 - x0, 2 * hw - .012, .008), ((x0 + x1) / 2, 0, zt - .0045), .001, near))
    ht = hw - .094                                                     # beside the tub, behind its sides: the room the plates' rods go up in
    m.add(rbox("BASE TUB", "body", (a - b + .004, 2 * ht, zt - .118), ((a + b) / 2, 0, (zt + .110) / 2), .006, near), *(rbox("BASE TUB END", "body", (.004, 2 * hw - .012, zt - .122), (x, 0, (zt + .114) / 2), 0, 0) for x in (a - .002, b + .002)))
    m.box(x0, x1, hw, .292, zt)
    m.box(b, a, hw, .112, zt)
    face = [(-hw, zt - .001), (-hw, .292), (-hw + .020, .270), (-.205, .270), (-.185, .235), (-.125, .235), (-.100, .200), (-.100, .092), (-.080, .072), (.080, .072), (.100, .092), (.100, .200), (.125, .235), (.185, .235), (.205, .270), (hw - .020, .270), (hw, .292), (hw, zt - .001)]
    m.add(slab("BASE FRONT", "body", rounded(face, [.003, .01, .01, .02, .02, .02, .02, .015, .01, .01, .015, .02, .02, .02, .02, .01, .01, .003], 3) if m.near else face, FRONT, x1 - .009, x1, .002,
                   holes=[rounded([(-.048, .100), (.048, .100), (.048, .135), (-.048, .135)], .017, 5), circle(-.066, .118, .010, 16), circle(.066, .118, .010, 16)] if m.near else []))
    m.add(rbox("BASE FRAME", "blackpaint", (x1 - a, .150, .070), ((x1 + a) / 2 - .004, 0, .190), .004, near), rbox("BASE FRAME", "blackpaint", (.030, .150, .130), (x1 - .026, 0, .285), .004, near))
    # the rear axle: two motors in a box, a plate behind them
    yi = v.width / 2 - v.tyre_w - .012
    m.add(rbox("AXLE BOX", "body", (.150, 2 * yi - .11, .180), (-wb, 0, .205), .008, near), rbox("BASE REAR", "body", (.008, 2 * hw - .012, .190), (x0 + .005, 0, zt - .100), .002, near))
    m.two(slab("AXLE CHEEK", "body", rounded([(-wb - .10, zt - .0084), (-wb + .10, zt - .0084), (-wb + .075, zw - .055), (-wb - .075, zw - .055)], [.004, .004, .04, .04], 4), SIDE, yi - .060, yi - .046, .002), tube("AXLE", "forged", [(-wb, yi - .050, zw), (-wb, yi + .012 + v.tyre_w * .6, zw)], .030, 20 if m.close else 8),
          few(revolve("MOTOR", "greypaint", [(0, .030), (.045, .030), (.056, .022), (.056, 0), (0, 0)], 28, "z").moved(OUTR, (-wb, yi - .047, zw))))
    m.two(tube("YOKE BUSH", "body", [(0, v.width / 2 - v.tyre_w / 2, .3190), (0, v.width / 2 - v.tyre_w / 2, zt - .006)], .041, 20 if m.close else 8))
    for q in BOTH:                                                     # what the rods of the pothole plates slide along, on the tub's side
        gx, c, w = -(wb / 2 + .02) + q * .38 * (wb - 2 * r - .22), hw - .0600, .0058                          # (the rod at (gx, c), half as wide as its slot)
        m.two(slab("POTHOLE GUIDE", "zinc", [(gx - .014, ht + .0002), (gx + .014, ht + .0002), (gx + .014, c + .008), (gx + w, c + .008), (gx + w, c - w), (gx - w, c - w), (gx - w, c + .008), (gx - .014, c + .008)], TOP, z - .008, z + .008, 0) for z in (.160, .200))
    cover(m, v, g, x0, hw, xm)
    if m.light:
        return
    m.two(few(bolt((x, hw, .339 if x > 0 else .318), (0, 1, 0), .010) for x in (x1 - .03, x0 + .05)))
    m.two(slab("TIE-DOWN EYE", "zinc", rounded([(b + .05, .140), (b + .13, .140), (b + .13, .200), (b + .05, .200)], .012, 4), SIDE, hw - .002, hw + .004, .001, holes=[circle(b + .09, .170, .016, 18)]))
    m.two(few(D.vents(((a + b) / 2 + .10, hw + .0005, .250), (0, 1, 0), (1, 0, 0), .20, .080, 5, "black")))
    m.add(revolve("PLUG", "plastic", [(0, .020), (.026, .020), (.030, .014), (.030, 0), (0, 0)], 22, "z").moved([[0, 0, -1], [0, 1, 0], [1, 0, 0]], (x0 + .001, -.24, .27)))
    signs(m, [("hook", .045, (b + .19, s * hw, .175), (0, s, 0)) for s in BOTH] + [("arrow", .050, (a - .08, s * hw, .175), (0, s, 0)) for s in BOTH] + [("warn", .050, (x1, .27, .318), (1, 0, 0))])
    badge(m, (x1, -.27, .3155), (1, 0, 0), .045)


def cover(m, v, g, x0, hw, xm):
    """The batteries' and the pump's cover round the mast's foot: two lobes and a back, a belt where its upper half lifts off."""
    a, c, s0, mat = xm - .040, x0 - .012, .172, "greypaint"
    z0, zb, z1 = dict(v.n)["rim"], .555, 1.225
    m.box(c, a, (hw - s0) / 2, z0, z1, (hw + s0) / 2)
    m.box(c, a, (hw - s0) / 2, z0, z1, -(hw + s0) / 2)
    if m.light:
        m.two(rbox("COVER", mat, (a - c, hw - s0, z1 - z0), ((a + c) / 2, (hw + s0) / 2, (z0 + z1) / 2), 0, 0))
        return

    def outline(d):
        q = K.soft([(a - d, hw - d), (c + d, hw - d), (c + d, -hw + d), (a - d, -hw + d)], [.012, .085, .085, .012], 5.0 if m.close else 14.0)
        k = [(a - d, -s0), (c + .024, -s0), (c + .024, s0), (a - d, s0)]
        return [*map(tuple, q), *k]
    m.add(slab("COVER", mat, outline(.0), TOP, zb + .004, z1, .022, seg=5 if m.close else 2, both=False), slab("COVER", mat, outline(.010), TOP, z0, zb - .035, .003), slab("COVER BELT", mat, outline(.005), TOP, zb - .036, zb + .005, 0))
    back = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]
    m.add(revolve("KNOB", "black", [(0, .030), (.016, .030), (.020, .026), (.020, .014), (.008, .010), (.006, 0), (0, 0)], 18 if m.close else 9, "z").moved(back, (c, y, z)) for y in (-.235, .235) for z in (1.10,))
    m.add(revolve("KNOB", "black", [(0, .030), (.016, .030), (.020, .026), (.020, .014), (.008, .010), (.006, 0), (0, 0)], 18 if m.close else 9, "z").moved(back, (c + .010, y, .43)) for y in (-.235, .235))
    P.service_panel(m, (c - .0002, 0.0, 1.03), (-1, 0, 0), .26, .17)
    m.two(few(D.vents(((a + c) / 2 - .01, hw + .0004, .78), (0, 1, 0), (1, 0, 0), .17, .26, 8, "black")), few(bolt((a - .022, hw, z), (0, 1, 0), .009, washer=False) for z in (.62, .80, 1.00, 1.14)))
    m.add(revolve("STOP BUTTON", "gasred", [(0, .034), (.016, .034), (.021, .029), (.021, .022), (.012, .018), (.012, 0), (0, 0)], 22 if m.close else 10, "z").moved(t=(xm - .16, .27, z1 - .001)), revolve("STOP RING", "signal", [(.012, .004), (.034, .004), (.034, 0), (.012, 0)], 24 if m.close else 10, "z").moved(t=(xm - .16, .27, z1 - .001)))
    # the lamps that flash as it moves, on their brackets
    m.two(slab("LAMP BRACKET", mat, rounded([(xm - .30, z1 - .002), (xm - .24, z1 - .002), (xm - .22, z1 + .075), (xm - .32, z1 + .075)], .006, 3), SIDE, .230, .234, .001), rbox("LAMP BRACKET", mat, (.100, .080, .004), (xm - .27, .262, z1 + .075), .001, 1), rbox("LAMP BRACKET", mat, (.060, .060, .004), (xm - .27, .262, z1 + .001), .001, 1),
          revolve("LAMP", "signal", [(0, .034), (.014, .033), (.023, .024), (.025, .010), (.025, 0), (0, 0)], 24 if m.close else 10, "z").moved(t=(xm - .27, .262, z1 + .077)))
    signs(m, [("warn", .060, (c - .0003, .27, .92), (-1, 0, 0)), ("load", .065, (c - .0003, -.27, .92), (-1, 0, 0))] + [("round", .050, (xm - .09, s * hw, 1.09), (0, s, 0)) for s in BOTH])


@drawn("arm", limits=(1400, 500, 60))
def guard(m, v):
    """The plates under the tub that come down between the wheels before the platform goes up, 0 = the road under the front wheels."""
    L, x, y, z = v.long, -v.back, v.wide, v.up
    o = [(x - L / 2, z + .046), (x - L / 2 + .020, z), (x + L / 2 - .020, z), (x + L / 2, z + .046)]
    m.two(slab("POTHOLE PLATE", "body", rounded(o, .006, 3), SIDE, y - .030, y - .024, .001), rbox("POTHOLE PLATE", "body", (L - .01, .060, .005), (x, y - .054, z + .0435), .001, 1), few(slab("POTHOLE EDGE", "signal", [(x - L / 2 + .05, z + .004), (x + L / 2 - .05, z + .004), (x + L / 2 - .05, z + .014), (x - L / 2 + .05, z + .014)], SIDE, y - .0242, y - .0235, 0)))
    m.two(tube("POTHOLE ROD", "zinc", [(x + q * L * .38, y - .054, z + .044), (x + q * L * .38, y - .054, z + .150)], .0055, 8) for q in BOTH)


STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": .8, "deck": 1.0}}
MODULES = (Arm("mast_lift", "Mast with a platform", None, asks=("arm", "face", "arm_wide", "width", "wheelbase", "rear", "nose", "under", "tyre_r", "tyre_w", "swing", "n", "look"), work=work, rig=rig, moves=(Move("lift", "Platform up", 0.0, 7.0, "m", .05), DECK), head="deck", high=high, gives=("lifts_people",), stands=STANDS, fields=FIELDS, version=2),
           Body("mast_lift_base", "Driving base", base, budget=BODY_MOST, asks=BODY), Run("mast_lift_run", "Four small solid wheels", None, asks=runs.ROWS, wheels=runs.four, steers=("front",), angle={"front": 76.0}, wheel="scissor_wheel", beam=False),
           Shape("mast_section", "Mast section", section, version=2, budget=(4200, 1100, 60), asks=("high", "part", "count")), Shape("mast_sheave", "Chain's wheel", sheave, version=2, budget=(2600, 800, 40), asks=("r",)), Shape("mast_anchor", "Chain's end", anchor, budget=(700, 260, 24), asks=("back",)), Shape("mast_head", "Cylinder's bracket", head, budget=(1200, 400, 40), asks=("long",)),
           Shape("mast_deck", "Platform", deck, version=2, budget=(20000, 4400, 320), asks=("long", "wide", "high", "sizes", "count", "ahead")), Shape("mast_deck_out", "Platform's end", deck_out, version=2, budget=(17000, 3400, 260), asks=("wide", "ahead")), Shape("mast_guard", "Pothole plates", guard, budget=(1400, 500, 60), asks=("long", "back", "wide", "up")))
