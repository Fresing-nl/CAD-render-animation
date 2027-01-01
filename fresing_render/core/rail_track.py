"""A net of tracks as things to draw (task 0904b): rails, bed and paving as meshes, sleepers and stones as places. No Blender.

``build(worked, looks)`` cuts every track into pieces and hands them out per **cell** (a square of ``CELL`` m) and look. A cell's
numbers are measured from its own middle: 32-bit numbers far from the world's origin are millimetres apart, a rail's head is
not. Per cell and look one ``Cell``: ``.mesh`` = rails, ballast's floor, slab and paving in one mesh; ``.points`` = where a sleeper
with its bay of stones, a joint's plates, a bearer or a weed stands. ``blender/rails.py`` puts them in the scene.

A track is never quite straight: ``Rough`` moves rails, sleepers and stones together by the same small amounts – tenths of a
millimetre when new, millimetres in an old yard, a dip at every bolted joint –, nothing where tracks meet in a turnout. The
same net gives the same track. Where turnouts and crossings are, ``rail_inlay.py`` lays everything.
"""

from __future__ import annotations

import math
import zlib
from dataclasses import asdict, dataclass

import numpy as np

from . import rail_ballast as B
from . import rail_inlay as I
from . import rail_net as N
from . import rail_profiles as P
from . import rail_shapes as S
from . import rail_types as RT
from . import rail_works as RW

VERSION = 1
CELL = 512.0                # m
PIECE = 128.0               # m of track cut off for one cell
TIE, JOINT, BEARER, WEED = range(4)               # kinds of points
PATCH, SEAT, THING, BARE = I.PATCH, I.SEAT, I.THING, I.BARE      # … and in turnouts; BARE: a sleeper whose stones the turnout has
CLOSE_TO, NEAR_TO = 3000.0, 40000.0               # m of track in all: rails with the finest outline, with the next one
SKIN = 0.012                # m the bed's surface lies under the stones' tops
PAVED = 1.6                 # m from the middle where a paved track's own paving ends
PAVE_LOW = 0.0035           # m its top lies under the rails' (the ground's: rail_bed.STREET_LOW)
STONES = ("grey", "basalt", "red", "pale", "ochre")
SURFACES = ("panels", "asphalt")
WEEDS = 6                   # shapes


@dataclass(frozen=True)
class Look:
    """How a track looks – the choices a project keeps. ``age``: 0848's words; ``use``: how often a train runs, 0 (none for years:
    rusty rails) … 1 (many a day: a bright band); ``dirt`` 0 … 1 oil and sand; ``stones`` which rock; ``surface`` of a paved
    track; ``weeds`` 0 … 1."""
    age: str = "SLIGHT"
    use: float = 0.7
    dirt: float = 0.1
    stones: str = "grey"
    surface: str = "panels"
    weeds: float = 0.0

    def __post_init__(self):
        if self.age not in S.AGES or self.stones not in STONES or self.surface not in SURFACES:
            raise ValueError(f"No such look: {self.age}, {self.stones}, {self.surface}")
        for k in ("use", "dirt", "weeds"):
            if not 0.0 <= getattr(self, k) <= 1.0:
                raise ValueError(f"{k} goes from 0 to 1, not {getattr(self, k)}")


USED = {"high_speed": 1.0, "main": 0.9, "side": 0.65, "yard": 0.38, "port": 0.40, "industry": 0.30, "tram": 0.85, "metro": 0.95}


def usual_look(t: N.Laid) -> Look:
    """What a track looks like when nobody says anything: from its kind and what it is used for."""
    k, use = t.type, USED.get(t.use.id, 0.38)
    age = S.OF_TYPE[k.age]
    if age == "WORN":
        use = min(use, 0.30)
    street = k.bed == "street"
    yard = not street and use < 0.5
    return Look(age, use, {"NEW": 0.0, "SLIGHT": 0.15, "WORN": 0.6}[age] * (1.0 if yard or street else 0.5),
                {"nl_yard_timber": "red", "de_side": "basalt", "de_steel": "basalt", "de_main": "basalt", "factory": "red",
                 "us_main": "red", "us_yard": "basalt", "tram_ballast": "basalt",
                 "jp_main": "basalt", "jp_side": "basalt", "desert_main": "pale", "haul_main": "ochre"}.get(k.id, "grey"),
                "asphalt" if k.id in ("tram_street", "crane", "us_street") else "panels", 0.45 if age == "WORN" and k.bed == "ballast" else 0.0)


def look_dict(look: Look) -> dict:
    return asdict(look)


# --------------------------------------------------------------------------------------------------------------------
# never quite straight
# --------------------------------------------------------------------------------------------------------------------

SIDEWAYS = {"NEW": 0.0003, "SLIGHT": 0.0011, "WORN": 0.0042}        # m, of the waves together
UPWARDS = {"NEW": 0.0003, "SLIGHT": 0.0010, "WORN": 0.0045}
DIP = {"NEW": 0.0, "SLIGHT": 0.0015, "WORN": 0.0040}                # m at a bolted joint


class Rough:
    """How far a track lies from where it should: ``at(m)`` -> (m to the left, m up)."""

    def __init__(self, w: N.Worked, t: N.Laid, look: Look):
        self.t, self.look = t, look
        rng = np.random.default_rng(zlib.crc32(t.id.encode()) + 77)
        long = rng.uniform(3.2, 21.0, (2, 7))
        if t.closed:                                       # whole waves round a ring
            long = t.length / np.maximum(1, np.round(t.length / long))
        self.w = 2 * math.pi / long
        self.ph = rng.random((2, 7)) * 2 * math.pi
        a = rng.uniform(0.5, 1.0, (2, 7)) * np.sqrt(long)
        stiff = 0.25 if t.type.bed != "ballast" else 1.0
        self.a = a / np.sqrt((a * a).sum(1))[:, None] * 1.4 * stiff * np.array([[SIDEWAYS[look.age]], [UPWARDS[look.age]]])
        self.still = []                                    # stretches where other tracks join in: exactly on the line
        for i in w.nodes:
            for v in w.gear(i).ways.values():
                if v[0] == t.id:
                    a_, b_ = sorted((v[1], v[1] + v[2] * v[3].length))
                    self.still.append((a_, b_))
        if not t.closed:
            self.still += [(-9.0, 0.0), (t.length, t.length + 9.0)] if t.lead[0] or t.lead[1] or "." in t.track.start + t.track.end else []
        self.j = S.joints_of(t.type)
        self.joints = joint_metres(t, self.still)

    def at(self, m):
        m = np.asarray(m, float)
        s = np.sin(m[..., None, None] * self.w + self.ph)
        lr = (s * self.a).sum(-1)
        side, up = lr[..., 0], lr[..., 1]
        if self.j.bolted and len(self.joints):
            i = np.clip(np.searchsorted(self.joints, m), 1, len(self.joints) - 1) if len(self.joints) > 1 else np.zeros(m.shape, int)
            d = np.minimum(np.abs(m - self.joints[i]), np.abs(m - self.joints[np.maximum(i - 1, 0)]))
            up = up - DIP[self.look.age] * np.exp(-d / 0.55)
        k = np.ones(m.shape)
        for a, b in self.still:
            d = np.maximum(np.maximum(a - m, m - b), 0.0)
            if self.t.closed:
                q = np.mod(m - a, self.t.length)
                d = np.where(q <= b - a, 0.0, np.minimum(q - (b - a), self.t.length - q))
            k = np.minimum(k, np.clip(d / 7.0, 0, 1))
        k = k * k * (3 - 2 * k)
        return side * k, up * k


def joint_metres(t: N.Laid, still=()) -> np.ndarray:
    """Where a track's rails are joined (bolted or welded), m of its left rail; none in a turnout."""
    j = S.joints_of(t.type)
    n = int(t.length / j.long)
    first = 0.5 * (t.length - n * j.long) if n else 0.5 * t.length
    m = first + j.long * np.arange(n + 1)
    m = m[(m > 0.5) & (m < t.length - 0.5)]
    for a, b in still:
        m = m[(m < a - 0.4) | (m > b + 0.4)]
    return m


# --------------------------------------------------------------------------------------------------------------------
# putting together
# --------------------------------------------------------------------------------------------------------------------

class Cell:
    """What lies in one square with one look (and one kind of track): see the module's text."""

    def __init__(self, at, type_id: str, look: Look, flat: bool):
        self.at, self.type, self.look, self.flat = np.asarray(at, float), type_id, look, flat
        self.metres = 0.0
        self._v, self._f, self._mat, self._smooth, self._p, self._s, self._n = [], [], [], [], [], [], 0
        self._pts = []

    def add(self, V, F, mat: str, smooth, place, sink=0.0):
        self._v.append((V - self.at).astype(np.float32))
        F = np.asarray(F)
        self._f.append((F + self._n).astype(np.int32))
        self._mat.append(np.full(len(F), S.MAT[mat], np.int32))
        self._smooth.append(np.full(len(F), smooth))
        self._p.append(np.asarray(place, np.float32))
        self._s.append(np.broadcast_to(np.asarray(sink, np.float32), len(V)))
        self._n += len(V)

    def shape(self, a: dict, place=(0.9, 0.0, 0.0)):
        """A finished shape (``Shape.arrays``) as part of the mesh."""
        at = np.concatenate([[0], np.cumsum(a["counts"])])[:-1]
        for n in np.unique(a["counts"]):
            on = a["counts"] == n
            self._f.append((a["loops"][at[on][:, None] + np.arange(n)] + self._n).astype(np.int32))
            self._mat.append(np.asarray(a["mat"], np.int32)[on])
            self._smooth.append(np.asarray(a["smooth"])[on])
        self._v.append((a["co"] - self.at).astype(np.float32))
        self._p.append(np.broadcast_to(np.asarray(place, np.float32), (len(a["co"]), 3)))
        self._s.append(np.zeros(len(a["co"]), np.float32))
        self._n += len(a["co"])

    def put(self, at, frames, scale, kind, variant, tone, across=0.0):
        """``across`` > 0: how far from the track's middle the looks take it to lie; 0 = as its shape says."""
        n = len(at)
        self._pts.append(dict(at=(at - self.at).astype(np.float32), quat=_quats(frames).astype(np.float32),
                              scale=np.broadcast_to(np.asarray(scale, np.float32), (n, 3)), kind=np.full(n, kind, np.int32),
                              variant=np.broadcast_to(np.asarray(variant, np.int32), n), tone=np.asarray(tone, np.float32),
                              across=np.broadcast_to(np.asarray(across, np.float32), n)))

    @property
    def mesh(self) -> dict:
        """``co`` (n, 3), ``loops`` and ``counts`` (faces of 4 or 3 corners), ``mat``, ``smooth``, ``place`` (n, 3), ``sink`` =
        how far a point goes down where real stones lie on it."""
        if not self._v:
            z = np.zeros(0, np.int32)
            return dict(co=np.zeros((0, 3), np.float32), loops=z, counts=z, mat=z, smooth=z.astype(bool), place=np.zeros((0, 3), np.float32), sink=np.zeros(0, np.float32))
        return dict(co=np.concatenate(self._v), loops=np.concatenate([f.ravel() for f in self._f]),
                    counts=np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in self._f]), mat=np.concatenate(self._mat),
                    smooth=np.concatenate(self._smooth), place=np.concatenate(self._p), sink=np.concatenate(self._s))

    @property
    def points(self) -> dict:
        if not self._pts:
            return dict(at=np.zeros((0, 3), np.float32), quat=np.zeros((0, 4), np.float32), scale=np.zeros((0, 3), np.float32),
                        kind=np.zeros(0, np.int32), variant=np.zeros(0, np.int32), tone=np.zeros(0, np.float32), across=np.zeros(0, np.float32))
        return {k: np.concatenate([p[k] for p in self._pts]) for k in self._pts[0]}


def _quats(F) -> np.ndarray:
    """(w, x, y, z) of frames whose columns are ahead, left, up."""
    F = np.asarray(F, float)
    m = lambda i, j: F[..., i, j]                          # noqa: E731
    q = np.stack([1 + m(0, 0) + m(1, 1) + m(2, 2), 1 + m(0, 0) - m(1, 1) - m(2, 2), 1 - m(0, 0) + m(1, 1) - m(2, 2),
                  1 - m(0, 0) - m(1, 1) + m(2, 2)], -1)
    i = q.argmax(-1)
    s = 0.5 * np.sqrt(np.maximum(np.take_along_axis(q, i[..., None], -1)[..., 0], 1e-12))
    a, b, c = (m(2, 1) - m(1, 2)), (m(0, 2) - m(2, 0)), (m(1, 0) - m(0, 1))
    d, e, f = (m(0, 1) + m(1, 0)), (m(0, 2) + m(2, 0)), (m(1, 2) + m(2, 1))
    g = 0.25 / s
    out = np.empty(F.shape[:-2] + (4,))
    for k, row in enumerate(((s, a * g, b * g, c * g), (a * g, s, d * g, e * g), (b * g, d * g, s, f * g), (c * g, e * g, f * g, s))):
        out[i == k] = np.stack(row, -1)[i == k]
    return out


def _steps(t: N.Laid, a: float, b: float, most: float, sag: float = 0.0006) -> np.ndarray:
    """Metres from ``a`` to ``b`` close enough together that no rail lies ``sag`` beside its bend."""
    g = np.linspace(a, b, max(2, int((b - a) / 1.0) + 2))
    k = np.abs(t.line.at(g)[2])
    want = 1.0 / np.minimum(most, np.sqrt(8 * sag / np.maximum(k, 1e-9)))
    c = np.concatenate([[0.0], np.cumsum(0.5 * (want[1:] + want[:-1]) * np.diff(g))])
    return np.interp(np.linspace(0, c[-1], max(2, int(math.ceil(c[-1])) + 1)), c, g)


class _Way:
    """A track with its roughness: places on it."""

    def __init__(self, w, t, look):
        self.t, self.rough = t, Rough(w, t, look)

    def at(self, m):
        h = self.t.at(m)
        side, up = self.rough.at(m)
        return h.mid + h.left * side[..., None] + h.up * up[..., None], np.stack([h.ahead, h.left, h.up], -1)


def _ring(o: P.Outline, lean: float, sg: float):
    """An outline for a rail left (+1) or right (-1): (y, z, band, joined to the next point). A sharp corner has two points."""
    p, band = o.p, o.band
    e = np.roll(p, -1, 0) - p
    a = np.arctan2(e[:, 1], e[:, 0])
    turn = np.abs((a - np.roll(a, 1) + math.pi) % (2 * math.pi) - math.pi)
    idx, joined = [], []
    for i in range(len(p)):
        if turn[i] > math.radians(38):
            idx += [i, i]
            joined += [False, True]
        else:
            idx.append(i)
            joined.append(True)
    c, s = math.cos(lean), math.sin(lean)
    q = p[idx]
    return np.stack([q[:, 0] * c - sg * q[:, 1] * s, sg * q[:, 0] * s + q[:, 1] * c], 1), band[idx], np.array(joined)


def _rails(cell: Cell, way: _Way, m0: float, m1: float, level: str, most: float) -> None:
    t = way.t
    lean = math.atan(1.0 / t.type.lean) if t.type.lean else 0.0
    o = P.outline(t.rail.id, level)
    r = way.rough
    for n_rail, y in enumerate(S.rail_places(t.type)):
        sg = 1.0 if y > 0 else -1.0
        ring, band, joined = _ring(P.mirrored(o) if t.rail.groove > 0 and y > 0 else o, lean, sg)
        k = len(ring)
        js = r.joints + (0.5 * r.j.long if r.j.staggered and y < 0 else 0.0)
        js = js[(js > m0) & (js < m1)]
        ms = _steps(t, m0, m1, most)
        gap = 0.5 * r.j.gap
        fat = np.zeros(0)
        if r.j.bolted:
            for d in (0.02, 0.15, 0.5, 1.0):
                ms = np.concatenate([ms, js - d, js + d])
            ms = np.sort(ms[(ms >= m0) & (ms <= m1)])
            near = np.abs(ms[:, None] - js).min(1) if len(js) else np.full(len(ms), 9.0)
            ms = ms[near > gap + 1e-4]
        elif t.type.bed == "ballast" and len(js):
            fat = np.concatenate([js - 0.018, js + 0.018])
            ms = np.sort(np.concatenate([ms, js - 0.022, js + 0.022, fat]))
        ms = ms[np.concatenate([[True], np.diff(ms) > 5e-4])]
        parts = [(m0, m1)]
        if r.j.bolted and len(js):
            cut = np.concatenate([[m0 + gap], js, [m1 - gap]])
            parts = [(a + gap, b - gap) for a, b in zip(cut, cut[1:])]
        for a, b in parts:
            q = np.concatenate([[a], ms[(ms > a + 5e-4) & (ms < b - 5e-4)], [b]])
            mid, F = way.at(q)
            sec = np.broadcast_to(ring, (len(q), k, 2)).copy()
            if len(fat):                                   # a weld: a collar of a few mm round web and foot
                on = np.isin(q, fat)
                out = np.where((np.abs(band) > 5)[:, None], 1.0, 0.0) * 0.0035
                nrm = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
                nrm = np.stack([nrm[:, 1], -nrm[:, 0]], 1) / np.maximum(np.hypot(*nrm.T), 1e-9)[:, None]
                sec[on] += nrm * out
            V = mid[:, None] + F[:, None, :, 1] * (y + sec[..., :1]) + F[:, None, :, 2] * sec[..., 1:]
            i, j = np.meshgrid(np.arange(len(q) - 1), np.nonzero(joined)[0], indexing="ij")
            u, v = (i * k + j).ravel(), (i * k + (j + 1) % k).ravel()
            place = np.empty((len(q), k, 3))
            place[..., 0], place[..., 1], place[..., 2] = band * (1.0 if sg < 0 else -1.0), q[:, None], n_rail
            cell.add(V.reshape(-1, 3), np.stack([u, v, v + k, u + k], 1), "rail", True, place.reshape(-1, 3))
            for end, row in ((a, 0), (b, -1)):             # its ends are closed: a cut face
                if abs(end - m0) < 1e-6 and m0 > 0.01 or abs(end - m1) < 1e-6 and m1 < t.length - 0.01 or (t.closed and end in (m0, m1)):
                    continue
                c = V[row].mean(0)
                f = np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k)], 1)
                pl = np.full((k + 1, 3), (P.OFF, end, n_rail))
                cell.add(np.vstack([V[row], c]), f[:, ::-1] if row == 0 else f, "rail", False, pl)


def _strip(cell, way, m, ys, zs, mat, smooth, own=0.0, sink=None):
    """A band along the track through the points (ys, zs) across, left to right or right to left: its top looks up when the
    ys go up."""
    mid, F = way.at(m)
    k = len(ys)
    zs = np.broadcast_to(zs, (len(m), k))
    V = mid[:, None] + F[:, None, :, 1] * np.asarray(ys)[None, :, None] + F[:, None, :, 2] * zs[..., None]
    i, j = np.meshgrid(np.arange(len(m) - 1), np.arange(k - 1), indexing="ij")
    a = (i * k + j).ravel()
    place = np.empty((len(m), k, 3))
    place[..., 0], place[..., 1], place[..., 2] = ys, np.asarray(m)[:, None], own
    cell.add(V.reshape(-1, 3), np.stack([a, a + k, a + k + 1, a + 1], 1), mat, smooth, place.reshape(-1, 3),
             0.0 if sink is None else sink.ravel())


def _bed(cell: Cell, way: _Way, m0: float, m1: float) -> None:
    """The ballast's own surface, at the stones' tops; where real stones lie it sinks to ``FLOOR`` under them."""
    t = way.t
    c = B.section(t.type)
    h = 0.5 * (c.half + c.foot)
    ys = np.array([0.0, 0.35, 0.62, 0.95, c.end, c.end + 0.10, c.half - 0.08, c.half, c.half + 0.10, h, c.foot, c.foot + 0.12])
    ys = np.unique(np.concatenate([-ys, ys]))
    m = _steps(t, m0, m1, 2.4, 0.004)
    z = B.height(t.type, cell.look.age, ys)
    sink = np.full((len(m), len(ys)), B.FLOOR - SKIN)
    sink[:, [0, -1]] = 0.0
    z = z - SKIN
    z[[0, -1]] = c.down - 0.10
    _strip(cell, way, m, ys, z, "bed", True, 0.0, sink)


def _panel(cell, way, m, y0, y1, z, mat, own, bevel=0.008, deep=0.16, ends=True):
    """One slab, its upper edges broken: ``m`` the metres along it."""
    b = min(bevel, 0.2 * (y1 - y0))
    ys, dy = np.array([y0, y0, y0 + b, y1 - b, y1, y1]), np.array([deep, b, 0, 0, b, deep])
    if ends:
        q = np.concatenate([[m[0], m[0], m[0] + b], m[1:-1], [m[-1] - b, m[-1], m[-1]]])
        dm = np.concatenate([[deep, b, 0], np.zeros(len(m) - 2), [0, b, deep]])
    else:
        q, dm = np.asarray(m), np.zeros(len(m))
    _strip(cell, way, q, ys, z - np.maximum(dm[:, None], dy[None]), mat, False, own)


def _paving(cell: Cell, way: _Way, m0: float, m1: float) -> None:
    """Paving up to the rails, a groove left open beside each: for a grooved rail its own, else a gutter with rubber in it."""
    t, look = way.t, cell.look
    mat = "paving" if look.surface == "panels" else "asphalt"
    r, a = t.rail, 0.5 * t.apart
    z = -PAVE_LOW
    if r.groove > 0:                                       # (the head of a grooved rail is 113 mm, its running side out)
        out, inn = 0.5 * r.head + 0.006, 0.113 - 0.5 * r.head + 0.006
    else:
        out, inn = 0.5 * r.head + (0.030 if r.id.startswith("A") else 0.028), 0.5 * r.head + 0.058
        w = 0.5 * r.web + 0.002
        low = -min(0.036, 0.30 * r.height)
        m = _steps(t, m0, m1, 1.2)
        for sg in (1, -1):
            for y0, y1 in ((sg * a - (inn if sg > 0 else out) - 0.004, sg * a - w), (sg * a + w, sg * a + (out if sg > 0 else inn) + 0.004)):
                _strip(cell, way, m, np.array([y0, 0.5 * (y0 + y1), y1]), np.array([low, low - 0.002, low]), "rubber", True)
    across = [(-PAVED, -a - out), (-a + inn, a - inn), (a + out, PAVED)]
    if look.surface == "panels":
        for y0, y1 in across:                              # sand and dirt in the joints
            _strip(cell, way, _steps(t, m0, m1, 2.0), np.array([y0 + 0.012, y1 - 0.012]), np.full(2, z - 0.009), "rubber", True)
        first, last = int(math.floor(m0 / 2.0)), int(math.ceil(m1 / 2.0))
        rng = np.random.default_rng(zlib.crc32(t.id.encode()) % 100000 + first)
        for i in range(first, last):
            p0, p1 = max(i * 2.0, m0) + 0.007, min(i * 2.0 + 2.0, m1) - 0.007
            if p1 - p0 < 0.05:
                continue
            for y0, y1 in across:
                sit = 0.0015 * rng.uniform(-1, 0.4) * (1.0 if look.age == "WORN" else 0.5)
                _panel(cell, way, _steps(t, p0, p1, 1.0), y0, y1, z + sit, mat, rng.random())
    else:
        m = _steps(t, m0, m1, 1.5)
        for y0, y1 in across:
            _panel(cell, way, m, y0, y1, z, mat, 0.5, 0.004, ends=False)


def _slab(cell: Cell, way: _Way, m0: float, m1: float) -> None:
    t = way.t
    top = -S.seat(t.type) - 0.12
    n = max(1, round((m1 - m0) / 5.0))
    cuts = np.linspace(m0, m1, n + 1)
    rng = np.random.default_rng(int(m0) + 3)
    for a, b in zip(cuts, cuts[1:]):
        _panel(cell, way, _steps(t, a + 0.006, b - 0.006, 2.5), -1.55, 1.55, top, "paving", rng.random(), 0.02, 0.34)


def _ties(cell: Cell, way: _Way, m, gap, kind=TIE) -> None:
    t = way.t
    at, F = way.at(m)
    rng = np.random.default_rng(zlib.crc32(t.id.encode()) + int(m[0] * 10))
    flip = rng.random(len(m)) < 0.5
    if t.type.gauge2 > 0:
        flip[:] = False                                    # a third rail lies on one side
    F = np.where(flip[:, None, None], F * np.array([-1.0, -1.0, 1.0]), F)
    sc = np.stack([gap / t.type.spacing, np.ones(len(m)), np.ones(len(m))], 1)
    cell.put(at, F, sc, kind, rng.integers(0, S.VARIANTS, len(m)), rng.random(len(m)))


def _weeds(cell: Cell, way: _Way, m0: float, m1: float, off=()) -> None:
    """Weeds in bunches, most at the ballast's sides and between the rails, where no wheel and no foot goes."""
    t, much = way.t, cell.look.weeds
    if much <= 0 or t.type.bed != "ballast":
        return
    rng = np.random.default_rng(zlib.crc32(t.id.encode()) + int(m0) + 5)
    n = rng.poisson((m1 - m0) * 26.0 * much)
    if not n:
        return
    m = rng.uniform(m0, m1, n)
    clump = 0.5 + 0.5 * np.sin(m * 0.61 + rng.random() * 6) * np.sin(m * 0.23 + rng.random() * 6) + 0.2 * np.sin(m * 1.7)
    m = m[rng.random(n) < np.maximum(clump, 0.0) ** 1.5]
    m = m[~_inside(m, off)]
    if not len(m):
        return
    c = B.section(t.type)
    a = 0.5 * t.apart
    side = rng.random(len(m))
    y = np.where(side < 0.30, rng.uniform(-a + 0.12, a - 0.12, len(m)),
                 np.where(rng.random(len(m)) < 0.5, -1, 1) * np.where(side < 0.65, rng.uniform(a + 0.12, c.half, len(m)), rng.uniform(c.half, c.foot + 0.25, len(m))))
    at, F = way.at(m)
    z = B.height(t.type, cell.look.age, y) - 0.02
    at = at + F[..., 1] * y[:, None] + F[..., 2] * z[:, None]
    w = rng.random(len(m)) * 2 * math.pi
    tip = rng.normal(0, 0.12, (len(m), 2))
    up = np.stack([tip[:, 0], tip[:, 1], np.ones(len(m))], 1)
    up /= np.linalg.norm(up, axis=1)[:, None]
    x = np.stack([np.cos(w), np.sin(w), -(up[:, 0] * np.cos(w) + up[:, 1] * np.sin(w)) / up[:, 2]], 1)
    x /= np.linalg.norm(x, axis=1)[:, None]
    big = (0.05 + 0.30 * rng.random(len(m)) ** 2.0) * np.where(side < 0.30, 0.6, 1.0)
    cell.put(at, np.stack([x, np.cross(up, x), up], -1), np.repeat(big[:, None], 3, 1), WEED, rng.integers(0, WEEDS, len(m)), rng.random(len(m)))


def _plates(cell: Cell, way: _Way, m0: float, m1: float) -> None:
    r, t = way.rough, way.t
    if not r.j.bolted:
        return
    lean = math.atan(1.0 / t.type.lean) if t.type.lean else 0.0
    for y in S.rail_places(t.type):
        js = r.joints + (0.5 * r.j.long if r.j.staggered and y < 0 else 0.0)
        js = js[(js > m0) & (js <= m1) & (js < t.length - 0.3)]
        if not len(js):
            continue
        at, F = way.at(js)
        sg = 1.0 if y > 0 else -1.0
        c, s = math.cos(lean), math.sin(lean) * sg
        left, up = F[..., 1] * c + F[..., 2] * s, F[..., 2] * c - F[..., 1] * s
        cell.put(at + F[..., 1] * y, np.stack([F[..., 0], left, up], -1), 1.0, JOINT, 0, np.full(len(js), 0.5))


def _inside(m, spans) -> np.ndarray:
    out = np.zeros(len(m), bool)
    for a, b in spans:
        out |= (m >= a) & (m <= b)
    return out


def _left(m0: float, m1: float, spans, length: float, closed: bool) -> list:
    """What is left of m0 … m1 without ``spans`` (on a ring they may run over its beginning)."""
    out = [(m0, m1)]
    for a, b in spans:
        for d in (0.0, -length, length) if closed else (0.0,):
            out = [q for x, y in out for q in ((x, min(y, a + d)), (max(x, b + d), y)) if q[1] - q[0] > 0.02]
    return out


def _by_cell(at):
    k = np.floor(at[:, :2] / CELL + 0.5).astype(int)
    for key in np.unique(k, axis=0):
        yield tuple(int(v) for v in key), (k == key).all(1)


def drawn(w: N.Worked) -> list:
    """The tracks drawn here: the user's own (a slip's inner bends, a turntable's bridge: ``rail_inlay``)."""
    return [i for i in w.tracks if "/" not in i]


def fineness(w: N.Worked) -> str:
    """How finely turnouts are drawn: by how many there are."""
    n = sum(1 for q in w.nodes.values() if q.row is not None and q.shape != "buffer")
    return "close" if n <= 10 else "near" if n <= 60 else "far"


def build(w: N.Worked, look_of=None, chosen=None, moving=None) -> dict:
    """{(cell x, cell y, type, look): Cell}. ``look_of(laid)`` -> ``Look`` (None: every track's usual one); ``chosen(node)`` ->
    ``rail_inlay.Chosen`` (None: the usual); ``moving``: a dict that gets what moves, (node, drive) -> ``Inlay.moving``'s."""
    look_of = look_of or usual_look
    out: dict = {}
    ids = drawn(w)
    total = sum(w.tracks[i].length for i in ids)
    level = "close" if total <= CLOSE_TO else "near" if total <= NEAR_TO else "far"

    open_ = RW.bare(w)                                     # task 0904g: on an open steel bridge the rails lie on its own timbers

    def cells(key, type_id, look) -> Cell:
        k = (*key, type_id, look)
        if k not in out:
            out[k] = Cell((key[0] * CELL, key[1] * CELL, 0.0), type_id, look, False)
        return out[k]
    inlay = I.Inlay(w, look_of, chosen, fineness(w)) if w.nodes else None
    taken, zones = (inlay.taken, inlay.zones) if inlay else ({}, {})
    if moving is not None and inlay:
        moving.update(inlay.moving)
    for i in ids:
        t = w.tracks[i]
        look = look_of(t)
        way = _Way(w, t, look)
        most = {"NEW": 6.0, "SLIGHT": 2.5, "WORN": 1.6}[look.age] * (1.0 if total <= NEAR_TO else 1.6)
        n = max(1, math.ceil(t.length / PIECE))
        cuts = np.linspace(0.0, t.length, n + 1)
        ties, gap, works = np.zeros(0), np.zeros(0), open_.get(i, ())
        if t.type.bed != "street":
            if t.sleeper.long:
                ties = inlay.ties[i] if inlay else w.own_sleepers(i)
            else:
                k = max(1, round(t.length / t.type.spacing))
                ties = (np.arange(k) + 0.5) * t.length / k
            d = np.diff(ties)
            gap = np.full(len(ties), t.type.spacing)
            if len(d):
                d = np.minimum(d, 1.15 * t.type.spacing)
                gap = 0.5 * (np.concatenate([d[:1], d]) + np.concatenate([d, d[-1:]]))
        for p, q in works:
            on = ~t.within(ties, p, q)
            ties, gap = ties[on], gap[on]
        bare = np.concatenate(inlay.bare[i]) if inlay and i in inlay.bare else np.zeros(0)
        off, hidden = (*zones.get(i, ()), *works), taken.get(i, ())
        mids = t.line.at(0.5 * (cuts[1:] + cuts[:-1]))[0]
        for a, b, p in zip(cuts, cuts[1:], mids):
            key = tuple(int(math.floor(v / CELL + 0.5)) for v in p)
            cell = cells(key, t.type.id, look)
            cell.metres += b - a
            for a_, b_ in _left(a, b, hidden, t.length, t.closed):
                _rails(cell, way, a_, b_, level, most)
            for a_, b_ in _left(a, b, off, t.length, t.closed):
                if t.type.bed == "street":
                    _paving(cell, way, a_, b_)
                elif t.type.bed == "slab":
                    _slab(cell, way, a_, b_)
                elif B.section(t.type) is not None:
                    _bed(cell, way, a_, b_)
            if t.type.bed == "ballast":
                _weeds(cell, way, a, b, off)
            _plates(cell, way, a, b)
            for m, g, kind in ((ties, gap, TIE), (bare, np.full(len(bare), t.type.spacing), BARE)):
                on = (m >= a) & (m < b) if b < t.length else m >= a
                if on.any():
                    _ties(cell, way, m[on], g[on], kind)
    if inlay:
        inlay.put(cells, _by_cell)
    return out
