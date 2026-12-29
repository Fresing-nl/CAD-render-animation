"""A platform on three or six cylinders with ball ends (task 0857e) – the numbers, no Blender.

**The frame.** Everything here is in the platform's own frame: its origin the middle of the balls under the platform as
drawn, Z square to them (away from the base; straight up when it is within ``UP`` of that), X to the front. ``A`` = the
balls in the base, ``B`` = the balls in the platform as drawn, one row per cylinder.

**Where the platform is** = up to six values (``KEYS``), each an ordinary joint of the app, stacked in this order:
height, shift forward, shift sideways, tilt sideways, tilt forward, turn (``place`` = the same in one matrix). On three
cylinders only the height and the two tilts: three lengths can hold no more; what keeps it from shifting is something else
on the real machine.

**No solver runs.** The platform's place is given and each cylinder's length follows from it, so it can never jump to
another way of standing. What can go wrong is a stroke: ``over`` says by how much, ``stop`` where a slider has to stop,
``ranges`` how far each value goes by itself, ``film_lines`` what a film asks of each cylinder. ``D`` = what else moves
the platform against its base at that moment (the sea, while it is kept still).
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

KEYS = ("height", "shift_x", "shift_y", "tilt_x", "tilt_y", "turn")
OF = {3: ("height", "tilt_x", "tilt_y"), 6: KEYS}
SLIDES = ("height", "shift_x", "shift_y")
WORDS = {"height": "height", "shift_x": "shift forward", "shift_y": "shift sideways", "tilt_x": "tilt sideways",
         "tilt_y": "tilt forward", "turn": "turn"}
FRONTS = {"+X": (1.0, 0.0, 0.0), "-X": (-1.0, 0.0, 0.0), "+Y": (0.0, 1.0, 0.0), "-Y": (0.0, -1.0, 0.0)}
UP = math.radians(2.0)
TOL = 5e-5                           # m: out of its stroke from here on (as ``ball_ends.REACH_TOL``)
MOST_ANGLE = math.radians(60.0)
STEPS = 48
SHAKY = 0.02                         # the smallest pull a set of cylinders gives in any direction (1 = straight on)


def axes(b, a, front: str = "+X") -> tuple:
    """(origin, 3 x 3 with the frame's X, Y, Z as columns) in world coordinates from the balls in the platform ``b`` and in
    the base ``a``. ValueError in words when the balls give no plane."""
    b, a = np.asarray(b, float), np.asarray(a, float)
    mid = b.mean(0)
    _u, s, vt = np.linalg.svd(b - mid)
    if len(b) < 3 or s[1] < 0.02 * s[0] or s[0] < 1e-4:
        raise ValueError("The balls under the platform lie on one line: nothing holds it from tipping over that line")
    z = vt[2]
    if z @ (mid - a.mean(0)) < 0:
        z = -z
    for w in ((0.0, 0.0, 1.0), (0.0, 0.0, -1.0)):
        if z @ np.array(w) > math.cos(UP):
            z = np.array(w)
    x = np.array(FRONTS.get(front, FRONTS["+X"]))
    if abs(x @ z) > 0.9:                              # a platform on a wall: the front is what is nearest to up
        x = np.array((0.0, 0.0, 1.0))
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    return mid, np.column_stack((x, np.cross(z, x), z))


def to_frame(points, origin, R) -> np.ndarray:
    return (np.asarray(points, float) - origin) @ R


def place(values: dict) -> np.ndarray:
    """4 x 4: where the platform stands in its frame for these values (metres and radians; what is missing is 0)."""
    g = lambda k: float(values.get(k, 0.0))                                                       # noqa: E731
    (sx, cx), (sy, cy), (sz, cz) = ((math.sin(g(k)), math.cos(g(k))) for k in ("tilt_x", "tilt_y", "turn"))
    Rx = np.array(((1, 0, 0), (0, cx, -sx), (0, sx, cx)))
    Ry = np.array(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)))
    Rz = np.array(((cz, -sz, 0), (sz, cz, 0), (0, 0, 1)))
    M = np.eye(4)
    M[:3, :3] = Rx @ Ry @ Rz
    M[:3, 3] = g("shift_x"), g("shift_y"), g("height")
    return M


class Legs(NamedTuple):
    A: np.ndarray                    # (n, 3) the balls in the base, in the frame
    B: np.ndarray                    # (n, 3) the balls in the platform as drawn
    closed: np.ndarray               # (n,) ball to ball with the rod fully in
    full: np.ndarray                 # (n,) the stroke

    def lengths(self, values: dict, D=None) -> np.ndarray:
        M = place(values) if D is None else np.asarray(D, float) @ place(values)
        return np.linalg.norm(self.B @ M[:3, :3].T + M[:3, 3] - self.A, axis=1)


def legs(A, B, closed, full) -> Legs:
    return Legs(*(np.asarray(v, float) for v in (A, B, closed, full)))


def over(L, closed, full) -> np.ndarray:
    """How far each cylinder is out of its stroke: > 0 its rod would have to come out further, < 0 further in, 0 it fits."""
    out = np.asarray(L, float) - closed
    far = out - full
    return np.where(far > TOL, far, np.where(out < -TOL, out, 0.0))


def worst(g: Legs, values: dict, D=None) -> float:
    return float(np.abs(over(g.lengths(values, D), g.closed, g.full)).max())


def stop(g: Legs, now: dict, key: str, want: float, D=None) -> float:
    """The value ``key`` gets when a slider asks for ``want``: ``want``, or the last place on the way there at which every
    cylinder is inside its stroke. A platform that stands out of reach already may only go where it does not get worse."""
    v0 = float(now.get(key, 0.0))
    if want == v0:
        return want
    most = worst(g, now, D) + 1e-9
    good = v0
    for k in range(1, STEPS + 1):
        v = v0 + (want - v0) * k / STEPS
        if worst(g, dict(now, **{key: v}), D) > most:
            bad = v
            for _ in range(40):
                mid = 0.5 * (good + bad)
                if worst(g, dict(now, **{key: mid}), D) > most:
                    bad = mid
                else:
                    good = mid
            return good
        good = v
    return want


def ranges(g: Legs, keys) -> dict:
    """{key: (least, most)}: how far each value goes while the others are 0 (as drawn)."""
    reach = float(g.full.max()) * 2.0 + 0.01
    out = {}
    for k in keys:
        far = reach if k in SLIDES else MOST_ANGLE
        out[k] = (stop(g, {}, k, -far), stop(g, {}, k, far))
    return out


def pull(g: Legs, keys) -> float:
    """How firmly the cylinders hold the platform as drawn, 0 … 1: the smallest share of any small move (of the ``keys``)
    that shows in a cylinder's length. Near 0 the platform can move although no cylinder does."""
    size = float(np.linalg.norm(g.B - g.B.mean(0), axis=1).max()) or 1.0
    J = []
    for k in keys:
        h = 1e-4 if k in SLIDES else 1e-4 / size
        J.append((g.lengths({k: h}) - g.lengths({k: -h})) / 2e-4)
    return float(np.linalg.svd(np.array(J).T, compute_uv=False)[-1])


# ------------------------------------------------------------------------------------------------------------- words

def mm(v: float) -> str:
    """A length with its thousands apart: "1,144 mm" – in the user's own unit."""
    from . import units_text as ut
    return ut.mm(v, 0)


class Late(NamedTuple):
    """What a film asks too much of one cylinder."""
    name: str
    frame: int                       # the first frame at which it is out of its stroke (from 0)
    over: float                      # the most it is out (as ``over``)
    full: float
    at: int                          # the frame of the most


def film(L, closed, full, names) -> list:
    """The cylinders that leave their stroke in a film: ``L`` (frames, n) = the lengths. The earliest first."""
    o = over(np.asarray(L, float), np.asarray(closed, float), np.asarray(full, float))
    out = []
    for k, name in enumerate(names):
        bad = np.nonzero(o[:, k])[0]
        if len(bad):
            at = int(np.abs(o[:, k]).argmax())
            out.append(Late(name, int(bad[0]), float(o[at, k]), float(np.asarray(full, float)[k]), at))
    return sorted(out, key=lambda r: (r.frame, r.name))


def film_lines(rows, fps: float) -> list[str]:
    """"'Leg 5' runs out of stroke at 1.4 s: needs 1,144 mm, has 900 mm"."""
    out = []
    for r in rows:
        t = f"{r.frame / fps:.1f} s"
        out.append(f"'{r.name}' runs out of stroke at {t}: needs {mm(r.full + r.over)}, has {mm(r.full)}" if r.over > 0 else
                   f"'{r.name}' is fully in at {t} and would have to go {mm(-r.over)} further")
    return out


def count_problem(n: int) -> str:
    """'' for three or six cylinders, else what to do."""
    if n in OF:
        return ""
    if not n:
        return "No cylinders yet"
    return (f"{n} cylinder{'' if n == 1 else 's'}: a platform stands on three or on six. " +
            ("Click a cylinder that is missing in the main window, then press Add clicked" if n < 6 else
             "Untick the ones that do not carry it"))
