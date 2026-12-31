"""Write the test cranes of a ship's deck as STEP assemblies (task 0858b; invented, plain, no maker's equipment).

    python tools/make_test_deck_cranes.py out.step [aframe | pedestal | ship]

  aframe    TEST A-FRAME: two legs on hinges at a ship's edge, two cylinders, a sheave at the top, a winch on deck
  pedestal  TEST PEDESTAL: a small knuckle-boom crane on a pedestal, no outriggers
  ship      TEST WORKBOAT: a small vessel with both drawn in her own model (the A-frame at the stern, the crane at starboard)

mm, Z up, deck at z = 0. A crane alone stands in its own origin and works towards +x. The numbers below are the ones a user
reads off a drawing: ``fresing_render/blender/deck_cranes.py`` sets the cranes up with them.
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

YELLOW, GREY, STEEL, DARK, BLUE, WHITE = ((0.85, 0.55, 0.05), (0.45, 0.47, 0.5), (0.65, 0.66, 0.68), (0.12, 0.12, 0.14),
                                          (0.05, 0.13, 0.32), (0.85, 0.85, 0.82))
Y = (0.0, 1.0, 0.0)


def bar_y(r, x, z, y0, y1):
    """A round bar along y."""
    return G.cyl(r, y1 - y0, (x, y0, z), Y)


def eye(x, z, r, bore, y0, y1):
    """An eye round a pin along y."""
    return G.tube(r, bore, y1 - y0, (x, y0, z), Y)


def box(x0, x1, y0, y1, z0, z1):
    return G.box(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0)


def cylinder(asm, name, a, b, y, r, barrel_end, rod_from, w):
    """A hydraulic cylinder from the pin a to the pin b (x, z) at y: BARREL and ROD, an eye at each end. ``barrel_end``: how
    far the barrel reaches from a; ``rod_from``: where the rod begins, from a. ``w``: the eyes' width."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    F = G.Frame((a[0], y, a[1]), (b[0] - a[0], 0.0, b[1] - a[1]), (0.0, 1.0, 0.0))      # local x along it, local z = y
    along = (1.0, 0.0, 0.0)
    bore = 0.72 * r
    barrel = G.fuse(G.tube(r, bore, barrel_end - 1.9 * r, (1.9 * r, 0.0, 0.0), along),
                    G.cyl(r, 0.8 * r, (1.1 * r, 0.0, 0.0), along), G.cyl(1.2 * r, w, (0.0, 0.0, -w / 2)))
    barrel = G.cut(barrel, G.cyl(0.5 * r, 2 * w, (0.0, 0.0, -w)))
    rod = G.fuse(G.cyl(0.55 * r, d - rod_from - 0.8 * r, (rod_from, 0.0, 0.0), along), G.cyl(1.1 * r, w, (d, 0.0, -w / 2)))
    rod = G.cut(rod, G.cyl(0.5 * r, 2 * w, (d, 0.0, -w)))
    asm.add(G.Part(f"{name} BARREL", barrel, GREY), F)
    asm.add(G.Part(f"{name} ROD", rod, STEEL), F)


def hook_block(name, x, z, sheave_r, drop):
    """A hook block hanging ``drop`` under the head sheave's axle (x, z): its own sheave, cheeks, a round hook."""
    a = G.Asm(name)
    zb = z - drop
    a.add(G.Part(f"{name} SHEAVE", G.sheave(sheave_r, 14.0, hub_r=0.35 * sheave_r, bore_r=0.15 * sheave_r), STEEL),
          G.Frame((x, 0.0, zb), (1.0, 0.0, 0.0), Y))
    cheek = G.fuse(*[box(x - 0.6 * sheave_r, x + 0.6 * sheave_r, s * 70.0 - 12.0, s * 70.0 + 12.0, zb - 1.6 * sheave_r,
                         zb + 0.6 * sheave_r) for s in (-1, 1)], box(x - 60.0, x + 60.0, -82.0, 82.0, zb - 1.9 * sheave_r,
                                                                    zb - 1.5 * sheave_r),
                   bar_y(0.14 * sheave_r, x, zb, -82.0, 82.0))
    a.add(G.Part(f"{name} CHEEKS", cheek, YELLOW))
    zc = zb - 1.9 * sheave_r - 210.0                        # the hook: a ring, open at its side, on a shank
    ring = G.cut(G.tube(150.0, 80.0, 70.0, (x, -35.0, zc), Y), box(x - 200.0, x - 40.0, -60.0, 60.0, zc + 10.0, zc + 90.0))
    a.add(G.Part(f"{name} HOOK", G.fuse(ring, G.cyl(38.0, 150.0, (x, 0.0, zc + 100.0))), DARK))
    return a


# ---- the A-frame ----
AF = {"hinge": (0.0, 600.0), "half": 2600.0, "sheave": (900.0, 8300.0), "sheave_r": 350.0, "drum": (-9000.0, 900.0),
      "cyl_foot": (-4200.0, 500.0), "cyl_top": (-350.0, 3600.0), "tilt": (-25.0, 45.0), "hoist": 45.0}


def a_frame():
    root = G.Asm("TEST A-FRAME")
    base = G.Asm("BASE.ASM")
    (hx, hz), half = AF["hinge"], AF["half"]
    fx, fz = AF["cyl_foot"]
    for s, side in ((-1, "PORT"), (1, "STBD")):             # (port and starboard at a stern, seen facing the bow at -x)
        y = s * half
        lugs = [G.fuse(box(hx - 300.0, hx + 300.0, y + k * 330.0 - 40.0, y + k * 330.0 + 40.0, 0.0, hz),
                       bar_y(300.0, hx, hz, y + k * 330.0 - 40.0, y + k * 330.0 + 40.0)) for k in (-1, 1)]
        base.add(G.Part(f"HINGE FOOT {side}", G.cut(G.fuse(box(hx - 600.0, hx + 350.0, y - 420.0, y + 420.0, 0.0, 60.0), *lugs),
                                                    bar_y(101.0, hx, hz, y - 500.0, y + 500.0)), GREY))
        lugs = [G.fuse(box(fx - 160.0, fx + 160.0, y + k * 190.0 - 25.0, y + k * 190.0 + 25.0, 0.0, fz),
                       bar_y(160.0, fx, fz, y + k * 190.0 - 25.0, y + k * 190.0 + 25.0)) for k in (-1, 1)]
        base.add(G.Part(f"CYLINDER FOOT {side}", G.cut(G.fuse(box(fx - 350.0, fx + 350.0, y - 260.0, y + 260.0, 0.0, 40.0),
                                                              *lugs), bar_y(75.0, fx, fz, y - 300.0, y + 300.0)), GREY))
    dx, dz = AF["drum"]
    base.add(G.Part("WINCH DRUM", G.fuse(bar_y(350.0, dx, dz, -600.0, 600.0), bar_y(620.0, dx, dz, -640.0, -600.0),
                                         bar_y(620.0, dx, dz, 600.0, 640.0), bar_y(80.0, dx, dz, -800.0, 800.0)), STEEL))
    base.add(G.Part("WINCH FRAME", G.cut(G.fuse(box(dx - 700.0, dx + 700.0, -900.0, 900.0, 0.0, 120.0),
                                                *[box(dx - 200.0, dx + 200.0, s * 760.0 - 60.0, s * 760.0 + 60.0, 0.0, dz + 200.0)
                                                  for s in (-1, 1)]), bar_y(82.0, dx, dz, -1000.0, 1000.0)), GREY))
    root.add(base)
    fr = G.Asm("FRAME.ASM")
    tx, tz = AF["cyl_top"]
    top = 9300.0
    for s, side in ((-1, "PORT"), (1, "STBD")):
        y = s * half
        leg = G.fuse(box(hx - 220.0, hx + 220.0, y - 250.0, y + 250.0, hz + 200.0, top + 250.0),
                     bar_y(280.0, hx, hz, y - 280.0, y + 280.0), box(hx - 140.0, hx + 140.0, y - 250.0, y + 250.0, hz, hz + 300.0),
                     *[G.fuse(box(tx, hx, y + k * 190.0 - 25.0, y + k * 190.0 + 25.0, tz - 160.0, tz + 160.0),
                              bar_y(160.0, tx, tz, y + k * 190.0 - 25.0, y + k * 190.0 + 25.0)) for k in (-1, 1)])
        fr.add(G.Part(f"LEG {side}", G.cut(leg, bar_y(100.0, hx, hz, y - 300.0, y + 300.0),
                                           bar_y(75.0, tx, tz, y - 300.0, y + 300.0)), YELLOW))
        fr.add(G.Part(f"HINGE PIN {side}", bar_y(99.0, hx, hz, y - 400.0, y + 400.0), STEEL))
    fr.add(G.Part("CROSS BEAM", box(hx - 260.0, hx + 260.0, -half + 250.0, half - 250.0, top - 350.0, top + 250.0), YELLOW))
    sx, sz = AF["sheave"]
    plates = []
    for s in (-1, 1):
        profile = [(-200.0, top - 340.0), (sx - 260.0, sz - 180.0), (sx + 200.0, sz - 180.0), (sx + 200.0, sz + 180.0),
                   (250.0, top + 100.0), (-200.0, top + 100.0)]
        F = G.Frame((0.0, s * 160.0 + 20.0, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0))        # local y = up
        plates.append(G.xform(G.polygon_prism([(x, z) for x, z in profile], 40.0), F))
    fr.add(G.Part("SHEAVE HANGER", G.fuse(*plates, bar_y(60.0, sx, sz, -200.0, 200.0),
                                          box(-200.0, 200.0, -180.0, 180.0, top - 380.0, top - 340.0)), YELLOW))
    fr.add(G.Part("FRAME SHEAVE", G.sheave(AF["sheave_r"], 14.0, hub_r=120.0, bore_r=61.0), STEEL),
           G.Frame((sx, 0.0, sz), (1.0, 0.0, 0.0), Y))
    fr.add(hook_block("HOOK BLOCK A", sx, sz, 230.0, 1300.0))
    root.add(fr)
    cy = G.Asm("CYLINDERS.ASM")
    for s, side in ((-1, "PORT"), (1, "STBD")):
        cylinder(cy, f"TILT CYLINDER {side}", AF["cyl_foot"], AF["cyl_top"], s * half, 140.0, 3560.0, 1540.0, 280.0)
    root.add(cy)
    return root


# ---- the knuckle-boom crane on a pedestal ----
PD = {"drum": (-700.0, 3150.0), "luff": (-300.0, 4000.0), "knuckle": (5800.0, 4000.0), "tip": (10700.0, 3950.0), "sheave_r": 180.0,
      "luff_foot": (600.0, 2700.0), "luff_top": (2300.0, 3700.0), "kn_foot": (2300.0, 4650.0), "kn_top": (5750.0, 4750.0),
      "luff_lim": (0.0, 60.0), "knuckle_lim": (-75.0, 0.0), "stroke": 2500.0, "hoist": 40.0}


def lug(x, z, half, plate, r, bore, to):
    """Two plates round a pin along y, down (or up) to z = ``to``."""
    lo, hi = min(z, to), max(z, to)
    return [G.cut(G.fuse(box(x - r, x + r, s * half - plate / 2, s * half + plate / 2, lo, hi),
                         bar_y(r, x, z, s * half - plate / 2, s * half + plate / 2)),
                  bar_y(bore, x, z, s * half - plate, s * half + plate)) for s in (-1, 1)]


def pedestal():
    root = G.Asm("TEST PEDESTAL")
    root.add(G.Part("PEDESTAL", G.fuse(G.tube(420.0, 380.0, 2480.0), G.tube(650.0, 380.0, 40.0),
                                       G.tube(520.0, 380.0, 60.0, (0.0, 0.0, 2420.0))), GREY))
    up = G.Asm("CRANE.ASM")
    lx, lz = PD["luff"]
    fx, fz = PD["luff_foot"]
    col = G.fuse(G.cyl(520.0, 60.0, (0.0, 0.0, 2480.0)), G.cyl(350.0, 900.0, (0.0, 0.0, 2540.0)),
                 *[box(-550.0, 200.0, s * 235.0 - 25.0, s * 235.0 + 25.0, 3300.0, 4250.0) for s in (-1, 1)],
                 *[box(200.0, fx + 90.0, s * 120.0 - 15.0, s * 120.0 + 15.0, fz - 100.0, fz + 100.0) for s in (-1, 1)])
    up.add(G.Part("COLUMN", G.cut(col, bar_y(61.0, lx, lz, -400.0, 400.0), bar_y(41.0, fx, fz, -300.0, 300.0)), YELLOW))
    wx, wz = PD["drum"]
    up.add(G.Part("HOIST DRUM", G.fuse(bar_y(110.0, wx, wz, -160.0, 160.0), bar_y(230.0, wx, wz, -180.0, -160.0),
                                       bar_y(230.0, wx, wz, 160.0, 180.0), bar_y(40.0, wx, wz, -230.0, 230.0)), STEEL))
    up.add(G.Part("WINCH BRACKET", G.cut(G.fuse(
        *[box(wx - 100.0, -300.0, s * 215.0 - 15.0, s * 215.0 + 15.0, wz - 330.0, wz + 80.0) for s in (-1, 1)],
        box(wx - 100.0, -300.0, -230.0, 230.0, wz - 330.0, wz - 290.0)), bar_y(41.0, wx, wz, -300.0, 300.0),
        G.cyl(351.0, 900.0, (0.0, 0.0, 2541.0))), DARK))
    kx, kz = PD["knuckle"]
    mb = G.Asm("MAIN BOOM.ASM")
    tx, tz = PD["luff_top"]
    bx, bz = PD["kn_foot"]
    main = G.fuse(box(lx, kx - 330.0, -150.0, 150.0, lz - 200.0, lz + 200.0), bar_y(200.0, lx, lz, -200.0, 200.0),
                  *[G.fuse(box(kx - 400.0, kx, s * 185.0 - 15.0, s * 185.0 + 15.0, kz - 170.0, kz + 170.0),
                           bar_y(170.0, kx, kz, s * 185.0 - 15.0, s * 185.0 + 15.0),
                           box(kx - 400.0, kx - 330.0, min(s * 100.0, s * 200.0), max(s * 100.0, s * 200.0), kz - 170.0,
                               kz + 170.0)) for s in (-1, 1)],
                  *lug(tx, tz, 110.0, 30.0, 90.0, 41.0, lz - 150.0), *lug(bx, bz, 110.0, 30.0, 90.0, 41.0, lz + 150.0))
    mb.add(G.Part("MAIN BOOM", G.cut(main, bar_y(60.0, lx, lz, -300.0, 300.0), bar_y(51.0, kx, kz, -300.0, 300.0)), YELLOW))
    mb.add(G.Part("BOOM PIN", bar_y(59.0, lx, lz, -280.0, 280.0), STEEL))
    ob = G.Asm("OUTER BOOM.ASM")
    ux, uz = PD["kn_top"]
    outer = G.fuse(G.cut(box(kx, kx + 4200.0, -150.0, 150.0, kz - 180.0, kz + 180.0),
                         box(kx + 200.0, kx + 4300.0, -125.0, 125.0, kz - 155.0, kz + 155.0)), bar_y(180.0, kx, kz, -160.0, 160.0),
                   *[G.fuse(G.beam((kx, s * 110.0, kz), (ux, s * 110.0, uz), 180.0, 30.0, up=Y),
                            bar_y(90.0, ux, uz, s * 110.0 - 15.0, s * 110.0 + 15.0)) for s in (-1, 1)])
    ob.add(G.Part("OUTER BOOM", G.cut(outer, bar_y(50.0, kx, kz, -300.0, 300.0), bar_y(41.0, ux, uz, -300.0, 300.0)), YELLOW))
    ob.add(G.Part("KNUCKLE PIN", bar_y(49.0, kx, kz, -230.0, 230.0), STEEL))
    ex = G.Asm("EXTENSION.ASM")
    sx, sz = PD["tip"]
    ex.add(G.Part("EXTENSION", G.cut(G.fuse(box(kx + 1200.0, kx + 4600.0, -120.0, 120.0, kz - 150.0, kz + 150.0),
                                            *[G.fuse(box(kx + 4500.0, sx, s * 85.0 - 15.0, s * 85.0 + 15.0, sz - 100.0, kz + 150.0),
                                                     bar_y(100.0, sx, sz, s * 85.0 - 15.0, s * 85.0 + 15.0)) for s in (-1, 1)]),
                                     box(kx + 1100.0, kx + 4500.0, -100.0, 100.0, kz - 130.0, kz + 130.0),
                                     bar_y(31.0, sx, sz, -200.0, 200.0)), GREY))
    ex.add(G.Part("TIP SHEAVE", G.sheave(PD["sheave_r"], 14.0, hub_r=60.0, bore_r=31.0), STEEL),
           G.Frame((sx, 0.0, sz), (1.0, 0.0, 0.0), Y))
    ex.add(G.Part("TIP PIN", bar_y(30.0, sx, sz, -120.0, 120.0), STEEL))
    ex.add(hook_block("HOOK BLOCK B", sx, sz, 150.0, 800.0))
    ob.add(ex)
    mb.add(ob)
    up.add(mb)
    cy = G.Asm("CYLINDERS.ASM B")
    cylinder(cy, "LUFF CYLINDER", PD["luff_foot"], PD["luff_top"], 0.0, 80.0, 1870.0, 268.0, 180.0)
    d = math.hypot(ux - bx, uz - bz)
    cylinder(cy, "KNUCKLE CYLINDER", PD["kn_foot"], PD["kn_top"], 0.0, 80.0, d - 250.0, d - 1200.0, 180.0)
    up.add(cy)
    root.add(up)
    return root


# ---- a small vessel with both ----
SH = {"length": 40000.0, "beam": 10000.0, "depth": 4000.0, "aframe": 19000.0, "pedestal": (6500.0, 3600.0)}


def ship():
    """Bow at -x, stern at +x, deck z = 0, starboard +y. The A-frame leans over the stern, the crane stands at starboard."""
    root = G.Asm("TEST WORKBOAT")
    L, B, d = SH["length"] / 2, SH["beam"] / 2, SH["depth"]
    hull = G.Asm("HULL.ASM")
    plan = [(-L, -300.0), (-L + 3000.0, -2900.0), (-L + 8000.0, -B), (L, -B), (L, B), (-L + 8000.0, B), (-L + 3000.0, 2900.0),
            (-L, 300.0)]
    hull.add(G.Part("HULL", G.polygon_prism(plan, d, G.T(0.0, 0.0, -d)), BLUE))
    hull.add(G.Part("RUDDER", box(L - 1300.0, L - 200.0, -60.0, 60.0, -d - 1500.0, -d + 0.0), GREY))
    root.add(hull)
    house = G.Asm("HOUSE.ASM")
    house.add(G.Part("DECK HOUSE", box(-15000.0, -5000.0, -3800.0, 3800.0, 0.0, 5600.0), WHITE))
    house.add(G.Part("BRIDGE", box(-14000.0, -8000.0, -3400.0, 3400.0, 5600.0, 8400.0), WHITE))
    root.add(house)
    root.add(G.Part("MAST", G.cone(250.0, 120.0, 7000.0, (-11000.0, 0.0, 8400.0)), GREY))
    root.add(a_frame(), G.T(SH["aframe"], 0.0, 0.0))
    px, py = SH["pedestal"]
    root.add(pedestal(), G.Frame((px, py, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))              # its boom over the side
    return root


KINDS = {"aframe": a_frame, "pedestal": pedestal, "ship": ship}


def write(kind: str, path: str) -> None:
    G.write_step(KINDS[kind](), path)


if __name__ == "__main__":
    write(sys.argv[2] if len(sys.argv) > 2 else "aframe", sys.argv[1])
