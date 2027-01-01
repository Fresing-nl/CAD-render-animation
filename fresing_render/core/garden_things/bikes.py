"""Bikes of six kinds, standing, leaning or lying, their racks and a shelter (task 1015c). A bike's length is along x, its front to +x; it
leans to +y, so its back goes to the wall as with every other thing."""
from __future__ import annotations

import math

import numpy as np

from .base import Draw, Thing, oblong, _turn

# wheel radius, wheelbase, bottom bracket (x from the rear axle, z), seat tube angle, seat height, head tube (x from the front axle back, top z), tyre
KINDS = {
    "town": dict(r=.350, base=1.10, bb=(.46, .285), seat=(.24, .98), head=(.235, .93, .74), tyre=.021, bar="town"),
    "child": dict(r=.240, base=.80, bb=(.34, .225), seat=(.18, .66), head=(.150, .70, .50), tyre=.024, bar="flat"),
    "sport": dict(r=.335, base=1.00, bb=(.41, .270), seat=(.235, 1.00), head=(.160, .87, .72), tyre=.014, bar="drop"),
    "cargo": dict(r=.330, base=1.92, bb=(.46, .285), seat=(.24, .98), head=(1.00, .93, .74), tyre=.026, bar="town", rf=.24),
    "electric": dict(r=.350, base=1.13, bb=(.47, .290), seat=(.24, .97), head=(.235, .95, .72), tyre=.025, bar="flat"),
    "old": dict(r=.355, base=1.14, bb=(.47, .285), seat=(.25, .96), head=(.250, .94, .76), tyre=.021, bar="town"),
}


def _size(kind):
    k = KINDS[kind]
    return k["base"] + k["r"] + k.get("rf", k["r"]) + .05


def _wheel(d: Draw, r, at, tyre, rim="alu", n=32, guard=None):
    x, y, z = at
    m = d.n(64, 30, 12)
    q = np.linspace(0, 2 * math.pi, m, endpoint=False)
    ring = np.stack([np.cos(q), 0 * q, np.sin(q)], 1)
    d.tube("rubber", ring * (r - tyre) + at, tyre, closed=True, n=d.n(12, 6, 4))
    if d.far:
        return
    d.tube(rim, ring * (r - 2 * tyre - .008) + at, .011, closed=True, n=d.n(8, 5), flat=.9)
    d.stick("steel", (x, y - .045, z), (x, y + .045, z), .014)
    for s in (-1, 1):
        d.turned("steel", [(0, 0), (.026, 0), (.026, .004), (0, .004)], (x, y + s * .028, z), axis="y", n=12)
    k = d.n(n, 16)
    for i in range(k):
        t = 2 * math.pi * i / k
        t0 = t + (.55 if i % 4 < 2 else -.55)
        s = 1 if i % 2 else -1
        a = (x + .024 * math.cos(t0), y + s * .028, z + .024 * math.sin(t0))
        b = (x + (r - 2 * tyre - .008) * math.cos(t), y, z + (r - 2 * tyre - .008) * math.sin(t))
        d.stick("chrome", a, b, .0011 if d.close else .0014, n=3, caps=False)
    if guard:
        t = np.linspace(*(math.radians(g) for g in guard[1:]), d.n(28, 14))
        R = r + .016
        sec = [(-.026, -.010), (-.018, .002), (0, .006), (.018, .002), (.026, -.010)]
        P = np.stack([np.stack([x + (R + b) * np.cos(t), np.full(len(t), y + a), z + (R + b) * np.sin(t)], 1) for a, b in sec])
        d.grid(guard[0], P, .0015, angle=60)
        for u in (t[1], t[-2]):
            for s in (-1, 1):
                d.stick("steel", (x, y + s * .045, z), (x + R * math.cos(u), y + s * .024, z + R * math.sin(u)), .0022, n=4)


def draw_bike(d: Draw, kind, a, steer=0.0):
    """Upright on its wheels, the rear axle at x = 0."""
    k = KINDS[kind]
    r, B, t = k["r"], k["base"], k["tyre"]
    rf = k.get("rf", r)
    paint = "paint"
    bb, seat = np.array([k["bb"][0], 0, k["bb"][1]]), np.array([k["seat"][0], 0, k["seat"][1]])
    hx, hz, hl = k["head"]
    head, low = np.array([B - hx, 0, hz]), np.array([B - hx + (hz - hl) * .36, 0, hl])
    rear, fr = np.array([0, 0, r]), np.array([B, 0, rf])
    tube = {"town": .016, "child": .015, "sport": .017, "cargo": .020, "electric": .024, "old": .015}[kind]
    top = seat + (bb - seat) * (.22 if kind != "child" else .25)       # where the frame ends below the saddle
    guards = kind in ("town", "old", "electric", "cargo") or (kind == "child" and a.form == 0)
    gl = ("plastic#1d1e20" if a.form else paint) if guards else None
    _wheel(d, r, rear, t, "alu" if kind != "old" else "chrome", guard=(gl, 28, 205) if gl else None)
    # frame
    d.stick(paint, bb, top, tube * .95)
    step = kind in ("town", "electric", "cargo") and a.form != 1 or kind == "child"
    if step:                                                         # a low way in
        mid = bb + (head - bb) * .5 + (0, 0, -.03 if kind != "child" else 0)
        d.tube(paint, [bb, mid + (-.03, 0, -.02), low], tube * 1.15, spline=3)
        if kind != "electric":
            a0 = bb + (top - bb) * .45
            d.tube(paint, [a0, mid + (-.05, 0, .085), head - (0, 0, .03)], tube * .9, spline=3)
    else:
        d.stick(paint, bb, low, tube * 1.1)
        d.stick(paint, top, head - (0, 0, .03), tube)
    d.stick(paint, low, head, tube * 1.25)
    for s in (-1, 1):
        o = np.array([0, s * .055, 0])
        d.stick(paint, bb + o * .5, rear + o, tube * .60)
        d.stick(paint, top + o * .3, rear + o, tube * .50)
    if d.close and kind != "sport":                                  # where the tubes meet
        for p, q in ((top, .020), (head, .023), (low, .023)):
            d.stick(paint, p - (0, 0, .012), p + (0, 0, .012), q)
    if kind == "electric":
        with d.at(bb + (low - bb) * .52 + (-.012, 0, .035), ry=-math.degrees(math.atan2((low - bb)[2], (low - bb)[0]))):
            d.soft("plastic#1b1c1e", (.36, .062, .075), r=.02)
        d.turned("plastic#26282b", [(0, -.05), (.075, -.05), (.082, -.03), (.082, .03), (.075, .05), (0, .05)], bb, axis="y")
    # cranks, chain
    ph = a.rnd.uniform(0, 360)
    for s in (-1, 1):
        e = bb + (.165 * (.75 if kind == "child" else 1)) * np.array([math.cos(math.radians(ph + 90 * (s + 1))), 0, math.sin(math.radians(ph + 90 * (s + 1)))])
        d.stick("steel" if kind == "old" else "alu", bb + (0, s * .065, 0), e + (0, s * .075, 0), .009, .007)
        d.box("plastic#1d1e20", (.095, .085, .022), e + (0, s * .125, 0), r=.005)
    d.stick("steel", bb - (0, .065, 0), bb + (0, .065, 0), .016)
    if not d.far:
        cr, sr = (.085, .036) if kind != "sport" else (.095, .042)
        if kind in ("town", "old", "electric", "cargo"):             # a chain case
            v = rear - bb
            u = v / np.linalg.norm(v)
            n = np.array([-u[2], 0, u[0]])
            o = [bb + (cr + .014) * (math.cos(q) * u + math.sin(q) * n) for q in np.linspace(-math.pi * .5, -math.pi * 1.5, 13)]
            o += [rear + (sr + .016) * (math.cos(q) * u + math.sin(q) * n) for q in np.linspace(math.pi * .5, -math.pi * .5, 9)]
            d.plate("plastic#1d1e20" if a.form else paint, [(p[0], p[2]) for p in o], .022, (0, -.052, 0), "front", bevel=.004)
        else:
            d.turned("steel", [(cr * .8, -.0015), (cr, -.0015), (cr, .0015), (cr * .8, .0015)], bb - (0, .048, 0), axis="y", closed=True)
            d.turned("steel", [(0, -.010), (sr, -.010), (sr, .010), (0, .010)], rear - (0, .045, 0), axis="y")
            for s in (-1, 1):
                d.stick("steel", bb + (0, -.048, s * cr), rear + (0, -.045, s * sr), .004, n=4)
    # saddle
    d.stick("alu", top, seat - (0, 0, .03), .0135)
    sl = .27 if kind != "child" else .21
    wide = {"sport": .068, "old": .10}.get(kind, .09)
    x = np.linspace(-.40, .60, d.n(17, 9, 3)) * sl
    sec = np.linspace(-1, 1, d.n(11, 7, 3))
    hw = wide * np.interp(x / sl, [-.40, -.25, 0, .2, .60], [.75, 1.0, .72, .32, .18])
    z = seat[2] + np.interp(x / sl, [-.4, 0, .6], [.016, 0, .002])
    P = np.stack([np.stack([np.full(len(sec), seat[0] + p), h * sec, q - .045 * np.abs(sec) ** 2.6], 1) for p, h, q in zip(x, hw, z)])
    look = "leather#5a3420" if kind == "old" else "leather#18191b"
    d.grid(look, P, .012, angle=70)
    if kind in ("old", "town") and not d.far:
        for s in (-1, 1):
            d.stick("steel", seat + (-.08, s * .045, -.075), seat + (-.08, s * .045, -.015), .013)
    # carrier and lamps
    if kind in ("town", "old", "electric"):
        z = 2 * r + .035
        for s in (-1, 0, 1):
            d.stick("steel" if kind == "old" else "paint#1d1e20", (-.24, s * .055, z), (.16, s * .055, z), .005)
        for xx in (-.24, -.04, .15):
            d.stick("steel" if kind == "old" else "paint#1d1e20", (xx, -.055, z), (xx, .055, z), .005)
        for s in (-1, 1):
            d.stick("steel" if kind == "old" else "paint#1d1e20", (-.12, s * .058, z), (0, s * .055, r), .005)
        d.box("plastic#8e1510", (.014, .075, .035), (-.25, 0, z - .025), r=.006)
        if a.form == 2:
            d.soft("cloth#2c3a30", (.30, .13, .28), (-.05, .13, z - .14), r=.04, puff=.012)
            d.soft("cloth#2c3a30", (.30, .13, .28), (-.05, -.13, z - .14), r=.04, puff=.012)
        elif a.form == 1:
            _crate(d, (-.04, 0, z + .01), .34, .26, .18)
    # front: fork, bars, wheel, turned together
    axis = head - low
    axis = axis / np.linalg.norm(axis)
    if kind == "cargo":                                              # a long nose with a box before the rider; the wheel is steered by a rod
        nose = np.array([B - .22, 0, .46])
        d.tube(paint, [low - (0, 0, .30), low + (.12, 0, -.45), nose + (-.20, 0, -.20), nose], .023, spline=3)
        d.stick(paint, bb, low - (0, 0, .30), .021)
        d.stick(paint, low, low - (0, 0, .32), .023)
        for s in (-1, 1):
            d.stick(paint, fr + (0, s * .055, 0), nose + (.02, s * .045, .03), .012)
        d.stick(paint, nose - (0, 0, .06), nose + (0, 0, .10), .022)
        _wheel(d, rf, fr, t, guard=("plastic#1d1e20", 20, 185))
        bx0, bx1 = head[0] + .10, B - .20
        with d.at(((bx0 + bx1) / 2, 0, .30)):
            _box(d, bx1 - bx0, .60, .50)
        _bars(d, k["bar"], head, 0.0, a)
        return
    pivot = head
    c, s_ = math.cos(math.radians(steer)), math.sin(math.radians(steer))
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    R = np.eye(3) + s_ * K + (1 - c) * K @ K
    with d.at(pivot, R=R):
        with d.at(-pivot):
            crown = low - axis * .02
            fork = "chrome" if kind == "old" else paint
            for s in (-1, 1):
                p = crown + (0, s * .045, 0)
                d.tube(fork, [p, p + (fr - crown) * .62 - (.012, 0, 0), fr + (0, s * .052, 0)], tube * .75, spline=3)
            d.box(fork, (.045, .10, .025), crown, r=.008)
            _wheel(d, rf, fr, t, "alu" if kind != "old" else "chrome", guard=(gl, 12, 170) if gl else None)
            _bars(d, k["bar"], head, 1.0, a, kind)
            if kind != "sport" and not d.far:
                lamp = head + (.085, 0, -.06)
                d.turned("chrome" if kind == "old" else "plastic#1b1c1e", [(0, -.04), (.022, -.035), (.034, 0), (.034, .012), (0, .012)], lamp, axis="x")
                d.turned("glass", [(0, .018), (.03, .013)], lamp, axis="x")


def _bars(d: Draw, how, head, _turned, a, kind="town"):
    z = head[2] + (.09 if how != "drop" else .045)
    x = head[0] - .03
    d.stick("alu", head, (x, 0, z), .0125)
    if how == "drop":
        for s in (-1, 1):
            d.tube("alu", [(x + .08, 0, z), (x + .08, s * .17, z), (x + .15, s * .205, z - .005), (x + .17, s * .21, z - .06), (x + .11, s * .215, z - .125), (x + .02, s * .22, z - .13)], .0115, spline=3)
            d.tube("leather#18191b", [(x + .12, s * .200, z), (x + .165, s * .208, z - .02), (x + .165, s * .211, z - .07), (x + .11, s * .215, z - .125), (x + .02, s * .22, z - .13)], .0155, spline=3)
            d.soft("rubber", (.055, .03, .06), (x + .185, s * .207, z + .01), r=.012, ry=-25)
        d.stick("alu", (x, 0, z), (x + .08, 0, z), .014)
        return
    pts = {"town": [(x + .04, 0, z), (x + .05, .12, z + .035), (x, .24, z + .075), (x - .10, .285, z + .065), (x - .17, .295, z + .06)], "flat": [(x + .05, 0, z), (x + .05, .10, z + .015), (x + .035, .20, z + .045), (x + .015, .29, z + .045)]}[how]
    k = .78 if kind == "child" else 1.0
    pts = [(p[0], p[1] * k, p[2]) for p in pts]
    for s in (-1, 1):
        q = [(p[0], s * p[1], p[2]) for p in pts]
        d.tube("chrome" if kind == "old" else "alu", q, .0115, spline=3)
        d.stick("rubber" if kind != "old" else "leather#5a3420", np.array(q[-2]) + (np.array(q[-1]) - q[-2]) * (-.1 if how == "town" else .1), np.array(q[-1]) + (np.array(q[-1]) - q[-2]) * .12, .0165)
        if not d.far:
            d.tube("steel", [np.array(q[-2]) + (.035, 0, -.01), np.array(q[-2]) + (.04, s * .04, -.03), np.array(q[-1]) + (.045, 0, -.03)], .0045)
            d.tube("rubber", [np.array(q[-2]) + (.03, 0, -.01), (x + .13, s * .08, z + .01), (head[0] + .05, s * .01, head[2] - .08)], .0028, spline=4)
    if kind != "child" and not d.far:                                # a bell
        d.ball("chrome", .024, (x + .06, .09 * k, z + .05), n=14)


def _crate(d: Draw, at, w, dep, h, look="wood#b08a58"):
    """A small open crate of slats."""
    with d.at(at):
        for i in range(3):
            z = h * (i + .5) / 3
            for s in (-1, 1):
                d.box(look, (w, .010, h / 3 - .014), (0, s * dep / 2, z))
                d.box(look, (.010, dep, h / 3 - .014), (s * w / 2, 0, z))
        for sx in (-1, 1):
            for sy in (-1, 1):
                d.stand(look, (.022, .022, h), (sx * (w / 2 - .016), sy * (dep / 2 - .016), 0))
        d.stand(look, (w, dep, .010), (0, 0, 0))


def _box(d: Draw, w, dep, h):
    """The box of a cargo bike: plywood, its front sloping."""
    def lean(P):
        P = P.copy()
        P[:, 0] += np.where(P[:, 0] > 0, .10, -.02) * (P[:, 2] + h / 2) / h
        P[:, 1] *= 1 + .10 * (P[:, 2] + h / 2) / h
        return P
    for s in (-1, 1):
        d.box("wood#c39a63", (w, .012, h), (0, s * dep / 2, h / 2), along=0, taper=lambda P, s=s: lean(P + (0, s * dep / 2, 0)) - (0, s * dep / 2, 0))
        d.box("wood#c39a63", (.012, dep, h), (s * w / 2, 0, h / 2), along=1, taper=lambda P, s=s: lean(P + (s * w / 2, 0, 0)) - (s * w / 2, 0, 0))
    d.box("wood#c39a63", (w, dep, .015), (0, 0, .01))
    d.box("wood#c39a63", (.14, dep * .94, .02), (-w * .18, 0, h * .48))
    for s in (-1, 1):
        d.box("alu", (w + .06, .022, .018), (.035, s * dep * .553, h), r=.004)


def _bike(d: Draw, a):
    kind, pose = a["kind"], a["pose"]
    L = _size(kind)
    k = KINDS[kind]
    x0 = -L / 2 + k["r"] + .025
    if pose == "lie":                                                # on its side, held off the ground by a pedal, the bar and the wheel
        with d.laid(80, (x0, k["seat"][1] / 2, 0)):
            draw_bike(d, kind, a, 24)
        return
    if pose == "lean":                                               # against a wall: the bar or the saddle touches it
        # Solve contacts in bike coordinates, also when part of a larger drawing.
        bike = Draw(d.level, a)
        bike.tint = d.tint
        with bike.at((x0, 0, 0), rx=-8):
            draw_bike(bike, kind, a, a.rnd.uniform(-6, 10))
        # The steering changes the front contact. Pitch the whole rigid bike
        # about Y until both tyre minima share a plane, then touch the wall.
        rows = bike.rows
        vertices = np.concatenate([v for _, v, *_ in rows])
        tyres = vertices[vertices[:, 2] < .1]
        slope = 0.
        wheels = (tyres[tyres[:, 0] < 0], tyres[tyres[:, 0] > 0])
        for _ in range(3):
            rear, front = (v[np.argmin(v[:, 2] - slope * v[:, 0])] for v in wheels)
            slope = (front[2] - rear[2]) / (front[0] - rear[0])
        pitch = _turn(ry=math.degrees(math.atan(slope)))
        # Far discards small parts such as a grip. Use the retained contact.
        back = (bike.arrays()["V"] if d.far else vertices)[:, 1].max()
        offset = (0, a.d / 2 - back, -(tyres @ pitch[2]).min())
        rotation = d.R @ pitch
        translation = d.t + d.R @ offset
        for _, v, normals, *_ in rows:
            v[:] = v @ rotation.T + translation
            normals[:] = normals @ rotation.T
        d.rows.extend(rows)
        return
    with d.at((x0, 0, 0), rx=6 if kind != "cargo" else 0):           # on its stand
        draw_bike(d, kind, a, 14 if kind != "cargo" else 0)
        x = k["bb"][0] - .12
        if kind == "cargo":
            for s in (-1, 1):
                d.stick("steel", (x + .5, s * .06, .26), (x + .42, s * .20, .012), .010)
        else:
            d.stick("alu", (x, -.03, k["bb"][1] - .01), (x - .06, -.135, .02), .009)


def _bike_fits(a):
    return {**a, "size": (round(_size(a["kind"]), 2), round({"stand": .62, "lean": .62, "lie": KINDS[a["kind"]]["seat"][1] + .22}[a["pose"]], 2), a["size"][2])}


def _bike_outline(a):
    # The near grip can project past the tyres, especially on the cargo bike.
    extra = (.13 if a["kind"] == "cargo" else .05) if a["pose"] == "lean" else 0.
    return oblong(a.w, a.d + extra, 0, -extra / 2)


def _bike_tall(a):
    k = KINDS[a["kind"]]
    return round({"stand": max(k["seat"][1] + .04, k["head"][1] + .18), "lean": max(k["seat"][1] + .04, k["head"][1] + .18), "lie": .62 if a["kind"] != "child" else .52}[a["pose"]], 2)


def _bike_flat(d: Draw, kind, colour):
    """A bike among many, for Far: its wheels and frame as flat strips."""
    k = KINDS[kind]
    for x in (0, k["base"]):
        q = np.linspace(0, 2 * math.pi, 9)
        ring = np.stack([np.cos(q), 0 * q, np.sin(q)], 1)
        c = np.array([x, 0, k["r"]])
        V = np.concatenate([c + ring * k["r"], c + ring * (k["r"] - .06)])
        i = np.arange(8)
        d.put("rubber", V, np.tile([0, -1.0, 0], (18, 1)), np.concatenate([np.stack([i, i + 1, i + 10], 1), np.stack([i, i + 10, i + 9], 1)]))
    bb, seat, head = (k["bb"][0], k["bb"][1]), k["seat"], (k["base"] - k["head"][0], k["head"][1])
    for a, b in ((bb, seat), (bb, head), ((0, k["r"]), bb), ((k["base"], k["r"]), (head[0] - .04, head[1] + .12))):
        u = np.array([b[0] - a[0], b[1] - a[1]]) / math.hypot(b[0] - a[0], b[1] - a[1]) * .022
        d.put("paint" + colour, [(a[0] - u[1], 0, a[1] + u[0]), (a[0] + u[1], 0, a[1] - u[0]), (b[0] + u[1], 0, b[1] - u[0]), (b[0] - u[1], 0, b[1] + u[0])], [(0, -1.0, 0)] * 4, [(0, 1, 2), (0, 2, 3)])
    d.put("paint" + colour, [(head[0] - .1, s * .28, head[1] + .12 + z) for s, z in ((-1, 0), (1, 0), (1, .04), (-1, .04))], [(1.0, 0, 0)] * 4, [(0, 1, 2), (0, 2, 3)])


def _in_rack(i, form):
    return ("town", "child", "sport", "old")[(i // 2 + form) % 4]


def _rack(d: Draw, a):
    w, dep = a.w, a.d
    n = max(2, round(w / .38))
    if a["style"] == "hoops":                                        # steel hoops, one for two bikes
        n = max(1, round(w / .85))
        for i in range(n):
            x = -w / 2 + (i + .5) * w / n
            d.tube("zinc", [(x, -.36, 0), (x, -.36, .68), (x, -.24, .80), (x, .24, .80), (x, .36, .68), (x, .36, 0)], .024, n=d.n(18, 10, 4), spline=0)
            for y in (-.36, .36):
                d.turned("zinc", [(0, 0), (.06, 0), (.06, .006), (0, .006)], (x, y, 0))
        return
    for y, z in ((-dep / 2 + .02, .02), (dep / 2 - .02, .02), (dep / 2 - .02, .34)):
        d.stick("zinc", (-w / 2, y, z), (w / 2, y, z), .015)
    for i in range(n):
        for s in (-.032, .032):
            x = -w / 2 + (i + .5) * w / n + s
            hi = .34 if i % 2 else .22
            d.tube("zinc", [(x, -dep / 2 + .02, .02), (x, -dep / 2 + .06, hi), (x, 0, hi + .10), (x, dep / 2 - .06, hi + .02), (x, dep / 2 - .02, .02)], .007, spline=2, n=d.n(8, 5, 3))
    if a["bikes"] == "yes":
        for i in range(0, n, 2):
            kind = _in_rack(i, a.form)
            with d.at((-w / 2 + (i + .5) * w / n, -.36, 0), rz=90, rx=0):
                if d.far:
                    with d.at((-_size(kind) / 2 + KINDS[kind]["r"] + .025, 0, 0), rx=6):
                        _bike_flat(d, kind, ("#22252a", "#a8261d", "#8f9494", "#25422f")[(i // 2 + a.form) % 4])
                else:
                    d.other("bike", (0, 0, 0), kind=kind, pose="stand", number=i)


def _shelter(d: Draw, a):
    w, dep, h = a.w, a.d, a.h
    p = .07
    for x in np.linspace(-w / 2 + p, w / 2 - p, max(2, round(w / 1.6) + 1)):
        d.stand("paint", (p, p, h - .16), (x, dep / 2 - p, 0))
        d.stand("paint", (p, p, h - .04), (x, -dep / 2 + p + .10, 0)) if a.form else None
        t = np.linspace(0, 1, 9)
        d.tube("paint", np.stack([np.full(9, x), dep / 2 - p - (dep - .08) * t, h - .16 + .10 * np.sin(t * math.pi * .55) + .03 * t], 1), .028, n=d.n(10, 6, 3))
    t = np.linspace(-.04, 1.03, d.n(25, 13, 4))
    d.bent("milk", w + .10, np.stack([dep / 2 - p - (dep - .08) * t, h - .12 + .10 * np.sin(np.clip(t, 0, 1.1) * math.pi * .55) + .03 * t], 1), thick=.010)
    d.ribbed("milk", w, h - .5, (0, dep / 2 - .02, .25), pitch=.076, depth=.018)
    for z in (.25, h - .30):
        d.box("paint", (w, .03, .04), (0, dep / 2 - .045, z))
    with d.at((0, .12, 0)):
        d.other("bike_rack", (0, 0, 0), size=(min(w - .3, 3.8), .5), bikes=a["bikes"])


THINGS = (
    Thing("bike", "Bike", _bike, (1.85, .62, 1.08), choices={"kind": tuple(KINDS), "pose": ("lean", "stand", "lie")}, forms=3, fits=_bike_fits, outline=_bike_outline, tall=_bike_tall, group="middle",
          colours=lambda a: {"town": ("black", "navy", "dark_green", "light_blue", "cream", "red"), "child": ("red", "pink", "blue", "lime", "orange", "teal"), "sport": ("white", "red", "anthracite", "blue", "yellow"),
                             "cargo": ("black", "dark_green", "light_grey", "teal"), "electric": ("anthracite", "black", "grey", "sage"), "old": ("black", "dark_red", "dark_green", "brown")}[a["kind"]],
          at_wall=lambda a: "lean" if a["pose"] == "lean" else "free"),
    Thing("bike_rack", "Bike rack", _rack, (1.9, .5, .8), least=(.8, .4), most=(4.6, .6), choices={"style": ("rail", "hoops"), "bikes": ("no", "yes")}, forms=4, colours=("grey",), on="hard", group="large",
          at_wall="may", outline=lambda a: oblong(a.w, a.d) if a["bikes"] == "no" or a["style"] == "hoops" else oblong(a.w + .5, 1.95, 0, -.36), free=lambda a: [oblong(a.w, 1.9, 0, -a.d / 2 - .95)],
          tall=lambda a: .82 if a["style"] == "hoops" else .46 if a["bikes"] == "no" else max(_bike_tall({"kind": _in_rack(i, a.form), "pose": "stand"}) for i in range(0, max(2, round(a.w / .38)), 2))),
    Thing("bike_shelter", "Bike shelter", _shelter, (3.2, 2.0, 2.2), least=(1.8, 1.6, 2.0), most=(6.0, 2.4, 2.5), step=.2, choices={"bikes": ("yes", "no")}, forms=2, colours=("anthracite", "dark_green", "grey"), on="hard",
          at_wall="back", group="large", free=lambda a: [oblong(a.w, 1.6, 0, -a.d / 2 - .8)], outline=lambda a: oblong(a.w, a.d + .25, 0, -.12)),
)
