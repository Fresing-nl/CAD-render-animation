"""Two (or more) modular transporters under one stiff load (task 0929; no Blender): where the second one goes, and the one plane both beds make.

``follow`` – the load is a bar from the first one's middle to the second one's: only its **angle** is worked out, so the distance is right by itself.
Going ahead the second one comes after on the first one's way. **Going back it leads**: its way is worked out first, the first one comes after on it.
Sideways, slantwise, round a point and on the spot both move as one stiff thing. It starts from where it really stands and comes onto the way softly.
``plane`` – all pairs of all of them as the pairs of ONE bed (``heavy_bed.level``): their heights go together, the load leans as one.

Metres, radians, one row a frame. Hand-over note: ``tasks/0889/DRIVE-API.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import heavy_bed as B
from . import heavy_drive as H

MOVES = 1e-9                            # m between two frames: less is standing
TURNS = 1e-10                           # rad between two frames
QUICKER = 1.75                          # the second one goes at most so much faster than the first one: a tighter bend takes it off the way
ONTO = 8.0                              # m or more over which it comes onto the way
STEP = .02                              # m between two looks when an angle is softened
SOFT = .20                              # m each side
DENSE = .02                             # m between two points of a kept way
OFF = .10                               # m beside the way that is worth a word
SAFE = .003                             # m of the stroke kept: the ground is asked again where the arms then stand


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


@dataclass
class Follow:
    angle: np.ndarray                   # the way from the second one's middle to the first one's (radians, never jumping)
    heading: np.ndarray                 # which way the second one looks
    off: float = 0.0                    # m it had to leave the way because a bend is too tight
    frame: int = 0                      # … and where that was most

    def place(self, x, y, apart) -> tuple:
        """(x, y) of the second one's middle; ``apart`` = a number or one a frame (seen from above)."""
        return x - apart * np.cos(self.angle), y - apart * np.sin(self.angle)


def _stretches(x, y, h) -> list:
    """[(first, last, "go" or "spin")]: what goes on without a stop or a turn-back."""
    dx, dy, dh = np.diff(x), np.diff(y), np.diff(h)
    go = np.hypot(dx, dy) > MOVES
    kind = np.where(go, 1, np.where(np.abs(dh) > TURNS, 2, 0))
    out, i, n = [], 0, len(kind)
    while i < n:
        if not kind[i]:
            i += 1
            continue
        j = i + 1
        while j < n and kind[j] == kind[i] and (kind[i] == 2 or dx[j] * dx[j - 1] + dy[j] * dy[j - 1] > 0):
            j += 1
        out.append((i, j, "go" if kind[i] == 1 else "spin"))
        i = j
    return out


def _goes(x, y, h) -> int:
    """How the first one goes along a stretch: 1 ahead, -1 back (the other follows the way), 0 as one stiff thing (slantwise, sideways, round a point)."""
    w = _wrap(np.arctan2(np.diff(y), np.diff(x)) - .5 * (h[1:] + h[:-1]))
    c, s = np.cos(w), np.abs(np.sin(w))
    ahead = float(np.median(c))
    if abs(ahead) < .5:
        return 0
    m = np.median(s)
    if m > .02 and np.ptp(np.unwrap(w)) < .01 or np.ptp(h) < 1e-4 and s.max() > .02:      # the same angle to the way, or it keeps looking one way
        return 0
    return 1 if ahead > 0 else -1


class _Way:
    """Points one after the other with the heading there."""

    def __init__(self, x, y, h):
        self.x, self.y, self.h = (np.asarray(v, float) for v in (x, y, h))

    def __add__(self, o):
        return _Way(np.r_[self.x, o.x], np.r_[self.y, o.y], np.r_[self.h, o.h + 2 * math.pi * round((self.h[-1] - o.h[0]) / (2 * math.pi))])

    def back(self):
        return _Way(self.x[::-1], self.y[::-1], self.h[::-1])

    def part(self, i, j):
        return _Way(self.x[i:j], self.y[i:j], self.h[i:j])


def _straight(x, y, h, way: float, far: float) -> _Way:
    """On from a point (left out itself), a point every quarter metre."""
    s = np.linspace(0.0, far, max(2, int(far / .25) + 1))[1:]
    return _Way(x + s * math.cos(way), y + s * math.sin(way), np.full(len(s), float(h)))


def _thin(x, y, h) -> tuple:
    """(the way without points closer than ``DENSE``, its first and last kept; metres gone at every frame; metres at every kept point)."""
    s = np.r_[0.0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    keep = np.r_[True, np.diff(np.floor(s / DENSE)) > 0]
    keep[-1] = True
    if len(keep) > 2 and s[-1] - s[np.nonzero(keep)[0][-2]] < 1e-9:
        keep[np.nonzero(keep)[0][-2]] = len(np.nonzero(keep)[0]) <= 2
    return _Way(x[keep], y[keep], h[keep]), s, s[keep]


def _ahead_on(way: _Way, sw, own, x, y, apart: float) -> tuple:
    """((n,) angle from the first one to the point of ``way`` that lies ``apart`` further on, (n,) the way's heading there). ``own`` = the metres of
    the way the first one stands at. It goes on from one frame to the next: never a jump to another part of the way."""
    wx, wy, wh = way.x.tolist(), way.y.tolist(), way.h.tolist()
    last = len(wx) - 1
    ang, head, m = np.empty(len(x)), np.empty(len(x)), None
    lo = np.searchsorted(sw, own + 1e-9).tolist()
    for k, (px, py) in enumerate(zip(x.tolist(), y.tolist())):
        far = lambda i: math.hypot(wx[i] - px, wy[i] - py)                          # noqa: E731
        m = min(max(lo[k], 1), last) if m is None else max(m, lo[k], 1)
        while m < last and far(m) < apart:
            m += 1
        while m - 1 > lo[k] and far(m - 1) >= apart:
            m -= 1
        ax, ay = (wx[m - 1], wy[m - 1]) if m - 1 >= lo[k] else (px, py)
        dx, dy, qx, qy = wx[m] - ax, wy[m] - ay, ax - px, ay - py
        a, b, c = dx * dx + dy * dy, qx * dx + qy * dy, qx * qx + qy * qy - apart * apart
        t = min(max((-b + math.sqrt(max(b * b - a * c, 0.0))) / a, 0.0), 1.0) if a > 0 else 1.0
        ang[k] = math.atan2(qy + t * dy, qx + t * dx)
        head[k] = wh[m - 1] + t * (wh[m] - wh[m - 1])
    return np.unwrap(ang), head


def _ease(v):
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3 - 2 * v)


def follow(x, y, h, other) -> Follow:
    """The second one's way for the first one's middle at ``x``, ``y`` looking to ``h`` at every frame (softened already: ``heavy_drive.calm``).
    ``other`` = (x, y, heading) where the second one stands at first."""
    x, y, h = (np.asarray(v, float) for v in (x, y, h))
    h = np.unwrap(h)
    n = len(x)
    apart = math.hypot(x[0] - other[0], y[0] - other[1])
    if apart < .5:
        raise ValueError("the two stand on the same spot")
    now = math.atan2(y[0] - other[1], x[0] - other[0])
    now += 2 * math.pi * round((h[0] - now) / (2 * math.pi))
    turned = math.pi * round(float(other[2] - h[0]) / math.pi)      # one that looks the other way keeps looking the other way
    look = float(other[2]) - turned
    angle, heading, out = np.empty(n), np.empty(n), Follow(None, None)
    long = 1.5 * apart + 4.0

    def bar(k, ang, own) -> _Way:
        """As if it had come straight along the load: from far behind the second one to the first one."""
        t = np.linspace(1.0, 0.0, max(3, int(apart / .25)))
        rx, ry = x[k] - apart * math.cos(ang), y[k] - apart * math.sin(ang)
        near = _Way(rx + (1 - t) * (x[k] - rx), ry + (1 - t) * (y[k] - ry), h[k] + t * (own - h[k]))
        return _straight(rx, ry, own, ang + math.pi, long).back() + near
    trail, at = None, 0
    for i, j, kind in _stretches(x, y, h):
        angle[at:i + 1], heading[at:i + 1] = now, look
        r = slice(i, j + 1)
        how = _goes(x[r], y[r], h[r]) if kind == "go" else 0
        if not how:
            angle[r], heading[r] = now + h[r] - h[i], look + h[r] - h[i]
            trail = None
        else:
            trail = trail if trail is not None else bar(i, now, look)
            mine, own, sw = _thin(x[r], y[r], h[r])
            if how > 0:                                             # it comes after: looked at from the end, the same as leading
                whole = trail + mine.part(1, len(mine.x))
                back = whole.back()
                s = np.r_[0.0, np.cumsum(np.hypot(np.diff(back.x), np.diff(back.y)))]
                a, look_ = _ahead_on(back, s, (own[-1] - own)[::-1], x[r][::-1], y[r][::-1], apart)
                want, look_ = np.unwrap(a[::-1] + math.pi), look_[::-1]
                trail = whole
            else:                                                   # it leads: on along the way that was drawn, then where it came from, else straight on
                way = math.atan2(mine.y[-1] - mine.y[max(len(mine.x) - 4, 0)], mine.x[-1] - mine.x[max(len(mine.x) - 4, 0)])
                on, old = mine, trail.back()
                q = np.hypot(old.x - mine.x[-1], old.y - mine.y[-1])
                k = int(np.argmin(q))
                if q[k] < .3 and k + 2 < len(old.x):
                    k += 1 if math.cos(math.atan2(old.y[k] - mine.y[-1], old.x[k] - mine.x[-1]) - way) < .7 else 0
                    if math.cos(math.atan2(old.y[k + 1] - old.y[k], old.x[k + 1] - old.x[k]) - way) > .985 and \
                            math.cos(math.atan2(old.y[k] - mine.y[-1], old.x[k] - mine.x[-1]) - way) > .985:
                        on = on + old.part(k, len(old.x))
                e = math.atan2(on.y[-1] - on.y[-2], on.x[-1] - on.x[-2]) if on is not mine else way
                on = on + _straight(on.x[-1], on.y[-1], on.h[-1], e, long)
                s = np.r_[0.0, np.cumsum(np.hypot(np.diff(on.x), np.diff(on.y)))]
                a, look_ = _ahead_on(on, s, own, x[r], y[r], apart)
                want = np.unwrap(a + math.pi)
                trail = on.part(int(np.searchsorted(s, own[-1] - 1e-9)), len(on.x)).back()
            want = want + 2 * math.pi * round((now - want[0]) / (2 * math.pi))
            look_ = look_ + 2 * math.pi * round((look - look_[0]) / (2 * math.pi))
            d, dh = now - want[0], look - look_[0]
            left = 0.0
            if max(abs(d), abs(dh)) * apart > .01:                  # it stands beside that way: it drives off as it looks and comes onto it
                on = _ease(own / (max(apart, ONTO) * max(1.0, abs(d) / .5, abs(dh) / .5)))
                left = float(1.0 - on[-1]) * abs(want[-1] - now) * apart
                want, look_ = now + on * (want - now), look + on * (look_ - look)
            angle[r], off = _held(x[r], y[r], want, now, apart)
            angle[r], heading[r] = _calm(own, angle[r]), _calm(own, look_)
            if off[0] > out.off:
                out.off, out.frame = off[0], i + off[1]
            if abs(angle[j] - want[-1]) * apart > .01 or left > .01:
                trail = None                                        # (it does not stand on that way: the next one starts from the load's line)
        now, look, at = float(angle[j]), float(heading[j]), j
    angle[at:], heading[at:] = now, look
    out.angle, out.heading = angle, heading + turned
    return out


def _calm(own, v) -> np.ndarray:
    """Corners in an angle taken off over the **metres** gone (in time a stop would throw the wheels about: there it hardly goes on)"""
    if own[-1] < 4 * STEP or np.ptp(v) < 1e-9:
        return v
    s = np.linspace(0.0, own[-1], int(own[-1] / STEP) + 1)
    k = int(round(SOFT / (s[1] - s[0])))
    return np.interp(own, s, B.soft(B.soft(np.interp(s, own, v), k), k))


def _held(x, y, want, now: float, apart: float) -> tuple:
    """The angle ``want`` as far as the second one can go so fast; ((m, frame) it is most beside the way)."""
    dx, dy = np.diff(x), np.diff(y)
    go = np.hypot(dx, dy)
    m = .5 * (want[1:] + want[:-1])
    side = np.abs(np.hypot(dx + apart * np.sin(m) * np.diff(want), dy - apart * np.cos(m) * np.diff(want)))
    if (side <= QUICKER * go + 1e-6).all():
        return want, (0.0, 0)
    out, a, worst = np.empty(len(want)), now, (0.0, 0)
    out[0] = a
    for k, (p, q, g) in enumerate(zip(dx.tolist(), dy.tolist(), go.tolist())):
        c, s = math.cos(a), math.sin(a)
        along, across = p * c + q * s, -p * s + q * c
        # the second one's step: ``along`` the load, ``across - apart * turn`` beside it
        most = math.sqrt(max((QUICKER * g) ** 2 - along * along, 0.0))
        a = min(max(float(want[k + 1]), a + (across - most) / apart), a + (across + most) / apart)
        out[k + 1] = a
        worst = max(worst, (abs(float(want[k + 1]) - a) * apart, k + 1))
    return out, worst


# ------------------------------------------------------------------------------------------------- one plane for all their beds

@dataclass
class Part:
    """One transporter of those under one load, for ``plane``."""
    m: object                           # heavy_ride.Machine
    x: np.ndarray
    y: np.ndarray
    h: np.ndarray
    ground: np.ndarray                  # (frames, pairs)
    up: float = 0.0                     # m its bed stands higher than the first one's, as they were put down
    name: str = ""


@dataclass
class Plane:
    beds: list                          # [(z, a, b)] for every part: its bed's middle and its slopes, ahead and to its left
    long: np.ndarray                    # the load's slope along the bar (+ = the first one's end up) …
    side: np.ndarray
    needs: np.ndarray                   # the slope it would take for every pair to reach the ground
    hangs: float
    said: list


def plane(parts, angle, height, lean, most, fps: float, metres=None) -> Plane:
    """The beds of ``parts`` (the first one leads) as one stiff plane on the ground under all their pairs. ``height`` = the first one's bed above the mean
    ground, ``lean`` = the slopes asked along the load and across it, ``most`` = how far it may lean."""
    c, s = np.cos(angle), np.sin(angle)
    x0, y0 = .5 * (parts[0].x + parts[-1].x), .5 * (parts[0].y + parts[-1].y)
    room = min(.5 * (p.m.t.high - p.m.t.low) for p in parts) - SAFE
    P, g, shift, who = [], [], [], []
    for p in parts:
        T = H.turntables(p.x, p.y, p.h, p.m.places) - np.stack([x0, y0], -1)[:, None]
        P.append(np.stack([T[..., 0] * c[:, None] + T[..., 1] * s[:, None], T[..., 1] * c[:, None] - T[..., 0] * s[:, None]], -1))
        own = .5 * (p.m.t.high + p.m.t.low) - p.up
        g.append(p.ground + own)
        shift.append(np.full(p.ground.shape[1], own))
        who += [f"{i} of '{p.name}'" if p.name else i for i in p.m.numbers]
    P, g = np.concatenate(P, 1), np.concatenate(g, 1)
    bed = B.level(g, P, -room, room, np.asarray(height, float) - float(np.concatenate(shift).mean()), lean, most, fps, who, metres)
    beds = []
    for p in parts:
        dx, dy = p.x - x0, p.y - y0
        z = bed.z + bed.a * (dx * c + dy * s) + bed.b * (dy * c - dx * s) + p.up
        cr, sr = np.cos(p.h - angle), np.sin(p.h - angle)
        beds.append((z, bed.a * cr + bed.b * sr, bed.b * cr - bed.a * sr))
    return Plane(beds, bed.a, bed.b, bed.needs, float(bed.hangs.max()), list(bed.said))
