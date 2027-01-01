"""Country hedgerow. The same patches lose or keep their leaves each year."""
from . import Kind
from ._hedge import draw as _draw
from .hawthorn import SPEC


def draw(run):
    _draw(run, SPEC, mixed=True)


KIND = Kind("mixed", "Mixed country hedge", "Thorn, hornbeam and wild flowers along post and wire", "hedge", draw,
            high=1.9, wide=1.1, post=("bw_green", .11), leaf="bars", map=("mixed",), order=9)
