"""The second end of a cable that comes off a spool (task 0532g, study 0532 note n3): the cable is finite. No Blender.

The cable is solved as always, from the spool to the sea. Once more is paid out than was on the spool, its end has come
off and runs along the same route: ``trim`` cuts the drawn cable at ``tail`` metres from the spool (every moment keeps
its number of points: those the end has passed are spread over the first piece after it). Units: whatever the points
have; ``s`` and ``tail`` in one unit.

``span`` is the hanging piece between the wheel before a quadrant and the quadrant, ``advance`` how far the vessel goes
on while a held end goes down (both: the catenary of ``core/catenary.py``, metres)."""

from __future__ import annotations

import numpy as np


def tail_of(pay, off_at):
    """Metres from where the cable leaves its spool to its end (0 while it is still on it)."""
    return np.maximum(np.asarray(pay, dtype=float) - float(off_at), 0.0)


def place_at(points, s, tail):
    """(F, 3): the point ``tail`` along each moment's cable (``points`` (F, n, 3), ``s`` (F, n))."""
    points, s = np.asarray(points, float), np.asarray(s, float)
    tail = np.broadcast_to(np.asarray(tail, float), s.shape[:1])
    n = s.shape[1]
    j = np.clip((s <= tail[:, None]).sum(axis=1) - 1, 0, n - 2)
    f = np.arange(len(s))
    ds = s[f, j + 1] - s[f, j]
    t = np.clip((tail - s[f, j]) / np.where(ds > 0.0, ds, 1.0), 0.0, 1.0)
    return points[f, j] + t[:, None] * (points[f, j + 1] - points[f, j])


def trim(points, s, tail):
    """(points, s) from the end at ``tail`` on; a moment with tail 0 is returned as it is, bit for bit."""
    points, s = np.array(points, float), np.array(s, float)
    tail = np.broadcast_to(np.asarray(tail, float), s.shape[:1])
    cut = np.flatnonzero(tail > 0.0)
    if not len(cut):
        return points, s
    at = place_at(points[cut], s[cut], tail[cut])
    n = s.shape[1]
    for k, f in enumerate(cut):
        j = int(np.searchsorted(s[f], tail[f], side="right"))       # the first point past the end
        j = min(max(j, 1), n - 1)
        t = np.arange(j) / float(j)
        s1, p1 = s[f, j], points[f, j].copy()
        points[f, :j] = at[k] + t[:, None] * (p1 - at[k])
        s[f, :j] = tail[f] + t * (s1 - tail[f])
    return points, s


def passed(first, counts, s, tail):
    """(F, W) bool: the end has gone past the whole arc on each wheel (the cable is no longer on it)."""
    s = np.asarray(s, float)
    last = np.asarray(first, int) + np.asarray(counts, int) - 1
    return s[:, last] <= np.asarray(tail, float).reshape(-1, 1)


def pad(points, s, n: int, lead: int):
    """The same cable with ``n`` points, ``lead`` of the extra ones on its first piece and the rest on its last."""
    points, s = np.asarray(points, float), np.asarray(s, float)
    extra = n - s.shape[1]
    lead = int(min(max(lead, 0), extra))
    back = extra - lead
    out_p, out_s = [], []
    if lead:
        t = np.arange(lead + 1) / (lead + 1.0)
        out_p.append(points[:, :1] + t[None, :, None] * (points[:, 1:2] - points[:, :1]))
        out_s.append(s[:, :1] + t[None] * (s[:, 1:2] - s[:, :1]))
        points, s = points[:, 1:], s[:, 1:]
    if back:
        t = np.arange(1, back + 1) / (back + 1.0)
        end_p, end_s = points[:, -1:], s[:, -1:]
        a_p, a_s = points[:, -2:-1], s[:, -2:-1]
        out_p += [points[:, :-1], a_p + t[None, :, None] * (end_p - a_p), end_p]
        out_s += [s[:, :-1], a_s + t[None] * (end_s - a_s), end_s]
    else:
        out_p.append(points)
        out_s.append(s)
    return np.concatenate(out_p, axis=1), np.concatenate(out_s, axis=1)


def slack(a, h):
    """m (≤ 0): how much less far a touching-down catenary of parameter ``a`` and height ``h`` reaches than it is long. It
    grows with a: from -h (it hangs straight down) to 0 (pulled flat). The cable's length and the ground it covers are
    known, so this is what the vessel's way on is worked out from."""
    a, h = np.maximum(np.asarray(a, float), 1e-9), np.maximum(np.asarray(h, float), 0.0)
    return a * np.arccosh(1.0 + h / a) - np.sqrt(h * h + 2.0 * a * h)


# ---------------------------------------------------------------------------------------------------------------------
# the piece between two wheels, hanging
# ---------------------------------------------------------------------------------------------------------------------

SPAN_ROUNDS = 24            # rounds for the two touching points (it stops when they stand still)
SPAN_TOL = 1e-5             # m
LEAST = 1e-3                # m: two touching points nearer than this in plan have no hanging piece between them


def _acosh(x):
    return np.arccosh(np.maximum(x, 1.0))


def _fit(D, h1, h2):
    """(a, x1, x2, ok): the taut catenary z = a cosh(x / a) over its own directrix that is ``h1`` high at x1 and ``h2``
    at x2 = x1 + D. The pull is known by the heights, so ``a`` is found, not chosen."""
    lo_h, hi_h = np.minimum(h1, h2), np.maximum(h1, h2)
    ok = (D > LEAST) & (lo_h > 1e-6)
    lo_h, hi_h, D_ = np.where(ok, lo_h, 1.0), np.where(ok, hi_h, 2.0), np.where(ok, D, 0.1)
    side = D_ <= lo_h * _acosh(hi_h / lo_h)                 # both on one side of the lowest point
    # one side: the distance grows with a from 0; both sides: from its peak down to where the lowest point is an end
    lo, hi = np.zeros_like(D_), lo_h.copy()
    if (~side).any():
        l, h = lo.copy(), hi.copy()                         # (the peak: where the slope of the (concave) distance is 0)
        for _ in range(60):
            m = 0.5 * (l + h)
            up = _acosh(lo_h / m) + _acosh(hi_h / m) - lo_h / np.sqrt(np.maximum(lo_h ** 2 - m * m, 1e-300)) \
                - hi_h / np.sqrt(np.maximum(hi_h ** 2 - m * m, 1e-300)) > 0.0
            l, h = np.where(up, m, l), np.where(up, h, m)
        top = 0.5 * (l + h)
        lo = np.where(side, lo, top)
        ok &= side | (top * (_acosh(lo_h / top) + _acosh(hi_h / top)) >= D_)
    for _ in range(60):
        m = np.maximum(0.5 * (lo + hi), 1e-12)
        one, two = _acosh(lo_h / m), _acosh(hi_h / m)
        far = np.where(side, m * (two - one) < D_, m * (two + one) > D_)
        lo, hi = np.where(far, m, lo), np.where(far, hi, m)
    a = np.maximum(0.5 * (lo + hi), 1e-12)
    x1, x2 = a * _acosh(h1 / a), a * _acosh(h2 / a)
    down = h1 >= h2
    return a, np.where(side & ~down, x1, -x1), np.where(side & down, -x2, x2), ok


def span(c1, k1, r1, c2, k2, r2, z0, leave=None) -> dict:
    """The cable hanging from wheel 1 to wheel 2 when its pull is its weight x its height over the level ``z0`` (F,) –
    the level the cable below wheel 2 has: round a wheel without friction it is one level all along, so at the moment
    wheel 2 first touches the cable both are one curve. ``c`` (F, 3) centres, ``k`` (F, 3) unit axes the cable turns about,
    ``r`` radii (m). ``leave(d)`` → (P1, wrap): where wheel 1 is left when the cable leaves it along d (its end minded).
    Returns P1, P2 (F, 3), a, x1, x2, u (F, 3, the way in plan), length and ok (else: no such piece, keep the straight)."""
    c1, k1, c2, k2 = (np.asarray(v, float) for v in (c1, k1, c2, k2))
    z0 = np.asarray(z0, float)

    def on(c, k, r, d):
        e = d - (d * k).sum(1, keepdims=True) * k
        n = np.linalg.norm(e, axis=1, keepdims=True)
        return c + float(r) * np.cross(e / np.maximum(n, 1e-12), k)

    leave = leave or (lambda d: on(c1, k1, r1, d))
    d1 = c2 - c1
    d1 = d1 / np.maximum(np.linalg.norm(d1, axis=1, keepdims=True), 1e-12)
    d2 = d1
    P1, P2 = leave(d1), on(c2, k2, r2, d2)
    for _ in range(SPAN_ROUNDS):
        v = P2 - P1
        D = np.hypot(v[:, 0], v[:, 1])
        u = np.stack([v[:, 0], v[:, 1], np.zeros(len(v))], axis=1) / np.maximum(D, 1e-12)[:, None]
        a, x1, x2, ok = _fit(D, P1[:, 2] - z0, P2[:, 2] - z0)

        def along(x):
            c = np.cosh(np.clip(x / a, -50.0, 50.0))
            return u / c[:, None] + np.array([0.0, 0.0, 1.0]) * np.tanh(np.clip(x / a, -50.0, 50.0))[:, None]
        n1 = np.where(ok[:, None], leave(np.where(ok[:, None], along(x1), d1)), P1)
        n2 = np.where(ok[:, None], on(c2, k2, r2, np.where(ok[:, None], along(x2), d1)), P2)
        far = max(float(np.abs(n1 - P1).max(initial=0.0)), float(np.abs(n2 - P2).max(initial=0.0)))
        P1, P2 = n1, n2
        if far < SPAN_TOL:
            break
    v = P2 - P1
    D = np.hypot(v[:, 0], v[:, 1])
    u = np.stack([v[:, 0], v[:, 1], np.zeros(len(v))], axis=1) / np.maximum(D, 1e-12)[:, None]
    a, x1, x2, ok2 = _fit(D, P1[:, 2] - z0, P2[:, 2] - z0)
    q1, q2 = np.clip(x1 / a, -50.0, 50.0), np.clip(x2 / a, -50.0, 50.0)
    return {"P1": P1, "P2": P2, "a": a, "x1": x1, "x2": x2, "u": u, "z0": z0, "ok": ok & ok2,
            "length": a * (np.sinh(q2) - np.sinh(q1))}


def span_points(sp: dict, t) -> np.ndarray:
    """(F, n, 3): the points at the shares ``t`` (n,) of the hanging piece's length."""
    a, x1 = sp["a"][:, None], sp["x1"][:, None]
    s = a * np.sinh(np.clip(x1 / a, -50.0, 50.0)) + sp["length"][:, None] * np.asarray(t, float)[None]
    x = a * np.arcsinh(s / a)
    out = sp["P1"][:, None] + sp["u"][:, None] * (x - x1)[..., None]
    out[..., 2] = sp["z0"][:, None] + np.sqrt(a * a + s * s)
    return out
