"""Changing a drive by hand (task 0846c): what the dots in the view and the buttons of 4 Motion > Drive along a path do
beyond ``core/drive.py``'s own editing – stop on the way, go on without a stop, speed and heading dots, more path at the
end –, what the panel says about a drive, and how a thing without wheels lies on uneven ground.

No Blender. Every function gives a new ``Drive`` (the piece that changes loses its recording) or a ``ValueError`` whose
text is a sentence for the user. Places along a piece count in its points, as everywhere in the core (``at``).
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import drive as D

SPEED, HEADING = "speed_keys", "heading_keys"
BACK_COS = math.cos(math.radians(100.0))        # new path that sets off further round than this: the thing backs up
SAME = 0.05                                     # m: two pieces' ends this near are one place


# ---------------------------------------------------------------------------------------------- stops: split and join

def _dir(cv, at) -> tuple:
    h = float(cv.heading(float(cv.at_to_s(at))))
    return (math.cos(h), math.sin(h))


def _opened(p: D.Piece) -> D.Piece:
    """A loop as an open path that ends where it starts."""
    if not p.closed:
        return p
    d = _dir(D.curve_of(p), 0.0)
    return replace(p, points=np.vstack([p.points, p.points[:1]]), closed=False, start_dir=d, end_dir=d, samples=None)


def _keys_between(keys, a: float, b: float, value) -> np.ndarray | None:
    if keys is None or not len(keys):
        return None
    k = keys[(keys[:, 0] >= a - 1e-9) & (keys[:, 0] <= b + 1e-9)].copy()
    if not len(k):                              # none on this side: it keeps what held here
        k = np.array([[0.5 * (a + b), value(0.5 * (a + b))]])
    k[:, 0] = np.clip(k[:, 0] - a, 0.0, b - a)
    return k


def split(drive: D.Drive, i: int, j: int) -> D.Drive:
    """Piece ``i`` cut in two at its point ``j``: the thing stops there. The line stays as it is."""
    p = D.piece_of(drive, i)
    D._point_of(p, j)
    if p.kind != "drive":
        raise ValueError("Only a path can be split.")
    q = _opened(p)
    n = len(q.points)
    if not 0 < j < n - 1:
        raise ValueError("It stops at the ends of its path already.")
    cv = D.curve_of(q)
    d = _dir(cv, float(j))
    halves = []
    for a, b, ends in ((0, j, {"end_dir": d}), (j, n - 1, {"start_dir": d, "wait": 0.0})):
        kw = {name: _keys_between(getattr(q, name), a, b, lambda at, nm=name: _value(q, nm, at, cv)) for name in (SPEED, HEADING)}
        halves.append(replace(q, points=np.array(q.points[a:b + 1], float), samples=None, extra=dict(q.extra), **ends, **kw))
    pieces = list(drive.pieces)
    pieces[i:i + 1] = halves
    out = replace(drive, pieces=pieces)
    D.check(out)
    return out


def _value(p: D.Piece, name: str, at: float, cv=None) -> float:
    """What holds at ``at`` between the dots (the speed changes steadily over the way, the angle evenly)."""
    k = getattr(p, name)
    cv = cv or D.curve_of(p)
    s, ks = float(cv.at_to_s(at)), cv.at_to_s(k[:, 0])
    if name == SPEED:
        return math.sqrt(max(float(np.interp(s, ks, k[:, 1] ** 2)), 0.0))
    return float(np.interp(s, ks, k[:, 1]))


def _next_drive(drive: D.Drive, i: int) -> int | None:
    """The path that goes on where piece ``i`` ends – over waits between them –, or None."""
    p = drive.pieces[i]
    k = i + 1
    while k < len(drive.pieces) and drive.pieces[k].kind == "wait":
        k += 1
    if k < len(drive.pieces) and drive.pieces[k].kind == "drive" and p.kind == "drive" and not p.closed:
        q = drive.pieces[k]
        if len(q.points) and len(p.points) and math.hypot(*(q.points[0] - p.points[-1])) <= SAME:
            return k
    return None


def join(drive: D.Drive, i: int) -> D.Drive:
    """The stop at the end of piece ``i`` taken out: it and the next path are one again."""
    p = D.piece_of(drive, i)
    k = _next_drive(drive, i)
    if k is None:
        raise ValueError("No path goes on here.")
    q = drive.pieces[k]
    if p.reverse != q.reverse:
        raise ValueError("It changes between forwards and backwards here, so it has to stop.")
    if q.closed:
        raise ValueError("A loop starts here, so it has to stop.")
    n = len(p.points) - 1
    kw = {}
    for name in (SPEED, HEADING):
        a, b = getattr(p, name), getattr(q, name)
        rows = ([a] if a is not None else []) + ([b + np.array([[float(n), 0.0]])] if b is not None else [])
        if name == SPEED and rows:              # the 0 of the stop itself goes with it
            rows = [r[~((np.abs(r[:, 0] - n) < 1e-6) & (r[:, 1] <= 0.0))] for r in rows]
        r = np.vstack(rows) if rows else np.zeros((0, 2))
        kw[name] = r if len(r) else None
    one = replace(p, points=np.vstack([p.points, q.points[1:]]), end_dir=q.end_dir, samples=None, **kw)
    out = replace(drive, pieces=[*drive.pieces[:i], one, *drive.pieces[k + 1:]])
    D.check(out)
    return out


def wait_at(drive: D.Drive, i: int, j: int) -> float | None:
    """How long it stands at point ``j`` of piece ``i``: seconds, 0 = it stops and goes on, None = it does not stop there."""
    p = D.piece_of(drive, i)
    if p.closed:
        return p.wait if j == 0 else None
    if j == 0:
        before = sum(q.seconds for q in _waits(drive, i, -1))
        return p.wait + before
    if j == len(p.points) - 1:
        k = _next_drive(drive, i)
        return sum(q.seconds for q in _waits(drive, i, 1)) + (drive.pieces[k].wait if k is not None else 0.0)
    return None


def _waits(drive, i, step) -> list:
    out, k = [], i + step
    while 0 <= k < len(drive.pieces) and drive.pieces[k].kind == "wait":
        out.append(drive.pieces[k])
        k += step
    return out


def stop_at(drive: D.Drive, i: int, j: int, seconds: float) -> tuple:
    """It stops at point ``j`` of piece ``i`` and stands there. -> (drive, piece, point) – the same place, which can have
    another number now. On the first point it waits before it sets off, on the last one at the end."""
    seconds = D.number(seconds, "A waiting time is a number of seconds, 0 or more.", 0.0)
    p = D.piece_of(drive, i)
    D._point_of(p, j)
    last = len(p.points) - 1
    if j == 0:
        pieces, w = list(drive.pieces), len(_waits(drive, i, -1))
        del pieces[i - w:i]
        return D.edit(replace(drive, pieces=pieces), i - w, wait=seconds), i - w, 0
    if p.closed or j < last:
        drive = split(drive, i, j)
        return D.edit(drive, i + 1, wait=seconds), i, j
    k = _next_drive(drive, i)
    pieces, w = list(drive.pieces), len(_waits(drive, i, 1))
    own = next((q for q in _waits(drive, i, 1) if q.extra), None)          # task 0843c: it lies against something here
    del pieces[i + 1:i + 1 + w]
    if own is not None:
        pieces.insert(i + 1, replace(own, seconds=seconds))
        if k is not None:
            pieces[i + 2] = replace(pieces[i + 2], wait=0.0)
        out = replace(drive, pieces=pieces)
        D.check(out)
        return out, i, j
    out = replace(drive, pieces=pieces)
    if k is not None:
        return D.edit(out, i + 1, wait=seconds), i, j
    if seconds > 0.0:
        pieces.insert(i + 1, D.Piece(kind="wait", seconds=seconds))
        out = replace(drive, pieces=pieces)
        D.check(out)
    return out, i, j


def go_on(drive: D.Drive, i: int, j: int) -> tuple:
    """No stop at that point any more. -> (drive, piece, point)."""
    p = D.piece_of(drive, i)
    if j == 0 and not p.closed:
        k = i - 1
        while k >= 0 and drive.pieces[k].kind == "wait":
            k -= 1
        if k >= 0 and _next_drive(drive, k) == i:
            n = len(drive.pieces[k].points) - 1
            return join(drive, k), k, n
    if not p.closed and j == len(p.points) - 1 and _next_drive(drive, i) is not None:
        return join(drive, i), i, j
    if wait_at(drive, i, j):
        return stop_at(drive, i, j, 0.0)
    raise ValueError("It starts or ends here: it stands anyway." if wait_at(drive, i, j) is not None
                     else "It does not stop here.")


# ----------------------------------------------------------------------------------------------- speed and heading dots

def _path(drive: D.Drive, i: int) -> D.Piece:
    p = D.piece_of(drive, i)
    if p.kind != "drive":
        raise ValueError("That place is not on a path.")
    return p


def set_key(drive: D.Drive, i: int, name: str, at: float, value: float, k: int | None = None) -> tuple:
    """A dot at ``at`` with ``value`` – a new one, or dot ``k`` moved and changed. -> (drive, the dot's number). A speed on
    the way is above 0: to stand still, use a stop."""
    p = _path(drive, i)
    at = min(max(D.number(at, "That place is not on the path."), 0.0), float(p.last))
    value = D.number(value, "That is not a number.")
    if name == SPEED and value <= 0.0:
        raise ValueError("A speed on the path is more than 0 – to let it stand, use Stop here.")
    keys = getattr(p, name)
    rows = [] if keys is None else [tuple(r) for r in keys]
    if k is not None:
        if not 0 <= k < len(rows):
            raise ValueError("That dot is gone.")
        del rows[k]
    gap = 0.02
    for a, _v in rows:                          # dragged onto another dot: right beside it, never one lost
        if abs(a - at) < gap:
            at = a + gap if at >= a else a - gap
            at = a - gap if at > p.last else a + gap if at < 0.0 else at
    rows.append((at, value))
    rows.sort()
    out = D.edit(drive, i, **{name: np.array(rows, float)})
    got = getattr(out.pieces[i], name)
    return out, int(np.argmin(np.abs(got[:, 0] - at)))


def delete_key(drive: D.Drive, i: int, name: str, k: int) -> D.Drive:
    keys = getattr(_path(drive, i), name)
    if keys is None or not 0 <= k < len(keys):
        raise ValueError("That dot is gone.")
    left = np.delete(keys, k, axis=0)
    return D.edit(drive, i, **{name: left if len(left) else None})


def speed_at(drive: D.Drive, i: int, at: float, cruise: float) -> float:
    """The speed asked for at a place: between the dots, or the drive's own speed when it has none."""
    p = _path(drive, i)
    if p.speed_keys is None or p.speed_keys[:, 1].max() <= 0.0:
        return cruise
    return _value(p, SPEED, at)


def heading_at(drive: D.Drive, i: int, at: float) -> float:
    p = _path(drive, i)
    return 0.0 if p.heading_keys is None else _value(p, HEADING, at)


# ---------------------------------------------------------------- a turn on the spot, a wait beside no path (task 0843c)

def turn_by(p: D.Piece, angle: float) -> D.Piece:
    """The same turn on the spot by another angle, as fast as before."""
    k = p.heading_keys
    was, t = (abs(float(k[-1, 1])), float(k[-1, 0])) if k is not None and len(k) else (0.0, 0.0)
    angle = D.number(angle, "That is not a number.")
    if abs(angle) < math.radians(1.0):
        raise ValueError("A turn of 0° is none: delete it instead.")
    last = t * abs(angle) / was if was > 0.0 else max(t, 10.0)
    return replace(p, heading_keys=np.array([(0.0, 0.0), (last, angle)]), seconds=round(last + max(p.seconds - t, 0.0), 2), samples=None)


def turned_by(p: D.Piece) -> float:
    """rad a turn on the spot turns (+ = to the left)."""
    k = p.heading_keys
    return float(k[-1, 1]) if k is not None and len(k) else 0.0


def set_own(drive: D.Drive, i: int, value: float) -> D.Drive:
    """Piece ``i``: a turn on the spot turns ``value`` rad, a wait takes ``value`` s."""
    p = D.piece_of(drive, i)
    if p.kind == "spin":
        q = turn_by(p, value)
    elif p.kind == "wait":
        q = replace(p, seconds=D.number(value, "A waiting time is a number of seconds, 0 or more.", 0.0), samples=None)
    else:
        raise ValueError("That place is on a path.")
    out = replace(drive, pieces=[*drive.pieces[:i], q, *drive.pieces[i + 1:]])
    D.check(out)
    return out


def own_waits(drive: D.Drive) -> list:
    """The waits that no point of a path stands for: beside a turn on the spot, or all alone."""
    kinds = [p.kind for p in drive.pieces]
    out = []
    for i, k in enumerate(kinds):
        if k != "wait":
            continue
        a = next((q for q in reversed(kinds[:i]) if q != "wait"), None)
        b = next((q for q in kinds[i + 1:] if q != "wait"), None)
        if a != "drive" and b != "drive":
            out.append(i)
    return out


def drop_own(drive: D.Drive, i: int) -> D.Drive:
    """A turn on the spot or a wait taken out."""
    p = D.piece_of(drive, i)
    left = [*drive.pieces[:i], *drive.pieces[i + 1:]]
    if not left:
        raise ValueError("That is all she does – remove the drive instead.")
    if len(p.points) and left[0].kind != "drive" and not len(left[0].points):          # (the first piece says where she lies)
        left[0] = replace(left[0], points=p.points)
    out = replace(drive, pieces=left)
    D.check(out)
    return out


# ----------------------------------------------------------------------------------------------------- more path

def extend(drive: D.Drive, points) -> D.Drive:
    """More clicks after the end. They carry the last path on; ones that set off backwards are a stretch of their own in
    the other gear: it stops, and backs up (or drives forwards again)."""
    P = np.asarray(points, float).reshape(-1, 2)
    i = next((k for k in range(len(drive.pieces) - 1, -1, -1) if drive.pieces[k].kind == "drive"), None)
    if i is None:
        raise ValueError("There is no path yet to go on from.")
    p = drive.pieces[i]
    here = p.points[0] if p.closed else p.points[-1]
    P = D.clean_points(np.vstack([here, P]))
    cv = D.curve_of(p)
    h = float(cv.heading(cv.length))
    w = P[1] - P[0]
    back = float(w @ np.array([math.cos(h), math.sin(h)])) < BACK_COS * math.hypot(*w)
    plain = i == len(drive.pieces) - 1 and not p.closed and not back
    if plain:
        keys = p.speed_keys
        if keys is not None:                    # it stood at the old end; that place is on the way now
            keys = keys[~((keys[:, 0] > p.last - 1e-6) & (keys[:, 1] <= 0.0))]
        return D.edit(drive, i, points=np.vstack([p.points, P[1:]]), end_dir=None, speed_keys=keys if keys is not None and len(keys) else None)
    new = D.Piece(points=P, reverse=(not p.reverse) if back else p.reverse, start_dir=None if back else (math.cos(h), math.sin(h)))
    out = replace(drive, pieces=[*drive.pieces, new])
    D.check(out)
    return out


def drop_piece(drive: D.Drive, i: int) -> D.Drive:
    """Piece ``i`` and all that comes after it taken off."""
    D.piece_of(drive, i)
    if i == 0:
        raise ValueError("That is the whole path – remove the drive instead.")
    return replace(drive, pieces=list(drive.pieces[:i]))


# ----------------------------------------------------------------------------------------------- what is said about it

def metres(track) -> float:
    """The way it really goes."""
    return float(np.hypot(np.diff(track.x), np.diff(track.y)).sum())


def off_line(track, tol: float) -> list:
    """The stretches of the real line that leave the path by more than ``tol``: [(first row, last row, the most in m)]."""
    bad = np.abs(track.off) > tol
    if not bad.any():
        return []
    e = np.diff(np.r_[0, bad.astype(np.int8), 0])
    return [(int(a), int(b) - 1, float(np.abs(track.off[a:b]).max()))
            for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0])]


# ------------------------------------------------------------------------------------------- lying on uneven ground

def along(xy: np.ndarray, step: float) -> tuple:
    """Places every ``step`` m along a way walked in rows -> (their xy, m of each, m of each row)."""
    d = np.r_[0.0, np.cumsum(np.hypot(np.diff(xy[:, 0]), np.diff(xy[:, 1])))]
    n = max(int(math.ceil(d[-1] / step)), 1)
    s = np.linspace(0.0, d[-1], n + 1) if d[-1] > 0.0 else np.zeros(1)
    keep = np.r_[True, np.diff(d) > 0.0]
    return np.stack([np.interp(s, d[keep], xy[keep, 0]), np.interp(s, d[keep], xy[keep, 1])], -1), s, d


def smooth(z: np.ndarray, ds: float, over: float) -> np.ndarray:
    """A running mean over ``over`` m of heights that lie ``ds`` m apart; the ends keep their own height."""
    n = int(over / max(ds, 1e-9)) // 2
    if n < 1 or len(z) < 3:
        return z
    pad = np.r_[np.full(n, z[0]), z, np.full(n, z[-1])]
    c = np.r_[0.0, np.cumsum(pad)]
    out = (c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1)
    flat = np.ptp(pad) < 1e-9
    return z if flat else out


def lie(z4: np.ndarray, ahead: float, side: float) -> tuple:
    """How it lies on four heights (n, 4: under its front, its back, its left, its right; ``ahead`` / ``side`` m from its
    middle) -> (height of its middle, slope ahead, slope to the left)."""
    return z4.mean(1), (z4[:, 0] - z4[:, 1]) / (2.0 * ahead), (z4[:, 2] - z4[:, 3]) / (2.0 * side)


def turns(heading: np.ndarray, ahead: np.ndarray, left: np.ndarray) -> np.ndarray:
    """(n, 3, 3): stands a thing that looks along +x upright on its place: its nose along ``heading`` and up the slope
    ``ahead``, its left side up the slope ``left``. Flat ground: exactly the turn about the vertical."""
    c, s = np.cos(heading), np.sin(heading)
    gx, gy = ahead * c - left * s, ahead * s + left * c           # the ground's slope in the world
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    f = np.stack([c, s, ahead], -1)                               # the heading seen from above stays
    f -= (f * n).sum(1)[:, None] * n
    f /= np.linalg.norm(f, axis=1)[:, None]
    return np.stack([f, np.cross(n, f), n], -1)
