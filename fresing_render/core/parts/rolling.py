"""Wheels and gears (task 0859a). ``Wheel``: a wheel with a tyre, solid or as on a truck. ``GearPair``: two spur gears that
mesh, the second turned by the first.

**Sources** (read 23 Dec 2026): tyre sizes "315/80 R22.5" = width mm / height in % of it, rim in inches – Wikipedia, "Tire
code". Gears, khkgears.net "Involute Gear Profile": the tooth's proportions (head 1 x module, foot 1.25, fillet 0.38, 20°),
fewer than 17 teeth need a shift x = 1 − z / 17.1 or the foot is cut away; "Calculation of Gear Dimensions", table 4.3: the
centre distance and heads of a shifted pair (tests hold its worked example). Modules: Wikipedia, "Gear" (preferred ones).
Keyways DIN 6885 up to a 50 mm shaft: ``shaft_key_parameters.csv`` of the PyPI package ``bd_warehouse`` 0.4.0; above that
worked out from the last row. A wheel's own proportions (its web, hub, tread, studs) follow no standard: they are ours.
"""
from __future__ import annotations

import math
import re

import numpy as np

from . import Arrow, Field, Joint, Kind, Look, Typed, nearest, num, numbers, say, unused
from .fasteners import nut_on
from .shapes import Copies, Plate, R, T, Turn, arc, circle, curve, line, poly, ring

# ---- a wheel ----------------------------------------------------------------------------------------------------------


def tyre_code(text):
    """'315/80 R22.5' -> (diameter, width, rim diameter) in mm; None when it is no tyre size."""
    m = re.search(r"(\d{2,4})\s*/\s*(\d{2,3})\s*(?:[RDB]|-|\s)\s*(\d{1,2}(?:[.,]\d)?)", str(text).upper())
    if not m:
        return None
    w, a, r = float(m[1]), float(m[2]), float(m[3].replace(",", "."))
    return r * 25.4 + 2 * w * a / 100, w, r * 25.4


class Wheel(Kind):
    """Its middle at the origin, its axle along z."""
    id, label, set = "wheel", "Wheel with tyre", "Wheels"
    words = ("tyre", "tire", "roller", "truck wheel", "wiel", "band", "Rad", "Reifen")
    start = {"d": 400, "w": 100, "bore": 40, "rim": 0, "style": "solid"}
    fields = (Field("d", "Diameter", 30, 4500, step=5), Field("w", "Width", 8, 2000, step=5), Field("bore", "Bore", 3, 1500, step=1),
              Field("rim", "Rim", 0, 2500, step=1, tip="The rim's diameter; 0 = in proportion. A typed tyre size sets it"),
              Field("style", "Kind", unit="", choices=(("solid", "Solid tyre"), ("truck", "Truck wheel"))))
    looks = {"rim": Look("Wheel rims", "paint_satin", "RAL 9006", 0.05), "hub": Look("Hubs", "cast_iron")}
    places = ("round", "face")
    tries = ("400 x 100", "315/80 R22.5", "16 x 4 in")

    def fix(self, s):
        o, notes = dict(s), []
        if o["w"] > o["d"]:
            o["w"] = o["d"]
            notes.append("Width: held at the diameter")
        if o["style"] == "truck":
            if o["w"] < 0.08 * o["d"]:
                o["w"] = round(0.08 * o["d"] + 0.005, 2)
                notes.append(f"Width: held at {num(o['w'])} mm, the least for a truck wheel of this size")
            if o["rim"]:
                lo, hi = round(0.35 * o["d"], 1), round(0.85 * o["d"], 1)
                o["rim"] = min(max(o["rim"], lo), hi)
        big = round(0.35 * o["d"] if o["style"] == "solid" else 0.27 * (o["rim"] or 0.56 * o["d"]), 2)
        if o["bore"] > big:
            o["bore"] = big
            notes.append(f"Bore: held at {num(big)} mm, the most in this wheel")
        return Typed(o, say(*notes))

    def read(self, text, s):
        t = tyre_code(text)
        if t:
            return self.with_(s, d=t[0], w=t[1], rim=t[2], style="truck")
        if re.search(r"\d\s*R\s*\d", str(text), re.I):                 # 11R22.5: no height in it
            return Typed(s, "Type a tyre size with its height: 295/80 R22.5")
        ns = numbers(text)
        if not ns:
            return Typed(s, self.hint())
        v = [n.mm for n in ns]
        if len(ns) == 2 and ns[1].unit in ("in", "inch", "inches", '"', "”", "″", "''") and not ns[0].unit:      # 16 x 4 in
            v[0] = ns[0].raw * 25.4
        if v[0] <= 0:
            return self.with_(s, d=v[0])
        typed = {"d": v[0], "w": v[1] if len(v) > 1 else round(s["w"] / s["d"] * v[0], 1), "rim": 0}
        if len(v) > 2:
            typed["bore"] = v[2]
        else:
            typed["bore"] = round(s["bore"] / s["d"] * typed["d"], 1) if v[0] < s["bore"] / 0.3 else s["bore"]
        low = str(text).lower()
        typed["style"] = "truck" if "truck" in low else "solid" if "solid" in low else s["style"]
        t = self.with_(s, **typed)
        return Typed(t.s, say(t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        if s["style"] == "truck" and s["rim"]:
            return f"{num(s['w'])}/{num(round((s['d'] - s['rim']) / 2 / s['w'] * 100))} R{num(round(s['rim'] / 25.4, 1))}"
        return f"{num(s['d'])} x {num(s['w'])} x {num(s['bore'])}"

    def arrows(self, s):
        return [Arrow("d", (s["d"] / 2, 0, 0), (1, 0, 0), s["d"], 2.0, "Diameter"), Arrow("w", (0, 0, s["w"] / 2), (0, 0, 1), s["w"], 2.0, "Width")]

    def pull(self, s, key, value):
        t = super().pull({**s, "rim": 0}, key, value)                    # pulled by hand: no tyre size any more
        return t if math.isfinite(value) else Typed(s)

    def fit(self, s, dia):
        return self.with_(s, bore=dia)

    def joints(self, s):
        return [Joint("turn", "Wheel", (0, 0, 0), (0, 0, 1))]

    def parts(self, s):
        r, b, bore = s["d"] / 2, s["w"] / 2, s["bore"] / 2
        return {"Wheel": self._truck(s, r, b, bore) if s["style"] == "truck" else self._solid(r, b, bore)}

    @staticmethod
    def _solid(r, b, bore):
        ri, c = 0.78 * r, min(0.12 * b, 0.05 * r)
        tyre = Turn(poly((ri, -0.92 * b), (r - c, -b, c), (r, -b + 1.6 * c, 2 * c), (r, b - 1.6 * c, 2 * c), (r - c, b, c), (ri, 0.92 * b)))
        t, hub = 0.16 * b, min(max(1.6 * bore, 0.2 * r), 0.6 * r)
        gap = 0.68 * r - hub                                             # between hub and rim: five holes where there is room
        mid, rh = hub + 0.5 * gap, 0.27 * gap
        holes = [(mid * math.cos(a), mid * math.sin(a), rh) for a in np.arange(5) * 2 * math.pi / 5] if rh > 0.03 * r else []
        web = Plate(circle(0.72 * r), -t, t, holes=holes, inner=[circle(0.5 * (bore + hub))])
        rim = Turn(poly((0.67 * r, -0.86 * b), (ri, -0.92 * b), (ri, 0.92 * b), (0.67 * r, 0.86 * b), (0.70 * r, 0.3 * b, 0.02 * r),
                        (0.70 * r, -0.3 * b, 0.02 * r)))
        e = min(0.08 * (hub - bore), 0.3 * b)
        boss = Turn(poly((bore, -b), (hub - e, -b), (hub, -b + e), (hub, b - e), (hub - e, b), (bore, b)))
        return {"Tyre": ("rubber", [tyre]), "Centre": ("cast", [web, rim, boss])}

    @staticmethod
    def _truck(s, r, b, bore):
        ri = s["rim"] / 2 or 0.56 * r
        h = r - ri                                                       # the tyre's height
        dp = min(0.028 * r, 0.2 * h)                                     # the tread's depth
        rc = r - dp                                                      # the grooves' floor
        side = lambda g: [(ri, g * 0.72 * b), (ri + 0.12 * h, g * 0.86 * b, 0.05 * h), (ri + 0.5 * h, g * b, 0.55 * h),
                          (rc - 0.10 * h, g * 0.90 * b, 0.1 * h), (rc, g * 0.80 * b, 0.02 * h)]
        tyre = [Turn(poly(*side(-1), *side(1)[::-1]))]
        gw, tb = 0.035 * b, 0.86 * b                                     # half a groove, half the tread
        cuts, n, q = [-tb, -0.50 * b, -0.17 * b, 0.17 * b, 0.50 * b, tb], 44, 0.12 * dp
        for i, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
            z0, z1 = z0 + (gw if i else 0), z1 - (gw if i < 4 else 0)
            p = [(rc - 0.02 * h, z0), (r - q, z0), (r, z0 + q), (r, z1 - q), (r - q, z1), (rc - 0.02 * h, z1)]
            if i in (0, 4):                                              # the shoulder runs down over the flank
                o = -1 if i == 0 else 1
                e = [(rc - 0.16 * h, o * 0.905 * b), (rc - 0.05 * h, o * 0.93 * b), (r - 0.4 * dp, o * 0.885 * b)]
                p = e + p[2:] if o < 0 else p[:4] + e[::-1]
            step, gap = 360 / n, 0.16 if i in (0, 4) else 0.10
            tyre.append(Copies([Turn(poly(*p), 0, step * (1 - gap), sides=96)], [R("z", step * (k + 0.5 * (i % 2))) for k in range(n)]))
        bw, w, lip = 0.74 * b, 0.018 * r, 0.035 * r                      # the rim: flanges, bead seats, well
        rim = Turn(poly((ri + lip, -bw - w), (ri + lip, -bw, w / 3), (ri, -bw, w / 2), (ri - 0.02 * r, -0.4 * bw, 0.02 * r),
                        (ri - 0.09 * r, -0.25 * bw, 0.03 * r), (ri - 0.09 * r, 0.05 * bw, 0.03 * r), (ri - 0.01 * r, 0.4 * bw, 0.02 * r),
                        (ri, bw, w / 2), (ri + lip, bw, w / 3), (ri + lip, bw + w), (ri - w, bw + w, w),
                        (ri - w - 0.02 * r, 0.38 * bw, 0.02 * r), (ri - w - 0.09 * r, 0.09 * bw, 0.03 * r),
                        (ri - w - 0.09 * r, -0.29 * bw, 0.03 * r), (ri - w - 0.02 * r, -0.42 * bw, 0.02 * r), (ri - w, -bw - w, w)))
        face, t = 0.62 * bw, 0.022 * r                                   # the plate it is bolted on with, outside
        studs = 0.62 * ri
        disc = Plate(circle(0.74 * ri), face - t, face, inner=[circle(0.43 * ri)],
                     holes=[(studs * math.cos(a), studs * math.sin(a), 0.03 * ri) for a in np.arange(10) * 2 * math.pi / 10])
        dish = Turn(poly((0.72 * ri, face - t), (0.735 * ri, face - 0.02 * t, 0.02 * r), (ri - 1.6 * w, 0, 0.06 * r), (ri - 1.2 * w, -0.05 * bw),
                         (ri - 2.4 * w, -0.05 * bw), (0.72 * ri, face - 1.2 * t, 0.02 * r)))
        nuts = Copies(nut_on(0.088 * ri, face, 0.045 * ri, t), ring(10, studs))
        end = face + max(0.28 * bw, 0.14 * r)
        hub = Turn(poly((bore, 0.2 * bw), (0.42 * ri, 0.2 * bw), (0.42 * ri, face + 0.02 * r, 0.02 * ri), (0.36 * ri, face + 0.09 * r, 0.02 * r),
                        (0.33 * ri, end, 0.02 * ri), (bore, end)))
        return {"Tyre": ("rubber", tyre), "Rim": ("rim", [rim, disc, dish]), "Hub": ("hub", [hub]), "Nuts": ("bolts", [nuts])}


# ---- gears ------------------------------------------------------------------------------------------------------------

MODULES = (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 32, 40, 50)
ANGLE = math.radians(20)
FOOT, FILLET, PLAY = 1.25, 0.38, 0.04                                    # x module; PLAY = how much thinner a tooth is than its gap
SMOOTH = 2 / math.sin(ANGLE) ** 2                                        # 17.1 teeth: fewer need a shift
KEY = {8: (2, 1), 10: (3, 1.4), 12: (4, 1.8), 17: (5, 2.3), 22: (6, 2.8), 30: (8, 3.3), 38: (10, 3.3), 44: (12, 3.3), 50: (14, 3.8)}


def inv(a):
    return math.tan(a) - a


def _uninv(v):
    """The angle whose involute function is ``v``."""
    a = (3 * v) ** (1 / 3)
    for _i in range(30):
        a -= (inv(a) - v) / math.tan(a) ** 2
    return a


class Mesh2:
    """How two gears of ``z1`` and ``z2`` teeth mesh: their shifts ``x`` (none is cut away at its foot), the centre
    distance and the heads, all x module."""

    def __init__(self, z1, z2, x=None):
        if x is None:
            x1, x2 = max(0.0, 1 - z1 / SMOOTH), max(0.0, 1 - z2 / SMOOTH)
            if z1 + z2 >= 2 * SMOOTH:                                    # the big one gives what the small one takes:
                x1, x2 = (x1, -x1) if x1 else (-x2, x2)                  # the centre distance stays m (z1 + z2) / 2
            x = (x1, x2)
        self.z, self.x = (z1, z2), x
        total, half = x[0] + x[1], (z1 + z2) / 2
        w = _uninv(2 * math.tan(ANGLE) * total / (z1 + z2) + inv(ANGLE)) if abs(total) > 1e-12 else ANGLE
        self.y = half * (math.cos(ANGLE) / math.cos(w) - 1)
        self.centre = half + self.y
        self.head = (1 + self.y - x[1], 1 + self.y - x[0])

    def tip(self, i):
        """The tip radius; a tooth that would end in a point is cut where its land is 0.2 x module wide."""
        z, x = self.z[i], self.x[i]
        ra = z / 2 + self.head[i]
        while ra > z / 2 and 2 * ra * half_tooth(z, x, ra) < 0.2:
            ra -= 0.01
        return ra


def half_tooth(z, x, q):
    """Half of a tooth's angle at radius ``q`` (x module)."""
    a = math.acos(min(1.0, z / 2 * math.cos(ANGLE) / q))
    return (math.pi / 2 + 2 * x * math.tan(ANGLE) - PLAY) / z + inv(ANGLE) - inv(a)


def tooth(m, z, x, tip):
    """One tooth and the gap after it, as the cutter leaves them (module ``m``; ``tip`` = the tip radius / m): an outline
    for ``Plate(turns=z)``, the tooth's middle on +x."""
    r, t = z / 2, math.tan(ANGLE)
    hc = FOOT - FILLET - x                                               # the cutter's tip fillet: its middle, below the pitch circle
    xc = math.pi / 4 + PLAY / 2 - (FOOT - FILLET) * t - FILLET / math.cos(ANGLE)     # … and beside the cutter tooth's middle
    foot = []
    for u in np.linspace(0, hc / t, 7):                                  # the foot: the path of that fillet
        e = np.array((u, -hc)) / math.hypot(u, hc)
        q = np.array((u, r - hc)) + FILLET * e
        turn = (u - xc) / r
        a = math.atan2(q[0], q[1]) - turn                                # from the gap's middle towards the tooth after it
        foot.append((math.hypot(*q), math.pi / z - a))                   # … as an angle from the tooth's middle
    start = foot[-1][0]
    flank = foot + [(q, half_tooth(z, x, q)) for q in np.linspace(start, tip, 8)[1:]]
    pt = lambda q, a: (m * q * math.cos(a), m * q * math.sin(a))
    up = [pt(q, -a) for q, a in flank]
    down = [pt(q, a) for q, a in reversed(flank)]
    d = math.degrees
    end, base = flank[-1][1], flank[0][1]
    return [curve(up), arc((0, 0), m * tip, -d(end), d(end)), curve(down), arc((0, 0), m * flank[0][0], d(base), d(2 * math.pi / z - base))]


def keyway(d):
    """(width, how deep it goes into the hub) for a shaft of ``d`` mm; below 6 mm there is none."""
    if d < 6:
        return 0.0, 0.0
    up = [k for k in KEY if d <= k]
    return KEY[min(up)] if up else (0.28 * d, 0.076 * d)


def keyed_bore(d):
    """A round hole with its keyway (up, +x) as an outline."""
    r = d / 2
    if d < 6:
        return circle(r)
    b, t = keyway(d)
    a = math.asin(b / d)
    c = r * math.cos(a)
    return [arc((0, 0), r, math.degrees(a), 360 - math.degrees(a)), line((c, -b / 2), (r + t, -b / 2)), line((r + t, -b / 2), (r + t, b / 2)),
            line((r + t, b / 2), (c, b / 2))]


class GearPair(Kind):
    """The first gear's middle at the origin, its shaft along z, the second beside it on +x; teeth from z = 0 up."""
    id, label, set = "gears", "Gear pair", "Drives"
    words = ("gear", "spur gear", "pinion", "cog", "tandwiel", "Zahnrad", "Stirnrad", "ratio")
    start = {"m": 4, "z1": 24, "z2": 48, "w": 40, "bore1": 30, "bore2": 40}
    fields = (Field("m", "Module", 0.5, 60, "", table=MODULES, tip="A tooth's size: diameter = module x teeth"),
              Field("z1", "Teeth", 8, 300, "", whole=True), Field("z2", "Teeth, second gear", 8, 300, "", whole=True),
              Field("w", "Width", 1, 1500, step=1), Field("bore1", "Bore", 1, 5000, step=1), Field("bore2", "Bore, second gear", 1, 5000, step=1))
    looks = {"gear": Look("Gears", "steel_machined", "", 0.05)}
    places = ("round", "face")
    tries = ("m4 24:48", "m6 12:36 x 60", "1:3")

    @staticmethod
    def biggest_bore(m, z, mesh, i):
        """What still leaves 1.2 x module of ring (and its keyway) under the teeth."""
        room = m * (z / 2 - FOOT - 1.2 + mesh.x[i])
        d = 2 * room
        while math.hypot(d / 2 + keyway(d)[1], keyway(d)[0] / 2) > room:
            d *= 0.98
        return d

    def fix(self, s):
        o, notes = dict(s), []
        mesh = Mesh2(o["z1"], o["z2"])
        for i, (k, z) in enumerate((("bore1", "z1"), ("bore2", "z2"))):
            big = math.floor(100 * self.biggest_bore(o["m"], o[z], mesh, i)) / 100
            if o[k] > big:
                o[k] = big
                notes.append(f"{self.field(k).label}: held at {num(big)} mm, the most in {o[z]} teeth of module {num(o['m'])}")
        return Typed(o, say(*notes))

    def read(self, text, s):
        t = re.sub(r"(\d),(\d)", r"\1.\2", str(text).lower())
        g = re.search(r"\bm(?:odule?)?\s*(\d+(?:\.\d+)?)", t)
        p = re.search(r"(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)", t)
        if not p and g:                                                  # m4 17 51
            p = re.match(r"\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)(?![\d.])", t[g.end():])
        w = re.search(r"(?:^|[\s\d])x\s*(.+)$", t)
        if not g and not p:
            return Typed(s, self.hint())
        typed, notes = {}, []
        if g:
            typed["m"] = float(g[1])
        if p:
            a, b = float(p[1]), float(p[2])
            if min(a, b) <= 0:
                return Typed(s, "A gear needs teeth: m4 24:48")
            if min(a, b) < 8 and max(a, b) < 40:                         # a ratio: the first gear stays
                typed["z2"] = round(s["z1"] * b / a)
                notes.append(f"{num(a)}:{num(b)} with {s['z1']} teeth: {s['z1']}:{typed['z2']}")
            else:
                typed["z1"], typed["z2"] = round(a), round(b)
                if (a, b) != (typed["z1"], typed["z2"]):
                    notes.append(f"A gear has whole teeth: {typed['z1']}:{typed['z2']}")
        width = numbers(w[1]) if w else []
        if width:
            typed["w"] = width[0].mm
        elif g and typed["m"] != s["m"]:
            typed["w"] = 10 * nearest(typed["m"], MODULES)               # no width typed: ten modules, a usual start
        t = self.with_(s, **typed)
        return Typed(t.s, say(*notes, t.note), t.anyway)

    def text(self, s):
        return f"m{num(s['m'])} {s['z1']}:{s['z2']} x {num(s['w'])}"

    def notes(self, s):
        out = [] if s["m"] in MODULES else [f"Module {num(s['m'])} is not a usual one (there is {self.near('m', s['m'], MODULES, s)})"]
        return say(*out, f"Centres {num(round(self.centre(s), 2))} mm apart, {num(round(s['z2'] / s['z1'], 3))} : 1")

    @staticmethod
    def centre(s):
        return s["m"] * Mesh2(s["z1"], s["z2"]).centre

    def arrows(self, s):
        mesh, m = Mesh2(s["z1"], s["z2"]), s["m"]
        return [Arrow("z2", (m * (mesh.centre + mesh.tip(1)), 0, s["w"]), (1, 0, 0), s["z2"], 1 / m, "Teeth"),
                Arrow("m", (0, m * mesh.tip(0), s["w"]), (0, 1, 0), m, 1 / mesh.tip(0), "Module"),
                Arrow("w", (0, 0, s["w"]), (0, 0, 1), s["w"], label="Width")]

    def fit(self, s, dia):
        return self.with_(s, bore1=dia)

    def joints(self, s):
        return [Joint("gear 1", "Gear 1", (0, 0, 0), (0, 0, 1)),
                Joint("gear 2", "Gear 2", (self.centre(s), 0, 0), (0, 0, 1), follows="gear 1", ratio=-s["z1"] / s["z2"])]

    @staticmethod
    def one(m, z, x, tip, w, bore) -> list:
        """One gear on the origin, a tooth on +x: a plain disc, or – where there is room – rim, web with holes and hub."""
        teeth, hole = tooth(m, z, x, tip), keyed_bore(bore)
        root, hub = m * (z / 2 - FOOT + x), 0.85 * bore + 2
        ri = root - 2.4 * m
        if ri - hub < max(0.35 * bore, 2 * m):
            return [Plate(teeth, 0, w, inner=[hole], turns=z)]
        t, mid, rh = 0.3 * w, (ri + hub) / 2, 0.30 * (ri - hub)
        n = 6 if rh * 2.6 < mid else 4
        web = Plate(circle(ri + 0.4 * m), w / 2 - t / 2, w / 2 + t / 2, inner=[circle(hub * 0.97)],
                    holes=[(mid * math.cos(q), mid * math.sin(q), rh) for q in np.arange(n) * 2 * math.pi / n])
        return [Plate(teeth, 0, w, inner=[circle(ri)], turns=z), web, Plate(circle(hub), 0, w, inner=[hole])]

    def parts(self, s):
        m, mesh = s["m"], Mesh2(s["z1"], s["z2"])
        one = lambda i, z, bore: self.one(m, z, mesh.x[i], mesh.tip(i), s["w"], bore)
        two = T(self.centre(s)) @ R("z", 180.0 + 180.0 / s["z2"])        # a gap of the second stands before a tooth of the first
        return {"Gear 1": {"Gear": ("gear", one(0, s["z1"], s["bore1"]))},
                "Gear 2": {"Gear": ("gear", [Copies(one(1, s["z2"], s["bore2"]), [two])])}}


KINDS = (Wheel(), GearPair())
