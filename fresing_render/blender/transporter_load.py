"""What lies on a modular transporter (task 0929): which of the things picked really stand on it, when the bed touches them, how they go along, and
what they weigh. ``transporter.bake`` calls ``carry`` once the beds of the whole film are known.

* **Together** (``piles``): a thing goes along when it stands on the bed, or on something that does. The rest stays and is named.
* **The touch** is looked for at every picture of a Bed step, on the bed as it leans there: a leaning bed meets a level load at one end, and from
  there on the load turns with the bed; the app says so. The same when it is set down.
* **Two under one load**: it lies on the one plane their beds make (``core/heavy_pair.py``).
"""
from __future__ import annotations

import math

import numpy as np
from mathutils import Vector

from . import transporter as T

NEAR = .03                          # m between two things that stand on each other
SUNK = .05                          # m one may be drawn into the other
INSIDE = .005                       # m of bed in a load that is worth a word
LEANS = math.radians(.15)           # a touch at one end only: worth a word from here on
PLATE = .010                        # m: how thick an open surface is taken for its weight


class Thing:
    """One of the things picked: its shapes for rays, points of its underside, where it stood at home."""

    def __init__(self, scene, ob):
        from . import ground_drag as GD
        self.ob, self.name = ob, T.DR.shown_name(ob)
        self.solids = T._solids(scene, [ob])
        self.lo = np.min([s[2] for s in self.solids], axis=0) if self.solids else np.full(3, np.inf)
        self.hi = np.max([s[3] for s in self.solids], axis=0) if self.solids else np.full(3, -np.inf)
        try:
            th = GD.Thing(scene, [ob])
            P = (np.c_[th.under.pts, np.ones(len(th.under.pts))] @ np.linalg.inv(th.B).T)[:, :3]
            self.feet = P if len(P) <= 4000 else P[np.argsort(P[:, 2])[:4000]]
        except RuntimeError:                                        # (nothing of it is shown)
            self.feet = np.zeros((0, 3))
        self.moved = None                                           # (frames, 4, 4) what has moved it since it stood at home
        self.on = None                                              # (its place in the frame that carries it, which beds)
        self.rode, self.left = False, None                          # did it ever go along; the picture it was set down at

    def met(self, P, up: float) -> np.ndarray:
        """The heights (at home) where rays straight up (``up`` = 1) or down (-1) from points (n, 3) first meet it; nan = nothing."""
        out = np.full(len(P), np.nan)
        for solid, _M, lo, hi in self.solids:
            on = np.nonzero(((P[:, :2] >= lo[:2]) & (P[:, :2] <= hi[:2])).all(1) & ((hi[2] >= P[:, 2]) if up > 0 else (lo[2] <= P[:, 2])))[0]
            d = (solid.mi.to_3x3() @ Vector((0, 0, up))).normalized()
            for i in on.tolist():
                hit, loc, _n, _i = solid.cast(solid.mi @ Vector(P[i]), d)
                if hit:
                    z = (solid.mw @ loc).z
                    out[i] = z if np.isnan(out[i]) else (min if up > 0 else max)(out[i], z)
        return out


def _home(P, moved) -> np.ndarray:
    M = np.linalg.inv(moved)
    return P @ M[:3, :3].T + M[:3, 3]


def _out(P, moved) -> np.ndarray:
    return P @ moved[:3, :3].T + moved[:3, 3]


def stands_on(a: Thing, b: Thing) -> bool:
    """Does ``a`` stand on ``b``, both where they are at home?"""
    lo, hi = np.maximum(a.lo, b.lo)[:2], np.minimum(a.hi, b.hi)[:2]
    if (hi < lo).any() or a.lo[2] > b.hi[2] + NEAR or a.hi[2] < b.lo[2]:
        return False
    e = np.minimum(1e-3, (hi - lo) / 4)
    q = np.stack(np.meshgrid(*(np.linspace(lo[i] + e[i], hi[i] - e[i], 13) for i in (0, 1))), -1).reshape(-1, 2)
    under = a.met(np.c_[q, np.full(len(q), a.lo[2] - 1.0)], 1)
    P = np.r_[np.c_[q, under][np.isfinite(under)], a.feet[((a.feet[:, :2] >= lo) & (a.feet[:, :2] <= hi)).all(1)][:600]]
    if not len(P):
        return False
    top = b.met(P + (0, 0, SUNK), -1)
    return bool((P[:, 2] - top <= NEAR).any())                      # (nan: no)


def piles(things) -> list:
    """The things that stand on each other, as lists of numbers."""
    n = len(things)
    who = list(range(n))
    for i in range(n):
        for j in range(i):
            if who[i] != who[j] and (stands_on(things[i], things[j]) or stands_on(things[j], things[i])):
                old = who[i]
                who = [who[j] if w == old else w for w in who]
    return [[i for i in range(n) if who[i] == w] for w in dict.fromkeys(who)]


# --------------------------------------------------------------------------------------------------- the beds

class Beds:
    """The transporter(s) that carry it, at every picture (``transporter._one``'s numbers)."""

    def __init__(self, one, two):
        self.q = [one, *two]
        self.long = max(float(np.hypot(q["bed"][0][0, 3] - one["bed"][0][0, 3], q["bed"][0][1, 3] - one["bed"][0][1, 3])) for q in self.q) + max(q["lay"].x1 - q["lay"].x0 for q in self.q)
        self._frames: dict = {}
        self.pickups = []  # one map of load to supporting beds after each pickup, including the start

    def frame(self, which: tuple) -> np.ndarray:
        """(frames, 4, 4) where what lies on these beds is carried: one bed's own place; on several the line from the first one's middle to the last one's."""
        got = self._frames.get(which)
        if got is None:
            q = [self.q[i] for i in which]
            if len(q) == 1:
                got = q[0]["bed"]
            else:
                p = [np.einsum("nij,j->ni", b["bed"], np.array([*b["m"].middle, b["m"].drawn, 1.0]))[:, :3] for b in (q[0], q[-1])]
                x = p[0] - p[1]
                x /= np.linalg.norm(x, axis=1)[:, None]
                y = np.cross(sum(b["bed"][:, :3, 2] for b in q), x)
                y /= np.linalg.norm(y, axis=1)[:, None]
                got = np.tile(np.eye(4), (len(x), 1, 1))
                got[:, :3, 0], got[:, :3, 1], got[:, :3, 2], got[:, :3, 3] = x, y, np.cross(x, y), .5 * (p[0] + p[1])
            self._frames[which] = got
        return got

    def _slabs(self, q) -> list:
        lay, w = q["lay"], q["lay"].t.width / 2
        return [(y - w, y + w) for y in lay.ys] + ([(lay.half_y - lay.half_wide / 2, lay.half_y + lay.half_wide / 2)] if lay.has_half else [])

    def points(self, i: int, f: int) -> np.ndarray:
        """(n, 3) points all over bed ``i``'s top at picture ``f``, its edges too."""
        q = self.q[i]
        lay = q["lay"]
        x = np.linspace(lay.x0 + .002, lay.x1 - .002, max(9, int((lay.x1 - lay.x0) / .25) + 1))
        y = np.concatenate([np.linspace(a + .002, b - .002, 9) for a, b in self._slabs(q)])
        P = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
        return _out(np.c_[P, np.full(len(P), q["m"].drawn)], q["bed"][f])

    def gaps(self, thing: Thing, i: int, rows, moved) -> tuple:
        """((k,) how far bed ``i`` is under a thing that stands still where ``moved`` (4, 4) brought it, for the pictures ``rows``; + = clear, - = in it, inf =
        not under it; [(points (n, 3), the bed's height under them)] of the last picture looked at) – on the bed as it leans at each picture."""
        q = self.q[i]
        rows = np.asarray(rows, int)
        out, last, P = np.full(len(rows), np.inf), None, None
        lay, seen = q["lay"], []
        box = _out(np.array([[x, y, z] for x in (thing.lo[0], thing.hi[0]) for y in (thing.lo[1], thing.hi[1]) for z in (thing.lo[2], thing.hi[2])]), moved) \
            if thing.solids else np.zeros((0, 3))
        reach = math.hypot(lay.x1 - lay.x0, 2 * lay.wide)
        for k, f in enumerate(rows.tolist()):
            B = q["bed"][f]
            if not len(box):
                break
            c = _out(np.array([[*q["m"].middle, 0.0]]), B)[0]
            if (c[:2] < box.min(0)[:2] - reach).any() or (c[:2] > box.max(0)[:2] + reach).any():
                last = None
                continue
            if last is None or max(np.abs(B[:2, 3] - last[:2, 3])) > .03 or np.abs(B[:2, 0] - last[:2, 0]).max() > 2e-3:
                last = B
                U = self.points(i, f)
                U[:, 2] = min(float(U[:, 2].min()), float(box[:, 2].min())) - 1.0          # looked at from below everything: its underside
                h = thing.met(_home(U, moved), 1.0)                 # (a load that was tilted before is looked at along its own upright: hardly another place)
                ok = np.isfinite(h)
                P = _out(np.c_[_home(U, moved)[ok][:, :2], h[ok]], moved)
                P = np.r_[P, _out(thing.feet, moved)]
            at = _home(P, B)
            on = np.zeros(len(P), bool)
            for a, b in self._slabs(q):
                on |= (at[:, 1] >= a - 1e-3) & (at[:, 1] <= b + 1e-3)
            on &= (at[:, 0] >= lay.x0 - 1e-3) & (at[:, 0] <= lay.x1 + 1e-3)
            if on.any():
                d = (at[on, 2] - q["m"].drawn) * B[2, 2]
                out[k], seen = float(d.min()), (at[on], d)
        return out, seen

    def clear(self, thing: Thing, rows, moved) -> np.ndarray:
        """(k,) the smallest of ``gaps`` over all beds."""
        return np.min([self.gaps(thing, i, rows, moved)[0] for i in range(len(self.q))], axis=0)


def _end(at, d) -> str:
    """Which end of the points ``at`` (n, 3: along, across) is touched when ``d`` is the way each is off; "" = all over."""
    near = at[d < d.min() + .003]
    lo, hi = at.min(0), at.max(0)
    for axis, names in ((0, ("rear end", "front end")), (1, ("right side", "left side"))):
        wide = hi[axis] - lo[axis]
        if wide > .5 and np.ptp(near[:, axis]) < .3 * wide:
            u = (near[:, axis].mean() - lo[axis]) / wide
            if abs(u - .5) > .25:
                return names[int(u > .5)]
    return ""


# --------------------------------------------------------------------------------------------------- through the film

def carry(k, item, objs, beds, one, two, n: int, ground) -> None:
    """The way of what ``item`` (the first one) carries, together with ``two``: it stands, it is lifted, rides along, is set down. ``beds`` = its Bed steps."""
    scene = k.scene
    acts = [b for b in beds if b[5] != "KEEP"]
    if not acts and not objs:
        return
    if not objs:
        k.warnings.append(f"'{acts[0][6]}': '{item.name}' has no load: select the thing and press Add selected in 4 Motion > Heavy transporters")
        return
    things = [Thing(scene, ob) for ob in objs]
    for t in things:
        t.moved = np.tile(np.eye(4), (n, 1, 1))
    B, fps = Beds(one, two), int(k.scene.render.fps)
    label = f"'{item.name}'"
    if not acts or acts[0][5] == "LEAVE":
        _initial(things, B, ground)
    named = set()
    for f0, f1, height, _a, _b, act, name in beds:
        i0, i1 = min(f0, n) - 1, min(f1, n) - 1
        rows = np.arange(i0, min(i1 + fps, n - 1) + 1)
        if act == "TAKE" and any(t.on is None for t in things):
            _take(k, B, things, rows, i1 - i0, height, name)
        elif act == "LEAVE" and any(t.on is not None for t in things):
            _leave(k, B, things, rows, i1 - i0, name, ground, n, one)
        # a bed that moves under what it does not carry must not come into it
        rows = np.arange(i0, i1 + 1)
        for t in things:
            free = rows if t.on is None else rows[:0]
            if act == "LEAVE" and t.on is None and t.left is not None and t.left >= i0:
                free = rows[rows > t.left]
            if len(free) < 2:
                continue
            g = B.clear(t, free, t.moved[free[0]])
            if g.min() < -INSIDE and g[0] > -.02:
                named.add(t)
                k.warnings.append(f"'{name}': the bed comes {-1000 * g.min():.0f} mm into {_names([t.name])}, which it does not carry: " +
                                  ("lower it without a lean" if act == "LEAVE" else "keep it lower, or let the step take the load"))
    group = [q["item"] for q in B.q]
    _BUILT[_key(scene, item)] = B.pickups
    got = _lines(scene, group, objs, B.pickups)
    k.warnings.extend(got["warnings"])
    # A bed collision already names the thing it does not carry.
    left = [t.name for t in things if not t.rode and t not in named]
    if left:
        one_ = len(left) == 1
        note = (f"{_names(left)} {'stands' if one_ else 'stand'} neither on the bed nor on what stands on it: "
                f"{'it stays where it is' if one_ else 'they stay where they are'}")
        k.warnings.append(f"{label}: {note}")
        T.SAID[item.name].append(note)
    for t in things:
        if np.abs(t.moved - np.eye(4)).max() > 1e-9:
            T._set_rows(k, t.ob, t.moved @ np.array(t.ob.matrix_world, float), label)


def _names(names) -> str:
    some = [f"'{q}'" for q in names[:4]] + ([f"{len(names) - 4} more"] if len(names) > 4 else [])
    return some[0] if len(some) == 1 else ", ".join(some[:-1]) + " and " + some[-1]


def _initial(things, B, ground) -> None:
    first = {}
    for i, t in enumerate(things):
        which = tuple(j for j in range(len(B.q)) if abs(B.gaps(t, j, [0], np.eye(4))[0][0]) < .02)
        if which and _drop(t, ground) > NEAR:
            first[i] = (0, which, 0.0)
    _attach(things, B, first)


def _attach(things, B, first: dict) -> None:
    """``first`` = {thing: (picture, beds, m the bed is past the touch)} that the bed itself touches; what stands on them goes along, and what is one
    pile goes as one, from its first touch on."""
    group = {}
    for i in first:                                                 # everything that stands on it, and on that
        mine, todo = {i}, [i]
        while todo:
            q = todo.pop()
            for j, t in enumerate(things):
                # (what was moved otherwise since does not stand there any more)
                if j not in mine and t.on is None and np.abs(t.moved[first[i][0]] - things[q].moved[first[i][0]]).max() < 1e-3 and stands_on(t, things[q]):
                    mine.add(j)
                    todo.append(j)
        group[i] = mine
    while group:
        i, mine = group.popitem()
        by = [i]
        while (more := next((j for j, q in group.items() if q & mine), None)) is not None:
            mine |= group.pop(more)
            by.append(more)
        c, _which, past = min((first[j] for j in by), key=lambda v: (v[0], -v[2]))
        which = tuple(sorted({w for j in by for w in first[j][1]}))
        F = B.frame(which)
        F0 = F[c].copy()
        F0[2, 3] -= past                                            # (it touched between two pictures)
        for j in mine:
            t = things[j]
            t.on = (np.linalg.inv(F0) @ t.moved[c], which)
            t.moved[c:] = F[c:] @ t.on[0]
            t.rode = True
            t.support = _split(B, which, c, _out((t.lo + t.hi) / 2, t.moved[c]))
    if first:
        B.pickups.append({t.ob.session_uid: t.support for t in things if t.on is not None})


def _take(k, B, things, rows, last: int, height: float, name: str) -> None:
    free = [i for i, t in enumerate(things) if t.on is None]
    gaps = {i: [B.gaps(things[i], j, rows, things[i].moved[rows[0]]) for j in range(len(B.q))] for i in free}
    low = {i: np.min([g[0] for g in v], axis=0) for i, v in gaps.items()}
    over = [i for i in free if np.isfinite(low[i][:last + 1]).any()]
    if not over:
        k.warnings.append(f"'{name}': no load over the bed there: drive under it first")
        return
    deep = min(float(low[i][0]) for i in over)
    if deep < -.02:
        k.warnings.append(f"'{name}': the bed is already {-1000 * deep:.0f} mm into the load: lower it before it drives under")
    first, ends = {}, []
    for i in over:
        at = np.nonzero(low[i] <= 1e-6)[0]
        if not len(at):
            continue
        r = int(at[0])
        past = max(-float(low[i][r]), 0.0)
        # (beds that lean meet a level load one after the other: the plane is one, so the load lies on both)
        lean = max(math.acos(min(1.0, q["bed"][rows[r]][2, 2])) for q in B.q)
        which = tuple(j for j, g in enumerate(gaps[i]) if g[0][r] < low[i][r] + NEAR + lean * B.long)
        for j, g in enumerate(gaps[i]):
            if j not in which and np.isfinite(g[0][r]):
                far = f"'{B.q[j]['item'].name}' stays {1000 * float(g[0][r] - low[i][r]):.0f} mm under {_names([things[i].name])}: give both the same bed height"
                k.warnings.append(f"'{name}': {far}")
        first[i] = (int(rows[r]), which, past)
        for j in which[:1]:
            _g, seen = B.gaps(things[i], j, rows[r:r + 1], things[i].moved[rows[0]])
            q = B.q[j]["bed"][rows[r]]
            lean = math.acos(min(1.0, q[2, 2]))
            end = _end(*seen) if lean > LEANS else ""
            if end:
                ends.append((lean, end, i))
    if not first:
        short = min(float(low[i][min(last, len(rows) - 1)]) for i in over)
        k.warnings.append(f"'{name}': the bed stops {1000 * short:.0f} mm under the load: raise it to {height + short:.2f} m or more")
        return
    _attach(things, B, first)
    if ends:
        lean, end, i = max(ends)
        k.warnings.append(f"'{name}': the bed leans {math.degrees(lean):.1f}° as it comes up, so it touches {_names([things[i].name])} at its {end} first and lifts it so: "
                          "bring it up level, let it lean in a step after that")


def _leave(k, B, things, rows, last: int, name: str, ground, n: int, one) -> None:
    on = [i for i, t in enumerate(things) if t.on is not None]
    for pile in piles([things[i] for i in on]):
        mine = [things[on[i]] for i in pile]
        gap, seen = _off_ground(mine, rows, ground)
        at = np.nonzero(gap <= 1e-6)[0]
        if not len(at):
            k.warnings.append(f"'{name}': the load still hangs {1000 * float(gap[min(last, len(rows) - 1)]):.0f} mm over what it should stand on: lower the bed further")
            continue
        r = int(at[0])
        c = int(rows[r])
        lean = math.acos(min(1.0, float(B.q[0]["bed"][c][2, 2])))
        P, d = seen(r)
        end = _end(_home(P, B.q[0]["bed"][c]), d) if lean > LEANS else ""
        if end:
            k.warnings.append(f"'{name}': the load comes down leaning {math.degrees(lean):.1f}°: its {end} stands first and it stays so. Lower it level")
        for t in mine:
            rest = t.moved[c].copy()
            rest[2, 3] -= float(gap[r])
            t.moved[c:] = rest
            t.on, t.left = None, c
            ship = one["ship"]
            if ship is not None and np.abs(ship.down).max() > 1e-6 and T._on_ship(ship, one, c):
                S = T._ship_rows(ship, None, n)
                t.moved[c:] = S[c:] @ np.linalg.inv(S[c]) @ rest


def _off_ground(things, rows, ground) -> tuple:
    """((k,) how far the lowest foot of ``things`` is above what is under it at the pictures ``rows``; fn(row) -> (feet, how far each))."""
    feet = [t.feet for t in things]
    out, last, z = np.full(len(rows), np.inf), None, None

    def at(f):
        return np.concatenate([_out(p, t.moved[f]) for p, t in zip(feet, things)])
    if not sum(map(len, feet)):
        return out, None
    for r, f in enumerate(rows.tolist()):
        P = at(f)
        if last is None or np.abs(P[:, :2] - last).max() > .03:
            last = P[:, :2].copy()
            z = ground.under(P[:, :2], P[:, 2] + .02)[0]
        out[r] = float((P[:, 2] - z).min())
    return out, lambda r: (at(int(rows[r])), at(int(rows[r]))[:, 2] - ground.under(at(int(rows[r]))[:, :2], at(int(rows[r]))[:, 2] + .02)[0])


def _drop(t: Thing, ground) -> float:
    return float(_off_ground([_Still(t)], np.zeros(1, int), ground)[0][0])


class _Still:
    def __init__(self, t):
        self.feet, self.moved = t.feet, np.eye(4)[None]


# --------------------------------------------------------------------------------------------------- what it weighs

# Drawing the panel and planning a drive both ask for today's weight. Reuse
# the expensive closed-mesh check only while the actual geometry is unchanged.
_VOLUMES: dict = {}


def shapes_weigh(scene, objs) -> float:
    """Tonnes of the things by their shapes and the material of their group: an estimate (steel where nothing is said, an open surface as a 10 mm plate)."""
    from ..core import lifting_load as LD
    from . import ground_drag as GD, lifting
    kg, known = 0.0, {}
    for ob, M, _lo, _hi, _ev in GD._shapes(scene, GD.members(scene, objs).values()):
        me = ob.data
        got = known.get(me.session_uid)
        if got is None:
            P, F = np.empty(3 * len(me.vertices), "f4"), np.empty(3 * len(me.loop_triangles), "i4")
            me.vertices.foreach_get("co", P)
            me.loop_triangles.foreach_get("vertices", F)
            key = hash(P.tobytes()), hash(F.tobytes())
            was = _VOLUMES.get(me.session_uid)
            if was is None or was[0] != key:
                P, F = P.reshape(-1, 3).astype(float), F.reshape(-1, 3)
                s = LD.solid(P, F)
                volume = s.volume if s.closed and s.volume > 0 else \
                    .5 * PLATE * float(np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1).sum())
                if len(_VOLUMES) > 10000:
                    _VOLUMES.clear()
                was = _VOLUMES[me.session_uid] = key, volume
            got = known[me.session_uid] = was[1]
        kg += got * abs(float(np.linalg.det(np.array(M, float)[:3, :3]))) * LD.density_of(lifting._group_material(scene, ob)[1])
    return kg / 1000.0


def weigh(scene, item) -> None:
    """Keep a snapshot on selection. A panel draw cannot write to the project."""
    try:
        t = shapes_weigh(scene, T.loads(scene, item))
    except (RuntimeError, ReferenceError):
        return
    if abs(float(item.load_about) - t) > 1e-3 * max(t, .1):
        item.load_about = t


# Only the fractions survive Build. No Blender references or saved project data.
_BUILT: dict = {}


def _key(scene, item):
    return scene.session_uid, item.top.session_uid


def forget(scene):
    for key in list(_BUILT):
        if key[0] == scene.session_uid:
            del _BUILT[key]


def _split(B, which, frame, middle):
    """Fraction on each support at pickup, by the load's middle along the line of bed centres."""
    def centre(i):
        q = B.q[i]
        return (q["bed"][frame] @ (*q["m"].middle, q["m"].drawn, 1.0))[:2]

    # On a longer train use the two supports bracketing the middle.
    if len(which) == 1:
        return {B.q[which[0]]["item"].top.session_uid: 1.0}
    order = sorted(which, key=lambda i: np.linalg.norm(centre(i) - centre(which[0])))
    for i, j in zip(order, order[1:]):
        a = centre(i)
        d = centre(j) - a
        u = float((middle[:2] - a) @ d) / max(float(d @ d), 1e-12)
        if u <= 1:
            return {B.q[i]["item"].top.session_uid: 1 - max(u, 0), B.q[j]["item"].top.session_uid: max(u, 0)}
    return {B.q[order[-1]]["item"].top.session_uid: 1.0}


def _lines(scene, group, objs, pickups):
    """Worst line over the film. A typed total is divided in proportion to the loads' estimated weights."""
    typed = max(float(it.load_t) for it in group)
    riding = {uid for carried in pickups for uid in carried}
    weights = {}
    if not typed or len(riding) > 1:
        weights = {ob.session_uid: shapes_weigh(scene, [ob]) for ob in objs if ob.session_uid in riding}
    peak = {}
    load = 0.0
    for carried in pickups:
        total = sum(weights.get(uid, 0) for uid in carried)
        load = max(load, typed or total)
        tonnes = {}
        for uid, supports in carried.items():
            t = weights.get(uid, 0)
            if typed:
                t = typed * t / total if total else typed / len(carried)
            for bed, share in supports.items():
                tonnes[bed] = tonnes.get(bed, 0) + share * t
        for bed, t in tonnes.items():
            peak[bed] = max(peak.get(bed, 0), t)

    # The heaviest line and the one closest to its limit can be on different beds.
    rows, share, warnings = [], 0.0, []
    for it in group:
        lay = T.machine(it.top)[0]
        payload = peak.get(it.top.session_uid, 0)
        share = max(share, payload / max(lay.count * lay.t.tonnes - lay.empty, 1.0))
        line = (lay.empty + payload) / lay.count
        row = dict(name=it.name, line=line, may=lay.t.tonnes, typed=typed > 0)
        rows.append(row)
        if line > lay.t.tonnes:
            warnings.append(_reading(row))
    return dict(max(rows, key=lambda r: r["line"]), load=load, share=share, warnings=warnings)


def _reading(row):
    over = row["line"] > row["may"]
    return (f"{'Too much on ' if over else ''}'{row['name']}': {row['line']:.1f} t per line including its own weight"
            f"{'' if row['typed'] else ' (estimate)'}. A line may carry {row['may']:.1f} t.")


def line_text(got):
    return " ".join(dict.fromkeys([_reading(got), *got["warnings"]]))


def _preview(scene, group, objs):
    """Use the same contact and pile test as Build for things already on the beds."""
    from . import animation
    beds = []
    for it in group:
        lay, m = T.machine(it.top)
        body = T.part_of(it.top, "body")
        if body is not None:
            beds.append(dict(item=it, lay=lay, m=m, bed=np.array(body.matrix_world)[None]))
    if not beds:
        return []
    B = Beds(beds[0], beds[1:])
    things = [Thing(scene, ob) for ob in objs]
    for t in things:
        t.moved = np.eye(4)[None]
    _initial(things, B, T._ground(scene))
    a = animation.active(scene)
    if not B.pickups and a and any(b.enabled and b.kind == "BED" and b.bed_of == group[0].name and b.bed_load == "TAKE" for b in a.blocks):
        # Before the drive under a load, the pickup pose is not yet known.
        which = tuple(range(len(beds)))
        return [{t.ob.session_uid: _split(B, which, 0, (t.lo + t.hi) / 2) for t in things if t.solids}]
    return B.pickups


def on_lines(scene, item) -> dict:
    """Panel and drive planning. Use Build's actual pickups throughout playback, even after set-down."""
    lead = T.get(scene, item.with_)
    if T.top_of(scene, lead) is None:
        lead = item
    others = [o for o in T.items(scene) if o != lead and o.with_ == lead.name and T.top_of(scene, o) is not None]
    group = [lead, *others]
    objs = T.loads(scene, lead, others)
    pickups = _BUILT.get(_key(scene, lead)) if scene.fresing.anim_baked else None
    if pickups is None:
        pickups = _preview(scene, group, objs) if objs else []
    return _lines(scene, group, objs, pickups)
