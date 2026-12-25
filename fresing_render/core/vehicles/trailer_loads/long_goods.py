"""Pipes, beams, timber, plates, bars for concrete (task 0884k): bundles on wooden bearers, between stakes when the bed has them.

Weights from the shape and 7.85 t/m3 of steel; wide flange beams of 300 mm weigh 0.117 t/m (HEB 300, EN 10365); timber 0.5 t/m3.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import revolve
from ..loads import Block, box
from ..trailer_chassis._kit import Bench, bar
from ..trailer_frame import Load
from ._goods import ASKS, FILL, NEEDS, STAKES, Number, centres, fit, how_many, room

UNDER = .08                             # the bearers


def _long(v, usual) -> float:
    """How long the pieces are: chosen, else the usual length or what the bed takes."""
    own = getattr(v, "length", None)
    return own or max(1.0, math.floor(min(usual, room(v)[0]) * 2 + 1e-6) / 2)


def _wide(v) -> float:
    return max(.6, room(v)[1] - STAKES)


def bearers(s, n, half, zs=(0.0,), h=UNDER):
    k = max(2, round(n / 2.6) + 1)
    for z in zs:
        for q in range(k):
            d = .45 + (n - .90) * q / (k - 1) if n > 1.4 else n * (q + .5) / k
            s.box("BEARER", "pallet", (d - .05, d + .05), (-half, half), (z, z + h), 0, 0)


# ---- pipes
def _pipes(v) -> tuple:
    """(radius, [(y, z)]): a pile, each row in the hollows of the one below."""
    r = (v.thick or .40) / 2
    n = max(1, fit(_wide(v), 2 * r, .002))
    each = _pipe_t(v) * _long(v, 12.0)
    most = how_many(v, 400, each)
    out, k, step = [], 0, r * math.sqrt(3)
    while n - k > 0 and len(out) < most:
        z = UNDER + r + k * step
        if k and z + r > min(1.9, room(v)[2]):
            break
        row = centres(n - k, 2 * r, .002)
        out += [(y, z) for y in sorted(row, key=abs)[:most - len(out)]] if len(row) > most - len(out) else [(y, z) for y in row]
        k += 1
    return r, out


def _pipe_t(v) -> float:
    d = v.thick or .40
    t = .012 * d + .0055
    return math.pi * (d - t) * t * 7.85


def pipes(v):
    s, n, (r, at) = Bench(v), _long(v, 12.0), _pipes(v)
    t = max(.006, .012 * 2 * r + .0055)
    low = [y for y, z in at if z < UNDER + r + .01]
    half = max(abs(y) for y in low) + r
    bearers(s, n, half)
    prof = [(r - t, 0), (r, 0), (r, n), (r - t, n)]
    one = revolve("PIPE", "pipe", prof, s.v.pick(24, 12, 6), "x", 40, closed=True) if s.near else revolve("PIPE", "pipe", [(0, 0), (r, 0), (r, n), (0, n)], 6, "x", 50)
    for k, (y, z) in enumerate(at):
        s.add(one.moved(t=(-n, y, z)))
        if s.v.close and r > .08:
            s.add(revolve("PIPE CAP", "drum" if k % 3 else "bag", [(0, 0), (r - t - .001, 0), (r - t - .001, .02), (0, .02)], 16, "x", 40).moved(t=(-n + .06, y, z)))
    for q in (-1, 1):                                                 # a wedge at each end of the lowest row
        for d in (.45, n - .45):
            s.box("WEDGE", "pallet", (d - .06, d + .06), (q * (half - .3 * r), q * half), (UNDER, UNDER + .35 * r), 0, 0) if s.near else None
    top = max(z for _y, z in at) + r
    return s.ready([(0, n, half, 0, top)])


def _circles(at, r) -> tuple:
    a = np.arange(16) * np.pi / 8
    return tuple((float(y + r * math.cos(q)), float(z + r * math.sin(q))) for y, z in at for q in a)


def _size_pipes(v):
    r, at = _pipes(v)
    return _long(v, 12.0), round(2 * (max(abs(y) for y, _z in at) + r), 4), round(max(z for _y, z in at) + r, 4)


# ---- beams
BEAM = .30
BEAM_T = .117


def _beams(v) -> tuple:
    """(side by side, layers, how many)"""
    n = max(1, fit(_wide(v), BEAM, .012))
    layers = max(1, min(4, math.floor((min(1.6, room(v)[2]) - UNDER) / (BEAM + .05))))
    many = how_many(v, n * layers, BEAM_T * _long(v, 12.0))
    n = min(n, many)
    return n, math.ceil(many / n), many


def _beam_rows(v) -> list:
    n, layers, many = _beams(v)
    return [(k, UNDER + k * (BEAM + .05), centres(min(n, many - k * n), BEAM, .012)) for k in range(layers)]


def beams(v):
    s, n = Bench(v), _long(v, 12.0)
    h, f, w = BEAM / 2, .019, .0055
    sec = [(-h, -h), (h, -h), (h, -h + f), (w, -h + f), (w, h - f), (h, h - f), (h, h), (-h, h), (-h, h - f), (-w, h - f), (-w, -h + f), (-h, -h + f)]
    for k, z, ys in _beam_rows(v):
        half = max(abs(y) for y in ys) + h
        bearers(s, n, half, (0.0,) if k == 0 else (z - .05,), UNDER if k == 0 else .05)
        for y in ys:
            s.add(bar("STEEL BEAM", "rust", [(0, y, z + h), (-n, y, z + h)], sec, (0, 1.0, 0), angle=20))
    n0, layers, _m = _beams(v)
    return s.ready([(0, n, (n0 * (BEAM + .012) - .012) / 2, 0, UNDER + layers * (BEAM + .05) - .05)])


def _size_beams(v):
    n, layers, _m = _beams(v)
    return _long(v, 12.0), round(n * (BEAM + .012) - .012, 4), round(UNDER + layers * (BEAM + .05) - .05, 4)


def _beam_section(v) -> tuple:
    return tuple((q * (max(abs(y) for y in ys) + BEAM / 2), z + e) for _k, z, ys in _beam_rows(v) for q in (-1, 1) for e in (0, BEAM))


# ---- timber
PACK_T = .50


def _packs(v) -> tuple:
    """(long, wide, high of one pack, along, side by side, layers, how many)"""
    L, _W, H, _T = room(v)
    W = _wide(v)
    along = max(1, math.ceil(L / 5.6))
    n = math.floor((L - .06 * (along - 1)) / along * 10) / 10
    side = 2 if W >= 1.6 else 1
    w = min(1.12, (W - .03 * (side - 1)) / side)
    h = min(.95, H - UNDER)
    layers = 2 if H > 2.1 else 1
    each = n * w * h * PACK_T * .92
    many = how_many(v, along * side * layers, each)
    return n, w, h, along, side, layers, max(1, many)


def _pack_places(v) -> list:
    n, w, h, along, side, layers, many = _packs(v)
    spots = [(k * (n + .06), y, UNDER + q * (h + UNDER)) for q in range(layers) for k in range(along) for y in centres(side, w, .03)]
    many = max(many, side) if side * n * w * h * PACK_T * .92 <= room(v)[3] else many
    return spots[:many - many % side if many >= side else many]


def lumber(v):
    s = Bench(v)
    n, w, h, *_r = _packs(v)
    rows, cols = 8, 6
    for i, (d, y, z) in enumerate(_pack_places(v)):
        for q in (.5, n / 2, n - .5):
            s.box("BEARER", "pallet", (d + q - .05, d + q + .05), (y - w / 2, y + w / 2), (z - UNDER, z), 0, 0)
        if i % 5 == 3 and s.near:                                     # (one wrapped)
            s.box("FILM", "film", (d, d + n), (y - w / 2, y + w / 2), (z, z + h), .012, 1)
            continue
        if not s.near:
            s.box("TIMBER", "log_end", (d, d + n), (y - w / 2, y + w / 2), (z, z + h), 0, 0)
            continue
        for k in range(rows):
            zk, t = z + h * k / rows, h / rows
            for c in range(cols) if s.v.close else (0,):
                if s.v.close and 0 < c < cols - 1 and 0 < k < rows - 1:
                    e = .004 * ((c * 5 + k * 3) % 4)                  # (inside only the ends are seen)
                    for a, b in ((d + e, d + .10), (d + n - .10, d + n - e)):
                        s.box("TIMBER", "log_end", (a, b), (y - w / 2 + w * c / cols + .002, y - w / 2 + w * (c + 1) / cols - .002), (zk, zk + t - .004), 0, 0)
                    continue
                e = .005 * ((c * 5 + k * 3) % 4)
                a, b = (y - w / 2 + w * c / cols + .002, y - w / 2 + w * (c + 1) / cols - .002) if s.v.close else (y - w / 2, y + w / 2)
                s.box("TIMBER", "log_end", (d + e, d + n - e), (a, b), (zk, zk + t - .004), 0, 0)
        for q in (.6, n - .6):
            s.box("STEEL BAND", "dark", (d + q - .010, d + q + .010), (y - w / 2 - .001, y + w / 2 + .001), (z - .001, z + h - .001), 0, 0)
    a, b, c = _size_packs(v)
    return s.ready([(0, a, b / 2, 0, c)])


def _size_packs(v):
    n, w, h, *_r = _packs(v)
    P = _pack_places(v)
    return round(max(d for d, _y, _z in P) + n, 4), round(2 * max(abs(y) for _d, y, _z in P) + w, 4), round(max(z for *_q, z in P) + h, 4)


def _pack_blocks(v):
    n, w, h, *_r = _packs(v)
    P = _pack_places(v)
    out = []
    for d in sorted({p[0] for p in P}):
        mine = [p for p in P if p[0] == d]
        out.append(Block(d, d + n, tuple((y + q * w / 2, z + e) for _d, y, z in mine for q in (-1, 1) for e in (0, h))))
    return tuple(out)


# ---- plates
def _plates(v) -> tuple:
    """(long, wide, how many of 20 mm)"""
    n, w = _long(v, 8.0), min(2.0, _wide(v))
    return n, w, how_many(v, 40, n * w * .020 * 7.85)


def plates(v):
    s, (n, w, many) = Bench(v), _plates(v)
    bearers(s, n, w / 2)
    z = UNDER
    for k in range(many) if s.near else (0,):
        e, q = .012 * ((k * 7) % 5), .008 * ((k * 3) % 4)
        s.box("STEEL PLATE", "rust" if k % 6 else "steel", (e, n - .05 + e), (-w / 2 + q, w / 2 - .024 + q), (z + .02 * k + .0005, z + .02 * (k + 1 if s.near else many)), 0, 0)
    return s.ready([(0, n, w / 2, 0, UNDER + .02 * many)])


# ---- bars for concrete
BUNDLE, BUNDLE_T = .10, .165             # radius; tonnes on a metre


def _bundles(v) -> tuple:
    n = _long(v, 12.0)
    side = max(1, fit(_wide(v), 2 * BUNDLE, .03))
    many = how_many(v, side * 2, BUNDLE_T * n)
    side = min(side, many)
    return n, [(y, UNDER + BUNDLE) for y in centres(side, 2 * BUNDLE, .03)] + [(y, UNDER + BUNDLE * 2.72) for y in centres(max(0, min(side - 1, many - side)), 2 * BUNDLE, .03)]


def rebar(v):
    s, (n, at) = Bench(v), _bundles(v)
    bearers(s, n, max(abs(y) for y, _z in at) + BUNDLE)
    a = np.arange(6) * np.pi / 3
    many = [(0, 0), *((.048 * math.cos(q), .048 * math.sin(q)) for q in a), *((.084 * math.cos(q + .26), .084 * math.sin(q + .26)) for q in np.arange(11) * np.pi / 5.5)]
    r = .0155
    for k, (y, z) in enumerate(at):
        if not s.v.close:
            s.add(revolve("BARS", "rust", [(0, 0), (BUNDLE - .004, 0), (BUNDLE - .004, n), (0, n)], 8 if s.near else 5, "x", 50).moved(t=(-n, y, z)))
        else:
            for j, (a1, b1) in enumerate(many[1:] if len(at) > 8 else many):
                e = .010 * ((j * 7 + k) % 5)
                s.add(revolve("BARS", "rust", [(0, e), (r, e), (r, n - .05 + e), (0, n - .05 + e)], 5, "x", 60).moved(t=(-n, y + a1, z + b1)))
        if s.near:
            for d in np.linspace(.8, n - .8, 5):
                s.add(revolve("BINDING WIRE", "dark", [(BUNDLE - .001, -.008), (BUNDLE + .001, -.008), (BUNDLE + .001, .008), (BUNDLE - .001, .008)], 8, "x", 50, closed=True).moved(t=(-d, y, z)))
    return s.ready([(0, n, max(abs(y) for y, _z in at) + BUNDLE, 0, max(z for _y, z in at) + BUNDLE)])


_LENGTH = Number("length", "Length of the pieces", 1.0, 24.0, .5)
MODULES = (
    Load("pipes", "Pipes", pipes, weight=2, spans=True, asks=ASKS, fields=(_LENGTH, Number("thick", "Thickness of a pipe", .10, 1.4, .05), FILL), size=_size_pipes, needs=NEEDS, every=2.4,
         mass=lambda v: len(_pipes(v)[1]) * _pipe_t(v) * _long(v, 12.0), blocks=lambda v: (Block(0.0, _long(v, 12.0), _circles(_pipes(v)[1], _pipes(v)[0])),)),
    Load("beams", "Steel beams", beams, weight=2, spans=True, asks=ASKS, fields=(_LENGTH, FILL), size=_size_beams, needs=NEEDS, every=2.4, mass=lambda v: _beams(v)[2] * BEAM_T * _long(v, 12.0),
         blocks=lambda v: (Block(0.0, _long(v, 12.0), _beam_section(v)),)),
    Load("lumber", "Timber in packs", lumber, weight=2, asks=ASKS, fields=(FILL,), size=_size_packs, needs=NEEDS, every=1.9,
         mass=lambda v: len(_pack_places(v)) * _packs(v)[0] * _packs(v)[1] * _packs(v)[2] * PACK_T * .92, blocks=_pack_blocks),
    Load("plates", "Steel plates", plates, weight=1, asks=ASKS, fields=(_LENGTH, FILL), size=lambda v: (_plates(v)[0], round(_plates(v)[1], 4), round(UNDER + .02 * _plates(v)[2], 4)), needs=NEEDS, tie="chains",
         mass=lambda v: _plates(v)[2] * _plates(v)[0] * _plates(v)[1] * .020 * 7.85, blocks=lambda v: (box(0, _plates(v)[0], _plates(v)[1] / 2, UNDER + .02 * _plates(v)[2]),)),
    Load("rebar", "Bars for concrete", rebar, weight=1, asks=ASKS, fields=(_LENGTH, FILL), size=lambda v: (_bundles(v)[0], round(2 * (max(abs(y) for y, _z in _bundles(v)[1]) + BUNDLE + .001), 4), round(max(z for _y, z in _bundles(v)[1]) + BUNDLE + .001, 4)),
         needs=NEEDS, every=2.4, mass=lambda v: len(_bundles(v)[1]) * BUNDLE_T * _bundles(v)[0], blocks=lambda v: (Block(0.0, _bundles(v)[0], _circles(_bundles(v)[1], BUNDLE)),)),
)
