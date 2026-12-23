"""Made-up scenes for ``core/cable_lift`` (task 0870c): a rack of three beams, a quadrant beside it, a cable over it."""

import math

import numpy as np

from fresing_render.core import cable_lift as cl
from fresing_render.core import paths


def rack(height=1.2, xs=(-3.0, 0.0, 3.0), y=0.0, wide=0.2):
    """Beams along y whose tops are at ``height``."""
    return [cl.Support(cl.Box((x - 0.5 * wide, y - 0.8, height - 0.25), (x + 0.5 * wide, y + 0.8, height)), name=f"Rack {i + 1}")
            for i, x in enumerate(xs)]


def lying(r=0.075, height=1.2, half=14.0, y=0.0, flat=4.0, bend=3.0, step=0.05):
    """A line along x over the rack, down both sides in two round bends and along the ground: left-right the same."""
    drop = height
    # an S of two arcs of radius ``bend`` that goes down by ``drop``
    a = math.acos(1.0 - drop / (2.0 * bend))
    t = np.arange(0.0, a, step / bend)
    one = np.stack([bend * np.sin(t), -bend * (1.0 - np.cos(t))], 1)
    two = np.array([bend * math.sin(a), -bend * (1 - math.cos(a))]) * 2 - one[::-1]
    side = np.concatenate([[[-flat, 0.0]], one, two, [[half - flat, -drop]]])
    x, z = side[:, 0] + flat, side[:, 1] + height + r
    right = np.stack([x, np.full_like(x, y), z], 1)[1:]
    left = right[::-1] * [-1.0, 1.0, 1.0]
    return np.concatenate([left, right])


def over_quadrant(r=0.075, radius=2.0, top=3.0, y=5.0, half=16.0, ground=0.0, foot=3.0):
    """(wheel, path): from the ground over the quadrant and down to the ground again, round bends at the ground."""
    w = paths.Wheel(np.array([0.0, y, top - radius]), np.array([0.0, 1.0, 0.0]), radius, 1)
    slope = math.radians(50.0)
    # the straight from the wheel at ``slope`` meets the ground
    tx, tz = radius * math.sin(slope), top - radius + radius * math.cos(slope)
    gx = tx + (tz - ground - r) / math.tan(slope)
    d = foot * math.tan(0.5 * slope)
    cx = gx + d
    b = [paths.Wheel(np.array([s * cx, y, ground + r + foot]), np.array([0.0, 1.0, 0.0]), foot, -1) for s in (-1, 1)]
    p = paths.solve((-half, y, ground + r), [b[0], w, b[1]], (half, y, ground + r))
    assert p.ok, p.problem
    return w, p


def standard(r=0.075, pictures=300, top=5.0, height=1.2, qtop=3.0, take=20, let_go=280, qy=5.0, **kw):
    line = lying(r, height)
    w, p = over_quadrant(r, top=qtop, y=qy)
    sup = [cl.Support(cl.Ground(0.0), name="Deck")] + rack(height) + cl.groove(w, r, a0=-math.pi / 2, a1=math.pi / 2, x=(0, 0, 1))
    mid = line[len(line) // 2] if len(line) % 2 else 0.5 * (line[len(line) // 2 - 1] + line[len(line) // 2])
    way = np.repeat(mid[None], pictures, 0)
    way[take:let_go + 1] = cl.way(mid, (0.0, qy, qtop), top, let_go - take + 1)
    way[let_go:] = way[let_go]
    way[let_go:, 2] += np.linspace(0, 2, pictures - let_go)
    return dict(start=line, radius=r, supports=sup, lifts=[cl.Lift(way, take, let_go)], over=p, **kw)


def two_hooks(d, higher=0.8, gap=2.0):
    """The same scene held at two places ``gap`` to both sides of the middle, the second one ``higher``."""
    lf = d["lifts"][0]
    line, over = d["start"], d["over"].points
    sl, sp = cl.metres(line), cl.metres(over)
    out = []
    for i, s in enumerate((-gap, gap)):
        a, b = cl._along(line, sl, sl[-1] / 2 + s), cl._along(over, sp, sp[-1] / 2 + s)
        w = np.repeat(a[None], len(lf.way), 0)
        w[lf.take:lf.let_go + 1] = cl.way(a, b, 5.0 + i * higher, lf.let_go - lf.take + 1)
        w[lf.let_go:] = b
        out.append(cl.Lift(w, lf.take, lf.let_go))
    d["lifts"] = out
    return d


def stopped(d, at=140, pictures=40):
    """The hook waits ``pictures`` pictures from picture ``at`` and makes up for it afterwards."""
    lf = d["lifts"][0]
    w, k = lf.way.copy(), np.arange(at + pictures, lf.let_go + 1)
    w[at:at + pictures] = lf.way[at]
    w[k] = lf.way[at + np.round((k - k[0]) * (lf.let_go - at) / (k[-1] - k[0])).astype(int)]
    d["lifts"] = [cl.Lift(w, lf.take, lf.let_go)]
    return d


def near_the_end(over=True, **kw):
    """Held 1 m from its end: carried onto the top of the quadrant (the path starts there), or put down at the side."""
    d = standard(**kw)
    line, p = d["start"], d["over"].points
    q = p[int(np.argmax(p[:, 2])) - 6:]
    a = cl._along(line, cl.metres(line), 1.0)
    b = cl._along(q, cl.metres(q), 1.0) if over else np.array([-9.0, 5.0, 1.5])
    F, lf = len(d["lifts"][0].way), d["lifts"][0]
    w = np.repeat(a[None], F, 0)
    w[lf.take:lf.let_go + 1] = cl.way(a, b, 4.5, lf.let_go - lf.take + 1)
    w[lf.let_go:] = b
    d["lifts"] = [cl.Lift(w, lf.take, lf.let_go)]
    d["over"], d["over_at"] = (q, 1.0) if over else (None, None)
    return d


def fixed_end(**kw):
    """The cable's start is clamped on the ground between the rack and the quadrant; path and cable both begin there."""
    d = standard(qy=3.0, **kw)

    def bow(line, middle):
        x = np.clip((np.abs(line[:, 0]) - 7.0) / 5.0, 0.0, 1.0)
        out = line.copy()
        out[:, 1] = middle + (1.5 - middle) * x * x * (3.0 - 2.0 * x)
        return out
    line, p = (cl._along(q, cl.metres(q), np.arange(0.0, cl.metres(q)[-1], 0.05)) for q in (d["start"], d["over"].points))
    line, p = bow(line, 0.0), bow(p, 3.0)
    p = p[p[:, 0] > line[0, 0] + 0.01]
    p = np.concatenate([line[:1], p])
    sl, sp, lf = cl.metres(line), cl.metres(p), d["lifts"][0]
    at = float(sp[int(np.argmax(p[:, 2]))])                 # the metre that comes to lie on the top
    a, b = cl._along(line, sl, at), cl._along(p, sp, at)
    w = np.repeat(a[None], len(lf.way), 0)
    w[lf.take:lf.let_go + 1] = cl.way(a, b, 4.5, lf.let_go - lf.take + 1)
    w[lf.let_go:] = b
    d.update(start=line, over=p, over_at=at, ends=("fixed", "lying"), lifts=[cl.Lift(w, lf.take, lf.let_go, at)])
    return d


def beside_another(y=5.45, **kw):
    """A cable already lies over a quadrant at ``y``: beside this one's, or (3.5) between the rack and this one's."""
    d = standard(qy=5.0, **kw)
    w, p = over_quadrant(d["radius"], y=y)
    d["supports"] = d["supports"] + cl.groove(w, d["radius"], a0=-math.pi / 2, a1=math.pi / 2, x=(0, 0, 1),
                                              name="First quadrant") + [cl.Support(cl.Rope(p.points, d["radius"]), name="First cable")]
    return d


def make(d):
    d = dict(d)
    return cl.Film(d.pop("start"), d.pop("radius"), d.pop("supports"), d.pop("lifts"), **d)
