"""A drive somebody drives themselves (task 0846d): what of it is sums only – the keys, the view that follows, the end of a
recording, lead motions moved on the way, the words on the screen. The driving itself is ``core/drive.Recorder``, a take that can be
edited ``core/drive_fit``; in Blender: ``blender/drive_live.py``.

- ``EVENTS`` = Blender's key names -> the names of ``drive_controls``; ``caps(axes)`` = the keys drawn on the screen.
- ``Follow`` – the view behind the thing or straight above it: ``tick`` -> where to look, how far, how steep, from where.
- ``trimmed`` – a recording without the standing at its end.
- ``LeadRows`` – what lead motions did during the take, ``{name: [[seconds, %], …]}`` in ``Drive.extra["leads"]``, ``values_at``
  for Build, ``spliced`` for a stretch driven again.
"""

from __future__ import annotations

import math

import numpy as np

from . import drive as D
from .drive_controls import KEYS, Axis

EVENTS = {"UP_ARROW": "UP", "DOWN_ARROW": "DOWN", "LEFT_ARROW": "LEFT", "RIGHT_ARROW": "RIGHT", "Q": "Q", "E": "E", "A": "A",
          "D": "D", "SPACE": "SPACE", "R": "R", "F": "F"}
DRIVING = {k for pair in KEYS.values() for k in pair}
LEAD_KEYS = ("R", "F")                       # up, down
DIGITS = ("ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE")
BACK_S = 5.0                                 # s: one press of Backspace
STAND_S = 0.5                                # s a take stands at its end
BEHIND, ABOVE = "BEHIND", "ABOVE"
LEAD_TOL = 0.05                              # %: a row less when straight lines keep it this near

_WORDS = {"go": ("go", "brake, back"), "steer": ("left", "right"), "side": ("sideways left", "sideways right"),
          "spin": ("turn left", "turn right")}
_SHOWN = {"UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→"}


def caps(axes: dict) -> list:
    """[(key name, what is on the cap, what it does)] of the kind that is driven, only the axes it has."""
    out = []
    for a in ("go", "steer", "side", "spin"):
        if a not in axes:
            continue
        words = _WORDS[a]
        if a == "go" and Axis.of(axes[a]).behaviour == "lever":
            words = ("lever ahead", "lever back")
        out += [(k, _SHOWN.get(k, k), w) for k, w in zip(KEYS[a], words)]
    return out + [("SPACE", "Space", "stop"), ("SHIFT", "Shift", "slow")]


# --------------------------------------------------------------------------------------------------- the view

class Follow:
    """The view that goes with it. ``size`` = (length, width, height) in m. Angles in rad; ``tick`` gives (the point to look at,
    distance, steepness down, direction looked in)."""
    TURN, RISE = 0.35, 0.25                   # s: how softly it follows the heading and the height

    def __init__(self, size, xyz, heading: float, mode: str = BEHIND):
        self.size = tuple(max(float(v), 0.05) for v in size)
        self.h, self.z = float(heading), float(xyz[2])
        self.zoom = 1.0
        self.set(mode)

    def set(self, mode: str) -> None:
        """Behind or above; what was looked round is forgotten, the distance starts anew."""
        self.mode, self.side, self.zoom = mode, 0.0, 1.0
        self.steep = math.radians(89.9 if mode == ABOVE else 20.0)

    def look(self, dx: float, dy: float) -> None:
        """The mouse dragged with its middle button, in px."""
        self.side = D.wrap(self.side - dx * 0.006)
        self.steep = min(max(self.steep + dy * 0.006, math.radians(-5.0)), math.radians(89.9))

    def nearer(self, notches: float) -> None:
        self.zoom = min(max(self.zoom * 0.88 ** notches, 0.15), 12.0)

    @property
    def distance(self) -> float:
        L, W, H = self.size
        far = max(4.0 * max(L, W), 8.0) if self.mode == ABOVE else 1.3 * max(L, W) + 2.5 * H + 1.0
        return far * self.zoom

    def tick(self, xyz, heading: float, dt: float) -> tuple:
        dt = max(float(dt), 0.0)
        self.h += float(D.wrap(heading - self.h)) * (1.0 - math.exp(-dt / self.TURN))
        self.z += (float(xyz[2]) - self.z) * (1.0 - math.exp(-dt / self.RISE))
        L, _W, H = self.size
        on = 0.0 if self.mode == ABOVE else 0.35 * L * math.cos(self.side)      # it looks a little ahead of the thing
        at = (float(xyz[0]) + on * math.cos(self.h), float(xyz[1]) + on * math.sin(self.h), self.z + 0.6 * H)
        return at, self.distance, self.steep, float(D.wrap(self.h + self.side))


def eye(at, distance: float, steep: float, look: float) -> tuple:
    """Where the eye is."""
    c = math.cos(steep) * distance
    return at[0] - c * math.cos(look), at[1] - c * math.sin(look), at[2] + math.sin(steep) * distance


def lifted(at, distance: float, steep: float, ground: float, over: float = 0.4) -> float:
    """The steepness that keeps the eye ``over`` m above the ``ground`` under it."""
    need = (ground + over - at[2]) / max(distance, 1e-6)
    return max(steep, math.asin(min(max(need, -1.0), math.sin(math.radians(80.0)))))


# --------------------------------------------------------------------------------------------- the recording

def moved(samples, model) -> bool:
    """Did it go or turn at all?"""
    a = np.asarray(samples, float)
    return len(a) > 1 and (float(np.hypot(a[:, 1] - a[0, 1], a[:, 2] - a[0, 2]).max()) > 0.02
                           or float(np.abs(a[:, 3] - a[0, 3]).max()) > math.radians(0.5))


def trimmed(samples, model, until: float = 0.0, stand: float = STAND_S) -> np.ndarray:
    """The rows without the standing at the end: ``stand`` s of it stay, and everything before ``until`` s (a boom that still
    moved)."""
    a = np.asarray(samples, float)
    if len(a) < 3:
        return a
    dt = np.maximum(np.diff(a[:, 0]), 1e-9)
    go = (np.hypot(np.diff(a[:, 1]), np.diff(a[:, 2])) > D._of(model, "still") * dt) \
        | (np.abs(np.diff(a[:, 3])) > D._of(model, "still_yaw") * dt)
    if not go.any():
        return a
    last = max(float(a[int(np.nonzero(go)[0][-1]) + 1, 0]) + stand, float(until))
    n = int(np.searchsorted(a[:, 0], last + 1e-6, side="right"))
    return a[:max(n, 2)]


# ------------------------------------------------------------------------------------- lead motions on the way

class LeadRows:
    """The sliders moved during a take. ``note`` at every change, ``back`` after Backspace."""

    def __init__(self):
        self.rows: dict = {}
        self.start: dict = {}

    def note(self, name: str, t: float, was: float, now: float, dt: float) -> None:
        """The slider went from ``was`` to ``now`` % in the ``dt`` seconds before ``t``."""
        r = self.rows.setdefault(name, [])
        if not r:
            self.start[name] = float(was)
            r.append((0.0, float(was)))
        t0 = max(t - dt, 0.0)
        if t0 > r[-1][0] + 1e-6:                                   # it stood until then
            r.append((t0, r[-1][1]))
        if t > r[-1][0] + 1e-9:
            r.append((float(t), float(now)))
        else:
            r[-1] = (r[-1][0], float(now))

    @property
    def last(self) -> float:
        return max((r[-1][0] for r in self.rows.values()), default=0.0)

    def back(self, t: float) -> dict:
        """Everything after ``t`` forgotten -> {name: where its slider stood then}."""
        out = {}
        for name in list(self.rows):
            v = at(self.rows[name], t)
            keep = [q for q in self.rows[name] if q[0] <= t + 1e-9]
            if keep[-1][0] < t and abs(keep[-1][1] - v) > 1e-9:
                keep.append((t, v))
            out[name] = v
            if len(keep) > 1:
                self.rows[name] = keep
            else:
                del self.rows[name]
        return out

    def data(self) -> dict:
        """What the project keeps: few rows, rounded."""
        out = {}
        for name, r in self.rows.items():
            a = np.array(r, float)
            if np.ptp(a[:, 1]) < 1e-6:
                continue
            from .drive_fit import lines
            k = lines(a[:, 0], a[:, 1], LEAD_TOL)
            out[name] = [[round(float(t), 3), round(float(v), 3)] for t, v in a[k]]
        return out


def rows_of(data) -> dict:
    """The lead motions of ``Drive.extra`` that can be read: {name: (n, 2) array}. A damaged row is left out."""
    out = {}
    leads = data.get("leads") if isinstance(data, dict) else None
    for name, r in leads.items() if isinstance(leads, dict) else ():
        try:
            a = np.array(r, float)
        except (TypeError, ValueError):
            continue
        if isinstance(name, str) and a.ndim == 2 and a.shape[1] == 2 and len(a) and np.isfinite(a).all():
            a = a[np.argsort(a[:, 0], kind="stable")]
            a[:, 1] = np.clip(a[:, 1], 0.0, 100.0)
            out[name] = a
    return out


def at(rows, t):
    a = np.asarray(rows, float).reshape(-1, 2)
    return np.interp(t, a[:, 0], a[:, 1]) if np.ndim(t) else float(np.interp(t, a[:, 0], a[:, 1]))


def renamed(extra: dict, old: str, new: str) -> dict | None:
    """``extra`` with the lead motion called ``new``; None when it is not in it."""
    leads = extra.get("leads") if isinstance(extra, dict) else None
    if not isinstance(leads, dict) or old not in leads:
        return None
    return {**extra, "leads": {new if k == old else k: v for k, v in leads.items()}}


def spliced(old: dict, new: dict, t0: float, taken: float, shift: float | None) -> dict:
    """The lead motions of a drive with a stretch driven again: ``old`` up to ``t0`` s, the take's (``taken`` s long), and – back on
    the old path – what came after on the old one, ``shift`` s later (None: the drive ends with the take)."""
    out = {}
    a, b = rows_of({"leads": old}), rows_of({"leads": new})
    for name in {**a, **b}:
        rows = []
        if name in a:
            rows += [[t, v] for t, v in a[name].tolist() if t < t0] + [[t0, at(a[name], t0)]]
        elif name in b:
            rows.append([0.0, float(b[name][0, 1])])
        if name in b:
            rows += [[t0 + t, v] for t, v in b[name].tolist() if t > 0.0]
        end = t0 + taken
        if name in a and shift is not None:
            left = [[t + shift, v] for t, v in a[name].tolist() if t + shift > end]
            if left and name in b:
                rows.append([end, rows[-1][1]])
            elif left:
                rows.append([end, at(a[name], end - shift)])
            rows += left
        keep = [rows[0]]
        for q in rows[1:]:
            if q[0] > keep[-1][0] + 1e-6:
                keep.append(q)
            else:
                keep[-1] = [keep[-1][0], q[1]]
        if np.ptp([v for _t, v in keep]) > 1e-6:
            out[name] = [[round(float(t), 3), round(float(v), 3)] for t, v in keep]
    return out


# ------------------------------------------------------------------------------------------------------ the words

def driven_words(drive, model) -> str:
    """What the panel says about a take, before anybody changes it. "" for a drawn path."""
    n = sum(1 for p in drive.pieces if p.samples is not None)
    if not n:
        return "" if drive.made != "driven" else "Changed after it was driven: it goes along its smooth path"
    tol = D.length_text(D.tolerance(model))
    if drive.as_driven:
        return f"Plays exactly as you drove it. Change a point and that stretch becomes a smooth path, within {tol} of it"
    return f"Partly as you drove it: what you changed goes along its smooth path. The next change does that to its stretch too"


def stretch_words(piece) -> str:
    """Beside the mouse over a stretch: said before an edit, not after."""
    return "As you drove it – a change here makes this stretch a smooth path" if piece.samples is not None else ""


def next_name(names) -> str:
    n = 1
    names = set(names)
    while f"Take {n}" in names:
        n += 1
    return f"Take {n}"
