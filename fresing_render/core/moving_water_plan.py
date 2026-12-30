"""Where the water moves (task 0862b), without Blender: which water a part stands in, the window ("patch") laid round its
whole movement, the size of the cells, what is left out, and the words for it. The water itself: ``moving_water.py``.

A **box** is (x0, y0, z0, x1, y1, z1) of a part at one frame, world metres. ``Waters`` answers for the terrain's water;
``windows`` turns every part's boxes into windows that never overlap (two patches in one river may not), each on the
terrain's own grid lines. A window that still fits what moves in it is **kept** (``before``): a part moved a little is no
other water, so only what comes after the change is worked out again, and a render works in the window the view had.

Looks right; no calculation of water levels or forces."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import moving_water_hulls as MH
from . import water as W

FINE_CARD, FINE_PLAIN = 0.05, 0.10          # m: the cells when nothing is chosen, on the card / on the processor
COARSE = 0.25                               # m: never coarser than this by itself
SOFT_CARD, SOFT_PLAIN = 500_000, 45_000     # cells: above this the cells get coarser by themselves
MOST_CARD, MOST_PLAIN = 1_000_000, 160_000  # cells: above this the window is cut and it is said
FREE_MIN, FREE_MAX = 2.5, 12.0              # m of water beside a part: three times its width, between these
DOWN = 7.0                                  # m of river behind it, more for wide parts
SHORE = 1.0                                 # m of ground round the water that is kept in a window
SAMPLES = 9                                 # at most so many points along a box's side ask for water
FALL_NEAR = 1.0                             # m past a waterfall's edge: too near
KEEP_AREA = 2.5                             # a window is kept until it is this many times larger than needed


@dataclass
class Window:
    """One patch to lay: ``rect`` (x0, y0, x1, y1), ``dx``, the parts in it (their numbers), and what is left out."""
    body: str
    rect: tuple
    dx: float
    parts: list
    left: list = field(default_factory=list)      # words
    size: tuple | None = None     # a hull's window that goes along in ``rect`` (task 0862e): cells in x, in y …
    free: float = 0.0             # … and the metres kept round her
    hull: bool = False


@dataclass
class Size:
    """A hull among ``windows``' parts (task 0862e): her length and beam (m)."""
    length: float
    beam: float


def title(body_id: str) -> str:
    return body_id[:1].upper() + body_id[1:]


def cells(rect, dx) -> int:
    return int(round((rect[2] - rect[0]) / dx)) * int(round((rect[3] - rect[1]) / dx))


def boxes_of(points_min, points_max, mats) -> np.ndarray:
    """(frames, 6): the world box of a part whose own box is ``points_min`` … ``points_max``, at every matrix (frames, 4,
    4); not a number where the matrix is none."""
    lo, hi = np.asarray(points_min, float), np.asarray(points_max, float)
    C = np.array([(x, y, z, 1.0) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    P = np.einsum("fij,cj->fci", np.asarray(mats, float)[:, :3], C)
    return np.concatenate([P.min(1), P.max(1)], 1)


class Waters:
    """The terrain's water, asked by boxes. ``t`` = ``core/terrain.Terrain``, ``w`` = ``core/water.sync(t)``."""

    def __init__(self, t, w):
        self.t, self.w = t, w
        self.bodies = [b for b in w.bodies if b.wet.any()] if w is not None else []

    def box(self, body) -> tuple:
        """The ground a body's water covers."""
        return tuple(float(v) for v in self.t.win_rect(body.win))

    def _at(self, body, x, y):
        """(is there water of this body, its surface, the ground) at points."""
        t = self.t
        ox, oy = t.rect[0], t.rect[1]
        i = np.round((x - ox) / t.step).astype(int) - body.win[1].start
        j = np.round((y - oy) / t.step).astype(int) - body.win[0].start
        ny, nx = body.wet.shape
        ok = (i >= 0) & (j >= 0) & (i < nx) & (j < ny)
        i, j = np.where(ok, i, 0), np.where(ok, j, 0)
        H = t.h[body.win]
        return ok & body.wet[j, i], body.surface[j, i], H[j, i]

    def touches(self, body, boxes) -> np.ndarray:
        """(frames,): does the part's box reach into this water?"""
        B = np.asarray(boxes, float).reshape(-1, 6)
        out = np.zeros(len(B), bool)
        ok = np.isfinite(B).all(1)
        r = self.box(body)
        ok &= (B[:, 3] > r[0]) & (B[:, 0] < r[2]) & (B[:, 4] > r[1]) & (B[:, 1] < r[3])
        if not ok.any():
            return out
        Q, back = np.unique(np.round(B[ok], 3), axis=0, return_inverse=True)
        side = float(max((Q[:, 3] - Q[:, 0]).max(), (Q[:, 4] - Q[:, 1]).max()))
        n = int(min(max(math.ceil(side / self.t.step) + 1, 2), SAMPLES))
        u = np.linspace(0.0, 1.0, n)
        hit = np.zeros(len(Q), bool)
        for a in range(0, len(Q), 4096):
            q = Q[a:a + 4096]
            x = q[:, 0, None, None] + (q[:, 3] - q[:, 0])[:, None, None] * u[None, None, :]
            y = q[:, 1, None, None] + (q[:, 4] - q[:, 1])[:, None, None] * u[None, :, None]
            x, y = np.broadcast_arrays(x, y)
            wet, s, h = self._at(body, x, y)
            hit[a:a + 4096] = (wet & (s > q[:, 2, None, None]) & (h < q[:, 5, None, None])).any((1, 2))
        out[ok] = hit[back.reshape(-1)]
        return out

    def stands_in(self, box):
        """The water a part's box reaches into (the first one), or None."""
        for b in self.bodies:
            if self.touches(b, [box])[0]:
                return b
        return None

    def at_fall(self, body, boxes) -> np.ndarray:
        """(frames,): the part stands where this river falls – the water there is drawn, it is no calm run."""
        B = np.asarray(boxes, float).reshape(-1, 6)
        out = np.zeros(len(B), bool)
        for f in body.falls:
            a = math.radians(f.toward)
            ax, ay = math.cos(a), math.sin(a)
            mx, my = (B[:, 0] + B[:, 3]) / 2 - f.x, (B[:, 1] + B[:, 4]) / 2 - f.y
            hx, hy = (B[:, 3] - B[:, 0]) / 2, (B[:, 4] - B[:, 1]) / 2
            along = np.abs(mx * ax + my * ay) - (abs(ax) * hx + abs(ay) * hy)
            across = np.abs(-mx * ay + my * ax) - (abs(ay) * hx + abs(ax) * hy)
            out |= (along < max(f.length, 0.0) / 2 + FALL_NEAR) & (across < f.width / 2)
        return out

    def down(self, body, x, y, metres) -> np.ndarray:
        """Points of the river from beside (x, y) ``metres`` down its stream (n x 2); a pond's or lake's: none."""
        st = self.t.stamp(body.id)
        if body.kind != "river" or metres <= 0 or not hasattr(st, "flow"):
            return np.zeros((0, 2))
        P = st._P()
        L = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        s = float(st.flow(np.array([[x]]), np.array([[y]]))[0].ravel()[0])
        q = np.linspace(s, min(s + metres, L[-1]), max(int(metres / 2.0), 1) + 1)
        return np.stack([np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])], 1)


    def trim(self, body, r):
        """``r`` without its sides where this water never is (a part that comes from the land), ``SHORE`` + a step left."""
        x0, y0, _x1, _y1 = self.t.win_rect(body.win)
        s = float(self.t.step)
        a, b = max(int((r[0] - x0) / s), 0), max(int((r[1] - y0) / s), 0)
        W_ = np.asarray(body.wet)[b:max(int(math.ceil((r[3] - y0) / s)), 0) + 1, a:max(int(math.ceil((r[2] - x0) / s)), 0) + 1]
        if not W_.any():
            return r
        i, j = np.nonzero(W_.any(0))[0], np.nonzero(W_.any(1))[0]
        m = getattr(body, "shore", SHORE) + s                 # (the sea's waves run up a beach: task 0874)
        return _clip(r, (x0 + (a + i[0]) * s - m, y0 + (b + j[0]) * s - m, x0 + (a + i[-1]) * s + m, y0 + (b + j[-1]) * s + m))


# -------------------------------------------------------------------------------------------------- the windows

def _grow(r, m):
    return (r[0] - m, r[1] - m, r[2] + m, r[3] + m)


def _union(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _inside(a, b) -> bool:
    e = 1e-6
    return a[0] >= b[0] - e and a[1] >= b[1] - e and a[2] <= b[2] + e and a[3] <= b[3] + e


def _overlap(a, b) -> bool:
    e = 1e-6
    return a[0] < b[2] - e and b[0] < a[2] - e and a[1] < b[3] - e and b[1] < a[3] - e


def _area(r) -> float:
    return max(r[2] - r[0], 0.0) * max(r[3] - r[1], 0.0)


def _clip(r, to):
    return (max(r[0], to[0]), max(r[1], to[1]), min(r[2], to[2]), min(r[3], to[3]))


def snap(t, r):
    """``r`` on the terrain's grid lines, never smaller than it was."""
    X0, Y0, X1, Y1 = t.rect
    s = t.step
    dn = lambda v, o: o + math.floor((v - o) / s + 1e-6) * s        # noqa: E731
    up = lambda v, o: o + math.ceil((v - o) / s - 1e-6) * s         # noqa: E731
    return (max(dn(r[0], X0), X0), max(dn(r[1], Y0), Y0), min(up(r[2], X0), X1), min(up(r[3], Y0), Y1))


def share_of(step: float, dx: float) -> float:
    """The nearest cell size that is a whole share of the terrain's step."""
    return step / max(int(round(step / dx)), 1)


def _cell(t, rect, want: float, card: bool) -> float:
    """The cell size: the chosen one, or by itself – coarser for a large window."""
    s = float(t.step)
    if want > 0:
        return share_of(s, want)
    n = max(int(round(s / (FINE_CARD if card else FINE_PLAIN))), 1)
    while n > 1 and s / (n - 1) <= COARSE + 1e-9 and cells(rect, s / n) > (SOFT_CARD if card else SOFT_PLAIN):
        n -= 1
    return s / n


def _cut(t, rect, dx, most, spots):
    """The part of a too large window where the things are longest: (rect, share of the pictures inside)."""
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    room = most * dx * dx
    if w >= h:
        h2 = min(h, math.sqrt(room))
        w2 = min(w, room / h2)
    else:
        w2 = min(w, math.sqrt(room))
        h2 = min(h, room / w2)
    w2, h2 = max(math.floor(w2 / t.step), 1) * t.step, max(math.floor(h2 / t.step), 1) * t.step
    P = np.asarray(spots, float).reshape(-1, 2)
    best = None
    for c in P[np.unique(np.linspace(0, len(P) - 1, 200).astype(int))]:
        x0 = min(max(c[0] - w2 / 2, rect[0]), rect[2] - w2)
        y0 = min(max(c[1] - h2 / 2, rect[1]), rect[3] - h2)
        x0 = t.rect[0] + round((x0 - t.rect[0]) / t.step) * t.step
        y0 = t.rect[1] + round((y0 - t.rect[1]) / t.step) * t.step
        r = (x0, y0, x0 + w2, y0 + h2)
        n = int(((P[:, 0] > r[0]) & (P[:, 0] < r[2]) & (P[:, 1] > r[1]) & (P[:, 1] < r[3])).sum())
        if best is None or n > best[1]:
            best = (r, n)
    return best[0], best[1] / max(len(P), 1)


def _hull_ways(length: float, boxes) -> tuple:
    """Her largest box over the way (m in x, in y)."""
    B = boxes[np.isfinite(boxes).all(1)]
    return float((B[:, 3] - B[:, 0]).max()), float((B[:, 4] - B[:, 1]).max())


def _wet_share(t, body, rect) -> float:
    """How much of ``rect`` this water covers (only that is drawn)."""
    x0, y0, _x1, _y1 = t.win_rect(body.win)
    s = float(t.step)
    a, b = max(int((rect[0] - x0) / s), 0), max(int((rect[1] - y0) / s), 0)
    c, d = max(int(math.ceil((rect[2] - x0) / s)), 0), max(int(math.ceil((rect[3] - y0) / s)), 0)
    wet = float(np.asarray(body.wet)[b:d + 1, a:c + 1].sum()) * s * s
    return min(max(wet / max(_area(rect), 1e-9) * 1.1, 0.05), 1.0)


def _hull_window(t, body, rect, hulls, alone: bool, want: float, card: bool, mid, dx=None) -> Window:
    """The window for ``hulls`` ([(Size, boxes in the water)]): one that goes along for a hull ``alone``, else one that lies still
    round the whole way of all of them. ``dx``: the cells it had (kept)."""
    long, small = max(h.length for h, _b in hulls), min(h.beam for h, _b in hulls)
    cells_ = [dx] if dx else MH.hull_cell(t.step, small, want)
    if not dx and want <= 0 and not alone:                       # (far apart: as coarse as the largest one bears)
        cells_ = sorted({*cells_, *MH.hull_cell(t.step, max(h.beam for h, _b in hulls))})
    budget = MH.WINDOW_CARD if card else MH.WINDOW_PLAIN
    share = _wet_share(t, body, rect)
    sheet = MH.SHEET / max(share, MH.SHEET / MH.MOST_SHEET)
    left, size, free = [], None, 0.0
    for d in cells_:
        n = cells(rect, d)
        if n <= budget:
            return Window(body.id, rect, d, [], left, hull=True)
        if not alone or body.kind == "sea":
            continue
        free = MH.margin(small, long, d)
        whole = (int(round((rect[2] - rect[0]) / d)), int(round((rect[3] - rect[1]) / d)))
        size = MH.window_of(d, _hull_ways(long, hulls[0][1]), whole, free, long, budget)
        if n <= sheet and size is not None:
            return Window(body.id, rect, d, [], left, size, free, True)
    d = cells_[-1]
    most = MOST_CARD if card else MOST_PLAIN
    if size is None and cells(rect, d) <= most:                  # (large, but it can be done: slower)
        return Window(body.id, rect, d, [], left, hull=True)
    whole = max(rect[2] - rect[0], rect[3] - rect[1])
    small_rect, _part = _cut(t, rect, d, sheet if size is not None else most, mid)
    left.append(f"{title(body.id)}: the way is too long for these cells – the water moves in "
                f"{max(small_rect[2] - small_rect[0], small_rect[3] - small_rect[1]):.0f} of {whole:.0f} m")
    if size is None:
        return Window(body.id, small_rect, d, [], left, hull=True)
    whole = (int(round((small_rect[2] - small_rect[0]) / d)), int(round((small_rect[3] - small_rect[1]) / d)))
    size = MH.window_of(d, _hull_ways(long, hulls[0][1]), whole, free, long, budget) or whole
    return Window(body.id, small_rect, d, [], left, size, free, True)


def windows(waters: Waters, parts, fine: float = 0.0, down: float = 0.0, card: bool = False, before=(), skip=(),
            roomy: bool = False) -> tuple:
    """(windows, {number of a part: why it moves no water}). ``parts`` = [(name, boxes (frames, 6))]; ``fine`` = the
    cells (m, 0 = by itself), ``down`` = metres of river behind a part (0 = by itself); ``before`` = [(body, rect, dx)] as
    they lay until now. A hull's entry has her ``Size`` as a third item (task 0862e). ``skip`` = {(number of a part, body)} not
    looked at (a hull on the open sea). ``roomy`` = a hull that is moved by hand: more water round her, so she is not laid anew at every pull."""
    t = waters.t
    found, no = [], {}
    hulls = {k: p[2] for k, p in enumerate(parts) if len(p) > 2 and p[2] is not None}
    for k, (name, boxes) in enumerate((p[0], p[1]) for p in parts):
        B = np.asarray(boxes, float).reshape(-1, 6)
        seen = False
        for b in waters.bodies:
            if (k, b.id) in skip:
                continue
            on = waters.touches(b, B)
            if not on.any():
                continue
            falls = waters.at_fall(b, B[on]) if b.falls else np.zeros(int(on.sum()), bool)
            if falls.mean() > 0.5:
                no.setdefault(k, f"{title(b.id)} falls here: the water of a waterfall stays as it is drawn")
                continue
            seen = True
            Q = B[on]
            wide = float(np.median(np.maximum(Q[:, 3] - Q[:, 0], Q[:, 4] - Q[:, 1])))
            free = min(max(3.0 * wide, FREE_MIN), FREE_MAX)
            tight = (float(Q[:, 0].min()), float(Q[:, 1].min()), float(Q[:, 3].max()), float(Q[:, 4].max()))
            metres = down if down > 0 else DOWN + min(wide, FREE_MAX)
            if k in hulls:
                h = hulls[k]
                wide = h.beam
                free = MH.margin(h.beam, h.length, MH.hull_cell(t.step, h.beam, fine)[0]) + (min(2 * h.length, 150.0) if roomy else 0)
                metres = down if down > 0 else DOWN + min(1.5 * h.length, 80.0)
            full = _grow(tight, free)
            mid = np.stack([(Q[:, 0] + Q[:, 3]) / 2, (Q[:, 1] + Q[:, 4]) / 2], 1)
            for c in mid[np.unique(np.linspace(0, len(mid) - 1, 24).astype(int))]:
                D = waters.down(b, c[0], c[1], metres)
                if len(D):
                    r = min(wide / 2 + 1.0, 3.0)
                    full = _union(full, (D[:, 0].min() - r, D[:, 1].min() - r, D[:, 0].max() + r, D[:, 1].max() + r))
            shore = _grow(waters.box(b), getattr(b, "shore", SHORE))
            full = waters.trim(b, _clip(full, shore))
            found.append([b, full, _clip(_grow(tight, free / 2), full), [k], mid, [(hulls[k], Q)] if k in hulls else []])
        if seen:
            no.pop(k, None)
        elif k not in no:
            no[k] = ""                                          # in no water at all
    # windows of one water that meet become one
    again = True
    while again:
        again = False
        for i in range(len(found)):
            for j in range(len(found) - 1, i, -1):
                a, c = found[i], found[j]
                if a[0] is c[0] and _overlap(snap(t, a[1]), snap(t, c[1])):
                    a[1], a[2] = _union(a[1], c[1]), _union(a[2], c[2])
                    a[3], a[4], a[5] = a[3] + c[3], np.concatenate([a[4], c[4]]), a[5] + c[5]
                    del found[j]
                    again = True
    out = []
    old = list(before)
    for b, full, need, ks, mid, ships in found:
        rect = snap(t, full)
        if rect[2] - rect[0] < 4 * t.step:
            rect = snap(t, (rect[0] - 2 * t.step, rect[1], rect[2] + 2 * t.step, rect[3]))
        if rect[3] - rect[1] < 4 * t.step:
            rect = snap(t, (rect[0], rect[1] - 2 * t.step, rect[2], rect[3] + 2 * t.step))
        kept = next((o for o in old if o[0] == b.id and _inside(need, o[1]) and _inside(o[1], t.rect)
                     and _area(o[1]) <= KEEP_AREA * _area(rect)
                     and (fine <= 0 or abs(o[2] - share_of(t.step, fine)) < 1e-9)), None)
        on_card = card and b.kind != "sea"                      # (the sea's own waves are the processor's: task 0874)
        most = MOST_CARD if on_card else MOST_PLAIN
        left = []
        if kept is not None and cells(kept[1], kept[2]) <= MOST_CARD and _inside(rect, _grow(kept[1], 0.35 * max(
                rect[2] - rect[0], rect[3] - rect[1]))):
            rect, dx = tuple(kept[1]), float(kept[2])
        else:
            kept = None
        if ships:
            win = _hull_window(t, b, rect, ships, len(ks) == 1, fine, on_card, mid, kept[2] if kept is not None else None)
            win.parts = sorted(set(ks))
            out.append(win)
            continue
        if kept is None:
            dx = _cell(t, rect, fine, on_card)
            if cells(rect, dx) > most:
                whole = max(rect[2] - rect[0], rect[3] - rect[1])
                rect, part = _cut(t, rect, dx, most, mid)
                left.append(f"{title(b.id)}: the way is too long for these cells – the water moves in "
                            f"{max(rect[2] - rect[0], rect[3] - rect[1]):.0f} of {whole:.0f} m")
        out.append(Window(b.id, rect, dx, sorted(set(ks)), left))
    # (a kept window may meet another one: the fresh one gives way to one window round both)
    for i in range(len(out)):
        for j in range(len(out) - 1, i, -1):
            if out[i].body == out[j].body and _overlap(out[i].rect, out[j].rect):
                return windows(waters, parts, fine, down, card, (), skip, roomy) if old else (_joined(t, out, card), no)
    return out, no


def _joined(t, out, card):
    """The last resort against windows that overlap after they were cut: the larger one stays, the other is left out."""
    keep = []
    for w in sorted(out, key=lambda w: -_area(w.rect)):
        hit = next((k for k in keep if k.body == w.body and _overlap(k.rect, w.rect)), None)
        if hit is None:
            keep.append(w)
        else:
            hit.parts = sorted(set(hit.parts) | set(w.parts))
            hit.left += [x for x in w.left if x not in hit.left]
    return keep


# -------------------------------------------------------------------------------------------------- the words

def none_words(name: str, why: str) -> str:
    return why or f"'{name}' reaches no water of the Outdoor tab: a pond, a lake, a river or the sea on its ground"


__all__ = ["Waters", "Window", "Size", "windows", "boxes_of", "title", "W"]
