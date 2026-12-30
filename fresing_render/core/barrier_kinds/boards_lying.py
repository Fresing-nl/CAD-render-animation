"""Lying boards between posts, a finger of light between them (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(1.8, step=True, lean=F.sunk(run))
    F.posts(run, B, 0.09, 0.0, "bw_larch")
    if run.far:
        F.far_boards(run, B, 0.04, h, look="bw_boards")
        return
    F.boards_along(run, B, "bw_larch", 0.115, 0.012, 0.05, h, 0.045, 0.066)
    F.boards_along(run, B, "bw_larch", 0.022, 0.105, 0.05, h - 0.01, -0.052, -0.045)
    run.climbers(B, B.all, 0.1, B.L - 0.1, 0.05, h, 0.06)
    run.grown(0.07)


KIND = Kind("boards_lying", "Boards, lying", "Level boards between posts, a finger of light between them", "fence", draw, high=1.8, wide=0.13,
            post=("bw_larch", 0.11), leaf="lying", map=("slat", "slats", "horizontal"), order=2)
