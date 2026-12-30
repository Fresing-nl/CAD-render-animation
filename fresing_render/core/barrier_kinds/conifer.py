"""A tall hedge of thuja or cypress (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_conifer", "bw_fill_conifer", size=0.072, broad=0.34, lumps=0.045, lump=0.42, top=0.06, taper=0.22, droop=-0.35)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("conifer", "Conifer", "Dense dark sprays, tall, green all year", "hedge", draw, high=2.2, wide=0.8,
            post=("bw_green", 0.11), leaf="boards", map=("conifer", "thuja", "cupressus", "chamaecyparis", "cupressocyparis", "taxus", "yew", "picea", "juniperus"), order=4)
