"""What a machine goes on (task 0891a): two, three, four or eight wheels, or tracks."""
from __future__ import annotations

from ..kit import Model
from ._kit import SIDE, TOP, Bench, Field, Option, Run, math, np, plate, rbox, revolve, rounded  # noqa: F401


def tracks_of(v) -> tuple:
    """Half the distance between the front and the rear wheels' middles."""
    out = (v.width - v.tyre_w) / 2
    back = (v.width * (.91 if v.steer == "rear" else 1.0) - v.rear_w) / 2
    return round(out, 4), round(back, 4)


def two(v):
    return [(0.0, tracks_of(v)[0], True, False, False, False)]


def three(v):
    return [(0.0, tracks_of(v)[0], True, False, True, False), (-v.wheelbase, round(v.rear_w / 2 + .028, 4), False, True, False, False)]


def four(v, twin=False):
    a, b = tracks_of(v)
    return [(0.0, a, True, v.steer in ("front", "all"), True, twin), (-v.wheelbase, b, False, v.steer in ("rear", "all"), v.steer != "rear", False)]


def eight(v):
    a, b = tracks_of(v)
    d = 2 * v.tyre_r + .14
    return [(0.0, a, True, True, True, False), (-d, a, True, v.steer == "all", True, False), (-v.wheelbase + d, b, False, False, True, False), (-v.wheelbase, b, False, v.steer == "all", True, False)]


def loop(L, r, grow=0.0, n=12):
    """A track's outline round wheels of radius ``r`` at x = 0 and -``L``, standing on z = 0."""
    a = np.radians(np.linspace(90, -90, n))
    R = r + grow
    return np.array([(R * math.cos(t), r + R * math.sin(t)) for t in a] + [(-L - R * math.cos(t), r - R * math.sin(t)) for t in a])


def tracks(v):
    """Two tracks: the belt with its shoes, the frame with its wheels between."""
    b, L, r, w = Bench(v), v.wheelbase, v.tyre_r, v.tyre_w
    y = (v.width - w) / 2
    t = .045 * r / .47
    n = v.pick(16, 10, 4)
    out, belt = loop(L, r, 0.0, n), loop(L, r, -1.6 * t, n)
    b.add(plate("TRACK", "rubber" if v.belt == "rubber" else "castiron", out, SIDE, y - w / 2, y + w / 2, 0, holes=[belt] if v.near else ()))
    if v.near:
        P = loop(L, r, 0.0, 24)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))])
        m = max(12, int(d[-1] / (.19 if v.close else .38) * .47 / max(r, .3)))
        Q = np.vstack([P, P[:1]])
        for q in (np.arange(m) + .5) * d[-1] / m:
            k = min(np.searchsorted(d, q) - 1, len(P) - 1)
            c = Q[k] + (Q[k + 1] - Q[k]) * (q - d[k]) / max(d[k + 1] - d[k], 1e-9)
            u = (Q[k + 1] - Q[k]) / np.linalg.norm(Q[k + 1] - Q[k])
            out_ = np.array([-u[1], u[0]])
            if out_ @ (c - [np.clip(c[0], -L, 0), r]) < 0:
                out_ = -out_
            R = np.array([[u[0], 0, out_[0]], [0, 1, 0], [u[1], 0, out_[1]]])
            c = c - out_ * .010
            R = R if np.linalg.det(R) > 0 else R * [-1, 1, 1]
            b.add(rbox("TRACK SHOE", "castiron" if v.belt != "rubber" else "rubber", (.10 * r / .47, w * .98, .018), (0, 0, 0), 0, 0).moved(R, (c[0], y, c[1])))
        q = r - 1.6 * t - .004
        teeth = [(q * (1 if i % 2 else .90) * math.cos(a), r + q * (1 if i % 2 else .90) * math.sin(a)) for i, a in enumerate(np.linspace(0, 2 * math.pi, v.pick(36, 24, 8), endpoint=False))]
        b.add(plate("SPROCKET", "castiron", np.array(teeth) - [L, 0], SIDE, y - .03, y + .03, 0), revolve("IDLER", "castiron", [(0, -.05), (q, -.05), (q, .05), (0, .05)], 28).moved(t=(0, y, r)),
              rbox("TRACK FRAME", "chassis", (L * .94, w * .42, r * .72), (-L / 2, y, r), .03, 2), revolve("TRACK MOTOR", "chassis", [(0, w * .15), (r * .45, w * .15), (r * .45, w * .46), (0, w * .46)], 24).moved(t=(-L, y, r)))
        k = max(3, round(L / .62))
        rr = min(r * .30, .13)
        b.add(*(revolve("TRACK ROLLER", "castiron", [(0, -w * .30), (rr, -w * .30), (rr, w * .30), (0, w * .30)], 14).moved(t=(x, y, 1.6 * t + rr + .004)) for x in np.linspace(-L * .86, -L * .14, k)))
    b.out += [p.mirrored() for p in b.out]
    b.boxes = [((L + 1.6 * r, w, 1.9 * r), (-L / 2, s * y, r)) for s in (1, -1)]
    return b.done()


ROWS = ("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "steer")
MODULES = (
    Run("four", "Four wheels", None, weight=6, asks=ROWS, wheels=four), Run("twin", "Twin wheels in front", None, weight=1, asks=ROWS, wheels=lambda v: four(v, True), gives=("twin",)),
    Run("three", "Three wheels", None, weight=3, asks=ROWS, wheels=three, steers=("rear",), angle={"rear": 85.0}, most=2.0, pair=True), Run("two", "Two wheels", None, weight=1, asks=ROWS, wheels=two, steers=("skid",)),
    Run("eight", "Eight wheels", None, weight=.5, asks=ROWS, wheels=eight, steers=("all", "front")),
    Run("tracks", "Tracks", tracks, weight=2, asks=("wheelbase", "width", "tyre_r", "tyre_w"), tracks=True, steers=("skid",), fields=(Field("belt", "Shoes", (Option("steel", "Steel", 3), Option("rubber", "Rubber", 1))),)))
