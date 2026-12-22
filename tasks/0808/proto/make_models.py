"""Study 0808: two invented models, one solid per part, mm (nothing of a real machine).

    python make_models.py <folder>   -> swashplate.step, gangway_ship.step, landing.step, joints.step, geo.json

geo.json holds the true pivot points (mm), so the ends found from the round faces can be checked against them."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.demo_model import geom as g  # noqa: E402

STEEL, DARK, GREEN, ORANGE, BLUE, WHITE, YELLOW = ((.62, .65, .68), (.16, .18, .2), (.28, .61, .16), (.85, .36, .08),
                                                   (.12, .3, .55), (.86, .87, .87), (.9, .68, .08))


def polar(r, deg, z):
    a = math.radians(deg)
    return np.array([r * math.cos(a), r * math.sin(a), z])


def unit(v):
    return np.asarray(v, float) / np.linalg.norm(v)


def ball_rod(a, b, r_ball, r_rod, name, col, bore=None):
    """A link with a ball at both ends."""
    return g.Part(name, g.fuse(g.rod(a, b, r_rod), g.sphere(r_ball, a), g.sphere(r_ball, b)), col)


def eye(p, r_ball, r_out, axis, w):
    """A round housing with the ball's socket cut in it (axis = the housing's own direction)."""
    d = unit(axis)
    return g.cyl(r_out, w, np.asarray(p) - d * w / 2, d), g.sphere(r_ball, p)


def cylinder(a, b, r, name, stroke, col=STEEL, rb=None, open_len=None):
    """A cylinder with ball ends: barrel (ball at a) and rod (ball at b), each one solid."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L, d = float(np.linalg.norm(b - a)), unit(b - a)
    rb = rb or r * 0.75
    bl = min(L - stroke[1] - 2.0 * rb - 0.05 * L, L * 0.62) if open_len is None else open_len
    barrel = g.fuse(g.sphere(rb, a), g.rod(a, a + d * rb * 1.6, rb * 0.6), g.cyl(r, bl, a + d * rb * 1.4, d))
    barrel = g.cut(barrel, g.cyl(r * 0.62, bl, a + d * (rb * 1.4 + 0.12 * bl), d))
    rod = g.fuse(g.rod(a + d * (rb * 1.4 + 0.6 * bl), b, r * 0.55), g.sphere(rb, b))
    asm = g.Asm(name)
    asm.add(g.Part(name + ".BARREL", barrel, col))
    asm.add(g.Part(name + ".ROD", rod, WHITE))
    return asm


def swashplate():
    geo = {"centre": [0, 0, 400], "hub_z": 900}
    root = g.Asm("SWASHPLATE")
    base = g.Asm("HOUSING.ASM")
    body = g.fuse(g.cyl(400, 40), g.cyl(150, 170), g.cyl(54, 500))
    act_a = [polar(250, 120 * k + 20, 75) for k in range(3)]
    act_b = [polar(232, 120 * k + 20, 400) for k in range(3)]
    for p in act_a:
        body = g.fuse(body, g.cyl(26, 45, (p[0], p[1], 38)))
    body = g.fuse(body, g.box(-380, -14, 38, 50, 28, 480), g.box(-380, -14, 38, 260, 28, 40))
    body = g.cut(body, g.cyl(42, 520, (0, 0, -5)), *[g.sphere(18, p) for p in act_a],
                 g.box(-385, -8.02, 250, 60, 16.04, 262))          # the slot of the pin that stops the ring turning
    base.add(g.Part("HOUSING", body, DARK))
    root.add(base)
    ball = g.Asm("SWASH.BALL.ASM")
    ball.add(g.Part("SWASH.BALL", g.cut(g.common(g.sphere(92, (0, 0, 400)), g.cyl(200, 120, (0, 0, 340))),
                                        g.cyl(55, 400, (0, 0, 200))), WHITE))
    root.add(ball)
    fixed = g.Asm("SWASH.FIXED.ASM")
    ring = g.cyl(170, 50, (0, 0, 375))
    for p in act_b:
        ring = g.fuse(ring, g.beam((p[0] * .6, p[1] * .6, 385), (p[0], p[1], 385), 36, 20), g.cyl(24, 40, (p[0], p[1], 372)))
    pin = np.array([-352.0, 0, 400])
    ring = g.fuse(ring, g.rod((-150, 0, 400), pin, 7), g.sphere(8, pin))
    ring = g.cut(ring, g.sphere(92, (0, 0, 400)), *[g.sphere(16, p) for p in act_b])
    fixed.add(g.Part("SWASH.FIXED RING", ring, BLUE))
    root.add(fixed)
    turn = g.Asm("SWASH.TURNING.ASM")
    zr = 450.0
    az = [90 * k for k in range(4)]
    horn, lead = 150.0, 240.0
    link_a, link_b, feather = [], [], []
    for a in az:
        R = g.Rot((0, 0, 1), a)[:3, :3]
        link_a.append(R @ np.array([lead, horn, zr]))
        link_b.append(R @ np.array([lead, horn, 900.0]))
        feather.append(R @ np.array([1.0, 0, 0]))
    sc_az = 45.0
    sc_ring, sc_elbow, sc_hub = polar(205, sc_az + 90, zr), polar(330, sc_az + 90, 640), polar(120, sc_az + 90, 800)
    tr = g.cyl(195, 30, (0, 0, zr - 15))
    for p in link_a:
        tr = g.fuse(tr, g.beam((p[0] * .5, p[1] * .5, zr), (p[0], p[1], zr), 34, 22), g.cyl(24, 32, (p[0], p[1], zr - 18)))
    tr = g.fuse(tr, g.cyl(24, 32, (sc_ring[0], sc_ring[1], zr - 18)))
    tr = g.cut(tr, g.cyl(130, 60, (0, 0, zr - 30)), *[g.sphere(14, p) for p in link_a], g.sphere(15, sc_ring),
               *[g.cyl(11.5, 40, p) for p in link_a], g.cyl(14, 40, sc_ring))        # room for the rod where it leaves its ball
    turn.add(g.Part("SWASH.TURNING RING", tr, ORANGE))
    root.add(turn)
    rotor = g.Asm("ROTOR.ASM")
    hub = g.fuse(g.cyl(38, 1000, (0, 0, 20)), g.cyl(110, 80, (0, 0, 860)))
    for f in feather:
        hub = g.fuse(hub, g.rod((0, 0, 900), f * 330 + [0, 0, 900], 26))
    t = polar(1, sc_az + 180, 0)                                                # the scissor's hinge direction
    hub = g.fuse(hub, g.beam((sc_hub[0] * .3, sc_hub[1] * .3, 870), (sc_hub[0], sc_hub[1], 800), 40, 40))
    hub = g.cut(hub, g.cyl(9, 200, sc_hub - t * 100, t))
    rotor.add(g.Part("ROTOR.HUB", hub, STEEL))
    root.add(rotor)
    for k, a in enumerate(az):
        M = g.Rot((0, 0, 1), a)
        grip = g.fuse(g.cyl(42, 190, (150, 0, 900), (1, 0, 0)), g.beam((lead, 30, 900), (lead, horn, 900), 26, 26),
                      g.cyl(24, 26, (lead, horn, 893)),
                      g.loft([[(330, -45, 885), (330, 45, 890), (330, 45, 910), (330, -45, 905)],
                              [(480, -90, 888), (480, 110, 893), (480, 110, 901), (480, -90, 912)],
                              [(1500, -90, 888), (1500, 110, 893), (1500, 110, 901), (1500, -90, 912)]]))
        grip = g.cut(grip, g.cyl(26.05, 182, (149, 0, 900), (1, 0, 0)), g.sphere(14, (lead, horn, 900)),
                     g.cyl(13, 40, (lead, horn, 860)), g.box(lead - 16, horn - 16, 870, 32, 32, 23))
        s = g.Asm(f"BLADE.{k + 1}.ASM")
        s.add(g.Part(f"BLADE.{k + 1}", g.xform(grip, M), GREEN if k == 0 else WHITE))
        root.add(s)
        s = g.Asm(f"PITCH LINK.{k + 1}.ASM")
        s.add(ball_rod(link_a[k], link_b[k], 14, 7, f"PITCH LINK.{k + 1}", YELLOW))
        root.add(s)
    for k in range(3):
        root.add(cylinder(act_a[k], act_b[k], 22, f"ACTUATOR.{k + 1}", (70, 70), rb=16))
    up, lo = g.Asm("SCISSOR.UPPER.ASM"), g.Asm("SCISSOR.LOWER.ASM")
    ub = g.fuse(g.beam(sc_hub, sc_elbow, 26, 16, up=t), g.cyl(16, 50, sc_hub - t * 25, t), g.cyl(16, 50, sc_elbow - t * 25, t))
    ub = g.cut(ub, g.cyl(9, 60, sc_hub - t * 30, t), g.cyl(9, 60, sc_elbow - t * 30, t))
    up.add(g.Part("SCISSOR.UPPER", ub, STEEL))
    e2 = sc_elbow
    lb = g.fuse(g.beam(e2, sc_ring, 20, 12, up=t), g.cyl(9, 70, e2 - t * 35, t), g.sphere(15, sc_ring))
    lo.add(g.Part("SCISSOR.LOWER", lb, STEEL))
    root.add(up)
    root.add(lo)
    lst = lambda v: [[float(c) for c in p] for p in v]                          # noqa: E731
    geo.update(act_a=lst(act_a), act_b=lst(act_b), link_a=lst(link_a), link_b=lst(link_b), feather=lst(feather),
               sc_ring=lst([sc_ring])[0], sc_elbow=lst([sc_elbow])[0], sc_hub=lst([sc_hub])[0], sc_axis=lst([t])[0],
               pin=lst([pin])[0], horn=horn, lead=lead)
    return root, geo


def gangway():
    """A work boat with a gangway on six cylinders, and the landing it reaches (its own file)."""
    ship = g.Asm("WORK BOAT")
    hull = g.Asm("BOAT.ASM")
    prof = [(20000, -4500), (20000, 4500), (-14000, 4500), (-18500, 2200), (-20500, 0), (-18500, -2200), (-14000, -4500)]
    h = g.polygon_prism(prof, 3600, g.T(0, 0, -2000))
    hull.add(g.Part("HULL", h, (.45, .08, .07)))
    hull.add(g.Part("DECKHOUSE", g.fuse(g.box(-13500, -3400, 1600, 7000, 6800, 2600), g.box(-12500, -2900, 4200, 4500, 5800, 2300)), WHITE))
    hull.add(g.Part("MAST", g.cyl(120, 4200, (-10500, 0, 6500)), DARK))
    cx, z0, H = 9000.0, 1600.0, 2700.0
    ra, rb = 2300.0, 1650.0
    A = [np.array([cx, 0, z0 + 420]) + polar(ra, a, 0) for a in (-13, 13, 107, 133, 227, 253)]
    B = [np.array([cx, 0, z0 + 420 + H]) + polar(rb, a, 0) for a in (-47, 47, 73, 167, 193, 287)]
    base = g.tube(ra + 420, ra - 420, 220, (cx, 0, z0))
    for p in A:
        base = g.fuse(base, g.cyl(230, 330, (p[0], p[1], z0 + 100)))
    base = g.cut(base, *[g.sphere(150, p) for p in A])
    hull.add(g.Part("GANGWAY.BASE", base, DARK))
    ship.add(hull)
    top = g.Asm("PLATFORM.ASM")
    zt = z0 + 420 + H
    pl = g.cyl(rb + 300, 160, (cx, 0, zt + 130))
    for p in B:
        pl = g.fuse(pl, g.cyl(220, 260, (p[0], p[1], zt - 60)))
    pl = g.cut(pl, *[g.sphere(140, p) for p in B])
    top.add(g.Part("PLATFORM", pl, GREEN))
    gw = g.Asm("GANGWAY.ASM")
    zf, y1 = zt + 290, 9200.0
    walk = g.box(cx - 600, 1200, zf, 1200, y1 - 1200, 90)
    rails = []
    for x in (cx - 590, cx + 530):
        for k in range(9):
            rails.append(g.box(x, 1250 + k * (y1 - 1360) / 8, zf + 60, 60, 60, 1090))
        rails += [g.box(x, 1250, zf + 1100, 60, y1 - 1300, 60), g.box(x, 1250, zf + 600, 60, y1 - 1300, 40)]
    gw.add(g.Part("GANGWAY", g.fuse(walk, g.box(cx - 600, 400, zf, 1200, 900, 90), *rails), YELLOW))
    top.add(gw)
    ship.add(top)
    for k in range(6):
        ship.add(cylinder(A[k], B[k], 130, f"LEG.{k + 1}", (900, 900), rb=140))
    land = g.Asm("LANDING")
    ls = g.Asm("LANDING.ASM")
    ls.add(g.Part("TOWER", g.fuse(g.cyl(1600, 12900, (cx, 12200, -8000)), g.cyl(2900, 250, (cx, 12200, zf - 170))), (.92, .72, .05)))
    land.add(ls)
    lst = lambda v: [[float(c) for c in p] for p in v]                          # noqa: E731
    return ship, land, {"A": lst(A), "B": lst(B), "centre": [cx, 0, zt], "tip": [cx, y1, zf]}


def tricks():
    """One small plate with five things to try in today's app: ball, screw, differential, cam, frame on two cylinders."""
    root = g.Asm("TRICKS")
    b = g.Asm("BENCH.ASM")
    b.add(g.Part("BENCH", g.box(-300, -400, -40, 3200, 900, 40), DARK))
    root.add(b)

    def one(name, shape, col=STEEL):
        a = g.Asm(name + ".ASM")
        a.add(g.Part(name, shape, col))
        root.add(a)
    one("STICK", g.fuse(g.sphere(30, (0, 0, 60)), g.rod((0, 0, 60), (0, 0, 300), 10)), GREEN)              # ball joint
    one("SCREW NUT", g.cut(g.cyl(40, 50, (300, 0, 100)), g.cyl(15, 60, (300, 0, 95))), ORANGE)             # screw
    one("SUN", g.fuse(g.cyl(25, 40, (600, 0, 40)), g.box(600, -4, 80, 24, 8, 6)), GREEN)                   # planetary
    one("RING", g.fuse(g.tube(110, 95, 40, (600, 0, 40)), g.box(700, -5, 80, 24, 10, 6)), BLUE)
    one("CARRIER", g.fuse(g.cyl(12, 20, (600, 0, 90)), g.beam((600, 0, 100), (660, 0, 100), 20, 10)), ORANGE)
    cam = [(1000 + (40 + 10 * (1 - math.cos(t))) * math.cos(t), (40 + 10 * (1 - math.cos(t))) * math.sin(t))
           for t in np.linspace(0, 2 * math.pi, 73)[:-1]]
    one("CAM", g.fuse(g.polygon_prism(cam, 20, g.T(0, 0, 40)), g.cyl(8, 60, (1000, 0, 20))), GREEN)
    one("CAM FOLLOWER", g.fuse(g.cyl(10, 30, (1050, 0, 35)), g.box(1050, -6, 50, 200, 12, 10)), ORANGE)
    # a frame on two cylinders (stern A-frame), hinge along y at z 60
    fr = g.fuse(g.beam((1700, -250, 60), (1700, -250, 760), 40), g.beam((1700, 250, 60), (1700, 250, 760), 40),
                g.beam((1700, -270, 760), (1700, 270, 760), 40), *[g.cyl(35, 44, (1700, y - 22, 60), (0, 1, 0)) for y in (-250, 250)])
    fr = g.cut(fr, *[g.cyl(15, 60, (1700, y - 30, z), (0, 1, 0)) for y in (-250, 250) for z in (60, 460)])
    one("A-FRAME", fr, GREEN)
    for k, y in enumerate((-250, 250), 1):
        a, c = np.array([2300, y, 60.]), np.array([1700, y, 460.])
        d = unit(c - a)
        L = np.linalg.norm(c - a)
        ba = g.fuse(g.cyl(30, 20, a - (0, 10, 0), (0, 1, 0)), g.cyl(28, 420, a + d * 20, d))
        ba = g.cut(ba, g.cyl(15, 40, a - (0, 20, 0), (0, 1, 0)), g.cyl(18, 420, a + d * 60, d))
        ro = g.fuse(g.rod(a + d * 300, a + d * (L - 20), 17), g.cyl(28, 20, c - (0, 10, 0), (0, 1, 0)))
        one(f"FRAME CYL.{k}.BARREL", ba)
        one(f"FRAME CYL.{k}.ROD", g.cut(ro, g.cyl(15, 40, c - (0, 20, 0), (0, 1, 0))), WHITE)
    return root


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    s, geo = swashplate()
    ship, land, gg = gangway()
    for node, f in ((s, "swashplate"), (ship, "gangway_ship"), (land, "landing"), (tricks(), "tricks")):
        g.write_step(node, str(out / f"{f}.step"))
        print(f, g.count_parts(node), "parts")
    (out / "geo.json").write_text(json.dumps({"swash": geo, "gangway": gg}, indent=1))
