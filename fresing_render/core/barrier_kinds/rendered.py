"""A rendered wall with a foot and a tiled ridge (task 1015f)."""

from __future__ import annotations

from . import Kind, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = W.fields(run)
    W.body(run, h - 0.10, w, "bw_render", B=B)
    if not run.far:
        W.body(run, 0.28, w + 0.04, "bw_precast", B=B, short=0.012)                               # a foot that takes the splashes
    W.coping(run, h - 0.10, w, 0.035, 0.05, 0.33, B=B, look="bw_tile", ridge=0.065)
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, w / 2)
    run.grown(w / 2 + 0.02)


KIND = Kind("rendered", "Rendered wall", "Smooth painted render, a darker foot, tiles along the top. Old: patches have come off", "wall", draw,
            high=1.8, wide=0.24, post=("bw_render", 0.40), leaf="iron", map=("plaster", "render", "rendered", "stucco", "adobe"), order=6)
