"""Study 0827 (PROTOTYPE): the four parts. A kind = its settings (numbers), what it works out, its shapes, its joints and
where it sits. ``read(text)`` takes what the user types ("400 x 100", "DN 200", "m4 z24:48"). Metres and degrees inside."""
import math
import re

import numpy as np

from shapes import (EYE, Bend, Copies, Plate, R, T, Turn, along, arc, bar, circle, line, poly, ring)

VERSION = 1                                     # the shapes' version: a project keeps the one its part was made with

# look -> (material group, material of the app's library, colour, wear)
LOOKS = {"rubber": ("Rubber", "rubber_black", "", 0.0), "rim": ("Wheel rims", "paint_satin", "RAL 9006", 0.05),
         "zinc": ("Zinc-plated bolts", "zinc_plated", "", 0.0), "hub": ("Hubs", "cast_iron", "", 0.0),
         "pipe": ("Pipework", "paint_satin", "RAL 7035", 0.05), "gear": ("Gears", "steel_machined", "", 0.05),
         "rail": ("Handrails", "paint_satin", "RAL 1003", 0.05), "cast": ("Cast wheel centres", "paint_satin", "RAL 5010", 0.05)}


def nearest(v, table):
    return min(table, key=lambda x: (abs(x - v), x))


def nums(text):
    return [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", text)]


def hexagon(af):
    c = af / math.sqrt(3)
    return poly(*[(c * math.cos(math.radians(60 * k)), c * math.sin(math.radians(60 * k))) for k in range(6)])


# ISO 4032 / 4014: thread -> width across flats, head height (mm)
HEX = {8: (13, 5.3), 10: (16, 6.4), 12: (18, 7.5), 16: (24, 10), 20: (30, 12.5), 24: (36, 15), 27: (41, 17), 30: (46, 18.7),
       33: (50, 21), 36: (55, 22.5)}


def nut(d, z=0.0, out=0.0):
    """hexagon + washer + a bit of thread, standing on z"""
    af, h = HEX[nearest(d, HEX)]
    af, h, d = af / 1000, h / 1000, d / 1000
    w = 0.12 * d
    o = [Turn(poly((0, 0), (1.05 * d, 0), (1.05 * d, w), (0, w)), sides=20), Plate(hexagon(af), w, w + h, sides=20)]
    if out:
        o.append(Turn(poly((0, 0), (d / 2, 0), (d / 2, w + h + out), (0, w + h + out)), sides=16))
    return Copies(o, [T(0, 0, z)])


# ---- wheel ------------------------------------------------------------------------------------------------------------

def tyre_code(text):
    """'315/80 R22.5' -> (diameter, width, rim diameter) in m, None when it is not a tyre's size"""
    m = re.search(r"(\d{3})\s*/\s*(\d{2,3})\s*[RD-]?\s*(\d{2}(?:[.,]5)?)", text.upper())
    if not m:
        return None
    w, a, r = float(m[1]), float(m[2]), float(m[3].replace(",", "."))
    return (r * 25.4 + 2 * w * a / 100) / 1000, w / 1000, r * 0.0254


class Wheel:
    label, start = "Wheel with tyre", {"d": 0.4, "w": 0.1, "bore": 0.04, "rim": 0.0, "style": "solid", "size": "400 x 100"}

    @staticmethod
    def read(text, s):
        t = tyre_code(text)
        if t:
            return {**s, "d": t[0], "w": t[1], "rim": t[2], "style": "truck", "size": text.strip().upper()}, ""
        v = nums(text)
        if not v:
            return s, "Type a size: 400 x 100, or a tyre's size such as 315/80 R22.5"
        d, w = v[0] / 1000, (v[1] / 1000 if len(v) > 1 else 0.25 * v[0] / 1000)
        note = ""
        if w > d:
            w, note = d, "The width is held at the diameter"
        d = min(max(d, 0.03), 4.5)
        return {**s, "d": d, "w": max(w, 0.008), "rim": 0.0, "style": "solid" if d < 0.75 else "truck",
                "size": f"{d * 1000:g} x {w * 1000:g}"}, note

    @staticmethod
    def label_of(s):
        return ("" if "/" in s["size"] else "Ø ") + s["size"]

    @staticmethod
    def handles(s):                              # (name, point, direction, metres of the setting per metre pulled)
        return [("d", (s["d"] / 2, 0, 0), (1, 0, 0), 2.0), ("w", (0, 0, s["w"] / 2), (0, 0, 1), 2.0)]

    @staticmethod
    def pull(s, key, v):
        s = {**s, key: v}
        return Wheel.read(f"{round(s['d'] * 200) * 5} x {round(s['w'] * 200) * 5}", s)[0]

    @staticmethod
    def fit(s, dia):                             # clicked a shaft or a hole: the bore takes its size
        return {**s, "bore": min(dia / 1000, 0.35 * s["d"])}

    @staticmethod
    def joints(s):
        return [{"moves": "Wheel", "name": "turn", "at": (0, 0, 0), "along": (0, 0, 1)}]

    @staticmethod
    def parts(s):
        r, b, bore = s["d"] / 2, s["w"] / 2, s["bore"] / 2
        return {"Wheel": (Wheel._truck if s["style"] == "truck" else Wheel._solid)(s, r, b, bore)}

    @staticmethod
    def _solid(s, r, b, bore):
        ri, c = 0.78 * r, min(0.12 * b, 0.05 * r)
        tyre = [Turn(poly((ri, -0.92 * b), (r - c, -b, c), (r, -b + 1.6 * c, 2 * c), (r, b - 1.6 * c, 2 * c), (r - c, b, c), (ri, 0.92 * b)), sides=96)]
        t, hub = 0.12 * b + 0.004, max(1.75 * bore, 0.2 * r)
        web = Plate(circle(0.70 * r), -t, t, sides=96,
                    holes=[(0.47 * r * math.cos(a), 0.47 * r * math.sin(a), 0.115 * r) for a in np.arange(5) * 2 * math.pi / 5],
                    inner=[circle(bore)])
        rim = Turn(poly((0.67 * r, -0.86 * b), (ri, -0.92 * b), (ri, 0.92 * b), (0.67 * r, 0.86 * b), (0.70 * r, 0.2 * b, 0.02 * r),
                        (0.70 * r, -0.2 * b, 0.02 * r)), sides=96)
        boss = Turn(poly((bore, -b), (hub * 0.92, -b), (hub, -0.9 * b), (hub, 0.9 * b), (hub * 0.92, b), (bore, b)))
        return {"Tyre": ("rubber", tyre), "Centre": ("cast", [web, rim, boss])}

    @staticmethod
    def _truck(s, r, b, bore):
        ri = s["rim"] / 2 or 0.56 * r
        h, dp = r - ri, 0.028 * r
        rc = r - dp                                              # the carcass's top, the grooves' floor
        side = lambda g: [(ri, g * 0.72 * b), (ri + 0.12 * h, g * 0.86 * b, 0.05 * h), (ri + 0.5 * h, g * b, 0.55 * h), (rc - 0.10 * h, g * 0.90 * b, 0.1 * h),
                          (rc, g * 0.80 * b, 0.02 * h)]
        tyre = [Turn(poly(*side(-1), *side(1)[::-1]), sides=96)]
        gw, tb = 0.035 * b, 0.86 * b                             # groove's half width, the tread's half width
        cuts = [-tb, -0.50 * b, -0.17 * b, 0.17 * b, 0.50 * b, tb]
        n = 44
        for i, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
            z0, z1 = z0 + (gw if i else 0), z1 - (gw if i < 4 else 0)
            q = 0.12 * dp
            if i in (0, 4):                                      # shoulder: runs down over the flank
                o = -1 if i == 0 else 1
                p = [(rc - 0.02 * h, z0), (r - q, z0), (r, z0 + q), (r, z1 - q), (r - q, z1), (rc - 0.02 * h, z1)]
                e = [(rc - 0.16 * h, o * 0.905 * b), (rc - 0.05 * h, o * 0.93 * b), (r - 0.4 * dp, o * 0.885 * b)]
                p = (e + p[2:][:4]) if o < 0 else (p[:4] + e[::-1])
            else:
                p = [(rc - 0.02 * h, z0), (r - q, z0), (r, z0 + q), (r, z1 - q), (r - q, z1), (rc - 0.02 * h, z1)]
            step, gap = 360 / n, 0.16 if i in (0, 4) else 0.10
            block = Turn(poly(*p), 0, step * (1 - gap), sides=96)
            tyre.append(Copies([block], [R("z", step * (k + 0.5 * (i % 2))) for k in range(n)]))
        rb, bw, w = ri, 0.74 * b, 0.018 * r                      # the rim: flanges, bead seats, well
        lip = 0.035 * r
        rim = Turn(poly((rb + lip, -bw - w), (rb + lip, -bw, w / 3), (rb, -bw, w / 2), (rb - 0.02 * r, -0.4 * bw, 0.02 * r), (rb - 0.09 * r, -0.25 * bw, 0.03 * r),
                        (rb - 0.09 * r, 0.05 * bw, 0.03 * r), (rb - 0.01 * r, 0.4 * bw, 0.02 * r), (rb, bw, w / 2), (rb + lip, bw, w / 3), (rb + lip, bw + w),
                        (rb - w, bw + w, w), (rb - w - 0.02 * r, 0.38 * bw, 0.02 * r), (rb - w - 0.09 * r, 0.09 * bw, 0.03 * r),
                        (rb - w - 0.09 * r, -0.29 * bw, 0.03 * r), (rb - w - 0.02 * r, -0.42 * bw, 0.02 * r), (rb - w, -bw - w, w)), sides=96)
        studs, face = 0.62 * rb, 0.62 * bw                       # stud circle, the mounting plate's height (outside)
        t = 0.022 * r
        rv, zv = 0.80 * rb, 0.62 * bw
        disc = Plate(circle(0.74 * rb), face - t, face, sides=96, inner=[circle(0.43 * rb)],
                     holes=[(studs * math.cos(a), studs * math.sin(a), 0.018 * r) for a in np.arange(10) * 2 * math.pi / 10])
        dish = Turn(poly((0.72 * rb, face - t), (0.735 * rb, face, 0.02 * r), (rb - 1.6 * w, 0.0 * bw, 0.06 * r), (rb - 1.2 * w, -0.05 * bw),
                         (rb - 2.4 * w, -0.05 * bw), (0.72 * rb, face - 1.2 * t, 0.02 * r)), sides=96)
        d = nearest(0.042 * s["d"] * 1000, HEX)
        nuts = Copies([nut(d, out=0.012)], ring(10, studs, face))
        hub = Turn(poly((0, 0.2 * bw), (0.42 * rb, 0.2 * bw), (0.42 * rb, face + 0.02 * r, 0.004), (0.34 * rb, face + 0.10 * r, 0.02 * r),
                        (0.30 * rb, face + 0.28 * bw, 0.02 * r), (0, face + 0.28 * bw)))
        cap = Copies([nut(12)], ring(8, 0.25 * rb, face + 0.28 * bw))
        return {"Tyre": ("rubber", tyre), "Rim": ("rim", [rim, disc, dish]), "Hub": ("hub", [hub]), "Nuts": ("zinc", [nuts, cap])}


# ---- flanged pipe with an elbow ---------------------------------------------------------------------------------------

# DN: outside diameter of the pipe; EN 1092-1 type 11 (weld neck) PN 16: flange Ø D, bolt circle K, bolt hole L, bolts n,
# thickness C, height H, neck N, raised face d (mm)
PIPE = {50: (60.3, 165, 125, 18, 4, 18, 45, 74, 102), 65: (76.1, 185, 145, 18, 8, 18, 45, 92, 122), 80: (88.9, 200, 160, 18, 8, 20, 50, 105, 138),
        100: (114.3, 220, 180, 18, 8, 20, 52, 131, 158), 125: (139.7, 250, 210, 18, 8, 22, 55, 156, 188), 150: (168.3, 285, 240, 22, 8, 22, 55, 184, 212),
        200: (219.1, 340, 295, 22, 12, 24, 62, 235, 268), 250: (273.0, 405, 355, 26, 12, 26, 70, 292, 320), 300: (323.9, 460, 410, 26, 12, 28, 78, 344, 378),
        400: (406.4, 580, 525, 30, 16, 32, 85, 430, 490), 500: (508.0, 715, 650, 33, 20, 36, 90, 548, 610)}
WALL = {50: 2.9, 65: 2.9, 80: 3.2, 100: 3.6, 125: 4.0, 150: 4.5, 200: 6.3, 250: 6.3, 300: 7.1, 400: 8.8, 500: 11.0}
ELBOW = {50: 76, 65: 95, 80: 114, 100: 152, 125: 190, 150: 229, 200: 305, 250: 381, 300: 457, 400: 610, 500: 762}      # EN 10253: 1.5 x DN, long radius
BOLT = {18: 16, 22: 20, 26: 24, 30: 27, 33: 30}


class Pipe:
    label, start = "Flanged pipe with elbow", {"dn": 200, "a": 0.8, "b": 0.8, "deg": 90.0}

    @staticmethod
    def read(text, s):
        v = nums(text)
        if not v:
            return s, "Type a size: DN 200, or DN 200 x 800 x 600 for the two lengths"
        if re.search(r"Ø|MM|OD", text.upper()) or (v[0] not in PIPE and v[0] in [p[0] for p in PIPE.values()]):
            dn = min(PIPE, key=lambda k: abs(PIPE[k][0] - v[0]))
            note = f"Ø {v[0]:g} mm outside is DN {dn}"
        else:
            dn = nearest(v[0], PIPE)
            i = sorted(PIPE)
            note = "" if dn == v[0] else (f"DN {v[0]:g} does not exist: DN {dn} is the nearest "
                                          f"(there is DN {', '.join(str(k) for k in sorted(i, key=lambda k: abs(k - v[0]))[:3])})")
        o = {**s, "dn": dn}
        for k, x in zip("ab", v[1:3]):
            o[k] = x / 1000
        least = (ELBOW[dn] + PIPE[dn][6] + 10) / 1000
        for k in "ab":
            o[k] = max(o[k], least)
        return o, note

    @staticmethod
    def label_of(s):
        return f"DN {s['dn']} x {s['a'] * 1000:.0f} x {s['b'] * 1000:.0f}"

    @staticmethod
    def handles(s):
        a = math.radians(s["deg"])
        return [("a", (0, 0, s["a"]), (0, 0, 1), 1.0), ("b", (s["b"] * math.sin(a), 0, s["a"] + s["b"] * math.cos(a)), (math.sin(a), 0, math.cos(a)), 1.0),
                ("dn", (0, PIPE[s["dn"]][1] / 2000, 0), (0, 1, 0), 2.0)]

    @staticmethod
    def pull(s, key, v):
        if key == "dn":                          # the handle is the flange's rim: steps through the sizes
            dn = min(PIPE, key=lambda k: abs(PIPE[k][1] / 1000 - v))
            return Pipe.read(f"DN {dn}", s)[0]
        return Pipe.read(f"DN {s['dn']}", {**s, key: round(v * 100) / 100})[0]

    @staticmethod
    def fit(s, dia):
        dn = min(PIPE, key=lambda k: min(abs(PIPE[k][0] - dia), abs(PIPE[k][0] - 2 * WALL[k] - dia)))
        return Pipe.read(f"DN {dn}", s)[0]

    @staticmethod
    def joints(s):
        return []

    @staticmethod
    def parts(s):
        od, D, K, L, n, C, H, N, face = PIPE[s["dn"]]
        ro, w, Rb = od / 2000, WALL[s["dn"]] / 1000, ELBOW[s["dn"]] / 1000
        ri, D, K, L, C, H, N, face = ro - w, D / 1000, K / 1000, L / 1000, C / 1000, H / 1000, N / 1000, face / 1000
        rf = 0.003
        ang = math.radians(s["deg"])
        cut = Rb * math.tan(ang / 2)
        fl = [Plate(circle(D / 2), rf, C, sides=72, inner=[circle(ri)],
                    holes=[(K / 2 * math.cos(a), K / 2 * math.sin(a), L / 2) for a in (np.arange(n) + 0.5) * 2 * math.pi / n]),
              Turn(poly((ri, 0), (face / 2, 0), (face / 2, rf + 1e-4), (ri, rf + 1e-4)), sides=72),
              Turn(poly((ri, C - 1e-4), (N / 2 + 0.006, C - 1e-4, 0), (N / 2, C + 0.006, 0.004), (ro, H - 0.012, 0.01), (ro, H), (ri, H)), sides=72)]
        ring_ = lambda z: Turn(poly((ro - 0.001, z - 0.6 * w), (ro + 0.0022, z - 0.3 * w, 0.001), (ro + 0.0022, z + 0.3 * w, 0.001), (ro - 0.001, z + 0.6 * w)), sides=72)
        leg = lambda ln: Turn(poly((ri, H), (ro, H), (ro, ln), (ri, ln)), sides=72)
        corner = T(0, 0, s["a"] - cut)
        d2 = np.array((math.sin(ang), 0, math.cos(ang)))
        end = np.array((0, 0, s["a"])) + d2 * s["b"]
        back = along(end, -d2, (0, 1, 0))
        tube = [leg(s["a"] - cut), ring_(H), ring_(s["a"] - cut),
                Copies([leg(s["b"] - cut), ring_(H), ring_(s["b"] - cut)], [back]),
                Bend(ro, Rb, s["deg"], ri, sides=72, m=corner)]
        b = BOLT[round(L * 1000)]
        bolts = Copies([nut(b, C, 0.35 * b / 1000)], [R("z", 360.0 * (k + 0.5) / n) @ T(K / 2) for k in range(n)])
        return {"": {"Pipe": ("pipe", [*tube, *fl, Copies(fl, [back])]),
                     "Bolts": ("zinc", [bolts, Copies([bolts], [back])])}}


# ---- handrail ---------------------------------------------------------------------------------------------------------

class Rail:
    label, start = "Handrail", {"pts": [[0, 0, 0], [2.4, 0, 0]], "h": 1.1, "tube": 48.3, "gap": 1.5, "kick": True}
    line = True                                                  # placed by drawing a line

    @staticmethod
    def read(text, s):
        v = nums(text)
        if not v:
            return s, "Type the height: 1100"
        h = v[0] / 1000 if v[0] > 20 else v[0]
        note = "" if h >= 1.1 else "Lower than 1100 mm: EN ISO 14122-3 asks for at least 1100"
        return {**s, "h": min(max(h, 0.3), 3.0)}, note

    @staticmethod
    def label_of(s):
        p = np.asarray(s["pts"], float)
        return f"{s['h'] * 1000:.0f} high, {np.linalg.norm(np.diff(p, axis=0), axis=1).sum():.2f} m"

    @staticmethod
    def handles(s):
        p = np.asarray(s["pts"], float)
        u = (p[-1] - p[-2]) / np.linalg.norm(p[-1] - p[-2])
        return [("h", (*((p[0] + p[1]) / 2)[:2], s["h"]), (0, 0, 1), 1.0), ("end", tuple(p[-1] + (0, 0, 0.55 * s["h"])), tuple(u), 1.0)]

    @staticmethod
    def pull(s, key, v):
        if key == "h":
            return Rail.read(f"{round(v * 100) * 10}", s)[0]
        p = np.asarray(s["pts"], float)
        d = p[-1] - p[-2]
        p[-1] = p[-2] + d / np.linalg.norm(d) * max(0.3, round(v * 20) / 20)
        return {**s, "pts": p.tolist()}

    @staticmethod
    def fit(s, dia):
        return s

    @staticmethod
    def joints(s):
        return []

    @staticmethod
    def parts(s):
        p, h, r = np.asarray(s["pts"], float), s["h"], s["tube"] / 2000
        up = np.array((0, 0, 1.0))
        dirs = [(b - a) / np.linalg.norm(b - a) for a, b in zip(p, p[1:])]
        q = [p[0] + dirs[0] * r * 3, *p[1:-1], p[-1] - dirs[-1] * r * 3]                   # the rail bends down at its ends
        bend = 3.2 * r
        top = bar([p[0] + dirs[0] * r, p[0] + dirs[0] * r + up * (h - r), *[c + up * (h - r) for c in p[1:-1]],
                   p[-1] - dirs[-1] * r + up * (h - r), p[-1] - dirs[-1] * r], r, bend, 24)
        posts, plates, kick = [], [], []
        for i, (a, b) in enumerate(zip(p, p[1:])):
            ln = np.linalg.norm(b - a)
            lo, hi = (r if i == 0 else 0.12), ln - (r if i == len(p) - 2 else 0.12)        # beside a corner, not on it
            k = max(1, int(math.ceil((hi - lo) / s["gap"] - 1e-9)))
            for j in range(k + 1):
                c = a + dirs[i] * (lo + (hi - lo) * j / k)
                end = (i == 0 and j == 0) or (i == len(p) - 2 and j == k)
                if not end:
                    posts += bar([c, c + up * (h - r)], r, sides=24)
                m = along(c, up, dirs[i])
                bx = 0.05 if not end else 0.05
                plates.append(m)
            if s["kick"]:
                side = np.cross(up, dirs[i])
                m = along(a + side * (r + 0.003), dirs[i], up)
                kick.append(Plate(poly((0.01, -0.003), (0.11, -0.003), (0.11, 0.003), (0.01, 0.003)), 0.0, ln, m=m))
        knee = []
        zk = 0.5 * (h - r + (0.11 if s["kick"] else 0.0))
        knee = bar([p[0] + dirs[0] * r + up * zk, *[c + up * zk for c in p[1:-1]], p[-1] - dirs[-1] * r + up * zk], 0.7 * r, bend, 20)
        foot = Plate(poly((-0.05, -0.05, 0.008), (0.05, -0.05, 0.008), (0.05, 0.05, 0.008), (-0.05, 0.05, 0.008)), 0, 0.01)
        weld = Turn(poly((r - 0.001, 0.01), (r + 0.005, 0.01), (r - 0.001, 0.016)), sides=24)
        nuts = Copies([nut(12, 0.01, 0.006)], [T(x, y) for x in (-0.034, 0.034) for y in (-0.034, 0.034)])
        return {"": {"Rails": ("rail", [*top, *posts, *knee, *kick, Copies([foot, weld], plates)]), "Bolts": ("zinc", [Copies([nuts], plates)])}}


# ---- gear pair --------------------------------------------------------------------------------------------------------

MODULE = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 32, 40, 50]                              # ISO 54, first choice


def tooth_outline(m, z, back=0.02, steps=7):
    """The outline of a spur gear, 20°, ISO 53 profile A (head 1 m, foot 1.25 m), its flanks ``back`` x m apart from the mate."""
    r, al = m * z / 2, math.radians(20)
    rb, ra, rf = r * math.cos(al), r + m, r - 1.25 * m
    inv = lambda a: math.tan(a) - a
    half = math.pi / 2 / z + inv(al) - back / 2 / z              # half a tooth at the base circle
    lo = max(rb, rf + 0.25 * m)
    flank = []
    for q in np.linspace(lo, ra, steps):
        a = math.acos(min(1.0, rb / q))
        flank.append((q, half - inv(a)))
    segs, pt = [], lambda q, a: (q * math.cos(a), q * math.sin(a))
    for k in range(z):
        c = 2 * math.pi * k / z
        right, left = [pt(q, c - a) for q, a in flank], [pt(q, c + a) for q, a in flank][::-1]
        a_foot = flank[0][1]
        gap = 2 * math.pi / z
        r0, l0 = pt(rf, c - a_foot - 0.12 * m / r), pt(rf, c + a_foot + 0.12 * m / r)
        segs += [line(r0, right[0]), ("curve", np.array(right)), arc((0, 0), ra, math.degrees(c - flank[-1][1]), math.degrees(c + flank[-1][1])),
                 ("curve", np.array(left)), line(left[-1], l0),
                 arc((0, 0), rf, math.degrees(c + a_foot + 0.12 * m / r), math.degrees(c + gap - a_foot - 0.12 * m / r))]
    return segs


class Gears:
    label, start = "Gear pair", {"m": 0.004, "z1": 24, "z2": 48, "w": 0.04, "bore1": 0.03, "bore2": 0.04}

    @staticmethod
    def read(text, s):
        """'m4 z24:48' · 'm4 24/48 x 40' · '1:3' (the ratio: the small gear stays)"""
        t = text.lower().replace(",", ".")
        o, note = dict(s), ""
        g = re.search(r"m\s*(\d+(?:\.\d+)?)", t)
        if g:
            m = nearest(float(g[1]), MODULE)
            if m != float(g[1]):
                note = f"Module {float(g[1]):g} is not in ISO 54's first row: {m:g} is the nearest"
            o["m"] = m / 1000
            if "w" not in t:
                o["w"] = 10 * o["m"]
        p = re.search(r"(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)", t)
        if p:
            a, b = float(p[1]), float(p[2])
            if a < 8:                            # a ratio
                o["z2"] = round(o["z1"] * b / a)
                a, b = o["z1"], o["z2"]
            o["z1"], o["z2"] = int(max(a, 12)), int(max(b, 12))
        if not g and not p:
            return s, "Type module and teeth: m4 24:48, or a ratio such as 1:3"
        for k, z in (("bore1", "z1"), ("bore2", "z2")):
            o[k] = min(o[k], 0.55 * o["m"] * o[z])
        return o, note

    @staticmethod
    def label_of(s):
        return f"m{s['m'] * 1000:g}  {s['z1']}:{s['z2']}  (centres {s['m'] * (s['z1'] + s['z2']) * 500:g} mm)"

    @staticmethod
    def handles(s):
        a = s["m"] * (s["z1"] + s["z2"]) / 2
        return [("z2", (a + s["m"] * s["z2"] / 2, 0, s["w"]), (1, 0, 0), 1.0), ("w", (0, 0, s["w"]), (0, 0, 1), 1.0)]

    @staticmethod
    def pull(s, key, v):
        if key == "z2":                          # v = from the first centre to the far rim of the second gear
            z2 = max(12, round((v - s["m"] * s["z1"] / 2) / s["m"]))
            return {**s, "z2": z2, "bore2": min(s["bore2"], 0.55 * s["m"] * z2)}
        return {**s, "w": max(0.005, round(v * 1000) / 1000)}

    @staticmethod
    def fit(s, dia):
        return {**s, "bore1": min(dia / 1000, 0.55 * s["m"] * s["z1"])}

    @staticmethod
    def centre2(s):
        return s["m"] * (s["z1"] + s["z2"]) / 2

    @staticmethod
    def joints(s):
        return [{"moves": "Gear 1", "name": "gear 1", "at": (0, 0, 0), "along": (0, 0, 1)},
                {"moves": "Gear 2", "name": "gear 2", "at": (Gears.centre2(s), 0, 0), "along": (0, 0, 1), "follows": "gear 1",
                 "ratio": -s["z1"] / s["z2"]}]

    @staticmethod
    def _one(m, z, w, bore):
        r = m * z / 2
        rf = r - 1.25 * m
        key, kh = 0.28 * bore, 0.6 * bore                        # a keyway, about DIN 6885
        a = math.degrees(math.asin(key / bore))
        hole = [arc((0, 0), bore / 2, a, 360 - a), line((bore / 2 * math.cos(math.radians(a)), -key / 2), (kh, -key / 2)), line((kh, -key / 2), (kh, key / 2)),
                line((kh, key / 2), (bore / 2 * math.cos(math.radians(a)), key / 2))]
        teeth = tooth_outline(m, z)
        hub = 0.85 * bore
        if rf - 2.6 * m < hub + 0.35 * bore:                     # a small gear is one solid disc
            return [Plate(teeth, 0, w, inner=[hole])]
        ri, t = rf - 2.4 * m, 0.3 * w                            # a big one: rim, thinner web with holes, hub
        mid, rh = (ri + hub) / 2, 0.30 * (ri - hub)
        n = 6 if rh * 2.6 < mid else 4
        return [Plate(teeth, 0, w, inner=[circle(ri)]),
                Plate(circle(ri + 0.2 * m), w / 2 - t / 2, w / 2 + t / 2, sides=72, inner=[circle(hub * 0.98)],
                      holes=[(mid * math.cos(q), mid * math.sin(q), rh) for q in np.arange(n) * 2 * math.pi / n]),
                Plate(circle(hub), 0, w, inner=[hole])]

    @staticmethod
    def parts(s):
        m2 = T(Gears.centre2(s)) @ R("z", 180.0 + 180.0 / s["z2"])      # a gap of 2 faces the tooth of 1
        return {"Gear 1": {"Gear": ("gear", Gears._one(s["m"], s["z1"], s["w"], s["bore1"]))},
                "Gear 2": {"Gear": ("gear", [Copies(Gears._one(s["m"], s["z2"], s["w"], s["bore2"]), [m2])])}}


KINDS = {"wheel": Wheel, "pipe": Pipe, "rail": Rail, "gears": Gears}
