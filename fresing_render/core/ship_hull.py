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

from .ship_setup import NAME, PORT, SHIP_TODAY, Setup, clean_name  # noqa: F401 - NAME, PORT: as before

MATS = {"side": "hull_sea", "bottom": "hull_red_sea", "boot": "hull_boot", "deck": "deck_sea", "white": "ship_white",
        "glass": "glass_dark", "steel": "ship_gear", "rail": "rail_yellow", "rubber": "rubber", "raft": "raft",
        "orange": "lifeboat", "funnel": "funnel", "mast": "ship_white", "mark": "ship_mark", "window": "ship_glass",
        "dark": "bollard", "band": "ship_band", "crane": "ship_crane", "heli": "ship_heli", "net": "fence_wire"}
SCUPPER = 6.0                                 # m between the scuppers; the paint's rust streaks hang under them
SCUPPER_AT = 3.0                              # ... at x = 3, 9, 15 … in the surroundings' frame

# strokes of the painted letters and figures in a cell 0.62 wide, 1 high (straight lines: a stencil)
_STROKES = {
    "A": "00 39 60 , 13 53", "D": "00 09 49 67 62 40 00", "E": "60 00 09 69 , 05 45", "H": "00 09 , 60 69 , 05 65",
    "I": "30 39", "L": "09 00 60", "M": "00 09 34 69 60", "N": "00 09 60 69", "O": "10 01 08 19 59 68 61 50 10",
    "R": "00 09 59 68 66 55 05 , 35 60", "V": "09 30 69",
    "B": "00 09 49 58 56 45 05 , 45 64 61 50 00", "C": "68 59 19 08 01 10 50 61", "F": "00 09 69 , 05 45",
    "G": "68 59 19 08 01 10 50 61 64 34", "J": "69 61 50 10 01 02", "K": "00 09 , 69 04 , 26 60", "P": "00 09 59 68 65 54 04",
    "Q": "10 01 08 19 59 68 61 50 10 , 42 70", "S": "68 59 19 08 06 15 55 64 61 50 10 01", "T": "30 39 , 09 69",
    "U": "09 01 10 50 61 69", "W": "09 10 35 50 69", "X": "00 69 , 09 60", "Y": "09 35 69 , 35 30", "Z": "09 69 00 60",
    "-": "15 55", ".": "30 31", "&": "60 07 18 39 48 46 03 01 10 30 63", "'": "39 37",
    "0": "10 01 08 19 59 68 61 50 10", "1": "18 39 30", "2": "08 19 59 68 66 01 00 60", "3": "09 59 68 66 55 25 , 55 64 61 50 00",
    "4": "49 02 62 , 49 40", "5": "69 09 05 55 64 61 50 00", "6": "59 19 08 01 10 50 61 64 55 05", "7": "09 69 20",
    "8": "10 01 04 15 55 66 68 59 19 08 06 15 , 55 64 61 50 10", "9": "10 50 61 68 59 19 08 05 14 64"}

AFT_WALK, AFT_RAMP, AFT_FRONT = 2.2, 9.0, 4.6           # m on the poop behind the house (with a free-fall boat) and before it


def poop_for(beam: float, setup: Setup) -> float:
    """How long a raised deck the house aft needs."""
    return (AFT_RAMP if setup.boats == "FREEFALL" else AFT_WALK) + min(15.0, 0.85 * beam) + AFT_FRONT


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
    poop: float = 0.0               # task 0837b: metres of raised deck at the stern, with the house on it (0: none)
    setup: Setup = SHIP_TODAY       # ... and how she is set up (``ship_setup.fitted`` to her length)

    # ---- the form: s = metres from the transom towards the bow, z = metres above the working deck ----

    @property
    def draught(self) -> float:
        return self.depth - self.freeboard

    @property
    def fore_s(self) -> float:
        return self.length * self.fore_from

    @property
    def aft_house(self) -> bool:
        return self.poop > 0.0

    def raised(self, s: float) -> bool:
        """Is the deck ``s`` metres from the transom the raised one (forecastle, poop)?"""
        return s >= self.fore_s or self.aft_house and s <= self.poop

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
        if self.aft_house:
            up = max(up, 1.0 - _smooth(self.poop, self.poop + 0.35 * self.beam, s))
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
        if self.aft_house:
            out |= {round(self.poop + i / 8 * 0.35 * self.beam, 4) for i in range(9)}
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
                floor = self.foredeck if self.raised(s) else 0.0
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
        """The working deck, the raised decks (forecastle, poop) and the steps between them."""
        from .surroundings import Quad
        out = []
        low = [s for s in self._stations(self.fore_s) if self.poop - 1e-3 <= s < self.fore_s - 1e-3] + [self.fore_s]
        end = self.stem(self.foredeck) - 0.05
        high = [self.fore_s] + [s for s in self._stations(end) if s > self.fore_s + 1e-3]
        after = [s for s in self._stations(self.poop) if s < self.poop - 1e-3] + [self.poop] if self.aft_house else []
        for run, z in ((low, 0.0), (high, self.foredeck), (after, self.foredeck)):
            for a, b in zip(run, run[1:]):
                ha, hb = (max(0.02, self.half_at(v, z) - 0.02) for v in (a, b))
                q = [self.world(a, -ha, z), self.world(b, -hb, z), self.world(b, hb, z), self.world(a, ha, z)]
                out.append(Quad(m["deck"], tuple(q if self.bow > 0 else q[::-1])))
        for s, looks in ((self.fore_s, 1), (self.poop, -1))[:2 if self.aft_house else 1]:
            h = self.half_at(s, 0.0) - 0.02                         # the raised deck's wall to the working deck
            q = [self.world(s, -h, 0.0), self.world(s, h, 0.0), self.world(s, h, self.foredeck), self.world(s, -h, self.foredeck)]
            out.append(Quad(m["white"], tuple(q[::-1] if self.bow * looks > 0 else q)))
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
        name, town = clean_name(self.setup.name), clean_name(self.setup.port)
        size = min(1.0, 0.055 * self.beam) * min(1.0, 9.0 / max(1, len(name)))
        at = self.stem(self.foredeck) - 0.62 * self.beam
        if self.aft_house and name:                                    # a short forecastle: the name stays on it
            size = min(size, 0.50 * self.beam / (0.86 * len(name)))
            at = self.fore_s + 0.02 * self.beam + 0.43 * size * len(name)
        for port in (-1, 1):
            out += self._text(m["mark"], name, x_of(at), self.foredeck - 0.75,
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
                z = (self.foredeck if self.raised(self.s_of(x)) and self.s_of(x) != self.fore_s else 0.0) - 0.16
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
        fit = min(1.0, 0.075 * self.beam)                            # (a small ship's transom is narrow)
        for word, z, high in ((name, -1.25, 0.62), (town, -1.95, 0.40)):
            high = min(high * fit, 0.7 * self.beam / max(1.0, 0.86 * len(word)))
            out += self._text(m["mark"], word, 0.0, z, high, 0)
        return out

    # ---- the house --------------------------------------------------------------------------------------------------

    @property
    def house_s(self) -> float:
        if self.aft_house:                              # (behind it the stairs, or the free-fall boat's ramp)
            return AFT_RAMP if self.setup.boats == "FREEFALL" else AFT_WALK
        return self.fore_s + 1.7                        # a walkway aft of the house, for its doors and stairs

    @property
    def house_long(self) -> float:
        if self.aft_house:
            return self.poop - self.house_s - AFT_FRONT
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
        front = self.poop + 0.5 if self.aft_house else self.fore_s - 0.5
        out += self._stairs(m, front, 0.10 * self.beam, 0.10 * self.beam + 2.6, 0.0, self.foredeck)
        for lv in range(levels - 1):
            sa, _sb, w, zl = shelf[lv]
            side = -1 if lv % 2 else 1
            out += self._stairs(m, sa - 0.5, side * 0.06 * self.beam, side * (0.06 * self.beam + 2.5), zl, zl + 2.85, 0.7)
        # doors and a locker in the step to the forecastle
        for y in (-0.27, 0.0, 0.36):
            d = -1 if self.aft_house else 1
            s = self.poop + 0.03 if self.aft_house else self.fore_s - 0.03
            box(m["white"], s - 0.05 * d, s, 0.98, 0.12, 2.12, y * self.beam)
            box(m["frame"] if "frame" in m else m["steel"], s - 0.02 * d, s, 1.14, 0.06, 2.26, y * self.beam)
            box(m["dark"], s - 0.10 * d, s - 0.05 * d, 0.2, 1.15, 0.05, y * self.beam + 0.32)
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
            out += self._funnel(m, port, s0, base1, detailed)
            if self.setup.boats == "DAVITS":
                out += self._lifeboat(m, port, shelf[1], s0, long)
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
        if self.setup.boats == "FREEFALL" and self.aft_house:
            out += self._freefall(m)
        if self.setup.boats == "RESCUE":
            out += self._rescue(m, shelf[1], s0, long)
        if self.setup.helideck:
            out += self._helideck(m, shelf[-1][1], roof)
        # vents on the first deck, ahead of the bridge
        for y in (-0.22, 0.05, 0.25):
            c = self.world(shelf[1][1] + 0.55, y * self.beam, shelf[1][3])
            out += self._vent(m, c, 0.2, 1.0)
        return out

    @property
    def levels(self) -> int:
        """How many decks her house has: by her length once it was chosen."""
        return 3 if not self.setup.length else 2 if self.length < 54.0 else 3 if self.length < 112.0 else 4

    @property
    def _taller(self) -> float:
        """How much higher (or lower) her funnels are than on a house of three decks, so they still clear the bridge."""
        up = 2.6 * (self.levels - 3)
        return up if self.setup.funnels == "SINGLE" else max(0.0, up)

    def _funnel(self, m: dict, port: int, s0: float, base1: float, detailed: bool) -> list:
        """A funnel at the after end of the house, on the first deck; ``setup.funnels`` says which."""
        from .props_detail import rbox
        from .surroundings import Box, Loft, Tube
        out = []
        aft = -self.bow
        kind, up = self.setup.funnels, self._taller
        if kind == "TWIN":                                            # rounded, a white band, grilles, two pipes
            y = port * 0.31 * self.beam
            c = self.world(s0 + 1.75, y, 0.0)
            out.append(rbox(m["funnel"], c[0], c[1], self.z + base1, 2.5, 1.7, 6.5 + up, 0.35))
            out.append(rbox(m["band"], c[0], c[1], self.z + base1 + 4.1 + up, 2.54, 1.74, 1.0, 0.36))
            out.append(rbox(m["dark"], c[0], c[1], self.z + base1 + 5.95 + up, 2.54, 1.74, 0.6, 0.36))
            for k in range(6):                                        # the grille on its outside and after faces
                zz = self.z + base1 + 2.3 + 0.22 * k
                out.append(Box(m["dark"], c[0], c[1] + port * 0.86, zz, 1.5, 0.05, 0.12))
                out.append(Box(m["dark"], c[0] + aft * 1.26, c[1], zz, 0.05, 0.95, 0.12))
            for dx in (-0.45, 0.45):
                out.append(Tube(m["steel"], (c[0] + dx, c[1], self.z + base1 + 6.4 + up), (c[0] + dx + aft * 0.18, c[1], self.z + base1 + 7.3 + up), 0.2, 10))
            return out
        if kind == "SINGLE" and port > 0:
            return out
        # a casing through rings: (height, length, breadth, how far it leans aft)
        rows = {"RAKED": ((0.0, 3.6, 1.9, 0.0), (3.9, 3.0, 1.8, 0.75), (5.0, 2.85, 1.75, 0.95), (6.4, 2.6, 1.7, 1.2), (7.0, 2.5, 1.65, 1.35)),
                "SINGLE": ((0.0, 3.4, 4.2, 0.0), (6.6, 3.2, 4.0, 0.25), (8.1, 3.1, 3.9, 0.35), (9.6, 3.0, 3.8, 0.45), (10.2, 2.9, 3.7, 0.5)),
                "SLIM": ((0.0, 1.5, 1.3, 0.0), (5.4, 1.5, 1.3, 0.0), (6.1, 1.5, 1.3, 0.0), (6.9, 1.5, 1.3, 0.0), (7.2, 1.4, 1.2, 0.0))}[kind]
        rows = rows[:1] + tuple((r[0] + up,) + r[1:] for r in rows[1:])
        x, y, _z = self.world(s0 + (1.9 if kind != "SLIM" else 1.2), 0.0 if kind == "SINGLE" else port * 0.31 * self.beam, 0.0)
        z = self.z + base1

        def ring(row, grow=0.0):
            h, long, wide, lean = row
            r = 0.32 * wide
            hx, hy = long / 2 + grow - r, wide / 2 + grow - r
            return [(x + aft * lean + qx * hx + r * math.cos(math.radians(a0 + 30 * k)), y + qy * hy + r * math.sin(math.radians(a0 + 30 * k)), z + h)
                    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for k in range(4)]
        for mat, lo, hi in ((m["funnel"], 0, 1), (m["band"], 1, 2), (m["funnel"], 2, 3), (m["dark"], 3, 4)):
            out.append(Loft(mat, [ring(rows[lo]), ring(rows[hi])], closed=True, caps=mat == m["dark"], smooth=True))
        top, long, wide, lean = rows[-1]
        n = 4 if kind == "SINGLE" else 2
        for i in range(n):                                            # its pipes
            dy = (i - (n - 1) / 2) * 0.78 if kind == "SINGLE" else 0.0
            dx = 0.0 if kind == "SINGLE" else (i - 0.5) * 0.62
            a = (x + aft * lean + dx, y + dy, z + top - 0.1)
            out.append(Tube(m["steel"], a, (a[0] + aft * 0.22, a[1], z + top + (1.5 if kind == "SLIM" else 0.9)), 0.24 if kind == "SINGLE" else 0.18, 10))
        h0, long0, wide0, lean0 = rows[0]
        for k in range(6 if detailed else 3):                         # grilles on its sides, low
            h = (1.4 if kind != "SINGLE" else 4.6 + min(up, 0.0)) + 0.24 * k
            t = h / rows[1][0]
            half = (wide0 + (rows[1][2] - wide0) * t) / 2
            for side in (-1, 1):
                out.append(Box(m["dark"], x + aft * lean0 + aft * rows[1][3] * t, y + side * (half + 0.005), z + h, 0.45 * long0, 0.05, 0.12))
        return out

    def _lifeboat(self, m: dict, port: int, deck: tuple, s0: float, long: float) -> list:
        """The lifeboat in its davits beside the second deck."""
        from .surroundings import Beam, Box, Loft, Tube
        out = []
        _a, _b, w1, z1 = deck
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
        return out

    def _freefall(self, m: dict) -> list:
        """The closed boat on its ramp over the stern (the house aft): nose down, out over the transom."""
        from .surroundings import Beam, Box, Loft, Tube
        out = []
        tip = (-0.9, self.foredeck + 3.4)                             # the boat's keel: its nose (s, z) ...
        slope = math.radians(32.0)
        L, half = 7.0, 1.25

        def at(u, w, y):                                              # u: up along the ramp, w: square to it
            s = tip[0] + u * math.cos(slope) - w * math.sin(slope)
            return self.world(s, y, tip[1] + u * math.sin(slope) + w * math.cos(slope))
        rings = []
        for i in range(11):
            t = -1.0 + i / 5.0
            fat = max(0.05, 1.0 - abs(t) ** 3.0) ** 0.6
            rings.append([at((t + 1) * L / 2, 0.25 * abs(t) ** 2.5 + q * (0.5 + 0.5 * fat), half * fat * a) for a, q in
                          ((0.0, 0.0), (0.7, 0.25), (1.0, 0.9), (0.9, 1.35), (0.5, 2.15), (0.0, 2.35), (-0.5, 2.15), (-0.9, 1.35), (-1.0, 0.9), (-0.7, 0.25))])
        out.append(Loft(m["orange"], rings, closed=True, caps=True, smooth=True))
        out.append(Loft(m["orange"], [[at(u, 2.1, y) for u, y in ((4.5, -0.6), (6.1, -0.6), (6.1, 0.6), (4.5, 0.6))],
                                      [at(u, 2.95, y) for u, y in ((4.8, -0.5), (6.0, -0.5), (6.0, 0.5), (4.8, 0.5))]], closed=True, caps=True, smooth=False))
        for side in (-1, 1):
            out.append(Beam(m["window"], at(5.0, 2.55, side * 0.56), at(5.9, 2.55, side * 0.56), 0.06, 0.28))
            a, b = at(-1.6, -0.18, side * 0.75), at(L + 1.4, -0.18, side * 0.75)
            out.append(Beam(m["white"], a, b, 0.22, 0.34))            # the ramp's rails, on their legs
            for u in (1.6, 4.4, L + 1.2):
                p = at(u, -0.3, side * 0.95)
                foot = (max(p[0], self.world(0.35, 0, 0)[0]) if self.bow > 0 else min(p[0], self.world(0.35, 0, 0)[0]), p[1], self.z + self.foredeck)
                out.append(Beam(m["white"], foot, p, 0.26, 0.26))
                out.append(Beam(m["white"], at(u, -0.3, -0.95), at(u, -0.3, 0.95), 0.2, 0.2))
            out.append(Beam(m["white"], at(L + 1.2, -0.3, side * 0.95), at(L + 1.2, 1.1, side * 0.95), 0.08, 0.08))
        c = at(L + 1.0, -0.35, 0.0)                                   # the platform its crew steps in from
        out.append(Box(m["white"], c[0], c[1], c[2], 1.5, 3.4, 0.1))
        return out

    def _rescue(self, m: dict, deck: tuple, s0: float, long: float) -> list:
        """A small open rescue boat under a one-arm davit on the starboard side, a raft rack to port."""
        from .surroundings import Beam, Box, Loft, Tube
        out = []
        _a, _b, w1, z1 = deck
        port = -self.bow                                              # starboard, looking to the bow
        sm, L = s0 + 0.62 * long, 5.0
        yb = port * max(w1 / 2 + 1.25, self.beam / 2 - 1.1)
        out.append(Box(m["white"], *self.world(sm, 0, 0)[:1], self.y + yb, self.z + z1 - 0.12, 6.2, 2.3, 0.12))
        half, keel = 0.72, z1 + 0.55
        rings = []
        for i in range(9):
            t = -1.0 + i / 4.0
            fat = max(0.10, 1.0 - max(0.0, t) ** 2.6) if t > 0 else 1.0
            x, yy, zz = self.world(sm + t * L / 2, yb, keel + 0.35 * max(0.0, t) ** 2)
            rings.append([(x, yy + half * fat * a, zz + q) for a, q in ((0.0, 0.0), (0.8, 0.35), (0.7, 0.62), (0.0, 0.5), (-0.7, 0.62), (-0.8, 0.35))])
        out.append(Loft(m["orange"], rings, closed=True, caps=True, smooth=True))
        for side in (-1, 1):                                          # its tubes, black below
            pts = [self.world(sm + t * L / 2, yb + side * (half + 0.1) * (1.0 if t < 0.2 else 1.0 - 0.85 * ((t - 0.2) / 0.8) ** 2),
                              keel + 0.62 + 0.35 * max(0.0, t) ** 2) for t in (-1.0, -0.5, 0.0, 0.2, 0.5, 0.75, 1.0)]
            out += [Tube(m["orange"], p, q, 0.24, 10) for p, q in zip(pts, pts[1:])]
        c = self.world(sm - 0.6, yb, keel + 0.55)
        out.append(Box(m["dark"], *c, 0.7, 0.7, 0.75))
        c = self.world(sm - L / 2 - 0.1, yb, keel + 0.35)
        out.append(Box(m["dark"], *c, 0.45, 0.5, 0.95))
        foot = self.world(sm + 0.2, port * (w1 / 2 + 0.3), z1)
        out.append(Tube(m["crane"], foot, (foot[0], foot[1], foot[2] + 2.6), 0.24, 12))
        head = self.world(sm, yb, keel + 3.4)
        out.append(Beam(m["crane"], (foot[0], foot[1], foot[2] + 2.5), head, 0.28, 0.36))
        out.append(Tube(m["steel"], head, self.world(sm, yb, keel + 0.7), 0.025, 5))
        for d in (-1.5, 1.5):
            out.append(Box(m["white"], *self.world(sm + d, yb, z1), 0.16, 1.1, 0.6))
        for i in range(3):                                            # the rafts on the other side
            a = self.world(sm - 2.2 + 1.9 * i, -port * (w1 / 2 + 0.85), z1 + 0.62)
            out.append(Tube(m["raft"], a, (a[0] + 1.35, a[1], a[2]), 0.36, 14))
            out.append(Box(m["steel"], a[0] + 0.67, a[1], a[2] - 0.62, 0.9, 0.6, 0.28))
        out.append(Box(m["white"], *self.world(sm, 0, 0)[:1], self.y - port * (w1 / 2 + 0.85), self.z + z1 - 0.12, 6.2, 1.3, 0.12))
        return out

    # ---- what the set-up adds (task 0837b) ---------------------------------------------------------------------------

    def heli_across(self) -> float:
        return max(15.0, min(24.0, 1.15 * self.beam))

    def _helideck(self, m: dict, front: float, roof: float) -> list:
        """An eight-sided helideck over the bow: ahead of the bridge at its roof's height, or on legs over the
        forecastle when the house is aft. Its H, circle and edge line, the safety net round it, a stair and a frame."""
        from .surroundings import Beam, Loft, Quad, Tube
        out = []
        D = self.heli_across()
        end = self.stem(self.foredeck)
        if self.aft_house:
            z, mid = self.foredeck + 5.6, end - D / 2 + 1.5
        else:
            z, mid = roof + 1.5, max(front + D / 2 - 1.0, end - D / 2 - 2.0)
        R = D / 2 / math.cos(math.pi / 8)

        def at(r, a, h=0.0):
            return self.world(mid + r * math.cos(a), r * math.sin(a), z + h)

        def ring(r, h=0.0, n=8, turn=math.pi / 8):
            pts = [at(r, turn + 2 * math.pi * i / n, h) for i in range(n)]
            return pts if self.bow > 0 else pts[::-1]                # anticlockwise seen from above
        out.append(Loft(m["heli"], [ring(R - 0.25, -0.42), ring(R, -0.36), ring(R, 0.0)], closed=True, caps=True, smooth=False))

        def band(mat, r0, r1, n, h, turn=0.0):
            a, b = ring(r0, h, n, turn), ring(r1, h, n, turn)
            for i in range(n):
                j = (i + 1) % n
                out.append(Quad(mat, (a[i], b[i], b[j], a[j])))
        band("line_white", R - 0.75, R - 0.42, 8, 0.012, math.pi / 8)
        band("line_yellow", 0.25 * D - 0.5, 0.25 * D + 0.5, 40, 0.012)
        w, h2, wide = 0.20, 0.090 * D, 0.068 * D                      # the H, its legs along the ship
        for u0, u1, v0, v1 in ((-h2, h2, wide - w * 1.2, wide + w * 1.2), (-h2, h2, -wide - w * 1.2, -wide + w * 1.2), (-w * 1.2, w * 1.2, -wide, wide)):
            q = [self.world(mid + u, v, z + 0.016) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            out.append(Quad("line_white", tuple(q if self.bow > 0 else q[::-1])))
        inner, outer = ring(R + 0.05, -0.12), ring(R + 1.45, 0.08)    # the net, sloping up and out
        for i in range(8):
            j = (i + 1) % 8
            out.append(Quad(m["net"], (inner[i], outer[i], outer[j], inner[j])))
            out.append(Tube(m["white"], outer[i], outer[j], 0.05, 6))
            for k in range(4):
                t = k / 4
                a, b = (tuple(p[c] + (q[c] - p[c]) * t for c in range(3)) for p, q in ((inner[i], inner[j]), (outer[i], outer[j])))
                out.append(Beam(m["white"], a, b, 0.06, 0.10))
            for t in (0.12, 0.38, 0.62, 0.88):                        # the lamps along the edge
                p = tuple(inner[i][c] + (inner[j][c] - inner[i][c]) * t for c in range(3))
                out.append(Tube(m["dark"], (p[0], p[1], self.z + z), (p[0], p[1], self.z + z + 0.16), 0.08, 8))
        # the frame under it and its legs to the deck
        for v in (-0.62, 0.0, 0.62):
            half = 0.92 * R * math.sqrt(1 - v * v)
            out.append(Beam(m["white"], self.world(mid - half, v * R, z - 0.62), self.world(mid + half, v * R, z - 0.62), 0.22, 0.44))
        for u in (-0.62, 0.0, 0.62):
            half = 0.92 * R * math.sqrt(1 - u * u)
            out.append(Beam(m["white"], self.world(mid + u * R, -half, z - 0.62), self.world(mid + u * R, half, z - 0.62), 0.22, 0.44))
        for u in (-0.50, 0.10, 0.62):
            for v in (-0.55, 0.55):
                s, y = mid + u * D / 2, v * D / 2
                if not self.aft_house and s < front + 0.6:
                    continue                                          # (there it lies on the bridge)
                sf = min(s, self.stem(self.foredeck) - 2.2)
                yf = math.copysign(min(abs(y), max(0.5, self.half_at(sf, self.foredeck) - 0.7)), y)
                foot, top = self.world(sf, yf, self.foredeck), self.world(s, y, z - 0.8)
                out.append(Tube(m["white"], foot, top, 0.22, 10))
                back = self.world(sf - 0.30 * (z - self.foredeck), yf, self.foredeck)
                if self.s_of(back[0]) > (front + 0.4 if not self.aft_house else self.fore_s + 0.5):
                    out.append(Tube(m["white"], back, tuple(foot[c] + (top[c] - foot[c]) * 0.72 for c in range(3)), 0.13, 8))
        return out

    def cranes(self, mats: dict | None = None, reach: float | None = None) -> list:
        """The knuckle-boom deck cranes, stowed: a pedestal with its slew ring, the king with the cab and the winch, a deep main
        boom lying level aft along the ship's side, the jib folded back under it, both in a boom rest on the deck.
        ``reach``: how far aft a boom may lie (metres; default: as long as the crane is). One list per crane."""
        from .surroundings import Beam, Box, Quad, Tube
        m = {**MATS, **(mats or {})}
        out = []
        n = {"ONE": 1, "TWO": 2}.get(self.setup.crane_n, 0)
        k = min(1.45, max(0.62, self.beam / 17.0))
        for side in (1, -1)[:n]:
            g = []
            back = 1.9 * k if self.beam > 12.0 else 1.6 + 1.2 * k     # (clear of a small ship's stairs to her foredeck)
            while back < 0.2 * self.length and self.half_at(self.fore_s - back + 1.1 * k, 0.0) < self.beam / 2 - 0.35:
                back += 0.5                                            # (near a bow her side is narrow: further aft)
            s = self.fore_s - back
            y = side * (self.half_at(s + 1.1 * k, 0.0) - 1.75 * k)
            L = (12.0 * k if reach is None else min(12.0 * k, reach - back)) / k
            if L < 5.0:
                continue

            def at(u, h, v=0.0):                                       # u: aft from the post, v: outboard (all in k)
                return self.world(s - u * k, y + side * v * k, h * k)

            def tube(mat, a, b, r, sides=14):
                g.append(Tube(mat, at(*a), at(*b), r * k, sides))

            def pin(u, h, r, half, mat=m["steel"]):
                tube(mat, (u, h, -half), (u, h, half), r, 16)

            def box(mat, u0, u1, v0, v1, h0, h1):
                p, q = at(u0, h0, v0), at(u1, h1, v1)
                g.append(Box(mat, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, p[2], abs(q[0] - p[0]), abs(q[1] - p[1]), q[2] - p[2]))

            def girder(mat, cuts, v=0.0):                              # welded box: (u, bottom, top, half its width) …
                rings = [[at(u, lo, v - w), at(u, lo, v + w), at(u, hi, v + w), at(u, hi, v - w)] for u, lo, hi, w in cuts]
                faces = [rings[0], rings[-1]]
                for p, q in zip(rings, rings[1:]):
                    faces += [[p[i], p[(i + 1) % 4], q[(i + 1) % 4], q[i]] for i in range(4)]
                mid = [sum(p[c] for r in rings for p in r) / (4 * len(rings)) for c in range(3)]
                for j, q in enumerate(faces):
                    near = mid if j < 2 else [sum(p[c] for r in rings[(j - 2) // 4:(j - 2) // 4 + 2] for p in r) / 8 for c in range(3)]
                    e, f = ([q[i][c] - q[0][c] for c in range(3)] for i in (1, 2))
                    nrm = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
                    if sum(nrm[c] * (q[0][c] - near[c]) for c in range(3)) < 0:
                        q = q[::-1]                                    # (seen from outside)
                    g.append(Quad(mat, tuple(q)))

            def cylinder(a, b, r, v):                                  # a hydraulic cylinder: barrel from a, rod to b
                p = tuple(a[i] + 0.58 * (b[i] - a[i]) for i in (0, 1))
                tube(m["crane"], (*a, v), (*p, v), r, 12)
                tube(m["steel"], (a[0] + 0.96 * (p[0] - a[0]), a[1] + 0.96 * (p[1] - a[1]), v), (*p, v), 1.18 * r, 12)
                tube("galvanized", (*p, v), (*b, v), 0.55 * r, 10)
                for e in (a, b):
                    tube(m["steel"], (*e, v - 1.1 * r), (*e, v + 1.1 * r), 0.9 * r, 12)

            # the pedestal, its foot stiffened, the slew ring, a ladder
            ring = 2.9
            tube(m["crane"], (0, 0), (0, 0.12), 1.35, 24)
            tube(m["crane"], (0, 0.1), (0, ring), 0.95, 24)
            tube(m["crane"], (0, ring - 0.28), (0, ring), 1.12, 24)
            tube(m["steel"], (0, ring), (0, ring + 0.2), 1.05, 24)
            tube(m["crane"], (0, ring + 0.2), (0, ring + 0.36), 1.2, 24)
            for q in range(8):
                a = math.pi * (q + 0.5) / 4
                c, d = math.cos(a), math.sin(a)
                g.append(Beam(m["crane"], at(1.08 * c, 0.1, 1.08 * d), at(0.98 * c, 0.75, 0.98 * d), 0.05 * k, 0.24 * k))
            for v in (-0.2, 0.2):
                g.append(Beam(m["steel"], at(-1.12, 0.1, v), at(-1.12, ring, v), 0.05, 0.05))
            for q in range(int(ring * k / 0.32)):
                h = 0.3 + 0.32 * q / k
                if h < ring - 0.1:
                    g.append(Beam(m["steel"], at(-1.12, h, -0.2), at(-1.12, h, 0.2), 0.035, 0.035))

            # the king: two cheeks that lean back to the boom's hinge, a back wall between them
            h0, hinge = ring + 0.36, (-0.15, ring + 3.0)
            for v in (-0.62, 0.62):
                girder(m["crane"], ((-0.95, h0, h0 + 1.1, 0.07), (-0.55, h0, hinge[1] + 0.3, 0.07), (0.15, h0, hinge[1] + 0.38, 0.07),
                                    (0.95, h0, h0 + 0.9, 0.07)), v)
            box(m["crane"], -0.72, -0.56, -0.56, 0.56, h0, hinge[1] - 0.6)
            pin(*hinge, 0.24, 0.8)
            # the winch on the back, its wire over the king's top sheave
            pin(-1.0, h0 + 0.75, 0.36, 0.42, "galvanized")
            for v in (-0.46, 0.46):
                pin_a, pin_b = (-1.0, h0 + 0.75, v - 0.04), (-1.0, h0 + 0.75, v + 0.04)
                tube(m["steel"], pin_a, pin_b, 0.52, 18)
            crown = (-0.3, hinge[1] + 0.72)
            pin(*crown, 0.26, 0.09)
            for v in (-0.13, 0.13):
                girder(m["crane"], ((crown[0] - 0.22, hinge[1] + 0.1, crown[1] + 0.05, 0.03), (crown[0] + 0.22, hinge[1] + 0.1, crown[1] + 0.05, 0.03)), v)
            # the driver's cab on the inboard side
            v0, v1 = -1.75, -0.74
            box(m["white"], -0.55, 1.05, v0, v1, h0 + 0.15, h0 + 0.75)
            box(m["window"], -0.5, 1.02, v0 + 0.04, v1, h0 + 0.75, h0 + 1.65)
            box(m["white"], -0.62, 1.15, v0 - 0.05, v1, h0 + 1.65, h0 + 1.78)
            for u in (-0.52, 0.2, 1.0):
                for v in (v0 + 0.04, v1 - 0.05):
                    box(m["white"], u - 0.04, u + 0.04, v - 0.04, v + 0.04, h0 + 0.7, h0 + 1.7)

            # the main boom, level: deepest where its cylinders push
            H = hinge[1]
            girder(m["crane"], ((hinge[0] - 0.25, H - 0.32, H + 0.32, 0.42), (0.16 * L, H - 0.62, H + 0.42, 0.42), (0.42 * L, H - 0.70, H + 0.42, 0.42),
                                (0.80 * L, H - 0.42, H + 0.36, 0.38), (L - 0.35, H - 0.34, H + 0.34, 0.36)))
            for v in (-0.40, 0.40):                                    # the fork at its end
                girder(m["crane"], ((L - 0.6, H - 0.34, H + 0.34, 0.06), (L + 0.28, H - 0.5, H + 0.18, 0.06)), v)
            for v in (-0.62, 0.62):
                cylinder((0.85, h0 + 0.3), (0.40 * L, H - 0.55), 0.17, v)
            pin(0.40 * L, H - 0.55, 0.12, 0.72)
            # the jib, folded back under the boom; its cylinder on top of the boom pushes the knuckle's lever
            J = H - 1.45
            tip = 0.30 * L
            knee = (L, H - 0.18)
            girder(m["crane"], ((L - 0.42, J - 0.32, H + 0.1, 0.30), (L + 0.32, J + 0.06, H + 0.1, 0.30)))
            girder(m["crane"], ((tip, J - 0.17, J + 0.17, 0.20), (0.62 * L, J - 0.28, J + 0.26, 0.27), (L - 0.40, J - 0.30, J + 0.35, 0.29)))
            pin(*knee, 0.26, 0.55)
            lever = (L + 0.12, H + 0.66)
            for v in (-0.2, 0.2):
                girder(m["crane"], ((L - 0.24, H - 0.1, H + 0.2, 0.05), (L + 0.12, H - 0.1, H + 0.82, 0.05), (L + 0.36, H - 0.1, H + 0.5, 0.05)), v)
            cylinder((0.56 * L, H + 0.62), lever, 0.14, 0.0)
            girder(m["crane"], ((0.56 * L - 0.3, H + 0.3, H + 0.5, 0.2), (0.56 * L + 0.16, H + 0.3, H + 0.78, 0.2)))
            # the wire: winch - king - along the boom - knuckle - jib - hook block under the tip
            hang = (tip - 0.12, J)
            for v in (-0.17, 0.17):
                girder(m["crane"], ((tip - 0.34, J - 0.24, J + 0.12, 0.03), (tip + 0.3, J - 0.17, J + 0.17, 0.03)), v)
            pin(*hang, 0.25, 0.09)
            w = 0.34
            for a, b in (((-1.3, h0 + 0.85, 0), (crown[0] - 0.24, crown[1] + 0.05, 0)), ((crown[0], crown[1] + 0.26, 0), (L - 0.1, H + 0.38, w)),
                         ((tip, J + 0.24, 0), (L - 0.4, J + 0.42, 0))):
                tube("galvanized", a, b, 0.022, 6)
            for v in (-0.06, 0.06):
                tube("galvanized", (hang[0] - 0.24, J, v), (hang[0] - 0.24, J - 0.75, v), 0.02, 6)
            u = hang[0] - 0.24
            box(m["crane"], u - 0.2, u + 0.2, -0.13, 0.13, J - 1.2, J - 0.72)
            tube(m["steel"], (u, J - 1.36), (u, J - 1.18), 0.06, 8)
            tube(m["steel"], (u - 0.13, J - 1.42), (u + 0.1, J - 1.42), 0.055, 8)
            # the boom rest: two legs, braces, a cradle the jib lies in
            r = 0.78 * L
            low = J - 0.36
            if s - r * k > (self.poop if self.aft_house else 0.0) + 1.0:
                for v in (-0.62, 0.62):
                    g.append(Beam(m["crane"], at(r, 0.0, 1.35 * v), at(r, low, 0.62 * v), 0.2 * k, 0.2 * k))
                    g.append(Beam(m["crane"], at(r, low - 0.05, 0.6 * v), at(r, low + 0.45, 0.72 * v), 0.3 * k, 0.1 * k))
                    box(m["steel"], r - 0.24, r + 0.24, 1.35 * v - 0.24, 1.35 * v + 0.24, 0.0, 0.05)
                g += [Beam(m["crane"], at(r, low - 0.09, -0.5), at(r, low - 0.09, 0.5), 0.3 * k, 0.18 * k),
                      Beam(m["crane"], at(r, 0.45 * low, -0.62), at(r, 0.45 * low, 0.62), 0.12 * k, 0.12 * k)]
            out.append(g)
        return out

    def side_gear(self, mats: dict | None = None) -> tuple[list, list]:
        """The bulwark's stays, freeing ports and stern wall, and the cargo rail along the working deck: (what is part of
        the ship, the cargo rail as groups)."""
        from .surroundings import Beam, Box, Quad, Tube
        m = {**MATS, **(mats or {})}
        part, rail = [], []
        s0 = self.poop + 0.42 * self.beam if self.aft_house else 0.6
        s1 = self.fore_s - 0.42 * self.beam
        if self.setup.edge == "BULWARK":
            n = max(2, int((s1 - s0) / 1.8))
            for i in range(n + 1):
                s = s0 + (s1 - s0) * i / n
                for port in (-1, 1):
                    h = self.half_at(s, 0.0) - 0.16
                    top = self.edge(s) - 0.05
                    foot, head = self.world(s, port * (h - 0.55), 0.0), self.world(s, port * h, top)
                    wall = self.world(s, port * h, 0.0)
                    part += [Quad(m["white"], (foot, wall, head)), Quad(m["white"], (head, wall, foot))]
                    if i % 2 == 0 and i < n:                             # a freeing port, through to the outside
                        q = s + (s1 - s0) / n / 2
                        x0, x1 = sorted((self.world(q - 0.42, 0, 0)[0], self.world(q + 0.42, 0, 0)[0]))
                        part.append(Quad(m["dark"], tuple(self._skin(x, z, port) for x, z in ((x0, 0.06), (x1, 0.06), (x1, 0.38), (x0, 0.38)))))
                        c = self.world(q, port * (self.half_at(q, 0.0) - 0.15), 0.06)
                        part.append(Box(m["dark"], c[0], c[1], c[2], 0.84, 0.03, 0.32))
            if not self.aft_house:
                w = 2 * self.half_at(0.0, 0.0)
                part.append(Box(m["white"], self.world(0.07, 0, 0)[0], self.y, self.z, 0.12, w - 0.1, self.edge(0.0)))
        if self.setup.cargo_rail:
            s0 = max(s0, self.poop + 3.2 if self.aft_house else 5.2)
            s1 = self.fore_s - 3.6
            n = max(2, int((s1 - s0) / 2.4))
            for port in (-1, 1):
                for i in range(n):
                    a, b = (s0 + (s1 - s0) * k / n for k in (i, i + 1))
                    g = []
                    ya, yb = (port * (self.half_at(v, 0.0) - 1.55) for v in (a, b))
                    for h, r in ((0.55, 0.09), (1.05, 0.09), (1.6, 0.13)):
                        g.append(Tube(m["rail"], self.world(a, ya, h), self.world(b, yb, h), r, 10))
                    for v, y in ((a, ya),) + (((b, yb),) if i == n - 1 else ()):
                        c = self.world(v, y + port * 0.16, 0.0)
                        g.append(Box(m["rail"], c[0], c[1], c[2], 0.2, 0.2, 1.72))
                        g.append(Beam(m["rail"], self.world(v, y + port * 0.2, 1.2), self.world(v, y + port * 0.75, 0.0), 0.14, 0.14))
                    rail.append(g)
        return part, rail

    def logo_places(self) -> list:
        """Where the company's logo goes: grids of points, rows from its foot up, each row from its left to its right as read
        from outside. Big on the side – amidships, or on the high side under a house aft –, small on the funnels."""
        k = self.setup.logo
        if not k or k <= 0:
            return []
        out = []
        if self.aft_house:
            z0, z1, s, room = -0.45, self.foredeck - 0.35, 0.5 * self.poop, 0.62 * self.poop
        else:
            z0, z1, s, room = 0.95 - self.freeboard, -0.78, 0.24 * self.length, 0.26 * self.length
        high = min(z1 - z0, room / k)
        zm, x = (z0 + z1) / 2, self.world(s, 0, 0)[0]
        nu, nv = max(2, math.ceil(high * k / 0.5)), max(2, math.ceil(high / 0.35))      # (the side is hollow under it)
        for port in (-1, 1):
            out.append([[self._skin(x - port * high * k * (i / nu - 0.5), zm + high * (j / nv - 0.5), port, 0.022)
                         for i in range(nu + 1)] for j in range(nv + 1)])
        if self.setup.funnels != "SLIM":
            base = self.z + self.foredeck + 2.85 + self._taller
            kind = self.setup.funnels
            x = self.world(self.house_s + (1.75 if kind == "TWIN" else 1.9), 0.0, 0.0)[0]
            aft = -self.bow
            zc, out_y, room, lean = {"TWIN": (base + 5.5, 0.31 * self.beam + 0.87, 1.7, 0.0), "RAKED": (base + 5.7, 0.31 * self.beam + 0.885, 1.9, 1.05),
                                     "SINGLE": (base + 8.85, 1.99, 2.2, 0.4)}[kind]
            w = min(room, 0.8 * k) / 2
            for port in (-1, 1):
                out.append([[(x + aft * lean - port * u, self.y + port * out_y, zc + v) for u in (-w, w)] for v in (-w / k, w / k)])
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
        s0 = self.fore_s + 1.2 if self.aft_house else self.house_s + self.house_long + 1.6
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
