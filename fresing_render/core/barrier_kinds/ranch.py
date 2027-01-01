"""Ranch rails: posts and three wide level boards (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(2.4, lean=F.sunk(run))
    F.posts(run, B, 0.11, 0.04, "bw_white", cap=True)
    n = 2 if h < 0.9 else 3 if h < 1.5 else 4
    F.rails(run, B, [h * (k + 0.75) / n - 0.02 for k in range(n)], 0.14, 0.032, "bw_white", off=0.071)
    run.grown(0.08, high=0.4)


KIND = Kind("ranch", "Ranch rails", "Wide level boards on posts, as round a paddock", "fence", draw, high=1.3, wide=0.14,
            post=("bw_white", 0.14), leaf="bars", map=("post_and_rail", "paddock", "ranch", "railing"), order=5)
