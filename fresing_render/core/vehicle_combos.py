"""A truck and what it pulls, put together (task 0884c) – no Blender.

``drive_trailer.py`` says where every trailer goes and how its axles stand, seen from above. This module joins that to the vehicles in the
scene: ``trailer`` / ``of_rig`` make a ``Trailer`` out of a library trailer's numbers or of any vehicle on its wheels with a hitch, ``meets``
says whether two go together, ``ride`` puts the trailer on the ground *and* on what pulls it (its king pin stays in the fifth wheel to the
micrometre, its axles stand on the ground on springs), ``steering`` turns the axles' angles into the two values of the rig's joints,
``Marks`` finds where the room it needs is taken.

What the project keeps of a pair is one small text (``read`` / ``write``): how it stands to the truck. The points of a steering by hand lie in
the drive's own text. Metres and radians; in the text and on the screen degrees. Hand-over note: ``tasks/0884/COMBO-API.md``.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from . import drive_trailer as T
from . import vehicle_ground as VG
from . import vehicle_ride as R
from . import vehicle_rig as V
from .drive_car import Axle

FIFTH, BALL, EYE = "FIFTH_WHEEL", "TOW_BALL", "EYE"
OWN, STIFF, LED, HAND = "OWN", "STIFF", "LED", "HAND"             # how its axles steer; OWN = as it is built
LIFT = 0.12                       # m: legs and air springs make up this much between king pin and fifth wheel
HIGH = 0.35                       # m: more than this and it is the wrong truck for the trailer
HOOK = 0.25                       # m: the same for an eye or a ball, which tilts the trailer
CATCH = 0.30                      # m: driven under it, the king pin slides into the fifth wheel from this far beside
CRAB = math.radians(20.0)
PUT, PICK = "PUT", "PICK"         # what happens to the trailer where a path ends
LEGS_S = 3.0                      # s the landing legs take
SWING_S = 0.004                   # s between two moments of the springs
FORMAT = 1


# ---------------------------------------------------------------------------------------------- the text of a pair

def read(text: str) -> dict:
    """The text of a pair; what cannot be read counts as not said."""
    try:
        d = json.loads(text) if text else {}
    except ValueError:
        d = {}
    d = d if isinstance(d, dict) else {}
    rel = numbers(d.get("rel"))
    return {"angles": numbers(d.get("angles")) or [], "rel": rel if rel is not None and len(rel) == 16 else None}


def number(v) -> float | None:
    """A stored value as a finite number, else None."""
    try:
        v = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else math.nan
    except OverflowError:
        return None
    return v if math.isfinite(v) else None


def numbers(rows) -> list | None:
    """A stored list of numbers; None when it is something else."""
    got = [number(v) for v in rows] if isinstance(rows, (list, tuple)) else [None]
    return None if any(v is None for v in got) else got


def path_text(d) -> dict:
    """What a path keeps of its trailers (``Drive.extra["combo"]``) with only what can be read: ``angles``, ``lands`` [[s, angles]], ``events``
    [[s or "END", PICK | PUT, the pair]], ``hand`` {pair: points}."""
    d = dict(d) if isinstance(d, dict) else {}
    out = {k: v for k, v in d.items() if k not in ("angles", "lands", "events", "hand")}
    angles = numbers(d.get("angles"))
    if angles:
        out["angles"] = angles
    rows = [[number(q[0]), numbers(q[1])] for q in _rows(d.get("lands"), 2)]
    if any(q[0] is not None and q[1] for q in rows):
        out["lands"] = [q for q in rows if q[0] is not None and q[1]]
    rows = [["END" if q[0] == "END" else number(q[0]), q[1], q[2]] for q in _rows(d.get("events"), 3) if q[1] in (PICK, PUT) and isinstance(q[2], str) and q[2]]
    if any(q[0] is not None for q in rows):
        out["events"] = [q for q in rows if q[0] is not None]
    if isinstance(d.get("hand"), dict):
        hand_ = {k: points(v) for k, v in d["hand"].items() if points(v)}
        if hand_:
            out["hand"] = hand_
    return out


def _rows(v, n: int) -> list:
    return [q for q in v if isinstance(q, (list, tuple)) and len(q) == n] if isinstance(v, (list, tuple)) else []


def write(d: dict) -> str:
    out = {"format": FORMAT}
    if d.get("angles"):
        out["angles"] = [round(float(a), 6) for a in d["angles"]]
    if d.get("rel") is not None:
        out["rel"] = [round(float(v), 7) for v in d["rel"]]
    return json.dumps(out, separators=(",", ":"))


def points(rows) -> list:
    """What is stored of a steering by hand ([seconds of the drive, degrees, crab degrees]), checked and in order."""
    out = []
    for q in rows if isinstance(rows, (list, tuple)) else ():
        q = numbers(q)
        if q is not None and 2 <= len(q) <= 3:
            out.append([round(v, 3) for v in q] + [0.0] * (3 - len(q)))
    return sorted(out)


def points_at(rows, t: float) -> list:
    """[degrees, crab degrees] of the points at ``t``: softly from one to the next, as ``hand`` has them."""
    rows = points(rows)
    if not rows:
        return [0.0, 0.0]
    if t <= rows[0][0]:
        return rows[0][1:]
    for a, b in zip(rows, rows[1:]):
        if t <= b[0]:
            f = (t - a[0]) / max(b[0] - a[0], 1e-9)
            w = f * f * (3.0 - 2.0 * f)
            return [a[1] + w * (b[1] - a[1]), a[2] + w * (b[2] - a[2])]
    return rows[-1][1:]


def spliced(old: dict, hands: dict, events: list, t0: float, taken: float, shift: float | None) -> dict:
    """What a path keeps of its trailers when a stretch of it was driven again: the old up to ``t0`` s, the take's (its times from 0, ``taken`` s long),
    and – back on the old path – what came after on the old one, ``shift`` s later (None: the drive ends with the take)."""
    old, end, out = path_text(old), t0 + taken, {}
    if old.get("angles"):
        out["angles"] = old["angles"]
    was, hand_ = old.get("hand") or {}, {}
    for name in {**was, **hands}:
        a, b = was.get(name) or [], points(hands.get(name))
        rows = [q for q in a if q[0] < t0]
        if a:
            rows.append([t0, *points_at(a, t0)])
        rows += [[t0 + q[0], *q[1:]] for q in b if q[0] > 0.0 or not a]
        if a and shift is not None:
            left = [[q[0] + shift, *q[1:]] for q in a if q[0] + shift > end]
            rows.append([end, *(rows[-1][1:] if b else points_at(a, end - shift))])
            rows += left
        if any(q[1] or q[2] for q in rows):
            hand_[name] = points(rows)
    if hand_:
        out["hand"] = hand_
    ev = [q for q in old.get("events") or () if q[0] != "END" and q[0] < t0] + [[t0 + t, w, n] for t, w, n in events]
    if shift is not None:
        let_go = {n for _t, w, n in events if w == PUT}                # (what was let go on the way is not put down at the end once more)
        ev += [[q[0] if q[0] == "END" else q[0] + shift, *q[1:]] for q in old.get("events") or ()
               if (q[0] == "END" or q[0] + shift > end) and not (q[1] == PUT and q[2] in let_go)]
    if ev:
        out["events"] = ev
    return out


def rear(q: T.Trailer, angle: float, crab: float = 0.0) -> tuple:
    """(steer, crab), rad, for ``core/drive_trailer`` when its last axle is steered by ``angle`` by hand. Where every line steers they turn
    about the king pin, as a driver steers such a trailer's rear: all the same way, the further back the more. (Turned about their own
    middle they would only rub.)"""
    st = q.steering
    if not angle or st is None or st.kind != "lines" or not st.crab:
        return angle, crab
    line = line_of(q)
    far = max(line - min(a.x for a in q.axles), 0.0)
    pull = max(-line, 0.1)
    t = math.tan(angle) / (pull + far)
    return math.atan(t * far), max(-st.crab, min(st.crab, crab + math.atan(t * pull)))


def hand(rows, q: T.Trailer | None = None) -> T.Hand | None:
    """The points of the steering by hand ([seconds of the drive, degrees, crab degrees]) of the trailer ``q`` as the train wants them."""
    rows = points(rows)
    if not rows or not any(q[1] or (len(q) > 2 and q[2]) for q in rows):
        return None
    at, steer, crab = [], [], []
    for a, b in zip(rows, rows[1:]):                               # softly from point to point: no jerk where one stands
        n = max(int(math.ceil((b[0] - a[0]) / 0.1)), 1)
        for i in range(n):
            f = i / n
            w = f * f * (3.0 - 2.0 * f)
            at.append(a[0] + f * (b[0] - a[0]))
            steer.append(math.radians(a[1] + w * (b[1] - a[1])))
            crab.append(math.radians(a[2] + w * (b[2] - a[2]) if len(a) > 2 and len(b) > 2 else 0.0))
    last = rows[-1]
    at.append(last[0])
    steer.append(math.radians(last[1]))
    crab.append(math.radians(last[2]) if len(last) > 2 else 0.0)
    if q is not None:
        steer, crab = (list(v) for v in zip(*(rear(q, a, b) for a, b in zip(steer, crab))))
    return T.Hand(tuple(at), tuple(steer), tuple(crab) if any(crab) else (), by="time")


def put_point(rows, t: float, angle: float, crab: float = 0.0) -> list:
    """The points with one at ``t`` (s) of ``angle`` degrees; one that was there (0.05 s near) is that one now."""
    return sorted([q for q in rows if abs(q[0] - t) > 0.05] + [[max(round(float(t), 2), 0.0), float(angle), float(crab)]])


def fewer(rows, tol: float = 0.4) -> list:
    """What somebody steered while driving ([s, degrees] at every tick) as the few points that keep it within ``tol`` degrees."""
    rows = [list(q) for q in rows]
    if len(rows) < 3:
        return rows
    t, v = np.array([q[0] for q in rows]), np.array([q[1] for q in rows])
    keep, todo = {0, len(rows) - 1}, [(0, len(rows) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        f = (t[a:b + 1] - t[a]) / max(t[b] - t[a], 1e-9)
        off = np.abs(v[a] + (3 * f ** 2 - 2 * f ** 3) * (v[b] - v[a]) - v[a:b + 1])
        k = a + int(np.argmax(off))
        if off[k - a] > tol:
            keep.add(k)
            todo += [(a, k), (k, b)]
    return [rows[i] for i in sorted(keep)]


# --------------------------------------------------------------------------------------------- the trailer of the sums

def trailer(d: dict, how: str = OWN) -> T.Trailer:
    """The numbers of ``core/vehicles`` (``layout.drive()``) as a ``Trailer``. A group that is drawn turning about its own
    axles, line by line, is led line by line."""
    axle = lambda a: Axle(float(a["x"]), float(a["track"]), math.radians(a.get("steer") or 0.0), False, float(a["r"]), bool(a.get("twin")))     # noqa: E731
    axles, st = [axle(a) for a in d["axles"]], d.get("steering")
    steering = None
    if st:
        kind = "led" if st["kind"] == "bogie" else st["kind"]
        lines = [i for i, a in enumerate(axles) if a.steer > 0.0]
        if kind == "self" and len(lines) == len(axles):
            axles = [replace(a, steer=0.0) if i < len(axles) - 1 else a for i, a in enumerate(axles)]
        if any(a.steer > 0.0 for a in axles):
            steering = T.Steering(kind, by_hand=kind in ("led", "lines"), crab=min(CRAB, min(a.steer for a in axles)) if kind == "lines" else 0.0)
    if steering is None:
        axles = [replace(a, steer=0.0) for a in axles]
    q = T.Trailer(str(d.get("title") or "Trailer"), d["kind"], tuple(axles), float(d["front"]), float(d["rear"]), float(d["width"]),
                  math.radians(min(max(d.get("fold") or 85.0, 5.0), 120.0)), float(d.get("bar") or 0.0),
                  axle(d["front_axle"]) if d.get("front_axle") else None, hook=d.get("hook"), fifth=d.get("fifth"), steering=steering,
                  dolly=bool(d.get("dolly")))
    return steered(q, how)


def of_rig(sp: dict, semi: bool, ends: tuple, width: float, how: str = OWN) -> T.Trailer:
    """A trailer out of the text of any vehicle on its wheels with a ``hitch`` (RIG-API, section 5). ``ends`` = x of its front and rear end
    in the vehicle's frame."""
    hitch = sp.get("hitch") or {}
    if not hitch.get("at"):
        raise ValueError(f"'{sp.get('name') or 'This trailer'}' has no king pin or eye yet: click it under Trailer > Where it hangs.")
    x0, most = float(hitch["at"][0]), float(sp.get("max_steer") or math.radians(35.0))
    axles = []
    for a in sp["axles"]:
        w = [a["sides"][s]["wheel"] for s in V.sides_of(a)]
        if not w:
            continue
        ys = [q["at"][1] for q in w]
        axles.append(Axle(V.axle_x(a) - x0, max(ys) - min(ys), most if a.get("steered") else 0.0, False, float(w[0]["r"]), bool(w[0].get("twin"))))
    if not axles:
        raise ValueError("A trailer needs at least one axle.")
    steering = T.Steering("lines" if all(a.steer > 0.0 for a in axles) and len(axles) > 3 else "led", by_hand=True) if any(a.steer > 0.0 for a in axles) else None
    q = T.Trailer(str(sp.get("name") or "Trailer"), "semi" if semi else "centre", tuple(axles), max(ends[0] - x0, -0.5 * -axles[0].x), max(min(a.x for a in axles) - (ends[1] - x0), 0.1),
                  max(width, 0.5), math.radians(90.0 if semi else 60.0), steering=steering)
    return steered(q, how)


def steered(q: T.Trailer, how: str) -> T.Trailer:
    """The same trailer, its axles steering as the user picked. An axle that is built stiff stays stiff."""
    if how == OWN or q.steering is None:
        return q
    if how == STIFF:
        return replace(q, steering=None, axles=tuple(replace(a, steer=0.0) for a in q.axles))
    line = line_of(q)
    if how == HAND:
        return replace(q, steering=T.Steering("hand", line=line if all(a.steer > 0.0 for a in q.axles) else None))
    if how == LED:
        return replace(q, steering=replace(q.steering, kind="led", by_hand=True, crab=0.0, line=line if all(a.steer > 0.0 for a in q.axles) else None))
    raise ValueError("Its axles steer as they are built, are held straight, are led by the king pin or are steered by hand.")


def line_of(q: T.Trailer) -> float:
    """x of the line it turns about, behind its king pin or – with a drawbar – its front axle."""
    return T._line_of(q) if q.steering is not None else sum(a.x for a in q.axles) / len(q.axles)


def can_steer(q: T.Trailer) -> bool:
    return any(a.steer > 0.0 for a in q.axles)


# ---------------------------------------------------------------------------------------------------- do they fit?

WORDS = {FIFTH: ("fifth wheel", "king pin"), BALL: ("tow ball", "coupling"), EYE: ("hook", "eye")}


def meets(coupling: dict | None, hitch: dict | None, puller: str, trailer_name: str) -> str:
    """Why these two cannot be coupled, in words; "" = they can. ``coupling`` = the puller's, ``hitch`` = the trailer's (RIG-API)."""
    length = D.length_text
    if not coupling:
        return f"'{puller}' has nothing to pull with: click its fifth wheel or hook under Where it hangs"
    if not hitch:
        return f"'{trailer_name}' has no king pin or eye: click it under Where it hangs"
    kind, want = coupling["kind"], hitch.get("kind") or coupling["kind"]
    if want != kind:
        return (f"'{trailer_name}' hangs on a {WORDS[want][0]}, '{puller}' has a {WORDS[kind][0]}")
    up = float(hitch["at"][2]) - float(coupling["at"][2])
    if abs(up) > (HIGH if kind == FIFTH else HOOK):
        return (f"The {WORDS[kind][1]} of '{trailer_name}' is {length(abs(up))} {'higher' if up > 0 else 'lower'} than the {WORDS[kind][0]} of "
                f"'{puller}': they do not go together")
    return ""


def said(coupling: dict, hitch: dict) -> str:
    """A word about the heights when they fit but not by themselves; "" = nothing to say."""
    length = D.length_text
    up = float(hitch["at"][2]) - float(coupling["at"][2])
    if abs(up) <= 0.02:
        return ""
    return f"Its front {'comes down' if up > 0 else 'is lifted'} {length(abs(up))} onto the {WORDS[coupling['kind']][0]}"


# -------------------------------------------------------------------------------------- on the ground and on the truck

@dataclass
class Wheel:
    """A wheel's place in the trailer's frame. ``front`` = on the axle that turns with the drawbar."""
    key: str
    x: float
    y: float
    r: float
    w: float = 0.3
    front: bool = False
    travel: tuple = (-0.1, 0.1)


@dataclass
class Ride:
    place: np.ndarray                 # (n, 4, 4): the trailer's frame in the world
    travel: dict                      # wheel -> (n,) m
    state: tuple                      # to go on from
    gap: np.ndarray = field(default_factory=lambda: np.zeros(0))       # how far a wheel is off the ground at most


def wheels_of(sp: dict, limits: dict | None = None) -> list:
    front = set((sp.get("dolly") or {}).get("axles") or ())
    out = []
    for i, s, d in V.stations(sp):
        c, key = V.centre(d), V.key(i, s)
        out.append(Wheel(key, float(c[0]), float(c[1]), V.radius(d), float(d["wheel"].get("w") or 0.3), i in front,
                         tuple((limits or {}).get(key) or (0.0, 0.0))))
    return out


def frames(heading, pitch, roll) -> np.ndarray:
    """(n, 3, 3): x ahead, y left, z up. ``pitch`` + = nose up, ``roll`` + = left side up."""
    h, p, r = (np.asarray(v, float) for v in (heading, pitch, roll))
    ch, sh, cp, sp = np.cos(h), np.sin(h), np.cos(p), np.sin(p)
    f = np.stack([ch * cp, sh * cp, sp], -1)
    l0 = np.stack([-sh, ch, np.zeros_like(h)], -1)
    u0 = np.cross(f, l0)
    left = l0 * np.cos(r)[:, None] + u0 * np.sin(r)[:, None]
    return np.stack([f, left, np.cross(f, left)], -1)


def ride(pin, at, heading, wheels: list, ground, fps: float, dolly=None, pivot: float = 0.0, state=None, lean: bool = True, springs: bool = True) -> Ride:
    """The trailer at every picture. ``pin`` (n, 3) = where the coupling of what pulls it is in the world, ``at`` = its own king pin or eye in
    its frame, ``heading`` (n,) from the sums. ``dolly`` = (n,) how its front axle's bar stands to it (a drawbar trailer: then it stands on
    both axles and the pin only pulls), about x = ``pivot``. ``ground.height(x, y, z)``."""
    pin, h, at = np.asarray(pin, float), np.asarray(heading, float), np.asarray(at, float)
    n = len(pin)
    held = dolly is None                                          # its front lies on the fifth wheel
    rear = [w for w in wheels if not w.front]
    front = [w for w in wheels if w.front]
    turn = np.zeros(n) if held else np.asarray(dolly, float)
    c, s = np.cos(h), np.sin(h)
    bar = float(at[0]) - pivot
    # the origin of its frame on the map, level
    if held:
        ox, oy = pin[:, 0] - c * at[0] + s * at[1], pin[:, 1] - s * at[0] - c * at[1]
    else:
        px, py = pin[:, 0] - np.cos(h + turn) * bar, pin[:, 1] - np.sin(h + turn) * bar
        ox, oy = px - c * pivot, py - s * pivot
    z0 = pin[:, 2] - at[2]

    def under(ws, z):
        out = []
        for w in ws:
            x, y, a = np.full(n, w.x), np.full(n, w.y), h
            if w.front:
                x, y, a = pivot + (w.x - pivot) * np.cos(turn) - w.y * np.sin(turn), (w.x - pivot) * np.sin(turn) + w.y * np.cos(turn), h + turn
            out.append(VG.rest(ground, ox + c * x - s * y, oy + s * x + c * y, a, z, w.r, w.w) - w.r)
        return np.array(out)

    def sides(ws, G):
        """(the middle's height, up per metre to the left)."""
        y = np.array([w.y for w in ws])
        if np.ptp(y) < 0.1:
            return G.mean(0), np.zeros(n)
        A = np.stack([np.ones(len(ws)), y], -1)
        return tuple(np.linalg.pinv(A) @ G)
    G = under(rear, z0)
    zr, slope = sides(rear, G)
    xr = sum(w.x for w in rear) / len(rear)
    rows = [zr, np.arctan(slope)]
    Gf = None
    if not held:
        Gf = under(front, z0)
        zf, sf = sides(front, Gf)
        rows.append(zf)
        rows[1] = 0.5 * (rows[1] + np.arctan(sf) * np.cos(turn))
    want = np.array(rows).T
    if lean and n > 2:
        x, y = ox + c * xr, oy + s * xr
        k = np.ones(5) / 5
        smooth = lambda v: np.convolve(np.pad(v, 2, mode="edge"), k, "valid")      # noqa: E731
        vx, vy = smooth(np.gradient(x) * fps), smooth(np.gradient(y) * fps)
        across = (-s * np.gradient(vx) + c * np.gradient(vy)) * fps
        want[:, 1] += np.clip(math.radians(R.CLASSES["TRUCK"].lean) * smooth(across) / R.GRAVITY, -0.06, 0.06)
    q, state = _sprung(want, fps, state) if springs else (want, (want[-1].tolist(), [0.0] * want.shape[1]))
    roll, zr = q[:, 1], q[:, 0]
    if held:
        pitch = np.zeros(n)
        for _ in range(6):                                        # the pin stays where it is, the axles' middle stands at zr
            sp = (pin[:, 2] - at[2] * np.cos(pitch) * np.cos(roll) - at[1] * np.sin(roll) - zr) / (at[0] - xr)
            pitch = np.arcsin(np.clip(sp, -0.5, 0.5))
        M = frames(h, pitch, roll)
        o = pin - np.einsum("nij,j->ni", M, at)
    else:
        xf = sum(w.x for w in front) / len(front)
        pitch = np.arcsin(np.clip((q[:, 2] - zr) / (xf - xr), -0.5, 0.5))
        M = frames(h, pitch, roll)
        o = np.stack([ox, oy, zr - xr * np.sin(pitch)], -1)
    place = np.tile(np.eye(4), (n, 1, 1))
    place[:, :3, :3], place[:, :3, 3] = M, o
    travel, gap = {}, np.zeros(n)
    for w, g in zip([*rear, *front], [*G, *(Gf if Gf is not None else ())]):
        x, y = np.full(n, w.x), np.full(n, w.y)
        if w.front:
            x, y = pivot + (w.x - pivot) * np.cos(turn) - w.y * np.sin(turn), (w.x - pivot) * np.sin(turn) + w.y * np.cos(turn)
        z = o[:, 2] + M[:, 2, 0] * x + M[:, 2, 1] * y
        v = (g - z) / M[:, 2, 2]
        travel[w.key] = np.clip(v, *w.travel)
        gap = np.maximum(gap, np.abs(v - travel[w.key]))
    return Ride(place, travel, state, gap)


def _sprung(want: np.ndarray, fps: float, state=None) -> tuple:
    """Every column of ``want`` followed by a mass on the springs of a truck's trailer; it stood still before unless ``state`` says more."""
    cl = R.CLASSES["TRUCK"]
    w = 2.0 * math.pi * cl.swings
    sub = max(int(math.ceil(1.0 / (fps * SWING_S))), 1)
    dt = 1.0 / (fps * sub)
    # exact for a road that goes straight on between two moments: x' = A x + B u, u linear
    k = want.shape[1]
    A = np.zeros((4, 4))
    A[0, 1] = 1.0
    A[1] = [-w * w, -2.0 * cl.damping * w, w * w, 2.0 * cl.damping * w]
    A[2, 3] = 1.0
    E = R._expm(A * dt)
    x = np.zeros((4, k))
    if state is None or len(state[0]) != k:
        x[0] = want[0]
    else:
        x[0], x[1] = state
    out = np.empty_like(want)
    out[0] = x[0]
    for i in range(1, len(want)):
        x[2], x[3] = want[i - 1], (want[i] - want[i - 1]) * fps
        for _ in range(sub):
            x = E @ x
        out[i] = x[0]
    return out, (x[0].tolist(), x[1].tolist())


# ------------------------------------------------------------------------------------------- the joints of its steering

def steering(unit, sp: dict, most: float | None = None) -> tuple:
    """((n,) the rig's ``steer``, (n,) its crab angle) out of how a unit's axles stand (``Unit.stands``)."""
    st = unit.stands
    n = len(st)
    X, on = np.array(unit.law.X), np.array(unit.law.on)
    t = np.tan(np.asarray(st))[:, on]
    X = X[on]
    if len(X) > 1 and np.ptp(X) > 0.05 and unit.law.st.crab:
        slope, crab = np.linalg.pinv(np.stack([X, np.ones(len(X))], -1)) @ t.T
        crab = np.arctan(crab)
        bend = slope * np.cos(crab)
    else:
        bend, crab = t @ X / (X @ X), np.zeros(n)
    most = V.largest_steer(sp) if most is None else most         # (0.1 s for eight axles: who asks at every picture gives it)
    return np.clip(np.arctan(bend * V.steer_base(sp)), -most, most), crab


# ---------------------------------------------------------------------------------------------------- the room it needs

def band(leg, lift: float = 0.0) -> dict:
    """The strip of one stretch of ``drive_swept.swept`` as four lines on the map, only where something came:
    {"left", "right", "wheel_left", "wheel_right"} (n, 2)."""
    on = np.isfinite(leg.left) & np.isfinite(leg.right)
    wl = np.where(np.isfinite(leg.wheel_left), leg.wheel_left, 0.5 * (leg.left + leg.right))
    wr = np.where(np.isfinite(leg.wheel_right), leg.wheel_right, 0.5 * (leg.left + leg.right))
    return {n: leg.line(v)[on] for n, v in (("left", leg.left), ("right", leg.right), ("wheel_left", wl), ("wheel_right", wr))}


class Marks:
    """Which cells of a strip something stands in. ``left``, ``right`` (n, 2) = the strip's edges, ``z`` (n,) = the ground there."""
    CELL = 0.10

    def __init__(self, left, right, z):
        self.left, self.right, self.z = (np.asarray(v, float) for v in (left, right, z))
        lo = np.minimum(self.left, self.right).min(0) - self.CELL
        hi = np.maximum(self.left, self.right).max(0) + self.CELL
        self.lo, self.hi = lo, hi
        shape = np.ceil((hi - lo) / self.CELL).astype(int) + 1
        self.grid = np.full(shape, -1, np.int32)
        wide = float(np.hypot(*(self.left - self.right).T).max())
        across = np.linspace(0.0, 1.0, max(int(math.ceil(wide / (0.7 * self.CELL))), 1) + 1)
        for f in np.linspace(0.0, 1.0, max(int(math.ceil(self._step() / (0.7 * self.CELL))), 1), endpoint=False):
            a = self.left[:-1] * (1 - f) + self.left[1:] * f
            b = self.right[:-1] * (1 - f) + self.right[1:] * f
            P = a[:, None] + (b - a)[:, None] * across[None, :, None]
            ij = ((P - lo) / self.CELL).astype(int)
            self.grid[ij[..., 0], ij[..., 1]] = np.arange(len(a))[:, None]
        self.hit = np.zeros(len(self.left), bool)

    def _step(self) -> float:
        return float(max(np.hypot(*np.diff(self.left, axis=0).T).max(initial=0.0), np.hypot(*np.diff(self.right, axis=0).T).max(initial=0.0)))

    def add(self, P: np.ndarray, high: float, clear: float = 0.12) -> bool:
        """Points (n, 3) of something that stands there; True = some lie in the strip, between ``clear`` and ``high`` over the ground."""
        P = np.asarray(P, float)
        P = P[((P[:, :2] > self.lo) & (P[:, :2] < self.hi)).all(1)]
        if not len(P):
            return False
        ij = ((P[:, :2] - self.lo) / self.CELL).astype(int)
        k = self.grid[ij[:, 0], ij[:, 1]]
        on = k >= 0
        up = P[on, 2] - self.z[k[on]]
        got = k[on][(up > clear) & (up < high)]
        self.hit[got] = True
        return bool(len(got))


def within(V3: np.ndarray, F: np.ndarray, lo, hi, long: float = 2.0) -> tuple:
    """The triangles (corners, numbers) that reach into a box, the long ones cut into pieces first so that little of them lies outside."""
    P = V3[F]
    out = []
    for _ in range(14):
        P = P[((P.min(1) <= hi) & (P.max(1) >= lo)).all(1)]
        if not len(P):
            break
        side = np.stack([np.linalg.norm(P[:, (i + 1) % 3] - P[:, i], axis=1) for i in range(3)], -1)
        big = side.max(1) > long
        out.append(P[~big])
        P, k = P[big], side[big].argmax(1)
        if not len(P):
            break
        i = np.arange(len(P))
        a, b, c = P[i, k], P[i, (k + 1) % 3], P[i, (k + 2) % 3]
        m = 0.5 * (a + b)
        P = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    else:
        out.append(P)
    P = np.concatenate(out) if out else np.zeros((0, 3, 3))
    return P.reshape(-1, 3), np.arange(3 * len(P)).reshape(-1, 3)


def points_on(V3: np.ndarray, F: np.ndarray, step: float = 0.08, most: int = 2_000_000) -> np.ndarray:
    """Points on triangles, no two further apart than ``step``."""
    A, B, C = (V3[F[:, i]] for i in range(3))
    long = np.maximum(np.maximum(np.linalg.norm(B - A, axis=1), np.linalg.norm(C - A, axis=1)), np.linalg.norm(C - B, axis=1))
    n = np.clip(np.ceil(long / step).astype(int), 1, 400)
    out, total = [], 0
    for m in np.unique(n):
        i = np.nonzero(n == m)[0]
        u, v = np.meshgrid(np.arange(m + 1), np.arange(m + 1), indexing="ij")
        ok = u + v <= m
        u, v = u[ok] / m, v[ok] / m
        for a in range(0, len(i), max(200_000 // len(u), 1)):
            j = i[a:a + max(200_000 // len(u), 1)]
            out.append((A[j, None] + (B - A)[j, None] * u[None, :, None] + (C - A)[j, None] * v[None, :, None]).reshape(-1, 3))
            total += len(out[-1])
            if total > most:
                return np.concatenate(out)
    return np.concatenate(out) if out else np.zeros((0, 3))


# ------------------------------------------------------------------------------------------------------ hoses and cables

def longest(a, b, at, fold: float, fall: float = 0.0) -> float:
    """The furthest two ends come apart: ``a`` on the puller and ``b`` on the trailer, both measured from the coupling."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    q = np.linspace(-fold, fold, 41)
    x, y = b[0] * np.cos(q) - b[1] * np.sin(q), b[0] * np.sin(q) + b[1] * np.cos(q)
    return float(np.sqrt((x - a[0]) ** 2 + (y - a[1]) ** 2 + (b[2] - a[2] + fall) ** 2).max())


def wrap(a: float) -> float:
    return float(D.wrap(a))
