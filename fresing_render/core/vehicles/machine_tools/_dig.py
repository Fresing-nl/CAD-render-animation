"""What the attachments of excavators are drawn with (task 0908e): real sizes by the machine's weight (``by``), the head plate, as many hoses as a tool
needs (``fed``), drums with picks, housings, what goes to and fro. A digger's tool frame: 0 = the pin at the stick's end, x on along the stick, z the way
the bucket's link sits; most pieces are drawn from the front of the head plate instead (``front``): u = on along the stick, y = across, w = z from its middle.
Sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from dataclasses import replace

from ._kit import (BOTH, OIL, Bench, Field, FRONT, Line, Move, Node, Number, Option, Put, Ram, Rig, SIDE, TOP, Tool, WEAR, bits, bright, carries, cross, dig_scale, ears, hose, level, load_mass, load_put, lugs, m3, math, np,       # noqa: F401
                   nut, pieces, pinned, plate, plumb, plus, prism, put, rbox, revolve, ring, rounded, solid, tube)
from .buckets import dig_view, offset, shell, tooth                                                                               # noqa: F401
from .digger_tools import HANG, HEAD, MID, hanger, mid, oil                                                                       # noqa: F401
from .digger_tools import T as _T

FACE = HEAD + .027                      # the front of the head plate, metres along the stick at scale 1
TURN = Move("turn", "Tool turned", -180.0, 180.0)
HOSE = .055                             # metres between two hoses beside each other, at scale 1
FREE = ("n", "lifts")
OUT_FRONT = (("raise", 45.0), ("stick", -110.0), ("curl", -70.0))      # what hangs long and wide: further out, clear of legs and tracks
HIGH = (("raise", 47.0),)                # what hangs deep, or stands far out below: carried higher


def by(v, *rows, step=.01) -> float:
    """A real size for this machine: ``rows`` = (tonnes, metres), between them in proportion."""
    t = np.array(rows, float)
    x = float(np.interp(math.log(max(v.lifts, .5)), np.log(t[:, 0]), t[:, 1]))
    return round(round(x / step) * step, 4)


def wide(v, *rows, step=.05) -> float:
    """The width asked for, else the usual one."""
    return v.wide if v.wide is not None else by(v, *rows, step=step)


def between(*rows, most=1.35, least=.6, what="It"):
    """``Tool.fits``: a width far from what machines of this weight carry."""
    def fits(v):
        if v.wide is None:
            return ()
        w = by(v, *rows)
        lo, hi = math.floor(w * least * 20) / 20, math.ceil(w * most * 20) / 20
        if v.wide < lo - 1e-6:
            return ((f"{what} of {v.wide:g} m is too narrow for this machine: at least {lo:g} m", ("wide",)),)
        return ((f"{what} of {v.wide:g} m is too wide for this machine: at most {hi:g} m", ("wide",)),) if v.wide > hi + 1e-6 else ()
    return fits


def front(at, s, u=0.0, y=0.0, w=0.0) -> tuple:
    """A point from the middle of the head plate's front."""
    return plus(at, FACE * s + u, y, mid(s) + w)


def T(i, label, rig, box, *, weight=1.0, moves=(), fields=(), needs=(), takes=(0.0, 1e9), fits=lambda v: (), mass=None, tip=None, tip_on="", points=(1.0, 0.0, 0.0), asks=FREE, under=1e9, starts=(), gripper=True):
    """A digger's tool. ``under`` = the biggest machine (t) on which it also goes under something that tilts and turns; ``gripper`` = also beside a gripper there."""
    if not gripper:
        needs = (*needs, ("-grips", f"{label}: the gripper would be in its way; take the plain quick coupler under what tilts and turns"))
    if under <= 0:
        needs = (*needs, ("-tilts", f"{label}: too heavy, or too hungry for oil, to hang under something that tilts or turns; it goes on the stick or its coupler"))
    elif under < 1e8:
        fits = _both(fits, label, under)
        asks = (*asks, "tilt")
    return replace(_T(i, label, rig, box, weight, moves, fields, needs), takes=takes, fits=fits, tip=tip, tip_on=tip_on, points=points, asks=asks, starts=starts, **({"mass": mass} if mass is not None else {}))


def _both(fits, label, under):
    def got(v):
        bad = tuple(fits(v))
        if getattr(v, "tilt", "none") != "none" and v.lifts > under + 1e-6:
            bad += ((f"{label}: under something that tilts or turns only on machines up to {under:g} t; on this one it hangs on the stick or its coupler", ("tilt",)),)
        return bad
    return got


def boxed(u0, u1, y, w0, w1):
    """A box round a tool on the head plate: along the stick, to each side, across (metres, functions of ``v`` or numbers), from the plate's front."""
    def f(q, v):
        return q(v) if callable(q) else q

    def box(v):
        s = dig_scale(v)
        a, m = FACE * s, mid(s)
        return (min(-.10 * s, a + f(u0, v)), -max(f(y, v), .26 * s), m + min(f(w0, v), -.25 * s)), (a + f(u1, v), max(f(y, v), .26 * s), m + max(f(w1, v), .25 * s))
    return box


def hanging(v):
    """The box of what hangs plumb: only its head; the rest swings clear."""
    s = dig_scale(v)
    return (-.3 * s, -.3 * s, -.3 * s), (.3 * s, .3 * s, .3 * s)


# --------------------------------------------------------------------------------------------- hoses
def rows(n: int, drain: bool) -> list:
    """Where its hoses run, metres to the side at scale 1, and how thick: a pair each side by side; the drain is thinner."""
    out = [(q * (.33 + HOSE * k), 1.0) for k in range((n + 1) // 2) for q in BOTH][:n]
    return out + ([(.33 + HOSE * ((n + 1) // 2), .62)] if drain else [])


def d_plugs(v):
    """Where the hoses end: a block on each end of the head plate with a union for every one; 0 = the plate's middle."""
    b, (s, n, drain) = Bench(v), v.sizes
    r = .016 * max(s, .6)
    R = rows(int(n), bool(drain))
    for q in BOTH:
        ys = [abs(y) for y, _k in R if y * q > 0]
        if not ys:
            continue
        a, e = .235 * s, max(ys) * s + 1.7 * r
        b.add(rbox("OIL BLOCK", "castiron", (3.0 * r, e - a, 2.6 * r), (0, q * (a + e) / 2, -.6 * r), .003, 1))
    b.add(*(tube("HOSE UNION", "steel", [(0, y * s, 0), (0, y * s, 1.9 * r)], r * 1.35 * k, v.pick(6, 6, 4)) for y, k in R))
    return b.done()


def d_clips(v):
    """What holds them at the stick (or at the lower side of what tilts and turns: ``slim`` = how near the middle it begins), 0 = its middle there."""
    b, (s, n, drain, slim) = Bench(v), v.sizes
    r = .016 * max(s, .6)
    R = rows(int(n), bool(drain))
    for q in BOTH:
        ys = [abs(y) for y, _k in R if y * q > 0]
        if ys:
            e = max(ys) * s
            b.add(rbox("HOSE BRACKET", "black", (.034 * s, e - slim * s, .02 * s), (-.035 * s, q * (e + slim * s) / 2, 0), .003, 1))
    b.add(*(rbox("HOSE CLIP", "castiron", (.07 * s, 3.2 * r, 3.2 * r), (-.030 * s, y * s, 0), .004, 1) for y, _k in R))
    return b.done()


def fed(rig, n: int = 2, drain: bool = False):
    """A rig with its hoses: ``n`` = how many bring and take the oil, ``drain`` = a thin one more. Under something that tilts and turns two come out of its
    lower side (``digger_tools.oil``), whatever the tool would take on the stick."""
    def made(v, base, at):
        R, s = rig(v, base, at), dig_scale(v)
        on, back, up = oil(base)
        still = on == "stick"
        k, d = (n, drain) if still else (2, False)
        lines = [hose(f"tool_hose_{i + 1}", "Drain hose of the tool" if t < 1 else "Hose to the tool", on, (on, plus(at, -back * s, y * s, up * s)), (1, 0, 0), (base, plus(at, (HEAD + .02) * s, y * s, mid(s) + 1.9 * .016 * max(s, .6) - .010)), (0, 0, 1), round(.016 * max(s, .6) * t, 4), 1.04)
                 for i, (y, t) in enumerate(rows(k, d))]
        Q = [put("dig_parts", "plugs", (s, k, int(d)), base, plus(at, (HEAD + .02) * s, 0, mid(s)))]
        if still:
            Q.append(put("dig_parts", "clips", (s, k, int(d), .168), on, plus(at, -back * s, 0, up * s)))
        return Rig(R.moves, list(R.nodes.values()), [*R.puts, *Q], R.rams, [*R.lines, *lines], R.head, R.marks, R.feels, R.groups)
    return made


# --------------------------------------------------------------------------------------------- heads and bodies
def plain(s, base, at) -> Put:
    """0891h's head plate: two ears on the pins, a plate across."""
    return put("digger_tools", "plain", (s,), base, at)


def turner(s, base, at, r=.24, long=.17) -> tuple:
    """A head plate with a ring that turns: (its Put, how far along the stick the ring ends)."""
    x = round((HEAD + .02 + long) * s, 3)
    return put("digger_tools", "turnhead", (s, r * s, x), base, at), x


def bucket_ears(b, s, mat="body", y=.222, t=.035):
    """A bucket's two ears on the stick's and the link's pin."""
    v, k = b.v, bits(s)["ear"]
    e = rounded([(-.07 * s, -.07 * s), (.17 * s, -.04 * s), (.40 * s, .36 * s), (.44 * s, .50 * s), (k[0] + .09 * s, k[1] + .075 * s), (k[0] - .07 * s, k[1] + .06 * s)], .06 * s, v.pick(6, 4, 1))
    for q in BOTH:
        b.add(plate("BUCKET EAR", mat, e, SIDE, *sorted((q * y * s, q * (y + t) * s)), .003 if v.close else 0))
        if v.near:                                                    # the hard ring round each pin
            b.add(*(tube("EAR BOSS", "castiron", [(px, q * (y + t - .004) * s, pz), (px, q * (y + t + .014) * s, pz)], .068 * s, v.pick(20, 12, 5)) for px, pz in ((0, 0), k)))
    b.add(pinned(v, "BUCKET PIN", (0, 0, 0), (y + t + .025) * s, .045 * s), pinned(v, "BUCKET PIN", (k[0], 0, k[1]), (y + t + .025) * s, .04 * s))


def sheet(P, t):
    """The outline of a bent sheet along ``P``, ``t`` thick to its left."""
    return np.concatenate([np.asarray(P, float), offset(P, t)[::-1]])


def bent(b, name, mat, P, t, half, y=0.0):
    """That sheet from side to side."""
    b.add(plate(name, mat, sheet(P, t), SIDE, y - half, y + half, 0))


def cheeks(b, name, mat, o, half, t, bevel=.004, holes=()):
    """Two plates of one outline, their outer sides ``half`` from the middle."""
    b.add(*(plate(name, mat, o, SIDE, *sorted((q * (half - t), q * half)), bevel if b.v.near else 0, holes=holes if b.v.near else ()) for q in BOTH))


def frame(b, s, half, u1, hi=.26, mat="black", t=.028, u2=None):
    """The bracket under the head plate: a foot plate and two gussets out to ``half`` (metres), ``u1`` long."""
    v = b.v
    b.add(rbox("TOOL FOOT", mat, (.030 * s, 2 * max(half, .22 * s) + .03 * s, 2 * hi * s), (.015 * s, 0, 0), .006 * s, 1))
    o = rounded([(.02 * s, -hi * s * .96), (u1, -hi * s * .45), (u1, hi * s * .45), (.02 * s, hi * s * .96)], .05 * s, v.pick(5, 3, 1))
    b.add(*(plate("TOOL GUSSET", mat, o, SIDE, *sorted((q * (half - t * s), q * half)), .003 if v.near else 0) for q in BOTH))
    if v.close:
        b.add(*(nut((.030 * s, y, w), .020 * s) for y in np.linspace(-max(half, .22 * s) + .05 * s, max(half, .22 * s) - .05 * s, 4) for w in (-hi * s * .82, hi * s * .82)))


def motor(b, at, r, long, axis="y", side=1, mat="castiron"):
    """An oil motor: a round body with its cover, bolts and two ports; from ``at`` on along the axis."""
    v = b.v
    P = [(0, 0), (r, 0), (r, long * .62), (r * .86, long * .66), (r * .86, long * .94), (r * .74, long), (0, long)]
    R = {"x": np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]]), "y": np.eye(3), "z": np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])}[axis] @ np.diag([1.0, side, side])
    out = [revolve("OIL MOTOR", mat, P, v.pick(28, 16, 7))]
    if v.near:
        out += [rbox("MOTOR PORT", "steel", (r * .30, r * .34, r * .30), (e * r * .42, long * .78, r * .95), .003, 1) for e in BOTH]
    if v.close:
        out += [nut((r * .84 * math.cos(a), long * .66, r * .84 * math.sin(a)), r * .10, "y") for a in np.radians(range(0, 360, 60))]
    b.add(*(p.moved(R).moved(t=at) for p in out))


def spun(at, axis) -> np.ndarray:
    """The turn that brings a round thing drawn about y to the axis."""
    return {"y": np.eye(3), "x": np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.0]]), "z": np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])}[axis]


def about(a):
    """A turn about y."""
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def picks(b, name, mat, r, y0, y1, n, turns, make, near_only=True):
    """``n`` of ``make()`` (a list of parts drawn standing out along +x at r = 0) set round a drum about y in a spiral of ``turns`` turns."""
    if near_only and not b.v.near:
        return
    for i in range(n):
        t = (i + .5) / n
        a = 2 * math.pi * (turns * t + (i % 2) * .5)
        b.add(*(p.moved(about(a) @ np.eye(3)).moved(t=(r * math.cos(a), y0 + (y1 - y0) * t, -r * math.sin(a))) for p in make()))


def pick(v, k, tip="steel"):
    """A round pick in its holder, standing out along x and leaning a little; ``k`` = its length."""
    n = v.pick(8, 6, 4)
    return [rbox("PICK HOLDER", "castiron", (.70 * k, .52 * k, .60 * k), (.10 * k, 0, 0), .06 * k, 1), revolve("PICK", tip, [(0, .20 * k), (.17 * k, .20 * k), (.20 * k, .55 * k), (.10 * k, .72 * k), (.05 * k, k), (0, k)], n, "x").moved(np.array([[.90, 0, .43], [0, 1, 0], [-.43, 0, .90]]))]


def spin(label: str, name: str = "spin") -> Move:
    return Move(name, label, -180.0, 180.0)


def turning(i, name, on, at, axis="y", move="spin", way=1.0) -> Node:
    """A part that turns round and round with a number of the pose."""
    return Node(i, name, on, tuple(at), axis, lambda p, _a: way * p[move])

