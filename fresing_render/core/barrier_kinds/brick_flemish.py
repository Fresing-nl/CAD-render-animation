"""A garden wall in Flemish bond (task 1015f)."""

from __future__ import annotations

from . import Kind, _wall as W


def draw(run):
    W.brick_wall(run, "flemish")


KIND = Kind("brick_flemish", "Brick, Flemish bond", "Long and short bricks in turn in every course, with piers and a coping", "wall", draw, high=1.8, wide=0.22,
            post=("bw_brick_flemish", 0.40), leaf="boards", map=("flemish",), order=2)
