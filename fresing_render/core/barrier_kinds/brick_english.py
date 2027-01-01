"""A garden wall in English bond (task 1015f)."""

from __future__ import annotations

from . import Kind, _wall as W


def draw(run):
    W.brick_wall(run, "english")


KIND = Kind("brick_english", "Brick, English bond", "A course of long bricks, a course of short ones, with piers and a coping", "wall", draw, high=1.8, wide=0.22,
            post=("bw_brick_english", 0.40), leaf="boards", map=("english",), order=3)
