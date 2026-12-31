"""Exploded views (task 0480c, study 0480): the plan – where each piece of an exploded view goes – in plain Python.

No Blender here: ``blender/xviews.py`` turns the model's objects into a tree of ``Node`` (the CAD structure: each node's
rest place in its parent's frame and the box of its own geometry) and applies the answer. Everything is in metres.

**An offset is a translation in the piece's parent's frame** (its CAD parent – the sub-assembly it sits in). A piece's
local matrix at a slider position ``shown`` (0 … 1) is ``T(offset x shown) @ rest`` in that frame, so 0 % is exactly
the CAD place, 50 % exactly halfway, and moving a sub-assembly carries its parts (they are its children).

**The plan** (``plan``): Explode's offsets for the pieces of the view's target (its children; "By assembly level" also
the children of each sub-assembly inside it), then **the user's rows on top** (owner's pick E1): a row with an offset
replaces Explode's for that piece ("moved by you"), a row with ``keep`` puts it at 0 ("kept in place"). Explode never
starts from where the pieces stand now – the plan is worked out from the rest places every time, so pressing it twice
gives the same places (0305's "cumulative Explode" is gone).

**The kinds** (owner's pick K1): ``guess_kind`` – the whole model: By assembly level; one sub-assembly whose parts share
a round axis: Along the stack; else Radial. Along X / Y / Z are in the list too. The enum numbers are frozen (Blender
stores the number): a new kind only at the end (0480i appends Realistic).

**Realistic take-apart** (task 0480i): its offsets come from the free ways (``core/freeways.py``, worked out on the
pieces' triangles by ``blender/freeways.py``) and are handed to ``plan`` as ``given``; each piece also gets a window
on the slider (``window_of``): its round's, or the one the user typed on its row. A row may carry only the order –
"Leaves together with", a window – without a move of its own (``Row.order_only``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

# (id, label, description, number) – the numbers are stored in projects: never change one, new kinds at the end
KINDS = (
    ("STACK", "Along the stack",
     "The pieces spread along the line they are stacked on (a shaft with its bearings, a column of plates) until "
     "none overlaps the next, with a gap between them; the biggest piece stays", 0),
    ("RADIAL", "Radial",
     "Each piece moves straight away from the middle of the whole; the biggest piece stays", 1),
    ("LEVELS", "By assembly level",
     "The sub-assemblies move apart from each other, and the parts of each move apart inside it (relative to their "
     "sub-assembly)", 2),
    ("X", "Along X", "Like Along the stack, along the model's X", 3),
    ("Y", "Along Y", "Like Along the stack, along the model's Y", 4),
    ("Z", "Along Z", "Like Along the stack, along the model's Z (up and down)", 5),
    ("REALISTIC", "Realistic take-apart",
     "Each piece leaves along its own free way, in an order that works: fasteners first, then what they held, outer "
     "pieces before inner ones, each in its own part of the Shown slider; what the machine stands on stays (Starts with). A "
     "piece with no way out stays where it is", 6),
)
KIND_IDS = tuple(k[0] for k in KINDS)
LABELS = {k[0]: k[1] for k in KINDS}
LEVELS_INNER = 0.6          # "By assembly level": the parts inside each sub-assembly spread at 0.6 x the spread
SAME_AXIS_DEG = 3.0         # guess_kind: round axes within this angle are "one axis"
SAME_AXIS_OFF = 0.02        # … and within this share of the whole's size from one line
SHARE_AXIS = 0.6            # … for at least this share of the pieces that have a round axis


@dataclass
class Node:
    """One piece of the model: a part or a sub-assembly.

    ``rest`` = its local matrix in its parent's frame with no move (4 x 4), ``box`` = the box of its own geometry in
    its own frame ((lo, hi) or None for an empty sub-assembly), ``axis`` = its main round axis in its own frame
    ((point, unit direction) or None), ``merged`` = parts merged into one object at import (0341: it moves as a whole).
    """
    uid: str
    assembly: bool = False
    rest: np.ndarray = field(default_factory=lambda: np.eye(4))
    box: tuple | None = None
    axis: tuple | None = None
    merged: int = 0
    children: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# boxes
# ---------------------------------------------------------------------------

def corners(lo, hi) -> np.ndarray:
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


def box_through(box, m) -> tuple | None:
    """``box`` ((lo, hi) in some frame) seen in the frame ``m`` maps it into: the box round its 8 corners."""
    if box is None:
        return None
    m = np.asarray(m, float)
    p = corners(*box) @ m[:3, :3].T + m[:3, 3]
    return p.min(axis=0), p.max(axis=0)


def join(boxes) -> tuple | None:
    boxes = [b for b in boxes if b is not None]
    if not boxes:
        return None
    return (np.min([b[0] for b in boxes], axis=0), np.max([b[1] for b in boxes], axis=0))


_PICK = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], bool)    # the 8 corners: hi where 1


def whole_boxes(root: Node) -> dict:
    """{id(node): box of the node and everything under it, in the node's own frame} – one pass from the bottom up (each
    child's box enters through the 8 corners of its own box, so a deep branch is a little looser than its triangles).
    All children of a node at once (one NumPy call per sub-assembly, not per part: 100k ship 2.6 → ~0.3 s)."""
    out: dict = {}
    stack = [(root, False)]
    while stack:
        node, done = stack.pop()
        if not done:
            stack.append((node, True))
            stack.extend((c, False) for c in node.children)
            continue
        kids = [(out[id(c)], c.rest) for c in node.children if out.get(id(c)) is not None]
        if not kids:
            b = node.box
            out[id(node)] = None if b is None else (np.asarray(b[0], float), np.asarray(b[1], float))
            continue
        lo = np.array([b[0] for b, _r in kids], float)
        hi = np.array([b[1] for b, _r in kids], float)
        r = np.array([m for _b, m in kids], float)
        c = np.where(_PICK[None], hi[:, None, :], lo[:, None, :])                     # (k, 8, 3)
        p = np.einsum("kij,knj->kni", r[:, :3, :3], c) + r[:, None, :3, 3]
        a, z = p.min(axis=(0, 1)), p.max(axis=(0, 1))
        if node.box is not None:
            a = np.minimum(a, np.asarray(node.box[0], float))
            z = np.maximum(z, np.asarray(node.box[1], float))
        out[id(node)] = (a, z)
    return out


def branch_boxes(parent, depth, local, lo, hi, has):
    """``whole_boxes`` for a whole branch given as arrays (task 0551b, 0552 F6: no ``Node`` per object). Row 0 is the
    branch's top; ``parent`` = each row's parent row (-1 for the top), ``depth`` = its depth (top 0), ``local`` = its
    place in its parent's frame (n, 4, 4), ``lo`` / ``hi`` = the box of its own geometry (n, 3), ``has`` = it has one.
    Returns (lo, hi, has) of each row and everything under it, in its own frame – the same numbers as
    ``whole_boxes`` (each child's box enters through its 8 corners), one NumPy pass per depth."""
    parent = np.asarray(parent, int)
    depth = np.asarray(depth, int)
    local = np.asarray(local, float)
    has = np.asarray(has, bool).copy()
    lo = np.where(has[:, None], np.asarray(lo, float), np.inf)
    hi = np.where(has[:, None], np.asarray(hi, float), -np.inf)
    for d in range(int(depth.max(initial=0)), 0, -1):
        idx = np.nonzero((depth == d) & has)[0]
        if not len(idx):
            continue
        c = np.where(_PICK[None], hi[idx][:, None, :], lo[idx][:, None, :])               # (k, 8, 3)
        r = local[idx]
        p = np.einsum("kij,knj->kni", r[:, :3, :3], c) + r[:, None, :3, 3]
        par = parent[idx]
        np.minimum.at(lo, par, p.min(axis=1))
        np.maximum.at(hi, par, p.max(axis=1))
        has[par] = True
    return lo, hi, has


def _whole_boxes_one_by_one(root: Node) -> dict:
    """The plain form of ``whole_boxes`` (a test compares the two)."""
    out: dict = {}
    stack = [(root, False)]
    while stack:
        node, done = stack.pop()
        if not done:
            stack.append((node, True))
            stack.extend((c, False) for c in node.children)
            continue
        out[id(node)] = join([node.box] + [box_through(out.get(id(c)), c.rest) for c in node.children])
    return out


# ---------------------------------------------------------------------------
# the kinds
# ---------------------------------------------------------------------------

def main_axis(centres: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """The line the pieces are stacked on: the direction their centres spread most (weighted by size); its largest
    component positive."""
    centres = np.asarray(centres, float)
    if len(centres) < 2:
        return np.array([0.0, 0.0, 1.0])
    sizes = np.asarray(sizes, float)
    c = centres - np.average(centres, axis=0, weights=sizes)
    cov = (c * sizes[:, None]).T @ c
    if not np.any(cov):
        return np.array([0.0, 0.0, 1.0])
    w, v = np.linalg.eigh(cov)
    a = v[:, int(np.argmax(w))]
    k = int(np.argmax(np.abs(a)))
    return a if a[k] > 0 else -a


AXES = {"X": np.array([1.0, 0.0, 0.0]), "Y": np.array([0.0, 1.0, 0.0]), "Z": np.array([0.0, 0.0, 1.0])}


def explode_pieces(boxes, kind: str, spread: float, axis=None) -> list:
    """Offsets (3-vectors) for pieces whose boxes ((lo, hi)) are in their common parent's frame.

    Radial / By assembly level: each piece away from the size-weighted middle, ``spread`` x its distance (at least a
    quarter of the whole's size, so a piece near the middle still comes out); the biggest stays. Along the stack / X /
    Y / Z: the pieces laid out along the line in their order with a gap, the biggest stays; pieces at the same place
    along the line (bolts round a flange) are one layer and move together. ``axis`` = the stack's line when known (a
    shared round axis), else the line the centres spread along most."""
    n = len(boxes)
    if n == 0:
        return []
    lo = np.array([b[0] for b in boxes], float)
    hi = np.array([b[1] for b in boxes], float)
    centres = (lo + hi) / 2
    sizes = np.prod(np.maximum(hi - lo, 1e-6), axis=1)
    whole = float(np.linalg.norm(hi.max(axis=0) - lo.min(axis=0)))
    big = int(np.argmax(sizes))
    if spread <= 0 or n < 2:
        return [np.zeros(3) for _ in range(n)]
    if kind in ("RADIAL", "LEVELS"):
        c0 = np.average(centres, axis=0, weights=sizes)
        out = []
        for i, c in enumerate(centres):
            d = c - c0
            dist = float(np.linalg.norm(d))
            if i == big or dist < 1e-9:
                out.append(np.zeros(3))
            else:
                out.append(d / dist * max(dist, 0.25 * whole) * spread)
        return out
    ax = AXES.get(kind)
    if ax is None:
        ax = np.asarray(axis, float) if axis is not None else main_axis(centres, sizes)
        ax = ax / (np.linalg.norm(ax) or 1.0)
    spans = []
    for b0, b1 in zip(lo, hi):
        t = corners(b0, b1) @ ax
        spans.append((float(t.min()), float(t.max())))
    mids = np.array([(a + b) / 2 for a, b in spans])
    lengths = np.array([b - a for a, b in spans])
    med = float(np.median(lengths))
    gap = spread * (0.35 * med + 0.02 * whole)
    tol = 1e-4 + 1e-3 * med
    layers: list = []                                  # [lo, hi, [indices]]
    for i in np.argsort(mids, kind="stable"):
        a, b = spans[int(i)]
        if layers and abs(a - layers[-1][0]) < tol and abs(b - layers[-1][1]) < tol:
            layers[-1][2].append(int(i))
        else:
            layers.append([a, b, [int(i)]])
    k = next(j for j, L in enumerate(layers) if big in L[2])
    shift = np.zeros(n)
    end = layers[k][1]
    for a, b, idx in layers[k + 1:]:                   # above the biggest, one layer after the other
        sh = max(0.0, end + gap - a)
        shift[idx] = sh
        end = b + sh
    start = layers[k][0]
    for a, b, idx in reversed(layers[:k]):             # below it
        sh = min(0.0, start - gap - b)
        shift[idx] = sh
        start = a + sh
    return [ax * s for s in shift]


def _axis_in_parent(node: Node):
    """``node``'s round axis in its parent's frame: (point, unit direction) or None."""
    if node.axis is None:
        return None
    p, d = node.axis
    m = np.asarray(node.rest, float)
    pt = m[:3, :3] @ np.asarray(p, float) + m[:3, 3]
    dd = m[:3, :3] @ np.asarray(d, float)
    nd = float(np.linalg.norm(dd))
    return (pt, dd / nd) if nd > 1e-12 else None


def shared_axis(nodes, size: float):
    """The round axis most of ``nodes`` share (in their parent's frame): a unit direction, or None.

    Shared = at least ``SHARE_AXIS`` of the pieces with a round axis (and at least two) lie within ``SAME_AXIS_DEG`` of
    one direction and ``SAME_AXIS_OFF`` x ``size`` of one line."""
    axes = [a for a in (_axis_in_parent(n) for n in nodes) if a is not None]
    if len(axes) < 2:
        return None
    cos = np.cos(np.radians(SAME_AXIS_DEG))
    tol = SAME_AXIS_OFF * max(size, 1e-9)
    best, best_n = None, 0
    for p0, d0 in axes:
        n = 0
        for p, d in axes:
            if abs(float(np.dot(d, d0))) < cos:
                continue
            r = p - p0
            if np.linalg.norm(r - np.dot(r, d0) * d0) <= tol:
                n += 1
        if n > best_n:
            best, best_n = d0, n
    if best_n >= 2 and best_n >= SHARE_AXIS * len(axes):
        k = int(np.argmax(np.abs(best)))
        return best if best[k] > 0 else -best
    return None


def guess_kind(target: Node, whole_model: bool) -> str:
    """Owner's pick K1: the whole model -> By assembly level; one sub-assembly whose parts share a round axis -> Along
    the stack; else Radial."""
    if whole_model:
        return "LEVELS"
    boxes = whole_boxes(target)
    size = 0.0
    b = boxes.get(id(target))
    if b is not None:
        size = float(np.linalg.norm(b[1] - b[0]))
    return "STACK" if shared_axis(target.children, size) is not None else "RADIAL"


# ---------------------------------------------------------------------------
# the plan
# ---------------------------------------------------------------------------

@dataclass
class Row:
    """The user's choice for one piece (a saved row): an offset in its parent's frame (m), or kept in place. Task 0480i:
    ``together`` = the group it leaves with ('' = alone), ``window`` = its own (start, end) on the slider (0 … 1) or
    None, ``order_only`` = the row carries only those (Explode / the free ways still place the piece)."""
    uid: str
    offset: tuple = (0.0, 0.0, 0.0)
    keep: bool = False
    together: str = ""
    window: tuple | None = None
    order_only: bool = False


def explode_offsets(target: Node, kind: str, spread: float, boxes: dict | None = None) -> dict:
    """{uid: offset} that Explode gives the pieces under ``target`` (only pieces that move). Realistic: none here (its
    offsets need the triangles: ``plan``'s ``given``)."""
    out: dict = {}
    if kind == "REALISTIC":
        return out
    boxes = whole_boxes(target) if boxes is None else boxes

    def spread_children(parent: Node, kind: str, spread: float, depth: int) -> None:
        kids, bx = [], []
        for c in parent.children:
            b = box_through(boxes.get(id(c)), c.rest)
            if b is not None:
                kids.append(c)
                bx.append(b)
        if len(kids) >= 2:
            axis = None
            if kind == "STACK":
                b = join(bx)
                axis = shared_axis(kids, float(np.linalg.norm(b[1] - b[0])) if b else 0.0)
            for c, o in zip(kids, explode_pieces(bx, kind, spread, axis)):
                if float(np.linalg.norm(o)) > 1e-9:
                    out[c.uid] = np.asarray(o, float)
        if kind == "LEVELS" and depth < 1:
            for c in kids:
                if c.assembly and not c.merged:
                    spread_children(c, "RADIAL", spread * LEVELS_INNER, depth + 1)

    spread_children(target, kind, spread, 0)
    return out


def plan(target: Node, kind: str, spread: float, rows=(), boxes: dict | None = None, known=None,
         given: dict | None = None) -> dict:
    """{uid: (offset, why)} – Explode's places, then the user's rows on top (pick E1). ``why`` is "explode", "moved"
    or "keep". A row whose uid is not in ``known`` (a set of the model's uids; None = every row counts) waits: a part
    the model no longer has keeps its row and moves nothing. ``given`` (Realistic): {uid: offset} worked out from the
    free ways, in place of Explode's."""
    base = given if kind == "REALISTIC" else explode_offsets(target, kind, spread, boxes)
    out = {uid: (np.asarray(o, float), "explode") for uid, o in (base or {}).items()}
    for r in rows:
        if known is not None and r.uid not in known:
            continue
        if r.keep:
            out[r.uid] = (np.zeros(3), "keep")
        elif not r.order_only:
            out[r.uid] = (np.asarray(r.offset, float), "moved")
    return out


def window_of(uid: str, rows=(), given: dict | None = None):
    """The piece's window on the slider (start, end as 0 … 1): its row's own, else the free ways' (``given``), else
    None (the whole slider)."""
    for r in rows:
        if r.uid == uid and r.window is not None and not r.keep:
            a, b = float(r.window[0]), float(r.window[1])
            return (min(a, b), max(a, b))
    return (given or {}).get(uid)


def share_at(window, shown: float) -> float:
    """How far a piece with ``window`` is along its way at the slider's ``shown`` (0 … 1)."""
    if window is None:
        return float(shown)
    a, b = float(window[0]), float(window[1])
    if b <= a + 1e-9:
        return 1.0 if shown >= b else 0.0
    return float(min(1.0, max(0.0, (shown - a) / (b - a))))


def local_at(rest, offset, shown: float) -> np.ndarray:
    """The piece's local matrix in its parent's frame at ``shown`` (0 … 1): ``T(offset x shown) @ rest``."""
    m = np.array(rest, float)
    m[:3, 3] += np.asarray(offset, float) * shown
    return m


def counts(rows) -> tuple:
    """(moved by you, kept in place) of a view's rows (a row that only sets the order or a window moves nothing)."""
    moved = sum(1 for r in rows if not r.keep and not getattr(r, "order_only", False))
    return moved, sum(1 for r in rows if r.keep)


# ---------------------------------------------------------------------------
# an old exploded pose -> rows (owner's pick O1)
# ---------------------------------------------------------------------------

def rows_from_moves(moves: dict, parent_rot: dict, eps: float = 1e-6) -> list:
    """Rows from a pose's moves: ``moves`` = {uid: the piece's move in the world (3-vector)}, ``parent_rot`` = {uid: the
    world rotation (3 x 3) of its parent's frame}. Each move turned into its parent's frame becomes a row; a move
    shorter than ``eps`` none."""
    out = []
    for uid, d in moves.items():
        d = np.asarray(d, float)
        if float(np.linalg.norm(d)) < eps:
            continue
        r = np.asarray(parent_rot.get(uid, np.eye(3)), float)
        out.append(Row(uid, tuple(float(x) for x in r.T @ d)))
    return out


def gone_rows(rows, known) -> list:
    """The uids of rows whose part the model no longer has (they wait until "Remove rows of parts that are gone")."""
    return [r.uid for r in rows if r.uid not in known]
