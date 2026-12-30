"""The true roofs of a place in the Netherlands (task 0863f): the roof faces of the 3DBAG (every building of the country, worked
out from the laser heights) -> each building's roof as the Workshop tab's own: kind, eaves, slope, ridge – a building that can
be changed like one drawn by hand. No Blender, no network.

``read`` = one answer of the service (CityJSON features) -> ``Roof``; ``pack`` / ``unpack`` = the small form that is kept beside
the project (only the roof faces and the ground's height, to the centimetre); ``Roofs`` = them round a place; ``fit`` = every
house of ``real_houses`` gets the roof that lies nearest to the faces over it. Where one roof does not do – a house with a lower
part behind it, two wings – its plan is cut in up to ``PARTS_MOST`` rooms along its own directions, each with a roof of its own.
A house nothing is known of, or whose roof no shape of the app comes near, keeps the guess.
"""

from __future__ import annotations

import gzip
import json
import math
import re
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import geo
from . import place_nl as N
from . import real_shapes as P
from . import workshop as W

CREDIT = "© 3DBAG by tudelft3d and 3DGI"
FORM = "fresing roofs 1"
PAGE = 50                          # buildings an answer (as the service's own example asks; its default is 10)
PAGES_MOST = 1000
UNPACKED_MOST = 400_000_000        # bytes a kept file may unpack to
PAGE_MOST = 60_000_000             # … and one answer of the service (50 buildings: 1 to 3 MB)
FACES_MOST = 4000                  # of one building: more is no building
PARTS_MOST = 6
COVERED = 0.7                      # so much of a house has to lie under known roof faces
STEEPER = 0.75                     # degrees past the steepest the app builds: said
LOWEST = 1.5                       # m over its floor: lower is no building's roof
CRS = ("7415", "28992")            # the Dutch grid, with and without its heights
SPIRE = math.tan(math.radians(82.0))   # the steepest slope a shape is recognised at (it is built at ``W.PITCH_RANGE``'s most)
GOOD = 0.30                        # m the roof is off on average: no reason to look for a better one
OFF_MOST = 0.9                     # m … and past this (or an eighth of the height) no roof of the app is like it
SPLIT_GAIN = 0.72                  # a cut has to bring the roof this much nearer
LEAST_SIDE = 1.6                   # m: no room narrower than this
LEAST_AREA = 5.0
HIGHEST = 300.0                    # m over its floor: higher is no building's roof
SAME = 2e-3                         # m: a corner this near a cut lies on it
UNDER_OFF = 0.6                    # m: the place's ground under a house and the data's this near: they are the same
FLOOR_OFF = 1.0                    # m: the place's ground and the data's this far apart: heights count from the data's own


class RoofError(ValueError):
    """An answer that cannot be read, in one plain sentence."""


_BAD = (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError, RecursionError, zlib.error)


# ------------------------------------------------------------------------------------------------------------ the data

@dataclass
class Roof:
    """One building's roof: ``faces`` = [[ring of (x, y, height), …holes] …] in the Dutch grid, m above NAP."""
    id: str
    ground: float | None
    faces: list


def query(x0: float, y0: float, x1: float, y1: float) -> str:
    """What is asked after the service's address: the buildings of a box in the Dutch grid."""
    return f"collections/pand/items?bbox={x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}&limit={PAGE}"


def next_page(asked: str, link: str) -> str:
    """The address of the next page: what the answer's link asks, of the server that was asked ("" = no such link)."""
    q = link.partition("?")[2].partition("#")[0]
    return f"{asked.partition('?')[0]}?{q}" if "bbox=" in q and re.fullmatch(r"[A-Za-z0-9=&.,:%_+-]{1,500}", q) else ""


def _number(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _surfaces(geom) -> list:
    """[(surface, its kind's words)] of a CityJSON geometry."""
    kind, bounds = geom.get("type"), geom.get("boundaries")
    sem = geom.get("semantics") or {}
    kinds, values = sem.get("surfaces") or [], sem.get("values")
    if kind == "Solid":
        shells = list(zip(bounds, values or [None] * len(bounds)))
    elif kind in ("MultiSurface", "CompositeSurface"):
        shells = [(bounds, values)]
    elif kind in ("MultiSolid", "CompositeSolid"):
        shells = [p for b, v in zip(bounds, values or [None] * len(bounds)) for p in zip(b, v or [None] * len(b))]
    else:
        return []
    out = []
    for shell, vals in shells:
        for k, s in enumerate(shell):
            i = vals[k] if vals is not None and k < len(vals) else None
            out.append((s, str(kinds[i].get("type")) if isinstance(i, int) and 0 <= i < len(kinds) else ""))
    return out


def _open(data: bytes, most: int = UNPACKED_MOST) -> bytes:
    """A packed answer unpacked, not past ``most`` bytes."""
    if data[:2] != b"\x1f\x8b":
        return data
    z = zlib.decompressobj(31)
    raw = z.decompress(data, most)
    if not z.eof:
        raise ValueError
    return raw


def read(data: bytes, odd: list | None = None) -> tuple:
    """(roofs, address of the next page or "", how many there are in all or None, every building's id – some have no model)
    of one answer of the service. A building that cannot be read is left out: it keeps its guess. ``odd`` gets, in words, what
    was not as expected. An answer in another grid than the Dutch one is refused."""
    odd = [] if odd is None else odd
    try:
        d = json.loads(_open(data, PAGE_MOST))
        if not isinstance(d, dict):
            raise ValueError
        feats = d.get("features")
        if feats is None and d.get("type") == "CityJSONFeature":
            feats = [d]
        if not isinstance(feats, list):
            raise ValueError
        meta = d.get("metadata") if isinstance(d.get("metadata"), dict) else {}
        general = meta.get("transform") or d.get("transform")
        grid = str(meta.get("referenceSystem") or "")
        if grid and not re.search(rf"(?<!\d)({'|'.join(CRS)})(?!\d)", grid):
            raise RoofError(f"The answer about the roofs is not in the Dutch grid but in {grid[-40:]}")
        roofs, bad = [], None
        for f in feats:
            try:
                r = _feature(f, general)
            except _BAD as e:
                bad = e
                odd.append(f"building {_name(f) or 'without a number'} cannot be read ({type(e).__name__}: {str(e)[:60]})")
                continue
            if r is not None:
                roofs.append(r)
                if r.ground is None:
                    odd.append(f"building {r.id} has no height of its ground")
        if bad is not None and not roofs:
            raise ValueError from bad
        links = d.get("links") or []
        nxt = next((str(ln.get("href") or "") for ln in links if isinstance(ln, dict) and ln.get("rel") == "next"), "")
        total = d.get("numberMatched")
        return roofs, nxt, int(total) if _number(total) is not None else None, \
            [n for n in map(_name, feats) if n]
    except RoofError:
        raise
    except _BAD as e:
        raise RoofError("The answer about the roofs cannot be read") from e


def _name(f) -> str:
    return str(f.get("id") or "") if isinstance(f, dict) else ""


def _feature(f, general) -> Roof | None:
    t = f.get("transform") or general or {"scale": [1, 1, 1], "translate": [0, 0, 0]}
    objects = f["CityObjects"]
    v = np.array(f["vertices"], float).reshape(-1, 3) * np.array(t["scale"], float).reshape(3) \
        + np.array(t["translate"], float).reshape(3)
    if len(v) and not np.isfinite(v).all():
        raise ValueError
    ground, floor, faces, name = None, None, [], str(f.get("id") or "")
    for key, o in objects.items():
        a = o.get("attributes") or {}
        if ground is None:
            ground = _number(a.get("b3_h_maaiveld"))
        name = name or str(key)
        best = None
        for g in o.get("geometry") or []:                  # the finest one that has roof faces
            lod = _number(float(g.get("lod") or 0))
            if best is None or lod > best[0]:
                every = _surfaces(g)
                got = [s for s, kind in every if kind == "RoofSurface"]
                best = (lod, got) if got else best
                low = [float(v[np.array(s[0], int), 2].min()) for s, kind in every if kind == "GroundSurface" and got]
                floor = min(low + [floor] if floor is not None else low, default=None)
        for s in best[1] if best else ():
            if len(faces) >= FACES_MOST:
                return None
            faces.append([np.round(v[np.array(ring, int)], 2) for ring in s if len(ring) >= 3])
    faces = [q for q in faces if q]
    return Roof(name, floor if ground is None else ground, faces) if faces else None


def pack(roofs: list) -> bytes:
    """What is kept: centimetres from one corner, packed; the same roofs give the same bytes."""
    each = {r.id: r for r in roofs}                       # (a building on two pages counts once)
    pts = [q for r in each.values() for f in r.faces for q in f]
    x0, y0 = (float(math.floor(min(q[:, k].min() for q in pts))) for k in (0, 1)) if pts else (0.0, 0.0)
    off = np.array([x0, y0, 0.0])
    d = {"form": FORM, "corner": [x0, y0], "roofs": [
        [r.id, None if r.ground is None else round(r.ground, 2),
         [[np.round((q - off) * 100).astype(int).ravel().tolist() for q in f] for f in r.faces]]
        for r in sorted(each.values(), key=lambda r: r.id)]}
    return gzip.compress(json.dumps(d, separators=(",", ":")).encode(), 6, mtime=0)


def unpack(data: bytes) -> list:
    try:
        d = json.loads(_open(data))
        if d["form"] != FORM:
            raise ValueError
        off = np.array([*d["corner"], 0.0], float)
        out = [Roof(str(i), _number(g), [[np.array(q, float).reshape(-1, 3) / 100.0 + off for q in f] for f in faces])
               for i, g, faces in d["roofs"]]
        if not all(f and all(np.isfinite(q).all() and len(q) >= 3 for q in f) for r in out for f in r.faces):
            raise ValueError
        return out
    except _BAD as e:
        raise RoofError("The kept roofs cannot be read") from e


@dataclass
class _Face:
    rings: list                    # [(n, 2)] metres round the place
    plane: tuple                   # height = a x + b y + c, m above NAP
    lo: np.ndarray
    hi: np.ndarray
    area: float
    ground: float | None


def _plane(q: np.ndarray):
    """(a, b, c) of the plane through a ring (Newell), None for an upright or flat-lined one."""
    m = q.mean(0)
    d = q - m
    n = np.cross(d, np.roll(d, -1, 0)).sum(0)
    if abs(n[2]) < 1e-3 or abs(n[2]) < 0.05 * float(np.hypot(n[0], n[1])):
        return None
    a, b = -n[0] / n[2], -n[1] / n[2]
    return float(a), float(b), float(m[2] - a * m[0] - b * m[1])


class Roofs:
    """The roofs round a place: ``list`` = ``Roof``s in the Dutch grid."""

    def __init__(self, roofs: list, lat: float, lon: float):
        self.faces: list = []
        near = geo.Local(lat, lon)
        rings = [(r, f, q) for r in roofs for f in r.faces for q in f]
        if not rings:
            return
        all_ = np.vstack([q for _r, _f, q in rings])
        x, y = near.xy(*N.from_rd(all_[:, 0], all_[:, 1]))
        at, k = np.column_stack([x, y, all_[:, 2]]), 0
        for r in roofs:
            for f in r.faces:
                mine = []
                for q in f:
                    mine.append(at[k:k + len(q)])
                    k += len(q)
                pl = _plane(mine[0])
                if pl is not None:
                    xy = [m[:, :2] for m in mine]
                    self.faces.append(_Face(xy, pl, xy[0].min(0), xy[0].max(0), abs(P.area(xy[0])), r.ground))
        self.lo = np.array([f.lo for f in self.faces]).reshape(-1, 2)
        self.hi = np.array([f.hi for f in self.faces]).reshape(-1, 2)

    def over(self, ring: np.ndarray) -> list:
        """The faces near an outline."""
        if not self.faces:
            return []
        lo, hi = ring.min(0), ring.max(0)
        return [self.faces[i] for i in np.flatnonzero((self.lo < hi).all(1) & (self.hi > lo).all(1))]


# -------------------------------------------------------------------------------------------------------- one roof's fit

@dataclass
class Fit:
    """A roof of the app: the fields of ``workshop.Room``, heights over the building's floor."""
    roof: str
    eaves: float
    pitch: float = 6.0
    ridge: float | str = "long"
    more: dict = field(default_factory=dict)      # ridge_at, saw_flip, spans
    off: float = 0.0                              # m on average from the data
    top: float = 0.0
    true: float = 0.0                             # its height in the data, where that is more than the app builds
    steep: float = 0.0                            # degrees, where its slope in the data is more than the app builds
    peak: float = 0.0                             # … and how high its ridge stands there
    raised: float = 0.0                           # m its eaves were lifted to the lowest the app builds

    def room(self) -> dict:
        return {"eaves": self.eaves, "roof": self.roof, "pitch": self.pitch, "ridge": self.ridge, **self.more}


def _directions(poly, faces) -> list:
    """Angles a ridge may run at: along the plan's own sides, and across the steepest faces' fall."""
    c, s = P.axis_of(poly)
    a = math.degrees(math.atan2(s, c)) % 90.0
    out = [a, a + 90.0]
    steep = [(f.area, math.degrees(math.atan2(f.plane[1], f.plane[0])) % 90.0) for f in faces
             if math.hypot(*f.plane[:2]) > 0.12]
    if steep:
        z = sum(w * complex(math.cos(math.radians(4 * d)), math.sin(math.radians(4 * d))) for w, d in steep)
        b = math.degrees(math.atan2(z.imag, z.real)) / 4 % 90.0
        if min(abs(b - a), 90 - abs(b - a)) > 6.0:
            out += [b, b + 90.0]
    return out


def _shapes(poly, pts, angle):
    """(roof, more, ridge angle, penalty, how high each point stands for a slope of 1, the highest of it) of every roof that
    may stand on a plan with its ridge at ``angle`` – as ``workshop._Frame`` and ``workshop_roofs.Profile`` build them."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    u, v = pts[:, 0] * c + pts[:, 1] * s, -pts[:, 0] * s + pts[:, 1] * c
    pu, pv = poly[:, 0] * c + poly[:, 1] * s, -poly[:, 0] * s + poly[:, 1] * c
    u0, u1, v0, v1 = pu.min(), pu.max(), pv.min(), pv.max()
    w = v1 - v0
    tent = w / 2 - np.abs(v - (v0 + v1) / 2)
    ridge = round(angle, 2)
    yield "pitched", {}, ridge, 0.02, tent, w / 2
    yield "mono", {}, ridge, 0.02, v - v0, w
    yield "mono", {}, ridge + 180.0, 0.02, v1 - v, w
    if u1 - u0 > 0.95 * w:
        yield "hipped", {}, ridge, 0.03, np.minimum(tent, np.minimum(u - u0, u1 - u)), min(w, u1 - u0) / 2
    for at, k in (("third", 1 / 3), ("quarter", 0.25)):
        for flip, x in ((False, v - v0), (True, v1 - v)):
            yield "uneven", {"ridge_at": at, "saw_flip": flip}, ridge, 0.06, np.where(
                x < k * w, x, (w - x) * k / (1 - k)), k * w
    for n in range(2, 7):
        b = w / n
        if b < 5.0:
            break
        yield "pitched", {"spans": n}, ridge, 0.03 * n, b / 2 - np.abs((v - v0) % b - b / 2), b / 2


def _lines(G, z, lo, hi) -> tuple:
    """For every row g of ``G`` the base and the slope (kept in its ``lo`` … ``hi``) that bring base + slope g nearest to z, and
    how far each point is off; dormers and chimneys count little. All rows at once: a town has a hundred thousand."""
    w = np.ones(G.shape)
    for _ in range(4):
        sw = w.sum(1)
        gm, zm = np.einsum("ij,ij->i", w, G) / sw, w @ z / sw
        dg = G - gm[:, None]
        wd = w * dg
        var = np.einsum("ij,ij->i", wd, dg)
        up = wd @ z                                        # (the weighted dg add up to nothing: z needs no middle)
        t = np.minimum(np.maximum(np.where(var > 1e-9, up / np.maximum(var, 1e-9), lo), lo), hi)
        e = zm - t * gm
        r = np.abs(z - e[:, None] - t[:, None] * G)
        w = 1.0 / np.maximum(1.0, r / 0.35)
    return e, t, r


def fit_one(poly, pts, z, faces) -> Fit:
    """The roof of the app that lies nearest to the heights ``z`` (over the floor) at ``pts`` on a plan."""
    rows = [("flat", {}, "long", 0.0, np.zeros(len(z)), 0.0)]
    e, t, r = _lines(rows[0][4][None], z, np.zeros(1), np.zeros(1))
    off = r.mean(1)
    k, slope = 0, {}
    if off[0] > 0.08:
        for a in _directions(poly, faces):
            rows += _shapes(poly, pts, a)
        G = np.array([row[4] for row in rows])
        lo, hi = np.tan(np.radians(np.array([W.PITCH_RANGE.get(row[0], (0.0, 0.0)) for row in rows]))).T
        e, t, r = _lines(G, z, lo, hi)
        off = r.mean(1)
        like = np.minimum(r, 2.5).mean(1)
        # a spire is steeper than the app builds: which roof it is like is judged at its own slope
        steep = np.flatnonzero((t > 0.999 * hi) & np.array([row[0] != "flat" for row in rows]))
        if len(steep):
            up, true, r9 = _lines(G[steep], z, lo[steep], np.full(len(steep), SPIRE))
            slope = {int(i): (float(a), float(b)) for i, a, b in zip(steep, up, true)}
            spire = np.array([rows[i][0] in ("pitched", "hipped") for i in steep])
            like[steep[spire]] = np.minimum(r9[spire], 2.5).mean(1)
        k = int((like + np.array([row[3] for row in rows])).argmin())
    roof, more, ridge, _p, _g, high = rows[k]
    e, t, off = float(e[k]), float(t[k]), float(off[k])
    pitch = math.degrees(math.atan(t))
    thick = W.sizes(max(e, 0.0)).roof / math.cos(math.atan(t))          # the data is the roof's top, the eaves its underside
    lo, hi = W.EAVES_RANGE
    eaves = min(max(e - thick, lo), hi)
    if isinstance(ridge, float):
        ridge = round((ridge + 180.0) % 360.0 - 180.0, 2)
    got = Fit(roof, round(eaves, 2), round(pitch, 1) if roof != "flat" else 6.0, ridge, dict(more), off,
              round(eaves + thick + t * high, 2), round(e + t * high, 1) if e - thick > hi + 0.05 else 0.0,
              raised=max(0.0, lo - (e - thick)))
    if k in slope and (true := math.degrees(math.atan(slope[k][1]))) > W.PITCH_RANGE[roof][1] + STEEPER:
        got.steep, got.peak = round(true, 0), round(slope[k][0] + slope[k][1] * high, 1)
    return got


# ------------------------------------------------------------------------------------------------------ a plan in parts

def _cuts(ring, axis: int, at: float) -> list:
    """The two outlines on either side of every straight cut through a plan along ``axis`` (0: u = at, 1: v = at)."""
    q = []
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        q.append((float(a[0]), float(a[1]), abs(a[axis] - at) < SAME, False))
        da, db = a[axis] - at, b[axis] - at
        if abs(da) >= SAME and abs(db) >= SAME and da * db < 0:
            p = a + (b - a) * (da / (da - db))
            q.append((float(p[0]), float(p[1]), True, True))
    on = sorted((p[1 - axis], i) for i, p in enumerate(q) if p[2])
    out = []
    xy = np.array([p[:2] for p in q])
    for (a, i), (b, j) in zip(on, on[1:]):
        if b - a < LEAST_SIDE:
            continue
        m = np.empty((2, 2))
        m[:, axis], m[:, 1 - axis] = (at - 0.02, at + 0.02), (a + b) / 2
        if not P.inside(ring, m[:, 0], m[:, 1]).all():
            continue
        i, j = min(i, j), max(i, j)
        two = (list(range(i, j + 1)), list(range(j, len(q))) + list(range(0, i + 1)))
        two = [xy[[k for k in part if not q[k][3] or k in (i, j)]] for part in two]
        if all(len(p) >= 3 and P.area(p) >= LEAST_AREA and min(np.ptp(p, 0)) >= LEAST_SIDE for p in two):
            out.append(two)
    return out


def _places(ring, faces, c, s) -> list:
    """[(axis, where)] a plan may be cut at: in line with its inner corners, and where roof faces end along its directions."""
    out = []
    before, after = np.roll(ring, 1, 0), np.roll(ring, -1, 0)
    d0, d1 = ring - before, after - ring
    inner = ring[d0[:, 0] * d1[:, 1] - d0[:, 1] * d1[:, 0] < -1e-6]
    lo, hi = ring.min(0), ring.max(0)
    for axis in (0, 1):
        own = sorted({round(float(p[axis]), 3) for p in inner})
        found: list = []
        for f in faces:
            for q in f.rings:
                uv = np.column_stack([q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c])
                d = np.roll(uv, -1, 0) - uv
                L = np.hypot(d[:, 0], d[:, 1])
                for k in np.flatnonzero((np.abs(d[:, axis]) < 0.12 * L) & (L > 1.0)):
                    found.append((float(uv[k, axis] + d[k, axis] / 2), float(L[k])))
        found.sort()
        groups: list = []
        for x, L in found:
            if groups and x - groups[-1][0] / groups[-1][1] < 0.35:
                groups[-1][0] += x * L
                groups[-1][1] += L
            else:
                groups.append([x * L, L])
        near = [(L, x / L) for x, L in groups if L > 2.0]
        near = [(L, x) for L, x in near if all(abs(x - o) > 0.6 for o in own) and lo[axis] + 1.2 < x < hi[axis] - 1.2]
        out += [(axis, x) for x in own] + [(axis, x) for _L, x in sorted(near, reverse=True)[:5]]
    return out


@dataclass
class _Part:
    ring: np.ndarray               # along the building's own directions
    pts: np.ndarray
    z: np.ndarray
    fit: Fit
    done: bool = False


def _split(poly, pts, z, faces) -> list:
    """[(outline, Fit, how many points)]: the plan under one roof, or cut in rooms that each have their own."""
    c, s = P.axis_of(poly)
    turn = lambda q: np.column_stack([q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c])  # noqa: E731

    def one(ring, p, h):
        back = P.turn_back(ring, c, s)
        lo, hi = back.min(0), back.max(0)
        return _Part(ring, p, h, fit_one(back, P.turn_back(p, c, s), h, [f for f in faces if (f.lo < hi).all() and (f.hi > lo).all()]))

    parts = [one(turn(poly), turn(pts), z)]
    while len(parts) < PARTS_MOST:
        x = max((q for q in parts if not q.done and q.fit.off > GOOD), key=lambda q: q.fit.off * len(q.z), default=None)
        if x is None:
            break
        x.done, best = True, None
        for axis, at in _places(x.ring, faces, c, s):
            for a, b in _cuts(x.ring, axis, at):
                k = P.inside(a, x.pts[:, 0], x.pts[:, 1])
                if min(k.sum(), (~k).sum()) < 6:
                    continue
                two = one(a, x.pts[k], x.z[k]), one(b, x.pts[~k], x.z[~k])
                off = sum(q.fit.off * len(q.z) for q in two) / len(x.z)
                if best is None or off < best[0]:
                    best = off, two
        if best is not None and best[0] < SPLIT_GAIN * x.fit.off and x.fit.off - best[0] > 0.1:
            i = next(i for i, q in enumerate(parts) if q is x)
            parts[i:i + 1] = best[1]
    rings = [P.turn_back(q.ring, c, s) for q in parts]
    return list(zip(_joined(rings) if len(rings) > 1 else rings, [q.fit for q in parts], [len(q.z) for q in parts]))


def _joined(rings: list) -> list:
    """Each outline with the corners of the others that lie on its sides: rooms that share a wall share its corners."""
    pts = np.unique(np.round(np.vstack(rings), 3), axis=0)
    out = []
    for r in rings:
        r, new = np.round(r, 3), []
        for a, b in zip(r, np.roll(r, -1, 0)):
            d = b - a
            L2 = float(d @ d)
            t = ((pts - a) @ d) / L2
            off = np.abs((pts - a) @ np.array([-d[1], d[0]])) / math.sqrt(L2)
            k = np.flatnonzero((off < 0.004) & (t * math.sqrt(L2) > 0.005) & ((1 - t) * math.sqrt(L2) > 0.005))
            new += [a] + [pts[i] for i in k[np.argsort(t[k])]]
        out.append(np.array(new))
    return out


# -------------------------------------------------------------------------------------------------- all houses of a place

def _samples(ring) -> np.ndarray:
    """Points over a plan, a little inside its sides: about 250, 0.35 m apart at least."""
    c, s, u0, v0, u1, v1 = P.box_of(ring)
    d = max(0.35, math.sqrt(abs(P.area(ring)) / 250.0))
    U, V = np.meshgrid(np.arange(u0 + d / 2, u1, d), np.arange(v0 + d / 2, v1, d))
    p = P.turn_back(np.column_stack([U.ravel(), V.ravel()]), c, s)
    return p[P.inside(ring, p[:, 0], p[:, 1])] if len(p) else p


def heights(pts, faces, whose: bool = False):
    """The data's roof over each point, m above NAP (nan = nothing known there). ``whose``: and which face it is (-1: none)."""
    out, who = np.full(len(pts), np.nan), np.full(len(pts), -1)
    for i, f in enumerate(faces):
        k = np.flatnonzero((pts >= f.lo).all(1) & (pts <= f.hi).all(1))
        if not len(k):
            continue
        q = np.zeros(len(k), bool)
        for r in f.rings:
            q ^= P.inside(r, pts[k, 0], pts[k, 1])
        k = k[q]
        a, b, c = f.plane
        z = a * pts[k, 0] + b * pts[k, 1] + c
        up = ~(out[k] >= z)
        out[k[up]], who[k[up]] = z[up], i
    return (out, who) if whose else out


def _ground(who, faces) -> float | None:
    """The data's ground of the building most of these points lie under; None = it does not say."""
    n: dict = {}
    for i, many in zip(*np.unique(who[who >= 0], return_counts=True)):
        if (g := faces[i].ground) is not None:
            n[g] = n.get(g, 0) + int(many)
    return max(n, key=lambda g: (n[g], -g)) if n else None


def fit(houses: list, roofs: Roofs, zero: float = 0.0, stop=None) -> dict:
    """Every house of ``houses`` (``real_houses.House`` with its ``level``) gets its true roof: its ``rooms`` and ``fits``.
    ``zero`` = m above NAP of the place's zero. Returns {"of": how many, "read": from data, "parts": of them in parts, "none":
    the data has nothing there, "unlike": no roof of the app is like it, "steep": steeper than the app builds}."""
    n = {"of": 0, "read": 0, "parts": 0, "none": 0, "unlike": 0, "steep": 0}
    for h in houses:
        if stop is not None and stop():
            break
        if h.thing.kind == "tank":
            continue
        n["of"] += 1
        got = _house(h, roofs, zero)
        if isinstance(got, str):
            n[got] += 1
            continue
        h.guess = h.level                                  # (only a roof that is taken moves the house)
        h.level, h.rooms, h.fits, steep = got
        n["read"] += 1
        n["parts"] += h.yard is None and len(h.fits) > 1
        n["steep"] += steep
    return n


def _house(h, roofs: Roofs, zero: float):
    faces = roofs.over(h.ring)
    if not faces:
        return "none"
    rooms, fits, off, count = [], [], 0.0, 0
    seen = []
    for ring, open_ in h.rooms:
        ring = np.asarray(ring, float)
        if open_:
            seen.append((ring, None, None, None))
            continue
        pts = _samples(ring)
        z, who = heights(pts, faces, True)
        if len(pts) < 6 or np.isfinite(z).mean() < COVERED:
            return "none"
        seen.append((ring, pts, z, who))
    all_ = [who for _r, _p, _z, who in seen if who is not None]
    if not all_:
        return "none"
    level, g = h.level, _ground(np.concatenate(all_), faces)
    if g is not None and abs(g - zero - h.under) < UNDER_OFF:      # the ground here is the data's: the house stands on it,
        level = round(max(g - zero + 0.05, h.least), 2)            # also where the street beside it is a dyke
    floor = level + zero
    if g is not None and abs(g - floor) > FLOOR_OFF:
        floor = g
    for ring, pts, z, _who in seen:
        if pts is None:
            rooms.append((ring, True))
            fits.append(None)
            continue
        k = np.isfinite(z)
        pts, z = pts[k], z[k] - floor
        if np.median(z) < LOWEST:
            return "unlike"
        if h.yard is None:
            got = _split(ring, pts, z, faces)
        else:
            got = [(ring, fit_one(ring, pts, z, faces), len(z))]
        for r, f, many in got:
            rooms.append((r, False))
            fits.append(f)
            off += (f.off + f.raised) * many
            count += many
    high = max(f.top for f in fits if f is not None)
    if off / max(count, 1) > max(OFF_MOST, high / 8.0) or max(f.true for f in fits if f is not None) > HIGHEST:
        return "unlike"
    return level, rooms, fits, any(f is not None and f.steep for f in fits)


def told(h) -> list:
    """Where a house's height and roof came from, as ``real_houses.height_of`` says it."""
    fits = [f for f in h.fits if f is not None]
    big = max(fits, key=lambda f: f.top)
    words = list(dict.fromkeys(W.ROOF_WORDS[f.roof].lower() for f in sorted(fits, key=lambda f: -f.top)))
    why = "the building's own roof, measured from the air (3DBAG)"
    cut = f"; {big.true:.0f} m there, {big.top:.0f} m is the most the tool builds" if big.true else ""
    if (s := max(fits, key=lambda f: f.steep)).steep:
        cut += (f"; there it is {s.steep:.0f}° steep and {s.peak:.1f} m high, the tool builds "
                f"{W.PITCH_RANGE[s.roof][1]:.0f}° at most")
    return [("height", f"{big.top:.1f} m", "roofs", why + cut),
            ("roof", (", ".join(words)).capitalize(), "roofs", why + (f", in {len(fits)} parts" if len(fits) > 1 else ""))]


def words(n: dict) -> list:
    """The count in words, for the place's notes."""
    from .words import plural
    if not n or not n["of"]:
        return []
    out = [f"{n['read']:,} of {n['of']:,} {'roof' if n['of'] == 1 else 'roofs'} from data"]
    left = []
    if n["none"]:
        left.append(f"{n['none']:,} not in the data")
    if n["unlike"]:
        left.append(f"{n['unlike']:,} of a shape the Workshop tab has no roof for")
    if left:
        out[0] += "; the others are a guess: " + ", ".join(left)
    if n["steep"]:
        out.append(f"{plural(n['steep'], 'roof')} steeper than the Workshop tab builds: drawn at its steepest")
    return out


