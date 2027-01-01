"""Tracks and digging chains the app makes itself (task 0868b): shoes, links, teeth, rollers and sprocket round wheels
that are only discs, or in place of a plain block. Plain Python + NumPy, no Blender. Metres, radians.

A made chain is a **row of links coming out of a seam**. The loop is ``core.tracks.Loop`` (runs = tangents,
wheels one tooth per link). Link k hinges at ``c = k p + (T mod p)`` metres after the seam (T = metres of chain run).

* A chain that fits (length = N p, what ``solve`` makes) is exactly a closed chain of N links, each with its own teeth.
* When the boom gets longer (``Stations``) the pitch stays: the row is endless, number ``k - floor(T / p)`` says which teeth
  or scraper bar a link has, and links come out of the seam. What is less than one pitch is an
  overlap of two links there. The seam lies where the chain runs onto the **first wheel** (the drive).

Coordinates of a made chain ("chain coordinates"): the loop's plane is x / y, z across it (the loop's normal), origin the
middle of the CAD loop; the chain runs anticlockwise about z. A **shape** (``Shape``) is drawn in a link's own frame: x
from hinge to hinge, y across, z outwards; a wheel's or a roller's shape in the same kind of frame (x a spoke, y its axis).

``Spec`` = what the user picks, ``solve`` = the loop that fits, ``shapes`` + ``statics`` = what is drawn, ``Stations`` = the
loop as numbers for the node tree (``blender/chain_make.py``), ``frames`` = the same sum in Python (tests, export), ``solid``
= everything as one mesh, ``hull`` = one simple closed body for the soil (tasks/0861/CHAIN-HULLS.md).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import tracks as T, units_text as ut

TRACK, CHAIN = "TRACK", "CHAIN"
KINDS = ("SINGLE", "DOUBLE", "TRIPLE", "FLAT", "RUBBER")
PATTERNS = ("LMR", "SPIRAL", "V", "FULL")
STEEL, BRIGHT, DARK, RUBBER, FRAME = range(5)              # the material places of every shape
MIN_TEETH = 5                   # links round the drive wheel
MAX_PIECES = 16                 # of a loop: 8 wheels
MAX_COLUMNS = 12                # of teeth across the width
MAX_LINKS = 1200
SEAM = 1e-3                     # share of a pitch: a length this close to whole links is whole


class ChainError(ValueError):
    """It cannot be made: the message says why, in plain words."""


@dataclass
class Spec:
    """What the user picks (metres). 0 = "what fits" (``defaults`` fills it in)."""
    what: str = TRACK
    kind: str = "TRIPLE"        # of a track's shoes
    width: float = 0.0
    pitch: float = 0.0          # the wanted length of a shoe / link; the made one is near it (``Made.pitch``)
    height: float = 0.0         # of the grousers or lugs; of a digging chain's teeth
    pattern: str = "LMR"
    scraper: int = 6            # a scraper bar on every n-th link; 0 = none
    rollers: bool = True
    sprocket: bool = True
    lean: int = 1               # +1: the teeth cut when the chain runs forwards


def defaults(spec: Spec, radius: float, wheel_width: float, block_width: float = 0.0) -> Spec:
    """``spec`` with its zeros filled in from the first wheel's radius and width (or the block's)."""
    share = 0.5 if spec.what == CHAIN else 0.28 if spec.kind == "RUBBER" else 0.42
    p = spec.pitch or share * radius
    w = spec.width or block_width or (max(1.5 * wheel_width, 2.0 * p) if spec.what == CHAIN
                                      else max(1.25 * wheel_width, 2.2 * p))
    tall = {"SINGLE": 0.2, "DOUBLE": 0.14, "TRIPLE": 0.1, "FLAT": 0.0, "RUBBER": 0.16}[spec.kind]
    return replace(spec, pitch=p, width=w, height=spec.height or (0.55 if spec.what == CHAIN else tall) * p)


def _half(spec: Spec, p: float) -> float:
    """The links' half height wanted: from the pin line to the wheel they run on."""
    return p * (0.12 if spec.what == TRACK and spec.kind == "RUBBER" else 0.26)


def _plate(spec: Spec, p: float) -> float:
    """The plate's thickness."""
    if spec.what == CHAIN:
        return 0.08 * p
    return {"FLAT": 0.12, "RUBBER": 0.0}.get(spec.kind, 0.055) * p


def _tall(spec: Spec) -> float:
    return 0.0 if spec.what == TRACK and spec.kind == "FLAT" else spec.height


# ---------------------------------------------------------------------------
# the loop that fits
# ---------------------------------------------------------------------------

@dataclass
class Made:
    """The loop with whole links and whole teeth. ``half``: pin line to the wheels' surface; ``out``: pin line to the
    furthest point outside."""
    spec: Spec
    pitch: float
    links: int
    teeth: int
    half: float
    out: float
    centres: np.ndarray
    radii: np.ndarray            # pitch radii, in loop order (the first = the drive)
    loop: T.Loop
    index: list                  # the wheel of the caller's list at each place of the loop order
    down: np.ndarray             # 2-D
    block: bool = False
    tens: float = 0.0            # m one wheel slides on a hydraulic tensioner (task 0922c); 0 = none
    idler: int = 1               # … that wheel's place in the loop order
    way: tuple = ()              # … the way it goes in (2-D, 1 long; none: towards the drive)
    broad: float = 0.0           # … half its width where it is a part of the model


def _loop(centres, radii, p: float, names=None) -> T.Loop:
    order = [T.WheelFit(np.asarray(c, dtype=float), float(r), 1, True, k,
                        tooth=2.0 * math.asin(min(1.0, p / (2.0 * r)))) for k, (c, r) in enumerate(zip(centres, radii))]
    try:
        return T.lay(np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), p, order, names)
    except T.TrackError as exc:
        raise ChainError(str(exc)) from exc


def ordered(centres, radii, names=None) -> list:
    """The wheels' order round the loop, anticlockwise, the first one first. A wheel the chain would not touch is
    refused by name."""
    c = np.asarray(centres, dtype=float)
    n = len(c)
    names = names or [f"wheel {k + 1}" for k in range(n)]
    if n < 2:
        raise ChainError("A chain runs round at least 2 wheels: click the end wheels.")
    if 2 * n > MAX_PIECES:
        raise ChainError(f"At most {MAX_PIECES // 2} wheels: click only the wheels at the ends of the loop, the app "
                         "makes the rollers between them.")
    for i in range(n):
        for j in range(i):
            if np.linalg.norm(c[i] - c[j]) <= radii[i] + radii[j]:
                raise ChainError(f"'{names[j]}' and '{names[i]}' touch or overlap: click two wheels with room between "
                                 "them.")
    if n == 2:
        return [0, 1]
    mid = c.mean(axis=0)
    ang = np.arctan2(c[:, 1] - mid[1], c[:, 0] - mid[0])
    idx = sorted(range(n), key=lambda k: ang[k])
    at = idx.index(0)
    idx = idx[at:] + idx[:at]
    for a in range(n):                                     # each must stick out of the line round its neighbours
        i, j, k = idx[a - 1], idx[a], idx[(a + 1) % n]
        d = T._unit(c[k] - c[i])
        out = np.array([d[1], -d[0]])
        r = lambda q: float(c[q] @ out) + radii[q]
        if r(j) <= max(r(i), r(k)) + 1e-6 and float((c[j] - c[i]) @ d) > 0.0 and float((c[j] - c[k]) @ d) < 0.0:
            raise ChainError(f"'{names[j]}' lies inside the loop: click only the wheels at its ends, the app makes the "
                             "rollers between them.")
    return idx


def _root(f, lo: float, hi: float) -> float:
    """Where the falling ``f`` is 0 between ``lo`` (above) and ``hi`` (below): regula falsi with halved ends (Illinois),
    7 or 8 calls to the last digits (halving took 60, each a whole loop)."""
    a, b = f(lo), f(hi)
    side, x = 0, 0.5 * (lo + hi)
    for _ in range(60):
        if a <= 0.0 or b >= 0.0:
            return lo if a <= 0.0 else hi
        x = (lo * b - hi * a) / (b - a)
        y = f(x)
        if abs(y) < 1e-11 or hi - lo < 1e-15:
            return x
        if y > 0.0:
            lo, a = x, y
            b *= 0.5 if side > 0 else 1.0
            side = 1
        else:
            hi, b = x, y
            a *= 0.5 if side < 0 else 1.0
            side = -1
    return x


def _fit(spec: Spec, shape_of, want_r: float, names=None):
    """(p, N, Z, centres, radii, half, loop): whole links and whole teeth, the pitch and the drive's radius as near to
    what is wanted as they go. ``shape_of(p, R)`` -> (centres, radii, half) with R the drive's pitch radius."""
    want_p = min(spec.pitch, 2.0 * want_r * math.sin(math.pi / MIN_TEETH))
    z0 = math.pi / math.asin(min(1.0, want_p / (2.0 * want_r)))
    best = None

    def at(p, z):
        R = p / (2.0 * math.sin(math.pi / z))
        centres, radii, half = shape_of(p, R)
        return centres, radii, half, _loop(centres, radii, p, names)

    for z in range(max(MIN_TEETH, int(z0) - 2), int(z0) + 4):
        try:
            n0 = at(want_p, z)[3].length / want_p
        except ChainError:
            continue
        for n in range(max(6, int(n0) - 2), int(n0) + 4):
            if n > MAX_LINKS:
                raise ChainError(f"That is {n} links: make them longer.")
            lo, hi = 0.6 * want_p, 1.6 * want_p            # links - n falls as the pitch grows
            try:
                f = lambda p: at(p, z)[3].length / p - n
                if f(lo) < 0.0 or f(hi) > 0.0:
                    continue
                p = _root(f, lo, hi)
                centres, radii, half, loop = at(p, z)
            except ChainError:
                continue
            if half < 0.1 * p:
                continue
            cost = math.log(p / want_p) ** 2 + 0.5 * ((radii[0] - want_r) / want_p) ** 2
            if best is None or cost < best[0]:
                best = (cost, p, n, z, centres, radii, half, loop)
    if best is None:
        raise ChainError("No whole number of links fits round these wheels: the wheels are too close together or too "
                         "small for this length of shoe. Give a shorter one.")
    return best[1:]


def solve(spec: Spec, centres, radii, wheel_width: float, down=(0.0, -1.0), names=None) -> Made:
    """The chain round discs: ``centres`` (n, 2) and ``radii`` (their surface) of the wheels, the drive first, in the
    loop's plane seen so that the loop runs anticlockwise. The links' half height takes up what the teeth need."""
    c, r = np.asarray(centres, dtype=float).reshape(-1, 2), np.asarray(radii, dtype=float)
    if (r <= 0.0).any():
        raise ChainError("A wheel without a size: click a round one.")
    idx = ordered(c, r, names)
    c, r = c[idx], r[idx]
    spec = defaults(spec, r[0], wheel_width)
    nm = {k: names[i] for k, i in enumerate(idx)} if names else None

    def shape_of(p, R):
        h = R - r[0]
        return c, r + h, h

    p, n, z, cc, rr, half, loop = _fit(spec, shape_of, r[0] + _half(spec, spec.pitch), nm)
    return Made(spec, p, n, z, half, half + _plate(spec, p) + _tall(spec), cc, rr, loop, idx, _down(down))


def solve_block(spec: Spec, length: float, height: float, width: float, swap: bool = False) -> Made:
    """The track that takes the place of a block ``length`` x ``height`` x ``width``: as long as it, standing on the same
    ground (down = -y), as high as whole teeth allow. ``swap``: the sprocket at the +x end."""
    if length < 1.6 * height:
        raise ChainError(f"This block is {ut.mm(length, 0)} long and {ut.mm(height, 0)} high: a track is at least 1.6 "
                         "times as long as it is high. Click its end wheels instead.")
    r = 0.5 * height
    spec = defaults(spec, 0.8 * r, 0.0, width)
    out = lambda p: _half(spec, p) + _plate(spec, p) + _tall(spec)
    if out(spec.pitch) > 0.6 * r:
        raise ChainError("The shoes are too thick for this block: make them shorter or their grousers lower.")

    def shape_of(p, R):
        o = R + out(p)
        x = 0.5 * length - o
        cs = np.array([[-x, -r + o], [x, -r + o]])
        return (cs[::-1] if swap else cs), np.array([R, R]), _half(spec, p)

    p, n, z, cc, rr, half, loop = _fit(spec, shape_of, r - out(spec.pitch))
    return Made(spec, p, n, z, half, out(p), cc, rr, loop, [0, 1], _down((0.0, -1.0)), True)


def _down(d) -> np.ndarray:
    d = np.asarray(d, dtype=float)
    return T._unit(d) if float(np.linalg.norm(d)) > 1e-6 else np.array([0.0, -1.0])


# ---------------------------------------------------------------------------
# the shapes
# ---------------------------------------------------------------------------

@dataclass
class Shape:
    """Closed bodies: points, faces (corner lists, turned outwards), the material place of each face."""
    name: str
    v: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    mats: list = field(default_factory=list)

    def loft(self, low, high, mat: int, top=None) -> "Shape":
        """A convex body between two outlines of as many points each; ``top`` = another material for the ``high`` end."""
        low, high = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
        n, base = len(low), len(self.v)
        pts = np.concatenate([low, high])
        mid = pts.mean(axis=0)
        self.v += [tuple(p) for p in pts]
        rows = [(list(range(n)), mat), (list(range(n, 2 * n)), mat if top is None else top)]
        rows += [([i, (i + 1) % n, n + (i + 1) % n, n + i], mat) for i in range(n)]
        for f, m in rows:
            q = pts[f]
            nrm = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)
            if float(nrm @ (q.mean(axis=0) - mid)) < 0.0:
                f = f[::-1]
            self.faces.append([base + i for i in f])
            self.mats.append(m)
        return self

    def slab(self, xz, y0: float, y1: float, mat: int, top=None) -> "Shape":
        """A convex outline in x / z, from y0 to y1; ``top`` = another material for its outermost (highest z) face."""
        xz = np.asarray(xz, dtype=float)
        at = lambda y: np.column_stack([xz[:, 0], np.full(len(xz), y), xz[:, 1]])
        first = len(self.faces)
        self.loft(at(y0), at(y1), mat)
        if top is not None:
            side = range(first + 2, len(self.faces))
            self.mats[max(side, key=lambda k: np.mean([self.v[i][2] for i in self.faces[k]]))] = top
        return self

    def box(self, x0, x1, y0, y1, z0, z1, mat: int, top=None) -> "Shape":
        return self.slab([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, mat, top)

    def rod(self, x, z, r, y0, y1, mat: int, sides: int = 10, ends=None) -> "Shape":
        a = 2.0 * math.pi * np.arange(sides) / sides
        first = len(self.faces)
        self.slab(np.column_stack([x + r * np.cos(a), z + r * np.sin(a)]), y0, y1, mat)
        if ends is not None:
            self.mats[first] = self.mats[first + 1] = ends
        return self

    def triangles(self):
        """(points (n, 3), triangles (m, 3), material place of each)."""
        t, m = [], []
        for f, k in zip(self.faces, self.mats):
            for i in range(1, len(f) - 1):
                t.append((f[0], f[i], f[i + 1]))
                m.append(k)
        return np.array(self.v, dtype=float), np.array(t, dtype=int), np.array(m, dtype=int)


def _rails(s: Shape, p: float, h: float, at: float, thick: float) -> None:
    """The two link plates of one strand, each stepped so that neighbours lie beside each other, and the pin."""
    r = min(0.8 * h, 0.2 * p)
    for side in (-1.0, 1.0):
        a, b = side * at, side * (at + thick)
        c = side * (at + 2.0 * thick)
        s.slab([(-r, -0.45 * h), (-0.45 * r, -h), (0.55 * p, -h), (0.55 * p, h), (-0.45 * r, h), (-r, 0.45 * h)], a, b,
               DARK)
        s.slab([(0.45 * p, -h), (p + 0.45 * r, -h), (p + r, -0.45 * h), (p + r, 0.45 * h), (p + 0.45 * r, h),
                (0.45 * p, h)], b, c, DARK)
    s.rod(0.0, 0.0, 0.42 * r, -(at + 2.6 * thick), at + 2.6 * thick, DARK, 8, BRIGHT)


def rail_place(spec: Spec, p: float) -> tuple:
    """(half the gap between a strand's link plates, a plate's thickness)."""
    return min(0.36 * p, 0.2 * spec.width), min(0.08 * p, 0.05 * spec.width)


def columns(spec: Spec, p: float) -> np.ndarray:
    """Where across the width a digging chain's teeth stand."""
    n = int(min(MAX_COLUMNS, max(3, round(spec.width / (0.62 * p)))))
    edge = 0.5 * spec.width - 0.09 * p
    return np.linspace(-edge, edge, n)


def rows(spec: Spec, p: float) -> list:
    """The pattern: the columns with a tooth, one link after the other, then again."""
    n = len(columns(spec, p))
    if spec.pattern == "FULL":
        return [tuple(range(n))]
    if spec.pattern == "SPIRAL":
        return [(i,) for i in range(n)]
    if spec.pattern == "V":
        return [tuple(sorted({(n - 1) // 2 - i, n // 2 + i})) for i in range((n + 1) // 2)]
    thirds = np.array_split(np.arange(n), 3)
    return [tuple(int(i) for i in t) for t in thirds]


def sequence(spec: Spec, p: float) -> tuple:
    """(link shape numbers along the endless row until it repeats, the rows of teeth). Shape number len(rows) = the
    scraper bar. A track: one shape."""
    if spec.what == TRACK:
        return [0], []
    rw = rows(spec, p)
    every = max(0, int(spec.scraper))
    seq, t = [], 0
    while True:
        i = len(seq)
        if i and t % len(rw) == 0 and (not every or i % every == 0):
            return seq, rw
        if every and i % every == every - 1:
            seq.append(len(rw))
            if every == 1:
                return seq, rw
        else:
            seq.append(t % len(rw))
            t += 1


STANDS = 0.2                        # of a link: moves on by less than this past whole links from picture to picture = seems to stand still


def strobes(travel, pitch: float) -> bool:
    """Metres run at every picture: does it move on so nearly whole links a picture that it seems to stand still (task 0920)? The larger half of
    the pictures it runs in decides."""
    d = np.abs(np.diff(np.asarray(travel, float))) / pitch
    d = d[d > 1e-4]
    if not len(d):
        return False
    n = np.round(d)
    return bool(((n >= 1.0) & (np.abs(d - n) < STANDS)).mean() > 0.5)


def clear_speed(speed: float, pitch: float, fps: float) -> float:
    """The speed (m/s) nearest below ``speed`` that is seen running: no more than 0.4 links a picture, a round number."""
    return math.floor(min(speed, 0.4 * pitch * fps) * 20.0) / 20.0


def _shoe(spec: Spec, m: "Made") -> Shape:
    p, h, w = m.pitch, m.half, 0.5 * spec.width
    s = Shape("shoe")
    tall = _tall(spec)
    if spec.kind == "RUBBER":
        d = 2.0 * h * math.tan(math.pi / m.teeth)           # the belt stays closed on the wheels
        s.slab([(0.0, -h), (p, -h), (p + d, h), (-d, h)], -w, w, RUBBER)
        for side in (-1.0, 1.0):                            # a chevron of two lugs
            y0, y1 = side * 0.04 * w, side * 0.97 * w
            lug = lambda x, y, half, z: [(x - half, y, z), (x + half, y, z)]
            a, b = lug(0.68 * p, y0, 0.16 * p, h * 0.9), lug(0.32 * p, y1, 0.16 * p, h * 0.9)
            c, e = lug(0.68 * p, y0, 0.11 * p, h + tall), lug(0.32 * p, y1, 0.11 * p, h + tall)
            s.loft(a + b[::-1], c + e[::-1], RUBBER)
        return s
    at, thick = rail_place(spec, p)
    _rails(s, p, h, at, thick)
    t = _plate(spec, p)
    if spec.kind == "FLAT":
        s.slab([(0.03 * p, h), (0.97 * p, h), (0.97 * p, h + 0.6 * t), (0.9 * p, h + t), (0.1 * p, h + t),
                (0.03 * p, h + 0.6 * t)], -w, w, STEEL, BRIGHT)
        return s
    s.box(0.03 * p, 0.97 * p, -w, w, h, h + t, STEEL)
    for x in {"SINGLE": (0.16,), "DOUBLE": (0.2, 0.72), "TRIPLE": (0.14, 0.5, 0.86)}[spec.kind]:
        b, e = 0.055 * p, 0.03 * p
        z0, z1 = h + 0.5 * t, h + t + tall
        ends = 0.012 * p                                     # (never in one plane with the plate's ends)
        s.loft([(x * p - b, -w + ends, z0), (x * p + b, -w + ends, z0), (x * p + b, w - ends, z0),
                (x * p - b, w - ends, z0)],
               [(x * p - e, -w + 3 * ends, z1), (x * p + e, -w + 3 * ends, z1), (x * p + e, w - 3 * ends, z1),
                (x * p - e, w - 3 * ends, z1)], STEEL, BRIGHT)
    return s


def _dig_link(spec: Spec, m: "Made", teeth) -> Shape:
    """A digging chain's link: strands of link plates, the bar across, then its ``teeth`` (columns) or, with None, the
    scraper bar."""
    p, h, w, t = m.pitch, m.half, 0.5 * spec.width, _plate(spec, m.pitch)
    s = Shape("scraper" if teeth is None else "link " + "-".join(str(i + 1) for i in teeth))
    at, thick = rail_place(spec, p)
    _rails(s, p, h, at, thick)
    s.box(0.12 * p, 0.88 * p, -w, w, h, h + t, STEEL)
    tall, k = spec.height, float(1 if spec.lean >= 0 else -1)
    X = lambda x: 0.5 * p + k * (x - 0.5) * p                # leans the way it cuts
    if teeth is None:
        s.slab([(X(0.42), h + 0.5 * t), (X(0.58), h + 0.5 * t), (X(0.58), h + t + 0.8 * tall),
                (X(0.46), h + t + 0.8 * tall)], -w + 0.01 * p, w - 0.01 * p, STEEL, BRIGHT)
        return s
    for i in teeth:
        y = float(columns(spec, p)[i])
        b = 0.085 * p
        s.slab([(X(0.2), h + 0.5 * t), (X(0.68), h + 0.5 * t), (X(0.72), h + t + 0.45 * tall),
                (X(0.45), h + t + 0.5 * tall)], y - b, y + b, DARK)
        z0, z1 = h + t + 0.3 * tall, h + t + tall
        c = 0.7 * b
        s.loft([(X(0.46), y - c, z0), (X(0.68), y - c, z0), (X(0.68), y + c, z0), (X(0.46), y + c, z0)],
               [(X(0.88), y - 0.6 * c, z1), (X(0.92), y - 0.6 * c, z1), (X(0.92), y + 0.6 * c, z1),
                (X(0.88), y + 0.6 * c, z1)], BRIGHT)
    return s


def _wheel(m: "Made", disc: bool, teeth: bool) -> Shape:
    """The drive's teeth (between the links' plates), with ``disc`` its wheel too (a block has none)."""
    p, R = m.pitch, float(m.radii[0])
    at, _t = rail_place(m.spec, p)
    s = Shape("sprocket")
    half, low = 0.55 * at, R - m.half
    if disc:
        s.rod(0.0, 0.0, R - max(m.half, 0.2 * p), -half, half, DARK, 40)
        s.rod(0.0, 0.0, 0.42 * R, -1.6 * at, 1.6 * at, DARK, 24)
    if teeth:
        step = 2.0 * math.pi / m.teeth
        foot = min(low, R - 0.2 * p) - 0.06 * p
        for k in range(m.teeth):
            a = (k + 0.5) * step
            u, q = np.array([math.cos(a), 0.0, math.sin(a)]), np.array([-math.sin(a), 0.0, math.cos(a)])
            Y = np.array([0.0, half * 0.98, 0.0])
            ring = lambda rad, wide: [rad * u - wide * q - Y, rad * u + wide * q - Y, rad * u + wide * q + Y,
                                      rad * u - wide * q + Y]
            s.loft(ring(foot, 0.27 * p), ring(R + 0.1 * p, 0.12 * p), DARK, BRIGHT)
    return s


def shapes(m: Made) -> list:
    """Every shape drawn: the link shapes first (``sequence`` counts them), then what ``statics`` names."""
    s, p = m.spec, m.pitch
    if s.what == TRACK:
        out = [_shoe(s, m)]
    else:
        _q, rw = sequence(s, p)
        out = [_dig_link(s, m, t) for t in rw] + ([_dig_link(s, m, None)] if s.scraper else [])
    at, thick = rail_place(s, p)
    wide = at + 2.0 * thick
    if s.what == TRACK and s.kind == "RUBBER":
        wide = 0.36 * s.width
    out.append(_wheel(m, m.block, s.sprocket))
    idler = Shape("idler")
    r1 = float(m.radii[-1]) - m.half
    if m.block:
        idler.rod(0.0, 0.0, r1, -wide, wide, DARK, 40)
        idler.rod(0.0, 0.0, 0.4 * r1, -1.25 * wide, 1.25 * wide, STEEL, 20)
    out.append(idler)
    roller = Shape("roller")
    rr = roller_radius(m)
    roller.rod(0.0, 0.0, rr, -wide, wide, DARK, 18)
    roller.rod(0.0, 0.0, 0.45 * rr, -1.3 * wide, 1.3 * wide, STEEL, 12)
    out.append(roller)
    beam = Shape("frame")
    if m.block:
        d = 0.5 * float(np.linalg.norm(m.centres[1] - m.centres[0]))
        z = 0.46 * r1
        if m.tens > 0.0:                                    # it ends where the barrel sits
            a, e = -d - 0.5 * z, d - cylinder_places(m)[2] - 0.5 * z
            hull = [(-d, -0.6 * z), (e, -0.6 * z), (e, 0.6 * z), (min(0.5 * d, e - 0.1 * z), z), (-0.5 * d, z), (-d, 0.6 * z), (a, 0.0)]
            side = 1.0 if m.centres[1][0] >= m.centres[0][0] else -1.0
            beam.slab([(side * x, y) for x, y in hull], -0.62 * wide, 0.62 * wide, FRAME)
        else:
            beam.slab([(-d, -0.6 * z), (d, -0.6 * z), (d + 0.5 * z, 0.0), (d, 0.6 * z), (0.5 * d, z), (-0.5 * d, z),
                       (-d, 0.6 * z), (-d - 0.5 * z, 0.0)], -0.62 * wide, 0.62 * wide, FRAME)
    out.append(beam)
    if m.tens > 0.0:
        out += [_fork(m, wide), _barrel(m, wide)]
    return out


def cylinder_places(m: Made) -> tuple:
    """Of a tensioner's cylinder, metres from the idler's middle towards the drive: (the fork's back, the barrel's mouth, its
    end)."""
    r, D = float(m.radii[m.idler]) - m.half, float(np.linalg.norm(m.centres[m.idler] - m.centres[0]))
    back = r + m.half + 0.12 * r
    mouth = back + 0.34 * r + m.tens
    return back, mouth, min(mouth + max(1.5 * m.tens, 1.1 * r), max(0.75 * D, mouth + 0.2 * r))


def _along(m: Made) -> np.ndarray:
    d = np.asarray(m.way, float) if len(m.way) == 2 else m.centres[0] - m.centres[m.idler]
    return d / np.linalg.norm(d)


def _tube(s: Shape, d, a: float, b: float, r: float, mat: int, sides: int = 24, ends=None) -> None:
    """A round bar along ``d`` (2-D) from ``a`` to ``b``."""
    t = 2.0 * math.pi * np.arange(sides) / sides
    n = np.array([-d[1], d[0]])
    ring = lambda at: np.column_stack([d[0] * at + n[0] * r * np.cos(t), r * np.sin(t), d[1] * at + n[1] * r * np.cos(t)])
    first = len(s.faces)
    s.loft(ring(a), ring(b), mat)
    if ends is not None:
        s.mats[first] = s.mats[first + 1] = ends


def _fork(m: Made, wide: float) -> Shape:
    """What slides with the idler: two arms beside it, the cross piece behind it and the bright rod. Its place = the idler's."""
    s, d = Shape("tensioner fork"), _along(m)
    n = np.array([-d[1], d[0]])
    r, wide = float(m.radii[m.idler]) - m.half, max(wide, m.broad)
    back, mouth, end = cylinder_places(m)
    at = lambda u, v: tuple(d * u + n * v)
    y0, y1 = 1.04 * wide, 1.04 * wide + max(0.10 * r, 0.02)
    for side in (-1.0, 1.0):
        s.slab([at(-0.24 * r, -0.14 * r), at(-0.12 * r, -0.26 * r), at(back + 0.18 * r, -0.26 * r), at(back + 0.18 * r, 0.26 * r),
                at(-0.12 * r, 0.26 * r), at(-0.24 * r, 0.14 * r)], side * y0, side * y1, STEEL)
    s.slab([at(back, -0.3 * r), at(back + 0.2 * r, -0.3 * r), at(back + 0.2 * r, 0.3 * r), at(back, 0.3 * r)], -y1, y1, STEEL)
    _tube(s, d, back + 0.15 * r, min(mouth + m.tens, end) - 0.02 * r, 0.13 * r, BRIGHT)
    return s


def _barrel(m: Made, wide: float) -> Shape:
    s, d = Shape("tensioner barrel"), _along(m)
    r = float(m.radii[m.idler]) - m.half
    _back, mouth, end = cylinder_places(m)
    _tube(s, d, mouth, end + 0.05 * r, 0.27 * r, FRAME)
    _tube(s, d, mouth - 0.05 * r, mouth + 0.14 * r, 0.32 * r, STEEL)
    return s


def slides(m: Made) -> list:
    """Per row of ``statics``: does it move with a tensioner's idler?"""
    n = len(shapes_of_links(m))
    return [m.tens > 0.0 and (k == n + 4 or (m.block and w == 1)) for k, w, *_r in statics(m)]


def roller_radius(m: Made) -> float:
    return 0.27 * (float(m.radii.min()) - m.half)


def statics(m: Made) -> list:
    """What does not run with the chain: (shape number, wheel's place in the loop order or -1, x, y, angle). A wheel's
    turn comes from the chain."""
    n = len(shapes_of_links(m))
    out = []
    if m.block or m.spec.sprocket:
        out.append((n, 0, 0.0, 0.0, 0.0))
    if m.block:
        out.append((n + 1, 1, 0.0, 0.0, 0.0))
        mid = m.centres.mean(axis=0)
        out.append((n + 3, -1, float(mid[0]), float(mid[1]), 0.0))
    if m.tens > 0.0:
        c = m.centres[m.idler]
        out += [(n + 4, -1, float(c[0]), float(c[1]), 0.0), (n + 5, -1, float(c[0]), float(c[1]), 0.0)]
    if not m.spec.rollers:
        return out
    rr = roller_radius(m)
    runs = [(np.asarray(m.loop.data[i][0]), np.asarray(m.loop.data[i][1])) for i, k in enumerate(m.loop.kinds)
            if k == "LINE"]
    outward = [np.array([d[1], -d[0]]) for d in (T._unit(b - a) for a, b in runs)]
    low = max(range(len(runs)), key=lambda i: float(outward[i] @ m.down))
    top = min(range(len(runs)), key=lambda i: float(outward[i] @ m.down))
    for i, gap in ((low, 2.7 * rr), (top, None)):
        a, b = runs[i]
        if m.tens > 0.0:                                    # from beside one wheel to beside the other, room for the idler to come in
            places = _apart(m, a, b, 7.0 * rr if gap else 12.0 * rr)
            out += [(n + 2, -1, *(float(v) for v in c - outward[i] * (m.half + rr)), 0.0) for c in places]
            continue
        span = float(np.linalg.norm(b - a))
        room = span - 2.0 * rr
        if room <= 0.0:
            continue
        k = max(1, min(40, int(room / gap))) if gap else (1 if span < 12.0 * rr else 2)
        if len(runs) == 2 and i == top and top == low:
            continue
        for j in range(k):
            c = a + (b - a) * ((j + 0.5) / k) - outward[i] * (m.half + rr)
            if (np.linalg.norm(m.centres - c, axis=1) > m.radii - m.half + 1.05 * rr).all():
                out.append((n + 2, -1, float(c[0]), float(c[1]), 0.0))
    return out


def _apart(m: Made, a, b, gap: float) -> list:
    """The places of the rollers along a run a -> b of a track with a tensioner. The shoes have to get between them, so they
    stand further apart than without one (an excavator's: 4 to 5 radii)."""
    rr = roller_radius(m)
    d, span, ends = T._unit(b - a), float(np.linalg.norm(b - a)), []
    for p in (a, b):
        k = int(np.argmin(np.abs(np.linalg.norm(m.centres - p, axis=1) - m.radii)))
        ends.append(2.0 * math.sqrt(rr * (float(m.radii[k]) - m.half + rr)) + 0.1 * rr + (min(m.tens, 0.25 * span) + 0.2 * rr if k == m.idler else 0.0))
    room = span - sum(ends)
    if room < 0.0:
        return []
    k = min(40, int(room / gap)) + 1
    return [a + d * (ends[0] + room * (j / (k - 1) if k > 1 else 0.5)) for j in range(k)]


def small_wheels(m: Made) -> list:
    """(x, y) of what stands still inside the loop: its rollers (and the frame's middle)."""
    n = len(shapes_of_links(m))
    still = [q for q in statics(m) if q[1] < 0 and q[0] < n + 4]
    if m.tens > 0.0:                                            # (the shoes wrap a stone under the frame's middle too)
        still = [q for q in still if q[0] == n + 2] or still
    return [(q[2], q[3]) for q in still]


def shapes_of_links(m: Made) -> list:
    """The link shapes' numbers (0 …)."""
    if m.spec.what == TRACK:
        return [0]
    return list(range(len(rows(m.spec, m.pitch)) + (1 if m.spec.scraper else 0)))


# ---------------------------------------------------------------------------
# the loop as numbers, also while the boom gets longer
# ---------------------------------------------------------------------------

@dataclass
class Stations:
    """The loop's pieces (arc, run, arc, run …, from the first wheel on) at ``K`` lengths of the boom, evenly from
    ``low`` to ``high`` metres. ``a`` (K, P, 3): (x, y) = an arc's middle / a run's start, and the metres of chain where the
    piece begins; ``b`` (K, P, 3): arc: radius, start angle, radians per metre · run: dx, dy, 1 / length. ``total`` (K,)."""
    low: float
    high: float
    pitch: float
    a: np.ndarray
    b: np.ndarray
    total: np.ndarray

    def now(self, e: float):
        """The pieces (a (P, 3), b (P, 3), length) with the boom ``e`` longer."""
        K = len(self.total)
        f = 0.0 if K < 2 or self.high <= self.low else min(1.0, max(0.0, (e - self.low) / (self.high - self.low))) * (K - 1)
        i = min(int(f), max(0, K - 2))
        j, t = min(i + 1, K - 1), f - i
        mix = lambda v: v[i] * (1.0 - t) + v[j] * t
        return mix(self.a), mix(self.b), float(mix(self.total))

    def count(self, e: float) -> int:
        """How many links are drawn."""
        return int(math.ceil(self.now(e)[2] / self.pitch - SEAM))

    @property
    def most(self) -> int:
        return int(math.ceil(float(self.total.max()) / self.pitch - SEAM))


def stations(m: Made, moves=None, low: float = 0.0, high: float = 0.0, steps: int = 0) -> Stations:
    """``moves`` (n, 2): how far each wheel (loop order) goes per metre the boom gets longer. ChainError when the wheels
    would meet inside low … high."""
    if moves is None or high <= low or not np.abs(moves).any():
        moves, low, high, K = np.zeros((len(m.radii), 2)), 0.0, 0.0, 1
    else:
        moves = np.asarray(moves, dtype=float)
        K = steps or 65                                    # (a run's 1 / length is not straight in between: 0.15 mm at 10 m)
    A, B, L = [], [], []
    for k in range(K):
        e = low + (high - low) * (k / (K - 1) if K > 1 else 0.0)
        loop = _loop(m.centres + moves * e, m.radii, m.pitch) if K > 1 else m.loop
        a, b = [], []
        for i, kind in enumerate(loop.kinds):
            s, ln = float(loop.starts[i]), max(float(loop.lengths[i]), 1e-9)
            if kind == "LINE":
                p0, p1 = loop.data[i]
                a.append((p0[0], p0[1], s))
                b.append((p1[0] - p0[0], p1[1] - p0[1], 1.0 / ln))
            else:
                w, a0 = loop.data[i]
                wh = loop.wheels[w]
                if A:
                    was = B[-1][i][1]
                    a0 += 2.0 * math.pi * round((was - a0) / (2.0 * math.pi))
                a.append((wh.centre[0], wh.centre[1], s))
                b.append((wh.radius, a0, wh.tooth / loop.pitch))
        A.append(a)
        B.append(b)
        L.append(loop.length)
    return Stations(float(low), float(high), m.pitch, np.array(A), np.array(B), np.array(L))


def points(st: Stations, c, e: float = 0.0) -> np.ndarray:
    """The loop's points (n, 2) at ``c`` metres of chain after the seam."""
    a, b, total = st.now(e)
    c = np.mod(np.atleast_1d(np.asarray(c, dtype=float)), total)
    i = np.clip((c[:, None] >= a[None, :, 2]).sum(axis=1) - 1, 0, len(a) - 1)
    u = c - a[i, 2]
    ang = b[i, 1] + b[i, 2] * u
    arc = a[i, :2] + b[i, :1] * np.stack([np.cos(ang), np.sin(ang)], axis=1)
    run = a[i, :2] + b[i, :2] * (b[i, 2] * u)[:, None]
    return np.where((i % 2 == 0)[:, None], arc, run)


def frames(m: Made, st: Stations, travel: float = 0.0, e: float = 0.0):
    """(shape number (n,), matrices (n, 4, 4)) of everything drawn, in chain coordinates – what the node tree does."""
    p = m.pitch
    n = st.count(e)
    turns = math.floor(travel / p)
    j = np.arange(n)
    k = (j + turns) % n                                     # a link keeps its place in the mesh (motion blur)
    number = j if len(st.total) < 2 else k - turns
    c = k * p + (travel - turns * p)
    A, B = points(st, c, e), points(st, c + p, e)
    seq, _r = sequence(m.spec, p)
    which = [seq[int(i) % len(seq)] for i in number]
    x = (B - A) / np.maximum(np.linalg.norm(B - A, axis=1, keepdims=True), 1e-12)
    a, b, _L = st.now(e)
    pos, dirs = list(A), list(x)
    for shape, w, px, py, ang in statics(m):
        which.append(shape)
        if w >= 0:
            j = 2 * w
            ang = b[j, 1] + b[j, 2] * (travel - a[j, 2])
            px, py = a[j, 0], a[j, 1]
        pos.append((px, py))
        dirs.append((math.cos(ang), math.sin(ang)))
    pos, dirs = np.array(pos, dtype=float), np.array(dirs, dtype=float)
    M = np.zeros((len(pos), 4, 4))
    M[:, :2, 0] = dirs
    M[:, 2, 1] = 1.0
    M[:, 0, 2], M[:, 1, 2] = dirs[:, 1], -dirs[:, 0]
    M[:, :2, 3] = pos
    M[:, 3, 3] = 1.0
    return np.array(which, dtype=int), M


def solid(m: Made, st: Stations, travel: float = 0.0, e: float = 0.0):
    """Everything as one mesh in chain coordinates: (points, triangles, material place of each triangle). Every shape is
    made of closed bodies that may run into each other."""
    kinds = [s.triangles() if s.v else None for s in shapes(m)]
    V, F, K, off = [], [], [], 0
    which, M = frames(m, st, travel, e)
    for k, mat in zip(which, M):
        if kinds[k] is None:
            continue
        v, t, q = kinds[k]
        V.append(v @ mat[:3, :3].T + mat[:3, 3])
        F.append(t + off)
        K.append(q)
        off += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(K)


def hull(m: Made, st: Stations, e: float = 0.0, teeth: bool = True):
    """One simple closed body for the soil: the loop's outside (to the shoes' or, with ``teeth``, to the tooth tips) as
    wide as the chain. (points, triangles) in chain coordinates; convex, ~100 triangles."""
    a, b, _total = st.now(e)
    grow = m.out if teeth else m.half + _plate(m.spec, m.pitch)
    ring = []
    P = len(a)
    for j in range(0, P, 2):
        nxt = a[j + 1, 2]
        span = b[j, 2] * (nxt - a[j, 2])
        k = max(2, int(math.ceil(span / 0.2)) + 1)
        for u in np.linspace(0.0, 1.0, k):
            ang = b[j, 1] + span * u
            ring.append(a[j, :2] + (b[j, 0] + grow) * np.array([math.cos(ang), math.sin(ang)]))
    ring = np.array(ring)
    n, w = len(ring), 0.5 * m.spec.width
    v = np.concatenate([np.column_stack([ring, np.full(n, -w)]), np.column_stack([ring, np.full(n, w)])])
    t = [(0, i + 1, i) for i in range(1, n - 1)] + [(n, n + i, n + i + 1) for i in range(1, n - 1)]
    for i in range(n):
        j = (i + 1) % n
        t += [(i, j, n + j), (i, n + j, n + i)]
    return v, np.array(t, dtype=int)


def fits(st: Stations, e: float) -> tuple:
    """(the nearest shorter, the nearest longer) boom at which whole links fit exactly; None where the boom does not go
    that far."""
    if len(st.total) < 2:
        return None, None
    x = np.linspace(st.low, st.high, len(st.total))
    links = st.total / st.pitch
    if links[-1] < links[0]:
        x, links = x[::-1], links[::-1]
    now = float(np.interp(e, *((x, links) if x[0] < x[-1] else (x[::-1], links[::-1]))))
    out = []
    for n in (math.floor(now + SEAM), math.floor(now + SEAM) + 1):
        out.append(float(np.interp(n, links, x)) if links[0] - SEAM <= n <= links[-1] + SEAM else None)
    if out[0] is not None and out[1] is not None and out[0] > out[1]:
        out.reverse()
    return tuple(out)
