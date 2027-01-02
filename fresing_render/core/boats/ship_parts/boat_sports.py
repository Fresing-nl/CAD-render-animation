"""What one person sails, paddles or rides (task 0892f): a sailing dinghy, a kayak, a canoe, a paddle board, a jet craft. Sizes: ``tasks/0892/REF-boats.md`` (f)."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, close, cyl, light
from ..model import Move
from ...vehicles import kit
from ...vehicles.kit import part, tube
from . import _craft as C
from ._craft import Draft, pick
from .boat_open_boats import gunwale, inner, oar, sheet, sit

E = np.array
m3 = kit.m3
SOMEONE = pick("people", "Someone on board", (("yes", "Yes"), ("none", "Nobody", .5)))


def lofted(L, name, mat, node="body", angle=40, n=None):
    """A closed body from its long lines [(x, y, z)], painted one look."""
    return C.plain(K.shell(L, n or by(30, 18, 8)), name, mat, angle, node)


# --------------------------------------------------------------------------------------------- the sailing dinghy
DINGHY_L = (
    ((0, 0, .33), (2, 0, .32), (3.4, 0, .37), (4.2, 0, .43)),
    ((0, .56, .33), (.9, .69, .31), (2.0, .72, .31), (3.0, .56, .345), (3.7, .28, .39), (4.1, .07, .42), (4.2, 0, .43)),
    ((0, .53, .14), (.9, .66, .11), (2.0, .68, .10), (3.0, .49, .13), (3.7, .20, .17), (4.05, .03, .20), (4.12, 0, .21)),
    ((0, .46, .02), (.9, .58, -.02), (2.0, .59, -.035), (3.0, .39, -.01), (3.7, .13, .03), (3.98, .01, .06), (4.05, 0, .07)),
    ((0, .24, -.05), (.9, .32, -.10), (2.0, .32, -.115), (3.0, .19, -.09), (3.7, .05, -.03), (3.92, 0, .0)),
    ((0, 0, -.07), (.9, 0, -.12), (2.0, 0, -.14), (3.0, 0, -.115), (3.7, 0, -.05), (3.90, 0, -.01)),
)
DINGHY = Draft((4.2, 1.46, .46, .14), DINGHY_L, (1.2, 2.4), (1.0, 1.2), .085, None, None, stand=.05)


def dinghy(v, b, parts, moves, lamps):
    X = b.X
    cock = H.prism(kit.rounded([(X(.34), -.34), (X(2.35), -.36), (X(2.55), -.20), (X(2.55), .20), (X(2.35), .36), (X(.34), .34)], .07, by(5, 3, 1)), .04, 9)
    got, V, T, tree = C.hull_parts(b, [(cock, "gel_house", "gel_house")], hull="gel_house", deck="gel_house", z=.24, angle=32)
    parts += got
    parts += F.both([C.carry("GUNWALE", "gel_band", b.rim(.0, 4.18, by(40, 24, 9)), [(-.02, -.030), (.022, -.030), (.022, .006), (-.02, .006)])])
    if not light():
        parts += [box("NON-SLIP", "grit", (1.6, .20, .004), (X(1.35), s * .50, .318), 0) for s in (1, -1)] + [box("HIKING STRAP", "black", (1.7, .05, .008), (X(1.4), 0, .105), 0)]
    # mast, boom, sail
    x, foot = X(3.02), .34
    top = E([x - .10, 0, 5.75])
    set_ = v.sails == "set"
    n = by(12, 8, 5)
    parts += [tube("MAST", "alu", [(x, 0, foot - .02), (x - .02, 0, 2.6), top], [.031, .029, .016], n, "rig")]
    moves["rig"] = Move((x, 0, foot), (0, 0, 1), "turn", -100, 100, title="Mast and boom")
    a = math.radians(24 if set_ else 0)
    g = E([x - .05, 0, .92])
    u = E([-math.cos(a), -math.sin(a), .045])
    end = g + u * 2.60
    parts += [tube("BOOM", "alu", [g, end], .024, n, "rig"), tube("VANG", "rope", [(x - .03, 0, .45), g + u * .62], .007, by(6, 5, 3), "rig")]
    if set_:
        got, A = C.sail("SAIL", g + E([.02, 0, .10]), end - u * .10 + [0, 0, .06], top - [0, 0, .06], .10, .30, None, node="rig", side=-1, twist=.12)
        parts += got
        if not light():
            for t in (.30, .52, .74):
                parts.append(tube("BATTEN", "louvre", [C.on_sail(A, q, t) + [0, .006, 0] for q in np.linspace(.62, .99, 5)], .006, 4, "rig", flat=.4))
            q = C.on_sail(A, .45, .42)
    else:
        parts += [C.bundle("SAIL", "sail", [g + u * t + E([0, 0, .065]) for t in np.linspace(.05, 2.5, 7)], [.05, .07, .075, .07, .065, .06, .045], "rig", 2, 5, .30)]
    parts += [tube("MAIN SHEET", "rope", F._soft([end - u * .12 - [0, 0, .02], (X(.12), -.10 if set_ else 0, .36)], .05), .006, by(6, 5, 3))]
    if not light():
        parts += [tube("MAIN SHEET", "rope", F._soft([g + u * 1.35 - [0, 0, .03], (X(1.55), 0, .16), (X(1.35), .18, .12), (X(1.0), -.05, .06), (X(.8), .15, .06)], .12), .006, 6), box("SHEET BLOCK", "black", (.05, .03, .07), (X(1.55), 0, .10), .01)]
    # centre board, rudder, tiller
    P = C.foil(.34, .09, by(12, 8, 5)) + [X(2.42), 0]
    parts += [C.plain(H.prism(P, -.86, .12), "CENTRE BOARD", "varnish", 40)]
    P = C.foil(.24, .09, by(12, 8, 5))
    rud = m3.CrossSection([P]).extrude(1.0).translate([X(0) - .05, 0, -.62])
    parts += [C.plain(rud, "RUDDER", "varnish", 40, "rudder"), tube("TILLER", "varnish", [(X(-.12), 0, .37), (X(.78), .06, .43)], .014, by(8, 6, 4), "rudder"), box("RUDDER HEAD", "alu", (.16, .05, .16), (X(-.10), 0, .32), .01, "rudder")]
    moves["rudder"] = Move((X(-.05), 0, .2), (0, 0, 1), "turn", -40, 40, title="Rudder")
    if v.people == "yes" and not light():                                                             # on the weather side, feet under the strap
        L_, R_ = sit(b, parts, X(1.05), b.Y(.54), .325, -90, C.SAILING, 1.74, 2)
        parts.append(tube("TILLER EXTENSION", "alu", [(X(.78), .06, .44), R_ if R_[0] < L_[0] else L_], .010, 7, "rudder"))
        q = L_ if R_[0] < L_[0] else R_
        parts.append(tube("MAIN SHEET", "rope", F._soft([(X(1.25), .02, .10), q, q + E([-.06, .10, -.22]), (X(1.0), .16, .07)], .06), .006, 6))      # the sheet in the other hand
    C.marks(b, v, parts, tree, (3.1, .22), None, .085, mat="funnel")
    return V, T


# --------------------------------------------------------------------------------------------- the kayak
KAYAK_L = (
    ((0, 0, .27), (.8, 0, .235), (1.6, 0, .25), (2.6, 0, .27), (3.4, 0, .25), (4.3, 0, .32)),
    ((0, 0, .265), (.25, .035, .245), (.9, .15, .20), (1.6, .255, .19), (2.3, .29, .19), (2.9, .24, .195), (3.6, .12, .22), (4.1, .025, .28), (4.3, 0, .315)),
    ((.02, 0, .20), (.28, .030, .17), (.9, .145, .11), (1.6, .25, .09), (2.3, .285, .085), (2.9, .235, .095), (3.6, .11, .13), (4.05, .018, .20), (4.24, 0, .24)),
    ((.08, 0, .06), (.35, .020, .03), (.9, .105, -.02), (1.6, .20, -.045), (2.3, .235, -.05), (2.9, .185, -.04), (3.6, .07, .0), (3.95, .010, .07), (4.10, 0, .11)),
    ((.14, 0, .0), (.40, .008, -.03), (.9, .05, -.08), (1.6, .10, -.105), (2.3, .12, -.11), (2.9, .09, -.10), (3.55, .025, -.055), (3.85, .003, .0), (4.0, 0, .04)),
    ((.16, 0, -.02), (.42, 0, -.05), (.9, 0, -.095), (1.6, 0, -.115), (2.3, 0, -.12), (2.9, 0, -.11), (3.55, 0, -.065), (3.85, 0, -.01), (3.98, 0, .02)),
)
KAYAK = Draft((4.3, .60, .31, .12), KAYAK_L, (1.7, 2.6), (2.0, 2.2), .026, None, None, stand=.02)


def oval(x, a, c, n=None, fat=2.3):
    t = np.linspace(0, C.TAU, n or by(34, 20, 10), endpoint=False)
    return E([(x + a * math.copysign(abs(math.cos(q)) ** (2 / fat), math.cos(q)), c * math.copysign(abs(math.sin(q)) ** (2 / fat), math.sin(q))) for q in t])


def paddle(parts, a, c, one, node="body", mat="varnish", r=.0145, blade=(.46, .17)):
    """A paddle through two hands: ``a`` = the upper one, ``c`` = the lower one; ``one`` = a single blade (its grip in the upper hand), else a blade at either end."""
    # Light omits the paddler. Keep the joint at the hand for keys and
    # attachments, but do not leave a paddle floating above an empty boat.
    if light():
        return
    a, c = E(a, float), E(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    if one:
        parts += oar(a - d * .02, c, one, node, mat, *blade) + [cyl("PADDLE GRIP", mat, a + np.cross(d, [0, 0, 1.0]) * .05, a - np.cross(d, [0, 0, 1.0]) * .05, .016, 8, node)]
        return
    m = (a + c) / 2
    for s in (1, -1):
        parts += oar(m, m + d * s, 1.09, node, mat, *blade)


def kayak(v, b, parts, moves, lamps):
    X = b.X
    x = X(1.95)
    hole = H.prism(oval(x, .40, .215), .0, 9)
    got, V, T, tree = C.hull_parts(b, [(hole, "dark", "dark")], hull="gel", deck="gel", z=9, angle=26)
    parts += got
    if not light():
        P = [(px, py, b.deck(b.f(px), py) + .018) for px, py in oval(x, .405, .22)]
        parts += [tube("COAMING", "black", P, .013, 7, closed=True), box("SEAT", "seat", (.34, .32, .04), (x - .16, 0, .035), .015), box("SEAT BACK", "seat", (.04, .30, .15), (x - .35, 0, .15), .015)]
        for f in (.62, 3.30):                                                                         # hatches, elastic lines, handles, deck line
            parts.append(kit.revolve("HATCH", "black", [(.001, .0), (.10, .0), (.105, .012), (.08, .024), (.001, .026)], 22, "z", 40).moved(t=(X(f), 0, b.deck(f) - .004)))
        for f0, f1 in ((2.62, 3.0), (.95, 1.35)):
            for s in (1, -1):
                parts.append(tube("ELASTIC", "black", [(X(f0), s * .13, b.deck(f0, .13) + .006), (X((f0 + f1) / 2), 0, b.deck((f0 + f1) / 2) + .010), (X(f1), -s * .13, b.deck(f1, .13) + .006)], .004, 5))
        for f in (.12, 4.20):
            q = E([X(f), 0, b.deck(f) + .0])
            parts.append(tube("HANDLE", "black", F._soft([q + [-.05, 0, 0], q + [-.05, 0, .035], q + [.05, 0, .035], q + [.05, 0, 0]], .02), .007, 6))
        parts += F.both([tube("DECK LINE", "rope_new", [(X(f), b.on(1, f)[0] - .018, b.on(1, f)[1] + .012) for f in np.linspace(.4, 1.45, 8)], .003, 4), tube("DECK LINE", "rope_new", [(X(f), b.on(1, f)[0] - .018, b.on(1, f)[1] + .012) for f in np.linspace(2.45, 3.95, 10)], .003, 4)])
    parts += F.both([C.carry("SEAM", "white", b.rim(.06, 4.26, by(36, 20, 8), 1, -.002, -.006), [(-.004, -.008), (.004, -.008), (.004, .008), (-.004, .008)])])
    if v.people == "yes":
        L_, R_ = sit(b, parts, x - .16, 0, .055, 0, C.PADDLING, 1.76, 2, above=.27)
        paddle(parts, L_, R_, 0, "paddle", "orange")
        moves["paddle"] = Move(tuple((L_ + R_) / 2), (1, 0, 0), "turn", -70, 70, title="Paddle")
        if not light():                                                                          # the spray skirt closes the hole round the waist
            rim, w = oval(x, .40, .215), oval(x - .17, .17, .15)
            parts += C.arch("SPRAY SKIRT", "black", [[(px, py, b.deck(b.f(px), py) + .026) for px, py in np.concatenate([rim, rim[:1]])], [(px, py, .33) for px, py in np.concatenate([w, w[:1]])], [(px, py, .44) for px, py in np.concatenate([w, w[:1]])]], .005, angle=60)
    else:
        z = b.deck(2.3) + .055
        parts += oar((X(2.2), -.02, z), (X(3.0), .0, z + .0), 1.09, "body", "orange", .46, .17) + oar((X(2.2), -.02, z), (X(1.4), -.04, z), 1.09, "body", "orange", .46, .17)
    C.marks(b, v, parts, tree, (3.0, .115), None, .045)
    return V, T


# --------------------------------------------------------------------------------------------- the canoe
CANOE_L = (
    ((0, 0, .55), (.5, 0, .35), (1.4, 0, .24), (2.45, 0, .215), (3.5, 0, .24), (4.4, 0, .35), (4.9, 0, .55)),
    ((0, 0, .55), (.18, .06, .46), (.5, .15, .37), (1.4, .36, .275), (2.45, .44, .25), (3.5, .36, .275), (4.4, .15, .37), (4.72, .06, .46), (4.9, 0, .55)),
    ((-.02, 0, .34), (.18, .050, .27), (.5, .135, .20), (1.4, .355, .13), (2.45, .45, .11), (3.5, .355, .13), (4.4, .135, .20), (4.72, .050, .27), (4.92, 0, .34)),
    ((.05, 0, .10), (.22, .035, .06), (.5, .105, .02), (1.4, .32, -.02), (2.45, .41, -.035), (3.5, .32, -.02), (4.4, .105, .02), (4.68, .035, .06), (4.85, 0, .10)),
    ((.16, 0, -.03), (.30, .012, -.05), (.55, .05, -.075), (1.4, .18, -.10), (2.45, .24, -.105), (3.5, .18, -.10), (4.35, .05, -.075), (4.60, .012, -.05), (4.74, 0, -.03)),
    ((.18, 0, -.045), (.32, 0, -.065), (.55, 0, -.09), (1.4, 0, -.115), (2.45, 0, -.12), (3.5, 0, -.115), (4.35, 0, -.09), (4.58, 0, -.065), (4.72, 0, -.045)),
)
CANOE = Draft((4.9, .90, .37, .12), CANOE_L, (1.8, 3.1), (2.3, 2.5), .034, None, None, stand=.035)


def canoe(v, b, parts, moves, lamps):
    X = b.X
    got, V, T, tree = C.hull_parts(b, [(C.well(b, .012, .03, .34, 4.56), "plank", "plank")], hull="gel", deck="varnish", z=.33, angle=24)
    parts += got + gunwale(b, .10, .032, .022, "varnish", .014, end=4.80)
    if not light():
        for f in np.linspace(.6, 4.3, by(20, 10, 0)):                                                     # ribs of cedar
            q = [(X(f), s * inner(b, f, .016, z), z) for s, zs in ((1, (.24, .15, .06, .038)), (-1, (.038, .06, .15, .24))) for z in zs]
            parts.append(tube("RIB", "varnish", q, .012, 5, flat=.45))
        for f in (.95, 3.36):                                                                             # seats of woven cane in their frames
            parts += sheet(b, "CANOE SEAT", "varnish", f - .13, f + .13, .20, .016, (3, 3, 2), None, .020) + [box("CANE", "cushion", (.18, .30, .006), (X(f), 0, .223), 0)]
        parts += sheet(b, "YOKE", "varnish", 2.41, 2.49, .235, .014, (3, 3, 2), None, .022)
    if v.people == "yes":
        for f, look, high, node, title in ((.95, 3, 1.80, "paddle_aft", "Paddle, aft"), (3.36, 4, 1.68, "paddle_fore", "Paddle, ahead")):
            L_, R_ = sit(b, parts, X(f), 0, .22, 0, C.PADDLE_ONE, high, look)
            paddle(parts, L_, R_, 1.45, node)
            moves[node] = Move(tuple(R_), (0, 1, 0), "turn", -40, 40, title=title)
        if not light():
            parts += [box("PACK", "canvas", (.46, .34, .30), (X(2.12), .04, .19), .07, seg=3), box("PACK", "red", (.40, .30, .26), (X(2.72), -.04, .17), .07, seg=3)]
    elif not light():
        parts += oar((X(1.4), -.10, .28), (X(2.6), -.06, .28), 1.45, "body", "varnish", .48, .17) + oar((X(1.5), .13, .275), (X(2.7), .10, .275), 1.45, "body", "varnish", .48, .17)
    if not light():
        C.marks(b, v, parts, tree, (3.75, .175), None, .068)
    return V, T


# --------------------------------------------------------------------------------------------- the paddle board
BOARD_L = (
    ((0, 0, .055), (1.5, 0, .055), (2.6, 0, .075), (3.2, 0, .205)),
    ((0, .16, .053), (.25, .27, .052), (.9, .37, .05), (1.7, .40, .05), (2.4, .345, .065), (2.9, .19, .125), (3.12, .07, .178), (3.2, 0, .20)),
    ((-.01, .165, .012), (.25, .285, .010), (.9, .385, .008), (1.7, .415, .008), (2.4, .355, .024), (2.9, .195, .082), (3.12, .07, .14), (3.21, 0, .165)),
    ((-.01, .155, -.020), (.25, .275, -.022), (.9, .375, -.024), (1.7, .405, -.024), (2.4, .34, -.010), (2.9, .18, .046), (3.10, .06, .105), (3.19, 0, .130)),
    ((.0, .13, -.045), (.25, .25, -.048), (.9, .35, -.05), (1.7, .38, -.05), (2.4, .31, -.036), (2.9, .15, .018), (3.08, .04, .078), (3.16, 0, .102)),
    ((.0, 0, -.045), (.25, 0, -.048), (.9, 0, -.05), (1.7, 0, -.05), (2.4, 0, -.036), (2.9, 0, .018), (3.08, 0, .078), (3.15, 0, .100)),
)
BOARD = Draft((3.2, .82, .10, .05), BOARD_L, (1.2, 2.0), (1.4, 1.6), .012, None, None)


def board(v, b, parts, moves, lamps):
    X = b.X
    got, V, T, tree = C.hull_parts(b, (), hull="board", deck="white", z=.02, angle=24)
    parts += got
    P = [(X(q), b.on(1, q)[0] - .07) for q in np.linspace(.22, 2.35, by(16, 10, 5))]
    parts += [C.slab("DECK PAD", "canvas", P + [(x, -y) for x, y in P[::-1]], .050, .071)]
    if not light():
        for f in (2.42, 2.80):
            for s in (1, -1):
                parts.append(tube("ELASTIC", "black", [(X(f), s * .14, b.deck(f, .14) + .006), (X(5.22 - f), -s * .14, b.deck(5.22 - f, .14) + .006)] if f < 2.6 else [(X(f), .14, b.deck(f, .14) + .006), (X(f), -.14, b.deck(f, .14) + .006)], .004, 5))
        parts += [box("HANDLE", "black", (.20, .04, .02), (X(1.55), 0, .068), .008), kit.revolve("VALVE", "black", [(.001, 0), (.03, 0), (.03, .008), (.001, .010)], 14, "z", 40).moved(t=(X(.10), 0, .056))]
        leash = [(X(.06), .05, .062), (X(.18), .10, .066), (X(.36), .02, .07), (X(.55), .12, .07), (X(.74), .03, .07), (X(.98), .14, .10)]
        parts.append(tube("LEASH", "black", leash, .005, 6))
    fin = [(X(.18), -.045), (X(.44), -.045), (X(.30), -.13), (X(.14), -.26), (X(.12), -.26)]
    parts.append(C.plain(H.side_prism(fin, -.005, .005), "FIN", "black", 40))
    if v.people == "yes":
        q = C.bones(C.STAND_PADDLE, 1.72, 4)
        o = E([X(1.62), 0, .061])
        parts += C.folk(tuple(o - [q["pelvis"][0], 0, 0]), 0, C.STAND_PADDLE, 1.72, 4, True)
        L_, R_ = o - [q["pelvis"][0], 0, 0] + q["l_hand"], o - [q["pelvis"][0], 0, 0] + q["r_hand"]
        paddle(parts, L_, R_, 2.0, "paddle", "orange")
        moves["paddle"] = Move(tuple(R_), (0, 1, 0), "turn", -40, 40, title="Paddle")
    else:
        parts += oar((X(.55), .06, .09), (X(1.8), .02, .09), 2.0, "body", "orange", .46, .18)
    if not light():                                                                                   # her name lies on the deck ahead of the rider, read from where they stand
        parts += K.letters(v.name, .085, lambda u, w: (E([X(2.20) + w, -u, .072]), E([0, 0, 1.0])), "mark", "NAME")
    return V, T


# --------------------------------------------------------------------------------------------- the jet craft
JET_L = (
    ((0, 0, .34), (1.4, 0, .36), (2.4, 0, .48), (3.3, 0, .60)),
    ((0, .52, .28), (.8, .58, .27), (1.7, .59, .30), (2.4, .47, .40), (2.9, .25, .50), (3.2, .07, .575), (3.3, 0, .60)),
    ((0, .53, .20), (.8, .60, .19), (1.7, .60, .22), (2.4, .47, .33), (2.9, .24, .44), (3.18, .05, .52), (3.27, 0, .545)),
    ((0, .46, .04), (.8, .52, .02), (1.7, .51, .04), (2.4, .35, .15), (2.9, .13, .27), (3.10, .02, .33), (3.16, 0, .36)),
    ((0, .42, .0), (.8, .47, -.03), (1.7, .45, -.01), (2.4, .28, .09), (2.85, .08, .20), (3.02, .01, .26), (3.08, 0, .28)),
    ((0, .20, -.15), (.8, .22, -.19), (1.7, .20, -.18), (2.4, .11, -.06), (2.8, .03, .07), (2.95, 0, .13)),
    ((0, 0, -.24), (.8, 0, -.29), (1.7, 0, -.28), (2.4, 0, -.14), (2.8, 0, .02), (2.95, 0, .11)),
)
JET = Draft((3.3, 1.22, .59, .29), JET_L, (1.0, 1.9), (.1, .3), .33, None, None)


def jet_craft(v, b, parts, moves, lamps):
    X, Y = b.X, b.Y
    wells = [H.prism(kit.rounded([(X(.30), s * .25), (X(1.95), s * .25), (X(2.15), s * .34), (X(1.75), s * .50), (X(.30), s * .50)], .05, by(4, 3, 1)), .16, 9) for s in (1, -1)]
    got, V, T, tree = C.hull_parts(b, [(wells[0] + wells[1], "white", "grit")], hull="white", deck="gel", z=.24, angle=18)
    parts += got
    parts += F.both([C.carry("BUMPER", "black", b.rim(.0, 3.28, by(34, 20, 8), 1, 0, -.035), [(-.02, -.035), (.022, -.028), (.028, 0), (.022, .028), (-.02, .035)])])
    parts += [box("BUMPER", "black", (.05, 2 * Y(.50), .06), (X(.0), 0, .245), .02)]
    # the hood: a body that rises from the bow to the bars and falls to the seat
    L = [[(X(f), y, z) for f, y, z in q] for q in (
        ((1.62, 0, .66), (1.80, 0, .80), (2.00, 0, .875), (2.22, 0, .84), (2.62, 0, .69), (3.00, 0, .585), (3.18, 0, .56)),
        ((1.62, .09, .65), (1.80, .11, .785), (2.00, .12, .855), (2.22, .125, .82), (2.62, .115, .675), (3.00, .05, .575), (3.17, 0, .555)),
        ((1.62, .15, .54), (1.80, .18, .64), (2.00, .20, .69), (2.22, .22, .67), (2.62, .20, .57), (3.00, .085, .535), (3.15, 0, .54)),
        ((1.62, .17, .32), (1.80, .22, .34), (2.00, .29, .37), (2.22, .33, .40), (2.62, .28, .45), (3.00, .10, .50), (3.14, 0, .52)),
        ((1.62, 0, .28), (1.80, 0, .28), (2.00, 0, .30), (2.22, 0, .34), (2.62, 0, .40), (3.00, 0, .48), (3.12, 0, .50)))]
    parts.append(lofted(L, "HOOD", "gel", angle=44, n=by(26, 14, 6)))
    # the seat for two
    L = [[(X(f), y, z) for f, y, z in q] for q in (
        ((.10, 0, .74), (.45, 0, .765), (.80, 0, .755), (1.05, 0, .69), (1.45, 0, .685), (1.78, 0, .76)),
        ((.10, .13, .73), (.45, .15, .75), (.80, .15, .74), (1.05, .15, .675), (1.45, .13, .67), (1.78, .09, .75)),
        ((.10, .17, .66), (.45, .19, .68), (.80, .19, .67), (1.05, .185, .60), (1.45, .165, .60), (1.78, .12, .68)),
        ((.10, .16, .57), (.45, .18, .58), (.80, .18, .57), (1.05, .18, .52), (1.45, .16, .52), (1.78, .12, .60)),
        ((.10, 0, .56), (.45, 0, .57), (.80, 0, .56), (1.05, 0, .51), (1.45, 0, .51), (1.78, 0, .59)))]
    parts.append(lofted(L, "SEAT", "seat", angle=50, n=by(24, 13, 6)))
    lo, up = (kit.rounded([(X(q), -w), (X(1.95), -.17), (X(1.95), .17), (X(q), w)], .05, by(5, 3, 1)) for q, w in ((-.0 + .02, .235), (.12, .15)))
    parts.append(C.plain(m3.Manifold.hull_points(E([*[(x, y, .25) for x, y in lo], *[(x, y, .60) for x, y in up]], float)), "SEAT FOOT", "gel", 34))
    # bars, screen, mirrors, vents, handle, nozzle
    c = E([X(1.94), 0, .86])
    q = C.bones(C.ASTRIDE, 1.76, 2)
    hip = E([X(1.28), 0, .66 + .105 * 1.76 / 1.78])
    grips = {s: hip + (q["l_hand"] - q["pelvis"]) * [1, s, 1] for s in (1, -1)}                        # where the rider's hands are
    parts += [cyl("STEERING HEAD", "black", c - [0, 0, .06], c + [-.03, 0, .12], .05, by(14, 9, 5), "bars"),
              tube("BARS", "black", F._soft([grips[1], grips[1] * [1, .35, 1] + [.05, 0, .02], c + E([-.03, 0, .115]), grips[-1] * [1, .35, 1] + [.05, 0, .02], grips[-1]], .05), .014, by(8, 6, 4), "bars")]
    moves["bars"] = Move(tuple(c), (0, 0, 1), "turn", -22, 22, title="Bars")
    parts += [tube("GRIP", "rubber", [grips[s] + [.012, -s * .06, .004], grips[s] + [-.012, s * .06, -.004]], .020, by(10, 7, 4), "bars") for s in (1, -1)]
    if not light():
        parts += C.arch("WINDSCREEN", "frit", [C.hoop(X(2.34), .150, .70, .790, 13, 0, 2.6) + [0, 0, .012], C.hoop(X(2.12), .145, .84, .985, 13, 0, 2.6)], .006)
        for s in (1, -1):
            parts += [box("MIRROR", "black", (.08, .13, .075), (X(2.24), s * .29, .80), .03), box("MIRROR", "chrome", (.006, .11, .055), (X(2.24) - .041, s * .29, .80), .01), tube("MIRROR", "black", [(X(2.26), s * .16, .72), (X(2.25), s * .27, .78)], .014, 7)]
            parts += [box("VENT", "black", (.20, .012, .05), (X(2.42), s * (.262), .60), .004)] + [tube("STRIPE", "white", [(X(f), s * (float(np.interp(f, [1.7, 2.1, 2.5, 2.9], [.215, .292, .287, .155])) + .008), float(np.interp(f, [1.7, 2.1, 2.5, 2.9], [.49, .56, .54, .53]))) for f in np.linspace(1.75, 2.85, 9)], .010, 5)]
        parts += [tube("GRAB HANDLE", "black", F._soft([(X(.12), .15, .66), (X(-.02), .13, .70), (X(-.02), -.13, .70), (X(.12), -.15, .66)], .05), .014, 8), box("DISPLAY", "screen", (.10, .16, .02), (X(1.90), 0, .925), .006)]
        parts += [tube("BOW EYE", "chrome", [(X(3.05), 0, .30), (X(3.13), 0, .32), (X(3.10), 0, .39)], .010, 7)]
    parts += [cyl("JET NOZZLE", "black", (X(.06), 0, -.10), (X(-.18), 0, -.10), .085, by(18, 11, 6), "jet", r2=.062), box("RIDE PLATE", "black", (.62, .34, .02), (X(.28), 0, -.235), .006)]
    moves["jet"] = Move((X(-.02), 0, -.10), (0, 0, 1), "turn", -22, 22, title="Jet")
    if v.people == "yes" and not light():
        sit(b, parts, X(1.28), 0, .66, 0, C.ASTRIDE, 1.76, 2)
    C.marks(b, v, parts, tree, None, None, .09)
    C.marks(b, v, parts, tree, (1.9, .11), None, .07, mat="funnel")
    return V, T


MODULES = (
    C.hull("dinghy_hull", "Sailing dinghy: one mast, one sail", DINGHY, dinghy, (.30, .05, .9, 5.9, .75), ((.3, 2.6, -.5, .5, .05, 1.0),), lambda v: (("SAIL", "sail", .7, 2.9, .01, 1.1, 2.9), ("SAIL", "sail", 1.7, 2.9, .01, 2.9, 5.4)) if v.sails == "set" else (("SAIL", "sail", .4, 2.9, .06, .9, 1.05), ("MAST", "alu", 3.0, 3.05, .03, .3, 5.7)),
           ships=(3.0, 5.4), limits=(11200, 4600, 800), fields=(pick("sails", "Sail", (("set", "Set"), ("down", "Lowered", .5))), SOMEONE)),
    C.hull("kayak_hull", "Kayak for one", KAYAK, kayak, (.03, .03, 1.0, 1.4, .02), ((1.5, 2.4, -.25, .25, 0, 1.0),), (), ships=(2.9, 5.6), limits=(8800, 4600, 600), fields=(SOMEONE,)),
    C.hull("canoe_hull", "Open canoe for two", CANOE, canoe, (.06, .06, .7, 1.4, .02), ((.4, 4.5, -.4, .4, .03, 1.2),), (), ships=(4.0, 6.2), limits=(18200, 8800, 600), fields=(SOMEONE,)),
    C.hull("paddle_board_hull", "Paddle board to stand on", BOARD, board, (.05, .05, .7, 2.1, .25), ((.3, 2.3, -.3, .3, .06, 1.9),), (), ships=(2.7, 4.4), limits=(7600, 3200, 400), fields=(SOMEONE,)),
    C.hull("jet_craft_hull", "Jet craft for two", JET, jet_craft, (.25, .05, .10, 1.7, .02), ((.1, 3.0, -.4, .4, .3, 1.6),), (("SEAT", "seat", .1, 1.8, .18, .4, .72), ("HOOD", "gel_band", 1.8, 2.9, .22, .4, .82)), ships=(2.7, 4.0), limits=(11100, 5400, 1100), fields=(SOMEONE,)),
)
