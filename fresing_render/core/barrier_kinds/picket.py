"""A picket fence: pointed pales with gaps, painted white (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(2.2, lean=F.sunk(run))
    F.posts(run, B, 0.09, 0.06, "bw_white", cap=True)
    if run.far:
        K.sheet(run, B, B.all, 0.0, B.L, 0.06, h, "bw_net_pickets")
        return
    F.rails(run, B, (0.22, h - 0.24), 0.07, 0.035, "bw_white")
    F.boards_up(run, B, "bw_white", 0.075, 0.055, 0.06, h, 0.018, 0.036, top="point", loose=1.3)
    run.grown(0.05)


KIND = Kind("picket", "Picket fence", "Pointed pales with gaps, painted white. Old: the paint peels", "fence", draw, high=1.0, wide=0.09,
            post=("bw_white", 0.10), leaf="pickets", map=("picket",), order=4)
