"""Things of an industrial yard (task 1015d): racks, coils, scaffold, concrete, tanks, machines, huts, skips, barriers."""

from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, bend, ring, smooth_line
from .port import block, padeye, pipe, pockets, sleepers, trestle
from .quay import cabinet, feet, socket, wheel

PI = math.pi


# ------------------------------------------------------------------------------------------------- what the app has already

_PROP = {"wood": "wood", "wood_2": "wood", "wood_block": "wood", "cardboard": "cardboard", "wrap": "wrap", "galvanized": "zinc", "rubber": "rubber", "aluminium": "alu",
         "brass": "brass", "plate_grey": "alu", "barrier_frame": "paint", "barrier": "hazard_red", "barrier_foot": "paint_yellow", "bottle_grey": "bottle", "ibc_cap": "plastic_blue",
         "ibc_valve": "plastic_black", "tank_label": "sign_white", "ibc_tank": "tank_white", "warning_yellow": "sign_yellow", "casting_hole": "dark", "prop_container_blue": "paint",
         "container_blue": "paint", "container_frame": "paint", "shoulder_white": "shoulder_white", "shoulder_green": "shoulder_green", "shoulder_maroon": "shoulder_maroon",
         "shoulder_black": "shoulder_black"}


def prop(d: Draw, kind: str) -> None:
    """A prop the app has already (``core/props_detail.py``), its detailed form near and close, its light one far away."""
    from .. import surroundings as S

    class Looks(dict):
        def __missing__(self, key):
            return _PROP.get(key, "paint")
    d.shapes(S.prop_shapes(kind, "DETAILED" if d.fine else "LIGHT"), Looks())


def euro(d: Draw, z: float, turn: float = 0.0, at=(0, 0), broken: int = 0, rnd=None, look: str = "wood") -> None:
    """A pallet 1.2 x 0.8 m. ``broken``: so many of its boards are off or snapped."""
    with d.put((at[0], at[1], z), turn):
        if d.far:
            return d.box(look, (1.2, .8, .144))
        lost = set(rnd.sample(range(5), broken)) if broken else set()
        for y in (-.35, 0, .35):
            w = .1 if y else .145
            d.box(look, (1.2, w, .022), (0, y, 0), r=.002)
            for x in (-.5275, 0, .5275):
                d.box(look, (.145, w, .078), (x, y, .022), r=.003)
        for x in (-.5275, 0, .5275):
            d.box(look, (.145, .8, .022), (x, 0, .1), r=.002)
        for i, x in enumerate((-.5, -.255, 0, .255, .5)):
            w = .1 if i in (1, 3) else .145
            if i in lost:
                if rnd.random() < .6:                                 # half of it is still there
                    ln = rnd.uniform(.25, .5)
                    d.box(look, (w, ln, .022), (x, -.4 + ln / 2, .122), r=.002, tip=rnd.uniform(0, 4))
                continue
            d.box(look, (w, .8, .022), (x, 0, .122), r=.002)


def _pallets(d: Draw, a) -> None:
    n = int(a["count"])
    if a["state"] == "broken":                                       # thrown on a heap
        z = 0.0
        for i in range(min(n, 8)):
            with d.put((a.rnd.uniform(-.25, .25), a.rnd.uniform(-.25, .25), z), turn=a.rnd.uniform(-50, 50), tip=a.rnd.uniform(-7, 7) * (i > 0), roll=a.rnd.uniform(-7, 7) * (i > 0)):
                euro(d, 0, broken=a.rnd.choice((1, 2, 3)), rnd=a.rnd, look="wood" if a.rnd.random() < .6 else "wood_dark")
            z += .17
        with d.put((-.75, .1, .02), turn=80, roll=-70):
            euro(d, 0, broken=2, rnd=a.rnd)
        for _ in range(5 if d.fine else 0):
            d.box("wood", (.5 * a.rnd.uniform(.5, 1), .1, .02), (a.rnd.uniform(-.9, .9), a.rnd.uniform(-.9, .9), 0), turn=a.rnd.uniform(0, 180), r=.002)
        return
    x = y = t = 0.0
    if d.far:
        return d.box("wood", (1.2, .8, .144 * n))
    for i in range(n):
        x += a.rnd.uniform(-.008, .008)
        y += a.rnd.uniform(-.008, .008)
        t = a.rnd.uniform(-1.6, 1.6)
        inner = d.near and 0 < i < n - 1
        if inner and n > 6:                                          # (what lies between is seen from the side only)
            with d.put((x, y, .144 * i), t):
                for yy in (-.35, 0, .35):
                    d.box("wood", (1.2, .1 if yy else .145, .022), (0, yy, 0), r=0)
                    for xx in (-.5275, 0, .5275):
                        d.box("wood", (.145, .1, .078), (xx, yy, .022), r=0)
                d.box("wood", (1.2, .8, .02), (0, 0, .1), r=0)
                for xx in (-.5, -.255, 0, .255, .5):
                    d.box("wood", (.12, .8, .022), (xx, 0, .121), r=0)
        else:
            euro(d, .144 * i, t, (x, y), rnd=a.rnd)


def drum200(d: Draw, look: str, at, r: float = .29, h: float = .88) -> None:
    """A 200 litre steel drum."""
    if d.far:
        return d.drum(look, r, h, at, n=8)
    p = [(0, .015), (r - .02, .015), (r - .012, 0), (r, .008), (r - .006, .03)]
    for z in (h * .33, h * .66):
        p += [(r - .008, z - .03), (r + .006, z), (r - .008, z + .03)]
    p += [(r - .008, h - .03), (r, h - .008), (r - .012, h), (r - .02, h - .018), (0, h - .018)]
    e = [.5 if q[1] > h - .02 or q[1] < .01 or q[0] > r else 0 for q in p]
    d.turned(look, p, at, n=24, edge=e)
    d.drum("zinc", .035, .012, (at[0] + r * .62, at[1], at[2] + h - .018), n=12)
    d.drum("zinc", .018, .012, (at[0] - r * .62, at[1], at[2] + h - .018), n=10)


def _drums(d: Draw, a) -> None:
    n = int(a["count"])
    looks = ("paint", "paint", "paint_blue", "rusty", "paint")
    spots = [(-.3, -.3), (.3, -.3), (-.3, .3), (.3, .3)]
    z0 = 0.0
    if n >= 4:
        with d.put(scale=(1.0, 1.5, 1.0)):
            euro(d, 0, rnd=a.rnd)
        z0 = .144
    for i in range(min(n, 4)):
        x, y = spots[i] if n > 1 else (0, 0)
        drum200(d, looks[(i * 3 + a.form) % 5], (x, y, z0))
    if n > 4:                                                         # one lies beside
        with d.put((1.05, .1, .295), turn=14, tip=90):
            drum200(d, "rusty", (0, 0, -.44))
        drum200(d, looks[(a.form + 2) % 5], (-.95, -.25, 0))


def _ibc(d: Draw, a) -> None:
    n = int(a["count"])
    k = 0
    for lay in range(2):
        for c in range(1 if n == 1 else 2):
            if k < n:
                with d.put(((c - (0 if n == 1 else .5)) * 1.26 + a.rnd.uniform(-.02, .02), a.rnd.uniform(-.02, .02), lay * 1.165), turn=a.rnd.uniform(-2, 2)):
                    prop(d if d.close or d.far or n < 3 else d, "IBC")
                k += 1


# -------------------------------------------------------------------------------------------------------------- steel


SECTIONS = (("I", (.2, .1, .006, .009)), ("I", (.3, .3, .011, .019)), ("U", (.16, .065, .008, .011)), ("L", (.1, .1, .01)), ("RHS", (.12, .08)), ("RHS", (.2, .2)), ("I", (.4, .18, .009, .014)))


def _cantilever(d: Draw, a) -> None:
    """Posts with arms on one or both sides, long steel on them."""
    L, W, H = a.w, a.d, a.h
    two = W >= 1.9
    k = max(2, round(L / 1.6))
    xs = np.linspace(-L * .4, L * .4, k)
    levels = max(2, int(H / .55))
    arm = W / 2 - .1 if two else W - .35
    y0 = 0.0 if two else W / 2 - .15
    sides = (-1, 1) if two else (-1,)
    zs = [.17 + i * (H - .35) / (levels - 1) for i in range(levels)]
    for x in xs:
        d.bar("paint", "I", (.2, .11, .008, .012), (x, y0, 0), (x, y0, H), up=(0, 1, 0))
        d.bar("paint", "I", (.15, .11, .008, .012), (x, y0 - (arm if not two else arm), .075), (x, y0 + (arm if two else .1), .075))
        for s in sides:
            for z in zs[1:]:
                with d.put((x, y0 + s * .1, z), tip=-3 * -s):
                    d.box("paint2", (.06, arm - .1, .09), (0, s * (arm - .1) / 2, -.09), r=.004)
                    d.box("paint2", (.05, .012, .1), (0, s * (arm - .1), -.05), r=.002)
                if d.fine:
                    d.box("paint2", (.12, .02, .2), (x, y0 + s * .11, z - .17), r=.002)
    if d.fine:
        for x, q in zip(xs, xs[1:]):
            d.bar("paint", "L", (.05, .05, .005), (x, y0, .3), (q, y0, H - .2))
            d.bar("paint", "L", (.05, .05, .005), (q, y0, .3), (x, y0, H - .2))
    if a["load"] == "empty":
        return
    share = 1.0 if a["load"] == "full" else .5
    looks = ("rusty", "mill", "primer", "zinc", "rusty", "mill")
    for s in sides:
        for zi, z in enumerate(zs):
            if a.rnd.random() > share + .12:
                continue
            i = (zi * 3 + a.form * 2 + (s > 0)) % (len(SECTIONS) + 1)
            look = looks[(zi + a.form + (s > 0)) % len(looks)]
            y = y0 + s * .2
            base = z + .005
            if d.far:
                d.box(look, (L * .95, arm * .6, .2), (0, y0 + s * (.15 + arm * .3), base))
                continue
            if i == len(SECTIONS):
                r = .057
                m = int((arm - .2) / (2 * r))
                for lay in range(2):
                    for j in range(m - lay):
                        pipe(d, look, r, L * a.rnd.uniform(.86, .98), (a.rnd.uniform(-.02, .02) * L, y + s * (r + (2 * j + lay) * r), base + r + lay * 1.74 * r), 10)
                continue
            kind, size = SECTIONS[i]
            m = max(1, int((arm - .15) / (size[1] + .012)))
            for lay in range(1 if size[0] > .25 else 2):
                for j in range(max(1, int(m * (1 if not lay else .7)))):
                    ln = L * a.rnd.uniform(.8, .99)
                    off = a.rnd.uniform(-.4, .4) * (L * .99 - ln)
                    yy = y + s * (size[1] / 2 + j * (size[1] + .012))
                    zz = base + size[0] / 2 + lay * size[0]
                    d.bar(look, kind, size, (off - ln / 2, yy, zz), (off + ln / 2, yy, zz))


def _plate_rack(d: Draw, a) -> None:
    """Plates standing in an A-shaped or a comb rack."""
    L, W, H = a.w, a.d, a.h
    for x in (-L * .36, L * .36):
        d.bar("paint", "I", (.14, .14, .008, .012), (x, -W / 2, .07), (x, W / 2, .07))
        n = max(3, int(W / .28)) + 1
        for i in range(n):
            y = -W / 2 + .05 + (W - .1) * i / (n - 1)
            d.rod("paint", (x, y, .14), (x, y, H * .75), .025, 8)
    gaps = max(3, int(W / .28))
    looks = ("mill", "rusty", "stainless", "mill", "rusty", "zinc")
    for i in range(gaps):
        if a.rnd.random() < .18:
            continue
        y0 = -W / 2 + .05 + (W - .1) * i / gaps
        for j in range(a.rnd.choice((1, 2, 3))):
            t = a.rnd.choice((.006, .01, .015, .02))
            w, h = L * a.rnd.uniform(.55, 1.0), H * a.rnd.uniform(.5, 1.0) - .15
            d.box(looks[(i + a.form) % 6], (w, t, h), (a.rnd.uniform(-.5, .5) * (L - w), y0 + .045 + .035 * j, .14), tip=-4, r=.001)


def _coil(d: Draw, a) -> None:
    """Rolls of sheet steel, their eye across, on saddles."""
    n = int(a["count"])
    R0 = a.d / 2
    look = {"black": "mill", "zinc": "zinc_sheet", "rusty": "rusty"}[a["what"]]
    W = a.w / 1.0
    for i in range(n):
        R = R0 * a.rnd.uniform(.93, 1.0) if n > 1 else R0
        y = (i - (n - 1) / 2) * (2 * R0 + .12)
        with d.put((-W / 2, y, R + .1), axis=(1, 0, 0)):
            r = .3 if R > .5 else .5 * R
            turns = 1 if d.far else 14 if d.near else 40              # the ends show the windings
            prof, e = [(r, .0)], [0.4]
            for k in range(turns):
                q = r + (R - r) * (k + 1) / turns
                o = a.rnd.uniform(0, .006)
                prof += [(q - (R - r) / turns * .5, o)]
                e += [.1]
            prof = [(r, W - .003)] + prof + [(R, .004), (R, W - .004)]
            e = [0] + e + [.8, .8]
            for k in range(turns)[::-1]:
                q = r + (R - r) * (k + 1) / turns
                prof += [(q - (R - r) / turns * .5, W - a.rnd.uniform(0, .006))]
                e += [.1]
            prof += [(r, W - .003)]
            e += [.4]
            d.turned(look, prof, n=44, edge=e)
            if d.fine:
                for z in (W * .28, W * .72):
                    d.turned("steel", [(R, z - .016), (R + .003, z - .016), (R + .003, z + .016), (R, z + .016)], n=44)
                for u in (.4, 2.5, 4.6):                              # straps through the eye
                    c, s = math.cos(u), math.sin(u)
                    d.tube("steel", [(q * c, q * s, zz) for q, zz in ((r - .004, W + .004), (R + .004, W + .004), (R + .004, -.004), (r - .004, -.004))], .006, 4, closed=True)
        for s in (-1, 1):
            for x in (-W * .32, W * .32):
                d.add("wood_dark", [(x + p, y + s * q, z) for p in (-.06, .06) for q, z in ((.22 * R, 0), (.72 * R, 0), (.72 * R, .1 + .22 * R), (.3 * R, .1 + .0 * R))],
                      [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]] if s > 0 else
                      [[3, 2, 1, 0], [4, 5, 6, 7], [1, 5, 4, 0], [2, 6, 5, 1], [3, 7, 6, 2], [0, 4, 7, 3]], soft=False)
        if d.fine:
            with d.put((-W / 2 - .008, y - R * .5, R * 1.25), axis=None):
                d.panel("sign_white", .2, .14, (0, 0, 0), (-1, 0, 0))
                d.text("ink", f"{7 + i}{a.form}4-{30 + a.form}", .036, (-.0003, 0, .03), (-1, 0, 0))


def _scaffold(d: Draw, a) -> None:
    """Scaffold in its racks: frames standing side by side, tubes, decks, a bin of clamps."""
    k, L, W, H = a["what"], a.w, a.d, a.h
    if k == "frames":
        for y in (-W / 2 + .05, W / 2 - .05):
            d.bar("paint", "RHS", (.08, .06), (-L / 2, y, .04), (L / 2, y, .04))
            for x in (-L / 2 + .03, L / 2 - .03):
                d.bar("paint", "RHS", (.05, .05), (x, y, .08), (x, y, .95))
        n = max(4, int((L - .3) / .075))
        for i in range(n if d.fine else 6):
            x = -L / 2 + .12 + (L - .24) * i / ((n if d.fine else 6) - 1)
            with d.put((x, 0, .085), roll=a.rnd.uniform(1.5, 4)):
                w, h = W * .42, H - .12
                d.tube("zinc", [(0, -w, 0), (0, -w, h)], .024, 8)
                d.tube("zinc", [(0, w, 0), (0, w, h)], .024, 8)
                d.rod("zinc", (0, -w, h - .05), (0, w, h - .05), .02, 6)
                if d.fine:
                    d.rod("zinc", (0, -w, h * .5), (0, -w * .55, h - .06), .014, 6)
                    d.rod("zinc", (0, w, h * .5), (0, w * .55, h - .06), .014, 6)
                    d.rod("zinc", (0, -w, .12), (0, w, .12), .014, 6)
        return
    for x in (-L * .36, L * .36):                                     # a stillage: two U-frames
        d.bar("paint", "RHS", (.07, .07), (x, -W / 2, .09), (x, W / 2, .09))
        for y in (-W / 2 + .035, W / 2 - .035):
            d.bar("paint", "RHS", (.06, .06), (x, y, .0), (x, y, H))
    if k == "tubes":
        r = .0242
        per = int((W - .18) / (2 * r))
        rows = max(2, int((H - .25) / (1.74 * r)))
        if d.far:
            return d.box("zinc", (L, W - .18, rows * 1.74 * r), (0, 0, .125))
        for row in range(rows):
            for i in range(per - row % 2):
                shell = row in (0, rows - 1) or i in (0, per - 1 - row % 2)
                x = a.rnd.uniform(-.06, .06)
                y = (i - (per - 1 - row % 2) / 2) * 2 * r
                z = .125 + r + row * 1.74 * r
                if shell:
                    d.tube("zinc", [(x - L / 2 + .08, y, z), (x + L / 2 - .08, y, z)], r, 6, caps=True)
                else:                                                 # inside: only its ends are seen
                    for s in (-1, 1):
                        d.tube("zinc", [(x + s * (L / 2 - .08), y, z), (x + s * (L / 2 - .3), y, z)], r, 5)
                if d.close and shell:
                    for s in (-1, 1):
                        d.drum("dark", r * .82, .001, (x + s * (L / 2 - .08), y, z), (s, 0, 0), n=10, round_=0)
    elif k == "decks":
        h = .062
        m = max(1, int((H - .2) / h))
        per = max(1, int((W - .14) / .33))
        for row in range(m):
            for i in range(per):
                y = (i - (per - 1) / 2) * .33
                d.box("alu", (L - .1, .32, .045), (a.rnd.uniform(-.012, .012), y, .125 + row * h), r=.004)
                if d.fine and row == m - 1:
                    d.box("ply", (L - .2, .27, .004), (0, y, .169 + row * h), r=0)
                if d.fine:
                    for s in (-1, 1):
                        d.box("zinc", (.05, .22, .03), (s * (L / 2 - .035), y, .133 + row * h), r=.004)


def _concrete_pipes(d: Draw, a) -> None:
    """Concrete pipes with a socket, their axes along x."""
    r, L = float(a["pipe"]) / 2, a.w
    out = r * 1.18
    n = int(a["count"])
    base = 1
    while base * (base + 1) // 2 < n:
        base += 1
    k, row = 0, 0
    pitch = 2 * out * 1.09
    while k < n:
        for i in range(base - row):
            if k >= n:
                break
            y, z = (i - (base - row - 1) / 2) * pitch, out * 1.09 + row * pitch * .866
            s = -1 if (i + row) % 2 else 1
            with d.put((-s * L / 2, y, z), axis=(s, 0, 0)):
                m = 32
                if d.far:
                    d.turned("concrete", [(r, 0), (out, 0), (out, L), (r, L)], n=8)
                else:
                    b = .11 + .1 * r
                    d.turned("concrete", [(r, 0), (r, L - b), (out * .97, L - b + .02), (out * 1.0, L), (out * 1.09, L), (out * 1.09, L - b), (out, L - b - .09), (out, .08), (out * .93, .08), (out * .93, 0), (r, 0)],
                             n=m, edge=(.4, 0, 0, .4, .6, .2, 0, .1, .1, .6, .4))
                d.turned("dark", [(r * .985, L * .2), (r * .985, L * .8)][::-1], n=16) if d.fine else None
            k += 1
        row += 1
    for x in (-L * .3, L * .3):
        for s in (-1, 1):
            w = (base - 1) / 2 * pitch + out * .55
            d.add("wood_dark", [(x + q, s * p, z) for q in (-.06, .06) for p, z in ((w, 0), (w + .35, 0), (w + .3, .16))],
                  [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]] if s > 0 else [[2, 1, 0], [3, 4, 5], [1, 4, 3, 0], [2, 5, 4, 1], [0, 3, 5, 2]], soft=False)


def _concrete_blocks(d: Draw, a) -> None:
    n, k = int(a["count"]), 0
    per = 1 if n == 1 else 2 if n <= 4 else 3
    lay = 0
    while k < n:
        for i in range(per):
            if k < n:
                top = k + per >= n
                block(d, 1.6, .8, .8, ((i - (per - 1) / 2) * 1.63 + a.rnd.uniform(-.02, .02), a.rnd.uniform(-.03, .03), lay * .8), a.rnd.uniform(-1, 1), studs=top or i >= (n - 1) % per)
                k += 1
        lay += 1


def _formwork(d: Draw, a) -> None:
    """Shuttering panels stacked flat: a steel frame with a film-faced board."""
    L, W = a.w, a.d
    sleepers(d, (-L * .32, L * .32), W, .1)
    n = max(2, int((a.h - .1) / .125))
    z = .1
    for i in range(n):
        x, y = a.rnd.uniform(-.015, .015), a.rnd.uniform(-.015, .015)
        with d.put((x, y, z), turn=a.rnd.uniform(-.5, .5)):
            if d.far:
                d.box("paint", (L, W, .12))
            else:
                for s in (-1, 1):
                    d.box("paint", (L, .03, .12), (0, s * (W / 2 - .015), 0), r=.003)
                    d.box("paint", (.03, W - .06, .12), (s * (L / 2 - .015), 0, 0), r=.003)
                    for q in np.linspace(-.36, .36, 4):
                        d.drum("dark", .011, .001, (q * L, s * (W / 2 + .0), .06), (0, s, 0), n=8, round_=0) if d.close else None
                d.box("ply", (L - .06, W - .06, .018), (0, 0, .1), r=0)
                if i == n - 1:
                    for q in (-.25, .25):
                        for s in (-1, 1):
                            d.drum("plastic_black", .016, .002, (q * L, s * W * .3, .118), n=10, round_=0)
        z += .122
    if d.fine:                                                         # a few clamps on top
        for i in range(3):
            with d.put((-L * .3 + .16 * i, -W * .1, z + .0), turn=70 + a.rnd.uniform(-20, 20)):
                d.box("zinc", (.32, .04, .035), r=.004)
                for s in (-1, 1):
                    d.box("zinc", (.03, .035, .09), (s * .13, 0, .0), r=.004)


# ------------------------------------------------------------------------------------------------- cages, tanks, silos


def _gas_cage(d: Draw, a) -> None:
    """A roofed cage of welded mesh with gas bottles in it."""
    L, W, H = a.w, a.d, a.h
    d.box("concrete", (L + .2, W + .2, .1), r=.01)
    for x in (-L / 2 + .03, 0, L / 2 - .03) if L > 2 else (-L / 2 + .03, L / 2 - .03):
        for y in (-W / 2 + .03, W / 2 - .03):
            d.box("zinc", (.05, .05, H - .1), (x, y, .1), r=.004)
    for z in (.18, H * .55, H - .1):
        for y in (-W / 2 + .03, W / 2 - .03):
            d.box("zinc", (L - .1, .04, .04), (0, y, z), r=.003)
        for x in (-L / 2 + .03, L / 2 - .03):
            d.box("zinc", (.04, W - .1, .04), (x, 0, z), r=.003)
    for y, s in ((-W / 2 + .028, -1), (W / 2 - .028, 1)):
        d.panel("mesh", L - .1, H - .32, (0, y, .2 + (H - .3) / 2), (0, s, 0))
    for x, s in ((-L / 2 + .028, -1), (L / 2 - .028, 1)):
        d.panel("mesh", W - .1, H - .32, (x, 0, .2 + (H - .3) / 2), (s, 0, 0))
    d.waves("zinc", L + .3, W + .4, (0, -W / 2 - .2, H), 0, pitch=.12, deep=.03) if False else None
    with d.put((0, 0, H), tip=4):
        d.box("zinc_sheet", (L + .3, W + .4, .025), (0, 0, 0), r=.004)
    n, m = int((L - .2) / .27), max(1, int((W - .2) / .27))
    caps = ("shoulder_white", "shoulder_maroon", "shoulder_green", "shoulder_black", "paint_red")
    for i in range(n):
        for j in range(m):
            if a.rnd.random() < .25 or (d.far and j):
                continue
            x, y = -L / 2 + .24 + .27 * i, -W / 2 + .24 + .27 * j
            c = caps[(i // 3 + a.form) % 5]
            h = min(1.5, H - .5)
            d.turned("bottle" if c != "paint_red" else c, [(0, 0), (.1, 0), (.11, .02), (.11, h - .2)], (x, y, .1), n=14)
            d.turned(c, [(.11, h - .2), (.1, h - .12), (.06, h - .04), (.04, h), (.04, h + .12), (0, h + .12)], (x, y, .1), n=14)
    if d.fine:
        d.box("sign_yellow", (.42, .004, .3), (-L * .22, -W / 2 - .001, H * .62), r=.001)
        d.text("ink", "NO", .07, (-L * .22, -W / 2 - .0035, H * .62 + .21))
        d.text("ink", "FLAMES", .06, (-L * .22, -W / 2 - .0035, H * .62 + .09))
        d.box("steel", (.05, .03, .06), (.03, -W / 2 - .02, H * .5), r=.006)


def ladder_cage(d: Draw, x: float, z0: float, z1: float, look: str = "zinc") -> None:
    """A ladder up the front with hoops from 2.4 m on, its rails at y = 0, the hoops to −y."""
    for s in (-.22, .22):
        d.rod(look, (x + s, 0, z0), (x + s, 0, z1), .022, 6)
    if not d.fine:
        return
    for z in np.arange(z0 + .3, z1 - .05, .3):
        d.rod(look, (x - .22, 0, z), (x + .22, 0, z), .011, 6)
    hoops = np.arange(z0 + 2.4, z1 - .1, .9)
    for z in hoops:
        d.tube(look, [(x + .36 * math.sin(t), -.32 - .36 * math.cos(t), z) for t in np.linspace(-2.45, 2.45, 13)], .013, 5)
    if len(hoops) > 1:
        for t in (-1.6, -.8, 0, .8, 1.6):
            d.rod(look, (x + .36 * math.sin(t), -.32 - .36 * math.cos(t), hoops[0]), (x + .36 * math.sin(t), -.32 - .36 * math.cos(t), hoops[-1]), .009, 5)


def _silo(d: Draw, a) -> None:
    R, H = a.w / 2 - .06, a.h
    leg = min(3.2, .3 * H)
    cone = min(1.75 * R, .28 * H)
    d.box("concrete", (2 * R + .1, 2 * R + .1, .2), r=.015)
    z0 = max(leg, cone + .9)
    d.turned("paint", [(.16, z0 - cone), (R, z0), (R, H - .35 * R - .2), (.93 * R, H - .22 * R - .2), (.6 * R, H - .06 * R - .2), (0, H - .2)], n=36)
    if d.fine:
        for z in np.arange(z0 + .02, H - .6 * R, 1.5):
            d.turned("paint", [(R, z - .03), (R + .012, z - .02), (R + .012, z + .02), (R, z + .03)], n=36)
        d.drum("steel", .2, .1, (0, 0, z0 - cone - .1), n=20)
        d.rod("steel", (0, 0, z0 - cone - .3), (0, 0, z0 - cone - .05), .15, 16)
        d.rod("steel", (.2, 0, z0 - cone - .18), (.5, 0, z0 - cone - .18), .02)
    for i in range(4):
        t = PI / 4 + i * PI / 2
        x, y = .93 * R * math.cos(t), .93 * R * math.sin(t)
        d.bar("paint", "RHS", (.14, .14), (x, y, .2), (x, y, z0 + .6))
        d.box("paint", (.32, .32, .02), (x, y, .2))
        x2, y2 = .93 * R * math.cos(t + PI / 2), .93 * R * math.sin(t + PI / 2)
        if d.fine:
            d.bar("paint", "L", (.07, .07, .007), (x, y, .4), (x2, y2, z0 - .2))
            d.bar("paint", "L", (.07, .07, .007), (x2, y2, .4), (x, y, z0 - .2))
    with d.put((0, -R - .12, 0)):
        ladder_cage(d, R * .35, .3, H + .4)
    d.tube("zinc", bend([(-R * .5, -R * .87 - .12, 1.0), (-R * .5, -R * .87 - .12, H + .25), (-R * .1, -.1 * R, H + .25), (-R * .1, -.1 * R, H - .3)], .4, 4), .055, 10)
    d.box("zinc", (.62, .62, .5), (R * .25, R * .2, H - .25), r=.02)
    if d.fine:
        n = 20                                                         # the rail on its roof
        for z in (.35, .85):
            d.tube("zinc", ring(.88 * R, n, H - .3 + z), .018, 6, closed=True)
        for i in range(10):
            t = 2 * PI * i / 10
            d.rod("zinc", (.88 * R * math.cos(t), .88 * R * math.sin(t), H - .45), (.88 * R * math.cos(t), .88 * R * math.sin(t), H + .55), .018, 6)
        with d.put((0, -R - .003, z0 + (H - z0) * .55)):
            pass


def _tank(d: Draw, a) -> None:
    """A tank in its bund (a tray that keeps what leaks)."""
    L, W, H = a.w, a.d, a.h
    if a["kind"] == "lying":
        b = .5
        for s in (-1, 1):
            d.box("concrete", (L, .15, b), (0, s * (W / 2 - .075), 0), r=.01)
            d.box("concrete", (.15, W - .3, b), (s * (L / 2 - .075), 0, 0), r=.01)
        d.box("concrete_wet", (L - .3, W - .3, .06), r=0)
        r = min((W - .7) / 2, (H - .75) / 2)
        T, zc = L - 1.1, H - .35 - r
        with d.put((-T / 2, 0, zc), axis=(1, 0, 0)):
            d.turned("paint", [(0, 0), (.5 * r, .02), (.85 * r, .12 * r), (r, .3 * r), (r, T - .3 * r), (.85 * r, T - .12 * r), (.5 * r, T - .02), (0, T)], n=40)
            if d.fine:
                for z in np.linspace(.3 * r, T - .3 * r, 4):
                    d.turned("paint", [(r, z - .012), (r + .005, z), (r, z + .012)], n=40)
        for x in (-T * .3, T * .3):
            d.box("concrete", (.25, 1.5 * r, zc - .72 * r), (x, 0, .02), r=.01)
        d.drum("paint", .28, .3, (0, 0, zc + r - .06), n=24)
        if d.fine:
            d.tube("steel", bend([(T * .3, 0, zc + r - .05), (T * .3, 0, zc + r + .3), (T * .3 + .12, 0, zc + r + .3), (T * .3 + .12, 0, zc + r + .2)], .06), .035, 10)
            d.tube("steel", bend([(-T * .42, 0, zc - r + .05), (-T * .42, 0, .3), (-T * .42, -W / 2 + .05, .3)], .1), .04, 10)
            d.drum("paint_red", .09, .02, (-T * .42, -W / 2 + .5, .4), n=18)
            d.rod("steel", (-T * .42, -W / 2 + .5, .3), (-T * .42, -W / 2 + .5, .42), .015)
            d.text("ink", ("DIESEL", "HEATING OIL", "WASTE OIL")[a.form % 3], .3 * r, (0, -r - .004, zc))
            with d.put((L * .32, -W / 2 + .35, 0)):
                d.rod("zinc", (-.2, 0, .06), (-.2, .3, zc + r), .02)
                d.rod("zinc", (.2, 0, .06), (.2, .3, zc + r), .02)
                for t in np.linspace(.1, .95, 7):
                    d.rod("zinc", (-.2, .3 * t, .06 + (zc + r - .06) * t), (.2, .3 * t, .06 + (zc + r - .06) * t), .012)
    else:                                                              # upright, one or two
        b = min(1.0, .25 * H)
        n = max(1, round(L / W))
        for s in (-1, 1):
            d.box("concrete", (L, .2, b), (0, s * (W / 2 - .1), 0), r=.012)
            d.box("concrete", (.2, W - .4, b), (s * (L / 2 - .1), 0, 0), r=.012)
        d.box("concrete_wet", (L - .4, W - .4, .05), r=0)
        r = min(W / 2 - .55, L / n / 2 - .5)
        for i in range(n):
            x = (i - (n - 1) / 2) * (L / n)
            h = H - 1.1 - (.12 * H if i % 2 else 0)
            d.turned("paint", [(r, .05), (r, h), (r + .04, h), (r + .04, h + .05), (.5 * r, h + .16 * r + .05), (0, h + .22 * r + .05)], (x, 0, 0), n=44)
            if d.fine:
                for z in np.arange(1.4, h - .2, 1.4):
                    d.turned("paint", [(r, z - .01), (r + .004, z), (r, z + .01)], (x, 0, 0), n=44)
                for z in (.5, 1.0):
                    d.tube("zinc", ring(r, 26, h + .05 + z), .018, 6, closed=True, tone=.5) if i == 0 else d.tube("zinc", [(x + p, q, w) for p, q, w in ring(r, 26, h + .05 + z)], .018, 6, closed=True)
                for k in range(12):
                    t = 2 * PI * k / 12
                    d.rod("zinc", (x + r * math.cos(t), r * math.sin(t), h), (x + r * math.cos(t), r * math.sin(t), h + 1.05), .018, 6)
                d.tube("steel", bend([(x + .3, -r + .05, .6), (x + .3, -W / 2 + .4, .6), (x + .3, -W / 2 + .4, b + .25), (x + .3, -W / 2 - .15, b + .25)], .12), .055, 12)
                d.text("ink", f"T{a.form * 2 + i + 1}", .3 * r, (x, -r - .004, h * .62))
            with d.put((x - r * .3, -r * .96 - .1, 0)):
                ladder_cage(d, 0, .1, h + .95)


# ------------------------------------------------------------------------------------------------- machines in a box


def _generator(d: Draw, a) -> None:
    """A generator or a compressor under a hood, on a skid or on wheels."""
    L, W, H = a.w, a.d, a.h
    wheels = a["on"] == "wheels"
    z0 = .42 if wheels else .16
    air = a["kind"] == "compressor"
    if wheels:
        d.box("dark_steel", (L * .82, W * .7, .14), (0, 0, .28), r=.01)
        for s in (-1, 1):
            with d.put((-.05, s * (W / 2 - .02) - (.17 if s > 0 else 0), .31), axis=(0, 1, 0)):
                with d.put(scale=(1, 1, 1)):
                    wheel(d, .31, .19)
            d.tube("plastic_black", [(-.05 + .37 * math.cos(t), s * (W / 2 - .09), .31 + .37 * math.sin(t)) for t in np.linspace(.15, PI - .15, 10)], .028, 6)
        for s in (-1, 1):
            d.bar("dark_steel", "RHS", (.07, .05), (L * .35, s * W * .28, .35), (L / 2 + .75, s * .03, .42))
        d.box("steel", (.3, .08, .09), (L / 2 + .85, 0, .39), r=.02)
        d.rod("zinc", (L / 2 + .45, -.14, .05), (L / 2 + .45, -.14, .75), .025, 10)
        with d.put((L / 2 + .45, -.19, .09), axis=(0, 1, 0)):
            wheel(d, .09, .06)
    else:
        for s in (-1, 1):
            d.box("dark_steel", (L, .14, .16), (0, s * (W / 2 - .08), 0), r=.008)
        pockets(d, W - .02, .0, min(.5, .2 * L), "dark_steel")
    h = H - z0
    if air and wheels:                                                 # a rounded nose
        out = [(-L / 2, z0), (L / 2, z0), (L / 2, z0 + .5 * h), (L / 2 - .12, z0 + .82 * h), (L / 2 - .4, H), (-L / 2 + .3, H), (-L / 2, z0 + .8 * h)]
        with d.put((0, W / 2 - .02, 0), tip=90):
            d.prism("paint", out, W - .04, edge=.05)
    else:
        d.box("paint", (L - .06, W - .06, h), (0, 0, z0), r=.03)
    if not d.fine:
        return
    y = -W / 2 + (.02 if air and wheels else .03)
    n = 2 if L < 2.6 else 3
    q = (L - .3) / n
    for i in range(n):
        x = -L / 2 + .15 + q * (i + .5)
        top = h - (.34 if air and wheels else .2)
        d.box("paint", (q - .05, .014, top), (x, y - .007, z0 + .1), r=.004)
        d.box("plastic_black", (.09, .02, .06), (x + q * .3, y - .02, z0 + h * .5), r=.006)
        if i != n - 1:
            for k in range(int(top * .55 / .05)):
                d.box("dark", (q * .62, .002, .03), (x - q * .05, y - .0148, z0 + .18 + .05 * k), r=0)
                d.box("paint", (q * .64, .018, .006), (x - q * .05, y - .02, z0 + .205 + .05 * k), tip=35, r=0)
    xe = -L / 2 + (.0 if air and wheels else .03)
    d.panel("grille", W * .62, h * .5, (xe - .0012, 0, z0 + h * .45), (-1, 0, 0))
    d.box("paint", (.5, .06, .05), (0, 0, H), r=.01)
    padeye(d, (0, 0, H + .02), 0, .06, "zinc")
    d.rod("rusty", (-L * .32, W * .2, H - .02), (-L * .32, W * .2, H + .14), .045, 14)
    d.box("rusty", (.12, .1, .006), (-L * .32 + .03, W * .2, H + .145), roll=-25, r=0)
    if air:
        for k in range(3):
            d.rod("brass", (L / 2 - .3 + .1 * k, y - .01, z0 + .06), (L / 2 - .3 + .1 * k, y - .09, z0 + .04), .018, 10)
        d.text("ink_white", "AIR 7 BAR", .1, (L * .12, y - .0155, z0 + h * .66)) if n > 2 else None
    else:
        xx = L / 2 - .15 - q / 2
        d.box("dark", (q * .55, .002, .3), (xx, y - .0148, z0 + h * .42), r=0)
        for k in range(3):
            socket(d, (xx - q * .18 + .18 * q * k, y - .02, z0 + h * .3), .035, ("plastic_blue", "plastic_red", "plastic_red")[k])
        for k in range(3):
            d.drum(("lens_green", "sign_yellow", "plastic_red")[k], .014, .01, (xx - .08 + .08 * k, y - .016, z0 + h * .56), (0, -1, 0), n=12)
        d.text("ink_white", f"{(20, 60, 100, 250)[a.form % 4]} KVA", .13, (-L / 2 + .15 + q * .5, y - .0155, z0 + h * .76))


def _transformer(d: Draw, a) -> None:
    from .quay import warn
    L, W, H = a.w, a.d, a.h
    d.box("concrete", (L + .3, W + .3, .15), r=.012)
    d.box("render", (L, W, H - .35), (0, 0, .15), r=.01)
    d.box("paint", (L + .2, W + .24, .2), (0, 0, H - .2), r=.015)
    if not d.fine:
        return
    y = -W / 2
    n = max(1, round(L / 1.6))
    for i in range(n):
        x = (i - (n - 1) / 2) * L / n
        for s in (-1, 1):
            w = min(.62, L / n / 2 - .08)
            d.box("paint", (w, .03, H - .62), (x + s * (w / 2 + .004), y - .012, .2), r=.004)
            for z0 in (.12, .62):
                for k in range(8):
                    d.box("dark", (w * .72, .002, .022), (x + s * (w / 2), y - .028, .2 + (H - .62) * z0 + .04 * k), r=0)
                    d.box("paint", (w * .74, .02, .005), (x + s * (w / 2), y - .034, .222 + (H - .62) * z0 + .04 * k), tip=35, r=0)
        d.box("plastic_black", (.03, .04, .16), (x - .06, y - .045, H * .5), r=.006)
        warn(d, .2, (x + .3, y - .0285, H * .56))
    d.box("sign_white", (.3, .003, .1), (-L / 2 + .3, y - .001, H - .4), r=0)
    d.text("ink", f"TS {112 + a.form}", .055, (-L / 2 + .3, y - .003, H - .35))


# ------------------------------------------------------------------------------------------------------------- huts


def window(d: Draw, x: float, y: float, z: float, w: float, h: float, bars: bool = False) -> None:
    """A window in a wall that looks to −y."""
    d.panel("glass", w - .08, h - .08, (x, y - .004, z + h / 2))
    if not d.fine:
        return
    for s in (-1, 1):
        d.box("plastic_white", (.05, .05, h), (x + s * (w / 2 - .025), y - .012, z), r=.004)
    for zz in (0, h - .05):
        d.box("plastic_white", (w - .1, .05, .05), (x, y - .012, z + zz), r=.004)
    d.box("plastic_white", (.045, .045, h - .1), (x, y - .01, z + .05), r=.003)
    d.box("alu", (w + .06, .12, .02), (x, y - .05, z - .03), tip=-8, r=.002)
    if bars:
        for k in range(int(w / .13)):
            d.rod("zinc", (x - w / 2 + .1 + .13 * k, y - .06, z), (x - w / 2 + .1 + .13 * k, y - .06, z + h), .007, 6)


def door(d: Draw, x: float, y: float, z: float, w: float = .88, h: float = 2.02, look: str = "plastic_white", pane: bool = True) -> None:
    d.box(look, (w, .035, h), (x, y - .012, z), r=.004)
    if not d.fine:
        return
    for s in (-1, 1):
        d.box("alu", (.05, .05, h + .05), (x + s * (w / 2 + .025), y - .012, z), r=.004)
    d.box("alu", (w + .1, .05, .05), (x, y - .012, z + h), r=.004)
    if pane:
        d.panel("glass", w * .55, .6, (x, y - .031, z + h * .72))
    d.box("steel", (.03, .012, .16), (x + w * .4, y - .035, z + .98), r=.004)
    d.rod("steel", (x + w * .4, y - .06, z + 1.06), (x + w * .26, y - .06, z + 1.06), .009, 8)


def hut(d: Draw, a, L: float, W: float, H: float, z: float = .1, sign: str = "") -> None:
    """A cabin of steel frame and ribbed panels: the front to −y."""
    with d.put((0, 0, z)):
        H = H - z
        for x in (-1, 1):
            for y in (-1, 1):
                d.box("paint2", (.16, .16, H), (x * (L / 2 - .08), y * (W / 2 - .08), 0), r=.008)
                d.box("wood_dark", (.3, .3, z), (x * (L / 2 - .2), y * (W / 2 - .2), -z), r=.004)
        for zz in (0, H - .16):
            for s in (-1, 1):
                d.box("paint2", (L - .3, .12, .16), (0, s * (W / 2 - .06), zz), r=.006)
                d.box("paint2", (.12, W - .3, .16), (s * (L / 2 - .06), 0, zz), r=.006)
        h = H - .32
        for s, t in ((-1, 0), (1, 180)):
            d.waves("paint", L - .3, h, (0, s * (W / 2 - .03), .16), t, pitch=.12, deep=.012)
        for s, t in ((-1, -90), (1, 90)):
            d.waves("paint", W - .3, h, (s * (L / 2 - .03), 0, .16), t, pitch=.12, deep=.012)
        d.box("zinc_sheet", (L - .1, W - .1, .02), (0, 0, H - .03), r=0)
        d.box("dark", (L - .3, W - .3, .02), (0, 0, .12), r=0)
        y = -W / 2 + .025
        dx = -L / 2 + .75 if a.form % 2 == 0 else L / 2 - .75
        door(d, dx, y, .14, h=min(2.02, H - .4))
        side = 1 if dx < 0 else -1
        room = L - 1.6
        n = 1 if room < 2.4 else 2
        for i in range(n):
            w = min(1.5, room / n - .3)
            if w > .5:
                window(d, dx + side * (.65 + room / n * (i + .5)), y, 1.0, w, min(1.05, H - 1.45), bars=a.form == 2)
        if d.fine:
            if sign:
                d.box("sign_blue", (.6, .01, .16), (dx + side * .85, y - .012, H - .42), r=.001)
                d.text("ink_white", sign, .07, (dx + side * .85, y - .018, H - .34))
            d.box("plastic_white", (.55, .3, .4), (L * .1 * side, W / 2 + .12, H * .55), r=.02)
            d.panel("grille", .4, .32, (L * .1 * side, W / 2 + .272, H * .55 + .2), (0, 1, 0))
            d.box("lens", (.18, .08, .1), (dx, y - .05, H - .28), r=.02)


def steps(d: Draw, x: float, y: float, z1: float, w: float = 1.0, look: str = "zinc", rail: bool = True) -> None:
    """Steel steps up to a door that looks to −y, coming from the front."""
    n = max(1, round(z1 / .19))
    for i in range(n):
        d.box(look if d.fine else look, (w, .27, .035), (x, y - .15 - .25 * i, z1 - .19 * i - .035), r=.003)
    for s in (-1, 1):
        d.bar(look, "FLAT", (.16, .008), (x + s * w / 2, y - .02, z1 - .06), (x + s * w / 2, y - .05 - .25 * n, z1 - .19 * n + .02))
        if rail:
            p = [(x + s * w / 2, y - .1, z1), (x + s * w / 2, y - .1, z1 + 1.0), (x + s * w / 2, y - .25 * n, z1 - .19 * n + 1.15), (x + s * w / 2, y - .25 * n, 0)]
            d.tube(look, bend(p, .08), .019, 8)


def _site_hut(d: Draw, a) -> None:
    """Site cabins: one, or one on the other with a stair and a landing."""
    n = int(a["floors"])
    H = 2.6
    z = .1
    for i in range(n):
        with d.put((0, 0, z + H * i - (.1 if i else 0))):
            hut(d, a, a.w, a.d, H + (0 if i else .0), .1 if not i else .0001)
    dx = -a.w / 2 + .75 if a.form % 2 == 0 else a.w / 2 - .75
    y = -a.d / 2
    steps(d, dx, y - .02, .24 + z - .1, rail=False)
    if n > 1:
        side = 1 if dx < 0 else -1
        zt = z + H + .1
        x0, x1 = dx - side * .7, dx + side * 1.0
        d.box("zinc", (abs(x1 - x0), .95, .05), ((x0 + x1) / 2, y - .5, zt - .05), r=.004)
        run = zt * .95
        x2 = x1 + side * run
        for s in (-.05, -.93):
            d.bar("zinc", "FLAT", (.2, .008), (x1, y + s, zt - .1), (x2, y + s, .05))
            for x in (x0 + side * .04, x1 - side * .04):
                d.bar("zinc", "RHS", (.07, .07), (x, y + s, 0), (x, y + s, zt - .05))
        k = round(zt / .19)
        for i in range(k if d.fine else 0):
            d.box("zinc", (.26, .86, .03), (x1 + side * run * (i + .5) / k, y - .49, zt - zt * (i + 1) / k), r=.003)
        for zz in (.5, 1.05):
            d.tube("zinc", [(x0, y - .05, zt + zz), (x0, y - .95, zt + zz), (x1, y - .95, zt + zz), (x2, y - .95, .05 + zz)], .02, 8)
        if d.fine:
            for t in np.linspace(0, 1, 5):
                xx, zz = x1 + (x2 - x1) * t, zt - (zt - .05) * t
                d.rod("zinc", (xx, y - .95, zz - .05), (xx, y - .95, zz + 1.05), .019, 6)
            for xx in (x0, (x0 + x1) / 2):
                d.rod("zinc", (xx, y - .95, zt - .05), (xx, y - .95, zt + 1.05), .019, 6)


# ------------------------------------------------------------------------------------------------------ waste, weighing


def _waste_skip(d: Draw, a) -> None:
    L, W, H, k = a.w, a.d, a.h, a["kind"]
    rnd = a.rnd
    look, inside = "paint", "dark_steel"
    if k == "skip":                                                   # sloping ends, lifted by chains
        e = min(.8, .24 * L)
        top = [(-L / 2, -W / 2, H), (L / 2, -W / 2, H), (L / 2, W / 2, H), (-L / 2, W / 2, H)]
        low = [(-L / 2 + e, -W / 2 + .08, .06), (L / 2 - e, -W / 2 + .08, .06), (L / 2 - e, W / 2 - .08, .06), (-L / 2 + e, W / 2 - .08, .06)]
        F = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        d.add(look, low + top, F + [[3, 2, 1, 0]], soft=False)
        q = [(x * .985, y * .97, z + (.02 if z < .1 else 0)) for x, y, z in low + top]
        d.add(inside, q, [f[::-1] for f in F] + [[0, 1, 2, 3]], soft=False)
        for i in range(4):
            d.bar(look, "RHS", (.09, .07), top[i], top[(i + 1) % 4])
        for s in (-1, 1):
            d.box(look, (L - 2 * e, .1, .06), (0, s * (W / 2 - .25), 0), r=.004)
            for x in (-L * .24, L * .24):
                t = (H * .62 - .06) / (H - .06)
                y = s * (W / 2 - .08 + .08 * t)
                d.rod("steel", (x, y, H * .62), (x, y + s * .13, H * .62), .045, 12)
                d.drum("steel", .07, .02, (x, y + s * .13, H * .62), (0, s, 0), n=14)
                if d.fine:
                    d.bar(look, "RHS", (.09, .05), (x * 1.45, s * (W / 2 - .07), .08), (x * 1.45, s * (W / 2 + .0), H - .05))
        fill, hi = (L - 2 * e * .5, W - .25), H
        if d.fine:
            d.text("ink_white", f"{a.form + 5} M3", .22, (0, -W / 2 - .001 + .035, H * .45), (0, -1, -.05))
    else:                                                             # "rolloff": a long one with a door, on rollers · "lid": closed
        z0 = .22
        for s in (-1, 1):
            d.box(look, (L, .07, .18), (0, s * .53, .06), r=.004)
            for x in (-L / 2 + .2, L / 2 - .2):
                with d.put((x, s * .72 - .1, .1), axis=(0, 1, 0)):
                    d.drum("steel", .1, .2, n=16)
        d.box(look, (L, W, .04), (0, 0, z0), r=0)
        for s in (-1, 1):
            d.box(look, (L, .01, H - z0), (0, s * (W / 2 - .06), z0), r=0)
            d.box(look, (L, .1, .1), (0, s * (W / 2 - .05), H - .1), r=.008)
            n = max(4, round(L / .62))
            for i in range(n + 1 if d.fine else 0):
                d.box(look, (.08, .055, H - z0 - .1), (-L / 2 + .04 + (L - .08) * i / n, s * (W / 2 - .03), z0), r=.006)
            d.box(look, (.01, W - .12, H - z0), (s * (L / 2 - .01), 0, z0), r=0)
            d.box(look, (.08, W, .1), (s * (L / 2 - .04), 0, H - .1), r=.006)
            for y in (-W * .3, 0, W * .3):
                d.box(look, (.06, .07, H - z0 - .1), (s * (L / 2 + .0), y, z0), r=.004)
        d.tube("steel", [(-L / 2 - .02, -.2, 1.15), (-L / 2 - .14, 0, 1.2), (-L / 2 - .02, .2, 1.15)], .035, 10)
        fill, hi = (L - .1, W - .2), H
        if d.fine:
            d.text("ink_white", f"{20 + 5 * (a.form % 4)} M3", .4, (L * .1, -W / 2 + .053, H * .55)) if False else None
            d.box("sign_white", (.5, .004, .3), (L * .31, -W / 2 - .001, H * .5), r=0) if False else None
        if k == "lid":
            n = max(2, round(L / 1.5))
            for i in range(n):
                x = -L / 2 + L * (i + .5) / n
                d.box("plastic_black", (L / n - .04, W + .02, .05), (x, 0, H + .0), r=.015)
                if d.fine:
                    d.rod("steel", (x - .3, -W / 2 - .05, H + .01), (x + .3, -W / 2 - .05, H + .01), .014)
            return
    w = a["waste"]
    if w == "empty":
        return
    fl, fw = fill
    n = 22 if d.fine else 5
    X, Y = np.meshgrid(np.linspace(-fl / 2, fl / 2, n), np.linspace(-fw / 2, fw / 2, n))
    ph = [rnd.random() * 6 for _ in range(4)]
    dome = (1 - (2 * X / fl) ** 4) * (1 - (2 * Y / fw) ** 4)
    Z = hi - .22 + .3 * dome * (1 + .3 * np.sin(3 * X + ph[0]) * np.cos(4 * Y + ph[1]))
    ground = {"rubble": "heap_gravel", "wood": "wood_dark", "metal": "rusty", "mixed": "heap_soil", "green": "heap_chips"}[w]
    d.grid(ground, X, Y, np.where((np.abs(X) > fl * .49) | (np.abs(Y) > fw * .49), hi - .28, Z))
    if not d.fine:
        return
    m = 46 if d.near else 90
    for i in range(m):
        x, y = rnd.uniform(-.44, .44) * fl, rnd.uniform(-.42, .42) * fw
        z = hi - .24 + .3 * (1 - (2 * x / fl) ** 4) * (1 - (2 * y / fw) ** 4)
        t, tp, rl = rnd.uniform(0, 180), rnd.uniform(-22, 22), rnd.uniform(-22, 22)
        far_out = abs(x) > .3 * fl or abs(y) > .28 * fw
        if w == "rubble":
            s = rnd.uniform(.08, .26)
            d.box(rnd.choice(("concrete", "concrete", "brick", "heap_gravel")), (s, s * rnd.uniform(.5, .9), s * rnd.uniform(.3, .7)), (x, y, z), t, tp, rl, r=.01)
        elif w == "wood":
            d.box(rnd.choice(("wood", "wood", "wood_dark", "ply")), (rnd.uniform(.4, 1.0 if far_out else 1.7), rnd.uniform(.06, .22), .025), (x * .75, y * .7, z + rnd.uniform(0, .12)), t, tp, rl, r=.002)
        elif w == "metal":
            j = i % 4
            ln = rnd.uniform(.3, .7 if far_out else 1.3)
            with d.put((x * .75, y * .72, z + rnd.uniform(0, .12)), t, tp, rl):
                if j == 0:
                    d.bar("rusty", "L", (.06, .06, .006), (-ln / 2, 0, 0), (ln / 2, 0, 0))
                elif j == 1:
                    d.tube("rusty" if i % 3 else "zinc", [(-ln / 2, 0, 0), (0, .06, .03), (ln / 2, 0, .1)], .025, 8)
                elif j == 2:
                    d.box("rusty" if i % 3 else "zinc_sheet", (ln * .6, ln * .45, .004), r=0)
                else:
                    d.bar("mill", "I", (.12, .06, .005, .008), (-ln / 2, 0, 0), (ln / 2, 0, 0))
        else:
            s = rnd.uniform(.12, .4)
            look = rnd.choice(("cardboard", "wood", "tarp_grey", "plastic_white", "insulation", "plastic_blue", "wood_dark", "cardboard"))
            if look in ("tarp_grey", "insulation"):
                d.box(look, (s * 1.3, s, s * .5), (x * .9, y * .85, z - .04), t, tp, rl, r=.06)
            else:
                d.box(look, (s * 1.4, s, .03 if look != "cardboard" else s * .6), (x * .9, y * .85, z), t, tp, rl, r=.004)


def _weighbridge(d: Draw, a) -> None:
    L, W, H = a.w, a.d, .32
    ramp = 2.4
    d.box("dark_steel", (L, W, .03), (0, 0, H - .03), r=.004)
    n = max(2, round(L / 6))
    for i in range(n if d.fine else 0):
        d.panel("tread", L / n - .02, W - .3, (-L / 2 + L * (i + .5) / n, 0, H + .0012), (0, 0, 1), up=(0, 1, 0))
    for s in (-1, 1):
        d.bar("paint", "U", (H - .06, .1, .01, .014), (-L / 2, s * (W / 2 - .05), H / 2), (L / 2, s * (W / 2 - .05), H / 2))
        d.box("paint_yellow", (L, .1, .14), (0, s * (W / 2 - .06), H), r=.02)
        V = [(s * (L / 2 + .02), -W / 2, 0), (s * (L / 2 + ramp), -W / 2, 0), (s * (L / 2 + .02), -W / 2, H), (s * (L / 2 + .02), W / 2, 0), (s * (L / 2 + ramp), W / 2, 0), (s * (L / 2 + .02), W / 2, H)]
        F = [[0, 1, 2], [5, 4, 3], [1, 4, 5, 2]]
        d.add("concrete", V, F if s > 0 else [f[::-1] for f in F], soft=False)
    for i in range(n + 1 if d.fine else 0):
        for s in (-1, 1):
            d.box("steel", (.3, .3, .06), (-L / 2 + .2 + (L - .4) * i / n, s * (W / 2 - .3), 0), r=.006)
    d.box("zinc", (.09, .09, 1.5), (L / 2 - 1.2, -W / 2 - .5, 0), r=.006)
    d.box("plastic_black", (.7, .14, .28), (L / 2 - 1.2, -W / 2 - .5, 1.5), r=.02)
    if d.fine:
        d.text("lens_red", "24680", .15, (L / 2 - 1.2, -W / 2 - .571, 1.64))


def _truck_wash(d: Draw, a) -> None:
    """A wash place: a kerbed slab with a drain, a gantry with nozzles, a side screen."""
    L, W, H = a.w, a.d, a.h
    d.box("concrete_wet", (L, W, .05), r=0)
    for s in (-1, 1):
        d.box("concrete", (L, .15, .16), (0, s * (W / 2 - .075), 0), r=.02)
    d.box("dark", (L * .9, .25, .003), (0, 0, .05), r=0)
    d.panel("grating", L * .9, .25, (0, 0, .0545), (0, 0, 1), up=(0, 1, 0))
    for x in (-.35, .35):
        for s in (-1, 1):
            d.bar("zinc", "RHS", (.14, .14), (x * 1.0, s * (W / 2 - .3), .05), (x, s * (W / 2 - .3), H - .15))
        d.bar("zinc", "RHS", (.16, .12), (x, -W / 2 + .2, H - .08), (x, W / 2 - .2, H - .08))
    if d.fine:
        P = [(0, -W / 2 + .42, .3), (0, -W / 2 + .42, H - .35), (0, W / 2 - .42, H - .35), (0, W / 2 - .42, .3)]
        d.tube("plastic_blue", bend(P, .15), .035, 10)
        for s in (-1, 1):
            for z in np.arange(.5, H - .5, .45):
                d.rod("brass", (0, s * (W / 2 - .42), z), (0, s * (W / 2 - .5), z), .014, 8)
        for y in np.arange(-W / 2 + .8, W / 2 - .7, .5):
            d.rod("brass", (0, y, H - .37), (0, y, H - .44), .014, 8)
    n = max(2, round(L * .7 / 1.5))                                   # the screen at the back
    for i in range(n + 1):
        x = -L * .35 + L * .7 * i / n
        d.box("zinc", (.08, .08, 3.0), (x, W / 2 - .02, .05), r=.004)
    d.waves("plastic_clear", L * .7, 2.7, (0, W / 2 - .07, .3), 0, pitch=.076, deep=.018)
    with d.put((L / 2 - .7, -W / 2 + .55, .05)):
        cabinet(d, "paint", .7, .6, 1.3)
        if d.fine:
            d.tube("rubber", smooth_line([(.36, 0, .8), (.55, -.1, .5), (.45, -.35, .2), (.2, -.75, .02), (-.5, -.8, .02), (-1.1, -.45, .02)], 6), .012, 7)
            d.rod("steel", (-1.1, -.45, .02), (-1.9, -.3, .03), .012, 8)
            d.box("plastic_black", (.14, .04, .05), (-1.15, -.44, .0), r=.01, turn=-10)


# -------------------------------------------------------------------------------------------------- keeping people apart


def _barrier_arm(d: Draw, a) -> None:
    L = a.w - .5
    x0 = -a.w / 2 + .25
    d.box("concrete", (.6, .6, .06), (x0, 0, 0), r=.01)
    cab = .32
    with d.put((x0, 0, .06)):
        d.box("paint", (cab, .36, 1.0), r=.02)
        d.box("paint2", (cab + .03, .39, .06), (0, 0, 1.0), r=.02)
        if d.fine:
            d.box("paint", (cab - .06, .01, .8), (0, -.184, .08), r=.004)
            d.drum("steel", .012, .006, (.09, -.189, .55), (0, -1, 0), n=12)
            d.drum("lens_red", .06, .08, (0, 0, 1.06), n=18)
    ang = {"down": 0, "up": 82}[a["arm"]]
    with d.put((x0, -.24, .92), roll=-ang):
        d.drum("steel", .07, .1, (0, .06, .0), (0, 1, 0), n=18)
        k = max(4, round(L / .5))
        for i in range(k):
            d.box("sign_red" if i % 2 else "sign_white", (L / k, .045, .1), (.05 + L * (i + .5) / k, 0, -.05), r=.004 if d.close else 0)
        d.box("dark_steel", (.4, .08, .22), (-.28, 0, -.11), r=.02)
        if d.fine:
            for i in range(1, k, 2):
                d.panel("reflex_red", .12, .05, (.05 + L * (i + .5) / k, -.0234, 0))
    if a["arm"] == "down":
        x = x0 + L + .02
        d.box("paint", (.1, .1, .84), (x, -.24, 0), r=.008)
        if d.fine:
            for s in (-1, 1):
                d.box("paint", (.1, .015, .12), (x, -.24 + s * .045, .84), r=.003)


def _height_gate(d: Draw, a) -> None:
    W, H = a.w, a.h
    for s in (-1, 1):
        x = s * (W / 2 - .1)
        d.drum("concrete", .32, .05, (x, 0, 0), n=20)
        d.tube("paint", [(x, 0, 0), (x, 0, H + .3)], .08, 16)
        d.drum("paint", .085, .02, (x, 0, H + .3), n=16)
        for k in range(3 if d.fine else 0):
            d.turned("ink", [(.081, .5 + .4 * k), (.081, .7 + .4 * k)], (x, 0, 0), n=24)
    d.tube("paint", [(-W / 2 + .1, 0, H + .22), (W / 2 - .1, 0, H + .22)], .05, 14)
    k = max(4, round((W - .5) / .5))
    ln = (W - .5) / k
    for i in range(k):
        with d.put((-W / 2 + .25 + ln * i, 0, H + .05), axis=(1, 0, 0)):
            d.turned("sign_red" if i % 2 else "sign_white", [(0, 0), (.05, 0), (.05, ln), (0, ln)], n=14)
    if d.fine:
        for x in (-W * .35, W * .35):
            d.chain("zinc", [(x, 0, H + .2), (x, 0, H + .08)], .007)
        with d.put((0, -.06, H + .22), axis=(0, -1, 0)):
            d.drum("sign_red", .26, .006, n=32, round_=0)
            d.drum("sign_white", .2, .002, (0, 0, .006), n=32, round_=0)
        d.text("ink", f"{H:.1f} M", .1, (0, -.0695, H + .22))


def _shelter(d: Draw, a) -> None:
    """A roof on posts with clear walls: to smoke under (a bench, an ash bin) or for bikes (hoops)."""
    L, W, H = a.w, a.d, a.h
    bikes = a["kind"] == "bikes"
    xs = np.linspace(-L / 2 + .05, L / 2 - .05, max(2, round(L / 2.2) + 1))
    for x in xs:
        d.tube("paint", bend([(x, W / 2 - .05, 0), (x, W / 2 - .05, H - .25), (x, -W / 2 + .05, H - .02)], .35, 6), .035, 10)
        d.box("paint", (.16, .16, .012), (x, W / 2 - .05, 0))
        if not bikes:
            d.rod("paint", (x, -W / 2 + .12, 0), (x, -W / 2 + .12, H - .05), .03, 10)
    n = 7 if d.fine else 3
    t = np.linspace(0, 1, n)
    Y = np.outer(W / 2 - .02 - (W + .1) * t, np.ones(2))
    X = np.outer(np.ones(n), (-L / 2, L / 2))
    Z = H - .2 + .22 * np.sqrt(np.clip(Y * 0 + np.outer(t, np.ones(2)), 0, 1))
    d.grid("plastic_clear", X, Y, Z)
    for p, q in zip(xs, xs[1:]):
        d.panel("plastic_clear", q - p - .1, H - .7, ((p + q) / 2, W / 2 - .05, .3 + (H - .7) / 2))
    if not bikes:
        for s in (-1, 1):
            with d.put((s * (L / 2 - .05), 0, .3 + (H - .8) / 2)):
                d.panel("plastic_clear", W - .3, H - .8, (0, .0, 0), (s, 0, 0))
        d.box("wood", (L - .7, .32, .04), (0, W / 2 - .35, .44), r=.006)
        for x in (-L * .3, L * .3):
            d.box("paint", (.05, .3, .44), (x, W / 2 - .35, 0), r=.004)
        d.box("zinc", (.2, .2, .9), (L / 2 - .3, -W / 2 + .3, 0), r=.015)
        d.box("dark", (.14, .14, .003), (L / 2 - .3, -W / 2 + .3, .9), r=0)
        if d.fine:
            d.box("sign_white", (.22, .004, .3), (-L * .2, W / 2 - .06, 1.45), r=0)
            d.text("ink", "SMOKING", .04, (-L * .2, W / 2 - .0635, 1.7))
            for _ in range(9):
                d.rod("sign_white", *(lambda x, y, t: ((x, y, .005), (x + .03 * math.cos(t), y + .03 * math.sin(t), .005)))(L / 2 - .3 + a.rnd.uniform(-.4, .2), -W / 2 + .3 + a.rnd.uniform(-.2, .4), a.rnd.uniform(0, 6)), .004, 5)
    else:
        for x in np.arange(-L / 2 + .45, L / 2 - .3, .75):
            d.tube("zinc", bend([(x, -.45, 0), (x, -.45, .8), (x, .45, .8), (x, .45, 0)], .2, 5), .024, 10)
            for y in (-.45, .45) if d.fine else ():
                d.drum("zinc", .055, .008, (x, y, 0), n=14)


def _picnic(d: Draw, a) -> None:
    L = a.w
    for i in range(5):
        d.box("wood", (L, .135, .042), (0, (i - 2) * .143, .72), r=.006)
    for s in (-1, 1):
        for j in range(2):
            d.box("wood", (L, .135, .042), (0, s * (.63 + .145 * j), .42), r=.006)
    for x in (-L * .36, L * .36):
        for s in (-1, 1):
            d.bar("wood", "FLAT", (.095, .045), (x, s * .3, .72), (x, s * .62, 0), up=(0, 0, 1)) if False else None
            with d.put((x + .025 * s, 0, 0)):
                d.add("wood", [(q, s * p, z) for q in (-.022, .022) for p, z in ((.22, .72), (.32, .72), (.66, 0), (.56, 0))],
                      [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]] if s < 0 else [[3, 2, 1, 0], [4, 5, 6, 7], [1, 5, 4, 0], [2, 6, 5, 1], [3, 7, 6, 2], [0, 4, 7, 3]], soft=False, grain=2)
        d.box("wood", (.045, 1.55, .095), (x + .07, 0, .325), r=.004)
        d.box("wood", (.045, .72, .095), (x + .07, 0, .625), r=.004)
        for s in (-1, 1):
            d.bolt("zinc", (x + .093, s * .42, .37), (1, 0, 0), d=.012)


def _loading_ramp(d: Draw, a) -> None:
    """A movable ramp a forklift drives up into a truck."""
    L, W, H = a.w, a.d, a.h
    flat = 2.2
    run = L - flat
    x0, x1, x2 = -L / 2, -L / 2 + run, L / 2
    for s in (-1, 1):
        y = s * (W / 2 - .06)
        d.bar("paint", "U", (.22, .08, .01, .012), (x0, y, .06), (x1, y, H - .11))
        d.bar("paint", "U", (.22, .08, .01, .012), (x1, y, H - .11), (x2 - .35, y, H - .11))
        d.bar("paint", "RHS", (.06, .06), (x0 + .3, y, .24), (x1, y, H + .12))
        d.bar("paint", "RHS", (.06, .06), (x1, y, H + .12), (x2 - .4, y, H + .12))
        for x, z in ((x1 + .1, H - .2), (x2 - .7, H - .2)):
            d.bar("paint", "RHS", (.12, .12), (x, y, .12), (x, y, z))
            d.box("paint", (.3, .3, .02), (x, y - s * .1, 0), r=0)
            d.box("paint", (.1, .1, .12), (x, y, 0), r=0)
        with d.put((x1 - 1.0, y - (.24 if s > 0 else .02), .27), axis=(0, 1, 0)):
            wheel(d, .27, .24)
    from .base import turn_y
    ang = math.degrees(math.atan2(H - .06, run))
    with d.put((x0, 0, .02), roll=-ang):
        ln = math.hypot(run, H - .06)
        d.panel("grating", ln, W - .14, (ln / 2, 0, .1), (0, 0, 1), up=(0, 1, 0), both=True)
        for x in np.arange(.4, ln, .8) if d.fine else ():
            d.box("paint", (.06, W - .16, .1), (x, 0, -.02), r=.002)
    d.panel("grating", x2 - .35 - x1, W - .14, ((x1 + x2 - .35) / 2, 0, H), (0, 0, 1), up=(0, 1, 0), both=True)
    for x in np.arange(x1 + .3, x2 - .4, .6) if d.fine else ():
        d.box("paint", (.06, W - .16, .1), (x, 0, H - .11), r=.002)
    d.add("tread", [(x2 - .36, -W / 2 + .1, H + .005), (x2, -W / 2 + .2, H - .06), (x2, W / 2 - .2, H - .06), (x2 - .36, W / 2 - .1, H + .005)], [[0, 1, 2, 3], [3, 2, 1, 0]], soft=False)
    d.add("tread", [(x0 + .02, -W / 2 + .06, .125), (x0 - .0, -W / 2 + .06, .0), (x0, W / 2 - .06, .0), (x0 + .02, W / 2 - .06, .125)], [[0, 1, 2, 3], [3, 2, 1, 0]], soft=False)
    del turn_y


def _jersey(d: Draw, a) -> None:
    n, L = int(a["count"]), a.w
    plast = a["kind"] == "plastic"
    H = .9
    h = [(-.3, 0), (.3, 0), (.3, .08), (.17, .33), (.1, H - .02), (.08, H), (-.08, H), (-.1, H - .02), (-.17, .33), (-.3, .08)]
    for i in range(n):
        look = ("sign_red" if i % 2 else "sign_white") if plast else "concrete"
        with d.put(((i - (n - 1) / 2) * (L + .03) - L / 2, a.rnd.uniform(-.02, .02), 0), turn=a.rnd.uniform(-.6, .6)):
            with d.put(axis=(1, 0, 0), turn=0):
                out = [(x, y) for y, x in h] if False else h
                M = np.array(((0, 0, 1.0), (1, 0, 0), (0, 1, 0)))
                k = len(out)
                Q = np.array(out)
                V = np.concatenate([np.c_[Q, np.full(k, .01)], np.c_[Q, np.full(k, L)]]) @ M.T
            j = np.arange(k)
            F = [list(f) for f in np.stack([j, (j + 1) % k, k + (j + 1) % k, k + j], -1)]
            d.add(look, V, F + [list(range(k))[::-1], list(range(k, 2 * k))], soft=False, edge=.12)
            if d.fine:
                for x in ((L * .25, L * .75) if L > 1.4 else (L * .5,)):
                    for s in (-1, 1):
                        d.panel("dark", .22, .07, (x, s * .3006, .042), (0, s, 0))
                if plast:
                    d.drum("plastic_black", .04, .012, (L * .5, 0, H), n=14)
                else:
                    for x in (.012, L - .002):
                        d.tube("steel", [(x, .0, .35), (x + (.03 if x > 1 else -.03), 0, .4), (x, 0, .45)], .009, 6)
                    d.panel("reflex", .1, .06, (L * .5, -.141, .55), (0, -1, .12))


def _cone(d: Draw, a) -> None:
    n, h = int(a["count"]), a.h
    s = h / .75

    def one(x, y, z=0.0, fallen=False, turn=0.0):
        with d.put((x, y, z), turn=turn):
            with d.put((0, 0, .19 * s if fallen else 0), tip=-82 if fallen else 0, scale=s):
                d.box("plastic_black", (.42, .42, .035), r=.012)
                R = lambda q: .15 - .118 * (q - .035) / .7
                cuts = (.035, .3, .42, .5, .6, .735)
                for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
                    d.turned("reflex" if i in (1, 3) else "plastic_orange", [(R(p), p), (R(q), q)], n=20)
                d.turned("plastic_orange", [(R(.735), .735), (R(.735) - .008, .75), (R(.735) - .016, .735), (R(.735) - .016, .6)], n=20)
    if a["laid"] == "stack":
        for i in range(n):
            one(0, 0, .085 * s * i)
    else:
        for i in range(n):
            x = (i - (n - 1) / 2) * 1.6
            one(x + a.rnd.uniform(-.1, .1) * (n > 1), a.rnd.uniform(-.1, .1) * (n > 1), fallen=n > 2 and i == a.form % n, turn=a.rnd.uniform(0, 90))


def _as_prop(kind: str, x: float = 0.0):
    def draw(d: Draw, a) -> None:
        prop(d, kind)
    return draw


S, M, L = "small", "middle", "large"
MACHINE = ("yellow", "blue", "green", "white", "red", "orange")
THINGS = (
    Thing("beam_rack", "Rack with beams", _cantilever, (6.2, 1.3, 2.6), (3.0, 1.0, 1.6), (12.4, 2.8, 5.0), {"load": ("full", "half", "empty")}, colours=("blue", "orange", "green", "yellow"), forms=5, group=L, words="cantilever steel sections"),
    Thing("plate_rack", "Rack with plate", _plate_rack, (3.0, 1.6, 1.7), (2.0, 1.0, 1.2), (6.2, 3.0, 2.4), colours=("yellow", "blue", "grey"), forms=4, words="sheet steel"),
    Thing("steel_coil", "Steel coils", _coil, (1.25, 1.5), (.6, .8), (2.0, 2.1), {"count": (1, 2, 3, 5), "what": ("black", "zinc", "rusty")}, colours=("grey",), forms=3, words="roll sheet strip"),
    Thing("scaffold", "Scaffold in stacks", _scaffold, (2.2, 1.0, 1.9), (1.6, .8, .9), (4.2, 1.3, 2.2), {"what": ("frames", "tubes", "decks")}, on="any", colours=("blue", "yellow", "red"), forms=3, group=L, words="stillage tubes boards"),
    Thing("concrete_pipes", "Concrete pipes", _concrete_pipes, (2.4,  1.0), (1.5, 1.0), (3.2, 1.0), {"pipe": (.8, .5, 1.2, 1.6), "count": (3, 1, 6, 10)}, on="any", colours=("concrete",), forms=2, words="sewer culvert"),
    Thing("concrete_blocks", "Concrete stacking blocks", _concrete_blocks, (3.2, .8), choices={"count": (4, 1, 2, 6, 9)}, on="any", colours=("concrete",), forms=4, words="lego ballast"),
    Thing("formwork", "Shuttering panels in a stack", _formwork, (2.7, 1.35, 1.1), (1.2, .6, .4), (3.4, 2.5, 1.8), on="any", colours=("yellow", "red", "blue"), forms=3, words="concrete mould falsework"),
    Thing("ibc", "IBC tanks", _ibc, (1.2, 1.0), choices={"count": (1, 2, 4)}, forms=3, group=L, words="tote caged liquid 1000 litre"),
    Thing("drums", "Oil drums", _drums, (1.2, 1.2), choices={"count": (4, 1, 2, 6)}, on="any", colours=("blue", "green", "black", "red", "yellow"), forms=5, words="barrel 200 litre"),
    Thing("gas_cage", "Cage with gas bottles", _gas_cage, (2.4, 1.0, 2.1), (1.4, .8, 1.9), (5.0, 2.0, 2.5), forms=4, words="cylinder store", at_wall="may"),
    Thing("silo", "Silo", _silo, (2.6, 2.6, 9.0), (1.8, 1.8, 5.0), (4.6, 4.6, 20.0), colours=("cream", "white", "grey", "light_blue"), forms=1, group=L, words="cement powder grain"),
    Thing("tank", "Tank in a bund", _tank, (5.0, 2.6, 2.7), (3.0, 2.0, 2.2), (16.0, 8.0, 9.0), {"kind": ("lying", "upright")}, colours=("white", "green", "cream", "grey"), forms=3, group=L, words="fuel oil diesel storage"),
    Thing("generator", "Generator", _generator, (2.6, 1.1, 1.6), (1.6, .8, 1.2), (6.0, 2.4, 2.6), {"on": ("skid", "wheels"), "kind": ("generator", "compressor")}, colours=MACHINE, forms=4, words="genset power diesel compressor air"),
    Thing("transformer_box", "Transformer house", _transformer, (3.0, 2.2, 2.4), (1.6, 1.2, 1.7), (6.0, 3.2, 3.0), colours=("green", "grey", "dark_grey", "brown"), forms=4, words="substation electric"),
    Thing("site_hut", "Site hut", _site_hut, (6.0, 2.44), (3.0, 2.4), (9.0, 3.0), {"floors": (1, 2)}, on="any", colours=("white", "blue", "grey", "green", "yellow"), forms=3, group=L, words="cabin portable office container welfare",
          free=lambda a: ([(-a.w / 2 + .2, -a.d / 2 - 1.3), (a.w / 2 - .2, -a.d / 2 - 1.3), (a.w / 2 - .2, -a.d / 2), (-a.w / 2 + .2, -a.d / 2)],)),
    Thing("waste_skip", "Waste skip", _waste_skip, (3.6, 1.8, 1.3), (2.4, 1.5, .9), (7.0, 2.5, 2.6), {"kind": ("skip", "rolloff", "lid"), "waste": ("mixed", "rubble", "wood", "metal", "green", "empty")}, on="any",
          colours=("yellow", "blue", "green", "orange", "grey"), forms=5, group=L, words="dumpster rubbish container bin"),
    Thing("pallet_stack", "Stack of pallets", _pallets, (1.2, .8), choices={"count": (8, 1, 4, 12, 15), "state": ("good", "broken")}, on="any", colours=("wood",), forms=6, words="euro wood"),
    Thing("weighbridge", "Weighbridge", _weighbridge, (18.0, 3.2), (9.0, 3.0), (24.0, 3.5), colours=("blue", "grey", "green"), words="truck scale", group=L),
    Thing("truck_wash", "Truck wash", _truck_wash, (14.0, 5.0, 4.8), (8.0, 4.4, 4.5), (22.0, 6.0, 5.2), colours=("blue", "green", "grey"), group=L, words="washing place"),
    Thing("barrier_arm", "Barrier", _barrier_arm, (4.5, .6), (3.0, .6), (8.0, .6), {"arm": ("down", "up")}, colours=("white", "yellow", "orange", "grey"), words="gate boom entrance"),
    Thing("height_gate", "Height gate", _height_gate, (4.5, .64, 4.2), (3.0, .64, 2.0), (9.0, .64, 5.0), colours=("yellow",), words="headroom goalpost portal"),
    Thing("shelter", "Shelter", _shelter, (3.0, 1.6, 2.3), (2.0, 1.4, 2.1), (9.0, 2.4, 2.6), {"kind": ("smoking", "bikes")}, at_wall="may", colours=("dark_grey", "green", "blue"), group=M, words="smoking bike shed roof cycle"),
    Thing("picnic_table", "Picnic table", _picnic, (1.8, 1.55), (1.4, 1.55), (2.4, 1.55), on="any", colours=("wood",), group=M, words="bench lunch"),
    Thing("loading_ramp", "Loading ramp", _loading_ramp, (11.0, 2.2, 1.4), (7.0, 1.9, 1.0), (14.0, 2.6, 1.7), colours=("yellow", "blue", "orange"), group=L, words="dock forklift truck yard"),
    Thing("jersey_barrier", "Road barrier blocks", _jersey, (2.0, .6), (1.0, .6), (4.0, .6), {"count": (1, 2, 4, 8), "kind": ("concrete", "plastic")}, on="any", colours=("concrete",), forms=3, words="new jersey separator"),
    Thing("cone", "Traffic cones", _cone, (.42, .42, .75), (.42, .42, .45), (.42, .42, 1.0), {"count": (1, 3, 5, 8), "laid": ("row", "stack")}, on="any", colours=("orange",), forms=4, words="pylon"),
    Thing("container", "20 ft container", _as_prop("CONTAINER"), (6.058, 2.438, 2.591), colours=("blue", "maroon", "green", "orange", "grey", "white"), group=L, words="box shipping"),
    Thing("safety_barrier", "Safety barrier", _as_prop("BARRIER"), (2.0, .6, 1.0), on="any", colours=("yellow", "red", "grey"), words="crowd fence railing"),
    Thing("gas_rack", "Rack with four gas bottles", _as_prop("GAS_RACK"), (1.1, .5, 1.5), at_wall="may", colours=("blue", "grey"), words="cylinder"),
)
