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
from . import real_rails
from . import real_tables as TB
from .words import plural

CLIMB = 100.0               # m of ramp on each side a track takes to pass over a street; on a dam (the map says it) all it needs
SHORT_TUNNEL = 150.0        # m: shorter, in flat ground: a covered piece of level track
BANK = 5.0                  # m outside a bridge or tunnel where the ground is its own again
COVERED = 4.0               # m of ground over the rails: from there on it is a tunnel, before that a cutting
STANDS = 2.5                # m over the ground: a bridge is open under it even when the map names nothing there
LAKE = 150.0                # m of water under a track the map names no bridge for: up to here a bridge, longer a dam
CROSS_LEVEL = 0.10          # the steepest ground on which two tracks cross at one height
DEEP = 20.0                 # m over or under the ground: said
GIVEN_SLOPE = 0.06          # … and the steepest slope that is believed
GIVEN_NEAR = 0.03           # m a track may lie from the heights its owner gives
NONE = -1e6


def _reach(s, places, slope: float, r: float) -> np.ndarray:
    """The lowest line over all ``places`` (metre, height) that is nowhere steeper than ``slope``, its tops rounded with ``r``."""
    out = np.full(len(s), NONE)
    for m, z in places:
        d = np.abs(s - m)
        out = np.maximum(out, z - np.where(d < slope * r, d * d / (2.0 * r), slope * d - 0.5 * r * slope * slope))
    return out


class _Work:
    def __init__(self, rails, ground, water, sea=None):
        self.rails, self.ground, self.water, self.sea = rails, ground, water, sea
        self.low: dict = {}                                # track -> [(metre, height it must reach, most it climbs, near m)]
        self.lower: dict = {}                              # (track, metre) -> height of a track below, once it is known
        for p in rails.passes:
            if p.over:
                self.low.setdefault(p.track, []).append(p)
        self.up: dict = {}
        self.apart: dict = {}                              # track -> its metres where another one passes over or under it
        for a, ma, b, mb in rails.high:
            self.apart.setdefault(a, []).append(ma)
            self.apart.setdefault(b, []).append(mb)
            self.up.setdefault(a, []).append((ma, b, mb))
        self.said = {i: d.spans for i, d in rails.drawn.items()}

    def spans(self, i: str, what: str) -> list:
        return [v for v in self.said.get(i, []) if v[2] == what]

    def change(self, t: N.Laid, s, p, z, close):
        """``rail_make.fit_heights``'s hook: the heights a track should have, with its bridges and tunnels."""
        z, close = self._change(t, s, p, z, close)
        if self.sea is not None and t.id in self.rails.given:      # known from its owner: that, whatever the ground does
            d = t.line.at(np.asarray(s, float))[1]
            v = [real_rails.given_height(self.rails, t.id, a, b) for a, b in zip(p, d)]
            k = np.array([x is not None for x in v])
            z[k] = np.array([x for x in v if x is not None], float) - self.sea
            close[k] = GIVEN_NEAR
            both = k[1:] & k[:-1]
            if both.any():                                 # (a real yard may be steeper than the usual one)
                real = float((np.abs(np.diff(z)) / np.maximum(np.diff(s), 1e-6))[both].max())
                return z, close, min(max(t.use.slope, 1.1 * real), GIVEN_SLOPE)
        return z, close

    def _change(self, t: N.Laid, s, p, z, close):
        z, close = z.copy(), close.copy()
        for m in self.apart.get(t.id, ()):                 # (there the other track is near, but not beside it)
            for a, b in _runs(close <= MK.LEVEL_NEAR, s):
                if a - 4.0 <= m <= b + 4.0 and b - a < 60.0:
                    k = (s >= a) & (s <= b)
                    z[k] = np.asarray(self.ground(p[k, 0], p[k, 1]), float) + MK.lift(t)
                    close[k] = MK.GROUND_NEAR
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
            most = -_reach(s, [(m, -h) for m, h in deep], slope, t.use.r_height)
            k = most < z - 0.01
            z[k], close[k] = most[k], np.minimum(close[k], 0.4)
        if need:
            least = _reach(s, need, slope, t.use.r_height)
            k = least > z + 0.01
            z[k], close[k] = least[k], np.minimum(close[k], 0.4)
            for m, _h in need:
                close[np.abs(s - m) < 8.0] = np.minimum(close[np.abs(s - m) < 8.0], 0.1)
        return z, close

    def street(self, q) -> float:
        return float(np.asarray(self.ground(np.array([q.at[0]]), np.array([q.at[1]])))[0])


def lay(rails, ground, water=None, trams: bool = False, sea: float | None = None) -> None:
    """Heights for the tracks of ``rails`` (``real_rails.Rails``; changed in place: ``net``, ``worked``, ``open``, ``bridges``,
    ``pins``, notes and facts). ``ground(x, y)`` -> heights of the ground; ``water(x, y, all)`` -> the level of the water
    there, nan where there is none (``all`` False: without the streams so small that a track runs over them as it is). ``trams`` = only
    the trams, once more (their ground is then the street's own surface: call it again when the streets lie). ``sea`` = how high
    above the sea z = 0 lies: tracks whose owner gives their heights (``rails.given``) get those; None = they follow the ground."""
    ids = [t.id for t in rails.net.tracks]
    only = [i for i in ids if not trams or rails.drawn[i].family == "tram"]
    if not only:
        return
    if not trams:
        _unsaid_bridges(rails, water)
        _too_steep_to_cross(rails, ground)
    w = _Work(rails, ground, None if trams else water, sea)
    if not trams:
        _steep(rails, ground)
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
    _far_off(rails, ground)


def _over(t, what, a: float = 0.0, step: float = 5.0):
    """(metres, ``what(x, y)``) along a track."""
    s = np.linspace(a, t.length - a, max(2, int(t.length / step) + 1))
    p = t.line.at(s)[0]
    return s, np.asarray(what(p[:, 0], p[:, 1]), float)


def _runs(on, s) -> list:
    """(from metre, to metre) of every stretch where ``on``."""
    e = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    return [(float(s[a]), float(s[b - 1])) for a, b in zip(e[::2], e[1::2])]


def _unsaid_bridges(rails, water) -> None:
    """A river under a track without a word about a bridge: there is one all the same. A lake: a dam."""
    if water is None:
        return
    new, dams = 0, 0.0
    for i, d in sorted(rails.drawn.items()):
        t = rails.worked.tracks.get(i)
        if t is None or d.family == "tram":
            continue
        s, wet = _over(t, lambda x, y: water(x, y, False), step=2.0)
        on = np.isfinite(wet)
        for a, b, what, *_x in d.spans:
            if what in ("bridge", "tunnel"):
                on &= (s < a - 4.0) | (s > b + 4.0)
        for a, b in _runs(on, s):
            if b - a > LAKE:
                dams += b - a
                continue
            a, b = max(a - BANK, 0.0), min(b + BANK, t.length)
            d.spans.append((a, b, "bridge", 1, ""))
            rails.facts.append((i, "bridge", f"{b - a:.0f} m", "guess", "the track crosses water and the map names no bridge", ""))
            new += 1
        d.spans.sort(key=lambda v: v[:2])
    if new:
        rails.notes.append(f"{plural(new, 'bridge')} over water that the map does not name: the track crosses it there (a guess).")
    if dams:
        rails.notes.append(f"{dams:.0f} m of track lie in wide water without a bridge in the map: a dam carries them (a guess).")


def _too_steep_to_cross(rails, ground) -> None:
    """Two tracks cross at one height only where the ground is near level: on a mountain side the steeper one goes over."""
    gone = []
    for p in rails.net.points:
        if RT.POINTS[p.row].shape != "diamond" or p.m is None or not p.other:
            continue
        a, b = rails.worked.tracks.get(p.on), rails.worked.tracks.get(p.other)
        if a is None or b is None or rails.drawn[a.id].family != "rail":
            continue
        at = a.line.at(np.array([p.m]))[0]
        ways = []
        for t, m in ((a, float(p.m)), (b, float(b.line.locate(at[:, 0], at[:, 1])[0][0]))):
            q = t.line.at(np.clip(np.array([m - 10.0, m + 10.0]), 0.0, t.length))[0]
            g = np.asarray(ground(q[:, 0], q[:, 1]), float)
            ways.append((abs(float(g[1] - g[0])) / 20.0, t, m))
        (_s2, low, mb), (steep, top, ma) = sorted(ways, key=lambda v: (v[0], v[1].id))
        if steep < CROSS_LEVEL:
            continue
        gone.append(p.id)
        rails.high.append((top.id, ma, low.id, mb))
        d = rails.drawn[top.id]
        d.spans.append((max(ma - 9.0, 0.0), min(ma + 9.0, top.length), "bridge", 1, ""))
        d.spans.sort(key=lambda v: v[:2])
    if gone:
        rails.net = replace(rails.net, points=tuple(p for p in rails.net.points if p.id not in gone))
        rails.worked = N.work(rails.net)
        rails.facts = [f for f in rails.facts if f[0] not in gone]
        rails.notes.append(f"At {plural(len(gone), 'place')} where two tracks cross the ground is too steep to do so at one height: "
                           "the steeper one passes over the other there (a guess).")


def _steep(rails, ground) -> None:
    """A narrow line whose ground climbs more than its use allows is a mountain railway (the map says it only sometimes)."""
    new = []
    for i, d in sorted(rails.drawn.items()):
        t = rails.worked.tracks.get(i)
        if t is None or d.family != "rail" or t.gauge > 1.2 or t.use.slope >= RT.USES["mountain"].slope or t.length < 150.0:
            continue
        s, g = _over(t, ground)
        k = int(100.0 / (s[1] - s[0]))
        if k < 1 or len(g) <= k or float(np.abs(g[k:] - g[:-k]).max()) / 100.0 < 1.5 * t.use.slope:
            continue
        new.append(replace(t.track, use="mountain", type=t.type.id, speed=min(t.speed, RT.USES["mountain"].speed)))
        rails.facts = [f for f in rails.facts if f[:2] not in ((i, "use"), (i, "speed"))]
        rails.facts.append((i, "use", RT.USES["mountain"].words, "guess", "a narrow line on ground too steep for any other", ""))
        rails.facts.append((i, "speed", f"{new[-1].speed:g} km/h", "guess", "the usual one for such a track", ""))
    if new:
        rails.net = rails.net.put(*new)
        rails.worked = N.work(rails.net)


def _far_off(rails, ground) -> None:
    """Dams and cuttings no railway has: said."""
    worst, count = (0.0, "", ""), 0
    for i, d in sorted(rails.drawn.items()):
        t = rails.worked.tracks.get(i)
        if t is None:
            continue
        s, g = _over(t, ground)
        off = _z(rails, i, s) - g
        for j, a, b in rails.open:
            if j == i:
                off[(s >= a) & (s <= b)] = 0.0
        k = int(np.abs(off).argmax())
        if abs(off[k]) > DEEP:
            count += 1
            worst = max(worst, (abs(float(off[k])), "a dam" if off[k] > 0.0 else "a cutting", t.track.name or i))
    if count:
        rails.notes.append(f"{plural(count, 'track')} {'lies' if count == 1 else 'lie'} on a dam or in a cutting of more than "
                           f"{DEEP:.0f} m (most: {worst[2]}, {worst[1]} of {worst[0]:.0f} m): the ground is steeper there than "
                           "such a track may be, and the map names no bridge or tunnel.")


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
                    # (heights known from the owner may lie lower than the ground's coarse grid: at the bridge's ends it is dug
                    # away like beside it, open only from where the ground lies under the track)
                    k = np.nonzero(g < z - MK.lift(t) + 0.05)[0] if i in rails.given else np.arange(len(s))
                    if len(k):
                        rails.open.append((i, float(s[k[0]]), float(s[k[-1]])))
                    rails.bridges.append((i, float(a), float(b), ", ".join(sorted(words)), (float(z[0]), float(z[-1]))))
                    rails.facts.append((i, "bridge", f"{z.max():+.1f} m", "guess", "as high as the ground at its ends and what "
                                        "passes under it ask" + (f": {', '.join(sorted(words))}" if words else ""), thing))
    _turnouts_on_bridges(rails)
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


def _turnouts_on_bridges(rails) -> None:
    """A track that leaves another one on a bridge has no ground of its own either until that bridge ends."""
    spans = [(i, a, b) for i, a, b, _w, _z in rails.bridges]
    on = {p.id: p for p in rails.net.points}
    for t in rails.net.tracks:
        w = rails.worked.tracks[t.id]
        for end, name in enumerate((t.start, t.end)):
            p = on.get(name.partition(":")[0]) if name else None
            if p is None or p.on not in rails.worked.tracks or p.on == t.id or p.m is None:
                continue
            for i, a, b in spans:
                if i != p.on or not a <= p.m <= b:
                    continue
                s = np.arange(0.0, min(w.length, b - a + 20.0), 1.0)
                q = w.line.at(w.length - s if end else s)[0]
                m, o, past = rails.worked.tracks[i].line.locate_near(q[:, 0], q[:, 1], 12.0)
                off = np.nonzero(~((past <= 0.0) & (np.abs(o) < 12.0) & (m >= a) & (m <= b)))[0]
                far = float(s[off[0]]) if len(off) else float(s[-1])
                if far > 1.0:
                    rails.open.append((t.id, w.length - far, w.length) if end else (t.id, 0.0, far))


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
