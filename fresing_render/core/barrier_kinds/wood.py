"""Close boards, upright: posts, two or three rails, boards edge to edge (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(2.4, step=True, lean=F.sunk(run))
    F.posts(run, B, 0.10, 0.05, "bw_larch", cap=True)
    if run.far:
        F.far_boards(run, B, 0.03, h)
        return
    F.rails(run, B, (0.25, h - 0.25) if h < 1.6 else (0.22, h / 2, h - 0.22), 0.07, 0.045, "bw_larch", off=0.012)
    F.boards_up(run, B, "bw_larch", 0.12, 0.006, 0.04, h, 0.035, 0.053)
    F.boards_up(run, B, "bw_larch", 0.035, 0.09, 0.04, h - 0.01, 0.053, 0.063)      # (a batten over some joints)
    run.climbers(B, B.all, 0.1, B.L - 0.1, 0.05, h, 0.06)
    run.grown(0.06)


KIND = Kind("wood", "Close boards, upright", "Boards edge to edge on posts and rails, nothing to see through", "fence", draw, high=1.8, wide=0.10,
            post=("bw_larch", 0.12), leaf="boards", map=("wood", "wooden", "close_boarded", "closeboard", "panel", "plank"), order=1)
