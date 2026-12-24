"""A hydraulic cylinder (task 0859f): tie rods and square heads, ISO 6020-2, bore 25 … 200. In the app it becomes a cylinder
that follows its two pins: ``blender/parts_drives.cylinder``.

**Sizes** (mm), read 23 Dec 2026 from ``cadbuildr/cadbuildr-hydraulics`` (commit 91734f0, MIT), ``tables.py``: rods, the heads'
square E, ports (Y, PJ, EE), lengths WF and ZJ (+ stroke), the rear eye (EW, CD, MR, L), the rear flange (TO, FB, R, UO, F), rod threads.
That source calls the tie rods' distance and some F "estimated": so are they here.
**Ours, no standard:** the lengths of the two heads, the tube's wall, the eye on the rod, all of the ball ends (an eye with a ball in it).
"""
from __future__ import annotations

import math
import re

import numpy as np

from . import Arrow, Field, Joint, Kind, Look, Typed, nearest, num, numbers, say, unused
from .shapes import Copies, Plate, R, T, Turn, along, arc, circle, hexagon, line, poly

# bore: rods, E, Y, PJ, port's thread, WF, ZJ, TO, FB, R, UO, F, VE, EW, CD, MR, L, the tie rods' square, a tie rod
SIZES = {25: ((12, 18), 40, 50, 53, 13.2, 25, 114, 51, 5.5, 27, 65, 10, 16, 12, 12, 12, 13, 28.3, 5),
         32: ((14, 22), 45, 60, 56, 13.2, 35, 128, 58, 6.6, 33, 70, 10, 22, 16, 16, 17, 19, 33.2, 6),
         40: ((18, 22, 28), 63, 62, 73, 16.7, 35, 153, 87, 11, 41, 110, 10, 22, 20, 20, 17, 19, 41.7, 8),
         50: ((22, 28, 36), 75, 67, 74, 21, 41, 159, 105, 14, 52, 130, 16, 25, 30, 30, 29, 32, 52.3, 12),
         63: ((28, 36, 45), 90, 71, 80, 21, 48, 168, 117, 14, 65, 145, 16, 29, 30, 30, 29, 32, 64.3, 12),
         80: ((36, 45, 56), 115, 77, 93, 26.4, 51, 190, 149, 18, 83, 180, 20, 29, 40, 40, 34, 39, 82.7, 16),
         100: ((45, 56, 70), 130, 82, 101, 26.4, 57, 203, 162, 18, 97, 200, 22, 32, 50, 50, 50, 54, 96.9, 16),
         125: ((56, 70, 90), 165, 86, 117, 33.2, 57, 232, 208, 22, 126, 250, 22, 32, 60, 60, 53, 57, 125.9, 22),
         160: ((70, 90, 110), 205, 86, 130, 33.2, 57, 245, 253, 26, 155, 300, 25, 32, 70, 70, 59, 63, 154.9, 27),
         200: ((90, 110, 140), 245, 98, 165, 41.9, 57, 299, 300, 33, 190, 360, 25, 32, 80, 80, 78, 82, 190.2, 30)}
# rod: its thread, the thread's length
THREAD = {12: (10, 14), 14: (12, 16), 18: (14, 18), 22: (16, 22), 28: (20, 28), 36: (27, 36), 45: (33, 45), 56: (42, 56), 70: (48, 63), 90: (64, 85), 110: (80, 95), 140: (100, 112)}
ACROSS = R("y", 90)                                                      # z of a piece along x: the pins


class Hydraulic(Kind):
    """The pin at its foot at the origin (on a flange: the flange's face), its rod towards +z; the pins along x, the ports on +y."""
    id, label, set = "hydraulic_cylinder", "Hydraulic cylinder", "Drives"
    words = ("hydraulic cylinder", "cylinder", "ram", "actuator", "cilinder", "hydrauliekcilinder", "Hydraulikzylinder", "Zylinder")
    start = {"bore": 63, "rod": 36, "stroke": 300, "out": 100, "ends": "pins"}
    fields = (Field("bore", "Bore", 25, 200, table=tuple(SIZES), whole=True), Field("rod", "Rod", 12, 140, whole=True),
              Field("stroke", "Stroke", 5, 6000, step=5), Field("out", "Out", 0, 6000, step=1, tip="How far the rod is out as it is drawn"),
              Field("ends", "Ends", unit="", choices=(("pins", "Eyes for pins"), ("balls", "Eyes with balls"), ("flange", "Flange and thread"))))
    looks = {"barrel": Look("Hydraulic cylinders", "paint_satin", "RAL 9005", 0.05), "rod": Look("Piston rods", "chrome_rod"),
             "end": Look("Rod ends", "steel_machined", "", 0.05), "ball": Look("Bearings", "steel_ground")}
    places = ("line", "face")
    tries = ("80/45 x 500", "50/28 x 300, 120 out, balls", "100/70 x 1200 flange")

    def table(self, key, s):
        return tuple(SIZES) if key == "bore" else SIZES[int(nearest(s["bore"], SIZES))][0] if key == "rod" else ()

    def fix(self, s):
        o, notes = dict(s, bore=int(nearest(s["bore"], SIZES))), []
        o["rod"] = nearest(s["rod"], SIZES[o["bore"]][0])
        if o["bore"] == s["bore"] and o["rod"] != s["rod"]:
            notes.append(f"Rod {o['rod']} mm: bore {o['bore']} comes with {', '.join(map(str, SIZES[o['bore']][0]))}")
        if o["out"] > o["stroke"]:
            o["out"] = o["stroke"]
            notes.append(f"Out: held at {num(o['stroke'])} mm, the whole stroke")
        return Typed(o, say(*notes))

    def with_(self, s, **typed):
        t = super().with_(s, **typed)
        return Typed(t.s, t.note)                                        # bores and rods in between are not made

    def read(self, text, s):
        low = re.sub(r"(\d)\s*/\s*(\d)", r"\1 x \2", str(text)[:200].lower())
        typed, o = {}, dict(s)
        o["ends"] = "balls" if re.search(r"ball|kogel|kugel", low) else "flange" if re.search(r"flan|flens", low) else "pins" if re.search(r"\bpin|\beye|oog|auge", low) else s["ends"]
        for p, key in ((r"(\d+(?:[.,]\d+)?)\s*(mm|cm|m)?\s*(?:out|uit|aus)\b", "out"), (r"stroke\D{0,3}(\d+(?:[.,]\d+)?)\s*(mm|cm|m)?", "stroke")):
            m = re.search(p, low)
            if m:
                typed[key] = numbers(f"{m[1]} {m[2] or 'mm'}")[0].mm
                low = low[:m.start()] + " " + low[m.end():]
        ns = numbers(low)
        first = dict(zip(("bore", "rod", "stroke"), (n.mm for n in ns)))
        if len(ns) == 2 and "stroke" not in typed:                       # 80 x 500: no rod said; a rod is thinner than its bore
            if ns[1].mm not in SIZES[int(nearest(ns[0].mm, SIZES))][0]:
                first = {"bore": ns[0].mm, "stroke": ns[1].mm}
        if first and "rod" not in first:
            first["rod"] = SIZES[int(nearest(first["bore"], SIZES))][0][1]
            first = {k: first[k] for k in ("bore", "rod", "stroke") if k in first}
        typed = {**first, **typed}
        if not typed:
            return Typed(self.settle(o).s, "") if o != s else Typed(s, self.hint())
        if "stroke" in typed and "out" not in typed:
            o["out"] = min(o["out"], max(typed["stroke"], 0))
        t = self.with_(o, **typed)
        return Typed(t.s, say(t.note, unused(ns, 3)))

    def hint(self):
        return "Type bore / rod x stroke: 80/45 x 500"

    def text(self, s):
        return f"{s['bore']}/{s['rod']} x {num(s['stroke'])}, {num(s['out'])} out, {s['ends']}"

    def notes(self, s):
        a, what = self.reach(dict(s, out=0)), "Face to tip" if s["ends"] == "flange" else "Pin to pin"
        return f"{what} {num(round(a, 1))} … {num(round(a + s['stroke'], 1))} mm, now {num(round(a + s['out'], 1))}"

    # -- where things are along z
    @staticmethod
    def rear(s):
        """The rear face of the barrel."""
        return 0.0 if s["ends"] == "flange" else SIZES[s["bore"]][16]

    def shoulder(self, s):
        """Where the rod stops being round and its thread starts."""
        return self.rear(s) + SIZES[s["bore"]][6] + s["stroke"] + s["out"]

    def reach(self, s):
        """From the foot's pin (or the flange) to the rod's pin (or its tip)."""
        ln = THREAD[s["rod"]][1]
        return self.shoulder(s) + ln + (0 if s["ends"] == "flange" else SIZES[s["bore"]][15])

    def pins(self, s) -> tuple:
        """((at, along) of the foot's pin, of the rod's), () for one on a flange. For balls: the balls' middles."""
        return () if s["ends"] == "flange" else (((0, 0, 0), (1, 0, 0)), ((0, 0, self.reach(s)), (1, 0, 0)))

    def drawn(self, s, points):
        """Between two pins: a third of the stroke out, as far as whole strokes let it."""
        from .shapes import T as at
        a, b = points[0], points[-1]
        d = math.dist(a, b)
        if d < 1e-6:
            return Typed(s, "The two points lie on top of each other"), at(*a)
        frame, bare = along(a, [q - p for p, q in zip(a, b)]), self.reach(dict(s, stroke=0, out=0))
        stroke = math.floor((d - bare) / (4 / 3) / 5) * 5
        if stroke < 5:
            return Typed(self.settle(dict(s, stroke=5, out=0)).s, f"Too short for bore {s['bore']}: it needs {num(math.ceil(bare + 5))} mm between its pins"), frame
        t = self.settle(dict(s, stroke=min(stroke, 6000), out=min(max(d - bare - stroke, 0), 6000)))
        return Typed(t.s, say(t.note, "" if abs(self.reach(t.s) - d) < 0.01 else f"The longest one reaches {num(round(self.reach(t.s)))} mm")), frame

    def arrows(self, s):
        x = SIZES[s["bore"]]
        zh = self.shoulder(s) - s["out"] - x[5]
        return [Arrow("out", (0, 0, self.reach(s) + (0 if s["ends"] == "flange" else x[15])), (0, 0, 1), s["out"], 1.0, "Out"),
                Arrow("stroke", (0, -x[1] / 2, zh), (0, 0, 1), s["stroke"], 1.0, "Stroke"), Arrow("bore", (x[1] / 2, 0, zh - 10), (1, 0, 0), s["bore"], 1.5, "Bore")]

    def joints(self, s):
        return [Joint("stroke", "Rod", (0, 0, self.reach(s)), (0, 0, 1), "SLIDE", low=-s["out"], high=s["stroke"] - s["out"])]

    def _eye(self, s, z, side):
        """An eye at ``z``, its neck towards ``side`` (+1: up): (pieces of the eye, the ball's)."""
        x = SIZES[s["bore"]]
        ew, cd, mr, lp = x[13:17]
        if s["ends"] == "balls":
            rb = 0.72 * cd
            hole, mr, wide = 0.985 * rb, min(1.36 * rb, 0.97 * lp), 0.62 * ew
        else:
            rb, hole, wide = 0, cd / 2, ew
        end = lp + 1.5 if side > 0 else mr + 1.5
        w = min(0.97 * mr, 0.45 * x[1])
        a = math.degrees(math.asin(w / mr))
        c = mr * math.cos(math.radians(a))
        m = T(0, 0, z) @ np.array(((0, 0, 1.0, 0), (0, side, 0, 0), (-side, 0, 0, 0), (0, 0, 0, 1)))         # x of the outline away from the neck
        eye = [Plate([arc((0, 0), mr, a - 180, 180 - a), line((-c, w), (-end, w)), line((-end, w), (-end, -w)), line((-end, -w), (-c, -w))],
                     -wide / 2, wide / 2, holes=[(0, 0, hole)], m=m)]
        if not rb:
            return eye, []
        h = min(ew / 2, 0.80 * rb)
        b = math.degrees(math.asin(h / rb))
        r = rb * math.cos(math.radians(b))
        bore = min(cd / 2, 0.9 * r)
        return eye, [Turn([line((bore, -h), (r, -h)), arc((0, 0), rb, -b, b), line((r, h), (bore, h)), line((bore, h), (bore, -h))], m=T(0, 0, z) @ ACROSS)]

    def parts(self, s):
        bore, d, ends = s["bore"], s["rod"], s["ends"]
        _rods, e, y, pj, port, wf, zj, to, fb, rr, uo, f, ve, ew, cd, mr, lp, tg, tie = SIZES[bore]
        z0, zs = self.rear(s), self.shoulder(s)
        zh = zs - s["out"] - wf                                          # the front face of the front head
        rear = zj - y - pj                                               # the rear port from the rear face
        hc, hh = 2 * rear, y - wf + rear
        zt = zh - hh                                                     # the tube runs from the rear head to here
        ro = min(bore / 2 + 0.07 * bore + 3, tg / math.sqrt(2) - tie / 2 - 0.5)
        sq = lambda q: poly(*[(i * q / 2, j * q / 2, 0.05 * q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        tube = [Turn(poly((bore / 2, z0 + hc - 1), (ro, z0 + hc - 1), (ro, zt + 1), (bore / 2, zt + 1)))]
        gl = min(0.40 * e, 0.5 * d + 0.09 * bore + 3, tg / 2 - 0.1 * tie)  # the gland round the rod
        heads_ = [Plate(sq(e), z0, z0 + hc), Plate(sq(e), zt, zh, inner=[circle(d / 2 + 0.15)]),
                  Turn(poly((d / 2 + 0.12, zh - 2), (gl, zh - 2), (gl, zh + 0.8 * ve, 1), (d / 2 + 0.12, zh + 0.8 * ve)))]
        if ends == "flange":
            heads_.append(Plate(poly((-uo / 2, -0.51 * e, 0.05 * e), (uo / 2, -0.51 * e, 0.05 * e), (uo / 2, 0.51 * e, 0.05 * e), (-uo / 2, 0.51 * e, 0.05 * e)), 0 - 0.02, f,
                                holes=[(i * to / 2, j * rr / 2, fb / 2) for i in (-1, 1) for j in (-1, 1)]))
        eye0, ball0 = self._eye(s, 0, 1) if ends != "flange" else ([], [])
        corner = [(i * tg / 2, j * tg / 2) for i in (-1, 1) for j in (-1, 1)]
        rods = [Copies([Turn(poly((0, z0 + hc - 1), (tie / 2, z0 + hc - 1), (tie / 2, zt + 1), (0, zt + 1)))], [T(*q) for q in corner])]
        nut = lambda z, sg: Copies([Plate(hexagon(1.55 * tie), 0, 0.75 * tie), Turn(poly((0, 0), (tie / 2, 0), (tie / 2, 1.05 * tie), (0, 1.05 * tie)))],
                                   [T(*q, z) @ (np.eye(4) if sg > 0 else R("x", 180)) for q in corner])
        nuts = [nut(zh, 1)] + ([nut(z0, -1)] if ends != "flange" else [])
        fit = Copies([Plate(hexagon(1.45 * port), -1, 0.55 * port), Turn(poly((0, 0), (0.5 * port, 0), (0.5 * port, 1.0 * port), (0.36 * port, 1.05 * port), (0.36 * port, 1.35 * port), (0, 1.35 * port)))],
                     [T(0, e / 2, z) @ R("x", -90) for z in (z0 + rear, z0 + zj + s["stroke"] - y)])
        zp = z0 + hc + 1 + s["out"]                                      # the piston
        lp_ = 0.86 * (zj - wf - hh - hc)
        rod = [Turn(poly((0, zp), (bore / 2 - 0.15, zp), (bore / 2 - 0.15, zp + lp_), (d / 2, zp + lp_), (d / 2, zs - 0.04 * d), (0.46 * d, zs), (0, zs)))]
        th, ln = THREAD[d]
        zr = self.reach(s)
        if ends == "flange":
            end = [Turn(poly((0, zs - 1), (th / 2, zs - 1), (th / 2, zr - 0.08 * th), (0.42 * th, zr), (0, zr))), Plate(hexagon(1.5 * th), zs + 0.2 * ln, zs + 0.2 * ln + 0.5 * th)]
            ball1 = []
        else:
            boss = min(max(0.75 * th, 0.62 * d), 0.49 * e)
            end, ball1 = self._eye(s, zr, -1)
            end = [*end, Turn(poly((0, zs + 0.06 * ln), (boss, zs + 0.06 * ln), (boss, zs + 0.72 * ln, 0.1 * ln), (min(boss, 0.92 * mr, 0.55 * ew), zs + ln + 0.05 * mr), (0, zs + ln + 0.05 * mr))),
                   Turn(poly((0, zs - 1), (th / 2, zs - 1), (th / 2, zs + 0.2 * ln), (0, zs + 0.2 * ln)))]
        made = {"Barrel": {"Tube": ("barrel", tube), "Heads": ("barrel", [*heads_, *eye0]), "Tie rods": ("machined", rods), "Nuts": ("bolts", nuts), "Fittings": ("bolts", [fit])},
                "Rod": {"Rod": ("rod", rod), "Rod end": ("end", end)}}
        if ball0:
            made["Barrel"]["Ball"], made["Rod"]["Ball"] = ("ball", ball0), ("ball", ball1)
        return made


KINDS = (Hydraulic(),)
