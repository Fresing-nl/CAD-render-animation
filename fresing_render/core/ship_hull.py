"""An invented work vessel's hull (task 0638; no Blender): one function for the vessel deck, the vessel moored at the
quay and, later, the ship in the drydock (task 0641).

    h = Hull(length=76, beam=18)                      # metres; the bow at -x, the working deck at z = 0
    h.shapes()            -> Loft / Quad / Tube shapes: bottom paint, boot-top, side, bulwark, rubbing strake, decks
    h.house(...)          -> the superstructure on the forecastle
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
        "orange": "lifeboat", "funnel": "hull_sea", "mast": "ship_white"}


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

    def house(self, detailed: bool = True, levels: int = 3, mats: dict | None = None) -> list:
        """The superstructure on the forecastle: decks stepping in, windows, the bridge, mast, funnels, rafts."""
        from .surroundings import Beam, Box, Sphere, Tube
        m = {**MATS, **(mats or {})}
        out = []
        z = self.foredeck
        s0 = self.fore_s + 0.35
        room = self.stem(self.foredeck) - self.fore_s
        long = min(0.52 * room, 15.0)
        wide = self.beam - 2.4

        def box(mat, sa, sb, w, z0, h, y=0.0):
            x0, x1 = self.world(sa, 0, 0)[0], self.world(sb, 0, 0)[0]
            out.append(Box(mat, (x0 + x1) / 2, self.y + y, self.z + z0, abs(x1 - x0), w, h))

        for lv in range(levels):
            top = lv == levels - 1
            sa = s0 + 0.7 * lv
            sb = s0 + long - 1.0 * lv - (0.6 if top else 0.0)
            w = min(wide - 1.1 * lv, 2 * self.half_at(sb, self.foredeck) - 1.2)
            h = 2.75
            box(m["white"], sa, sb, w, z, h)
            if top:                                                  # the bridge: a band of windows all round
                box(m["glass"], sa - 0.03, sb + 0.03, w + 0.06, z + 1.05, 1.15)
                n = max(4, int((sb - sa) / 1.6))
                for i in range(n + 1):                               # the posts between its windows
                    s = sa + (sb - sa) * i / n
                    for y in (-w / 2 - 0.04, w / 2 + 0.04):
                        box(m["white"], s - 0.05, s + 0.05, 0.05, z + 1.0, 1.25, y)
                n = max(5, int(w / 1.5))
                for i in range(n + 1):
                    y = -w / 2 + w * i / n
                    for s in (sa - 0.04, sb + 0.04):
                        box(m["white"], s - 0.03, s + 0.03, 0.10, z + 1.0, 1.25, y)
                box(m["white"], sa - 0.5, sb + 0.7, w + 1.0, z + h, 0.14)       # the roof with its overhang
            else:
                step = 1.9
                n = max(1, int((sb - sa - 1.2) / step))
                for i in range(n):
                    s = sa + 1.2 + (i + 0.35) * step
                    for y in (-w / 2, w / 2):
                        box(m["glass"], s, s + 0.75, 0.05, z + 1.15, 0.8, y)
                n = max(1, int((w - 1.6) / step))
                for i in range(n):
                    y = -w / 2 + 1.2 + (i + 0.35) * step
                    for s in (sa, sb):
                        box(m["glass"], s - 0.025, s + 0.025, 0.8, z + 1.15, 0.8, y)
                box(m["white"], sa - 0.25, sb + 0.35, w + 0.5, z + h, 0.10)      # each deck's edge
                if detailed:                                                     # with a rail on it
                    ze = z + h + 0.1
                    a, b = self.world(sa - 0.2, 0, 0)[0], self.world(sb + 0.3, 0, 0)[0]
                    for dz in (0.5, 1.0):
                        for y in (-w / 2 - 0.2, w / 2 + 0.2):
                            out.append(Beam(m["white"], (a, self.y + y, self.z + ze + dz),
                                            (b, self.y + y, self.z + ze + dz), 0.04, 0.04))
                    n = max(2, int(abs(b - a) / 1.5))
                    for i in range(n + 1):
                        x = a + (b - a) * i / n
                        for y in (-w / 2 - 0.2, w / 2 + 0.2):
                            out.append(Beam(m["white"], (x, self.y + y, self.z + ze), (x, self.y + y, self.z + ze + 1.0),
                                            0.04, 0.04))
            z += h + 0.1
        roof = z
        s_mast = s0 + 0.55 * long
        mast = self.world(s_mast, 0.0, roof)
        out.append(Tube(m["mast"], mast, (mast[0], mast[1], mast[2] + 6.0), 0.16, 10))
        for dz, w in ((2.2, 3.4), (4.0, 2.2)):
            out.append(Beam(m["mast"], (mast[0], mast[1] - w / 2, mast[2] + dz), (mast[0], mast[1] + w / 2, mast[2] + dz),
                            0.10, 0.10))
        out.append(Beam(m["mast"], (mast[0], mast[1] - 1.2, mast[2] + 2.55), (mast[0], mast[1] + 1.2, mast[2] + 2.55),
                        0.12, 0.22))                                 # the radar
        out.append(Sphere(m["white"], (mast[0], mast[1] - 2.6, mast[2] + 0.75), 0.75, 16))
        out.append(Sphere(m["white"], (mast[0], mast[1] + 2.6, mast[2] + 0.55), 0.55, 16))
        for port in (-1, 1):                                         # two funnels at the after end
            y = port * 0.30 * self.beam
            box(m["funnel"], s0 + 0.2, s0 + 2.6, 1.7, self.foredeck + 2.85, 6.4, y)
            c = self.world(s0 + 1.4, y, self.foredeck + 9.25)
            for dx in (-0.4, 0.4):
                out.append(Tube(m["steel"], (c[0] + dx, c[1], c[2]), (c[0] + dx, c[1], c[2] + 0.7), 0.2, 10))
            for i in range(2):                                       # rafts in their white drums
                a = self.world(s0 + 4.0 + 1.9 * i, port * (self.beam / 2 - 0.9), self.foredeck + 1.0)
                out.append(Tube(m["raft"], a, (a[0] + 1.35, a[1], a[2]), 0.36, 14))
                out.append(Box(m["steel"], a[0] + 0.67, a[1], a[2] - 1.0, 0.9, 0.6, 0.7))
        return out

    def foredeck_gear(self, mats: dict | None = None) -> list:
        """Windlass, bitts and the jackstaff on the open foredeck."""
        from .surroundings import Box, Tube
        m = {**MATS, **(mats or {})}
        out = []
        end = self.stem(self.foredeck)
        s0 = self.fore_s + 0.35 + min(0.52 * (end - self.fore_s), 15.0) + 1.6
        if end - s0 < 4.0:
            return out
        c = self.world(s0 + 1.2, 0.0, self.foredeck)
        for y in (-1.5, 1.5):
            out.append(Tube(m["steel"], (c[0], c[1] + y - 0.55, c[2] + 0.75), (c[0], c[1] + y + 0.55, c[2] + 0.75), 0.55, 16))
            out.append(Box(m["steel"], c[0], c[1] + y, c[2], 1.3, 1.4, 0.3))
        for port in (-1, 1):
            h = self.half_at(s0 + 0.5, self.foredeck) - 0.9
            p = self.world(s0 + 0.5, port * h, self.foredeck)
            for dx in (-0.35, 0.35):
                out.append(Tube(m["steel"], (p[0] + dx, p[1], p[2]), (p[0] + dx, p[1], p[2] + 0.6), 0.16, 12))
        p = self.world(end - 0.9, 0.0, self.foredeck)
        out.append(Tube(m["white"], p, (p[0], p[1], p[2] + 3.6), 0.05, 8))
        return out
