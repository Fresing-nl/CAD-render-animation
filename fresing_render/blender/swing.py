"""Loads that swing on the hook (task 0803a): the pendulum of ``core/swing.py`` written as keys at Build.

**The setting** is on the crane's hoist joint: ``FRJoint.swing`` (None / Calm / Lively) and ``swing_top`` (how far above
the joint's start the rope comes off its sheave).

**What turns.** A crane's hoist is a SLIDE joint: its frame empty stands where the rope comes off the head sheave, its
motion empty goes down with the hook, and the hook block, the drawn falls (a Hook modifier), the slings, the shackles
and the load (``FR hang``) all hang on that motion. So ONE object per crane gets keys – the hoist joint's **frame** –
and everything below follows by Blender's own parenting. The keys go on the frame's *delta* rotation and location,
which stand at 0: the joint itself, its value and its limits are not touched, and Stop sets them back to 0.

**When.** ``bake`` runs in Build after the joints', mechanisms' and parts' keys and before the camera, trails, hoses,
cables and people, which therefore see the swinging load.

**Where the rope hangs from at every frame.** A crane that only joints move is worked out from the joints' keys
(``_from_keys``: no pass through the frames). One that anything else moves – a ship, a mechanism, a cylinder, a part
with keys – is read in one pass (``flex.read_places``).

**Guided at the ground.** Where the hook stands lowest (seen from what the crane stands on, so a ship's heave does not
count) rays look whether the load stands on something there; the last metre before and after it is guided by hand
(``core.guided``). The sea is never the ground.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from functools import wraps

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from ..core import swing as core

LAST: list = []              # what the last bake did, for tests: dicts
FORCE_PASS = [False]         # tests: read every crane in a pass through the frames
MOTION_KEY = "fr_swing_motion"   # on the scene while built: the vessel motion the swing was worked out for
WAS = "fr_swing_was"         # on the frame while built: its own delta location, delta turn and rotation mode before
MODES = ("QUATERNION", "XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX", "AXIS_ANGLE")
PLUMB = 10.0                 # degrees: a hoist that runs further off plumb is told that its load hangs plumb
TOUCH = 0.05                 # m: this near something below, the load stands on it
INTO = 0.3                   # m: … and at most this deep in it (a ray starts this far above the load's lowest point)
STEEP = 0.5                  # a hoist that runs flatter than 30 degrees is no rope: it does not swing
RAYS = 16
PATHS = ("delta_rotation_euler", "delta_location")


_BY_APP = [0]                # > 0 while the app itself sets how a load swings (a crane made, a rope hung again)


@contextmanager
def set_by_app():
    """The app sets a joint's swing for a moment: no "changed since Build"."""
    _BY_APP[0] += 1
    try:
        yield
    finally:
        _BY_APP[0] -= 1


def changed(scene) -> None:
    """The user picked another swing (``FRJoint.swing`` / ``swing_top``): the built film shows the old one, so 6
    Animation asks for Build & play."""
    from . import animation
    if not _BY_APP[0] and not animation._BAKING[0] and scene.fresing.anim_baked and not scene.get(animation.STALE):
        scene[animation.STALE] = True


def offered(j) -> bool:
    """Can a load hang on this joint: a slide that runs up and down (within ``PLUMB`` degrees)? Then 4 Motion has the
    row Load swings for it."""
    if j.kind != "SLIDE" or j.frame is None or j.motion is None:
        return False
    d = j.frame.matrix_world.to_3x3().col[2]
    return d.length > 0.0 and abs(d.normalized().z) >= math.cos(math.radians(PLUMB))


# ---------------------------------------------------------------------------
# a placed crane, a crane of the user's own (8 Lifting plan > Equipment, task 0803b)
# ---------------------------------------------------------------------------

NEW = "CALM"                 # a crane placed or set up from task 0803b on: its load swings a little (0803, the owner)
STYLE_KEYS = ("NONE", "CALM", "LIVELY")


def crane_hoist(scene, crane):
    """The hoist joint of a crane of the lifting plan, where the choice is kept; None: its file or its joint is gone."""
    from . import joints, lifting
    try:
        return joints.find(scene, lifting.prefix(crane) + lifting.rig_of(crane).role["hoist"])
    except (lifting.LR.ReachError, RuntimeError, KeyError):
        return None


def start(j) -> None:
    """A new crane's hoist joint starts on Calm; cranes a project has already stay as they are."""
    if j is not None:
        with set_by_app():
            j.swing = NEW


def _crane_get(self) -> int:
    j = crane_hoist(self.id_data, self)
    return STYLE_KEYS.index(j.swing) if j is not None else 0


def _crane_set(self, value: int) -> None:
    j = crane_hoist(self.id_data, self)
    if j is not None and j.swing != STYLE_KEYS[value]:
        j.swing = STYLE_KEYS[value]


CRANE_PROPS = {                                  # (nothing stored: the hoist joint has it)
    "load_swing": bpy.props.EnumProperty(
        name="Load swings", get=_crane_get, set=_crane_set,
        description="How much the load on this crane's hook swings when the crane starts, stops or slews in a film. It is "
                    "worked out when you press Build & play; the sliders and the plan's numbers are always for a load "
                    "that hangs still",
        items=[("NONE", "None", "The load always hangs straight", 0),
               ("CALM", "Calm", "A good crane driver: at most 3°, and it soon dies out", 1),
               ("LIVELY", "Lively", "At most 8°, and it goes on for a while", 2)]),
}


def shared(scene, crane) -> bool:
    """Does this crane hold a load together with another one (a multi-crane lift)? Then it hangs straight."""
    from . import lifting
    return any(c.crane == crane.name for it in lifting.plan(scene).multi_lifts for c in it.cranes)


def fixed(crane) -> bool:
    """Does the load hang on a loader crane's second hook, fixed to the boom's end without a rope? Then it hangs straight:
    that hook is no part of what the hoist carries, the slings would swing out of it."""
    from . import lifting_hook_choice
    return lifting_hook_choice.in_use(crane)


def swings(scene, crane) -> bool:
    """May the film show the load of this crane swinging?"""
    j = crane_hoist(scene, crane)
    return j is not None and j.swing != "NONE" and not shared(scene, crane) and not fixed(crane)


def _off(fr) -> np.ndarray:
    """What takes the swing of the hook frame ``fr`` off a place in the world (4 x 4)."""
    from . import logic
    at, turn = _rest(fr)
    now = Matrix.LocRotScale(fr.delta_location, fr.delta_rotation_euler, None)
    own = Matrix.Translation(fr.location)
    # the frame's basis is T(own + delta) · turn · its rest: the same rest under the straight delta
    basis = fr.matrix_basis
    rest = own @ Matrix.LocRotScale(Vector(at), Euler(turn), None) @ (own @ now).inverted() @ basis
    F = np.array(logic.world(fr), dtype=float)
    return F @ np.array(basis.inverted() @ rest, dtype=float) @ np.linalg.inv(F)


def _carrier(ob):
    """What carries ``ob``: what its last Child Of holds on to (the parts of a load on the hook: ``lifting_rig.hang``; on a
    ship the one before it takes her motion off), else its parent."""
    for c in reversed(ob.constraints):
        if c.type == "CHILD_OF" and c.target is not None and not c.mute and c.influence > 0.0:
            return c.target
    return ob.parent


def still(ob) -> np.ndarray:
    """Where ``ob`` is (world, 4 x 4) with every load hanging straight, worked out: nothing in the project is touched, so
    a panel may ask while it draws. Task 0852m: and off the ground it stands on at the ends of a built lift."""
    from . import lifting_landing, logic, winch_sea
    W = np.array(logic.world(ob), dtype=float)
    fr = ob
    while fr is not None:
        if WAS in fr:                            # (a hook hangs on one that swings at most: ``_pick``)
            W = _off(fr) @ W
        elif winch_sea.STILL in fr:              # (task 0928: on the rope a load that hangs still gets at sea)
            D = winch_sea.still_off(bpy.context.scene, fr)
            W = W if D is None else D @ W
        elif lifting_landing.BASIS in fr:
            W = lifting_landing.off(fr) @ W
        fr = _carrier(fr)
    return W


class Still:
    """``still`` for many objects at one frame (the lifting plan's bodies and obstacles): ``Still(scene)(ob)``. Costs
    nothing in a film without a swing. ``ground`` False: a load that stands on the ground in the film stays there."""

    def __init__(self, scene, ground: bool = True):
        from . import lifting, lifting_landing, winch_sea
        self.off = {j.frame.name: _off(j.frame) for j in scene.fresing.joints if j.frame is not None and WAS in j.frame}
        for j in scene.fresing.joints:                                          # (task 0928: the winch at sea)
            D = winch_sea.still_off(scene, j.motion) if j.motion is not None else None
            if D is not None:
                self.off[j.motion.name] = D
        for ld in lifting.plan(scene).loads if ground else ():                  # (task 0852m)
            if ld.hang is not None and lifting_landing.BASIS in ld.hang:
                self.off[ld.hang.name] = lifting_landing.off(ld.hang)
        self.known: dict = {}

    def _of(self, ob):
        if ob is None:
            return None
        if ob.name not in self.known:
            up, own = self._of(_carrier(ob)), self.off.get(ob.name)
            self.known[ob.name] = up if own is None else own if up is None else up @ own
        return self.known[ob.name]

    def __call__(self, ob) -> np.ndarray:
        from . import logic
        W = np.array(logic.world(ob), dtype=float)
        D = self._of(ob) if self.off else None
        return W if D is None else D @ W


def shown_off(scene) -> tuple:
    """The names of what the film moves under loads that swing: the hoists' frames, and their motions where a winch at sea
    gives a swinging load another rope (task 0928)."""
    from . import winch_sea
    return tuple(o.name for j in scene.fresing.joints for o, key in ((j.frame, WAS), (j.motion, winch_sea.STILL))
                 if o is not None and key in o)


def only_swings(ob) -> bool:
    """Do the keys of ``ob`` only let a load swing (the film itself does not move it; task 0928)?"""
    return WAS in ob and all(c.data_path in PATHS for c in _curves(ob))


def hooks(scene) -> list:
    return [j for j in scene.fresing.joints if j.swing != "NONE" and j.kind == "SLIDE" and j.frame and j.motion]


# ---------------------------------------------------------------------------
# what hangs there
# ---------------------------------------------------------------------------

def _hangs_on(scene) -> dict:
    """{object name: [objects carried by it]}: its children and the parts held to it by a Child Of."""
    out: dict = {}
    for o in scene.objects:
        if o.parent is not None:
            out.setdefault(o.parent.name, []).append(o)
        for c in o.constraints:
            t = getattr(c, "target", None)
            if c.type == "CHILD_OF" and t is not None and not c.mute:
                out.setdefault(t.name, []).append(o)
    return out


def _below(carried: dict, motion) -> list:
    """Every object on this hook."""
    out, todo = {}, [motion]
    while todo:
        for k in carried.get(todo.pop().name, ()):
            if k.name not in out:
                out[k.name] = k
                todo.append(k)
    return list(out.values())


def _load(scene, j):
    from . import lifting
    for ld in lifting.plan(scene).loads:
        if ld.rig_state == "HUNG" and ld.hang is not None and ld.hang.parent == j.motion:
            return ld
    return None


def _shared(scene, j) -> bool:
    """Is this the hoist of a crane that carries a load together with another one?"""
    from . import lifting
    pl = lifting.plan(scene)
    names = {c.crane for it in pl.multi_lifts for c in it.cranes}
    return any(j.name.startswith(lifting.prefix(c)) for c in pl.cranes if c.name in names)


def _fixed(scene, j) -> bool:
    """Is this the hoist of a crane whose load hangs on its fixed hook?"""
    from . import lifting
    return any(j.name.startswith(lifting.prefix(c)) and fixed(c) for c in lifting.plan(scene).cranes)


class _Hung:
    """What hangs on a hook, read at the first frame, in the hook's own coordinates."""

    def __init__(self, scene, j, carried: dict):
        from . import lifting, lifting_rig, logic
        obs = _below(carried, j.motion)
        self.load = ld = _load(scene, j)
        M = np.array(j.motion.matrix_world, dtype=float)
        if ld is not None:
            P = np.asarray(lifting_rig.load_points(ld), dtype=float).reshape(-1, 3)
        else:
            P = np.array([logic.world(o) @ Vector(c) for o in obs if o.type == "MESH" and len(o.data.vertices)
                          for c in o.bound_box], dtype=float).reshape(-1, 3)
        cog = lifting.cog_world(ld) if ld is not None else None
        if cog is None:
            cog = (P.min(axis=0) + P.max(axis=0)) / 2.0 if len(P) else M[:3, 3]
        Mi = np.linalg.inv(M)
        self.cog = Mi[:3, :3] @ np.asarray(cog, dtype=float) + Mi[:3, 3]
        self.points = P @ Mi[:3, :3].T + Mi[:3, 3]
        self.names = {o.name for o in obs}
        if ld is not None:
            self.names |= lifting_rig.ignored(scene, ld)


def _water(scene) -> set:
    """The names of what is only water (the sea and its foam, a pond): no ground."""
    from . import surroundings
    return {o.name for o in scene.objects
            if o.get(surroundings.TAG) in ("sea", "hull_foam", "spray", "fast_spray", "sea_cut") or "fr_terrain_water" in o
            or "fr_moving_water" in o}


def _stands(scene, hung: _Hung, M: np.ndarray, ignore: set, ground: float) -> bool:
    """Does the load stand on something with its hook at ``M`` (the frame shown)?"""
    from . import lifting_rig
    P = hung.points @ M[:3, :3].T + M[:3, 3]
    for p in lifting_rig._lowest(P)[:RAYS]:
        z, _what = lifting_rig.surface_at(scene, p[:2], float(p[2]) + INTO, ignore, ground)
        if -INTO <= float(p[2]) - z < TOUCH:
            return True
    return False


# ---------------------------------------------------------------------------
# where the rope hangs from, frame by frame
# ---------------------------------------------------------------------------

def _chain(fr) -> list:
    """The frame empty and all it rides on, the last one first."""
    out = [fr]
    while out[-1].parent is not None:
        out.append(out[-1].parent)
    return out[::-1]


def _curves(ob) -> list:
    """The F-curves of the action ``ob`` uses now."""
    from . import animation
    cb = animation._bag(ob)
    return list(cb.fcurves) if cb is not None else []


def _values(scene, j, frames: int) -> np.ndarray | None:
    """The joint's value at frames 1 … ``frames`` from the keys Build wrote; None when they do not tell."""
    from . import joints
    return joints.played(scene, j, np.arange(1, frames + 1))


def _local(scene, ob, js: dict, frames: int, sea: bool = False) -> np.ndarray | None:
    """(frames or 1, 4, 4): ``ob`` in its parent's coordinates; None when something other than a joint moves it. ``sea``: a
    vessel may, and is left out (task 0858d: where the crane stands on a still sea)."""
    from . import joints, vessel_motion
    if ob.parent is not None and ob.parent_type != "OBJECT":
        return None
    if any(not c.mute and not (sea and c.name in vessel_motion.CONSTRAINTS) for c in ob.constraints):
        return None
    j = js.get(ob.name)
    ad = ob.animation_data
    value = f'["{joints.VALUE}"]'
    if ad is not None:
        path, index = joints._channel(j.kind) if j is not None else ("", 0)
        own = ((path, index), ("delta_" + path, index), (value, 0)) if j is not None else ()   # (delta: task 0857b)
        if any((d.data_path, d.array_index) not in own for d in ad.drivers):
            return None
        if any(c.data_path != value for c in _curves(ob)) or len(ad.nla_tracks):
            return None
    keep = np.array(ob.matrix_parent_inverse, dtype=float)
    if j is None:
        return (keep @ np.array(ob.matrix_basis, dtype=float))[None]
    two = ad is not None and any(d.data_path.startswith("delta_") for d in ad.drivers)      # (in ``_values`` already)
    if not two and (any(ob.delta_location) or any(ob.delta_rotation_euler)) or ob.rotation_mode != "XYZ":
        return None
    v = _values(scene, j, frames)
    if v is None:
        return None
    e = ob.rotation_euler
    B = np.tile(np.eye(4), (frames, 1, 1))
    B[:, :3, 3] = np.array(ob.location, dtype=float)
    if j.kind == "ROTATE":
        c, s = np.cos(v), np.sin(v)
        Z = np.tile(np.eye(3), (frames, 1, 1))
        Z[:, 0, 0], Z[:, 0, 1], Z[:, 1, 0], Z[:, 1, 1] = c, -s, s, c
        B[:, :3, :3] = Z @ np.array(Euler((e.x, e.y, 0.0), "XYZ").to_matrix(), dtype=float)
    else:
        B[:, 2, 3] = v
        B[:, :3, :3] = np.array(e.to_matrix(), dtype=float)
    B[:, :3, :3] = B[:, :3, :3] * np.array(ob.scale, dtype=float)[None, None, :]
    return keep[None] @ B


def _from_keys(scene, j, js: dict, frames: int, sea: bool = False) -> dict | None:
    """{name: (frames, 4, 4) world} of the hoist's frame, its parent, its motion and the last thing it all rides on,
    from the joints' keys alone; None when something else moves the crane (then it is read in a pass). ``sea``: as in ``_local``."""
    out, W = {}, np.eye(4)[None]
    for ob in _chain(j.frame) + [j.motion]:
        L = _local(scene, ob, js, frames, sea)
        if L is None:
            return None
        W = W @ L
        out[ob.name] = np.broadcast_to(W, (frames, 4, 4))
    return out


@contextmanager
def _quiet():
    """Hoses, cables, milling and coolant are not worked out while the frames are only read."""
    from . import clash, flex, paths
    flex._STATE["busy"] += 1
    paths._STATE["busy"] += 1
    try:
        with clash._Guard():
            yield
    finally:
        flex._STATE["busy"] -= 1
        paths._STATE["busy"] -= 1


def _places(scene, picked: list, frames: int) -> tuple[dict, set]:
    """({object name: (frames, 4, 4)}, the joints read in a pass through the frames)."""
    from . import flex
    js = {x.motion.name: x for x in scene.fresing.joints if x.motion is not None}
    at, want, read = {}, [], set()
    for j in picked:
        got = None if FORCE_PASS[0] else _from_keys(scene, j, js, frames)
        if got is None:
            read.add(j.name)
            chain = _chain(j.frame)
            want += [j.frame, j.motion, chain[0], *chain[-2:-1]]
        else:
            at.update(got)
    if want:
        at.update(flex.read_places(scene, list({o.name: o for o in want}.values()), 1, frames))
    return at, read


# ---------------------------------------------------------------------------
# Build and Stop
# ---------------------------------------------------------------------------

def _pick(scene) -> tuple[list, list[str]]:
    notes, picked = [], []
    js = hooks(scene)
    shared = [_shared(scene, j) for j in js]
    pinned = [_fixed(scene, j) for j in js]
    on = {j.motion.name for j, two, pin in zip(js, shared, pinned)       # (a hook that cannot swing carries none along)
          if not two and not pin and abs(j.frame.matrix_world.to_3x3().normalized().col[2].z) >= STEEP}
    for j, two, pin in zip(js, shared, pinned):
        if (pin or two) and j.swing == NEW:
            pass                                 # (Calm is what a crane starts with, not a wish: its row and the lift's box say it)
        elif pin:
            notes.append(f"'{j.name}': the load hangs straight – it hangs on the fixed hook at the boom's end")
        elif two:
            notes.append(f"'{j.name}': the load hangs straight – two cranes hold it together")
        elif any(o.name in on for o in _chain(j.frame)):
            notes.append(f"'{j.name}' hangs on another hook that swings: it swings along with that one")
        else:
            picked.append(j)
    return picked, notes


def bake(scene, frames: int) -> list[str]:
    """Build: the swing of every hook that has one, as keys on its hoist's frame. Returns what the user should know."""
    LAST.clear()
    if not hooks(scene):
        return []
    from . import workshop_crane
    workshop_crane.ropes_for_build(scene)
    picked, notes = _pick(scene)
    if not picked:
        return notes
    here = scene.frame_current
    with _quiet():
        try:
            at, read = _places(scene, picked, frames)
            picked = [j for j in picked if j.name in read or not _stands_still(at, j)]
            if not picked:                          # (a new crane that this film does not use costs nothing more)
                return notes
            scene.frame_set(1)
            carried, water, ground = _hangs_on(scene), _water(scene), _ground(scene)
            done = []
            for j in picked:
                r = _work_out(scene, j, at, _Hung(scene, j, carried), water, ground)
                if r is None:
                    notes.append(f"'{j.name}' does not run up and down: its load does not swing")
                else:
                    done.append((j, r))
                    if r["off"] > PLUMB:
                        notes.append(f"'{j.name}' runs {r['off']:.0f}° off plumb: its load hangs straight down")
            for j, r in done:                       # (written last: a look at the ground sees every load straight)
                r["keys"] = _write_keys(j.frame, r.pop("euler"), r.pop("shift"))
                r["read"] = j.name in read
                LAST.append(r)
        finally:
            scene.frame_set(here)
    if read:
        from . import vessel_motion
        vessel_motion.remember(scene, MOTION_KEY, seabed=False)
    return notes


def _stands_still(at: dict, j) -> bool:
    """Neither the crane nor its hook moves in this film: nothing makes the load swing. (A slide off plumb still hangs
    its load plumb.)"""
    return offered(j) and all(np.abs(at[o.name] - at[o.name][:1]).max() < 1e-9 for o in (j.frame, j.motion))


def _ground(scene) -> float:
    """The level of the ground where nothing is drawn; at sea there is none."""
    from . import lifting_rig, surroundings
    return lifting_rig.ground_z(scene) if surroundings.waterline(scene) is None else -1e9


def _work_out(scene, j, at: dict, hung: _Hung, water: set, ground: float) -> dict | None:
    fr = j.frame
    F, M = at[fr.name], at[j.motion.name]
    n = len(F)
    d = F[:, :3, 2] / np.linalg.norm(F[:, :3, 2], axis=1)[:, None]      # the slide runs along the frame's z
    if d[0, 2] > 0:
        d = -d
    if d[:, 2].max() > -STEEP:
        return None
    pivot = F[:, :3, 3] - d * j.swing_top
    cog = np.einsum("nij,j->ni", M[:, :3, :3], hung.cog) + M[:, :3, 3]
    length = np.einsum("ij,ij->i", cog - pivot, d)
    # guided by hand where the load stands on something: the hook seen from what the crane stands on
    root = _chain(fr)[0]
    A = np.linalg.inv(at[root.name])
    A = at[root.name][0] @ A                                            # (in the world as at the first frame)
    own = M[:, :3, 3]                                                   # … and without what a winch at sea adds (0858d)
    from . import winch_sea
    more = winch_sea.extra(scene, j, n)
    if more is not None:
        own = own - F[:, :3, 2] * more[:, None]
    p = np.einsum("nij,nj->ni", A[:, :3, :3], own) + A[:, :3, 3]
    touch = []
    if len(hung.points):
        ignore = hung.names | water
        for f in sorted({f for ab in core.lows(p[:, 2]) for f in ab}):
            scene.frame_set(f + 1)
            if _stands(scene, hung, M[f], ignore, ground):
                touch.append(f)
    from . import lifting_landing
    down = lifting_landing.held(j)                                      # (task 0852m: it stands there, or comes off)
    hold = core.guided(p, sorted({*touch, *down[:1], *down[-1:], *(b for a, b in zip(down, down[1:]) if b - a > 1),
                                  *(a for a, b in zip(down, down[1:]) if b - a > 1)}))
    hold[np.array(down, dtype=int)] = 1.0
    st = core.STYLES[j.swing]
    u = core.shown(core.solve(pivot, length, scene.render.fps / scene.render.fps_base, st, hold), st)
    turn = core.turn(d, u, 1.0 - hold)                                  # world: the plain direction onto the swung one
    # … in the space the frame's own channels are in (its parent, and the fixed offset to it)
    base = np.array(fr.matrix_parent_inverse, dtype=float)[None]
    if fr.parent is not None:
        base = at[fr.parent.name] @ base
    base = np.broadcast_to(base, (n, 4, 4))
    size = np.linalg.norm(base[:, :3, :3], axis=1)
    side = np.sign(np.linalg.det(base[:, :3, :3]))[:, None]             # (a mirrored model turns the other way round)
    R = core.matrices(np.einsum("nji,nj->ni", base[:, :3, :3] / size[:, None, :], turn) * side)
    arm = np.einsum("nij,nj->ni", np.linalg.inv(base[:, :3, :3]), F[:, :3, 3] - pivot)     # rope's top -> the frame
    shift = np.einsum("nij,nj->ni", R, arm) - arm
    # (Blender adds the delta location as it is: the delta turn does not turn it)
    own_at, own_turn = np.array(fr.delta_location, dtype=float), np.array(_own_turn(fr), dtype=float)
    euler, prev = np.empty((n, 3)), None
    for i, r in enumerate((R @ own_turn).tolist()):
        prev = Matrix(r).to_euler("XYZ", prev) if prev is not None else Matrix(r).to_euler("XYZ")
        euler[i] = prev
    return {"joint": j.name, "angle": core.angles(u) * (1.0 - hold), "length": length, "pivot": pivot, "hold": hold,
            "dir": u, "touch": touch, "euler": euler, "shift": shift + own_at,
            "off": float(np.degrees(np.arccos(np.clip(-d[0, 2], -1.0, 1.0))))}


def _own_turn(fr) -> Matrix:
    """The delta turn the frame has by itself (none, unless the user gave it one)."""
    if fr.rotation_mode == "QUATERNION":
        return fr.delta_rotation_quaternion.to_matrix()
    return fr.delta_rotation_euler.to_matrix() if fr.rotation_mode != "AXIS_ANGLE" else Matrix.Identity(3)


def _write_keys(fr, euler: np.ndarray, shift: np.ndarray) -> int:
    from . import animation
    mode = fr.rotation_mode
    turn = tuple(fr.delta_rotation_euler)
    fr[WAS] = [*fr.delta_location, *turn, float(MODES.index(mode))]
    if mode != "XYZ":                   # (the delta turn as angles is read in an angles mode only)
        fr.rotation_mode = "XYZ"
    cb = animation._channelbag(fr, "OBJECT")
    n = 0
    for path, rows in zip(PATHS, (euler, shift)):
        if np.abs(rows - rows[0]).max() < 1e-9 and np.abs(rows[0] - np.array(getattr(fr, path))).max() < 1e-9:
            continue
        for i in range(3):
            keys = _thin(rows[:, i])
            animation._write(cb, path, i, keys)
            n += len(keys)
    return n


def _thin(v: np.ndarray, eps: float = 1e-9) -> list:
    """A key per frame; frames between two equal ones left out."""
    same = np.abs(np.diff(v)) <= eps
    keep = ~(np.r_[False, same] & np.r_[same, False])
    keep[0] = keep[-1] = True
    return [(int(i) + 1, float(v[i]), "LINEAR", "AUTO") for i in np.nonzero(keep)[0]]


def _rest(fr) -> tuple:
    """The frame's own (delta location, delta turn): where it stands while its load hangs straight."""
    was = list(fr[WAS]) if WAS in fr else [0.0] * 6
    return tuple(was[:3]), tuple(was[3:6])


def after_clear(scene) -> None:
    """Stop, or the next Build: every load hangs straight."""
    for j in scene.fresing.joints:
        f = j.frame
        if f is not None and WAS in f:
            was = _rest(f)
            mode = MODES[int(f[WAS][6])]
            if f.rotation_mode != mode:
                f.rotation_mode = mode
            f.delta_location, f.delta_rotation_euler = was
            del f[WAS]
    if MOTION_KEY in scene:
        del scene[MOTION_KEY]


def again(scene, frames: int) -> None:
    """The swing worked out once more in the same Build: a vessel moves otherwise now (task 0839b)."""
    from . import machining
    frs = [j.frame for j in scene.fresing.joints if j.frame is not None and WAS in j.frame]
    if not frs:
        return
    for fr in frs:                      # (the pass through the frames must not see the first swing)
        cb = _bag(fr)
        for fc in machining._fcurves(fr):
            if cb is not None and fc.data_path in PATHS:
                cb.fcurves.remove(fc)
    after_clear(scene)
    bake(scene, frames)


def _bag(ob):
    from . import animation
    return animation._channelbag(ob, "OBJECT") if ob.animation_data is not None and ob.animation_data.action else None


def motion_changed(scene) -> None:
    """The vessel moves differently since the Build: a load on her crane still swings for the old motion. Its swing goes
    with the keys, so 6 Animation asks for Build & play."""
    from . import animation, vessel_motion
    if animation._BAKING[0] or not scene.fresing.anim_baked or MOTION_KEY not in scene:
        return
    if vessel_motion.moved_since(scene, MOTION_KEY, seabed=False) and not scene.get(animation.STALE):
        scene[animation.STALE] = True


@contextmanager
def straight(scene):
    """The loads hang straight for a moment while built: what reads a hook to store something with it (hang, set down,
    a reeved rope, the 3D page's sliders) must not store the swing of the frame shown."""
    lean = {}
    for j in scene.fresing.joints:
        fr = j.frame
        if fr is not None and WAS in fr and any(c.data_path in PATHS and not c.mute for c in _curves(fr)):
            lean[fr.name] = (tuple(fr.delta_location), tuple(fr.delta_rotation_euler))

    def show(straight_now: bool) -> None:
        for name, (at, turn) in lean.items():
            fr = bpy.data.objects.get(name)
            if fr is None or WAS not in fr:         # (what ran inside took the animation off: it hangs straight already)
                continue
            for c in _curves(fr):
                if c.data_path in PATHS:
                    c.mute = straight_now
            fr.delta_location, fr.delta_rotation_euler = _rest(fr) if straight_now else (at, turn)
        if lean:
            bpy.context.view_layer.update()
    from . import winch_sea
    with winch_sea.slack(scene) as winches:       # (task 0858d: nor the rope a winch pays out against the waves)
        try:
            show(True)
            yield bool(lean) or winches
        finally:
            show(False)


def hangs_straight(fn):
    """For a function (scene, …) that stores places read from a crane's hook: it sees the load hang straight."""
    @wraps(fn)
    def run(scene, *args, **kw):
        with straight(scene):
            return fn(scene, *args, **kw)
    return run
