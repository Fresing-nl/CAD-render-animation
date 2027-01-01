"""Lying boards between posts, a finger of light between them (task 1015f)."""

from __future__ import annotations

from . import Kind, _fence as F


def draw(run):
    F.timber(run, lying=True)


KIND = Kind("boards_lying", "Boards, lying", "Level boards between posts, a finger of light between them", "fence", draw, high=1.8, wide=0.13,
            post=("bw_larch", 0.11), leaf="lying", map=("slat", "slats", "horizontal"), order=2)
