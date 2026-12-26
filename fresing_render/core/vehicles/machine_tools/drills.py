"""Excavators' drills (task 0908e): a rock drill on a slide, and a mast with an auger for piles. Both work with the stick pointing forward: their mast then
stands up, its foot down (-z). How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ..machine_parts._kit import Line
from ._dig import BOTH, SIDE, T, TOP, Bench, Move, Node, Number, Ram, Rig, boxed, by, dig_scale, fed, frame, front, lugs, math, motor, np, nut, pieces, pinned, plain, plate, plus, put, rbox, revolve, rounded, spin, spun, tube, turning  # noqa: F401

SLIDE = ((10, 2.90), (22, 4.30), (35, 5.00))
MAST = ((20, 8.00), (28, 9.00), (50, 11.00))
OUT = .40                               # from the head plate's front to the mast's face, metres at scale 1
LEAN = Move("lean", "Mast leaned to a side", -20.0, 20.0)
ROD = spin("Drill turned", "rod_on")


def slide(v, kind):
    """(the mast's length, how far below the pins its foot is, how far the head goes, the rod's radius, scale)"""
    s = dig_scale(v)
    L = by(v, *(SLIDE if kind == "rock" else MAST), step=.05)
    low = round(L * (.52 if kind == "rock" else .44), 3)
    return L, low, round(L - (1.24 if kind == "rock" else 1.75) * s - (.04 if kind == "rock" else .10), 2), (.030 if kind == "rock" else round((v.wide or .40) / 2, 3)), s


def d_foot(v):
    """What holds the slide: a bracket under the head plate with the pin it leans on. 0 = the head plate's front."""
    b, (s,) = Bench(v), v.sizes
    frame(b, s, .20 * s, .15 * s, .24, "body")
    b.add(tube("LEAN BEARING", "castiron", [(.02 * s, 0, 0), (.20 * s, 0, 0)], .15 * s, v.pick(32, 18, 7)))
    b.add(*(rbox("LEAN ARM", "body", (.05 * s, .34 * s, .09 * s), (.055 * s, q * .30 * s, .10 * s), .008 * s, 1) for q in BOTH), *(tube("CYLINDER PIN", "castiron", [(.04 * s, q * .43 * s, .10 * s), (.19 * s, q * .43 * s, .10 * s)], .026 * s, v.pick(14, 8, 5)) for q in BOTH))
    b.boxes.append(((.2 * s, .5 * s, .4 * s), (.1 * s, 0, 0)))
    return b.done()


def d_mast(v):
    """The mast with what holds it, along z: 0 = the pin it leans on, in the head plate's front; its foot at ``-low``."""
    b, (L, low, s, heavy) = Bench(v), v.sizes
    k = 1.7 if heavy else 1.0
    x, w, d = OUT * s, .13 * s * k, .17 * s * k                       # its face; half its width; how deep it is
    zm = L / 2 - low
    b.add(rbox("MAST PLATE", "body", (.05 * s, .36 * s, .70 * s), (.235 * s, 0, 0), .010 * s, 1), rbox("MAST SADDLE", "body", (x - .25 * s + .02 * s, .24 * s, .60 * s), ((x + .25 * s) / 2 - d * .1, 0, 0), .012 * s, 1))
    b.add(*(rbox("LEAN LUG", "body", (.05 * s, .07 * s, .10 * s), (.235 * s, q * .10 * s, .66 * s), .006 * s, 1) for q in BOTH), rbox("LEAN LUG", "body", (.05 * s, .28 * s, .34 * s), (.235 * s, 0, .48 * s), .006 * s, 1), *(tube("CYLINDER PIN", "castiron", [(.14 * s, q * .10 * s, .66 * s), (.28 * s, q * .10 * s, .66 * s)], .026 * s, v.pick(14, 8, 5)) for q in BOTH))
    # an open channel with rails on its edges
    c = [(x - .02 * s, -w), (x + d, -w), (x + d, -w * .70), (x + .03 * s, -w * .70), (x + .03 * s, w * .70), (x + d, w * .70), (x + d, w), (x - .02 * s, w)]
    b.add(plate("MAST", "body", c, TOP, -low, L - low, 0), *(rbox("MAST RAIL", "steel", (.03 * s, w * .22, L - .06), (x + d + .012 * s, q * w * .90, zm), .003, 1) for q in BOTH))
    if v.near:
        n = max(5, round(L / .55))
        b.add(*(rbox("MAST BAND", "body", (.03 * s, 2.24 * w, .05 * s), (x - .015 * s, 0, z), .004, 1) for z in np.linspace(.12 - low, L - low - .12, n)))
        b.add(tube("FEED ROPE", "steel", [(x + .07 * s, 0, -low - .02 * s), (x + .07 * s, 0, L - low - .10)], .012 * s, v.pick(8, 5, 3)))
        P = [(x - .03 * s, w * 1.16, z) for z in np.linspace(.35 * s, L - low - .20 * s, 6)]
        b.add(*(tube("OIL PIPE", "steel", [(p[0] - j * .035 * s, p[1], p[2]) for p in P], .011 * s, v.pick(8, 5, 3)) for j in (0, 1, 2)), *(rbox("PIPE CLIP", "castiron", (.12 * s, .035 * s, .03 * s), (x - .062 * s, w * 1.14, z), .003, 1) for z in np.linspace(.45 * s, L - low - .35 * s, 4)))
    if heavy:                                                         # a head with the rope's wheels
        b.add(plate("MAST TOP", "body", rounded([(x - .10 * s, L - low), (x + d + .42 * s, L - low), (x + d + .42 * s, L - low + .10 * s), (x + .10 * s, L - low + .22 * s), (x - .10 * s, L - low + .16 * s)], .04 * s, 3), SIDE, -w, w, .006 * s if v.near else 0),
              *(tube("ROPE WHEEL", "castiron", [(x + d + .34 * s, -.03 * s, L - low + .06 * s), (x + d + .34 * s, .03 * s, L - low + .06 * s)], .13 * s, v.pick(28, 16, 7)),))
    else:
        motor(b, (x + .02 * s, w, L - low - .10 * s), .07 * s, .16 * s)
    # the guide and the clamp at its foot
    z = -low + .10 * s
    r = .10 * s if not heavy else 0
    if r:
        b.add(*(plate(name, "castiron", [(x + d - .02 * s, -y), (x + d + .28 * s, -y), (x + d + .28 * s, y), (x + d - .02 * s, y)], TOP, a, c, .006 * s if v.near else 0, holes=([(x + d + .19 * s + .055 * math.cos(q), .055 * math.sin(q)) for q in np.radians(range(0, 360, 30))],)) for name, y, a, c in (("ROD GUIDE", .13 * s, z - .03 * s, z + .03 * s), ("ROD CLAMP", .18 * s, z + .14 * s, z + .26 * s))))
    b.add(rbox("MAST FOOT", "castiron", (d + .06 * s, 2.3 * w, .05 * s), (x + d / 2, 0, -low - .02 * s), .008 * s, 1))
    b.boxes.append(((d, 2 * w, L), (x + d / 2, 0, zm)))
    return b.done()


def d_drillhead(v):
    """What slides on it, 0 = the rod's axis where the rod begins (its lower side)."""
    b, (s, d, heavy) = Bench(v), v.sizes
    k = 1.6 if heavy else 1.0
    r = .10 * s * k
    b.add(rbox("HEAD CARRIAGE", "body", (.05 * s, .34 * s * k, .56 * s * k), (-d + .045 * s, 0, .30 * s * k), .008 * s, 1), rbox("HEAD FOOT", "body", (d - .02 * s, .20 * s * k, .30 * s * k), (-d / 2 + .02 * s, 0, .26 * s * k), .010 * s, 1))
    n = v.pick(30, 18, 7)
    b.add(revolve("DRILL HEAD", "castiron" if not heavy else "body", [(0, -.02 * s), (r * .55, -.02 * s), (r * .55, .05 * s), (r, .08 * s), (r, .44 * s * k), (r * .80, .48 * s * k), (r * .80, .66 * s * k), (r * .55, .70 * s * k), (0, .70 * s * k)], n, "z"))
    if v.near:
        b.add(*(tube("HEAD MOTOR", "castiron", [(.02 * s, q * r * 1.35, .22 * s * k), (.02 * s, q * r * 1.35, .56 * s * k)], r * .50, v.pick(20, 12, 5)) for q in BOTH))
        b.add(*(nut((r * .88 * math.cos(a), r * .88 * math.sin(a), .44 * s * k), .014 * s, "z") for a in np.radians(range(0, 360, 45))))
    b.boxes.append(((2 * r, 2 * r, .7 * s * k), (0, 0, .33 * s * k)))
    return b.done()


def d_rod(v):
    """A drill rod with its bit, 0 = its upper end; it goes down (-z)."""
    b, (L, r, s) = Bench(v), v.sizes
    n = v.pick(16, 10, 5)
    b.add(tube("DRILL ROD", "steel", [(0, 0, -.014 * s), (0, 0, -L + .08 * s)], r, n), revolve("DRILL BIT", "castiron", [(0, -L), (r * 1.55, -L + .01), (r * 1.55, -L + .06 * s), (r, -L + .12 * s), (0, -L + .12 * s)], n, "z"))
    if v.near:
        b.add(*(revolve("ROD SLEEVE", "castiron", [(0, z), (r * 1.3, z), (r * 1.3, z + .16 * s), (0, z + .16 * s)], n, "z") for z in np.linspace(-L * .68, -L * .34, 2)))
    b.boxes.append(((2 * r, 2 * r, L), (0, 0, -L / 2)))
    return b.done()


def d_pileauger(v):
    """An auger with its flight all the way, 0 = its upper end."""
    from .digger_tools import spiral
    b, (L, r, s) = Bench(v), v.sizes
    return spiral(b, s, r, max(.05 * s, r * .26), -.06 * s, -L + .10 * s, v.pick(24, 13, 6))


def rig(kind):
    def made(v, base, at):
        L, low, way, r, s = slide(v, kind)
        heavy = kind != "rock"
        k = 1.7 if heavy else 1.0
        C = front(at, s)
        d = (.17 * k + (.16 if not heavy else .10)) * s + (r if heavy else 0) + .03 * s
        ax = OUT * s + d                                              # the rod's axis
        top = L - low - (.78 if not heavy else 1.25) * s
        H = plus(C, ax, 0, top)
        N = [Node("mast", "Drill mast", base, C, "x", lambda p, _a: p["lean"]), Node("drill_head", "Drill head", "mast", H, "slide", lambda p, _a: -p["feed"]), turning("rod", "Drill", "drill_head", H, "z", "rod_on")]
        long = round(top + low - (.02 if not heavy else .15 * s), 3)
        feed = Move("feed", "Drill head down", 0.0, way, "m", .05)
        Q = [plain(s, base, at), put("drills", "foot", (s,), base, C), put("drills", "mast", (L, low, s, int(heavy)), "mast", C), put("drills", "drillhead", (s, d - .17 * k * s, int(heavy)), "drill_head", H), put("drills", "auger" if heavy else "rod", (long, r, s), "rod", H)]
        rams = [Ram(f"lean_{q}", f"Mast's cylinder, {n}", (base, plus(C, .165 * s, e * .43 * s, .10 * s)), ("mast", plus(C, .165 * s, e * .10 * s, .66 * s)), .032 * s, (1.0, 0.0, 0.0)) for q, n, e in (("l", "left", 1), ("r", "right", -1))]
        half = plus(C, OUT * s - .10 * s, (.13 * k + .14) * s, (top + .35 * s - way / 2))
        far = plus(H, -.02 * s, .21 * s * k, .45 * s)
        lines = [loop(f"drill_hose_{j + 1}", plus(half, -j * .05 * s, j * .035 * s, 0), plus(far, 0, j * .035 * s, 0), way, .014 * s) for j in range(3)]
        return Rig([LEAN, feed, ROD], N, Q, rams, lines, None, [("mast", plus(C, ax, 0, L - low)), ("mast", plus(C, ax, 0, -low))], groups=[("lean",), ("feed",)])
    return made


def loop(i, a, b, way, r):
    """A hose from the middle of the mast to the head that slides: a bend that runs along with it at half its pace, always as long."""
    R = .16                                                           # half the bend's height
    whole = way / 2 + .25

    def path(at, p):
        A = np.asarray(a, float)
        B = at("drill_head", b, "mast")
        # both ends point up; the bend is above them: how high, so that the length stays
        up = (whole * 2 - abs(B[2] - A[2])) / 2
        top = max(A[2], B[2]) + up * .5 + .05
        w = (B - A) / 2
        m = (A + B) / 2
        t = np.linspace(math.pi, 0, 9)
        arc = [(m[0] + w[0] * math.cos(q), m[1] + w[1] * math.cos(q), top + R * math.sin(q)) for q in t]
        return [tuple(A), (A[0], A[1], (A[2] + top) / 2), *arc, (B[0], B[1], (B[2] + top) / 2), tuple(B)]
    return Line(i, "Hose to the drill head", "mast", path, "hose", {"r": r}, False)


def drill_box(kind):
    def f(k):
        return lambda v: k(*slide(v, kind))
    return boxed(0, f(lambda L, low, way, r, s: (OUT + .75) * s + (2 * r if kind != "rock" else 0)), f(lambda L, low, way, r, s: .5 * s), f(lambda L, low, way, r, s: -low - .1), f(lambda L, low, way, r, s: L - low + .1))


MODULES = (
    pieces("drills", "Drills", {"foot": d_foot, "mast": d_mast, "drillhead": d_drillhead, "rod": d_rod, "auger": d_pileauger}),
    T("drill", "Rock drill on a slide", fed(rig("rock"), 6), drill_box("rock"), under=0, moves=(LEAN, Move("feed", "Drill head down", 0.0, 4.5, "m", .05), ROD), takes=(9.0, 40.0), mass=lambda v: by(v, (10, .92), (22, 1.9), (35, 2.5)),
      tip=lambda v: (.13 * dig_scale(v) + .8 * dig_scale(v), 0.0, -slide(v, "rock")[1]), points=(0.0, 0.0, -1.0), starts=(("raise", 22.0), ("stick", -47.0), ("curl", 25.0))),
    T("drill_mast", "Mast with an auger for piles", fed(rig("mast"), 6), drill_box("mast"), under=0, moves=(LEAN, Move("feed", "Drill head down", 0.0, 9.0, "m", .05), ROD), fields=(Number("wide", "Width of the auger", .25, .80, .05),), takes=(20.0, 60.0), weight=.6, mass=lambda v: by(v, (20, 3.6), (28, 4.5), (50, 6.5)),
      tip=lambda v: (1.1 * dig_scale(v), 0.0, -slide(v, "mast")[1]), points=(0.0, 0.0, -1.0), starts=(("raise", 32.0), ("stick", -57.0), ("curl", 25.0))))
