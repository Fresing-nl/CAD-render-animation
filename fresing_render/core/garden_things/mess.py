"""What nobody shows (task 1015c): building left-overs, an old washing machine, tyres, planks under a sheet, a broken chair, a skip, a boat or a caravan
under its cover, moss, leaves – and the bins by the door."""
from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, disc, oblong

BINS = {                                                             # body, lid by what goes in: usual colours, they differ by town
    "nl": {"rest": ("#4a4f52", "#3a3e42"), "paper": ("#4a4f52", "#24559b"), "green": ("#4a4f52", "#3f6a35"), "plastic": ("#4a4f52", "#d3631a")},
    "de": {"rest": ("#2b2d2f", "#1f2123"), "paper": ("#2f4f86", "#24559b"), "green": ("#5d402b", "#5d402b"), "plastic": ("#2b2d2f", "#dba813")},
    "be": {"rest": ("#5a5f61", "#4a4f52"), "paper": ("#5a5f61", "#dba813"), "green": ("#3f6a35", "#3f6a35"), "plastic": ("#5a5f61", "#24559b")},
    "it": {"rest": ("#535658", "#818487"), "paper": ("#535658", "#2465aa"), "green": ("#535658", "#754631"), "plastic": ("#535658", "#edbc20")},
    "uk": {"rest": ("#1f2123", "#1f2123"), "paper": ("#24559b", "#24559b"), "green": ("#5d402b", "#5d402b"), "plastic": ("#2f5a35", "#2f5a35")},
    "fr": {"rest": ("#4a4f52", "#2f5a35"), "paper": ("#4a4f52", "#24559b"), "green": ("#4a4f52", "#5d402b"), "plastic": ("#4a4f52", "#dba813")},
    "dk": {"rest": ("#2b2d2f", "#2b2d2f"), "paper": ("#2b2d2f", "#24559b"), "green": ("#2b2d2f", "#3f6a35"), "plastic": ("#2b2d2f", "#66417c")},
}


def _bin(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    body = "plastic" + BINS[a["country"]][a["waste"]][0]
    four = a["kind"] == "four"
    zb, hb = (.20, h - .16) if four else (.03, h - .07)

    def taper(P):
        f = (P[:, 2:3] + (hb - zb) / 2) / (hb - zb)
        q = 1 - (.12 if four else .19) * (1 - f)
        out = P.copy()
        out[:, 0:1] *= q
        out[:, 1:2] = (P[:, 1:2] - dep / 2) * (q if not four else (1 + q) / 2) + dep / 2
        return out
    bw, bd = w - .03, dep - (.10 if not four else .06)
    y0 = -.03 if not four else 0
    d.box(body, (bw, bd, hb - zb), (0, y0, (hb + zb) / 2), r=.022, taper=taper)
    d.box(body, (w, bd + .035, .05), (0, y0, hb - .03), r=.010)      # its rim
    lean = (.06 if four else .19) * (bd + dep) / 2
    slope = math.degrees(math.atan2(lean, hb - zb))

    def face(z):                                                     # where its front is at that height
        return y0 - bd / 2 + lean * (1 - (z - zb) / (hb - zb))
    for x in (-w * .22, w * .22) if not d.far else ():               # ribs in its face
        d.box(body, (.022, .014, hb * .58), (x, face(hb * .50), hb * .50), r=.004, rx=slope)
    if a["lid"] == "open":
        with d.at((0, y0 + bd / 2 + .02, hb), rx=-256):
            _lid(d, w, bd, four)
    else:
        with d.at((0, y0 + bd / 2 + .02, hb), rx=-13 if a["lid"] == "full" else 0):
            _lid(d, w, bd, four)
    if a["lid"] == "full":
        q = d.rnd
        for i in range(max(2, round(w / .28))):
            d.soft("canvas#23262a" if a["waste"] == "rest" else "felt#a98862", (.24, bd * .55, .16), (-w / 2 + .15 + i * (w - .3) / max(1, round(w / .28) - 1), y0 - .05, hb + .03), r=.05, puff=.02, rz=q.uniform(-20, 20))
    if four:
        for x in (-1, 1):
            for y in (-1, 1):
                p = (x * (w / 2 - .14), y * (dep / 2 - .16), .09)
                d.wheel(.09, p, "x", .045)
                d.box("steel", (.07, .09, .11), (p[0], p[1], .155), r=.005)
            d.stick("steel", (x * (w / 2 - .03), 0, h * .78), (x * (w / 2 + .035), 0, h * .78), .022)
        d.stick(body, (-w * .4, -dep / 2 - .025, hb - .12), (w * .4, -dep / 2 - .025, hb - .12), .013)
    else:
        y = dep / 2 - .10
        for x in (-1, 1):
            d.wheel(.10, (x * (w / 2 - .045), y, .10), "x", .045)
        d.stick("steel", (-w / 2 + .05, y, .10), (w / 2 - .05, y, .10), .009)
        d.stick(body, (-w * .40, dep / 2 - .025, hb - .03), (w * .40, dep / 2 - .025, hb - .03), .014)
        for x in (-w * .40, 0, w * .40):
            d.box(body, (.02, .06, .04), (x, dep / 2 - .05, hb - .03), r=.004)
        d.box("board#dddbd2", (.10, .002, .07), (0, face(hb * .74) - .001, hb * .74), rx=slope) if a.form == 1 and not d.far else None


def _lid(d: Draw, w, dep, four):
    """Hinged at its back edge, lying to the front (-y)."""
    ks = d.n(17, 9, 3)
    x = np.linspace(-1, 1, ks)
    y = np.linspace(0, 1, d.n(13, 7, 3))
    k = .17 if four else .045
    P = np.stack([np.stack([np.full(len(y), q * w / 2), -(dep + .045) * y, .012 + k * (1 - abs(q) ** 4) * np.sin(math.pi * np.clip(y * .9 + .07, 0, 1)) ** (.8 if four else .6)], 1) for q in x])
    d.grid("plastic", P[::-1], .006, angle=50)
    d.box("plastic", (w, .016, .032), (0, -(dep + .045), .004), r=.005)
    for q in (-1, 1):
        d.box("plastic", (.014, dep + .03, .028), (q * (w / 2 - .003), -(dep + .03) / 2, .004), r=.004)


def _heap(d: Draw, a):
    look = {"sand": "sand", "soil": "soil", "gravel": "gravel", "rubble": "stone#9a8a7c", "chips": "straw#8a6238"}[a["what"]]
    d.heap(look, a.w, a.d, a.h, steep=1.15, rough=.10 if a["what"] == "sand" else .20)
    q = a.rnd
    n = d.n(1400, 260, 30) if a["what"] in ("gravel", "rubble") else d.n(260, 60, 0)

    def on(k=1.0):
        s, t = q.random() ** .5 * k, q.uniform(0, 6.283)
        return (s * a.w * .46 * math.cos(t), s * a.d * .46 * math.sin(t), a.h * max(1 - s, 0) ** 1.15 + .004)
    if n:
        size = {"rubble": .15, "gravel": .035, "sand": .012, "soil": .035, "chips": .03}[a["what"]]
        if a["what"] == "rubble":
            d.bits("brick#96513b", [on() for _ in range(n // 6)], size, .7, 6), d.bits("stone#9a958c", [on() for _ in range(n // 6)], size * 1.2, .5, 6)
        else:
            d.bits(look if a["what"] != "sand" else "gravel", [on(1.06) for _ in range(n // 2)], size, .7, 5)
    if a["spade"] == "yes" and not d.far:
        with d.at((a.w * .12, 0, a.h * .55), rx=-9, ry=14):
            d.other("tool", (0, -.2, 0), kind="spade", pose="lean")


def _pallet(d: Draw, w=1.2, dep=.8):
    n = 5 if not d.far else 1
    for i in range(n):
        d.box("wood", (w, dep / n * .72 if n > 1 else dep, .022), (0, -dep / 2 + (i + .5) * dep / n, .133), tone=d.rnd.random())
    for x in (-1, 0, 1):
        d.box("wood", (.10, dep, .022), (x * (w / 2 - .05), 0, .111))
        d.box("wood", (.10, dep, .022), (x * (w / 2 - .05), 0, .011))
        for y in (-1, 0, 1):
            d.box("wood", (.10, .10, .078), (x * (w / 2 - .05), y * (dep / 2 - .05), .061))


def _stone_pallet(d: Draw, a):
    _pallet(d)
    q, z = a.rnd, .144
    s = a["what"]
    if s == "cobbles":                                               # broken stone, tipped on
        pts = [(q.uniform(-.5, .5) * (1 - k / 1.4), q.uniform(-.32, .32) * (1 - k / 1.4), z + .05 + .42 * k) for k in [q.random() for _ in range(d.n(420, 200, 24))]]
        d.box("stone#8d8a82", (.86, .52, .22), (0, 0, z + .11), r=0)
        d.bits("stone#8d8a82", pts, .17, .75, 6)
        return
    size, look = {"bricks": ((.21, .10, .065), "brick"), "pavers": ((.20, .20, .06), "concrete"), "slabs": ((.40, .40, .05), "slab"), "blocks": ((.44, .20, .20), "concrete#9d9b95")}[s]
    nx, ny = int(1.16 / size[0]), int(.80 / size[1])
    top = max(1, round(a.h / size[2]))
    if d.far:
        return d.stand(look, (nx * size[0], ny * size[1], top * size[2]), (0, 0, z))
    for k in range(top):
        for i in range(nx):
            for j in range(ny):
                in_ = 0 < i < nx - 1 and 0 < j < ny - 1 and k < top - 2
                if in_ or (k >= top - 2 and (i * 7 + j * 3 + a.form * 5) % 11 < 4 * (k - top + 3)):
                    continue
                if not d.close and k < top - 2 and s in ("bricks", "pavers"):
                    continue
                d.box(look, (size[0] - .003, size[1] - .003, size[2] - .002), ((i - (nx - 1) / 2) * size[0] + q.uniform(-.002, .002), (j - (ny - 1) / 2) * size[1], z + (k + .5) * size[2]), r=.003 if d.close else 0.0, tone=q.random())
    if not d.close and s in ("bricks", "pavers") and top > 2:
        for i in range(nx):                                          # Normal: a layer of it is one box, the joints are the look's
            d.stand(look, (size[0] - .003, ny * size[1] - .003, (top - 2) * size[2] - .002), ((i - (nx - 1) / 2) * size[0], 0, z), r=0.0)
    for x in (-.3, .3):
        h = top * size[2]
        d.stand("plastic#2f6fa8", (.016, .001, h * .75), (x, -ny * size[1] / 2 - .001, z))


def _rubble_bag(d: Draw, a):
    w, h = a.w, a.h
    big = w > .7
    k = d.n(41, 21, 7)
    t = np.linspace(0, 2 * math.pi, 2 * k + 1)
    q = d.rnd
    ph = q.uniform(0, 6)
    e = 5 if big else 2.6
    X, Y = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e), np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e)
    rows = []
    for f in np.linspace(0, 1, d.n(21, 11, 4)):
        s = .93 + .10 * math.sin(math.pi * min(f * 1.1, 1)) - .03 * f
        w1 = .012 * np.sin(7 * t + ph + 5 * f) + .008 * np.sin(13 * t - 4 * f)
        rows.append(np.stack([X * w / 2 * (s + w1), Y * w / 2 * (s + w1), h * .90 * f + .02 * f * np.sin(5 * t + ph)], 1))
    top = rows[-1]
    rows += [top * (1.03, 1.03, 1) + (0, 0, -.05), top * (1.02, 1.02, 1) + (0, 0, -.12)]             # its edge turned over
    P = np.stack(rows, 1)
    d.grid("canvas", P, angle=70)
    fill = h * .80
    look = {"rubble": "stone#9a8f84", "sand": "sand", "soil": "soil", "garden": "moss#5c6632"}[a["what"]]
    d.heap(look, w * .98, w * .98, h * .22, (0, 0, fill), rough=.3, steep=.6)
    if a["what"] == "rubble":
        r = a.rnd
        pts = [(r.uniform(-.38, .38) * w, r.uniform(-.38, .38) * w, fill + h * .15 + r.uniform(-.03, .05)) for _ in range(d.n(150, 70, 6))]
        d.bits("brick#96513b", pts[::2], .13, .7, 6), d.bits("stone#a5a199", pts[1::2], .14, .6, 6)
    elif a["what"] == "garden" and not d.far:
        r = a.rnd
        for i in range(d.n(40, 18)):
            p = (r.uniform(-.3, .3) * w, r.uniform(-.3, .3) * w, fill)
            d.stick("log#5d4a35", p, (p[0] + r.uniform(-.27, .27) * w, p[1] + r.uniform(-.27, .27) * w, fill + r.uniform(.1, .32) * h), .006, .003, n=4)
        d.leaves("leaf#5e7a34", [(r.uniform(-.4, .4) * w, r.uniform(-.4, .4) * w, fill + h * .12 + r.uniform(0, .16)) for _ in range(d.n(500, 220))], .07, .9)
    if big:
        for x in (-1, 1):
            for y in (-1, 1):
                c = np.array([x * w * .42, y * w * .42, h * .86])
                d.tube("canvas#2f5f9a", [c + (0, -y * .08, -.25), c + (0, -y * .04, .04), c + (x * .05, 0, .10), c + (0, y * .01, .02), c + (0, y * .02, -.25)], .012, spline=3, flat=.35)


def _washing_machine(d: Draw, a):
    w, dep, h = .60, .58, .85
    if a["pose"] == "lie":
        fr = d.at((0, -h / 2, dep / 2 + .012), rx=-90)
    else:
        fr = d.at((0, 0, .015), rx=1.2, ry=-1.5)
    with fr:
        d.stand("paint", (w, dep, h), r=.012)
        d.box("plastic#d5d4cd", (w - .01, .012, .11), (0, -dep / 2 - .004, h - .07), r=.004)
        d.box("plastic#c5c4bd", (.18, .008, .075), (-.18, -dep / 2 - .012, h - .07), r=.003)
        d.turned("plastic#8d8f90", [(0, 0), (.032, 0), (.028, .024), (0, .026)], (.07, -dep / 2 - .010, h - .07), rx=90, n=d.n(32, 16, 6))
        for i in range(4 if not d.far else 0):
            d.box("plastic#8d8f90", (.024, .008, .014), (.15 + i * .034, -dep / 2 - .012, h - .07), r=.002)
        n = d.n(56, 28, 9)
        c = (0, -dep / 2, .46)
        open_ = a["door"] == "open"
        d.turned("steel" if open_ else "rubber#55585a", [(.135, 0), (.175, 0), (.175, .012), (.165, .020), (.135, .008)], c, rx=90, n=n, closed=True)
        d.turned("felt#0e0f10", [(0, .001), (.137, .001), (.137, 0), (0, 0)], c, rx=90, n=n)
        with d.at((-.175, -dep / 2 - .012, .46), rz=-108 if open_ else 0):
            with d.at((.175, 0, 0), rx=90):
                d.turned("plastic#dcdbd5", [(.120, .004), (.170, .004), (.168, .028), (.128, .034), (.120, .020)], n=n, closed=True)
                d.turned("glass", [(0, -.035), (.08, -.03), (.121, .008), (.121, .014), (.08, -.022), (0, -.027)], n=n)
        d.box("plastic#c5c4bd", (.12, .006, .09), (.20, -dep / 2 - .002, .07), r=.003)
        for x in (-1, 1):
            for y in (-1, 1):
                d.stick("rubber", (x * .24, y * .23, -.02), (x * .24, y * .23, 0), .022)
        if a["pose"] != "lie":
            d.tube("plastic#a5a7a6", [(.18, dep / 2, .70), (.22, dep / 2 + .06, .60), (.30, dep / 2 + .02, .12), (.40, .10, .02), (.46, -.12, .02)], .013, spline=5)


def _tyre(d: Draw, r=.31, w=.20, rim=False):
    """Lying, its middle at the origin, its lower side at z = 0."""
    n = d.n(72, 30, 12)
    ri = r * .60
    if d.far:
        return d.turned("rubber", [(0, 0), (r, 0), (r, w), (ri, w), (0, w * .3)], n=9)
    prof = [(ri, .012), (ri + .03, .0), (r - .05, 0), (r - .012, .022), (r, .05), (r, w - .05), (r - .012, w - .022), (r - .05, w), (ri + .03, w), (ri, w - .012), (ri + .012, w - .03), (r - .03, w - .045), (r - .03, .045), (ri + .012, .03)]
    d.turned("rubber", prof, n=n, angle=40, closed=True)
    if not d.far:
        for i in range(n // 2 if d.close else 18):                    # its tread
            t = 2 * math.pi * i / (n // 2 if d.close else 18)
            for s in (-1, 1):
                d.box("rubber", (.012, .045, .055), ((r + .002) * math.cos(t), (r + .002) * math.sin(t), w / 2 + s * .035), rz=math.degrees(t), rx=s * 14, r=.002 if d.close else 0.0)
    if rim:
        d.turned("steel", [(0, w * .55), (ri * .5, w * .60), (ri * .9, w * .40), (ri + .004, w * .85), (ri + .004, .02), (ri * .88, w * .34), (ri * .5, w * .54), (0, w * .50)], n=n)


def _tyres(d: Draw, a):
    q = a.rnd
    n = {"stack": 4, "one": 1, "lean": 2}[a["pose"]]
    if a["pose"] == "lean":
        for i in range(n):
            with d.at((-.10 + .22 * i, a.d / 2 - .10 - .15 * i - .08, .31), rx=90 - 14, rz=0):
                with d.at((0, 0, 0)):
                    _tyre(d, rim=i == a.form)
        return
    for i in range(n):
        with d.at((q.uniform(-.03, .03) if i else 0, q.uniform(-.03, .03) if i else 0, .202 * i), rz=q.uniform(0, 90)):
            _tyre(d, rim=(i + a.form) % 3 == 0)
    if a["pose"] == "one" and a.form == 1:
        d.turned("soil", [(0, .15), (.19, .14)], n=20)


def _sheeted(d: Draw, look, X, Y, prof, sag=.0, folds=.02, seed=0.0):
    """A sheet over something: prof(x, u) = height at x and across u in -1 … 1, falling to the ground outside."""
    P = np.zeros((len(X), len(Y), 3))
    for i, x in enumerate(X):
        for j, u in enumerate(Y):
            P[i, j] = prof(x, u)
    f = folds * np.sin(P[..., 0] * 11 + P[..., 1] * 5 + seed) * np.sin(P[..., 0] * 5.3 - P[..., 1] * 13 + 1 + seed)
    P[..., 2] = np.maximum(P[..., 2] + (f - sag) * (P[..., 2] > .06), .006)
    d.grid(look, P[::-1], angle=65)


def _planks_sheet(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    q = a.rnd
    n = max(2, round(h / .05))
    b = max(3, round((dep - .16) / .15))
    for x in (-w * .32, w * .32):
        d.stand("wood#8f8a58", (.08, dep - .1, .08), (x, 0, 0))
    for k in range(n - 1 if not d.far else 1):
        for i in range(b if not d.far else 1):
            if d.far:
                d.stand("wood", (w - .1, dep - .16, h - .10), (0, 0, .08))
                break
            L = w - q.uniform(.02, .35)
            d.box("wood", (L, .14, .032), (q.uniform(-.5, .5) * (w - L), -(dep - .16) / 2 + (i + .5) * (dep - .16) / b, .08 + .016 + k * (h - .10) / (n - 1)), rz=q.uniform(-.6, .6), tone=q.random())
    x1 = w / 2 * .72

    def prof(x, u):
        t = abs(u)
        s = 1 if u > 0 else -1
        edge = .60
        hh = h + .012
        if t < edge:
            return x, s * t / edge * (dep / 2 - .04), hh
        g = (t - edge) / (1 - edge)
        return x, s * (dep / 2 - .04 + .06 * g ** .6 + .012 * math.sin(x * 9 + s)), hh - (hh - .10 - .05 * math.sin(x * 3.1 + s)) * g
    _sheeted(d, "canvas", np.linspace(-w * .40, x1, d.n(61, 27, 4)), np.linspace(-1, 1, d.n(41, 21, 5)), prof, folds=.008)
    for i, x in enumerate((-w * .25, w * .20)):                      # held down by bricks or a tyre
        d.stand("brick", (.21, .10, .065), (x, (.12 if i else -.10) * dep, h + .016), rz=30 * i)
    if not d.far:
        for x in (-w * .33, x1 - .12):
            d.tube("cloth#c8b98a", [(x, -dep / 2 - .05, .15), (x + .01, -dep / 2 - .02, h), (x, 0, h + .030), (x, dep / 2 + .02, h), (x, dep / 2 + .05, .15)], .004, spline=3, n=5)


def _broken_chair(d: Draw, a):
    if a.form == 0:                                                  # a plastic one on its back, a leg gone
        with d.laid(-98, (0, -.40, 0), rz=8):
            d.other("chair", style="stack", number=0, colour="light_grey")
        return
    q = "wood#8f8579"                                                # a kitchen chair fallen over, its seat through
    with d.laid(80, (0, .40, 0), rz=12):
        for x in (-.19, .19):
            d.stick(q, (x, -.19, 0 if x > 0 else .20), (x, -.18, .45), .016)
            d.stick(q, (x, .19, 0), (x * .95, .25, .92), .016)
            d.stick(q, (x, -.18, .18 if x > 0 else .30), (x, .19, .18), .010)
        for y in (-.18, .19):
            d.box(q, (.40, .022, .05), (0, y, .43))
        for x in (-.19, .19):
            d.box(q, (.022, .38, .05), (x, 0, .43))
        for z in (.62, .74, .87):
            d.box(q, (.37, .014, .05), (0, .215 + (z - .6) * .11, z), rx=-7, ry=0 if z < .8 else 9)
        if not d.far:
            r = a.rnd
            for i in range(11):
                x = -.16 + i * .032
                L = r.uniform(.06, .36)
                d.stick("straw#a88a50", (x, .18, .45), (x + r.uniform(-.01, .01), .18 - L, .45 - r.uniform(0, .05)), .004, n=4)
    d.stick(q, (.28, -.30, .017), (.10, -.52, .017), .016)


def _skip(d: Draw, a):
    """A skip: long along x, sloping ends, lifting lugs."""
    w, dep, h = a.w, a.d, a.h
    a0, a1 = w / 2 - h * .62, w / 2
    look = "paint"
    ends = [(-a0, .10), (a0, .10), (a1, h), (-a1, h)]
    for s in (-1, 1):
        d.plate(look, ends, .006, (0, s * dep / 2, 0), "front")
        d.box(look, (w, .05, .06), (0, s * dep / 2, h - .03), r=.006)
        n = max(2, round(w / .75))
        for i in range(n) if not d.far else ():
            x = -a0 + (i + .5) * 2 * a0 / n
            d.stand(look, (.06, .05, h - .14), (x, s * (dep / 2 + .025), .10), r=.006)
        for x in (-w * .28, w * .28):
            d.stick("steel", (x, s * dep / 2, h * .74), (x, s * (dep / 2 + .13), h * .74), .032)
            d.turned("steel", [(0, 0), (.05, 0), (.05, .012), (0, .012)], (x, s * (dep / 2 + .13), h * .74), rx=-90 * s, n=d.n(28, 16, 6))
            d.box(look, (.18, .012, .18), (x, s * (dep / 2 + .006), h * .74))
        with d.at((s * (a0 + a1) / 2, 0, (h + .10) / 2), ry=s * math.degrees(math.atan2(a1 - a0, h - .10))):
            d.box(look, (.006, dep, math.hypot(a1 - a0, h - .10)))
        d.box(look, (.05, dep + .05, .06), (s * a1, 0, h - .03), r=.006)
    d.box(look, (2 * a0, dep, .008), (0, 0, .10))
    for s in (-1, 1):
        d.box(look, (2 * a0, .10, .10), (0, s * dep * .3, .05))
    if not d.far:
        for s in (-1, 1):                                            # warning stripes on its corners
            for t in (-1, 1):
                for i in range(4):
                    d.box("paint#d9d6cc" if i % 2 else "paint#b8281e", (.055, .002, .24), (s * (a1 - .20 - .055 * i), t * (dep / 2 + .004), h - .20), ry=0)
    if a["load"] == "empty":
        d.heap("soil", 2 * a0 * .8, dep * .8, .07, (a0 * .2, 0, .10), rough=.4)
        return
    q = a.rnd
    z = h - .22
    d.box("soil#6d6357", (2 * a0 + (a1 - a0) * 1.3, dep - .04, .02), (0, 0, z - .04), r=0)
    d.heap("stone#8d8478", w * .88, dep * .98, .34, (0, 0, z - .06), rough=.35, steep=.55)

    def p(k=.42):
        x, y = q.uniform(-k, k) * w, q.uniform(-k, k) * dep
        return x, y, z + .27 * max(0, 1 - math.hypot(x / w * 2, y / dep * 2)) ** .55 + q.uniform(-.02, .06)
    if d.far:
        return
    d.bits("brick#96513b", [p() for _ in range(d.n(220, 70))], .15, .7, 6)
    d.bits("stone#aca79d", [p() for _ in range(d.n(220, 70))], .18, .5, 6)
    for i in range(9):
        x, y, c = p(.30)
        L = q.uniform(.7, 1.5)
        d.box(q.choice(("wood#a98a5c", "painted#dcd8cc", "wood#7d6a52")), (L, q.uniform(.05, .16), .03), (x, y, c + .07), rz=q.uniform(0, 180), ry=q.uniform(-16, 16), rx=q.uniform(-14, 14))
    d.box("painted#dcd8cc", (.72, 1.05, .035), (w * .22, 0, z + .28), ry=-22, rz=12, rx=6)
    d.soft("canvas#24272b", (.55, .45, .32), (-w * .20, -dep * .12, z + .28), r=.12, puff=.03, rz=20)
    d.tube("zinc", [(-w * .30, .3, z + .22), (-.1, .10, z + .42), (w * .16, -.32, z + .34)], .05, spline=3)


def _covered_boat(d: Draw, a):
    """An open boat on its trailer, a cover over it. Its bow to +x."""
    L, B = a.w, a.d
    keel, gun = .42, .42 + L * .15
    X = np.linspace(-L / 2 + .35, L / 2, d.n(61, 29, 6))

    def half(x):
        f = (x + L / 2 - .35) / (L - .35)
        return max(B / 2 * (1 - max(0, (f - .42) / .58) ** 2.4) * (.90 + .10 * min(1, f / .3)), .012)

    def low(x):
        f = (x + L / 2 - .35) / (L - .35)
        return keel + (gun - keel) * max(0, (f - .62) / .38) ** 2.2 * .85
    t = np.linspace(-1, 1, d.n(41, 21, 7))
    hull = np.array([[(x, half(x) * math.copysign(abs(u) ** .55, u) if u else 0.0, low(x) + (gun - low(x)) * abs(u) ** 2.3) for u in t] for x in X])
    d.grid("plastic#d9d7cf" if a.form != 1 else "wood#8c5a30", hull, angle=60)
    tr = np.array([(X[0], half(X[0]) * math.copysign(abs(u) ** .55, u) if u else 0.0, low(X[0]) + (gun - low(X[0])) * abs(u) ** 2.3) for u in t])
    d.grid("plastic#d9d7cf" if a.form != 1 else "wood#8c5a30", np.stack([tr, tr * (1, 1, 0) + (0, 0, gun)]), angle=60)
    top = .34

    def prof(x, u):
        b = half(min(x, L / 2)) + .02
        s = min(abs(u) / .72, 1.0)
        y = math.copysign(s * b, u) if u else 0.0
        f = (x + L / 2 - .35) / (L - .35)
        z = gun + top * (1 - s ** 1.5) * min(1, 6 * f) * (1 - .55 * f ** 3) + .012
        if abs(u) > .72:
            g = (abs(u) - .72) / .28
            y *= 1 + .02 * math.sin(x * 13)
            z = gun + .012 - (.20 + .025 * math.sin(x * 6)) * g
        return x, y, z - .035 * abs(math.sin(x * 2.6)) * s * (abs(u) < .72)
    first = prof
    x0 = X[0]

    def prof(x, u):                                                  # over the stern too
        if x >= x0:
            return first(x, u)
        _x, y, z = first(x0, u)
        return x0 - .012, y * 1.005, min(z, gun - .16 + .02 * math.sin(u * 9))
    _sheeted(d, "canvas", np.concatenate([[x0 - .02], X]), np.linspace(-1, 1, d.n(49, 25, 7)), prof, folds=.010, seed=a.form)
    if not d.far:
        for i in range(1, 6):                                        # ropes over it
            x = X[0] + (L - .35) * i / 6.4
            d.tube("cloth#d9d2bb", [(x, s * (half(x) * (1 - .08 * (k == 0)) + (.03 if k < 2 else 0)), z) for s, k, z in
                                    ((-1, 0, low(x) + .10), (-1, 1, gun - .15), (-1, 2, gun + .02))] + [(x, 0, prof(x, 0)[2] + .012)] + [(x, half(x), gun + .02), (x, half(x) + .03, gun - .15), (x, half(x) * .92, low(x) + .10)], .005, spline=2, n=5)
    # the trailer
    for s in (-1, 1):
        d.stick_square("zinc", (-L * .42, s * B * .26, .36), (L * .24, s * B * .26, .36), (.05, .07))
        d.stick_square("zinc", (L * .24, s * B * .26, .36), (L / 2 + .55, 0, .36), (.05, .07))
        d.wheel(.27, (-L * .12, s * (B / 2 + .06), .27), "y", .15, "rubber", "steel", .62)
        g = np.linspace(.15, math.pi - .15, 11)
        d.grid("plastic#1d1e20", np.stack([np.stack([-L * .12 + .33 * np.cos(g), np.full(11, s * (B / 2 + .06) + k * .10), .27 + .31 * np.sin(g)], 1) for k in (-1, 1)]), .004)
    for x in (-L * .38, -L * .12, L * .16):
        d.stick_square("zinc", (x, -B * .30 if x != -L * .12 else -B / 2, .32), (x, B * .30 if x != -L * .12 else B / 2, .32), (.05, .06))
        d.stick("rubber#1d1e20", (x, -.10, low(max(x, X[0])) - .04), (x, .10, low(max(x, X[0])) - .04), .04)
    d.stick("steel", (L / 2 + .25, .12, 0), (L / 2 + .25, .12, .62), .024)
    d.wheel(.09, (L / 2 + .25, .12, .09), "y", .05)
    d.stick("zinc", (L / 2 - .10, 0, .36), (L / 2 + .02, 0, gun + .02), .03)
    d.turned("steel", [(0, -.05), (.035, -.05), (.04, 0), (.03, .04), (0, .05)], (L / 2 + .55, 0, .38), n=16)


def _covered_caravan(d: Draw, a):
    """A caravan on its wheels, a cover over it or without. Its nose to +x."""
    L, B, H = a.w, a.d, a.h
    z0 = .42
    cover = a["cover"] == "yes"
    o = [(-L / 2, z0), (L / 2 - .12, z0), (L / 2, z0 + .25), (L / 2 - .02, z0 + .85), (L / 2 - .42, H - .10), (L / 2 - .62, H), (-L / 2 + .30, H), (-L / 2 + .08, H - .12), (-L / 2, H - .5)]
    if cover:
        zz = np.linspace(0, 1, d.n(41, 21, 6))
        t = np.linspace(0, 1, d.n(121, 61, 13))
        ph = a.form * 1.7
        # round the van: a rounded box's outline, falling in soft folds to just above the ground
        q = 2 * math.pi * t
        e = 9
        X, Y = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** (2 / e), np.sign(np.sin(q)) * np.abs(np.sin(q)) ** (2 / e)
        rows = []
        for f in zz:
            z = H - (H - .28) * f
            nose = np.where(X > 0, .60 * max(0, 1 - f * 2.0) ** 1.5, .10 * max(0, 1 - f * 5))
            w1 = .022 * f * np.sin(q * 17 + ph + 2 * f) + .015 * f * np.sin(q * 31 + ph) + .012 * np.sin(6 * f + q * 5)
            r = 1 + w1
            top = 0 if f else 1
            rows.append(np.stack([X * (L / 2 + .03) * r - np.sign(X) * np.abs(X) * nose, Y * (B / 2 + .03) * r * (1 - .03 * top), np.full(len(q), z) + .02 * f * np.sin(q * 9)], 1))
        crown = [np.stack([rows[0][:, 0] * k, rows[0][:, 1] * k, rows[0][:, 2] + .05 * (1 - k * k) + .012 * np.sin(rows[0][:, 0] * 6 * k + ph) * k], 1) for k in np.linspace(0, .97, d.n(13, 7, 3))]
        d.grid("canvas", np.stack(crown + rows, 1)[::-1], angle=65)
        if not d.far:
            for x in (-L * .27, L * .10):
                d.tube("cloth#3a3d40", [(x, -B / 2 - .055, .35), (x, -B / 2 - .055, H * .6), (x, -B / 2 - .03, H - .02), (x, 0, H + .075), (x, B / 2 + .03, H - .02), (x, B / 2 + .055, H * .6), (x, B / 2 + .055, .35)], .012, flat=.25, spline=2)
    else:
        for s in (-1, 1):
            d.plate("paint", o, .03, (0, s * (B / 2 - .015), 0), "front", bevel=.012)
        P = np.array(o + [o[0]])
        d.grid("paint", np.stack([np.stack([P[:, 0], np.full(len(P), y), P[:, 1]], 1) for y in (-B / 2 + .01, B / 2 - .01)]), angle=35)
        for s in (-1, 1):
            d.box("paint#8d2f26" if a.form == 0 else "paint#3a5f86", (L - .10, .004, .12), (0, s * (B / 2 + .001), z0 + .55))
            for x, w in ((-L * .28, .9), (L * .18, .75)):
                if s < 0 and x < 0 and L > 3.8:
                    w = .7
                d.box("glass#20262b", (w, .012, .50), (x, s * (B / 2 + .003), z0 + 1.05), r=.04)
                d.box("rubber", (w + .04, .006, .54), (x, s * (B / 2 + .001), z0 + 1.05), r=.003)
        d.box("paint#d5d3ca", (.56, .010, 1.62), (-L * .02, -B / 2 - .004, z0 + .90), r=.004)
        d.box("plastic#4b4e50", (.05, .03, .10), (.18, -B / 2 - .015, z0 + .85), r=.008)
        d.box("glass#20262b", (.012, B - .5, .48), (L / 2 - .19, 0, H - .62), ry=-28)
    for s in (-1, 1):
        d.wheel(.29, (-L * .04, s * (B / 2 - .12), .29), "y", .17, "rubber", "steel", .62)
        d.stick_square("zinc", (L / 2 - .3, s * B * .24, .38), (L / 2 + .95, 0, .40), (.05, .09))
        d.stick("steel", (-L / 2 + .25, s * (B / 2 - .25), .40), (-L / 2 + .05, s * (B / 2 - .20), .012), .018)
    d.stick("steel", (L / 2 + .55, .0, .0), (L / 2 + .55, 0, .70), .025)
    d.wheel(.10, (L / 2 + .55, 0, .10), "y", .06)
    d.turned("steel", [(0, -.05), (.035, -.05), (.04, 0), (.03, .04), (0, .05)], (L / 2 + .98, 0, .42), n=16)
    d.soft("plastic#d9d7cf", (.42, B * .45, .34), (L / 2 + .24, 0, .60), r=.05)
    d.box("felt#2a2b2c", (L - .3, B - .14, .04), (0, 0, z0))


def _moss(d: Draw, a):
    """Patches of moss on paving or a wall's foot: flat cushions."""
    q = a.rnd
    w, dep = a.w, a.d
    if d.far and a["where"] == "patch":
        return d.heap("moss", w * 1.08, dep * 1.08, .010)
    n = d.n(1500, 300, 36)
    strip = a["where"] == "joints"
    for _ in range(n):
        if strip:                                                    # it grows in the joints of 0.3 m slabs
            along = q.random() < .5
            x, y = (q.uniform(-.5, .5) * w, round(q.uniform(-.5, .5) * dep / .30) * .30) if along else (round(q.uniform(-.5, .5) * w / .30) * .30, q.uniform(-.5, .5) * dep)
            rx, ry = (q.uniform(.02, .07), .007) if along else (.007, q.uniform(.02, .07))
        else:
            r = q.random() ** .8
            t = q.uniform(0, 6.283)
            x, y = r * w / 2 * math.cos(t), r * dep / 2 * math.sin(t)
            rx = ry = q.uniform(.008, .030) * (1.3 - .7 * r) * (1 if not d.far else 5)
            c = 1 if d.far else .5 + .5 * math.sin(x * 19 + a.form) * math.sin(y * 23 + 2 * a.form)
            if q.random() > .25 + c:
                continue
        h = min(rx, ry) * q.uniform(.22, .45) + .002
        k = d.n(14, 8, 5)
        g = np.linspace(0, 2 * math.pi, k, endpoint=False)
        wob = 1 + .18 * np.sin(3 * g + q.uniform(0, 6))
        o = np.stack([x + rx * wob * np.cos(g), y + ry * wob * np.sin(g), np.full(k, .0005)], 1)
        m = np.stack([x + .7 * rx * wob * np.cos(g), y + .7 * ry * wob * np.sin(g), np.full(k, h * .8)], 1)
        V = np.concatenate([[(x, y, h)], m, o])
        N = np.concatenate([[(0, 0, 1.0)], np.stack([.5 * np.cos(g), .5 * np.sin(g), np.full(k, .87)], 1), np.stack([.9 * np.cos(g), .9 * np.sin(g), np.full(k, .43)], 1)])
        i, j = np.arange(k), (np.arange(k) + 1) % k
        T = np.concatenate([np.stack([0 * i, 1 + i, 1 + j], 1), np.stack([1 + i, 1 + k + i, 1 + k + j], 1), np.stack([1 + i, 1 + k + j, 1 + j], 1)])
        d.put("moss", V, N, T)


def _leaves(d: Draw, a):
    q = a.rnd
    heap = a["how"] == "heap"
    w, dep = a.w, a.d
    n = d.n(3000, 900, 40) if heap else d.n(1200, 420, 30)
    h = a.h if heap else 0
    if heap:
        d.heap("moss#5a4526", w * .92, dep * .92, h * .92, rough=.25, steep=.75)
    looks = ("leaf#8a6426", "leaf#94702f", "leaf#6d4520", "leaf#7f7a33")
    pts = [[] for _ in looks]
    for i in range(n):
        s, t = q.random() ** (.62 if not heap else .55), q.uniform(0, 6.283)
        if a["how"] == "corner":                                     # blown against the wall at the back
            x, y = q.uniform(-.5, .5) * w, dep / 2 - dep * q.random() ** 1.8 * .98
            z = .012 + .10 * max(0, 1 - (dep / 2 - y) / (dep * .5)) * q.random()
        else:
            x, y = s * w / 2 * math.cos(t), s * dep / 2 * math.sin(t)
            z = (h * max(0, 1 - s) ** .75 if heap else 0) + q.uniform(.004, .02 if not heap else .035)
        pts[(i + a.form) % 7 % 4].append((x, y, z))
    for lk, p in zip(looks, pts):
        d.leaves(lk, p, .075 if not d.far else .28, .8)


THINGS = (
    Thing("wheelie_bin", "Wheelie bin", _bin, (.58, .73, 1.07), choices={"kind": ("big", "small", "four"), "waste": ("rest", "paper", "green", "plastic"), "country": tuple(BINS), "lid": ("shut", "full", "open")}, forms=2, on="hard", at_wall="may",
          fits=lambda a: {**a, "size": {"big": (.58, .73, 1.07), "small": (.48, .55, 1.07), "four": (1.37, 1.0, 1.33)}[a["kind"]]}, colours=lambda a: (BINS[a["country"]][a["waste"]][1],),
          outline=lambda a: oblong(a.w + (.08 if a["kind"] == "four" else 0), a.d + .10, 0, 0) if a["lid"] != "open" else oblong(a.w + .08, a.d + .45, 0, .16),
          tall=lambda a: a.h + ({"shut": 0, "full": .16, "open": .05}[a["lid"]] if a["kind"] != "four" else {"shut": 0, "full": .18, "open": .06}[a["lid"]])),
    Thing("heap", "Heap of sand or stones", _heap, (2.0, 1.8, .8), least=(.6, .6, .25), most=(4.0, 4.0, 1.6), step=.2, choices={"what": ("sand", "soil", "gravel", "rubble", "chips"), "spade": ("no", "yes")}, forms=3, group="large",
          colours=("sand",), outline=lambda a: [(p[0], p[1] * a.d / a.w) for p in disc(a.w / 2 * 1.10)], tall=lambda a: round(a.h * 1.06 + .02, 2) + (max(.98 - .45 * a.h, .1) if a["spade"] == "yes" else 0)),
    Thing("stone_pallet", "Stones on a pallet", _stone_pallet, (1.2, .8, .5), least=(1.2, .8, .2), most=(1.2, .8, 1.0), choices={"what": ("pavers", "bricks", "slabs", "blocks", "cobbles")}, forms=3, group="large", on="any",
          colours=lambda a: ("grey", "anthracite", "brick") if a["what"] == "pavers" else ("silver_wood",), tall=lambda a: round(.144 + a.h, 2) if a["what"] != "cobbles" else .70),
    Thing("rubble_bag", "Bag of rubble", _rubble_bag, (.9, .9, .9), least=(.4, .4, .45), most=(.95, .95, 1.0), choices={"what": ("rubble", "sand", "soil", "garden")}, forms=2, group="large", colours=("white", "light_grey", "dark_green"),
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][0], a["size"][2])}, outline=lambda a: oblong(a.w * 1.08, a.w * 1.08), tall=lambda a: round(a.h * 1.04 + (.16 if a["what"] == "garden" else .03), 2)),
    Thing("washing_machine", "Old washing machine", _washing_machine, (.60, .60, .87), choices={"door": ("shut", "open"), "pose": ("stand", "lie")}, colours=("white", "cream"), at_wall=lambda a: "may" if a["pose"] == "stand" else "free",
          outline=lambda a: oblong(.95, .80, .10, 0) if a["door"] == "shut" and a["pose"] == "stand" else oblong(1.0, 1.05, .08, -.12) if a["pose"] == "stand" else oblong(.62, .92), tall=lambda a: .89 if a["pose"] == "stand" else .64 if a["door"] == "shut" else .94),
    Thing("tyres", "Old tyres", _tyres, (.68, .68, .8), choices={"pose": ("stack", "one", "lean")}, forms=2, colours=("black",), at_wall=lambda a: "lean" if a["pose"] == "lean" else "may",
          fits=lambda a: {**a, "size": {"stack": (.68, .68, .81), "one": (.64, .64, .20), "lean": (.86, .55, .64)}[a["pose"]]}, outline=lambda a: oblong(a.w, a.d) if a["pose"] == "lean" else disc(a.w / 2)),
    Thing("planks_sheet", "Planks under a sheet", _planks_sheet, (3.0, .9, .45), least=(1.8, .6, .25), most=(5.0, 1.4, .9), step=.2, group="large", colours=("blue", "green", "taupe", "dark_green"), at_wall="may", outline=lambda a: oblong(a.w, a.d + .14), tall=lambda a: a.h + .08),
    Thing("broken_chair", "Broken chair", _broken_chair, (.85, 1.0, .65), forms=2, colours=("light_grey",), tall=lambda a: .66 if a.form == 0 else .43),
    Thing("skip", "Skip", _skip, (3.4, 1.7, 1.2), least=(2.4, 1.4, .9), most=(4.2, 1.9, 1.6), step=.2, choices={"load": ("full", "empty")}, forms=2, group="large", on="hard", colours=("yellow", "green", "blue", "orange", "grey"),
          outline=lambda a: oblong(a.w + .05, a.d + .30), tall=lambda a: a.h if a["load"] == "empty" else round(a.h + .30, 2)),
    Thing("covered_boat", "Boat under a cover", _covered_boat, (4.4, 1.7, 1.4), least=(3.4, 1.4, 1.4), most=(6.0, 2.2, 1.4), step=.2, forms=3, group="large", on="any", colours=("blue", "green", "grey", "navy", "taupe"),
          fits=lambda a: {**a, "size": (a["size"][0], a["size"][1], round(.42 + a["size"][0] * .15 + .36, 2))}, outline=lambda a: oblong(a.w + .62, a.d + .34, .31)),
    Thing("covered_caravan", "Caravan, covered or not", _covered_caravan, (5.0, 2.2, 2.55), least=(3.6, 2.0, 2.3), most=(6.6, 2.4, 2.65), step=.2, choices={"cover": ("yes", "no")}, forms=2, group="large", on="hard",
          colours=lambda a: ("grey", "light_grey", "green", "taupe") if a["cover"] == "yes" else ("white", "cream"), outline=lambda a: oblong(a.w + 1.10, a.d + .16, .49), tall=lambda a: a.h + (.08 if a["cover"] == "yes" else 0)),
    Thing("moss", "Moss", _moss, (.8, .8, .02), least=(.3, .2, .02), most=(1.6, 1.6, .02), choices={"where": ("patch", "joints")}, forms=6, group="middle", colours=("#3f5424", "#4a5c2a", "#33481f"), on="hard", at_wall="may"),
    Thing("leaves", "Fallen leaves", _leaves, (1.4, 1.2, .35), least=(.8, .6, .2), most=(3.0, 3.0, .8), step=.2, choices={"how": ("loose", "heap", "corner")}, forms=5, group="middle", colours=("brown",),
          at_wall=lambda a: "back" if a["how"] == "corner" else "free", tall=lambda a: a.h + .08 if a["how"] == "heap" else .12, outline=lambda a: oblong(a.w, a.d) if a["how"] == "corner" else [(p[0], p[1] * a.d / a.w) for p in disc(a.w / 2)]),
)
