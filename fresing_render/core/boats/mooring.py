"""A ship made fast to a quay (task 0890b; no Blender): every rope comes from a bollard on her deck, goes through the middle of an opening her hull has for it and sags down
to a bollard on the quay. The hull says where its openings are (``ship_frame.Hull.fairleads``); nothing here knows a type of ship.

``lines(layout, model, quay, bollards, side)`` -> [``Rope``]; ``parts(ropes)`` draws them. A rope is only given when it is clear of everything on board: the next bollard, then the
next opening is tried. What stays impossible is left out.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

E = np.array
R = .05                                  # half a mooring rope's thickness, m
CLEAR = .055                            # what it keeps from everything on board besides: its own half thickness and a little


@dataclass(frozen=True)
class Lead:
    """An opening for a rope, port side: its middle on the plate, which way the plate runs there (towards the bow), out of the plate, clear breadth and height. ``posts`` = its own bollards,
    ((x, y, z of the foot, height, radius), …); without them the nearest one on deck is taken. ``free`` = half the breadth that is open in front of it."""
    at: tuple
    along: tuple
    out: tuple
    wide: float
    high: float
    posts: tuple = ()
    free: float = 0.0


@dataclass
class Rope:
    path: np.ndarray                     # from the bollard on deck to the one on the quay
    lead: Lead
    to: float                            # x of the quay's bollard
    post: tuple


def mirrored(q: Lead) -> Lead:
    y = lambda p: (p[0], -p[1], *p[2:])                                     # noqa: E731
    return Lead(y(q.at), y(q.along), y(q.out), q.wide, q.high, tuple(y(p) for p in q.posts), q.free)


# --------------------------------------------------------------------------------------------- how far a point is from the ship
def distance(P, tris) -> np.ndarray:
    """From each point to the nearest of the triangles (m x 3 x 3), exactly."""
    P, out = E(P, float), np.full(len(P), np.inf)
    if not len(tris):
        return out
    lo, hi = tris.min(1), tris.max(1)
    for i, p in enumerate(P):
        far = np.linalg.norm(np.maximum(0, np.maximum(lo - p, p - hi)), axis=1)
        q = np.argsort(far)[:400]
        q = q[far[q] < 1.5]
        if not len(q):
            out[i] = 1.5
            continue
        out[i] = _to_triangles(p, tris[q]).min()
    return out


def _to_triangles(p, T):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    best = np.full(len(T), np.inf)
    for u, v in ((a, b), (b, c), (c, a)):
        d = v - u
        t = np.clip(np.einsum("ij,ij->i", p - u, d) / np.maximum(1e-18, np.einsum("ij,ij->i", d, d)), 0, 1)
        best = np.minimum(best, np.linalg.norm(p - u - d * t[:, None], axis=1))
    n = np.cross(b - a, c - a)
    l = np.linalg.norm(n, axis=1)
    ok = l > 1e-12
    n = n / np.maximum(l, 1e-12)[:, None]
    h = np.einsum("ij,ij->i", p - a, n)
    q = p - n * h[:, None]
    inside = ok.copy()
    for u, v in ((a, b), (b, c), (c, a)):
        inside &= np.einsum("ij,ij->i", np.cross(v - u, q - u), n) >= 0
    return np.where(inside, np.minimum(best, np.abs(h)), best)


def near(parts, lo, hi) -> np.ndarray:
    """The triangles of ``parts`` that reach into a box."""
    got = []
    for p in parts:
        if len(p.V) and (p.V.max(0) > lo).all() and (p.V.min(0) < hi).all():
            t = p.V[p.T]
            got.append(t[((t.max(1) > lo) & (t.min(1) < hi)).all(1)])
    return np.concatenate(got) if got else np.zeros((0, 3, 3))


# --------------------------------------------------------------------------------------------- one rope
def _posts(model) -> list:
    """The bollards that stand on her decks: (x, y, foot, height, radius) of each post."""
    out = []
    for i, own, P in model.many:
        if i == "bitts":
            h = own.get("high", .38)
            k = h / .38
            out += [(x + s * .22 * math.cos(a), y + s * .22 * math.sin(a), z, h, .075 * k) for x, y, z, a in P for s in (-1, 1)]
    return out


def path(lead: Lead, post, to) -> np.ndarray:
    """From the post on deck through the opening to the point ``to`` on the quay."""
    o, d, n = E(lead.at, float), E(lead.along, float), E(lead.out, float)
    to, foot = E(to, float), E(post[:3], float)
    way = np.sign((to - o) @ d) or 1.0
    # in front of the plate it lies against the rim's side it leaves by, then hangs free
    lean = abs((to - o) @ d) / max(.1, (to - o) @ n)
    rim = (lead.free if lead.free else lead.wide / 2) * min(1.0, lean / 2)
    edge = o + n * .20 + d * way * min(rim, .20 * lean) - E([0, 0, .02])
    a = o - n * .18
    s = a - foot
    s[2] = 0
    side = E([s[1], -s[0], 0]) / max(1e-6, np.linalg.norm(s))                      # it leaves the post at its side, not its middle
    start = foot + side * (post[4] + R) + E([0, 0, min(.62 * post[3], max(.18, o[2] - foot[2]))])
    span = np.linalg.norm(to - edge)
    t = np.linspace(0, 1, max(12, int(span / 1.2)))[1:]
    hang = edge + (to - edge) * t[:, None] - E([0, 0, 1.0]) * (4 * .028 * span * t * (1 - t))[:, None]
    deck = start + (a - start) * np.linspace(0, 1, 5)[:, None]
    return np.concatenate([deck, [o, edge], hang])


def _along(P, step=.12) -> np.ndarray:
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out.append(a + (b - a) * (np.arange(n) / n)[:, None])
    return np.concatenate([*out, P[-1:]])


def clear(P, lead: Lead, post, parts) -> float:
    """What the rope keeps from everything on board, m, less its own half thickness; its opening and the post it is made fast to do not count."""
    Q = _along(P)
    o, d, n = E(lead.at, float), E(lead.along, float), E(lead.out, float)
    r = Q - o
    inside = (np.abs(r @ n) < .45) & (np.abs(r @ d) < max(lead.free, lead.wide / 2) + .25)
    fast = np.hypot(Q[:, 0] - post[0], Q[:, 1] - post[1]) < post[4] + R + .30
    Q = Q[~inside & ~fast]
    lo, hi = Q.min(0) - 1.5, Q.max(0) + 1.5
    return float(distance(Q, near(parts, lo, hi)).min()) - R if len(Q) else 9.0


WAYS = (("bow", 1.0, 1), ("bow", .82, 1), ("bow", .45, -1), ("stern", .04, 1), ("stern", 0.0, -1), ("stern", .16, -1))


def lines(layout, model, quay, bollards, side=1) -> list:
    """The ropes of a worked-out ship (``ship_frame.FRAME.layout``); ``model`` = all of her, ``quay`` = (how far from her middle line to the bollards, the height of their heads)."""
    h = layout.hull_put
    way = list(h.module.clearway(h.v))
    whole = type(model)([*model.parts, *way], many=model.many) if way else model
    return ropes(layout.form, h.module.fairleads(h.v), whole, (side * abs(quay[0]), quay[1]), bollards, side)


def ropes(f, leads, model, quay, bollards, side=1, ways=WAYS) -> list:
    """The ropes of a ship that lies with ``side`` at a quay. ``f`` = her form, ``leads`` = her hull's openings, ``model`` = the whole ship in her own coordinates, ``quay`` = (y, z) of the
    bollards' heads, ``bollards`` = their x. ``ways``: from which end, how far along (0 … 1 of the openings there), which way the rope runs (1 ahead)."""
    leads = [q if side > 0 else mirrored(q) for q in leads]
    posts, mid = _posts(model), (f.bow + f.stern) / 2
    fore, aft = sorted((q for q in leads if q.at[0] > mid), key=lambda q: q.at[0]), sorted((q for q in leads if q.at[0] <= mid), key=lambda q: q.at[0])
    taken, out = set(), []
    for end, share, way in ways:
        row = fore if end == "bow" else aft
        want = share * (len(row) - 1) if row else 0
        for i in sorted(range(len(row)), key=lambda i: abs(i - want)):
            if (end, i) in taken:
                continue
            got = _one(row[i], posts, model.parts, quay, bollards, way, side, {r.to for r in out})
            if got:
                taken.add((end, i))
                out.append(got)
                break
    return out


def _one(lead, posts, parts, quay, bollards, way, side, used):
    o, n = E(lead.at, float), E(lead.out, float)
    mine = list(lead.posts) or sorted((p for p in posts if p[1] * side > -1 and (E(p[:3]) - o) @ n < -.6 and abs(p[2] - lead.at[2]) < 2), key=lambda p: math.dist(p[:2], lead.at[:2]))[:6]
    y, z = quay
    for want in (22.0, 34.0, 14.0):
        for x in sorted(bollards, key=lambda x: (abs((x - o[0]) * way - want) + (6 if x in used else 0)))[:4]:
            to = E([x, y, z])
            if (to - o) @ n < 1.0 or (x - o[0]) * way < 3:
                continue
            for p in mine:
                P = path(lead, p, to)
                if clear(P, lead, p, parts) > CLEAR:
                    return Rope(P, lead, x, tuple(p))
    return None


# --------------------------------------------------------------------------------------------- drawn
def parts(got, mat="rope", sides=8) -> list:
    """The ropes with the turns round their bollards on deck and the eye over the one on the quay."""
    from ..vehicles.kit import tube
    out = []
    for q in got:
        out.append(tube("MOORING ROPE", mat, q.path, R, sides))
        x, y, z, _h, r = q.post
        a = np.linspace(0, 2 * math.pi, 17)[:-1]
        top = q.path[0][2]
        out += [tube("MOORING TURN", mat, [(x + (r + R) * math.cos(t), y + (r + R) * math.sin(t), top + (i - 1) * 2.05 * R + .02 * math.sin(t)) for t in a], R, 6, closed=True) for i in range(3)]
        e = q.path[-1]
        out.append(tube("MOORING EYE", mat, [(e[0] + .34 * math.cos(t), e[1] + .34 * math.sin(t), e[2] - .05 * math.cos(t)) for t in a], R, 6, closed=True))
    return out
