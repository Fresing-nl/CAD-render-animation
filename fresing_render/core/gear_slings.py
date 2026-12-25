"""The legs of a sling as they are really made (task 0825b) – plain Python + NumPy, no Blender.

``core/lifting_hook`` (a leg between two bars) and ``core/lifting_shapes`` (the same leg by itself, for a picture) build
their legs from these pieces, made with 0825a's kit (``core/gear_hardware``):

* **wire rope**: one tube from its dead end round the eye, through the ferrule and down to the other eye, with the point
  attribute ``fr_cable`` (``blender/cable_looks``): the look draws the six strands and their lay; a **thimble** in the
  eye (a grooved shell), the pressed **ferrule**;
* **chain**: the **coupling link** (two forged halves, a pin and its bush), the **shortening claw** of a set of two legs
  and more, the set's **tag** on its master link.

Sizes in rope or chain diameters ``d`` and where they come from: ``tasks/0825/SIZES.md``. Invented forms, no maker's.
"""

from __future__ import annotations

import math

import numpy as np

from . import gear_hardware as HW
from . import lifting_shapes as SH

NEAR, FAR = HW.NEAR, HW.FAR
CABLE = "fr_cable"                 # ``blender/cable_looks.ATTR``: (cos, sin, metres along) per point
LAY = 6.5                          # x d: one turn of a strand round the rope

# a wire rope's eye, in rope diameters (DIN 6899 B's thimble, EN 13411-3's ferrule)
THIMBLE = 1.25                     # the thimble's inside radius
WALL = 0.27                        # its wall under the rope
GROOVE = 0.52                      # its groove's radius: the rope lies in it
WIDE = 0.75                        # half its width
POINT = math.radians(25.0)         # half the angle its two arms come together at
PAIR = 0.45                        # the two ropes in the ferrule: each one's middle off the leg's
FERRULE, FERRULE_R = 4.0, 1.05     # the pressed ferrule's length and radius
FERRULE_MIN = 1.6                  # the shortest one drawn (a leg with hardly any room)
STUB = 0.35                        # the rope's dead end out of the ferrule


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / max(1e-12, float(np.linalg.norm(v)))


# ---------------------------------------------------------------------------------------------------------------------
# the wire rope

def rope(P, d: float, lv: int = NEAR) -> SH.Mesh:
    """A rope ``d`` along the points ``P`` with its look's attribute (``fr_cable``; the angle turns right-handed about the
    way it runs). A straight piece needs its two ends only: the look follows the metres."""
    P = np.asarray(P, float)
    P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
    n, m = (12 if lv == NEAR else 5), len(P)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    D = np.diff(P, axis=0) / np.diff(s)[:, None]
    T = np.vstack([D[:1], D[:-1] + D[1:], D[-1:]])
    back = np.linalg.norm(T, axis=1) < 1e-6              # (a leg far too short: it doubles back on itself)
    T[back] = np.vstack([D, D[-1:]])[back]
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.empty((m, 3))
    v = np.cross(T[0], np.eye(3)[int(np.argmin(np.abs(T[0])))])
    for i in range(m):                                   # the frame goes along without a twist of its own
        v = _unit(v - T[i] * float(v @ T[i]))
        N[i] = v
    B = np.cross(T, N)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, q = np.cos(a), np.sin(a)
    # (across a corner the ring stands on the corner's middle plane: it keeps the rope as thick on both sides)
    m_ = HW.loft(P[:, None] + d / 2 * (c[None, :, None] * N[:, None] + q[None, :, None] * B[:, None]), False,
                 [P[0], P[-1]])
    att = np.zeros((len(m_.verts), 3))
    att[:m * n] = np.stack([np.tile(c, m), np.tile(q, m), np.repeat(s, n)], 1)
    att[m * n:, 2] = s[[0, -1]]
    m_.attrs[CABLE] = att
    return HW.crisp(m_, 50.0)


def rope_size(m: SH.Mesh) -> float:
    """A rope mesh's thickness (m), read back from its first ring."""
    q = m.attrs[CABLE]
    ring = m.verts[(np.abs(q[:, :2]).sum(1) > 0.5) & (q[:, 2] <= 1e-9)]
    return 2.0 * float(np.linalg.norm(ring - ring.mean(0), axis=1).mean()) if len(ring) else 0.0


def whole(parts) -> SH.Mesh:
    """A leg's [(slot, Mesh)] as one mesh with a look per triangle (``gear_looks.mats``: the ferrules bright as a plate)."""
    look = {"steel": HW.BODY, "fittings": HW.FITTING, "pads": HW.PLATE, "welds": HW.INK}
    out = []
    for slot, m in parts:
        q = SH.Mesh(m.verts, m.tris, {}, dict(m.attrs), m.look)
        if slot != "steel" or q.look is None:
            q.look = np.full(len(m.tris), look[slot], np.int8)
        out.append(q)
    return HW._whole(out)


def eye_radius(r: float, d: float, clear: float = 0.0015) -> float | None:
    """The inside radius of the thimble that goes round a bar of radius ``r`` on a rope ``d``; None: the bar is too
    thick for one, the rope has a soft eye there."""
    R = max(THIMBLE * d, 1.12 * r + clear)
    return R if R <= 2.6 * d else None


def eye_ring(d: float, Ri: float) -> float:
    """The radius of the rope's middle line round a thimble."""
    return Ri + (WALL + GROOVE) * d                      # the thimble's middle → the rope's middle line


def eye_depth(d: float, Ri: float) -> float:
    """How far under the eye's inside top the ferrule begins."""
    R = eye_ring(d, Ri)
    return Ri + R * math.sin(POINT) + (R * math.cos(POINT) - PAIR * d) / math.tan(POINT)


def eye_line(d: float, Ri: float, k: int = 20) -> np.ndarray:
    """The rope's middle line round a thimble (x, z), z 0 = its inside top: from one side of the ferrule's mouth round to
    the other, x from - to +."""
    R = eye_ring(d, Ri)
    a = np.linspace(-(math.pi / 2 + POINT), math.pi / 2 + POINT, k + 1)
    z = -eye_depth(d, Ri)
    return np.vstack([[-PAIR * d, z], np.stack([R * np.sin(a), R * np.cos(a) - Ri], 1), [PAIR * d, z]])


@HW._made_once
def thimble(d: float, Ri: float, lv: int = NEAR) -> SH.Mesh:
    """The thimble round which ``eye_line`` runs: a grooved shell in the x-z plane, z 0 = its inside top."""
    k = 20 if lv == NEAR else 6
    R = eye_ring(d, Ri)
    a = np.linspace(-(math.pi / 2 + POINT), math.pi / 2 + POINT, k + 1)
    P = np.stack([R * np.sin(a), R * np.cos(a) - Ri], 1)
    inw = -np.stack([np.sin(a), np.cos(a)], 1)
    tip = R * math.cos(POINT) / math.sin(POINT) - (GROOVE * d) / math.tan(POINT) - 0.45 * d   # its arms' ends: the point
    dn = np.array([[math.sin(POINT), -math.cos(POINT)], [-math.sin(POINT), -math.cos(POINT)]])
    P = np.vstack([P[:1] + dn[0] * tip, P, P[-1:] + dn[1] * tip])
    inw = np.vstack([inw[:1], inw, inw[-1:]])
    f = np.radians(np.linspace(-78, 78, 7 if lv == NEAR else 3))
    wall = WALL * d * (1 - 0.10 * (np.abs(f) / f[-1]) ** 2)
    lie = np.r_[GROOVE * d * np.cos(f), ((GROOVE * d + wall) * np.cos(f))[::-1]]
    y = np.r_[GROOVE * d * np.sin(f), ((GROOVE * d + wall) * np.sin(f))[::-1]]
    y = np.clip(y, -WIDE * d, WIDE * d)
    V = np.empty((len(P), len(y), 3))
    V[:, :, 0] = P[:, :1] + inw[:, :1] * lie
    V[:, :, 2] = P[:, 1:] + inw[:, 1:] * lie
    V[:, :, 1] = y
    return HW.crisp(HW.loft(V, look=HW.FITTING), 50.0)


@HW._made_once
def ferrule(d: float, length: float, lv: int = NEAR) -> SH.Mesh:
    """The pressed aluminium ferrule: a barrel from z 0 down, its ends rounded."""
    R, r, e = FERRULE_R * d, 0.80 * d, min(0.45 * d, 0.3 * length)
    if lv == FAR:
        return HW.turned([(0, -length), (r, -length), (R, -length + e), (R, -e), (r, 0), (0, 0)], 6)
    t = np.radians([0, 25, 50, 90])
    top = [(r + (R - r) * math.sin(x), -e * (1 - math.cos(x))) for x in t]
    low = [(q, -length - z) for q, z in top][::-1]
    return HW.crisp(HW.turned([(0, 0)] + top + low + [(0, -length)], 24), 40.0)


def wire(ends, d: float, lv: int = NEAR) -> list:
    """A wire rope leg: [(slot, Mesh)]. ``ends``: two of {"at": the eye's inside top (a thimble) or its base (a soft eye),
    "pull": the way out of the leg, "n": the eye's plane (square to ``pull``), "Ri": the thimble's inside radius or None,
    "over": a soft eye's points round the steel, from +n to -n}. Slots: the rope "steel", the thimbles "fittings", the
    ferrules "pads"."""
    out, mouths, ways = [], [], []
    for e in ends:
        p, u, n = (np.asarray(e[k], float) for k in ("at", "pull", "n"))
        mouths.append(p - u * eye_depth(d, e["Ri"]) if e["Ri"] else p)
    n0, n1 = np.asarray(ends[0]["n"], float), np.asarray(ends[1]["n"], float)
    flip = -1.0 if float(n0 @ n1) < 0 else 1.0
    room = float(np.linalg.norm(mouths[0] - mouths[1]))
    long = max(FERRULE_MIN * d, min(FERRULE * d, 0.5 * room - 1.0 * d))
    for i, (e, m) in enumerate(zip(ends, mouths)):
        u, n = np.asarray(e["pull"], float), np.asarray(e["n"], float) * (1.0 if i == 0 else flip)
        F = np.eye(4)
        F[:3, 0], F[:3, 1], F[:3, 2] = n, np.cross(u, n), u
        if e["Ri"]:
            F[:3, 3] = e["at"]
            q = eye_line(d, e["Ri"], 20 if lv == NEAR else 6)
            loop = F[:3, 3] + q[:, :1] * n + q[:, 1:] * u
            if lv == NEAR:
                out.append(("fittings", thimble(d, e["Ri"], lv).moved(F)))
        else:
            o = np.asarray(e["over"], float)
            o = o if float((o[0] - o[-1]) @ n) <= 0 else o[::-1]
            loop = np.vstack([m - n * PAIR * d, o, m + n * PAIR * d])
        F[:3, 3] = m
        # the dead end stands a little out of the ferrule, the other one is the leg
        way = np.vstack([m - n * PAIR * d - u * (long + STUB * d), loop, m + n * PAIR * d - u * long])
        ways.append(way if i == 0 else way[::-1])
        out.append(("pads", ferrule(d, long, lv).moved(F)))
    return [("steel", rope(np.vstack(ways), d, lv))] + out


def wire_leg(d: float, length: float, lv: int = NEAR) -> tuple:
    """A leg by itself along -z (m): ([(slot, Mesh)], its length – at least two eyes with short ferrules)."""
    Ri = THIMBLE * d
    length = max(length, 2 * (eye_depth(d, Ri) + (FERRULE_MIN + 1.0) * d))
    z, x = np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 0.0])
    return wire([dict(at=0 * z, pull=z, n=x, Ri=Ri), dict(at=-length * z, pull=-z, n=x, Ri=Ri)], d, lv), length


# ---------------------------------------------------------------------------------------------------------------------
# the chain

def _disc(R: float, t: float, x: float, z: float, n: int = 18, look: int = HW.BODY, edge: float = 0.12) -> SH.Mesh:
    """A round lug ``t`` thick across x, at (x, z)."""
    g = edge * t
    return HW.turned([(0, -t / 2), (R - g, -t / 2), (R, -t / 2 + g), (R, t / 2 - g), (R - g, t / 2), (0, t / 2)], n, look,
                     M=HW.along((1, 0, 0), (x, 0, z)))


def coupling_pin(length: float, bar: float, over: float, under: float) -> tuple | None:
    """Where a coupling link's pin lies: (how far under the link's inside top, the radius of the bush round it).
    ``over`` / ``under``: how thick the steel is that hangs in its upper and lower half. None: there is no room."""
    for q in (0.62, 0.50, 0.40):
        rb = q * bar
        lo, hi = over + rb + 0.04 * bar, length - under - rb - 0.04 * bar
        if hi >= lo:
            return min(max(length / 2, lo), hi), rb
    return None


def coupling(length: float, width: float, bar: float, over: float, under: float, longer: float = 0.0) -> SH.Mesh | None:
    """A coupling link (m) in the x-z plane, its middle at 0 (inside ``length`` x ``width``, bar ``bar``): two forged
    halves, their lugs one in the other on a pin with a bush in the middle. ``longer``: its ends stand this much further
    apart (a set's links differ in nothing else, so they are one shape made once). None: no room for its pin."""
    at = coupling_pin(length, bar, over, under)
    if at is None:
        return None
    m = _coupling(length, width, bar, *at)
    if longer:
        zp, z = length / 2 - at[0], m.verts[:, 2]
        m.verts[:, 2] += np.where(np.abs(z - zp) < 0.75 * bar, 0.0, np.sign(z - zp) * longer / 2)
    return m


@HW._made_once
def _coupling(length: float, width: float, bar: float, under_top: float, bush: float) -> SH.Mesh:
    at = (under_top, bush)
    zp, rb = length / 2 - at[0], at[1]
    xs, rl = (width + bar) / 2, 0.70 * bar
    parts = []
    for sg in (1.0, -1.0):                               # the upper half has the fork, the lower one lug between
        zt = length / 2 - width / 2                      # where its round end begins
        up = sg * zp                                     # (seen with this half on top)
        a = np.linspace(0, math.pi, 11)
        arc = np.stack([xs * np.cos(a), zt + xs * np.sin(a)], 1)
        foot = up + 0.45 * rl
        side = np.array([[xs, foot], [xs, 0.5 * (foot + zt)]]) if zt - foot > 0.25 * bar else np.array([[xs, foot]])
        side = side[side[:, 1] < zt - 0.02 * bar]
        P = np.vstack([side, arc, (side * [-1, 1])[::-1]])
        f = np.ones(len(P)) * bar / 2
        if len(side):                                    # it widens into its lugs
            f[0] = f[-1] = 0.56 * bar
        half = HW.bar(P, f, f, 2.2, 12)
        for x in (xs, -xs):
            half = SH.join(half, *([_disc(rl, 0.52 * bar, x, up)] if sg < 0 else
                                   [_disc(rl, 0.34 * bar, x + k * 0.45 * bar, up) for k in (-1, 1)]))
        parts.append(HW.crisp(half.moved(np.diag([1.0, sg, sg, 1.0]))))
    pin = 0.33 * bar
    e = xs + 0.68 * bar
    parts.append(HW.turned([(0, -e), (0.8 * pin, -e), (pin, -e + 0.2 * pin), (pin, e - 0.2 * pin), (0.8 * pin, e), (0, e)], 12,
                           HW.FITTING, M=HW.along((1, 0, 0), (0, 0, zp))))
    w = 0.42 * width
    parts.append(HW.turned([(0, -w), (0.88 * rb, -w), (rb, -w + 0.12 * rb), (rb, w - 0.12 * rb), (0.88 * rb, w), (0, w)], 14,
                           HW.FITTING, M=HW.along((1, 0, 0), (0, 0, zp))))
    return HW._whole(parts)


CLAW = 9.0                         # x d: a shortening claw's length, bearing to bearing – three links of the chain


@HW._made_once
def claw(d: float, lv: int = NEAR) -> SH.Mesh:
    """A shortening claw for a chain ``d`` (m): z 0 = the inside top of its eye's bar (what it hangs on lies under it, a
    round bar along y), the chain hangs on its pin at z ``-CLAW`` d (the pin along y). Its two prongs stand out along +x:
    a link of the chain laid between them shortens the leg."""
    if lv == FAR:
        return HW.bar(np.array([(0, -3.4), (1.3, -4.9), (2.9, -4.6)]) * d, 0.5 * d, 1.6 * d, 3.0, 4)
    k = np.linspace(0, 2 * math.pi, 22, endpoint=False)
    ro = 1.42 * d
    eye = HW.plate(np.stack([ro * np.cos(k), ro * np.sin(k)], 1), 0.68 * d, 0.76 * d, 0.24 * d).moved(SH._at(0, 0, -0.76 * d))
    neck = HW.bar(np.array([(-.05, -1.95), (-.15, -2.7), (-.2, -3.6), (-.2, -5.0), (-.1, -6.4), (0, -7.5)]) * d,
                  np.array([.62, .62, .72, .80, .74, .66]) * d, np.array([.55, .72, 1.0, 1.05, 1.10, 1.22]) * d, 3.2, 14,
                  ends=(0.1 * d, 0.0))
    seat = HW.bar(np.array([(-.35, -3.0), (.15, -3.8), (.75, -4.45), (1.25, -4.8)]) * d, np.array([.35, .60, .58, .5]) * d,
                  np.array([.85, 1.35, 1.62, 1.72]) * d, 3.4, 14, ends=(0.05 * d, 0.05 * d))
    way = HW._spline(np.array([(.85, -4.55), (1.6, -4.95), (2.35, -4.95), (2.9, -4.45), (3.1, -3.75)]) * d, 2)
    f = np.linspace(0, 1, len(way))
    prongs = [HW.bar(way, (.52 - .20 * f ** 2) * d, (.50 - .14 * f ** 2) * d, 2.8, 10, ends=(0, .16 * d)).moved(
        SH._at(0, s * 1.20 * d, 0)) for s in (-1, 1)]
    zp, rc = -(CLAW + 0.55) * d, 1.15 * d
    a = np.linspace(-0.5 * math.pi - 1.9, -0.5 * math.pi + 1.9, 13)
    o = np.vstack([np.stack([rc * np.cos(a), rc * np.sin(a)], 1), np.array([(.62, 3.0), (0, 3.15), (-.62, 3.0)]) * d])
    cheeks = [HW.plate(o, 0.56 * d, 0, 0.14 * d).moved(SH._at(0, s * 0.94 * d, zp)) for s in (-1, 1)]
    e, r = 1.42 * d, 0.55 * d
    pin = HW.turned([(0, -e), (.8 * r, -e), (r, -e + .2 * r), (r, e - .2 * r), (.8 * r, e), (0, e)], 14, HW.FITTING,
                    M=HW.along((0, 1, 0), (0, 0, zp)))
    m = HW._whole([HW.crisp(SH.join(eye, neck, seat, *prongs, *cheeks)), pin])
    m.points = {"top": np.zeros(3), "chain": np.array([0.0, 0.0, -CLAW * d])}
    return m


def tag_size(bar: float) -> float:
    """How high a set's tag is (m) on a link of bar ``bar``: it ends above the legs."""
    return min(max(3.6 * bar, 0.048), 0.11)


_tag = HW._made_once(HW.tag)


def tag(text: str, bar: float, lv: int = NEAR) -> list:
    """The set's tag on a link's standing bar ``bar`` (m): [(slot, Mesh)], 0 = the bar's middle, +x away from the link: a
    ring round the bar, aslant, and in it the tag on its own small ring, hanging down -z and looking to x and -x."""
    wire, lean = max(0.0015, 0.09 * bar), math.radians(30.0)
    R = max(0.72 * bar + wire, 0.58 * (1.08 * bar + 0.26 * tag_size(bar) + 2 * wire))     # (room for the small ring)
    a = np.linspace(0, 2 * math.pi, 20 if lv == NEAR else 8, endpoint=False)
    # the ring's plane: across the bar (y) and outwards down
    M = np.eye(4)
    M[:3, 0], M[:3, 2] = [math.cos(lean), 0, -math.sin(lean)], [0, 1, 0]
    M[:3, 1] = np.cross(M[:3, 2], M[:3, 0])
    M[:3, 3] = M[:3, 0] * R - np.array([bar / 2 + 1.25 * wire, 0, 0])
    ring = HW.bar(np.stack([np.cos(a), np.sin(a)], 1) * R, wire, wire, n=8 if lv == NEAR else 4, closed=True, look=HW.FITTING)
    low = M[:3, 3] + M[:3, 0] * R
    m = _tag(text, tag_size(bar), lv).moved(SH.rot((0, 0, 1), math.pi / 2, (low[0], 0, low[2] - wire)))
    slot = {HW.PLATE: "pads", HW.INK: "welds", HW.FITTING: "fittings"}
    return [("fittings", ring.moved(M))] + [(slot.get(k, "steel"), p) for k, p in HW.by_look(m)]
