"""The small buildings of a garden (task 1015c): shed, garage, carport, greenhouse, summer house, pergola, playhouse, chicken run, rabbit
hutch, log store. The front, with the door, to -y."""
from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, oblong

BRICKS = ("#8e4a36", "#9a5a40", "#7a3f31", "#a5704c", "#5e4a44")


# ---------------------------------------------------------------------------------------------------------------------
# roofs, doors, windows
# ---------------------------------------------------------------------------------------------------------------------

def slope(d: Draw, cover: str, w: float, L: float, at, pitch: float, rz=0.0, colour=""):
    """One face of a roof: ``w`` along the eave, ``L`` up the slope from the middle of its foot at ``at``."""
    with d.at(at, rz=rz):
        with d.at(rx=-(90 - pitch)):
            if cover == "sheet":
                d.ribbed("paint" + colour, w, L, pitch=.076 if w < 4 else .11, depth=.018, thick=0.0)
            elif cover == "fibre":
                d.ribbed("concrete#8c8b84", w, L, pitch=.177, depth=.045, thick=0.0)
            elif cover == "seam":
                d.ribbed("zinc" if not colour else "paint" + colour, w, L, pitch=.42, depth=.025, seam=True)
            elif cover == "tiles":
                tiles(d, "tiles" + (colour or "#8a4a33"), w, L)
            elif cover == "milk":
                d.ribbed("milk", w, L, pitch=.076, depth=.018)
            else:                                                    # felt on boards, rolled out across, or shingles
                d.box("wood#a98a5c", (w - .03, .016, L - .01), (0, .012, L / 2), along=0)
                n = max(1, round(L / (.24 if cover == "shingles" else .85)))
                for i in range(n):
                    if cover == "shingles" and not d.far:
                        k = max(2, round(w / .33))
                        for j in range(k):
                            d.box("felt" + (colour or "#4a4441"), (w / k - .008, .005, L / n + .03), (-w / 2 + (j + .5) * w / k, -.002 - .003, (i + .5) * L / n), rx=-1.2, tone=d.rnd.random())
                    else:
                        d.box("felt" + (colour or "#4d5052"), (w, .005, L / n + (.05 if i else 0)), (0, -.004, (i + .5) * L / n), rx=-.35, along=0)


def tiles(d: Draw, look, w, L):
    """Pantiles: a wave across, a step at every course."""
    if d.far:
        return d.box(look, (w, .04, L), (0, 0, L / 2))
    n, c = max(2, round(w / .21)), max(1, round(L / .33))
    k = d.n(8, 4)
    f = np.arange(k) / k
    x = np.concatenate([(i + f) / n for i in range(n)] + [[1.0]]) * w - w / 2
    y = -np.concatenate([np.tile(.034 * np.maximum(np.sin(2 * math.pi * f), -.35), n), [0.0]])
    zs, lift = [], []
    for i in range(c):
        zs += [i * L / c, (i + 1) * L / c - .001]
        lift += [.030, .004]
    P = np.stack([np.stack([x, y - q, np.full(len(x), z)], 1) for z, q in zip(zs, lift)], 1)
    d.grid(look, P, angle=42)


def roof(d: Draw, kind, cover, w, dep, h, rise, over=.10, colour="", trim="wood", joined=""):
    """A roof over w x dep whose walls end at ``h`` (the lowest). Returns the four walls' tops: front(x), back(x), left(y), right(y)."""
    L0, R0 = (0 if joined == "left" else over), (0 if joined == "right" else over)
    if kind == "gable":                                               # the ridge runs from front to back
        half = w / 2
        p = math.degrees(math.atan2(rise, half))
        for s, o in ((-1, L0), (1, R0)):
            run = (half + o) / math.cos(math.radians(p))
            z = h - o * math.tan(math.radians(p))
            slope(d, cover, dep + 2 * over, run, (s * (half + o), 0, z + .02), p, rz=90 if s > 0 else -90, colour=colour)
            for y in (-dep / 2 - over, dep / 2 + over):                # the boards along the gable
                a, b = np.array([s * (half + o), y, z - .035]), np.array([0, y, h + rise - .035])
                m, q = (a + b) / 2, b - a
                d.box(trim, (float(np.linalg.norm(q)), .02, .12), m, ry=-math.degrees(math.atan2(q[2], q[0])))
        if cover == "tiles":
            d.tube("tiles" + (colour or "#8a4a33"), [(0, -dep / 2 - over, h + rise + .03), (0, dep / 2 + over, h + rise + .03)], .085, n=10)
        else:
            d.box({"sheet": "paint" + colour, "seam": "zinc"}.get(cover, "felt" + (colour or "#4d5052")), (.20, dep + 2 * over, .012), (-.075, 0, h + rise + .018), ry=-p, along=1)
            d.box({"sheet": "paint" + colour, "seam": "zinc"}.get(cover, "felt" + (colour or "#4d5052")), (.20, dep + 2 * over, .012), (.075, 0, h + rise + .018), ry=p, along=1)

        def front(x):
            return h + rise * (1 - abs(x) / half)
        return front, front, lambda y: h, lambda y: h
    up = -1 if kind == "lean_to" else 1                              # +1: the front is the high side
    p = math.degrees(math.atan2(rise, dep))
    ends = dep / 2 + over
    run = (dep + 2 * over) / math.cos(math.radians(p))
    low = h - over * math.tan(math.radians(p))
    sx = (R0 - L0) / 2
    slope(d, cover, w + L0 + R0, run, (sx, up * ends, low + .02), p, rz=180 if up > 0 else 0, colour=colour)
    hi, wide = h + rise + over * math.tan(math.radians(p)), w + L0 + R0
    t = .06 if cover in ("milk", "sheet", "fibre") else .10
    for y, z in ((-up * ends, hi), (up * ends, low)):
        d.box(trim, (wide, .022, t), (sx, y, z - t * .35))
    for x in (-w / 2 - L0, w / 2 + R0):
        d.box(trim, (.022, run, t), (x, 0, (hi + low) / 2 - t * .35), rx=-up * p)

    def at(y):
        return h + rise * (.5 - up * y / dep)
    return (lambda x: at(-dep / 2)), (lambda x: at(dep / 2)), at, at


def leaf(d: Draw, look, w, h, at, angle=0.0, left=True, style="ledged", glass=0.0, metal="paint#22252a"):
    """A door's leaf in the front, hinged at ``at`` (the foot of its hinge side), opened ``angle`` degrees outwards."""
    s = 1 if left else -1
    with d.at(at, rz=-s * angle):
        with d.at((s * w / 2, 0, 0)):
            holes = [(-w / 2 + .10, h - glass, w / 2 - .10, h - .12)] if glass else []
            if style == "sheet":
                d.ribbed(look, w, h, pitch=.12, depth=.012, round_=False)
                for z in (.03, h - .03):
                    d.box(look, (w, .03, .05), (0, .012, z))
            elif style == "panel":
                d.wall(look, w, h, .04, holes=holes)
                if not d.far:
                    for z0, z1 in ((.18, (h - glass - .1 if glass else h * .48)), *(() if glass else ((h * .55, h - .16),))):
                        d.box(look, (w - .26, .012, z1 - z0), (0, -.024, (z0 + z1) / 2), r=.005)
            else:
                d.boards(look, w, h, board=.115, thick=.02, up=True, holes=holes)
                if not d.far:
                    for z in (.22, h * .52, h - .22):
                        d.box(look, (w - .03, .02, .10), (0, .02, z))
                    for z in (.22, h - .22):
                        d.box(metal, (w * .55, .005, .035), (-s * w * .2, -.013, z))
                        if d.close:
                            for k in range(4):
                                d.bolt("steel", (-s * w * .42 + s * k * w * .13, -.016, z), .005, "-y")
            if glass:
                x0, z0, x1, z1 = holes[0]
                d.box("glass", (x1 - x0, .005, z1 - z0), ((x0 + x1) / 2, .004, (z0 + z1) / 2))
                if not d.far:
                    d.box(look, (.022, .03, z1 - z0), (0, 0, (z0 + z1) / 2))
                    d.box(look, (x1 - x0, .03, .022), (0, 0, (z0 + z1) / 2))
            if not d.far:
                d.tube(metal, [(s * (w / 2 - .07), -.012, h * .47), (s * (w / 2 - .07), -.055, h * .48), (s * (w / 2 - .07), -.055, h * .54), (s * (w / 2 - .07), -.012, h * .55)], .008, spline=3)


def window(d: Draw, w, h, at, look="painted#e6e5df", rz=0.0, bars=True):
    """A window in a wall whose hole is w x h, ``at`` = the middle of its foot."""
    with d.at(at, rz=rz):
        d.box("glass", (w, .005, h), (0, .012, h / 2))
        for x in (-w / 2 + .02, w / 2 - .02):
            d.box(look, (.045, .05, h + .05), (x, -.006, h / 2))
        for z in (.02, h - .02):
            d.box(look, (w - .05, .05, .045), (0, -.006, z))
        if bars and not d.far:
            d.box(look, (.022, .03, h), (0, 0, h / 2))
            if h > .5:
                d.box(look, (w, .03, .022), (0, 0, h / 2))
        d.box(look, (w + .10, .07, .025), (0, -.03, -.018))


def inside(d: Draw, w, dep, h, rnd):
    """What stands in a shed whose door is open."""
    if d.far:
        return
    y = dep / 2 - .22
    sw = min(w - .15, 1.8)
    for z in (.62, 1.05, 1.45):
        if z > h - .25:
            break
        d.box("wood#b89a6a", (sw, .30, .022), (0, y + .04, z))
        x = -sw / 2 + .12
        while x < sw / 2 - .10:
            q, c = rnd.random(), rnd.choice(("#2f6d3a", "#c23a22", "#2b5f9e", "#d8a21a", "#d9d6cc", "#3a3a3c"))
            if q < .35:
                d.turned("clay#b0603c", [(0, 0), (.055, 0), (.075, .13), (.083, .13), (.083, .155), (.07, .155), (.05, .02), (0, .02)], (x, y, z + .012))
                x += .19
            elif q < .65:
                d.turned("plastic" + c, [(0, 0), (.075, 0), (.08, .01), (.08, .17), (.07, .18), (0, .18)], (x, y, z + .012))
                x += .18
            else:
                b = rnd.uniform(.18, .32)
                d.box("board#b08a58" if q < .85 else "plastic" + c, (b, .22, rnd.uniform(.12, .22)), (x + b / 2 - .05, y, z + .012 + .10))
                x += b + .03
    for x in (-sw / 2 + .02, sw / 2 - .02):
        d.box("wood#b89a6a", (.04, .28, min(1.5, h - .2)), (x, y + .04, min(1.5, h - .2) / 2))
    if w > 1.7 and dep > 1.7:
        d.other("mower", (-w / 2 + .42, dep / 2 - 1.05, .03), rz=180, number=3)
    for i in range(3):
        d.other("tool", (w / 2 - .10, dep / 2 - .55 - .17 * i, .02), rz=90, kind=("spade", "rake", "broom")[i], number=i, pose="lean")


# ---------------------------------------------------------------------------------------------------------------------
# shed
# ---------------------------------------------------------------------------------------------------------------------

def _shed_h(a):
    w, dep = a.w, a.d
    h = {"plastic": 1.85, "metal": 1.75}.get(a["wall"], 1.95)
    rise = {"gable": min(w, 3.6) / 2 * (.62 if a["wall"] == "brick" else .44), "mono": .13 * dep + .08, "lean_to": .20 * dep, "flat": .035 * dep}[a["roof"]]
    if a["roof"] == "flat":
        h += .12
    return h, rise


def _shed_tall(a):
    h, rise = _shed_h(a)
    return round(h + rise + .20, 2)


def _shed_door(a):
    return 1.5 if a.w >= 2.4 and a["wall"] in ("wood", "metal", "plastic") else min(.86, a.w - .34)


def _shed(d: Draw, a):
    w, dep = a.w, a.d
    h, rise = _shed_h(a)
    wall, z0 = a["wall"], .09
    dw = _shed_door(a)
    dh = min(1.86, h - .12) if wall != "metal" else h - .10
    front_top = h + (rise if a["roof"] in ("mono", "flat") else 0)
    dx = 0.0 if dw > 1 or w < 2.2 else -w / 2 + dw / 2 + .30
    t = {"wood": .02, "metal": .006, "plastic": .04, "brick": .10}[wall]
    look = {"wood": "wood", "metal": "paint", "plastic": "plastic", "brick": "brick"}[wall]
    trim = {"wood": "wood", "metal": "paint", "plastic": "plastic#e4e2da", "brick": "painted#e6e5df"}[wall]
    cover = {"wood": ("felt", "shingles", "felt", "sheet")[a.form], "metal": "sheet", "plastic": "plastic", "brick": "tiles" if a["roof"] == "gable" else "felt"}[wall]
    colour = {"sheet": "#4a4e50" if wall == "wood" else "#5c6163", "plastic": ""}.get(cover, "")
    with d.at((0, 0, z0)):
        if cover == "plastic":
            tops = _plastic_roof(d, a["roof"], w, dep, h, rise)
        else:
            tops = roof(d, a["roof"], cover, w, dep, h, rise, .09 if wall != "brick" else .14, colour, trim)
        ww = .6 if w > 2 else .42
        wx = w / 2 - .22 - ww / 2 if dx else None
        door = (dx - dw / 2, 0, dx + dw / 2, dh)
        win = [] if wx is None or wall == "metal" else [(wx - ww / 2, 1.05, wx + ww / 2, 1.05 + .55)]
        side = [(-ww / 2, 1.02, ww / 2, 1.57)] if not win and dep > 1.5 and wall != "metal" else []
        rows = (((0, -dep / 2, 0), 0, w, tops[0], [door, *win]), ((0, dep / 2, 0), 180, w, lambda x: tops[1](-x), []),
                ((-w / 2, 0, 0), -90, dep, lambda x: tops[2](-x), side), ((w / 2, 0, 0), 90, dep, tops[3], []))
        for at, rz, wide, top, holes in rows:
            if wall == "wood":
                d.boards(look, wide, h, at, board=(.125, .125, .145, .10)[a.form], thick=t, up=a.form in (1, 3), lap=.012 if a.form != 3 else 0.0, holes=holes, rz=rz, top=top)
            elif wall == "metal":
                d.ribbed(look, wide, h, at, pitch=.15, depth=.014, round_=False, rz=rz, holes=holes, top=top)
            elif wall == "plastic":
                _moulded(d, look, wide, at, rz, holes, top)
            else:
                d.wall(look, wide, h, t, at, holes, rz, top)
        if not d.far:
            for x in (-w / 2, w / 2):
                for y in (-dep / 2, dep / 2):
                    zt = (tops[2] if x < 0 else tops[3])(y)
                    if wall in ("wood", "metal"):
                        d.stand(trim, (.055, .055, zt), (x, y, 0))
                    elif wall == "plastic":
                        d.stand(trim, (.075, .075, zt), (x, y, 0), r=.02)
        fr = trim if wall != "brick" else "painted#e6e5df"
        for x in (door[0] - .02, door[2] + .02):
            d.stand(fr, (.05, .06, dh + .04), (x, -dep / 2 - .008, 0))
        d.box(fr, (dw + .09, .06, .05), (dx, -dep / 2 - .008, dh + .03))
        d.stand("wood#8f7a58" if wall != "brick" else "concrete#9a9890", (w - .04, dep - .04, .03), (0, 0, -.03))
        if win:
            window(d, ww, .55, (wx, -dep / 2, 1.05), fr)
        if side:
            window(d, ww, .55, (-w / 2, 0, 1.02), fr, rz=-90)
        op = 105 if a["door"] == "open" else 0
        leaves = ((dw / 2, door[0], True), (dw / 2, door[2], False)) if dw > 1 else ((dw, door[0], True),)
        style = {"wood": "ledged", "metal": "sheet", "plastic": "panel", "brick": "ledged"}[wall]
        for i, (lw, x, left) in enumerate(leaves):
            leaf(d, {"brick": "painted#2f5d45"}.get(wall, look), lw - .012, dh - .02, (x + (.006 if left else -.006), -dep / 2 - .025, .01), op * (.93 if i else 1), left, style)
        if op:
            inside(d, w - .1, dep - .1, h, a.rnd)
    if wall == "brick":
        d.stand("concrete#9a9890", (w + .12, dep + .12, z0), (0, 0, 0))
    elif not d.far:
        for x in np.linspace(-w / 2 + .10, w / 2 - .10, max(2, round(w / .8))):
            d.stand("wood#8f8a58", (.07, dep, .06), (x, 0, 0), along=1)
    else:
        d.stand("wood#6f6a48", (w - .06, dep - .06, .06), (0, 0, 0))


def _moulded(d: Draw, look, w, at, rz, holes, top):
    """A plastic wall: panels with a raised board pattern."""
    d.wall(look, w, 1, .03, at, holes, rz, top)
    if d.far:
        return
    n = max(1, round(w / .62))
    with d.at(at, rz=rz):
        for i in range(n):
            x = -w / 2 + (i + .5) * w / n
            pw = w / n - .10
            cut = [q for q in holes if q[0] < x + pw / 2 and q[2] > x - pw / 2]
            z = .10
            while z < 3:
                zt = z + .115
                if zt > min(top(x - pw / 2), top(x + pw / 2)) - .04:
                    break
                if not any(q[1] - .03 < zt and q[3] + .03 > z for q in cut):
                    d.box(look, (pw, .014, .10), (x, -.020, z + .05), r=.006)
                z = zt


def _plastic_roof(d: Draw, kind, w, dep, h, rise):
    """A roof of moulded panels, thicker at its rim."""
    look = "plastic#5a5f60"
    o = .08
    if kind == "gable":
        p = math.degrees(math.atan2(rise, w / 2))
        run = (w / 2 + o) / math.cos(math.radians(p))
        for s in (-1, 1):
            with d.at((s * (w / 4 + o / 2), 0, h + rise / 2 - o / 2 * math.tan(math.radians(p)) + .03), ry=s * p):
                d.box(look, (run, dep + 2 * o, .05), r=.015)
                if not d.far:
                    for y in np.linspace(-dep / 2 + .2, dep / 2 - .2, max(2, round(dep / .5))):
                        d.box(look, (run - .10, .24, .02), (0, y, .03), r=.008)
        d.box(look, (.18, dep + 2 * o + .02, .06), (0, 0, h + rise + .035), r=.02)

        def front(x):
            return h + rise * (1 - abs(x) / (w / 2))
        return front, front, lambda y: h, lambda y: h
    up = -1 if kind == "lean_to" else 1
    p = math.degrees(math.atan2(rise, dep))
    with d.at((0, 0, h + rise / 2 + .03), rx=-up * p):
        d.box(look, (w + 2 * o, (dep + 2 * o) / math.cos(math.radians(p)), .05), r=.015)
        if not d.far:
            for x in np.linspace(-w / 2 + .25, w / 2 - .25, max(2, round(w / .5))):
                d.box(look, (.24, dep, .02), (x, 0, .03), r=.008)

    def at(y):
        return h + rise * (.5 - up * y / dep)
    return (lambda x: at(-dep / 2)), (lambda x: at(dep / 2)), at, at


def _shed_free(a):
    dw = _shed_door(a)
    x = 0.0 if dw > 1 or a.w < 2.2 else -a.w / 2 + dw / 2 + .30
    r = dw / 2 if dw > 1 else dw
    return [oblong(dw + (2 * r * .3 if dw > 1 else .5), r + .35, x, -a.d / 2 - (r + .35) / 2)]


# ---------------------------------------------------------------------------------------------------------------------
# garage, carport
# ---------------------------------------------------------------------------------------------------------------------

def _garage_fits(a):
    w, dep, h = a["size"]
    if a["cars"] == 2:
        w = max(w, 5.2) if w != 3.0 else 5.8
    else:
        w = min(w, 4.2)
    return {**a, "size": (w, dep, h)}


def _garage_rise(a):
    return {"gable": a.w / 2 * .72 if a["wall"] == "brick" else a.w / 2 * .36, "mono": .09 * a.d, "flat": .10}[a["roof"]]


def _garage_tall(a):
    return round(a.h + _garage_rise(a) + (.12 if a["roof"] == "gable" else .06), 2)


def _garage_doors(a):
    """[(middle, width)] of its doors."""
    if a["cars"] == 1:
        return [(0.0, min(2.5, a.w - .50))]
    return [(0.0, min(4.9, a.w - .7))] if a["door"] == "sectional" else [(s * (a.w / 4 - .02), min(2.4, a.w / 2 - .42)) for s in (-1, 1)]


def _garage(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    wall, rise = a["wall"], _garage_rise(a)
    look = {"brick": "brick", "concrete": "concrete", "sheet": "paint", "wood": "wood"}[wall]
    t = {"brick": .105, "concrete": .08, "sheet": .006, "wood": .022}[wall]
    joined = {"alone": "", "left": "left", "right": "right"}[a["joined"]]
    dh = min(2.12, h - .22)
    doors = _garage_doors(a)
    if a["roof"] == "flat":                                         # a low rim of zinc or concrete round a flat felt roof
        def flat(_q):
            return h + .10
        tops = (flat,) * 4
        d.stand("felt#4b4d4e", (w - .12, dep - .12, .05), (0, 0, h - .02))
        rim = {"brick": "zinc", "concrete": "concrete#a3a19a", "sheet": "paint", "wood": "wood"}[wall]
        for y in (-dep / 2, dep / 2):
            d.stand(rim, (w + .05, t + .06, .035), (0, y, h + .10))
        for x in (-w / 2, w / 2):
            d.stand(rim, (t + .06, dep + .05, .035), (x, 0, h + .10))
        if not d.far:
            d.tube("zinc", [(w / 2 + .06, dep / 2 - .15, h - .05), (w / 2 + .06, dep / 2 - .15, .05)] if joined != "right" else [(-w / 2 - .06, dep / 2 - .15, h - .05), (-w / 2 - .06, dep / 2 - .15, .05)], .035)
    else:
        cover = {"brick": "tiles", "concrete": "fibre", "sheet": "sheet", "wood": "shingles"}[wall]
        tops = roof(d, a["roof"], cover, w, dep, h, rise, .18 if a["roof"] == "gable" else .08, {"sheet": "#5c6163"}.get(cover, ""), "painted#e6e5df" if wall in ("brick", "concrete") else "wood" if wall == "wood" else "paint", joined)
    gap = [(x - q / 2, 0, x + q / 2, dh) for x, q in doors]
    side = [] if dep < 5 or joined == "right" else [(dep / 2 - 1.5, 0, dep / 2 - .65, 2.0)] if a.form == 0 else [(-.4, 1.35, .4, 1.85)]
    rows = (((0, -dep / 2 + t / 2, 0), 0, w, tops[0], gap), ((0, dep / 2 - t / 2, 0), 180, w, lambda x: tops[1](-x), []),
            ((-w / 2 + t / 2, 0, 0), -90, dep - 2 * t, lambda x: tops[2](-x), []), ((w / 2 - t / 2, 0, 0), 90, dep - 2 * t, tops[3], side))
    for at, rz, wide, top, holes in rows:
        if wall == "wood":
            d.boards(look, wide, h, at, board=.14, thick=t, up=True, holes=holes, rz=rz, top=top)
        elif wall == "sheet":
            d.ribbed(look, wide, h, at, pitch=.20, depth=.03, round_=False, rz=rz, holes=holes, top=top)
        elif wall == "concrete":
            d.wall(look, wide, h, t, at, holes, rz, top)
            if not d.far:                                            # panels, a joint between two
                with d.at(at, rz=rz):
                    for x in np.arange(-wide / 2 + 1.0, wide / 2 - .3, 1.0):
                        if not any(q[0] - .05 < x < q[2] + .05 for q in holes):
                            d.stand(look, (.09, .03, top(x) - .02), (x, -t / 2 - .010, 0))
        else:
            d.wall(look, wide, h, t, at, holes, rz, top)
    if wall in ("wood", "sheet") and not d.far:
        for x in (-w / 2, w / 2):
            for y in (-dep / 2, dep / 2):
                d.stand(look, (.10, .10, (tops[2] if x < 0 else tops[3])(y) - .02), (x, y, 0))
    d.stand("concrete#97958d", (w - .02, dep - .02, .025), (0, 0, 0))
    if side:
        x0, z0, x1, z1 = side[0]
        if z0:
            window(d, x1 - x0, z1 - z0, (w / 2 - t / 2 + .03, (x0 + x1) / 2, z0), rz=90)
        else:
            with d.at((w / 2 - .02, 0, .02), rz=90):
                leaf(d, "painted#e6e5df", x1 - x0 - .02, z1 - .04, (x0 + .01, 0, 0), 0, True, "panel", .75)
    dl = "wood" if wall == "wood" else "painted" if a["door"] == "swing" else "paint"
    if wall in ("brick", "concrete"):
        dl += ("#e6e5df", "#5b2f22", "#2f5d45", "#50565a")[(a.form * 2 + len(a["door"])) % 4]
    for x, q in doors:
        garage_door(d, a["door"], dl, q, dh, (x, -dep / 2 + t / 2 + .03, .015), a["state"] == "open")
        if not d.far:
            for s in (-1, 1):
                d.stand("painted#e6e5df" if wall != "wood" else "wood", (.07, .05, dh + .02), (x + s * (q / 2 + .015), -dep / 2 + .01, 0))
            d.box("painted#e6e5df" if wall != "wood" else "wood", (q + .16, .05, .08), (x, -dep / 2 + .01, dh + .05))
    if a["state"] == "open" and not d.far:
        inside(d, min(w - .4, 3.2), dep - .4, h, a.rnd)
        d.other("bike", (-w / 2 + .50, dep / 2 - 1.8, .03), rz=90, kind="town", pose="stand")
        d.other("tyres", (w / 2 - .55, dep / 2 - .7, .03))


def garage_door(d: Draw, kind, look, w, h, at, is_open):
    with d.at(at):
        if kind == "swing":
            for left in (True, False):
                leaf(d, look, w / 2 - .01, h - .02, ((-1 if left else 1) * w / 2, -.05, 0), 100 if is_open else 0, left, "ledged", .0)
            return
        if is_open:
            if kind == "roller":
                d.tube("paint#8d9091", [(-w / 2, .22, h + .12), (w / 2, .22, h + .12)], .16, n=16)
                return
            with d.at((0, .06 if kind == "sectional" else -.75, h - .03), rx=90 if kind == "sectional" else 84):
                _door_face(d, kind, look, w, h)
            return
        _door_face(d, kind, look, w, h)


def _door_face(d: Draw, kind, look, w, h):
    if d.far:
        return d.wall(look, w, h, .03)
    if kind == "roller":
        n = d.n(18, 18)
        z = np.linspace(0, h, n * 4 + 1)
        f = (np.arange(n * 4 + 1) % 4) / 4
        y = -.012 * np.sin(math.pi * np.minimum(f * 4 / 3, 1.0))
        d.bent(look, w, np.stack([y, z], 1), angle=50)
    elif kind == "sectional":
        n = max(4, round(h / .5))
        for i in range(n):
            z0 = i * h / n
            d.box(look, (w, .04, h / n - .004), (0, 0, z0 + h / n / 2), r=.006)
            m = max(3, round(w / .62))
            for j in range(m):
                d.box(look, (w / m - .12, .012, h / n - .17), (-w / 2 + (j + .5) * w / m, -.022, z0 + h / n / 2), r=.006)
        d.box("steel", (.14, .03, .03), (0, -.04, .28), r=.01)
    else:                                                            # up and over: pressed upright ribs
        d.ribbed(look, w - .06, h - .06, (0, .0, .03), pitch=.10, depth=.012, round_=False)
        for x in (-w / 2 + .025, w / 2 - .025):
            d.stand(look, (.05, .035, h), (x, 0, 0))
        for z in (.025, h - .025):
            d.box(look, (w, .035, .05), (0, 0, z))
        d.box("steel", (.12, .03, .035), (0, -.03, h * .42), r=.01)
        d.turned("steel", [(0, 0), (.022, 0), (.022, .03), (0, .03)], (0, -.012, h * .42 + .10), rx=90)


def _garage_free(a):
    return [oblong(q + .3, 5.0 if a["door"] != "swing" else 5.5, x, -a.d / 2 - (2.5 if a["door"] != "swing" else 2.75)) for x, q in _garage_doors(a)]


def _carport(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    steel = a["frame"] == "steel"
    look = "paint" if steel else "wood"
    p, beam = (.09, .16) if steel else (.13, .20)
    n = 3 if dep > 4.4 else 2
    for x in (-w / 2 + p, w / 2 - p):
        for y in np.linspace(-dep / 2 + .35, dep / 2 - .35, n):
            d.stand(look, (p, p, h - beam - .10), (x, y, .02))
            d.stand("zinc", (p + .05, p + .05, .02), (x, y, 0))
            if not steel and not d.far:
                for s in (-1, 1):
                    if abs(y + s * .4) < dep / 2:
                        d.box(look, (.07, .07, .62), (x, y + s * .22, h - beam - .34), rx=-s * 45)
        d.box(look, (p * .7, dep, beam), (x, 0, h - beam / 2 - .10))
    m = max(3, round(dep / .7))
    for y in np.linspace(-dep / 2 + .05, dep / 2 - .05, m):
        d.box(look, (w, .06, .13), (0, y, h - .055))
    slope(d, "milk" if a.form else "seam", w + .06, dep + .10, (0, -dep / 2 - .05, h + .02), 1.2)
    if a["store"] == "yes" and not d.far:
        d.other("shed", (0, dep / 2 + .02 - .75, 0), size=(min(w - .5, 3), 1.4), wall="wood", roof="flat", number=1)


# ---------------------------------------------------------------------------------------------------------------------
# greenhouse, summer house, pergola, playhouse
# ---------------------------------------------------------------------------------------------------------------------

def _greenhouse(d: Draw, a):
    w, dep, h, ridge = a.w, a.d, 1.45, a.h
    look, b = ("alu", .030) if a["frame"] == "alu" else ("paint", .030) if a["frame"] == "painted" else ("wood", .045)
    z0 = .16
    d.stand("concrete#9b988f" if a["frame"] != "wood" else "brick#8e4a36", (w + .06, .10, z0), (0, -dep / 2, 0))
    d.stand("concrete#9b988f" if a["frame"] != "wood" else "brick#8e4a36", (w + .06, .10, z0), (0, dep / 2, 0))
    for x in (-w / 2, w / 2):
        d.stand("concrete#9b988f" if a["frame"] != "wood" else "brick#8e4a36", (.10, dep - .1, z0), (x, 0, 0))
    hw, slopeL = w / 2, math.hypot(w / 2, ridge - h)
    pit = math.degrees(math.atan2(ridge - h, hw))
    n = max(2, round(dep / .62))
    ys = np.linspace(-dep / 2, dep / 2, n + 1)
    dw = min(.72, w - .5)
    for s in (-1, 1):
        for y in ys if not d.far else ys[[0, -1]]:
            d.stick_square(look, (s * hw, y, z0), (s * hw, y, h), b)
            d.stick_square(look, (s * hw, y, h), (0, y, ridge), b)
        for z in (z0 + .02, h):
            d.stick_square(look, (s * hw, -dep / 2, z), (s * hw, dep / 2, z), b * 1.2)
        d.box("glass", (.004, dep, h - z0), (s * hw, 0, (h + z0) / 2))
        with d.at((s * hw / 2, 0, (h + ridge) / 2), ry=s * pit):
            d.box("glass", (slopeL, dep, .004))
            if not d.far:                                            # a roof light, a little open
                with d.at((-s * slopeL * .24, dep / 4 if s < 0 else -dep / 4, .02), ry=-s * 16):
                    d.box("glass", (slopeL * .46, .58, .004), (s * slopeL * .2, 0, .02))
                    for y in (-.29, .29):
                        d.box(look, (slopeL * .46, .024, .024), (s * slopeL * .2, y, .02))
                    d.box(look, (.024, .6, .024), (s * slopeL * .43, 0, .02))
    d.stick_square(look, (0, -dep / 2, ridge), (0, dep / 2, ridge), b * 1.5)
    for y in (-dep / 2, dep / 2):
        top = lambda x: h - z0 + (ridge - h) * (1 - abs(x) / hw)  # noqa: E731
        front = y < 0
        for x in (-hw, *([-dw / 2, dw / 2] if front else [-hw / 3, hw / 3]), hw) if not d.far else ():
            d.stick_square(look, (x, y, z0), (x, y, z0 + top(x)), b)
        d.stick_square(look, (-hw, y, h), (hw, y, h), b)
        d.wall("glass", w, 1, .004, (0, y, z0), [(-dw / 2, 0, dw / 2, h - z0 + .25)] if front and a["door"] == "open" and not d.far else [], 0, top)
    if not d.far:
        x = dw * .92 if a["door"] == "open" else 0.0                 # a sliding door
        dh = h + .25
        for q in (-dw / 2, 0 if a["frame"] == "wood" else dw / 2, dw / 2):
            d.stick_square(look, (x + q, -dep / 2 - .035, .06), (x + q, -dep / 2 - .035, dh), b)
        for z in (.07, .75, dh):
            d.stick_square(look, (x - dw / 2, -dep / 2 - .035, z), (x + dw / 2, -dep / 2 - .035, z), b)
        d.box("glass", (dw, .004, dh - .08), (x, -dep / 2 - .035, dh / 2 + .05))
        # inside: a bed on one side, a bench with pots on the other, a path
        d.stand("soil#3a2a1c", (w * .32, dep - .2, .22), (-w / 2 + w * .16 + .06, 0, 0))
        d.stand("slab#a5a197", (w * .30, dep - .1, .03), (0, 0, 0))
        d.box("wood#a98a5c", (w * .28, dep - .3, .03), (w / 2 - w * .15 - .05, 0, .80))
        for y in np.linspace(-dep / 2 + .3, dep / 2 - .3, 3):
            for q in (.06, w * .28):
                d.stand("wood#a98a5c", (.045, .045, .78), (w / 2 - q - .03, y, 0))
        for y in np.arange(-dep / 2 + .28, dep / 2 - .2, .30):
            d.turned("clay#b0603c", [(0, 0), (.055, 0), (.078, .14), (.086, .14), (.086, .165), (.07, .165), (.05, .13), (0, .13)], (w / 2 - w * .15 - .05 + a.rnd.uniform(-.06, .06), y, .815))
            leafy(d, (w / 2 - w * .15 - .05, y, .95), .11, .24, 26)
        for y in np.arange(-dep / 2 + .35, dep / 2 - .2, .48):
            tall = a.rnd.uniform(.8, 1.25)
            d.stick("wood#c3a566", (-w / 2 + w * .16 + .06, y, .2), (-w / 2 + w * .16 + .06, y, tall + .3), .006)
            leafy(d, (-w / 2 + w * .16 + .06, y, .24), .17, tall, 70)
            for _ in range(5):
                d.ball("plastic#b8261a", .027, (-w / 2 + w * .16 + .06 + a.rnd.uniform(-.12, .12), y + a.rnd.uniform(-.12, .12), .3 + a.rnd.random() * tall * .7), n=10)


def leafy(d: Draw, at, r, h, n, look="leaf#3f6a26", size=.075):
    """A small plant: leaves round a stem."""
    q = d.rnd
    out = []
    for _ in range(d.n(n * 3, n)):
        a, k, z = q.uniform(0, 6.283), r * q.random() ** .5, h * q.random()
        k *= .5 + .5 * math.sin(math.pi * min(z / h + .15, 1))
        out.append((at[0] + k * math.cos(a), at[1] + k * math.sin(a), at[2] + z))
    d.stick("leaf#4d6a2e", at, (at[0], at[1], at[2] + h * .85), .004)
    d.leaves(look, out, size * d.n(.75, 1.0), 1.0)


def _summer_house(d: Draw, a):
    w, dep, h = a.w, a.d, 2.05
    ver = min(.9, dep * .27)
    look = "painted" if a["finish"] == "painted" else "wood"
    rise = w / 2 * .42
    d.stand("wood#9a8560", (w, dep, .05), (0, 0, .09))
    if not d.far:
        n = max(3, round(w / .14))
        for i in range(n):
            d.stand("wood#a9936a", (w / n - .006, ver, .022), (-w / 2 + (i + .5) * w / n, -dep / 2 + ver / 2, .14), along=1)
        for x in np.linspace(-w / 2 + .1, w / 2 - .1, 4):
            d.stand("wood#8f8a58", (.07, dep - .06, .09), (x, 0, 0))
    with d.at((0, 0, .14)):
        roof(d, "gable", "shingles", w, dep, h, rise, .14, "#4a4441" if a.form else "#6a3b30", "painted#e6e5df" if look == "painted" else "wood")
        with d.at((0, ver / 2, 0)):
            q = dep - ver

            def top(x):
                return h + rise * (1 - abs(x) / (w / 2))
            dw, dh, ww = min(1.4, w * .5), 1.88, min(.62, w * .22)
            door = (-dw / 2, 0, dw / 2, dh)
            win = [(s * (dw / 2 + .12) if s > 0 else -(dw / 2 + .12 + ww), .75, dw / 2 + .12 + ww if s > 0 else -(dw / 2 + .12), 1.70) for s in (-1, 1)] if w > 2.6 else []
            for at, rz, wide, t, holes in (((0, -q / 2, 0), 0, w, top, [door, *win]), ((0, q / 2, 0), 180, w, top, []),
                                           ((-w / 2, 0, 0), -90, q, None, []), ((w / 2, 0, 0), 90, q, None, [(-.35, .85, .35, 1.65)] if q > 1.4 else [])):
                d.boards(look, wide, h, at, board=.12, thick=.028, lap=.010, holes=holes, rz=rz, top=t)
            fr = "painted#e6e5df" if look == "painted" else "wood"
            for x0, z0, x1, z1 in win:
                window(d, x1 - x0, z1 - z0, ((x0 + x1) / 2, -q / 2, z0), fr)
            if q > 1.4:
                window(d, .7, .8, (w / 2, 0, .85), fr, rz=90)
            if not d.far:
                for x in (-w / 2, w / 2):
                    for y in (-q / 2, q / 2):
                        d.stand(fr, (.07, .07, h), (x, y, 0))
            op = 100 if a["door"] == "open" else 0
            for left in (True, False):
                leaf(d, fr, dw / 2 - .01, dh - .02, ((-1 if left else 1) * dw / 2, -q / 2 - .03, .01), op, left, "panel", 1.25)
            if op and not d.far:
                d.other("chair", (-.55, .2, 0), rz=200, style="folding")
                d.other("table", (.25, .25, 0), size=(.7, .7), style="round")
        for x in (-w / 2 + .05, w / 2 - .05):                        # the veranda's posts and rail
            d.stand(look, (.08, .08, h), (x, -dep / 2 + .05, 0))
            if not d.far:
                for z in (.18, .82):
                    d.box(look, (.045, ver - .08, .06), (x, -dep / 2 + ver / 2, z))
                for y in np.linspace(-dep / 2 + .16, -dep / 2 + ver - .10, 6):
                    d.stand(look, (.02, .045, .60), (x, y, .2))


def _pergola(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    if a["style"] == "louvre":
        p = .13
        for x in (-w / 2 + p / 2, w / 2 - p / 2):
            for y in (-dep / 2 + p / 2, dep / 2 - p / 2):
                d.stand("paint", (p, p, h), (x, y, 0), r=.004)
            d.box("paint", (p, dep - 2 * p, .20), (x, 0, h - .10), r=.004)
        for y in (-dep / 2 + p / 2, dep / 2 - p / 2):
            d.box("paint", (w - 2 * p, p, .20), (0, y, h - .10), r=.004)
        for y in np.arange(-dep / 2 + p + .1, dep / 2 - p - .05, .165):
            d.box("paint", (w - 2 * p - .01, .175, .018), (0, y, h - .09), rx=38, r=.005)
        return
    wall = a["style"] == "wall"
    p = .12
    ys = [-dep / 2 + .25] + ([] if wall else [dep / 2 - .25])
    for y in ys:
        for x in np.linspace(-w / 2 + .3, w / 2 - .3, 3 if w > 4 else 2):
            d.stand("wood", (p, p, h - .22), (x, y, .03))
            d.stand("zinc", (p + .03, p + .03, .03), (x, y, 0))
            if not d.far:
                for s in (-1, 1):
                    d.box("wood", (.07, .06, .60), (x + s * .21, y, h - .44), ry=s * 45)
        d.box("wood", (w, .08, .19), (0, y, h - .20), taper=_nosed(w))
    if wall:
        d.box("wood", (w - .3, .06, .16), (0, dep / 2 - .03, h - .19))
    n = max(4, round(w / .55))
    for x in np.linspace(-w / 2 + .12, w / 2 - .12, n):
        d.box("wood", (.055, dep, .15), (x, 0, h - .055), taper=_nosed(dep, 1))
    if a["grown"] == "yes":
        q, out = a.rnd, []
        for _ in range(d.n(3200, 820, 26)):
            x, y = q.uniform(-w / 2, w / 2), q.uniform(-dep / 2, dep / 2)
            if math.sin(x * 2.1 + 1) + math.cos(y * 1.7) + q.uniform(-1, 1) > -.5:
                out.append((x, y, h + .06 + q.uniform(-.12, .12)))
        for _ in range(d.n(900, 260, 4)):
            z = q.random()
            out.append((-w / 2 + .3 + q.gauss(0, .11), ys[0] + q.gauss(0, .11), .1 + z * (h - .1)))
        d.leaves("leaf#48702c", out, d.n(.10, .15, .5), .9)
        d.tube("log#6a5440", [(-w / 2 + .3 + .08 * math.cos(z * 5), ys[0] + .08 * math.sin(z * 5), z) for z in np.linspace(0, h, 14)], .016)


def _nosed(L, axis=0):
    """The ends of a beam, cut back at their foot."""
    def cut(P):
        P = P.copy()
        low = (P[:, 2] < 0) & (np.abs(P[:, axis]) > L * .3)
        P[low, axis] -= np.sign(P[low, axis]) * .11
        return P
    return cut


def _playhouse(d: Draw, a):
    w, dep, h = a.w, a.d, 1.25
    z0 = .75 if a["floor"] == "raised" else .06
    look = "painted"
    d.stand("wood#b08a58", (w, dep, .05), (0, 0, z0 - .05))
    if z0 > .3:
        for x in (-w / 2 + .05, w / 2 - .05):
            for y in (-dep / 2 + .05, dep / 2 - .05):
                d.stand("wood#8f8a58", (.09, .09, z0 - .05), (x, y, 0))
        for i in range(3):
            d.box("wood#8f8a58", (.5, .12, .03), (0, -dep / 2 - .10 - .16 * (2 - i), z0 * (i + 1) / 4))
        for x in (-.24, .24):
            d.box("wood#8f8a58", (.035, .72, .10), (x, -dep / 2 - .26, z0 * .48), rx=math.degrees(math.atan2(z0, .60)))
    with d.at((0, 0, z0)):
        rise = w / 2 * .7
        roof(d, "gable", "shingles", w, dep, h, rise, .10, "#9a3b2c" if a.form else "#3c6a8c", "painted#f0eee6")

        def top(x):
            return h + rise * (1 - abs(x) / (w / 2))
        door = (-w / 2 + .15, 0, -w / 2 + .65, 1.08)
        win = (.10, .5, w / 2 - .12, .92)
        for at, rz, wide, t, holes in (((0, -dep / 2, 0), 0, w, top, [door, win]), ((0, dep / 2, 0), 180, w, top, []),
                                       ((-w / 2, 0, 0), -90, dep, None, []), ((w / 2, 0, 0), 90, dep, None, [(-.22, .5, .22, .92)])):
            d.boards(look, wide, h, at, board=.10, thick=.018, up=True, holes=holes, rz=rz, top=t)
        for x0, x1 in ((door[0], door[2]), (win[0], win[2])):
            for x in (x0, x1):
                d.stand("painted#f0eee6", (.04, .035, 1.08 if x0 < 0 else .46), (x, -dep / 2 - .012, 0 if x0 < 0 else .48))
        d.box("painted#f0eee6", (win[2] - win[0] + .08, .035, .04), ((win[0] + win[2]) / 2, -dep / 2 - .012, .94))
        d.box("painted#f0eee6", (win[2] - win[0] + .12, .12, .10), ((win[0] + win[2]) / 2, -dep / 2 - .06, .42))
        d.box("painted#f0eee6", (.56, .035, .04), (door[0] + .25, -dep / 2 - .012, 1.10))
        leaf(d, "painted#d8a21a", .48, .62, (door[0] + .01, -dep / 2 - .02, .01), 28, True)
        if not d.far:
            leafy(d, ((win[0] + win[2]) / 2 - .12, -dep / 2 - .07, .45), .07, .14, 16)
            leafy(d, ((win[0] + win[2]) / 2 + .12, -dep / 2 - .07, .45), .07, .14, 16, "leaf#c0392b")


# ---------------------------------------------------------------------------------------------------------------------
# animals and firewood
# ---------------------------------------------------------------------------------------------------------------------

def hen(d: Draw, at, rz=0.0, colour="#7a4424", down=False):
    """A hen, a hand high."""
    if d.far:
        return
    with d.at(at, rz=rz):
        S = [(-.17, .27, .012), (-.12, .25, .045), (-.05, .20, .085), (.03, .19, .088), (.09, .22, .062), (.12, .28 if not down else .17, .034), (.145, .335 if not down else .09, .030), (.17, .34 if not down else .07, .012)]
        d.tube("leaf" + colour, [(x, 0, z) for x, z, _ in S], [r for *_, r in S], spline=2, n=d.n(16, 9))
        hx, hz = (.15, .36) if not down else (.165, .07)
        d.box("plastic#b5201a", (.045, .008, .035), (hx - .005, 0, hz + .012), r=.003)
        d.stick("plastic#d9a441", (hx + .02, 0, hz - .025), (hx + .055, 0, hz - .035), .009, .001)
        for s in (-1, 1):
            d.stick("plastic#d9a441", (.0, s * .03, .13), (.01, s * .035, .005), .006)
            d.box("plastic#d9a441", (.05, .035, .006), (.02, s * .035, .004))
            d.box("leaf" + colour, (.15, .02, .08), (-.02, s * .078, .21), r=.009, ry=12)


def _chicken_run(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    cw = min(1.1, w * .36)
    run = w - cw
    b = .045
    x0 = -w / 2 + cw
    d.stand("straw#a58c55", (run - .02, dep - .02, .01), (x0 + run / 2, 0, 0))
    for x in np.linspace(x0, w / 2 - b / 2, max(2, round(run / .95)) + 1):
        for y in (-dep / 2 + b / 2, dep / 2 - b / 2):
            d.stand("wood", (b, b, h - .05), (x, y, 0))
        d.box("wood", (b, dep, b), (x, 0, h - .05))
    for y in (-dep / 2 + b / 2, dep / 2 - b / 2):
        for z in (.05, h * .5, h - .05):
            d.box("wood", (run, b, b), (x0 + run / 2, y, z))
        d.net("net#5e6468", (x0, y, .03), (run, 0, 0), (0, 0, h - .08))
    d.net("net#5e6468", (w / 2 - b / 2, -dep / 2, .03), (0, dep, 0), (0, 0, h - .08))
    d.net("net#5e6468", (x0, -dep / 2, h - .03), (run, 0, 0), (0, dep, 0))
    for z in (.05, h - .05):
        d.box("wood", (b, dep, b), (w / 2 - b / 2, 0, z))
    with d.at((-w / 2 + cw / 2, 0, .45)):                             # the coop on legs
        q, ch = dep * .86, .78
        tops = roof(d, "mono", "felt", cw - .06, q, ch, .16, .07)
        for at, rz, wide, t, holes in (((0, -q / 2, 0), 0, cw - .06, tops[0], []), ((0, q / 2, 0), 180, cw - .06, tops[1], []),
                                       ((-cw / 2 + .03, 0, 0), -90, q, lambda y: tops[2](-y), []), ((cw / 2 - .03, 0, 0), 90, q, tops[3], [(-.13, .06, .13, .40)])):
            d.boards("wood", wide, 1, at, board=.095, thick=.018, up=True, holes=holes, rz=rz, top=t)
        d.stand("wood", (cw - .07, q, .02), (0, 0, 0))
        leaf(d, "wood", cw * .62, .62, (-cw * .34, -q / 2 - .022, .08), 0)
        d.box("wood", (.24, .85, .02), (cw / 2 + .28, 0, -.20), rz=90, rx=-31, along=1)
        if not d.far:
            for i in range(6):
                with d.at((cw / 2 + .28, 0, -.20), rz=90, rx=-31):
                    d.box("wood", (.24, .02, .012), (0, -.36 + i * .14, .015))
        for x in (-cw / 2 + .07, cw / 2 - .07):
            for y in (-q / 2 + .04, q / 2 - .04):
                d.stand("wood", (.06, .06, .45), (x, y, -.45))
    hen(d, (x0 + run * .45, -dep * .16, .01), 200)
    hen(d, (x0 + run * .70, dep * .18, .01), 30, "#d8d2c4", True)
    hen(d, (x0 + run * .28, dep * .20, .01), 100, "#3a2a22", True)
    if not d.far:
        d.turned("zinc", [(0, 0), (.13, 0), (.13, .04), (.09, .045), (.09, .22), (.02, .28), (0, .28)], (x0 + run * .85, -dep * .25, .01))


def _rabbit_hutch(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    legs = .28
    bh = h - legs - .12
    with d.at((0, 0, legs)):
        tops = roof(d, "mono", "felt", w - .1, dep - .1, bh, .09, .06)
        d.boards("wood", w - .1, 1, (0, dep / 2 - .05, 0), board=.10, thick=.015, up=True, rz=180, top=tops[1])
        for x, rz, t in ((-w / 2 + .05, -90, lambda y: tops[2](-y)), (w / 2 - .05, 90, tops[3])):
            d.boards("wood", dep - .1, 1, (x, 0, 0), board=.10, thick=.015, up=True, rz=rz, top=t)
        d.stand("wood", (w - .1, dep - .1, .018), (0, 0, 0))
        d.stand("straw#c0a566", (w - .14, dep - .16, .035), (0, 0, .018))
        part = w * .14
        y = -dep / 2 + .05
        d.boards("wood", w / 2 - .05 - part, bh - .10, (part + (w / 2 - .05 - part) / 2, y, .05), board=.10, thick=.015, up=True)
        ww = part + w / 2 - .05
        d.net("net#6b7074", (-w / 2 + .05, y, .05), (ww, 0, 0), (0, 0, bh - .06))
        for x in (-w / 2 + .07, part, w / 2 - .07):
            d.stand("wood", (.04, .035, bh + .04), (x, y - .01, 0))
        for z in (.03, bh):
            d.box("wood", (w - .1, .035, .045), (0, y - .01, z))
        if not d.far:
            d.box("zinc", (.05, .012, .03), (part - .05, y - .03, bh * .5))
            with d.at((-w * .22, .03, .05)):                           # who lives there
                d.soft("leather#a08468", (.24, .14, .13), (0, 0, .065), r=.06)
                d.soft("leather#a08468", (.10, .08, .085), (.14, 0, .12), r=.04)
                for s in (-1, 1):
                    d.box("leather#94775c", (.10, .012, .03), (.085, s * .022, .165), ry=20, r=.006)
                d.ball("leather#e0d8ca", .025, (-.12, 0, .06), n=10)
    for x in (-w / 2 + .09, w / 2 - .09):
        for y in (-dep / 2 + .08, dep / 2 - .08):
            d.stand("wood", (.055, .055, legs), (x, y, 0))


def split_logs(d: Draw, w, h, L, at, rnd, r=.062):
    """A stack of split firewood in the plane x-z, the logs L long along y: round and quarter pieces."""
    if d.far:
        return d.box("log#8a7358", (w, L, h), (at[0], at[1], at[2] + h / 2))
    n = max(1, round(w / (2 * r)))
    rows = max(1, int((h - r) / (r * 1.72)))
    k = d.n(12, 6)
    for j in range(rows):
        for i in range(n - (j % 2)):
            x = at[0] - w / 2 + (i + .5 + .5 * (j % 2)) * w / n
            z = at[2] + r + j * r * 1.72
            s, q = r * rnd.uniform(.86, 1.08), rnd.random()
            y = at[1] + rnd.uniform(-.018, .018)
            ph = rnd.uniform(0, 6.283)
            if q < .35:                                               # round
                o = [(s * math.cos(ph + 6.283 * i / k), s * math.sin(ph + 6.283 * i / k)) for i in range(k)]
                bark = [True] * k
            else:                                                     # split: a quarter or a half
                arc = 1.7 if q < .75 else 3.0
                m = max(3, k // 2)
                o = [(1.25 * s * math.cos(ph + arc * i / m), 1.25 * s * math.sin(ph + arc * i / m)) for i in range(m + 1)] + ([(0, 0)] if arc < 2 else [])
                c = np.mean(o, axis=0)
                o = [(u - c[0], v - c[1]) for u, v in o]
                bark = [i < m for i in range(len(o))]
            _log(d, o, bark, x, y, z, L)


def _log(d: Draw, o, bark, x, y, z, L):
    o = np.array(o)
    m = len(o)
    end = d.rnd.choice(("wood#c9a878", "wood#b98f5e", "wood#d3b78a"))
    for s in (-1, 1):
        V = np.stack([o[:, 0] + x, np.full(m, y + s * L / 2), o[:, 1] + z], 1)
        T = np.array([(0, i, i + 1) for i in range(1, m - 1)])
        d.put(end, V, np.tile([0, s, 0], (m, 1)), T if s < 0 else T[:, ::-1], np.stack([np.zeros(m), o[:, 0], o[:, 1]], 1))
    nx = np.roll(o, -1, 0)
    for on, look in ((True, "log#7a6249"), (False, end)):
        V, N, T, g, n = [], [], [], [], 0
        for i in range(m):
            if bark[i] != on:
                continue
            e = nx[i] - o[i]
            q = np.array([e[1], 0, -e[0]]) / max(np.linalg.norm(e), 1e-9)
            for p in (o[i], nx[i]):
                for s in (-1, 1):
                    V.append((p[0] + x, y + s * L / 2, p[1] + z)), N.append((p[0], 0, p[1]) / max(np.linalg.norm(p), 1e-9) if on else q), g.append((s * L / 2, p[0], p[1]))
            T += [(n, n + 2, n + 3), (n, n + 3, n + 1)]
            n += 4
        if T:
            d.put(look, V, N, T, g)


def _log_store(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    p = .07
    tops = (lambda y: h - .22 + .16 * (.5 - y / dep))
    slope(d, "felt" if a.form else "fibre", w + .12, dep + .16, (0, dep / 2 + .08, tops(dep / 2 + .08) + .03), math.degrees(math.atan2(.16, dep)), rz=180)
    n = 3 if w > 2.1 else 2
    for x in np.linspace(-w / 2 + p / 2, w / 2 - p / 2, n):
        for y in (-dep / 2 + p / 2, dep / 2 - p / 2):
            d.stand("wood", (p, p, tops(y)), (x, y, 0))
        d.box("wood", (.05, dep, .07), (x, 0, h - .22 + .06), rx=-math.degrees(math.atan2(.16, dep)))
    for y in np.linspace(-dep / 2 + .08, dep / 2 - .08, 4):
        d.stand("wood", (w - .02, .09, .025), (0, y, .10))
    for x in (-w / 2 + .2, w / 2 - .2):
        d.stand("wood", (.07, dep - .1, .10), (x, 0, 0))
    if not d.far:
        for z in np.arange(.22, h - .35, .22):
            d.box("wood", (w, .018, .09), (0, dep / 2 + .005, z))
            for x in (-w / 2 + .01, w / 2 - .01):
                d.box("wood", (.018, dep, .09), (x, 0, z))
    fill = {"full": 1.0, "half": .55, "few": .22}[a["filled"]]
    xs = np.linspace(-w / 2 + p, w / 2 - p, n)
    for x0, x1 in zip(xs, xs[1:]):
        split_logs(d, x1 - x0 - .04, (h - .52) * min(1.0, fill * a.rnd.uniform(.9, 1.1)), min(.34, dep - .16), ((x0 + x1) / 2, -.02, .125), a.rnd, .058 if w < 2.4 else .07)


WOODS = ("pine", "larch", "impregnated", "brown", "silver_wood", "green", "anthracite")

METALS = ("anthracite", "dark_green", "light_grey", "cream", "taupe")

THINGS = (
    Thing("shed", "Garden shed", _shed, (2.4, 2.0, 2.2), least=(1.2, 1.2), most=(6.0, 4.0), step=.2, group="large", forms=4,
          choices={"wall": ("wood", "metal", "plastic", "brick"), "roof": ("gable", "mono", "lean_to", "flat"), "door": ("shut", "open")},
          colours=lambda a: {"wood": WOODS, "metal": METALS, "plastic": ("beige", "taupe", "light_grey", "grey"), "brick": BRICKS}[a["wall"]], at_wall="may", tall=_shed_tall, free=_shed_free,
          door=lambda a: (0.0 if _shed_door(a) > 1 or a.w < 2.2 else -a.w / 2 + _shed_door(a) / 2 + .30, -a.d / 2, round(_shed_door(a), 3))),
    Thing("garage", "Garage", _garage, (3.0, 6.0, 2.45), least=(2.7, 5.0, 2.3), most=(7.0, 8.0, 2.8), step=.2, group="large", forms=2,
          choices={"cars": (1, 2), "wall": ("brick", "concrete", "sheet", "wood"), "roof": ("flat", "gable", "mono"),
                   "door": ("up_over", "roller", "sectional", "swing"), "state": ("shut", "open"), "joined": ("alone", "left", "right")},
          colours=lambda a: {"brick": BRICKS, "concrete": ("#a19e95", "cream", "light_grey"), "sheet": METALS, "wood": WOODS}[a["wall"]], at_wall="may", on="hard", fits=_garage_fits, tall=_garage_tall, free=_garage_free,
          door=lambda a: (_garage_doors(a)[0][0] if a["cars"] == 1 or a["door"] == "sectional" else 0.0, -a.d / 2, round(sum(q for _, q in _garage_doors(a)), 3))),
    Thing("carport", "Carport", _carport, (3.2, 5.4, 2.4), least=(2.6, 4.0, 2.2), most=(6.4, 7.0, 2.8), step=.2, group="large", forms=2,
          choices={"frame": ("wood", "steel"), "store": ("no", "yes")}, colours=("pine", "larch", "brown", "anthracite"), at_wall="may", on="hard",
          tall=lambda a: a.h + .16, free=lambda a: [oblong(a.w - .4, 5.0, 0, -a.d / 2 - 2.5)]),
    Thing("greenhouse", "Greenhouse", _greenhouse, (2.0, 2.6, 2.15), least=(1.6, 1.6, 2.0), most=(3.2, 6.0, 2.5), step=.2, group="large",
          choices={"frame": ("alu", "painted", "wood"), "door": ("shut", "open")}, colours=("dark_green", "white", "anthracite", "pine"), on="soil",
          tall=lambda a: a.h + .04, free=lambda a: [oblong(1.6, .9, .3, -a.d / 2 - .45)], door=lambda a: (0.0, -a.d / 2, round(min(.72, a.w - .5), 3))),
    Thing("summer_house", "Summer house", _summer_house, (3.0, 3.0, 2.95), least=(2.2, 2.2), most=(4.6, 4.0), step=.2, group="large", forms=2,
          choices={"finish": ("painted", "wood"), "door": ("shut", "open")}, colours=("sage", "light_blue", "cream", "dark_green", "light_grey", "larch"),
          tall=lambda a: round(.14 + 2.05 + a.w / 2 * .42 + .06, 2), free=lambda a: [oblong(1.6, 1.0, 0, -a.d / 2 - .5)], door=lambda a: (0.0, -a.d / 2, round(min(1.4, a.w * .5), 3))),
    Thing("pergola", "Pergola", _pergola, (3.6, 3.0, 2.4), least=(2.0, 1.8, 2.1), most=(6.0, 5.0, 2.8), step=.2, group="large",
          choices={"style": ("beams", "wall", "louvre"), "grown": ("no", "yes")}, colours=("pine", "brown", "anthracite", "white", "larch"), at_wall="may",
          tall=lambda a: a.h + (.30 if a["grown"] == "yes" else .03)),
    Thing("playhouse", "Playhouse", _playhouse, (1.6, 1.4, 2.1), least=(1.4, 1.2), most=(2.4, 2.0), step=.2, group="large", forms=2,
          choices={"floor": ("ground", "raised")}, colours=("light_blue", "pink", "yellow", "sage", "red"), on="grass",
          outline=lambda a: oblong(a.w, a.d) if a["floor"] == "ground" else oblong(a.w, a.d + .62, 0, -.31),
          tall=lambda a: round((.75 if a["floor"] == "raised" else .06) + 1.25 + a.w / 2 * .7 + .05, 2), free=lambda a: [oblong(1.0, .8, -.2, -a.d / 2 - (1.02 if a["floor"] == "raised" else .4))]),
    Thing("chicken_run", "Chicken run", _chicken_run, (3.0, 1.4, 1.35), least=(2.2, 1.0, 1.2), most=(5.0, 2.4, 2.0), step=.2, group="large",
          colours=("larch", "pine", "impregnated", "green"), at_wall="may", on="grass", tall=lambda a: max(a.h, 1.60)),
    Thing("rabbit_hutch", "Rabbit hutch", _rabbit_hutch, (1.3, .65, 1.05), least=(1.0, .5, .9), most=(1.8, .8, 1.3), group="middle",
          colours=("larch", "pine", "silver_wood", "green"), at_wall="back", free=lambda a: [oblong(a.w, .6, 0, -a.d / 2 - .3)]),
    Thing("log_store", "Log store", _log_store, (2.0, .7, 1.8), least=(1.0, .5, 1.2), most=(4.0, 1.0, 2.2), group="large", forms=2,
          choices={"filled": ("full", "half", "few")}, colours=("larch", "pine", "silver_wood", "impregnated"), at_wall="back"),
)
