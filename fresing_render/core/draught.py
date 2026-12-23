"""How deep a ship lies (task 0851c; no Blender): is the model a hull, how high is it up to the main deck, and the
water level the app suggests for it – a third of that height (the owner, 22 Dec: "Suggest a water level").

Read from the model's surface only, never from names. Points are spread over the triangles and sorted into a plan grid:

- the **main deck** is the highest height at which level faces still cover most of the plan (a wheelhouse roof, a
  gantry or a bulwark rail covers little);
- the **keel** is the height below which only a tenth of the deck's plan reaches (thrusters and a skeg do not count);
- it is a **hull** when the deck is long and narrow, the height is that of a ship, the deck has something well below it
  nearly everywhere, and there is a wall down both sides. A machine on feet, a frame, a table or a pile fails one of
  these. When unsure: None, and the app says nothing.

:func:`suggest` is the one place a water level is proposed: 0840b, which will know the real floating depth from the
weight, puts its better number in there.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

SHARE = 1.0 / 3.0          # of the hull's height: the suggested draught
MIN_LENGTH = 8.0           # m: smaller things are machines, pallets and boxes
MIN_BEAM = 2.0             # m
LENGTH_BEAM = (2.2, 14.0)  # a container ship is ~7, a tug ~3, a barge 2.5 … 5
DEPTH_BEAM = (0.12, 0.75)  # ships 0.3 … 0.73 (a small narrow workboat); a flat plate is less, a container or a machine's housing more
DECK_LEVEL = 0.6           # a level counts when it covers this share of what the widest level covers
DECK_FILL = 0.6            # … and fills its own outline (not two rails or a ring of beams)
BOTTOM = 0.7               # share of the deck's cells with something in the lower half
SIDES = 0.7                # share of the side wall found, column by column and height by height
NX, NY = 72, 24            # plan cells along and across
SAMPLES = 300_000


@dataclass(frozen=True)
class Hull:
    keel: float            # z of the bottom (m, the triangles' own frame)
    deck: float            # z of the main deck
    length: float          # of the main deck
    beam: float

    @property
    def depth(self) -> float:
        return self.deck - self.keel


def _long_axis(xy: np.ndarray) -> float:
    """The turn (radians) that lays the smallest rectangle round ``xy`` along x."""
    best = (np.inf, 0.0)
    for a in np.radians(np.arange(0.0, 180.0, 0.5)):
        c, s = np.cos(a), np.sin(a)
        u, v = xy[:, 0] * c + xy[:, 1] * s, xy[:, 1] * c - xy[:, 0] * s
        du, dv = np.ptp(u), np.ptp(v)
        if du >= dv and du * dv < best[0] - 1e-9:
            best = (du * dv, float(a))
    return best[1]


def _points(tris: np.ndarray):
    """Points spread evenly over the surface, each with "its face is level" (seeded: the same model, the same answer)."""
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    n = np.cross(e1, e2)
    twice = np.linalg.norm(n, axis=1)
    keep = twice > 1e-12
    tris, e1, e2, n, twice = tris[keep], e1[keep], e2[keep], n[keep], twice[keep]
    if not len(tris):
        return None
    rng = np.random.default_rng(851)
    want = twice / twice.sum() * SAMPLES
    count = np.floor(want + rng.random(len(want))).astype(np.int64)
    i = np.repeat(np.arange(len(tris)), count)
    a, b = rng.random(len(i)), rng.random(len(i))
    flip = a + b > 1.0
    a[flip], b[flip] = 1.0 - a[flip], 1.0 - b[flip]
    p = tris[i, 0] + e1[i] * a[:, None] + e2[i] * b[:, None]
    return p, (np.abs(n[:, 2]) / twice > 0.95)[i]


def hull_of(tris) -> Hull | None:
    """The hull in these triangles (N x 3 x 3, metres, z up), or None when it is not clearly one."""
    tris = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
    if not len(tris) or not np.isfinite(tris).all():
        return None
    v = tris.reshape(-1, 3)
    mn, mx = v.min(axis=0), v.max(axis=0)
    if max(mx[0] - mn[0], mx[1] - mn[1]) < MIN_LENGTH:
        return None
    got = _points(tris)
    if got is None:
        return None
    p, level = got
    # the plan is turned by the lower part of the model: a mast or a crane's jib high up does not turn a ship
    low = p[p[:, 2] <= mn[2] + 0.4 * (mx[2] - mn[2])]
    if len(low) < 100:
        return None
    a = _long_axis(low[:: max(1, len(low) // 4000), :2])
    c, s = np.cos(a), np.sin(a)
    u, w, z = p[:, 0] * c + p[:, 1] * s, p[:, 1] * c - p[:, 0] * s, p[:, 2]
    u0, w0 = u.min(), w.min()
    du, dw = (u.max() - u0) / NX, (w.max() - w0) / NY
    if du <= 0 or dw <= 0:
        return None
    iu = np.minimum(((u - u0) / du).astype(np.int64), NX - 1)
    iw = np.minimum(((w - w0) / dw).astype(np.int64), NY - 1)
    cell = iu * NY + iw

    # ---- the main deck
    step = max(0.01, 0.01 * dw * NY)
    zl, cl = z[level], cell[level]
    if not len(zl):
        return None
    zb = ((zl - mn[2]) / step).astype(np.int64)
    pairs = np.unique(np.concatenate([zb * (NX * NY) + cl, (zb + 1) * (NX * NY) + cl]))     # a window of two steps
    bins, covered = np.unique(pairs // (NX * NY), return_counts=True)
    wide = bins[covered >= DECK_LEVEL * covered.max()]
    deck_bin = int(wide.max())
    cells = pairs[pairs // (NX * NY) == deck_bin] % (NX * NY)
    deck = float(np.median(zl[(zb == deck_bin) | (zb == deck_bin - 1)]))
    plan = np.zeros((NX, NY), dtype=bool)
    plan.ravel()[cells] = True
    cols = np.flatnonzero(plan.any(axis=1))
    first = np.argmax(plan, axis=1)
    last = NY - 1 - np.argmax(plan[:, ::-1], axis=1)
    if plan.sum() < DECK_FILL * (last - first + 1)[cols].sum():
        return None
    beam = float(np.percentile((last - first + 1)[cols], 90) * dw)

    # ---- the keel, and is there a ship under that deck
    under = z <= deck + step
    lowest = np.full(NX * NY, np.inf)
    np.minimum.at(lowest, cell[under], z[under])
    lows = lowest[plan.ravel()]
    lows = lows[np.isfinite(lows)]
    if not len(lows):
        return None
    keel = float(np.percentile(lows, 10))
    depth = deck - keel
    # the hull's length, its raised bow with it: everything that reaches well below the deck
    deep = np.flatnonzero((lowest <= deck - 0.5 * depth).reshape(NX, NY).any(axis=1))
    if not len(deep):
        return None
    length = float((deep.max() - deep.min() + 1) * du)
    if not (length >= MIN_LENGTH and beam >= MIN_BEAM and LENGTH_BEAM[0] <= length / beam <= LENGTH_BEAM[1]
            and DEPTH_BEAM[0] <= depth / beam <= DEPTH_BEAM[1]):
        return None
    if np.mean(lows <= deck - 0.5 * depth) < BOTTOM:
        return None
    heights = 4
    band = (z > keel + 0.2 * depth) & (z < deck - 0.1 * depth) & ~level
    h = ((z[band] - keel - 0.2 * depth) / (0.7 * depth) * heights).astype(np.int64).clip(0, heights - 1)
    wall = np.zeros((NX, NY, heights), dtype=bool)
    wall[iu[band], iw[band], h] = True
    found = total = 0
    for i in cols:
        half = (last[i] - first[i] + 1) // 2
        reach = max(2, int(round(0.4 * half)))              # round bilges and a flared bow stand a little inward
        for side in (slice(max(0, first[i] - 1), first[i] + reach), slice(max(0, last[i] - reach + 1), last[i] + 2)):
            found += int(wall[i, side].any(axis=0).sum())
            total += heights
    if found < SIDES * total:
        return None
    return Hull(keel=keel, deck=deck, length=length, beam=beam)


def suggest(models, bottom: float, floor_gap: float = 0.0) -> tuple[float, float] | None:
    """(water level, how much of it lies under the keel) for a project, or None. ``models`` = each imported model's
    triangles (the largest hull among them counts: a winch of its own on the deck is none). ``bottom`` = the lowest
    point of the whole project: the Water level is counted from there (less the floor gap), so thrusters under the keel
    come on top of the third."""
    hulls = [h for h in (hull_of(t) for t in models) if h is not None]
    if not hulls:
        return None
    hull = max(hulls, key=lambda h: h.length * h.beam)
    below = max(0.0, float(hull.keel) - float(bottom)) + float(floor_gap)
    level = round(below + SHARE * hull.depth, 1)
    return (level, round(below, 1)) if level > 0.0 else None


def line(suggested: float, below: float, now: float, show) -> str:
    """The row under Water level. ``show(metres)`` = a length in the user's units. It stays when another level is
    typed (the panel stays still) and then only says what the third was."""
    what = "what hangs under the keel plus a third of the hull" if below >= 0.05 else "a third of the hull"
    if abs(now - suggested) < 0.005:
        return f"Suggested: {show(suggested)}, {what}. Type the real draught."
    return f"Suggestion was {show(suggested)}, {what}."
