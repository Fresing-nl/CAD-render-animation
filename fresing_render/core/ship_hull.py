"""An invented work vessel's hull (task 0638; no Blender): one function for the vessel deck, the vessel moored at the
quay and, later, the ship in the drydock (task 0641).

    h = Hull(length=76, beam=18)                      # metres; the bow at -x, the working deck at z = 0
    h.shapes()            -> Loft / Quad / Tube shapes: bottom paint, boot-top, side, bulwark, rubbing strake, decks
    h.house(...)          -> the superstructure on the forecastle
    h.marks(...)          -> name, port, draught marks, load line, anchor pockets, scuppers (task 0815; in ``shapes``)
    h.foredeck_gear()     -> windlass, bitts, hatch, vents
    h.outline(z)          -> the closed waterline at a height, anticlockwise (hull foam, vessel motion)
    h.half_beam(x, z)     -> half the breadth there

Nothing here is a real vessel: ordinary proportions of an offshore work vessel (length / beam 4 … 5), a raised
forecastle with the house on it, a flat working deck, a raked bow that flares out, a transom stern, a flat run under
the stern. Coordinates: x along the ship, +z up, the working deck at z = 0, the side paint above the water, the red
bottom below it. ``bow`` = -1: the bow points to -x (as the sea's wake expects), +1: to +x.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

MATS = {"side": "hull_sea", "bottom": "hull_red_sea", "boot": "hull_boot", "deck": "deck_sea", "white": "ship_white",
        "glass": "glass_dark", "steel": "bollard", "rail": "rail_yellow", "rubber": "rubber", "raft": "raft",
        "orange": "lifeboat", "funnel": "funnel", "mast": "ship_white", "mark": "line_white", "window": "ship_glass",
        "dark": "bollard"}
NAME, PORT = "VELDERIN", "HAVENMOND"          # invented (task 0815): no ship and no town of these names is meant
SCUPPER = 6.0                                 # m between the scuppers; the paint's rust streaks hang under them
SCUPPER_AT = 3.0                              # ... at x = 3, 9, 15 … in the surroundings' frame

# strokes of the painted letters and figures in a cell 0.62 wide, 1 high (straight lines: a stencil)
_STROKES = {
    "A": "00 39 60 , 13 53", "D": "00 09 49 67 62 40 00", "E": "60 00 09 69 , 05 45", "H": "00 09 , 60 69 , 05 65",
    "I": "30 39", "L": "09 00 60", "M": "00 09 34 69 60", "N": "00 09 60 69", "O": "10 01 08 19 59 68 61 50 10",
    "R": "00 09 59 68 66 55 05 , 35 60", "V": "09 30 69",
    "0": "10 01 08 19 59 68 61 50 10", "1": "18 39 30", "2": "08 19 59 68 66 01 00 60", "3": "09 59 68 66 55 25 , 55 64 61 50 00",
    "4": "49 02 62 , 49 40", "5": "69 09 05 55 64 61 50 00", "6": "59 19 08 01 10 50 61 64 55 05", "7": "09 69 20",
    "8": "10 01 04 15 55 66 68 59 19 08 06 15 , 55 64 61 50 10", "9": "10 50 61 68 59 19 08 05 14 64"}


def _smooth(a: float, b: float, v: float) -> float:
    if a == b:
        return 1.0 if v >= b else 0.0
    t = min(1.0, max(0.0, (v - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


@dataclass
class Hull:
    length: float = 76.0
    beam: float = 18.0
    depth: float = 8.0              # keel to the working deck
    freeboard: float = 3.0          # the working deck above the water
    stern_x: float = 0.0            # where the transom stands (bow = -1: the ship lies on the -x side of it)
    y: float = 0.0
    z: float = 0.0                  # height of the working deck
    bow: int = -1
    foredeck: float = 2.6           # the forecastle deck above the working deck
    fore_from: float = 0.55         # share of the length where the forecastle begins (from the stern)
    coaming: float = 0.35           # the side's low edge along the working deck
    bulwark: float = 1.15           # its height round the forecastle

    # ---- the form: s = metres from the transom towards the bow, z = metres above the working deck ----

    @property
    def draught(self) -> float:
        return self.depth - self.freeboard

    @property
    def fore_s(self) -> float:
        return self.length * self.fore_from

    def stem(self, z: float) -> float:
        """Where the bow's edge is at this height (metres from the transom): raked above the water, upright below."""
        rake = min(0.10 * self.length, 0.5 * self.beam)
        top = self.foredeck + self.bulwark
        t = min(1.0, max(0.0, (z + self.freeboard) / (top + self.freeboard)))
        fore = min(1.0, max(0.0, -(z + self.freeboard) / max(self.draught, 0.1)))
        return self.length - rake * (1.0 - t) - 0.25 * rake * fore * fore

    def half_at(self, s: float, z: float) -> float:
        """Half the breadth ``s`` metres from the transom at height ``z``."""
        full = self.beam / 2
        end = self.stem(z)
        up = min(1.0, max(0.0, (z + self.freeboard) / (self.foredeck + self.freeboard)))       # 0 at the water
        entrance = self.beam * (1.75 - 0.55 * up)                  # fine at the water, full at the deck: the flare
        s0 = end - entrance
        k = 1.0
        if s >= end:
            return 0.0
        if s > s0:
            u = (s - s0) / entrance
            k = (1.0 - u ** (1.9 + 0.5 * up)) ** (1.0 - 0.32 * up)
        run = 0.16 * self.length                                    # a little narrower at the transom
        if s < run:
            k *= 1.0 - (0.05 + 0.03 * (1.0 - up)) * (1.0 - s / run) ** 2
        return full * k

    def keel(self, s: float) -> float:
        """Height of the bottom (above the working deck: negative): the flat run rises under the stern."""
        run = 0.26 * self.length
        lift = 0.0 if s >= run else (1.0 - s / run) ** 1.6 * self.draught * 0.86
        return -self.depth + lift

    def edge(self, s: float) -> float:
        """The side's upper edge: a low coaming along the working deck, sweeping up to the forecastle's bulwark."""
        up = _smooth(self.fore_s - 0.35 * self.beam, self.fore_s, s)
        sheer = 0.9 * _smooth(self.fore_s, self.length, s) ** 1.5
        return self.coaming + up * (self.foredeck + self.bulwark - self.coaming) + sheer

    def world(self, s: float, half: float, z: float) -> tuple:
        return (self.stern_x + self.bow * s, self.y + half, self.z + z)

    def half_beam(self, x: float, z: float) -> float:
        return self.half_at((x - self.stern_x) * self.bow, z - self.z)

    def s_of(self, x: float) -> float:
        return (x - self.stern_x) * self.bow

    @property
    def middle(self) -> tuple[float, float]:
        """The waterline's middle (x, y)."""
        return self.stern_x + self.bow * self.stem(-self.freeboard) / 2, self.y

    @property
    def water_length(self) -> float:
        return self.stem(-self.freeboard)

    def _stations(self, end: float, extra=()) -> list[float]:
        """Metres from the transom to ``end``: close together where the form turns."""
        ks = [i / 6 * 0.26 for i in range(7)] + [0.35, 0.45, 0.52]
        s0 = end - 1.75 * self.beam
        out = {round(k * self.length, 4) for k in ks if k * self.length < s0}
        n = 18
        out |= {round(s0 + (end - s0) * (1.0 - (1.0 - i / n) ** 1.5), 4) for i in range(n + 1)}
        a = self.fore_s - 0.35 * self.beam
        out |= {round(a + i / 8 * 0.35 * self.beam, 4) for i in range(9)}
        out |= {round(v, 4) for v in extra}
        return sorted(v for v in out if 0.0 <= v <= end + 1e-6)

    def outline(self, z: float | None = None, step: int = 1) -> list[tuple[float, float]]:
        """The closed outline at height ``z`` (default: the water), anticlockwise seen from above."""
        zz = -self.freeboard if z is None else z - self.z
        end = self.stem(zz)
        run = [(s, self.half_at(s, zz)) for s in self._stations(end)[::step]]
        if run[-1][0] < end:
            run.append((end, 0.0))
        side = [(s, h) for s, h in run if h > 1e-6]
        pts = [self.world(s, h, 0)[:2] for s, h in side] + [self.world(end, 0.0, 0)[:2]]
        pts += [self.world(s, -h, 0)[:2] for s, h in reversed(side)]
        area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
        return pts if area > 0 else pts[::-1]

    # ---- the shapes --------------------------------------------------------------------------------------------

    def _section(self, k: float) -> list[list[tuple]]:
        """One section of the starboard side, ``k`` = 0 (transom) … 1 (stem): per band its points keel → edge.

        The same ``k`` lies at another x per height (the raked bow), so the last section is the stem itself."""
        end0 = self.stem(self.edge(self.length))
        s_top = k * end0

        def at(z):                                                  # metres from the transom at this height
            return k * self.stem(z)

        wl = -self.freeboard
        keel = self.keel(s_top)
        low, boot = wl + 0.38, wl + 0.75                 # a hand of red shows above the water
        r = min(1.7, 0.45 * (low - keel))
        bottom = []
        hb = self.half_at(at(keel), keel)
        for y in (0.0, 0.55):
            bottom.append((at(keel), max(0.0, hb - r) * y / 0.55 if y else 0.0, keel))
        for a in range(1, 6):
            ang = a / 5 * math.pi / 2
            z = keel + r * (1.0 - math.cos(ang))
            bottom.append((at(z), max(0.0, self.half_at(at(z), z) - r * (1.0 - math.sin(ang))
                                      * min(1.0, hb / max(r, 0.01))), z))
        for i in range(1, 4):
            z = (keel + r) + (low - keel - r) * i / 3
            bottom.append((at(z), self.half_at(at(z), z), z))
        band = [(at(z), self.half_at(at(z), z), z) for z in (low, boot)]
        top = self.edge(s_top)
        side = []
        for i in range(8):
            z = boot + (top - boot) * i / 7
            side.append((at(z), self.half_at(at(z), z), z))
        return [bottom, band, side]

    def shapes(self, mats: dict | None = None, deck: bool = True) -> list:
        """The hull, its two decks and what is on its edge."""
        from .surroundings import Loft, Quad, Tube
        m = {**MATS, **(mats or {})}
        end0 = self.stem(self.edge(self.length))
        ks = [s / end0 for s in self._stations(end0)]
        ks[-1] = 1.0
        rows = [self._section(k) for k in ks]
        out = []
        for b, name in enumerate(("bottom", "boot", "side")):
            for port in (1, -1):
                rings = [[self.world(s, port * h, z) for s, h, z in row[b]] for row in rows]
                if port * self.bow < 0:                             # both sides face outwards
                    rings = rings[::-1]
                out.append(Loft(m[name], rings, closed=False, smooth=True))
            sec = rows[0][b]                                         # the transom
            for (s0, h0, z0), (s1, h1, z1) in zip(sec, sec[1:]):
                q = [self.world(s0, -h0, z0), self.world(s0, h0, z0), self.world(s1, h1, z1), self.world(s1, -h1, z1)]
                if z1 - z0 > 1e-6:
                    out.append(Quad(m[name], tuple(q if self.bow < 0 else q[::-1])))
        # the inside of the bulwark and its cap rail
        thick = 0.14
        for port in (1, -1):
            inner, cap = [], []
            for k in ks:
                s = k * end0
                top = self.edge(s)
                floor = self.foredeck if s >= self.fore_s else 0.0
                st, sf = k * self.stem(top), k * self.stem(floor)
                ht, hf = self.half_at(st, top), self.half_at(sf, floor)
                inner.append([self.world(sf, port * max(0.0, hf - thick), floor - 0.02),
                              self.world(st, port * max(0.0, ht - thick), top)])
                cap.append([self.world(st, port * max(0.0, ht - thick - 0.05), top - 0.03),
                            self.world(st, port * (ht + 0.05), top - 0.03),
                            self.world(st, port * (ht + 0.05), top + 0.05),
                            self.world(st, port * max(0.0, ht - thick - 0.05), top + 0.05)])
            out.append(Loft(m["white"], inner[::-1] if port * self.bow > 0 else inner, closed=False, smooth=False))
            out.append(Loft(m["side"], cap, closed=True, caps=True, smooth=False))
        # a rubbing strake along the sides
        z = -0.55
        last = None
        for s in [v for v in self._stations(self.fore_s + 0.4 * self.beam)]:
            h = self.half_at(s, z)
            if last is not None:
                for port in (1, -1):
                    out.append(Tube(m["rubber"], self.world(last[0], port * last[1], z), self.world(s, port * h, z),
                                    0.14, 8))
            last = (s, h)
        out += self.marks(m)
        if deck:
            out += self.decks(m)
        return out

    def decks(self, m: dict) -> list:
        """The working deck, the forecastle deck and the step between them."""
        from .surroundings import Quad
        out = []
        low = [s for s in self._stations(self.fore_s) if s < self.fore_s - 1e-3] + [self.fore_s]
        end = self.stem(self.foredeck) - 0.05
        high = [self.fore_s] + [s for s in self._stations(end) if s > self.fore_s + 1e-3]
        for run, z in ((low, 0.0), (high, self.foredeck)):
            for a, b in zip(run, run[1:]):
                ha, hb = (max(0.02, self.half_at(v, z) - 0.02) for v in (a, b))
                q = [self.world(a, -ha, z), self.world(b, -hb, z), self.world(b, hb, z), self.world(a, ha, z)]
                out.append(Quad(m["deck"], tuple(q if self.bow > 0 else q[::-1])))
        h = self.half_at(self.fore_s, 0.0) - 0.02                   # the forecastle's front to the working deck
        q = [self.world(self.fore_s, -h, 0.0), self.world(self.fore_s, h, 0.0),
             self.world(self.fore_s, h, self.foredeck), self.world(self.fore_s, -h, self.foredeck)]
        out.append(Quad(m["white"], tuple(q[::-1] if self.bow > 0 else q)))
        return out

    # ---- what is painted and fitted on the side (task 0815) --------------------------------------------------------

    def _skin(self, x: float, z: float, port: int, off: float = 0.012) -> tuple:
        """The point on the ship's side at world ``x`` and ``z`` metres above the working deck, ``off`` outside it."""
        h = self.half_at((x - self.stern_x) * self.bow, z)
        return (x, self.y + port * (h + off), self.z + z)

    def _text(self, mat, text: str, x: float, z: float, height: float, port: int, bold: float = 0.17) -> list:
        """Letters on the side, read from outside; ``x``: the text's middle, ``z``: its foot. ``port`` 0: the transom."""
        from .surroundings import Loft, Quad
        out = []
        step = 0.86 * height
        ahead = -port if port else -self.bow                       # which way the text runs, seen from outside
        w = bold * height / 2
        for i, ch in enumerate(text):
            left = (i - len(text) / 2) * step + 0.12 * height
            for run in _STROKES.get(ch, "").split(","):
                pts = [(left + int(q[0]) / 9 * 0.93 * height, int(q[1]) / 9 * height) for q in run.split()]
                for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                    d = math.hypot(u1 - u0, v1 - v0)
                    a, b = (u1 - u0) / d * w, (v1 - v0) / d * w
                    quad = [(u0 - a - b, v0 - b + a), (u0 - a + b, v0 - b - a), (u1 + a + b, v1 + b - a), (u1 + a - b, v1 + b + a)]
                    if port:                                       # (long strokes in pieces: the side is hollow under them)
                        n = max(1, math.ceil(d / 0.25))
                        rows = [[tuple(p + (q - p) * k / n for p, q in zip(quad[i], quad[j])) for i, j in ((0, 3), (1, 2))]
                                for k in range(n + 1)]
                        out.append(Loft(mat, [[self._skin(x + ahead * u, z + v, port, 0.015) for u, v in row] for row in rows],
                                        closed=False, smooth=False))
                    else:
                        back = self.stern_x - self.bow * 0.012
                        out.append(Quad(mat, tuple((back, self.y + ahead * u, self.z + z + v) for u, v in quad)))
        return out

    def marks(self, m: dict) -> list:
        """Name and port, draught marks, the load line, anchors in their pockets, scuppers and freeing ports."""
        from .surroundings import Loft, Quad, Tube
        out = []
        wl = -self.freeboard

        def x_of(s):
            return self.stern_x + self.bow * s
        size = min(1.0, 0.055 * self.beam)
        for port in (-1, 1):
            out += self._text(m["mark"], NAME, x_of(self.stem(self.foredeck) - 0.62 * self.beam), self.foredeck - 0.75,
                              size, port)
            # draught marks (metres, a figure every 0.4 m) at the bow and at the stern
            for s in (self.stem(wl) - 0.16 * self.beam, 0.03 * self.length):
                z = math.ceil((self.draught - 0.3) / 0.4) * 0.4 - self.depth
                while z < min(-0.95, wl + 2.4):
                    out += self._text(m["mark"], f"{(z + self.depth) * 10:.0f}", x_of(s), z, 0.2, port)
                    z += 0.4
            # the load line amidships: a ring with a line through it, and its ladder of short lines
            cx, cz, n = x_of(0.45 * self.length), wl + 1.25, 18
            for i in range(n):
                a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                out.append(Quad(m["mark"], tuple(self._skin(cx + r * math.cos(q), cz + r * math.sin(q), port)
                                                 for r, q in ((0.24, a), (0.30, a), (0.30, b), (0.24, b)))))

            def bar(x0, x1, z, t=0.05):
                out.append(Quad(m["mark"], tuple(self._skin(x, zz, port) for x, zz in ((x0, z), (x1, z), (x1, z + t), (x0, z + t)))))
            bar(cx - 0.45, cx + 0.45, cz - 0.025)
            for k in range(4):
                bar(cx + 0.85, cx + 1.1, cz - 0.40 + 0.2 * k, 0.03)
            # scuppers: a slot just under the deck's edge, the forecastle's under its own deck
            first = min(x_of(0.02 * self.length), x_of(0.93 * self.length))
            last = max(x_of(0.02 * self.length), x_of(0.93 * self.length))
            x = math.ceil((first - SCUPPER_AT) / SCUPPER) * SCUPPER + SCUPPER_AT
            while x < last:
                z = (self.foredeck if self.s_of(x) > self.fore_s else 0.0) - 0.16
                out.append(Quad(m["dark"], tuple(self._skin(xx, zz, port) for xx, zz in
                                                 ((x - 0.16, z - 0.05), (x + 0.16, z - 0.05), (x + 0.16, z + 0.05), (x - 0.16, z + 0.05)))))
                x += SCUPPER
            # the anchor: a round pocket with a raised rim, its shank up the hawse pipe, the flukes against the side
            ax, az, r = x_of(self.stem(1.2) - 0.36 * self.beam), min(1.1, 0.5 * self.foredeck), 0.045 * self.beam

            def ring(rad, off):
                return [self._skin(ax + rad * math.cos(2 * math.pi * i / 16), az + rad * math.sin(2 * math.pi * i / 16), port, off)
                        for i in range(16)]
            out.append(Loft(m["side"], [ring(1.22 * r, -0.02), ring(1.18 * r, 0.13), ring(0.98 * r, 0.15), ring(0.95 * r, 0.02)],
                            closed=True, caps=False, smooth=False))
            out.append(Loft(m["dark"], [ring(0.97 * r, 0.02), ring(0.5 * r, 0.02), ring(0.02 * r, 0.02)], closed=True, caps=False, smooth=False))
            grey = m["steel"]
            out.append(Tube(grey, self._skin(ax, az - 0.5 * r, port, 0.20), self._skin(ax, az + 0.75 * r, port, 0.12), 0.11 * r, 8))
            out.append(Tube(grey, self._skin(ax - 0.62 * r, az - 0.55 * r, port, 0.2), self._skin(ax + 0.62 * r, az - 0.55 * r, port, 0.2),
                            0.17 * r, 8))
            for d in (-1, 1):
                out.append(Tube(grey, self._skin(ax + d * 0.58 * r, az - 0.55 * r, port, 0.22),
                                self._skin(ax + d * 0.74 * r, az + 0.42 * r, port, 0.22), 0.12 * r, 6))
        out += self._text(m["mark"], NAME, 0.0, -1.25, 0.62, 0)
        out += self._text(m["mark"], PORT, 0.0, -1.95, 0.40, 0)
        return out

    # ---- the house --------------------------------------------------------------------------------------------------

    @property
    def house_s(self) -> float:
        return self.fore_s + 1.7                        # a walkway aft of the house, for its doors and stairs

    @property
    def house_long(self) -> float:
        return min(0.52 * (self.stem(self.foredeck) - self.fore_s), 15.0)

    def _wall(self, m: dict, a: tuple, b: tuple, z0: float, z1: float, openings: list, detailed: bool) -> list:
        """A wall from a to b (x, y; the inside on the left) between two heights above the working deck, with
        ``openings`` (from, to, low, high, "window" | "door") set back in it."""
        from .surroundings import Box, Loft, Quad
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = uy, -ux                                            # outwards
        out = []

        def p(u, z, d=0.0):
            return (a[0] + ux * u + nx * d, a[1] + uy * u + ny * d, self.z + z)

        def quad(mat, u0, u1, za, zb, d=0.0):
            if u1 - u0 > 1e-4 and zb - za > 1e-4:
                out.append(Quad(mat, (p(u0, za, d), p(u1, za, d), p(u1, zb, d), p(u0, zb, d))))
        last = 0.0
        for u0, u1, za, zb, kind in sorted(openings):
            if u0 < last + 0.05 or u1 > L - 0.05:
                continue
            quad(m["white"], last, u0, z0, z1)
            quad(m["white"], u0, u1, z0, za)
            quad(m["white"], u0, u1, zb, z1)
            deep = -0.13 if kind == "window" else -0.07
            for (ua, zc), (ub, zd) in (((u0, za), (u1, za)), ((u1, za), (u1, zb)), ((u1, zb), (u0, zb)), ((u0, zb), (u0, za))):
                out.append(Quad(m["white"], (p(ua, zc), p(ub, zd), p(ub, zd, deep), p(ua, zc, deep))))
            quad(m["window"] if kind == "window" else m["white"], u0, u1, za, zb, deep)
            if detailed:                                             # the frame, a hand proud of the wall
                out.append(Loft(m["frame"] if "frame" in m else m["white"],
                                [[p(u0 - g, za - g, d), p(u1 + g, za - g, d), p(u1 + g, zb + g, d), p(u0 - g, zb + g, d)]
                                 for g, d in ((0.07, 0.0), (0.07, 0.05), (0.0, 0.05), (0.0, 0.0))], closed=True, caps=False, smooth=False))
            if kind == "door":
                c = p(u0 + 0.12, 0.0, deep + 0.04)
                out.append(Box(m["dark"], c[0], c[1], self.z + (za + zb) / 2, 0.16, 0.05, 0.05, math.atan2(uy, ux)))
                c = p((u0 + u1) / 2, 0.0, deep + 0.012)
                out.append(Box(m["window"], c[0], c[1], self.z + zb - 0.62, 0.26, 0.02, 0.26, math.atan2(uy, ux)))
            last = u1
        quad(m["white"], last, L, z0, z1)
        return out

    def _rail(self, m: dict, pts: list, z: float, step: float = 1.6) -> list:
        """A white rail with two bars along corner points (x, y)."""
        from .surroundings import Beam
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for dz in (0.35, 0.7, 1.05):
                out.append(Beam(m["white"], (x0, y0, self.z + z + dz), (x1, y1, self.z + z + dz), 0.045, 0.045))
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
            for i in range(n + 1):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                out.append(Beam(m["white"], (x, y, self.z + z), (x, y, self.z + z + 1.05), 0.05, 0.05))
        return out

    def _stairs(self, m: dict, s: float, y0: float, y1: float, za: float, zb: float, w: float = 0.8) -> list:
        """An outside stair across the ship, along a wall: from y0 at height za up to y1 at height zb."""
        from .surroundings import Beam, Box
        out = []
        x = self.world(s, 0, 0)[0]
        for d in (-w / 2, w / 2):
            out.append(Beam(m["white"], (x + d, self.y + y0, self.z + za), (x + d, self.y + y1, self.z + zb), 0.05, 0.22))
            out.append(Beam(m["white"], (x + d, self.y + y0, self.z + za + 1.0), (x + d, self.y + y1, self.z + zb + 1.0), 0.045, 0.045))
            for t in (0.0, 0.5, 1.0):
                yy, zz = self.y + y0 + (y1 - y0) * t, self.z + za + (zb - za) * t
                out.append(Beam(m["white"], (x + d, yy, zz), (x + d, yy, zz + 1.0), 0.045, 0.045))
        n = max(3, int((zb - za) / 0.24))
        for i in range(1, n):
            t = i / n
            out.append(Box(m["steel"], x, self.y + y0 + (y1 - y0) * t, self.z + za + (zb - za) * t, w, 0.24, 0.03))
        return out

    def house(self, detailed: bool = True, levels: int = 3, mats: dict | None = None) -> list:
        """The superstructure on the forecastle (task 0815: windows and doors set back in the walls, outside stairs,
        the bridge with its wings, lifeboats, funnels with grilles, a mast with radar and lights)."""
        from .props_detail import rbox
        from .surroundings import Beam, Box, Loft, Quad, Sphere, Tube
        m = {**MATS, **(mats or {})}
        out = []
        aft = -self.bow                                              # which way the stern is, in x
        z = self.foredeck
        s0, long = self.house_s, self.house_long
        wide = self.beam - 2.4

        def box(mat, sa, sb, w, z0, h, y=0.0):
            x0, x1 = self.world(sa, 0, 0)[0], self.world(sb, 0, 0)[0]
            out.append(Box(mat, (x0 + x1) / 2, self.y + y, self.z + z0, abs(x1 - x0), w, h))
        shelf = []                                                   # per level: (after end, fore end, width, its floor)
        for lv in range(levels):
            top = lv == levels - 1
            sa = s0 + 1.15 * lv
            sb = s0 + long - 1.0 * lv - (0.6 if top else 0.0)
            w = min(wide - 1.1 * lv, 2 * self.half_at(sb, self.foredeck) - 1.2)
            h = 2.75
            shelf.append((sa, sb, w, z))
            xs = sorted((self.world(sa, 0, 0)[0], self.world(sb, 0, 0)[0]))
            y0, y1 = self.y - w / 2, self.y + w / 2
            for a, b, end in (((xs[0], y0), (xs[1], y0), 0), ((xs[1], y0), (xs[1], y1), 1), ((xs[1], y1), (xs[0], y1), 0),
                              ((xs[0], y1), (xs[0], y0), -1)):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                holes = []
                if top:                                              # the bridge: a band of windows all round
                    n = max(3, int(L / 1.55))
                    pitch = (L - 0.36) / n
                    holes = [(0.18 + i * pitch + 0.07, 0.18 + (i + 1) * pitch - 0.07, z + 1.0, z + 2.2, "window") for i in range(n)]
                else:
                    n = max(1, int((L - 1.4) / 2.0))
                    pitch = (L - 1.4) / n
                    for i in range(n):
                        u = 0.7 + (i + 0.5) * pitch
                        if end == aft and i in (n // 3, n - 1 - n // 3) and n > 4 or end == 0 and i == n // 2 and lv == 0:
                            holes.append((u - 0.42, u + 0.42, z + 0.18, z + 2.12, "door"))
                        else:
                            holes.append((u - 0.38, u + 0.38, z + 1.12, z + 1.98, "window"))
                out += self._wall(m, a, b, z, z + h, holes, detailed)
            z += h
            if top:
                box(m["white"], sa - 0.55, sb + 0.8, w + 1.1, z, 0.16)
                z += 0.16
            else:                                                    # the deck above, a little wider than its walls
                box(m["white"], sa - 0.95, sb + 0.35, w + 0.7, z, 0.10)
                z += 0.10
                if detailed:
                    a, b = self.world(sa - 0.88, 0, 0)[0], self.world(sb + 0.28, 0, 0)[0]
                    yy = w / 2 + 0.28
                    out += self._rail(m, [(b, self.y - yy), (a, self.y - yy), (a, self.y + yy), (b, self.y + yy)], z)
        roof = z
        # the bridge's wings: a floor out to the ship's side with a solid front
        sa, sb, w, zf = shelf[-1]
        reach = min(self.half_at(sb, self.foredeck), self.beam / 2) - 0.25
        for port in (-1, 1):
            yin, yout = port * w / 2, port * reach
            mid, wid = (yin + yout) / 2, abs(yout - yin)
            s1, s2 = sb - 3.6, sb - 0.6
            box(m["white"], s1, s2, wid, zf - 0.12, 0.12, mid)
            box(m["white"], s1, s2, 0.07, zf, 1.1, yout)
            box(m["white"], s2 - 0.07, s2, wid, zf, 1.1, mid)
            for d in (s1 + 0.3, s2 - 0.3):                            # knees under it
                a = self.world(d, port * (w / 2 + 0.5), zf - 1.5)
                b = self.world(d, port * (reach - 0.5), zf - 0.15)
                out.append(Beam(m["white"], a, b, 0.09, 0.16))
            if detailed:                                              # the side light on the wing's outside: red / green
                a = self.world(s2 - 0.7, port * (reach + 0.06), zf + 0.5)
                out.append(Box("cabinet_red" if port * self.bow > 0 else "container_green", a[0], a[1], a[2], 0.5, 0.08, 0.35))
        # outside stairs: from the working deck to the forecastle, and from deck to deck behind the house
        front = self.fore_s - 0.5
        out += self._stairs(m, front, 0.10 * self.beam, 0.10 * self.beam + 2.6, 0.0, self.foredeck)
        for lv in range(levels - 1):
            sa, _sb, w, zl = shelf[lv]
            side = -1 if lv % 2 else 1
            out += self._stairs(m, sa - 0.5, side * 0.06 * self.beam, side * (0.06 * self.beam + 2.5), zl, zl + 2.85, 0.7)
        # doors and a locker in the step to the forecastle
        for y in (-0.27, 0.0, 0.36):
            s = self.fore_s - 0.03
            box(m["white"], s - 0.05, s, 0.98, 0.12, 2.12, y * self.beam)
            box(m["frame"] if "frame" in m else m["steel"], s - 0.02, s, 1.14, 0.06, 2.26, y * self.beam)
            box(m["dark"], s - 0.10, s - 0.05, 0.2, 1.15, 0.05, y * self.beam + 0.32)
        # the mast: two legs and a post, crosstrees, radar, lights, aerials
        s_mast = s0 + 0.55 * long
        mx, my, mz = self.world(s_mast, 0.0, roof)
        out.append(Tube(m["mast"], (mx, my, mz), (mx, my, mz + 7.0), 0.17, 10))
        for port in (-1, 1):
            out.append(Tube(m["mast"], (mx + aft * 1.5, my + port * 1.1, mz), (mx, my, mz + 4.6), 0.09, 8))
        for dz, w in ((2.4, 3.4), (4.4, 2.4), (5.9, 1.4)):
            out.append(Beam(m["mast"], (mx, my - w / 2, mz + dz), (mx, my + w / 2, mz + dz), 0.12, 0.12))
            for y in (-w / 2, w / 2):
                out.append(Tube(m["dark"], (mx, my + y, mz + dz + 0.06), (mx, my + y, mz + dz + 0.30), 0.10, 8))
        for dz, w in ((2.75, 2.7), (4.75, 1.7)):                      # two radar scanners on their gearboxes
            c = (mx - aft * 0.7, my, mz + dz)
            out.append(Beam(m["mast"], (mx, my, mz + dz - 0.3), (c[0], my, mz + dz - 0.3), 0.5, 0.08))
            out.append(Box(m["white"], c[0], my, mz + dz - 0.26, 0.42, 0.42, 0.34))
            out.append(Beam(m["white"], (c[0] - 0.3 * w / 2, my - 0.95 * w / 2, c[2] + 0.2), (c[0] + 0.3 * w / 2, my + 0.95 * w / 2, c[2] + 0.2),
                            0.14, 0.24))
        for y, r in ((-0.30, 0.75), (0.30, 0.6)):                     # satellite domes on their feet
            yy = my + y * self.beam * 0.62
            out.append(Tube(m["white"], (mx, yy, mz), (mx, yy, mz + 0.7), 0.22, 10))
            out.append(Sphere(m["white"], (mx, yy, mz + 0.6 + r), r, 14))
        for d, y in ((2.6, -0.32), (2.6, 0.32), (-2.2, -0.2)):        # whip aerials
            x = mx + aft * d
            out.append(Tube(m["white"], (x, my + y * self.beam * 0.7, mz), (x, my + y * self.beam * 0.7, mz + 5.2), 0.022, 5))
        sa, sb, w, _zf = shelf[-1]
        roof_pts = [(self.world(q, 0, 0)[0], self.y + y) for q, y in ((sb + 0.6, -w / 2 - 0.4), (sa - 0.4, -w / 2 - 0.4), (sa - 0.4, w / 2 + 0.4), (sb + 0.6, w / 2 + 0.4), (sb + 0.6, -w / 2 - 0.4))]
        if detailed:
            out += self._rail(m, roof_pts, roof, 2.0)
        for y in (-0.3 * w, 0.3 * w):                                 # searchlights
            c = self.world(sb + 0.3, y, roof)
            out.append(Tube(m["steel"], (c[0], c[1], c[2]), (c[0], c[1], c[2] + 0.45), 0.05, 6))
            out.append(Tube(m["steel"], (c[0] - 0.2, c[1], c[2] + 0.62), (c[0] + 0.2, c[1], c[2] + 0.62), 0.2, 12))
        base1 = self.foredeck + 2.85
        for port in (-1, 1):
            # a funnel at the after end: rounded, a white band, grilles, two pipes
            y = port * 0.31 * self.beam
            c = self.world(s0 + 1.75, y, 0.0)
            out.append(rbox(m["funnel"], c[0], c[1], self.z + base1, 2.5, 1.7, 6.5, 0.35))
            out.append(rbox(m["white"], c[0], c[1], self.z + base1 + 4.1, 2.54, 1.74, 1.0, 0.36))
            out.append(rbox(m["dark"], c[0], c[1], self.z + base1 + 5.95, 2.54, 1.74, 0.6, 0.36))
            for k in range(6):                                        # the grille on its outside and after faces
                zz = self.z + base1 + 2.3 + 0.22 * k
                out.append(Box(m["dark"], c[0], c[1] + port * 0.86, zz, 1.5, 0.05, 0.12))
                out.append(Box(m["dark"], c[0] + aft * 1.26, c[1], zz, 0.05, 0.95, 0.12))
            for dx in (-0.45, 0.45):
                out.append(Tube(m["steel"], (c[0] + dx, c[1], self.z + base1 + 6.4), (c[0] + dx + aft * 0.18, c[1], self.z + base1 + 7.3), 0.2, 10))
            # the lifeboat in its davits beside the second deck
            _a, _b, w1, z1 = shelf[1]
            half, keel = 1.12, z1 + 0.75
            yb = port * max(w1 / 2 + 0.25 + half, self.beam / 2 - half - 0.1)
            sm = s0 + 0.62 * long
            L = min(6.4, 0.5 * long)
            rings = []
            for i in range(9):
                t = -1.0 + i / 4.0
                fat = max(0.06, 1.0 - abs(t) ** 3.2) ** 0.6
                x, yy, zz = self.world(sm + t * L / 2, yb, keel + 0.35 * abs(t) ** 2.5)
                rings.append([(x, yy + half * fat * a, zz + q * (0.55 + 0.45 * fat)) for a, q in
                              ((0.0, 0.0), (0.72, 0.28), (1.0, 0.95), (0.88, 1.3), (0.52, 2.05), (0.0, 2.25), (-0.52, 2.05), (-0.88, 1.3), (-1.0, 0.95), (-0.72, 0.28))])
            out.append(Loft(m["orange"], rings, closed=True, caps=True, smooth=True))
            for d in (-0.30, 0.0, 0.30):                              # its little windows
                c = self.world(sm + d * L, yb + port * half * 0.83, keel + 1.42)
                out.append(Box(m["window"], c[0], c[1], c[2], 0.42, 0.06, 0.24))
            out.append(Box(m["white"], self.world(sm, 0, 0)[0], self.y + yb + port * half * 0.98, self.z + keel + 1.02, L * 0.82, 0.10, 0.10))
            for d in (-0.36, 0.36):
                foot = self.world(sm + d * L, port * (w1 / 2 + 0.25), z1)
                head = self.world(sm + d * L, yb, keel + 3.0)
                knee = self.world(sm + d * L, port * (w1 / 2 + 0.25), keel + 2.5)
                out += [Beam(m["white"], foot, knee, 0.24, 0.24), Beam(m["white"], knee, head, 0.24, 0.24),
                        Tube(m["steel"], head, (head[0], head[1], self.z + keel + 2.2), 0.03, 5),
                        Beam(m["white"], (foot[0], foot[1], self.z + keel - 0.06), (head[0], head[1], self.z + keel - 0.06), 0.2, 0.2)]
            for i in range(2):                                       # rafts in their white drums, on their cradles
                a = self.world(s0 + long + 0.6 + 1.9 * i, port * (self.half_at(s0 + long + 1.6 + 1.9 * i, self.foredeck) - 1.0), self.foredeck + 0.85)
                out.append(Tube(m["raft"], a, (a[0] + 1.35, a[1], a[2]), 0.36, 14))
                out.append(Box(m["steel"], a[0] + 0.67, a[1], a[2] - 0.85, 0.9, 0.6, 0.5))
            if detailed:                                              # lifebuoys on the walls
                for lv in (0, 1):
                    sa, sb, w, zl = shelf[lv]
                    c = self.world(sa + 0.55, port * (w / 2 + 0.05), zl + 1.25)
                    out.append(Tube(m["orange"], c, (c[0], c[1] + port * 0.09, c[2]), 0.38, 16))
                    out.append(Tube(m["white"], (c[0], c[1] + port * 0.02, c[2]), (c[0], c[1] + port * 0.10, c[2]), 0.21, 12))
        # vents on the first deck, ahead of the bridge
        for y in (-0.22, 0.05, 0.25):
            c = self.world(shelf[1][1] + 0.55, y * self.beam, shelf[1][3])
            out += self._vent(m, c, 0.2, 1.0)
        return out

    def _vent(self, m: dict, c: tuple, r: float = 0.24, h: float = 1.1) -> list:
        from .surroundings import Tube
        return [Tube(m["white"], c, (c[0], c[1], c[2] + h), r, 10),
                Tube(m["white"], (c[0], c[1], c[2] + h), (c[0], c[1], c[2] + h + 0.28), 1.75 * r, 12)]

    def foredeck_gear(self, mats: dict | None = None) -> list:
        """Windlass, mooring winches, a hatch, vents, bitts and the jackstaff on the open foredeck."""
        from .surroundings import Box, Tube
        m = {**MATS, **(mats or {})}
        out = []
        end = self.stem(self.foredeck)
        s0 = self.house_s + self.house_long + 1.6
        if end - s0 < 4.0:
            return out
        c = self.world(s0 + 2.2, 0.0, self.foredeck)
        for y in (-1.6, 1.6):                                        # the windlass: drums with flanges, a motor
            out.append(Box(m["steel"], c[0], c[1] + y, c[2], 1.5, 1.7, 0.28))
            out.append(Tube(m["steel"], (c[0], c[1] + y - 0.55, c[2] + 0.8), (c[0], c[1] + y + 0.55, c[2] + 0.8), 0.34, 14))
            for d in (-0.6, 0.6):
                out.append(Tube(m["funnel"], (c[0], c[1] + y + d - 0.04, c[2] + 0.8), (c[0], c[1] + y + d + 0.04, c[2] + 0.8), 0.62, 18))
            out.append(Box(m["funnel"], c[0] - 0.75 * self.bow, c[1] + y, c[2] + 0.2, 0.5, 0.7, 0.7))
        for port in (-1, 1):
            h = self.half_at(s0 + 0.5, self.foredeck) - 0.9
            p = self.world(s0 + 0.5, port * h, self.foredeck)
            for dx in (-0.35, 0.35):
                out.append(Tube(m["steel"], (p[0] + dx, p[1], p[2]), (p[0] + dx, p[1], p[2] + 0.6), 0.16, 12))
        p = self.world(end - 0.9, 0.0, self.foredeck)
        out.append(Tube(m["white"], p, (p[0], p[1], p[2] + 3.6), 0.05, 8))
        h = self.world(s0 + 0.6, 0.0, self.foredeck)                 # a hatch with a raised edge
        out += [Box(m["white"], h[0], h[1], h[2], 1.3, 1.3, 0.55), Box(m["steel"], h[0], h[1], h[2] + 0.55, 1.44, 1.44, 0.08)]
        for y in (-2.9, 2.9):
            if abs(y) < self.half_at(s0 + 0.4, self.foredeck) - 1.2:
                out += self._vent(m, self.world(s0 + 0.3, y, self.foredeck))
        return out

    def deck_gear(self, mats: dict | None = None) -> list:
        """Low things along the working deck's edges: hatches with raised edges, vents, a mooring winch at the stern –
        a list of groups, each kept or left out as one."""
        from .surroundings import Box, Tube
        m = {**MATS, **(mats or {})}
        out = []
        edge = self.beam / 2 - 2.9
        for s, port in ((0.16, 1), (0.34, -1), (0.45, 1)):
            c = self.world(s * self.length, port * edge, 0.0)
            out.append([Box(m["white"], c[0], c[1], c[2], 1.5, 1.5, 0.5), Box(m["steel"], c[0], c[1], c[2] + 0.5, 1.62, 1.62, 0.07)]
                       + self._vent(m, (c[0] + 1.6, c[1], c[2])))
        for port in (-1, 1):
            c = self.world(2.6, port * (self.beam / 2 - 2.2), 0.0)
            out.append([Box(m["steel"], c[0], c[1], c[2], 1.4, 1.7, 0.25),
                        Tube(m["steel"], (c[0], c[1] - 0.6, c[2] + 0.72), (c[0], c[1] + 0.6, c[2] + 0.72), 0.3, 12)]
                       + [Tube(m["funnel"], (c[0], c[1] + d - 0.04, c[2] + 0.72), (c[0], c[1] + d + 0.04, c[2] + 0.72), 0.55, 16) for d in (-0.6, 0.6)])
        return out
