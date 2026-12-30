"""A garden wall in stretcher bond (task 1015f)."""

from __future__ import annotations

from . import Kind, _wall as W


def draw(run):
    W.brick_wall(run, "run")


KIND = Kind("brick", "Brick, stretcher bond", "Bricks lengthwise, each over the joint of two, with piers and a coping", "wall", draw, high=1.8, wide=0.22,
            post=("bw_brick_run", 0.40), leaf="boards", map=("brick", "bricks"), order=1)
