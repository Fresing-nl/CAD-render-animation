"""Task 0857d: invented mechanisms for ``core/loops.py``, and the exact formulas they are checked with (written apart from the
solver: circles, spheres, one-angle equations). Metres and radians."""

import math

import numpy as np

from fresing_render.core.loops import Ball, Joint, Loops, OnLine, OnPlane, Rod

X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def wrap(a):
    return math.remainder(a, 2.0 * math.pi)


def turn(d, v):
    """The turn by v about d (Rodrigues); v may be an array of moments."""
    d, v = np.asarray(d, float) / np.linalg.norm(d), np.asarray(v, float)
    K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]])
    return np.eye(3) + np.sin(v)[..., None, None] * K + (1 - np.cos(v))[..., None, None] * (K @ K)


def _root(A, B, C, side):
    """A cos x + B sin x = C, the answer on one side (+1 / -1)."""
    return np.arctan2(B, A) + side * np.arccos(C / np.hypot(A, B))


# -- flat ring of four bars, slider-crank ----------------------------------------------------------------------------------

def fourbar(ground=0.30, crank=0.08, coupler=0.25, rocker=0.20, at=0.6, part=True, shift=(0.0, 0.0, 0.0)):
    """In the x-y plane; ``at`` = the crank's angle as drawn. ``part``: the coupler is a part of its own (a joint and a pin),
    else a rod."""
    s = np.asarray(shift, float)
    A = np.array([crank * math.cos(at), crank * math.sin(at), 0.0])
    b = fourbar_exact(ground, crank, coupler, rocker, at)[0]
    B = np.array([ground + rocker * math.cos(b), rocker * math.sin(b), 0.0])
    J = [Joint("Crank", "turn", "", tuple(s), Z), Joint("Rocker", "turn", "", tuple(s + [ground, 0, 0]), Z, free=True)]
    if not part:
        return Loops(J, [Rod("Coupler", "Crank", tuple(s + A), "Rocker", tuple(s + B))])
    J.insert(1, Joint("Coupler", "turn", "Crank", tuple(s + A), Z, free=True))
    return Loops(J, [OnLine("Pin", "Coupler", tuple(s + B), "Rocker", Z)])


def fourbar_exact(ground, crank, coupler, rocker, a, side=1):
    """(the rocker's angle, the coupler's) from the two circles that meet in the pin (Freudenstein's equation)."""
    A = np.array([crank * math.cos(a), crank * math.sin(a)])
    d = np.array([ground, 0.0]) - A
    D = math.hypot(*d)
    x = (coupler ** 2 - rocker ** 2 + D * D) / (2 * D)
    h = side * math.sqrt(coupler ** 2 - x * x)
    B = A + x * d / D + h * np.array([-d[1], d[0]]) / D
    return math.atan2(B[1], B[0] - ground), math.atan2(B[1] - A[1], B[0] - A[0])


def slidercrank(r=0.05, rod=0.16, off=0.01, at=0.4, drive="Crank", part=True):
    """The piston runs along x at y = off."""
    A = (r * math.cos(at), r * math.sin(at), 0.0)
    P = (piston(r, rod, off, at), off, 0.0)
    J = [Joint("Crank", "turn", "", (0, 0, 0), Z, free=drive != "Crank"),
         Joint("Piston", "slide", "", P, X, free=drive != "Piston")]
    if not part:
        return Loops(J, [Rod("Rod", "Crank", A, "Piston", P)])
    return Loops([*J, Joint("Rod", "turn", "Crank", A, Z, free=True)], [OnLine("Wrist pin", "Rod", P, "Piston", Z)])


def piston(r, rod, off, a):
    return r * np.cos(a) + np.sqrt(rod ** 2 - (off - r * np.sin(a)) ** 2)


# -- swashplate --------------------------------------------------------------------------------------------------------------

def _polar(r, deg, z):
    a = math.radians(deg)
    return np.array([r * math.cos(a), r * math.sin(a), z])


def swash_shape(blades=4):
    """Study 0808's invented swashplate."""
    az = [360.0 / blades * k for k in range(blades)]
    R = [turn(Z, math.radians(a)) for a in az]
    return dict(centre=np.array([0, 0, 0.4]), pin=np.array([-0.352, 0, 0.4]), hub=np.array([0, 0, 0.9]), horn=0.15,
                link_a=[r @ [0.24, 0.15, 0.45] for r in R], link_b=[r @ [0.24, 0.15, 0.9] for r in R],
                feather=[r @ [1.0, 0, 0] for r in R], sc_ring=_polar(0.205, 135, 0.45), sc_elbow=_polar(0.330, 135, 0.64),
                sc_hub=_polar(0.120, 135, 0.80), sc_axis=_polar(1, 225, 0))


def swashplate(g=None):
    """Given: Height, Tilt X, Tilt Y, Rotor. Worked out: two rings, the scissor, the blades."""
    g = g or swash_shape()
    c = g["centre"]
    J = [Joint("Height", "slide", "", c, Z), Joint("Tilt X", "turn", "Height", c, X), Joint("Tilt Y", "turn", "Tilt X", c, Y),
         Joint("Ring twist", "turn", "Tilt Y", c, Z, free=True), Joint("Ring turn", "turn", "Ring twist", c, Z, free=True),
         Joint("Rotor", "turn", "", c, Z), Joint("Scissor upper", "turn", "Rotor", g["sc_hub"], g["sc_axis"], free=True),
         Joint("Scissor lower", "turn", "Scissor upper", g["sc_elbow"], g["sc_axis"], free=True)]
    J += [Joint(f"Blade {k + 1}", "turn", "Rotor", g["hub"], f, free=True) for k, f in enumerate(g["feather"])]
    T = [OnPlane("Slot pin", "Ring twist", g["pin"], "", Y), Ball("Scissor ball", "Scissor lower", g["sc_ring"], "Ring turn")]
    T += [Rod(f"Pitch link {k + 1}", "Ring turn", a, f"Blade {k + 1}", b)
          for k, (a, b) in enumerate(zip(g["link_a"], g["link_b"]))]
    return Loops(J, T)


def swash_exact(g, height, tilt_x, tilt_y, rotor):
    """{joint: values} for all moments at once: one-angle equations only (study 0808, ``closed.py``)."""
    c = g["centre"]
    h, tx, ty, ps = np.broadcast_arrays(*[np.atleast_1d(np.asarray(x, float)) for x in (height, tilt_x, tilt_y, rotor)])
    w = np.vectorize(wrap)
    R = turn(X, tx) @ turn(Y, ty)
    y, z = np.array(Y), np.array(Z)
    p = g["pin"] - c                                           # the pin stays in the plane y = 0
    tw = w(np.arctan2(-(R @ p) @ y, (R @ np.cross(z, p)) @ y))
    tw = np.where(np.abs(tw) > np.pi / 2, w(tw + np.pi), tw)
    s = g["sc_ring"] - c                                       # the scissor's ball stays in the hub's plane
    n = turn(Z, ps) @ g["sc_axis"]
    sz, sr = np.array([0, 0, s[2]]), np.array([s[0], s[1], 0])
    Q = R @ turn(Z, tw)

    def dot(v):
        return np.einsum("fi,fi->f", Q @ v, n)
    A, B, C = dot(sr), dot(np.cross(z, sr)), -dot(sz)
    r1, r2 = _root(A, B, C, 1), _root(A, B, C, -1)
    ring = np.where(np.abs(w(r1 - ps)) < np.abs(w(r2 - ps)), r1, r2)
    out = {"Ring twist": tw, "Ring turn": ps + w(ring - ps)}
    S, up, o = Q @ turn(Z, ring), np.stack([0 * h, 0 * h, h], -1), g["hub"]
    for k, f in enumerate(g["feather"]):
        la, lb = g["link_a"][k], g["link_b"][k]
        x = np.einsum("fij,j->fi", S, la - c) + c + up - o     # the ring's ball seen from the hub
        x = np.einsum("fji,fj->fi", turn(Z, ps), x)
        q = lb - o
        q0, q1, q2 = f * (q @ f), q - f * (q @ f), np.cross(f, q)
        L2 = (la - lb) @ (la - lb)
        C = (np.einsum("fi,fi->f", x, x) + q @ q - L2) / 2 - x @ q0
        a = la - o
        cad = _root(a @ q1, a @ q2, (a @ a + q @ q - L2) / 2 - a @ q0, 1)
        out[f"Blade {k + 1}"] = w(_root(x @ q1, x @ q2, C, 1 if abs(wrap(cad)) < 1e-6 else -1))
    return out


# -- platform on six cylinders ------------------------------------------------------------------------------------------------

SIX = ("Shift X", "Shift Y", "Height", "Turn", "Tilt Y", "Tilt X")


def hexapod_points(low=1.0, high=0.7, height=1.2):
    A = [_polar(low, 60 * (k // 2 * 2) + (8 if k % 2 else -8), 0) for k in range(6)]
    B = [_polar(high, 60 * (k // 2 * 2) + (52 if k % 2 else -52), height) for k in range(6)]
    return np.array(A), np.array(B), np.array([0, 0, height])


def hexapod(lengths="free", shape=None, lo=-math.inf, hi=math.inf):
    """``lengths`` "free": the platform's place is given, the strokes are worked out; "given": the other way round."""
    A, B, c = shape or hexapod_points()
    f = lengths == "given"
    J, on = [], ""
    for n, kind, d in zip(SIX, ("slide",) * 3 + ("turn",) * 3, (X, Y, Z, Z, Y, X)):
        J.append(Joint(n, kind, on, c, d, free=f))
        on = n
    return Loops(J, [Rod(f"Cylinder {k + 1}", "", a, on, b, reach=lengths, lo=lo, hi=hi) for k, (a, b) in enumerate(zip(A, B))])


def hexapod_exact(shape, x):
    """The six strokes for the platform's place x (in the order of ``SIX``)."""
    A, B, c = shape
    R = turn(Z, x[3]) @ turn(Y, x[4]) @ turn(X, x[5])
    return np.linalg.norm((B - c) @ R.T + c + x[:3] - A, axis=1) - np.linalg.norm(B - A, axis=1)


# -- delta robot ----------------------------------------------------------------------------------------------------------------

DELTA = dict(base=0.20, arm=0.25, fore=0.55, plate=0.05, half=0.04)


def _delta_arm(k, a, g):
    """(shoulder, elbow, outward, sideways) of arm k at the angle a below level."""
    out, side = _polar(1, 120 * k, 0), _polar(1, 120 * k + 90, 0)
    S = g["base"] * out
    return S, S + g["arm"] * (math.cos(a) * out - math.sin(a) * np.array(Z)), out, side


def delta(at=0.3, level=False, g=DELTA):
    """Three driven arms, six rods in three pairs, a small plate. ``level`` False: the plate is free in all six ways (it is the
    pairs that keep it level); True: it only slides, one rod an arm."""
    p = delta_exact([at] * 3, g)
    J, on = [], ""
    for n, kind, d in zip(SIX[:3] if level else SIX, ("slide",) * 3 + ("turn",) * 3, (X, Y, Z, Z, Y, X)):
        J.append(Joint(n, kind, on, p, d, free=True))
        on = n
    T = []
    for k in range(3):
        S, E, out, side = _delta_arm(k, at, g)
        J.append(Joint(f"Arm {k + 1}", "turn", "", S, side))   # (about "sideways" a positive turn lowers the arm)
        for i, s in enumerate((0.0,) if level else (-g["half"], g["half"])):
            T.append(Rod(f"Rod {k + 1}{'' if level else 'ab'[i]}", f"Arm {k + 1}", E + s * side, on,
                         p + g["plate"] * out + s * side))
    return Loops(J, T)


def delta_exact(angles, g=DELTA):
    """The plate's middle: where three balls round the elbows (moved in by the plate's size) meet, the lower point."""
    C = []
    for k, a in enumerate(angles):
        _S, E, out, _side = _delta_arm(k, a, g)
        C.append(E - g["plate"] * out)
    ex = (C[1] - C[0]) / np.linalg.norm(C[1] - C[0])
    i = ex @ (C[2] - C[0])
    ey = C[2] - C[0] - i * ex
    ey /= np.linalg.norm(ey)
    ez = np.cross(ex, ey)
    d, j = np.linalg.norm(C[1] - C[0]), ey @ (C[2] - C[0])
    x = d / 2
    y = (i * i + j * j) / (2 * j) - i / j * x
    h = math.sqrt(g["fore"] ** 2 - x * x - y * y)
    both = [C[0] + x * ex + y * ey + s * h * ez for s in (1, -1)]
    return min(both, key=lambda p: p[2])
