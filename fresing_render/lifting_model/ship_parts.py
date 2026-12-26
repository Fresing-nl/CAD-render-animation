"""Pieces the ships' cranes share (task 0858c): the pedestal's rings and rails, forks round a pin, hydraulic cylinders with
their pipes and hoses, the head with its sheaves. Drawn as the twelve cranes' (0807's kit: ``details``, ``extras``, ``hooks``):
every part one closed solid, no part inside another."""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K
from . import details as D
from . import extras as X
from . import hooks as H

WHITE = K.CAB_WHITE
GALV = (0.62, 0.64, 0.65)
Y = (0.0, 1.0, 0.0)
Z = (0.0, 0.0, 1.0)


def about_z(deg: float) -> np.ndarray:
    return g.Rot(Z, deg)


def standing(angle: float) -> np.ndarray:
    """A frame for ``prism``: its x runs outwards at ``angle`` round the z axis, its y up."""
    return about_z(angle) @ g.Frame((0, 0, 0), (1, 0, 0), (0, -1, 0))


def bolts(r: float, n: int, z: float, d: float, h: float) -> list:
    """A ring of bolt heads standing on z."""
    return [g.prism(D.hex_profile(d), h, about_z(360.0 * k / n) @ g.T(r, 0, z)) for k in range(n)]


def round_rail(r: float, z: float, n: int):
    """A handrail all round a platform: two rings, a toe board, ``n`` posts (one solid)."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
    rings = [g.xform(BRepPrimAPI_MakeTorus(r, q).Shape(), g.T(0, 0, z + h)) for q, h in ((21.0, 1079.0), (16.0, 570.0))]
    posts = [g.xform(g.box(-7.0, -28.0, 0.0, 14.0, 56.0, 1079.0), about_z(360.0 * (k + 0.5) / n) @ g.T(r, 0, z)) for k in range(n)]
    return K.one(rings[0], *posts, rings[1], g.tube(r + 3.0, r - 3.0, 100.0, (0, 0, z + 8.0)))


def fork(pin, root, y: float, gap: float, t: float, r: float) -> list:
    """Two plates round a pin at (x, z), ``gap`` between them, their middle at ``y``: the outline round the pin's eye of
    radius ``r`` and the ``root`` points (x, z), which lie in the steel they stand on."""
    prof = D.convex(D.ring(r, pin) + [tuple(q) for q in root])
    return [D.across(prof, y0, y0 + t) for y0 in (y - gap / 2 - t, y + gap / 2)]


def bore(pin, r: float, half: float = 5000.0, y: float = 0.0):
    return g.cyl(r, 2 * half, (pin[0], y - half, pin[1]), Y)


def eye(fit: dict) -> dict:
    """The sizes of a cylinder's eyes: pin Ø, eye width, the fork's gap and plates."""
    br, rr = fit["barrel_r"], fit["rod_r"]
    return {"pin": 1.40 * rr, "w": 0.92 * br, "gap": 0.92 * br + 6.0, "t": max(16.0, 0.20 * br), "r": 1.40 * rr}


def eye_pin(asm: Asm, pt, y: float, fit: dict) -> None:
    e = eye(fit)
    K.put(asm, D.pin(e["pin"], e["gap"] + 2 * e["t"] + 0.5 * e["pin"])[0], g.T(pt[0], y, pt[1]))


def cylinders(root: Asm, L, word: str, color=K.BOOM_YELLOW, hose_out: float = 1.0, hoses: bool = True) -> None:
    """The two cylinders ``word`` (LUFFING, KNUCKLE, TILT): barrel with eye, gland, ports and pipe, two hoses that end at the
    lower pin's axis (so they stay whole while the cylinder turns), the rod with its piston."""
    for cy in L.cylinders:
        if not cy["name"].upper().startswith(word.split()[0]):
            continue
        side = cy["name"][-1]
        sg = 1.0 if side == "L" else -1.0
        fit, e = cy["fit"], eye(cy["fit"])
        b, r = (np.asarray(cy[k]["point"], float) for k in ("barrel_pin", "rod_pin"))
        d = K.unit(r - b)
        n = np.cross(d, Y)                                 # square to the cylinder in its plane
        if n[2] > 0:
            n = -n                                         # the pipes lie under it
        A = np.eye(4)
        A[:3, 0], A[:3, 2], A[:3, 3] = d, -n, b
        A[:3, 1] = np.cross(A[:3, 2], A[:3, 0])
        up = A[1, 1]                                       # its own y: along the model's y or against it
        br, rr, ln = fit["barrel_r"], fit["rod_r"], fit["barrel_len"]
        gl = 0.9 * br
        wall = 0.16 * br
        h0 = fit["dmin"] - fit["rod_len"] - 4.0            # the rod's end, all the way in
        x0 = 1.15 * br                                     # the tube's closed end
        ports = [g.cyl(0.16 * br, 0.42 * br, (x, 0, -0.96 * br), (0, 0, -1)) for x in (x0 + 0.35 * br, ln - gl - 0.35 * br)]
        body = K.one(D.cylinder_eye(e["pin"], e["w"], 0.88 * e["w"], x0 + 0.1 * br),
                     g.cyl(br, ln - gl - x0 + 1.0, (x0, 0, 0), (1, 0, 0)),
                     g.xform(D.cylinder_gland(2 * br, 2 * rr, gl), g.T(ln - gl, 0, 0)), *ports,
                     g.tube(br + 0.07 * br, 0.95 * br, 0.3 * br, (0.55 * ln, 0, 0), (1, 0, 0)))
        body = g.cut(body, g.cyl(br - wall, ln - gl - h0, (h0, 0, 0), (1, 0, 0)), g.cyl(1.02 * rr + 0.5, gl + 60.0, (ln - gl - 30.0, 0, 0), (1, 0, 0)))
        name = f"{word} CYLINDER BARREL {side}"
        K.put(root, Part(name, g.xform(body, A), color))
        # a pipe from the upper port back beside the lower one, then a hose each to the pin's axis
        q = 0.075 * br + 4.0
        z1 = -1.38 * br - q - 0.5
        zp = z1 - 1.2 * q
        ye = sg * up * hose_out * (e["gap"] / 2 + e["t"] + 0.45 * e["pin"])
        y1 = math.copysign(0.45 * br, ye)
        xa, xb = ln - gl - 0.35 * br, x0 + 0.95 * br
        pipe = D._rod_chain([(xa, 0, z1 + 0.5 * q), (xa, 0, zp - q), (xa - 1.2 * br, y1, zp - q), (xb, y1, zp - q)], q)
        K.put(root, Part(f"{name} HYDRAULIC PIPE", g.xform(pipe, A), GALV))
        if not hoses:
            continue
        for k, start in enumerate(((x0 + 0.35 * br, 0.0, z1 + 0.5 * q - 2.0), (xb - 2.0, y1, zp - q))):
            u = math.copysign(1.0, ye)
            ends = (-1.7 if k else 1.7) * q
            if k == 0:
                y2, z2 = ye + 5.0 * u * q, start[2] - 5.5 * q
                way = [start, (start[0], 0.0, z2), (start[0], y2, z2), (ends, y2, z2), (ends, y2, 0.0), (ends, ye, 0.0)]
            else:
                y2, z2 = ye + 8.5 * u * q, start[2]
                way = [start, (start[0] - 5.5 * q, y1, z2), (start[0] - 5.5 * q, y2, z2), (ends, y2, z2), (ends, y2, 0.0), (ends, ye, 0.0)]
            for i, p in enumerate(hose(way, 1.5 * q)):
                way = ("OUT", "IN")[k]
                K.put(root, Part(f"{name} {way} HOSE" if i == 0 else f"{name} {way} {('PORT', 'END')[i - 1]} FITTING", g.xform(p.shape, A), p.color))
    for cy in L.cylinders:
        if not cy["name"].upper().startswith(word.split()[0]):
            continue
        side, fit, e = cy["name"][-1], cy["fit"], eye(cy["fit"])
        b, r = (np.asarray(cy[k]["point"], float) for k in ("barrel_pin", "rod_pin"))
        d = K.unit(b - r)
        A = np.eye(4)
        A[:3, 0], A[:3, 1], A[:3, 2], A[:3, 3] = d, Y, np.cross(d, Y), r
        br, rr, rl = fit["barrel_r"], fit["rod_r"], fit["rod_len"]
        # (2.5 mm of play round the pin, hidden in the fork: as facets the two would cut into each other while the eye turns)
        rod = K.one(D.cylinder_eye(e["pin"] + 5.0, e["w"], 0.88 * e["w"], 2.35 * rr), g.cyl(rr, rl - 2.25 * rr, (2.25 * rr, 0, 0), (1, 0, 0)),
                    g.cyl(0.84 * br - 1.0, 0.4 * br, (rl - 0.4 * br, 0, 0), (1, 0, 0)))
        K.put(root, Part(f"{word} CYLINDER ROD {side}", g.xform(rod, A), K.CHROME))


def hose(way, d: float) -> list:
    """A hydraulic hose ``d`` thick along straight runs with round bends, a crimped fitting at both ends (straight runs and arcs: the
    clash check and the file take them far more easily than one free curve)."""
    P = [np.asarray(q, float) for q in way]
    u0, u1 = K.unit(P[1] - P[0]), K.unit(P[-1] - P[-2])
    line = [P[0] + 2.6 * d * u0, *P[1:-1], P[-1] - 2.6 * d * u1]
    seg, at = [], line[0]
    for k in range(1, len(line) - 1):
        a, b = K.unit(line[k] - line[k - 1]), K.unit(line[k + 1] - line[k])
        turn = math.acos(max(-1.0, min(1.0, float(a @ b))))
        if turn < 0.01:
            continue
        room = 0.49 * min(float(np.linalg.norm(line[k] - line[k - 1])), float(np.linalg.norm(line[k + 1] - line[k])))
        t = min(3.0 * d * math.tan(turn / 2), room)
        r = t / math.tan(turn / 2)
        s, e = line[k] - t * a, line[k] + t * b
        centre = line[k] + K.unit(b - a) * r / math.cos(turn / 2)
        seg += [K._Seg("line", at, s), K._Seg("arc", s, e, centre)]
        at = e
    seg.append(K._Seg("line", at, line[-1]))
    fit = D.hose_fitting(d)
    ends = [Part("HOSE FITTING", g.xform(fit, g.on_axis(p, u)), K.STEEL) for p, u in ((P[0], u0), (P[-1], -u1))]
    return [Part("HYDRAULIC HOSE", g.route_solid(K._Route(seg), d / 2), D.HOSE), *ends]


def sheaves(asm: Asm, spec, centre, pin_r: float) -> None:
    """The head sheaves about y round ``centre``."""
    one = Part("HEAD SHEAVE", H.sheave_shape(spec.head_r, spec.rope_d, 0.82 * spec.head_pitch, pin_r + 0.5, 6, tip=spec.head_r + 0.84 * spec.rope_d),
               K.STEEL)
    for q, m in D.upright([(one, g.T(centre[0], (k - (spec.heads - 1) / 2) * spec.head_pitch, centre[2]) @ H.ABOUT_Y) for k in range(spec.heads)]):
        K.put(asm, q, m)


def head_half(spec) -> tuple:
    """(half the room between a head's cheeks, a cheek's plate)."""
    gi = (spec.heads - 1) / 2 * spec.head_pitch + spec.dead + 3.0 * spec.rope_d + 10.0
    return gi, max(20.0, 0.075 * spec.head_r)


def load_plate(asm: Asm, text: str, w: float, h: float, x: float, z: float, y: float) -> None:
    """The rated load on both sides of a boom (its webs at ±y)."""
    for sy in (-1.0, 1.0):
        F = g.Frame((x, sy * y, z), (-sy, 0, 0), (0, sy, 0))
        for p in D.load_plate(text, w, h, 6.0, name="CRANE LOAD"):
            K.put(asm, p, F)


def lamp(asm: Asm, at, tilt: float = 0.0, turn: float = 0.0, size: float = 200.0) -> None:
    """A work lamp hung under something at ``at`` (its bracket up), shining along +x and down by ``tilt``."""
    M = g.T(at[0], at[1], at[2] - 0.10 * size) @ about_z(turn) @ g.Rot(Y, tilt) @ g.Rot((1, 0, 0), 180.0)
    for p in D.work_lamp(size):
        K.put(asm, p, M)


def cab(asm: Asm, x: float, y: float, z: float, door: float) -> tuple:
    """An operator's cab with its cooler and two lamps, its floor's rear edge at (x, y, z). (length, width, height)."""
    cl, cw, ch = 1900.0, 1300.0, 2150.0
    for p in D.cab(cl, cw, ch, WHITE, door=door):
        K.put(asm, p, g.T(x, y, z))
    zt = z + ch
    box = g.cut(D.across(D.rounded([(350.0, 0.0), (1050.0, 0.0), (1000.0, 210.0), (400.0, 210.0)], 40.0), -330.0, 330.0),
                *[g.box(980.0, -270.0, 45.0 + 32.0 * k, 90.0, 540.0, 14.0) for k in range(4)])
    K.put(asm, Part("CAB AIR CONDITIONER", box, WHITE), g.T(x, y, zt))
    for dy in (-430.0, 430.0):
        for p in D.work_lamp(180.0):
            K.put(asm, p, g.T(x + 1500.0, y + dy, zt))
    return cl, cw, ch


def mast(asm: Asm, at) -> None:
    """The red lamp, the wind meter and a camera on a head."""
    for p in X.wind_meter():
        K.put(asm, p, g.T(at[0], at[1] - 170.0, at[2]))
    for p in D.beacon(140.0, (0.75, 0.05, 0.04)):
        K.put(asm, p, g.T(at[0], at[1] + 170.0, at[2]))
