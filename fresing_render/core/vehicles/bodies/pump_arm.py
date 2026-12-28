"""The arm of a concrete pump as numbers (task 0894h): how long its sections are, how they lie folded, where every joint is at any opening. No drawing here.

Everything lies in the arm's own upright plane: ``u`` metres away from the turret's axis (folded it points to the rear), ``z`` metres above the truck's frame.
A section's own frame: x from its root joint to its next one, n to its left. **A joint's number is how far it has been opened**, degrees: 0 = folded, about 180 = in
line with the section before it. The first one (A) is how far it has been lifted, 0 = lying.

Folding (``roll``, ``z``, ``both``) = the order in which the sections lie, from the top. Roll: each lies inside the one before; Z: one below the other; both: the
second goes to the bottom, the others zigzag up from it. From that follows on which side a joint opens (``Arm.side``). The arm's length per size is the makers'
(``tasks/0894/REF-special.md``, 0894h); how far back it must reach for that (``rear``) is worked out, and the truck's length from it.
"""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass

import numpy as np

SIZES = (24, 28, 36, 42, 52, 60)
FOLDS = ("roll", "z", "both")
TURRET = .75                                                   # its axis behind the body's front
FRONT = 1.78                                                   # as far to the front as the folded joints come: behind the turret
PIVOT = 2.68                                                   # where A hinges, above the frame
TOP = 2.875                                                    # nothing of the arm is higher when it is folded
NEST = .78                                                     # the room a bent root takes: the sections that lie within it end that much earlier
PAST = -.16                                                    # the last section lies beside the others; its end with the hose's swivel comes as far back as they do
GAP = .034                                                     # air between two that lie on each other
LOW = 1.13                                                     # the lowest section lies this high at the least: just over the legs' boxes
DROP = {24: .42, 28: .42, 36: .40}                             # the others hang at most this much lower than close under A (the other sizes: .32); in a zigzag shared out
HINGE = .09                                                    # the room for the last section's hinge between two of the others
BESIDE = -.43                                                  # y of the last section
LANES = (.37, .60)                                             # y of the concrete pipe, by turns
PIPE = .0665
ALONG = {24: 19.5, 28: 23.7, 36: 31.2, 42: 37.2, 52: 47.4, 60: 56.3, (36, "roll"): 30.6, (42, "roll"): 36.5}           # metres from the turret's axis to the end of the arm
TURN = 185.0                                                   # the turret, each way (makers: 365 - 370 degrees in all)
LIFT = 95.0

# how thick a section is at its root and at its end, and half its width: by how many come after it
THICK = ((.215, .150, .090), (.275, .205, .112), (.330, .250, .149), (.375, .300, .186), (.430, .345, .223), (.470, .385, .260))
STOUT = {24: .92, 28: .96, 36: 1.0, 42: 1.0, 52: 1.05, 60: .93}


def sections(size, fold):
    """How many sections this size has, folded that way."""
    return {24: 4 if fold == "both" else 3, 28: 4, 36: 5 if fold == "both" else 4, 42: 5, 52: 5, 60: 6}[size]


def order(n, fold):
    """The sections from the top one down, folded."""
    if fold == "z":
        return list(range(n))
    if fold == "both":
        return [0, *range(n - 1, 0, -1)]
    return [*range(0, n, 2), *reversed(range(1, n, 2))]


def _ends(n, fold):
    """Where the joints lie folded: ("rear" or "front", how far inside). The last entry is the end of the arm."""
    out = [("front", None)]
    for k in range(n):
        rear = k % 2 == 0
        if k == n - 1:
            out.append(("rear", -PAST) if rear else ("front", 0.0))
        elif fold == "z":
            out.append(("rear", 0.0) if rear else ("front", 0.0))
        elif fold == "both":
            out.append(("rear", NEST if k else 0.0) if rear else ("front", 0.0))
        else:
            out.append(("rear" if rear else "front", NEST * (k // 2)))
    return out


@dataclass(frozen=True, eq=False)
class Arm:
    size: int
    fold: str
    n: int
    rear: float                    # d of the rearmost joint, folded
    joints: np.ndarray             # (n + 1, 2) folded: u, z
    long: np.ndarray               # (n,) metres from joint to joint
    side: np.ndarray               # (n,) on which side a joint opens (the first: 0)
    base: np.ndarray               # (n,) radians: the first's angle folded; the others' beside the one before it, folded
    most: np.ndarray               # (n,) degrees
    bones: tuple                   # per section (m, 3): x, n, half thickness, in its own frame
    wide: np.ndarray               # (n,) half widths
    y: np.ndarray                  # (n,) where it lies across
    root: np.ndarray               # (n,) thickness there
    tip: np.ndarray

    # ------------------------------------------------------------------ where everything is
    def angles(self, q):
        """The sections' angles above the level, radians: ``q`` (…, n) degrees opened."""
        q = np.radians(np.asarray(q, float))
        return np.cumsum(np.concatenate([self.base[:1] + q[..., :1], self.base[1:] - self.side[1:] * q[..., 1:]], -1), -1)

    def at(self, q):
        """The joints (…, n + 1, 2), the arm's end last."""
        a = self.angles(q)
        P = np.cumsum(np.stack([self.long * np.cos(a), self.long * np.sin(a)], -1), -2) + self.joints[0]
        return np.concatenate([np.broadcast_to(self.joints[0], (*P.shape[:-2], 1, 2)), P], -2)

    def frames(self, q):
        """(joints, unit x (…, n, 2), unit n)."""
        a = self.angles(q)
        c, s = np.cos(a), np.sin(a)
        return self.at(q), np.stack([c, s], -1), np.stack([-s, c], -1)

    def skeleton(self, q):
        """Per section the points of its middle line at one opening, (m, 3): u, z, half thickness."""
        P, X, N = self.frames(np.asarray(q, float))
        return [np.column_stack([P[k] + b[:, :1] * X[k] + b[:, 1:2] * N[k], b[:, 2]]) for k, b in enumerate(self.bones)]

    def straight(self):
        """The opening at which all of it is in one line, level."""
        return np.concatenate([[-math.degrees(self.base[0])], np.degrees(self.base[1:] * self.side[1:]) % 360])

    @property
    def reach(self):
        return float(self.long.sum())

    def up(self, frame_z=1.06):
        """As high as its end comes over the ground."""
        return self.reach + self.joints[0, 1] + frame_z


@functools.lru_cache(None)
def arm(size=42, fold="both") -> Arm:
    n, s = sections(size, fold), STOUT[size] * (.90 if size == 60 and fold == "z" else 1.0)            # (six on top of each other)
    T = [(a * s, b * s, w * (.5 + .5 * s)) for a, b, w in reversed(THICK[:n])]
    root, tip, wide = (np.array(c) for c in zip(*T))
    ends, row = _ends(n, fold), order(n, fold)
    def places(rear):
        return [TURRET] + [(rear - o) if e == "rear" else FRONT + o for e, o in ends[1:]]
    # (their sum grows evenly with ``rear``: from two values the one wanted)
    along = lambda r: sum(abs(b - a) for a, b in zip(places(r), places(r)[1:]))                           # noqa: E731
    a0, a1 = along(6.0), along(7.0)
    rear = 6.0 + (ALONG.get((size, fold), ALONG[size]) - a0) / (a1 - a0)
    d = np.array(places(rear)) - TURRET

    # ---- how high each lies: stacked at the front and at the rear with their thickness there; the last one lies beside, in its place of the row
    mid = {}
    end = lambda k, w: (root if (k % 2 == 0) == (w == 0) else tip)[k]            # noqa: E731
    if fold == "z":                                                             # (here the last one is the lowest)
        stack = max(sum(end(k, w) + GAP for k in row) for w in (0, 1)) + .02
    else:
        stack = max(sum(end(k, w) + GAP for k in row if k != n - 1) + HINGE * ((n % 2 == 1) == (w == 0)) for w in (0, 1))
    drop = min(DROP.get(size, .32), max(0.0, TOP - stack + GAP - LOW))
    if size == 24 and fold == "roll":
        drop = min(drop, .06)                                                   # (its mixer drum turns under it)
    gaps = [drop, *[0.0] * n] if fold != "z" else [min(.12, drop / (n - 1))] * n
    for where in (0, 1):                                                        # 0 = front, 1 = rear
        z = TOP
        for i, k in enumerate(row):
            h = (root if (k % 2 == 0) == (where == 0) else tip)[k]
            if k == n - 1:
                mid[k, where] = z - h / 2 - .02
                z -= HINGE if (k % 2 == 0) == (where == 0) else 0.0             # its hinge stands up out of the section it hangs on: the next ones lie lower there
                continue
            mid[k, where] = z - h / 2
            z -= h + GAP + gaps[i]
    line = lambda k, x: mid[k, 0] + (mid[k, 1] - mid[k, 0]) * (x - (FRONT - TURRET)) / (rear - FRONT)     # noqa: E731
    thick = lambda k, x: (lambda t: root[k] + (tip[k] - root[k]) * t)(min(1, max(0, (x - d[k]) / (d[k + 1] - d[k]))))    # noqa: E731

    J, side = [np.array([0.0, PIVOT])], [0]
    for k in range(n - 1):                                                      # the hinge lies on the edge of the section before, on the side the next one lies
        x = d[k + 1]
        up = 1 if row.index(k + 1) < row.index(k) else -1
        side.append(up * (1 if k % 2 == 0 else -1))
        J.append(np.array([x, line(k, x) + up * (thick(k, x) / 2 + GAP / 2 + (gaps[k] / 2 if fold == "z" else 0.0))]))
    J.append(np.array([d[n], line(n - 1, d[n])]))
    J, side = np.array(J), np.array(side)

    long, base, bones = [], [], []
    before = 0.0
    for k in range(n):
        a, b = J[k], J[k + 1]
        v = b - a
        L = float(np.hypot(*v))
        ang = math.atan2(v[1], v[0])
        base.append(ang if k == 0 else (ang - before + math.pi * 4) % (2 * math.pi))
        if k:                                                                   # kept next to 180 degrees on the side it opens
            base[-1] = base[-1] if side[k] > 0 else base[-1] - 2 * math.pi
        before = ang
        s0 = 1 if d[k + 1] > d[k] else -1
        far = abs(line(k, d[k]) - a[1]) > .75 * thick(k, d[k]) and k > 0        # its root is bent: from the hinge down (or up) to where it lies
        pts = []
        if k == 0:
            pts += [(d[0] + .02, PIVOT - .035, .175), (d[0] + .30, line(k, .3), root[k] / 2)]
        elif far:
            z1, h = line(k, d[k] + s0 * NEST), thick(k, d[k] + s0 * NEST)
            for t, x in ((0.0, .02), (.22, -.02), (.50, .05), (.76, .19), (.93, .42), (1.0, NEST + .05)):
                pts.append((d[k] + s0 * x, a[1] + (z1 - a[1]) * t, (.125 + (h / 2 * 1.03 - .125) * min(1, t * 1.5))))
        else:
            r = thick(k, d[k]) / 2
            pts += [(d[k] + s0 * (r * .55), line(k, d[k] + s0 * r), r * .82), (d[k] + s0 * (.12 + r), line(k, d[k] + s0 * (.12 + r)), r)]
        x0 = pts[-1][0]
        stop = d[k + 1] - s0 * (.16 if k < n - 1 else .05)
        for x in np.linspace(x0, stop, 9)[1:]:
            pts.append((x, line(k, x), thick(k, x) / 2))
        c, sn = v / L, np.array([-v[1], v[0]]) / L
        p = np.array(pts)
        bones.append(np.column_stack([(p[:, :2] - a) @ c, (p[:, :2] - a) @ sn, p[:, 2]]))
        long.append(L)
    y = np.zeros(n)
    y[-1] = BESIDE
    most = np.array([LIFT, *(180.0 if k < n - 2 or k == 1 else 240.0 for k in range(1, n))])
    A = Arm(size, fold, n, rear, J, np.array(long), side, np.array(base), most, tuple(bones), wide, y, root, tip)
    full = A.straight()
    object.__setattr__(A, "most", np.maximum(most, np.ceil(full + .5)) if n else most)
    A.most[0] = LIFT
    return A


# --------------------------------------------------------------------------------------------- what moves a joint: ram, rocker and link
# In a frame at the joint: e along the section before it, f to the side the next one lies folded; in thicknesses of the section's end. The rocker sits on the
# section before (G), the ram pushes its other end (R), a link goes from there to an ear of the next section (Q). Searched for: over the whole way the ram only
# grows, no link comes near its dead centre, and folded it all lies within the section's own thickness.
BARS = {180: dict(rocker=.886, link=.689, ear=.659, G=(-.50, -.394), turn=-.179), 240: dict(rocker=1.153, link=.678, ear=.759, G=(-.50, -.739), turn=-.079)}
RAM_AT = (-5.7, -.27)


@dataclass(frozen=True, eq=False)
class Linkage:
    """In the frame of the section before the joint, folded (metres); tables over ``q``: degrees counted as the arm's angles, metres for the rod."""
    G: np.ndarray
    R: np.ndarray
    Q: np.ndarray
    M: np.ndarray
    P: np.ndarray
    q: np.ndarray
    ram: np.ndarray                 # the barrel about M
    rod: np.ndarray                 # out of the barrel
    rocker: np.ndarray              # about G
    link: np.ndarray                # about R, on the rocker
    e: np.ndarray                   # the frame's two directions
    f: np.ndarray
    unit: float


def bars(most, q):
    """R and Q in the joint's frame at openings ``q`` (degrees)."""
    b = BARS[180 if most < 200 else 240]
    t = math.pi - np.radians(q) + b["turn"]
    Q, G = b["ear"] * np.stack([np.cos(t), np.sin(t)], -1), np.array(b["G"])
    d = Q - G
    D = np.hypot(d[..., 0], d[..., 1])
    x = (b["rocker"] ** 2 - b["link"] ** 2 + D * D) / (2 * D)
    h = np.sqrt(b["rocker"] ** 2 - x * x)
    return G + d * (x / D)[..., None] + (h / D)[..., None] * np.stack([-d[..., 1], d[..., 0]], -1), Q, G


def linkage(a: Arm, k: int, m: int = 25) -> Linkage:
    """Of joint ``k`` (1 …): on section k - 1."""
    unit, b = float(a.tip[k - 1]), a.bones[k - 1]
    v = b[-1, :2] - b[-4, :2]
    e = v / np.hypot(*v)
    f = a.side[k] * np.array([-e[1], e[0]])
    q = np.linspace(0, a.most[k], m)
    R, Q, G = bars(a.most[k], q)
    W, P = np.column_stack([e, f]) * unit, np.array([a.long[k - 1], 0.0])
    to = lambda X: X @ W.T + P                                                  # noqa: E731
    R, Q, G, M = to(R), to(Q), to(G), to(np.array(RAM_AT))
    way = lambda V: np.degrees(np.unwrap(np.arctan2(V[:, 1], V[:, 0])))         # noqa: E731
    ram, rocker, link = way(R - M), way(R - G), way(Q - R)
    return Linkage(G, R[0], Q[0], M, P, q, ram - ram[0], np.hypot(*(R - M).T) - np.hypot(*(R[0] - M)), rocker - rocker[0], (link - link[0]) - (rocker - rocker[0]), e, f, unit)


# the ram that lifts the arm: its foot on the turret, its eye under A (the arm's plane)
FOOT, EYE = np.array([.66, 1.13]), .66


def lifter(a: Arm, m: int = 20):
    """(eye in A's own frame, eye folded, table of q, the barrel's turn about ``FOOT``, the rod's way out)"""
    t0, q = math.radians(-30), np.linspace(0, a.most[0], m)
    E = a.joints[0] + EYE * np.stack([np.cos(t0 + np.radians(q)), np.sin(t0 + np.radians(q))], -1)
    v = E - FOOT
    w, L = np.degrees(np.unwrap(np.arctan2(v[:, 1], v[:, 0]))), np.hypot(*v.T)
    b = -a.base[0]
    x, z = E[0] - a.joints[0]
    return np.array([x * math.cos(b) - z * math.sin(b), x * math.sin(b) + z * math.cos(b)]), E[0], q, w - w[0], L - L[0]


def folded(a: Arm):
    return np.zeros(a.n)


def width(a: Arm):
    """How far it reaches to the left and to the right, folded, with its pipe."""
    return LANES[1] + PIPE + .03, -BESIDE + a.wide[-1] + .19


# --------------------------------------------------------------------------------------------- does it touch itself
def points(a: Arm, q, step=.45):
    """Points along every section with the half thickness there: [(m, 3)], evenly laid."""
    out = []
    for s in a.skeleton(q):
        cut = [s[:1]]
        for p, r in zip(s, s[1:]):
            m = max(1, math.ceil(np.hypot(*(r - p)[:2]) / step))
            cut.append(p + (r - p) * (np.arange(1, m + 1) / m)[:, None])
        out.append(np.concatenate(cut))
    return out


def room(p, s):
    """The least air between points (m, 3) and a line of points (k, 3), their thickness taken off."""
    A, B = s[:-1], s[1:]
    v = B[:, :2] - A[:, :2]
    w = p[:, None, :2] - A[None, :, :2]
    t = np.clip((w * v).sum(-1) / np.maximum((v * v).sum(-1), 1e-9), 0, 1)
    d = np.hypot(*np.moveaxis(w - t[..., None] * v, -1, 0))
    return float((d - p[:, None, 2] - (A[:, 2] + (B[:, 2] - A[:, 2]) * t)).min())


def own_room(a: Arm, q):
    """The least air between two sections that do not hang on each other, metres, and which two."""
    S = a.skeleton(q)
    P = points(a, q, .25)
    best = (9.0, None)
    for i in range(a.n):
        for j in range(i + 2, a.n):
            if abs(a.y[i] - a.y[j]) > a.wide[i] + a.wide[j] + .02:
                continue
            g = min(room(P[i], S[j]), room(P[j], S[i]))
            if g < best[0]:
                best = (g, (i, j))
    return best
