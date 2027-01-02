"""Bay windows (task 1018c): square, slanted or round in plan, from the ground or hanging, with their roof. They stand before the
wall. At close the room opens into the bay."""

from __future__ import annotations

import math

from . import Op, behind_glass
from .around import FRAME, _little_roof
from .mesh import normal
from .windows import PANE, glazing

ZINC = ("gutter", "zinc grey")


def plan(form: str, w: float, d: float, full: bool, n_round: int = 5) -> list:
    """The corners seen from above, from the wall on the left round to the wall on the right."""
    if form == "splayed":
        cut = min(.32, w*.24, d-.23)
        return [(0,0), (0,-.23), (cut,-d), (w-cut,-d), (w,-.23), (w,0)]
    if form == "half cant":
        return [(0,0), (min(.45, w*.29),-d), (w,-d), (w,0)]
    if form == "nose":
        return [(0,0), (w/2,-d), (w,0)]
    if form == "slant":
        s = min(d * .85, w * .28)
        return [(0, 0), (s, -d), (w - s, -d), (w, 0)]
    if form == "round":
        r = (w * w / 4 + d * d) / (2 * d)
        a = math.asin(min(1.0, w / 2 / r)) if d <= w / 2 else math.pi - math.asin(min(1.0, w / 2 / r))
        return [(w / 2 - r * math.sin(a * (1 - 2 * k / n_round)), r - d - r * math.cos(a * (1 - 2 * k / n_round))) for k in range(n_round + 1)]
    return [(0, 0), (0, -d), (w, -d), (w, 0)]


def _out(pts, e) -> list:
    """The same corners ``e`` metres further out, the first and last still on the wall."""
    n = len(pts)
    lines = []
    for p, q in zip(pts, pts[1:]):
        s = math.dist(p, q) or 1.0
        nx, ny = (q[1] - p[1]) / s, -(q[0] - p[0]) / s
        lines.append((nx, ny, nx * p[0] + ny * p[1] + e))
    out = []
    for k in range(n):
        a, b = lines[max(0, k - 1)], lines[min(n - 2, k)]
        if k in (0, n - 1):
            x = a[2] / a[0] if k and abs(a[0]) > .05 else b[2] / b[0] if not k and abs(b[0]) > .05 else pts[k][0] + (e if k else -e)
            out.append((x, 0.0))
            continue
        det = a[0] * b[1] - a[1] * b[0]
        out.append(((a[2] * b[1] - a[1] * b[2]) / det, (a[0] * b[2] - a[2] * b[0]) / det) if abs(det) > 1e-6
                   else (pts[k][0] + a[0] * e, pts[k][1] + a[1] * e))
    return out


def _skirt(m, pts, z0, z1, look, top=99.0, wall=False, smooth=False) -> None:
    run = 0.0
    for p, q in zip(pts, pts[1:]):
        s = math.dist(p, q)
        m.face([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], look, [(run, z0), (run + s, z0), (run + s, z1), (run, z1)], top=0.0 if wall else top, smooth=smooth)
        run += s


def _lid(m, pts, z, look, up=True) -> None:
    q = [(x, y, z) for x, y in pts]
    m.face(q if up else q[::-1], look)


def _ledge(m, pts, z0, z1, e, look) -> None:
    """A band round the bay that stands ``e`` proud."""
    o, pts = _out(pts, e), _out(pts, -.02)                               # in behind the frames, which stand a little back
    _skirt(m, o, z0, z1, look)
    for z, up in ((z1, True), (z0, False)):
        for (a, b, c, d) in zip(o, o[1:], pts[1:], pts):
            q = [(*a, z), (*b, z), (*c, z), (*d, z)]
            m.face(q if up else q[::-1], look)


def box(op) -> None:
    b = op.words["box"]
    form, d, roof = b.get("form", "square"), float(b.get("d", .7)), b.get("roof", "flat")
    e = min(.05, max(0.0, op.left - .02), max(0.0, op.right - .02))
    w = op.w + 2 * e
    leaves = max(1, int(op.word("leaves", 3)))
    n_round = max(4, min(7, leaves))
    pts = [(x - e, y) for x, y in plan(form, w, d, op.full, n_round)]
    lo, hi = float(op.words.get("from", -min(op.floor + .3, .9))), float(op.words.get("to", 0.0))
    goes_on = hi > op.h
    m, own = op.shared, op.body
    slot = b.get("look", "ground" if op.words.get("ground_storey") else "wall")
    wall = (slot, "{" + slot + "}")
    op.tag("box")
    if lo < -.02:
        masonry = slot in ("wall", "ground", "gable", "base")
        _skirt(own if masonry else m, pts, lo, -.02, wall, wall=masonry)
        if op.words.get("hangs"):                                        # its underside, on two brackets
            _lid(m, pts, lo, FRAME, up=False)
            if op.full:
                for x in (.25 * w - e, .75 * w - e):
                    m.box(x - .05, x + .05, -d * .7, 0, lo - .12, lo, FRAME, skip="bu")
                    m.box(x - .05, x + .05, -.12, 0, lo - .42, lo - .12, FRAME, skip="bu")
    ledge = ("sill", "brick #6b3527") if op.word("ledge") in ("tile", "brick") else ("sill", "{sill}") if op.word("ledge") in ("stone", "concrete") else FRAME
    _ledge(m, pts, -.07, 0.0, .05 if op.full else .04, ledge)
    # the glazed sides
    total = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
    share = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
    if form in ("nose", "splayed", "round"):
        count = [1] * len(share)
    else:
        side = max(1, round(leaves * share[0] / total)) if share[0] > .3 else 1
        count = [side, max(1, leaves - 2 * side), side]
    run = 0.0
    for (p, q), n in zip(zip(pts, pts[1:]), count):
        s = math.dist(p, q)
        if s > .12:
            sub = Op("window", s, op.h, op.level, {**{k: v for k, v in op.words.items() if k not in ("box", "over")}, "leaves": n, "head": "flat"}, use=op.use, said=op.said)
            if op.close:
                sub.words["bay_side"] = True
                sub._variant = (op.number, op.care, op.frame)
            glazing(sub, y=.012 if op.full else .004)
            t = ((q[0] - p[0]) / s, (q[1] - p[1]) / s)
            for f in list(sub.body.P):                                   # one room behind all its sides
                sub.body.P[f] = [(x + run, z) for x, z in sub.body.P[f]]
                sub.body.W[f] = (total, op.h, 0.0)
            m.add(sub.shared, (*p, 0.0), t)
            own.add(sub.body, (*p, 0.0), t)
        run += s
    if op.close:
        # Keep a single horizon behind the returns, with the sill spanning the bay.
        _lid(m, pts, .003, FRAME)
        _lid(m, pts, op.h-.003, FRAME, up=False)
        behind_glass.room(op, 0, op.w, 0, .003, op.h-.003)
        behind_glass.bay_curtains(op, pts)
        op.tag("box")
        for p in pts[1:-1]:
            if form in ("nose", "splayed", "half cant"):
                m.lathe([(.067,0),(.067,.036),(.057,.046)],FRAME,p,n=4)
            for z in ((op.h-.025,) if form in ("nose", "splayed", "half cant") else (0, op.h-.025)):
                m.lathe([(.048, z), (.048, z+.018), (.042, z+.025)], FRAME, p, n=10)
    op.tag("box")
    if op.full:                                                          # corner posts close the joints of the frames
        for p in pts[1:-1]:
            m.tube([(*p, 0.0), (*p, op.h)], .055 if form == "nose" else .042, FRAME, n=6, smooth=True)
        for x, sgn in ((pts[0], 1), (pts[-1], -1)):
            m.box(min(x[0], x[0] + sgn * .012), max(x[0], x[0] + sgn * .012), -.02, 0, 0, op.h, FRAME, skip="b")
    # the head
    h = op.h
    if goes_on:
        _ledge(m, pts, h, h + .06, .03, FRAME)
        if hi - h > .1:
            up = op.words.get("spandrel", "wall")
            _skirt(own, pts, h + .06, hi, (up, "{" + up + "}"), wall=True)
        return
    if op.close and form in ("nose", "splayed", "half cant"):
        _ledge(m, pts, h, h+.055, .05, FRAME)
        _ledge(m, pts, h+.055, h+.069, .03, FRAME)
        _ledge(m, pts, h+.069, h+.10, .072, FRAME)
    else:
        _ledge(m, pts, h, h + .10, .05, FRAME)
    op.draw("boxroof", roof)


def _bay(op) -> tuple:
    b = op.words["box"]
    e = min(.05, max(0.0, op.left - .02), max(0.0, op.right - .02))
    d = float(b.get("d", .7))
    n_round = max(4, min(7, int(op.word("leaves", 3))))
    return [(x - e, y) for x, y in plan(b.get("form", "square"), op.w + 2 * e, d, op.full, n_round)], d


def r_flat(op) -> None:
    pts, _d = _bay(op)
    op.tag("box")
    e = min(.12, max(.03, op.left - .08), max(.03, op.right - .08))
    o = _out(pts, e)
    z = op.h + .10
    _skirt(op.shared, o, z, z + .11, FRAME)
    _lid(op.shared, o, z, FRAME, up=False)
    lid = _out(pts, e + .012)
    _skirt(op.shared, lid, z + .11, z + .125, ZINC)
    _lid(op.shared, lid, z + .125, ZINC)
    _lid(op.shared, lid, z + .11, ZINC, up=False)


def r_balcony(op) -> None:
    from .balconies import railing
    r_flat(op)
    pts, _d = _bay(op)
    op.tag("rail")
    z = op.h + .225
    path = [(x, min(y, -.02)) for x, y in pts]
    railing(op.shared, (op.words.get("balcony") or {}).get("rail", "bars"), path, z, z + .95, op.level, op.said)


def r_pitched(op) -> None:
    """A small roof that leans on the wall, hipped round the corners."""
    pts, d = _bay(op)
    op.tag("box")
    e = min(.14, max(.03, op.left - .08), max(.03, op.right - .08))
    o = _out(pts, e)
    z = op.h + .10
    room = op.up - .2
    high = min(d * .85, max(.12, room))
    c = sum(x for x, _y in (o[0], o[-1])) / 2
    half = (o[-1][0] - o[0][0]) / 2
    k = max(.25, 1 - (d + e) / max(half, .1) * .75)
    top = [(c + (x - c) * k, 0.0) for x, _y in o]
    t = .05
    look = ("roof", "{roof}")
    _skirt(op.shared, o, z, z + t, FRAME)
    _lid(op.shared, o, z, FRAME, up=False)
    run = 0.0
    n = len(o)
    for i in range(n - 1):
        a, b = (*o[i], z + t), (*o[i + 1], z + t)
        s = math.dist(a, b)
        A = a if i == 0 else (*top[i], z + t + high)
        B = b if i == n - 2 else (*top[i + 1], z + t + high)
        q = [a, b, B, A]
        q = [p for j, p in enumerate(q) if math.dist(p, q[j - 1]) > 1e-6]
        faces = [q] if len(q) == 3 or _flat(q) else [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        for f in faces:
            uv = []
            for p in f:
                u = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / s
                foot = (a[0] + (b[0] - a[0]) * u / s, a[1] + (b[1] - a[1]) * u / s, a[2])
                uv.append((run + u, math.dist(p, foot)))
            op.body.face(f, look, uv, top=math.hypot(high, d))
        run += s


def _flat(q) -> bool:
    n = normal(q)
    return max(abs(sum((p[i] - q[0][i]) * n[i] for i in range(3))) for p in q) < 1e-4


def r_gable(op) -> None:
    """A small gable of its own to the street."""
    pts, d = _bay(op)
    op.tag("box")
    x0, x1 = min(x for x, _y in pts) - .08, max(x for x, _y in pts) + .08
    z = op.h + .10
    pitch = min(48.0, math.degrees(math.atan2(max(.15, op.up - .3), (x1 - x0) / 2)))
    op.shared.box(x0 + .04, x1 - .04, -d - .06, 0, z, z + .08, FRAME, skip="b")
    _little_roof(op, x0, x1, d + .12, z + .08, pitch, ("gable", "{gable}"))


def _project(op):
    # Keep the existing British apron between stacked storeys.
    from .gb import _bay as dressed

    dressed(op.words["box"]["form"])(op)


PIECES = {"box/splayed": _project, "box/half cant": _project, "box/nose": _project,
          "box/square": box, "box/slant": box, "box/round": box, "boxroof/flat": r_flat, "boxroof/pitched": r_pitched, "boxroof/balcony": r_balcony,
          "boxroof/gable": r_gable}

__all__ = ("PIECES", "plan", "PANE")
