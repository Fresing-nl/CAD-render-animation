"""How high the tracks of a real place lie (task 0906a; note ``tasks/0906/REAL-RAILS.md``). No Blender, no network.

``lay(rails, ground, …)`` gives the tracks of ``core/real_rails.py`` their heights: along the measured ground, but smooth –
never steeper than their use allows, every change of slope rounded –; on a bridge straight from bank to bank and high enough
over water, streets and tracks; in a tunnel under the hill. Dams and cuttings follow by themselves (``core/rail_bed.py``).
Who gives way to whom:

* a track over a **track** or **water** rises as much as it takes;
* over a **street** it rises what it climbs within ``CLIMB`` metres; for the rest the street goes down (all of it, when the map
  says that the street lies low there): ``Rails.pins`` = the heights the streets must have;
* where a street crosses at the track's height, the street meets the rails (``pins`` too);
* a short tunnel in flat ground is a covered piece of level track, a longer one goes down.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import rail_make as MK
from . import rail_net as N
from . import rail_types as RT
from . import real_tables as TB
from .words import plural

CLIMB = 100.0               # m of ramp on each side a track takes to pass over a street; on a dam (the map says it) all it needs
SHORT_TUNNEL = 150.0        # m: shorter, in flat ground: a covered piece of level track
BANK = 5.0                  # m outside a bridge or tunnel where the ground is its own again
COVERED = 4.0               # m of ground over the rails: from there on it is a tunnel, before that a cutting
STANDS = 2.5                # m over the ground: a bridge is open under it even when the map names nothing there
NONE = -1e6


def _reach(s, places, slope: float) -> np.ndarray:
    """The lowest line over all ``places`` (metre, height) that is nowhere steeper than ``slope``."""
    out = np.full(len(s), NONE)
    for m, z in places:
        out = np.maximum(out, z - slope * np.abs(s - m))
    return out


class _Work:
    def __init__(self, rails, ground, water):
        self.rails, self.ground, self.water = rails, ground, water
        self.low: dict = {}                                # track -> [(metre, height it must reach, most it climbs, near m)]
        self.lower: dict = {}                              # (track, metre) -> height of a track below, once it is known
        for p in rails.passes:
            if p.over:
                self.low.setdefault(p.track, []).append(p)
        self.up: dict = {}
        for a, ma, b, mb in rails.high:
            self.up.setdefault(a, []).append((ma, b, mb))
        self.said = {i: d.spans for i, d in rails.drawn.items()}

    def spans(self, i: str, what: str) -> list:
        return [v for v in self.said.get(i, []) if v[2] == what]

    def change(self, t: N.Laid, s, p, z, close):
        """``rail_make.fit_heights``'s hook: the heights a track should have, with its bridges and tunnels."""
        z, close = z.copy(), close.copy()
        slope = 0.92 * t.use.slope
        lift = MK.lift(t)
        for a, b, what, _layer, _thing in self.said.get(t.id, []):
            if what not in ("bridge", "tunnel"):
                continue
            k = (s > a - BANK) & (s < b + BANK) & (close > MK.LEVEL_NEAR)
            if k.any():                                    # from bank to bank: what lies between is not its own ground
                m = np.nonzero(k)[0]
                i, j = max(m[0] - 1, 0), min(m[-1] + 1, len(s) - 1)
                ends = (z[i] if not k[i] else z[j], z[j] if not k[j] else z[i])
                z[k] = np.interp(s[k], [s[i], s[j]] if s[j] > s[i] else [s[i], s[i] + 1.0], ends)
        need, deep = [], []
        dams = self.spans(t.id, "embankment")
        for q in self.low.get(t.id, ()):
            if not s[0] - 1.0 <= q.m <= s[-1] + 1.0 or q.low:
                continue
            here = float(np.interp(q.m, s, z))
            want = self.street(q) + TB.RAIL_CLEAR["path" if q.foot else "road"]
            if float(np.interp(q.m, s, close)) <= MK.LEVEL_NEAR + 1e-6:
                continue                                   # (as high as the track beside it, which has done this already)
            dam = any(a - 60.0 < q.m < b + 60.0 for a, b, *_x in dams)
            need.append((q.m, want if dam else min(want, max(here, here + slope * CLIMB))))
        for m, other, mo in self.up.get(t.id, ()):
            if s[0] - 1.0 <= m <= s[-1] + 1.0:
                below = self.lower.get((other, round(mo, 1)))
                if below is None:
                    w = self.rails.worked.tracks[other]
                    q = w.line.at(np.array([mo]))[0]
                    below = float(self.ground(q[:, 0], q[:, 1])[0]) + MK.lift(w)
                need.append((m, below + TB.RAIL_CLEAR["rail"]))
        if self.water is not None:
            on = np.zeros(len(s), bool)
            for a, b, *_x in self.spans(t.id, "bridge"):
                on |= (s >= a - 1.0) & (s <= b + 1.0)
            wet = np.where(on, self.water(p[:, 0], p[:, 1], True), self.water(p[:, 0], p[:, 1], False))
            for i in np.nonzero(np.isfinite(wet))[0].tolist():
                over = bool(on[i])
                need.append((float(s[i]), float(wet[i]) + (TB.RAIL_CLEAR["water"] if over else lift + 0.6)))
        for a, b, *_x in self.spans(t.id, "tunnel"):
            k = np.nonzero((s >= a) & (s <= b))[0]
            if not len(k) or b - a < SHORT_TUNNEL:
                continue
            q = p[k]
            top = np.asarray(self.ground(q[:, 0], q[:, 1]), float)
            deep += [(float(s[i]), float(h) - TB.RAIL_COVER) for i, h in zip(k, top)]
        if deep:
            most = -_reach(s, [(m, -h) for m, h in deep], slope)
            k = most < z - 0.01
            z[k], close[k] = most[k], np.minimum(close[k], 0.4)
        if need:
            least = _reach(s, need, slope)
            k = least > z + 0.01
            z[k], close[k] = least[k], np.minimum(close[k], 0.4)
            for m, _h in need:
                close[np.abs(s - m) < 8.0] = np.minimum(close[np.abs(s - m) < 8.0], 0.1)
        return z, close

    def street(self, q) -> float:
        return float(np.asarray(self.ground(np.array([q.at[0]]), np.array([q.at[1]])))[0])


def lay(rails, ground, water=None, trams: bool = False) -> None:
    """Heights for the tracks of ``rails`` (``real_rails.Rails``; changed in place: ``net``, ``worked``, ``open``, ``bridges``,
    ``pins``, notes and facts). ``ground(x, y)`` -> heights of the ground; ``water(x, y, all)`` -> the level of the water
    there, nan where there is none (``all`` False: without the streams so small that a track runs over them as it is). ``trams`` = only
    the trams, once more (their ground is then the street's own surface: call it again when the streets lie)."""
    ids = [t.id for t in rails.net.tracks]
    only = [i for i in ids if not trams or rails.drawn[i].family == "tram"]
    if not only:
        return
    w = _Work(rails, ground, None if trams else water)
    for turn in range(2):
        rails.net = MK.fit_heights(rails.net, ground, () if len(only) == len(ids) else only, change=None if trams else w.change)
        rails.worked = N.work(rails.net)
        _level_tables(rails)
        if trams or not rails.high or turn:
            break
        short = False                                      # a track over another one: again, with the lower one's own height
        for a, ma, b, mb in rails.high:
            za, zb = (float(rails.worked.tracks[i].height(np.array([m]))[0][0]) for i, m in ((a, ma), (b, mb)))
            w.lower[(b, round(mb, 1))] = zb
            short = short or za - zb < TB.RAIL_CLEAR["rail"] - 0.15
        if not short:
            break
    if trams:
        return
    _open(rails, w)
    _pins(rails, w)


def _level_tables(rails) -> None:
    """All tracks at a turntable or traverser at one height: that of the longest of them."""
    new = []
    for p in rails.net.points:
        if RT.POINTS[p.row].shape not in ("table", "traverser"):
            continue
        ends = [(rails.worked.tracks[t.id], e) for t in rails.net.tracks for e, v in enumerate((t.start, t.end))
                if v.partition(":")[0] == p.id]
        if len(ends) < 2:
            continue
        first, e = max(ends, key=lambda v: (round(v[0].length, 2), v[0].id))
        level = float(first.height(np.array([e * first.length]))[0][0])
        for w, e in ends:
            by = level - float(w.height(np.array([e * w.length]))[0][0])
            if w.id == first.id or abs(by) < 1e-4 or not w.track.heights:
                continue
            free = not (w.track.start if e else w.track.end)     # a stub goes up or down whole
            new.append(replace(w.track, heights=tuple(
                (m, h + by * (1.0 if free else (m if e else w.length - m) / w.length)) for m, h in w.track.heights)))
    if new:
        rails.net = rails.net.put(*new)
        rails.worked = N.work(rails.net)


def _z(rails, i: str, m) -> np.ndarray:
    """The rails' middle at metres of a track."""
    t = rails.worked.tracks[i]
    m = np.asarray(m, float)
    return t.height(m)[0] + 0.0005 * np.abs(t.cant(m))


def _open(rails, w: _Work) -> None:
    """Which stretches have no ground of their own; the bridges with what lies below them."""
    rails.open, rails.bridges = [], []
    flat, dug = 0, 0
    for i, d in sorted(rails.drawn.items()):
        t = rails.worked.tracks.get(i)
        if t is None:
            continue
        for a, b, what, _layer, thing in d.spans:
            s = np.linspace(a, b, max(3, int((b - a) / 2.0) + 1))
            p = t.line.at(s)[0]
            g = np.asarray(w.ground(p[:, 0], p[:, 1]), float)
            z = _z(rails, i, s)
            if what == "tunnel":
                k = np.nonzero(g - z > COVERED)[0]
                if len(k):
                    rails.open.append((i, float(s[k[0]]), float(s[k[-1]])))
                    dug += 1
                    rails.facts.append((i, "tunnel", f"{s[k[-1]] - s[k[0]]:.0f} m", "guess", "where the ground lies more than "
                                        f"{COVERED:.0f} m over the rails; before that it is a cutting", thing))
                else:
                    flat += 1
            elif what == "bridge":
                over = [q for q in rails.passes if q.track == i and q.over and a - 2.0 <= q.m <= b + 2.0]
                words = {q.name or ("a path" if q.foot else "a street") for q in over}
                if any(u == i and a - 2.0 <= m <= b + 2.0 for u, m, _l, _m in rails.high):
                    words.add("a railway")
                if w.water is not None and np.isfinite(w.water(p[:, 0], p[:, 1], True)).any():
                    words.add("water")
                if words or float((z - MK.lift(t) - g).max()) > STANDS:
                    rails.open.append((i, float(a), float(b)))
                    rails.bridges.append((i, float(a), float(b), ", ".join(sorted(words)), (float(z[0]), float(z[-1]))))
                    rails.facts.append((i, "bridge", f"{z.max():+.1f} m", "guess", "as high as the ground at its ends and what "
                                        "passes under it ask" + (f": {', '.join(sorted(words))}" if words else ""), thing))
    if flat:
        rails.notes.append(f"{plural(flat, 'tunnel')} of the railway {'has' if flat == 1 else 'have'} no room under the ground here: "
                           "the track runs through at its own height, uncovered.")
    low = 0
    for a, ma, b, mb in rails.high:
        if float(_z(rails, a, ma) - _z(rails, b, mb)) < TB.RAIL_CLEAR["rail"] - 0.5:
            low += 1
    if low:
        rails.notes.append(f"At {plural(low, 'place')} a track passes over another one lower than a train needs: its ramp does not "
                           "fit in the square.")


def _pins(rails, w: _Work) -> None:
    """The heights the streets get from the tracks: level where they cross, down where a track passes over them."""
    rails.pins = [(c.road, c.at, float(_z(rails, c.track, c.m))) for c in rails.level_crossings]
    down = []
    for q in rails.passes:
        if not q.over:
            continue
        most = float(_z(rails, q.track, q.m)) - TB.RAIL_CLEAR["path" if q.foot else "road"]
        here = w.street(q)
        if here > most + 0.1:
            rails.pins.append((q.road, q.at, most))
            down.append((round(here - most, 1), q.name or ("a path" if q.foot else "a street")))
    if down:
        deep, name = max(down)
        rails.notes.append(f"{plural(len(down), 'place')} where a street passes under the railway: it goes down there (most: "
                           f"{name}, {deep:.1f} m), how deep is a guess.")


def above(rails, x: float, y: float, far: float = 6.0) -> float | None:
    """How high the rails lie near a place (None: no track there)."""
    best = None
    for i, t in rails.worked.tracks.items():
        if "/" in i:
            continue
        b = t.line.box(far)
        if not (b[0] <= x <= b[2] and b[1] <= y <= b[3]):
            continue
        m, o, past = t.line.locate(x, y)
        if abs(float(o)) <= far and float(past) <= 1.0:
            z = float(_z(rails, i, float(m)))
            best = z if best is None else max(best, z)
    return best


def taken_out(rails) -> None:
    """All heights back to flat (a net that could not be laid on this ground)."""
    rails.net = rails.net.put(*(replace(t, heights=()) for t in rails.net.tracks))
    rails.worked = N.work(rails.net)
