"""Ready manoeuvres of a vessel (task 0843c), 4 Motion > Drive along a path > Ready manoeuvre…: come alongside, push on, turn on the
spot, tow, hold her place. Each adds ordinary pieces to her drive (``core/manoeuvres.py``), which are changed as any path is.

This module finds out what the core needs from the scene: which drive goes on, where the thing that was clicked begins at the
water, and – with rays along her way – how near she can come until her own skin touches it. The tow line and what the barge does
are ``vessel_tow.py``'s. Hand-over note: ``tasks/0843/MANOEUVRES-API.md``.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

from ..core import drive as D
from ..core import drive_vessel as V
from ..core import manoeuvres as M
from . import drive as DR
from . import drive_sea as SEA
from . import vessel_sail as VS

APART = 0.02                       # m: she lies this far from what she touches, so the two never share a face
STEP = 0.25                        # m between two rays
MOST = (161, 81)                   # rays along her, up her
FAR = 3000.0


# ------------------------------------------------------------------------------------------------- rays

def cast(ground, O, d) -> tuple:
    """Parallel rays from ``O`` (n, 3) along ``d`` against what a ``ground_drag.Ground`` holds -> (m to the first hit, NaN = none; the
    normals there; the number of the object, -1)."""
    O = np.asarray(O, float).reshape(-1, 3)
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    n = len(O)
    best, N, who = np.full(n, np.inf), np.full((n, 3), np.nan), np.full(n, -1)
    if len(ground.lo) and n:
        inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
        lo, hi = O.min(axis=0), O.max(axis=0)
        ends = np.stack([lo, hi, lo + d * FAR, hi + d * FAR])
        near = np.nonzero(((ground.lo <= ends.max(axis=0)) & (ground.hi >= ends.min(axis=0))).all(axis=1))[0]
        v = Vector(d)
        for i in near.tolist():
            a, b = (ground.lo[i] - 1e-4 - O) * inv, (ground.hi[i] + 1e-4 - O) * inv
            t0, t1 = np.minimum(a, b).max(axis=1), np.maximum(a, b).min(axis=1)
            on = np.nonzero((t1 >= np.maximum(t0, 0.0)) & (t0 < best))[0]
            if not len(on):
                continue
            s = ground.solid(i)
            turn = s.mi.to_3x3()
            local, back = (turn @ v).normalized(), turn.transposed()
            for k in on.tolist():
                hit, loc, nor, _f = s.cast(s.mi @ Vector(O[k]), local)
                if hit:
                    t = float((s.mw @ loc - Vector(O[k])).dot(v))
                    if 0.0 <= t < best[k]:
                        best[k], who[k] = t, i
                        N[k] = (back @ nor).normalized()
    N[(N @ d) > 0.0] *= -1.0                                                # (a part drawn inside out)
    return np.where(np.isfinite(best), best, np.nan), N, who


class Reach:
    """One look at the scene for one manoeuvre: her own parts and everything else, as they stand now."""

    def __init__(self, scene, ob):
        from . import ground_drag as GD
        self.scene, self.ob = scene, ob
        self.sh = SEA.vessel_of(scene, ob)
        self.hull = VS.hull(scene, self.sh)
        mine = SEA.goes_along(scene, ob)
        self.hers = GD.Ground(scene, only=list(mine))
        if not len(self.hers.lo):
            raise ValueError(f"'{self.sh.name}' shows no part: show her first")
        self.others = GD.Ground(scene, skip=set(mine))
        self.water = float(self.hull.mid.z)
        self.low, self.top = float(self.hers.lo[:, 2].min()), float(self.hers.hi[:, 2].max())

    def _grid(self, half: float) -> tuple:
        w = np.linspace(-half, half, min(max(int(2.0 * half / STEP), 2) + 1, MOST[0]))
        z = np.linspace(self.low + 0.05, self.top - 0.05, min(max(int((self.top - self.low) / STEP), 2) + 1, MOST[1]))
        return (q.ravel() for q in np.meshgrid(w, z))

    def middle_off(self, p, out: float, heading: float, half: float) -> float:
        """How far (m) her middle is from the place ``p`` on a face that looks to ``out`` when she touches it, looking to ``heading``:
        her own skin against what stands there, line by line over ``half`` m to both sides."""
        u = np.array([-math.cos(out), -math.sin(out)])
        w, z = self._grid(half)
        v = np.array([-u[1], u[0]])
        a = out + math.pi - heading + self.hull.psi                          # the same way, seen on her as she lies now
        u0 = np.array([math.cos(a), math.sin(a)])
        v0 = np.array([-u0[1], u0[0]])
        R = self.hull.length + self.hull.beam
        mid = np.array(self.hull.mid[:2])
        d, _n, _w = cast(self.hers, np.c_[mid + w[:, None] * v0 + R * u0, z], (*-u0, 0.0))
        skin = R - d                                                        # m from her middle to her skin
        F = 1.5 * self.hull.beam + 5.0
        d, _n, _w = cast(self.others, np.c_[np.asarray(p, float)[:2] + w[:, None] * v - F * u, z], (*u, 0.0))
        free = M.reach(skin, d)
        if free is None or free < -0.5 * self.hull.length:
            raise ValueError("Nothing stands there as high as she reaches: click where she can touch it")
        return F - free + APART

    def face(self, p, towards: float, half: float) -> tuple:
        """The upright face at the place ``p``, looked at along ``towards`` (rad): (the way it looks, a place on it). A round pile's place is
        the one nearest to her on its middle line."""
        p = np.asarray(p, float)[:2]
        top = min(self.top, self.water + max(4.0, 0.6 * self.hull.beam))
        z = np.linspace(self.water + 0.2, top, 9)
        out = towards + math.pi
        for _ in range(3):
            u = np.array([-math.cos(out), -math.sin(out)])
            v = np.array([-u[1], u[0]])
            w = np.linspace(-half, half, 41)
            W, Z = (q.ravel() for q in np.meshgrid(w, z))
            F = 1.5 * half + 5.0
            d, N, _who = cast(self.others, np.c_[p + W[:, None] * v - F * u, Z], (*u, 0.0))
            on = np.isfinite(d) & (d < F + max(2.0 * half, 5.0))
            if not on.any():
                raise ValueError("Nothing upright stands there at the water: click it lower down, just above the water")
            got = M.face_of(None, N[on])
            if got is None:
                raise ValueError("Nothing upright stands there at the water: click it lower down, just above the water")
            side = W[on]
            narrow = side.min() > w[0] + 1e-6 and side.max() < w[-1] - 1e-6
            mid = 0.5 * (side.min() + side.max()) if narrow else 0.0
            near = np.abs(W - mid) <= max(0.1 * half, w[1] - w[0])
            t = np.nanmin(np.where(on & near, d, np.nan)) if (on & near).any() else np.nanmin(np.where(on, d, np.nan))
            p = p + mid * v + (t - F) * u
            if narrow and side.max() - side.min() < 0.6 * half * 2.0:          # a pile: she comes to it the way she looks at it
                break
            turned = abs(D.wrap(got - out))
            out = got
            if turned < 1e-3:
                break
        return out, p


def hit(scene, ob, origin, direction) -> tuple | None:
    """What the mouse is on, she herself left out: (place, normal, object), or None – also where the mouse is on the water."""
    from . import ground_drag as GD
    ground = GD.Ground(scene, skip=set(SEA.goes_along(scene, ob)) if SEA.vessel_of(scene, ob) is not None else set(GD.members(scene, [ob])))
    d, N, who = cast(ground, [origin], direction)
    if who[0] < 0:
        return None
    e = np.asarray(direction, float) / np.linalg.norm(direction)
    if origin[2] + e[2] * d[0] < SEA.Water(scene).z - 0.05:
        return None
    return np.asarray(origin, float) + e * d[0], N[0], ground.objs[int(who[0])][0]


# ------------------------------------------------------------------------------------------- her drive goes on

def her_drive(scene, ob):
    """The drive her next manoeuvre is added to: the picked one when it moves her, else her last one, else None."""
    sh = SEA.vessel_of(scene, ob)
    if sh is None:
        return None
    mine = [it for it in DR.items(scene) if (q := SEA.ship_of(scene, it)) is not None and q.uid == sh.uid]
    it = DR.active(scene)
    return it if it is not None and it in mine else mine[-1] if mine else None


class Plan:
    """Her drive so far, and where she is at its end – clear of what she lay against, ``room`` of her lengths off it at least."""

    def __init__(self, scene, ob, room: float = 0.0):
        SEA.make(scene, ob)
        DR.still(scene)
        self.scene, self.ob = scene, ob
        self.item = her_drive(scene, ob)
        self.sh = SEA.vessel_of(scene, ob)
        h = VS.hull(scene, self.sh)
        if h is None:
            raise ValueError(f"'{self.sh.name}' has no model on the water, so she cannot be driven")
        if self.item is not None:
            self.drive, self.preset = DR.read(self.item), DR.read(self.item).preset
            self.model = DR.model_of(self.item, self.drive)
            self.here = M.end_of(self.drive, self.model)
        else:
            self.drive, self.preset = None, SEA.preset_for(scene, ob)
            own = SimpleNamespace(id_data=scene, thing=ob, name=DR.shown_name(ob))
            self.model = SEA.model(own, D.Drive(SEA.KIND, self.preset))
            self.here = (*(float(v) for v in V.pivot(self.model, h.mid.x, h.mid.y, h.psi)), h.psi)
        self.clear = M.away(self.drive, self.model, room * self.model.length)
        self.start = M.end_of(M.add(self.drive, self.clear, self.here), self.model) if self.clear else self.here
        f, w = VS.current(scene), SEA.wind(scene)
        self.carried = math.hypot(*f) > 0.05 or math.hypot(*w) > 2.0

    def keep(self, pieces: list, extra: dict | None = None, speed: float | None = None):
        """The drive with ``pieces`` at its end is the project's -> its row."""
        d = M.add(self.drive, [*self.clear, *pieces], self.here, SEA.KIND, self.preset)
        return self.write(d, extra, speed)

    def write(self, d, extra: dict | None = None, speed: float | None = None):
        if extra:
            d.extra = {**d.extra, **extra}
        if self.item is None:
            it = DR.add_drive(self.scene, self.ob, d)
        else:
            it = self.item
            was = it.data
            try:
                D.check(d, DR.model_of(it, d))
                DR.write(self.scene, it, d)
                DR.track_of(self.scene, it)
            except (ValueError, RuntimeError):
                it.data = was
                DR.changed(self.scene, it)
                raise
            self.scene.fresing.drives_index = DR.items(self.scene).find(it.name)
            DR.pick(it, None)
        if speed is not None and it.speed > speed:
            it.speed = speed
        return it


def _upright(scene, ob, plan, p, normal) -> tuple:
    """(a place on the upright side of what was clicked, the way towards it from her): a click on a quay's top means its face on her side."""
    x, y = plan.start[:2]
    N = np.asarray(normal, float)
    if abs(N[2]) < 0.7:
        return np.asarray(p, float), math.atan2(-N[1], -N[0])
    way = math.atan2(p[1] - y, p[0] - x)
    look = Reach(scene, ob)
    far = math.dist((x, y), p[:2])
    d, n, who = cast(look.others, [(x, y, max(min(look.water + 0.5, p[2] - 0.3), look.water + 0.05))], (math.cos(way), math.sin(way), 0.0))
    if who[0] < 0 or d[0] > far + 1.0 or abs(n[0][2]) > 0.7:
        raise ValueError("Click its upright side, where she is to touch it")
    q = np.array([x + d[0] * math.cos(way), y + d[0] * math.sin(way), look.water + 0.5])
    return q, math.atan2(-n[0][1], -n[0][0])


def alongside(scene, ob, p, normal, seconds: float = 30.0):
    """She comes alongside the face that was clicked at ``p`` and lies there for ``seconds`` -> her drive's row."""
    from . import vessel_motion
    plan = Plan(scene, ob)
    with vessel_motion.at_rest(scene):
        p, towards = _upright(scene, ob, plan, p, normal)
        look = Reach(scene, ob)
        L, B = look.hull.length, look.hull.beam
        out, q = look.face(p, towards, 0.25 * L)
        q = q + ((np.asarray(p, float)[:2] - q) @ np.array([-math.sin(out), math.cos(out)])) * np.array([-math.sin(out), math.cos(out)])
        way = out + math.pi / 2.0
        heading = M.nearer_way(way, plan.start, (q[0] + 0.5 * B * math.cos(out), q[1] + 0.5 * B * math.sin(out)), L)
        off = look.middle_off(q, out, heading, 0.5 * L)
    mx, my = q[0] + off * math.cos(out), q[1] + off * math.sin(out)
    x, y = V.pivot(plan.model, mx, my, heading)
    b = M.Berth(float(x), float(y), D.wrap(heading), out)
    return plan.keep(M.alongside(plan.model, plan.start, b, seconds, M.berths(plan.drive), plan.carried))


def push_on(scene, ob, p, normal, seconds: float = 30.0):
    """She puts her bow against what was clicked at ``p`` and pushes on it for ``seconds`` -> her drive's row."""
    from . import vessel_motion
    plan = Plan(scene, ob)
    with vessel_motion.at_rest(scene):
        look = Reach(scene, ob)
        x, y = plan.start[:2]
        towards = math.atan2(p[1] - y, p[0] - x) if math.dist((x, y), p[:2]) > 1.0 else plan.start[2]
        out, q = look.face(p, towards, 0.3 * look.hull.beam)
        heading = out + math.pi
        off = look.middle_off(q, out, heading, 0.5 * look.hull.beam)
    x, y = V.pivot(plan.model, q[0] + off * math.cos(out), q[1] + off * math.sin(out), heading)
    b = M.Berth(float(x), float(y), D.wrap(heading), out)
    return plan.keep(M.push_on(plan.model, plan.start, b, seconds, M.berths(plan.drive)))


def turn(scene, ob, angle: float):
    """She turns on the spot by ``angle`` rad (+ = to port) -> her drive's row."""
    plan = Plan(scene, ob, room=0.6)
    return plan.keep([M.turned(plan.model, angle)])


def hold(scene, ob, seconds: float):
    """She holds her place for ``seconds`` – alongside or pushing, she stays there so much longer -> her drive's row."""
    plan = Plan(scene, ob)
    more = M.held(seconds)
    last = plan.drive.pieces[-1] if plan.drive is not None else None
    if last is not None and M.touches(last) is not None:
        from ..core import drive_edit as E
        return plan.write(E.set_own(plan.drive, len(plan.drive.pieces) - 1, last.seconds + seconds))
    plan.clear = []
    return plan.keep([more])


def tow(scene, ob, other, line: float = 0.0):
    """She takes the model ``other`` in tow on ``line`` m (0: as far as it lies behind her) -> her drive's row."""
    from . import vessel_tow
    plan = Plan(scene, ob)
    known = SEA.vessel_of(scene, other) is not None
    barge = vessel_tow.take(scene, plan.sh, other)
    hb = VS.hull(scene, barge)
    if hb is None:
        raise ValueError(f"'{barge.name}' has no part at the water, so she cannot be towed")
    x, y, h = plan.here if plan.drive is None else M.places(plan.drive, plan.model)[0][0]
    sx, sy = M.stern(plan.model, x, y, h)
    if not known and (sx - hb.mid.x) * math.cos(hb.psi) + (sy - hb.mid.y) * math.sin(hb.psi) < 0.0:
        barge.bow_turn = math.pi                                    # a barge has no bow of her own: the line is made fast at the end near the tug
        hb = VS.hull(scene, barge)
    if line <= 0.0:
        line = math.dist((sx, sy), (hb.mid.x + 0.5 * hb.length * math.cos(hb.psi), hb.mid.y + 0.5 * hb.length * math.sin(hb.psi)))
    extra = {vessel_tow.TOW: {"uid": barge.uid, "line": round(max(line, 2.0), 2)}}
    if plan.drive is None:
        it = plan.keep(M.ahead(plan.model, plan.here, 2.0 * (plan.model.length + hb.length) + line, vessel_tow.SPEED), extra, vessel_tow.SPEED)
    else:
        it = plan.write(M.add(plan.drive, [], plan.here), extra, vessel_tow.SPEED)
    vessel_tow.refresh(scene)
    return it


# ------------------------------------------------------------------------------------------------- what is in the way

def in_the_way(scene, item) -> list:
    """Names of what her line runs through (her outline a little above the water, looked at every few metres)."""
    from . import build, vessel_motion
    ob = DR.thing_of(scene, item)
    drive = DR.read(item)
    with vessel_motion.at_rest(scene):
        look = Reach(scene, ob)
        tr, model = DR.track_of(scene, item), DR.model_of(item)
    L, B = look.hull.length, look.hull.beam
    s = np.r_[0.0, np.cumsum(np.hypot(np.diff(tr.x), np.diff(tr.y)) + 0.3 * L * np.abs(np.diff(tr.heading)))]
    rows = np.unique(np.searchsorted(s, np.arange(0.0, s[-1] + 1e-6, max(0.15 * L, s[-1] / 400.0)))) if s[-1] > 0 else np.zeros(1, int)
    tow = drive.extra.get("tow") if isinstance(drive.extra.get("tow"), dict) else {}
    out = []
    for i in np.clip(rows, 0, len(tr) - 1).tolist():
        h = float(tr.heading[i])
        mx, my = V.middle(model, float(tr.x[i]), float(tr.y[i]), h)
        c, q = math.cos(h), math.sin(h)
        O = [(mx - 0.49 * L * c - b * q, my - 0.49 * L * q + b * c, look.water + dz) for b in (-0.4 * B, 0.0, 0.4 * B) for dz in (0.5, 2.5)]
        d, _n, who = cast(look.others, O, (c, q, 0.0))
        half = np.array([0.96 * L if abs(o) < 2 else 0.85 * L for o in range(len(O))])      # (her bow is round)
        for k in np.nonzero(np.isfinite(d) & (d < half))[0].tolist():
            hit_ = look.others.objs[int(who[k])][0]
            sh = SEA.vessel_of(scene, hit_)
            if sh is not None and (sh.uid == tow.get("uid") or VS.has_line(sh)):
                continue                                                    # (it moves itself: the clash check looks at that)
            root = build.model_root_of(hit_) if hit_.get(build.PROP_KIND) else hit_
            name = DR.shown_name(root or hit_)
            if name not in out:
                out.append(name)
    return out


# ---------------------------------------------------------------------------------------- the test tour's and the PC check's

TEST_ANIM = "She comes alongside"


def set_up_test(scene, root) -> dict:
    """The thrusters test model comes alongside a plain quay, goes clear of it and turns on the spot -> her drive, the animation and
    the quay; nothing is built."""
    import bmesh

    from . import animation, vessel_work
    vessel_work.set_up_test_model(scene)
    scene.fresing.vessel_work.mode = "STILL"
    me, bm = bpy.data.meshes.new("Quay"), bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    quay = bpy.data.objects.new("Quay", me)
    quay["fr_prop"] = "test quay"
    scene.collection.objects.link(quay)
    quay.scale, quay.location = (160.0, 30.0, 14.0), (110.0, -45.0, -3.5)
    bpy.context.view_layer.update()
    it = alongside(scene, root, np.array((95.0, -30.0, 2.0)), np.array((0.0, 1.0, 0.0)), 8.0)
    turn(scene, root, math.radians(180.0))
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = TEST_ANIM, "25", 1.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    a, b = DR.add_step(scene, it)
    animation.resolve_times(a)
    return {"drive": it, "animation": a, "step": b, "quay": quay}


def test_check(scene) -> dict:
    """The built film: how far she lies off the quay (m) while she is alongside, and how far she has turned at its end (degrees)."""
    from . import animation, build
    it = DR.active(scene)
    root, drive, tr = DR.thing_of(scene, it), DR.read(it), DR.track_of(scene, it, animation.fps_of(SEA.film(scene)))
    f0 = animation.frame_of(SEA.film(scene), SEA.steps(scene, SEA.ship_of(scene, it))[0][0].start)
    berth = M.berths(drive)[0]
    lies = np.nonzero(np.hypot(tr.x - berth.x, tr.y - berth.y) < 0.05)[0]
    keep, memo = scene.frame_current, {}
    try:
        scene.frame_set(f0 + int(lies[len(lies) // 2]) if len(lies) else f0)
        low = min((o.matrix_world @ v.co).y for o in build.iter_parts(scene) if build.model_root_of(o, memo) == root for v in o.data.vertices)
    finally:
        scene.frame_set(keep)
    return {"gap": low + 30.0, "turned": abs(math.degrees(D.wrap(tr.heading[-1] - berth.heading))), "seconds": tr.seconds,
            "through": in_the_way(scene, it)}
