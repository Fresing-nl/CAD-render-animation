"""Ready manoeuvres of a driven vessel (task 0843c): come alongside a quay, push on at a turbine, turn on the spot, tow a
barge, hold her place. No Blender. ``tasks/0843/MANOEUVRES-API.md`` is the note for those who use it.

Every function gives **ordinary pieces** of a drive (``core/drive.py``: paths, waits, turns) that are put behind what is there
already, so the dots, stops and speeds of the drive tool change them afterwards. A place is (x, y, heading) of her **pivot**
(``core/drive_vessel.py``), metres and radians in the scene.

**Against something** (``AGAINST``): the wait at the end of coming alongside or pushing on is a plain wait whose ``extra`` says
where she touches: ``{"against": "side" | "bow" ("off": she is pushed clear by hand), "at": [x, y], "heading": h}``. Her path ends a hand's breadth before it; the
planner (``lie_against``, through ``drive_plan.WAITS``) lets her come up to it softly and she stays there. A line that was changed
so that she ends somewhere else gives an ordinary wait, and says so.

**Pushing on in waves** (``held_bow``): a fender holds the bow by friction. The water may go up and down by 1.5 m in all
before the bow slips on it (CTV operators' limit); less, and the bow stays at its height while her stern goes on moving.

**Towed** (``tow``): the barge's bow follows the line: nothing while it is slack, softly taken up, never further from the tug
than the line is long; the barge herself swings in behind her bow.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from . import drive_edit as E
from . import drive_plan as P
from .drive import Drive, Piece, State
from .drive_controls import Controls

KNOT = 1852.0 / 3600.0
AGAINST = "against"
HARBOUR = 6.0 * KNOT              # m/s: no faster on the way to a quay or a turbine
CREEP = 0.8                       # m/s: the last length before a turbine
ASIDE = 0.35                      # m/s sideways to the quay
HAND = 0.8                        # m: her path ends this much before she touches
SOFT = 0.12                       # m/s: about how fast she comes up over the last bit
PUSH = 0.35                       # her lever while she pushes on
LEAN = 0.3                        # her side thrusters just after she came alongside …
LEAN_S = 6.0                      # … and how long until they rest
GRIP = 0.75                       # m: the bow slips when the water goes further than this from where it is held (1.5 m in all)


@dataclass
class Berth:
    """Where she touches: her pivot's place there, and which way it is out from what she touches (rad)."""
    x: float
    y: float
    heading: float
    out: float

    def off(self, d: float) -> tuple:
        return self.x + d * math.cos(self.out), self.y + d * math.sin(self.out)


# ------------------------------------------------------------------------------------------------- where a drive is

def _heading_at(p: Piece, model, end: bool) -> float:
    cv = D.curve_of(p, model)
    i = -1 if end else 0
    return float(cv.dir[i]) + float(P._heading_off(p, cv, cv.ss)[i]) + (math.pi if p.reverse else 0.0)


def places(drive: Drive, model=None) -> list:
    """[((x, y, heading) at its start, the same at its end)] of every piece, as the drive says it (not as she really gets there)."""
    out, now = [], None
    for p in drive.pieces:
        if p.kind == "drive":
            a = (*map(float, p.points[0]), _heading_at(p, model, False))
            q = p.points[0] if p.closed else p.points[-1]
            b = (*map(float, q), _heading_at(p, model, True))
        else:
            if now is None:
                xy = p.points[0] if len(p.points) else next((q.points[0] for q in drive.pieces if len(q.points)), (0.0, 0.0))
                now = (float(xy[0]), float(xy[1]), first_heading(drive, model))
            a = b = now
            if p.kind == "spin" and p.heading_keys is not None and len(p.heading_keys):
                b = (a[0], a[1], a[2] + float(p.heading_keys[-1, 1]))
            t = touches(p)
            if t is not None:
                b = (*t["at"], D.nearest_turn(t["heading"], a[2]))
        out.append((a, b))
        now = b
    return out


def first_heading(drive: Drive, model=None) -> float:
    if drive.heading is not None:
        return float(drive.heading)
    p = next((q for q in drive.pieces if q.kind == "drive"), None)
    return _heading_at(p, model, False) if p is not None else 0.0


def end_of(drive: Drive, model=None) -> tuple:
    return places(drive, model)[-1][1]


def touches(p: Piece) -> dict | None:
    """What a wait's ``extra`` says about where she touches, when it is whole: {"how", "at", "heading"}."""
    how, at, h = (p.extra.get(k) for k in (AGAINST, "at", "heading")) if p.kind == "wait" else (None, None, None)
    try:
        at, h = (float(at[0]), float(at[1])), float(h)
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return {"how": how, "at": at, "heading": h} if how in ("bow", "side", "off") and math.isfinite(sum(at) + h) else None


# --------------------------------------------------------------------------------------------------- the five

def _way(points, **kw) -> Piece:
    return Piece(points=np.array(points, float), **kw)


def _dir(h: float) -> tuple:
    return math.cos(h), math.sin(h)


def _apart(points, least: float) -> list:
    """Points that lie nearer than ``least`` to the one before them are left out; the ends stay."""
    out = [points[0]]
    for q in points[1:-1]:
        if math.dist(q, out[-1]) >= least and math.dist(q, points[-1]) >= least:
            out.append(q)
    return [*out, points[-1]]


def _against(how: str, b: Berth, seconds: float) -> Piece:
    return Piece(kind="wait", seconds=float(seconds),
                 extra={AGAINST: how, "at": [round(b.x, 4), round(b.y, 4)], "heading": round(D.wrap(b.heading), 6)})


def away(drive: Drive | None, model, room: float = 0.0) -> list:
    """The pieces that take her clear of what the last wait holds her against, before she goes on ([]: she is free), ``room`` m to
    the side at least (she is about to turn there)."""
    p = drive.pieces[-1] if drive is not None and drive.pieces else None
    t = touches(p) if p is not None else None
    if t is None:
        return []
    x, y, h = end_of(drive, model)
    if t["how"] == "bow":
        d = 1.5 * model.length
        return [_way([(x, y), (x - d * math.cos(h), y - d * math.sin(h))], reverse=True, speed_keys=np.array([(0.5, 1.5)]))]
    out = float(p.extra.get("out", h + math.pi / 2.0))
    if model.side_speed <= 0.0 or model.spin_rate <= 0.0:                   # pushed off by hand, then ahead and out in a wide bend
        L, d = model.length, min(max(0.1 * model.length, 1.0), 2.9)
        b = Berth(x + d * math.cos(out), y + d * math.sin(out), h, out)
        at = lambda a, o: (b.off(o)[0] + a * math.cos(h), b.off(o)[1] + a * math.sin(h))              # noqa: E731
        return [_against("off", b, 0.0), _way([(b.x, b.y), at(1.5 * L, 0.12 * L), at(3.5 * L, 1.1 * L)], start_dir=_dir(h),
                                              speed_keys=np.array([(0.5, min(1.5, model.cruise_speed))]))]
    d, turn = max(0.75 * model.vessel.beam, 5.0, room), D.wrap(h - out)
    return [_way([(x, y), (x + d * math.cos(out), y + d * math.sin(out))], heading_keys=np.array([(0.0, turn), (1.0, turn)]),
                 speed_keys=np.array([(0.5, _aside(model))]))]


def _aside(model) -> float:
    return min(ASIDE, 0.6 * model.side_speed)


def nearer_way(face: float, start: tuple, at: tuple, length: float) -> float:
    """Of the two ways to lie along a quay whose face runs along ``face`` (rad): the one she comes in, or already looks."""
    d = math.dist(start[:2], at[:2])
    h = math.atan2(at[1] - start[1], at[0] - start[0]) if d > 1.5 * length else start[2]
    return face if math.cos(h - face) >= 0.0 else face + math.pi


def _round(model) -> float:
    """m: the bends of a ready way – what she does easily, at a speed that is still worth it."""
    return max(1.25 * model.length, 1.2 * model.radius if model.spin_rate <= 0.0 or model.side_speed <= 0.0 else 0.0)


def _words(a, b, d) -> list:
    """The six shortest kinds of way with bends of radius 1 between two headings, ``d`` apart (Dubins): [(letters, three lengths)]."""
    tau = 2.0 * math.pi
    sa, sb, ca, cb, cab = math.sin(a), math.sin(b), math.cos(a), math.cos(b), math.cos(a - b)
    out = []
    q = 2.0 + d * d - 2.0 * cab + 2.0 * d * (sa - sb)
    if q >= 0.0:
        w = math.atan2(cb - ca, d + sa - sb)
        out.append(("LSL", (w - a) % tau, math.sqrt(q), (b - w) % tau))
    q = 2.0 + d * d - 2.0 * cab + 2.0 * d * (sb - sa)
    if q >= 0.0:
        w = math.atan2(ca - cb, d - sa + sb)
        out.append(("RSR", (a - w) % tau, math.sqrt(q), (w - b) % tau))
    q = -2.0 + d * d + 2.0 * cab + 2.0 * d * (sa + sb)
    if q >= 0.0:
        p = math.sqrt(q)
        w = math.atan2(-ca - cb, d + sa + sb) - math.atan2(-2.0, p)
        out.append(("LSR", (w - a) % tau, p, (w - b) % tau))
    q = -2.0 + d * d + 2.0 * cab - 2.0 * d * (sa + sb)
    if q >= 0.0:
        p = math.sqrt(q)
        w = math.atan2(ca + cb, d - sa - sb) - math.atan2(2.0, p)
        out.append(("RSL", (a - w) % tau, p, (b - w) % tau))
    q = (6.0 - d * d + 2.0 * cab + 2.0 * d * (sa - sb)) / 8.0
    if abs(q) <= 1.0:
        p = tau - math.acos(q)
        t = (a - math.atan2(ca - cb, d - sa + sb) + p / 2.0) % tau
        out.append(("RLR", t, p, (a - b - t + p) % tau))
    q = (6.0 - d * d + 2.0 * cab - 2.0 * d * (sa - sb)) / 8.0
    if abs(q) <= 1.0:
        p = tau - math.acos(q)
        t = (-a - math.atan2(ca - cb, d + sa - sb) + p / 2.0) % tau
        out.append(("LRL", t, p, (b - a - t + p) % tau))
    return out


def route(start: tuple, end: tuple, r: float, room) -> tuple:
    """(points, their room) of a short way from one (x, y, heading) to another with bends of radius ``r``. ``room(poses (n, 3))``: how much
    room there is at the worst of them (m, below 0: she touches); a way with room is taken before a shorter one without."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    way = math.atan2(dy, dx)
    best = None
    for name, *lengths in _words(D.wrap(start[2] - way) % (2.0 * math.pi), D.wrap(end[2] - way) % (2.0 * math.pi), math.hypot(dx, dy) / r):
        x, y, h = (float(v) for v in start[:3])
        points, poses = [(x, y)], [(x, y, h)]
        for turn, n in zip(name, lengths):
            if n < 1e-3:
                continue
            k = max(int(math.ceil(n / math.radians(40.0))), 1) if turn != "S" else 1
            sub = 6 if turn != "S" else max(int(n * 4), 4)
            for i in range(k * sub):
                step = n / (k * sub)
                w = 0.0 if turn == "S" else step if turn == "L" else -step
                chord = r * (step if w == 0.0 else 2.0 * math.sin(step / 2.0))
                x, y, h = x + chord * math.cos(h + w / 2.0), y + chord * math.sin(h + w / 2.0), h + w
                poses.append((x, y, h))
                if (i + 1) % sub == 0:
                    points.append((x, y))
        free = room(np.array(poses))
        rank = (min(free, 0.0) * 1e3 - r * sum(lengths))
        if best is None or rank > best[0]:
            best = rank, points, free
    points = best[1]
    points[-1] = (float(end[0]), float(end[1]))
    return _apart(points, 0.3 * r), best[2]


def _shy(model, room, quays):
    """``room`` that also keeps her clear of the ``quays`` (berths) she lay at before, near them."""
    others = [(q, _room(model, q, 0.5 * model.vessel.beam, 0.0)) for q in quays]

    def free(P_):
        near = [f(P_[on]) for q, f in others for on in [np.hypot(P_[:, 0] - q.x, P_[:, 1] - q.y) < 4.0 * model.length] if on.any()]
        return min([room(P_), *near])
    return free if others else room


def berths(drive: Drive | None) -> list:
    """The quays she comes alongside in a drive."""
    return [Berth(*t["at"], t["heading"], float(p.extra.get("out", t["heading"] + math.pi / 2.0)))
            for p in (drive.pieces if drive is not None else ()) for t in [touches(p)] if t is not None and t["how"] == "side"]


def _up_to(model, start: tuple, end: tuple, room) -> tuple:
    """([the piece that backs her off first, when she lies too near to turn], where the way starts, its points)."""
    r = _round(model)
    pts, free = route(start, end, r, room)
    for k in (2.0, 4.0, 6.0) if free < 0.0 else ():
        d = k * model.length
        back = (start[0] - d * math.cos(start[2]), start[1] - d * math.sin(start[2]), start[2])
        more, wide = route(back, end, r, room)
        if wide >= 0.0 and room(np.array([back])) >= 0.0:
            return [_way([start[:2], back[:2]], reverse=True, speed_keys=np.array([(0.5, min(2.0, 0.8 * model.u_back))]))], back, more
    return [], start, pts


def _room(model, b: Berth, wall: float, spare: float | None = None):
    """``route``'s ``room`` beside a face that lies ``wall`` m from her pivot's berth: her corners stay before it."""
    ox, oy = _dir(b.out)
    spare = min(0.03 * model.length + 0.3, 2.0) if spare is None else spare
    front, back, half = 0.5 * model.length - model.x_ref, -0.5 * model.length - model.x_ref, 0.5 * model.vessel.beam

    def free(q):
        c, s = np.cos(q[:, 2]), np.sin(q[:, 2])
        d = (q[:, 0] - b.x) * ox + (q[:, 1] - b.y) * oy + wall
        lean, side = c * ox + s * oy, np.abs(-s * ox + c * oy) * half
        return float((d + np.minimum(front * lean, back * lean) - side).min() - spare)
    return free


def alongside(model, start: tuple, b: Berth, seconds: float = 30.0, quays=(), carried: bool = False) -> list:
    """From ``start`` to the quay: with side thrusters she stops beside her berth and goes sideways to it; without, she comes in
    at a small angle and straightens up. ``quays``: where she lay before (``berths``). ``carried``: there is a current or a wind –
    she stops further off, for she points into it."""
    L, B = model.length, model.vessel.beam
    c, s = _dir(b.heading)
    wait = _against("side", b, seconds)
    wait.extra["out"] = round(D.wrap(b.out), 6)
    end = b.off(HAND)
    fast = min(HARBOUR, model.cruise_speed)
    room = _shy(model, _room(model, b, 0.5 * B), quays)
    if model.side_speed <= 0.0 or model.spin_rate <= 0.0:
        wide = 0.5 * B + 0.15 * L if carried else 0.0                        # set onto it or off it: the last metres by hand
        end = b.off(HAND + wide)
        a, near = b.off(max(1.3 * B, 0.35 * L, 4.0) + wide), b.off(0.45 * B + HAND + wide)
        a = (a[0] - 3.0 * L * c, a[1] - 3.0 * L * s)
        first, start, way = _up_to(model, start, (*a, b.heading), room)
        pts = [*way, (near[0] - 1.2 * L * c, near[1] - 1.2 * L * s), end]
        k = len(pts) - 1
        return [*first, _way(pts, start_dir=_dir(start[2]), end_dir=(c, s),
                             speed_keys=np.array([(0.5, fast), (k - 1.98, fast), (k - 0.98, min(1.5, fast)), (k - 0.3, min(0.8, fast))])), wait]
    out, at = [], start
    off = b.off(max(0.75 * B, 5.0) + (0.3 * L if carried else 0.0))
    if math.dist(start[:2], off) > 1.5 * L:
        lead = (off[0] - L * c, off[1] - L * s)
        first, start, way = _up_to(model, start, (*lead, b.heading), room)
        out += first
        out.append(_way([*way, off], start_dir=_dir(start[2]), end_dir=(c, s),
                        speed_keys=np.array([(0.5, fast)])))
        at = (*off, b.heading)
    else:                                                                    # near it already: round on the spot, then over
        turn = D.wrap(b.heading - start[2])
        if abs(turn) > math.radians(8.0):
            out.append(turned(model, turn))
            at = (*start[:2], b.heading)
        if (start[0] - off[0]) * math.cos(b.out) + (start[1] - off[1]) * math.sin(b.out) > 0.0 and math.dist(at[:2], off) > 0.25 * L:
            way = math.atan2(off[1] - at[1], off[0] - at[0])
            turn = D.wrap(b.heading - way)
            out.append(_way([at[:2], off], heading_keys=np.array([(0.0, turn), (1.0, turn)]), speed_keys=np.array([(0.5, 1.0)])))
            at = (*off, b.heading)
    way = math.atan2(end[1] - at[1], end[0] - at[0])
    if math.dist(at[:2], end) > 0.05:
        out.append(_way([at[:2], end], speed_keys=np.array([(0.5, _aside(model))]),
                        heading_keys=np.array([(0.0, D.wrap(at[2] - way)), (1.0, D.wrap(b.heading - way))])))
    return [*out, wait]


def push_on(model, start: tuple, b: Berth, seconds: float = 30.0, quays=()) -> list:
    """From ``start`` straight up to a turbine or anything else she pushes on with her bow."""
    L = model.length
    c, s = _dir(b.heading)
    end = b.off(HAND)
    fast = min(HARBOUR, model.cruise_speed)
    before = (end[0] - start[0]) * c + (end[1] - start[1]) * s               # m she has before her
    beside = abs(-(end[0] - start[0]) * s + (end[1] - start[1]) * c)
    first = []
    if 0.3 * L < before and beside < 0.05 * before and abs(D.wrap(start[2] - b.heading)) < math.radians(5.0):
        pts = [start[:2], *([(end[0] - 1.4 * L * c, end[1] - 1.4 * L * s)] if before > 2.2 * L else []), end]
    else:
        line = (end[0] - 1.4 * L * c, end[1] - 1.4 * L * s)
        first, start, way = _up_to(model, start, (*line, b.heading), _shy(model, _room(model, b, 0.5 * L - model.x_ref), quays))
        pts = [*way, end]
    k = len(pts) - 1
    keys = [(0.5, fast), (k - 0.99, fast), (k - 0.6, min(CREEP, fast))] if k > 1 else [(0.5, min(CREEP, fast))]
    return [*first, _way(pts, start_dir=_dir(start[2]), end_dir=(c, s), speed_keys=np.array(keys)), _against("bow", b, seconds)]


def turned(model, angle: float) -> Piece:
    """A turn on the spot by ``angle`` rad (+ = to port), as fast as she easily does it."""
    if model.spin_rate <= 0.0:
        raise ValueError(f"The {model.name} cannot turn on the spot: she has no bow thruster and one propeller. Draw her a bend.")
    if abs(angle) < math.radians(1.0):
        raise ValueError("A turn of 0° is none: type how far she turns.")
    seconds = abs(angle) / (0.75 * model.spin_rate) + model.yaw_t
    return Piece(kind="spin", seconds=round(seconds + 2.0 * model.yaw_t, 2), heading_keys=np.array([(0.0, 0.0), (seconds, angle)]))


def set_turn(p: Piece, angle: float) -> Piece:
    """The same turn by another angle, as fast as before."""
    return E.turn_by(p, angle)


def held(seconds: float) -> Piece:
    """She holds her place: a wait."""
    if seconds <= 0.0:
        raise ValueError("Holding her place takes more than 0 seconds.")
    return Piece(kind="wait", seconds=float(seconds))


def ahead(model, start: tuple, metres: float, top: float) -> list:
    """Straight on, no faster than ``top`` m/s: what a tug does with a barge when nothing is drawn yet."""
    c, s = _dir(start[2])
    return [_way([start[:2], (start[0] + metres * c, start[1] + metres * s)], speed_keys=np.array([(0.5, min(top, model.cruise_speed))]))]


def add(drive: Drive | None, pieces: list, start: tuple, kind: str = "", preset: str = "") -> Drive:
    """``pieces`` behind what ``drive`` does already (None: a new drive that begins at ``start``)."""
    pieces = [replace(p) for p in pieces]
    if drive is None:
        if pieces[0].kind != "drive":
            pieces[0].points = np.array([start[:2]], float)
        out = Drive(kind, preset, pieces, heading=float(start[2]) if pieces[0].kind != "drive" else None)
    else:
        old = next((q for q in reversed(drive.pieces) if q.kind == "drive"), None)
        q = next((q for q in pieces if q.kind != "wait"), None)
        if old is not None and q is not None and q.kind == "drive":                            # it goes on from her path's own end: one place, one dot
            end = old.points[0] if old.closed else old.points[-1]
            if math.dist(end, q.points[0]) < 3.0:
                q.points = np.vstack([end, q.points[1:]])
        out = replace(drive, pieces=[*drive.pieces, *pieces], extra=dict(drive.extra))
    D.check(out)
    return out


def go_on(drive: Drive, points, model) -> Drive:
    """More path drawn after the end (``drive_edit.extend``): first clear of what she lies against, and after a turn on the spot – or
    when she only turned or held her place so far – from where she lies, the way she looks then."""
    clear = away(drive, model)
    if clear:
        drive = add(drive, clear, end_of(drive, model))
    k = next((i for i in range(len(drive.pieces) - 1, -1, -1) if drive.pieces[i].kind != "wait"), None)
    if k is not None and drive.pieces[k].kind == "drive":
        return E.extend(drive, points)
    x, y, h = end_of(drive, model)
    P = D.clean_points(np.vstack([(x, y), np.asarray(points, float).reshape(-1, 2)]))
    out = replace(drive, pieces=[*drive.pieces, _way(P, start_dir=_dir(h))])
    D.check(out)
    return out


# ------------------------------------------------------------------------------------------- up to it, and there

def _hermite(a: float, b: float, va: float, seconds: float, t):
    """From ``a`` moving at ``va`` to a standstill at ``b`` -> (place, speed) at ``t``."""
    q = np.clip(t / seconds, 0.0, 1.0)
    d, m = b - a, va * seconds
    x = a + m * q + (3.0 * d - 2.0 * m) * q * q + (m - 2.0 * d) * q ** 3
    v = (m + 2.0 * (3.0 * d - 2.0 * m) * q + 3.0 * (m - 2.0 * d) * q * q) / seconds
    return x, np.where(t >= seconds, 0.0, v)


def _near(model) -> float:
    """m from where she would touch: nearer than this she comes up to it."""
    return max(0.15 * model.length, min(1.2 * model.length, 15.0))


def _overhang(model, h, b: Berth):
    """m her corners reach nearer to the face at headings ``h`` than when she lies along it."""
    L, B = model.length, model.vessel.beam
    d = np.asarray(h, float) - b.out
    ends = [(e - model.x_ref) * np.cos(d) - q * np.sin(d) for e in (-0.5 * L, 0.5 * L) for q in (-0.5 * B, 0.5 * B)]
    return np.maximum(-np.min(ends, axis=0) - 0.5 * B, 0.0)


def lie_against(p: Piece, ctx) -> P.Rows | object:
    """The planner's rows of a wait against something (``drive_plan.WAITS``)."""
    s, model, t = ctx.state, ctx.model, touches(p)
    far = math.dist((s.x, s.y), t["at"]) if t is not None else math.inf
    if t is None or far > _near(model) or abs(D.wrap(t["heading"] - s.heading)) > math.radians(50.0):
        if t is not None:
            ctx.notes.append(ctx.tag + f"she ends {D.length_text(far)} from where she would touch, so she just waits there. "
                             "Do the manoeuvre again, or drag the end back.")
        return P._wait(p.seconds, p.hold, ctx)
    c, q = math.cos(s.heading), math.sin(s.heading)
    f = ctx.surface.flow(s.x, s.y, s.t) if ctx.surface is not None else (0.0, 0.0)
    vx, vy = s.u * c - s.v * q + f[0], s.u * q + s.v * c + f[1]
    to = D.nearest_turn(t["heading"], s.heading)
    ux, uy = ((t["at"][0] - s.x) / far, (t["at"][1] - s.y) / far) if far > 1e-6 else (0.0, 0.0)
    in_ = max(vx * ux + vy * uy, 0.0)
    easy = max(1.5 * far / min(SOFT + 0.07 * max(far - 1.0, 0.0), ASIDE), abs(to - s.heading) / math.radians(0.5), 3.0)
    if in_ > 1e-6:
        easy = max(min(easy, 3.0 * far / in_), 1.0)                                      # she does not go past it and back
    n = max(int(math.ceil(easy / 0.1)), 2)
    tt = np.unique(np.r_[np.linspace(0.0, easy, n + 1), easy + np.arange(0.0, min(p.seconds, LEAN_S + 4.0), 0.5), easy + p.seconds])
    a = np.zeros((len(tt), len(P.ROW)))
    R = P.R
    x, gx = _hermite(s.x, t["at"][0], vx, easy, tt)
    y, gy = _hermite(s.y, t["at"][1], vy, easy, tt)
    h, r = _hermite(s.heading, to, s.r, easy, tt)
    if t["how"] == "side":                                       # she comes in at an angle: her corners stay off it while she straightens up
        b = Berth(*t["at"], to, float(p.extra.get("out", to + math.pi / 2.0)))
        ox, oy = math.cos(b.out), math.sin(b.out)
        more = np.maximum(_overhang(model, h, b) - (x - b.x) * ox - (y - b.y) * oy - 1e-3, 0.0)
        if more.max() > 0.0:
            x, y = x + more * ox, y + more * oy
            gx, gy = np.gradient(x, tt), np.gradient(y, tt)
    a[:, 0], a[:, 1], a[:, 2], a[:, 3] = tt, x, y, h
    ch, sh = np.cos(h), np.sin(h)
    wx, wy = gx - f[0], gy - f[1]
    a[:, R["u"]], a[:, R["v"]], a[:, R["r"]] = wx * ch + wy * sh, -wx * sh + wy * ch, r
    a[:, R["flow_x"]], a[:, R["flow_y"]] = f
    rise = np.clip(tt / max(easy, 1e-9), 0.0, 1.0)
    if t["how"] == "bow":
        a[:, R["go"]] = a[:, R["ap_go"]] = PUSH * rise
    elif t["how"] == "side" and model.side_speed > 0.0:
        side = -math.copysign(1.0, math.sin(float(p.extra.get("out", to + math.pi / 2.0)) - to))
        gone = 1.0 - np.clip((tt - easy) / LEAN_S, 0.0, 1.0)
        a[:, R["side"]] = a[:, R["ap_side"]] = side * LEAN * rise * gone
    e = a[-1]
    ctx.state = D.resume(model, State(float(x[-1]), float(y[-1]), float(h[-1]), float(e[R["u"]]), float(e[R["v"]]), 0.0,
                                      s.t + float(tt[-1])), Controls())
    return P.Rows(a, ctx.state)


def cut(p: Piece, rows: P.Rows, ctx) -> P.Rows:
    """The path before a wait against something, up to where she is nearly there: a current or wind that sets her onto it does not
    take her through it (``drive_plan.CUTS``)."""
    t = touches(p)
    if t is None:
        return rows
    a, h = rows.a, t["heading"]
    out = float(p.extra.get("out", h + math.pi / 2.0)) if t["how"] == "side" else h + math.pi
    dx, dy = a[:, 1] - t["at"][0], a[:, 2] - t["at"][1]
    left = dx * math.cos(out) + dy * math.sin(out)
    still = np.hypot(a[:, 1] - a[-1, 1], a[:, 2] - a[-1, 2]) < 0.3                        # (she can get no nearer by herself)
    still &= np.logical_and.accumulate(still[::-1])[::-1] & (a[:, 0] < a[-1, 0] - 20.0)
    if t["how"] == "side":                                                                # (her corners, when she comes in at an angle)
        left = left - _overhang(ctx.model, a[:, 3], Berth(*t["at"], h, out))
    there = np.nonzero(((left < 0.45 * HAND) | still) & (np.hypot(dx, dy) < _near(ctx.model)))[0]
    if not len(there) or there[0] < 2:
        return rows
    e = a[there[0]]
    return P.Rows(a[:there[0] + 1], D.resume(ctx.model, State(*(float(v) for v in e[1:7]), t=rows.state.t - float(a[-1, 0] - e[0])),
                                             Controls(*(float(v) for v in e[7:11]))))


P.WAITS[AGAINST], P.CUTS[AGAINST] = lie_against, cut


def pushing(drive: Drive, track) -> np.ndarray:
    """0 … 1 at every frame: how much her bow is held by what she pushes on (it comes with the push, and goes when she leaves)."""
    out = np.zeros(len(track))
    for i, p in enumerate(drive.pieces):
        t = touches(p)
        k = np.nonzero(track.piece == i)[0] if t is not None and t["how"] == "bow" else ()
        if not len(k) or math.dist((track.x[k[-1]], track.y[k[-1]]), t["at"]) > 0.02:
            continue                                                       # (her line was changed: she only waits)
        out[k] = np.clip(track.ap_go[k] / PUSH, 0.0, 1.0)
        after = np.arange(k[-1] + 1, len(track))
        out[after] = np.maximum(out[after], 1.0 - np.clip((after - k[-1]) / (2.0 * track.fps), 0.0, 1.0))
    return out


def held_bow(up, share, grip: float = GRIP) -> tuple:
    """Her bow against a fender. ``up``: how high the waves would lift her bow at every frame (m), ``share``: ``pushing`` ->
    (how much higher her bow is than that, how fast it slips: m from one frame to the next). It stays at one height until the
    water has gone ``grip`` from it; then it is dragged along at that distance."""
    up, share = np.asarray(up, float), np.asarray(share, float)
    at, last, was = np.zeros(len(up)), 0.0, False
    for i, (u, w) in enumerate(zip(up.tolist(), share.tolist())):
        if w <= 0.0:
            last, was = u, False
        else:
            if not was:                                                    # it takes hold about the middle of the waves
                last, was = max(min(0.0, u + grip), u - grip), True
            last = max(min(last, u + grip), u - grip)
        at[i] = last
    slip = np.r_[0.0, np.abs(np.diff(at))] * (share >= 1.0)
    return share * (at - up), slip


def bow_to_motion(more, length: float) -> tuple:
    """(heave, how far her bow goes up: rad) that lift the bow of a box-shaped hull by ``more`` m when a force does it there."""
    return 0.25 * np.asarray(more), 1.5 * np.asarray(more) / length


# -------------------------------------------------------------------------------------------------------- the tow

@dataclass
class Towed:
    """The barge at every frame: her middle, her heading, through the water ``u`` ``v``, ``r``; her bow; ``taut`` 0 … 1."""
    x: np.ndarray
    y: np.ndarray
    heading: np.ndarray
    u: np.ndarray
    v: np.ndarray
    r: np.ndarray
    bow: np.ndarray
    taut: np.ndarray
    notes: list = field(default_factory=list)


def stern(model, x, y, heading) -> tuple:
    """Where a tug's line is made fast: her stern on the centre line, from her pivot."""
    d = model.x_ref + 0.48 * model.length
    return x - d * np.cos(heading), y - d * np.sin(heading)


def tow(hitch, fps: float, start: tuple, length: float, line: float, flow=(0.0, 0.0)) -> Towed:
    """What a barge of ``length`` m does on a line of ``line`` m. ``hitch`` (n, 2): the tug's end of it at every frame.
    ``start``: (x, y, heading) of the barge's middle as she lies. A line shorter than the way to her is as long as that way."""
    H = np.asarray(hitch, float).reshape(-1, 2)
    n, dt = len(H), 1.0 / float(fps)
    h = float(start[2])
    half = 0.5 * length
    bx, by = float(start[0]) + half * math.cos(h), float(start[1]) + half * math.sin(h)
    notes = []
    d0 = math.hypot(H[0, 0] - bx, H[0, 1] - by) if n else 0.0
    if d0 > 1.01 * line + 0.1:
        notes.append(f"the tow line is {D.length_text(line)}, the tug starts {D.length_text(d0)} from her: it is that long.")
    line = max(line, d0)
    soft = min(0.35 * line, 20.0)
    arm = 0.75 * length                                                    # her bow to the point she turns about
    fx, fy = float(flow[0]), float(flow[1])
    out = np.zeros((n, 8))
    moves = 0.0
    for i in range(n):
        if i:
            hx, hy = H[i - 1]
            dx, dy = hx - bx, hy - by
            d = math.hypot(dx, dy)
            ux, uy = (dx / d, dy / d) if d > 1e-9 else (0.0, 0.0)
            f = min(max((d - (line - soft)) / soft, 0.0), 1.0)
            g = f * f * (3.0 - 2.0 * f)
            vx, vy = (H[i] - H[i - 1]) / dt
            w = moves * moves * (3.0 - 2.0 * moves)                         # lying still she is held; on the move the current has her
            pull = g * max((vx - w * fx) * ux + (vy - w * fy) * uy, 0.0)
            sx, sy = pull * ux * dt, pull * uy * dt                         # her bow through the water
            bx, by = bx + sx + w * fx * dt, by + sy + w * fy * dt
            dx, dy = H[i, 0] - bx, H[i, 1] - by
            d = math.hypot(dx, dy)
            if d > line:                                                    # never further than the line is long
                ex, ey = dx * (1.0 - line / d), dy * (1.0 - line / d)
                bx, by, sx, sy = bx + ex, by + ey, sx + ex, sy + ey
            step = math.hypot(sx, sy)
            if step > 1e-9:
                way = math.atan2(sy, sx)
                a = 0.5 * D.wrap(h - way)
                h += D.wrap(way + 2.0 * math.atan2(math.sin(a) * math.exp(-step / arm), math.cos(a)) - h)
            moves += max(-1.0, min(1.0, min(step / dt / 0.3, 1.0) - moves)) * min(dt / 3.0, 1.0)
            out[i, 5], out[i, 6] = w * fx, w * fy
        f = min(max((math.hypot(H[i, 0] - bx, H[i, 1] - by) - (line - soft)) / soft, 0.0), 1.0)
        out[i, :5] = bx, by, h, f, moves
    bow, psi = out[:, :2].copy(), out[:, 2]
    x, y = bow[:, 0] - half * np.cos(psi), bow[:, 1] - half * np.sin(psi)
    gx, gy, r = (np.gradient(a, dt) if n > 1 else np.zeros(n) for a in (x, y, psi))
    wx, wy = gx - out[:, 5], gy - out[:, 6]
    c, s = np.cos(psi), np.sin(psi)
    return Towed(x, y, psi, wx * c + wy * s, -wx * s + wy * c, r, bow, out[:, 3], notes)


# ------------------------------------------------------------------------------------------------- where she touches

def reach(hers, theirs) -> float | None:
    """How far she can go until something touches: the shortest way over the lines of sight (n) between her skin and what lies
    before her. ``hers`` / ``theirs``: m along each line, NaN where it meets nothing. None: no line meets both."""
    d = np.asarray(theirs, float) - np.asarray(hers, float)
    d = d[np.isfinite(d)]
    return float(d.min()) if len(d) else None


def face_of(points, normals) -> float | None:
    """The way out (rad, seen from above) of a face from where lines met it (n, 3) and the normals there: of a flat quay its own, of a
    round pile the middle of what was met. None: nothing upright was met."""
    N = np.asarray(normals, float).reshape(-1, 3)
    flat = np.hypot(N[:, 0], N[:, 1])
    on = np.isfinite(N).all(1) & (flat > 0.5)
    if not on.any():
        return None
    v = (N[on, :2] / flat[on, None]).sum(0)
    return math.atan2(v[1], v[0]) if math.hypot(*v) > 1e-6 else None
