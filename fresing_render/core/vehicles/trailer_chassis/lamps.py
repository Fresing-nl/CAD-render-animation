"""The bar with the lamps, the plate and the triangles at the rear; what many trailers have one of (task 0884a; in detail: 0884d)."""
from __future__ import annotations

from ..trailer_frame import Lamps, Shape
from . import _under as U
from ._kit import Bench


def _rear(style):
    def make(v):
        s = Bench(v)
        z, h = min(.62 if v.wide > 2.6 else .60, v.top - .10), .12 if style == "old" else .14 if style != "small" else .15
        w = v.wide - (.09 if v.wide > 2.60 else .13)
        s.rear(0.0, round(z, 3), style, round(w, 3), h, (max(.30, min(.55, v.girder - .06)) if v.girder <= 1 else v.girder - .06) if v.top > .30 else 0, arm_top=v.top)
        return s.ready([(-.10, 0, w / 2, z - .07, z + .07)])
    return make


def _lamp_foot(s, v):
    """The rubber base the front lamps sit on."""
    if s.near and not v.bar:
        s.box("LAMP FOOT", "black", (-.003, .040), (v.lamp_y - .118, v.lamp_y + .050), (v.lamp_z - .028, v.lamp_z + .028), .003, both=True)


def head(v):
    """The front of a semi-trailer: hose heads, sockets, white lamps, the bar they sit on. x = 0 its front."""
    s = Bench(v)
    if v.bar:
        s.box("LAMP BAR", s.frame, (0, .06), (-v.lamp_y - .07, v.lamp_y + .07), (v.lamp_z - .040, v.lamp_z + .040), .008)
        s.box("LAMP BAR ARM", s.frame, (.03, .10), (.40, .48), (v.lamp_z - .125, v.lamp_z - .030), .004, both=True)
    s.head(0.0, v.head_z)
    if v.lamp_y:
        s.front_lamps(0.0, v.lamp_z, v.lamp_y)
        _lamp_foot(s, v)
    return s.ready()


def nose_lamps(v):
    s = Bench(v)
    if v.bar:
        s.box("LAMP BAR", s.frame, (0, .05), (-v.lamp_y - .07, v.lamp_y + .07), (v.lamp_z - .035, v.lamp_z + .035), .008)
    s.front_lamps(0.0, v.lamp_z, v.lamp_y)
    _lamp_foot(s, v)
    return s.ready()


def marker(v):
    """An amber side marker on both sides, on the edge of the bed or on an arm from the beams. z = 0 its middle."""
    s = Bench(v)
    y = v.wide / 2 + .006
    if v.arm:
        s.box("MARKER ARM", s.frame, (-.03, .03), (v.arm, y - .008), (-.02, .02), .005, both=True)
    s.lamp("SIDE MARKER", "side_1.L", "side_marker", (.10, .014, .034), (0, y, 0), (0, 1, 0), .005, "reflex_amber", both=True)
    return s.ready()


def arms(v):
    """The bendable outline lamps at the rear corners. z = 0 where they are fixed."""
    s = Bench(v)
    y = round(v.wide / 2 - .075 if v.wide > 2.6 else min(1.20, v.wide / 2 - .05), 3)
    s.rubber_arms(0.0, 0.0, y)
    if s.near:
        s.box("LAMP ARM FOOT", "black", (-.048, .002), (y - .060, y + .025), (-.016, .030), .004, both=True)
    return s.ready()


def board(v):
    """Red and white boards on both sides of a wide or long load. z = 0 their middle."""
    s = Bench(v)
    s.marker_boards(0.0, v.wide / 2 - .16, 0.0)
    if s.near:                                                        # each on a post with a foot
        y = v.wide / 2 - .16
        if v.hang < .20:                                              # (beside a neck: on an arm from it)
            s.box("BOARD ARM", "body", (-.03, .03), (.70, y + .02), (-.165, -.120), .004, both=True)
        s.box("BOARD POST", "galv", (-.080 if v.look < 0 else -.020, .020), (y - .020, y + .020), (-v.hang, .10), .003, both=True)
        U.bolts(s, "BOARD BOLT", [(-.020 * v.look, y, z) for z in (-.08, .07)], (-v.look, 0, 0), .017, .010, both=True)
    return s.ready()


def bracket(v):
    """A bed made wider: a bracket pulled out on both sides, a plank on it. z = 0 the bed's top."""
    s = Bench(v)
    y = v.wide / 2
    s.box("WIDENING", "body", (-.05, .05), (y - .02, y + v.long), (-.13, -.045), .006, both=True)
    s.box("WIDENING PLANK", "wood", (-v.pitch / 2 + .004, v.pitch / 2 - .004), (y + .012, y + v.long - .005), (-.045, 0), .003, 0, both=True)
    return s.ready()


_REAR = ("wide", "top", "girder", "paint")
MODULES = (
    Lamps("strip", "One long lamp on each side", _rear("strip"), weight=3, asks=_REAR),
    Lamps("round", "Round lamps", _rear("round"), weight=2, asks=_REAR),
    Lamps("old", "Lamps in blocks", _rear("old"), weight=1, asks=_REAR),
    Lamps("small", "Short lamps for low beds", _rear("small"), weight=1, asks=_REAR),
    Shape("head", "Connections and lamps at the front", head, asks=("head_z", "lamp_z", "lamp_y", "bar", "paint")),
    Shape("nose_lamps", "Lamps at the front", nose_lamps, asks=("lamp_z", "lamp_y", "bar", "paint")),
    Shape("marker", "Side marker", marker, asks=("wide", "arm", "paint")),
    Shape("arms", "Rubber arms with lamps", arms, asks=("wide",)),
    Shape("board", "Boards for a wide load", board, asks=("wide", "hang", "look")),
    Shape("bracket", "Bed made wider", bracket, asks=("wide", "long", "pitch")),
)
