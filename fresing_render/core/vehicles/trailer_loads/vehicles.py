"""Vehicles and machines on a trailer (task 0884h): the current library truck, city bus and crawler excavator in their transport poses.

x = 0 the load's front, z = 0 the bed; in wheel troughs a vehicle stands ``DEEP`` lower."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .. import spec as SP
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Load

DEEP = .10
PAINT = {"white": "plate_white", "dark": "gloss", "grey": "grey", "trailer": "body"}
_COLOUR = Field("colour", "Paint", (Option("white", "White", 2), Option("grey", "Grey", 1), Option("dark", "Dark", 1), Option("trailer", "As the trailer", 1)))
_LOWER = {"close": "near", "near": "light", "light": "light"}
_KEPT = {}


def _spec(i):
    if i not in _KEPT:
        d = SP.design(i)
        sp = SP.new(d.kind, design=i)
        s = d.size(sp)
        _KEPT[i] = sp, round(s.front - s.rear, 3), s.width, s.height, s.front
    return _KEPT[i]


@lru_cache(8)
def _truck_parts(what, level):
    """Reuse the library mesh for repeat loads. Paint and placement apply to copies."""
    return SP.design(what).make(_spec(what)[0], level).parts


def truck(v):
    """A truck of the library, a level of detail lower than the trailer it stands on; its lamps are off."""
    s = Bench(v)
    _, n, w, h, front = _spec(v.what)
    for q in _truck_parts(v.what, _LOWER[v.level]):
        if v.level == "light" and q.mat in ("interior", "seat", "headliner", "trim", "mirror", "bezel"):
            continue
        p = q.moved(t=(-front, 0, -DEEP), node="body")
        p.lamp, p.zone = "", 0
        if p.mat == "body":
            p.mat = PAINT[v.colour]
        s.m.parts.append(p)
    if v.level == "light":                                             # from there only what is large counts
        n_, keep = 0, []
        for q in sorted(s.m.parts, key=lambda q: -float(np.sort(np.ptp(q.V, axis=0))[1:].prod()) / (60 + len(q.T))):
            if n_ + len(q.T) <= 1400:
                keep.append(q)
                n_ += len(q.T)
        s.m.parts = keep
    _straps(s, .9, n - .9)
    return s.ready([(0, 2.1, w / 2, .35, h - DEEP), (0, n, .5, .3, .95)])


def _straps(s, *ds):
    """A strap over each end's axle, down to the runway's edge."""
    for d in ds if s.near else ():
        for y in (1, -1):
            for end in (d - .75, d + .75):
                s.box("TIE FOOT", "galv", (end - .038, end + .038), (y * 1.17, y * 1.23), (-.10, -.068), .003)
                s.tube("HOOK PIN", "steel", [(end, y * a, -.08) for a in (1.16, 1.24)], .014, 8)
            s.tube("WHEEL STRAP", "yellow_hose", [(d - .75, y * 1.20, -.08), (d - .30, y * 1.10, .55), (d + .30, y * 1.10, .55), (d + .75, y * 1.20, -.08)], .012, 5)


@lru_cache(8)
def _aboard(design, level):
    from ..trains._look import thinned
    from ..trailer_frame import BUDGET
    item = SP.design(design)
    sp = SP.new(item.kind, design=design)
    if design == "machine_digger":
        # Stick tucked under the boom, teeth curled in and clear of the step.
        sp = SP.change(sp, to_raise=27, to_stick=-138, to_curl=-99)
    m = item.make(sp, _LOWER[level])
    points = np.concatenate([p.V for p in m.parts])
    # Reserve room for the four ties. Reuse the distance-based reducer of
    # modular.fair, including the same shapes used on both track runs.
    limit = BUDGET["load"][("close", "near", "light").index(level)]
    parts = thinned(m.parts, limit - (600 if level != "light" else 60), level)
    return parts, m.axles, points.min(axis=0), points.max(axis=0)


def _place(s, design, size, colour, drop=0.):
    """Fit the selected transport envelope. Leave the source model, rig and light groups alone."""
    parts, axles, lo, hi = _aboard(design, s.v.level)
    scale = np.asarray(size) / (hi - lo)
    origin = np.array([hi[0], (hi[1] + lo[1]) / 2, lo[2]])
    for q in parts:
        p = q.moved(np.diag(scale), -origin * scale - (0, 0, drop), node="body")
        p.N = q.N / scale
        p.N /= np.maximum(1e-12, np.linalg.norm(p.N, axis=1, keepdims=True))
        p.lamp, p.zone, p.spin_axis = "", 0, ()
        if p.mat == "body":
            p.mat = colour
        s.m.parts.append(p)
    return [(hi[0] - a.x) * scale[0] for a in axles]


def bus(v):
    s = Bench(v)
    L = v.length or 9.0
    stations = _place(s, "bus_city", (L, 2.50, 3.22), PAINT[v.colour], DEEP)
    _straps(s, *stations)
    return s.ready([(0, L, 1.25, .20, 3.22 - DEEP)])


def _by(v, *row):
    """A size of an excavator of so many tonnes, between machines of 6, 14, 22 and 32 t."""
    return float(np.interp(v.tonnes or 14.0, (6, 14, 22, 32), row))


def _dig_size(v):
    return _by(v, 5.9, 7.7, 9.5, 10.9), _by(v, 2.0, 2.50, 2.80, 3.19), _by(v, 2.60, 2.86, 3.02, 3.30)


def _tracks(v):
    """(how long its tracks are, from the middle of its turntable to its rear)."""
    return _by(v, 2.55, 3.65, 4.40, 4.95), max(_by(v, 2.55, 3.65, 4.40, 4.95) / 2, _by(v, 1.75, 2.20, 2.75, 3.25))


def excavator(v):
    s = Bench(v)
    n, w, h = _dig_size(v)
    _place(s, "machine_digger", (n, w, h), "yellow_hose" if v.colour == "yellow" else PAINT[v.colour])
    tracks = np.concatenate([p.V for p in s.m.parts if p.name.startswith("TRACK")])
    front, rear = -tracks[:, 0].max(), -tracks[:, 0].min()
    y = np.abs(tracks[:, 1]).max()
    if s.near:
        for d, e in ((front + .18, front - .28), (rear - .18, min(n, rear + .28))):
            s.tube("CHAIN", "steel", [(d, y - .12, .29), (e, w / 2, .02)], .014, 6, both=True)
            s.box("CHAIN EYE", "galv", (e - .039, e + .039), (w / 2 - .03, w / 2 + .03), (0., .045), .004, both=True)
    return s.ready([(front, rear, y, 0, .7), (front, n, w / 2, .7, h), (0, front, .28, h / 2, h)])


_WHAT = (Option("truck_town", "Town truck", 3), Option("truck_long_round", "Tractor", 2), Option("truck_site", "Site truck", 1))
_TROUGH = (("trough", "Trucks and buses ride on the trailer with two wheel troughs"),)
MODULES = (
    Load("truck", "Truck", truck, weight=1, fields=(Field("what", "What it is", _WHAT), _COLOUR), size=lambda v: (_spec(v.what)[1], _spec(v.what)[2], round(_spec(v.what)[3] - DEEP, 4)), mass=lambda v: {"truck_town": 5.5, "truck_long_round": 7.5}.get(v.what, 11.0),
         needs=_TROUGH),
    Load("bus", "Bus", bus, weight=1, fields=(Number("length", "Length of the bus", 7.0, 12.2, .1), _COLOUR), size=lambda v: (v.length or 9.0, 2.5, 3.02 - DEEP + .20), mass=lambda v: round(.95 * (v.length or 9.0) * 2) / 2, needs=_TROUGH),
    Load("excavator", "Excavator", excavator, weight=1, fields=(Number("tonnes", "Its weight", 6.0, 32.0, .5, "t"), Field("colour", "Paint", (Option("yellow", "Yellow", 3), Option("trailer", "As the trailer", 1), Option("white", "White", 1), Option("grey", "Grey", 1)))),
         size=_dig_size, reach=lambda v: _dig_size(v)[0] - _tracks(v)[1] - _tracks(v)[0] / 2 - .1, mass=lambda v: v.tonnes or 14.0, needs=(("open", "It needs an open bed"), ("low", "An excavator needs a low bed"))),
)
