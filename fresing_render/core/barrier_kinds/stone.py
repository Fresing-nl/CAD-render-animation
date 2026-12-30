"""Rubble in mortar: field stones of every size, a rounded mortar top or flat stones (task 1015f)."""

from __future__ import annotations

from . import Kind, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = W.fields(run)
    c = 0.07
    if run.close:
        W.body(run, h - c, w - 0.035, "bw_mortar", B=B)
        W.stone_faces(run, B, h - c, w, (0.13, 0.27), (0.16, 0.42), "bw_stone", joint=0.022, deep=0.14, out=0.006)
    else:
        W.body(run, h - c, w, "bw_rubble", B=B)
    W.coping(run, h - c, w, c, 0.04, 0.62, B=B)
    W.tumbled(run, w, (0.28, 0.2, 0.14), "bw_stone", 0.7)
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, w / 2)
    run.grown(w / 2)


KIND = Kind("stone", "Rubble in mortar", "Field stones of every size in mortar, flat stones along the top", "wall", draw, high=1.6, wide=0.45,
            post=("bw_rubble", 0.55), leaf="boards", map=("stone", "rubble", "flint", "rock", "castle_wall"), order=5)
