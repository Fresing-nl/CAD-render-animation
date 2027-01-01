"""A carrier for slag pots (task 0889b): 60 to 170 tonnes. A tractor head, a joint that bends, a frame like a U open to the rear on two very large wheels.
It backs up round a pot, two arms take it by its trunnions and lift it; a rotary drive tips it over the rear. Sizes: ``tasks/0889/REF-heavy.md`` part 2.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from . import _table                                                                           # noqa: F401 – it brings the wheel
from ._carrier import BEND, LOOKS, Carrier, Number, machine, one, shape
from ._head import bend_cylinders
from ._rams import hydraulics, motion
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, STEEL, Bench, badge, bar, bolts, girder, revolve, rounded, slab, tube

# tonnes: the pot's cubic metres, length, width, height, the big wheels' radius and width
ROWS = ((60, 16, 10.7, 6.7, 3.85, 1.12, .72), (80, 21, 11.0, 7.2, 3.85, 1.22, .80), (100, 30, 11.3, 7.6, 4.0, 1.30, .84), (120, 35, 11.8, 8.6, 4.45, 1.38, .92), (150, 45, 12.3, 8.1, 4.45, 1.42, .92), (170, 55, 12.3, 8.4, 4.3, 1.36, .90))
STEPS = tuple((str(r[0]), f"{r[0]} t, a pot of {r[1]} m³", 4 if r[0] == 80 else 2) for r in ROWS)
FRONT_ = 1.75                                   # from the front axle to the nose
JOINT = 2.05
LO, HI = -26.0, 30.0


def _inboard(d, **changes):
    """Space for the lowered hook between the pot and the inboard axle cap."""
    return SimpleNamespace(**{**vars(d), **changes})


ARM_INSET = .144
WEB_INSET = .16


def pot_size(m3, room):
    """(radius at the rim, height, radius of the round bottom) of a pot that holds so much and fits between the arms."""
    r = min((m3 / 3.05) ** (1 / 3) * 1.06, room)
    return r, max(1.2 * r, m3 / (2.35 * r * r)), .60 * r


def section(radius, height, volume):
    """Estimate a cast pot section from the specified brim volume, with a round heel.

    The drawings give no section thickness. Use a 110 mm wall and a 440 mm
    inside fillet. Integrate the actual 40-sided rings drawn by kit.revolve.
    """
    top = radius-.110
    arc = np.linspace(0, math.pi/2, 9)
    factor = 20*math.sin(math.pi/20)/3
    lo, hi = .55*top, top
    for _ in range(28):
        heel = (lo+hi)/2
        inner = [(0., .15), *((heel-.44+.44*math.sin(a), .59-.44*math.cos(a)) for a in arc), (top, height)]
        capacity = factor*sum((z1-z0)*(u*u+u*v+v*v) for (u, z0), (v, z1) in zip(inner, inner[1:]))
        if capacity < volume:
            lo = heel
        else:
            hi = heel
    outside = [(0., .05), *((heel-.44+.54*math.sin(a), .59-.54*math.cos(a)) for a in arc)]
    return outside, inner


def pot(v, d):
    """The pot, thick and cast: a wide rim, a cone, a round bottom, two trunnions with their plates, ribs, slag in it. Its zero: the trunnions' axis."""
    b = Bench(v)
    if v.full:
        d = _inboard(d, out=d.out-ARM_INSET)
    r, h, rb, zt = d.r, d.h, d.rb, d.zt                               # zt = the trunnions above its bottom
    n = v.pick(80, 36, 12)
    t = .11
    if v.full:
        bowl, inside = section(r, h, d.capacity)
        rb, wall = bowl[-1][0], r-.021
        fill_radius = inside[-2][0]+(r-t-inside[-2][0])*(h-.34-.59)/(h-.59)
    else:
        a = np.radians(np.linspace(0, 62, v.pick(9, 5, 3)))
        k = rb / math.sin(math.radians(62))
        bowl = [(k * math.sin(q), k * (1 - math.cos(q))) for q in a]
        wall, fill_radius = r-.09, r-t-.04
        inside = [(r-t-.10, h-.55), (r-t-.04, h-.32), (r-t, h)]
    z = lambda P: [(p, q - zt) for p, q in P]          # noqa: E731
    out = [*bowl, (wall, h - .36), (r + .03, h - .30), (r + .03, h - .02), (r + .01, h), (r - t, h)]
    b.add(revolve("SLAG POT", "pot_iron", z(out), n, "z", 38))
    b.add(revolve("SLAG POT INSIDE", "pot_iron", z(inside[::-1]), n, "z", 38))
    b.add(revolve("SLAG", "slag", z([(fill_radius, h - .34), (r * .72, h - .30), (r * .34, h - .36), (0, h - .33)]), n, "z", 60))
    if v.near:
        m = v.pick(36, 18, 8)
        for z0 in (h * .55, h - .62):                                 # cast rings
            rr = rb + (wall - rb) * (z0 - bowl[-1][1]) / (h - .36 - bowl[-1][1])
            b.add(revolve("POT RING", "pot_iron", z([(rr - .03, z0 - .07), (rr + .065, z0 - .05), (rr + .07, z0 + .05), (rr - .02, z0 + .07)]), n, "z", closed=True))
        for s in (1, -1):
            y0 = r-.062 if v.full else r - .30 * (h - zt) / h * .8
            b.add(slab("TRUNNION PLATE", "pot_iron", rounded([(-.52, -.40), (.52, -.40), (.42, .46), (-.42, .46)], .12, v.pick(5, 2, 1)), SIDE, s * (y0 - (.046 if v.full else .16)), s * (y0 + .07), .02 if v.close else 0))
            b.add(revolve("TRUNNION", STEEL, [(0, d.out), (.13, d.out), (.15, d.out - .02), (.15, y0), (0, y0)], m).moved(np.diag([1., s, 1])))
            b.add(revolve("TRUNNION COLLAR", STEEL, [(0, d.out + .05), (.20, d.out + .05), (.20, d.out), (0, d.out)], m).moved(np.diag([1., s, 1])))
        if v.full:
            for a0 in np.arange(12)*math.pi/6 + math.pi/12:
                ca, sa = math.cos(a0), math.sin(a0)
                web = [(rb-.03, bowl[-1][1]), (rb+.074, bowl[-1][1]), (r+.016, h-.30), (wall-.034, h-.30)]
                b.add(slab("CAST WEB", "pot_iron", z(web), SIDE, -.028, .028, .008).moved(
                    np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])))
        for k_ in range(3):                                           # the feet it stands on, the lug it is tipped by
            q = math.radians(90 + 120 * k_)
            shoe = .082 if v.full else .42+.28*rb
            at = (.55 if v.full else .70)*rb
            b.block("POT FOOT", "pot_iron", (.30, .30, shoe), (at*math.cos(q), at*math.sin(q), shoe/2-zt), .02 if v.close else 0, 1)
        if not v.full:  # The Full drive engages the trunnion directly.
            b.add(slab("TIPPING LUG", "pot_iron", rounded([(r * .34, .30), (r * .74, .50), (r * .84, .92), (r * .50, 1.0)], .08, 3), SIDE, -.10, .10, .01 if v.close else 0).moved(t=(0, 0, -zt)))
    b.boxes = [((1.6 * r, 1.6 * r, h * .5), (0, 0, h * .75 - zt)), ((1.1 * r, 1.1 * r, h * .5), (0, 0, h * .25 - zt))]
    return b.done()


def frame(v, d):
    """The U: a neck over the joint, a cross beam, two long legs with the big wheels' axles outside, mudguards, steps. Zero: the ground under the joint."""
    b = Bench(v)
    c = .012 if v.close else 0
    if v.full:
        # Keep the outer flange and tyre datum. Narrow the box at its inner web.
        d = _inboard(d, arm_y=d.arm_y-ARM_INSET, y=d.y+WEB_INSET/2, thick=d.thick-WEB_INSET)
    r, y, zl, h, w = d.r, d.y, d.z, d.deep, d.thick                    # legs: middle ±y, height, depth, width
    xc, xr, xa = d.cross, d.rear, d.axle                              # all behind the joint, negative
    smooth = d.look == "smooth"
    n = v.pick(28, 14, 7)
    rh = d.rh
    # the neck: two plates between the head's fork, rising to the cross beam
    girder(b, "NECK", (-.40, 0, rh * 1.08), (xc, 0, zl), (.62, rh * .52), (1.10, h * 1.05), lip=.05, ribs=3)
    if v.near:
        for z in (rh * .84, rh * 1.32):
            o = rounded([(.18, -.20), (.18, .20), (-.12, .30), (-.60, .36), (-.60, -.36), (-.12, -.30)], .09, v.pick(5, 2, 1))
            b.add(slab("NECK EYE", GREY, o, np.array([[1., 0, 0], [0, 1, 0], [0, 0, 1]]), z - .05, z + .05, .01 if v.close else 0, sides=2))
        if v.full:
            hydraulics(b, d)
        else:
            bend_cylinders(b, .62, -.92, .46, rh * 1.08)
    girder(b, "CROSS BEAM", (xc, -y - w * .5, zl), (xc, y + w * .5, zl), (.95, h * 1.05), lip=.05, ribs=4)
    for s in (1, -1):
        girder(b, "LEG BEAM", (xc + .40, s * y, zl), (xa, s * y, zl), (w, h), lip=.04, ribs=3)
        girder(b, "LEG BEAM", (xa, s * y, zl), (xr, s * y, zl + h * .10), (w, h), (w, h * .62), lip=.04, ribs=1)
        o = [(xa - .75, zl - h * .3), (xa + .75, zl - h * .3), (xa + .30, r - .30), (xa - .30, r - .30)]      # the plate down to the axle
        if v.near:
            for q in (-1, 1):
                b.add(slab("AXLE PLATE", BED, rounded(o, [.05, .05, .20, .20], v.pick(4, 2, 1)), SIDE, s * y + q * w * .36 - .025, s * y + q * w * .36 + .025, c, sides=2))
            b.add(revolve("AXLE", GREY, [(0, w * .5 + .14), (.26, w * .5 + .14), (.30, w * .5 + .08), (.30, -w * .5 - .03), (0, -w * .5 - .03)], n).moved(np.diag([1., s, 1]), (xa, s * y, r)))
            if v.close:
                b.add(bolts("AXLE BOLTS", [(xa + .24 * math.cos(a), s * (y - w * .5 - .03), r + .24 * math.sin(a)) for a in np.arange(12) * math.pi / 6], "-y" if s > 0 else "y", .016, .02))
        else:
            b.add(slab("AXLE PLATE", BED, o, SIDE, s * y - .1, s * y + .1))
        # the big wheel's guard, on two arms
        a = np.radians(np.linspace(20, 160, v.pick(17, 8, 4)))
        P = [(xa + (r + .14) * math.cos(q), s * d.wheel_y, r + (r + .14) * math.sin(q)) for q in a]
        U = [(math.cos(q), 0, math.sin(q)) for q in a]
        ww = d.wheel_w / 2 + .04
        b.add(bar("MUDGUARD", BED, P, [(-.012, -ww), (.012, -ww), (.012, ww), (-.012, ww)], up=U, angle=32))
        if v.near:
            for q in (ww, -ww):
                b.add(bar("MUDGUARD EDGE", BED, P, [(-.10, q - .008), (.012, q - .008), (.012, q + .008), (-.10, q + .008)], up=U, angle=32))
            for e in (.62, -.62):
                b.add(tube("GUARD ARM", GREY, [(xa + e, s * (y + w * .4), zl + h * .3), (xa + e, s * (d.wheel_y - ww * .4), r + math.sqrt((r + .12) ** 2 - e * e))], .05, v.pick(12, 7, 4)))
        if v.full:
            from ._protection import rear_guard
            rear_guard(b, d, s)
        # the arms' pivots and what lifts them
        px, pz = d.pivot
        for q in (-1, 1) if v.near else ():
            b.add(slab("PIVOT PLATE", GREY, rounded([(px - .42, zl + h * .3), (px + .42, zl + h * .3), (px + .20, pz + .24), (px - .20, pz + .24)], [.02, .02, .18, .18], v.pick(5, 2, 1)), SIDE, s * d.arm_y + q * .24 - .03, s * d.arm_y + q * .24 + .03, c))
        if v.full:
            b.block("PIVOT SADDLE", GREY, (.55, .86, .115), (px+.12, s*(d.arm_y+.16), zl+h*.30))
        b.add(tube("PIVOT PIN", STEEL, [(px, s * d.arm_y - .32, pz), (px, s * d.arm_y + .32, pz)], .10, n))
        b.lamp("TAIL LAMP", f"tail_{'l' if s > 0 else 'r'}", "tail", (.04, .18, .12), (xr - .02, s * y, zl + h * .10), (-1, 0, 0), .015, "lens_red")
        b.lamp("WORK LAMP", f"work_r{'l' if s > 0 else 'r'}", "work", (.08, .20, .14), (xc - .50, s * (y - .2), zl + h * .75), (-1, 0, -.35), .02, "white_lamp")
        if v.near:
            b.add(tube("LAMP POST", GREY, [(xc - .42, s * (y - .2), zl + h * .45), (xc - .47, s * (y - .2), zl + h * .75)], .025, v.pick(10, 6, 4)))
            lettering(b, d.text, ((xc + .40 + xa + r + .20) / 2, s * (y + w / 2 - .003), zl), (0, s, 0), min(.42, h * .55))
            badge(b, (xr + .55, s * (y + w / 2 + .006), zl + h * .08), (0, s, 0), .24)
    if v.near:                                                         # a sheet that keeps heat and slag off the head
        b.add(slab("HEAT SHIELD", "galv", [(-y * .82, zl + h * .5), (y * .82, zl + h * .5), (y * .74, d.shield), (-y * .74, d.shield)], FRONT, xc - .10, xc - .05, .006 if v.close else 0))
        for q in np.linspace(-y * .7, y * .7, 7):
            b.block("SHIELD RIB", "galv", (.05, .06, d.shield - zl - h * .5 - .06), (xc - .02, q, (d.shield + zl + h * .5) / 2), 0, 0)
        if smooth:
            b.add(slab("SHIELD EDGE", BED, [(-y * .74, d.shield), (y * .74, d.shield), (y * .74, d.shield + .10), (-y * .74, d.shield + .10)], FRONT, xc - .14, xc + .02, .02 if v.close else 0))
    if v.full:
        from ._service import lamps
        lamps(b)
    return b.done()


def arms(v, d):
    """The two arms with their hooks, a tube between them, and the cylinders that lift them (they go along). Zero: the pivots' axis; at rest they lie level to the rear."""
    b = Bench(v)
    if v.full:
        d = _inboard(d, y=d.y-ARM_INSET)
    L, c = d.long, .012 if v.close else 0
    t = math.radians(d.angle)
    R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])                # the turn about y: the rear end goes up
    q = []
    n = v.pick(26, 12, 6)
    for s in (1, -1):
        o = rounded([(.20, -.20), (.20, .20), (-L * .45, .42), (-L + .42, .30), (-L + .30, .02), (-L + .14, -.16), (-L - .14, -.16), (-L - .24, .16), (-L - .38, .14), (-L - .34, -.30), (-L, -.46), (-L * .5, -.34)], [.16, .16, .2, .12, .05, .10, .10, .05, .05, .16, .2, .2], v.pick(5, 2, 1))
        for k in (-.12, .12) if v.near else (0,):
            w = .035 if v.near else .16
            q.append(slab("ARM", BED, o, SIDE, s * d.y + k - w, s * d.y + k + w, c, sides=2))
        if v.near:
            q.append(slab("ARM CORE", "dark", [(p[0] * .985, p[1] * .86) for p in o], SIDE, s * d.y - .10, s * d.y + .10))
            q.append(revolve("ARM BOSS", GREY, [(0, .20), (.18, .20), (.20, .17), (.20, -.17), (.18, -.20), (0, -.20)], n).moved(t=(0, s * d.y, 0)))
            q.append(revolve("ARM CYLINDER BOSS", GREY, [(0, .19), (.12, .19), (.12, -.19), (0, -.19)], n).moved(t=(-L * .46, s * d.y, -.02)))
        b.boxes.append(((L, .3, .6), ((R @ np.array([-L / 2, 0, 0])) + [0, s * d.y, 0]).tolist()))
        if v.full:
            # A raised ear lets the cross pin pass over the leg even at bottom travel.
            u, h = -.46*L, .19*L
            for offset in (-.12, .12):
                yy = s*d.y+offset
                q.append(slab("LIFT EAR", BED, rounded([(u-.42, .24), (u+.42, .24), (u+.14, h+.16),
                              (u-.14, h+.16)], .07, 4), SIDE, yy-.03, yy+.03, c))
            q.append(tube("LIFT PIN", STEEL, [(u, s*y, h) for y in (d.y-.17, d.outer+.12)], .066, 20))
            # The output sleeve engages the projecting trunnion. The case stays with the arm.
            for name, material, a0, a1, radius in (("TILT DRIVE", GREY, .16, .207, .255),
                                                      ("DRIVE COVER", BED, .207, .232, .221)):
                q.append(revolve(name, material, [(.156, a0), (radius, a0), (radius, a1), (.156, a1)],
                                 36, closed=True).moved(np.diag([1., s, 1]), (-L, s*d.y, 0)))
            q.append(tube("TILT FEED", "black", [(-.09, s*(d.y+.16), .10), (-.58, s*(d.y+.20), .19),
                      (-L+.44, s*(d.y+.20), .14), (-L+.21, s*(d.y+.19), .11)], .023, 10))
    b.add(*(p.moved(R) for p in q))
    if v.full:
        return b.done()
    for s in (1, -1):                                                 # lifting cylinders: from the leg to the arm's middle
        p = np.array(d.foot) * [1, s, 1]
        e = R @ np.array([-L * .46, s * d.y, -.02])
        m = p + (e - p) * .52
        b.add(tube("LIFT CYLINDER", "castiron", [p, m], .15, n), tube("LIFT CYLINDER", "chrome", [m, e], .09, n))
    return b.done()


for _i, _l, _m in (("slag_pot", "Slag pot", pot), ("pot_frame", "U frame", frame), ("pot_arms", "Lifting arms", arms)):
    shape(_i, _l, _m, full=True)


def rear_wheels(c, axle, y, r, w):
    for s, node in ((1, "wheel_rl"), (-1, "wheel_rr")):
        c.wheel(node, axle, s * y, r, w, on="rear")


def tractor(c, got, T, W, r, w):
    """Puts the head and its two wheels; -> the joint's x."""
    y = round(min(W / 2 - .72, 1.95), 3)
    c.put("head", "head", (0, 0, 0), r=r, w=w, y=y, front=FRONT_, joint=JOINT, look=got["look"], text=f"{T:g}t", engine=1.15, cab_top=c.height if isinstance(c, Layout) else None)
    for s, node in ((1, "wheel_fl"), (-1, "wheel_fr")):
        c.wheel(node, 0.0, s * y, r, w)
    c.bends = (-JOINT, got["bend"])
    c.turns("rear", (-JOINT, 0, 0), "z", got["bend"], -40.0, 40.0)
    return -JOINT


class Layout(Carrier):
    rest = {"bend": 0.0, "raised": 0.0, "tip": 0.0}

    def work(self, got):
        T, m3, L, W, H, r, w = next(q for q in ROWS if str(q[0]) == got["tonnes"])
        got["bend"] = got["bend"] if got["bend"] is not None else 0.0
        full = got["load"] == "pot"
        self.tonnes, self.own, self.height = T, round(28 + .45 * T, 0), H
        rh = round(min(r * .80, 1.02), 3)
        xj = tractor(self, got, T, W, rh, .62)
        rear = FRONT_ - L                                              # the U's end
        axle = round(rear + r * .92, 3)
        wy = round(W / 2 - w / 2, 3)
        thick = round(.40 + .0012 * T, 3)
        y = round(wy - w / 2 - .20 - thick / 2, 3)
        z, deep = round(1.42 * r + .12, 3), round(.52 + .0016 * T, 3)
        room = y - thick / 2 - .40                                     # arms stand inside the legs
        R, h, rb = pot_size(m3, room)
        arm_y = round(y - thick / 2 - .02, 3)
        cross = round(xj - 1.75, 3)
        x_pot = round(max(rear + .30, axle - .30), 3)                 # the trunnions when the arms lie level
        px = round(cross - .78, 3)
        pz = round(z + deep / 2 + .42, 3)
        long = round(px - x_pot, 3)
        if x_pot + R > cross - .75:
            x_pot = round(cross - .80 - R, 3)
            long = round(px - x_pot, 3)
        zt = round(h * .60, 3)
        ground = math.degrees(math.asin(max(-1, min(1, (zt + .12 - pz) / long))))          # there the pot stands on the ground
        raised = got["raised"] = got["raised"] if got["raised"] is not None else (4.0 if full else round(max(LO, ground), 0))
        tip = got["tip"] = got["tip"] if got.get("tip") is not None else 0.0
        pivot = (round(px - xj, 3), pz)
        outer = y + thick/2 + .14
        if self.sp.get("quality") == "full":
            for side in (-1, 1):
                self.shares.update(motion(side, pivot, long, outer, rh, got["bend"], raised))
        self.put("pot_frame", "frame", (xj, 0, 0), node="rear", r=r, rh=rh, y=y, z=z, deep=deep, thick=thick, cross=round(cross - xj, 3), rear=round(rear - xj, 3), axle=round(axle - xj, 3), wheel_y=wy, wheel_w=w, look=got["look"],
                 pivot=pivot, long=long, raised=raised, bend=got["bend"], arm_y=arm_y, shield=round(H * .93, 3), text=f"{T:g}t")
        rear_wheels(self, axle, wy, r, w)
        self.turns("arms", (px, 0, pz), "y", raised, LO, HI, on="rear")
        self.put("pot_arms", "arm", (px, 0, pz), node="arms", outer=outer, long=long, y=arm_y, angle=raised, foot=(round(-long * .16, 3), arm_y, round(z - deep * .3 - pz, 3)))
        a = math.radians(raised)
        tx, tz = px - long * math.cos(a), pz + long * math.sin(a)
        self.top, self.load_at = round(tz, 3), (round(tx, 3), 0.0, round(tz, 4))
        if tip and not full:
            self.clash("There is no pot to tip", "tip", "load")
        if full:
            if tz - zt < -.02:
                self.clash(f"The pot would stand in the ground: raised to {math.ceil(ground):g} degrees or more it stands free", "raised", "load")
            if tip and tz - R < .35:
                self.clash("To tip it the arms must be raised higher", "tip", "raised")
            self.turns("pot", (tx, 0, tz), "y", -tip - raised, -145.0, 26.0, on="arms")      # it hangs level: turned back by as much as the arms are raised
            self.put("slag_pot_at", "load", (tx, 0, tz), node="pot", capacity=m3, r=round(R, 3), h=round(h, 3), rb=round(rb, 3), zt=zt, out=round(arm_y + .18, 3), tip=tip)
            self.takes(tx - R, tx + R, R, tz + h - zt)
        self.takes(rear - .5, FRONT_, W / 2, H)


def pot_at(v, d):
    """The pot turned so far about its trunnions."""
    m = pot(v, d)
    if d.tip:
        a = -math.radians(d.tip)
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        m.parts = [p.moved(R) for p in m.parts]
        m.boxes = [(tuple((np.abs(R) @ np.array(s)).tolist()), tuple((R @ np.array(c)).tolist())) for s, c in m.boxes]
    return m


shape("slag_pot_at", "Slag pot", pot_at, full=True)

_F = (one("tonnes", "Carries", "Size", *STEPS), LOOKS, BEND, one("load", "It carries", "Load", ("none", "Nothing", 2), ("pot", "A slag pot", 4)), Number("raised", "Arms raised", LO, HI, 1.0, "degrees", True, "How it stands"),
      Number("tip", "The pot tips to the rear", 0.0, 115.0, 5.0, "degrees", True, "How it stands"))


def fields(sp):
    return tuple(f for f in _F if f.id != "tip" or sp.get("load") == "pot" or sp.get("tip"))


KIND, DESIGN_, FRAME = machine("pot_carrier", "Slag pot carrier", "Takes a pot of hot slag by its trunnions, carries it and tips it out: 60 to 170 t", Layout, fields, lambda lay: f"Slag pot carrier, {lay.tonnes:g} t", "RAL 1028",
                               order=("look", "bend", "tip", "raised", "load", "tonnes"), lead=("tonnes", "load"))
FRAME.full = True
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
