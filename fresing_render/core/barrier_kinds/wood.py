"""Close boards, upright: posts, two or three rails, boards edge to edge (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F


def draw(run):
    F.timber(run, lying=False)


KIND = Kind("wood", "Close boards, upright", "Boards edge to edge on posts and rails, nothing to see through", "fence", draw, high=1.8, wide=0.10,
            post=("bw_larch", 0.12), leaf="boards", map=("wood", "wooden", "close_boarded", "closeboard", "panel", "plank"), order=1)
