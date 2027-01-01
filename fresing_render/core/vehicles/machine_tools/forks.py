"""Forks (task 0891h): fixed, moved in and out by the driver, and on a ring that turns; sleeves that make them longer; a load on them.

x = 0 is the forks' front face, z = 0 their underside. The blades' upper side carries: a load with pockets sits over them, one without lies on them."""
from __future__ import annotations

from ..kit import Model
from ..machine_arm import Put
from ..machine_frame import Shape
from ..machine_parts import forklift_35 as F35, telehandler_17 as T17
from ..machines import fork, post
from ._kit import (BOTH, Bench, Field, FRONT, Move, Node, Number, Option, Ram, Rig, Tool, beside, back_of, carries, goods, hang, hose, load_mass, load_put, math, np, nut, pieces, plate, plus, put, rbox,  # noqa: F401
                   ring, tool_scale, tube, valve)


def fork_size(v) -> tuple:
    """(length, width of a blade, its thickness, the heel's height, between the forks' middles, the guard's width and height)."""
    s = tool_scale(v)
    w, t, wide = .12 * s ** 1.2, .045 * s, getattr(v, "carriage", 0) or min(v.width * .92, 2.4)
    long = v.long if v.long is not None else 1.2 if v.lifts < 5 else 1.5 if v.lifts < 9 else 2.4
    g = goods.GOODS.get(getattr(v, "load", "none"))
    if g is not None and g.pocket:                                    # slim enough for its pockets
        w, t = min(w, .16), min(t, .065)
    gap = getattr(v, "spread", None)
    if gap is None:
        gap = g.spread if g is not None else 1.13 if getattr(v, "look", "") == T17.LOOK else .56 * s
    return long, w, t, .46 * s, min(max(gap, w + .03), max(wide - w, .3)), wide, 1.05 * s ** .7


def seat(v) -> tuple:
    """Where a load stands: its lower rear edge, seen from the tool's 0."""
    g = goods.GOODS[v.load]
    t = fork_size(v)[2]
    return .006, 0.0, max(round(t - g.pocket, 4), -.10) if g.pocket else t


def room(v, lo, hi) -> tuple:
    """The box with its load."""
    if v.load == "none":
        return lo, hi
    (x, _y, z), (a, b, c) = seat(v), goods.GOODS[v.load].size
    return (lo[0], min(lo[1], -b / 2), min(lo[2], z)), (max(hi[0], x + a), max(hi[1], b / 2), max(hi[2], z + c))


# ---- drawn
def d_fork(v):
    b, (L, w, t, h) = Bench(v), v.sizes
    b.add(fork(L, w, t, h, (0, 0, 0), "body"))
    if v.near:                                                        # the hooks it hangs by, the pin that keeps it in its notch
        s = h / .46
        d = .03 + .045 * s                                            # (back to where what holds it ends: ``back_of``)
        b.add(*(rbox("FORK HOOK", "castiron", (d - t * .6, w * .8, .055 * s), (-(d + t * .6) / 2, 0, z * s), .004, 1) for z in (.12, .42)))
        b.add(rbox("FORK PIN", "chrome", (.03, .05 * s, .012), (-t * .6, 0, h + .006), .003, 1))
    if v.close:                                                       # the size stamped on its side, worn bright on top
        b.add(rbox("FORK STAMP", "steel", (.07, .001, .03), (-t / 2, w / 2 + .0005, h * .55), 0, 0))
    b.boxes.append(((L, w, t), (L / 2, 0, t / 2)))
    return b.done()


def d_sleeve(v):
    """A steel shoe pushed over a blade."""
    b, (L, w, t) = Bench(v), v.sizes
    k, q = .006, .004
    W, H = w + 2 * (k + q), t + k + q
    b.add(rbox("FORK SLEEVE", "black", (L - .10, W, k), ((L - .10) / 2 + .05, 0, H - k / 2), .001, 1), *(rbox("FORK SLEEVE", "black", (L - .10, k, H), ((L - .10) / 2 + .05, s * (W / 2 - k / 2), H / 2), .001, 1) for s in BOTH))
    b.add(plate("FORK SLEEVE", "black", [(L - .06, 0), (L + .01, .012), (L + .01, .024), (L - .06, H)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), -W / 2, W / 2, 0))
    if v.near:
        b.add(rbox("SLEEVE PIN", "chrome", (.018, W + .03, .018), (.10, 0, -.012), .004, 1), *(rbox("SLEEVE LUG", "black", (.05, k, .045), (.10, s * (W / 2 + k / 2), .005), .002, 1) for s in BOTH))
    b.boxes.append(((L, W, H), (L / 2, 0, H / 2)))
    return b.done()


def d_guard(v):
    b, (wide, h, high, *low) = Bench(v), v.sizes
    x, W = -.022, wide * .96
    b.add(post("LOAD GUARD", "black", [(x, -W / 2, h - .05), (x, -W / 2, high), (x, W / 2, high), (x, W / 2, h - .05)], .022, .05, (1, 0, 0), .004, .05))
    if not low:                                                       # the rail that sits on the forks' shanks
        b.add(rbox("LOAD GUARD", "black", (.018, W, .04), (x, 0, h - .03), .003, 1 if v.near else 0))
    for low in low:                                                   # down to the frame it stands on
        b.add(*(rbox("LOAD GUARD", "black", (.022, .05, h - .04 - low), (x, q * W / 2, (h - .04 + low) / 2), .003, 1) for q in BOTH), rbox("LOAD GUARD", "black", (.018, W, .04), (x, 0, h - .03), .003, 1))
    n = v.pick(7, 7, 3)
    b.add(*(rbox("LOAD GUARD BAR", "black", (.014, .03, high - h + .05), (x, q, (high + h - .05) / 2), .003, 1 if v.near else 0) for q in np.linspace(-W / 2, W / 2, n + 2)[1:-1]))
    if v.close:
        b.add(*(nut((x + .011, s * W / 2, h + .02), .010) for s in BOTH))
    b.boxes.append(((.03, wide, high - h), (-.022, 0, (high + h) / 2)))
    return b.done()


def d_slides(v):
    """The two rails a positioner's forks run on, with its cylinder's feet."""
    b, (W, s, x) = Bench(v), v.sizes
    hang(b, s, W, "black")
    for z in (.13 * s, .36 * s):
        b.add(tube("SLIDE RAIL", "chrome", [(x, -W / 2 + .01, z), (x, W / 2 - .01, z)], .022 * s, v.pick(18, 10, 5)))
        b.add(*(rbox("RAIL FOOT", "black", (x - .02 * s, .03, .07 * s), ((x + .03 * s) / 2, q * (W / 2 - .02), z), .004, 1) for q in BOTH))
    b.add(*(rbox("RAM FOOT", "black", (x + .02 * s, .03, .06 * s), ((x + .02 * s) / 2, -q * (W / 2 - .03), (.245 + q * .046) * s), .004, 1) for q in BOTH))
    valve(b, s, .06 * s, .48 * s, 2)
    return b.done()


def d_carrier(v):
    """What carries one fork along the rails, the fork's front face at x = 0; ``side`` in the sizes = where the cylinder pulls."""
    b, (w, s, x, _t, up) = Bench(v), v.sizes
    for z in (.13 * s, .36 * s):
        b.add(rbox("FORK CARRIER", "black", (.075 * s, w * 1.25, .085 * s), (x, 0, z), .008, 2))
    b.add(rbox("FORK CARRIER", "black", (.022 * s, w * 1.1, .30 * s), (x + .040 * s, 0, .245 * s), .004, 1), rbox("RAM EAR", "black", (.04 * s, .02, .05 * s), (x + .012 * s, -w * .45 + .005, (.245 + up * .046) * s), .004, 1))
    return b.done()


def d_ring(v):
    b, (W, s, r, x, long) = Bench(v), v.sizes
    hang(b, s, W, "black")
    b.add(rbox("RING PLATE", "black", (.025 * s, 2.05 * r, .42 * s), (x - .012 * s, 0, .245 * s), .006, 1))
    ring(b, x, .245 * s, r, long)
    if v.near:
        b.add(tube("TURN MOTOR", "castiron", [(x + .005, .62 * r, .245 * s + r * .98), (max(.012 * s, x + .005 - .11 * s), .62 * r, .245 * s + r * .98)], .045 * s, v.pick(18, 10, 5)))
    return b.done()


def d_bars(v):
    """The two bars that turn with the ring and hold the forks, 0 = the ring's middle at their front."""
    b, (W, s, r, z) = Bench(v), v.sizes
    for q in (-.17 * s, .17 * s):
        b.add(rbox("FORK BAR", "black", (.045 * s, W, .085 * s), (-.0225 * s, 0, q), .006, 1))
        if v.close:
            b.add(*(rbox("BAR NOTCH", "dark", (.012, .012, .03), (-.02 * s, y, q + .0425 * s), 0, 0) for y in np.arange(-W / 2 + .04, W / 2 - .03, .076)))
    b.add(rbox("TURN PLATE", "black", (.03 * s, 1.7 * r, .40 * s), (-.05 * s, 0, 0), .006, 1), *(rbox("BAR END", "castiron", (.05 * s, .02, .10 * s), (-.02 * s, q * W / 2, z_), .003, 1) for q in BOTH for z_ in (-.17 * s, .17 * s)))
    b.boxes.append(((.05 * s, W, .42 * s), (-.03 * s, 0, 0)))
    return b.done()


# ---- put together
def sleeves(v) -> float:
    """How long the forks are with their sleeves."""
    L = fork_size(v)[0]
    return L if v.sleeves == "no" else round(min(L * 1.6, 2.6 if v.lifts < 9 else 4.0) / .05) * .05


FINISHED = {F35.LOOK: "forks_35", T17.LOOK: "forks_17"}


def finished(v) -> bool:
    """Forks of the machine with its finished look (0891b), where they stand as it was drawn."""
    return getattr(v, "look", "") in FINISHED and getattr(v, "spread", None) is None and v.load == "none"


def pair(v, on, at, nodes=None) -> list:
    L, w, t, h, gap, _W, _H = fork_size(v)
    out = []
    if nodes is None and finished(v):
        out.append(Put(FINISHED[v.look], {"long": round(L, 3)}, on, tuple(at), "tool"))
        return out + [put("forks", "sleeve", (sleeves(v), w, t), on, plus(at, 0, q * gap / 2)) for q in BOTH if v.sleeves == "yes"]
    for q in BOTH:
        n = nodes[q] if nodes else on
        p = plus(at, 0, q * gap / 2)
        out.append(put("forks", "fork", (L, w, t, h), n, p))
        if v.sleeves == "yes":
            out.append(put("forks", "sleeve", (sleeves(v), w, t), n, p))
    return out


def rig(v, base, at):
    _L, _w, _t, h, _g, W, high = fork_size(v)
    P = pair(v, base, at)
    if v.guard == "yes":
        P.append(put("forks", "guard", (W, h, high), base, at))
    return Rig([], [], P + load_put(v, base, plus(at, *(seat(v) if v.load != "none" else (0, 0, 0)))))


def box(v):
    _L, w, t, h, gap, wide, high = fork_size(v)
    half = max(wide / 2 if v_guard(v) else 0, gap / 2 + w / 2)
    return room(v, (-t - .03, -half, 0.0), (sleeves(v), half, high if v_guard(v) else h))


def v_guard(v) -> bool:
    return getattr(v, "guard", "no") == "yes"


def least(v, extra=0.0) -> float:
    """The load it has, further out than half a metre; empty: nearly all of its class."""
    far = max(0.0, fork_size(v)[0] - 2.4)
    if v.load == "none":
        return (.85 if v.sleeves == "no" else .55) * v.lifts - extra - far
    d = v.face + .5
    return load_mass(v) * (d + beside(v)) / d


def out_of(v) -> float:
    return round(.24 * tool_scale(v), 3)


def r_position(v, base, at):
    """x = 0 stays the frame; the forks' face is ``ahead`` of it."""
    s, a = tool_scale(v), out_of(v)
    L, w, t, h, gap, W, high = fork_size(v)
    lo, hi = round(max(w * 1.3, .22) + .02, 2), round(W - w * 1.3, 2)
    rest = min(hi, max(lo, round(gap, 2)))
    x = round(a - t - .055 * s, 3)
    N, Q, rams = {}, [put("forks", "slides", (W, s, x), base, at)], []
    for q, name in ((1, "left"), (-1, "right")):
        i = f"fork_{name}"
        N[q] = Node(i, f"Fork, {name}", base, plus(at, x, q * rest / 2, .245 * s), "slide", lambda p, _a, q=q: q * (p["spread"] - rest) / 2, (0.0, 1.0, 0.0))
        P = plus(at, a, q * rest / 2)
        Q.append(put("forks", "carrier", (w, s, x - a, t, q), i, P, q))
        Q.append(put("forks", "fork", (L, w, t, h), i, P))
        if v.sleeves == "yes":
            Q.append(put("forks", "sleeve", (sleeves(v), w, t), i, P))
        rams.append(Ram(f"spread_{name}", f"Cylinder of the {name} fork", (base, plus(at, x, -q * (W / 2 - .035), (.245 + q * .046) * s)), (i, plus(at, x, q * (rest / 2 - w * .5), (.245 + q * .046) * s)), .020 * s, (0.0, 0.0, 1.0)))
    if v.guard == "yes":
        Q.append(put("forks", "guard", (W, h + .12 * s, high, .42 * s), base, plus(at, .05 * s)))
    return Rig([Move("spread", "Between the forks", lo, hi, "m", .01, rest)], list(N.values()), Q + load_put(v, base, plus(at, a, 0, 0) if v.load == "none" else plus(at, a + seat(v)[0], 0, seat(v)[2])), rams)


def far_box(v):
    lo, hi = box(v)
    a = out_of(v)
    return (lo[0], lo[1], lo[2]), (hi[0] + a, hi[1], hi[2])


def r_turn(v, base, at):
    s, a = tool_scale(v), out_of(v)
    L, w, t, h, gap, W, _high = fork_size(v)
    r, x = .20 * s, .06 * s
    z = .245 * s
    face = a
    N = Node("fork_ring", "Forks, turning", base, plus(at, face, 0, z), "x", lambda p, _a: p["turn"])
    Q = [put("forks", "ring", (min(W, 1.0 * s), s, r, x, face - t - .066 * s - x), base, at), put("forks", "bars", (W, s, r, 0), "fork_ring", plus(at, face - t, 0, z))]
    Q += pair(v, "fork_ring", plus(at, face))
    return Rig([Move("turn", "Forks turned", -180.0, 180.0)], [N], Q + ([] if v.load == "none" else load_put(v, "fork_ring", plus(at, face + seat(v)[0], 0, seat(v)[2]))))


def turn_box(v):
    lo, hi = far_box(v)
    return lo, hi


BIG = ("lifts", "width", "face", "carriage")
LOADS = ("pallet", "cartons", "bags", "bricks", "blocks", "drums", "ibc", "crate", "reel", "timber", "pipes", "beams", "logs", "big_bag")
SLEEVES = Field("sleeves", "Sleeves that make them longer", (Option("no", "No", 6), Option("yes", "Yes", 1)))
LONG, SPREAD = Number("long", "Length of the forks", .8, 2.4, .05), Number("spread", "Between the forks' middles", .24, 2.2, .01)
GUARD = Field("guard", "Load guard", (Option("yes", "Yes", 4), Option("no", "No", 1)))
MODULES = (
    Shape("forks_35", "Forks", lambda v: Model(F35.forks(v, v.long), boxes=[b for q in BOTH for b in (((v.long, .12, .045), (v.long / 2, q * .28, .0225)), ((.05, .12, .46), (-.025, q * .28, .23)))]), asks=("long",)),
    Shape("forks_17", "Forks", lambda v: Model(T17.forks(v, v.long), boxes=[b for q in BOTH for b in (((v.long, .125, .05), (v.long / 2, q * .565, .025)), ((.05, .125, .60), (-.025, q * .565, .30)))]), asks=("long",)),
    pieces("forks", "Forks", {"fork": d_fork, "sleeve": d_sleeve, "guard": d_guard, "slides": d_slides, "carrier": d_carrier, "ring": d_ring, "bars": d_bars}),
    Tool("forks", "Forks", None, carried="level", weight=6, version=2, asks=BIG, heads=("carriage", "coupler"), box=box, rig=rig, mass=lambda v: .05 * tool_scale(v) if v.sleeves == "yes" else 0.0, least=least, fields=(LONG, SPREAD, GUARD, SLEEVES, carries(*LOADS))),
    Tool("forks_move", "Forks the driver moves in and out", None, carried="level", weight=2, asks=BIG, heads=("carriage", "coupler"), box=far_box, rig=r_position, ahead=out_of, mass=lambda v: .06 * v.lifts, least=lambda v: least(v, .25 * v.lifts), moves=(Move("spread", "Between the forks", .2, 2.3, "m", .01, .56),),
         fields=(LONG, GUARD, SLEEVES, carries(*LOADS))),
    Tool("forks_turn", "Forks that turn round", None, carried="level", weight=1, asks=BIG, heads=("carriage", "coupler"), box=turn_box, rig=r_turn, ahead=out_of, mass=lambda v: .09 * v.lifts, least=lambda v: least(v, .35 * v.lifts), moves=(Move("turn", "Forks turned", -180.0, 180.0),),
         fields=(LONG, SPREAD, SLEEVES, carries("crate", "bricks", "timber", "drums"))))
