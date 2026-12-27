"""The shovel's arms on a backhoe loader (task 0891f): one on each side of the hood, bent down in front, each with its own rocker and tilting cylinder
just inside it, the lifting cylinder right under it. The same movement as a wheel loader's (``loader_arms.py``), twice instead of once in the middle."""
from __future__ import annotations

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, pick, rounded
from ..kit import Model
from ._kit import SIDE, back_of, hooks_at, Arm, Move, Node, Number, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, plate, rbox, tube
from .loader_arms import pin

UP = 62.0                                                            # how steep the arms stand, right up
IN = .086                                                            # the rockers' plane lies this far inside the arms' middles


def reach(v) -> tuple:
    """(length of the arms, their lowest angle, their highest, how they drive)."""
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    L = math.hypot(px - x, z - pz)
    return L, -math.degrees(math.asin((z - min(.17, pz - .004)) / L)), math.degrees(math.asin(min(.95, (v.height - z) / L))), -math.degrees(math.asin((z - pz) / L))


def work(v):
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    most = math.floor((z + math.hypot(px - x, z - pz) * math.sin(math.radians(UP))) * 20) / 20
    if v.height is None:
        return {"height": most}, []
    bad = [] if z + .30 <= v.height <= most + .005 else [(f"These arms lift the bucket's pin to between {z + .30:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
    return {"height": min(most, max(z + .30, v.height))}, bad


def rig(v, base) -> Rig:
    (x, _y, z), (L, down, up, rest), out = v.arm, reach(v), pin(v)[2]
    s = L / 2.45
    w = v.arm_wide / 2
    yi = w - IN * s
    tip = (x + L, 0.0, z)
    m = (x + .60 * L, 0.0, z + .16 * s)
    low, high = (m[0] + .02 * s, 0.0, m[2] - .23 * s), (m[0] - .04 * s, 0.0, m[2] + .30 * s)
    ear = (tip[0] - .15 * s, 0.0, tip[2] + .32 * s)
    bar = math.hypot(ear[0] - low[0] - .04 * s, ear[2] - low[2])
    nodes = [Node("arms", "Lifting arms", base, (x, 0.0, z), "y", lambda p, at: p["raise"]), Node("bucket", "Tool", "arms", tip, "y", lambda p, at: p["tip"] - p["raise"]),
             Node("rocker", "Rockers", "arms", m, "y", lambda p, at: linked(m, low, at("bucket", ear, "arms"), bar, -1)),
             Node("bar", "Links", "rocker", low, "y", lambda p, at: angle_xz(at("bucket", ear, "rocker") - np.array(low)))]
    puts = [Put("hoe_arms", {"long": round(L, 3), "wide": round(2 * w, 3), "high": round(.24 * s, 3), "thick": round(.075 * s, 3), "part": round(.60 * L, 3), "bend": round(min((v.nose - x + .11 * s) / math.cos(math.radians(rest)), .90 * L), 3), "klass": v.klass}, "arms", (x, 0.0, z), "arm"),
            Put("hoe_ears", {"wide": round(2 * w, 3), "track": round(yi + .031 * s, 3), "sizes": (round(ear[0] - tip[0], 4), round(ear[2] - tip[2], 4)), "r": round(.042 * s, 3), "long": round(out - back_of(v), 3), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - .15, 3)}, "bucket", tip, "arm")]
    for q in BOTH:
        puts += [Put("hoe_rocker", {"sizes": (round(low[2] - m[2], 4), round(high[2] - m[2], 4), round(low[0] - m[0], 4), round(high[0] - m[0], 4)), "wide": round(.028 * s, 3), "r": round(.040 * s, 3)}, "rocker", (m[0], q * yi, m[2]), "arm", (1, q)),
                 Put("hoe_link", {"long": round(bar, 4), "wide": round(.028 * s, 3), "r": round(.036 * s, 3)}, "bar", (low[0], q * (yi + .031 * s), low[2]), "arm", (1, q))]
    side = ((1, "left"), (-1, "right"))
    rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, (x - .03 * s, q * w, z - .41 * s)), ("arms", (x + .43 * L, q * w, z - .11 * s)), .050 * s) for q, t in side]
    rams += [Ram(f"tip_{t}", f"Tipping cylinder, {t}", (base, (x - .02 * s, q * (yi - .046 * s), z + .10 * s)), ("rocker", (high[0], q * (yi - .046 * s), high[2])), .040 * s) for q, t in side]
    lines = [hose(f"arm_hose_{k + 1}", "Hose to the arms", base, (base, (x - .07 * s, (w + .049 * s) * (1 - 2 * k), z - .22 * s)), (0, 0, 1), ("arms", (x + .16 * L, (w + .052 * s) * (1 - 2 * k), z + .02 * s)), (-1, 0, -.2), .011, 1.10) for k in range(2)]
    moves = [Move("raise", "Arms at", round(down, 1), round(up, 1), "°", .5, round(rest, 1)), MOVES[1]]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (tip[0] + out, 0.0, tip[2] - .15)), [("arms", (x + L, 0.0, z)), ("rocker", (high[0], 0.0, high[2]))])


MOVES = (Move("raise", "Arms at", -60.0, 66.0, "°", .5, -30.0), Move("tip", "Bucket tipped back", -45.0, 33.0, "°", 1.0, 30.0))


@drawn
def arms(v):
    """Both arms from the pin at 0 to the bucket's pin at (``long``, 0), bent down in front of the wheels; the tube between them at ``bend``."""
    L, h, w, t = v.long, v.high, v.wide / 2, v.thick / 2
    s = h / .24
    k_ = L / 2.43                                                     # drawn from a real one, 2.43 m from pin to pin: an elbow a quarter along, then straight down to the bucket
    o = rounded([(-.42 * h, -.41 * h), (.25 * k_, -.10 * k_), (.69 * k_, .150 * k_), (1.45 * k_, .085 * k_), (2.10 * k_, -.39 * h), (L + .38 * h, -.39 * h), (L + .38 * h, .39 * h), (2.06 * k_, .185 * k_), (1.25 * k_, .385 * k_), (.60 * k_, .455 * k_), (.07 * k_, .41 * h), (-.42 * h, .41 * h)],
                [.41 * h, .4 * s, .5 * s, .8 * s, .5 * s, .39 * h, .39 * h, .8 * s, 1.2 * s, .11 * s, .4 * s, .41 * h], pick(16, 8, 1))
    out = []
    for q in BOTH:
        out.append(X.slab("LIFT ARM", "body", o, SIDE, q * w - t, q * w + t, pick(.006, 0, 0), seg=1))
        for y in (-.060 * s, .060 * s) if X.near() else ():                               # the ears the lifting cylinder pushes on
            out.append(X.slab("CYLINDER EAR", "body", rounded([(.43 * L - .17 * s, .90 * h), (.43 * L - .06 * s, -.17 * s), (.43 * L + .06 * s, -.17 * s), (.43 * L + .17 * s, .90 * h)], [.01, .055 * s, .055 * s, .01], pick(6, 2, 1)), SIDE, q * w + y - .008 * s, q * w + y + .008 * s, pick(.003, 0, 0), seg=1))
        if X.near():
            out.append(rbox("CYLINDER EAR", "body", (.30 * s, .136 * s, .014 * s), (.43 * L, q * w, .86 * h), 0, 0))
        else:
            continue
        for x, z, r in ((0, 0, .090 * s), (L, 0, .080 * s)):
            out += X.boss("ARM EYE", (x, q * w, z), t + .010 * s, r)
        out += X.pin("ARM PIN", (0, q * w, 0), t + .026 * s, .040 * s, q, 60, side=(q,)) + X.pin("BUCKET PIN", (L, q * w, 0), t + .026 * s, .036 * s, q, 170, side=(q,)) + X.pin("CYLINDER PIN", (.43 * L, q * w, -.11 * s), .085 * s, .030 * s, 0, side=(q,))
        out += X.pin("ROCKER PIN", (v.part, q * (w - .03 * s), .16 * s), t + .06 * s, .034 * s, 0, side=(q,))
        zl = .45 * h
        out += X.few(X.pipe([(.20 * L, q * (w - t - .016), zl), (.36 * L, q * (w - t - .016), .62 * h), (.44 * L, q * (w - t - .016), .75 * h)], .009, .08))
        tt = X.bold(f"FR {v.klass}", .115 * k_) if K.close() else []            # its name, level when the arms are down
        if tt:
            a, b_ = min(p.V[:, 0].min() for p in tt), max(p.V[:, 0].max() for p in tt)
            wall = K.against((1.03 * k_, q * (w + t + .0008), .215 * k_), (0, q, 0), (.05, 0, 1.0))
            out += [p.moved(t=(-(a + b_) / 2, 0, 0)).moved(*wall) for p in tt]
    x, r = v.bend, .058 * s
    out.append(X.turned("CROSS TUBE", "body", [(r * .8, -w + t - .002), (r, -w + t - .002), (r, w - t + .002), (r * .8, w - t + .002)], pick(30, 12, 6)).moved(t=(x, 0, -.10 * h)))
    M = Model(X.flat(out))
    M.far = [plate("LIFT ARM", "body", [(-.3 * h, -.3 * h), (L + .3 * h, -.3 * h), (L + .3 * h, .3 * h), (.6 * L, 1.2 * h), (-.3 * h, .3 * h)], SIDE, q * w - t, q * w + t, 0) for q in BOTH]
    return M


@drawn
def rocker(v):
    """One rocker: a single thick plate with a cast eye at its three pins."""
    r, (z0, z1, x0, x1) = v.r, v.sizes
    h = v.wide / 2
    n = pick(9, 5, 1)
    o = rounded([(x0 - 1.4 * r, z0 - 1.4 * r), (x0 + 1.4 * r, z0 - 1.4 * r), (2.0 * r, 0), (x1 + 1.4 * r, z1 + 1.4 * r), (x1 - 1.4 * r, z1 + 1.4 * r), (-2.0 * r, 0)], [1.35 * r, 1.35 * r, 4 * r, 1.35 * r, 1.35 * r, 4 * r], n)
    out = [X.slab("ROCKER", "body", o, SIDE, -h, h, pick(.005, .003, 0), seg=pick(2, 1, 1))]
    if X.near():
        for (x, z), q in (((x0, z0), 1), ((x1, z1), 1)):
            out += X.pin("ROCKER PIN", (x, -h * 1.2, z), 2.6 * h, .62 * r, -1, 90 if z > 0 else -90, side=(-1,))
    return Model(X.flat(out))


@drawn
def link(v):
    """The link from a rocker to the bucket: a flat bar with an eye at each end."""
    L, r, h = v.long, v.r, v.wide / 2
    o = rounded([(-1.35 * r, -1.35 * r), (1.0 * r, -1.35 * r), (2.6 * r, -.85 * r), (L - 2.6 * r, -.85 * r), (L - 1.0 * r, -1.35 * r), (L + 1.35 * r, -1.35 * r), (L + 1.35 * r, 1.35 * r), (L - 1.0 * r, 1.35 * r), (L - 2.6 * r, .85 * r), (2.6 * r, .85 * r), (1.0 * r, 1.35 * r), (-1.35 * r, 1.35 * r)],
                [1.3 * r, .8 * r, 1.5 * r, 1.5 * r, .8 * r, 1.3 * r, 1.3 * r, .8 * r, 1.5 * r, 1.5 * r, .8 * r, 1.3 * r], pick(8, 3, 1))
    return Model([X.slab("LINK", "body", o, SIDE, -h, h, pick(.004, 0, 0), seg=1)])


@drawn
def ears(v):
    """What is welded to the bucket or the coupler: a pair of plates at each arm, one inside for the link, a plate that joins them."""
    r, (x, z), w = v.r, v.sizes, v.wide / 2
    n, xe, out = pick(7, 3, 1), v.long - .02, []
    for q in BOTH:
        for y, up in ((w + 1.55 * r, 0), (w - 1.55 * r - .004, 0), (v.track, 2), ):
            if up:
                y = v.track - .70 * r
            o = [(x - 1.35 * r, z * .55), (xe, .5 * r), (xe, z * .95), (x + 1.35 * r, z + 1.35 * r), (x - 1.35 * r, z + 1.35 * r)] if up else [(-1.7 * r, -1.7 * r), (xe, -2.6 * r), (xe, 3.6 * r), (-1.7 * r, 1.7 * r)]
            rr = [.6 * r, .01, .01, 1.3 * r, 1.3 * r] if up else [1.65 * r, .01, .01, 1.65 * r]
            out.append(X.slab("BUCKET EAR", "castiron", rounded(o, rr, n), SIDE, *sorted((q * (y - .28 * r), q * (y + .28 * r))), pick(.003, 0, 0), seg=1))
        out += X.pin("BUCKET PIN", (x, q * (v.track - 1.0 * r), z), 1.25 * r, .55 * r, -q, 120, side=(-q,)) if X.near() else []
    lo, hi = -(v.r + .05), max(v.high, v.r + .05)
    out.append(rbox("EAR PLATE", "castiron", (.025, 2 * max(w + 2 * r, v.bend), hi - lo), (v.long - .0125, 0, (hi + lo) / 2 - .02), pick(.003, 0, 0), pick(1, 0, 0)))
    out += [rbox("EAR PLATE", "castiron", (.025, 3 * r, max(z * .95 - hi, 0) + .04), (v.long - .0125, q * (v.track - .70 * r), (max(z * .95, hi) + hi - .04) / 2), 0, 0) for q in BOTH]
    return Model(X.flat(out))


MODULES = (
    Arm("hoe_loader", "Shovel arms beside the hood", None, asks=("arm", "arm_wide", "face", "nose", "tyre_r", "lifts", "klass"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",),
        stands={"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": .8, "tip": (-30.0,)}}, fields=(Number("height", "Bucket's pin up to", 1.5, 4.5, .05),)),
    Shape("hoe_arms", "Shovel arms", arms, version=2, asks=("long", "wide", "high", "thick", "part", "bend", "klass")), Shape("hoe_rocker", "Rocker", rocker, asks=("sizes", "wide", "r")),
    Shape("hoe_link", "Link", link, asks=("long", "wide", "r")), Shape("hoe_ears", "Bucket ears", ears, asks=("sizes", "wide", "track", "r", "long", "bend", "high")))
del tube
