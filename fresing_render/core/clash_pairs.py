"""Clash check (task 0065), the pair tests and the time loop, without Blender's data (task 0474: moved here from
``blender/clash.py`` unchanged, so that helper processes can run them – ``core/clash_pool.py``).

``Mesh`` / ``narrow`` / ``separation``: how deep two meshes are in each other, with Blender's BVH trees
(``mathutils.bvhtree``, imported when a tree is first made: inside Blender, or in a Python that has the ``bpy`` module).
``Pairs``: the check's loop over the moments for a set of parts – the broad phase, the moments between frames, the
pairs checked once per turn, the rows. ``blender/clash.Check`` is a ``Pairs`` that reads the parts and their motion
from the project; a helper builds one from plain arrays (``Pairs.from_plan``).

Every pair of parts is worked out on its own: its memo, its last place, its costs, its windows are kept per pair, and
nothing one pair finds changes another's. So the pairs can be shared out over processes (each runs the whole loop for
its own pairs) and the rows are the same however they are shared out (``tests/test_clash_pool.py``).
"""

from __future__ import annotations

import math

import numpy as np

from . import clash as core


def _bvh():
    """Blender's ``BVHTree`` (inside Blender; in a plain Python with the ``bpy`` module, after importing it)."""
    try:
        from mathutils.bvhtree import BVHTree
    except ImportError:
        import bpy  # noqa: F401  (the bpy module brings mathutils)
        from mathutils.bvhtree import BVHTree
    return BVHTree

class Mesh:
    """A mesh in its own space with its BVH tree (made when first needed). The tree holds the mesh moved to its own
    centre: Blender's trees work in 32-bit numbers, and parts drawn far from their origin (a few metres) lost the
    tenths of a micrometre a ray needs to step past a face."""

    def __init__(self, verts: np.ndarray, tris: np.ndarray, oriented: bool = False):
        self.v = np.ascontiguousarray(verts, dtype=np.float64)
        self.t = np.ascontiguousarray(tris, dtype=np.int64)
        self.lo = self.v.min(axis=0) if len(self.v) else np.zeros(3)
        self.hi = self.v.max(axis=0) if len(self.v) else np.zeros(3)
        self.c = (self.lo + self.hi) / 2.0
        self.vc = self.v - self.c
        vol = core.signed_volume(self.v - self.c, self.t)
        box = float(np.prod(np.maximum(self.hi - self.lo, 1e-6)))
        self.sign = 1.0
        self.closed = abs(vol) > 1e-4 * box        # a sheet (no volume): no inside, only its surface counts
        self._tree = None
        self._ptree = None
        self._leaves = None
        self._tbox = None
        self._pieces = None
        if self.closed and not oriented:
            self._orient()

    @property
    def tbox(self) -> tuple:
        """Every triangle's box in the mesh's own space (lo, hi), (N, 3) each."""
        if self._tbox is None:
            tri = self.v[self.t]
            self._tbox = (tri.min(axis=1), tri.max(axis=1))
        return self._tbox

    @property
    def pieces(self) -> np.ndarray:
        """Which connected piece of the surface each corner belongs to (corners joined by faces share a number)."""
        if self._pieces is None:
            self._pieces = core.connected(len(self.v), self.t)
        return self._pieces

    @property
    def boxes(self) -> tuple:
        """The mesh's box tree (``core.box_tree`` over its triangles cut into small pieces), in its own space: a lower
        bound of the distance to another mesh without testing a point (task 0092)."""
        if self._leaves is None:
            if len(self.t):
                self._leaves = core.box_tree(*core.piece_boxes(self.v, self.t))
            else:
                self._leaves = (self.lo[None], self.hi[None], np.full((1, 2), -1, dtype=np.int64))
        return self._leaves

    @property
    def tree(self):
        """The BVH tree of the mesh moved by ``-self.c`` (for finding faces that cut through each other)."""
        if self._tree is None:
            BVHTree = _bvh()
            self._tree = BVHTree.FromPolygons(self.vc.tolist(), self.t.tolist(), all_triangles=True)
        return self._tree

    @property
    def ptree(self):
        """The tree for nearest points and rays: the same surface with long faces cut into short ones."""
        if self._ptree is None:
            BVHTree = _bvh()
            v, t = core.split_long(self.vc, self.t)
            self._ptree = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)
        return self._ptree

    def probe(self, pts: np.ndarray, near: float) -> tuple:
        """(deepest inside, smallest gap outside up to ``near``) of points in this mesh's space."""
        d, gap = self.depths(pts, near)
        return (float(d.max()) if len(d) else 0.0), gap

    looked = 0                            # points looked up so far, all meshes (what a test costs, task 0110)

    def depths(self, pts: np.ndarray, near: float = 0.0) -> tuple:
        """(how deep each point is inside (0: outside or on the surface), smallest gap outside up to ``near``)."""
        Mesh.looked += len(pts)
        out = np.zeros(len(pts))
        if not len(pts) or not len(self.t):
            return out, math.inf
        gap = math.inf
        find = self.ptree.find_nearest
        for k, p in enumerate((pts - self.c).tolist()):
            loc, nor, _i, dist = find(p)
            if loc is None:
                continue
            if self._inside(p, loc, nor, dist):
                out[k] = dist
            elif dist < gap:
                gap = dist
        if near <= 0.0:
            gap = math.inf
        return out, gap

    def _inside(self, p, loc, nor, dist) -> bool:
        if not self.closed or dist <= ON_SURFACE:
            return False
        s = self.sign * ((p[0] - loc[0]) * nor[0] + (p[1] - loc[1]) * nor[1] + (p[2] - loc[2]) * nor[2])
        if s < -FACING * dist:
            # straight below a face – unless another face nearly as near has the point clearly above it: a wall
            # thinner than its facets' sag (a 1.5 mm pendant bar 89 m long, meshed coarse, task 0378) has its outer
            # facets cutting through its bore, and a rod deep in the bore found an outer facet nearest
            if self._contradicted(p, dist):
                # always all ten rays here: in such a wall a ray running along the bar can slip between the crossing
                # shells (CC-750's 22 m jib pendant: the two rays most along it counted 3)
                return self._inside_by_rays(p, dist=max(dist, 2.0 * RAY_CONFIRM))
            return True
        if s < 0.5 * dist:
            # beside an edge or a corner: the face says little. Beside a sharp outer edge (the cut end of a U-shaped
            # claw, task 0067) a point outside lies well "below" the face whose edge is nearest: "below" by half its
            # distance called points 15 mm outside an arm 15 … 60 mm inside it
            return self._inside_by_rays(p, dist=dist)
        return False

    def _contradicted(self, p, dist: float) -> bool:
        """Whether a face within ``CONTRA_REACH`` of the nearest one has point p (centred space) clearly above it."""
        r = dist * (1.0 + CONTRA_SHARE) + CONTRA_MIN
        sg = self.sign
        for loc, nor, _i, d in self.ptree.find_nearest_range(p, r):
            if loc is None or d <= ON_SURFACE:
                continue
            s = sg * ((p[0] - loc[0]) * nor[0] + (p[1] - loc[1]) * nor[1] + (p[2] - loc[2]) * nor[2])
            if s > 0.5 * d:
                return True
        return False

    def _orient(self) -> None:
        """Make every face point outwards. CAD meshes do (a sample of faces says so); a mesh built of several pieces
        can have some turned inwards (found: the app-made tool copies, task 0065), and the inside test reads the
        side a point is on from the face nearest to it."""
        tri = self.vc[self.t]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1)
        good = np.flatnonzero(ln > 1e-14)
        if not len(good):
            return
        mid = tri.mean(axis=1)
        step = 2e-5

        def inward(idx):
            out = np.zeros(len(idx), dtype=bool)
            for k, i in enumerate(idx):
                p = mid[i] + n[i] / ln[i] * step
                out[k] = self._inside_by_rays(p.tolist(), self.tree)
            return out

        sample = good[np.linspace(0, len(good) - 1, min(len(good), 48)).astype(int)]
        flags = inward(sample)
        if not flags.any():
            return                                       # every face outwards (CAD parts)
        if flags.all():
            self.t = self.t[:, ::-1].copy()              # all turned inwards
        elif len(good) <= 50000:
            flip = np.zeros(len(self.t), dtype=bool)
            flip[good] = inward(good)
            self._whole_pieces(flip)
            self.t[flip] = self.t[flip][:, ::-1]
        else:
            self.sign = 1.0 if flags.mean() < 0.5 else -1.0
            return
        self._tree = self._ptree = None

    def _whole_pieces(self, flip: np.ndarray) -> None:
        """A closed piece is turned as a whole or not at all (task 0626b): where pieces run into each other – a trolley's
        beams, each a solid of its own – the outside of a face lies inside the next piece, and by rays alone just that
        face was turned: a hook block 45 mm beside a beam read as inside it. A closed piece whose faces point outwards
        (its volume is positive) is right as it is."""
        _k, weld = np.unique(np.round(self.vc / 1e-6).astype(np.int64), axis=0, return_inverse=True)
        t = weld.reshape(-1)[self.t]
        e = np.sort(np.concatenate((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]])), axis=1)
        lab = np.arange(len(_k))
        while True:                                          # the smallest number spreads over each piece
            low = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
            new = lab.copy()
            np.minimum.at(new, e[:, 0], low)
            np.minimum.at(new, e[:, 1], low)
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        piece = np.unique(lab[t[:, 0]], return_inverse=True)[1].reshape(-1)
        n = int(piece.max()) + 1
        _u, at, count = np.unique(e, axis=0, return_inverse=True, return_counts=True)
        loose = np.bincount(np.tile(piece, 3), weights=(count[at.reshape(-1)] % 2), minlength=n) > 0
        v = self.vc[self.t]
        vol = np.bincount(piece, weights=np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6.0, minlength=n)
        share = np.bincount(piece, weights=flip, minlength=n) / np.bincount(piece, minlength=n)
        whole = ~loose[piece]
        flip[whole] = ((vol < 0.0) & (share > 0.5))[piece[whole]]

    def depth_at(self, p) -> float:
        """How deep one point (this mesh's space) is inside (0 outside)."""
        d, _g = self.depths(np.asarray(p, dtype=np.float64)[None])
        return float(d[0])

    def _inside_by_rays(self, p, tree=None, dist: float = 0.0) -> bool:
        """Inside when rays from the point cross the surface an odd number of times (two of three rays agree). A
        point found inside further than ``RAY_CONFIRM`` from the surface is asked again with seven more rays (eight of
        the ten must agree): a big CAD mesh can have tiny gaps between its faces a ray slips through, and a gearbox's
        corner 0.58 m from a thin rim fence read as inside it (task 0092)."""
        ray = (tree or self.ptree).ray_cast

        def odd(d) -> int:
            n, start = 0, p
            for _k in range(256):
                loc, _nor, _i, _dist = ray(start, d)
                if loc is None:
                    break
                n += 1
                start = (loc[0] + d[0] * RAY_STEP, loc[1] + d[1] * RAY_STEP, loc[2] + d[2] * RAY_STEP)
            return n % 2
        votes = sum(odd(d) for d in RAYS)
        if votes < 2:
            return False
        if dist <= RAY_CONFIRM:
            return True
        return votes + sum(odd(d) for d in RAYS_MORE) >= 8


RAYS = ((0.5772, 0.5774, 0.5776), (-0.3117, 0.8436, -0.4372), (0.8018, -0.2673, 0.5345))
RAYS_MORE = tuple(tuple(float(x) for x in v / np.linalg.norm(v)) for v in np.array(
    [(-0.62, -0.51, 0.59), (0.13, -0.97, -0.21), (-0.88, 0.17, 0.44), (0.36, 0.48, -0.8), (-0.29, -0.33, -0.9),
     (0.71, -0.69, -0.13), (-0.05, 0.71, 0.7)]))
RAY_CONFIRM = 5.0 * core.MM              # a point this deep inside by rays is confirmed with more rays
RAY_STEP = 2e-6                          # m past a face before looking for the next one
FACING = 0.999                           # a point straight below a face: -side > this × its distance (else rays)
ON_SURFACE = 1e-5                        # m: a point closer than this to a surface touches it (not inside)
CONTRA_SHARE = 0.25                      # a face this share further than the nearest one (+ CONTRA_MIN) that has the
CONTRA_MIN = 1.0 * core.MM               # point clearly above it makes rays decide (task 0378: thin walls, coarse facets)
SEP_NEED = 0.25                          # m: a distance bound this big is enough (task 0092; the pair is skipped
                                         # until the two have moved that much against each other)
BAND_MARGIN = 1.0 * core.MM              # a part this far from the room a turning part's features sweep is clear of it
SEP_AFTER = 20_000                       # points of two small parts looked up (+ SEP_CALL per test) before a gap is
                                         # looked for (task 0110; a search costs 5-30 ms, a point ~2 µs)
SEP_CALL = 100                           # what a test costs besides its points, counted as points (~0.2 ms)
SEP_PAID = 8                             # tests a search must spare, or the pair waits 4 x longer for the next
SEP_TRIS = 20_000                        # two parts with more faces than this together: a gap is looked for first
CARRIERS_BIG = 4                         # carriers tried for a turning body: the biggest bodies it meets (task 0092)
CARRIERS_NEAR = 12                       # … and the smallest ones
POLISH = 2                               # the deepest few sampled points are moved to the deepest spot nearby
MODEL_PAIRS = 4000                       # pairs inside one body measured at most (task 0378), the deepest boxes first
MODEL_FINE = 40                          # of those in each other, the deepest measured closely (task 0425)
QUICK = 96                               # corners tried first when one deep point is enough


def _box_of(m: Mesh, rel: np.ndarray) -> tuple:
    c = core.transform(rel, core.corners(m.lo[None], m.hi[None])[0])
    return c.min(axis=0), c.max(axis=0)


def separation(a: Mesh, b: Mesh, rel: np.ndarray, need: float = math.inf) -> float:
    """A lower bound (m) of the distance between the surfaces of a and b (``rel`` takes b's space to a's): the
    smallest gap between a leaf box of one's box tree and one of the other's. 0 when any two meet (then they may
    touch or be in each other). Cheap: no point is tested. ``need``: a bound this big is enough (it stops sooner).
    Task 0092."""
    blo, bhi = _box_of(b, rel)
    gap = np.maximum(0.0, np.maximum(a.lo - bhi, blo - a.hi))
    if np.any(gap > 0):
        return float(np.linalg.norm(gap))
    sep = core.tree_separation(a.boxes, b.boxes, rel, need)
    if sep > 0.0:
        # surfaces apart, but one may lie wholly inside the other (a pin inside a solid block): one point tells
        alo, ahi = _box_of(a, np.linalg.inv(rel))
        if np.all(blo >= a.lo) and np.all(bhi <= a.hi) and a.depth_at(core.transform(rel, b.v[:1])[0]) > 0.0:
            return 0.0
        if np.all(alo >= b.lo) and np.all(ahi <= b.hi) and \
                b.depth_at(core.transform(np.linalg.inv(rel), a.v[:1])[0]) > 0.0:
            return 0.0
    return sep


def _near_box(m: Mesh, other: Mesh, to_m: np.ndarray, margin: float) -> tuple:
    """``other``'s box (grown by ``margin``) as a box in m's own space (``to_m`` takes other's space to m's): a box
    round every point of m that can lie in other's box."""
    lo, hi = _box_of(other, to_m)
    return lo - margin, hi + margin


def _inside_box(pts: np.ndarray, lo, hi, margin: float) -> np.ndarray:
    return np.all((pts >= lo - margin) & (pts <= hi + margin), axis=1)


BOX_GAP = 1e-4                       # m: parts whose boxes are this far apart need no test (task 0848)
TRI_SPACING = 3.0 * core.MM
MAX_TRI_POINTS = 400


def narrow(a: Mesh, b: Mesh, rel: np.ndarray, zones_a=(), zones_b=(), near: float = 0.0, fine: bool = False,
           enough: float = math.inf) -> tuple:
    """How deep meshes ``a`` and ``b`` are in each other, and the gap between them when they do not touch (up to
    ``near``; inf when further or not asked). ``rel`` takes b's space to a's. ``zones_a``/``zones_b``: zones of a tool
    in its own space (``core.zone``) whose points do not count (its cutting part going through a workpiece).

    Both ways round (b's surface in a, a's surface in b): the mesh's corners near the other one and points spread
    over its triangles that cut through the other's surface are tested; the deepest few then slide over their own
    surface to the deepest spot nearby (``_polish``). The result is never deeper than the truth (the deepest point
    found); ``fine`` looks much closer (for the overlap two parts start with, worked out once per pair: a start
    overlap found too small would make every later moment look deeper than it is). ``enough``: stop as soon as the
    corners alone show the parts deeper than this (a clash is sure; the deepest moment is measured again later)."""
    spacing, most, starts, split, apart = ((TRI_SPACING / 3.0, MAX_TRI_POINTS * 20, POLISH * 4, 48, 5e-3) if fine
                                           else (TRI_SPACING, MAX_TRI_POINTS, POLISH, 8, 2e-3))
    margin = max(near, 1e-6)
    blo, bhi = _box_of(b, rel)
    if not core.boxes_overlap(a.lo, a.hi, blo, bhi, margin):
        return 0.0, math.inf
    inv = np.linalg.inv(rel)
    deep, gap = 0.0, math.inf

    def keep(pts_a_space, pts_b_space):
        ok = np.ones(len(pts_a_space), dtype=bool)
        if zones_a:
            ok &= ~core.in_zone(pts_a_space, zones_a)
        if zones_b:
            ok &= ~core.in_zone(pts_b_space, zones_b)
        return ok

    # only the corners and triangles of each mesh near the other one are moved into the other's space (task 0092: a
    # cable of 86,000 faces, moved whole for every part near it, cost up to a second per test); the same ones count
    grow = 2.0 * margin
    nb = _near_box(b, a, inv, grow)                          # round a's box, in b's space
    na = _near_box(a, b, rel, grow)                          # round b's box, in a's space
    ib = np.flatnonzero(_inside_box(b.v, *nb, 0.0))
    ia = np.flatnonzero(_inside_box(a.v, *na, 0.0))
    vb = core.transform(rel, b.v[ib])                        # b's corners near a, in a's space
    va = core.transform(inv, a.v[ia])                        # a's corners near b, in b's space
    if math.isfinite(enough):
        # a few corners first: two parts deep in each other show it at once
        for me, other, corners_o, to_me in ((b, a, vb, inv), (a, b, va, rel)):
            sel = np.flatnonzero(_inside_box(corners_o, other.lo, other.hi, margin))
            if len(sel) > QUICK:
                sel = sel[np.linspace(0, len(sel) - 1, QUICK).astype(int)]
                pts = corners_o[sel]
                in_me = core.transform(to_me, pts)
                ok = keep(pts, in_me) if other is a else keep(in_me, pts)
                d, _g = other.depths(pts[ok], 0.0)
                if len(d) and d.max() > enough:
                    return float(d.max()), 0.0
    # triangles that cut through the other's surface
    ta = tb = np.zeros((0, 3, 3))
    if len(a.t) and len(b.t):
        tlo, thi = b.tbox
        near_t = np.flatnonzero(np.all(thi >= nb[0], axis=1) & np.all(tlo <= nb[1], axis=1))
        tri = core.transform(rel, b.v[b.t[near_t]].reshape(-1, 3)).reshape(-1, 3, 3)   # b's triangles, a's space
        tsel = np.all(tri.max(axis=1) >= a.lo - margin, axis=1) & np.all(tri.min(axis=1) <= a.hi + margin, axis=1)
        if np.any(tsel):
            BVHTree = _bvh()
            idx = near_t[np.flatnonzero(tsel)]
            used, local = np.unique(b.t[idx], return_inverse=True)
            vb_used = np.empty((len(b.v), 3))
            vb_used[used] = core.transform(rel, b.v[used])  # b's corners of those triangles, a's space
            tree_b = BVHTree.FromPolygons((vb_used[used] - a.c).tolist(), local.reshape(-1, 3).tolist(),
                                          all_triangles=True)
            pairs = a.tree.overlap(tree_b)
            if pairs:
                pa = np.array(pairs, dtype=np.int64)
                pa = pa[~_flat_contact(a.v[a.t[pa[:, 0]]], vb_used[b.t[idx[pa[:, 1]]]])]
            if pairs and len(pa):
                ta = core.transform(inv, a.v[a.t[np.unique(pa[:, 0])]].reshape(-1, 3)).reshape(-1, 3, 3)
                tb = vb_used[b.t[idx[np.unique(pa[:, 1])]]]                # b's triangles, a's space
    if near <= 0.0 and not len(ta) and not zones_a and not zones_b:
        # no faces cross (task 0092): every connected piece of either surface lies wholly inside the other part or
        # wholly outside it, so one corner of each piece near the other part tells; all outside: not in each other
        if not _piece_inside(b, a, ib, vb) and not _piece_inside(a, b, ia, va):
            return 0.0, math.inf
    sides = ((b, a, vb, tb, inv, rel), (a, b, va, ta, rel, inv))
    found = {}
    for me, other, corners_o, _tris, to_me, _from in sides:
        # ``me``'s corners in ``other``'s space
        sel = _inside_box(corners_o, other.lo, other.hi, margin)
        pts = corners_o[sel]
        if not len(pts):
            continue
        in_me = core.transform(to_me, pts)
        ok = keep(pts, in_me) if other is a else keep(in_me, pts)
        pts = pts[ok]
        d, g = other.depths(pts, near)
        gap = min(gap, g)
        found[id(me)] = (pts, d)
        if len(d):
            deep = max(deep, float(d.max()))
    if deep > enough:
        return deep, 0.0
    for me, other, _corners, tris_o, to_me, from_me in sides:
        pts, d = found.get(id(me), (np.zeros((0, 3)), np.zeros(0)))
        if len(tris_o):
            # points spread over ``me``'s triangles that cut through ``other``'s surface
            tp, _w = core.triangle_points(tris_o, spacing, split)
            tp = core.thin_out(tp, most)
            in_me = core.transform(to_me, tp)
            ok = keep(tp, in_me) if other is a else keep(in_me, tp)
            tp = tp[ok]
            dt, _g = other.depths(tp, 0.0)
            pts, d = np.concatenate([pts, tp]), np.concatenate([d, dt])
        if not len(d) or d.max() <= 0.0:
            continue
        deep = max(deep, float(d.max()))

        def allowed(q, other=other, to_me=to_me):
            q = q[None]
            qm = core.transform(to_me, q)
            return bool(keep(q, qm)[0] if other is a else keep(qm, q)[0])

        surface = _surface_of(me, to_me, from_me)
        done: list = []
        for k in np.argsort(d)[::-1]:
            if d[k] <= 0.0 or len(done) >= starts:
                break
            if any(float(np.linalg.norm(pts[k] - q)) < apart for q in done):
                continue                                     # starts spread out: one per spot
            done.append(pts[k])
            deep = max(deep, _polish(other, pts[k], float(d[k]), surface, allowed))
    if deep > 0.0:
        gap = 0.0
    return deep, gap


def _piece_inside(me: Mesh, other: Mesh, idx: np.ndarray, pts: np.ndarray) -> bool:
    """Whether any connected piece of ``me``'s surface with corners ``idx`` (``pts``: those corners in ``other``'s
    space) lies inside ``other``: one corner of each piece inside ``other``'s box is tested."""
    if not len(idx) or not other.closed:
        return False
    sel = _inside_box(pts, other.lo, other.hi, 0.0)
    if not np.any(sel):
        return False
    lab = me.pieces[idx[sel]]
    _u, first = np.unique(lab, return_index=True)
    d, _g = other.depths(pts[sel][first])
    return bool(np.any(d > 0.0))


def _flat_contact(ta: np.ndarray, tb: np.ndarray, tol: float = ON_SURFACE) -> np.ndarray:
    """Which pairs of triangles (both (K, 3, 3), same space) lie in one plane: faces resting on each other touch
    there, they cannot be inside each other (and checking them costs a lot: whole faces of two plates)."""
    na = np.cross(ta[:, 1] - ta[:, 0], ta[:, 2] - ta[:, 0])
    nb = np.cross(tb[:, 1] - tb[:, 0], tb[:, 2] - tb[:, 0])
    la, lb = np.linalg.norm(na, axis=1), np.linalg.norm(nb, axis=1)
    ok = (la > 1e-18) & (lb > 1e-18)
    na = na / np.where(la > 0, la, 1.0)[:, None]
    nb = nb / np.where(lb > 0, lb, 1.0)[:, None]
    parallel = np.linalg.norm(np.cross(na, nb), axis=1) < 1e-4
    dist = np.abs(np.einsum("ij,ikj->ik", na, tb - ta[:, :1, :])).max(axis=1)
    return ok & parallel & (dist < tol)


def _polish(mesh: Mesh, p: np.ndarray, d: float, surface, allowed=None, steps: int = 16) -> float:
    """Slide a point of one part's surface that is ``d`` deep inside ``mesh`` (both in mesh's space) over that surface
    to where it is deepest: a sampled point lands near the deepest spot, not on it (long faces get few samples).
    ``surface(q) -> (point, normal)``: the nearest point of the sliding part's own surface. Returns the depth found."""
    step = max(TRI_SPACING, d)
    best, best_d = p, d
    _q, n = surface(best)
    for _k in range(steps):
        loc, _nor, _i, _dist = mesh.ptree.find_nearest((best - mesh.c).tolist())
        if loc is None:
            break
        away = (best - mesh.c) - np.array(loc)            # from the nearest surface into the mesh
        away -= (away @ n) * n                             # along the sliding part's surface
        la = float(np.linalg.norm(away))
        if la < 1e-12:
            break
        trial, tn = surface(best + away / la * step)
        dt = mesh.depth_at(trial) if allowed is None or allowed(trial) else 0.0
        if dt > best_d + 1e-9:
            best, best_d, n = trial, dt, tn
        else:
            step *= 0.5
            if step < 1e-4:
                break
    return best_d


def _surface_of(m: Mesh, to_m: np.ndarray, from_m: np.ndarray):
    """``surface(q)`` for ``_polish``: q in another space; ``to_m`` takes it into m's space, ``from_m`` back."""
    rot = from_m[:3, :3]

    def surface(q):
        qm = to_m[:3, :3] @ q + to_m[:3, 3]
        loc, nor, _i, _dist = m.ptree.find_nearest((qm - m.c).tolist())
        if loc is None:
            return q, np.array([0.0, 0.0, 1.0])
        pt = np.array(loc) + m.c
        nv = rot @ np.array(nor)
        return rot @ pt + from_m[:3, 3], nv / max(float(np.linalg.norm(nv)), 1e-12)
    return surface



def _arc(m0: np.ndarray, m1: np.ndarray) -> np.ndarray:
    """How much longer than straight (≥ 1) a point's path is when it moves as a screw from places ``m0`` to ``m1``
    ((K, 4, 4) each): (θ/2) / sin(θ/2) for the turn θ between them."""
    h = core.turn_angles(m1 @ np.linalg.inv(m0)) / 2.0
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(h > 1e-6, h / np.sin(np.maximum(h, 1e-6)), 1.0)


class MeshStore(dict):
    """The check's meshes by name, each made (with its orientation and trees) only when a test first needs it (task
    0327). Until then a mesh is kept as Blender's own numbers (float32 corners, int32 triangles) – a third of a
    ``Mesh``'s arrays and none of its trees: on a big model most standing parts never meet a moving one (the stress
    model of 11,228 parts tested the meshes of a few hundred). ``Mesh`` turns them into the same float64 / int64
    arrays, so every answer is the same as with all meshes made at once. ``first`` keeps every mesh's numbers as read
    (task 0474: what a helper is sent – made again there, the same mesh)."""

    def __init__(self, parent: "MeshStore | None" = None):
        super().__init__()
        self.raw: dict = {}
        self.first: dict = {}
        self.lo: dict = {}
        self.hi: dict = {}
        self.parent = parent             # a helper's meshes every job has (made once there, kept between jobs)

    def add_arrays(self, name: str, v: np.ndarray, t: np.ndarray) -> None:
        if name in self.raw or name in self:
            return
        self.raw[name] = self.first[name] = (v, t)
        self.lo[name] = v.min(axis=0).astype(np.float64) if len(v) else np.zeros(3)
        self.hi[name] = v.max(axis=0).astype(np.float64) if len(v) else np.zeros(3)

    def __missing__(self, name: str) -> Mesh:
        if name not in self.raw and self.parent is not None:
            return self.parent[name]
        v, t = self.raw.pop(name)
        m = self[name] = Mesh(v, t)
        return m

    def drop(self, name: str) -> None:
        """Let a made mesh and its trees go, keeping its numbers (task 0378: the overlaps in the model itself test many
        standing parts once each). Its faces as they were turned: making it again turns none."""
        m = self.pop(name, None)
        if m is not None:
            self.raw[name] = (m.v.astype(np.float32), m.t.astype(np.int32))



def owner(p: int, q: int, n: int) -> int:
    """Which of ``n`` shards works out the pair of parts p, q (their numbers in the whole check): a fixed mix of the
    two numbers, so the pairs of a big part are spread over every shard and the shards get about the same work."""
    h = (p * 0x9E3779B1 + q * 0x85EBCA77) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x2C1B3C6D) & 0xFFFFFFFF
    h ^= h >> 12
    return h % n


class Pairs:
    """The check's loop over the moments for a set of parts (``loop``) and its rows (``pair_rows``). What it reads
    (``blender/clash.Check`` sets it from the project, ``from_plan`` from plain arrays):

    times (T,), mats (``core.Motion`` (T, P)), vis (T, P), lo / hi (P, 3) mesh boxes, mesh_key, meshes (``MeshStore``),
    names, labels, groups / orig (P,), members (per body: its parts here), g_lo0 / g_hi0 (each body's box at the start,
    from all its parts), dmat (T, G, 4, 4), dmover, carrier, skip (pairs never compared), windows (pairs checked once a
    stretch), jumps, tools / wps (names), cutting / mill_name (milling: the master only), depth, near, own (None: every
    pair; else a function (p, q) -> whether this shard works the pair out)."""

    own = None
    cutting = False
    mill_name = ""
    LOOP = ("_meshes_at", "_narrow", "_zones", "_pair", "_start", "_candidates", "_moment", "_check_pairs", "_hit",
            "_seen", "_moved", "_look_for_gap", "_gap_worth", "_was_in", "_big", "_separation", "_between", "_dnode",
            "_link", "_place_between", "_path_between", "_local_axis", "_band", "_maybe_window", "_open",
            "_period_done", "_near_points", "_round_tol", "_order", "_pair_spins", "_body_spins", "_in_window",
            "_nearest", "_deepest", "loop", "pair_rows", "_loop_state", "_still_pairs", "_swept_box")    # what a helper runs as written here

    # -- the loop --------------------------------------------------------------------------------------------------
    def _loop_state(self) -> None:
        """What the loop keeps per pair (and per body, per mesh) as it goes."""
        self.memo, self.base, self.hits, self.near_hits, self.last, self.rels = {}, {}, {}, {}, {}, {}
        self.wp_cache, self.tile_memo, self.wp_at, self.wp_calls = {}, {}, (None, None), 0
        self.narrow_calls = self.pruned = self.apart = self.far = self.pair_windows = 0
        self.pair_tests, self.pair_spins, self.pair_tried, self.pair_open = {}, {}, set(), {}
        self.pair_period, self.pair_hit_k, self.order_memo, self.period_windows = {}, {}, {}, 0
        self.spent, self.body_spins, self.sep_need, self.sep_after, self.saved = {}, {}, {}, {}, {}
        self.between_keys = set()              # (k, n, s): the moments between frames worked out (``stats``)
        if not hasattr(self, "band_memo"):
            self.band_memo = {}
        self.k_now, self.k_between = 0, False

    def loop(self):
        """Every moment of the animation and the moments between them (task 0065; yields the moment k when it is
        done). Group boxes from each body's start box and its motion; the pairs of bodies whose boxes meet; their
        parts' pairs (``_moment``); between two moments the pairs that move far against each other (``_between``)."""
        T = len(self.times)
        w_lo, w_hi = self.g_lo0, self.g_hi0
        margin = max(self.near, 1e-6)
        dmat = self.dmat
        for k in range(T):
            t = self.times[k]
            # group boxes now (from the start box moved by the group's motion)
            glo, ghi = core.world_boxes(dmat[k], w_lo, w_hi)
            gp = [(int(a), int(b)) for a, b in core.box_pairs(glo, ghi, glo, ghi, margin) if a < b]
            self.k_now, self.k_between = k, False
            if gp:
                self._moment(t, self.mats[k], self.vis[k], gp)
            # between this moment and the next: extra moments for the part pairs that move far against each other
            if k + 1 < T:
                glo1, ghi1 = core.world_boxes(dmat[k + 1], w_lo, w_hi)
                slo, shi = np.minimum(glo, glo1), np.maximum(ghi, ghi1)
                swept = [(int(a), int(b)) for a, b in core.box_pairs(slo, shi, slo, shi, margin) if a < b]
                if swept:
                    self.k_between = True
                    lo0, hi0 = core.world_boxes(self.mats[k], self.lo, self.hi)
                    lo1, hi1 = core.world_boxes(self.mats[k + 1], self.lo, self.hi)
                    pairs = self._candidates(np.minimum(lo0, lo1), np.maximum(hi0, hi1), self.vis[k], swept)
                    jump = self.jumps.get(self.times[k + 1])
                    if jump is not None:                # a step puts these parts elsewhere at once: a cut, no sweep
                        pairs = [(p, q) for p, q in pairs if not (jump[p] or jump[q])]
                    self._between(k, pairs, dmat, self.groups)
            yield k

    def pair_rows(self) -> list:
        """The rows of the pairs worked out (clashes measured again at their deepest moments, ``_deepest``)."""
        rows = []
        for kind, found in (("CLASH", self.hits), ("NEAR", self.near_hits)):
            for (p, q), hs in found.items():
                if kind == "NEAR" and (p, q) in self.hits:
                    continue
                for r in core.merge(hs, kind, self.labels[p], self.labels[q]):
                    r.names = (self.names[p], self.names[q])
                    if kind == "CLASH":
                        self._deepest(p, q, r)
                    rows.append(r)
        return rows

    def loop_stats(self) -> dict:
        """What the loop counted (summed over shards by the master)."""
        return {"pairs": len(self.base), "still_pairs": self.still_pairs, "narrow": self.narrow_calls, "pruned": self.pruned, "apart": self.apart,
                "far": self.far, "pair_windows": self.pair_windows, "period_windows": self.period_windows,
                "workpiece": self.wp_calls}

    def _meshes_at(self, p: int, t: float) -> list:
        """The meshes of part p at moment t (the milled workpiece's tiles: ``blender/clash.Check``)."""
        return [self.meshes[self.mesh_key[p]]]

    # -- a helper's own set of parts (task 0474) -------------------------------------------------------------------
    @classmethod
    def from_plan(cls, shared: dict, job: dict) -> "Pairs":
        """A shard of the check (task 0474): every part the check keeps (``shared["parts"]``, in the order of their
        numbers in the whole check, so p < q is the same pair as there) and this shard's share of the pairs
        (``job``: shard j of n – ``owner``)."""
        a = shared["parts"]
        self = cls()
        self.idx = a["idx"]
        self.lo, self.hi = a["lo"], a["hi"]
        self.mesh_key = list(a["mesh_key"])
        self.names = list(a["names"])
        self.labels = list(a["labels"])
        self.orig, self.groups, self.vis, self.mats = a["orig"], a["groups"], a["vis"], a["mats"]
        G = len(shared["g_lo0"])
        members: list = [[] for _ in range(G)]
        for i, g in enumerate(self.groups):
            members[int(g)].append(i)
        self.members = [np.array(m, dtype=np.int64) for m in members]
        for k in ("times", "g_lo0", "g_hi0", "dmat", "dmover", "carrier", "depth", "near", "tools", "wps", "skip",
                  "jumps", "turning"):
            setattr(self, k, shared[k])
        self.meshes = MeshStore(parent=shared["meshes"])
        n, j = job["n_shards"], job["shard"]
        if n > 1:
            gi = self.idx
            self.own = lambda p, q: owner(int(gi[p]), int(gi[q]), n) == j
        self.band_memo = {}
        self.still_pairs = self._still_pairs()               # (its own pairs only)
        self._loop_state()
        return self

    def _narrow(self, p: int, q: int, t: float, rel, za, zb, fine: bool = False, enough: float = math.inf) -> tuple:
        """``narrow`` for parts p and q at moment t; a tiled workpiece tile by tile (only the tiles near the other
        part get past the box test; each tile's result is kept while neither the tile nor the place changes)."""
        A, B = self._meshes_at(p, t), self._meshes_at(q, t)
        if len(A) == 1 and len(B) == 1:
            return narrow(A[0], B[0], rel, za, zb, self.near, fine, enough)
        deep, gap = 0.0, math.inf
        rkey = np.round(rel, 7).tobytes()
        for a in A:
            for b in B:
                key = (id(a), id(b), p, q, rkey, fine, self.near)          # (the zones follow from p and q)
                hit = self.tile_memo.get(key)
                if hit is None or hit[0] is not a or hit[1] is not b:
                    hit = (a, b, narrow(a, b, rel, za, zb, self.near, fine, math.inf))
                    self.tile_memo[key] = hit
                d, g = hit[2]
                deep, gap = max(deep, d), min(gap, g)
                if deep > enough:
                    return deep, 0.0
        if len(self.tile_memo) > 20000:
            self.tile_memo.clear()
        return deep, gap

    def _zones(self, p: int, q: int) -> tuple:
        """The zones of p (its space) and of q (its space) whose points do not count against the other."""
        out = []
        for me, other in ((p, q), (q, p)):
            tool = self.tools.get(self.names[me])
            z = []
            if tool is not None:
                if tool.mount is not None:
                    z.append(tool.mount)
                if self.names[other] in self.wps:
                    # with milling on the workpiece is cut as it goes: only the flutes may be in it; without, the
                    # shank follows the hole the flutes made
                    z.append(tool.cut if self.cutting and self.names[other] == self.mill_name
                             else tool.follow)
            out.append(tuple(z))
        return out[0], out[1]

    def _pair(self, p: int, q: int, mp: np.ndarray, mq: np.ndarray, t: float, rel=None, fine: bool = False,
              enough: float = math.inf) -> tuple:
        """(depth, gap) of parts p, q with world matrices mp, mq at moment t."""
        rel = np.linalg.inv(mp) @ mq if rel is None else rel
        timed = self.cutting and self.mill_name in (self.names[p], self.names[q])
        key = (p, q, np.round(rel, 7).tobytes(), t if timed else None, fine, enough)
        hit = self.memo.get(key)
        if hit is not None:
            return hit
        za, zb = self._zones(p, q)
        before = Mesh.looked
        hit = self._narrow(p, q, t, rel, za, zb, fine, enough)
        # what the test cost, counted in points looked up and a share per test (not in seconds: the same scene must
        # give the same rows every time)
        self.spent[(p, q)] = self.spent.get((p, q), 0) + Mesh.looked - before + SEP_CALL
        self.memo[key] = hit
        self.narrow_calls += 1
        return hit

    def _start(self, p: int, q: int) -> tuple:
        hit = self.base.get((p, q))
        if hit is None:
            # both readings are never deeper than the truth: the start overlap is the deeper of the two
            mp, mq, t = self.mats[0, p], self.mats[0, q], self.times[0]
            sep = self._separation(p, q, np.linalg.inv(mp) @ mq) if self._big(p, q) else 0.0
            if sep > 0.0 and (self.near <= 0 or sep >= self.near):
                self.base[(p, q)] = (0.0, math.inf)               # apart at the start (task 0092)
                return self.base[(p, q)]
            d1, g1 = self._pair(p, q, mp, mq, t)
            if d1 > 0.0:                         # they overlap at the start: how much matters, look closely
                d2, g2 = self._pair(p, q, mp, mq, t, fine=True)
                hit = (max(d1, d2), min(g1, g2))
            else:
                hit = (d1, g1)
            self.base[(p, q)] = hit
        return hit

    def _candidates(self, lo, hi, vis, gpairs) -> list:
        """Part pairs (p < q) of the group pairs ``gpairs`` whose boxes ``lo``/``hi`` (P, 3) meet, both shown."""
        margin = max(self.near, 1e-6)
        out = []
        for ga, gb in gpairs:
            ia = self.members[ga][vis[self.members[ga]]]
            ib = self.members[gb][vis[self.members[gb]]]
            if not len(ia) or not len(ib):
                continue
            # parts of a near b's box, of b near a's box
            blo, bhi = lo[ib].min(axis=0), hi[ib].max(axis=0)
            ia = ia[np.all((lo[ia] <= bhi + margin) & (hi[ia] >= blo - margin), axis=1)]
            if not len(ia):
                continue
            alo, ahi = lo[ia].min(axis=0), hi[ia].max(axis=0)
            ib = ib[np.all((lo[ib] <= ahi + margin) & (hi[ib] >= alo - margin), axis=1)]
            if not len(ib):
                continue
            bp = core.box_pairs(lo[ia], hi[ia], lo[ib], hi[ib], margin)
            bp = bp[self.orig[ia[bp[:, 0]]] != self.orig[ib[bp[:, 1]]]]       # one body as read (task 0092)
            for i, j in bp:
                p, q = int(ia[i]), int(ib[j])
                if p > q:
                    p, q = q, p
                if (p, q) not in self.skip and not (self.windows and self._in_window(p, q)) and \
                        (self.own is None or self.own(p, q)):
                    out.append((p, q))
        return out

    def _moment(self, t: float, mats: np.ndarray, vis: np.ndarray, gpairs) -> None:
        """Check the group pairs ``gpairs`` at one moment (matrices ``mats`` (P, 4, 4), visibility ``vis``)."""
        lo, hi = core.world_boxes(mats, self.lo, self.hi)
        pairs = self._candidates(lo, hi, vis, gpairs)
        if pairs:
            pq = np.array(pairs, dtype=np.int64)
            self._check_pairs(pq[:, 0], pq[:, 1], mats[pq[:, 0]], mats[pq[:, 1]], t)

    def _check_pairs(self, P: np.ndarray, Q: np.ndarray, MP: np.ndarray, MQ: np.ndarray, t: float) -> None:
        """Check part pairs (P[i], Q[i]) with world matrices MP[i], MQ[i] at moment t. What is known from the last time
        a pair was worked out decides first, for all pairs at once: a pair that has not moved enough against the
        other since cannot have gone in deeper than allowed; one that was far deeper is surely still in."""
        rel = np.linalg.inv(MP) @ MQ
        start = [self._start(int(p), int(q)) for p, q in zip(P, Q)]
        d0 = np.array([x[0] for x in start])
        g0 = np.array([x[1] for x in start])
        allowed = np.maximum(d0, 0.0) * (1.0 + core.SLACK) + self.depth
        last = [self.last.get((int(p), int(q))) for p, q in zip(P, Q)]
        have = np.array([x is not None for x in last], dtype=bool)
        todo = np.ones(len(P), dtype=bool)
        if np.any(have):
            hi_ = np.flatnonzero(have)
            d_l = np.array([last[i][0] for i in hi_])
            g_l = np.array([last[i][1] for i in hi_])
            rel_l = np.stack([last[i][2] for i in hi_])
            s_l = np.array([last[i][3] for i in hi_])            # how far apart at least (task 0092)
            moved = self._moved(P[hi_], Q[hi_], rel_l, rel[hi_])
            may_near = (self.near > 0) & (g0[hi_] >= self.near) & (np.minimum(g_l, self.near) - moved < self.near)
            cannot = (d_l + np.maximum(0.0, moved - s_l) <= allowed[hi_]) & ~may_near
            sure = (d_l - moved > allowed[hi_]) & (self.near <= 0)
            todo[hi_[cannot | sure]] = False
            self.pruned += int(np.count_nonzero(cannot | sure))
            if self.saved:
                for k in np.flatnonzero(cannot):
                    key = (int(P[hi_[k]]), int(Q[hi_[k]]))
                    if key in self.saved:
                        self.saved[key] += 1
            for k in np.flatnonzero(sure):
                i = int(hi_[k])
                p, q = int(P[i]), int(Q[i])
                d = float(d_l[k] - moved[k])                 # at least this deep (a lower bound)
                self._hit(p, q, t, d, d0[i], rel[i])
        idx = np.flatnonzero(todo)
        if len(idx):
            # task 0848: the parts' own boxes first, all pairs at once: a crane drawn in detail has a thousand pairs a
            # moment whose boxes meet in the world (a long boom lies slanting) but not in the parts' own directions
            gaps = self._box_gaps(P[idx], Q[idx], rel[idx])
            for k in np.flatnonzero(gaps >= max(BOX_GAP, self.near)):
                i = int(idx[k])
                p, q = int(P[i]), int(Q[i])
                self.last[(p, q)] = (0.0, math.inf, rel[i], float(gaps[k]))
                self.apart += 1
                self._maybe_window(p, q, t)
                todo[i] = False
        for i in np.flatnonzero(todo):
            p, q = int(P[i]), int(Q[i])
            # look for a gap first, unless they were found touching a moment ago (task 0110: every pair, not only big
            # ones – a small part spinning metres from a big frame whose box holds it was tested at every moment and
            # up to 48 times between two frames; with a gap found it waits until it has moved that far)
            sep = 0.0
            if self._look_for_gap(p, q, rel[i]):
                sep = self._separation(p, q, rel[i])
                self.sep_need[(p, q)] = SEP_NEED
            if sep > 0.0 and (self.near <= 0 or sep >= self.near):
                self.last[(p, q)] = (0.0, math.inf, rel[i], sep)       # apart: no point needs testing
                self.apart += 1
                self._maybe_window(p, q, t)
                continue
            d, g = self._pair(p, q, MP[i], MQ[i], t, rel[i], enough=float(allowed[i]) if self.near <= 0 else math.inf)
            self.last[(p, q)] = (d, g, rel[i], 0.0)
            if d <= 0.0 and g == math.inf:
                self._maybe_window(p, q, t)
                continue
            if d > allowed[i]:
                self._hit(p, q, t, d, d0[i], rel[i])
            elif self.near > 0 and core.is_near(g, g0[i], self.near):
                self.near_hits.setdefault((p, q), []).append(core.Hit(t, g, 0.0))
                self._seen(p, q)
            else:
                self._maybe_window(p, q, t)

    def _box_gaps(self, P: np.ndarray, Q: np.ndarray, rel: np.ndarray) -> np.ndarray:
        """How far apart part pairs (P[i], Q[i]) are at least, by their boxes: q's box seen from p against p's own, and
        the other way round (0 = the boxes meet both ways). ``rel`` takes q's space to p's."""
        def gap(m, lo, hi, blo, bhi):
            c = core.transform(m, core.corners(blo, bhi))
            g = np.maximum(c.min(axis=1) - hi, lo - c.max(axis=1))
            return np.linalg.norm(np.maximum(g, 0.0), axis=1)
        one = gap(rel, self.lo[P], self.hi[P], self.lo[Q], self.hi[Q])
        two = gap(np.linalg.inv(rel), self.lo[Q], self.hi[Q], self.lo[P], self.hi[P])
        rigid = np.abs(np.abs(np.linalg.det(rel[:, :3, :3])) - 1.0) < 1e-4            # (a scaled part: p's lengths only)
        return np.where(rigid, np.maximum(one, two), one)

    def _hit(self, p: int, q: int, t: float, d: float, d0: float, rel: np.ndarray) -> None:
        """Parts p, q are in each other deeper than allowed at moment t: a hit; a window ``_maybe_window`` opened for the
        pair is closed (its row needs every moment)."""
        self.hits.setdefault((p, q), []).append(core.Hit(t, d, core.excess(d, d0)))
        self.rels[(p, q, t)] = rel
        self._seen(p, q)
        w = self.pair_open.pop((p, q), None)
        if w is not None:
            self.windows[(p, q)].remove(w)

    def _seen(self, p: int, q: int) -> None:
        """Pair p, q has a clash or a near miss now: a step of angle counts for ``_period_done`` only after this."""
        self.pair_hit_k[(p, q)] = self.k_now + 1 if self.k_between else self.k_now

    def _moved(self, P: np.ndarray, Q: np.ndarray, rel0: np.ndarray, rel1: np.ndarray) -> np.ndarray:
        """How far parts P and Q (part pairs) can have moved against each other from places rel0 to rel1 (q's space
        to p's): the corners of q's box seen from p, or of p's box seen from q, whichever moves less (both bound how
        much the gap or overlap of the two can change; a long cable seen from a turning ring moves metres at its far
        ends, the ring seen from the cable much less, task 0092)."""
        a = core.motion_many(rel0, rel1, self.lo[Q], self.hi[Q])
        b = core.motion_many(np.linalg.inv(rel0), np.linalg.inv(rel1), self.lo[P], self.hi[P])
        return np.minimum(a, b)

    def _look_for_gap(self, p: int, q: int, rel: np.ndarray) -> bool:
        """Whether to look for a gap before testing parts p and q at this moment. Big parts: when ``_gap_worth``
        (task 0092). Small ones (task 0110): once testing them
        point by point has cost about as much as a few searches since the last one (a small part spinning far from a
        big frame whose box holds it is tested at every step, up to 48 times between two frames; tiny parts that are
        cheap to test are hardly ever searched: a search costs as much as 50 of their tests). The cost is counted in
        points looked up (``SEP_AFTER``)."""
        if self._big(p, q):
            return self._gap_worth(p, q, rel)
        key = (p, q)
        after = self.sep_after.get(key, SEP_AFTER)
        if self.spent.get(key, 0) < after:
            return False
        # did the last search pay? It spares the tests skipped since (the gap let them wait). One that spared fewer
        # than ``SEP_PAID`` makes the pair wait 4 x longer for the next (two tiny parts closing fast: a search costs
        # 50 of their tests, task 0110, the Heavy machine)
        if key in self.saved:
            after = SEP_AFTER if self.saved[key] >= SEP_PAID else min(after * 4, SEP_AFTER * 256)
            self.sep_after[key] = after
        self.saved[key] = 0
        self.spent[key] = 0
        return not self._was_in(p, q)

    def _gap_worth(self, p: int, q: int, rel: np.ndarray) -> bool:
        """Whether looking for a gap between parts p and q can pay: not when they were last found touching (or too
        near to tell) and have hardly moved against each other since (two parts that touch have very many boxes close
        together: looking costs, and finds none)."""
        was = self.last.get((p, q))
        if was is None:
            return not self._was_in(p, q)
        if was[3] > 0.0 and self._big(p, q):
            return True
        moved = self._moved(np.array([p]), np.array([q]), was[2][None], rel[None])[0]
        if was[3] > 0.0:
            # small parts: the gap found last time is reused (``_between``); a new search costs much more than testing
            # their points (task 0110: the drop cradles' trestles on their lift frames, the Heavy machine)
            return float(moved) > SEP_NEED
        return float(moved) > SEP_NEED + max(0.0, float(was[0]))       # in each other by d: apart only past d

    def _was_in(self, p: int, q: int) -> bool:
        """Whether parts p and q were in each other at the start (then a gap is not looked for before they moved)."""
        hit = self.base.get((p, q))
        return hit is not None and hit[0] > 0.0

    def _big(self, p: int, q: int) -> bool:
        """Whether testing parts p and q point by point costs enough to look for a gap first (``SEP_TRIS``)."""
        return len(self.meshes[self.mesh_key[p]].t) + len(self.meshes[self.mesh_key[q]].t) > SEP_TRIS

    def _separation(self, p: int, q: int, rel: np.ndarray, need: float = SEP_NEED) -> float:
        """A lower bound of the distance between parts p and q (``separation``); 0 for the milled workpiece (its tiles
        change as it is cut)."""
        if self.cutting and self.mill_name in (self.names[p], self.names[q]):
            return 0.0
        return separation(self.meshes[self.mesh_key[p]], self.meshes[self.mesh_key[q]], rel, need)

    def _between(self, k: int, pairs: list, dmat: np.ndarray, groups: np.ndarray) -> int:
        """Extra moments between moment k and k+1 for the part pairs that move more than ``STEP`` against each other
        (each body follows its screw motion between the two moments). Returns how many moments were added."""
        if not pairs:
            return 0
        pq = np.array(pairs, dtype=np.int64)
        P, Q = pq[:, 0], pq[:, 1]
        mk, mk1 = self.mats[k], self.mats[k + 1]
        rel0 = np.linalg.inv(mk[P]) @ mk[Q]
        rel1 = np.linalg.inv(mk1[P]) @ mk1[Q]
        n = np.ceil(self._moved(P, Q, rel0, rel1) / core.STEP).astype(int) - 1
        n = np.minimum(n, core.MAX_SUB)
        tk = self.times[k]
        for i in np.flatnonzero(n > 0):                  # already in each other at moment k: nothing can slip past
            h = self.hits.get((int(P[i]), int(Q[i])))
            if h and h[-1].t == tk:
                n[i] = 0
        # pairs further apart at moment k than both can travel until k+1 cannot meet in between (task 0092): a point
        # of a body moving as a screw that turns by θ travels at most (θ/2) / sin(θ/2) × as far as straight (π/2 at
        # half a turn, 1.0003 at 5°), and no point of a body moves further straight than its box's corners
        go = np.flatnonzero(n > 0)
        if len(go):
            Pg, Qg = P[go], Q[go]
            # (task 0378) each body moves on its carrier between the frames (``_place_between``): the bound is that
            # path's, worked out link by link along its chain of carriers (``_path_between``)
            reach = self._path_between(k, {int(groups[x]) for x in np.concatenate([Pg, Qg])}, dmat)
            path = (np.array([reach[int(groups[x])] for x in Pg]) + np.array([reach[int(groups[x])] for x in Qg]))
            for i, w in zip(go, path):
                p, q = int(P[i]), int(Q[i])
                need = w + max(self.near, 0.0)
                was = self.last.get((p, q))
                again = False
                if was is not None and was[3] > 0.0:
                    # the gap found last time, less what they moved against each other since, is still a bound
                    # (task 0110: no new search)
                    since = float(self._moved(np.array([p]), np.array([q]), was[2][None], rel0[i][None])[0])
                    if was[3] - since > need:
                        if (p, q) in self.saved:
                            self.saved[(p, q)] += int(n[i])            # the moments between frames it spared
                        n[i] = 0
                        self.far += 1
                        continue
                    # that search stopped at the bound it was asked for: a wider one may find them far enough apart
                    # (small parts only once testing them has cost as much as a search, as in ``_look_for_gap``)
                    again = (self.sep_need.get((p, q), math.inf) <= was[3] and since < was[3]
                             and (self._big(p, q) or self.spent.get((p, q), 0) >= SEP_AFTER))
                    if again and not self._big(p, q):
                        self.spent[(p, q)] = 0
                if not again and (was is not None and was[3] > 0.0 and not self._big(p, q)
                                  or not self._gap_worth(p, q, rel0[i])):
                    continue                        # (small parts with a gap known: only through the cost gate)
                sep = self._separation(p, q, rel0[i], need + 1e-6)
                self.sep_need[(p, q)] = need + 1e-6
                if sep > 0.0 and (self.near <= 0 or sep >= self.near):
                    self.last[(p, q)] = (0.0, math.inf, rel0[i], sep)    # kept for the next moments too
                if sep > need:
                    n[i] = 0
                    self.far += 1
        added = 0
        t0, t1 = self.times[k], self.times[k + 1]
        for nn in sorted(set(int(x) for x in n if x > 0)):
            sel = np.flatnonzero(n == nn)
            Ps, Qs = P[sel], Q[sel]
            gs = sorted({int(groups[x]) for x in np.concatenate([Ps, Qs])})
            for s_ in range(1, nn + 1):
                if not len(Ps):
                    break
                f = s_ / (nn + 1)
                t = t0 + (t1 - t0) * f
                dm: dict = {}
                for g in gs:
                    self._place_between(k, g, f, dmat, dm)
                DP = np.stack([dm[int(groups[x])] for x in Ps])
                DQ = np.stack([dm[int(groups[x])] for x in Qs])
                self._check_pairs(Ps, Qs, DP @ self.mats[0, Ps], DQ @ self.mats[0, Qs], t)
                added += 1
                self.between_keys.add((k, nn, s_))
                # a pair found in each other between the frames cannot slip past any more: the next frame tells the
                # rest
                found = np.array([bool(self.hits.get((int(p), int(q)))) and self.hits[(int(p), int(q))][-1].t == t
                                  for p, q in zip(Ps, Qs)], dtype=bool)
                Ps, Qs = Ps[~found], Qs[~found]
        return added

    # -- between two frames: along the joints (task 0378) -------------------------
    def _dnode(self, t: int, x: int, dmat: np.ndarray) -> np.ndarray:
        G = dmat.shape[1]
        return dmat[t, x] if x < G else self.dmover[t, x - G]

    def _link(self, k: int, g: int, dmat: np.ndarray) -> tuple:
        """Node g's place on its carrier at moments k and k+1 (the carrier's start space; the world's for -1)."""
        c = int(self.carrier[g])
        a0, a1 = self._dnode(k, g, dmat), self._dnode(k + 1, g, dmat)
        if c < 0:
            return a0, a1
        return np.linalg.inv(self._dnode(k, c, dmat)) @ a0, np.linalg.inv(self._dnode(k + 1, c, dmat)) @ a1

    def _place_between(self, k: int, g: int, f: float, dmat: np.ndarray, out: dict) -> np.ndarray:
        """Body g's motion (from the start) a share f of the way from moment k to k+1: its carrier's, and on it a screw
        from its place on the carrier at k to that at k+1 (exact for a joint that turns or slides evenly, one joint on
        another: a telescope section slides straight out of the one below while the boom luffs; each body as a screw of
        its own in the world put nested sections millimetres into each other between frames, task 0204)."""
        hit = out.get(g)
        if hit is not None:
            return hit
        a, b = self._link(k, g, dmat)
        m = core.screw_between(a, b, f)
        c = int(self.carrier[g])
        if c >= 0:
            m = self._place_between(k, c, f, dmat, out) @ m
        out[g] = m
        return m

    def _path_between(self, k: int, gs: set, dmat: np.ndarray) -> dict:
        """{body: how far (m) any of its points can travel from moment k to k+1 along ``_place_between``}. A point's
        speed is the sum of its speeds on each link of the chain; on one link (a screw) it is largest at a corner of a
        box that holds the point's places on that link, and a screw's path is at most (θ/2) / sin(θ/2) × its chord.
        The box on a link is the body's box carried there at both moments, grown by the path on the links below."""
        out = {}
        for g in gs:
            lo, hi = self.g_lo0[g], self.g_hi0[g]                        # (from all its parts, task 0474)
            pts = core.corners(lo[None], hi[None])[0]                    # the body's start box (start space)
            pa = pts.copy()
            pb = pts.copy()
            total, h = 0.0, g
            for _guard in range(len(self.carrier) + 1):
                a, b = self._link(k, h, dmat)
                blo = np.minimum(pa.min(axis=0), pb.min(axis=0)) - total
                bhi = np.maximum(pa.max(axis=0), pb.max(axis=0)) + total
                total += float(core.motion(a, b, blo, bhi) * _arc(a[None], b[None])[0])
                pa, pb = core.transform(a, pa), core.transform(b, pb)
                h = int(self.carrier[h])
                if h < 0:
                    break
            out[g] = total
        return out

    # -- parts that turn in place (task 0092) -----------------------------------
    def _still_pairs(self) -> int:
        """Pairs of a part that turns in place but is not round (a spoked sheave) and a part that keeps its place
        against the same carrier the whole stretch (the rope lying in the sheave's groove): when the second stays out
        of the room the first one's features sweep (``core.unround_band``), the two meet the same way at every angle,
        so the pair is checked at the start of the stretch only (``self.windows``). Returns how many pairs.
        ``self.turning``: ``Check._turning`` (task 0474: the carrier's places come with each entry, so a shard that
        does not have the carrier's parts can work its own pairs out; ``own``)."""
        self.windows = {}
        n = 0
        for p, a, b, carry, rep0, x, c, u in self.turning:
            if b - a < 3:
                continue
            la, ha = core.world_boxes(self.mats[a], self.lo, self.hi)
            dh = np.eye(4) if carry is None else carry[0] @ np.linalg.inv(rep0)          # carrier moved
            slo, shi = self._swept_box(p, dh @ x, dh[:3, :3] @ c + dh[:3, 3], dh[:3, :3] @ u)
            near = np.flatnonzero(np.all((la <= shi) & (ha >= slo), axis=1))
            near = near[(near != p) & (self.orig[near] != self.orig[p])]
            if not len(near):
                continue
            # parts that keep their place against the carrier (the world, or the carrier's first part) all stretch
            base = np.broadcast_to(np.eye(4), (b - a, 4, 4)) if carry is None else carry
            rel = np.linalg.inv(base)[:, None] @ self.mats[a:b, near]            # (b-a, K, 4, 4)
            dev = np.max(np.abs(rel - rel[:1]), axis=(0, 2, 3))
            near = near[dev <= core.RIGID_TOL * 4]
            if not len(near):
                continue
            band, lc, lu = self._band(p, x, c, u)
            if band is None:
                continue
            shown = bool(np.all(self.vis[a:b, p]))           # (shown or hidden part-way: every moment as before)
            for q in near:
                if not (shown and np.all(self.vis[a:b, q])):
                    continue
                if self.own is not None and not self.own(min(p, int(q)), max(p, int(q))):
                    continue
                to_p = np.linalg.inv(self.mats[a, p]) @ self.mats[a, q]
                # the gap counts too when near misses are asked for: clear by that much more
                if core.tree_clear_of_band(band, lc, lu, self.meshes[self.mesh_key[q]].boxes, to_p,
                                           BAND_MARGIN + max(self.near, 0.0)):
                    key = (min(p, int(q)), max(p, int(q)))
                    self.windows.setdefault(key, []).append((a, b))
                    n += 1
        return n

    def _swept_box(self, p: int, x: np.ndarray, c: np.ndarray, u: np.ndarray) -> tuple:
        """A box (world) round all the room part p (placed by ``x``) fills as it turns about the line (c, u): its box's
        corners turned in steps of 1/32 turn, grown by what lies between two steps."""
        cor = core.transform(x, core.corners(self.lo[p][None], self.hi[p][None])[0])
        turns = core.rotation_about(c, u, np.linspace(0.0, 2 * math.pi, 32, endpoint=False))
        pts = core.transform(turns, np.broadcast_to(cor, (32, 8, 3))).reshape(-1, 3)
        r = float(np.max(np.linalg.norm((cor - c) - ((cor - c) @ u)[:, None] * u, axis=1)))
        grow = r * (1.0 - math.cos(math.pi / 32)) + BAND_MARGIN + max(self.near, 0.0)
        return pts.min(axis=0) - grow, pts.max(axis=0) + grow

    def _local_axis(self, x: np.ndarray, c: np.ndarray, u: np.ndarray) -> tuple:
        """The line (c, u) (world) in the space of a part placed by ``x``: (point nearest its origin, direction with
        its largest part positive)."""
        inv = np.linalg.inv(x)
        lc = inv[:3, :3] @ c + inv[:3, 3]
        lu = inv[:3, :3] @ u
        lu = lu / np.linalg.norm(lu)
        if lu[np.argmax(np.abs(lu))] < 0:
            lu = -lu
        return lc - (lc @ lu) * lu, lu

    def _band(self, p: int, x: np.ndarray, c: np.ndarray, u: np.ndarray):
        """``core.unround_band`` of part p (placed by ``x``) about the line (c, u) (world), in its own space, with the
        local axis: (band, lc, lu). Kept per mesh and axis."""
        lc, lu = self._local_axis(x, c, u)
        mk = self.mesh_key[p]
        key = (mk, tuple(np.round(lc, 5)), tuple(np.round(lu, 5)))
        hit = self.band_memo.get(key)
        if hit is None:
            hit = core.unround_band(self.meshes[mk].v, self.meshes[mk].t, lc, lu, self._nearest(self.meshes[mk]))
            self.band_memo[key] = hit
        return hit, lc, lu

    def _maybe_window(self, p: int, q: int, t: float) -> None:
        """Task 0110: parts p and q (p < q) were just worked out at moment t and are not in each other deeper than
        allowed (nor nearer than the near-miss distance). When, from this moment on, one of them turns against the
        other about an axis that stays put (``core.spin_stretches`` of their relative place) and is round about it
        wherever the other one comes (``core.unround_band``; a sheave on its pin, a sprocket's hub on its shaft while
        the frame carrying both tips over), the two meet the same way at every angle: the rest of that stretch needs no
        test (``self.windows``). Unlike ``_still_pairs`` this follows the two parts themselves, whatever carries them.
        Looked at from the second test of a pair on (one test is often all a pair needs), once per pair and stretch."""
        key = (p, q)
        n = self.pair_tests.get(key, 0) + 1
        self.pair_tests[key] = n
        if n < 2 or key in self.pair_open:
            return
        if key in self.pair_period and self._period_done(key):
            return
        # the window starts at this frame, or at the next one when this test was between two frames (a moment between
        # frames is worked out from each body's own screw and need not lie on the pair's turn); that frame itself is
        # still checked as usual (``_in_window``), and a clash found in the window closes it again (``_hit``)
        s = self.k_now + 1 if self.k_between else self.k_now
        info = self.pair_spins.get(key)
        if info is None:
            info = self.pair_spins[key] = self._pair_spins(p, q)
        for i, (a, b, turning, other, c, u) in enumerate(info):
            if not (a <= s and s + 3 <= b):
                continue
            if (key, i) in self.pair_tried:
                continue
            self.pair_tried.add((key, i))
            if not (np.all(self.vis[s:b, p]) and np.all(self.vis[s:b, q])):
                continue
            # the turning part's place in the other's space at moment s (the stretch's axis is in that space)
            x = np.linalg.inv(self.mats[s, other]) @ self.mats[s, turning]
            band, lc, lu = self._band(turning, x, c, u)
            if band is not None and core.tree_clear_of_band(band, lc, lu, self.meshes[self.mesh_key[other]].boxes,
                                                            np.linalg.inv(x), BAND_MARGIN + max(self.near, 0.0)):
                self._open(key, s, b)
                return
            # the coarse grid could not tell: the turning part's surface where the other one can come, finely
            pts = self._near_points(turning, other, x, lc, lu)
            if pts is None:
                continue
            m = self.meshes[self.mesh_key[turning]]
            if core.repeats(pts, lc, lu, core.ROUND_TURNS, self._nearest(m), self._round_tol(turning, lc, lu)):
                self._open(key, s, b)                       # round there
                return
            # it repeats after a step of angle (a rim fence's posts): the rest of the stretch once that step is done
            order = self._order(turning, lc, lu)
            if order > 1 and core.repeats(pts, lc, lu, (2 * math.pi / order, -2 * math.pi / order),
                                          self._nearest(m), rel=core.PERIOD_REL):
                xs = np.linalg.inv(self.mats[a:b, other]) @ self.mats[a:b, turning]
                phi = np.unwrap(core.signed_angles(xs @ np.linalg.inv(xs[0]), u))
                self.pair_period[key] = (a, b, 2 * math.pi / order, phi)
                self._period_done(key)
                return

    def _open(self, key: tuple, s: int, b: int) -> None:
        self.windows.setdefault(key, []).append((s, b))
        self.pair_open[key] = (s, b)
        self.pair_windows += 1

    def _period_done(self, key: tuple) -> bool:
        """For a pair whose turning part repeats after a step of angle where the other one comes: once the pair has been
        checked, with no clash (nor near miss), over a whole step of angle in its stretch, every later angle repeats one
        already checked: the rest of the stretch needs no test. Returns whether a window was opened."""
        a, b, step, phi = self.pair_period[key]
        k = self.k_now
        s = k + 1 if self.k_between else k                  # the window's first moment (``_maybe_window``)
        s0 = max(a, self.pair_hit_k.get(key, -1) + 1)       # checked since, with no clash or near miss
        if s + 3 > b or s0 > k:
            return False
        if float(np.ptp(phi[s0 - a:k - a + 1])) < step:
            return False
        p, q = key
        if not (np.all(self.vis[s0:b, p]) and np.all(self.vis[s0:b, q])):
            return False
        del self.pair_period[key]
        self._open(key, s, b)
        self.period_windows += 1
        return True

    def _near_points(self, turning: int, other: int, x: np.ndarray, lc: np.ndarray, lu: np.ndarray):
        """``core.local_points``: the turning part's surface where the other part (placed by ``inv(x)`` in the turning
        part's space) can come as it turns about the local line (lc, lu), plus the margin of ``_still_pairs``."""
        nlo, nhi, kids = self.meshes[self.mesh_key[other]].boxes
        leaf = kids[:, 0] < 0
        to_t = np.linalg.inv(x)
        lo, hi = core.world_boxes(np.broadcast_to(to_t, (int(leaf.sum()), 4, 4)), nlo[leaf], nhi[leaf])
        rects = core.footprint(lc, lu, lo, hi, BAND_MARGIN + max(self.near, 0.0))
        m = self.meshes[self.mesh_key[turning]]
        return core.local_points(m.v, m.t, lc, lu, rects)

    def _round_tol(self, p: int, lc: np.ndarray, lu: np.ndarray) -> float:
        """How close turned points of part p must land on its surface to count as round there: as ``core.round_about``
        (0.05 mm + the facets' sag), never more than ``core.PERIOD_TOL``."""
        m = self.meshes[self.mesh_key[p]]
        sag = core._ring_sag(m.v - lc, lu) if len(m.t) else -1.0
        return min(core.PERIOD_TOL, core.ROUND_TOL + max(sag, 0.0))

    def _order(self, p: int, lc: np.ndarray, lu: np.ndarray) -> int:
        """``core.symmetry_order`` of part p about the local line (lc, lu); kept per mesh and axis."""
        mk = self.mesh_key[p]
        key = (mk, tuple(np.round(lc, 5)), tuple(np.round(lu, 5)))
        hit = self.order_memo.get(key)
        if hit is None:
            m = self.meshes[mk]
            hit = self.order_memo[key] = core.symmetry_order(m.v, lc, lu, self._nearest(m))
        return hit

    def _pair_spins(self, p: int, q: int) -> list:
        """The stretches in which p turns in q's space (or q in p's) about an axis that stays put there:
        [(start, end, turning part, other part, c, u)], the axis (c, u) in the other part's space. Worked out once per
        pair of bodies (``_body_spins``): every part of a body moves alike."""
        out = []
        for turning, other in ((p, q), (q, p)):
            st = self._body_spins(int(self.groups[turning]), int(self.groups[other]))
            if st is None:
                return []                                   # they never turn against each other
            inv0 = np.linalg.inv(self.mats[0, other])
            out += [(a, b, turning, other, inv0[:3, :3] @ c + inv0[:3, 3], inv0[:3, :3] @ u) for a, b, c, u in st]
        return out

    def _body_spins(self, gt: int, go: int):
        """``core.spin_stretches`` of body gt's motion against body go (the world at the start, as go sees it: a part
        q of go sees the same turn with the axis moved by its start place), judged at the corners of gt's whole box at
        the start. None when the two never turn against each other."""
        key = (gt, go)
        if key not in self.body_spins:
            e = np.linalg.inv(self.dmat[:, go]) @ self.dmat[:, gt]
            if float(np.max(core.turn_angles(e))) <= core.SPIN_MIN:
                self.body_spins[key] = None
            else:
                self.body_spins[key] = core.spin_stretches(e, self.g_lo0[gt], self.g_hi0[gt])
        return self.body_spins[key]

    def _in_window(self, p: int, q: int) -> bool:
        """Whether pair p, q (p < q) is checked once for its stretch and the current moment (or the step from it to
        the next one, between frames) lies inside it."""
        w = self.windows.get((p, q))
        if not w:
            return False
        k = self.k_now
        if self.k_between:
            return any(s <= k and k + 1 < e for s, e in w)
        return any(s < k < e for s, e in w)

    @staticmethod
    def _nearest(m: Mesh):
        """distances(points) -> how far each point (m's own space) is from m's surface (its BVH tree)."""
        find = m.ptree.find_nearest

        def nearest(pts):
            out = np.empty(len(pts))
            for k, q in enumerate((pts - m.c).tolist()):
                _loc, _n, _i, dist = find(q)
                out[k] = math.inf if dist is None else dist
            return out
        return nearest

    def _deepest(self, p: int, q: int, row) -> None:
        """Measure the deepest moments of a row again in full (during the run a clash stops at its first sure sign)."""
        za, zb = self._zones(p, q)
        hs = sorted(row.hits, key=lambda h: h.t)
        # the deepest found, and moments spread over the row (some depths are lower bounds: see _check_pairs)
        pick = {id(h): h for h in sorted(hs, key=lambda h: -h.depth)[:3]}
        for i in np.linspace(0, len(hs) - 1, min(len(hs), 6)).astype(int):
            pick[id(hs[i])] = hs[i]
        for h in pick.values():
            rel = self.rels.get((p, q, h.t))
            if rel is None:
                continue
            nr, self.near = self.near, 0.0
            try:
                d, _g = self._narrow(p, q, h.t, rel, za, zb)
            finally:
                self.near = nr
            if d > row.depth:
                row.depth, row.t_deep = d, h.t


class ToolZones:
    """A tool's zones in its object's space (``blender/clash.Tool``'s numbers, sent to the helpers): ``cut`` (from the
    tip up to the end of the flutes), ``follow`` (the shank following the cut), ``mount`` (above the gauge line)."""

    def __init__(self, cut, follow, mount):
        self.cut, self.follow, self.mount = cut, follow, mount


def run_job(shared: dict, job: dict):
    """One shard of the check (``core/clash_pool.py`` runs it in a helper, or the master itself): yields the share of
    its moments done (0 … 1), returns {"rows", "stats", "between"}. ``shared["plan"]``: what every shard has
    (``blender/clash.Check._shared``); ``shared["plan"]["meshes"]``: the meshes every shard has, made once per
    process."""
    import time
    t0 = time.perf_counter()
    plan = shared["plan"]
    if plan.get("meshes") is None:
        store = MeshStore()
        for name, (v, t) in plan["mesh_arrays"].items():
            store.add_arrays(name, v, t)
        plan["meshes"] = store
    rss = [_rss()]
    run = Pairs.from_plan(plan, job)
    rss.append(_rss())
    T = len(run.times)
    for k in run.loop():
        yield (k + 1) / T
    rows = run.pair_rows()
    made = [m for m in list(run.meshes.values()) + list(plan["meshes"].values()) if isinstance(m, Mesh)]
    peak = _rss("VmHWM:")            # (not ru_maxrss: a helper inherits its master's at the start)
    return {"rows": rows, "stats": run.loop_stats(), "between": set(run.between_keys),
            "seconds": time.perf_counter() - t0, "parts": len(run.idx), "peak_mb": peak,
            "made": len(made), "made_tris": int(sum(len(m.t) for m in made)),
            "memo": len(run.memo), "rels": len(run.rels), "rss": rss + [_rss()]}


def _rss(what: str = "VmRSS:") -> float:
    """This process's resident memory now (VmHWM: its peak), MB (Linux; 0 elsewhere) – for the task report."""
    try:
        with open("/proc/self/status", encoding="ascii") as fh:
            for line in fh:
                if line.startswith(what):
                    return int(line.split()[1]) / 1024.0
    except OSError:
        pass
    return 0.0
