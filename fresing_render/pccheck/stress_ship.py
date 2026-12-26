"""Writes the invented 130 m work vessel of PC check Stress at a chosen size (task 0659c; made in study 0465).

    python stress_ship.py <out.step> --size 25k|100k|... [--revision B] [--json info.json] [--count]

Run as its own program with Blender's Python and the app's bundled OpenCascade, like ``stress_scene.py`` (``stress.py``
starts it when ``FRESING_PCCHECK_STRESS_MODEL`` names a ship); ``--count`` only counts the parts (no shapes, no STEP;
any Python, seconds). Built on the stress model's maker ``stress_scene.py`` (loaded by its path, not copied): its
fasteners, doors, switchgear cabinets, valves, flanges, cable trays, HVAC units, pedestal crane and davit are reused.

The ship (every size, every number made up; nothing of a real ship, no company, no real design): hull of B-spline
shell plates by block and strake, bottom and deck plates, web frames, side and deck longitudinals, brackets at their
crossings, bulkheads; a forward accommodation block (cabins with doors, furniture, ceiling panels), a bridge; an engine
room (gensets, pumps, switchboard, piping with flanged joints, cable trays, gratings, ladders); deck railings, mooring
gear, lifeboats on davits, deck piping; a deck crane; and generic deck machinery – a turntable on bogies below deck, two
track drive units, a roller line, a stern wheel, a stern gantry and a long transfer hose (the moving parts).

**Same ship, more detail:** the sizes do not add copies of the ship, they add what a more complete CAD model has –
internal structure, outfitting, cabin interiors, piping, fasteners (``SIZES``). ``100k-simple`` is the 100k ship as
a CAD program could send it: everything that never moves as a few large shrink-wrapped parts, fasteners left out.
``tiny`` (a few hundred parts) is for tests.

Joint sheet ``<out>.joints.json`` as the stress model's: crane Slew / Boom luff / Hoist, Turntable turn, Clamp (2 track
units), Wheel turn, Gantry tilt, Davit slew (2), the bridge wing doors' Swing. ``--revision B``: about 1 % of the
placed parts changed under the same names (track pads, one block's brackets, one railing side, one pipe line's spools).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STRESS = os.path.join(HERE, "stress_scene.py")


def _stress():
    name = "fresing_stress_scene"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, STRESS)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


st = _stress()
Maker0 = st.Maker
STEEL, GREY, GALV, LIGHT, DARK = st.STEEL, st.GREY, st.GALV, st.LIGHT, st.DARK
BLUE, RED, ORANGE, BLACK = st.BLUE, st.RED, st.ORANGE, st.BLACK
HULL = (0.15, 0.2, 0.28)
WHITE = (0.92, 0.92, 0.9)
WOOD = (0.6, 0.45, 0.3)
RUBBER = (0.1, 0.1, 0.1)

ROOT = "WORK VESSEL WV-130"
L, B2, D = 130000.0, 13000.0, 10000.0        # length, half breadth, depth to main deck (mm)

# the sizes: what each module makes. 0 = left out.
SIZES = {
    "11k": dict(blocks=13, strakes=4, webs=2400.0, side_long=8, deck_long=700.0, brackets=1, bulkheads=6,
                tiers=4, cabins=6, cabin_walls=1, cabin_furniture=1, ceilings=0, ceiling_bolts=0, ext_windows=1,
                gensets=2, pumps=6, swb=6, er_pipes=3, er_spools=4, er_trays=1, er_gratings=1, ladders=8,
                deck_pipes=3, rail_bolts=1, mooring=1, bogies=24, pads=24, rollers=6, lights=24, tween=0, floors=1200.0,
                transverses=1, cabin_hw=0, small_bore=0, tier_rails=0, tier_trays=0),
    "25k": dict(blocks=13, strakes=5, webs=1800.0, side_long=10, deck_long=700.0, brackets=1, bulkheads=8,
                tiers=5, cabins=5, cabin_walls=1, cabin_furniture=1, ceilings=1, ceiling_bolts=0, ext_windows=1,
                gensets=3, pumps=10, swb=10, er_pipes=5, er_spools=5, er_trays=2, er_gratings=2, ladders=16,
                deck_pipes=3, rail_bolts=1, mooring=1, bogies=32, pads=32, rollers=8, lights=24, tween=1, floors=600.0,
                transverses=1, cabin_hw=1, small_bore=20, tier_rails=1, tier_trays=0),
    "50k": dict(blocks=26, strakes=6, webs=1200.0, side_long=14, deck_long=600.0, brackets=1, bulkheads=10,
                tiers=6, cabins=7, cabin_walls=1, cabin_furniture=1, ceilings=1, ceiling_bolts=1, ext_windows=1,
                gensets=4, pumps=14, swb=20, er_pipes=10, er_spools=6, er_trays=3, er_gratings=3, ladders=30,
                deck_pipes=4, rail_bolts=1, mooring=1, bogies=40, pads=40, rollers=10, lights=40, tween=1, floors=600.0,
                transverses=1, cabin_hw=1, small_bore=100, tier_rails=1, tier_trays=1),
    "100k": dict(blocks=26, strakes=8, webs=600.0, side_long=28, deck_long=500.0, brackets=1, bulkheads=12,
                 tiers=8, cabins=10, cabin_walls=1, cabin_furniture=1, ceilings=1, ceiling_bolts=1, ext_windows=1,
                 gensets=4, pumps=20, swb=40, er_pipes=16, er_spools=8, er_trays=4, er_gratings=8, ladders=40,
                 deck_pipes=6, rail_bolts=1, mooring=1, bogies=48, pads=48, rollers=14, lights=60, tween=1, floors=600.0,
                 transverses=1, cabin_hw=1, small_bore=380, tier_rails=1, tier_trays=1),
}
SIZES["100k-simple"] = dict(SIZES["100k"], simple=1)
SIZES["11k-simple"] = dict(SIZES["11k"], simple=1)
SIZES["tiny"] = dict(blocks=4, strakes=2, webs=9600.0, side_long=2, deck_long=3000.0, brackets=0, bulkheads=2,
                     tiers=1, cabins=1, cabin_walls=1, cabin_furniture=1, ceilings=0, ceiling_bolts=0, ext_windows=0,
                     gensets=1, pumps=1, swb=1, er_pipes=1, er_spools=2, er_trays=0, er_gratings=1, ladders=1,
                     deck_pipes=1, rail_bolts=0, mooring=1, bogies=4, pads=4, rollers=2, lights=2, tween=0, floors=4800.0,
                     transverses=1, cabin_hw=1, small_bore=1)

FASTENER = ("ISO ", "DIN ", "Stud bolt", "U-BOLT")


# ---------------------------------------------------------------------------------------------------------
# hull lines (made up): x from the transom (0) to the stem (L), y half breadth, z from the keel
# ---------------------------------------------------------------------------------------------------------

def fx(x: float) -> float:
    """Share of the midship half breadth at x."""
    if x < 20000:
        return 0.86 + 0.14 * x / 20000
    if x > 95000:
        t = min(1.0, (x - 95000) / 35000)
        return max(0.05, 1.0 - t ** 1.8)
    return 1.0


def bow_t(x: float) -> float:
    return min(1.0, max(0.0, (x - 95000) / 35000))


def keel_z(x: float) -> float:
    """The bottom rises towards the transom."""
    return 2600.0 * (1 - x / 16000) ** 2 if x < 16000 else 0.0


def half(x: float, z: float) -> float:
    """Half breadth of the moulded hull at (x, z)."""
    b = B2 * fx(x)
    zz = max(0.0, z)
    mid = 0.78 + 0.22 * math.sqrt(max(0.0, 1 - (1 - min(zz, 2500) / 2500) ** 2)) if zz < 2500 else 1.0
    v = max(0.05, min(1.0, zz / D)) ** 0.55
    t = bow_t(x)
    return b * ((1 - t) * mid + t * v)


class Ship(Maker0):
    def __init__(self, size: str, revision: str = "A", count_only: bool = False):
        super().__init__(dict(st.FULL), revision, seed=465)
        self.s = dict(SIZES[size])
        self.size = size
        self.simple = bool(self.s.get("simple"))
        self.count_only = count_only
        self.L, self.W = 24000.0, 12000.0                # for 0315's helpers that read them (tray runs)
        self.skipped_fasteners = 0
        if count_only:
            self._stub()

    # --- counting without shapes: every shape call returns None, every placement still counts
    def _stub(self):
        class Stub:
            def __getattr__(self, name):
                real = getattr(st._geom(), name)
                if name in ("T", "Rot", "Frame", "on_axis", "Part", "Asm", "walk", "path_uid", "path_matrix",
                            "resolve_joints", "count_parts", "Child", "Joint", "D_"):
                    return real
                return lambda *a, **k: None
        self.g = Stub()

    def fillet(self, shape, r, vertical_only=False):
        return shape if self.count_only else super().fillet(shape, r, vertical_only)

    def part(self, key, name, make, color=None, nurbs=False):
        if self.count_only:
            if key not in self.parts:
                self.parts[key] = self.g.Part(name, None, color)
            return self.parts[key]
        return super().part(key, name, make, color, nurbs)

    def add(self, parent, node, M=None):
        if self.simple and isinstance(node, self.g.Part) and node.name.startswith(FASTENER):
            self.skipped_fasteners += 1
            return None
        return super().add(parent, node, M)

    # ---------------------------------------------------------------------------------------------------
    def build(self):
        g = self.g
        root = self.asm(ROOT)
        if self.simple:
            self.add(root, self.shrinkwrap())
        else:
            self.add(root, self.hull())
            self.add(root, self.accommodation())
            self.add(root, self.engine_room())
            self.add(root, self.outfitting())
        self.add(root, self.crane_on_deck(), g.T(72000, -8800, D) @ g.Rot((0, 0, 1), 180))
        self.add(root, self.machinery())
        self.add(root, self.davits())
        return root

    # =====================================================================================================
    # hull and structure
    # =====================================================================================================
    def hull(self):
        g, s = self.g, self.s
        a = self.asm("HULL")
        nb, ns = s["blocks"], s["strakes"]
        bl = L / nb
        for i in range(nb):
            blk = self.asm(f"BLOCK B{i + 1:02d}")
            x0, x1 = i * bl, (i + 1) * bl
            shell = self.asm(f"SHELL B{i + 1:02d}")
            for side in (-1, 1):
                for j in range(ns):
                    self.add(shell, self.shell_plate(i, j, side, x0, x1, ns))
            if x1 > 16000 and x0 < 120000:               # flat bottom plates
                bot = self.asm(f"BOTTOM B{i + 1:02d}")
                xa = max(x0, 16000.0)
                w = 0.78 * B2 * min(fx(xa), fx(x1))
                n = max(1, int(round(2 * w / 2500)))
                for k in range(n):
                    y0 = -w + k * 2 * w / n
                    p = self.part(("bot", round(xa), round(x1), round(w), k), f"BOTTOM PLATE t18 B{i + 1:02d}-{k + 1:02d}",
                                  lambda xa=xa, x1=x1, y0=y0, n=n, w=w: g.box(xa, y0, 0, x1 - xa, 2 * w / n, 18), HULL)
                    self.add(bot, p)
                self.add(blk, bot)
            self.add(blk, shell)
            self.add(blk, self.deck_block(i, x0, x1, D, "MAIN DECK", 12.0))
            if s["tween"]:
                self.add(blk, self.deck_block(i, x0, x1, 5500.0, "TWEEN DECK", 10.0))
            self.add(blk, self.frames(i, x0, x1))
            if s["floors"]:
                self.add(blk, self.double_bottom(i, x0, x1))
            if s["transverses"]:
                self.add(blk, self.deck_transverses(i, x0, x1))
            self.add(a, blk)
        bh = self.asm("BULKHEADS")
        for k in range(s["bulkheads"]):
            x = 8000 + k * (112000 / max(1, s["bulkheads"] - 1))
            if 39000 < x < 63000:
                continue                                  # the turntable's hold
            self.add(bh, self.bulkhead(k, x))
        self.add(a, bh)
        return a

    def shell_plate(self, i, j, side, x0, x1, ns):
        g = self.g
        t = 16.0
        xs = (x0 + 1, (x0 + x1) / 2, x1 - 1)

        def section(x):
            zk = keel_z(x)
            za, zb = D * j / ns, D * (j + 1) / ns
            za = min(max(za, zk), zb - 150)
            zs = [za + (zb - za) * q / 5 for q in range(6)]
            outer = [(x, side * half(x, z), z) for z in zs]
            inner = [(x, side * (half(x, z) - t), z) for z in reversed(zs)]
            return outer + inner
        nm = f"SHELL PLATE {'PS' if side > 0 else 'SB'} B{i + 1:02d}-S{j + 1}"
        return self.part(("shell", i, j, side), nm, lambda: g.loft([section(x) for x in xs], ruled=False), HULL,
                         nurbs=False)

    def deck_block(self, i, x0, x1, z, name, t, well=True):
        """Deck plates 6 x 2.5 m (each with its own cut-outs: a part of its own) inside the hull's outline, and the
        deck longitudinals under them."""
        g, s = self.g, self.s
        a = self.asm(f"{name} B{i + 1:02d}")
        pw = 2500.0
        x0c, x1c = max(x0, 1000.0), min(x1, 127000.0)
        if x1c - x0c < 1000:
            return a
        hb = min(half(x0c, z), half(x1c, z)) - 300
        if hb < 1500:
            return a
        n = int(2 * hb // pw)
        for k in range(n):
            y0 = -n * pw / 2 + k * pw
            if well and self._in_turntable(x0c, x1c, y0, y0 + pw):
                continue                                  # the turntable's opening
            holes = [(300 + ((i * 977 + k * 613 + q * 1777) % max(1, int(x1c - x0c - 600))),
                      300 + (i * 389 + q * 997 + k * 131) % 1900) for q in range(1 + (i + k) % 3)]
            p = self.part(("dplate", name, i, k), f"{name} PLATE t{t:.0f} B{i + 1:02d}-{k + 1:02d}",
                          lambda holes=holes, y0=y0: g.cut(g.box(x0c, y0, z - t, x1c - x0c, pw, t),
                                                           *[g.box(x0c + hx - 150, y0 + hy - 100, z - t - 1, 300, 200, t + 2)
                                                             for hx, hy in holes]), GREY)
            self.add(a, p)
        # longitudinals (bulb flats) under the deck: same shape per length
        n_l = int(2 * hb // s["deck_long"])
        Ll = x1c - x0c - 20
        for k in range(n_l):
            y = -hb + (k + 0.5) * 2 * hb / n_l
            if well and self._in_turntable(x0c, x1c, y, y):
                continue
            bulb = self.part(("dlong", name, i, k), f"HP 200x10 L{Ll:.0f} {name[:4]} B{i + 1:02d}-L{k + 1:02d}", self._copy(lambda: g.fuse(
                g.box(0, -5, -200, Ll, 10, 200), g.cyl(12, Ll, (0, 6, -188), (1, 0, 0)))), STEEL)
            self.add(a, bulb, g.T(x0c + 10, y, z - t))
        return a

    @staticmethod
    def _in_turntable(xa, xb, ya, yb):
        """Inside the turntable's well (centre x 51 m, radius 10 m): no deck there."""
        xc = min(max(51000.0, xa), xb)
        yc = min(max(0.0, ya), yb)
        return math.hypot(xc - 51000.0, yc) < 10200.0

    def frames(self, i, x0, x1):
        """Web frames (ring frames along the side), side longitudinals and, from 25k, the collar plates where they
        cross."""
        g, s = self.g, self.s
        a = self.asm(f"FRAMES B{i + 1:02d}")
        nst = s["side_long"]
        xs = [x for x in [k * s["webs"] for k in range(int(L // s["webs"]) + 1)] if x0 <= x < x1 and 2000 < x < 126000]
        zs = [1500 + k * (D - 2500) / max(1, nst - 1) for k in range(nst)]
        for x in xs:
            for side in (-1, 1):
                key = ("web", x, side)

                def make(x=x, side=side):
                    zk = keel_z(x) + 50
                    zz = [zk + (D - 60 - zk) * q / 8 for q in range(9)]
                    out = [(side * (half(x, z) - 20), z) for z in zz]
                    inn = [(side * max(200.0, half(x, z) - 820), z) for z in reversed(zz)]
                    pts = out + inn
                    if side < 0:
                        pts = list(reversed(pts))
                    m = g.Frame((x - 6, 0, 0), (0, 1, 0), (1, 0, 0))   # profile in (y, z), extruded along x
                    return g.polygon_prism(pts, 12, m)
                w = self.part(key, f"WEB FRAME FR{int(x / 600):03d} {'PS' if side > 0 else 'SB'}", self._copy(make), STEEL)
                self.add(a, w)
        Ll = x1 - x0 - 20
        if 3000 < x0 and x1 < 120000:
            for side in (-1, 1):
                for k, z in enumerate(zs):
                    y = side * (half(x0, z) - 40)
                    p = self.part(("slong", i, side, k), f"HP 220x11 SIDE LONG B{i + 1:02d}-{'PS' if side > 0 else 'SB'}{k + 1:02d}",
                                  self._copy(lambda: g.fuse(g.box(0, -5.5, 0, Ll, 11, 220), g.cyl(14, Ll, (0, 7, 205), (1, 0, 0)))), STEEL)
                    M = g.T(x0 + 10, y, z) @ g.Rot((1, 0, 0), 90 * side)
                    self.add(a, p, M)
                    if s["brackets"]:
                        thick = 12.0 if not (self.rev == "B" and i == 6) else 14.0
                        nm = f"COLLAR PLATE CP-220 t{thick:.0f}"
                        if thick != 12.0:
                            self.changed.append(nm)
                        col = self.part(("collar", thick), nm, lambda thick=thick: g.polygon_prism(
                            [(0, 0), (300, 0), (300, 60), (60, 300), (0, 300)], thick, g.T(0, 0, -thick / 2)), STEEL)
                        for x in xs:
                            self.add(a, col, g.T(x, y, z) @ g.Rot((0, 1, 0), 90))
        return a

    def double_bottom(self, i, x0, x1):
        """Tank top plates, centre and side girders, and a floor at every frame (pieces between the girders, with a
        lightening hole): the shape changes with the hull, so the floors in the ends are parts of their own."""
        g, s = self.g, self.s
        a = self.asm(f"DOUBLE BOTTOM B{i + 1:02d}")
        hdb = 1500.0
        gy = [-7000.0, -3500.0, 0.0, 3500.0, 7000.0]
        xa, xb = max(x0, 16000.0), min(x1, 112000.0)
        if xb - xa < 1000:
            return a
        for k, y in enumerate(gy):
            p = self.part(("girder", round(xb - xa), k), f"GIRDER {'CL' if y == 0 else 'SG'} t14 B{i + 1:02d}-{k + 1}",
                          lambda y=y: g.box(xa, y - 7, 18, xb - xa, 14, hdb - 30), STEEL)
            self.add(a, p)
        tt = self.deck_block(i, xa, xb, hdb, "TANK TOP", 12.0, well=False)
        self.add(a, tt)
        fs = s["floors"]
        for x in [k * fs for k in range(int(L // fs) + 1)]:
            if not (xa + 50 < x < xb - 50):
                continue
            w = half(x, 750) - 30
            edges = [-w] + gy + [w]
            for q in range(len(edges) - 1):
                ya, yb = edges[q] + 7, edges[q + 1] - 7
                hole = 0 < q < len(edges) - 2
                key = ("floor", x, q)
                p = self.part(key, f"FLOOR PLATE t12 FR{int(x / 600):03d}-{q + 1}", self._copy(lambda ya=ya, yb=yb, hole=hole: (
                    g.cut(g.box(-6, 0, 18, 12, yb - ya, hdb - 30), g.cyl(300, 20, (-10, (yb - ya) / 2, hdb / 2), (1, 0, 0)))
                    if hole else g.box(-6, 0, 18, 12, yb - ya, hdb - 30))), STEEL)
                self.add(a, p, g.T(x, ya, 0))
        return a

    def deck_transverses(self, i, x0, x1):
        """A deck transverse under the main deck at every web frame, with a collar plate at every deck longitudinal
        it crosses."""
        g, s = self.g, self.s
        a = self.asm(f"DECK TRANSVERSES B{i + 1:02d}")
        col = self.part("dcollar", "COLLAR PLATE CP-200 t10", lambda: g.polygon_prism(
            [(0, 0), (250, 0), (250, 50), (50, 250), (0, 250)], 10, g.T(0, 0, -5)), STEEL)
        for x in [k * s["webs"] for k in range(int(L // s["webs"]) + 1)]:
            if not (max(x0, 2000) <= x < min(x1, 126000)):
                continue
            hb = half(x, D) - 300
            if hb < 1500:
                continue
            well = self._in_turntable(x, x, -hb, hb)
            pieces = [(-hb, -10200.0), (10200.0, hb)] if well else [(-hb, hb)]
            for ya, yb in pieces:
                p = self.part(("dtrans", x, ya), f"DECK TRANSVERSE DT FR{int(x / 600):03d}{'S' if ya < 0 and len(pieces) > 1 else ''}",
                              self._copy(lambda ya=ya, yb=yb: g.fuse(g.box(-6, 0, -500, 12, yb - ya, 500), g.box(-75, 0, -515, 150, yb - ya, 15))),
                              STEEL)
                self.add(a, p, g.T(x, ya, D - 12))
            n_l = int(2 * hb // s["deck_long"])
            for k in range(n_l):
                y = -hb + (k + 0.5) * 2 * hb / n_l
                if well and abs(y) < 10200:
                    continue
                self.add(a, col, g.T(x + 6, y, D - 12) @ g.Rot((0, 1, 0), 90) @ g.Rot((0, 0, 1), 180))
        return a

    def bulkhead(self, k, x):
        g = self.g
        a = self.asm(f"BULKHEAD BH-{k + 1:02d}")

        def make():
            zk = keel_z(x)
            zz = [zk + (D - zk) * q / 10 for q in range(11)]
            pts = [(half(x, z) - 20, z) for z in zz] + [(-(half(x, z) - 20), z) for z in reversed(zz)]
            m = g.Frame((x - 6, 0, 0), (0, 1, 0), (1, 0, 0))
            return g.polygon_prism(list(reversed(pts)), 12, m)
        self.add(a, self.part(("bh", k), f"BULKHEAD PLATE BH-{k + 1:02d}", make, STEEL))
        hb = half(x, D) - 400
        stf = self.part(("bhstiff", round(D)), f"HP 180x9 L{D - 900:.0f}", lambda: g.box(0, -4.5, 0, 180, 9, D - 900), STEEL)
        for q in range(int(2 * hb // 750)):
            self.add(a, stf, g.T(x + 6, -hb + q * 750, 500) @ g.Rot((0, 0, 1), 90))
        return a

    # =====================================================================================================
    # accommodation
    # =====================================================================================================
    def accommodation(self):
        g, s = self.g, self.s
        a = self.asm("ACCOMMODATION BLOCK")
        x0, xl, H = 76000.0, 22000.0, 3000.0
        for t in range(s["tiers"]):
            z = D + t * H
            tier = self.asm(f"DECK {'ABCDEFGHIJ'[t]} EL+{z / 1000:.1f}")
            hw = min(half(x0, D), half(x0 + xl, D)) - 600 - t * 200
            depth = min(hw - 1000, 5500.0)
            self.add(tier, self.outer_walls(t, x0, xl, hw, H))
            self.add(tier, self.tier_floor(t, x0, xl, hw))
            n = s["cabins"]
            cw = (xl - 2000) / n
            for side in (-1, 1):
                for c in range(n):
                    cab = self.cabin(cw, depth)
                    M = g.T(x0 + 1000 + c * cw, 0, 0) if side > 0 else g.T(x0 + 1000 + (c + 1) * cw, 0, 0) @ g.Rot((0, 0, 1), 180)
                    self.add(tier, cab, M @ g.T(0, 1000, 0))
            if s.get("tier_rails"):
                self.add(tier, self.tier_railing(t, x0, xl, hw))
            if s.get("tier_trays"):
                save = self.L
                self.L = xl - 3000
                self.add(tier, self.tray_run(f"CABLE TRAY RUN A{t + 1}", 40 + t, 0.0), g.T(x0 + 1500, -300, H - 400))
                self.L = save
            self.add(a, tier, g.T(0, 0, z))
        zb = D + s["tiers"] * H
        self.add(a, self.bridge(x0 + xl - 9000, zb))
        return a

    def outer_walls(self, t, x0, xl, hw, H):
        g, s = self.g, self.s
        a = self.asm("OUTER WALLS")
        pw = 2500.0

        def panel(win):
            def make():
                p = g.box(0, 0, 0, pw, 60, H)
                if win and s["ext_windows"]:
                    p = g.cut(p, g.box(700, -1, 1000, 1100, 62, 900))
                return p
            return make
        n_len = int(xl // pw)
        n_w = int(2 * hw // pw)
        wp = self.part(("owall", t, 1), f"ACC WALL PANEL WP-{pw:.0f} WIN T{t + 1}", panel(True), WHITE)
        bp = self.part(("owall", t, 0), f"ACC WALL PANEL WP-{pw:.0f} T{t + 1}", panel(False), WHITE)
        win = self.part("window", "WINDOW W-1100x900 FIXED", lambda: g.box(700, -10, 1000, 1100, 30, 900), (0.3, 0.45, 0.55))
        for k in range(n_len):
            for side in (-1, 1):
                M = g.T(x0 + k * pw, side * hw, 0) @ (g.Rot((0, 0, 1), 180, (pw / 2, 0, 0)) if side < 0 else g.T())
                self.add(a, wp, M)
                if s["ext_windows"]:
                    self.add(a, win, M)
        for k in range(n_w):
            for xe, turn in ((x0, -90), (x0 + xl, 90)):
                self.add(a, bp if t == 0 else wp, g.T(xe, -hw + k * pw, 0) @ g.Rot((0, 0, 1), turn))
        return a

    def tier_railing(self, t, x0, xl, hw):
        """The walkway railing round a tier, 1 m outside its walls."""
        g = self.g
        a = self.asm("WALKWAY RAILING")
        sec = self.part("trail", "HANDRAIL SECTION HR-2500", lambda: g.fuse(
            g.rod((100, 0, 0), (100, 0, 1100), 24), g.rod((2400, 0, 0), (2400, 0, 1100), 24),
            g.rod((60, 0, 1100), (2440, 0, 1100), 24), g.rod((60, 0, 550), (2440, 0, 550), 17), g.box(60, -30, 0, 2380, 6, 150),
            g.box(40, -40, 0, 120, 80, 12), g.box(2340, -40, 0, 120, 80, 12)), ORANGE)
        for side in (-1, 1):
            for k in range(int(xl // 2500)):
                asm = self.asm("HANDRAIL HR-2500")
                self.add(asm, sec)
                for px in (100, 2400):
                    self.bolt_set(asm, g.T(px, 0, 12.1), 12, 42, washers=0)
                self.add(a, asm, g.T(x0 + k * 2500, side * (hw + 1000), 0))
        return a

    def tier_floor(self, t, x0, xl, hw):
        g = self.g
        a = self.asm("FLOOR AND CORRIDOR")
        p = self.part(("floor", t), f"DECK PLATE t8 ACC T{t + 1}", lambda: g.box(x0, -hw, -8, xl, 2 * hw, 8), GREY)
        if t:
            self.add(a, p)
        mat = self.part("corrmat", "FLOOR COVERING CF-2000", lambda: g.box(0, -900, 0, 2000, 1800, 6), (0.4, 0.42, 0.45))
        for k in range(int(xl // 2000)):
            self.add(a, mat, g.T(x0 + k * 2000, 0, 0))
        return a

    def cabin(self, cw, depth):
        """One cabin: walls, a door, furniture, from 50k ceiling panels, from 100k their hangers. One sub-assembly
        placed in every cabin, as a real model would have it."""
        key = ("cabin", round(cw), round(depth))
        if key in self.parts:
            return self.parts[key]
        g, s = self.g, self.s
        a = self.asm(f"CABIN STANDARD {cw:.0f}x{depth:.0f}")
        H = 2800.0
        if s["cabin_walls"]:
            walls = self.asm("CABIN WALLS")
            panel = self.part(("cpanel", H), f"B15 PANEL CP-600x{H:.0f}", lambda: g.cut(
                g.box(0, 0, 0, 600, 50, H), g.box(15, 15, 15, 570, 20, H - 30)), LIGHT)
            for k in range(int(depth // 600)):
                self.add(walls, panel, g.T(0, k * 600, 0) @ g.Rot((0, 0, 1), 90))
            for k in range(int(cw // 600)):
                if 1 <= k <= 2:
                    continue                           # the door
                self.add(walls, panel, g.T(k * 600, 0, 0))
            self.add(a, walls)
            self.add(a, self.cabin_door(), g.T(650, 0, 0))
        if s["cabin_furniture"]:
            f = self.asm("CABIN FURNITURE")
            self.add(f, self.part("bed", "BERTH 2000x900 FRAME", lambda: g.cut(g.box(0, 0, 0, 2000, 900, 450),
                                                                             g.box(40, 40, 200, 1920, 820, 300)), WOOD),
                     g.T(200, depth - 1000, 0))
            self.add(f, self.part("mattress", "MATTRESS 1950x850", lambda: g.box(25, 25, 250, 1950, 850, 160), (0.7, 0.72, 0.8)),
                     g.T(200, depth - 1000, 0))
            hi = 1900.0
            nm = "LOCKER LK-600"
            locker = self.part(("locker", hi), nm, lambda: g.cut(g.box(0, 0, 0, 600, 550, hi), g.box(20, 20, 20, 560, 510, hi - 40)),
                               LIGHT)
            if s["cabin_hw"]:
                locker = self.locker_asm(locker, hi)
            for k in range(2):
                self.add(f, locker, g.T(cw - 700, 300 + k * 650, 0))
            if s["cabin_hw"]:
                self.cabin_hardware(f, cw, depth, H)
            self.add(f, self.part("desk", "DESK DK-1200", lambda: g.fuse(g.box(0, 0, 720, 1200, 600, 30),
                                                                       g.box(0, 0, 0, 30, 600, 720), g.box(1170, 0, 0, 30, 600, 720)), WOOD),
                     g.T(cw - 1500, depth - 700, 0))
            self.add(f, self.part("chair", "CHAIR CH-1", lambda: g.fuse(g.box(0, 0, 420, 450, 450, 40), g.cyl(25, 420, (225, 225, 0)),
                                                                      g.box(0, 420, 460, 450, 30, 450)), DARK), g.T(cw - 1200, depth - 1250, 0))
            wet = self.asm("WET UNIT WU-1500")
            self.add(wet, self.part("wetbox", "WET UNIT SHELL WU-1500", lambda: g.cut(g.box(0, 0, 0, 1500, 1400, 2300),
                                                                                    g.box(30, 30, 30, 1440, 1340, 2300)), WHITE))
            self.add(wet, self.part("wc", "WC VACUUM V-1", lambda: g.fuse(g.cyl(200, 400, (400, 250, 0)),
                                                                        g.box(250, 0, 0, 300, 150, 800)), WHITE, nurbs=True))
            self.add(wet, self.part("sink", "WASH BASIN WB-500", lambda: g.cut(g.box(900, 0, 800, 500, 400, 150),
                                                                             g.box(950, 50, 850, 400, 300, 150)), WHITE))
            self.add(f, wet, g.T(cw - 1600, 60, 0))
            self.add(a, f)
        if s["ceilings"]:
            c = self.asm("CEILING")
            tile = self.part("ctile", "CEILING PANEL CP-600x600", lambda: g.box(0, 0, 0, 595, 595, 25), WHITE)
            hanger = self.part("hanger", "DIN 7985 M6 x 40 HANGER", lambda: g.fuse(g.cyl(5.5, 4), g.cyl(3, 40, (0, 0, 4))), DARK)
            for ix in range(int(cw // 600)):
                for iy in range(int(depth // 600)):
                    M = g.T(ix * 600, iy * 600, H - 25)
                    self.add(c, tile, M)
                    if s["ceiling_bolts"]:
                        for hx, hy in ((60, 60), (535, 535)):
                            self.add(c, hanger, M @ g.T(hx, hy, 25))
            lamp = self.part("cablamp", "CEILING LIGHT CL-600 LED", lambda: g.box(50, 50, -40, 500, 500, 40), (0.95, 0.95, 0.9))
            self.add(c, lamp, g.T(600, 1200, H - 25))
            self.add(a, c)
        self.parts[key] = a
        return a

    def locker_asm(self, body, hi):
        key = ("lockerasm", hi)
        if key in self.parts:
            return self.parts[key]
        g = self.g
        a = self.asm("LOCKER LK-600 ASSEMBLY")
        self.add(a, body)
        door = self.part(("lkdoor", hi), "LOCKER DOOR LD-300", lambda: g.box(0, -20, 20, 295, 20, hi - 40), LIGHT)
        hinge = self.part("lkhinge", "CONCEALED HINGE CH-35", lambda: g.fuse(g.cyl(17.5, 12, (0, 0, 0), (0, 1, 0)),
                                                                           g.box(-20, 0, -25, 50, 8, 50)), (0.7, 0.7, 0.72))
        handle = self.part("lkhandle", "D-HANDLE DH-128", lambda: g.fuse(g.rod((0, 0, 0), (0, -30, 0), 5), g.rod((0, 0, 128), (0, -30, 128), 5),
                                                                       g.rod((0, -30, 0), (0, -30, 128), 5)), (0.7, 0.7, 0.72))
        scr = self.part(("chip", 4, 16), "DIN 7997 4 x 16", lambda: g.fuse(g.cone(4, 2, 2.5), g.cyl(2, 16, (0, 0, 0), (0, 0, -1))), DARK)
        for d, xo in ((0, 5), (1, 300)):
            self.add(a, door, g.T(xo, 0, 0))
            for zz in (200, hi - 200):
                M = g.T(xo + (20 if d == 0 else 275), 0, zz)
                self.add(a, hinge, M)
                for q in range(4):
                    self.add(a, scr, M @ g.T(-12 + 8 * q, 8, 0) @ g.Rot((1, 0, 0), 90))
            self.add(a, handle, g.T(xo + (250 if d == 0 else 45), -20, hi / 2))
        self.parts[key] = a
        return a

    def cabin_hardware(self, f, cw, depth, H):
        """What a fully outfitted cabin model has: panel joint profiles, sockets, switches, detectors, sprinklers,
        a drawer unit, the berth's deck bolts."""
        g = self.g
        prof = self.part(("hprof", H), f"PANEL JOINT PROFILE H-50 L{H:.0f}", lambda: g.box(-25, -5, 0, 50, 60, H), (0.85, 0.85, 0.85))
        for k in range(int(depth // 600)):
            self.add(f, prof, g.T(0, k * 600, 0))
        for k in range(int(cw // 600)):
            self.add(f, prof, g.T(k * 600, 0, 0) @ g.Rot((0, 0, 1), 90))
        scr = self.part(("pan", 4, 20), "ISO 7045 M4 x 20", lambda: g.fuse(g.cyl(4, 3), g.cyl(2, 20, (0, 0, 0), (0, 0, -1))), DARK)
        items = [("socket", "SOCKET OUTLET SO-2 IP44", lambda: g.box(-40, 0, -40, 80, 40, 80), (0.95, 0.95, 0.95), 3),
                 ("switch", "LIGHT SWITCH LS-1", lambda: g.box(-35, 0, -35, 70, 30, 70), (0.95, 0.95, 0.95), 2),
                 ("smoke", "SMOKE DETECTOR SD-100", lambda: g.cyl(50, 45, (0, 0, -45)), (0.95, 0.95, 0.95), 1),
                 ("sprink", "SPRINKLER HEAD SH-15", lambda: g.fuse(g.cyl(10, 40, (0, 0, -40)), g.cyl(25, 4, (0, 0, -44))), (0.8, 0.6, 0.2), 2),
                 ("speaker", "PA SPEAKER PS-6", lambda: g.cyl(80, 60, (0, 0, -60)), WHITE, 1)]
        for key, nm, mk, col, n in items:
            p = self.part(key, nm, mk, col)
            for q in range(n):
                M = g.T(300 + q * 900, 60, 1100) if key in ("socket", "switch") else g.T(800 + q * 1200, depth / 2, H - 25)
                self.add(f, p, M)
                for sx in (-20, 20):
                    self.add(f, scr, M @ g.T(sx, 0, 0) @ g.Rot((1, 0, 0), 90))
        dr = self.asm("DRAWER UNIT DU-3")
        self.add(dr, self.part("drbody", "DRAWER CABINET DC-400", lambda: g.box(0, 0, 0, 400, 550, 680), WOOD))
        front = self.part("drfront", "DRAWER FRONT DF-400", lambda: g.box(0, -18, 0, 400, 18, 215), WOOD)
        knob = self.part("drknob", "KNOB K-30", lambda: g.fuse(g.cyl(6, 20, (0, 0, 0), (0, -1, 0)), g.sphere(15, (0, -30, 0))), (0.7, 0.7, 0.72))
        for q in range(3):
            self.add(dr, front, g.T(0, 0, 10 + q * 225))
            self.add(dr, knob, g.T(200, -18, 120 + q * 225))
            for sx in (60, 340):
                self.add(dr, scr, g.T(sx, 0, 110 + q * 225) @ g.Rot((1, 0, 0), -90))
        self.add(f, dr, g.T(cw - 1500 + 780, depth - 700, 0))
        for bx in (220, 2180):
            for by in (40, 860):
                self.add(f, self.part(("lagb", 8, 50), "DIN 571 8 x 50", lambda: g.fuse(self.hex_prism(13, 5.5), g.cyl(4, 50, (0, 0, 0), (0, 0, -1))), GALV),
                         g.T(200 + bx - 200, depth - 1000 + by, 60))

    def cabin_door(self):
        key = "cabdoor"
        if key in self.parts:
            return self.parts[key]
        g = self.g
        a = self.asm("CABIN DOOR CD-800 B15")
        self.add(a, self.part("cdframe", "DOOR FRAME DF-800", lambda: g.cut(g.box(-40, -20, 0, 880, 90, 2080),
                                                                         g.box(0, -30, -1, 800, 110, 2041)), LIGHT))
        self.add(a, self.part("cdleaf", "DOOR LEAF DL-800 B15", lambda: g.box(5, 0, 5, 790, 40, 2030), WOOD))
        self.add(a, self.part("cdhandle", "LEVER HANDLE LH-16", lambda: g.fuse(g.cyl(20, 12, (0, 0, 0), (0, -1, 0)),
                                                                             g.rod((0, -12, 0), (-120, -50, 0), 9)), (0.75, 0.75, 0.77)),
                 g.T(720, 0, 1050))
        hinge = self.part("cdhinge", "HINGE H-100", lambda: g.fuse(g.cyl(10, 100), g.box(0, -2, 0, 50, 4, 100)), (0.6, 0.6, 0.62))
        for zz in (200, 1800):
            self.add(a, hinge, g.T(0, -12, zz))
            for k in range(3):
                self.add(a, self.part(("screw7380", 5, 12), "ISO 7380 M5 x 12",
                                      lambda: g.fuse(g.sphere(4.5), g.cyl(2.5, 12, (0, 0, 0), (0, 0, -1))), DARK),
                         g.T(15 + k * 15, -2, zz + 50) @ g.Rot((1, 0, 0), -90))
        self.parts[key] = a
        return a

    def bridge(self, x0, z):
        g = self.g
        a = self.asm("WHEELHOUSE")
        hw = half(x0, D) - 400
        self.add(a, self.part("whfloor", "WHEELHOUSE DECK t8", lambda: g.box(x0 - 1000, -hw, z - 8, 10000, 2 * hw, 8), GREY))
        self.add(a, self.part("whroof", "WHEELHOUSE ROOF", lambda: g.box(x0 - 1000, -hw, z + 3000, 10000, 2 * hw, 60), WHITE))
        front = self.part("whfront", "WHEELHOUSE FRONT WINDOWS", lambda: g.cut(
            g.box(0, -hw, 0, 60, 2 * hw, 3000), *[g.box(-1, -hw + 300 + k * 1500, 1100, 62, 1200, 1300) for k in range(int(2 * hw // 1500))]),
            WHITE)
        self.add(a, front, g.T(x0 + 9000, 0, z))
        cons = self.part("console", "BRIDGE CONSOLE BC-1800", lambda: g.fuse(g.box(0, 0, 0, 900, 1800, 800),
                                                                           g.loft([[(0, 0, 800), (900, 0, 800), (900, 1800, 800), (0, 1800, 800)],
                                                                                   [(300, 0, 1200), (900, 0, 1100), (900, 1800, 1100), (300, 1800, 1200)]],
                                                                                  ruled=False)), DARK)
        for k in range(5):
            self.add(a, cons, g.T(x0 + 7600, -4500 + k * 1900, z))
        for side in (-1, 1):                 # bridge wing doors: the ship's door joints (0315's door with its Swing)
            self.add(a, self.door(), g.T(x0 + 2000, side * hw, z) @ g.Rot((0, 0, 1), 180 if side < 0 else 0))
        return a

    # =====================================================================================================
    # engine room
    # =====================================================================================================
    def engine_room(self):
        g, s = self.g, self.s
        a = self.asm("ENGINE ROOM")
        x0, z0 = 10000.0, 2000.0
        for k in range(s["gensets"]):
            self.add(a, self.genset(k), g.T(x0 + 3000 + (k // 2) * 9000, -5000 + (k % 2) * 6500, z0))
        for k in range(s["pumps"]):
            self.add(a, self.pump(k), g.T(x0 + 1500 + (k % 8) * 2800, -9000 + (k // 8) * 15000, z0))
        if s["swb"]:
            swb = self.asm("MAIN SWITCHBOARD MSB-690V")
            x = 0.0
            for c in range(s["swb"]):
                t = "ABCDE"[c % 5]
                w = {"A": 600, "B": 800, "C": 900, "D": 600, "E": 1000}[t]
                self.add(swb, self.cabinet(t, w, c, 7), g.T(x, 0, 0))
                x += w
            self.add(a, swb, g.T(x0 + 500, 6500, 6000))
        for ln in range(s["er_pipes"]):
            self.add(a, self.er_pipe(ln), g.T(x0, -7000 + ln * 1700, z0 + 3500 + (ln % 2) * 600))
        save = self.L
        self.L = 24000.0
        for k in range(s["er_trays"]):
            self.add(a, self.tray_run(f"CABLE TRAY RUN ER{k + 1}", 20 + k, 0.0), g.T(x0, -3000 + k * 1500, z0 + 6200))
        self.L = save
        for k in range(s["small_bore"]):
            self.add(a, self.small_bore(k), g.T(x0 + 500, -10000 + (k * 337) % 20000, z0 + 800 + (k % 7) * 600))
        for k in range(s["er_gratings"]):
            self.add(a, self.er_platform(k), g.T(x0 + 500 + (k // 4) * 2000, -9000 + (k % 4) * 4500, z0 + 3000 + (k // 4) * 1500))
        for k in range(s["ladders"]):
            self.add(a, self.ladder(), g.T(x0 + 1000 + (k * 4100) % 26000, -10000 + (k * 3700) % 20000, z0))
        return a

    def genset(self, k):
        g = self.g
        a = self.asm(f"GENERATOR SET DG-{k + 1}")
        base = self.part("gsbase", "BASE FRAME BF-6000", lambda: g.cut(g.box(0, 0, 0, 6000, 2000, 300), g.box(100, 100, -1, 5800, 1800, 302)), BLUE)
        self.add(a, base)
        eng = self.part("gsengine", "DIESEL ENGINE 8L 2400 kW", lambda: g.loft([
            [(300, 200, 300), (3700, 200, 300), (3700, 1800, 300), (300, 1800, 300)],
            [(300, 300, 1600), (3700, 300, 1600), (3700, 1700, 1600), (300, 1700, 1600)],
            [(500, 600, 2300), (3500, 600, 2300), (3500, 1400, 2300), (500, 1400, 2300)]], ruled=False), (0.2, 0.4, 0.3))
        self.add(a, eng)
        self.add(a, self.part("gsalt", "ALTERNATOR 3000 kVA", lambda: g.cyl(800, 1800, (3900, 1000, 1200), (1, 0, 0)), BLUE, nurbs=True))
        self.add(a, self.part("gsturbo", "TURBOCHARGER TC-40", lambda: g.revolve(
            [(0, 0), (350, 0), (420, 200), (300, 500), (150, 650), (0, 650)], (200, 1000, 2000), (1, 0, 0)), DARK, nurbs=True))
        self.add(a, self.part(("gstag", k), f"TAG PLATE DG-{k + 1}", lambda: g.box(1000, 150, 1000, 200, 2, 80), WHITE))
        for x in range(500, 6000, 1000):
            for y in (150, 1850):
                self.bolt_set(a, g.T(x, y, 300.1), 24, 300, 2)
        return a

    def pump(self, k):
        key = "pumpasm"
        if key in self.parts:
            return self.parts[key]
        g = self.g
        a = self.asm("CENTRIFUGAL PUMP CP-150")
        self.add(a, self.part("pbase", "PUMP BASE PB-1500", lambda: g.box(0, 0, 0, 1500, 600, 150), BLUE))
        self.add(a, self.part("pbody", "PUMP CASING PC-150", lambda: g.revolve(
            [(0, 0), (280, 0), (300, 80), (250, 220), (0, 220)], (350, 300, 450), (1, 0, 0)), BLUE, nurbs=True))
        self.add(a, self.part("pmotor", "MOTOR IEC 225M 45 kW", lambda: g.fuse(g.cyl(200, 700, (650, 300, 450), (1, 0, 0)),
                                                                             *[g.box(700 + 40 * i, 90, 250, 12, 420, 400) for i in range(12)]),
                              BLUE, nurbs=True))
        for x in (100, 1400):
            for y in (80, 520):
                self.bolt_set(a, g.T(x, y, 150.1), 16, 150, 2)
        self.parts[key] = a
        return a

    def er_pipe(self, ln):
        g, s = self.g, self.s
        dn = (100, 150, 200, 250, 80, 150, 100, 300)[ln % 8]
        od = {80: 88.9, 100: 114.3, 150: 168.3, 200: 219.1, 250: 273.0, 300: 323.9}[dn]
        a = self.asm(f"LINE {('SW', 'FO', 'LO', 'FW', 'CW', 'BW', 'AC', 'BL')[ln % 8]}-{dn}-{ln + 1:03d}")
        n = s["er_spools"]
        Ls = 24000.0 / n - 6
        ch = self.rev == "B" and ln == 0
        flange = self.flange(dn, od)
        for k in range(n):
            nm = f"SPOOL {dn} ER{ln + 1:02d}-{k + 1:02d}"
            if ch:
                self.changed.append(nm)
            sp = self.part(("erspool", ln, k, ch), nm, lambda: g.tube(od / 2, od / 2 - 7, Ls + (30 if ch else 0), (0, 0, 0), (1, 0, 0)),
                           (0.3, 0.45, 0.25))
            x = k * (Ls + 6)
            self.add(a, sp, g.T(x + 3, 0, 0))
            for e, rot in ((x + 3, 90), (x + 3 + Ls, -90)):
                self.add(a, flange, g.T(e, 0, 0) @ g.Rot((0, 1, 0), rot))
            if k:
                self.flanged_joint(a, g.T(x, 0, 0), dn, od)
            sup = self.part(("ersup", dn), f"PIPE SUPPORT PS-{dn}", lambda: g.box(-60, -od, -od / 2 - 220, 120, 2 * od, 20), STEEL)
            self.add(a, sup, g.T(x + Ls / 2, 0, 0))
        if ln % 2 == 0:
            self.add(a, self.valve(dn, od), g.T(Ls * 0.5, 0, od / 2 + 40))
        return a

    def small_bore(self, k):
        """An instrument / sounding / drain line: tube pieces with compression fittings and clamps."""
        g = self.g
        a = self.asm(f"SMALL BORE LINE SB-{k + 1:03d}")
        od = (12.0, 16.0, 22.0, 28.0)[k % 4]
        n = 8 + k % 5
        Lp = 2000.0
        tube = self.part(("sbtube", od), f"TUBE {od:.0f}x1.5 L{Lp:.0f}", lambda: g.tube(od / 2, od / 2 - 1.5, Lp - 40, (20, 0, 0), (1, 0, 0)),
                         (0.75, 0.75, 0.77))
        body = self.part(("sbunion", od), f"STRAIGHT UNION SU-{od:.0f}", lambda: g.fuse(self.hex_prism(od + 8, 30, -15)), (0.8, 0.7, 0.3))
        nut = self.part(("sbnut", od), f"UNION NUT UN-{od:.0f}", lambda: self.hex_prism(od + 6, 16, -8), (0.8, 0.7, 0.3))
        clamp = self.part(("sbclamp", od), f"TUBE CLAMP TC-{od:.0f}", lambda: g.cut(g.box(-15, -od, -od, 30, 2 * od, od + 20),
                                                                               g.cyl(od / 2, 32, (-16, 0, 0), (1, 0, 0))), (0.2, 0.2, 0.2))
        for q in range(n):
            M = g.T(q * Lp, 0, 0)
            self.add(a, tube, M)
            Mu = M @ g.Rot((0, 1, 0), 90)
            self.add(a, body, Mu)
            for sz in (-1, 1):
                self.add(a, nut, Mu @ g.T(0, 0, sz * 20))
            Mc = M @ g.T(Lp / 2, 0, 0)
            self.add(a, clamp, Mc)
            self.add(a, self.screw(6, 30), Mc @ g.T(0, 0, 20))
        return a

    def er_platform(self, k):
        g = self.g
        a = self.asm(f"PLATFORM PF-{k + 1:02d}")
        gw, gl = 1000.0, 3000.0
        for ix in range(7):
            for iy in range(2):
                p = self.part("ergrating", "GRATING 30x3 1000x3000", lambda: g.cut(
                    g.box(0, 0, -30, gl, gw, 30), *[g.box(40, 25 + 45 * b, -31, gl - 80, 25, 32) for b in range(20)]), GALV)
                M = g.T(ix * gl, iy * gw, 0)
                self.add(a, p, M)
                self.grating_clip(a, M @ g.T(gl * 0.5, gw * 0.5, 0))
        return a

    def ladder(self):
        key = "ladderasm"
        if key in self.parts:
            return self.parts[key]
        g = self.g
        a = self.asm("LADDER LD-3000")
        rail = self.part("ladrail", "LADDER RAIL 60x10 L3000", lambda: g.box(0, 0, 0, 10, 60, 3000), ORANGE)
        rung = self.part("rung", "RUNG RD25 L450", lambda: g.rod((0, 30, 0), (460, 30, 0), 12.5), ORANGE)
        self.add(a, rail)
        self.add(a, rail, g.T(450, 0, 0))
        for k in range(10):
            self.add(a, rung, g.T(0, 0, 150 + k * 300))
        self.parts[key] = a
        return a

    # =====================================================================================================
    # deck outfitting: railings, mooring, deck piping, lights
    # =====================================================================================================
    def outfitting(self):
        g, s = self.g, self.s
        a = self.asm("DECK OUTFITTING")
        self.add(a, self.railings())
        if s["mooring"]:
            m = self.asm("MOORING")
            for k, (x, y) in enumerate(((122000, -3500), (122000, 3500), (5000, -9000), (5000, 9000))):
                self.add(m, self.winch(k), g.T(x, y, D))
            boll = self.part("bollard", "BOLLARD DB-300", lambda: g.fuse(g.box(-400, -800, 0, 800, 1600, 40),
                                                                        g.cyl(150, 500, (0, -450, 40)), g.cyl(150, 500, (0, 450, 40)),
                                                                        g.cyl(220, 40, (0, -450, 540)), g.cyl(220, 40, (0, 450, 540))), BLACK)
            for k in range(12):
                x = 3000 + (k // 2) * 22000 if k < 10 else 118000
                y = (half(x, D) - 900) * (1 if k % 2 else -1)
                self.add(m, boll, g.T(x, y, D))
            self.add(a, m)
        for ln in range(s["deck_pipes"]):
            self.add(a, self.deck_pipe(ln), g.T(8000, -11500 + ln * 500 if ln % 2 else 11500 - ln * 500, D + 600))
        light = self.asm("FLOODLIGHT FL-400W")
        self.add(light, self.part("lamphouse", "LUMINAIRE HOUSING LH-400", lambda: g.fuse(
            g.box(-200, 0, -120, 400, 160, 240), g.cyl(80, 60, (0, 0, -180))), DARK, nurbs=True))
        self.add(light, self.part("lens", "LENS GLASS LG-400", lambda: g.box(-180, 160, -100, 360, 8, 200), (0.85, 0.9, 0.95)))
        for zz in (-100, 100):
            self.bolt_set(light, g.T(0, 0, zz) @ g.Rot((1, 0, 0), 90), 12, 15, washers=0)
        for k in range(s["lights"]):
            x = 3000 + (k // 2) * (110000 / max(1, s["lights"] // 2))
            side = 1 if k % 2 else -1
            self.add(a, light, g.T(x, side * (half(x, D) - 300), D + 3000) @ g.Rot((0, 0, 1), -90 * side))
        return a

    def railings(self):
        g = self.g
        a = self.asm("DECK RAILINGS")
        for side in (-1, 1):
            sd = self.asm("RAILING PS" if side > 0 else "RAILING SB")
            x = 1000.0
            k = 0
            while x < 124000:
                x1 = x + 3000
                y0, y1 = side * (half(x, D) - 80), side * (half(x1, D) - 80)
                Ls = math.hypot(x1 - x, y1 - y0)
                ch = self.rev == "B" and side > 0
                toe = 160.0 if ch else 150.0
                key = ("rail", round(Ls / 10), toe)
                nm = f"HANDRAIL SECTION HR-{Ls:.0f}" + (" T160" if ch else "")
                if ch:
                    self.changed.append(nm)
                sec = self.part(key, nm, lambda Ls=Ls, toe=toe: g.fuse(
                    g.rod((100, 0, 0), (100, 0, 1100), 24), g.rod((Ls - 100, 0, 0), (Ls - 100, 0, 1100), 24),
                    g.rod((60, 0, 1100), (Ls - 60, 0, 1100), 24), g.rod((60, 0, 550), (Ls - 60, 0, 550), 17),
                    g.box(60, -30, 0, Ls - 120, 6, toe), g.box(40, -40, 0, 120, 80, 12), g.box(Ls - 160, -40, 0, 120, 80, 12)),
                    ORANGE)
                ang = math.degrees(math.atan2(y1 - y0, x1 - x))
                M = g.T(x, y0, D) @ g.Rot((0, 0, 1), ang)
                asm = self.asm("HANDRAIL HR-3000")
                self.add(asm, sec)
                if self.s["rail_bolts"]:
                    for px in (100, Ls - 100):
                        self.bolt_set(asm, g.T(px, 0, 12.1), 12, 12 + 30, washers=0)
                self.add(sd, asm, M)
                x, k = x1, k + 1
            self.add(a, sd)
        return a

    def winch(self, k):
        key = "mwinch"
        if key in self.parts:
            return self.parts[key]
        g = self.g
        a = self.asm("MOORING WINCH MW-20")
        self.add(a, self.part("mwframe", "WINCH FRAME WF-20", lambda: g.cut(g.box(0, 0, 0, 2400, 1600, 900),
                                                                           g.box(200, -1, 200, 2000, 1602, 701)), BLUE))
        self.add(a, self.part("mwdrum", "MOORING DRUM MD-800", lambda: g.revolve(
            [(0, 0), (700, 0), (700, 40), (400, 40), (400, 1460), (700, 1460), (700, 1500), (0, 1500)], (1200, 50, 800), (0, 1, 0)),
            DARK, nurbs=True))
        self.add(a, self.part("mwmotor", "HYDRAULIC MOTOR HM-90", lambda: g.cyl(220, 500, (1200, 1600, 800), (0, 1, 0)), BLUE))
        for x in (150, 2250):
            for y in (150, 1450):
                self.bolt_set(a, g.T(x, y, 0.1), 24, 40, 2)
        self.parts[key] = a
        return a

    def deck_pipe(self, ln):
        g = self.g
        dn = (100, 150, 80, 200, 100, 150)[ln % 6]
        od = {80: 88.9, 100: 114.3, 150: 168.3, 200: 219.1}[dn]
        a = self.asm(f"DECK LINE {('FW', 'FI', 'AIR', 'HYD', 'FO', 'SW')[ln % 6]}-{dn}-{ln + 1:02d}")
        n, Ls = 11, 5994.0
        flange = self.flange(dn, od)
        for k in range(n):
            x = k * 6000
            sp = self.part(("dspool", ln, k), f"SPOOL {dn} D{ln + 1:02d}-{k + 1:02d}",
                           lambda: g.tube(od / 2, od / 2 - 6, Ls, (0, 0, 0), (1, 0, 0)), (0.75, 0.2, 0.15) if ln % 6 == 1 else (0.3, 0.45, 0.25))
            self.add(a, sp, g.T(x + 3, 0, 0))
            for e, rot in ((x + 3, 90), (x + 3 + Ls, -90)):
                self.add(a, flange, g.T(e, 0, 0) @ g.Rot((0, 1, 0), rot))
            if k:
                self.flanged_joint(a, g.T(x, 0, 0), dn, od)
            sup = self.part(("dsup", dn), f"PIPE SUPPORT DS-{dn}", lambda: g.box(-60, -od, -600, 120, 2 * od, 600 - od / 2), STEEL)
            self.add(a, sup, g.T(x + Ls / 2, 0, 0))
        return a

    # =====================================================================================================
    # the moving parts: deck crane, deck machinery, davits
    # =====================================================================================================
    def crane_on_deck(self):
        a = self.crane()                                 # 0315's pedestal crane (slew, luff, hoist)
        a.name = "DECK CRANE DC-40"
        return a

    def davits(self):
        g = self.g
        a = self.asm("LIFEBOATS")
        boat = self.part("lifeboat", "FREE-FALL LIFEBOAT LB-40", lambda: g.loft([
            [(x, (y * w), z * h) for y, z in ((-1, 0.2), (1, 0.2), (1, 1), (-1, 1))]
            for x, w, h in ((0, 600, 1800), (2000, 1500, 2600), (5000, 1600, 2800), (8000, 1200, 2500), (9000, 300, 1800))],
            ruled=False), ORANGE)
        for side in (-1, 1):
            x = 70000
            y = side * (half(x, D) - 1200)
            self.add(a, self.davit(), g.T(x - 3000, y, D) @ g.Rot((0, 0, 1), 90 * side))
            self.add(a, boat, g.T(x - 1000, y - side * 500, D + 500))
        return a

    def machinery(self):
        g = self.g
        a = self.asm("DECK MACHINERY")
        self.add(a, self.turntable(), g.T(51000, 0, 1600))
        for k in range(2):
            self.add(a, self.track_unit(k), g.T(26000 - k * 9000, 0, D))
        self.add(a, self.roller_line(), g.T(0, 0, D))
        self.add(a, self.wheel(), g.T(6000, 0, D + 7000))
        self.add(a, self.gantry(), g.T(2500, 0, D))
        self.add(a, self.part("transferhose", "TRANSFER HOSE TH-220", lambda: self._hose(), BLACK))
        return a

    def _hose(self):
        """A long transfer hose from the turntable over the track units to the wheel: one swept B-spline."""
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
        from OCP.GeomAPI import GeomAPI_PointsToBSpline
        from OCP.collections import Array1_gp_Pnt as TColgp_Array1OfPnt
        from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt
        pts = [(51000, 7000, 7600), (46000, 5000, 9200), (40000, 0, D + 1500), (30000, 0, D + 1500), (22000, 0, D + 1500),
               (12000, 0, D + 1500), (8500, 0, D + 5000), (6000, 0, D + 11120)]
        arr = TColgp_Array1OfPnt(1, len(pts))
        for i, p in enumerate(pts):
            arr.SetValue(i + 1, gp_Pnt(*p))
        curve = GeomAPI_PointsToBSpline(arr, 3, 3).Curve()
        edge = BRepBuilderAPI_MakeEdge(curve).Edge()
        t0 = curve.DN(curve.FirstParameter(), 1)
        prof = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*pts[0]), gp_Dir(t0)), 110)).Edge()).Wire()
        ps = BRepOffsetAPI_MakePipeShell(BRepBuilderAPI_MakeWire(edge).Wire())
        ps.SetMode(False)
        ps.SetTolerance(0.05, 0.5, 1e-3)
        ps.SetMaxSegments(24)
        ps.Add(prof)
        ps.Build()
        ps.MakeSolid()
        return ps.Shape()

    def turntable(self):
        g, s = self.g, self.s
        a = self.asm("DECK TURNTABLE DT-19000")
        R = 9500.0
        self.add(a, self.part("crbase", "TURNTABLE BASE RING BR-19000", lambda: g.revolve(
            [(R - 900, 0), (R, 0), (R, 600), (R - 900, 600)]), STEEL))
        nb = s["bogies"]
        bogie = self.asm("SUPPORT BOGIE SB-2")
        self.add(bogie, self.part("bgframe", "BOGIE FRAME BF-2", lambda: g.cut(g.box(-600, -300, 0, 1200, 600, 500),
                                                                             g.box(-500, -310, 100, 1000, 620, 500)), BLUE))
        wheel = self.part("bgwheel", "BOGIE WHEEL BW-400", lambda: g.revolve(
            [(0, -120), (200, -120), (200, 120), (0, 120)], (0, 0, 0), (0, 1, 0)), DARK, nurbs=True)
        for wx in (-300, 300):
            self.add(bogie, wheel, g.T(wx, 0, 400))
            self.add(bogie, self.part("bgpin", "WHEEL PIN WP-60", lambda: g.cyl(30, 700, (0, -350, 0), (0, 1, 0)), DARK), g.T(wx, 0, 400))
        for x in (-500, 500):
            for y in (-200, 200):
                self.bolt_set(bogie, g.T(x, y, 0.1), 20, 40, 1)
        for k in range(nb):
            t = 360.0 * k / nb
            self.add(a, bogie, g.Rot((0, 0, 1), t) @ g.T(R - 450, 0, 600))
        tt = self.asm("TURNTABLE PLATFORM TP-19000")
        ns = 24
        sector = self.part("ttsector", "TURNTABLE DECK SECTOR TS-15", lambda: g.revolve(
            [(3200, 0), (R, 0), (R, 40), (3200, 40)], (0, 0, 0), (0, 0, 1), 360.0 / ns), STEEL)
        rib = self.part("ttrib", "RADIAL GIRDER RG-5000", lambda: g.box(3200, -150, -600, R - 4500, 300, 600), STEEL)
        wall = self.part("ttwall", "OUTER WALL SEGMENT OW-15", lambda: g.revolve(
            [(R - 30, 0), (R, 0), (R, 2500), (R - 30, 2500)], (0, 0, 0), (0, 0, 1), 360.0 / ns), STEEL)
        for k in range(ns):
            Mk = g.Rot((0, 0, 1), 360.0 * k / ns)
            self.add(tt, sector, Mk)
            self.add(tt, rib, Mk)
            self.add(tt, wall, Mk @ g.T(0, 0, 40))
            for q in range(6):
                self.bolt_set(tt, Mk @ g.T(R - 300 - q * 1000, 0, 40.1), 24, 40, 1)
        self.add(tt, self.part("ttcore", "CORE CYLINDER CC-6000", lambda: g.tube(3200, 3150, 4000), STEEL))
        self.add(tt, self.part("ttcoil", "BALLAST RING BR-4000", lambda: g.tube(R - 200, 3400, 3600, (0, 0, 40)), (0.08, 0.08, 0.1)))
        for k in range(12):
            self.add(tt, self.part("ttstanch", "CORE STANCHION CS-4000", lambda: g.box(-100, -100, 0, 200, 200, 4000), STEEL),
                     g.Rot((0, 0, 1), 30.0 * k) @ g.T(3300, 0, 40))
        c = self.add(a, tt, g.T(0, 0, 1205))
        a.joint("Turntable turn", "rotate", [c], (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), limits=(-3600.0, 3600.0))
        return a

    def track_unit(self, k):
        g, s = self.g, self.s
        a = self.asm(f"TRACK DRIVE TD-{k + 1}")
        Lt = 6000.0
        frame = self.part("tnframe", "TRACK DRIVE FRAME TF-6000", lambda: g.cut(g.box(-500, -1600, 0, Lt + 1000, 3200, 3600),
                                                                             g.box(-501, -1300, 300, Lt + 1002, 2600, 3000)), BLUE)
        self.add(a, frame)
        for tr, z in (("LOWER", 400.0), ("UPPER", 2200.0)):
            track = self.asm(f"TRACK {tr} TR-6000")
            self.add(track, self.part("tnbeam", "TRACK BEAM TB-6000", lambda: g.box(0, -400, 0, Lt, 800, 500), BLUE))
            for sx in (300, Lt - 300):
                self.add(track, self.part("tnsprocket", "SPROCKET SP-600", lambda: g.revolve(
                    [(0, -350), (300, -350), (300, 350), (0, 350)], (0, 0, 0), (0, 1, 0)), DARK, nurbs=True), g.T(sx, 0, 250))
            hi = 80.0 if not self.rev == "B" else 90.0
            nm = "TRACK PAD TP-150"
            if self.rev == "B":
                self.changed.append(nm)
            pad = self.asm("PAD ASSEMBLY PA-150")
            self.add(pad, self.part(("tnpad", hi), nm, lambda hi=hi: g.box(0, -350, 0, 140, 700, 25), DARK))
            self.add(pad, self.part(("tnrub", hi), "PAD RUBBER PR-150", lambda hi=hi: g.box(5, -300, 25, 130, 600, hi), RUBBER))
            for y in (-250, 250):
                self.add(pad, self.screw(12, 40), g.T(70, y, 25.1))
            n = s["pads"]
            for q in range(n):
                self.add(track, pad, g.T(q * Lt / n, 0, 500) if tr == "LOWER" else g.T(q * Lt / n, 0, -125) @ g.Rot((1, 0, 0), 180, (70, 0, 0)))
            c = self.add(a, track, g.T(0, 0, z))
            if tr == "UPPER":
                a.joint("Clamp", "slide", [c], (0.0, 0.0, z), (0.0, 0.0, 1.0), limits=(-300.0, 300.0))
        for q in range(4):
            self.add(a, self.part("tncyl", "CLAMP CYLINDER CC-160", lambda: g.fuse(g.cyl(100, 900), g.cyl(50, 500, (0, 0, 900))), (0.75, 0.75, 0.77)),
                     g.T(800 + q * 1400, 0, 2800))
        for x in (0, Lt):
            for y in (-1500, 1500):
                self.bolt_set(a, g.T(x, y, 0.1), 30, 50, 2)
        return a

    def roller_line(self):
        g, s = self.g, self.s
        a = self.asm("ROLLER LINE")
        rb = self.asm("ROLLER BOX RB-600")
        self.add(rb, self.part("rbframe", "ROLLER BOX FRAME RF-600", lambda: g.cut(g.box(-400, -500, 0, 800, 1000, 900),
                                                                                  g.box(-410, -400, 200, 820, 800, 800)), BLUE))
        self.add(rb, self.part("rbroller", "ROLLER RL-300x800", lambda: g.revolve(
            [(0, -400), (150, -400), (180, -300), (180, 300), (150, 400), (0, 400)], (0, 0, 600), (0, 1, 0)), DARK, nurbs=True))
        for x in (-300, 300):
            for y in (-400, 400):
                self.bolt_set(rb, g.T(x, y, 0.1), 16, 40, 1)
        for k in range(s["rollers"]):
            x = 9000 + k * (32000 / max(1, s["rollers"]))
            if 16000 < x < 24000 or 25000 < x < 33000:
                x = 34000 + k * 500                  # not under a track unit
            self.add(a, rb, g.T(x, 0, 0))
        return a

    def wheel(self):
        g = self.g
        a = self.asm("STERN WHEEL SW-8000")
        rot = self.asm("WHEEL ROTOR")
        Rw = 4000.0
        self.add(rot, self.part("owrim", "WHEEL RIM WR-8000", lambda: g.revolve(
            [(Rw - 300, -500), (Rw, -500), (Rw, -400), (Rw - 120, -300), (Rw - 120, 300), (Rw, 400), (Rw, 500), (Rw - 300, 500)],
            (0, 0, 0), (0, 1, 0)), ORANGE, nurbs=True))
        self.add(rot, self.part("owhub", "WHEEL HUB WH-800", lambda: g.cyl(400, 1200, (0, -600, 0), (0, 1, 0)), ORANGE))
        for k in range(12):
            t = 2 * math.pi * k / 12
            self.add(rot, self.part("owspoke", "SPOKE CHS 219x12", lambda: g.tube(110, 98, Rw - 700, (0, 0, 0), (1, 0, 0)), ORANGE),
                     g.Rot((0, 1, 0), math.degrees(t)) @ g.T(400, 0, 0))
        for k in range(36):
            self.add(rot, self.part("owroller", "RIM ROLLER RR-200", lambda: g.cyl(100, 600, (0, -300, 0), (0, 1, 0)), DARK),
                     g.Rot((0, 1, 0), 10.0 * k) @ g.T(Rw - 220, 0, 0))
        c = self.add(a, rot)
        a.joint("Wheel turn", "rotate", [c], (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), limits=(-3600.0, 3600.0))
        self.add(a, self.part("owframe", "WHEEL SUPPORT WS-8000", lambda: g.fuse(g.box(-600, -1000, -7000, 1200, 200, 7000),
                                                                                g.box(-600, 800, -7000, 1200, 200, 7000), g.box(-600, -1000, -7000, 1200, 2000, 300)), BLUE))
        return a

    def gantry(self):
        g = self.g
        a = self.asm("STERN GANTRY SG-150")
        base = self.part("afbase", "GANTRY FOUNDATION GF-1", lambda: g.box(-800, -800, 0, 1600, 1600, 800), BLUE)
        for y in (-7500, 7500):
            self.add(a, base, g.T(0, y, 0))
        fr = self.asm("STERN GANTRY SG-150 MOVING")
        leg = self.part("afleg", "GANTRY LEG GL-12000", lambda: g.loft([
            [(-600, -500, 0), (600, -500, 0), (600, 500, 0), (-600, 500, 0)],
            [(-450, -400, 6000), (450, -400, 6000), (450, 400, 6000), (-450, 400, 6000)],
            [(-400, -350, 12000), (400, -350, 12000), (400, 350, 12000), (-400, 350, 12000)]], ruled=False), BLUE)
        for y in (-7500, 7500):
            self.add(fr, leg, g.T(0, y, 800))
        self.add(fr, self.part("afbeam", "GANTRY CROSSBEAM GC-16000", lambda: g.box(-400, -7900, 12500, 800, 15800, 900), BLUE))
        self.add(fr, self.part("afsheave", "GANTRY SHEAVE GS-3000", lambda: g.sheave(1500, 60, 300, 120, 300), DARK, nurbs=True),
                 g.T(-600, 0, 11500) @ g.Rot((1, 0, 0), 90))
        for y in (-7500, 7500):
            self.add(fr, self.part("afcyl", "LUFFING CYLINDER LC-400", lambda: g.fuse(g.cyl(200, 4500), g.cyl(110, 3500, (0, 0, 4500))),
                                   (0.75, 0.75, 0.77)), g.T(2500, y, 800) @ g.Rot((0, 1, 0), -25))
        c = self.add(a, fr)
        a.joint("Gantry tilt", "rotate", [c], (0.0, 0.0, 800.0), (0.0, 1.0, 0.0), limits=(-60.0, 60.0))
        return a

    # =====================================================================================================
    # simplified: what never moves as a few shrink-wrapped parts
    # =====================================================================================================
    def shrinkwrap(self):
        g = self.g
        a = self.asm("SHIP SIMPLIFIED (SHRINKWRAP)")
        for nm, xa, xb in (("AFT", 0.0, 40000.0), ("MID", 40000.0, 95000.0), ("FWD", 95000.0, L)):
            def make(xa=xa, xb=xb):
                secs = []
                for q in range(5):
                    x = min(xb - 1, max(xa + 1, xa + (xb - xa) * q / 4))
                    zk = keel_z(x)
                    zs = [zk + (D - zk) * r / 7 for r in range(8)]
                    secs.append([(x, -half(x, z), z) for z in reversed(zs)] + [(x, half(x, z), z) for z in zs])
                return g.loft(secs, ruled=False)
            self.add(a, self.part(("swhull", nm), f"HULL {nm} SHRINKWRAP", make, HULL))
        x0, xl = 76000.0, 22000.0
        for t in range(self.s["tiers"]):
            hw = min(half(x0, D), half(x0 + xl, D)) - 600 - t * 200
            self.add(a, self.part(("swacc", t), f"ACCOMMODATION TIER {t + 1} SHRINKWRAP",
                                  lambda hw=hw, t=t: g.box(x0, -hw, D + t * 3000, xl, 2 * hw, 3000), WHITE))
        hw = half(x0 + xl - 9000, D) - 400
        zb = D + self.s["tiers"] * 3000
        self.add(a, self.part("swbridge", "WHEELHOUSE SHRINKWRAP", lambda: g.box(x0 + xl - 10000, -hw, zb, 10000, 2 * hw, 3060), WHITE))
        for side in (-1, 1):
            def rail(side=side):
                pts = []
                for q in range(25):
                    x = 1000 + q * 5000
                    pts.append((x, side * (half(x, D) - 80)))
                prof = pts + [(x, y - side * 40) for x, y in reversed(pts)]
                if side < 0:
                    prof = list(reversed(prof))
                return g.polygon_prism(prof, 1100, g.T(0, 0, D))
            self.add(a, self.part(("swrail", side), f"RAILING {'PS' if side > 0 else 'SB'} SHRINKWRAP", rail, ORANGE))
        for k, (x, y) in enumerate(((122000, -3500), (122000, 3500), (5000, -9000), (5000, 9000))):
            self.add(a, self.part(("swwinch", k), f"MOORING WINCH MW-20 SHRINKWRAP {k + 1}",
                                  lambda x=x, y=y: g.box(x, y, D, 2400, 1600, 1500), BLUE))
        return a


# ---------------------------------------------------------------------------------------------------------

def build(path: str, size: str, revision: str = "A", info_path: str = "", count_only: bool = False) -> dict:
    t0 = time.time()
    m = Ship(size, revision, count_only)
    g = m.g
    root = m.build()
    t_shapes = time.time() - t0
    info: dict = {"size": size, "revision": revision, "seconds_shapes": round(t_shapes, 1)}
    if count_only:
        placed = sum(1 for n, *_ in g.walk(root) if isinstance(n, g.Part))
        fast = sum(1 for n, *_ in g.walk(root) if isinstance(n, g.Part) and n.name.startswith(FASTENER))
        uniq = len({id(n) for n, *_ in g.walk(root) if isinstance(n, g.Part)})
        info.update(placed=placed, unique=uniq, fasteners=fast, fastener_share=round(fast / max(1, placed), 3))
        by_top: dict = {}
        for n, _u, _W, _l, path in g.walk(root):
            if isinstance(n, g.Part) and path:
                top = path[0].node.name
                by_top[top] = by_top.get(top, 0) + 1
        info["by_module"] = by_top
        return info
    joints = g.resolve_joints(root)
    g.write_step(root, path)
    info.update(st.stats(g, root, m))
    changed = set(m.changed)
    info["changed_unique"] = sorted(changed)
    info["changed_placed"] = sum(1 for n, *_ in g.walk(root) if isinstance(n, g.Part) and n.name in changed)
    info["fasteners_left_out"] = m.skipped_fasteners
    info.update({"root": ROOT, "seconds": round(time.time() - t0, 1), "mb": round(os.path.getsize(path) / 1e6, 1),
                 "joints": len(joints)})
    with open(os.path.splitext(path)[0] + ".joints.json", "w", encoding="utf-8") as fh:
        json.dump({"root": ROOT, "units": "mm", "joints": joints}, fh, indent=1)
    if info_path:
        with open(info_path, "w", encoding="utf-8") as fh:
            json.dump(info, fh, indent=1)
    return info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--size", default="11k", choices=sorted(SIZES))
    ap.add_argument("--revision", default="A", choices=("A", "B"))
    ap.add_argument("--json", default="")
    ap.add_argument("--count", action="store_true", help="count the parts only (no shapes, no STEP)")
    a = ap.parse_args(argv)
    info = build(a.out, a.size, a.revision, a.json, a.count)
    print(json.dumps(info), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
