"""A forklift's mast (task 0891a): two to four sections, small or full free lift, side shift. Everything on it follows one number, "Forks at".

How the sections go (``REF-machines.md`` b1): the chain over a section's wheel pulls the next one twice as fast. Small free lift, two sections: the
inner section goes up half as far as the forks. Full free lift: first the carriage alone, on a cylinder in the middle, then the sections, each as
far as the one before it. ``lowered`` = the table of the maker's sheet as a rule: 3.095 m lifts from 2.224 m, 4.680 m in three sections from 2.179 m.
"""
from __future__ import annotations

from ..kit import Model
from . import forklift_35 as F35
from ._kit import SIDE, back_of, TOP, Arm, Bench, Field, Line, Move, Node, Number, Option, Put, Ram, Rig, Shape, hose, np, over, plate, rbox, revolve, rounded

FOOT = .07                              # the rails' lower end above the ground
CARRIAGE = .785                         # the carriage with its load guard: what the sections stand above it, full free lift, 3.5 t


def scale(v) -> float:
    return {0: .83, 1: 1.0, 2: 1.18, 3: 1.5, 4: 2.1}[sum(v.lifts > q for q in (2.01, 4.1, 6.1, 10.1))]


def stays(n: int, free: str, s: float) -> float:
    """How much of a section stays in the next one."""
    return s * (.607 if free == "small" else .338 if n == 2 else .49)


def lowered(n: int, free: str, lift: float, s: float) -> float:
    """The lowered mast's height for a lifting height."""
    if free == "small":
        return FOOT + stays(n, free, s) + lift / n
    # h1 = foot + stays + (lift - free lift) / (n - 1), and the free lift = h1 - carriage
    return (FOOT + stays(n, free, s) + (lift + CARRIAGE * s) / (n - 1)) / (1 + 1 / (n - 1))


def lifts(n, free, h1, s) -> float:
    return (h1 - FOOT - stays(n, free, s)) * n if free == "small" else (h1 * (1 + 1 / (n - 1)) - FOOT - stays(n, free, s)) * (n - 1) - CARRIAGE * s


def finished(v) -> bool:
    """The mast of the finished look: two sections, small free lift."""
    return v.look == F35.LOOK and int(v.stages) == 2 and v.free == "small"


def work(v):
    n, s, bad = int(v.stages), scale(v), []
    free = v.free
    if n > 2 and free == "small":
        bad.append((f"{('Three', 'Four')[n - 3]} sections always come with full free lift", ("free", "stages")))
        free = "full"
    if n == 4 and v.lifts > 5.1:
        bad.append(("A mast of four sections is made for up to 5 t", ("stages",)))
    most = {2: 5.0, 3: 7.5, 4: 9.0}[n]
    lift = v.height
    if lift is None:
        room = min(v.top, 9 if v.door is None else v.door - .02)
        lift = max(2.0, min(most, np.floor(((F35.lifts(room) if finished(v) else lifts(n, free, room, s)) + 1e-6) / .05) * .05))
    elif lift > most + 1e-6:
        bad.append((f"{('Two', 'Three', 'Four')[n - 2]} sections lift to at most {most:g} m, not {lift:g}", ("height", "stages")))
    return {"height": round(float(lift), 3)}, bad


def sizes(v):
    s = scale(v)
    deep = min(.135 * s, .24)
    wide = min(v.arm_wide, 1.6)
    return s, deep, .06 * s ** .7 * (.85 if int(v.stages) == 4 else 1.0), wide


def beside_front(v) -> tuple:
    """How far from the middle its tilting cylinders lie, inside the lifting cylinders, and what they leave for the machine's front between them."""
    s, wide = scale(v), min(v.arm_wide, 1.6)
    y = wide / 2 - (.033 * s ** .7 + .028 * s + .036 * s + .010)
    return y, y - .045 * s - .010


def shape(v):
    """x of the rails' back, their depth, how thick one is across, the width over all."""
    s, deep, wall, wide = sizes(v)
    n = int(v.stages)
    return s, deep, wall, wide, v.face - .05 * s - .09 - deep, n


def high(v) -> float:
    if finished(v):
        return F35.lowered(v.height)
    return lowered(int(v.stages), "full" if int(v.stages) > 2 else v.free, v.height, scale(v))


def rig(v, base) -> Rig:
    if finished(v):
        return F35.mast_rig(v, base, MOVES)
    s, deep, wall, wide, x0, n = shape(v)
    free, lift = "full" if n > 2 else v.free, v.height
    h1 = high(v)
    f = 0.0 if free == "small" else h1 - CARRIAGE * s                # the free lift
    each = lift / 2 if free == "small" else (lift - f) / (n - 1)     # what each section goes up on the one before
    tilt = Node("mast", "Mast", base, (0.0, 0.0, v.tyre_r), "y", lambda p, at: p["tilt"])

    def up(p):                                                        # -> (each section on the one before it, the carriage on the last)
        a = p["lift"]
        if free == "small":
            return a / 2, a / 2
        return max(a - f, 0.0) / (n - 1), min(a, f)
    nodes, puts, rams, lines, marks = [tilt], [], [], [], []
    L = h1 - FOOT
    for k in range(n):                                                # section k stands within the one before
        d, w = deep * (1 - .10 * k), wide - 2 * k * (wall + .006)
        z0 = FOOT + .004 * k
        name = "mast" if k == 0 else f"mast_{k + 1}"
        if k:
            nodes.append(Node(name, f"Mast, section {k + 1}", "mast" if k == 1 else f"mast_{k}", (x0, 0.0, z0), "slide", lambda p, at: up(p)[0]))
        puts.append(Put("mast_rails", {"high": round(L - .004 * k - .012 * k, 4), "wide": round(w, 4), "long": round(d, 4), "thick": round(wall, 4), "part": k, "count": n}, name, (x0, 0.0, z0), "arm"))
        marks.append((name, (x0, 0.0, z0 + L - .016 * k)))
    last = f"mast_{n}"
    inner = wide - 2 * (n - 1) * (wall + .006) - 2 * wall
    nodes += [Node("carriage", "Fork carriage", last, (v.face, 0.0, FOOT), "slide", lambda p, at: up(p)[1]), Node("side", "Side shift", "carriage", (v.face, 0.0, FOOT + .2), "slide", lambda p, at: p["side"], (0.0, 1.0, 0.0))]
    puts += [Put("carriage", {"wide": round(min(v.width * .92, 2.4), 3), "high": round(.46 * s, 3), "long": round(v.face - x0 - deep * .35, 3), "thick": round(.05 * s, 3), "bend": round(inner, 3)}, "carriage", (v.face - back_of(v), 0.0, .05), "arm"),
             Put("shift_plate", {"wide": round(min(v.width * .92, 2.4), 3), "high": round(.46 * s, 3), "thick": round(.05 * s, 3)}, "side", (v.face - back_of(v), 0.0, .05), "arm")]
    real = v.look == F35.LOOK                                         # the finished truck has its own places for them
    yt, foot, pin, y = F35.cylinders(v) if real else (beside_front(v)[0], (x0 - .36 * s - .10, v.tyre_r + .30 * s), (x0 - .022 - .027 * s, v.tyre_r + .34 * s), wide / 2 - wall * .55)
    puts += [Put("mast_eye", {"long": round(x0, 3), "wide": round(wide - 2 * (.55 * wall + .035 * s + .008 + .18 * wall), 3), "r": round(min(v.tyre_r * .24, .14) * 1.5, 3), "thick": round(wall * .18, 3), "bend": round(wide - (.06 if real else 0), 3), "sizes": (round(yt, 4), round(pin[1] - v.tyre_r, 4), round(pin[0], 4), round(.030 * s, 4))}, "mast", (0.0, 0.0, v.tyre_r), "arm"),
             Put("mast35_ears", {"wide": round(v.arm_wide / .946, 4)}, base, (0.0, 0.0, 0.0), "arm") if real else Put("tilt_foot", {"wide": round(yt, 3), "long": round(.10 * s + .06, 3), "r": round(.030 * s, 4), "bend": round(max(.036 * s, v.nose - .051 * s - .05 - (x0 - .36 * s - .10)) if v.tyre_r + .28 * s > v.floor - .04 else .036 * s, 3)}, base, (foot[0], 0.0, foot[1]), "arm")]
    r = .028 * s                                                      # the lifting cylinders behind the rails
    xc = x0 - r - .026                                                # clear of the cross members
    for q, t in ((1, "left"), (-1, "right")):
        rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", ("mast", (xc, q * y, FOOT + .05)), ("mast_2", (xc, q * y, FOOT + L - .06)), r))
        puts.append(Put("ram_head", {"long": round(x0 - xc + .03, 3), "r": round(r, 4)}, "mast_2", (xc, q * y, FOOT + L - .06), "arm"))
        puts.append(Put("ram_head", {"long": round(x0 - xc + .03, 3), "r": round(r, 4)}, "mast", (xc, q * y, FOOT + .05 - 2.05 * r), "arm"))
        rams.append(Ram(f"tilt_{t}", f"Tilting cylinder, {t}", (base, (foot[0], q * yt, foot[1])), ("mast", (pin[0], q * yt, pin[1])), .030 * s))
    # chains and hoses: over the wheel on a section, from the one before it to the one after it
    rc = deep * .27
    xw = x0 + deep * .55

    def reeve(name, a_node, w_node, b_node, y, zb, w, kind, more, r=rc, long=0.0):
        zw = FOOT + L - .10 * s - .02
        za = FOOT + L * .62
        puts.append(Put("chain_wheel", {"r": round(r, 4), "wide": round(w, 4)}, w_node, (xw, y, zw), "arm"))
        lines.append(Line(name, "Chain" if kind == "chain" else "Hose", a_node, lambda at, p: over(tuple(at(a_node, (xw - r, y, za), a_node)), [(tuple(at(w_node, (xw, y, zw), a_node)[[0, 2]]), r, 1)], tuple(at(b_node, (xw + r, y, zb), a_node))), kind, more))
    link = {"wide": round(.026 * s, 4), "thick": round(.012 * s, 4)}
    names = ["mast", *(f"mast_{k + 1}" for k in range(1, n)), "carriage"]
    ys = max(inner / 2 - .05 * s, .06)
    if free == "small":
        for q in (1, -1):
            reeve(f"chain_{'l' if q > 0 else 'r'}", "mast", "mast_2", "carriage", q * ys, .05 + .44 * s, .03 * s, "chain", link)
        for q in (1, -1):
            reeve(f"mast_hose_{'l' if q > 0 else 'r'}", "mast", "mast_2", "carriage", q * .035 * s, .05 + .36 * s, .022, "hose", {"r": .008})
    else:
        for k in range(n - 2):                                        # section k pulls section k + 2
            d = ys + (n - 2 - k) * .0
            for q in (1, -1):
                reeve(f"chain_{k + 1}{'l' if q > 0 else 'r'}", names[k], names[k + 1], names[k + 2], q * (d - k * .045 * s), FOOT + .12, .03 * s, "chain", link)
        zt = FOOT + L * .40                                           # the free lift's cylinder in the middle, its wheel goes half as far as the carriage
        nodes.append(Node("free", "Free lift", last, (xw, 0.0, zt), "slide", lambda p, at: up(p)[1] / 2))
        rams.append(Ram("free_lift", "Free lift cylinder", (last, (xw, 0.0, FOOT + .04)), ("free", (xw, 0.0, FOOT + f / 2 + .42 * s)), .034 * s))
        zw = FOOT + f / 2 + .42 * s + rc + .01
        c = s * min(1.0, max(.35, (ys - (n - 3) * .045 * s - .022 * s) / (.108 * s)))   # as wide as fits between the others
        puts.append(Put("chain_wheel", {"r": round(rc, 4), "wide": round(.20 * c, 4)}, "free", (xw, 0.0, zw), "arm"))
        for y_, kind, more, nm in ((.055 * c, "chain", link, "free_chain_l"), (-.055 * c, "chain", link, "free_chain_r"), (.088 * c, "hose", {"r": .008}, "free_hose")):
            lines.append(Line(nm, "Chain" if kind == "chain" else "Hose", last, lambda at, p, y_=y_: over((xw - rc, y_, FOOT + .10), [(tuple(at("free", (xw, y_, zw), last)[[0, 2]]), rc, 1)], tuple(at("carriage", (xw + rc, y_, .05 + .36 * s), last))), kind, more))
    lines.append(hose("tilt_hose", "Hose to the mast", base, (base, (x0 - .30 * s - .10, yt, v.tyre_r + .12 * s)), (1, 0, -.4), ("mast", (x0 - .03, yt, v.tyre_r + .14 * s)), (-1, 0, -.4), .011, 1.12))
    moves = [Move("lift", "Forks at", 0.0, lift, "m", .01, .10), MOVES[1], MOVES[2]]
    return Rig(moves, nodes, puts, rams, lines, ("side", (v.face, 0.0, 0.0)), marks)


MOVES = (Move("lift", "Forks at", 0.0, 9.0, "m", .01, .10), Move("tilt", "Mast tilted back", -5.0, 8.0, "°", .5), Move("side", "Forks to the left", -.10, .10, "m", .01))


# --------------------------------------------------------------------------------------------- its shapes
def rails(v):
    """One section: two rails and its cross members. x = 0 its back, z = 0 its foot. ``part`` = 0 the outer one."""
    b, d, w, t, h = Bench(v), v.long, v.wide, v.thick, v.high
    f, web = t * .24, t * .28
    o = [(0, 0), (d, 0), (d, -t), (d - f, -t), (d - f, -web), (f, -web), (f, -t), (0, -t)] if v.near else [(0, 0), (d, 0), (d, -t), (0, -t)]
    p = plate("MAST RAIL", "black", np.array(o) + [0, w / 2], TOP, 0, h, .0025 if v.close else 0)
    b.add(p, p.mirrored())
    inner = w - 2 * t - .004
    for z, high in ((h - (.15 if v.part == 0 else .05), .08), *(((.10, .12),) if v.part else ((.10, .14), (h * .55, .07)))):
        b.add(rbox("MAST CROSS", "black", (.022 if v.part == 0 else .008, w - .01 if v.part == 0 else inner + 2 * t * .7, high), (-.012 if v.part == 0 else .011 * v.part - .005, 0, z), .004, 1))     # (each section's own a little further in: they pass each other)
    if v.near:
        for s in (1, -1):                                             # a roller at the top, the wear strips
            b.add(revolve("MAST ROLLER", "steel", [(0, 0), (d * .32, 0), (d * .32, web * 1.2), (0, web * 1.2)], v.pick(24, 12, 6)).moved(t=(d * .5, s * (w / 2 - web * 1.6) - (web * 1.2 if s < 0 else 0) + (0 if s < 0 else -web * .4), h - .12)))
    b.boxes = [((d, t, h), (d / 2, s * (w - t) / 2, h / 2)) for s in (1, -1)]
    return b.done()


def carriage(v):
    """The carriage's rollers and bars; x = 0 the front of its bars, z = 0 the forks' underside. ``bend`` = the room between the innermost rails."""
    b, z = Bench(v), v.high
    w = min(v.bend * .92, v.wide * .8)
    b.add(rbox("CARRIAGE", "black", (.03, w, z * .9), (-.045, 0, z * .55), .006, 1))
    for s in (1, -1):
        b.add(rbox("CARRIAGE ARM", "black", (max(v.long - .09, .03), .024, z * .8), (-.05 - max(v.long - .09, .03) / 2, s * (v.bend / 2 - .014), z * .55), .005, 1), rbox("CARRIAGE ARM", "black", (.03, max(v.bend / 2 - w / 2, .02) + .03, z * .8), (-.052, s * (v.bend / 2 + w / 2) / 2, z * .55), .004, 1))
    b.boxes = [((.03, w, z * .9), (-.045, 0, z * .55))]
    return b.done()


def shift_plate(v):
    """What the side shift moves: two bars across, a plate between them."""
    b, z, w = Bench(v), v.high, v.wide
    for h in (.12 * z / .46, z - .055):
        b.add(rbox("FORK BAR", "black", (.028, w, .10), (-.014, 0, h), .006, 1))
    for s in (1, -1):
        b.add(rbox("SHIFT PLATE", "black", (.022, .06, z - .10), (-.014, s * w * .27, z * .55), .005, 1))
    return b.done()


def mast_eye(v):
    """What the mast hangs on: an ear on each side round the front axle (0), forward to the rails' back at ``long``."""
    b, r = Bench(v), v.r
    for s in (1, -1):
        b.add(plate("MAST EYE", "black", rounded([(-r, -r), (v.long - .005, -r), (v.long - .005, r), (-r, r)], r * .9, v.pick(8, 5, 1)), SIDE, s * v.wide / 2 - v.thick, s * v.wide / 2 + v.thick, .003 if v.near else 0))
    yt, zt, xt, a = v.sizes                                           # the ears of the tilting cylinders
    b.add(*(rbox("MAST LUG", "black", (v.long + .01 - xt + a, .4 * a, 2 * a), ((v.long + .01 + xt - a) / 2, s * yt + q * 1.25 * a, zt), .002, 1) for s in (1, -1) for q in (1, -1)), rbox("MAST CROSS", "black", (.018, v.bend - .01, .10), (v.long - .010, 0, zt), .004, 1))
    b.add(rbox("MAST CROSS", "black", (.018, v.bend - .01, 1.6 * r), (v.long - .010, 0, 0), .004, 1))
    return b.done()


def tilt_foot(v):
    """The ears the tilting cylinders stand on, their pins at 0, ``wide`` from the middle; they reach ``long`` in to the machine's front."""
    b, r = Bench(v), v.r
    for s in (1, -1):
        b.add(rbox("CYLINDER FOOT", "black", (v.bend + 1.2 * r + .08, v.long, .4 * r), ((v.bend - 1.2 * r - .08) / 2, s * (v.wide - v.long / 2 + r), -1.35 * r), .003, 1), *(plate("CYLINDER FOOT", "black", rounded([(-r, -1.5 * r), (r, -1.5 * r), (r, r * .7), (-r, r * .7)], r * .5, 3), SIDE, s * v.wide + q * 1.25 * r - .16 * r, s * v.wide + q * 1.25 * r + .16 * r, 0) for q in (1, -1)))
    return b.done()


def chain_wheel(v):
    r, w = v.r, v.wide / 2 + .006
    return Model([revolve("CHAIN WHEEL", "castiron", [(0, -w), (r * 1.12, -w), (r * 1.12, -w + .005), (r * .92, -w + .007), (r * .92, w - .007), (r * 1.12, w - .005), (r * 1.12, w), (0, w)], v.pick(32, 16, 6))])


def ram_head(v):
    """Holds a lifting cylinder's rod to the section it pushes."""
    return Model([rbox("CYLINDER BRACKET", "black", (v.long, v.r * 1.6, .03), (v.long / 2 - v.r, 0, v.r * 1.1), .004, 1)])


MODULES = (
    Arm("mast", "Mast", None, version=2, asks=("lifts", "top", "door", "width", "arm_wide", "face", "tyre_r", "nose", "floor", "look"), work=work, rig=rig, moves=MOVES, head="carriage", high=high, wide=.48, gives=("lifts_forks",),
        stands={"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0}},
        fields=(Field("stages", "Sections", (Option("2", "Two", 5), Option("3", "Three", 4), Option("4", "Four", .6))), Number("height", "Lifts to", 2.0, 9.0, .05),
                Field("free", "Lifts without growing", (Option("small", "A little", 4), Option("full", "Full free lift", 2))))),
    Shape("mast_rails", "Mast section", rails, asks=("high", "wide", "long", "thick", "part", "count")), Shape("carriage", "Fork carriage", carriage, asks=("high", "wide", "long", "bend")),
    Shape("shift_plate", "Side shift", shift_plate, asks=("high", "wide")), Shape("chain_wheel", "Chain wheel", chain_wheel, asks=("r", "wide")), Shape("mast_eye", "Mast's ears", mast_eye, asks=("long", "wide", "r", "thick", "bend", "sizes")), Shape("tilt_foot", "Cylinder ears", tilt_foot, asks=("long", "wide", "r", "bend")), Shape("ram_head", "Cylinder bracket", ram_head, asks=("long", "r")))
