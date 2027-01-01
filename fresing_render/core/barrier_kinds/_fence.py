"""What several fences share: posts, boards that go with the years, rails, wires (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import _kit


def sunk(run) -> float:
    """m a post has sunk or risen."""
    return 0.0 if run.far else 0.055 * max(0.0, run.age - 0.35)


def posts(run, B, thick, over, look, deep: float = 0.3, round_: bool = False, off: float = 0.0, cap: bool = False, lean: float = 1.0,
          every=None, high=None) -> None:
    """The posts of the fields ``B``: ``thick`` m, ``over`` m higher than the fence, ``off`` m to its right. Old ones lean."""
    i, u = run.posts(B)
    if every is not None:
        i, u = i[every], u[every]
    n = len(i)
    a = 0.13 * lean * max(0.0, run.age - 0.4) if not run.far else 0.0
    tilt = a * run.rng.normal(0, 0.5, n) * (1.0 + 2.0 * (run.rng.random(n) < 0.12))
    hp = (run.h if high is None else high) + over
    if round_:
        way = np.stack([np.column_stack([u - tilt * 0, u * 0 - deep, u * 0 + off]), np.column_stack([u - np.sin(tilt) * hp, u * 0 + hp, u * 0 + off])], 1)
        run.wire(B, i, way, thick / 2, look, 12 if run.close else 6 if not run.far else 4, cap=not run.far)
        return
    k = thick / 2
    slant = tilt * hp * run.rng.uniform(-1, 1, n)
    run.box(B, i, u - k, u + k, -deep, hp, off - k, off + k, look, turn=tilt, about=(u, np.zeros(n)), slant=slant)
    if cap and not run.far:                                 # a small roof on each
        run.box(B, i, u - k - 0.012, u + k + 0.012, hp, hp + 0.022, off - k - 0.012, off + k + 0.012, look, turn=tilt, about=(u, np.zeros(n)),
                slant=slant, bottom=True)


def share(run, B, wide: float, gap: float, u0=0.0, u1=0.0) -> tuple:
    """Upright pieces ``wide`` m with ``gap`` m between: (their fields, their starts, their width) over all fields."""
    L = B.L - u0 - u1
    n = np.maximum(1, np.round(L / (wide + gap)).astype(int))
    i = np.repeat(B.all, n)
    k = np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
    p = (L / n)[i]
    return i, u0 + k * p + (p - p * wide / (wide + gap)) / 2, p * wide / (wide + gap)


def fate(run, n: int, loose: float = 1.0) -> tuple:
    """What the years did to ``n`` boards: (still there, turned by (rad), its own age or the fence's)."""
    a = run.age
    r = run.rng.random((3, n))
    there = r[0] >= (0.10 * max(0.0, a - 0.5) * loose if not run.far else 0.0)
    turn = np.where(r[1] < 0.22 * max(0.0, a - 0.45) * loose, run.rng.normal(0, 0.05, n), run.rng.normal(0, 0.003, n)) if not run.far else np.zeros(n)
    fresh = r[2] < 0.09 * min(1.0, max(0.0, a - 0.3) * 3) * loose    # one that was put in new: it has not gone grey yet
    return there, turn, np.where(fresh, a * 0.12, np.clip(a + run.rng.normal(0, 0.07, n) * a, 0, 1))


def rails(run, B, heights, high, deep, look, off: float = 0.0, sag: float = 1.0, tone=None,
          inset=0., reverse=False) -> None:
    """Level rails from post to post at ``heights`` (their middles)."""
    for v in heights:
        n = B.n
        drop = -0.05 * sag * max(0.0, run.age - 0.5) * run.rng.random((n, 2)) if not run.far else np.zeros((n, 2))
        there, _t, age = fate(run, n, 0.5 * sag)
        i = B.all[there]
        end = np.minimum(B.L[i] * .25, inset)
        for centre in ((off, -off) if reverse else (off,)):
            run.box(B, i, end, B.L[i] - end, v - high / 2, v + high / 2, centre - deep / 2, centre + deep / 2,
                    look, lift=drop[there], age=age[there], bottom=True, tone=tone)


def strands(run, B, heights, r, look, sag: float = 0.02, off: float = 0.0, barbs: float = 0.0) -> None:
    """Wires from post to post; ``barbs`` m from barb to barb (0 = smooth)."""
    k = 2 if run.far else 7 if run.close else 4
    q = np.linspace(0, 1, k)
    for v in heights:
        s = (sag * (0.4 + 2.5 * run.age) * run.rng.uniform(0.6, 1.3, B.n))[:, None] * 4 * q * (1 - q) * np.minimum(B.L / 3.0, 1.5)[:, None]
        way = np.stack([B.L[:, None] * q, v - s, np.full((B.n, k), off)], -1)
        run.wire(B, B.all, way, r, look, tone=np.full(B.n, 0.4))
        if barbs and not run.far:
            n = np.maximum(1, (B.L / (barbs if run.close else 2 * barbs)).astype(int))
            i = np.repeat(B.all, n)
            f = (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n) + 0.5) / n[i]
            c = np.column_stack([B.L[i] * f, v - (s.max(1)[i]) * 4 * f * (1 - f), np.full(len(i), off)])
            for dx, dy, dz in ((0.004, 0.013, 0.010), (-0.004, 0.012, -0.011)):
                run.wire(B, i, np.stack([c - [dx, dy, dz], c + [dx, dy, dz]], 1), 0.0011 if run.close else 0.0018, look, 3)


def boards_up(run, B, look, wide, gap, lo, hi, w0, w1, top: str = "flat", loose: float = 1.0) -> None:
    """Upright boards between two heights. ``top``: flat, "point" (a picket), "dog" (corners cut), "round"."""
    i, u, b = share(run, B, wide, gap)
    there, turn, age = fate(run, len(i), loose)
    i, u, b, turn, age = i[there], u[there], b[there], turn[there], age[there]
    v0, v1 = lo + run.rng.normal(0, 0.004, len(i)), hi + run.rng.normal(0, 0.004, len(i)) * (1 + 3 * run.age)
    o = np.zeros(len(i)) if run.far else run.rng.uniform(0, 0.0025, len(i))                 # (two loose ones never lie in one plane)
    w0, w1 = w0 + o, w1 + o
    if top == "flat" or run.far:
        run.box(B, i, u, u + b, v0, v1, w0, w1, look, turn=turn, about=(u + b / 2, v1 - 0.25), age=age)
        return
    x = {"point": [(1, -0.6), (0.5, 0.0)], "dog": [(1, -0.28), (0.74, 0.0), (0.26, 0.0)],
         "round": [(1, -0.40), (0.86, -0.13), (0.5, 0.0), (0.14, -0.13)]}[top]
    cut = [(0, None), (1, None), *x, (0, x[0][1])]
    o = np.empty((len(i), len(cut), 2))
    for k, (f, v) in enumerate(cut):
        o[:, k, 0] = u + b * f
        o[:, k, 1] = v0 if v is None else v1 + v * b
    run.plate(B, i, o, w0, w1, look, turn=turn, about=(u + b / 2, v1 - 0.25), age=age)


def boards_along(run, B, look, high, gap, lo, hi, w0, w1, over=None, loose: float = 1.0) -> None:
    """Lying boards from post to post; ``over``: how far (m) each laps the one below (weatherboard)."""
    n = max(1, int(round((hi - lo) / (high + gap))))
    p = (hi - lo) / n
    i = np.repeat(B.all, n)
    k = np.tile(np.arange(n), B.n)
    there, _turn, age = fate(run, len(i), loose)
    i, k, age = i[there], k[there], age[there]
    lift = run.rng.normal(0, 0.004, (len(i), 2)) * (1 + 3 * run.age)
    v = lo + k * p
    o = np.zeros(len(i)) if run.far else run.rng.uniform(0, 0.0025, len(i))
    run.box(B, i, 0.004, B.L[i] - 0.004, v + gap / 2, v + p - gap / 2 + (over or 0.0), w0 + o, w1 + o, look, lift=lift, age=age,
            bottom=True)


def far_boards(run, B, lo, hi, w: float = 0.012, look: str = "bw_boards") -> None:
    _kit.sheet(run, B, B.all, 0.0, B.L, lo, hi, look, w, True)
    run.box(B, B.all, 0.0, B.L, hi, hi + 0.03, -0.03, 0.03, look, bottom=True)


__all__ = ["boards_along", "boards_up", "far_boards", "fate", "posts", "rails", "share", "strands", "sunk"]


def decking(run, B, lo, hi, lying, face, gate=False):
    """Cut the end board to fit. Keep full boards at stock width, even on a gate."""
    d = run.details
    profile = d.get("top", "flat")
    if d.get("rails"):
        rail_fill(run, B, lo, hi, .044 if gate else .069)
        return
    if profile == "lattice" and not lying:
        border = hi - min(.32, (hi - lo) * .23)
        lattice(run, B, border, hi, face)
        hi = border
    width, thickness, gap = d.get("board", .14), d.get("thickness", .018), d.get("gap", .010)
    layout = d.get("layout", "single")
    # Lap alternate courses over one another. A second face is shifted by half a pitch.
    pitch = width - .019 if layout == "overlap" else width + gap
    length = np.full(B.n, hi - lo) if lying else B.L
    for side in ((1, -1) if layout == "both" else (1,)):
        offset = 0 if side == 1 else pitch / 2
        n = np.ceil((length + offset) / pitch).astype(int)
        i = np.repeat(B.all, n)
        k = np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
        start = k * pitch - offset
        a, b = np.maximum(0., start), np.minimum(length[i], start + width)
        keep = b - a > .001
        i, k, a, b = (x[keep] for x in (i, k, a, b))
        if not len(i):
            continue
        lift = (k % 2) * (thickness + .0003) if layout == "overlap" else np.zeros(len(i))
        inner = side * (face + lift)
        outer = inner + side * thickness
        w0, w1 = np.minimum(inner, outer), np.maximum(inner, outer)
        fresh = np.clip(run.age + run.rng.normal(0, .16, len(i)) * run.age, 0, 1)
        bottom = np.full(len(i), lo)
        top = hi - run.rng.uniform(0., .004 + .021 * run.age ** 2, len(i))
        if run.age > .68 and len(i) > 2 and not gate:
            repair = run.rng.integers(len(i))
            fresh[repair] = .055
            if not lying:
                # A split, decayed end beside a replacement, cut back to sound timber.
                j = (repair + 1) % len(i)
                bottom[j] += min(.11, .26 * (hi - lo))
                for u, v, drop in ((0., .32, .055), (.35, .58, .015), (.61, 1., .079)):
                    x = a[j] + (b[j] - a[j]) * u
                    y = a[j] + (b[j] - a[j]) * v
                    run.plate(B, [i[j]], [(x, bottom[j] - drop), (y, bottom[j] - drop * .6),
                                          (y, bottom[j]), (x, bottom[j])], w0[j], w1[j], "bw_oak", age=1.)
        if not lying and profile not in ("flat", "lattice"):
            cuts = {"pointed": [(1, .61), (.5, 0), (0, .61)],
                    "slanted": [(1, .45), (0, 0)],
                    "dog_eared": [(1, .2), (.8, 0), (.2, 0), (0, .2)]}
            if profile == "rounded":
                cuts[profile] = [(.5 + .5 * np.cos(q), .5 - .5 * np.sin(q))
                                 for q in np.linspace(0, np.pi, 13 if run.close else 5)]
            curve = d.get("curve", 0)
            if curve:
                f = ((a + b) / B.L[i] - 1) ** 2
                top -= min(.17, (hi - lo) * .13) * (f if curve > 0 else 1 - f)
            shape = [(a, bottom), (b, bottom)]
            for fraction, drop in cuts[profile]:
                shape.append((a + (b-a)*fraction, top - np.minimum(b-a, (top-bottom)*.45)*drop))
            run.plate(B, i, np.array(shape).transpose(2, 0, 1), w0, w1, "bw_larch", age=fresh)
        elif lying:
            run.box(B, i, 0., B.L[i], lo + a, lo + b, w0, w1, "bw_larch", age=fresh, bottom=True, grain="u")
        else:
            run.box(B, i, a, b, bottom, top, w0, w1, "bw_larch", age=fresh, bottom=True, grain="v")
        if run.close:
            for v in (.18, .82):
                x = (v < .5) * .023 + (v > .5) * (B.L[i] - .023) if lying else (a + b) / 2
                z = lo + (a + b) / 2 if lying else a * 0 + lo + (hi - lo) * v
                heads = np.column_stack([x, z, outer])
                run.wire(B, i, np.stack([heads, heads + [0, 0, side * .002]], 1), .004, "bw_zinc", 6, cap=True)


def timber(run, lying):
    from ..fence_rules import POSTS
    look, size = POSTS[run.details.get("post", "wood")]
    B = run.bays(1.8 if lying else 2.4, step=True, lean=sunk(run))
    # Leave room for the gate posts, which are drawn separately.
    use = slice(int(run.gates[0]), -1 if run.gates[1] else None)
    posts(run, B, size, .025, look, cap=True, every=use)
    if run.close:
        idx, pos = run.posts(B)
        i, x = idx[use], pos[use]
        k = size / 2 + .009
        run.box(B, i, x-k, x+k, -.04, .065, -k, k, "bw_precast")
        if look == "bw_larch":
            peak = run.h + .047
            cut = np.array([(x-k, x*0+peak), (x+k, x*0+peak), (x, x*0+peak+.024)])
            run.plate(B, i, cut.transpose(2, 0, 1), -k, k, look)
    if run.far:
        far_boards(run, B, .04, run.h)
        return
    lo = .04
    if not lying:
        positions = (.18, .82) if run.h < 1.5 else (.18, .5, .82)
        if run.details.get("top") == "lattice":
            positions = (.18, .72)
        # House the rail ends in the posts. A second rail supports reverse boards.
        both = run.details.get("layout") == "both"
        depth = min(.037, size / 2) if both else .037
        rails(run, B, [lo + (run.h - lo) * v for v in positions], .087, depth, "bw_larch",
              off=(size - depth) / 2, sag=0, inset=size / 2 - .012, reverse=both)
    decking(run, B, lo, run.h, lying, size / 2)
    margin = np.minimum(.35, B.L * .32)
    run.climbers(B, B.all, margin, B.L - margin, .05, run.h, size / 2 + .02)
    run.grown(.07)


def lattice(run, B, bottom, top, face):
    """Two layers of battens clipped to the opening, seated in a top and bottom rail."""
    h = top - bottom
    rails(run, B, [top-.015, bottom+.015], .03, .038, "bw_oak", off=face+.008, sag=0)
    for i, length in enumerate(B.L):
        count = max(1, round((length + h) / .16))
        offset = (np.arange(count) + .5) * (length + h) / count - h
        a, b = np.maximum(0, offset), np.minimum(length, offset+h)
        for turn, w in ((1, face), (-1, face+.012)):
            x, y = (a, b) if turn == 1 else (length-a, length-b)
            z, t = bottom+a-offset, bottom+b-offset
            corners = [(x, z-.012), (y, t-.012), (y, t+.012), (x, z+.012)]
            run.plate(B, np.full(count, i), np.array(corners[::turn]).transpose(2, 0, 1), w, w+.012, "bw_larch")


def rail_fill(run, B, lo, hi, face=.069):
    rails(run, B, np.linspace(lo+.14, hi-.055, run.details["rails"]), .087, .038,
          "bw_larch", off=face, sag=0)
    if run.details.get("brace"):
        for direction in (1, -1):
            z, t = lo+.14, hi-.055
            if direction < 0:
                z, t = t, z
            x, y = B.L * 0, B.L
            points = [(x, x+z-.04), (y, x+t-.04), (y, x+t+.04), (x, x+z+.04)]
            run.plate(B, B.all, np.array(points).transpose(2, 0, 1), .012*direction-.019,
                      .012*direction+.019, "bw_oak")


def rail_bay(run):
    B = run.bays(1.8)
    posts(run, B, .1, .02, "bw_oak", every=slice(int(run.gates[0]), -1 if run.gates[1] else None))
    if run.far:
        rails(run, B, [.25, run.h-.055], .087, .038, "bw_larch")
        return
    rail_fill(run, B, .07, run.h)
    if run.close:
        i, x = run.posts(B)
        for z in np.linspace(.21, run.h-.055, run.details["rails"]):
            heads = np.column_stack((x, x*0+z, x*0+.088))
            run.wire(B, i, np.stack((heads, heads+[0, 0, .006]), 1), .008, "bw_zinc", 8, cap=True)
    run.grown(.08)
