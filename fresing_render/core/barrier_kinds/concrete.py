"""A concrete wall cast in place: the marks of its boards and ties, a chamfered top (task 1015f)."""

from __future__ import annotations

from . import Kind, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = W.fields(run, 2.7)
    c = 0.02
    W.body(run, h - c, w, "bw_cast", B=B, lid=run.far)
    if not run.far:
        W.body(run, h, w, "bw_cast", B=B, top=1 - 2 * c / w, foot=0.0, lo=h - c)
        i, u = run.posts(B, last=False)                                             # the joints between two castings
        run.box(B, i[1:], u[1:] - 0.006, u[1:] + 0.006, 0.0, h - c, -w / 2 - 0.001, w / 2 + 0.001, "bw_joint")
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, w / 2)
    run.grown(w / 2)


KIND = Kind("concrete", "Concrete, cast in place", "Smooth concrete with the marks of its boards and ties", "wall", draw, high=1.8, wide=0.18,
            post=("bw_cast", 0.30), leaf="frame", map=("concrete", "reinforced_concrete", "seawall"), order=8)
