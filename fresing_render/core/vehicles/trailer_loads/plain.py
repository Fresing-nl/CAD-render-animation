"""What it carries, plain (task 0884a; many more: 0884k). x = 0 the load's front, z = 0 what it stands on."""
from __future__ import annotations

from .. import trailer_walls as TW
from ..loads import box
from ..spec import Number
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Load


def _container(long, high):
    def make(v):
        s = Bench(v)
        TW.container(s, 0, long, 0, high)
        return s.ready([(0, long, 1.219, 0, high)])
    return make


def _size(v):
    return v.length or 4.0, v.width or 2.30, v.height or 1.80


def block(v):
    """A crate: its size is what counts, it is a stand-in for what is really carried."""
    s = Bench(v)
    n, w, h = _size(v)
    s.box("CRATE", "wood", (0, n), (-w / 2, w / 2), (.10, h), .012)
    for d in (.12, n / 2, n - .12):
        s.box("CRATE SKID", "wood", (d - .06, d + .06), (-w / 2, w / 2), (0, .10), .004)
    for d in [.05 + (n - .10) * k / max(1, round(n / 1.2)) for k in range(max(1, round(n / 1.2)) + 1)]:
        s.box("CRATE BATTEN", "wood", (d - .05, d + .05), (w / 2 - .002, w / 2), (.10, h), 0, 0, both=True)
    return s.ready([(0, n, w / 2, 0, h)])


def pole(v):
    """A steel tube, lying."""
    s = Bench(v)
    n, r = v.length or 16.0, (v.thick or 1.0) / 2
    s.tube("LONG TUBE", "steel", [(0, 0, r), (n, 0, r)], r, v.pick(64, 40, 12))
    return s.ready([(0, n, r, 0, 2 * r)])


_LOCKS = (("locks", "A container needs a frame with locks for it"),)
MODULES = (
    Load("none", "None", None, weight=5),
    Load("c20", "20 ft container", _container(6.058, 2.591), weight=2, size=lambda v: (6.058, 2.438, 2.591), on="locks", needs=_LOCKS, mass=14.0, close=False),
    Load("c40", "40 ft container", _container(12.192, 2.591), weight=4, size=lambda v: (12.192, 2.438, 2.591), on="locks", needs=_LOCKS, mass=20.0, close=False),
    Load("c45", "45 ft container, high", _container(13.716, 2.896), weight=2, size=lambda v: (13.716, 2.438, 2.896), on="locks", needs=_LOCKS, mass=20.0, close=False),
    Load("block", "Crate", block, weight=1, fields=(Number("length", "Length of the load", .5, 30.0, .1), Number("width", "Width of the load", .3, 6.0, .05), Number("height", "Height of the load", .3, 5.0, .05)), size=_size,
         needs=(("open", "It needs an open bed"), ("-beam", "It needs a bed: this frame has two beams that turn")), mass=lambda v: .35 * _size(v)[0] * _size(v)[1] * _size(v)[2], blocks=lambda v: (box(0, _size(v)[0], _size(v)[1] / 2, _size(v)[2]),), close=False),
    Load("pole", "Long tube", pole, weight=1, on="ends", fields=(Number("length", "Length of the load", 8.0, 80.0, .5), Number("thick", "Thickness", .3, 2.0, .05)), size=lambda v: (v.length or 16.0, v.thick or 1.0, v.thick or 1.0),
         needs=(("beam", "A long tube lies on two turning beams"),), mass=lambda v: .25 * (v.length or 16.0) * (v.thick or 1.0), close=False),
)
