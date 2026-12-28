"""The pump goes where it is asked to (task 0894h): a point is given, the turret and every joint follow – pure numbers, tested by themselves.

``Site`` = the pump as it stands: its arm, its legs (which of them are out), the cab, and what is around it – a wall, a roof, the ground. ``reach(site, point)``
gives a ``Pose`` or says in one sentence why not. In a pose nothing of the arm or its hose passes through the truck, its legs, the arm itself, the ground, the
wall or the roof; ``unfold(site, pose)`` gives the way there from the road, the way the driver does it: A up, the turret, then B, C, D …, A down to where it
belongs – and holds the same rule all along it.

A point is (x, y, z) in metres: x forward and y to the left of the turret's axis, z above the ground: where the end of the hose shall be.
"""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass

import numpy as np

from . import pump_arm as PA, pump_stand as PS

HOSE_Y = -.844                                                 # the hose hangs beside the arm, on a swivel at the pipe's end
PAST = .10                                                     # the swivel is this far behind the last joint line's end
AIR = .10                                                      # kept free of everything, metres
ALONG = (.07, .11)                                             # how far the concrete pipe, and the hose tied to the last section, stand out of the sections
CLOSE = .02                                                    # between two sections: they are made to lie that close
STRIP = (-.93, .70)                                            # from the hose to the outer lane of the pipe, across
SMALL_SIDE = math.sin(math.radians(6))                         # to a side with its legs in the arm may point no further than this


@dataclass(frozen=True)
class Pose:
    turn: float                                                # the turret, degrees: 0 = the arm over the rear, 90 = to the right, -90 = to the left, 180 = to the front
    q: tuple                                                   # A lifted, B, C … opened: degrees
    hose: float = 3.0

    def but(self, turn=None, q=None):
        return Pose(self.turn if turn is None else float(turn), self.q if q is None else tuple(float(c) for c in q), self.hose)


@dataclass(frozen=True)
class Site:
    size: int = 42
    fold: str = "both"
    legs: str = "swing"
    out: tuple = ("front.L", "front.R", "rear.L", "rear.R")    # the legs that stand out; none = on the road
    wall: tuple = ()                                           # (metres from the turret's axis, height above the ground, its direction in degrees like ``Pose.turn``)
    roof: tuple = ()                                           # (where it begins, its underside above the ground, direction)
    hose: float = 3.0
    cab_roof: float = 3.05
    frame_z: float = 1.06
    cab_gap: float = .12
    lid: bool = False                                          # the hopper's lid stands open
    thick: float = .35                                         # the wall's and the roof's

    @property
    def arm(self):
        return PA.arm(self.size, self.fold)


def _way(turn):
    """The arm's direction at this turn, and its own left hand folded (y), as (x, y)."""
    t = math.radians(turn)
    return np.array([-math.cos(t), -math.sin(t)]), np.array([-math.sin(t), math.cos(t)])


@functools.lru_cache(64)
def _posts(site: Site):
    """What stands in the way as outlines round the turret's axis (x forward, y left): [(what, (k, 2), from z, to z)], z above the frame."""
    out = [(p.what, np.array([(PA.TURRET - d, y) for d, y in p.outline]), -99.0, p.top)
           for p in PS.truck(site.size, site.fold, site.legs, site.out, site.cab_roof, site.frame_z, site.cab_gap, site.lid)]
    for what, w in (("wall", site.wall), ("roof", site.roof)):
        if w:
            at, high, way = w
            u, n = _way(way)
            deep = site.thick if what == "wall" else 60.0
            o = np.array([u * at - n * 80, u * (at + deep) - n * 80, u * (at + deep) + n * 80, u * at + n * 80])
            z = high - site.frame_z
            out.append((what, o, *((-99.0, z) if what == "wall" else (z, z + site.thick))))
    return out


def _strip(poly, lo, hi):
    """The part of an outline (u, v) with v between these: its least and largest u, or None."""
    P = poly
    for s in (1, -1):
        v = (hi if s > 0 else -lo) - s * P[:, 1]
        Q, w = np.roll(P, -1, 0), np.roll(v, -1)
        got = []
        for a, b, p, q in zip(v, w, P, Q):
            if a >= 0:
                got.append(p)
            if (a > 0) != (b > 0) and a != b:
                got.append(p + (q - p) * (a / (a - b)))
        if len(got) < 2:
            return None
        P = np.array(got)
    return float(P[:, 0].min()), float(P[:, 0].max())


def obstacles(site: Site, turn: float, strip=STRIP) -> list:
    """In the arm's plane at this turn: [(what, u0, u1, z0, z1)]."""
    u, n = _way(turn)
    out = [("ground", -99.0, 99.0, -99.0, -site.frame_z)]
    for what, P, z0, z1 in _posts(site):
        got = _strip(np.column_stack([P @ u, P @ n]), *strip)
        if got:
            out.append((what, *got, z0, z1))
    return out


# --------------------------------------------------------------------------------------------- is it clear
@functools.lru_cache(64)
def _marks(size, fold, step=.25):
    """Points along every section in its own frame, (section, x, n, half thickness), and the pairs that could touch."""
    a = PA.arm(size, fold)
    rows = []
    for k, b in enumerate(a.bones):
        cut = [b[:1]]
        for p, r in zip(b, b[1:]):
            m = max(1, math.ceil(np.hypot(*(r - p)[:2]) / step))
            cut.append(p + (r - p) * (np.arange(1, m + 1) / m)[:, None])
        rows.append(np.concatenate(cut))
    pairs = [(i, j) for i in range(a.n) for j in range(i + 2, a.n) if abs(a.y[i] - a.y[j]) <= a.wide[i] + a.wide[j] + .02]
    return rows, pairs


def _placed(a, q, rows):
    """Those points at many openings (m, n): per section (m, k, 2)."""
    P, X, N = a.frames(q)
    return [P[:, k, None] + r[None, :, :1] * X[:, k, None] + r[None, :, 1:2] * N[:, k, None] for k, r in enumerate(rows)], P


def swivel(a, J):
    """Where the hose hangs (…, 2): a hand's breadth behind the last section's end."""
    v = J[..., -1, :] - J[..., -2, :]
    return J[..., -1, :] + v * (PAST / a.long[-1])


def _gap(A, ra, B, rb):
    """The least air between points (m, i, 2) and lines through (m, j, 2)."""
    p, v = B[:, :-1], B[:, 1:] - B[:, :-1]
    w = A[:, :, None] - p[:, None]
    t = np.clip((w * v[:, None]).sum(-1) / np.maximum((v * v).sum(-1), 1e-9)[:, None], 0, 1)
    d = w - t[..., None] * v[:, None]
    return (np.sqrt((d * d).sum(-1)) - ra[None, :, None] - (rb[None, None, :-1] + (rb[1:] - rb[:-1])[None, None] * t)).min((1, 2))


def air(site: Site, turn: float, Q, hose=None, legs_only=False):
    """For many openings (m, n) at one turn: the least air to the things around (m,) and between the arm's own sections (m,); what is nearest [(what)]."""
    a, Q = site.arm, np.atleast_2d(np.asarray(Q, float))
    rows, pairs = _marks(site.size, site.fold)
    P, J = _placed(a, Q, rows)
    pts = np.concatenate(P, 1)
    r = np.concatenate([w[:, 2] for w in rows])
    hang = site.hose if hose is None else hose
    if hang:                                                                   # the hose hangs from the arm's end
        end, s = swivel(a, J), np.linspace(0, hang, 9)
        pts = np.concatenate([pts, np.stack([np.repeat(end[:, None, 0], 9, 1), end[:, None, 1] - s], -1)], 1)
        r = np.concatenate([r, np.full(9, .08)])
    own = np.concatenate([np.full(len(w), k) for k, w in enumerate(rows)] + ([np.full(9, a.n)] if hang else []))
    hung = np.zeros(len(r), bool)
    hung[len(r) - 9 if hang else len(r):] = True
    more = np.where(own == a.n, 0.0, np.where((own == a.n - 1) & (not hang), ALONG[1], ALONG[0]))
    best, name = np.full(len(Q), 9.0), np.zeros(len(Q), int)
    folded = (Q[:, 1:] < 1e-9).all(1)                                          # it lies on its rest, close to the legs' tops, and comes straight up from there
    obs = obstacles(site, turn)
    for i, (what, u0, u1, z0, z1) in enumerate(obs):
        dx = np.maximum(np.maximum(u0 - pts[..., 0], pts[..., 0] - u1), 0)
        dz = np.maximum(np.maximum(z0 - pts[..., 1], pts[..., 1] - z1), 0)
        g = np.sqrt(dx * dx + dz * dz) - r - np.where(folded[:, None] & (what in ("arm rest", "leg", "deck")), 0.0, more)
        if what == "rail":                                                     # folded it lies between the two
            g = np.where(folded[:, None], 9.0, g)
        if what == "ground":                                                   # the hose may come down to it
            g = np.where(hung, 1.0 + np.minimum(0, pts[..., 1] - z1 + .001) * 1e3, g)
        g = g.min(1)
        name = np.where(g < best, i, name)
        best = np.minimum(best, g)
    turret = own > 0                                                           # the other sections and the turret's own column
    dx, dz = np.maximum(np.abs(pts[..., 0]) - .62, 0), np.maximum(pts[..., 1] - PA.TOP, 0)
    g = np.where(turret, np.sqrt(dx * dx + dz * dz) - r, 9.0).min(1)
    name = np.where(g < best, len(obs), name)
    best = np.minimum(best, g)
    mine = np.full(len(Q), 9.0)
    for i, j in pairs:
        mine = np.minimum(mine, np.minimum(_gap(P[i], rows[i][:, 2], P[j], rows[j][:, 2]), _gap(P[j], rows[j][:, 2], P[i], rows[i][:, 2])))
    words = [o[0] for o in obs] + ["turret"]
    return best, mine, [words[i] for i in name]


def clear(site: Site, pose: Pose, least=0.0) -> str:
    """"" when the pose is a good one, else what is wrong with it."""
    a, q = site.arm, np.array(pose.q)
    if abs(pose.turn) > PA.TURN + 1e-6 or (q < -1e-6).any() or (q > a.most + 1e-6).any():
        return "a joint is past its end stop"
    if not site.out and (abs(pose.turn) > 1e-6 or (np.abs(q) > 1e-6).any()):
        return "the legs are not out"
    around, own, what = air(site, pose.turn, q, pose.hose)
    if own[0] < min(CLOSE, .02) - 1e-6:
        return "two sections touch"
    if around[0] < least - 1e-9:
        return f"it touches the {what[0]}"
    return ""


# --------------------------------------------------------------------------------------------- where is what
def hose_end(site: Site, pose: Pose):
    """(x, y, z) of the hose's lower end, from the turret's axis and the ground."""
    u, z = swivel(site.arm, site.arm.at(np.array(pose.q)))
    along, left = _way(pose.turn)
    x, y = along * u + left * HOSE_Y
    return float(x), float(y), float(z + site.frame_z - pose.hose)


def heading(point):
    """The turret's turn that brings the hose over a point, and how far out the arm's end is then; None = too close to the turret's axis."""
    far = math.hypot(*point[:2])
    if far < abs(HOSE_Y) + .06:
        return None
    u = math.sqrt(far * far - HOSE_Y ** 2)
    turn = math.degrees(math.atan2(point[1], point[0]) - math.atan2(HOSE_Y, -u))
    return (turn + 180) % 360 - 180, u


def sides(site: Site):
    """Where the arm must not go: "left" / "right" when the legs of that side are in."""
    return [n for n, s in (("left", ".L"), ("right", ".R")) if "front" + s not in site.out or "rear" + s not in site.out]


def allowed(site: Site, turn: float) -> str:
    """"" or the sentence why the arm may not point there."""
    y = -math.sin(math.radians(turn))
    for s in sides(site):
        if (y if s == "left" else -y) > SMALL_SIDE:
            return f"The legs on the {s} are not out: the arm may not go to that side"
    return ""


# --------------------------------------------------------------------------------------------- the joints follow
LAST, UPRIGHT = math.radians(-38), math.radians(66)                            # how the last section likes to point, and the first


def _bends(a, Q):
    """The angle between a section and the one before it, radians: 0 = in line, - = it bends down."""
    return a.base[1:] - a.side[1:] * np.radians(Q[:, 1:])


def comfort(a, Q):
    """How far an arm is from the way a driver holds it: one even bow, first up, the last section sloping down. Smaller = better."""
    k = _bends(a, Q)
    t0 = a.base[0] + np.radians(Q[:, 0])
    return ((k - k.mean(1, keepdims=True)) ** 2).sum(1) + 1.6 * (np.maximum(0, k) ** 2).sum(1) + .35 * (t0 + k.sum(1) - LAST) ** 2 + .12 * (t0 - UPRIGHT) ** 2


def _slope(a, Q):
    """Its slope by the openings, a radian."""
    k = _bends(a, Q)
    t0 = a.base[0] + np.radians(Q[:, 0])
    end = .7 * (t0 + k.sum(1) - LAST)
    g = 2 * (k - k.mean(1, keepdims=True)) + 3.2 * np.maximum(0, k) + end[:, None]
    return np.concatenate([(.24 * (t0 - UPRIGHT) + end)[:, None], -a.side[1:] * g], 1)


def follow(a, Q, goal, rounds=40, ease=0.0):
    """Many openings (m, n) moved until the arm's end is at ``goal`` (u, z): damped least squares, kept within the end stops; ``ease`` = how much they are
    drawn to a comfortable bow meanwhile. Returns (openings, metres left)."""
    Q = np.clip(np.asarray(Q, float), 0, a.most)
    way = np.concatenate([[1.0], -a.side[1:].astype(float)])
    for k in range(rounds):
        P = a.at(Q)
        end = swivel(a, P)
        r = goal - end
        d = end[:, None] - P[:, :-1]
        J = np.stack([-d[..., 1], d[..., 0]], 1) * way                           # (m, 2, n) metres a radian
        stuck = ((Q <= 1e-9) & (np.einsum("mc,mcn->mn", r, J) < 0)) | ((Q >= a.most - 1e-9) & (np.einsum("mc,mcn->mn", r, J) > 0))
        J = np.where(stuck[:, None], 0, J)
        A = J @ J.transpose(0, 2, 1) + 1e-3 * np.eye(2)
        s = np.linalg.solve(A, np.minimum(1, 6 / np.maximum(1e-9, np.hypot(*r.T)))[:, None, None] * r[..., None])[..., 0]
        step = np.einsum("mcn,mc->mn", J, s)
        if ease and k < rounds - 10:
            g = -ease * _slope(a, Q)
            step += g - np.einsum("mcn,mc->mn", J, np.linalg.solve(A, np.einsum("mcn,mn->mc", J, g)[..., None])[..., 0])
        Q = np.clip(Q + np.degrees(np.clip(step, -.5, .5)), 0, a.most)
    return Q, np.hypot(*(goal - swivel(a, a.at(Q))).T)


@functools.lru_cache(16)
def _starts(size, fold, many=260, seed=5):
    """Where the search begins: bows of every kind, and openings at random."""
    a, rnd = PA.arm(size, fold), np.random.default_rng(seed)
    out = []
    for up in np.linspace(5, 95, 10):
        for bow in np.linspace(-1.05, .15, 8):                                  # radians a joint
            out.append([up, *np.degrees((bow - a.base[1:]) / -a.side[1:])])
    R = rnd.uniform(0, 1, (many - len(out), a.n)) * a.most
    return np.clip(np.concatenate([np.array(out), R]), 0, a.most)


class CannotReach(ValueError):
    """Why the arm does not go there, as a sentence."""


def over(site: Site, turn: float):
    """The same direction so that the turret, turning there from the rear, never points to a side whose legs are in; None = it cannot."""
    for t in (turn, turn - math.copysign(360.0, turn)):
        if abs(t) <= PA.TURN and not any(allowed(site, float(w)) for w in np.linspace(0, t, 1 + math.ceil(abs(t) / 3))):
            return t
    return None


def reach(site: Site, point, hose=None, near=None) -> Pose:
    """The pose that brings the hose's end to a point (x, y, z). Raises ``CannotReach`` with a sentence. ``near`` = a pose it should rather stay close to."""
    a, hose = site.arm, site.hose if hose is None else hose
    x, y, z = (float(c) for c in point)
    if not site.out:
        raise CannotReach("The legs are not out: put them out first")
    if z < -1e-6 and not math.isfinite(z) or not all(map(math.isfinite, (x, y, z))):
        raise CannotReach("That is not a place")
    got = heading((x, y))
    if got is None:
        raise CannotReach("That is over the pump itself: the hose hangs beside the arm and cannot get so close to the turret")
    turn, u = got
    no = allowed(site, turn)
    if no:
        raise CannotReach(no)
    turn = over(site, turn)
    if turn is None:
        raise CannotReach("The arm would have to turn over the side whose legs are not out")
    if z < -1e-6:
        raise CannotReach("That is under the ground")
    z = max(z, 0.0)
    goal = np.array([u, z + hose - site.frame_z])
    d = float(np.hypot(*(goal - a.joints[0])))
    if d > a.reach + PAST - .01:
        if d > 500:
            raise CannotReach(f"Far too far: the arm is {a.reach + PAST:.1f} m long")
        raise CannotReach(f"Too far: from the turret to there the arm would have to be {math.ceil(d * 10 + .1) / 10:.1f} m long, it is {math.floor((a.reach + PAST) * 10) / 10:.1f} m")
    best = None
    for tries, (start, ease) in enumerate(((_starts(site.size, site.fold), .10), (_starts(site.size, site.fold), 0.0), (_starts(site.size, site.fold, 1500, 11), 0.0))):
        Q, left = follow(a, start if near is None or tries else np.concatenate([start, [near.q]]), goal, 60 if ease else 34, ease)
        Q = Q[left < 2e-3]
        if not len(Q):
            continue
        cost = comfort(a, Q) if near is None else (np.radians(Q - np.array(near.q)) ** 2).sum(1)
        k = np.argsort(cost)
        Q, cost = Q[k], cost[k]
        for i in range(0, len(Q), 48):                                          # the best ones first
            around, own, _ = air(site, turn, Q[i:i + 48], hose)
            ok = np.flatnonzero((around >= AIR) & (own >= CLOSE))
            if len(ok):
                best = Q[i + ok[0]]
                break
        if best is not None:
            return Pose(float(turn), tuple(float(c) for c in best), hose)
        why = _why(site, turn, Q[:96], hose)
    if "why" not in locals():
        near_ = d < 3
        raise CannotReach("Too close to the turret: the arm cannot fold that far" if near_ else "The arm's joints do not bend that way")
    raise CannotReach(f"No way to hold the arm there that keeps clear of {why}")


def _why(site, turn, Q, hose):
    around, own, what = air(site, turn, Q, hose)
    bad = [w for w, g in zip(what, around) if g < AIR]
    if not bad:
        return "itself"
    most = max(set(bad), key=bad.count)
    return {"ground": "the ground", "cab": "the cab", "leg": "the legs", "drum": "the mixer drum", "lid": "the hopper's lid", "turret": "the turret", "wall": "the wall", "roof": "the roof"}.get(most, "the truck")


# --------------------------------------------------------------------------------------------- the way there
def _between(p: Pose, q: Pose, step=3.0) -> list:
    """From one pose to the next in even steps; the first left out."""
    a, b = np.array([p.turn, *p.q]), np.array([q.turn, *q.q])
    m = max(1, math.ceil(np.abs(b - a).max() / step))
    return [Pose(float(c[0]), tuple(float(x) for x in c[1:]), q.hose) for c in (a + (b - a) * np.arange(1, m + 1)[:, None] / m)]


def _airs(site, poses):
    """The least air round each of these (m,), those at one turn worked out together; None when one of them touches itself or points where it may not."""
    out, i = [], 0
    while i < len(poses):
        j = i
        while j < len(poses) and abs(poses[j].turn - poses[i].turn) < 1e-9:
            j += 1
        if allowed(site, poses[i].turn):
            return None
        around, own, _ = air(site, poses[i].turn, [p.q for p in poses[i:j]], poses[i].hose)
        if around.min() < 0.0 or own.min() < CLOSE - 1e-9:
            return None
        out.append(around)
        i = j
    return np.concatenate(out)


def _moves(site, poses):
    """How far the point of the arm that moves most goes from each of these to the next, at most (m - 1,)."""
    a, J = site.arm, site.arm.frames(np.array([p.q for p in poses]))[0]
    J = np.concatenate([J, swivel(a, J)[:, None]], 1)
    turn = np.radians(np.abs(np.diff([p.turn for p in poses])))
    return (np.hypot(*np.moveaxis(np.diff(J, axis=0), -1, 0)) + (np.abs(J[1:, :, 0]) + 1.0) * turn[:, None]).max(1)


STRIDE = .30                                                                    # less than a wall is thick: nothing is stepped over


def _good(site, poses, start=None) -> bool:
    """Is every one of these clear, and all between them (from ``start`` on)? Where something is nearer than a step is long, it looks in between."""
    if (got := _airs(site, poses)) is None:
        return False
    if start is not None:
        poses, got = [Pose(start.turn, start.q, poses[0].hose), *poses], np.concatenate([[0.0], got])
    if len(poses) < 2:
        return True
    more = []
    for p, q, g, m in zip(poses, poses[1:], got[:-1] + got[1:], _moves(site, poses)):
        if m > STRIDE and g < m:
            k = math.ceil(m / STRIDE)
            u, v = np.array([p.turn, *p.q]), np.array([q.turn, *q.q])
            more += [Pose(float(c[0]), tuple(float(x) for x in c[1:]), q.hose) for c in u + (v - u) * np.arange(1, k)[:, None] / k]
    return not more or _airs(site, more) is not None


def ways(site: Site, goal: Pose):
    """Stops on the way from the road to a pose, the usual way first: [(what the driver does, pose)]."""
    a = site.arm
    n, none = a.n, [0.0] * a.n
    line = np.minimum(a.straight(), a.most)
    names = "ABCDEF"
    for up in dict.fromkeys((min(95.0, max(goal.q[0], 90.0)), 95.0, 80.0, 70.0, max(goal.q[0], 45.0))):
        for order in (range(1, n), range(n - 1, 0, -1)):
            for later in (False, True):                                         # the turret turns before the arm opens, or after
                q, stops = list(none), []
                q[0] = up
                stops.append(("A up", Pose(0.0, tuple(q), goal.hose)))
                turn = 0.0
                if not later:
                    turn = goal.turn
                    stops.append(("the turret", Pose(turn, tuple(q), goal.hose)))
                for k in order:
                    q[k] = goal.q[k]
                    stops.append((f"{names[k]} opens", Pose(turn, tuple(q), goal.hose)))
                if later:
                    turn = goal.turn
                    stops.append(("the turret", Pose(turn, tuple(q), goal.hose)))
                stops.append(("A to its place", goal))
                yield stops
    for turn in (goal.turn, 0.0):                                               # opened in line upwards, then all joints together
        q = [92.0, *none[1:]]
        stops = [("A up", Pose(0.0, tuple(q), goal.hose)), ("the turret", Pose(turn, tuple(q), goal.hose))]
        for k in range(1, n):
            q[k] = float(line[k])
            stops.append((f"{names[k]} opens", Pose(turn, tuple(q), goal.hose)))
        stops += [("the turret", Pose(goal.turn, tuple(q), goal.hose)), ("all joints to their place", goal)]
        yield stops


def unfold(site: Site, goal: Pose, step=3.0) -> list:
    """The way from the road to a pose: [(what the driver does, [poses])], all of them clear. The pose itself when nothing of that is (CannotReach)."""
    for stops in ways(site, goal):
        at, out, ok = Pose(0.0, (0.0,) * site.arm.n, 0.0), [], True
        for word, p in stops:
            part = _between(at, p, step)
            if p is not goal:                                                   # the hose is tied to the last section until the arm is open
                part = [Pose(q.turn, q.q, 0.0) for q in part]
            if not _good(site, part, at):
                ok = False
                break
            out.append((word, part))
            at = p
        if ok:
            return out
    raise CannotReach("There is no way to unfold the arm to there that keeps clear of what stands around")

