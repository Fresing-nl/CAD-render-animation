"""Post and wire: round posts, four strands, the upper ones with barbs (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(3.2, lean=F.sunk(run))
    F.posts(run, B, 0.10, 0.08, "bw_oak", round_=True, lean=1.6)
    n = max(2, int(round(h / 0.3)))
    v = [h * (k + 1) / n for k in range(n)]
    F.strands(run, B, v[:-2], 0.0016 if run.close else 0.0025, "bw_zinc", off=0.052)
    F.strands(run, B, v[-2:], 0.0016 if run.close else 0.0025, "bw_zinc", off=0.052, barbs=0.12)
    run.grown(0.07, high=0.45)


KIND = Kind("post_wire", "Post and wire", "Round posts and strands of wire, the upper two barbed, as round a meadow", "fence", draw, high=1.2, wide=0.11,
            post=("bw_oak", 0.16), leaf="bars", map=("wire", "barbed_wire", "barbed", "electric", "cattle"), order=7)
