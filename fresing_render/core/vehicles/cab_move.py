"""What of a truck's cab moves when the truck stands in parts (task 0886; no Blender): the cab on its springs, its hatch, its mirrors, and what
stands between cab and frame.

``split(c)`` sorts a ``cab_kit.CabModel`` into nodes: ``cab`` (all that goes with it), ``hatch``, ``mirror_l`` / ``mirror_r`` on the doors, ``cab_links``
(springs, dampers, tilt cylinder, hoses) and ``body`` (what stays on the frame). A link is no rigid part. Each of its points knows what it does
(``TIE``: the link's foot, its head, and [kind, share of the way up, whether it lets go of a tilted cab – a hose: its length]); ``follow`` is the rule, the same one
``blender/vehicle_cab.py`` has as Geometry Nodes."""
from __future__ import annotations

import math

import numpy as np

from .kit import Door, rbox, tube

CAB, HATCH, LINKS = "cab", "hatch", "cab_links"
MIRRORS = {"door_fl": "mirror_l", "door_fr": "mirror_r"}
BARREL, ROD, SPRING, HEAD, HOSE = 1.0, 2.0, 3.0, 4.0, 5.0        # aims at the head | aims and gets longer | gets longer and fatter | goes along | hangs
LETS_GO = (3.0, 5.0)                                            # degrees tilted between which springs and rear dampers come off the cab
STUFF = .06                                                     # m of rod that always shows
# m ahead and up: where these cabs really turn over, seen from ``CabModel.pivot``. About that one their lower edge went through the headlamps, the cooler or a
# spring's foot on the way (up to 9 cm); found by trying places, tested by ``tests/test_vehicle_cab.py``
HINGE = {"electric": (.18, -.06), "long_square": (.21, -.06), "site": (.10, .03), "town": (.10, 0.0)}
TAUT = .87                                                      # the most a hose's ends may be apart, as a share of its length, however the cab stands
LOOM_UP = .20                                                   # m above the rail at most: a high floor has a stay down to there, else the tilted cab pulls them over the cross tube
LOOM_BACK = {"town": .13}                                       # m behind the cab's front springs, where they cross (else .18): behind the cross tube, before the engine
LOW_X = .62                                                      # … and in a low-entry cab, whose front springs stand before the wheel
LOOM = ((.017, "black"), (.013, "black"), (.010, "dark"), (.009, "red_hose"), (.009, "yellow_hose"))      # hoses and cables to the cab
ON_CAB = ("roof_front", "roof_rear", "over_screen", "back_wall", "door")      # places on the cab: what is put there goes along; "grille" = the hatch


def middle(c) -> tuple:
    """What the cab nods and leans about: the middle of its four springs (``CabModel.posed``)."""
    return ((c.pivot[0] + c.back) / 2, 0.0, c.pivot[2])


def springs(c) -> dict:
    """The cab's numbers for the rig's text: metres and degrees."""
    kinds = {k.kind for k in c.links}
    kind = "COIL" if "coil" in kinds else "AIR" if "damper" in kinds else "RUBBER"
    return {"kind": kind, "mid": [round(float(v), 5) for v in middle(c)], "up": list(c.travel["up"]), "nod": c.travel["nod"], "lean": c.travel["lean"], "tilt": float(c.tilt)}


def _middle_of(p) -> np.ndarray:
    return (p.V.min(0) + p.V.max(0)) / 2


def _link_of(links, p):
    """The link a drawn part belongs to: the one of its name it lies nearest."""
    mine = [k for k in links if p.name == k.name or p.name.startswith(k.name + " ")]
    c = _middle_of(p)

    def far(k):
        a, b = np.asarray(k.a, float), np.asarray(k.b, float)
        t = min(max(float((c - a) @ (b - a) / ((b - a) @ (b - a))), 0.0), 1.0)
        return float(np.linalg.norm(a + t * (b - a) - c))
    return min(mine, key=far) if mine else None


def hang(a, b, length, s) -> tuple:
    """(points, directions) at the shares ``s`` of a hose of this length that hangs between ``a`` and ``b`` (one place each, or one per point): a parabola,
    as deep as its length makes it. Its length by the root of the mean square, which is exact for any ``a`` and ``b`` and within 8 % of the tape measure."""
    a, b, s = np.asarray(a, float), np.asarray(b, float), np.asarray(s, float)
    d = b - a
    g = np.sqrt(np.maximum(np.asarray(length, float) ** 2 - (d * d).sum(-1), 0) * 3 / 16)
    d = np.broadcast_to(d, (*s.shape, 3))
    down = np.array([0, 0, -4.0])
    return a + d * s[..., None] + down * (g * s * (1 - s))[..., None], d + down * (g * (1 - 2 * s))[..., None]


def loom(c, pivot, cab: str = "") -> list:
    """The hoses to the cab: [(foot, head, length, radius, look)], () when it does not tilt. They cross the open room between engine and front cross tube, close to the
    hinge, from the rail's inside to the floor on the other side: far from it (where the drawing for a cab that never moves has them) they would need over two metres."""
    floor = [p.V[:, 2].min() for p in c.cab if p.name == "FLOOR"]
    rear, front = (next((k for k in c.links if k.name == n and k.a[1] > 0), None) for n in ("CAB REAR SPRING", "CAB FRONT DAMPER"))
    if not c.tilt or not floor or rear is None or front is None:
        return []
    rail, x, out = rear.a[2] + .185, (LOW_X if front.a[0] > 1.0 else min(front.a[0] + .17, .92) - LOOM_BACK.get(cab, .18)), []
    for i, (r, mat) in enumerate(LOOM):
        a, b = np.array([x + .012 * (-1) ** i, .325, rail + .030 + .022 * i]), np.array([x + .012 * (-1) ** i, -.33 + .032 * i, min(min(floor) - .025, rail + LOOM_UP)])
        far = max(float(np.linalg.norm(_tilted(b, pivot, q) - a)) for q in np.linspace(0, c.tilt, 13))
        out.append((a, b, far / TAUT, r, mat))
    return out


def _tilted(b, pivot, deg) -> np.ndarray:
    t = math.radians(deg)
    x, z = b[0] - pivot[0], b[2] - pivot[2]
    return np.array([pivot[0] + x * math.cos(t) + z * math.sin(t), b[1], pivot[2] - x * math.sin(t) + z * math.cos(t)])


def _hoses(c, pivot, cab) -> list:
    """The parts of :func:`loom` with their nodes: hoses, and the clips that hold them on rail and floor."""
    out, got = [], loom(c, pivot, cab)
    for a, b, length, r, mat in got:
        u = np.linspace(0, 1, 25 if c.close else 11)
        p = tube("CAB LOOM", mat, hang(a, b, length, u)[0], r, 6 if c.close else 4).moved(node=LINKS)
        fine = np.linspace(0, 1, 401)
        Q = hang(a, b, length, fine)[0]
        s = fine[np.linalg.norm(p.V[:, None] - Q[None], axis=2).argmin(1)]
        p.tie = np.empty((len(p.V), 3, 3), "f4")
        p.tie[:, 0], p.tie[:, 1], p.tie[:, 2, 0], p.tie[:, 2, 1], p.tie[:, 2, 2] = a, b, HOSE, s, length
        out.append(p)
    if got and c.close:
        A, B = np.mean([g[0] for g in got], 0), np.mean([g[1] for g in got], 0)
        out += [rbox("LOOM CLIP", "chassis", (.06, .05, .13), A + [0, .03, -.005], .006, 1), rbox("LOOM CLIP", "chassis", (.06, .19, .04), B + [0, 0, .012], .006, 1).moved(node=CAB)]
        floor = min(p.V[:, 2].min() for p in c.cab if p.name == "FLOOR")
        if floor - B[2] > .08:
            out.append(rbox("LOOM STAY", "chassis", (.05, .010, floor + .01 - B[2]), (B[0], B[1] - .10, (floor + .01 + B[2]) / 2), .003, 0).moved(node=CAB))
    return out


def _tie(k, p, kind) -> np.ndarray:
    """(points, 3, 3): foot, head, [kind, share, lets go]."""
    a, b = np.asarray(k.a, float), np.asarray(k.b, float)
    d = b - a
    off = k.kind in ("bellows", "coil") or k.name.startswith("CAB REAR DAMPER")
    out = np.empty((len(p.V), 3, 3), "f4")
    out[:, 0], out[:, 1] = a, b
    out[:, 2, 0], out[:, 2, 1], out[:, 2, 2] = kind, (p.V - a) @ d / (d @ d), float(off)
    return out


def split(c, cab: str = "") -> tuple:
    """(parts with their nodes, doors, springs) of a cab in parts; a cab without springs: (its parts, its doors, {})."""
    if not c.links or not c.travel:
        return c.parts, c.doors, {}
    hinge, deg, names = c.hatch if c.hatch else ((0, 0, 0), 0.0, ())
    ahead, up = HINGE.get(cab, (0.0, 0.0))
    pivot = (c.pivot[0] + ahead, c.pivot[1], c.pivot[2] + up)
    hoses = _hoses(c, pivot, cab)
    old = ("LOOM CLIP", "CAB LOOM") if hoses else ()             # the cab's own drawing of them: for one that never moves
    out, doors = [], {}
    feet = {}
    for p in c.cab:
        if p.name in old:
            continue
        node = p.node
        if node in MIRRORS and p.name.startswith("MIRROR") and node in c.doors:
            node = MIRRORS[node]
            if node not in feet or p.name.startswith("MIRROR ARM") and _middle_of(p)[2] < feet[node][2]:
                feet[node] = _middle_of(p)
        elif node == "body":
            node = HATCH if names and p.name.startswith(names) and p.V[:, 0].min() > hinge[0] - .45 else CAB
        out.append(p if node == p.node else p.moved(node=node))
        out[-1].skin = getattr(p, "skin", None)
    out += [p for p in c.fixed if p.name not in old] + hoses
    for p in c.ties:
        if p.name in old:
            continue
        k = _link_of(c.links, p)
        a, b = np.asarray(k.a, float), np.asarray(k.b, float)
        low = np.linalg.norm(_middle_of(p) - a) < np.linalg.norm(_middle_of(p) - b)
        if p.name.endswith((" EYE", " PLATE", " SEAT", " HOUSING", " CLAW")) or k.kind == "lock":
            if p.name.endswith(" HOUSING") or k.kind != "lock" and low:
                out.append(p.moved(node="body"))
                continue
            if k.kind == "lock":                                # the pin and its claw stay with the cab
                out.append(p.moved(node=CAB))
                continue
            kind = HEAD
        else:
            kind = {"bellows": SPRING, "coil": SPRING}.get(k.kind) or (ROD if p.name.endswith(" ROD") else BARREL)
        q = p.moved(node=LINKS)
        q.tie = _tie(k, p, kind)
        out.append(q)
    for n, d in c.doors.items():
        doors[n] = Door(d.pivot, d.how, d.far, d.on or CAB)
    doors[CAB] = Door(pivot, "y", -float(c.tilt))
    if any(p.node == HATCH for p in out):
        doors[HATCH] = Door(tuple(hinge), "y", float(deg), CAB)
    for n, m in MIRRORS.items():
        if m in feet:
            y = min((np.abs(p.V[:, 1]).min() for p in out if p.node == m), default=0.0) * np.sign(feet[m][1])
            doors[m] = Door((float(feet[m][0]), float(y), float(feet[m][2])), "z", 0.0, n)
    if any(p.node == "steer" for p in out):
        doors["steer"] = Door(tuple(c.steer[0]), "z", 0.0, CAB)
    return out, doors, springs(c)


def of_thing(cab, mount: str) -> str:
    """The node something put on a cab goes with; ``cab`` = the module."""
    if not getattr(cab, "moves", None):
        return "body"
    return HATCH if mount == "grille" else CAB if mount in ON_CAB else "body"


def of_slot(cab, on: str, drawn) -> str:
    """The node a part put in a slot goes with (a door: ``slots.hinges`` says it)."""
    moves = getattr(cab, "moves", None)
    if not moves or on != "cab":
        return "body"
    names = [drawn] if isinstance(drawn, str) else list(drawn or ())
    return HATCH if names and all(str(n).startswith(tuple(moves)) for n in names) else CAB


def _turned(r, u, v) -> np.ndarray:
    """``r`` by the smallest turn from ``u`` to ``v``."""
    x, c = np.cross(u, v), np.einsum("ij,ij->i", u, v)[:, None]
    return r * c + np.cross(x, r) + x * (np.einsum("ij,ij->i", x, r)[:, None] / (1 + c))


def follow(V, tie, M) -> np.ndarray:
    """Where the points of the links are when the cab has moved by ``M`` (4 x 4, vehicle frame)."""
    V, tie = np.asarray(V, float), np.asarray(tie, float)
    a, b, kind, s, off = tie[:, 0], tie[:, 1], tie[:, 2, 0], tie[:, 2, 1], tie[:, 2, 2]
    go = lambda P: P @ M[:3, :3].T + M[:3, 3]                   # noqa: E731
    turn = math.degrees(math.acos(min(max((np.trace(M[:3, :3]) - 1) / 2, -1.0), 1.0)))
    held = 1.0 - np.where(kind == HOSE, 0, off) * min(max((turn - LETS_GO[0]) / (LETS_GO[1] - LETS_GO[0]), 0.0), 1.0)
    head = b + (go(b) - b) * held[:, None]
    L0, L = np.linalg.norm(b - a, axis=1), np.linalg.norm(head - a, axis=1)
    u, v = (b - a) / L0[:, None], (head - a) / L[:, None]
    r = V - a - u * (s * L0)[:, None]                           # off the link's axis
    q = _turned(r, u, v)
    barrel = a + v * np.minimum(s * L0, L - STUFF)[:, None] + q
    rod = a + v * (s * L)[:, None] + q
    fat = 1 + (np.clip((L0 / L) ** .35, .8, 1.12) - 1) * np.sin(np.pi * np.clip(s, 0, 1))
    spring = a + (head - a) * s[:, None] + r * fat[:, None]     # its ends stay flat on frame and cab
    rigid = V + (go(V) - V) * held[:, None]
    (P0, t0), (P1, t1) = hang(a, b, off, s), hang(a, go(b), off, s)                # (a hose has its length where the others have "lets go")
    hose = P1 + _turned(V - P0, t0 / np.linalg.norm(t0, axis=1)[:, None], t1 / np.linalg.norm(t1, axis=1)[:, None])
    out = V.copy()
    for k, P in ((BARREL, barrel), (ROD, rod), (SPRING, spring), (HEAD, rigid), (HOSE, hose)):
        out[kind == k] = P[kind == k]
    return out
