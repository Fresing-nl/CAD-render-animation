"""Study 0465 point 7: the invented ship's cable-lay spread as ~10 modules, each its own STEP file.

    python modules_scene.py <out folder> [--ship 50k|100k-simple|...] [--count]

Writes into <out folder> (run with Blender's Python and the app's OpenCascade, as ``ship_scene.py``):
- ``ship.step`` – the ship of that size **without** its spread (hull, accommodation, engine room, outfitting, deck
  crane, lifeboats);
- ``M01 … M11 <name>.step`` – the spread's modules, each on its own skid (a grillage of beams, four padeyes with
  their shackles, sea-fastening clamps with bolts), drawn where they stand in the **full** set-up (ship coordinates);
  M11 (a cable jointing container) belongs to the **repair** set-up only;
- ``M03 … rev B.step`` – the first tensioner with new track pads (a model update of one module);
- ``cable_500.step`` – the product cable, Ø 500 mm, from the carousel over the loading tower's chute, the roller
  skids and both tensioners to the overboarding wheel: one B-spline sweep, as a CAD cable;
- ``modules.json`` – per file: parts, unique, MB, seconds; the full and the repair set-up (which modules, where).

Everything invented; the modules reuse ``ship_scene.py``'s carousel, tensioner, roller box, wheel and A-frame.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ship_scene as S  # noqa: E402

D = S.D
CABLE_R = 250.0                     # mm: a 500 mm export cable
CHUTE_R = 6000.0                    # mm: the loading tower's chute

# where each module stands: (x, y) on the main deck, turn about z (deg) – full set-up; repair set-up below
FULL = {"M01": (51000, 0, 0), "M02": (40000, 0, 0), "M03": (26000, 0, 0), "M04": (17000, 0, 0),
        "M05": (33500, 0, 0), "M06": (10750, 0, 0), "M07": (6000, 0, 0), "M08": (2500, 0, 0),
        "M09": (45000, -9000, 0), "M10": (36000, 9000, 0)}
REPAIR = {"M03": (22000, 0, 0), "M07": (6000, 0, 0), "M08": (2500, 0, 0), "M09": (30000, -9000, 0),
          "M10": (30000, 9000, 0), "M11": (45000, 0, 90)}
NAMES = {"M01": "CAROUSEL CR-2000t", "M02": "LOADING TOWER LT-12", "M03": "TENSIONER TN-1 30t",
         "M04": "TENSIONER TN-2 30t", "M05": "ROLLER SKID RS-FWD", "M06": "ROLLER SKID RS-AFT",
         "M07": "OVERBOARDING WHEEL OW-8000", "M08": "A-FRAME AF-150", "M09": "POWER PACK HPU-800",
         "M10": "CONTROL CABIN CC-1", "M11": "JOINTING CONTAINER JC-40"}


def _line(p, q, step=2000.0):
    n = max(1, int(math.dist(p, q) // step))
    return [tuple(p[i] + (q[i] - p[i]) * k / n for i in range(3)) for k in range(1, n + 1)]


def _arc(cx, cz, r, a0, a1, step=5.0):
    """Points round a circle in the x-z plane (angles from straight up, + towards +x)."""
    n = max(1, int(abs(a1 - a0) // step))
    return [(cx + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), 0.0,
             cz + r * math.cos(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _tangent(qx, qz, cx, cz, r, side):
    """The angle (from straight up) of the tangent point on a circle seen from (qx, qz); side +1: the point on the
    side of +x round the top."""
    dx, dz = qx - cx, qz - cz
    d = math.hypot(dx, dz)
    base = math.degrees(math.atan2(dx, dz))
    off = math.degrees(math.acos(r / d))
    return base - side * off if side > 0 else base + off


def cable_corners():
    """The product cable's route as corners with a bend radius each (mm, x-z plane, y = 0): from the carousel's coil
    up round the loading tower's chute (the wrap is the corner's fillet), down onto the roller skids and through both
    tensioners at the pads' height, up round the top of the overboarding wheel and a little down its far side."""
    zc_chute, rc = D + 2400.0, CHUTE_R + CABLE_R
    z_run = D + 1405.0 + CABLE_R
    wc, rw = (6000.0, D + 7400.0), 4000.0 + CABLE_R
    start = (46500.0, D + 400 + 1205 + 3640 + CABLE_R)

    def apex(c, r, a1, a2):
        m, h = math.radians((a1 + a2) / 2), math.radians(abs(a1 - a2) / 2)
        d = r / math.cos(h)
        return (c[0] + d * math.sin(m), c[1] + d * math.cos(m))
    a_in = _tangent(start[0], start[1], 40000.0, zc_chute, rc, +1)
    k1 = apex((40000.0, zc_chute), rc, a_in, -45.0)
    p_out = (40000.0 + rc * math.sin(math.radians(-45)), zc_chute + rc * math.cos(math.radians(-45)))
    k2 = (p_out[0] - (p_out[1] - z_run), z_run)
    k3 = (11000.0, z_run)                                 # aft of the second tensioner
    a_w = _tangent(k3[0], k3[1], wc[0], wc[1], rw, +1)
    k4 = apex(wc, rw, a_w, -100.0)
    t_end = (wc[0] + rw * math.sin(math.radians(-100)), wc[1] + rw * math.cos(math.radians(-100)))
    end = (t_end[0] + 2000 * math.sin(math.radians(-190)), t_end[1] + 2000 * math.cos(math.radians(-190)))
    return [(start, 0.0), (k1, rc), (k2, 5000.0), (k3, 5000.0), (k4, rw), (end, 0.0)]


def cable_segments():
    """Lines and arcs (3D, y = 0) of the route: [("line", p, q)] / [("arc", p, mid, q)]."""
    pts = cable_corners()
    P3 = [(x, 0.0, z) for (x, z), _r in pts]
    segs, cur = [], P3[0]
    for i in range(1, len(pts) - 1):
        (x, z), r = pts[i]
        a, b, c = P3[i - 1], P3[i], P3[i + 1]
        din = [(b[k] - a[k]) / math.dist(a, b) for k in range(3)]
        dout = [(c[k] - b[k]) / math.dist(b, c) for k in range(3)]
        cosang = max(-1.0, min(1.0, sum(din[k] * dout[k] for k in range(3))))
        th = math.acos(cosang)
        t = r * math.tan(th / 2)
        p = tuple(b[k] - din[k] * t for k in range(3))
        q = tuple(b[k] + dout[k] * t for k in range(3))
        bis = [dout[k] - din[k] for k in range(3)]
        n = math.sqrt(sum(v * v for v in bis))
        bis = [v / n for v in bis]
        dc = r / math.cos(th / 2)
        centre = [b[k] + bis[k] * dc for k in range(3)]
        mid = tuple(centre[k] - bis[k] * r for k in range(3))
        segs.append(("line", cur, p))
        segs.append(("arc", p, mid, q))
        cur = q
    segs.append(("line", cur, P3[-1]))
    return segs


def cable_points():
    """Points along the route (for checks)."""
    out = []
    for sg in cable_segments():
        out += list(sg[1:])
    return out


class Modules(S.Ship):
    """The ship without its spread, and the spread as modules (one root assembly each)."""

    TRUE_ROUND = ("owrim", "rbroller8", "chute", "owroller")

    def part(self, key, name, make, color=None, nurbs=False):
        """The rollers, the wheel's rim and the chute keep their true round faces (an Inventor revolve): the app's
        Draw cable route refuses a round part drawn as B-spline faces ("has no round face", study 0465)."""
        if key in self.TRUE_ROUND:
            nurbs = False
        return super().part(key, name, make, color, nurbs)

    # --- the ship alone
    def ship(self):
        g = self.g
        root = self.asm(S.ROOT)
        if self.simple:
            self.add(root, self.shrinkwrap())
        else:
            for m in (self.hull, self.accommodation, self.engine_room, self.outfitting):
                self.add(root, m())
        self.add(root, self.crane_on_deck(), g.T(72000, -8800, D) @ g.Rot((0, 0, 1), 180))
        self.add(root, self.davits())
        return root

    # --- a module's skid: grillage, padeyes + shackles, sea-fastening clamps with bolts
    def skid(self, a, L, W, x0=0.0, y0=0.0):
        g = self.g
        sk = self.asm(f"SKID {L / 1000:.0f}x{W / 1000:.0f}")
        main = self.part(("skidmain", L), f"SKID BEAM HEB 400 L{L:.0f}", lambda: g.box(0, -150, 0, L, 300, 400), S.BLUE)
        cross = self.part(("skidcross", W), f"SKID CROSS BEAM HEB 300 L{W - 600:.0f}",
                          lambda: g.box(-150, 0, 50, 300, W - 600, 300), S.BLUE)
        for y in (150, W - 150):
            self.add(sk, main, g.T(0, y, 0))
        for k in range(int(L // 2000) + 1):
            self.add(sk, cross, g.T(min(k * 2000 + 150, L - 150), 300, 0))
        pad = self.part("padeye", "PADEYE PE-50t", lambda: g.cut(g.fuse(g.box(-200, -30, 0, 400, 60, 350),
                                                                       g.cyl(200, 60, (0, -30, 350), (0, 1, 0))),
                                                                g.cyl(70, 70, (0, -35, 350), (0, 1, 0))), S.ORANGE)
        shackle = self.part("shackle", "SHACKLE BOW G-2140 55t", lambda: g.fuse(
            g.torus_piece((0, 0, 0), (1, 0, 0), (0, 180, 0), math.pi, 40), g.rod((0, -200, 0), (0, 200, 0), 45)), S.RED)
        for x in (300, L - 300):
            for y in (0, W):
                self.add(sk, pad, g.T(x, y, 400))
                self.add(sk, shackle, g.T(x, y, 750) @ g.Rot((0, 0, 1), 90))
        clamp = self.part("seafast", "SEA-FASTENING CLAMP SF-1", lambda: g.box(-150, -150, 0, 300, 300, 40), S.GREY)
        for x in (500, L / 2, L - 500):
            for y in (150, W - 150):
                Mc = g.T(x, y, 0) @ g.T(0, 0, -40)
                self.add(sk, clamp, Mc)
                for bx in (-100, 100):
                    self.bolt_set(sk, Mc @ g.T(bx, 0, 40.1), 24, 60, 1)
        self.add(a, sk, g.T(x0, y0, 0))
        return sk

    def container(self, a, name, L=6058.0, W=2438.0, H=2591.0):
        g = self.g
        c = self.part(("cont", name), f"CONTAINER SHELL {name}", lambda: g.cut(
            g.box(0, 0, 0, L, W, H), g.box(80, 80, 80, L - 160, W - 160, H - 160), g.box(L - 100, 400, 200, 200, 900, 2000)),
            (0.85, 0.85, 0.82))
        self.add(a, c)
        cast = self.part("castings", "CORNER CASTING ISO 1161", lambda: g.box(0, 0, 0, 178, 162, 118), S.DARK)
        for x in (0, L - 178):
            for y in (0, W - 162):
                for z in (0, H - 118):
                    self.add(a, cast, g.T(x, y, z))

    # --- the modules (each one root assembly, drawn at its full-set-up place)
    def module(self, mid):
        g = self.g
        root = self.asm(f"CLV SPREAD {mid} {NAMES[mid]}")
        x, y, turn = FULL.get(mid) or REPAIR[mid]
        M = g.T(x, y, D) @ g.Rot((0, 0, 1), turn)
        body = self.asm(NAMES[mid] + " MODULE")
        if mid == "M01":
            self.add(body, self.carousel(), g.T(0, 0, 400))
            self.skid(body, 20000, 20000, -10000, -10000)
        elif mid == "M02":
            self.tower(body)
            self.skid(body, 6000, 6000, -3000, -3000)
        elif mid in ("M03", "M04"):
            self.add(body, self.tensioner(int(mid[-1]) - 3), g.T(-3000, 0, 400))
            self.skid(body, 8000, 4000, -3500, -2000)
        elif mid in ("M05", "M06"):
            rb = self.route_box()
            xs = (-2000, 0, 2000) if mid == "M05" else (-1000, 1000)
            for x in xs:
                self.add(body, rb, g.T(x, 0, 625))                   # roller tops at the tensioner pads' height
            L = 6000 if mid == "M05" else 4000
            self.skid(body, L, 3000, -L / 2, -1500)
        elif mid == "M07":
            self.add(body, self.wheel(), g.T(0, 0, 7400))
            self.skid(body, 4000, 3000, -2000, -1500)
        elif mid == "M08":
            self.add(body, self.aframe(), g.T(0, 0, 400))
            self.skid(body, 3000, 17000, -1500, -8500)
        elif mid == "M09":
            self.container(body, "HPU", 12192, 2438)
            pump = self.pump(0)
            for k in range(4):
                self.add(body, pump, g.T(800 + k * 2700, 600, 120))
            self.add(body, self.part("hputank", "OIL TANK OT-4000L", lambda: g.box(0, 0, 0, 2000, 1400, 1600), S.BLUE),
                     g.T(9800, 500, 120))
            self.skid(body, 12192, 2438)
        elif mid == "M10":
            self.container(body, "CABIN")
            cons = self.part("console", "BRIDGE CONSOLE BC-1800", lambda: g.box(0, 0, 0, 900, 1800, 1000), S.DARK)
            for k in range(2):
                self.add(body, cons, g.T(600 + k * 2000, 300, 100))
            self.skid(body, 6058, 2438)
        elif mid == "M11":
            self.container(body, "JOINTING", 12192, 2438)
            self.add(body, self.part("jbench", "JOINTING BENCH JB-6", lambda: g.box(0, 0, 0, 6000, 1000, 900), S.GREY),
                     g.T(3000, 700, 100))
            cradle = self.part("cradle", "CABLE CRADLE CC-500", lambda: g.cut(g.box(-300, -400, 0, 600, 800, 600),
                                                                            g.cyl(300, 700, (-350, 0, 650), (1, 0, 0))), S.ORANGE)
            for k in range(5):
                self.add(body, cradle, g.T(1500 + k * 2200, 1700, 100))
            self.skid(body, 12192, 2438)
        self.add(root, body, M)
        return root

    def route_box(self):
        key = "routebox"
        if key in self.parts:
            return self.parts[key]
        g = self.g
        rb = self.asm("ROLLER BOX RB-800")
        self.add(rb, self.part("rbframe8", "ROLLER BOX FRAME RF-800", lambda: g.cut(g.box(-400, -600, 0, 800, 1200, 900),
                                                                                  g.box(-410, -500, 200, 820, 1000, 800)), S.BLUE))
        self.add(rb, self.part("rbroller8", "ROLLER RL-300x1000", lambda: g.revolve(
            [(0, -500), (150, -500), (180, -400), (180, 400), (150, 500), (0, 500)], (0, 0, 600), (0, 1, 0)), S.DARK, nurbs=True))
        for x in (-300, 300):
            for y in (-500, 500):
                self.bolt_set(rb, g.T(x, y, 0.1), 16, 40, 1)
        self.parts[key] = rb
        return rb

    def tower(self, body):
        """A loading tower: four legs and a chute (a quarter of a trough round a 6 m radius) at its top."""
        g = self.g
        leg = self.part("twleg", "TOWER LEG CHS 406x16 L7600", lambda: g.tube(203, 187, 7600), S.BLUE)
        for x in (-2500, 2500):
            for y in (-2500, 2500):
                self.add(body, leg, g.T(x, y, 400))
        brace = self.part("twbrace", "TOWER BRACE CHS 168 L5000", lambda: g.tube(84, 76, 5000, (0, 0, 0), (1, 0, 0)), S.BLUE)
        for z in (2400, 4800, 7200):
            for y in (-2500, 2500):
                self.add(body, brace, g.T(-2500, y, z))
        zc = 8000.0 - CHUTE_R                          # the chute's centre: its top at 8 m above the deck
        prof = [(CHUTE_R + 0, -700), (CHUTE_R + 60, -700), (CHUTE_R + 60, 700), (CHUTE_R + 0, 700),
                (CHUTE_R + 0, 600), (CHUTE_R - 500, 600), (CHUTE_R - 500, 640), (CHUTE_R - 30, 640), (CHUTE_R - 30, -640),
                (CHUTE_R - 500, -640), (CHUTE_R - 500, -600), (CHUTE_R + 0, -600)]

        def chute():
            from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
            from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt
            w = g._wire2d([(r * 1.0, yy) for r, yy in prof], plane=lambda u, v: gp_Pnt(u, v, 0.0))
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
            f = BRepBuilderAPI_MakeFace(w).Face()
            return BRepPrimAPI_MakeRevol(f, gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), math.radians(100)).Shape()
        ch = self.part("chute", f"CABLE CHUTE R{CHUTE_R:.0f}", chute, S.ORANGE)
        self.add(body, ch, g.T(0, 0, zc + 400) @ g.Rot((0, 1, 0), -140))

    # --- the product cable (one B-spline sweep)
    def cable500(self):
        """The product cable as a CAD cable is drawn: a round bar swept along straight lines and true arcs."""
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
        from OCP.GC import GC_MakeArcOfCircle
        from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt
        w = BRepBuilderAPI_MakeWire()
        segs = cable_segments()
        for sg in segs:
            if sg[0] == "line":
                if math.dist(sg[1], sg[2]) > 1e-3:
                    w.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*sg[1]), gp_Pnt(*sg[2])).Edge())
            else:
                w.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(gp_Pnt(*sg[1]), gp_Pnt(*sg[2]), gp_Pnt(*sg[3])).Value()).Edge())
        p0, p1 = segs[0][1], segs[0][2]
        d = [p1[k] - p0[k] for k in range(3)]
        prof = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*p0), gp_Dir(*d)), CABLE_R)).Edge()).Wire()
        ps = BRepOffsetAPI_MakePipeShell(w.Wire())
        ps.SetMode(False)
        ps.Add(prof)
        ps.Build()
        ps.MakeSolid()
        return ps.Shape()


def write(m, root, path):
    g = m.g
    t0 = time.time()
    joints = g.resolve_joints(root)
    g.write_step(root, path)
    with open(os.path.splitext(path)[0] + ".joints.json", "w", encoding="utf-8") as fh:
        json.dump({"root": root.name, "units": "mm", "joints": joints}, fh, indent=1)
    nodes = [n for n, *_ in g.walk(root) if isinstance(n, g.Part)]
    return {"file": os.path.basename(path), "parts": len(nodes), "unique": len({id(n) for n in nodes}),
            "fasteners": sum(1 for n in nodes if n.name.startswith(S.FASTENER)),
            "mb": round(os.path.getsize(path) / 1e6, 2), "seconds": round(time.time() - t0, 1), "joints": len(joints)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--ship", default="50k", choices=sorted(S.SIZES))
    ap.add_argument("--only", default="", help="comma-separated: ship, M01 … M11, M03B, cable")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    only = set(x for x in a.only.split(",") if x)
    info = {"ship_size": a.ship, "files": {}, "full": FULL, "repair": REPAIR, "names": NAMES}
    old = os.path.join(a.out, "modules.json")
    if only and os.path.isfile(old):                   # a partial run keeps the other files' numbers
        with open(old, encoding="utf-8") as fh:
            info["files"] = json.load(fh).get("files", {})
    if not only or "ship" in only:
        m = Modules(a.ship)
        info["files"]["ship"] = write(m, m.ship(), os.path.join(a.out, "ship.step"))
    for mid in NAMES:
        if only and mid not in only:
            continue
        m = Modules(a.ship)
        info["files"][mid] = write(m, m.module(mid), os.path.join(a.out, f"{mid} {NAMES[mid]}.step"))
    if not only or "M03B" in only:
        m = Modules(a.ship, revision="B")
        info["files"]["M03B"] = write(m, m.module("M03"), os.path.join(a.out, f"M03 {NAMES['M03']} rev B.step"))
    global CABLE_R
    for key, r in (("cable", 250.0), ("cable300", 150.0)):        # the same route as Ø 500 and Ø 300 mm
        if only and key not in only:
            continue
        CABLE_R = r
        m = Modules(a.ship)
        root = m.asm(f"PRODUCT CABLE {2 * r:.0f}")
        m.add(root, m.part(key, f"PRODUCT CABLE 220 kV OD{2 * r:.0f}", m.cable500, S.BLACK))
        info["files"][key] = write(m, root, os.path.join(a.out, f"cable_{2 * r:.0f}.step"))
    CABLE_R = 250.0
    with open(os.path.join(a.out, "modules.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)
    print(json.dumps(info["files"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
