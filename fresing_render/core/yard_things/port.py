"""Things of a port and an offshore base (task 1015d): reels, pipes, lifting baskets, frames, heaps, grabs, dunnage."""

from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, dished, ring, smooth_line, turn_x, turn_z
from .quay import feet

PI = math.pi
HEAPS = ("sand", "gravel", "coal", "ore", "salt", "chips", "soil")


def sleepers(d: Draw, xs, w: float, h: float = .1, deep: float = .1, z: float = 0.0, look: str = "wood_dark") -> None:
    for x in xs:
        d.box(look, (deep, w, h), (x, 0, z), r=.004)


def padeye(d: Draw, at, turn: float = 0.0, s: float = .1, look: str = "paint") -> None:
    """A lifting eye standing on ``at``, seen from the front and the back."""
    if d.far:
        return
    out = [(-s, 0), (s, 0), (.62 * s, .9 * s), *[(.62 * s * math.cos(t), .95 * s + .62 * s * math.sin(t)) for t in np.linspace(.15, PI - .15, 6)], (-.62 * s, .9 * s)]
    hole = [(.27 * s * math.cos(t), .95 * s + .27 * s * math.sin(t)) for t in np.linspace(0, 2 * PI, 14, endpoint=False)]
    with d.put(at, turn, tip=90):
        d.prism(look, out, .24 * s, (0, 0, -.12 * s), edge=.3)
        for z, n in ((.121 * s, 1), (-.121 * s, -1)):
            d.add("dark", [(x, y, z) for x, y in hole], [list(range(14))[::n]], soft=False)


def shackle(d: Draw, at, s: float = .06, turn: float = 0.0) -> None:
    if d.far:
        return
    with d.put(at, turn):
        d.tube("zinc", [(-.5 * s, 0, 0), (-.55 * s, 0, .6 * s), *[(.75 * s * math.cos(t), 0, 1.2 * s + .75 * s * math.sin(t)) for t in np.linspace(PI + .2, -.2, 8)], (.55 * s, 0, .6 * s), (.5 * s, 0, 0)], .16 * s, 8)
        d.rod("paint_red", (-.85 * s, 0, 0), (.85 * s, 0, 0), .2 * s, 8)


def corner_fitting(d: Draw, at, look: str = "paint") -> None:
    x, y, z = at
    d.box(look, (.178, .162, .118), (x, y, z), r=.004)
    if d.fine:
        for s, ax in ((math.copysign(1, x), 0), (math.copysign(1, y), 1)):
            n = (s, 0, 0) if ax == 0 else (0, s, 0)
            o = np.array((x, y, z + .059)) + np.array(n) * ((.089, .081)[ax] + .0008)
            d.panel("dark", .08, .05, o, n)
        d.panel("dark", .11, .06, (x, y, z + .1188), (0, 0, 1), up=(0, 1, 0))


def crate_frame(d: Draw, L: float, W: float, H: float, look: str = "paint", post: float = .1, eyes: bool = True) -> None:
    """A steel frame to be lifted: four posts, bottom and top rails, eyes on the corners, forklift pockets."""
    for x in (-L / 2 + post / 2, L / 2 - post / 2):
        for y in (-W / 2 + post / 2, W / 2 - post / 2):
            d.box(look, (post, post, H), (x, y, 0), r=.008)
            if eyes:
                padeye(d, (x, y, H), 45 if x * y > 0 else -45, .07)
    for z in (.02, H - post):
        for y in (-W / 2 + post / 2, W / 2 - post / 2):
            d.box(look, (L - 2 * post, post * .9, post), (0, y, z), r=.006)
        for x in (-L / 2 + post / 2, L / 2 - post / 2):
            d.box(look, (post * .9, W - 2 * post, post), (x, 0, z), r=.006)


def pockets(d: Draw, W: float, z: float, at: float = .45, look: str = "paint") -> None:
    for x in (-at, at):
        d.box(look, (.26, W + .01, .16), (x, 0, z), r=.004)
        if d.fine:
            for s in (-1, 1):
                d.panel("dark", .21, .11, (x, s * (W / 2 + .0058), z + .08), (0, s, 0))


def stripes(d: Draw, w: float, h: float, at, normal=(0, -1, 0), n: int = 6) -> None:
    """Yellow and black slanting bands on a face."""
    d.panel("hazard", w, h, at, normal)


# ------------------------------------------------------------------------------------------------------ reels and drums


def _reel(d: Draw, a) -> None:
    """A steel reel lying on its flanges' rims in a cradle: its axle along y."""
    R, W = a.h / 2 * .97, a.d
    t, core = .02 + .012 * R, .45 * R if a["load"] != "full" else .45 * R
    z = a.h - R
    n = 48 if R > .8 else 32
    full = {"full": .88, "half": .68, "empty": 0}[a["load"]]
    with d.put((0, 0, z), axis=(0, 1, 0)):
        for s in (-1, 1):
            y = s * (W / 2 - .06 * R)
            d.tube("paint", ring(R - .035 * R, n if d.fine else 12, y), .035 * R, 10, closed=True, edge=.15)
            d.tube("paint", ring(core + .02 * R, n if d.fine else 8, y), .028 * R, 8, closed=True)
            d.tube("paint", ring(.16 * R, 20 if d.fine else 6, y), .03 * R, 8, closed=True)
            k = 12 if R > 1.2 else 8
            for i in range(k if d.fine else 4):
                u = 2 * PI * i / (k if d.fine else 4)
                p, q = (.17 * R * math.cos(u), .17 * R * math.sin(u), y), ((R - .05 * R) * math.cos(u), (R - .05 * R) * math.sin(u), y)
                d.tube("paint", (p, q), .024 * R, 8)
            if d.fine:                                               # the plate between the core and the load
                d.turned("paint", [(core, y - .006 * R), (.62 * R, y - .006 * R), (.62 * R, y + .006 * R), (core, y + .006 * R)], n=n)
        d.turned("paint", [(core, -W / 2 + .06 * R), (core, W / 2 - .06 * R)], n=n)
        if full:
            c = max(.018, .03 * R) if a["what"] == "cable" else .012 + .004 * R
            half = W / 2 - .06 * R - .035 * R
            m = int(2 * half / (2 * c))
            r0 = full * R
            look = {"cable": "cable", "wire": "wire_rope", "hose": "hose", "chain": "steel"}[a["what"]]
            if d.fine and m <= 60:
                prof = []
                step = 5 if d.close else 3
                for i in range(m):
                    y0 = -half + (i + .5) * 2 * half / m
                    prof += [(r0 + c * math.cos(v), y0 + (half / m) * math.sin(v)) for v in np.linspace(-1.35, 1.35, step)]
                d.turned(look, [(core, -half), *prof, (core, half)], n=n)
            else:
                d.turned(look, [(core, -half), (r0, -half), (r0, half), (core, half)], n=n)
            if d.fine:
                u0 = 1.9
                end = [(r0 * math.cos(u) + c * math.cos(u), (r0 + c) * math.sin(u), half - 2 * c) for u in np.linspace(u0, u0 + .8, 8)]
                d.tube(look, end, c * .98, 8)
        d.turned("steel", [(.07 * R, -W / 2), (.13 * R, -W / 2), (.13 * R, W / 2), (.07 * R, W / 2)], n=20)
        if d.fine:
            for s in (-1, 1):
                d.panel("dark", .14 * R, .14 * R, (0, 0, s * (W / 2 - .02)), (0, 0, s), up=(0, 1, 0))
    if a["stand"] == "cradle":
        for y in (-W / 2 + .06 * R, W / 2 - .06 * R):
            for q in (-.13, .13) if d.fine else (0,):                   # two beams, the rim between them
                d.bar("paint2", "I", (.16, .14, .01, .014), (-R * .75, y + q, .08), (R * .75, y + q, .08))
            xs = np.linspace(.3 * R, .62 * R, 6 if d.fine else 2)       # and blocks its round lies in
            out = [(.3 * R, .01), (.62 * R, .01), *[(x, z - math.sqrt(R * R - x * x)) for x in xs[::-1]]]
            for s in (-1, 1):
                with d.put((0, y - .06 * s, 0), turn=0 if s > 0 else 180, tip=0):
                    m = len(out)
                    d.add("paint2", [(x, q, zz) for q in (0, .12) for x, zz in out],
                          [list(range(m)), list(range(2 * m - 1, m - 1, -1)), *[[(k + 1) % m, k, m + k, m + (k + 1) % m] for k in range(m)]], soft=False)
        for x in (-R * .6, R * .6):
            d.bar("paint2", "I", (.16, .16, .01, .014), (x, -W / 2 + .1 * R, .1), (x, W / 2 - .1 * R, .1))
    else:
        for y in (-W / 2 + .06 * R, W / 2 - .06 * R):
            for s in (-1, 1):
                u = .38
                c = np.array((s * R * math.sin(u), y, z - R * math.cos(u)))
                d.add("wood_dark", [(c[0] + s * p, y + q, zz) for q in (-.12, .12) for p, zz in ((-.16, 0), (.2, 0), (.2, .24 * R * .6 + .03), (.02, c[2]))],
                      [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]][:: 1] if s > 0 else
                      [[3, 2, 1, 0], [4, 5, 6, 7], [1, 5, 4, 0], [2, 6, 5, 1], [3, 7, 6, 2], [0, 4, 7, 3]], soft=False)


def _cable_drum(d: Draw, a) -> None:
    """A wooden drum, standing on its rims (axle along y) or lying."""
    R, W = a.w / 2, a.d if a["laid"] == "upright" else a.h
    t = .02 + .025 * R
    full = {"full": .86, "half": .68, "empty": 0}[a["load"]]
    core = .5 * R
    up = a["laid"] == "upright"
    with d.put((0, 0, R) if up else (0, 0, W / 2), axis=(0, 1, 0) if up else None, turn=0):
        for s in (-1, 1):
            y0 = s * (W / 2 - t / 2)
            planks = max(5, int(2 * R / .14)) if d.fine else 1
            if d.fine:
                for lay, tt in ((0, .55 * t), (1, .45 * t)):
                    with d.put((0, 0, y0 + s * (.25 * t if lay else -.25 * t)), turn=90 * lay):
                        for i in range(planks):
                            x0, x1 = -R + 2 * R * i / planks + .002, -R + 2 * R * (i + 1) / planks - .002
                            c = [(x, math.sqrt(max(0, R * R - x * x))) for x in np.linspace(x0, x1, 4)]
                            d.prism("wood", [*[(x, -y) for x, y in c], *[(x, y) for x, y in c[::-1]]], .48 * t, (0, 0, -.24 * t), grain=1)
            else:
                d.drum("wood", R, t, (0, 0, y0 - t / 2), n=10)
            if d.fine:
                d.box("steel", (.3 * R, .3 * R, .008), (0, 0, s * W / 2 - (.008 if s < 0 else 0)), r=.002)
                d.drum("dark", .05 + .02 * R, .001, (0, 0, s * (W / 2 + .009)), n=16, round_=0)
                for i in range(6):
                    u = i * PI / 3 + .3
                    d.bolt("zinc", (.68 * core * math.cos(u) * 1.25, .68 * core * math.sin(u) * 1.25, s * W / 2), (0, 0, s), d=.022)
        half = W / 2 - t
        if full:
            c = .016 + .012 * R
            m = max(3, int(half / c))
            r0 = full * R
            prof = [(core, -half)]
            for i in range(m):
                y = -half + (i + .5) * 2 * half / m
                prof += [(r0 + c * (math.cos(v) - 1), y + half / m * math.sin(v)) for v in np.linspace(-1.3, 1.3, 5 if d.close else 3)] if d.fine else [(r0, y)]
            d.turned("cable", [*prof, (core, half)], n=32)
        else:
            k = 18
            for i in range(k if d.fine else 0):
                u = 2 * PI * i / k
                with d.put((core * math.cos(u), core * math.sin(u), 0), turn=math.degrees(u)):
                    d.box("wood", (.025, 2 * PI * core / k - .006, 2 * half), (0, 0, 0), mid=True, r=.002)
            if d.far:
                d.drum("wood", core, 2 * half, (0, 0, -half), n=8)
        if d.fine:
            d.text("ink", f"{120 + a.form * 40} M", .12 * R + .03, (0, .72 * R, -W / 2 - .0005), (0, 0, -1), (0, -1, 0))
    if up:
        for s in (-1, 1):
            d.add("wood_dark", [(s * (.3 * R + p), q, zz) for q in (-W / 2, W / 2) for p, zz in ((0, 0), (.3, 0), (.3, .1), (.24, .1))],
                  [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]] if s > 0 else
                  [[3, 2, 1, 0], [4, 5, 6, 7], [1, 5, 4, 0], [2, 6, 5, 1], [3, 7, 6, 2], [0, 4, 7, 3]], soft=False)


# ------------------------------------------------------------------------------------------------------------------ pipes


def pipe(d: Draw, look: str, r: float, L: float, at, n: int = 16, wall: float = .06, caps: bool = False, inner: bool = False) -> None:
    """A pipe along x with an open end. ``inner``: lies between others, only its two ends are seen."""
    w = max(.004, wall * r)
    if inner and not d.close:
        n = d._less(n, 6)
        i = np.arange(n)
        for s in (-1, 1):
            R = np.array(ring(1.0, n, 0.0))[:, :2]
            x = at[0] + s * L / 2
            V = np.array([(x, at[1] + q * u, at[2] + q * v) for q in (r, r - w) for u, v in R])
            F = np.stack([i, (i + 1) % n, n + (i + 1) % n, n + i], -1)
            d.add(look, V, F if s > 0 else F[:, ::-1], soft=False)
            d.add("dark", V[n:] - (s * .02, 0, 0), [list(range(n))[::s]], soft=False)
        return
    with d.put((at[0] - L / 2, at[1], at[2]), axis=(1, 0, 0)):
        if d.far:
            return d.tube(look, ((0, 0, 0), (0, 0, L)), r, 5)
        d.turned(look, [(r - w, .4), (r - w, 0), (r, 0), (r, L), (r - w, L), (r - w, L - .4)] if not caps else [(0, 0), (r, 0), (r, L), (0, L)], n=n, edge=(0, .3, .6, .6, .3, 0) if not caps else None)
        if not caps:
            for z, s in ((.4, -1), (L - .4, 1)):
                d.add("dark", ring(r - w, 10, z), [list(range(10))[::s]], soft=False)


def _pipe_bundle(d: Draw, a) -> None:
    r, L = float(a["pipe"]) / 2, a.w
    per = min(20, max(2, int(a.d / (2 * r))))                         # (thin ones come in bundles, not in walls)
    rows = max(1, min(per - 1 if a["stack"] == "heap" else 9, 1 + int((a.h - .1 - 2 * r) / (1.732 * r))))
    look = {"steel": "mill", "coated": "coated", "plastic": "plastic_blue", "zinc": "zinc", "rusty": "rusty"}[a["what"]]
    xs = np.linspace(-.36 * L, .36 * L, 2 if L < 7 else 3)
    sleepers(d, xs, per * 2 * r + .2)
    n = 20 if r > .08 else 12
    z = .1 + r
    for row in range(rows):
        m = per - row if a["stack"] == "heap" else per - (row % 2)
        for i in range(m):
            if d.far and 0 < row < rows - 1 and 0 < i < m - 1:
                continue
            pipe(d, look, r, L - .1 * a.rnd.random() * (L > 3), (a.rnd.uniform(-.03, .03), (i - (m - 1) / 2) * 2 * r, z), n, inner=0 < row < rows - 1 and 0 < i < m - 1)
        z += 1.732 * r
    if a["stack"] == "heap":
        for x in xs:
            for s in (-1, 1):
                d.add("wood", [(x + q, s * (per * r + p), zz) for q in (-.05, .05) for p, zz in ((-.05 - .3 * r, .1), (.16, .1), (-.02 + .05 * r, .1 + .6 * r))],
                      [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]] if s < 0 else [[2, 1, 0], [3, 4, 5], [1, 4, 3, 0], [2, 5, 4, 1], [0, 3, 5, 2]], soft=False)
    elif d.fine:                                                     # straps round it
        top = z - 1.732 * r + r
        half = per * r
        for x in (*(xs * .7), ):
            pts = [(x, -half - .004, .1 + .3 * r), (x, -half - .004, top - r), (x, -half + r, top + .004), (x, half - r, top + .004), (x, half + .004, top - r), (x, half + .004, .1 + .3 * r)]
            d.tube("steel", pts, .004, 4)
            d.box("wood", (.05, .1, .05), (x, 0, top), r=.003)


def _pipe_rack(d: Draw, a) -> None:
    """Posts on a foot at every 2.5 m or so, pipes lying between them."""
    L, W, H = a.w, a.d, a.h
    k = max(2, round(L / 2.6))
    xs = np.linspace(-L * .42, L * .42, k)
    for x in xs:
        d.bar("paint", "I", (.2, .2, .01, .015), (x, -W / 2, .1), (x, W / 2, .1))
        for y in (-W / 2 + .08, W / 2 - .08):
            d.box("paint", (.12, .12, H - .2), (x, y, .2), r=.006)
            if d.fine:
                d.box("paint", (.13, .13, .008), (x, y, H), r=.001)
                s = 1 if y < 0 else -1
                d.add("paint", [(x + q, y + s * p, zz) for q in (-.006, .006) for p, zz in ((.06, .2), (.22, .2), (.06, .5))], [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], soft=False)
    if a["load"] == "empty":
        return
    r = float(a["pipe"]) / 2
    room = W - .32
    per = max(1, int(room / (2 * r)))
    top = .2 + (H - .25) * (.95 if a["load"] == "full" else .5)
    z = .2 + r
    rows = min(max(1, 1 + int((top - z - r) / (1.74 * r))), max(1, 200 // per))
    for row in range(rows):
        m = per - row % 2 if per * 2 * r + r > room else per
        off = r * (row % 2) if m == per else 0
        for i in range(max(1, m)):
            if d.far and 0 < row < rows - 1 and 0 < i < m - 1:
                continue
            look = ("mill", "rusty", "coated")[a.form % 3]
            pipe(d, look, r, L * (1 - .06 * a.rnd.random()), (a.rnd.uniform(-.02, .02) * L, (i - (m - 1) / 2) * 2 * r + (off - r / 2 if m == per and off else 0), z), 18 if r > .08 else 10, inner=0 < row < rows - 1 and 0 < i < m - 1)
        z += 1.74 * r


# ------------------------------------------------------------------------------------------- baskets, skips, containers


def _lifting_basket(d: Draw, a) -> None:
    L, W, H = a.w, a.d, a.h
    crate_frame(d, L, W, H - .13)
    H = H - .13
    pockets(d, W, .02, min(.45, L * .28))
    d.box("paint", (L - .1, W - .1, .02), (0, 0, .17), r=0)
    if a["kind"] == "skip":                                          # closed sides, a sloping front
        for y in (-W / 2 + .03, W / 2 - .03):
            d.box("paint", (L - .15, .008, H - .2), (0, y, .12), r=.002)
            for x in np.linspace(-L / 2 + .3, L / 2 - .3, max(2, int(L / .7))) if d.fine else ():
                d.box("paint", (.07, .05, H - .2), (x, y + math.copysign(.028, y), .12), r=.004)
        for x in (-L / 2 + .03, L / 2 - .03):
            d.box("paint", (.008, W - .15, H - .2), (x, 0, .12), r=.002)
    else:
        for y in (-W / 2 + .045, W / 2 - .045):
            for z in np.linspace(.12, H - .1, 4)[1:-1] if d.fine else ():
                d.box("paint", (L - .16, .05, .05), (0, y, z), r=.004)
            d.panel("mesh", L - .18, H - .2, (0, y, H / 2 + .02), (0, math.copysign(1, y), 0), both=False)
        for x in (-L / 2 + .045, L / 2 - .045):
            d.panel("mesh", W - .18, H - .2, (x, 0, H / 2 + .02), (math.copysign(1, x), 0, 0), both=False)
    if d.fine:
        for sx in (-1, 1):                                           # the slings lie over the load
            for sy in (-1, 1):
                p = (sx * (L / 2 - .05), sy * (W / 2 - .05), H + .1)
                shackle(d, (p[0], p[1], H + .05), .05, 45 * sx * sy)
                pts = smooth_line([p, (sx * L * .4, sy * W * .36, H * .93), (sx * L * .25, sy * W * .15, H * .62), (sx * L * .08, sy * .06, H * .55), (0, 0, H * .58)], 4)
                d.tube("wire_rope", pts, .011, 8)
        with d.put((0, 0, H * .6), axis=(0, .4, 1)):
            d.tube("zinc", [(.1 * math.cos(t), .16 * math.sin(t), 0) for t in np.linspace(0, 2 * PI, 18, endpoint=False)], .016, 8, closed=True)
        d.text("ink_white", f"SWL {a.form + 3} T", .085, (0, -W / 2 - .001 + .0, H - .06)) if a["kind"] != "skip" else d.text("ink_white", f"SWL {a.form + 5} T", .16, (0, -W / 2 + .026 - .0015, H * .55))
        cargo(d, a, L, W, H)


def cargo(d: Draw, a, L, W, H) -> None:
    rnd = a.rnd
    x = -L / 2 + .3
    while x < L / 2 - .4:
        w = rnd.uniform(.35, .8)
        if x + w > L / 2 - .15:
            break
        h = rnd.uniform(.25, .5) * H
        dp = rnd.uniform(.5, .8) * (W - .3)
        k = rnd.random()
        if k < .4:
            d.box("wood", (w - .06, dp, h), (x + w / 2, rnd.uniform(-.05, .05), .19), turn=rnd.uniform(-4, 4))
        elif k < .7:
            for i in range(int((w - .02) / .26)):
                d.drum("plastic_blue" if i % 2 else "paint_yellow", .12, .34, (x + .14 + .26 * i, rnd.uniform(-.15, .15), .19), n=14)
        else:
            d.box("tarp_grey", (w - .05, dp, h * .7), (x + w / 2, 0, .19), r=.05, turn=rnd.uniform(-5, 5))
        x += w


def _gas_quad(d: Draw, a) -> None:
    n = 4
    r, h = .115, 1.5
    L = W = n * .25 + .16
    crate_frame(d, L, W, 1.86, post=.08)
    pockets(d, W, .0, .28)
    d.box("paint", (L - .1, W - .1, .02), (0, 0, .15), r=0)
    shoulder = ("shoulder_white", "shoulder_black", "shoulder_green", "shoulder_maroon")[a.form % 4]
    for i in range(n):
        for j in range(n):
            if d.far and 0 < i < n - 1 and 0 < j < n - 1:
                continue
            p = ((i - 1.5) * .25, (j - 1.5) * .25, .17)
            outer = i in (0, n - 1) or j in (0, n - 1)
            d.turned("bottle", [(0, 0), (r * .9, 0), (r, .02), (r, h - .22)], p, n=16 if outer else 8)
            d.turned(shoulder, [(r, h - .22), (.9 * r, h - .13), (.6 * r, h - .05), (.32 * r, h), (.32 * r, h + .05)], p, n=16 if outer else 8)
            if d.fine:
                d.drum("brass", .022, .07, (p[0], p[1], p[2] + h + .05), n=8)
    if d.fine:
        for j in range(n):
            y = (j - 1.5) * .25
            d.rod("brass", (-.375, y, h + .3), (.375, y, h + .3), .008, 6)
        d.rod("brass", (.4, -.375, h + .3), (.4, .375, h + .3), .01, 6)
        d.box("sign_white", (.5, .004, .3), (0, -W / 2 + .035, 1.2), r=0)
        d.text("ink", ("NITROGEN", "ARGON", "HELIUM", "DIVE AIR")[a.form % 4], .055, (0, -W / 2 + .0325, 1.38))
    for z in (.6, 1.15):
        for y in (-W / 2 + .04, W / 2 - .04):
            d.box("paint", (L - .16, .05, .05), (0, y, z), r=.004)
        for x in (-L / 2 + .04, L / 2 - .04):
            d.box("paint", (.05, W - .16, .05), (x, 0, z), r=.004)


def _tank_container(d: Draw, a) -> None:
    L, W, H, p = a.w, 2.438, 2.591, .11
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (0, H - .118):
                corner_fitting(d, (x * (L / 2 - .089), y * (W / 2 - .081), z))
            d.box("paint", (p, p, H - .23), (x * (L / 2 - .07), y * (W / 2 - .06), .115), r=.006)
        for z in (.02, H - .1):
            d.box("paint", (.1, W - .3, .1), (x * (L / 2 - .06), 0, z), r=.006)
        for s in (-1, 1):
            d.bar("paint", "RHS", (.07, .07), (x * (L / 2 - .06), s * (W / 2 - .1), .15), (x * (L / 2 - .06), s * .55, .1 + H * .33))
    for y in (-1, 1):
        for z in (.02, H - .09):
            d.box("paint", (L - .35, .08, .08), (0, y * (W / 2 - .05), z), r=.006)
        if d.fine and L > 4:
            for x in (-1, 1):
                d.bar("paint", "RHS", (.06, .06), (x * (L / 2 - .1), y * (W / 2 - .05), .12), (x * (L / 2 - 1.1), y * (W / 2 - .05), .08))
    r, zc = 1.05, H / 2 + .06
    T = L - .55
    with d.put((-T / 2, 0, zc), axis=(1, 0, 0)):
        d.turned("tank", dished(r, T, .34), n=40)
        if d.fine:
            for z in np.linspace(.34, T - .34, 4):
                d.turned("alu", [(r, z - .03), (r + .008, z - .025), (r + .008, z + .025), (r, z + .03)], n=40)
    for x in (-T * .33, T * .33):
        for y in (-1, 1):
            d.box("paint", (.12, .08, .42), (x, y * .72, .1))
    d.box("alu", (T * .8, .45, .03), (0, .1, zc + r + .06), r=.003)
    if d.fine:
        d.drum("stainless", .26, .1, (T * .12, .1, zc + r + .02), n=24)
        for i in range(6):
            u = i * PI / 3
            d.box("stainless", (.05, .03, .07), (T * .12 + .27 * math.cos(u), .1 + .27 * math.sin(u), zc + r + .08), turn=math.degrees(u))
        for z in np.arange(.35, H - .2, .3):
            d.rod("alu", (-L / 2 + .03, .5, z), (-L / 2 + .03, .9, z), .014)
        for y in (.5, .9):
            d.rod("alu", (-L / 2 + .03, y, .15), (-L / 2 + .03, y, H - .05), .016)
        d.tube("stainless", [(-L / 2 + .3, -.2, zc - .75), (-L / 2 + .2, -.2, .42), (-L / 2 + .07, -.2, .38)], .05, 12)
        d.drum("stainless", .08, .03, (-L / 2 + .02, -.2, .37), (1, 0, 0), n=18)
        with d.put((T * .25, -(r + .012) * .999, zc), turn=0):
            d.panel("sign_orange", .4, .3, (0, 0, 0))
            d.text("ink", "33", .11, (0, -.0008, .075))
            d.text("ink", "1203", .11, (0, -.0008, -.075))
            with d.put((-.65, -.002, 0), roll=45):
                d.panel("sign_red", .25, .25, (0, 0, 0))
        d.text("ink", f"FTKU {204518 + 7 * a.form}", .13, (0, -r * .855, zc + r * .518), (0, -.855, .518), bow=r)


def _half_height(d: Draw, a) -> None:
    L, W, H = a.w, 2.438, a.h
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (0, H - .118):
                corner_fitting(d, (x * (L / 2 - .089), y * (W / 2 - .081), z))
            d.box("paint", (.16, .15, H - .23), (x * (L / 2 - .09), y * (W / 2 - .085), .115), r=.006)
    for y in (-1, 1):
        d.box("paint", (L - .35, .1, .15), (0, y * (W / 2 - .06), .01), r=.006)
        d.box("paint", (L - .35, .08, .08), (0, y * (W / 2 - .05), H - .09), r=.006)
        d.waves("paint", L - .36, H - .23, (0, y * (W / 2 - .03), .15), 0 if y < 0 else 180, pitch=.28)
        d.waves("paint", L - .36, H - .23, (0, y * (W / 2 - .035), .15), 180 if y < 0 else 0, pitch=.28) if d.fine else None
    for x in (-1, 1):
        d.box("paint", (.09, W - .35, .12), (x * (L / 2 - .06), 0, .01), r=.006)
        d.box("paint", (.07, W - .35, .08), (x * (L / 2 - .05), 0, H - .09), r=.006)
        d.waves("paint", W - .34, H - .23, (x * (L / 2 - .03), 0, .15), 90 * x, pitch=.28)
        d.waves("paint", W - .34, H - .23, (x * (L / 2 - .035), 0, .15), -90 * x, pitch=.28) if d.fine else None
    d.box("ply_grey", (L - .15, W - .12, .03), (0, 0, .13), r=0)
    if d.fine:
        pockets(d, W - .02, .0, 1.0)
        d.box("paint", (1.15, .012, .4), (L * .3, -W / 2 - .004, H * .55 - .2), r=.002)
        d.text("ink_white", f"HH {31 + 3 * a.form}", .22, (L * .3, -W / 2 - .0105, H * .55))
        if a["load"] == "goods":
            cargo(d, a, L - .3, W - .3, H * .95)
    if a["load"] == "cover":
        n = 13 if d.fine else 4
        X, Y = np.meshgrid(np.linspace(-L / 2 - .03, L / 2 + .03, n * 2), np.linspace(-W / 2 - .03, W / 2 + .03, n))
        Z = H + .12 * (1 - (2 * np.abs(Y) / W) ** 2) + .02 * np.sin(9 * X) * np.sin(7 * Y + 1)
        rim = (np.abs(X) > L / 2) | (np.abs(Y) > W / 2)
        d.grid("tarp", X, Y, np.where(rim, H - .2, Z))


# --------------------------------------------------------------------------------------------------------- lifting, sea


def _sea_fastening(d: Draw, a) -> None:
    """Pieces cut for the next job, laid out on timbers: brackets, stop plates, wedges, clamps."""
    sleepers(d, (-a.w * .38, 0, a.w * .38), a.d)
    rnd = a.rnd
    z = .1

    def bracket(x, y, h, turn, zz=z):
        with d.put((x, y, zz), turn, tip=0):
            d.box("primer", (.3, .3, .02), r=.002)
            d.add("primer", [(p, q, w) for q in (-.01, .01) for p, w in ((-.13, .02), (.13, .02), (.13, .1), (-.03, h), (-.13, h))],
                  [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5], [0, 5, 6, 1], [1, 6, 7, 2], [2, 7, 8, 3], [3, 8, 9, 4], [4, 9, 5, 0]], soft=False, edge=.3)
            d.box("primer", (.02, .26, h), (-.14, 0, .02), r=.002)
    n = max(2, int(a.w / .42))
    for i in range(n):
        bracket(-a.w / 2 + .25 + (a.w - .5) * i / (n - 1), -a.d / 2 + .2, .38, 90 + rnd.uniform(-4, 4))
    k = 7 + a.form % 4
    for i in range(k):                                                # a pile of plates
        d.box("primer" if i % 3 else "rusty", (.5, .32, .02), (-a.w / 2 + .32 + rnd.uniform(-.02, .02), a.d / 2 - .25, z + .02 * i), turn=rnd.uniform(-5, 5), r=.002)
    for i in range(5):                                                # wedges
        with d.put((-.05 + .13 * i, a.d / 2 - .25, z), turn=rnd.uniform(-8, 8)):
            d.add("steel", [(q, p, w) for q in (-.05, .05) for p, w in ((-.2, 0), (.2, 0), (.2, .07), (-.2, .015))],
                  [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], soft=False, edge=.3)
    for i in range(3):
        d.bar("primer", "I", (.2, .2, .012, .016), (a.w / 2 - .75, a.d / 2 - .45 + .0 * i, z + .1 + .2 * i), (a.w / 2 - .05 - .1 * i, a.d / 2 - .45, z + .1 + .2 * i)) if i < 2 else None
    if d.fine:
        d.chain("zinc", smooth_line([(.2, 0, z), (.5, .1, .02), (.65, -.05, .02), (.42, -.12, .02), (.1, .06, .02), (-.2, -.02, .02)], 5), .01)
        for x in (-.55, -.4):
            with d.put((x, 0, z), turn=12):
                d.tube("zinc", [(-.16, 0, .02), (.16, 0, .02)], .022, 10)
                for s in (-1, 1):
                    d.tube("zinc", [(s * .2 + .035 * math.cos(t), .035 * math.sin(t), .02) for t in np.linspace(0, 2 * PI, 10, endpoint=False)], .01, 6, closed=True)


def trestle(d: Draw, w: float, h: float, at=(0, 0, 0), look: str = "paint2") -> None:
    """A stand to lay things on: its beam along y."""
    x, y, z = at
    d.bar(look, "I", (.14, .14, .008, .012), (x, y - w / 2, z + h - .07), (x, y + w / 2, z + h - .07))
    for s in (-1, 1):
        for q in (-1, 1):
            d.bar(look, "RHS", (.07, .07), (x + q * .32, y + s * w * .38, z), (x + q * .04, y + s * w * .38, z + h - .14))
        if d.fine:
            d.bar(look, "RHS", (.05, .05), (x - .22, y + s * w * .38, z + h * .32), (x + .22, y + s * w * .38, z + h * .32))


def _spreader(d: Draw, a) -> None:
    L = a.w
    h = .55
    for x in (-L * .32, L * .32):
        trestle(d, 1.1, h, (x, 0, 0))
    b = .16 + .012 * L
    if a["kind"] == "beam":
        d.bar("paint", "I", (b * 1.6, b, .012, .02), (-L / 2, 0, h + b * .8), (L / 2, 0, h + b * .8))
        top, low = h + b * 1.6, h
        xs = np.linspace(-L / 2 + .15, L / 2 - .15, 6 if L > 3 else 4)
        for x in xs if d.fine else ():
            for s in (-1, 1):
                d.box("paint", (.015, b / 2 - .008, b * 1.6 - .045), (x, s * b / 4 + s * .003, h + .022), r=0)
        for x in (-L * .3, 0, L * .3):
            padeye(d, (x, 0, top), 0, .13)
    else:                                                             # "pipe": a round spreader with end caps
        with d.put((-L / 2, 0, h + b / 1.6), axis=(1, 0, 0)):
            d.turned("paint", [(0, 0), (b / 1.8, 0), (b / 1.6, .01), (b / 1.6, L - .01), (b / 1.8, L), (0, L)], n=28)
            for z in (0, L - .03):
                d.drum("paint", b * .95, .03, (0, 0, z), n=28)
        top, low = h + b * 1.25, h
    for x in (-L / 2 + .12, L / 2 - .12):
        padeye(d, (x, 0, top + (.0 if a["kind"] == "beam" else .1)), 0, .12)
        shackle(d, (x, 0, top + .13 + (.0 if a["kind"] == "beam" else .1)), .1, 90)
    if d.fine:
        d.text("ink", f"SWL {10 + 5 * a.form} T", .13, (0, -.0075 if a["kind"] == "beam" else -b / 1.6 - .001, h + b * (.8 if a["kind"] == "beam" else .625)))
        for s in (-1, 1):
            d.panel("hazard", .4, b * 1.2, (s * (L / 2 - .35), -.0078, h + b * .8), (0, -1, 0)) if a["kind"] == "beam" else None


def _grillage(d: Draw, a) -> None:
    L, W, H = a.w, a.d, a.h
    f = H * .55
    for y in (-W * .36, W * .36):
        d.bar("paint", "I", (f, f * .7, .02, .03), (-L / 2, y, f / 2), (L / 2, y, f / 2))
    n = max(3, round(L / 1.6))
    for x in np.linspace(-L / 2 + .3, L / 2 - .3, n):
        d.bar("paint", "I", (H - f, .3, .016, .024), (x, -W / 2, f + (H - f) / 2), (x, W / 2, f + (H - f) / 2))
        for y in (-W * .36, W * .36) if d.fine else ():
            for s in (-1, 1):
                d.box("paint", (.016, f * .33, f - .06), (x, y + s * f * .18, .03), r=0)
        for s in (-1, 1):
            d.box("wood_dark", (.26, .5, .05), (x, s * W * .3, H), r=.004) if a.form % 2 else d.box("rubber", (.28, .4, .03), (x, s * W * .3, H), r=.004)
    for x in (-L / 2 + .05, L / 2 - .05):
        d.bar("paint", "I", (f, f * .6, .016, .024), (x, -W * .36, f / 2), (x, W * .36, f / 2))
    if d.fine:
        for s in (-1, 1):
            padeye(d, (-L / 2 + .25, s * W * .36, f), 0, .1)
            padeye(d, (L / 2 - .25, s * W * .36, f), 0, .1)
        d.text("ink_white", f"G{a.form + 1} {8 + 2 * a.form}.4 T", f * .35, (0, -W * .36 - .011, f / 2))


def _chain_stopper(d: Draw, a) -> None:
    s = a.w / 1.6
    with d.put(scale=s):
        d.box("paint", (1.6, 1.0, .05), r=.004)
        for y in (-1, 1):
            V = [(-.7, .05), (.7, .05), (.7, .3), (.35, .75), (-.2, .75), (-.7, .3)]
            d.add("paint", [(x, y * (.27 + q), z) for q in (0, .05) for x, z in V],
                  [f if y < 0 else f[::-1] for f in ([[5, 4, 3, 2, 1, 0], [6, 7, 8, 9, 10, 11]] + [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)])], soft=False, edge=.25)
            if d.fine:
                for x in (-.45, 0, .45):
                    d.add("paint", [(x + q, y * p, z) for q in (-.012, .012) for p, z in ((.32, .05), (.46, .05), (.32, .3))],
                          [f if y > 0 else f[::-1] for f in ([0, 2, 1], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5])], soft=False)
        d.box("steel", (.12, .54, .42), (-.55, 0, .05), r=.01)
        with d.put((.05, -.36, .62), axis=(0, 1, 0)):
            d.drum("steel", .045, .72, n=18)
        with d.put((.05, 0, .62), roll=-28):
            d.box("steel", (.12, .5, .5), (.05, 0, -.42), r=.012)
            d.box("steel", (.6, .12, .1), (-.35, 0, -.03), r=.01)
        d.chain("steel", [(-.95, 0, .13), (.0, 0, .16), (.95, 0, .13)], .055)
        feet(d, .72, .42, .03, .07, .05)


# --------------------------------------------------------------------------------------------------- bags, heaps, belts


def big_bag(d: Draw, at, turn: float, rnd, full: float = 1.0, h: float = 1.0) -> None:
    n = 9 if d.fine else 3
    with d.put(at, turn):
        V, F, nz = [], [], (12 if d.close else 8) if d.fine else 3
        ph = [rnd.random() * 6 for _ in range(3)]
        for k in range(nz):
            t = k / (nz - 1)
            bulge = .45 * (1 + .1 * math.sin(PI * min(1, t * 1.15)) - .06 * (t > .97))
            p = 4.5 - 1.5 * t
            for i in range(4 * n):
                u = 2 * PI * i / (4 * n)
                c, s = math.cos(u), math.sin(u)
                q = (abs(c) ** p + abs(s) ** p) ** (-1 / p) * bulge * (1 + .012 * math.sin(6 * u + ph[0] + 9 * t) + .01 * math.sin(11 * u + ph[1]))
                V.append((q * c, q * s, t * h * full))
        m = 4 * n
        for k in range(nz - 1):
            F += [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for i in range(m)]
        top = len(V)
        V += [(x * .62, y * .62, z + .03 * full) for x, y, z in V[(nz - 1) * m:]] + [(0, 0, h * full + .02)]
        F += [((nz - 1) * m + i, (nz - 1) * m + (i + 1) % m, top + (i + 1) % m, top + i) for i in range(m)]
        d.add("bag", V, [*F, *[(top + i, top + (i + 1) % m, top + m) for i in range(m)]])
        if d.fine:
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = np.array((sx * .36, sy * .36, h * full - .02))
                e = np.array((sx * rnd.uniform(.1, .5), sy * rnd.uniform(.1, .5), h * full + rnd.uniform(.0, .08)))
                m2 = (c + e) / 2 + (0, 0, rnd.uniform(.1, .2))
                with d.put((0, 0, 0)):
                    d.tube("strap", smooth_line([c, m2, e, (c * .8 + e * .2) + (.06 * sx, -.06 * sy, .03)], 4), .014, 5)
            d.panel("sign_white", .3, .2, (.05, -.5, h * full * .55), (0, -1, .02))
            d.text("ink", "1000 KG", .035, (.05, -.5015, h * full * .55), (0, -1, .02))


def _big_bags(d: Draw, a) -> None:
    n = int(a["count"])
    cols = 1 if n == 1 else 2 if n <= 4 else 3
    rows = math.ceil(n / cols) if n <= 6 else 2
    k = 0
    for lay in range(2):
        for r in range(rows):
            for c in range(cols):
                if k >= n:
                    return
                full = 1.0 if lay == 0 else a.rnd.uniform(.75, 1.0)
                off = .5 if lay else 0
                big_bag(d, ((c - (cols - 1) / 2 + off * .3) * 1.0 + a.rnd.uniform(-.03, .03), (r - (rows - 1) / 2) * 1.0, lay * 1.01), a.rnd.uniform(-6, 6), a.rnd, full)
                k += 1


def block(d: Draw, L: float, W: float, H: float, at=(0, 0, 0), turn: float = 0.0, studs: bool = True, tone=None) -> None:
    """A stacking block of concrete with its studs on top."""
    with d.put(at, turn):
        d.box("concrete", (L - .012, W - .006, H - .006), r=.018, tone=tone)
        if studs and d.fine:
            k = max(1, round(L / .8))
            for i in range(k):
                x = (i - (k - 1) / 2) * L / k
                b, t, hh = .15, .11, .09
                V = [(x + s * b, q * b, H - .006) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x + s * t, q * t, H - .006 + hh) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                d.add("concrete", V, [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], soft=False, tone=.5)


def wall(d: Draw, L: float, rows: int, at=(0, 0, 0), turn: float = 0.0, rnd=None, one=(1.6, .8, .8)) -> None:
    """A dry wall of stacking blocks along x."""
    bl, bw, bh = one
    n = max(1, round(L / bl))
    with d.put(at, turn):
        if d.far:
            return d.box("concrete", (n * bl, bw, rows * bh))
        for r in range(rows):
            cuts = [0] + ([.5] if r % 2 else []) + [i + (.5 if r % 2 else 1) for i in range(n if not r % 2 else n - 1)] + ([n] if r % 2 else [])
            for p, q in zip(cuts, cuts[1:]):
                block(d, (q - p) * bl, bw, bh, (((p + q) / 2 - n / 2) * bl + (rnd.uniform(-.006, .006) if rnd else 0), rnd.uniform(-.012, .012) if rnd else 0, r * bh), studs=r == rows - 1)


def _bulk_heap(d: Draw, a) -> None:
    L, W, H = a.w, a.d, a.h
    walls = a["walls"]
    look = "heap_" + a["what"]
    bw = .8
    back = W / 2 - (bw if walls != "none" else 0)
    n = 56 if d.close else 34 if d.near else 9
    slope = {"sand": .64, "gravel": .72, "coal": .75, "ore": .72, "salt": .62, "chips": .84, "soil": .75}[a["what"]]
    X, Y = np.meshgrid(np.linspace(-L / 2, L / 2, n), np.linspace(-W / 2, back, n))
    ph = [a.rnd.random() * 6.3 for _ in range(8)]
    ix = L / 2 - (bw if walls == "bay" else 0)
    Z = np.full_like(X, -9.0)
    tips = [(a.rnd.uniform(-.12, .12) * L, a.rnd.uniform(-.05, .05) * W, 1.0), (a.rnd.uniform(-.32, -.15) * L, a.rnd.uniform(-.15, .12) * W, .8), (a.rnd.uniform(.15, .32) * L, a.rnd.uniform(-.15, .12) * W, .84)]
    if walls != "none":
        tips = [(x, back - .12 * W - abs(y), h) for x, y, h in tips]
    edge = 1 + .05 * np.sin(3 * np.arctan2(Y, X) + ph[0]) + .03 * np.sin(7 * np.arctan2(Y, X) + ph[1])
    for x, y, h in tips:
        q = np.hypot(X - x, Y - y) * edge
        Z = np.maximum(Z, h * H - slope * (np.sqrt(q ** 2 + (.18 * H) ** 2) - .18 * H))
    if walls == "none":                                             # the foot stays inside its size
        Z = np.minimum(Z, slope * 1.1 * np.minimum(L / 2 - np.abs(X), W / 2 - np.abs(Y)))
    else:
        Z = np.minimum(Z, slope * 1.1 * (Y + W / 2))
        if walls == "back":
            Z = np.minimum(Z, slope * 1.1 * (L / 2 - np.abs(X)))
    bump = {"gravel": .03, "coal": .05, "ore": .05, "chips": .03}.get(a["what"], .015)
    Z = Z + bump * (np.sin(5.1 * X + ph[2]) * np.sin(4.3 * Y + ph[3]) + .6 * np.sin(9.7 * X + 6 * Y + ph[4]))
    if walls == "bay":
        X = np.clip(X, -ix, ix)
    Z = np.maximum(Z, -.02)
    d.grid(look, X, Y, Z, floor=.002)
    if d.fine and a["what"] in ("gravel", "coal", "ore"):              # lumps that rolled down
        for _ in range(60 if d.close else 26):
            t, side = a.rnd.uniform(-.48, .48), a.rnd.random()
            r = a.rnd.uniform(.02, .05)
            p = (t * L * .95, -W / 2 + a.rnd.uniform(.0, .12) * W, r * .5)
            d.ball(look, r, p, 5, a.rnd.uniform(.6, .9))
    if walls != "none":
        rows = max(2, math.ceil((H + .3) / .8))
        wall(d, L, rows, (0, W / 2 - bw / 2, 0), 0, a.rnd)
        if walls == "bay":
            for s in (-1, 1):
                wall(d, W - bw, max(2, rows - 1), (s * (L / 2 - bw / 2), -bw / 2, 0), 90, a.rnd)


def _conveyor(d: Draw, a) -> None:
    """A movable belt: its low end at −x, its head at +x."""
    L, W, H = a.w, a.d, a.h
    x0, z0 = -L / 2 + .45, .75
    x1, z1 = L / 2 - .3, H - .3
    ln, ang = math.hypot(x1 - x0, z1 - z0), math.degrees(math.atan2(z1 - z0, x1 - x0))
    bw = min(1.2, W * .42)
    with d.put((x0, 0, z0), roll=-ang):
        for s in (-1, 1):                                             # the lattice
            y = s * bw * .62
            for z in (-.42, 0):
                d.bar("paint", "RHS", (.07, .07), (0, y, z), (ln, y, z))
            k = max(3, round(ln / .8))
            for i in range(k if d.fine else 0):
                p, q = ln * i / k, ln * (i + 1) / k
                d.bar("paint", "RHS", (.04, .04), (p, y, -.42 if i % 2 else 0), (q, y, 0 if i % 2 else -.42))
        for z in np.arange(.3, ln - .2, 1.2) if d.fine else ():
            for s in (-1, 1):
                d.rod("steel", (z, s * bw * .2, .05), (z, s * bw * .58, .2), .045, 10)
            d.rod("steel", (z, -bw * .2, .05), (z, bw * .2, .05), .045, 10)
            d.rod("steel", (z, -bw * .55, -.36), (z, bw * .55, -.36), .04, 10)
        n = 12 if d.fine else 2
        ys = np.linspace(-1, 1, 7 if d.fine else 3)
        sag = .11 + .16 * np.clip(np.abs(ys) - .33, 0, 1) / .67
        X, Y = np.meshgrid(np.linspace(0, ln, n), ys * bw / 2, indexing="ij")
        d.grid("belt", X, Y, np.broadcast_to(sag, X.shape))
        d.panel("belt", ln, bw, (ln / 2, 0, -.31), (0, 0, -1), up=(0, 1, 0))
        for x, r in ((0, .2), (ln, .24)):
            d.rod("rubber", (x, -bw * .52, -.1), (x, bw * .52, -.1), r, 18)
            d.rod("steel", (x, -bw * .75, -.1), (x, bw * .75, -.1), .04, 8)
        d.box("paint2", (.5, .3, .32), (ln - .2, -bw * .9, -.26), r=.02)
        if a["load"] == "running" and d.fine:
            Xl, Yl = np.meshgrid(np.linspace(.3, ln - .05, 60), np.linspace(-.33, .33, 7) * bw, indexing="ij")
            d.grid("heap_gravel", Xl, Yl, .13 + .13 * (1 - (Yl / (.33 * bw)) ** 2) * (1 + .3 * np.sin(6 * Xl) * np.cos(2.7 * Xl)) - .0)
    with d.put((x0, 0, z0 + .12)):                                    # the feed hopper
        for s in (-1, 1):
            d.add("paint", [(-.35, s * bw * .5, 0), (.9, s * bw * .5, .25), (1.1, s * W * .42, .85), (-.45, s * W * .42, .85)], [[0, 1, 2, 3], [3, 2, 1, 0]], soft=False)
        d.add("paint", [(-.35, -bw * .5, 0), (-.35, bw * .5, 0), (-.45, W * .42, .85), (-.45, -W * .42, .85)], [[0, 1, 2, 3], [3, 2, 1, 0]], soft=False)
    xw = L * .12                                                      # legs and wheels
    zw = z0 + (xw - x0) * math.tan(math.radians(ang)) - .42
    for s in (-1, 1):
        d.bar("paint", "RHS", (.1, .1), (xw - .1, s * W * .44, .35), (xw + .5, s * bw * .62, zw + .15))
        d.bar("paint", "RHS", (.1, .1), (xw - .1, s * W * .44, .35), (x0 + .9, s * bw * .62, z0 - .3 + .9 * math.tan(math.radians(ang)) * .6))
        tyre_at(d, .35, .22, (xw - .1, s * W * .44 + (.05 if s > 0 else -.27), .35))
        d.bar("paint", "RHS", (.08, .08), (x0 + .1, s * bw * .62, 0), (x0 + .1, s * bw * .62, z0))
        d.box("paint", (.25, .25, .02), (x0 + .1, s * bw * .62, 0))
    d.bar("paint", "RHS", (.1, .1), (xw - .1, -W * .44, .35), (xw - .1, W * .44, .35))


def tyre_at(d: Draw, R: float, w: float, at) -> None:
    """A wheel with its tyre, its axle along y."""
    from .quay import tyre
    tyre(d, R, w, at, (0, 1, 0), n=26)
    with d.put(at, axis=(0, 1, 0)):
        d.turned("paint2", [(0, .35 * w), (.3 * R, .35 * w), (.35 * R, .25 * w), (.61 * R, .2 * w), (.61 * R, .8 * w), (.35 * R, .75 * w), (.3 * R, .65 * w), (0, .65 * w)], n=20)


def _hopper(d: Draw, a) -> None:
    """A hopper on legs a truck drives under: a grab fills it."""
    W, D, H = a.w, a.d, a.h
    leg, z0 = .24, H * .52
    for x in (-1, 1):
        for y in (-1, 1):
            d.box("paint", (leg, leg, H * .8), (x * (W / 2 - leg / 2 - .1), y * (D / 2 - leg / 2 - .1), .03), r=.01)
            d.box("paint", (.5, .5, .03), (x * (W / 2 - leg / 2 - .1), y * (D / 2 - leg / 2 - .1), 0))
        d.bar("paint", "RHS", (.14, .14), (x * (W / 2 - .22), -D / 2 + .3, z0 * .55), (x * (W / 2 - .22), D / 2 - .3, z0 * .95))
        d.bar("paint", "RHS", (.14, .14), (x * (W / 2 - .22), D / 2 - .3, z0 * .55), (x * (W / 2 - .22), -D / 2 + .3, z0 * .95))
    for z in (z0, H * .8):
        for y in (-1, 1):
            d.box("paint", (W - .3, .2, .2), (0, y * (D / 2 - .22), z), r=.008)
        for x in (-1, 1):
            d.box("paint", (.2, D - .3, .2), (x * (W / 2 - .22), 0, z), r=.008)
    top = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]
    low = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    zl = H * .42
    for t, look, lift in ((0, "paint", 0), (1, "dark_steel", .02)):
        k = 1 - .012 * t
        V = [(x * k, y * k, H * .82) for x, y in top] + [(x * k, y * k, H) for x, y in top] + [(x * k, y * k, zl) for x, y in low]
        F = [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)] + [[8 + i, 8 + (i + 1) % 4, (i + 1) % 4, i] for i in range(4)]
        d.add(look, V, F if t == 0 else [f[::-1] for f in F], soft=False)
    if d.fine:
        for i in range(4):
            p, q = np.array((*top[i], H)), np.array((*top[(i + 1) % 4], H))
            d.bar("paint", "RHS", (.09, .09), p, q)
        for s in (-1, 1):
            for t in np.linspace(-.3, .3, 3):
                d.bar("paint", "FLAT", (.1, .012), (t * W, s * (D / 2 + .01), H * .83), (t * W * .35, s * .52, zl + .05), up=(0, s, .5))
        d.box("paint2", (1.15, 1.15, .16), (0, 0, zl - .16), r=.008)
        d.rod("chrome", (.55, 0, zl - .08), (1.15, 0, zl - .08), .03, 10)
        d.rod("paint", (1.0, 0, zl - .08), (1.7, 0, zl - .08), .055, 12)
        x = -W / 2 - .05                                               # the ladder
        for y in (-.22, .22):
            d.rod("zinc", (x, y, .1), (x, y, H + .6), .02)
        for z in np.arange(.3, H + .5, .3):
            d.rod("zinc", (x, -.22, z), (x, .22, z), .012)
        for s in (-1, 1):
            d.panel("hazard", leg, 1.2, (s * (W / 2 - leg / 2 - .1), -D / 2 + .1 - .0012, .9))


def _grab(d: Draw, a) -> None:
    s = a.h / 2.6
    with d.put(scale=s):
        if a["kind"] == "clamshell":
            W = 1.7
            for m in (-1, 1):
                arc = [(m * (.02 + 1.02 * math.sin(t)), .95 - .93 * math.cos(t)) for t in np.linspace(0, 1.75, 9 if d.fine else 4)]
                P = [(x, z + .02) for x, z in arc] + [(m * .28, 1.28), (m * .08, 1.05)]
                k = len(P)
                for y in (-W / 2, W / 2 - .03):
                    V = [(x, y + q, z) for q in (0, .03) for x, z in P] + [(m * .02, y + q, 1.0) for q in (0, .03)]
                    f = list(range(k)) + [2 * k]
                    g = [2 * k + 1] + list(range(k, 2 * k))[::-1]
                    d.add("paint", V, [f if m > 0 else f[::-1], g if m > 0 else g[::-1]], soft=False)
                n = len(arc)
                V = [(x, y, z + .02) for y in (-W / 2, W / 2) for x, z in arc]
                F = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)]
                d.add("paint", V, F if m < 0 else [f[::-1] for f in F])
                d.add("dark_steel", [(x - m * .02 * (i > 0), y, z + .01) for y in (-W / 2 + .03, W / 2 - .03) for i, (x, _z) in enumerate(arc) for z in (_z + .02,)], [f[::-1] for f in F] if m < 0 else F)
                d.box("steel", (.05, W + .02, .16), (m * .03, 0, .0), r=.01)
                for y in (-W * .38, W * .38):
                    d.tube("paint", [(m * .82, y, .98), (m * .42, y, 2.25)], .055, 12)
            d.box("paint", (.95, W * .92, .28), (0, 0, 2.15), r=.03)
            for y in (-W * .3, W * .3):
                d.box("paint", (.5, .1, .35), (0, y, .98), r=.01)
            with d.put((0, -W * .42, 1.12), axis=(0, 1, 0)):
                d.drum("steel", .1, W * .84, n=20)
            for x in (-.16, .16):
                with d.put((x, -.2, 1.15), axis=(0, 1, 0)):
                    d.drum("dark_steel", .2, .4, n=22)
                for y in (-.12, .12) if d.fine else ():
                    d.rod("wire_rope", (x * 1.6, y, 1.2), (x * 1.6, y, 2.2), .014, 6)
        else:                                                         # "orange": six claws
            for i in range(6):
                with d.put((0, 0, 0), turn=60 * i):
                    P = [(.22, 1.3), (.75, 1.25), (1.0, .85), (.86, .42), (.5, .12), (.06, .0)]
                    P = smooth_line([(x, 0, z) for x, z in P], 3 if d.fine else 1)
                    wide = np.interp(np.linspace(0, 1, len(P)), (0, .35, .7, 1), (.12, .5, .42, .05))
                    V = [(x, y * w, z) for (x, _y, z), w in zip(P, wide) for y in (-.5, .5)]
                    F = [[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(len(P) - 1)]
                    d.add("paint", V, [f[::-1] for f in F])
                    d.add("dark_steel", [(x * .97 - .015, y, z + .015) for x, y, z in V], F)
                    d.tube("paint", [(x + .03, 0, z) for x, _y, z in P], [.07 - .05 * j / (len(P) - 1) for j in range(len(P))], 8)
                    d.rod("paint", (.86, 0, 1.12), (.62, 0, 1.55), .075, 12)
                    d.rod("chrome", (.62, 0, 1.55), (.36, 0, 2.0), .045, 10)
            d.drum("paint", .42, .3, (0, 0, 1.15), n=24, round_=.03)
            d.drum("paint", .2, .55, (0, 0, 1.45), n=20)
            d.drum("paint", .45, .3, (0, 0, 1.95), n=24, round_=.04)
        d.tube("steel", [(-.12, 0, 2.4), (-.12, 0, 2.5), *[(.12 * math.cos(t), 0, 2.5 + .1 * math.sin(t)) for t in np.linspace(PI, 0, 7)], (.12, 0, 2.4)], .035, 10)
        d.box("paint", (.4, .3, .2), (0, 0, 2.23), r=.02)


def _dunnage(d: Draw, a) -> None:
    """Timbers: stacked, or thrown on a heap."""
    L, b = a.w, .14
    rnd = a.rnd
    if a["laid"] == "stack":
        per = max(2, int(a.d / (b + .006)))
        rows = max(1, int((a.h - .06) / b))
        for x in (-L * .34, L * .34):
            d.box("wood_dark", (.08, a.d, .06), (x, 0, 0), r=.003)
        for r in range(rows):
            if d.far:
                d.box("wood_dark", (L, a.d, rows * b), (0, 0, .06))
                break
            for i in range(per if r < rows - 1 else max(1, per - rnd.randint(0, 3))):
                d.box("wood_dark" if rnd.random() < .7 else "wood", (L * (1 - .08 * rnd.random()), b - .004, b - .003), (rnd.uniform(-.03, .03) * L, (i - (per - 1) / 2) * (b + .004), .06 + r * b), turn=rnd.uniform(-.3, .3), r=.006)
        return
    n = 8 if d.far else 26
    z = 0.0
    for i in range(n):
        t = i / n
        k = max(.25, 1 - t) if d.fine else max(.4, 1 - t)
        ln = L * rnd.uniform(.45, .8)
        d.box("wood_dark" if rnd.random() < .6 else "wood", (ln, b, .09 if i % 3 else b), (rnd.uniform(-.16, .16) * L * k, rnd.uniform(-.38, .38) * a.d * k, (a.h - .12) * t ** 1.3), turn=rnd.uniform(-38, 38), tip=rnd.uniform(-5, 5) * (i > 6), roll=rnd.uniform(-6, 6) * (i > 6), r=.006)


S, M, L_ = "small", "middle", "large"
SAFE = ("blue", "yellow", "white", "orange", "green")
THINGS = (
    Thing("reel", "Steel reel", _reel, (3.2, 2.2, 3.0), (.9, .6, .9), (9.6, 5.5, 9.6), {"load": ("full", "half", "empty"), "what": ("cable", "wire", "hose"), "stand": ("cradle", "chocks")},
          colours=("blue", "yellow", "white", "orange", "rust"), group=L_, words="cable spool drum winch"),
    Thing("cable_drum", "Wooden cable drum", _cable_drum, (1.4, .9, .9), (.6, .4, .4), (2.8, 1.6, 1.6), {"load": ("full", "half", "empty"), "laid": ("upright", "flat")}, on="any", colours=("wood",), forms=4, words="reel spool"),
    Thing("pipe_rack", "Rack with pipes", _pipe_rack, (12.0, 2.4, 2.0), (4.0, 1.2, 1.0), (18.0, 4.0, 3.2), {"pipe": (.27, .11, .5, .76), "load": ("full", "half", "empty")}, colours=("yellow", "grey", "blue"), forms=3, group=L_, words="tubulars"),
    Thing("pipe_bundle", "Pipes on timbers", _pipe_bundle, (6.0, 1.2, .9), (2.0, .4, .25), (18.0, 6.0, 3.0), {"pipe": (.22, .06, .11, .4, .76, 1.2), "what": ("steel", "coated", "plastic", "zinc", "rusty"), "stack": ("heap", "bundle")}, on="any", forms=3, group=L_, words="tubes stack"),
    Thing("lifting_basket", "Basket or skip for lifting", _lifting_basket, (4.0, 1.4, 1.25), (2.0, 1.1, 1.0), (8.0, 2.4, 1.7), {"kind": ("basket", "skip")}, colours=SAFE, forms=5, words="cargo offshore cutting box"),
    Thing("gas_quad", "Gas bottles in a lifting frame", _gas_quad, (1.16, 1.16), colours=SAFE, forms=4, words="cylinder pack rack quad"),
    Thing("tank_container", "Tank container", _tank_container, (6.058, 2.438), (6.058, 2.438), (6.058, 2.438), colours=("blue", "white", "red", "grey", "green"), forms=4, group=L_, words="iso liquid"),
    Thing("half_height", "Half-height container", _half_height, (6.058, 2.438, 1.3), (6.058, 2.438, 1.15), (12.19, 2.438, 1.45), {"load": ("goods", "empty", "cover")}, colours=SAFE, forms=4, group=L_, words="open top offshore"),
    Thing("sea_fastening", "Sea-fastening pieces laid out", _sea_fastening, (2.4, 1.3), (1.8, 1.2), (6.0, 2.4), colours=("primer",), forms=4, words="brackets stoppers wedges plates"),
    Thing("spreader_beam", "Spreader beam on stands", _spreader, (5.0, 1.1), (2.0, 1.1), (12.0, 1.1), {"kind": ("beam", "pipe")}, colours=("yellow", "orange", "red"), forms=6, words="lifting beam bar"),
    Thing("grillage", "Grillage of beams", _grillage, (6.0, 3.0, .8), (3.0, 1.6, .5), (14.0, 6.0, 1.6), colours=("primer", "grey", "yellow"), forms=4, words="support frame transport"),
    Thing("chain_stopper", "Chain stopper", _chain_stopper, (1.6, 1.0), (1.0, .62), (3.2, 2.0), colours=("yellow", "grey", "primer"), words="mooring pawl"),
    Thing("big_bags", "Big bags", _big_bags, (2.0, 2.0), choices={"count": (4, 1, 2, 6, 9)}, on="any", colours=("white",), forms=5, group=L_, words="fibc sack sand"),
    Thing("bulk_heap", "Heap of loose goods", _bulk_heap, (9.0, 8.0, 2.4), (2.0, 2.0, .6), (40.0, 30.0, 9.0), {"what": HEAPS, "walls": ("none", "back", "bay")}, on="any", colours=("concrete",), forms=6, words="sand gravel coal ore salt pile bunker bay stockpile"),
    Thing("conveyor", "Belt conveyor on wheels", _conveyor, (12.0, 2.4, 4.2), (6.0, 1.6, 2.4), (24.0, 3.2, 9.0), {"load": ("still", "running")}, colours=("yellow", "blue", "orange", "green"), words="stacker belt"),
    Thing("hopper", "Hopper on legs", _hopper, (5.0, 5.0, 7.0), (3.2, 3.2, 5.0), (9.0, 9.0, 12.0), colours=("blue", "yellow", "grey"), words="bunker funnel grab"),
    Thing("grab", "Grab put down", _grab, (2.1, 1.75, 2.6), (1.0, .8, 1.3), (4.4, 3.6, 5.4), {"kind": ("clamshell", "orange")}, on="any", colours=("yellow", "orange", "grey", "red"), words="bucket claw bulk"),
    Thing("dunnage", "Timbers", _dunnage, (2.4, 1.2, .8), (1.0, .5, .25), (6.0, 2.6, 1.8), {"laid": ("stack", "heap")}, on="any", colours=("wood",), forms=6, group=M, words="wood beams sleepers bearers"),
)
