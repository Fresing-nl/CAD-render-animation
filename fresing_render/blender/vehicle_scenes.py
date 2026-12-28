"""Ready sequences of vehicles (task 0884j): a whole scene – back in and uncouple, tip and drive on, a machine up the ramps – as ordinary steps.

``build(scene, ident, ob, other=, dock=)`` puts the steps of ``core.vehicle_moves.SEQUENCES`` at the end of the film: Lead motion steps of the vehicle's ready
moves (``vehicle_moves.py``) and Drive steps along paths that can be changed. Three things a path can say more than how it goes, in its ``extra["moves"]``:

``onto``     the trailer this machine drives up on: its ground is the bed with the ramps down (or the neck away), not the bare road (``drive.GROUNDS``)
``carries``  what stands on the trailer behind this truck and goes along: [[the thing, the trailer], …]
``neck``     the trailer whose neck this truck has on its fifth wheel: it goes along with the truck, the trailer stands where it is"""

from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np
from mathutils import Matrix

from ..core import vehicle_moves as M
from . import build as _build, drive, joints, lead_motions as LM, vehicle_combos as VC, vehicle_drive as VD, vehicle_moves as VM, vehicle_rig as VR

KEY = "moves"
CREEP = 0.7                              # m/s: with the body up
LEGS = VC.C.LEGS_S + 0.4                 # s a truck stands while a trailer's legs go up or down
_BUSY = [False]


# ------------------------------------------------------------------------------------------------------- what a path says more

def said(item) -> dict:
    d = drive.read(item).extra.get(KEY)
    return d if isinstance(d, dict) else {}


def say(scene, item, **more) -> None:
    old = drive.read(item)
    drive.write(scene, item, replace(old, extra={**old.extra, KEY: {**(old.extra.get(KEY) or {}), **more}}))


def _object(scene, name):
    return scene.objects.get(name) if isinstance(name, str) else None


def _ground(scene, item):
    """For ``drive.GROUNDS``: a machine that drives up on a trailer has the bed under it, with the ramps down."""
    top = _object(scene, said(item).get("onto")) if not _BUSY[0] and item.thing is not None else None
    if top is None:
        return None
    from . import ground_drag as GD
    _BUSY[0] = True
    try:
        names = drive.moving(scene) | set(GD.members(scene, [item.thing]))
        rig = VM.rig_of(scene, top)
        with _opened(scene, rig):
            return _Bed(scene, names - {o.name for o in [top, *top.children_recursive]}, rig)
    finally:
        _BUSY[0] = False


class _opened:
    """The ramps down (or the neck away) for a moment."""

    def __init__(self, scene, rig):
        self.scene, self.rig = scene, rig

    def __enter__(self):
        js = VM.joints_of(self.scene, self.rig) if self.rig is not None else {}
        self.was = {}
        for k, j in js.items():
            kind = M.known(k)
            if kind is not None and kind.id in ("ramps", "neck"):
                self.was[j.name] = joints.get_value(j)
                joints.set_value(j, j.slide_max if j.kind == "SLIDE" else j.rot_max)
        bpy.context.view_layer.update()

    def __exit__(self, *_exc):
        for n, v in self.was.items():
            joints.set_value(joints.find(self.scene, n), v)
        bpy.context.view_layer.update()


def _bed_ground():
    from . import ground_drag as GD

    class Bed(GD.Ground):
        """The scene's ground with a trailer on it; between two ramps, or beside a narrow neck, a machine's track is what counts: the highest of its
        three lines."""

        def __init__(self, scene, skip, rig):
            super().__init__(scene, skip)
            self.F = np.array(rig.top.matrix_world @ VR.frame(rig), float)
            self.back = np.linalg.inv(self.F)
            f, r, wide = VC._ends(scene, rig)
            self.half = wide / 2
            self.ends = r - 6.0, f

        def under(self, xy, start):
            q = np.asarray(xy, float).reshape(-1, 2)
            s = np.broadcast_to(np.asarray(start, float), (len(q),)).copy()
            L = q @ self.back[:2, :2].T + self.back[:2, 3]
            on = np.nonzero((L[:, 0] > self.ends[0]) & (L[:, 0] < self.ends[1]) & (np.abs(L[:, 1]) < self.half + 0.5))[0]
            s[on] = np.maximum(s[on], self.F[2, 3] + 1.6)                   # the bed is open above: looked at from over it, however steep the ramps
            z, who = super().under(q, s)
            if len(on):
                for dx, y in ((0.0, -0.8), (0.0, 0.8), (-0.12, -0.8), (0.12, 0.8)):         # (a hinge's gap is no hole either)
                    P = np.c_[L[on, 0] + dx, np.full(len(on), y)] @ self.F[:2, :2].T + self.F[:2, 3]
                    z2, w2 = super().under(P, s[on])
                    up = z2 > z[on]
                    z[on[up]], who[on[up]] = z2[up], w2[up]
            return z, who
    return Bed


def _Bed(scene, skip, rig):                                              # noqa: N802 - made late: ground_drag needs the whole package
    return _bed_ground()(scene, skip, rig)


# ------------------------------------------------------------------------------------------------------------------- Build

def _hook(k, b, item, ob, track, f0: int) -> None:
    """After what hangs behind the truck was noted for this path: a truck that goes with the neck alone leaves its trailer; what stands on one is noted too."""
    from . import animation
    d, label, scene = said(item), animation.block_label(b), k.scene
    if isinstance(d.get("neck"), str):
        jobs, top = k.__dict__.get("combos_jobs", []), _object(scene, d["neck"])
        jobs[:] = [q for q in jobs if not (q[1] == item and q[-1] == f0)]
        if top is None:
            k.warnings.append(f"'{label}': '{d['neck']}', whose neck it takes away, is gone")
        else:
            _neck(k, item, ob, top, track, f0, label)
    if d.get("carries"):
        k.__dict__.setdefault("moves_loads", []).append((f0, label, d["carries"]))


def _loads(k) -> None:
    """For ``drive.BAKED``, after the trailers have their keys: what stands on one goes along, from that path on until it drives itself again."""
    for f0, label, rows in sorted(k.__dict__.pop("moves_loads", []), key=lambda q: q[0]):
        for q in rows if isinstance(rows, (list, tuple)) else ():
            thing, trailer = (*q, None, None)[:2] if isinstance(q, (list, tuple)) else (None, None)
            load, top = _object(k.scene, thing), _object(k.scene, trailer)
            if load is None or top is None:
                k.warnings.append(f"'{label}': '{thing if load is None else trailer}', which goes along, is gone")
                continue
            _carry(k, load, top, f0, label)


def _neck(k, item, ob, top, track, f0: int, label: str) -> None:
    rig = VM.rig_of(k.scene, top)
    js = VM.joints_of(k.scene, rig) if rig is not None else {}
    j = next((q for n, q in js.items() if (M.known(n) or M.Known("", "", "")).id == "neck"), None)
    if j is None:
        k.warnings.append(f"'{label}': '{drive.shown_name(top)}' has no neck that comes off: press Make them again")
        return
    way = np.array(joints.axis_world(j)[1], float)
    v = float(k.jstate.get(j.name, joints.get_value(j)))
    gone = (np.asarray(track.x) - track.x[0]) * way[0] + (np.asarray(track.y) - track.y[0]) * way[1]
    drive.joint_keys(k, j, label, f0, np.maximum(v + gone, 0.0))


def _carry(k, load, top, f0: int, label: str) -> None:
    """``load`` stands on the trailer and goes where that goes."""
    rig = VM.rig_of(k.scene, top)
    if rig is None or top.name not in k.okeys:
        return
    keys = k.okeys.setdefault(load.name, [])
    later = [q for q in keys if q[0] > f0]                                 # (it drives again: from there on it goes by itself)
    last = min(int(k.okeys[top.name][-1][0]), int(later[0][0]) - 1 if later else 1 << 30)
    if last <= f0:
        return
    frames = np.arange(f0, last + 1)
    G = VD._places(k, top, rig, frames)
    P, rest = drive._parent_world(load), np.array(_build.rest_basis(load), float)
    before = [q for q in keys if q[0] <= f0]
    now = np.array(before[-1][1], float) if before else np.array(k.place_now(load), float)
    rows = [Matrix(q) for q in (np.linalg.inv(P @ rest) @ G @ (np.linalg.inv(G[0]) @ P @ rest @ now)).tolist()]
    before = [q for q in before if q[0] < f0] or [(1, Matrix(now.tolist()), "CONSTANT", "AUTO")]
    mine = [(int(f), q, "LINEAR", "AUTO") for f, q in zip(frames, rows) if f > before[-1][0]]
    mine[-1] = (last, rows[-1], "CONSTANT", "AUTO")
    keys[:] = before + mine + later
    k.driven.setdefault(load.name, []).append((f0, last, label, np.array(rows[-1])[:3, 3], G[-1, :2, 0]))


def register() -> None:
    VM.register()
    for kind in VD.KINDS:
        fns = drive.BAKE_HOOKS.setdefault(kind, [])
        if _hook not in fns:
            fns.append(_hook)                                              # (after ``vehicle_combos.bake_train``)
    for fn, where in ((_loads, drive.BAKED), (_ground, drive.GROUNDS)):    # (after ``vehicle_combos.bake_trains``)
        if fn not in where:
            where.append(fn)


def unregister() -> None:
    VM.unregister()
    for fn, where in ((_loads, drive.BAKED), (_ground, drive.GROUNDS), *((_hook, drive.BAKE_HOOKS.get(kind, [])) for kind in VD.KINDS)):
        if fn in where:
            where.remove(fn)


# -------------------------------------------------------------------------------------------------------------- the scenes

def offered(scene, ob) -> list:
    """The scenes the vehicle ``ob`` is for, without giving it its moves."""
    from . import vehicles
    top = VM.top_of(scene, ob)
    if top is None:
        return []
    v = VM.look(top)
    kind = vehicles.spec(top)["kind"]
    trailer = kind.startswith(("semi_", "trailer_"))
    ids = [m.id for m in M.moves(v)]
    if not trailer:                                                       # a truck: what hangs behind it counts too
        for c in VC.chain(scene, top):
            ids += [m.id for m in M.moves(VM.look(c.trailer))]
    pulls = VC.lead_of(scene, top) != top or bool(VC.chain(scene, top))
    return [q for q in M.offered(ids, trailer or pulls, not trailer and not pulls) if q.id not in ("deliver", "neck_off") or pulls]


class _Film:
    """The scene as it is put together: the vehicle that does the work, the truck in front, the steps."""

    def __init__(self, scene, ob):
        self.scene = scene
        drive.still(scene)
        top = VM.top_of(scene, ob)
        if top is None:
            raise RuntimeError("Select one of the app's trucks, trailers or vans first")
        self.lead = VC.lead_of(scene, top)
        tops = [self.lead, *[c.trailer for c in VC.chain(scene, self.lead)]]
        self.tops = [top] + [t for t in reversed(tops) if t != top]
        self.said: list = []

    def rig(self, *idents):
        """The vehicle of this combination that has one of these moves, with them made. -> its rig."""
        for top in self.tops:
            if any(m.id in idents for m in M.moves(VM.look(top))):
                rig = VM.rig_of(self.scene, top)
                if rig is None or not VM.moves_of(self.scene, rig) or VM.stale(self.scene, rig):
                    rig = VM.make(self.scene, top)
                return rig
        return None

    def to(self, rig, ident: str, pct: float, start: str = "AFTER", seconds: float | None = None):
        """A step: this move to so many % (nothing when the vehicle has it not)."""
        from . import animation
        lm = VM.move(self.scene, rig, ident)
        if lm is None:
            return None
        a, b = VM.step(self.scene, lm, pct, seconds=seconds)
        if start == "WITH":
            b.start_rule = "WITH"
            animation.resolve_times(a)
        return b

    def path(self, ob, points, speed: float, z: float | None = None):
        item = drive.add(self.scene, ob, points, z)
        item.speed = speed
        _a, b = drive.add_step(self.scene, item)
        return item, b

    def on(self, long: float, speed: float, bend: float = 0.0, wait: float = 0.0):
        """The truck goes on from where it then stands: straight, or out in a slight bend. It starts the way it points: what hangs behind it does not jump.
        ``wait`` = seconds it stands first (a trailer's legs move)."""
        p, e, s = self._stands()
        pts = [p, p + e * long] if not bend else [p, p + e * long * .45, p + e * long + s * bend]
        return self._goes(pts, speed, e, False, wait)

    def leave(self, long: float, speed: float, bend: float = 0.0):
        """The trailer is let down on its legs where it stands, then the truck drives away from under it: the trailer itself does not move."""
        from . import combo_hoses
        cs = VC.chain(self.scene, self.lead, VC.end_on(self.scene))
        item = self.on(long, speed, bend, wait=LEGS)
        if cs:
            if combo_hoses.of(self.scene, cs[-1]) is None:
                combo_hoses.make(self.scene, cs[-1])
            VC.set_extra(self.scene, item, {**VC.extra(item), "events": [[0.0, VC.C.PUT, cs[-1].name]]})
        return item

    def back(self, long: float, speed: float):
        """The truck goes back the way it came, straight."""
        p, e, _s = self._stands()
        return self._goes([p, p - e * long], speed, -e, True)

    def _stands(self) -> tuple:
        x, y, h = VC.stands_at(self.scene, self.lead)[:3]
        return np.array([x, y]), np.array([math.cos(h), math.sin(h)]), np.array([-math.sin(h), math.cos(h)])

    def _goes(self, pts, speed, way, reverse: bool, wait: float = 0.0):
        from ..core import drive as D
        from . import animation
        item, b = self.path(self.lead, [tuple(q) for q in pts], speed)
        d = drive.read(item)
        q = D.drawn(d.kind, [tuple(q) for q in pts], d.preset, start_dir=tuple(way), end_dir=tuple(way) if reverse else None).pieces[0]
        drive.write(self.scene, item, replace(d, pieces=[replace(q, reverse=reverse, wait=wait)]))
        drive.retime(self.scene, animation.active(self.scene), b)
        return item


def build(scene, ident: str, ob, other=None, dock=None) -> tuple:
    """Put a ready sequence behind the film. ``other`` = the trailer or the machine pointed at, ``dock`` = (x, y, the way out) of a wall.
    -> (the animation, what is to know about it in words). RuntimeError in words when it cannot be."""
    from . import animation
    q = next((s for s in M.SEQUENCES if s.id == ident), None)
    if q is None:
        raise RuntimeError(f"There is no ready sequence '{ident}'")
    if q.asks in ("trailer", "machine") and other is None:
        raise RuntimeError(f"Click the {q.asks} first")
    if q.asks == "wall" and dock is None:
        raise RuntimeError("Click the wall it backs to first")
    f = _Film(scene, ob)
    a = animation.active(scene)
    n, drives, was = (len(a.blocks) if a is not None else 0), len(drive.items(scene)), a.name if a is not None else ""
    try:
        _MAKE[ident](f, other, dock)
    except Exception:                                                      # half a scene is no scene: what it put in goes again
        a = animation.active(scene)
        while a is not None and len(a.blocks) > (n if a.name == was else 0):
            a.blocks.remove(len(a.blocks) - 1)
        for it in list(drive.items(scene))[drives:][::-1]:
            drive.remove(scene, it)
        raise
    a = animation.active(scene)
    animation.resolve_times(a)
    return a, f.said


def _couple(f, trailer, _dock) -> None:
    top = VM.top_of(f.scene, trailer)
    if top is None:
        raise RuntimeError("Click one of the app's trailers")
    VC.fetch(f.scene, f.lead, top)
    f.on(34.0, 5.0, 6.0, wait=LEGS)


def _deliver(f, _other, dock) -> None:
    rig = f.rig("tail_lift", "rear_doors", "legs")
    lift = VM.move(f.scene, rig, "tail_lift") is not None
    x, y, out = dock
    if lift:                                                               # a tail lift needs room to fold out: it stays this far off the wall
        x, y = x + 3.2 * math.cos(out), y + 3.2 * math.sin(out)
    elif VM.move(f.scene, rig, "rear_doors") is not None:
        f.to(rig, "rear_doors", 100.0)                                     # at a dock the doors go open first: there is no room for them later
    _item, words = VC.back_in(f.scene, f.lead, dock=(x, y, out))
    if words:
        f.said.append(words)
    if lift:
        f.to(rig, "tail_lift", 52.0)
        f.to(rig, "rear_doors", 100.0)
        f.to(rig, "tail_lift", 100.0)
        f.to(rig, "tail_lift", 52.0)                                       # … and all of it put away before anything moves
        f.to(rig, "rear_doors", 0.0)
        f.to(rig, "tail_lift", 0.0)
    f.leave(30.0, 4.5, 5.0)


def _tip(f, _other, _dock) -> None:
    rig = f.rig("tip")
    ids = [i for i, _m in VM.moves_of(f.scene, rig)]
    if "rear_doors" in ids:
        f.to(rig, "rear_doors", 100.0)
    gate = f.to(rig, "tailgate", 100.0)                                    # (the longer step is the later one: what comes after it waits for it)
    f.to(rig, "tip", 100.0, "WITH" if gate is not None else "AFTER")
    f.on(5.0, CREEP)
    gate = f.to(rig, "tailgate", 0.0, seconds=8.0)
    f.to(rig, "tip", 0.0, "WITH" if gate is not None else "AFTER")
    if "rear_doors" in ids:
        f.to(rig, "rear_doors", 0.0)
    f.on(35.0, 5.0, 5.0)


def _bed(f, rig) -> tuple:
    """(where the bed begins at the rear, how long it is, its height) in the trailer's frame, with the ramps down or the neck away."""
    scene = f.scene
    with _opened(scene, rig):
        g = _Bed(scene, set(), rig)
        F = g.F
        xs = np.arange(g.ends[0], g.ends[1], 0.05)
        P = np.c_[xs, np.zeros(len(xs))] @ F[:2, :2].T + F[:2, 3]
        z = g.under(P, float(F[2, 3]) + 2.0)[0] - F[2, 3]
    best, i = (0, 0), 0
    while i < len(z):                                                      # the longest level stretch that is no road
        j = i
        while j + 1 < len(z) and abs(z[j + 1] - z[i]) < 0.04:
            j += 1
        if z[i] > 0.15 and j - i > best[1] - best[0]:
            best = i, j
        i = j + 1
    return float(xs[best[0]]), float(xs[best[1]] - xs[best[0]]), float(z[best[0]])


def _drives_up(f, rig, machine, front: bool):
    """The machine drives from where it stands up on the bed, over the ramps or, ``front``, where the neck was. -> its path."""
    scene, top = f.scene, rig.top
    if machine is None or VM.rig_of(scene, machine) == rig:
        raise RuntimeError("Click the machine that is to go on the trailer")
    x0, long, high = _bed(f, rig)
    F = np.array(top.matrix_world @ VR.frame(rig), float)
    at = lambda x: tuple((F @ [x, 0.0, 0.0, 1.0])[:2])                   # noqa: E731
    p = np.array(machine.matrix_world.translation, float)[:2]
    item = drive.add(scene, machine, [tuple(p), at(x0 - 1.0 if not front else x0 + long + 1.0)])
    try:
        m = drive.measured(item)
        half, wide = float(m["size"][0]) / 2, float(m["size"][1])
        if 2 * half > long + 0.6:
            raise RuntimeError(f"'{drive.shown_name(machine)}' is {2 * half:.1f} m long, the bed only {long:.1f} m")
        if wide > VC._ends(scene, rig)[2] + 0.6:
            f.said.append(f"'{drive.shown_name(machine)}' is {wide:.1f} m wide: it stands over the sides of the bed")
        end = x0 + min(max(half + 0.5, 0.5 * long), max(long - half - 0.1, half))
        if front:
            end = x0 + long - min(max(half + 0.5, 0.5 * long), max(long - half - 0.1, half))
        edge = x0 + long + half + 2.0 if front else x0 - half - 4.5
        far = edge + math.copysign(3.0, edge - end)                       # two points in line with the bed before it: straight when it comes to the ramps
        back = np.linalg.inv(F) @ [*p, 0.0, 1.0]                          # (a point it stands beside would only make it turn on the spot)
        pts = [tuple(p)] + [at(x) for x in (far, edge) if abs(back[0] - x) > max(1.0, 2.5 * abs(back[1])) and (back[0] - x) * (edge - end) > 0] + [at((edge + end) / 2), at(end)]
        from ..core import drive as D
        old = drive.read(item)
        drive.write(scene, item, replace(old, pieces=[D.drawn(old.kind, pts, old.preset).pieces[0]]))
        item.speed = min(float(item.speed), 1.2)
        say(scene, item, onto=top.name)
    except Exception:
        drive.remove(scene, item)
        raise
    drive.add_step(scene, item)
    return item


def _stood(f) -> None:
    """The machine's ground is the trailer where it stands now: it must not have driven off before."""
    from . import animation
    a = animation.active(f.scene)
    if a is not None and any(b.enabled and b.kind == "DRIVE" and drive.get(f.scene, b.drive) is not None and drive.get(f.scene, b.drive).thing == f.lead for b in a.blocks):
        raise RuntimeError("The trailer drives in this film already: load it in an animation of its own, or before it drives")


def _load_low(f, machine, _dock) -> None:
    _stood(f)
    rig = f.rig("ramps")
    uid = rig.uid
    f.to(rig, "ramps", 100.0)
    _drives_up(f, rig, machine, False)
    f.to(VR.by_uid(f.scene, uid), "ramps", 0.0)
    _away(f, VR.by_uid(f.scene, uid), machine)


def _away(f, rig, machine) -> None:
    if f.lead == rig.top:                                                  # nothing pulls it: the machine is loaded, that is all
        f.said.append("Couple a truck and it drives off with the machine")
        return
    item = f.on(35.0, 4.0, 5.0)
    say(f.scene, item, carries=[[machine.name, rig.top.name]])


def _neck_off(f, machine, _dock) -> None:
    _stood(f)
    rig = f.rig("neck")
    uid = rig.uid
    if f.lead == rig.top:
        raise RuntimeError("Couple a truck first: it takes the neck away")
    item = drive.add(f.scene, machine, [tuple(machine.matrix_world.translation)[:2], (machine.matrix_world.translation.x + 1.0, machine.matrix_world.translation.y)])
    long = float(drive.measured(item)["size"][0])
    drive.remove(f.scene, item)
    far = min(max(2.6 * long + 3.0, 10.0), M.NECK_FAR - 1.0)
    out = f.on(far, 2.0)
    say(f.scene, out, neck=rig.top.name)
    _drives_up(f, VR.by_uid(f.scene, uid), machine, True)
    say(f.scene, f.back(far, 1.2), neck=VR.by_uid(f.scene, uid).top.name)
    _away(f, VR.by_uid(f.scene, uid), machine)


def _open(f, _other, _dock) -> None:
    done = []
    for top in f.tops:
        if f.lead != f.tops[0] and top == f.lead:                          # (a trailer was picked: not its truck's cab doors)
            continue
        have = [m.id for m in M.moves(VM.look(top)) if m.id in M.OPENS]
        if not have:
            continue
        rig = f.rig(*have) if top == f.tops[0] else VM.make(f.scene, top)
        order = sorted(have, key=M.OPENS.index)
        if "tail_lift" in order and "rear_doors" in order:                 # it is folded up in front of them
            order.remove("tail_lift")
            order.insert(order.index("rear_doors"), "tail_lift")
        for i in order:
            f.to(rig, i, 100.0)
            done.append((rig.uid, i))
        break
    if not done:
        raise RuntimeError("Nothing on it opens")
    for uid, i in reversed(done):
        f.to(VR.by_uid(f.scene, uid), i, 0.0)


_MAKE = {"couple": _couple, "deliver": _deliver, "tip": _tip, "load_low": _load_low, "neck_off": _neck_off, "open": _open}
