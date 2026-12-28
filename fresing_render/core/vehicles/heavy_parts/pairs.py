"""One wheel pair with its turntable, bent arm, cylinder and axle (task 0889a): the one shape every line uses twice.

Own zero: the turntable's middle on the bed's top, the wheels straight ahead; the ground is ``height`` below. What moves (``split``): ``arm`` swings on the
hinge, ``axle`` leans on the arm, ``wheel_l`` / ``wheel_r`` roll, ``barrel`` and ``rod`` follow the cylinder's two eyes.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import Door
from ..spmt_frame import PAIR_TURN, Pair
from ..wheels import nut, ring_of
from ._kit import FRAME, SIDE, TYPES, Bench, bolts, circle, knee, plate, rbox, revolve, rounded, slab, swing, tube


def tyre(b, t, node, at):
    """An industrial tyre: two rows of high blocks with zigzag edges, half a block apart, that go on round the shoulder; a flat side with a rib."""
    v, R, w = b.v, t.r, t.tw
    rim = R * .575
    h = R - rim
    from ..kit import part
    if getattr(t, "solid", False) and v.near:                   # solid rubber: a smooth band with one groove round it
        prof = [(rim - .004, .46 * w), (R - .06, .50 * w), (R - .014, .475 * w), (R, .42 * w), *(((R, .035 * w), (R - .018, .025 * w), (R - .018, -.025 * w), (R, -.035 * w)) if v.close else ()), (R, -.42 * w), (R - .014, -.475 * w), (R - .06, -.50 * w), (rim - .004, -.46 * w)]
        b.add(revolve("TYRE", "rubber", prof, v.pick(40, 18, 8), angle=38).moved(t=at, node=node))
        return
    if not v.near:
        b.add(revolve("TYRE", "rubber", [(rim, w / 2), (R, w / 2), (R, -w / 2), (rim, -w / 2)], 8, angle=50).moved(t=at, node=node))
        return
    if not v.close:                                             # from some way off: a round tyre, its grooves laid on as dark slits
        n = 18
        prof = [(rim, .42 * w), (rim + .72 * h, .49 * w), (R, .43 * w), (R, -.43 * w), (rim + .72 * h, -.49 * w), (rim, -.42 * w)]
        b.add(revolve("TYRE", "rubber", prof, n, angle=48).moved(t=at, node=node))
        V, T, half, flat = [], [], math.pi / n, (R * math.cos(math.pi / n)) + .0015
        for k in range(n):
            for s in (1, -1):
                c, o = 2 * math.pi * (k + .5) / n, len(V)
                u = np.array([-math.sin(c), 0, math.cos(c)])
                for y, x in ((.02 * w, -.55), (.02 * w, -.25), (.425 * w, .55), (.425 * w, .25)):
                    p = np.array([math.cos(c), 0, math.sin(c)]) * flat + u * (x if s > 0 else -x) * half * R
                    V.append((p[0], s * y, p[2]))
                T += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
        q = part("TYRE GROOVES", "dark", np.array(V), np.array(T), 25)
        out = np.einsum("ij,ij->i", q.N[q.T[:, 0]], q.V[q.T[:, 0]] * [1, 0, 1]) < 0
        q.T[out], q.N[q.T[out]] = q.T[out][:, ::-1], -q.N[q.T[out]]
        b.add(q.moved(t=at, node=node))
        return
    d = .030                                                    # how deep the tread is
    side = [(rim - .004, .39 * w), (rim + .10 * h, .44 * w), (rim + .24 * h, .455 * w), (rim + .27 * h, .475 * w), (rim + .55 * h, .480 * w), (R - d - .004, .465 * w)]
    b.add(revolve("TYRE", "rubber", side + [(r, -y) for r, y in side[::-1]], 22, angle=40).moved(t=at, node=node))
    n = 20 if R < .42 else 26                                   # blocks round the tyre
    step, W = 2 * math.pi / n, .5 * w
    cols = [(.004, .000, 0), (.40 * W, .030, 0), (.74 * W, .004, 0), (.955 * W, .022, .16 * h)]          # (across, how far ahead, how far down)
    a = (np.arange(n)[:, None] * step + np.array([[.0, .86]]) * step)                                    # a block's two edges
    for s in (1, -1):
        V, T, m = [], [], len(cols)
        for k in range(n):
            o = 4 * m * k
            for y, lead, down in cols:
                r, low = R - down, min(R - d - .006, R - down - .022)
                for e, z, more in ((0, r, 0), (1, r, 0), (0, low, -.004), (1, low, .004)):
                    c = a[k, e] + lead / R + more / R + (step / 2 if s < 0 else 0)
                    V.append((z * math.cos(c), s * y, z * math.sin(c)))
            for q in range(m - 1):
                i = o + 4 * q
                T += [(i, i + 1, i + 5), (i, i + 5, i + 4), (i + 2, i, i + 4), (i + 2, i + 4, i + 6), (i + 1, i + 3, i + 7), (i + 1, i + 7, i + 5)]
            i = o + 4 * (m - 1)
            T += [(o + 2, o + 3, o + 1), (o + 2, o + 1, o), (i, i + 1, i + 3), (i, i + 3, i + 2)]
        T = np.array(T)
        b.add(part("TYRE BLOCKS", "rubber", np.array(V), T[:, ::-1] if s > 0 else T, 34).moved(t=at, node=node))


def wheel(b, t, node, y, out, driven):
    """Tyre, dished rim with its nuts, and a hub: a wide one with a hexagon cap when it drives. ``out`` = which side is outside."""
    v, R, w = b.v, t.r, t.tw
    rim, at, twice = R * .575, (0, y, 0), t.twin and v.near
    f = (w + .035) / 2 + w / 2 if t.twin else w / 2
    if twice:
        tyre(b, t, node, (0, y + (w + .035) / 2, 0)), tyre(b, t, node, (0, y - (w + .035) / 2, 0))
    elif t.twin:
        from dataclasses import replace
        tyre(b, replace(t, tw=2 * w + .035), node, at)
    else:
        tyre(b, t, node, at)
    if not v.near:
        b.add(revolve("RIM", "rim", [(0, f * .74), (rim, f * .92)], 8).moved(np.diag([1, out, 1]), at, node=node))
        return
    big, nose = (.128, .030) if driven else (.100, -.040)
    q, deep = [], .138                                          # how deep the dish is
    if v.close:
        prof = [(rim + .008, f - .044), (rim + .010, f - .028), (rim - .004, f - .020), (rim - .014, f - .032), (rim - .020, f - .040), (rim - .030, f - .100), (rim - .058, f - deep + .006), (big, f - deep)]
        q += [revolve("RIM", "rim", prof, 24, angle=36), revolve("RIM", "rim", [(rim - .03, f - deep + .01), (rim - .03, -f + .06), (rim + .006, -f + .02)], 12, angle=34)]
        hub = [(0, f + nose), (big * .52, f + nose), (big * .62, f + nose - .010), (big * .64, f + nose - .040), (big - .008, f + nose - .046), (big, f + nose - .056), (big + .006, f - deep - .002)]
        q += [revolve("HUB", FRAME, hub, 18, angle=30), nut(big * .90, .014, "steel").moved(t=(0, f + nose - .002, 0)), ring_of(nut(.030, .022).moved(t=(0, f - deep, 0)), 10, big + .026, name="WHEEL NUTS"),
              tube("TYRE VALVE", "steel", [(rim - .040, f - .098, 0), (rim - .046, f - .060, 0)], .005, 4)]
    else:
        q += [revolve("RIM", "rim", [(rim + .006, f - .026), (rim - .030, f - .100), (big, f - deep)], 16, angle=40), revolve("HUB", FRAME, [(0, f + nose), (big * .70, f + nose), (big, f + nose - .05), (big, f - deep - .002)], 10, angle=40)]
    b.add(*(p.moved(np.diag([1, out, 1]), at, node=node) for p in q))


def make(v):
    b, t = Bench(v), TYPES[v.type]
    deg, xa, za = swing(t, v.height)
    H, gap = np.array([t.ahead, 0, -t.hinge]), t.gap
    aw = min(.25, gap - .055)                                   # the arm's width; the cylinder stands between its two cheeks
    bw = min(.34, gap - .028)                                   # the hinge's
    top, near = -t.edge, v.near
    arm = FRAME if v.arms == "dark" else "body"
    ch = .004 if v.close else 0
    # --- under the bed: the ring that turns, the bent arm
    if near:
        b.add(revolve("TURNTABLE", "castiron", [(.338, top + .034), (.338, top + .018), (.322, top + .016), (.322, top + .003), (.316, top), (0, top)] if v.close else [(.33, top + .034), (.33, top), (0, top)], v.pick(28, 14, 8), "z"))
    px, pz = t.ahead, -t.hinge
    o = [(.285, top + .004), (.315, top - .05), (px * .5 + .19, (top + pz) / 2 + .10), (px + .055, pz + .13), (px + .098, pz + .02), (px + .055, pz - .078), (px - .03, pz - .092), (px - .092, pz - .03),
         (px - .115, pz + .10), (px * .5 - .01, (top + pz) / 2 + .06), (.02, top - .10), (-.10, top - .055), (-.20, top + .004)]
    side = rounded(o, 0 if not v.close else [0, .05, .25, .10, .09, .09, .09, .09, .10, .22, .14, .10, 0], v.pick(3, 1, 1))
    if near:
        for y in (1, -1):
            b.add(slab("KNEE CHEEK", arm, side, SIDE, y * (aw / 2 - .022), y * aw / 2, ch))
        # the front plate that closes the knee, and a rib behind
        f = knee(t)
        f = rounded([*f, *[(x - .020, z - .008) for x, z in f[::-1]]], [0, .05, .25, 0, 0, .25, .05, 0] if v.close else 0, 4)
        b.add(plate("KNEE FRONT", arm, f, SIDE, -aw / 2 + .008, aw / 2 - .008))
        if v.close:
            g = rounded([(px * .5 + .02, (top + pz) / 2 + .055), (px - .105, pz + .10), (px - .088, pz + .105), (px * .5 + .045, (top + pz) / 2 + .05)], 0, 1)
            b.add(plate("KNEE BACK", arm, g, SIDE, -aw / 2 + .010, aw / 2 - .010))
    else:
        b.add(plate("KNEE CHEEK", arm, [(.30, top), (px + .08, pz + .05), (px - .04, pz - .09), (-.10, top)], SIDE, -aw / 2, aw / 2))
    if near:                                                    # the hinge: a thick barrel, a pin with its lock plate
        b.add(revolve("HINGE BARREL", arm, [(.086, -bw / 2 + .030), (.092, -bw / 2 + .034), (.092, bw / 2 - .034), (.086, bw / 2 - .030)], v.pick(24, 9, 6)).moved(t=H))
        b.add(revolve("HINGE PIN", "steel", [(0, bw / 2 + .012), (.036, bw / 2 + .012), (.040, bw / 2 + .006), (.040, -bw / 2 - .006), (.036, -bw / 2 - .012), (0, -bw / 2 - .012)] if v.close else [(0, bw / 2 + .012), (.04, bw / 2 + .012), (.04, -bw / 2 - .012), (0, -bw / 2 - .012)], v.pick(18, 6, 6)).moved(t=H))
    if v.close:
        for y in (1, -1):
            b.add(plate("PIN LOCK", "galv", rounded([(px - .012, pz - .018), (px + .012, pz - .018), (px + .012, pz + .085), (px - .012, pz + .085)], .010, 3), SIDE, *sorted((y * (bw / 2 + .003), y * (bw / 2 + .009)))))
            b.add(bolts("PIN LOCK BOLT", [(px, y * (bw / 2 + .009), pz + .068)], "y" if y > 0 else "-y", .009, .008))
            b.add(revolve("CYLINDER PIN", "steel", [(0, 0), (.030, 0), (.034, -.006), (.034, -.016)], 18).moved(np.diag([1, y, 1]), (.105, y * (aw / 2 + .014), top - .055)))
            b.add(bolts("KNEE BOLTS", [(x, y * aw / 2, top - .030) for x in (-.06, .02, .22)], "y" if y > 0 else "-y", .010, .010))
            q = plate("WARNING SIGN", "yellow_hose", rounded([(-.036, -.030), (.036, -.030), (0, .034)], .006, 3), SIDE, *sorted((y * aw / 2, y * (aw / 2 + .0015))))
            b.add(q.moved(t=(px * .5 + .10, 0, (top + pz) / 2 + .03)))
            b.add(tube("BRAKE LINE", "steel", [(.18, y * (aw / 2 + .012), top - .02), (.24, y * (aw / 2 + .012), top - .10), (px * .5 + .10, y * (aw / 2 + .012), (top + pz) / 2 + .11), (px - .06, y * (aw / 2 + .012), pz + .15)], .005, 5, spline=2))
        b.add(bolts("TURNTABLE BOLTS", [(.309 * math.cos(a), .309 * math.sin(a), top + .001) for a in np.arange(12) * 2 * math.pi / 12 if not (abs(math.sin(a)) * .309 < aw / 2 + .02 and math.cos(a) > -.7)], "-z", .010, .010))
        b.add(rbox("GREASE BOX", "castiron", (.10, .05, .07), (-.13, aw / 2 + .04, top - .036), .008, 1))
    # --- the swinging arm
    n = len(b.out)
    A = np.array([xa, 0, za])
    u = (A - H) / np.linalg.norm(A - H)                         # hinge -> axle
    q = np.array([u[2], 0, -u[0]])                              # upwards, square to it
    L = t.arm

    def P(s, h):
        p = H + u * s * L + q * h
        return p[0], p[2]
    if near:
        lug = rounded([P(-.16, 0), P(-.10, .085), P(.05, .098), P(.30, .080), P(.62, .098), P(.92, .100), P(1.10, .070), P(1.10, -.060), P(.90, -.092), P(.40, -.092), P(.05, -.098), P(-.10, -.085)],
                      0 if not v.close else [.09, .07, .08, .3, .2, .1, .05, .05, .1, .3, .08, .07], v.pick(3, 1, 1))
        for y in (1, -1):
            b.add(slab("SWING ARM CHEEK", arm, lug, SIDE, y * (bw / 2 - .028), y * (bw / 2 - .004), ch, holes=(circle(*P(.45, 0), .034, 12),) if v.close else ()))
        floor = [P(.17, -.080), P(.90, -.080), P(1.06, -.050), P(1.06, -.034), P(.90, -.064), P(.17, -.064)]
        b.add(plate("SWING ARM FLOOR", arm, floor, SIDE, -bw / 2 + .02, bw / 2 - .02))
        lid = [P(.20, .066), P(.42, .072), P(.42, .058), P(.20, .052)]
        b.add(plate("SWING ARM LID", arm, lid, SIDE, -bw / 2 + .02, bw / 2 - .02))
    else:
        b.add(plate("SWING ARM CHEEK", arm, [P(-.14, -.08), P(-.14, .08), P(1.05, .08), P(1.05, -.08)], SIDE, -bw / 2, bw / 2))
    # --- the cylinder: its upper eye between the knee's cheeks, its lower one on the swinging arm
    up = np.array([.105, 0, top - .055])
    lp = P(.70, .035)
    lo = np.array([lp[0], 0, lp[1]])
    rc = min(.074, (aw - .05) / 2)
    d = lo - up
    long = np.linalg.norm(d)
    d /= long
    tilt = np.array([[-d[2], 0, -d[0]], [0, 1, 0], [d[0], 0, -d[2]]])           # local −z runs along the cylinder
    B = min(.36, long * .72)
    if near:
        c = [revolve("CYLINDER BARREL", FRAME, [(0, -.02), (rc * .8, -.02), (rc, -.04), (rc, -B + .02), (rc + .008, -B + .018), (rc + .008, -B - .012), (rc * .75, -B - .014)] if v.close else [(0, -.02), (rc, -.04), (rc, -B), (0, -B)], v.pick(18, 8, 6), "z", angle=40),
             tube("CYLINDER EYE", FRAME, [(0, -aw / 2 + .026, 0), (0, aw / 2 - .026, 0)], .042, v.pick(14, 6, 5))]
        r = [revolve("CYLINDER ROD", "chrome", [(rc * .72, -B - .010), (rc * .72, -long + .045)], v.pick(20, 7, 6), "z"),
             tube("CYLINDER EYE", FRAME, [(0, -aw / 2 + .030, -long), (0, aw / 2 - .030, -long)], .048, v.pick(14, 6, 5))]
        if v.close:
            c.append(tube("CYLINDER PIPE", "steel", [(-rc - .012, 0, -.05), (-rc - .012, 0, -B + .03)], .007, 6))
        b.add(*(p.moved(tilt, up, node="barrel") for p in c), *(p.moved(tilt, up, node="rod") for p in r))
    # --- the axle: it leans on a pin that runs along the arm; hub motors when it drives, brakes when it does not
    m = len(b.out)
    yw = t.over / 2 - (t.tw if t.twin else t.tw / 2) - (.0175 if t.twin else 0)         # a wheel's middle
    inner = gap / 2
    if near:
        drum = .152 if v.driven else .098
        prof = [(0, yw - .02), (drum * .8, yw - .02), (drum, yw - .05), (drum, inner + .02), (drum * .82, inner - .005), (.075, inner - .025), (.075, 0)] if v.close else [(drum, yw - .03), (drum, inner), (.075, inner - .02)]
        for y in (1, -1):
            b.add(revolve("HUB MOTOR" if v.driven else "BRAKE DRUM", "castiron", prof, v.pick(14, 9, 6), angle=35).moved(np.diag([1, y, 1]), A))
        b.add(rbox("AXLE HOUSING", FRAME, (.19, max(.09, gap - .10), .17), A, .03 if v.close else 0, v.pick(1, 1, 0)))
        b.add(tube("LEAN PIN", "steel", [A - u * .165, A + u * .125], .034, v.pick(14, 6, 5)))
        if v.close:
            b.add(revolve("LEAN PIN CAP", "castiron", [(0, .150), (.044, .150), (.050, .142), (.050, .115), (0, .115)], 14, "x").moved(np.array([[u[0], 0, q[0]], [0, 1, 0], [u[2], 0, q[2]]]), A))
            for y in (1, -1):
                b.add(bolts("MOTOR BOLTS", [(A[0] + drum * .74 * math.cos(a), y * (inner - .004), A[2] + drum * .74 * math.sin(a)) for a in np.arange(4) * math.pi / 2 + .4], "-y" if y > 0 else "y", .009, .008))
                if not v.driven:
                    b.add(revolve("BRAKE CAN", "castiron", [(0, .07), (.050, .07), (.058, .055), (.058, 0), (.045, -.03), (0, -.03)], 10, "z").moved(np.diag([1, 1, 1]), (A[0] - .10, y * (inner * .55), A[2] + .13)))
                for k in range(2 if v.driven else 1):           # hoses from the knee down to the hubs
                    e = np.array([A[0] + .03 - .05 * k, y * (inner - .012), A[2] + drum * .70])
                    s0 = np.array([-.02 - .05 * k, y * (aw / 2 - .03), top - .02])
                    mid = (s0 + e) / 2 + np.array([-.13 - .03 * k, 0, .02])
                    b.add(tube("HUB HOSE", "rubber", [s0, s0 + [-.03, 0, -.10], mid, e + [-.03, 0, .10], e], .012, 5, spline=1))
    k = len(b.out)
    for y, node in ((1, "wheel_l"), (-1, "wheel_r")):
        wheel(b, t, node, y * yw, y, v.driven)
    for p in b.out[n:m]:
        p.node = p.node if p.node != "body" else "arm"
    for p in b.out[m:k]:
        p.node = "axle"
    for p in b.out[k:]:
        p.V = p.V + A
    b.doors = {"itself": Door((0.0, 0.0, 0.0), "z", PAIR_TURN), "arm": Door(tuple(H), "y", 40.0), "axle": Door(tuple(A), "x", t.lean, "arm"), "wheel_l": Door((A[0], yw, A[2]), "y", 360.0, "axle"), "wheel_r": Door((A[0], -yw, A[2]), "y", 360.0, "axle"),
               "barrel": Door(tuple(up), "y", 40.0), "rod": Door(tuple(lo), "y", 40.0, "arm")}
    b.boxes = [((2 * t.r, t.over, 2 * t.r), tuple(A))]
    return b.done()


MODULES = (Pair("pair", "Wheel pair", make, asks=("type", "height", "driven", "arms")),)
