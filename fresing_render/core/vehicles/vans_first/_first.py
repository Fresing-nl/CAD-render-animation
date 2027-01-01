"""A van drawn at one size (task 0836e1), at the lengths, roofs and builds it is sold with (task 0887a). Until ``vans_new/`` has it.

- longer or shorter: the plain metal between the sliding door and the rear wheel, and behind it, gets longer (``wheel``, ``tail``)
- higher or lower: what lies above the windscreen (``above``)
- windows: dark panes laid on the side; a chassis cab: cut off behind the seats, a wall put there
"""
from __future__ import annotations

from copy import copy
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from ..kit import FRONT, Model, Part, plate, rbox, vertex_normals
from ..parts import back_line, side_line
from ..van_frame import OPEN, Mount, VanSeam
from ..van_people import _windows as W
from ..van_people._seat import lower, seats

BELOW = ("REAR AXLE", "FRONT AXLE", "EXHAUST", "SILENCER")       # the frame's own (``van_base/below.py``)
WHEEL_BOX = .24                                                  # how high the wheel boxes stand above the lowest load floor
ROW, ROW_CAB = .90, .80                                          # metres a second row takes: in a van, on a chassis


@dataclass(frozen=True)
class First:
    draw: object                        # the file's ``draw(sp, level, split)``
    wb: float                           # as it was drawn: wheelbase, rear end, height
    rear: float
    high: float
    wheel: tuple                        # from x, to x: gets longer before the rear wheel
    tail: tuple                         # … and behind it
    above: tuple                        # from z, to z: gets higher
    back: float                         # the wall behind the seats
    door: tuple                         # the sliding door: from x, to x
    sill: tuple                         # its lower and upper edge
    pane: tuple                         # side windows: lower and upper edge
    glass: tuple                        # a window in a rear door: from y, to y, from z, to z
    has_glass: bool = True              # it was drawn with windows in the rear doors


class Cut:
    """A skin that ends at the cab's back: for the far shape (made simple first, then cut: a cut one does not get simple)."""
    def __init__(self, skin, x):
        self.skin, self.x, self.normals, self.solid = skin, x, skin.normals, self

    def simplify(self, tol):
        return self.skin.solid.simplify(tol).trim_by_plane((1.0, 0.0, 0.0), self.x)


def ahead(p: Part, x0: float):
    """The part of ``p`` ahead of x0, or None."""
    d = p.V[:, 0] - x0
    inside = d[p.T] >= 0
    n = inside.sum(1)
    if not n.any():
        return None
    if (n == 3).all():
        return p
    V, N, T = [p.V], [p.N], [p.T[n == 3]]
    at = len(p.V)
    for t, ok in zip(p.T[(n == 1) | (n == 2)], inside[(n == 1) | (n == 2)]):
        k = int(np.argmax(ok)) if ok.sum() == 1 else int(np.argmin(ok))
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        q = [d[a] / (d[a] - d[j]) for j in (b, c)]
        V.append(np.array([p.V[a] + s * (p.V[j] - p.V[a]) for s, j in zip(q, (b, c))]))
        N.append(np.array([p.N[a] + s * (p.N[j] - p.N[a]) for s, j in zip(q, (b, c))]))
        T.append(np.array([[a, at, at + 1]] if ok.sum() == 1 else [[at, b, c], [at, c, at + 1]]))
        at += 2
    V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T)
    used, T = np.unique(T, return_inverse=True)
    N = N[used] / np.maximum(np.linalg.norm(N[used], axis=1, keepdims=True), 1e-9)
    return replace(p, V=V[used], N=N, T=T.reshape(-1, 3), uv=None)


def sheet(name, mat, P, N, nu, nv, lift):
    """A patch laid on the skin from a grid of its points."""
    V = P + N * lift
    q = np.arange(nu * nv).reshape(nu, nv)
    a, b, c, d = q[:-1, :-1].ravel(), q[1:, :-1].ravel(), q[1:, 1:].ravel(), q[:-1, 1:].ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    f = np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])
    T = T if f @ N[0] > 0 else T[:, ::-1]
    return Part(name, mat, V, T, vertex_normals(V, T))


def on_side(S, name, mat, x0, x1, z0, z1, lift, near, sides=(1, -1), flat=0.0):
    """A patch on the side from x0 back to x1."""
    nu, nv = (max(2, int((x0 - x1) / .12) + 2), max(2, int((z1 - z0) / .12) + 2)) if near else (2, 2)
    pts = [(x, z) for x in np.linspace(x0, x1, nu) for z in np.linspace(z0, z1, nv)]
    P, N = side_line(S, pts)
    if len(P) != len(pts) or np.abs(N[:, 1]).min() < flat:
        return []
    p = sheet(name, mat, P, N, nu, nv, lift)
    return [p if s > 0 else p.mirrored() for s in sides]


def on_back(S, name, mat, y0, y1, z0, z1, lift, near):
    nu, nv = (4, 5) if near else (2, 2)
    pts = [(y, z) for y in np.linspace(y0, y1, nu) for z in np.linspace(z0, z1, nv)]
    P, N = back_line(S, pts)
    if len(P) != len(pts):
        return []
    p = sheet(name, mat, P, N, nu, nv, lift)
    return [p, p.mirrored()]


@lru_cache(4)
def drawn(draw, level, split) -> Model:
    """As it was drawn: the same for every length and roof (it takes seconds)."""
    return draw({}, level, split)


def shape(f: First, v, seam) -> Model:
    m = drawn(f.draw, "near" if v.near else "light", v.split)
    m = replace(m, lamps=list(m.lamps), boxes=list(m.boxes), doors=dict(m.doors), skin=copy(m.skin))
    S = m.skin
    m.parts = [p for p in m.parts if not p.node.startswith("wheel") and p.name not in BELOW]
    m.axles = []
    chassis = v.form in OPEN
    if not chassis:
        doors(f, v, m, S)
        rows = windows(f, v, m, S)
    if v.wall == "none":
        m.parts = [p for p in m.parts if p.name != "BULKHEAD"]
    room = seam(v)
    if v.floor_up:
        m.parts = [p.moved(t=(0, 0, v.floor_up)) if p.name == "FLOOR" else p for p in m.parts]
    if v.form == "chassis_crew":
        second_row(f, v, m, ROW_CAB, f.sill[0] + .22)
    if chassis:
        cab_only(f, v, m, S)
    longer(f, v, m, S, chassis)
    if not chassis and v.near and rows:
        m.parts = W.glaze(m.parts, panes(f, v, m, rows), True, v.close)
    if v.form == "crew":                                                  # (after it is made longer: the wall stands where ``VanSeam.back`` says)
        second_row(f, v, m, ROW, room.floor + v.floor_up)
    if not chassis and v.near:
        load_floor(f, v, m, room)
    return m


def second_row(f, v, m, row, floor):
    move_back(f, m, row)
    if v.near:
        m.parts += seats([f.back + .02 - .32], (-.5, 0, .5), floor, v.high - .14 - floor, close=v.close)


def load_floor(f, v, m, room):
    """The floor things stand on, and the wheel boxes."""
    z, high, w, y = room.floor + v.floor_up, WHEEL_BOX - v.floor_up, room.half, room.boxes[1 if v.twin else 0]
    c, d = -v.wheelbase + room.arch - .01, -v.wheelbase - room.arch + .01
    for x0, x1, half in ((f.back, c, w), (c, d, y), (d, room.tail, w)):
        m.parts.append(rbox("LOAD FLOOR", "grey", (x0 - x1, 2 * half, .02), ((x0 + x1) / 2, 0, z - .011), 0, 0))
    y += .012
    for s in (1, -1):
        m.parts.append(rbox("WHEEL BOX", "grey", (c - d, .01, high), (-v.wheelbase, s * y, z + high / 2 - .02), 0, 0))
        m.parts.append(rbox("WHEEL BOX", "grey", (c - d, w - y, .01), (-v.wheelbase, s * (w + y) / 2, z + high - .02), 0, 0))
        m.parts += [rbox("WHEEL BOX", "grey", (.01, w - y, high), (x, s * (w + y) / 2, z + high / 2 - .02), 0, 0) for x in (c, d)]


def move_back(f, m, row):
    """The wall behind the second row, the floor up to it."""
    out = []
    for p in m.parts:
        if p.name == "BULKHEAD":
            p = p.moved(t=(-row, 0, 0))
        elif p.name == "FLOOR":
            V = p.V.copy()
            V[V[:, 0] < f.back + .1, 0] -= row
            p = replace(p, V=V)
        out.append(p)
    m.parts = out


def doors(f, v, m, S):
    out = []
    for p in m.parts:
        if p.name in ("REAR GLASS", "REAR GLASS EDGE") and v.rear_doors == "doors":
            p = replace(p, mat="body", zone=2)
        if p.name == "DOOR RAIL" and v.side_door == "none":
            p = replace(p, mat="body")
        out.append(p)
    if v.side_door == "both":                                              # the lines of the same door on the left
        (a, b), (z0, z1), w = f.door, f.sill, .010
        for x0, x1, lo, hi in ((a, a - w, z0, z1), (b + w, b, z0, z1), (a, b, z0, z0 + w), (a, b, z1 - w, z1), (b, b - .75, (z0 + z1) / 2 - .13, (z0 + z1) / 2 - .10)):
            out += on_side(S, "DOOR LINE", "black", x0, x1, lo, hi, .002, v.near, (1,))
    if v.rear_doors != "doors" and not f.has_glass:
        out += on_back(S, "REAR GLASS", "frit", *f.glass, .004, v.near)
    m.parts = out


def windows(f, v, m, S):
    """Where side windows go: [(from x, to x)] as drawn, as far back as the side is flat and nothing is cut into it. From far they are dark patches."""
    rows = [(f.door[0] - .10, f.door[1] + .10)] if v.form in ("crew", "half", "glazed") else []
    if v.form == "glazed" and f.door[1] - .10 - (f.rear + .24) > .35:
        rows.append((f.door[1] - .08, f.rear + .24))
    out = []
    for x0, x1 in rows:
        while x0 - x1 > .35:
            got = on_side(S, "SIDE GLASS", "frit", x0, x1, *f.pane, .010, v.near, flat=.90)
            if got:
                m.parts += [] if v.near else got
                out.append((x0, x1))
                break
            x1 += .06
    return out


def panes(f, v, m, rows):
    """The real windows on the van as long as it is now (0887g): the one in the door may slide."""
    place = m.warp or (lambda P: np.asarray(P, float))
    out = []
    for k, (a, b) in enumerate(rows):
        a, b = (float(place([(x, 0, f.pane[0])])[0][0]) for x in (a, b))
        for x0, x1 in W.row(a, b):
            o = W.pane_outline(x0, x1, *f.pane)
            out += [W.Window(o, s, "slide" if v.vents == "slide" and k == 0 else "fixed", W.TINTS[v.glass or "clear"]) for s in (1, -1)]
    return out


def cab_only(f, v, m, S):
    x = f.back - .03 - (ROW_CAB if v.form == "chassis_crew" else 0)
    m.parts = [q for q in (ahead(p, x) for p in m.parts if p.name not in ("SLIDING DOOR EDGE",)) if q is not None]
    if v.form == "chassis_crew":
        m.parts += on_side(S, "SIDE GLASS", "frit", f.back - .10, x + .08, *f.pane, .010, v.near)
    loops = S.solid.rotate((0.0, -90.0, 0.0)).slice(x + .002).to_polygons()             # (x, y, z) -> (-z, y, x)
    o = max((np.asarray(q)[:, ::-1] * [1, -1] for q in loops), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
    area = .5 * np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1))
    m.parts.append(plate("CAB BACK", "body", o if area > 0 else o[::-1], FRONT, x, x + .012))
    m.lamps = [q for q in m.lamps if q.at[0] > x]
    m.logo = []
    m.skin = Cut(S, x)


def longer(f, v, m, S, chassis):
    a = 0.0 if chassis else f.wb - v.wheelbase                             # (negative: longer)
    b = 0.0 if chassis else (v.rear - f.rear) - a
    c = v.high - f.high
    if not chassis:
        m.skin = S
    if abs(a) + abs(b) + abs(c) < 1e-6:
        return
    (w0, w1), (t0, t1), (z0, z1) = f.wheel, f.tail, f.above

    def place(P):
        P = np.array(P, float)
        x, z = P[:, 0].copy(), P[:, 2].copy()
        P[:, 0] += a * np.clip((w0 - x) / (w0 - w1), 0, 1) + b * np.clip((t0 - x) / (t0 - t1), 0, 1)
        P[:, 2] += c * np.clip((z - z0) / (z1 - z0), 0, 1)
        return P
    for k, p in enumerate(m.parts):
        x, z = p.V[:, 0], p.V[:, 2]
        N = p.N.copy()
        N[(x < w0) & (x > w1), 0] /= 1 - a / (w0 - w1)
        N[(x < t0) & (x > t1), 0] /= 1 - b / (t0 - t1)
        N[(z > z0) & (z < z1), 2] /= 1 + c / (z1 - z0)
        m.parts[k] = replace(p, V=place(p.V), N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9))

    def one(q):
        return tuple(place(np.array([q]))[0].tolist())
    m.lamps = [replace(q, at=one(q.at)) for q in m.lamps]
    m.logo = [(s, one((x, 0, z))[0], z, w, h, y) for s, x, z, w, h, y in m.logo]
    m.skin.warp = m.warp = place




def seam_of(f: First, front, width, floor, frame, half, half_top, roof, roof_half, boxes, arch=.46, ceiling=.08, cab=(0.0, 0.0), sit=()):
    """``seam(v)`` of a type drawn like this. ``frame`` = a chassis' upper edge; ``roof`` = x from where back the roof is flat, ``cab`` = the same on
    a chassis with a short cab, and how much lower the roof lies there; ``sit`` = (seats' x, (y, …), cab floor, (steering wheel: x, y, z, lean)) as in ``van_body.inside``."""
    def seam(v):
        chassis = v.form in OPEN
        back = f.back - .03 - {"crew": ROW, "chassis_crew": ROW_CAB}.get(v.form, 0)
        end = v.rear if not chassis else back - .20
        row = {"crew": (back + .63, floor + v.floor_up), "chassis_crew": (back + .53, f.sill[0] + .22)}.get(v.form)
        who = {} if not sit else dict(driver=(round(sit[0] - .10, 3), sit[1][0], round(sit[2] + .425, 3)), beside=tuple(sit[1][1:]), wheel=(*sit[3], .19))
        if row:
            who["second"] = (round(row[0] - .10, 3), (-.5, 0.0, .5), round(row[1] + .012 + .452 - lower(v.high - .14 - row[1]), 3))
        return VanSeam(front=front, width=width, back=round(back, 4), floor=frame - (.12 if v.form == "platform" else 0) if chassis else floor, half=half, half_top=half_top, tail=round(end + .13, 4),
                       ceiling=ceiling, side=f.door, boxes=boxes, arch=arch, top=(roof, round(end + .30, 4), roof_half) if not chassis else (cab[0] if v.form != "chassis_crew" else roof, round(back + .05, 4), roof_half),
                       dip=cab[1] if v.form in ("chassis", "platform") else 0.0,
                       mounts={"bumper": Mount((front, 0.0, .55), (1.0, 0.0, 0.0), width / 2 - .1, .25)}, **who)
    return seam
