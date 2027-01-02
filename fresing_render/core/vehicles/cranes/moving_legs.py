"""The support legs of a loader crane that moves (task 0897b): ``_shape.Work.legs`` draws them out, here its pieces go to the beams, the leg and its rod."""
from __future__ import annotations

import numpy as np

from ..kit import tube


def cut(w) -> None:
    """The legs' pieces into ``w.got`` in the crane's axes, pushed in, each leg hanging and its rod drawn long."""
    i = len(w.b.out)
    w.legs()
    ps, w.b.out = w.b.out[i:], w.b.out[:i]
    y_out = w.S.spread / 2
    d = y_out - w.y_in
    two = d > 1.5
    side0 = w.p.side
    for q in ps:
        side = 1 if q.V[:, 1].mean() > 0 else -1
        tag = "l" if side > 0 else "r"
        y = abs(float(q.V[:, 1].mean()))
        last = f"leg_{tag}2" if two else f"leg_{tag}1"
        if q.name in ("LEG BEAM", "LEG BEAM COLLAR"):
            body = f"leg_{tag}1"
        elif q.name in ("LEG BEAM 2", "LEG CLAMP", "LEG LOCK PIN") or q.name == "LEG STRIPE" and y < y_out - .06:
            body = last
        elif q.name in ("LEG ROD", "LEG FOOT"):
            body = f"foot_{tag}"
        else:
            body = f"leg_{tag}"
        back = d * (.5 if two and body.endswith("1") else 1.0)
        t = np.array([0.0, -side * back - side0, 0.0])                  # (the base stands about the truck's middle, the crane's axes about the slewing axis)
        if q.name == "LEG ROD":
            lo, hi = q.V.min(0), q.V.max(0)
            m = (lo + hi) / 2
            r = (hi[0] - lo[0]) / 2
            top = max(hi[2], lo[2] + .74 * w.k + .12 + max(0., w.v.frame_z - 1.03))
            q = tube(q.name, q.mat, [(m[0], m[1], lo[2]), (m[0], m[1], top)], r, w.v.pick(28, 8, 4))
        w.got.append(((body, "up"), q.moved(t=t)))
    # the folded leg stands turned over its beam: its own axes are those of the hanging one
    w.got = [(b, q) if isinstance(b, str) else (b[0], _hung(w, b[0], q)) for b, q in w.got]


def _hung(w, body, q):
    if w.v._got.get("swing") == "fixed" or not body.startswith(("foot", "leg_l", "leg_r")) or body[-1] in "12":
        return q
    side = 1 if body.endswith("l") else -1
    x = w.front if side < 0 else 0.0
    at = np.array([x, side * w.y_in - w.p.side, w.zc])
    return q.moved(t=-at).moved(np.diag([-1.0, 1.0, -1.0]), at)
