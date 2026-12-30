"""The pieces of a printed model (task 0871, points 4, 5, 7): NumPy + manifold3d, no Blender; mm on the print.

``build`` takes the machine's parts as closed solids (``Item``: name, group, sub-assembly, colour, body) and gives
``Piece``s:

* parts of one key (group, sub-assembly, or all) that touch become one solid; what almost touches is joined by a small
  bridge (``bridge``), what is too small to handle goes to the neighbour it touches, crumbs that touch nothing go – each
  of them named in the notes;
* where two pieces meet, the bigger one gets a shallow **pocket**: the smaller one, one gap wider (``fit``). So each
  piece finds its place by itself. A piece that no straight way leads into (``way_in``) is printed in one with its
  neighbour instead, and that is said;
* the eyes of a joint (``Extra``) go to the piece they sit on, or become a **block** of their own when that piece has to
  lie another way round (layers must not run across a pin or a thin eye);
* a piece longer than the build space is cut across, with dowel holes on both sides (``cut_to_space``).

``lay`` turns a piece with its best side down, ``pack`` puts the pieces on the printer's beds.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .print_joints import cut_to, frame, moved, swell
from .print_solid import _mf, _points_on, as_mesh, box_of, labels, mesh_of, normals, union

GROUP, ASSEMBLY, SPACE, ONE = "GROUP", "ASSEMBLY", "SPACE", "ONE"
SMALL = 8.0                        # mm: a piece smaller than this in every direction is no fun to glue
MOST = 120                         # so many pieces of one moving part can still be glued by hand
WAYS = [(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]


@dataclass
class Item:
    name: str
    solid: object
    group: str = ""
    assembly: str = ""
    colour: tuple = (0.7, 0.7, 0.7)
    body: int = 0
    label: str = ""                                   # what its piece is called when this is the biggest part of it


@dataclass
class Extra:
    """What a joint asks of one body: take ``clear`` away, add ``add``, drill ``holes`` last; ``lie`` = upright."""

    body: int
    name: str
    clear: object = None
    add: object = None
    holes: object = None
    lie: tuple = (0.0, 0.0, 1.0)


@dataclass
class Piece:
    name: str
    solid: object
    body: int
    key: str = ""
    colour: tuple = (0.7, 0.7, 0.7)
    parts: list = field(default_factory=list)
    lies: list = field(default_factory=list)          # directions that want to stand upright (the eyes' axes)
    into: str = ""                                    # glued into / onto this piece: its number and name
    goal: object = None                               # … the piece itself while they are made
    became: list = field(default_factory=list)        # cut to the build space or melted together: what it is now
    way: tuple = ()                                   # the direction it goes in
    notes: list = field(default_factory=list)
    turn: object = None                               # 4 x 4: from its place in the model to its place on the bed
    plate: int = 0
    order: int = 0
    loose: bool = False                               # touches nothing of its body
    sides: list = field(default_factory=list)         # printed in place: [(body, solid)] that turn in each other
    tone: str = ""                                    # two colours at a time: "light" or "dark"
    full: bool = False                                # … and printed solid, on a bed of its own
    also: list = field(default_factory=list)          # … [(another piece it is glued onto, "with which side")]


# ---- who touches whom ----------------------------------------------------------------------------------------------

def near_boxes(lo, hi, reach: float) -> np.ndarray:
    """Pairs (i < j) whose boxes come within ``reach``."""
    n = len(lo)
    if n < 2:
        return np.zeros((0, 2), int)
    order = np.argsort(lo[:, 0])
    out = []
    L, H = lo[order], hi[order]
    ends = np.searchsorted(L[:, 0], H[:, 0] + reach, side="right")
    for i in range(n):
        j = np.arange(i + 1, ends[i])
        if len(j):
            ok = ((L[j, 1:] <= H[i, 1:] + reach) & (H[j, 1:] >= L[i, 1:] - reach)).all(1)
            out.append(np.stack([np.full(ok.sum(), i), j[ok]], 1))
    if not out:
        return np.zeros((0, 2), int)
    p = order[np.concatenate(out)]
    return np.sort(p, axis=1)


def _cells(m, lo, shape, cell: float) -> np.ndarray:
    """The cells of a grid that a body's surface may lie in (its triangles' boxes)."""
    V, T = mesh_of(m)
    P = V[T]
    a = np.floor((P.min(1) - lo) / cell).astype(int)
    b = np.floor((P.max(1) - lo) / cell).astype(int) + 1
    ok = ((b > 0) & (a < np.array(shape))).all(1)
    a, b = np.maximum(a[ok], 0), np.minimum(b[ok], shape)
    out = np.zeros(shape, bool)
    one = ((b - a) == 1).all(1)
    out[tuple(a[one].T)] = True
    if (~one).any():
        for x0, y0, z0, x1, y1, z1 in np.unique(np.concatenate([a[~one], b[~one]], 1), axis=0).tolist():
            out[x0:x1, y0:y1, z0:z1] = True
    return out


def spots(A, B, reach: float, cell: float = 2.5) -> list:
    """Boxes round the places where two bodies come within ``reach`` – small ones, so that only a post's foot is looked
    at and not the whole railing."""
    a, b = box_of(A)
    c, d = box_of(B)
    lo, hi = np.maximum(a, c) - reach - 0.05, np.minimum(b, d) + reach + 0.05
    if (hi <= lo).any():
        return []
    pad = 2 * reach + 0.05
    if A.num_tri() + B.num_tri() < 300 or (hi - lo).max() < 2 * cell:
        return [(lo - pad, hi + pad)]
    cell = max(cell, float((hi - lo).max()) / 160)
    n = tuple(np.ceil((hi - lo) / cell).astype(int) + 2)
    lo = lo - cell
    k = tuple(slice(None) for _ in range(3))
    near = [_cells(m, lo, n, cell) for m in (A, B)]
    for ax in range(3):                                        # one of them a cell bigger: what lies beside counts too
        g = near[0]
        w = g.copy()
        s0, s1 = list(k), list(k)
        s0[ax], s1[ax] = slice(1, None), slice(None, -1)
        w[tuple(s0)] |= g[tuple(s1)]
        w[tuple(s1)] |= g[tuple(s0)]
        near[0] = w
    hit = np.argwhere(near[0] & near[1])
    if not len(hit):
        return []
    # cells that touch belong together
    key = {tuple(q): i for i, q in enumerate(hit.tolist())}
    f, t = [], []
    for i, (x, y, z) in enumerate(hit.tolist()):
        for dx, dy, dz in _HALF:
            j = key.get((x + dx, y + dy, z + dz))
            if j is not None:
                f.append(i)
                t.append(j)
    lab = labels(len(hit), np.array(f, int), np.array(t, int))
    boxes = []
    for q in range(lab.max() + 1):
        h = hit[lab == q]
        boxes.append((lo + h.min(0) * cell - pad, lo + (h.max(0) + 1) * cell + pad))
    return _merged(boxes)


_HALF = [(x, y, z) for x in (0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) > (0, 0, 0)]


def _merged(boxes: list) -> list:
    """Boxes that overlap as one."""
    out = [(np.array(a), np.array(b)) for a, b in boxes]
    k = 0
    while k < len(out):
        for i in range(k + 1, len(out)):
            if (out[k][0] < out[i][1]).all() and (out[k][1] > out[i][0]).all():
                out[k] = (np.minimum(out[k][0], out[i][0]), np.maximum(out[k][1], out[i][1]))
                del out[i]
                k = -1
                break
        k += 1
    return out


def bridge(A, B, h: float):
    """What closes a gap of up to ``h`` between A and B: the room within h of both."""
    out = []
    for lo, hi in spots(A, B, h):
        a, b = cut_to(A, lo, hi), cut_to(B, lo, hi)
        if a.is_empty() or b.is_empty() or a.min_gap(b, 1.8 * h) >= 1.8 * h:
            continue
        w = swell(a, h) ^ swell(b, h)
        if not w.is_empty():
            out.append(w)
    return union(out)


def shared(A, B) -> float:
    """The volume two bodies have in common."""
    a, b = box_of(A)
    c, d = box_of(B)
    if (a >= d).any() or (c >= b).any():
        return 0.0
    v = A ^ B
    return 0.0 if v.is_empty() else v.volume()


def contact(A, B, h: float) -> float:
    """How well two bodies hold together, about mm²: what they share, or what lies within ``h`` of both."""
    v = shared(A, B)
    if v > 0.2:                                               # (quick: most parts of a machine run into one another)
        return v / (2 * h)
    if A.num_tri() > B.num_tri():
        A, B = B, A
    out = 0.0
    for lo, hi in spots(A, B, h):                             # only the simpler one is made bigger: enough to compare by
        a, b = cut_to(A, lo, hi), cut_to(B, lo, hi)
        if a.is_empty() or b.is_empty() or a.min_gap(b, 1.8 * h) >= 1.8 * h:
            continue
        w = swell(a, 1.8 * h) ^ b
        out += 0.0 if w.is_empty() else w.volume()
    return out / (2 * h)


def pocket(B, A, gap: float):
    """What a pocket for B takes from A: B where it comes near A, one gap wider."""
    out = []
    for lo, hi in spots(A, B, gap):
        b, a = cut_to(B, lo, hi), cut_to(A, lo, hi)
        if not b.is_empty() and not a.is_empty() and a.min_gap(b, 1.8 * gap) < 1.8 * gap:
            out.append(swell(b, gap))
    return union(out)


# ---- from parts to pieces ------------------------------------------------------------------------------------------

def key_of(it: Item, how: str) -> str:
    return it.group if how == GROUP else it.assembly if how == ASSEMBLY else ""


def _split(m) -> list:
    cs = [c for c in m.decompose() if c.volume() > 0.02]
    return [c for c in cs if 2 * c.volume() > 0.06 * c.surface_area()]


def _heaps(its: list) -> list:
    """The parts in heaps whose boxes touch: what lies apart is worked out apart."""
    if len(its) < 50:
        return [its]
    b = [box_of(i.solid) for i in its]
    at = np.array(list(near_boxes(np.array([q[0] for q in b]), np.array([q[1] for q in b]), 0.01)), int).reshape(-1, 2)
    out: dict = {}
    for i, k in zip(its, labels(len(its), at[:, 0], at[:, 1])):
        out.setdefault(int(k), []).append(i)
    return list(out.values())


def gather(items: list, extras: list, how: str, reach: float, say, notes: list, reserve=None) -> list:
    """The parts of one body as pieces: joined by key, bridged, small ones given to their neighbours."""
    body = items[0].body
    keys: dict = {}
    for it in items:
        keys.setdefault(key_of(it, how), []).append(it)
    clear = union([e.clear for e in extras if e.clear is not None and not e.clear.is_empty()])
    pieces: list = []
    for key, its in keys.items():
        comps = []
        for some in _heaps(its):                              # (taking one body with 10,000 loose bits apart takes minutes)
            whole = union([i.solid for i in some])
            comps += _split(whole if clear.is_empty() else whole - clear)
        lo = np.array([box_of(c)[0] for c in comps]).reshape(-1, 3)
        hi = np.array([box_of(c)[1] for c in comps]).reshape(-1, 3)
        if len(comps) > 1:                                    # nearly touching parts of one key: bridged
            f, t = [], []
            add = []
            for i, j in near_boxes(lo, hi, reach):
                b = bridge(comps[i], comps[j], reach)
                if not b.is_empty() and b.volume() > 1e-4:
                    b = b - clear if not clear.is_empty() else b
                    add.append((i, b))
                    f.append(i)
                    t.append(j)
            if f:
                lab = labels(len(comps), np.array(f), np.array(t))
                groups: dict = {}
                for i, c in enumerate(comps):
                    groups.setdefault(int(lab[i]), []).append(c)
                for i, b in add:
                    groups[int(lab[i])].append(b)
                comps = []
                for g in groups.values():
                    comps += _split(union(g)) if len(g) > 1 else g
        boxes = [box_of(i.solid) for i in its]
        ilo, ihi = np.array([b[0] for b in boxes]), np.array([b[1] for b in boxes])
        comps.sort(key=lambda c: -c.volume())
        for c in comps:
            a, b = box_of(c)
            inside = ((ilo >= a - 0.3) & (ihi <= b + 0.3)).all(1) if len(comps) > 1 else np.ones(len(its), bool)
            cols: dict = {}
            for k in np.nonzero(inside)[0]:
                cols[its[k].colour] = cols.get(its[k].colour, 0.0) + its[k].solid.volume()
            colour = max(cols, key=cols.get) if cols else its[0].colour
            names: dict = {}
            for k in np.nonzero(inside)[0]:
                nm = its[k].label or key or "Model"
                names[nm] = names.get(nm, 0.0) + its[k].solid.volume()
            pieces.append(Piece(max(names, key=names.get) if names else its[0].label or key or "Model", c, body, key, colour, [its[k].name for k in np.nonzero(inside)[0]]))
    # each joint's eyes: to the piece they sit on
    for e in extras:
        if e.add is None or e.add.is_empty() or not pieces:
            continue
        ea, eb = box_of(e.add)
        best, most = None, -1.0
        for p in pieces:
            a, b = box_of(p.solid)
            if (a > eb + 0.5).any() or (b < ea - 0.5).any():
                continue
            v = (p.solid ^ e.add)
            v = (0.0 if v.is_empty() else v.volume()) + 1e-6 * p.solid.volume() + 0.3 * contact(p.solid, e.add, 0.1)
            if v > most:
                best, most = p, v
        best = best or max(pieces, key=lambda p: p.solid.volume())
        for p in pieces:
            if p is not best:
                p.solid = p.solid - e.add
        best.solid = best.solid + e.add
        best.lies.append((e.name, tuple(e.lie), e))
    if any(e.add is not None and not e.add.is_empty() for e in extras):
        pieces = [q for p in pieces for q in _again(p)]
    return _small_ones(pieces, reach, notes, clear)


def _again(p: Piece) -> list:
    """A piece that fell apart: its bits as pieces of their own."""
    comps = _split(p.solid)
    if len(comps) < 2:
        return [p] if comps else []
    comps.sort(key=lambda c: -c.volume())
    out = []
    for c in comps:
        q = Piece(p.name, c, p.body, p.key, p.colour, list(p.parts))
        for lie in p.lies:
            e = lie[2]
            v = e.add ^ c
            if not v.is_empty() and v.volume() > 0.4 * e.add.volume():
                q.lies.append(lie)
        out.append(q)
    return out


def _small_ones(pieces: list, reach: float, notes: list, clear) -> list:
    """Small pieces go to the neighbour they touch most; crumbs that touch nothing are left out."""
    pieces = sorted(pieces, key=lambda p: -p.solid.volume())
    if len(pieces) < 2:
        return pieces
    boxes = [box_of(p.solid) for p in pieces]
    size = np.array([np.sort(b[1] - b[0]) for b in boxes])     # 9 x 1.5 x 1.5 mm is a crumb too: nobody glues that
    limit = SMALL
    while True:
        keep = [p for p, s in zip(pieces, size) if s[2] >= limit and (s[1] >= 3.0 or s[2] >= 3 * limit and s[1] >= 1.6) or p.lies]
        if len(keep) <= MOST:
            break
        limit *= 1.25
    if limit > SMALL:
        notes.append(("joined", "Pieces", f"more than {MOST} pieces to glue: everything under {limit:.0f} mm is printed in one with "
                                          "its neighbour"))
    if not keep:
        keep = [pieces[0]]
    small = [p for p in pieces if not any(p is k for k in keep)]
    lost: dict = {}
    joined: dict = {}
    todo = small
    for round_ in range(4):
        if not todo:
            break
        lo, hi = np.array([box_of(p.solid)[0] for p in keep]), np.array([box_of(p.solid)[1] for p in keep])
        gain: dict = {}
        rest = []
        for s in todo:
            a, b = box_of(s.solid)
            near = np.nonzero(((lo <= b + reach) & (hi >= a - reach)).all(1))[0]
            best, most, br = None, 0.0, None
            for k in near:                                     # what it runs into (quick) …
                v = shared(keep[k].solid, s.solid)
                if v > max(most, 0.2):
                    best, most = int(k), v
            for k in near if best is None else ():             # … else what it nearly touches
                m = bridge(keep[k].solid, s.solid, reach)
                v = 0.0 if m.is_empty() else m.volume()
                if v > most:
                    best, most, br = int(k), v, m
            if best is None:
                rest.append(s)
                continue
            gain.setdefault(best, []).append((s, br))
        for k, got in gain.items():
            br = [b if clear.is_empty() else b - clear for _s, b in got if b is not None]
            keep[k].solid = union([keep[k].solid] + [s.solid for s, _b in got] + br)
            for s, _b in got:
                keep[k].parts += s.parts
                if s.key != keep[k].key:
                    joined.setdefault((s.name, keep[k].name), []).append(s)
        if len(rest) == len(todo):
            break
        todo = rest
    else:
        todo = []
    for s in todo:
        c, d = box_of(s.solid)
        if (d - c).max() >= SMALL:
            keep.append(s)                                     # small only beside so many others
        else:
            lost.setdefault(s.name, []).append(s)
    for (a, b), got in joined.items():
        notes.append(("joined", a, f"{len(got)} small piece{'s' if len(got) > 1 else ''} of {a} (under {limit:.0f} mm) "
                                   f"printed in one with {b}"))
    for a, got in lost.items():
        names = sorted({n for s in got for n in s.parts})
        notes.append(("lost", a, f"{len(got)} loose bit{'s' if len(got) > 1 else ''} of {a} under {SMALL:.0f} mm that "
                                 f"touch nothing: left out" + (f" ({', '.join(names[:4])}{' …' if len(names) > 4 else ''})"
                                                               if names else "")))
    return keep


# ---- how they fit --------------------------------------------------------------------------------------------------

def _points(m, most: int) -> np.ndarray:
    V, _T = as_mesh(m)
    return V if len(V) <= most else V[np.linspace(0, len(V) - 1, most).astype(int)]


def way_in(B, others: list, far: float = 2000.0) -> tuple | None:
    """A direction to pull B straight out of the others, or None."""
    if not others:
        return WAYS[0]
    P = _points(B, 500)
    b0, b1 = box_of(B)
    qs = [(_points(o, 500), o) for o in others]
    for w in WAYS:
        d = np.array(w, float)
        ok = True
        for Q, o in qs:
            o0, o1 = box_of(o)
            k = int(np.argmax(np.abs(d)))
            side = [i for i in range(3) if i != k]
            if any(o1[i] < b0[i] or o0[i] > b1[i] for i in side):
                continue
            for p in P:
                if o.ray_cast(tuple(p), tuple(p + d * far)):
                    ok = False
                    break
            if ok:
                for q in Q[((Q[:, side] >= b0[side]) & (Q[:, side] <= b1[side])).all(1)]:
                    if B.ray_cast(tuple(q), tuple(q - d * far)):
                        ok = False
                        break
            if not ok:
                break
        if ok:
            return w
    return None


CRUMB = 10.0                       # mm³: a cube of 2.2 mm


def _whole(m, share: float = 0.06) -> bool:
    """Still one piece (bits under ``share`` of it do not count, as long as they are crumbs: an arm with a joint's tongue was
    2.4 % of its body and went without a word, task 1010)."""
    c = m.decompose()
    if len(c) < 2:
        return not m.is_empty()
    v = sorted((x.volume() for x in c), reverse=True)
    return sum(v[1:]) < min(share * v[0], CRUMB)


def _still(q, r, pk) -> bool:
    """``_whole(r)`` for r = q - pk, looked at round the cut only when that is enough (a big body, a small pocket)."""
    if q.num_tri() < 3000 or pk.is_empty():
        return _whole(r)
    lo, hi = box_of(pk)
    before, after = cut_to(q, lo - 1.5, hi + 1.5), cut_to(r, lo - 1.5, hi + 1.5)
    if not after.is_empty() and len(after.decompose()) == len(before.decompose()):
        return True
    return _whole(r)


def _main(m):
    c = m.decompose()
    return m if len(c) < 2 else max(c, key=lambda x: x.volume())


def film(r, pk, wall: float) -> tuple:
    """(mm² of what a pocket ``pk`` leaves of ``r`` that is thinner than 0.6 x the wall, the directions it is thin in)."""
    V, T = mesh_of(pk)
    area = normals(V, T)[1]
    P, rows = _points_on(V, T, np.arange(len(T)), int(min(240, max(40, area.sum()))))
    N = normals(V, T)[0][rows]
    lo, hi = box_of(r)
    ok = ((P > lo - wall) & (P < hi + wall)).all(1)
    each = float(area.sum()) / max(1, len(P))
    cast, thin, ways = r.ray_cast, 0.0, []
    for p, n in zip(P[ok], N[ok]):
        hit = cast(tuple(p + 0.004 * n), tuple(p + 0.6 * wall * n))
        if hit and hit[0].normal[0] * n[0] + hit[0].normal[1] * n[1] + hit[0].normal[2] * n[2] > 0.3:
            thin += each
            ways.append(n)
    if not ways:
        return 0.0, []
    k = np.unique(np.round(np.array(ways) * 2).astype(int), axis=0) / 2.0
    return thin, [w / max(np.linalg.norm(w), 1e-9) for w in k[:4]]


def _wider(pk, ways: list, wall: float):
    """The pocket carried on through where it would leave a film."""
    return union([pk] + [pk.translate(tuple(0.75 * wall * np.asarray(w))) for w in ways])


FILM = 1.5                         # mm² of film nobody minds


def _beside(q, a, b, reach: float):
    """The bit of a big body round the box a … b: many looks at it are quick then."""
    return q if q.num_tri() < 3000 else cut_to(q, a - 4 * reach - 1.0, b + 4 * reach + 1.0)


def _seat(q, own, gap: float, wall: float, by=None) -> tuple | None:
    """How ``own`` sits in or on ``q``: (what q becomes, what own becomes, a film stays), or None: they cannot be parted.
    ``by`` = the bit of q round it (``_beside``)."""
    by = q if by is None else by
    pk = pocket(own, by, gap)
    if pk.is_empty():
        return q, own, False
    r = q - pk
    good = _still(q, r, pk)
    thin, ways = film(r, pk, wall) if good else (0.0, [])
    if good and thin <= FILM:
        return r, own, False
    back = pocket(by, own, gap)                                # the other way round: the small one gives way and sits flat on it
    o = own - back
    ways_out = [(thin, r, own)] if good else []                # what can be done: the thin spots it leaves, the two bodies

    def fine(x):
        return _whole(x) and _main(x).volume() > 0.6 * own.volume()
    if fine(o):
        t2, w2 = film(o, back, wall)
        if t2 <= FILM:
            return q, _main(o), False
        ways_out.append((t2, q, _main(o)))
        cut = _wider(back, w2, wall)                           # its thin floor goes: it stands on its walls
        o2 = own - cut
        if fine(o2):
            t2 = film(o2, cut, wall)[0]
            if t2 <= FILM:
                return q, _main(o2), False
            ways_out.append((t2, q, _main(o2)))
    if good:
        cut = _wider(pk, ways, wall)
        r2 = q - cut
        if _still(q, r2, cut):
            ways_out.append((film(r2, cut, wall)[0], r2, own))
    if not ways_out:
        return None
    t, a, b = min(ways_out, key=lambda e: e[0])
    return a, b, t > FILM


HOLD = 2.5                         # mm: a piece this near its neighbour is held by a small bridge


def fit(pieces: list, gap: float, reach: float, notes: list, say=None, wall: float = 0.8) -> list:
    """Pockets where pieces of one body meet, biggest first; a piece that cannot be put in is joined to its neighbour, one
    that touches nothing gets a small bridge or is named."""
    order = sorted(pieces, key=lambda p: -p.solid.volume())
    done: list = []
    ties: list = []                                            # who holds whom, by number in ``order``
    num = {id(p): i for i, p in enumerate(order)}
    for n, p in enumerate(order):
        if say:
            say(n / len(order))
        a, b = box_of(p.solid)
        near = []
        for q in done:
            c, d = box_of(q.solid)
            if (c <= b + reach).all() and (d >= a - reach).all():
                by = _beside(q.solid, a, b, max(reach, gap))
                t = 0.0 if by.is_empty() else contact(by, p.solid, max(reach, 0.05))
                if t > 0:
                    near.append((t, q, by))
        near.sort(key=lambda e: -e[0])
        ties += [(num[id(q)], n) for _t, q, _by in near]
        if not near:
            done.append(p)
            continue
        new, own, bad, thin = [], p.solid, False, False
        for _t, q, by in near:
            got = _seat(q.solid, own, gap, wall, by)
            if got is None:
                bad = True
                break
            r, own, t = got
            thin |= t
            new.append((q, r))
        way = None if bad else way_in(own, [r for _q, r in new])
        if way is None and not p.lies:
            q = near[0][1]
            by = near[0][2]                                    # (no bridge where they run well into one another)
            br = [] if shared(by, p.solid) > 3.0 else [bridge(by, p.solid, max(reach, 0.05))]
            q.solid = union([q.solid, p.solid] + br)
            q.parts += p.parts
            for _t, o, by in near[1:]:
                r = o.solid - pocket(p.solid, by, gap)
                o.solid = _main(r) if _whole(r) else o.solid
            notes.append(("joined", p.name, f"{p.name} is printed in one with {q.name}: it could not be put in afterwards"))
            continue
        for q, r in new:
            q.solid = _main(r)
        if thin:
            p.notes.append("sits on a spot thinner than the printer's wall: it may stay open there, the glue holds it")
        p.solid = own
        p.goal = near[0][1]
        p.way = way or ()
        if way is None:
            p.notes.append("has no straight way in: put it in place before the pieces round it are glued")
        done.append(p)
    _hold(order, done, ties, gap, notes)
    return done


def _hold(order: list, done: list, ties: list, gap: float, notes: list) -> None:
    """Pieces of one body that touch nothing of it: a small bridge to the nearest, or said in words."""
    if len(done) < 2:
        return
    e = np.array(ties, int).reshape(-1, 2)
    lab = labels(len(order), e[:, 0], e[:, 1])
    at = {id(p): i for i, p in enumerate(order)}
    held = [p for p in done if lab[at[id(p)]] == lab[at[id(done[0])]]]
    rest = [p for p in done if not any(p is q for q in held)]
    near = []                                                  # every gap measured once, the smallest first
    for p in rest:
        a, b = box_of(p.solid)
        for q in done:
            if lab[at[id(p)]] == lab[at[id(q)]] or any(q is r for r in rest) and at[id(q)] > at[id(p)]:
                continue
            c, d = box_of(q.solid)
            if (c <= b + HOLD).all() and (d >= a - HOLD).all():
                m = 2 * HOLD
                g = cut_to(q.solid, a - m, b + m)
                g = HOLD if g.is_empty() else g.min_gap(p.solid, HOLD)
                if g < HOLD:
                    near.append((g, at[id(p)], at[id(q)], p, q))
    near.sort(key=lambda e: e[:3])
    free = {int(lab[at[id(p)]]) for p in rest}
    while near:
        k = next((k for k, e in enumerate(near) if (int(lab[e[1]]) in free) != (int(lab[e[2]]) in free)), None)
        if k is None:
            break
        g, _i, _j, p, q = near.pop(k)
        if int(lab[at[id(p)]]) not in free:
            p, q = q, p
        b = bridge(p.solid, q.solid, 0.5 * g + 0.45)
        b = b if b.is_empty() else b - pocket(q.solid, b, 0.5 * gap)
        whole = p.solid + b
        if b.is_empty() or not _whole(whole):
            p.loose = True
        else:
            p.solid = _main(whole)
            p.goal = p.goal or q
            notes.append(("held", p.name, f"{p.name}: touches nothing on the machine ({g:.1f} mm away), a small bridge to {q.name} "
                                          "holds it"))
        free.discard(int(lab[at[id(p)]]))
    rest = [p for p in rest if int(lab[at[id(p)]]) in free]
    for p in rest:
        p.loose = True
    for p in done:
        if p.loose:
            notes.append(("loose", p.name, f"{p.name}: touches no other piece – nothing holds it. Glue a pin or a wire to it, or "
                                           "hide it and make the model again"))


def blocks(pieces: list, notes: list) -> list:
    """Eyes that would lie the wrong way round in their piece become blocks of their own (glued in a pocket)."""
    out = []
    for p in pieces:
        if not p.lies:
            out.append(p)
            continue
        want: dict = {}
        for name, lie, e in p.lies:
            k = next((k for k in want if abs(np.dot(k, lie)) > 0.97), None)
            want.setdefault(k if k is not None else tuple(lie), []).append((name, lie, e))
        if len(want) == 1 and _lies_well(p.solid, next(iter(want))):
            out.append(p)
            continue
        flat = lay(p.solid)[0]
        for k, got in list(want.items()):
            if abs(np.dot(k, flat)) > 0.97 or (len(want) > 1 and k == max(want, key=lambda q: len(want[q]))
                                               and _lies_well(p.solid, k) and not any(abs(np.dot(j, flat)) > 0.97 for j in want)):
                continue
            for name, lie, e in got:
                b = _block(p, e)
                if b is None:
                    p.notes.append(f"the eye of {name} is printed on its side: 4 walls and 100 % filling there")
                    continue
                solid, zone = b
                r = p.solid - zone
                if not _whole(r) or _main(r).volume() < 0.6 * p.solid.volume():
                    p.notes.append(f"the eye of {name} is printed on its side: 4 walls and 100 % filling there")
                    continue
                p.solid = _main(r)
                p.lies = [q for q in p.lies if q[2] is not e]
                eye = Piece(f"Eye of {name}", solid, p.body, p.key, p.colour, [], [(name, lie, e)])
                eye.goal = p
                out.append(eye)
        out.append(p)
    return out


def _lies_well(m, lie) -> bool:
    """Is there enough flat side to print it with this direction upright?"""
    a, b = box_of(m)
    size = np.sort(b - a)
    up = float(np.abs(np.asarray(lie)) @ (b - a))
    return up <= size[1] * 1.6 + 1e-6


def _block(p: Piece, e: Extra):
    """The joint's eyes with a stub of the piece round their root: (the block, what it takes from the piece)."""
    a, b = box_of(e.add)
    m = bridge(p.solid - e.add, e.add, 0.3)
    if m.is_empty():
        return None
    c, d = box_of(m)
    grow = np.full(3, 1.2)
    k = int(np.argmin(d - c))                                 # the root is thin across the face it sits on
    lo, hi = c - grow, d + grow
    mid = (box_of(p.solid)[0] + box_of(p.solid)[1]) / 2
    if (a + b)[k] / 2 > (c + d)[k] / 2:
        lo[k] = c[k] - 5.0
    else:
        hi[k] = d[k] + 5.0
    del mid
    stub = cut_to(p.solid, lo, hi)
    block = _main(union([e.add ^ p.solid, stub]))
    if (block ^ e.add).is_empty() or stub.is_empty():
        return None
    return block, block


# ---- too long for the printer --------------------------------------------------------------------------------------

def stood(size, spaces) -> bool:
    """Does a box of this size go on the bed with its z up? ``spaces`` = the rooms the bed has, (x, y, z) each. Nothing
    slender is stood on its end."""
    x, y, z = (float(v) for v in size)
    return any(z <= c + 1e-6 and (x <= a + 1e-6 and y <= b + 1e-6 or x <= b + 1e-6 and y <= a + 1e-6) for a, b, c in spaces) \
        and z <= max(8.0 * min(x, y), 30.0)


def fits(size, spaces) -> bool:
    x, y, z = size
    return stood((x, y, z), spaces) or stood((y, z, x), spaces) or stood((x, z, y), spaces)


def cut_to_space(p: Piece, space, gap: float, notes: list, deep: int = 0) -> tuple:
    """(pieces, dowels) – cut across where the piece is longer than the printer, dowel holes on both sides."""
    a, b = box_of(p.solid)
    if fits(b - a, space) or deep > 7:
        return [p], []
    k = int(np.argmax(b - a))
    most = max(max(q) for q in space)
    n = max(2, math.ceil((b - a)[k] / most))
    want = a[k] + (b - a)[k] / n if n > 2 else (a[k] + b[k]) / 2
    keep_off = [box_of(e.add) for _n, _l, e in p.lies if e.add is not None]
    best = None
    axis = np.eye(3)[k]
    for s in np.linspace(-0.12, 0.12, 13) * (b - a)[k]:
        z = want + s
        if any(c[k] - 2 < z < d[k] + 2 for c, d in keep_off) or z - a[k] > most:
            continue
        cs = _section(p.solid, k, z)
        if cs.is_empty():
            continue
        score = (len(cs.to_polygons()), -cs.area(), abs(s))
        if best is None or score < best[0]:
            best = (score, z, cs)
    if best is None:
        best = ((), want, _section(p.solid, k, want))
    _s, z, cs = best
    one, two = p.solid.split_by_plane(tuple(axis), z)
    holes, dowels = _dowels(one, two, cs, k, z, gap)
    out = []
    many = []
    for half in (two, one):
        if holes:
            half = half - union(holes)
        for c in sorted(_split(half), key=lambda c: -c.volume()):
            q = Piece(p.name, c, p.body, p.key, p.colour, list(p.parts))
            q.lies = [x for x in p.lies if x[2].add is not None and not (x[2].add ^ c).is_empty()
                      and (x[2].add ^ c).volume() > 0.4 * x[2].add.volume()]
            q.notes, q.goal, q.way = list(p.notes), p.goal, p.way
            many.append(q)
    if not dowels:
        many[0].notes.append("no room for a dowel at the cut: glue it flat on a straight edge")
    for q in many:
        x, d = cut_to_space(q, space, gap, notes, deep + 1)
        out += x
        dowels += d
    return out, dowels


def _section(m, k: int, z: float):
    """The cut across axis ``k`` at ``z``, as (u, v) = the other two axes in order."""
    M = _look(k)
    return moved(m, M).slice(z)


def _look(k: int) -> np.ndarray:
    """A turn that puts axis k along z: (x, y, z)new = (k+1, k+2, k)."""
    M = np.zeros((4, 4))
    M[0, (k + 1) % 3] = M[1, (k + 2) % 3] = M[2, k] = M[3, 3] = 1.0
    return M


def _dowels(one, two, cs, k: int, z: float, gap: float) -> tuple:
    a, b = cs.bounds()[:2], cs.bounds()[2:]
    u, v = np.meshgrid(np.linspace(a[0], b[0], 41), np.linspace(a[1], b[1], 41))
    G = np.stack([u.ravel(), v.ravel()], 1)
    polys = [np.asarray(q) for q in cs.to_polygons()]
    inside = np.zeros(len(G), bool)
    far = np.full(len(G), np.inf)
    for q in polys:
        r = np.roll(q, -1, axis=0)
        for s, t in zip(q, r):
            c = (s[1] > G[:, 1]) != (t[1] > G[:, 1])
            if t[1] != s[1]:
                inside ^= c & (G[:, 0] < (t[0] - s[0]) * (G[:, 1] - s[1]) / (t[1] - s[1]) + s[0])
            e = t - s
            w = np.clip(((G - s) @ e) / max(1e-12, e @ e), 0, 1)
            far = np.minimum(far, np.linalg.norm(G - s - w[:, None] * e, axis=1))
    far = np.where(inside, far, 0.0)
    back = np.linalg.inv(_look(k))
    for d in (6.0, 4.0, 3.0, 1.75):
        deep = max(3.0, 1.5 * d)
        R = d / 2 + gap / 2
        ok = np.nonzero(far >= R + 0.8)[0]
        found = []
        mid = G[ok].mean(0) if len(ok) else None
        for order in (np.argsort(-far[ok]), np.argsort(-np.linalg.norm(G[ok] - mid, axis=1)) if len(ok) else ()):
            got = []                                            # (from the edges in when the middle leaves room for one only)
            for i in ok[order][:400] if len(ok) else ():
                c = G[i]
                if got and min(np.linalg.norm(c - f) for f in got) < max(3 * d, 0.35 * np.linalg.norm(np.subtract(b, a))):
                    continue
                q = (back @ np.array([c[0], c[1], z, 1.0]))[:3]
                n = np.eye(3)[k]
                if all(_free_depth(m, q, n * s, deep + 0.8) for m, s in ((two, -1), (one, 1))):
                    got.append(c)
                if len(got) == 2:
                    break
            found = got if len(got) > len(found) else found
            if len(found) == 2:
                break
        if found:
            holes = [moved(_mf().Manifold.cylinder(2 * deep, R, R, 32, True).translate((c[0], c[1], z)), back) for c in found]
            return holes, [(d, 2 * deep - 0.6)] * len(found)
    return [], []


def _free_depth(m, q, d, deep: float) -> bool:
    """Is there material all the way from q along d?"""
    hits = m.ray_cast(tuple(q + d * 0.05), tuple(q + d * deep))
    return not hits


# ---- how a piece lies ----------------------------------------------------------------------------------------------

def lay(m, lies=(), space=None) -> tuple:
    """(the direction that goes up, score): most flat area on the bed, few overhangs, low; ``lies`` = directions that
    must stand upright when there are any."""
    V, T = as_mesh(m)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    A = np.linalg.norm(n, axis=1)
    ok = A > 1e-9
    n, A, C = n[ok] / A[ok, None], A[ok] / 2, V[T[ok]].mean(1)
    cand = [np.array(w, float) for w in WAYS]
    key = np.round(n * 20).astype(int)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    area = np.bincount(inv.ravel(), A)
    for i in np.argsort(-area)[:14]:
        s = (n[inv.ravel() == i] * A[inv.ravel() == i, None]).sum(0)
        s /= np.linalg.norm(s)
        if all(s @ -c < 0.9995 for c in cand):
            cand.append(-s)
    if len(lies):
        cand = [np.asarray(lie, float) * s for lie in lies for s in (1, -1)]
    best = None
    for c in cand:
        h = V @ c
        lo, hi = h.min(), h.max()
        down = n @ c
        on_bed = float(A[(down < -0.999) & (C @ c < lo + 0.05)].sum())
        over = float(A[(down < -0.75) & (C @ c >= lo + 0.05)].sum())
        score = on_bed - 0.5 * over - 0.3 * (hi - lo) * math.sqrt(max(A.sum(), 1e-9)) * 0.2
        if space is not None:
            M = turn_up(c)
            q = V @ M[:3, :3].T
            s = q.max(0) - q.min(0)
            if not stood(s, space):
                score -= 1e9
        if best is None or score > best[1] + 1e-9:
            best = (c, score)
    return best


def turn_up(c) -> np.ndarray:
    """The turn that puts direction ``c`` up; the longest other axis stays as straight as it was."""
    c = np.asarray(c, float)
    x = np.eye(3)[int(np.argmin(np.abs(c)))]
    return np.linalg.inv(frame((0, 0, 0), c, x))


@dataclass
class Bed:
    space: tuple                                      # x, y, z
    keep_off: tuple = ()                              # (x0, y0, x1, y1) the maker keeps free
    margin: float = 3.0
    apart: float = 3.0


def ground(m, up, layer: float = 0.1) -> float:
    """mm² of the first layer when ``up`` points up."""
    q = moved(m, turn_up(up))
    return q.slice(box_of(q)[0][2] + layer).area()


STAND = 20.0                                          # mm² of first layer that hold a piece down by itself


def lay_down(p, space) -> tuple:
    """``lay`` for a piece: an eye upright, unless the piece would then stand on next to nothing (task 1010)."""
    ways = [q[1] for q in p.lies]
    up, score = lay(p.solid, ways, space)
    if score < -1e8 and ways:
        p.notes.append("too long for the printer with its eyes upright: print it with 4 walls")
        up, score = lay(p.solid, (), space)
    on = ground(p.solid, up)
    if on < STAND:
        got = max(((ground(p.solid, c), n, c) for n, c in enumerate(beds_of(p.solid, space))), default=(0.0, 0, up),
                  key=lambda e: e[:2])
        if got[0] > 2.0 * on and got[0] - on > 3.0:
            up = got[2]
            if ways and score > -1e8:
                p.notes.append("laid on its broad side to hold on the bed: print it with 4 walls, its eye is weaker so")
            on = got[0]
    a, b = box_of(moved(p.solid, turn_up(up)))
    if on < STAND and on < 0.5 * float((b - a)[:2].prod()) or (b - a)[2] > 8 * math.sqrt(max(on, 1e-6)):
        p.notes.append(f"only {on:.0f} mm² of it touch the bed: print it with a brim")
    return up, score


def beds_of(m, space) -> list:
    """The directions that could point up: every big flat face down, and the plain ones; only what the printer has room for."""
    V, T = as_mesh(m)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    A = np.linalg.norm(n, axis=1)
    n, A = n[A > 1e-9] / A[A > 1e-9, None], A[A > 1e-9]
    u, inv = np.unique(np.round(n * 20).astype(int), axis=0, return_inverse=True)
    area = np.bincount(inv.ravel(), A)
    cand = [np.array(w, float) for w in WAYS]
    for i in np.argsort(-area)[:8]:
        s = (n[inv.ravel() == i] * A[inv.ravel() == i, None]).sum(0)
        cand.append(-s / np.linalg.norm(s))
    out = []
    for c in cand:
        q = V @ turn_up(c)[:3, :3].T
        if space is None or stood(q.max(0) - q.min(0), space):
            out.append(c)
    return out


def ceilings(m) -> list:
    """[(height, mm across)] of the flat undersides of a piece as it lies: what a printer has to bridge or support."""
    V, T = as_mesh(m)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    A = np.linalg.norm(n, axis=1)
    low = V[:, 2].min()
    z = V[T][:, :, 2].mean(1)
    f = (A > 1e-9) & (n[:, 2] < -0.98 * A) & (z > low + 0.3)
    if not f.any():
        return []
    mf = _mf()
    out = []
    at = np.round(z[f] / 0.2).astype(int)
    for k in np.unique(at):
        P = V[T[f][at == k]][:, ::-1, :2]                      # (seen from below they turn the other way round)
        c = mf.CrossSection([q for q in P], mf.FillRule.NonZero)
        d = 0.0
        for w in (8.0, 12.0, 16.0, 24.0, 32.0, 48.0, 64.0, 96.0):
            if c.offset(-w / 2, mf.JoinType.Miter, 2.0).is_empty():
                break
            d = w
        if d:
            out.append((k * 0.2 - low, d))
    return out


def room(bed: Bed, cell: float = 2.0) -> list:
    """How big one piece may be: [(x, y, z)] – the whole bed below the corners the maker keeps free, or beside them. In
    whole cells of ``pack``, so what fits here finds its place there."""
    e = 2 * cell * math.ceil(bed.margin / cell)
    x, y, z = bed.space[0] // cell * cell - e, bed.space[1] // cell * cell - e, bed.space[2] - 1.0
    if not bed.keep_off:
        return [(x, y, z)]
    m = e / 2
    x0, y0 = (min(q[i] for q in bed.keep_off) // cell * cell - m for i in (0, 1))
    x1, y1 = (math.ceil(max(q[i] for q in bed.keep_off) / cell) * cell + m for i in (2, 3))
    out = [(max(x0 - m, x + m - x1), y, z), (x, max(y0 - m, y + m - y1), z)]
    return [q for q in out if min(q) > 0] or [(x, y, z)]


def pack(pieces: list, bed: Bed, cell: float = 2.0) -> int:
    """Places on the beds (``turn``, ``plate``), biggest first. Returns the number of beds."""
    nx, ny = int(bed.space[0] // cell), int(bed.space[1] // cell)
    beds: list = []

    def fresh():
        m = np.zeros((nx, ny), bool)
        e = int(math.ceil(bed.margin / cell))
        m[:e] = m[nx - e:] = True
        m[:, :e] = m[:, ny - e:] = True
        for x0, y0, x1, y1 in bed.keep_off:
            m[max(0, int(x0 // cell) - e):int(math.ceil(x1 / cell)) + e, max(0, int(y0 // cell) - e):int(math.ceil(y1 / cell)) + e] = True
        return m
    todo = []
    for p in pieces:
        up, _score = lay_down(p, room(bed))
        M = turn_up(up)
        q = moved(p.solid, M)
        a, b = box_of(q)
        todo.append((p, M, a, b))
    todo.sort(key=lambda t: -(t[3] - t[2])[:2].prod())
    for p, M, a, b in todo:
        w, h = (b - a)[:2]
        spin = [np.eye(4), np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])]
        put = None
        for k in range(len(beds) + 1):
            if k == len(beds):
                beds.append(fresh())
            for s, (sx, sy) in zip(spin, ((w, h), (h, w))):
                cx, cy = math.ceil(sx / cell), math.ceil(sy / cell)
                if cx > nx or cy > ny:
                    continue
                I = np.zeros((nx + 1, ny + 1), int)
                I[1:, 1:] = beds[k].cumsum(0).cumsum(1)
                busy = I[cx:, cy:] - I[:-cx, cy:] - I[cx:, :-cy] + I[:-cx, :-cy]
                free = np.argwhere(busy == 0)
                if len(free):
                    f = free[np.argmin(free.sum(1) * 1000 + free[:, 1])]
                    put = (k, s, f, cx, cy, sx, sy)
                    break
            if put or k > len(beds) + 1:
                break
        if put is None:                                       # cannot happen after cut_to_space; said when it does
            p.notes.append("does not fit on the bed")
            put = (len(beds) - 1, spin[0], np.array([0, 0]), 1, 1, w, h)
        k, s, f, cx, cy, sx, sy = put
        # Reserve the gap around a placed piece. A single piece can still fill room(bed).
        pad = math.ceil(bed.apart / cell)
        beds[k][max(0, f[0] - pad):f[0] + cx + pad, max(0, f[1] - pad):f[1] + cy + pad] = True
        S = s @ M
        a, _b = box_of(moved(p.solid, S))
        x = f * cell + (np.array([cx, cy]) * cell - (sx, sy)) / 2
        S = np.array(S)
        S[:3, 3] += np.array([x[0] - a[0], x[1] - a[1], -a[2]])
        p.turn, p.plate = S, k
    return len(beds)


# ---- all of it for the whole model ---------------------------------------------------------------------------------

def build(items: list, extras: list, how: str, space, gap: float, reach: float, say=None, notes=None, wall: float = 0.8) -> tuple:
    """(pieces, dowels, notes) for all bodies; ``space`` = the largest pieces (``room``)."""
    notes = [] if notes is None else notes
    say = say or (lambda share, text="": None)
    bodies: dict = {}
    for it in items:
        bodies.setdefault(it.body, []).append(it)
    pieces, dowels = [], []
    for n, (b, its) in enumerate(sorted(bodies.items())):
        say(n / len(bodies), "Joining the parts of each piece")
        ex = [e for e in extras if e.body == b]
        got = gather(its, ex, how, reach, say, notes)
        got = blocks(got, notes)
        got = fit(got, gap, reach, notes, lambda s: say((n + s) / len(bodies), "Fitting the pieces to each other"), wall)
        holes = [e.holes for e in ex if e.holes is not None and not e.holes.is_empty()]
        if holes:
            h = union(holes)
            for p in got:
                p.solid = _main(p.solid - h) if _whole(p.solid - h, 0.02) else p.solid - h
        for p in got:
            x, d = cut_to_space(p, space, gap, notes)
            if len(x) > 1:
                p.became = x
            pieces += x
            dowels += d
    own_names(pieces)
    pieces.sort(key=lambda p: (p.body, -p.solid.volume()))
    return pieces, dowels, notes


def own_names(pieces: list) -> None:
    """Every piece a name of its own (capitals do not count: Windows takes them for one file)."""
    names: dict = {}
    for p in pieces:
        names.setdefault(p.name.lower(), []).append(p)
    used = {n for n, ps in names.items() if len(ps) == 1}
    for ps in names.values():
        i = 0
        for p in ps if len(ps) > 1 else ():
            i += 1
            while f"{p.name} {i}".lower() in used:
                i += 1
            p.name = f"{p.name} {i}"
            used.add(p.name.lower())


def clean(pieces: list, crumb: float = 0.6) -> list:
    """Each piece one body: crumbs a cut left go, a bigger bit becomes a piece of its own."""
    out = []
    for p in pieces:
        kept = []
        for body, m in p.sides or [(p.body, p.solid)]:
            every = m.decompose()
            cs = sorted((c for c in every if c.volume() > 0), key=lambda c: -c.volume())
            if len(every) > 1 and cs:                          # (a hollow nobody can reach is a body turned inside out: filled)
                m = cs[0]
            for c in cs[1:]:
                a, b = box_of(c)
                if c.volume() > crumb and np.sort(b - a)[1] > 0.8:
                    out.append(Piece(p.name, c, body, p.key, p.colour, [], goal=p, loose=True))
            kept.append((body, m))
        if p.sides:
            p.sides = kept
        p.solid = kept[0][1] if len(kept) == 1 else _mf().Manifold.compose([m for _b, m in kept])
        out.append(p)
    return out


def number(pieces: list) -> None:
    """1, 2, 3 … in the order they are put together, and "glue onto 3. Frame" in the same numbers."""
    for i, p in enumerate(pieces, 1):
        p.order = i
    for p in pieces:
        names = []
        for g, side in [(p.goal, "the side that stays" if p.also else "")] + p.also:
            while g is not None and g.became:
                a, b = box_of(p.solid)
                mid = (a + b) / 2
                g = min(g.became, key=lambda q: np.linalg.norm(np.clip(mid, *box_of(q.solid)) - mid))
            if g is not None and g is not p:
                names.append(f"{g.order}. {g.name}" + (f" ({side})" if side else ""))
        p.into = " and ".join(names)
