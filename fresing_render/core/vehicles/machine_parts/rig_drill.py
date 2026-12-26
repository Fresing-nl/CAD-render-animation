"""The drill of a Kelly rig (task 0891g): the rotary drive on its sledge, a bar of four tubes in each other, bucket or auger, hoses and ropes.

On the mast of ``rig_mast.py``; measured on the 93 t rig. The bar goes down all together until its collar stands on the drive; from there the tubes come out of
each other, the innermost with the tool on it all the way.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, part, prism, rbox, revolve, solid
from ._kit import Arm, Field, Move, Node, Number, Option, Put, Rig, Shape
from .rig_house import Bench, Spot, few, flat
from .rig_mast import FACE, FOOT, HALF, LEAN, UP, long_hose, mast_rig

AXIS = 1.90                                                           # where the bar stands, before the mast
DRIVE = 1.95                                                          # the drive's lower end, all the way down
HIGH = 1.50                                                           # how high it is: the bar's collar stands on it
LOW = 1.80                                                            # the outer tube's lower end
UNDER = 1.20                                                          # the collar that far under the tube's top
TUBES = (.235, .192, .150, .108)                                      # radii of the four tubes
SADDLE = 10.4                                                         # where the hoses leave the mast
MOVES = (*LEAN, Move("drive", "Rotary drive up", 0.0, 6.5, "m", .1, 1.2), Move("kelly", "Kelly bar down", 0.0, 54.0, "m", .1, 0.0), Move("turn", "Drill turned", -180.0, 180.0, "°", 5.0, 0.0))


def work(v):
    n = dict(v.n)
    s = n["big"]
    most = round(2 * (AXIS - FACE - .06) * s, 1)
    w = v.wide if v.wide is not None else round(1.2 * s, 1)
    return {"wide": w}, [(f"The mast leaves room for a tool of at most {most:g} m, not {w:g}", ("wide",))] if w > most + 1e-6 else []


def rig(look):
    def make(v, base) -> Rig:
        g = Spot(v)
        n, s, p = g.n, g.s, g.p
        top, long, wide = n["mast"], n["kelly"], v.wide if v.wide is not None else round(1.2 * s, 1)
        tip = LOW + long                                              # the outer tube's top
        free = (tip - UNDER - DRIVE - HIGH) * s                       # how far the bar goes down before it stands on the drive, that being all the way down
        out = (long - 1.7) * s
        first = lambda c: min(c["kelly"], free - c["drive"])          # noqa: E731
        swivel = p(AXIS, 0, tip + .92)
        R = mast_rig(v, base, (-5.0, 15.0), (-5.0, 5.0), (FOOT, *n["cuts"], top) if "cuts" in n else sections(top), look, ((lambda at: at("kelly_4", swivel, "mast")), AXIS), wind=lambda c: c["kelly"])
        at = p(AXIS, 0, DRIVE)
        axis = p(AXIS, 0, 0)
        nodes = [Node("drive", "Rotary drive", "mast", at, "slide", lambda c, a: c["drive"], (0.0, 0.0, 1.0)), Node("drive_sleeve", "Drive's sleeve", "drive", at, "z", lambda c, a: c["turn"]),
                 Node("kelly_guide", "Kelly bar's guide", "mast", p(AXIS, 0, tip - UNDER + .75), "slide", lambda c, a: -first(c), (0.0, 0.0, 1.0)), Node("drill", "Drill", "mast", axis, "z", lambda c, a: c["turn"])]
        names = ("Kelly bar, outer tube", "Kelly bar, second tube", "Kelly bar, third tube", "Kelly bar, inner tube")
        puts = [Put("rotary_drive", {"r": s}, "drive", at, "tool"), Put("drive_sleeve", {"r": s}, "drive_sleeve", at, "arm"), Put("kelly_guide", {"r": s}, "kelly_guide", p(AXIS, 0, tip - UNDER + .75), "arm"),
                Put("hose_saddle", {"r": s, "wide": 0.0}, "mast", p(.45, -HALF, n.get("saddle", SADDLE)), "arm"), Put("crowd_ropes", {"r": s, "long": round((n.get("saddle", SADDLE) + 1.4 - FOOT) * s, 3)}, "mast", p(FACE, 0, FOOT), "arm")]
        for k, r in enumerate(TUBES):
            i = f"kelly_{k + 1}"
            nodes.append(Node(i, names[k], "drill", axis, "slide", (lambda c, a, k=k: -min(c["kelly"], first(c) + k * out)) if k < 3 else lambda c, a: -c["kelly"], (0.0, 0.0, 1.0)))
            puts.append(Put("kelly_tube", {"long": round((long + .05 * k) * s, 3), "r": round(r * s, 4), "part": k, "drop": round(UNDER * s, 3)}, i, p(AXIS, 0, LOW), "arm"))
        puts += [Put("kelly_swivel", {"r": s}, "kelly_4", swivel, "arm"), Put("drill_" + v.bit, {"wide": round(wide, 3), "high": round(1.30 * s, 3), "r": s}, "kelly_4", p(AXIS, 0, LOW - .08), "tool")]
        lines = []
        for k in range(5):
            y, z = -.66 - .055 * (k % 2), n.get("saddle", SADDLE)
            lines.append(long_hose(f"drive_hose_{k + 1}", "Hose to the drive", "mast", ("mast", p(.62 + .05 * k, y, z + .20 - .035 * k)), (.35, -.35, .85), ("drive", p(AXIS - .34 + .075 * k, -.60, DRIVE + 1.16)), (.05, -.80, -.60), round((.024 if k < 3 else .016) * s, 4), 1.05, tied=True))
        low = p(AXIS, 0, LOW - .08 - 1.37)
        marks = [("kelly_4", (low[0] + a * wide / 2, b * wide / 2, low[2])) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))] + [("drive", p(AXIS + .56, y, DRIVE + .5)) for y in (-.6, .5)]
        feels = [("kelly_4", (low[0] + wide / 2 * math.cos(a), wide / 2 * math.sin(a), low[2] + h * s)) for a in np.arange(8) * math.pi / 4 for h in (0, .6, 1.2)]
        return R.add(Rig([Move("drive", MOVES[4].label, 0.0, n["travel"], "m", .1, round(1.2 * s, 1)), Move("kelly", MOVES[5].label, 0.0, n["down"], "m", .1, 0.0), MOVES[6]], nodes, puts, [], lines, ("kelly_4", low), marks, feels))
    return make


def sections(top) -> tuple:
    """Where the mast is bolted together: three sections, the longest above."""
    L = top - FOOT
    return FOOT, FOOT + round(.315 * L, 2), FOOT + round(.655 * L, 2), top


# --------------------------------------------------------------------------------------------- the drive
def claws(z0, z1, s, name="SLEDGE", axis=AXIS) -> list:
    """What holds a sledge on both rails, from ``z0`` to ``z1``; 0 = the bar's axis."""
    x = FACE - axis
    out = []
    for e in BOTH:
        o = [(x + .012, .350), (x + .012, .455), (x + .130, .455), (x + .130, .225), (x + .092, .225), (x + .092, .412), (x + .040, .412), (x + .040, .350)]
        out.append(X.slab(name, "body", [(a * s, e * b * s) for a, b in o][::-e], TOP, z0, z1, pick(.003, 0, 0), seg=1))
        out += few(X.screw(((x + .130) * s, e * .385 * s, z), (1, 0, 0), .020 * s, "castiron", washer=False) for z in np.linspace(z0 + .05 * s, z1 - .05 * s, 3))
    return out


@drawn
def drive(v):
    """The rotary drive without its turning sleeve; 0 = its lower end on the bar's axis."""
    s = v.r
    x = (FACE - AXIS) * s
    b = Bench(v)
    n = pick(48, 24, 10)
    near = X.near()
    # ---- the sledge: a back plate, two cheeks that carry the gears
    for z in (.10, 1.72) if near else ():
        b.add(*claws(z * s, (z + .34) * s, s))
    b.add(X.slab("SLEDGE", "body", rounded([(-.40 * s, .06 * s), (.40 * s, .06 * s), (.40 * s, 2.06 * s), (-.40 * s, 2.06 * s)], .05 * s, pick(5, 1, 1)), FRONT, x + .131 * s, x + .165 * s, pick(.004, 0, 0), seg=1))
    for e in BOTH:
        o = [(x + .16 * s, .10 * s), (-.52 * s, .20 * s), (-.50 * s, .345 * s), (-.10 * s, .92 * s), (-.30 * s, 1.04 * s), (x + .28 * s, 1.95 * s), (x + .16 * s, 1.95 * s)]
        b.add(X.slab("SLEDGE CHEEK", "body", rounded(o, [0, .04 * s, .02 * s, .06 * s, .25 * s, .08 * s, 0], pick(8, 2, 1)), SIDE, *sorted((e * .30 * s, e * .335 * s)), pick(.005, 0, 0), seg=1))
        b.add(*few(X.bead(np.array([(x + .166 * s, .15 * s), (x + .166 * s, 1.9 * s)]), e * .336 * s, -1, e, .010 * s)))
    # ---- the gears' case: a round body that runs back to the sledge
    R = .47 * s
    a = np.radians(np.linspace(-112.7, 112.7, pick(48, 20, 8)))
    o = [(R * math.cos(t), R * math.sin(t)) for t in a] + [(-.485 * s, .3065 * s), (-.50 * s, .30 * s), (-.50 * s, .28 * s), (-.50 * s, -.28 * s), (-.50 * s, -.30 * s), (-.485 * s, -.3065 * s)]
    M = X.cushion(o, 0.0, TOP, .36 * s, .92 * s, (.05 * s, .035 * s) if near else 0, 1, pick(4, 2, 1))
    M = M - m3.Manifold.cylinder(2 * s, .285 * s, .285 * s, n).translate((0, 0, -.5 * s))
    b.add(X.true(solid("DRIVE GEARS", "body", M, 32), X.Curve(o, 0.0, TOP, .36 * s, .92 * s, (.05 * s, .035 * s) if near else 1e-4)))
    if near:
        b.add(revolve("DRIVE FLANGE", "castiron", [(.29 * s, .915 * s), (.45 * s, .915 * s), (.45 * s, .945 * s), (.40 * s, .955 * s), (.40 * s, 1.03 * s), (.29 * s, 1.03 * s)], n, "z", closed=True))
        b.add(*few(X.screw((.425 * s * math.cos(t), .425 * s * math.sin(t), .945 * s), (0, 0, 1), .020 * s, "castiron", washer=False) for t in np.arange(18) * math.pi / 9))
        b.add(revolve("OIL GLASS", "brass", [(0, 0), (.03 * s, 0), (.03 * s, .012 * s), (0, .012 * s)], 14, "z").moved(K._turn((.94, -.342, 0)), (.463 * s * .94, -.463 * s * .342, .62 * s)))
        for t in (24, -24):                                           # ribs in front
            c, d = math.cos(math.radians(t)), math.sin(math.radians(t))
            b.add(rbox("DRIVE RIB", "body", (.05 * s, .028 * s, .36 * s), (0, 0, 0), .006, 1).moved(np.array([[c, -d, 0], [d, c, 0], [0, 0, 1.0]]), (.478 * s * c, .478 * s * d, .64 * s)))
    # ---- the springs the bar falls on, their plate
    b.add(revolve("BUFFER PLATE", "signal", [(.287 * s, 1.40 * s), (.43 * s, 1.40 * s), (.44 * s, 1.41 * s), (.44 * s, 1.46 * s), (.43 * s, 1.47 * s), (.287 * s, 1.47 * s)], n, "z", closed=True))
    for t in np.arange(6) * math.pi / 3 + .26 if near else ():
        c = (.36 * s * math.cos(t), .36 * s * math.sin(t))
        b.add(tube("BUFFER ROD", "chrome", [(*c, 1.02 * s), (*c, 1.405 * s)], .020 * s, pick(10, 5, 3)))
        if K.close():
            q = np.linspace(0, 2 * math.pi * 5, 5 * 9)
            b.add(tube("BUFFER SPRING", "gasred", [(c[0] + .045 * s * math.cos(u), c[1] + .045 * s * math.sin(u), 1.045 * s + .34 * s * u / q[-1]) for u in q], .010 * s, 5))
        else:
            b.add(tube("BUFFER SPRING", "gasred", [(*c, 1.04 * s), (*c, 1.39 * s)], .050 * s, 6))
    if not near:
        b.add(revolve("BUFFER SPRING", "gasred", [(.30 * s, .92 * s), (.41 * s, .92 * s), (.41 * s, 1.40 * s), (.30 * s, 1.40 * s)], 8, "z", closed=True))
    # ---- its motors, standing behind on the case, and the block the hoses end in
    for y, xx in ((.385, -.24), (-.385, -.24), (.0, -.405)) if near else ():
        k = .095 * s if y else .078 * s
        z = .925 * s
        b.add(revolve("DRIVE MOTOR", "blackpaint", [(0, z), (k * 1.15, z), (k * 1.15, z + .04 * s), (k, z + .05 * s), (k, z + .27 * s), (k * .92, z + .29 * s), (k * .92, z + .37 * s), (k * .80, z + .39 * s), (0, z + .39 * s)], pick(24, 12, 6), "z").moved(t=(xx * s, y * s, 0)))
        b.add(rbox("DRIVE MOTOR PORT", "blackpaint", (.10 * s, .13 * s, .07 * s), (xx * s, y * s, z + .405 * s), .008, 1))
    if near:
        b.add(X.slab("HOSE PLATE", "body", rounded([(-.40 * s, .88 * s), (.12 * s, 1.06 * s), (.12 * s, 1.26 * s), (-.42 * s, 1.26 * s)], .03 * s, pick(4, 1, 1)), SIDE, -.545 * s, -.520 * s, 0))
        b.add(rbox("HOSE PLATE", "body", (.09 * s, .24 * s, .024 * s), (-.34 * s, -.43 * s, .93 * s), 0, 0), rbox("HOSE PLATE", "body", (.024 * s, .22 * s, .10 * s), (-.40 * s, -.435 * s, .97 * s), 0, 0))
        for i in range(5):
            c = (-.34 + .075 * i) * s
            b.add(tube("HOSE COUPLING", "zinc", [(c, -.52 * s, 1.16 * s), (c, -.60 * s, 1.16 * s)], .030 * s, 6))
            if K.close():
                b.add(*X.pipe([(c, -.522 * s, 1.16 * s), (c, -.45 * s, 1.16 * s), (c - .02 * s * (4 - i), -.45 * s, (1.325 if i < 3 else 1.25) * s), (-.24 * s, -.41 * s, (1.33 if i < 3 else 1.20) * s)], .017 * s, .035 * s))
    b.boxes = [((1.0 * s, .95 * s, .9 * s), (-.05 * s, 0, .85 * s)), ((.2 * s, .8 * s, 2 * s), (x + .15 * s, 0, 1.05 * s))]
    return b.done()


@drawn
def sleeve(v):
    """What of the drive turns: the tube with the carriers for the bar's strips, below it the ring a casing is held by."""
    s, n = v.r, pick(48, 24, 8)
    out = [revolve("DRIVE SLEEVE", "castiron", [(.287 * s, 0), (.36 * s, 0), (.36 * s, .11 * s), (.42 * s, .13 * s), (.42 * s, .30 * s), (.39 * s, .33 * s), (.39 * s, .355 * s), (.287 * s, .355 * s)], n, "z", closed=True)]
    for t in np.arange(6) * math.pi / 3 if X.near() else ():
        c, d = math.cos(t), math.sin(t)
        out.append(rbox("DRIVE SLEEVE LUG", "castiron", (.05 * s, .10 * s, .12 * s), (0, 0, 0), .01, 1).moved(np.array([[c, -d, 0], [d, c, 0], [0, 0, 1.0]]), (.43 * s * c, .43 * s * d, .215 * s)))
        out += X.screw((.456 * s * c, .456 * s * d, .215 * s), (c, d, 0), .024 * s, "zinc")
    return out


# --------------------------------------------------------------------------------------------- the bar
@drawn
def kelly(v):
    """One tube of the bar from its lower end (0) up, with three strips along it that the drive takes it round by; ``part`` 0 = the outer one with its collar, 3 = the inner one
    with the square the tool is put on."""
    r, L, k = v.r, v.long, v.part
    n = pick(28, 12, 6)
    out = []
    mat = ("greypaint", "castiron", "castiron", "steel")[k]
    if X.near():
        out.append(revolve("KELLY TUBE", mat, [(r * .86, 0), (r, 0), (r, L), (r * .86, L)], n, "z", closed=True))
    elif k in (0, 3):
        out.append(tube("KELLY TUBE", mat, [(0, 0, 0), (0, 0, L)], r, 6))
    if k == 0:
        c = L - v.drop
        out.append(revolve("KELLY COLLAR", "signal", [(r * .9, c), (r * 1.62, c), (r * 1.66, c + .012), (r * 1.66, c + .22 * r), (r * 1.35, c + .55 * r), (r * .9, c + .55 * r)], n, "z", closed=True))
    if X.near():
        for t in np.arange(3) * 2 * math.pi / 3:
            q = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]])
            out.append(rbox("KELLY STRIP", mat, (.030 if k == 0 else .012, .24 * r, L - .08 - (v.drop + .02 if k == 0 else 0)), (0, 0, 0), 0, 0).moved(q, (r * q[0, 0], r * q[1, 0], (L - .08 - (v.drop + .02 if k == 0 else 0)) / 2 + .03)))
        for z in np.arange(1.2, L - v.drop - .6, 3.1) if k == 0 and K.close() else ():
            out.append(revolve("KELLY WELD", mat, [(r, z - .012), (r + .004, z), (r, z + .012)], n, "z"))
    if k == 3:                                                        # the square under it, with the hole for the tool's pin
        a = r * .92
        out.append(rbox("KELLY STUB", "worn", (2 * a, 2 * a, 1.9 * r + .028), (0, 0, -.95 * r + .006), .01, 1))
    return out


@drawn
def swivel(v):
    """What the rope holds the bar by: it does not turn with it. 0 = the rope's end."""
    s, n = v.r, pick(28, 12, 6)
    return [revolve("KELLY SWIVEL", "castiron", [(0, -.80 * s), (.095 * s, -.80 * s), (.095 * s, -.52 * s), (.13 * s, -.50 * s), (.13 * s, -.30 * s), (.085 * s, -.27 * s), (.085 * s, -.16 * s), (0, -.16 * s)], n, "z"),
            *(X.slab("KELLY SWIVEL", "castiron", rounded([(-.055 * s, -.20 * s), (.055 * s, -.20 * s), (.045 * s, .03 * s), (-.045 * s, .03 * s)], .035 * s, pick(5, 2, 1)), SIDE, *sorted((e * .030 * s, e * .055 * s)), 0) for e in BOTH),
            tube("SWIVEL PIN", "steel", [(0, -.075 * s, 0), (0, .075 * s, 0)], .022 * s, pick(12, 6, 4)), tube("ROPE SOCKET", "forged", [(0, 0, -.03 * s), (0, 0, .16 * s)], .026 * s, pick(12, 6, 4))]


@drawn
def guide(v):
    """The light sledge that keeps the bar's upper end before the mast; the bar turns in its ring. 0 = on the bar's axis, its middle."""
    s = v.r
    x = (FACE - AXIS) * s
    n = pick(32, 16, 8)
    out = [revolve("BAR GUIDE", "body", [(.268 * s, -.09 * s), (.33 * s, -.09 * s), (.33 * s, .09 * s), (.268 * s, .09 * s)], n, "z", closed=True)]
    if X.near():
        out += claws(-.12 * s, .12 * s, s, "BAR GUIDE")
    for e in BOTH:
        out.append(X.slab("BAR GUIDE", "body", [(x + .128 * s, e * .20 * s), (x + .128 * s, e * .30 * s), (-.10 * s, e * .33 * s), (-.10 * s, e * .27 * s)][::-e], TOP, -.06 * s, .06 * s, 0))
    if X.near():
        out.append(rbox("BAR GUIDE", "body", (.04 * s, .62 * s, .10 * s), (x + .15 * s, 0, 0), 0, 0))
    return out


@drawn
def saddle(v):
    """The bent tray on the mast's right side the hoses leave over; 0 = on the mast's side; ``wide`` = that much farther out."""
    s, w = v.r, v.wide
    if not X.near():
        return [rbox("HOSE SADDLE", "blackpaint", (.40 * s, .30 * s + w, .05 * s), (.25 * s, -.16 * s - w / 2, .0), 0, 0)]
    out = [rbox("HOSE SADDLE", "blackpaint", (.36 * s, .012, .30 * s), (.25 * s, -.012, -.02 * s), 0, 0), rbox("HOSE SADDLE", "blackpaint", (.36 * s, .36 * s + w, .016), (.27 * s, -.19 * s - w / 2, .05 * s), 0, 0)]
    out += [X.slab("HOSE SADDLE", "blackpaint", [(-.02 * s, -.15 * s), (-.02 * s, .05 * s), (-.35 * s - w, .05 * s)], FRONT, x * s, x * s + .012, 0) for x in (.10, .43)]
    for k in range(5):
        c = (.17 + .05 * k) * s
        out.append(tube("HOSE COUPLING", "zinc", [(c, (-.30 - .055 * (k % 2)) * s - w, .02 * s), (c, (-.30 - .055 * (k % 2)) * s - w, (.20 - .035 * k) * s)], .030 * s, 6))
        out += few(*X.pipe([(c, (-.30 - .055 * (k % 2)) * s - w, .045 * s), (c, (-.30 - .055 * (k % 2)) * s - w, -.08 * s), (c, -.075 * s, -.16 * s), (c, -.036 * s, -.42 * s)], .016 * s, .05 * s))
    return out


@drawn
def crowd(v):
    """The ropes that push and pull the drive's sledge, along the mast's front between its rails, with their wheels below and above; 0 = the mast's foot."""
    s, L = v.r, v.long
    if not X.near():
        return [rbox("CROWD ROPE", "steel", (.02, .22 * s, L), (.02, 0, L / 2), 0, 0)]
    out = []
    for z in (.20 * s, L):
        for e in BOTH:
            out.append(revolve("CROWD WHEEL", "castiron", [(0, -.030 * s), (.125 * s, -.030 * s), (.105 * s, -.008 * s), (.105 * s, .008 * s), (.125 * s, .030 * s), (0, .030 * s)], pick(24, 12, 6)).moved(t=(-.060 * s, e * .11 * s, z)))
        out.append(tube("CROWD WHEEL", "castiron", [(-.06 * s, -.17 * s, z), (-.06 * s, .17 * s, z)], .026 * s, pick(10, 5, 4)))
        out += [X.slab("CROWD BRACKET", "body", rounded([(-.12 * s, z - .08 * s), (.0, z - .08 * s), (.0, z + .08 * s), (-.12 * s, z + .08 * s)], .02 * s, 1), SIDE, *sorted((e * .155 * s, e * .175 * s)), 0) for e in BOTH]
    out += [rbox("CROWD BRACKET", "body", (.07 * s, .64 * s, .10 * s), (-.075 * s, 0, z + d * .10 * s), 0, 0) for z, d in ((.20 * s, -1), (L, 1))]
    out += [tube("CROWD ROPE", "steel", [(.052 * s, e * .11 * s, .20 * s), (.052 * s, e * .11 * s, L)], .011 * s ** .5, pick(8, 4, 3)) for e in BOTH]
    return out


# --------------------------------------------------------------------------------------------- the tools
def box_top(s, d) -> list:
    """The square socket a tool is hung on the bar by, its pin through it; 0 = its top."""
    a = .175 * s
    o = cross([(-a, -a), (a, -a), (a, a), (-a, a)])
    M = prism(o - cross([(-.115 * s, -.115 * s), (.115 * s, -.115 * s), (.115 * s, .115 * s), (-.115 * s, .115 * s)]), TOP, -.36 * s, 0) if X.near() else prism(o, TOP, -.36 * s, 0)
    out = [solid("TOOL SOCKET", "forged", M, 40)]
    if X.near():
        out += [tube("TOOL PIN", "steel", [(0, -.235 * s, -.18 * s), (0, .235 * s, -.18 * s)], .040 * s, pick(14, 8, 4)), rbox("TOOL SOCKET", "forged", (2.3 * a, 2.3 * a, .035 * s), (0, 0, -.345 * s), 0, 0)]
    return out


def tooth(at, t, s, down=.16, lean=.5) -> list:
    """A flat chisel tooth in its holder, pointing down and round to ``t`` + 90 degrees."""
    c, d = math.cos(t), math.sin(t)
    R = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1.0]])
    o = [(-.035 * s, .06 * s), (.045 * s, .05 * s), (.045 * s + lean * down * s, -down * s), (.030 * s + lean * down * s, -down * s), (-.040 * s, 0)]
    q = np.array([[0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])             # x of the outline = round the axis
    ps = [X.slab("DRILL TOOTH", "worn", o, SIDE, -.032 * s, .032 * s, 0)]
    if K.close():
        ps.append(rbox("TOOTH HOLDER", "forged", (.10 * s, .095 * s, .09 * s), (.0, 0, .045 * s), .008, 1))
    return [part(p.name, p.mat, p.V @ q.T, p.T[:, ::-1], 30).moved(R, at) for p in ps]


@drawn
def bucket(v):
    """A drilling bucket under its socket (0): a tube with a bottom that swings open, two mouths in it with teeth."""
    s, R, H = v.r, v.wide / 2, v.high
    n = pick(56, 28, 10)
    z1, z0 = -.40 * s, -H + .13 * s
    out = box_top(s, R)
    t = .018 * s
    out.append(revolve("BUCKET", "greypaint", [(R - .03 - t, z0), (R - .03, z0), (R - .03, z1), (R - .03 - t, z1)], n, "z", closed=True) if X.near() else tube("BUCKET", "greypaint", [(0, 0, z0), (0, 0, z1)], R - .03, 10))
    out.append(rbox("BUCKET BEAM", "greypaint", (2 * R - .10, .16 * s, .10 * s), (0, 0, z1 + .02 * s), .008, 1))
    if not X.near():
        out.append(tube("BUCKET FLOOR", "worn", [(0, 0, -H), (0, 0, z0)], R, 10))
        return Model(out, boxes=[((2 * R, 2 * R, H * .8), (0, 0, -H * .6))])
    out.append(rbox("BUCKET BEAM", "greypaint", (.16 * s, 2 * R - .10, .08 * s), (0, 0, z1 + .015 * s), .008, 1))
    for z in (z0 + .06 * s, (z0 + z1) / 2, z1 - .05 * s):             # wear rings, cutters on the side
        out.append(revolve("BUCKET RING", "worn", [(R - .031, z - .03 * s), (R - .012, z - .025 * s), (R - .012, z + .025 * s), (R - .031, z + .03 * s)], n, "z", closed=True))
    M = m3.Manifold.cylinder(.05 * s, R, R, n)
    for q in BOTH:                                                    # two mouths, a quarter of a turn each
        a = np.radians(np.linspace(8, 74, 10)) + (0 if q > 0 else math.pi)
        M = M - prism(cross([(.24 * R * math.cos(a[0]), .24 * R * math.sin(a[0])), *((.90 * R * math.cos(u), .90 * R * math.sin(u)) for u in a), (.24 * R * math.cos(a[-1]), .24 * R * math.sin(a[-1]))]), TOP, -1, 1)
    out.append(solid("BUCKET FLOOR", "worn", M, 32).moved(t=(0, 0, z0 - .052 * s)))
    for q in range(2):
        a = math.radians(4) + q * math.pi
        for f in np.linspace(.36, .92, max(3, round(R / (.16 * s)))):
            out += tooth((f * R * math.cos(a), f * R * math.sin(a), z0 - .045 * s), a, s, .10, .4)
    out.append(revolve("PILOT", "worn", [(0, -H - .0), (.03 * s, -H + .03 * s), (.075 * s, z0 - .05 * s), (0, z0 - .05 * s)], pick(12, 6, 4), "z"))
    # ---- the floor's hinge behind, the rod that opens its latch
    out += [tube("FLOOR HINGE", "forged", [(-R + .0, y - .07 * s, z0 - .01 * s), (-R + .0, y + .07 * s, z0 - .01 * s)], .030 * s, pick(12, 6, 4)) for y in (-.12 * s, .12 * s)]
    out += [rbox("FLOOR HINGE", "forged", (.05 * s, .07 * s, .20 * s), (-R + .014 * s, y, z0 + .07 * s), .006, 1) for y in (-.12 * s, .12 * s)]
    out.append(tube("LATCH ROD", "steel", [(R - .004, .10 * s, z0 - .02 * s), (R - .004, .10 * s, z1 + .10 * s)], .014 * s, pick(8, 4, 3)))
    out += [rbox("LATCH ROD", "forged", (.05 * s, .05 * s, .04 * s), (R - .014, .10 * s, z), 0, 0) for z in (z0 + .16 * s, z1 - .10 * s)]
    return Model(flat(out), boxes=[((2 * R, 2 * R, H * .8), (0, 0, -H * .6))])


@drawn
def auger(v):
    """A drilling auger under its socket (0): a tube with its flight wound round, teeth along the lower edge, a pilot."""
    s, R, H = v.r, v.wide / 2, v.high
    r0, t = .115 * s, .022 * s
    zb, zt = -H + .12 * s, -.36 * s
    out = box_top(s, R)
    out.append(tube("AUGER STEM", "forged", [(0, 0, zb - .02 * s), (0, 0, zt + .02 * s)], r0, pick(24, 12, 5)))
    turns = 2.0
    starts = (0.0, math.pi)
    n = pick(72, 28, 10)
    for k, a0 in enumerate(starts if X.near() else starts[:1]):
        q = np.linspace(0, 1, n + 1) * (1.0 if k == 0 else .30)       # the second flight only below
        a = a0 - q * turns * 2 * math.pi * 1.0
        z = zb + q * (zt - .04 * s - zb)
        c, d = np.cos(a), np.sin(a)
        ring = lambda R_, dz: np.stack([R_ * c, R_ * d, z + dz], 1)   # noqa: E731
        G = np.stack([ring(r0 * .9, 0), ring(R, 0), ring(R, t), ring(r0 * .9, t)], 1)
        V, T, m = G.reshape(-1, 3), [], 4
        for i in range(n):
            for j in range(4):
                e, f = i * m + j, i * m + (j + 1) % m
                T += [(e, e + m, f + m), (e, f + m, f)]
        T += [(0, 1, 2), (0, 2, 3)] + [(n * m + 0, n * m + 2, n * m + 1), (n * m + 0, n * m + 3, n * m + 2)]
        T = np.array(T)
        c0 = np.einsum("ij,ij->", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]]))
        out.append(part("AUGER FLIGHT", "worn", V, T if c0 > 0 else T[:, ::-1], 40))
        for f in np.linspace(.36, .93, max(3, round(R / (.15 * s)))) if X.near() else ():
            out += tooth((f * R * math.cos(a0), f * R * math.sin(a0), zb), a0, s, .11, .5)
    if X.near():
        out.append(revolve("PILOT", "worn", [(0, -H), (.02 * s, -H + .02 * s), (.07 * s, zb - .01 * s), (0, zb - .01 * s)], pick(12, 6, 4), "z"))
        out += [X.slab("AUGER FIN", "worn", [(.0, -H + .015 * s), (.085 * s, zb - .005 * s), (-.085 * s, zb - .005 * s)], SIDE, -.010 * s, .010 * s, 0)]
    return Model(flat(out), boxes=[((2 * R, 2 * R, H * .7), (0, 0, -H * .6))])


CHOICES = (Field("bit", "Tool", (Option("bucket", "Drilling bucket", 3), Option("auger", "Auger", 2))), Number("wide", "Hole", .6, 1.8, .1, "m"))
STANDS = {"half": {"kelly": .12, "drive": .1, "turn": 0.0}, "up": {"drive": 1.0, "turn": 0.0, "lean": 0.0, "side": 0.0, "lie": 0.0, "reach": 0.0, "kelly": 0.0}, "out": {"lean": (0.0,), "lie": (75.0,), "side": 0.0, "reach": 0.0, "kelly": 0.0, "turn": 0.0, "drive": (0.0,)}}
MODULES = (
    Arm("drill_mast", "Box mast with a Kelly drill", None, weight=4, asks=UP, work=work, rig=rig("box"), moves=MOVES, head="hook", stands=STANDS, digs=True, fields=CHOICES),
    Arm("drill_mast_lattice", "Lattice mast with a Kelly drill", None, weight=1, asks=UP, work=work, rig=rig("lattice"), moves=MOVES, head="hook", stands=STANDS, digs=True, fields=CHOICES),
    Shape("rotary_drive", "Rotary drive", drive, asks=("r",)), Shape("drive_sleeve", "Drive's sleeve", sleeve, asks=("r",)), Shape("kelly_tube", "Kelly bar", kelly, asks=("long", "r", "part", "drop")),
    Shape("kelly_swivel", "Kelly bar's swivel", swivel, asks=("r",)), Shape("kelly_guide", "Kelly bar's guide", guide, asks=("r",)), Shape("hose_saddle", "Hoses' saddle", saddle, asks=("r", "wide")), Shape("crowd_ropes", "Ropes of the drive", crowd, asks=("r", "long")),
    Shape("drill_bucket", "Drilling bucket", bucket, asks=("wide", "high", "r")), Shape("drill_auger", "Auger", auger, asks=("wide", "high", "r")))
