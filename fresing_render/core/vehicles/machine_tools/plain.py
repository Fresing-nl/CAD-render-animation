"""The plain tools (task 0891a): forks, a loading and a digging bucket, a hook, and the quick coupler. 0891h makes them and the rest in detail."""
from __future__ import annotations

from ..kit import Model
from ..machines import fork, post
from ..machine_parts import forklift_35 as F35
from ..machine_parts._kit import FRONT, SIDE, back_of, hooks_at, tool_scale, Bench, Coupler, Field, Number, Option, Tool, cast, math, np, pinned, plate, rbox, rounded, tube  # noqa: F401


def fork_size(v) -> tuple:
    """(length, width of a blade, its thickness, the heel's height, between the forks' middles, the guard's width and height)."""
    s = tool_scale(v)
    return (v.long if v.long is not None else 1.2 if v.lifts < 5 else 1.5 if v.lifts < 9 else 2.4), .12 * s ** 1.2, .045 * s, .46 * s, .56 * s, min(v.width * .92, 2.4), 1.05 * s ** .7


def hooked(v, b, name, x=.008, mat="body"):
    """The four hooks a tool hangs on, from ``x`` back to where its holder ends (``back_of``)."""
    s, d, (y, *zs) = tool_scale(v), back_of(v), hooks_at(v)
    b.add(*(rbox(name, mat, (d + x, .06 * s, .10 * s), ((x - d) / 2, q * y, z), .006, 1) for q in (1, -1) for z in zs))


def forks(v):
    b = Bench(v)
    L, w, t, h, gap, wide, high = fork_size(v)
    if v.look == F35.LOOK:
        b.add(*F35.forks(v, L))
    else:
        b.add(*(fork(L, w, t, h, (0, s * gap / 2, 0), "body") for s in (1, -1)))
        hooked(v, b, "FORK HOOK", -t * .8)
    if v.guard == "yes":
        x, W = -.022, wide * .96
        b.add(post("LOAD GUARD", "black", [(x, -W / 2, h - .05), (x, -W / 2, high), (x, W / 2, high), (x, W / 2, h - .05)], .022, .05, (1, 0, 0), .004, .05))
        n = v.pick(7, 7, 3)
        b.add(*(rbox("LOAD GUARD BAR", "black", (.014, .03, high - h + .05), (x, q, (high + h - .05) / 2), .003, 1 if v.near else 0) for q in np.linspace(-W / 2, W / 2, n + 2)[1:-1]))
    b.boxes = [((L, gap + w, t), (L / 2, 0, t / 2)), ((.03, wide, high), (-.03, 0, high / 2))]
    return b.done()


def forks_box(v):
    L, _w, t, h, _g, wide, high = fork_size(v)
    return (-t - .03, -wide / 2, 0.0), (L, wide / 2, high if v.guard == "yes" else h)


def bucket_size(v) -> tuple:
    """(width, height, depth) of a loading bucket."""
    s = tool_scale(v)
    return (v.wide if v.wide is not None else round(v.width + .06, 2)), .95 * s ** .8, 1.02 * s ** .8


def scoop(v, name, W, o, t):
    """A bucket out of its side view, open towards ``o``'s first edge: shell and two cheeks."""
    b = Bench(v)
    P = np.array(o, float)
    n = np.gradient(P, axis=0)
    n = np.stack([-n[:, 1], n[:, 0]], 1) / np.linalg.norm(n, axis=1)[:, None]
    shell = np.concatenate([P, (P + n * t)[::-1]])
    b.add(plate(name, "body", shell, SIDE, -W / 2, W / 2, 0))
    for s in (1, -1):
        b.add(plate(name + " CHEEK", "body", P, SIDE, *sorted((s * (W / 2 - t * .8), s * W / 2)), 0))
    return b, P


def bucket(v):
    """A loading bucket: its back at x = 0, its floor at z = 0, the edge in front."""
    W, H, D = bucket_size(v)
    t = .018 * tool_scale(v)
    a = np.radians(np.linspace(-90, -180, v.pick(10, 6, 3)))
    r = .34 * H
    o = [(D * .80, H), (.02, H * .98), *[(.02 + r + r * math.cos(q), .01 + r + r * math.sin(q)) for q in a[::-1]], (D, .01)]
    b, _P = scoop(v, "BUCKET", W, o, t)
    hooked(v, b, "BUCKET HOOK", .03)
    b.add(*(rbox("BUCKET HOOK", "body", (.05, .05 * tool_scale(v), .46 * H), (.005, s * hooks_at(v)[0], .36 * H), .006, 1) for s in (1, -1)))
    b.add(rbox("BUCKET EDGE", "steel", (.16, W + .02, .022), (D - .04, 0, .011), .004, 1))
    if v.near and v.teeth == "yes":
        n = max(5, round(W / .28))
        b.add(*(rbox("BUCKET TOOTH", "castiron", (.16, .06, .035), (D + .09, y, .017), .008, 1) for y in np.linspace(-W / 2 + .06, W / 2 - .06, n)))
    b.boxes = [((D * .8, W, H * .8), (D * .45, 0, H * .45))]
    return b.done()


def bucket_box(v):
    W, H, D = bucket_size(v)
    return (0.0, -W / 2, 0.0), (D + (.17 if v.teeth == "yes" else .04), W / 2, H)


def dig_size(v) -> tuple:
    """(width, scale) of a digging bucket; scale 1 = a 22 t machine."""
    s = dict(v.n).get("boom", 5.7) / 5.7
    return (v.wide if v.wide is not None else round(1.15 * s, 2)), max(s, .30)


def digging(v):
    """A digging bucket on the stick's end pin at 0, the link's pin above it (``digger_arms.bits``); x points on along the stick, it opens towards
    -z, the driver's side."""
    from ..machine_parts.digger_arms import bits
    W, s = dig_size(v)
    t = .022 * s
    k = bits(s)["ear"]
    a = np.radians(np.linspace(100, 0, v.pick(14, 9, 4)))
    o = [(.15 * s, -.02 * s), (.15 * s, .42 * s), *[(.68 * s + .48 * s * math.cos(q), .02 * s + .52 * s * math.sin(q)) for q in a], (1.17 * s, -.44 * s)]
    b, _P = scoop(v, "BUCKET", W, o, t)
    yw = .222 * s                                                     # outside the rocker on the stick
    for q in (1, -1):
        e = rounded([(-.07 * s, -.07 * s), (.17 * s, -.02 * s), (.34 * s, .30 * s), (.30 * s, .48 * s), (k[0] + .07 * s, k[1] + .06 * s), (k[0] - .07 * s, k[1] + .06 * s)], .06 * s, v.pick(6, 4, 1))
        b.add(plate("BUCKET EAR", "body", e, SIDE, *sorted((q * yw, q * (yw + .03 * s))), 0))
    b.add(pinned(v, "BUCKET PIN", (0, 0, 0), yw + .05 * s, .045 * s), pinned(v, "BUCKET PIN", (k[0], 0, k[1]), yw + .05 * s, .04 * s))
    if v.near:
        n = max(3, round(W / (.26 * s)))
        for y in np.linspace(-W / 2 + .05 * s, W / 2 - .05 * s, n):
            b.add(plate("BUCKET TOOTH", "castiron", [(1.13 * s, -.38 * s), (1.20 * s, -.38 * s), (1.19 * s, -.64 * s)], SIDE, y - .035 * s, y + .035 * s, 0))
    b.boxes = [((.9 * s, W, .8 * s), (.68 * s, 0, .05 * s))]
    return b.done()


def digging_box(v):
    W, s = dig_size(v)
    return (-.07 * s, -W / 2, -.64 * s), (1.20 * s, W / 2, .54 * s)


def hook(v):
    """A hook hanging from its frame on the coupler."""
    b, s = Bench(v), tool_scale(v)
    b.add(rbox("HOOK FRAME", "body", (.55 * s, .16 * s, .16 * s), (.27 * s, 0, .40 * s), .02, 2), *(plate("HOOK FRAME", "body", rounded([(0, .05), (.05, .05), (.36 * s, .33 * s), (.30 * s, .40 * s), (0, .60 * s)], .02, 3), SIDE, q * .20 * s - .012, q * .20 * s + .012, 0) for q in (1, -1)))
    hooked(v, b, "HOOK FRAME", .02)
    b.add(rbox("HOOK FRAME", "body", (.04, .64 * s, .10 * s), (.018, 0, .42 * s), .008, 1), rbox("HOOK FRAME", "body", (.04, .64 * s, .10 * s), (.018, 0, .12 * s), .008, 1))
    x, z = .46 * s, .30 * s
    a = np.radians(np.linspace(100, -160, v.pick(20, 12, 6)))
    b.add(tube("HOOK SHANK", "castiron", [(x, 0, z + .04), (x, 0, z - .07 * s)], .022 * s, 10), tube("HOOK", "castiron", [(x + .058 * s * math.cos(t), 0, z - .13 * s + .058 * s * math.sin(t)) for t in a], .018 * s, v.pick(12, 8, 4)))
    return b.done()


def quick(v):
    """A quick coupler: a frame with two hooks and a lock."""
    b, s = Bench(v), tool_scale(v)
    w = min(.95 * s, v.width * .8)
    hooked(v, b, "COUPLER HOOK", .012, "black")
    b.add(*(rbox("COUPLER", "black", (.075, w, .09 * s), (.045, 0, z), .008, 1) for z in (.10 * s, .42 * s)), *(rbox("COUPLER SIDE", "black", (.07, .035, .44 * s), (.042, q * w * .42, .26 * s), .006, 1) for q in (1, -1)), tube("COUPLER LOCK", "chrome", [(.055, -w * .48, .10 * s), (.055, w * .48, .10 * s)], .016 * s, 10))
    return b.done()


BIG = ("lifts", "width")


def _too_wide(v, wide, most=None, least=0.0) -> list:
    if wide < least - 1e-6:
        return [(f"A bucket of {wide:g} m is too narrow for this arm: at least {least:g} m", ("wide",))]
    most = round(1.35 * v.width + .2, 1) if most is None else most
    return [(f"A bucket of {wide:g} m is too wide for this machine: at most {most:g} m", ("wide",))] if wide > most + 1e-6 else []


MODULES = (
    Tool("forks", "Forks", forks, version=2, weight=6, asks=(*BIG, "look"), heads=("carriage", "coupler"), box=forks_box, mass=lambda v: 0.0, least=lambda v: .85 * v.lifts, fields=(Number("long", "Length of the forks", .8, 2.4, .05), Field("guard", "Load guard", (Option("yes", "Yes", 4), Option("no", "No", 1))))),
    Tool("bucket", "Loading bucket", bucket, weight=2, asks=BIG, heads=("coupler",), box=bucket_box, takes=(1.0, 30.0), fits=lambda v: _too_wide(v, bucket_size(v)[0]), mass=lambda v: .10 * v.lifts, least=lambda v: .5 * v.lifts, digs=False, fields=(Number("wide", "Width of the bucket", 1.0, 4.2, .05), Field("teeth", "Teeth", (Option("no", "No", 2), Option("yes", "Yes", 1))))),
    Tool("digging", "Digging bucket", digging, weight=5, asks=("n", "lifts"), heads=("pins",), box=digging_box, digs=True, fits=lambda v: _too_wide(v, dig_size(v)[0], round(2.1 * dig_size(v)[1], 1), math.ceil(.51 * dig_size(v)[1] * 20) / 20), fields=(Number("wide", "Width of the bucket", .2, 2.0, .05),)),
    Tool("hook", "Hook", hook, weight=1, asks=("lifts",), heads=("coupler",), box=lambda v: ((0.0, -.22 * tool_scale(v), .05), (.56 * tool_scale(v), .22 * tool_scale(v), .6 * tool_scale(v))), mass=.15, least=lambda v: .5 * v.lifts),
    Coupler("quick", "Quick coupler", quick, asks=BIG, ahead=lambda v: .085 + back_of(v), heads=("coupler",), mass=.12))
