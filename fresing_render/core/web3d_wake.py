"""The water behind a vessel on the web 3D page (task 0844a), no Blender: ``core/wake.py`` as the page's numbers.

``straight`` / ``of_passages`` make the page's block (``st["wake"]``), its script ``web/fr_wake.js`` draws it: the same
formulas as ``core/wake.py`` and ``blender/wake.py`` in the water's shader. **Their constants travel with the page**
(``constants``: the script writes them into its shader), so a changed number needs no change there; a changed *formula*
does (``tests/test_web3d_wake.py`` compares the page's shader with ``core.wake.fields``).

* **STRAIGHT** – one course at one speed: a few numbers, no picture.
* **MAP** – a film in which her speed or course changes: one picture of (distance to her way, way sailed there) per
  passage, at most ``SIDE`` points long, and two short tables. Everything else a place needs (when she passed, her speed,
  the trail's width there) depends on the way sailed only: ``way``. ``now`` = the film's own numbers (time, way sailed, the
  water's shift, knots). The picture is packed (``pack``): whole steps of ``STEP``, differences, gzip.

Coordinates: the sea object's x, y (the page's rest coordinates), metres and seconds; seconds as the page's ``time``.
"""

from __future__ import annotations

import gzip
import math

import numpy as np

from . import vessel_work as VW
from . import wake as W

PICTURE = "wake"                     # the picture's id on the page
SIDE = 512                           # points on the long side …
LIMIT = 300_000                      # … fewer when the packed picture is larger than this (bytes; + a third as text)
STEP = (0.01, 0.02)                  # m: the steps of the distance and of the way in the picture
TABLE = 2048                         # points of the page's table over the way (fr_wake.js)

_OF_WAKE = ("REACH", "EDGE", "WIDTH_C", "WIDTH_P", "FRONT", "ASIDE_FAINT", "SPEED_ON", "FOAM_BAND", "FOAM_TAU",
            "FOAM_LATE", "FOAM_NEAR", "BUB_BAND", "BUB_NEAR", "BUB_FAR", "SLICK_BAND", "SLICK_TAU", "LIFE",
            "SLICK_FULL", "WOBBLE", "ARM_FOAM", "ARM_WIDTH", "FAST", "FAST_TRANSVERSE", "FAST_SIGMA", "RIDGE", "RIDGE_WIDE", "FAST_GAIN",
            "FAST_WHITE", "FAST_ARMS", "HIGH_BOAT", "DRAUGHT", "HIGH_SHIP",
            "BLUNT", "NEAR", "NEAR_FR", "HIGH_LEAST", "WAVE_FADE", "DIVERGENT", "SHARP", "FAST_FROM", "STERN", "ONSET", "RIM",
            "KELVIN_NOW", "GUARD", "G", "KNOT", "KELVIN")
_OF_WORK = ("KELVIN_EDGE", "DIVERGENT_FROM", "KELVIN_SEEN", "TAN_MIN")


def _r(v) -> float:
    return float(f"{float(v):.9g}")


def constants() -> dict:
    """Every number of ``core/wake.py`` the page's shader uses, by its name there."""
    out = {}
    for mod, names in ((W, _OF_WAKE), (VW, _OF_WORK)):
        for n in names:
            v = getattr(mod, n)
            out[n] = [_r(x) for x in v] if isinstance(v, tuple) else _r(v)
    return out


def _hull(hull: W.Hull) -> dict:
    return {"length": _r(hull.length), "hb": _r(hull.hb), "fade": _r(hull.foam_fade), "trail": _r(max(hull.trail, 1e-6))}


def straight(hull: W.Hull, knots: float, mid=(0.0, 0.0), sign: float = 1.0, current=(0.0, 0.0),
             trail: bool = False) -> dict | None:
    """One course at one speed, as ``blender/wake.straight_nodes``: the vessel's middle at ``mid``, her bow to +x (``sign``
    +1) or -x, ``knots`` ahead over the ground, ``current`` (to the bow, to port) m/s, ``trail`` = a still vessel shows one.
    None: too slow to draw anything."""
    wu, wv = float(knots) * W.KNOT - float(current[0]), -float(current[1])
    speed = math.hypot(wu, wv)
    U = float(W.shown_speed(speed, knots, trail))
    if U <= W.SPEED_ON[0] * W.KNOT:
        return None
    c, s = wu / speed, wv / speed
    g, beam, lead = (float(v) for v in W.seen(s, c, hull))
    sign = 1.0 if sign >= 0.0 else -1.0
    return {"kind": W.STRAIGHT, "k": constants(), "hull": _hull(hull), "reach": _r(W.reach_of(beam, hull)),
            "at": [_r(mid[0] - sign * g * hull.length / 2.0), _r(mid[1])], "course": [_r(c * sign), _r(s * sign)],
            "speed": _r(speed), "U": _r(U), "beam": _r(beam), "lead": _r(lead)}


def pack(a: np.ndarray, step: float) -> bytes:
    """A picture as whole steps: the change from the point below, then from the one to the left, small numbers first
    (0, -1, 1, -2 …), the four bytes of each apart. ``fr_wake.js`` ``unpack`` is the way back."""
    v = np.rint(np.asarray(a, np.float64) / step).astype(np.int64)
    v[1:] -= v[:-1].copy()
    v[:, 1:] -= v[:, :-1].copy()
    z = np.where(v < 0, -2 * v - 1, 2 * v).astype("<u4")
    return z.reshape(-1).view(np.uint8).reshape(-1, 4).T.tobytes()


def unpack(raw: bytes, shape: tuple, step: float) -> np.ndarray:
    z = np.frombuffer(raw, np.uint8).reshape(4, -1).T.reshape(-1).view("<u4").astype(np.int64)
    v = np.where(z & 1, -(z + 1) // 2, z // 2).reshape(shape)
    return np.cumsum(np.cumsum(v, axis=1), axis=0) * step


def _now(p: W.Passages, t: np.ndarray) -> list:
    """[t, way, shift x, shift y, knots]: the film's own numbers, only as many moments as straight lines need."""
    sx, sy = p.shift_at(t)
    cols = [np.broadcast_to(np.asarray(v, float), t.shape) for v in (p.way_at(t), sx, sy, p.knots_at(t))]
    keep = np.unique(np.concatenate([np.asarray(VW.thin(c, 1e-3), int) for c in cols]))
    return [[_r(t[i])] + [_r(c[i]) for c in cols] for i in keep]


def _way(line: dict) -> list:
    """[s, T, U, beam, lead] at the corners of her way (a stop: two rows, arriving and leaving)."""
    out = []
    for s, q, left in zip(line["s"], line["q"], line["out"]):
        row = [_r(s), _r(q[2]), _r(q[3]), _r(q[4]), _r(q[5])]
        out.append(row)
        if left > q[2] + 1e-6:
            out.append([row[0], _r(left)] + row[2:])
    return out


def of_passages(track: W.Track, hull: W.Hull, times) -> tuple[dict, bytes] | None:
    """(the page's block, its packed picture) of a film: ``times`` = its frames' seconds. None: nothing to draw."""
    first = W.passages(track, hull, texel=8.0, always_map=True)
    if first.kind != W.MAP:
        return None
    texel = max(W.TEXEL, max(first.map.shape) * first.map.texel / SIDE)
    while True:
        p = W.passages(track, hull, texel=texel, always_map=True)
        m = p.map
        layers = [a for a in (m.last, m.first) if a is not None]
        raw = b"".join(pack(a[..., c], step) for a in layers for c, step in ((0, STEP[0]), (2, STEP[1])))
        data = gzip.compress(raw, 9, mtime=0)
        if len(data) <= LIMIT or texel > 40.0:
            break
        texel *= 1.25
    h, w = m.shape
    return ({"kind": W.MAP, "k": constants(), "hull": _hull(hull), "reach": _r(m.reach), "x0": _r(m.x0), "y0": _r(m.y0),
             "texel": _r(m.texel), "angle": _r(m.angle), "w": w, "h": h, "layers": len(layers), "step": list(STEP),
             "variable": p.variable, "onset": p.onset, "until": p.last_motion + W.release.OLD[1] if np.isfinite(p.last_motion) else None,
             "packets": None if p.groups is None else [p.groups[0], p.groups[1].transpose(1, 0, 2).reshape(-1, 12).tolist()],
             "way": _way(m.line), "now": _now(p, np.asarray(times, float))}, data)
