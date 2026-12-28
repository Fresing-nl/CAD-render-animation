"""A platform on air cushions (task 0889b): 20 to 400 tonnes. A flat steel body 432 mm high on rubber cushions that blow up and let air out below: it
floats on a film of air over a smooth floor, two small wheels in its middle drive it. Air comes through a hose. Sizes: ``tasks/0889/REF-heavy.md`` part 2.
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, SAID, Carrier, machine, one, shape
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, badge, bar, bolts, girder, rbox, rect, revolve, slab, tube
from ._table import _rim

HIGH = .432
# tonnes: width, length, cushions along (two across), across one
ROWS = ((20, 1.8, 4.3, 2, .76), (40, 1.8, 4.3, 3, .76), (100, 2.5, 5.2, 3, 1.05), (150, 2.5, 6.8, 4, 1.05), (200, 2.5, 6.8, 4, 1.12), (300, 2.5, 7.0, 5, 1.12), (350, 2.5, 8.2, 6, 1.12), (400, 2.5, 8.2, 6, 1.12))
STEPS = tuple((str(r[0]), f"{r[0]} t: {r[1]:g} x {r[2]:g} m", 4 if r[0] == 100 else 2 if r[0] in (40, 200) else 1) for r in ROWS)


def body(v, d):
    """The flat box with its hatches, air pipes and valves at the end, wells for the cushions. Its zero: its top, the front end."""
    b = Bench(v)
    L, w, e = d.long, d.wide / 2, d.edge
    smooth = d.look == "smooth"
    c = .008 if v.close else 0
    r = .20 if smooth else .0
    b.boxes = [((L, 2 * w, e), (-L / 2, 0, -e / 2))]
    if not v.near:
        b.block("HULL", BED, (L, 2 * w, e), (-L / 2, 0, -e / 2), 0, 0)
        return b.done()
    P, N = _rim(L, 2 * w, max(r, .012), v.pick(7, 3, 2))
    ring = [(x, y) for x, y, _z in P]
    b.add(slab("DECK", BED, ring, TOP, -.02, 0, .006 if v.close else 0), slab("BOTTOM", GREY, [(x * (1 - .06 / L) - .03, y * (1 - .03 / w)) for x, y in ring], TOP, -e + .003, -e + .02))
    if smooth:
        b.add(bar("HULL", BED, P, [(-.02, -e + .10), (.002, -e + .10), (.002, -.012), (-.02, -.012)], up=N, closed=True, angle=32), bar("HULL EDGE", "rubber", P, [(-.05, -e), (-.012, -e), (.016, -e + .02), (.016, -e + .085), (-.012, -e + .10), (-.05, -e + .10)], up=N, closed=True, angle=32))
    else:
        b.add(bar("HULL", BED, P, [(-.09, -e + .01), (-.07, -e + .01), (-.07, -.012), (-.09, -.012)], up=N, closed=True, angle=32))
        for z in (-.02, -e + .02):
            b.add(bar("HULL FLANGE", BED, P, [(-.08, z - .012), (.002, z - .012), (.002, z + .010), (-.08, z + .010)], up=N, closed=True, angle=32))
        m = max(4, round(L / .60))
        for k in range(m + 1):
            for s in (1, -1):
                b.block("HULL RIB", BED, (.014, .066, e - .06), (-.02 - (L - .04) * k / m, s * (w - .04), -e / 2), 0, 0)
    # hatches over the cushions, a dark coat, rings to lift it by
    for x in d.at:
        for s in (1, -1):
            b.add(slab("HATCH", GREY, rect(-x - .24, s * w * .5 - .24, -x + .24, s * w * .5 + .24, .06, v.pick(4, 1, 1)), TOP, 0, .005, .002 if v.close else 0))
            if v.close:
                b.add(bolts("HATCH BOLTS", [(-x + p, s * w * .5 + q, .005) for p in (-.2, 0, .2) for q in (-.2, .2)], "z", .008, .005))
                b.add(tube("HATCH RING", "chrome", [(-x + .05 * math.cos(a), s * w * .5 + .05 * math.sin(a), .010) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .006, 6, closed=True))
    for s in (1, -1):
        for x in (-.32, -L + .32):
            b.add(tube("LIFTING RING", "yellow_hose", [(x + .07 * math.cos(a), s * (w - .20) + .07 * math.sin(a), .014) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .014, 7, closed=True))
        z = -e * .44
        lettering(b, d.text, (-L / 2 + .55, s * (w + (.001 if smooth else -.069)), z), (0, s, 0), .15)
        badge(b, (-L / 2 - .45, s * (w + (.002 if smooth else -.067)), z), (0, s, 0), .15)
        for x in (-L * .24, -L * .76):                               # where the outriggers for a second one bolt on
            b.add(slab("COUPLING PLATE", GREY, rect(x - .16, -e * .82, x + .16, -e * .20, .02, 2), SIDE, s * (w - (.0 if smooth else .068)), s * (w + (.012 if smooth else -.05)), 0))
            if v.close:
                b.add(bolts("COUPLING BOLTS", [(x + p, s * (w + (.012 if smooth else -.05)), q) for p in (-.11, .11) for q in (-e * .72, -e * .30)], "y" if s > 0 else "-y", .013, .012))
    # both ends: stripes, a rubber edge, lamps; at the rear the valves and gauges
    for x, s in ((0, 1), (-L, -1)):
        x += s * (0.001 if smooth else -.069)
        n = 8
        a = w - max(r, .06) - .04
        for k in range(n):
            if s > 0 or k in (0, 1, n - 2, n - 1):
                y0 = -a + 2 * a * k / n
                b.add(slab("STRIPES", "yellow_hose" if k % 2 else "black", [(y0, -e * .70), (y0 + 2 * a / n, -e * .70), (y0 + 2 * a / n, -e * .46), (y0, -e * .46)], FRONT, x, x + s * .003))
        for y in (1, -1):
            b.lamp("HEAD LAMP" if s > 0 else "TAIL LAMP", f"{'work_f' if s > 0 else 'tail_r'}{'l' if y > 0 else 'r'}", "work" if s > 0 else "tail", (.03, .14, .06), (x + s * .014, y * (a - .10), -e * .24), (s, 0, 0), .010, "white_lamp" if s > 0 else "lens_red")
    xr = -L + (0 if smooth else .069)
    b.add(slab("VALVE PANEL", "alu", rect(-.42, -e * .86, .42, -e * .14, .02, 2), FRONT, xr - .012, xr, 0))
    m = v.pick(22, 10, 6)
    for k in range(4):
        y = -.30 + .20 * k
        b.add(revolve("GAUGE", "black", [(0, .03), (.045, .03), (.05, 0), (0, 0)], m, "x").moved(np.diag([-1., 1, 1]), (xr - .012, y, -e * .30)), revolve("GAUGE GLASS", "white_lamp", [(0, .032), (.038, .032), (.038, .029), (0, .029)], m, "x").moved(np.diag([-1., 1, 1]), (xr - .012, y, -e * .30)))
        b.add(revolve("VALVE WHEEL", "red_hose", [(.022, .06), (.036, .06), (.036, .045), (.022, .045)], m, "x", closed=True).moved(np.diag([-1., 1, 1]), (xr - .012, y, -e * .62)), tube("VALVE STEM", STEEL, [(xr, y, -e * .62), (xr - .068, y, -e * .62)], .010, 7), rbox("VALVE SPOKE", "red_hose", (.010, .06, .008), (xr - .064, y, -e * .62), 0, 0))
    b.lamp("BEACON", "beacon_l", "beacon", (.09, .09, .11), (-.14 - r * .3, w - .16 - r * .3, .055), (1, 0, 0), .04, "lens_amber")
    return b.done()


def cushion(v, d):
    """One air cushion: a round plate, a rubber ring blown up under it, a flat pad in the middle. Its zero: on the floor under its middle."""
    b = Bench(v)
    R, h = d.across / 2, d.high
    n = v.pick(56, 24, 10)
    b.add(revolve("CUSHION PLATE", "alu", [(0, h), (R * .96, h), (R * .96, h - .025), (0, h - .025)], n, "z"))
    if v.near:
        a = np.linspace(100, -190, v.pick(13, 7, 4))
        k = (h - .025) / 2
        b.add(revolve("CUSHION RING", "bearing", [(R - k * .9 + k * math.cos(math.radians(q)), .001 + k + k * math.sin(math.radians(q))) for q in a], n, "z", 60), revolve("CUSHION PAD", "castiron", [(0, .035), (R * .5, .035), (R * .5, h - .02), (0, h - .02)], n, "z"))
    else:
        b.add(revolve("CUSHION RING", "bearing", [(0, .002), (R, .002), (R, h - .02), (0, h - .02)], n, "z"))
    return b.done()


def hose(v, d):
    """The air hose: from the platform's rear, on a reel when it is a large one, to the floor and away. Its zero: the rear end on the floor, x points ahead."""
    b = Bench(v)
    n = v.pick(12, 7, 4)
    if d.reel:
        R, W, z = .62, .52, .88
        for s in (1, -1):
            if v.near:
                b.add(revolve("HOSE REEL", BED, [(R - .03, .014), (R, .014), (R, -.014), (R - .03, -.014)], v.pick(48, 22, 10), closed=True).moved(t=(-.80, s * W / 2, z)))
                for k in range(6):
                    a = math.pi * k / 3
                    b.add(tube("HOSE REEL SPOKE", BED, [(-.80 + .10 * math.cos(a), s * W / 2, z + .10 * math.sin(a)), (-.80 + (R - .02) * math.cos(a), s * W / 2, z + (R - .02) * math.sin(a))], .014, n))
            b.add(slab("REEL FRAME", GREY, [(-.98, .16), (-.62, .16), (-.74, z + .10), (-.86, z + .10)], SIDE, s * (W / 2 + .05), s * (W / 2 + .075), .004 if v.close else 0))
        m = v.pick(8, 5, 1)
        p = [(.20, W / 2 - .02)]
        for k in range(m):
            y1, y0 = (W / 2 - .02) - (W - .04) * k / m, (W / 2 - .02) - (W - .04) * (k + 1) / m
            p += [(.44, y1 - .002), (.47, (y0 + y1) / 2 + .012), (.47, (y0 + y1) / 2 - .012), (.44, y0 + .002)]
        p.append((.20, -W / 2 + .02))
        b.add(revolve("AIR HOSE", "yellow_hose", p, v.pick(48, 22, 10), angle=60, closed=True).moved(t=(-.80, 0, z)))
        for s in (1, -1):
            girder(b, "REEL FRAME", (.02, s * (W / 2 + .06), .20), (-1.02, s * (W / 2 + .06), .20), (.06, .10), mat=GREY, far=False, lip=.01)
        b.boxes = [((1.2, .7, 1.3), (-.80, 0, .8))]
        start = [(-.80 - .46, -.06, z - .10), (-1.30, -.10, .40), (-1.45, -.16, .07)]
    else:
        b.add(tube("HOSE COUPLING", STEEL, [(.02, -.62, .20), (-.12, -.62, .20)], .055, v.pick(16, 8, 5)))
        start = [(-.10, -.62, .20), (-.40, -.62, .17), (-.66, -.66, .06)]
    x, y, _z = start[-1]
    path = [*start, *((x - .55 * k, y - .85 * math.sin(k * .55) - .03 * k * k, .042) for k in range(1, 9))]
    b.add(tube("AIR HOSE", "yellow_hose", path, .040, v.pick(14, 8, 5), spline=v.pick(5, 3, 1)))
    if not d.reel:
        b.boxes = [((.1, .1, .1), (-.05, -.62, .20))]
    return b.done()


def drive(v, d):
    """What holds the two wheels: a housing with a motor under the body's middle. Its zero: on the floor under it."""
    b = Bench(v)
    b.block("DRIVE HOUSING", GREY, (.46, .34, .16), (0, 0, d.high - .08), .01 if v.close else 0, 1)
    if v.near:
        for s in (1, -1):
            b.block("DRIVE ARM", GREY, (.08, .036, d.high - .08), (0, s * .148, (d.high + .06) / 2 - .003), 0, 0)
        b.add(tube("DRIVE AXLE", STEEL, [(0, -.24, d.r), (0, .24, d.r)], .025, 10))
    return b.done()


for _i, _l, _m in (("air_body", "Body", body), ("air_cushion", "Air cushion", cushion), ("air_hose", "Hose", hose), ("air_drive", "Drive", drive)):
    shape(_i, _l, _m)


class Layout(Carrier):
    def work(self, got):
        T, W, L, n, across = next(r for r in ROWS if str(r[0]) == got["tonnes"])
        self.tonnes, self.own, self.height = T, round(1.0 + .55 * W * L + T * .006, 1), HIGH
        low = .115                                                  # cushions blown up: so high its underside
        e = round(HIGH - low, 3)
        x0 = L / 2
        at = [round(L * (k + .5) / n, 3) for k in range(n)]
        self.put("air_body", "table", (x0, 0, HIGH), long=L, wide=W, edge=e, look=got["look"], text=f"{T}t", at=tuple(at))
        for x in at:
            for s in (1, -1):
                self.put("air_cushion", "small", (x0 - x, s * W / 4, 0), across=min(across, round(L / n - .06, 3)), high=low)
        gap = (at[n // 2 - 1] + at[n // 2]) / 2 if n % 2 == 0 else at[n // 2]
        r = .10
        self.put("air_drive", "small", (x0 - gap, 0, 0), r=r, high=low + .03)
        for s, node in ((1, "wheel_l"), (-1, "wheel_r")):
            self.wheel(node, x0 - gap, s * .045, r, .055)
        x1 = x0 - L
        if got["hose"] == "yes":
            self.put("air_hose", "small", (x1 + (0 if got["look"] == "smooth" else .069), 0, 0), reel=T >= 150)
        self.takes(x1 - (1.4 if T >= 150 and got["hose"] == "yes" else .1), x0, W / 2, 1.5 if T >= 150 and got["hose"] == "yes" else HIGH + .12)
        self.top, self.load_at = HIGH + .006, (0.0, 0.0, round(HIGH + .006, 4))
        if got["load"] == "transformer":
            a, c, h = round(min(L * .92, 2.8 + T * .012), 2), round(W * 1.06, 2), round(2.4 + T * .005, 2)
            self.put("load_transformer", "load", self.load_at, long=a, wide=c, high=h)
        elif got["load"] == "press":
            a, c, h = round(min(L * .84, 2.4 + T * .010), 2), round(W * .92, 2), round(2.3 + T * .003, 2)
            self.put("load_press", "load", self.load_at, long=a, wide=c, high=h)
        if got["load"] != "none":
            self.takes(-a / 2, a / 2, c / 2, HIGH + h * 1.02 + .2)

    def per_pair(self, load):
        n = sum(p.module.id == "air_cushion" for p in self.pieces_)
        got = (self.own + load) / n
        return round(got, 1), f"About {got:.0f} t on each of its {n} air cushions. {SAID}"


_F = (one("tonnes", "Carries", "Size", *STEPS), LOOKS, one("hose", "Air hose", "Look", ("yes", "On the floor behind it", 4), ("no", "None", 1)),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("transformer", "A transformer", 3), ("press", "A press", 2)))


def fields(sp):
    return _F


KIND, DESIGN_, FRAME = machine("air_platform", "Platform on air cushions", "Floats on a film of air over a smooth floor, a hose brings the air: 20 to 400 t", Layout, fields, lambda lay: f"Platform on air cushions, {lay.tonnes:g} t",
                               "RAL 5012", order=("look", "hose", "load", "tonnes"), lead=("tonnes", "load"))
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
