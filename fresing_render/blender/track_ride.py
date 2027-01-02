"""A heavy machine on track sets (task 0868a): sets of tracks that hang on the frame at a pivot and tilt with the ground.

``core/track_sets.py`` holds the machine's text (which sets, their pivots, how far they tilt), ``core/track_ride.py`` lays
it on the ground. This module reads the model, makes the joints, moves the machine by hand ("Try it") and rides at Build.

* **The machine** = ``top``: the one object that holds the frame and every set. **What carries it** (``body``) is ``top``,
  or the motion of the user's own joint that moves the frame and the sets together (its name: the text's ``on``).
* **Joints** (tag ``motion["fr_tset"] = "<uid>:<key>"``): per set ``s0.lift`` (slide along the frame's up, + = up),
  ``s0.tilt`` (+ = the front goes up), ``s0.side`` (+ = the left goes up; none when the side tilt is 0) and per track of
  4 Motion > Tracks and belts ``s0.t1.run`` (metres, + = forward), which that track Follows.
* **Build** – a machine that goes along a path (``drive.PLACES``, ``drive.BAKE_HOOKS["*"]``) or on a joint of its own
  (``bake_joints``): its place, the sets' tilts and the tracks' runs get a key at every frame. Nothing runs in Python while
  it plays.
* **The ground** is what 4 Motion > Drive along a path sees (terrain, floors, ramps, parts of other models). ``GROUNDS``:
  another module's ground first (the live ground of 0861b).

What other tasks may use: ``tasks/0868/TRACKSET-API.md``.
"""

from __future__ import annotations

import copy
import json
import math
import uuid

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import track_ride as T
from ..core import track_sets as S
from ..core.words import plural
from . import build, joints, logic, track_chain
from . import vehicle_rig as VR
from .vehicle_rig import _name, _uid, parts_below

TAG = "fr_tset"                 # on a joint's motion: "<uid>:<key>"
SEAT = "fr_tset_seat"           # on a joint of the user's (a wheel) that rides on a set now: what it sat on before
OLD = "fr_tset_old"             # on a track's run joint: what the track followed before, as JSON
MOVED = "fr_tset_moved"         # on a joint's motion while an animation is built: its place is keyed
HEAD = 0.6                      # m over the machine's own height a look at the ground starts at least
MOST = 6000
SMALL = 1.0                     # m: a thing on the ground less wide than this is looked at finely
GROUNDS: list = []              # [fn(scene, rig) -> cast(xy (m, 2), z (m,)) -> heights, or None]
RIDES: dict = {}                # drive or joint name -> (rig uid, Ride): the last Build's, for tests and the panel
STATS: dict = {}
TOP_GONE = "The machine is no longer in the model"


# ------------------------------------------------------------------------------------------------ the list

def rigs(scene):
    return scene.fresing.track_rides


def active(scene):
    s = scene.fresing
    return s.track_rides[s.track_rides_index] if 0 <= s.track_rides_index < len(s.track_rides) else None


def by_uid(scene, uid: str):
    return next((r for r in rigs(scene) if r.uid == uid), None)


def of_top(scene, top):
    return next((r for r in rigs(scene) if r.top is not None and r.top == top), None)


def _load(text: str) -> dict:
    try:
        d = json.loads(text) if text else {}
    except ValueError:
        d = {}
    return {**S.empty(), **d} if isinstance(d, dict) and not S.problems({**S.empty(), **d}) else S.empty()


def _text(spec: dict) -> str:
    return json.dumps(spec, separators=(",", ":"))


def draft(rig) -> dict:
    """What the Set-up window shows (a new dict every time)."""
    return _load(rig.data)


def spec(rig) -> dict:
    """What the joints were made from; before Set it up: the draft."""
    return _load(rig.made or rig.data)


def write(rig, sp: dict) -> None:
    rig.data = _text(sp)
    n = len(sp["sets"])
    while len(rig.sets) < n:
        rig.sets.add()
    while len(rig.sets) > n:
        rig.sets.remove(len(rig.sets) - 1)
    rig.sets_index = max(0, min(rig.sets_index, n - 1))


def is_made(rig) -> bool:
    return bool(rig.made)


def is_stale(rig) -> bool:
    return bool(rig.made) and _load(rig.made) != _load(rig.data)


def joints_of(scene, rig) -> dict:
    """{key: joint} of this machine."""
    out, head = {}, rig.uid + ":"
    for j in scene.fresing.joints:
        t = j.motion.get(TAG) if j.motion is not None else None
        if t and str(t).startswith(head):
            out[str(t)[len(head):]] = j
    return out


def frame(sp: dict) -> np.ndarray:
    """4 x 4: machine coordinates -> those of ``body``."""
    f = sp.get("frame")
    return np.array(f, float).reshape(4, 4) if f else np.eye(4)


def body(scene, rig, sp: dict | None = None):
    """The object that carries the machine: ``top``, or the motion of the user's joint named in its text."""
    on = (sp or spec(rig)).get("on") or ""
    j = joints.find(scene, on) if on else None
    return j.motion if j is not None and j.motion is not None else rig.top


def place_now(scene, rig, sp: dict | None = None) -> np.ndarray:
    """4 x 4: machine coordinates -> world, where it stands now."""
    sp = sp or spec(rig)
    return np.array(logic.world(body(scene, rig, sp)), float) @ frame(sp)


def track_item(scene, key: str):
    if not key:
        return None
    from . import tracks
    return next((t for t in tracks.items(scene) if tracks.key_of(t) == key), None)


# ------------------------------------------------------------------------------------------------ reading the model

def _above(ob, top) -> list:
    """The sub-assemblies above ``ob`` and below ``top``, the nearest first."""
    out, p = [], build.logical_parent(ob)
    while p is not None and p != top:
        out.append(p)
        p = build.logical_parent(p)
    return out


def _verts(ob) -> np.ndarray:
    n = len(ob.data.vertices)
    co = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(float)


class _Model:
    """The parts below ``top`` in the CAD pose, the model's own up straight up (``at``): nothing in the scene is touched."""

    def __init__(self, scene, top):
        from .auto_joints import _cad_world
        self.scene, self.top = scene, top
        self.obs = parts_below(top, scene)
        if not self.obs:
            raise RuntimeError(f"'{_name(top)}' holds no parts")
        if len(self.obs) > MOST:
            raise RuntimeError(f"'{_name(top)}' holds {len(self.obs):,} parts: click the machine's own sub-assembly")
        self.memo: dict = {}
        self.cad = _cad_world
        self.L = VR._level_turn(top, self.memo)
        self.by = {_uid(o): o for o in self.obs}
        self._pts: dict = {}

    def at(self, ob) -> np.ndarray:
        return self.L @ np.array(self.cad(ob, self.memo), float)

    def points(self, ob) -> np.ndarray:
        if ob.name not in self._pts:
            W = self.at(ob)
            self._pts[ob.name] = _verts(ob) @ W[:3, :3].T + W[:3, 3]
        return self._pts[ob.name]

    def cloud(self, keys) -> np.ndarray:
        got = [self.points(self.by[k]) for k in keys if k in self.by]
        return np.concatenate(got) if got else np.zeros((0, 3))

    def carried_by(self, j) -> np.ndarray:
        """The levelled place of a joint's motion in the CAD pose (rigid with what it moves)."""
        m = next(iter(joints.members(j)), None)
        if m is None:
            raise RuntimeError(f"Joint '{j.name}' moves nothing")
        return self.at(m) @ np.linalg.inv(np.array(logic.world(m), float)) @ np.array(logic.world(j.motion), float)


def _tracks_below(scene, top) -> list:
    """The tracks of 4 Motion > Tracks and belts whose first wheel, or the block they stand for, belongs to this object."""
    from . import tracks
    tree = {o.name for o in parts_below(top, scene)}
    out = []
    for t in tracks.items(scene):
        ob = t.wheels[0].part if len(t.wheels) else t.make.block
        if ob is not None and ob.name in tree and not (t.make.on and t.make.what != "TRACK"):       # (no digging chain)
            out.append(t)
    return out


def _track_cloud(model, item) -> tuple:
    """([ids of the parts a track moves], its points in the levelled model, the set as drawn). A track the app made (task
    0868b) has no links in the model: its own drawing says where they are."""
    from . import chain_make, tracks
    keys = [_uid(o) for o in tracks.parts_of(model.scene, item)]
    if not chain_make.is_made(item):
        return keys, model.cloud(keys)
    if not tracks._alive(model.scene, item.run) or item.carrier is None:
        return keys, np.zeros((0, 3))
    W = track_chain._carrier_at(model.scene, model, item) @ np.array(chain_make._state(item)["frame"], float).reshape(4, 4)
    return keys, _verts(item.run) @ W[:3, :3].T + W[:3, 3]


def _joint_above(scene, ob):
    """The nearest joint of the user's that moves this object (itself or something above it), or None."""
    p = ob
    while p is not None:
        j = joints.joint_of_object(scene, p)
        if j is not None and not (j.motion is not None and TAG in j.motion):
            return j
        if j is not None:
            return None
        p = build.logical_parent(p)
    return None


def _covers(scene, j) -> set:
    from .own_chain import parts_below as below
    return {_uid(o) for o in below(joints.members(j))}


def _axes(model, forward=None, pts=None) -> np.ndarray:
    """(3, 3) as rows: forward, left, up of the machine in the levelled model. Forward runs along the tracks; which end is
    the front cannot be read: the way that points along the model's own axes (``forward`` = the way to take)."""
    q = np.zeros((2, 2))
    for p in pts:
        d = p[:, :2] - p[:, :2].mean(0)
        c = d.T @ d
        q += c / max(np.trace(c), 1e-12)
    w, v = np.linalg.eigh(q)
    f = np.array([*v[:, 1], 0.0])
    R = model.at(model.top)[:3, :3]
    own = [R[:, k] / max(np.linalg.norm(R[:, k]), 1e-12) for k in range(3)]
    own = [np.array([a[0], a[1], 0.0]) / max(np.linalg.norm(a[:2]), 1e-12) for a in own if np.linalg.norm(a[:2]) > 0.9]
    if own:
        near = max(own, key=lambda a: abs(a @ f))
        if abs(near @ f) > math.cos(math.radians(2.0)):         # drawn along the model's axes: exactly so
            f = near * math.copysign(1.0, near @ f)
        if f @ near < 0:
            f = -f
    if forward is not None and f @ np.asarray(forward, float) < 0:
        f = -f
    return np.stack([f, np.cross([0.0, 0.0, 1.0], f), [0.0, 0.0, 1.0]])


def _frame_of(model, sp: dict, F: np.ndarray, origin) -> None:
    """Write ``frame``: rows ``F`` and ``origin`` (levelled) into what carries the machine."""
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = F.T, origin
    j = joints.find(model.scene, sp["on"]) if sp.get("on") else None
    B = model.carried_by(j) if j is not None else model.at(model.top)
    sp["frame"] = [float(v) for v in (np.linalg.inv(B) @ M).ravel()]


def _levelled(model, sp: dict) -> np.ndarray:
    """4 x 4: machine coordinates -> the levelled model."""
    j = joints.find(model.scene, sp["on"]) if sp.get("on") else None
    return (model.carried_by(j) if j is not None else model.at(model.top)) @ frame(sp)


def _local(model, sp: dict, pts: np.ndarray) -> np.ndarray:
    M = np.linalg.inv(_levelled(model, sp))
    return pts @ M[:3, :3].T + M[:3, 3]


def _pin(model, sp: dict, s: dict):
    """The pivot's pin: a round face across the machine that a part of the set and one outside it share – or a pin in the
    middle of an upright slot, in which the set goes up and down –, the nearest to the middle of the set. None when there is
    none."""
    from .auto_joints import shape_of
    M = np.linalg.inv(_levelled(model, sp))
    mine, x0 = set(s["parts"]), S.box_of(s)
    mid = S.middle(s)
    runs = {k for t in s["tracks"] for k in t["parts"]}
    half = max(x0[1] - x0[0], 0.2) / 2
    seen: dict = {}

    def axes(ob):
        me = ob.data
        if me.name not in seen:
            a = shape_of(me).axes
            seen[me.name] = np.zeros((0, 7)) if a is None else np.asarray(a, float).reshape(-1, 7)
        a = seen[me.name]
        if not len(a):
            return []
        W = M @ model.at(ob)
        p, d = a[:, :3] @ W[:3, :3].T + W[:3, 3], a[:, 3:6] @ W[:3, :3].T
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        across = np.abs(d[:, 1]) > math.cos(math.radians(2.0))
        near = np.abs(p[:, 0] - mid[0]) < 1.2 * half
        c = np.array(ob.bound_box, float) @ W[:3, :3].T + W[:3, 3]
        lo, hi = c[:, 1].min(), c[:, 1].max()
        near &= (lo < x0[3] + half) and (hi > x0[2] - half)
        return [(p[i, 0], p[i, 2], (lo + hi) / 2) for i in np.flatnonzero(across & near)]

    def slots(a):
        """The middles of upright slots: two round ends straight above each other."""
        if len(a) > 40:
            return []
        return [(p[0], (p[1] + q[1]) / 2, p[2]) for i, p in enumerate(a) for q in a[i + 1:]
                if abs(p[0] - q[0]) < 0.002 and 0.01 < abs(p[1] - q[1]) < 0.8]

    inside = [axes(model.by[k]) for k in s["parts"] if k in model.by and k not in runs]
    inside = [q for a in inside for q in a + slots(a)]
    if not inside:
        return None
    outside = [q for ob in model.obs if _uid(ob) not in mine for q in axes(ob)]
    both = [a for a in inside if any(math.hypot(a[0] - b[0], a[1] - b[1]) < 0.002 for b in outside)]
    if not both:
        return None
    x, z, _y = min(both, key=lambda a: (abs(a[0] - mid[0]), -a[1]))
    return [round(float(x), 5), round(float(mid[1]), 5), round(float(z), 5)]


def _place_pivot(model, sp: dict, s: dict) -> None:
    got = _pin(model, sp, s)
    if got is not None:
        s["pivot"], s["from"] = got, "pin"
        return
    x, y = S.middle(s)
    tops = [_local(model, sp, model.cloud(t["parts"]))[:, 2].max() for t in s["tracks"] if any(k in model.by for k in t["parts"])]
    s["pivot"], s["from"] = [round(float(x), 5), round(float(y), 5), round(float(max(tops, default=0.5)) * 0.6, 5)], "middle"


def _measure(model, sp: dict, tr: dict) -> dict | None:
    """A track's outline read from its parts (links and pads, or the block that stands for it)."""
    item = track_item(model.scene, tr.get("key", ""))
    pts = _local(model, sp, _track_cloud(model, item)[1] if item is not None else model.cloud(tr["parts"]))
    return S.track(tr["name"], pts, tr.get("key", ""), tr["parts"], block=item is None)


def _ground_it(model, sp: dict) -> None:
    """z = 0 at the lowest track, the origin in the middle of them all: the frame, the outlines and pivots moved along."""
    boxes = [S.box_of(s) for s in sp["sets"] if s["tracks"]]
    if not boxes:
        return
    b = np.array(boxes)
    low = min(z for s in sp["sets"] for t in s["tracks"] for _x, z in t["shape"])
    d = np.array([(b[:, 0].min() + b[:, 1].max()) / 2, (b[:, 2].min() + b[:, 3].max()) / 2, low])
    M = np.eye(4)
    M[:3, 3] = d
    sp["frame"] = [float(v) for v in (frame(sp) @ M).ravel()]
    for s in sp["sets"]:
        s["pivot"] = [round(float(a - c), 5) for a, c in zip(s["pivot"], d)]
        for t in s["tracks"]:
            t["y"] = round(t["y"] - float(d[1]), 5)
            t["shape"] = [[round(x - float(d[0]), 5), round(z - float(d[2]), 5)] for x, z in t["shape"]]


def _whole(model, keys: set) -> list:
    """The fewest objects of the model that hold exactly these parts: whole sub-assemblies where all of one is in it."""
    out, done = [], set()
    memo: dict = {}

    def full(ob):
        if ob.name not in memo:
            under = parts_below(ob, model.scene)
            memo[ob.name] = bool(under) and all(_uid(o) in keys for o in under)
        return memo[ob.name]
    for k in sorted(keys):
        ob = model.by.get(k)
        if ob is None:
            continue
        best = ob
        for up in _above(ob, model.top):
            if not full(up):
                break
            best = up
        if best.name not in done:
            done.add(best.name)
            out.append(best)
    return out


# ------------------------------------------------------------------------------------------------ the Set-up window's steps

def unique_name(scene, base: str, skip=None) -> str:
    names = {r.name for r in rigs(scene) if skip is None or r != skip}
    n, out = 2, base
    while out in names:
        out, n = f"{base} {n}", n + 1
    return out


def _add(scene, top, name: str = ""):
    s = scene.fresing
    rig = s.track_rides.add()
    rig.uid = uuid.uuid4().hex[:10]
    rig["name"] = unique_name(scene, name or _name(top), skip=rig)
    rig.top, rig.top_uid = top, _uid(top)
    s.track_rides_index = len(s.track_rides) - 1
    return rig


def pick_frame(scene, objs: list):
    """Step 1: the clicked part belongs to the machine's frame. The machine is the smallest sub-assembly above it with two
    tracks or more (else the whole model); its sets are looked for at once. One that is set up already is shown again."""
    obs = [o for o in objs if o is not None and o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if not obs:
        raise RuntimeError("Click a part of the machine's frame in the main window first")
    ob = obs[0]
    ups, p = [], ob if ob.type != "MESH" else build.logical_parent(ob) or ob
    while p is not None:
        ups.append(p)
        p = build.logical_parent(p)
    for p in ups:
        had = of_top(scene, p)
        if had is not None and is_made(had):
            scene.fresing.track_rides_index = list(rigs(scene)).index(had)
            return had
    top = next((p for p in ups if len(_tracks_below(scene, p)) >= 2), ups[-1])
    held = _uid(ob) if ob.type == "MESH" else ""
    rig = active(scene)
    if rig is None or is_made(rig):
        rig = _add(scene, top)
    else:
        rig.top, rig.top_uid = top, _uid(top)
        rig["name"] = unique_name(scene, _name(top), skip=rig)
    try:
        find(scene, rig, held=held)
    except RuntimeError:
        write(rig, S.empty())
        raise
    return rig


def _on_joint(scene, model, sp: dict, held: str) -> str:
    """The user's joint that moves the frame and the sets together although the machine itself stands: its name, or ""."""
    ob = model.by.get(held)
    if ob is None:
        return ""
    j = _joint_above(scene, ob)
    if j is None or not joints.members(j):
        return ""
    moved = _covers(scene, j)
    if set(model.by) <= moved and any(_is_above(m, model.top) for m in joints.members(j)):
        return ""                                               # it moves the whole machine: the machine is what carries
    return j.name if S.all_parts(sp) <= moved else ""


def _is_above(ob, top) -> bool:
    p = top
    while p is not None:
        if p == ob:
            return True
        p = build.logical_parent(p)
    return False


def find(scene, rig, held: str | None = None, forward=None) -> None:
    """Look for the sets anew: from the tracks of 4 Motion > Tracks and belts below the machine. What was typed for a set
    that has the same parts is kept."""
    from . import tracks
    if rig.top is None:
        raise RuntimeError(TOP_GONE)
    old = draft(rig)
    held = old.get("held", "") if held is None else held
    model = _Model(scene, rig.top)
    items = _tracks_below(scene, rig.top)
    sp = S.empty()
    sp["held"] = held
    if items:
        found = []
        for it in items:
            found.append((it, *_track_cloud(model, it)))
        found = [f for f in found if len(f[2])]
        F = _axes(model, forward, [p for _i, _k, p in found])
        _frame_of(model, sp, F, np.zeros(3))
        M = np.linalg.inv(_levelled(model, sp))
        rows = []
        for it, keys, pts in found:
            t = S.track(it.name, pts @ M[:3, :3].T + M[:3, 3], tracks.key_of(it),
                        keys + [_uid(w.part) for w in it.wheels if w.part is not None])
            if t is not None:
                rows.append((it, t))
        ups = [[o.name for o in _above(model.by[t["parts"][0]], rig.top)] for _it, t in rows]
        part = model.by.get(held)
        above = [o.name for o in _above(part, rig.top)] if part is not None else []
        boxes = [S.box_of({"tracks": [t]}) for _it, t in rows]
        for asm, idx in S.group(ups, above, boxes):
            ts = [rows[i][1] for i in idx]
            home = scene.objects.get(asm) if asm else None
            keys = [_uid(o) for o in parts_below(home, scene)] if home is not None else []
            keys = list(dict.fromkeys(keys + [k for t in ts for k in t["parts"]]))
            sp["sets"].append(_new_set(keys, ts))
    _finish(model, sp, old)
    write(rig, sp)


def _new_set(keys: list, ts: list) -> dict:
    return {"name": "Set", "parts": sorted(keys), "tracks": ts, "pivot": [0.0, 0.0, 0.0], "from": "middle",
            "tilt": S.TILT, "side": S.SIDE}


def _finish(model, sp: dict, old: dict | None = None) -> None:
    sp["on"] = ""
    on = _on_joint(model.scene, model, sp, sp.get("held", ""))
    if on:
        M = _levelled(model, sp)
        sp["on"] = on
        _frame_of(model, sp, M[:3, :3].T, M[:3, 3])
    for s in sp["sets"]:
        if s.get("from") != "clicked":
            _place_pivot(model, sp, s)
    _ground_it(model, sp)
    S.tidy(sp)
    if old:
        S.carry(sp, old)
    if S.is_fast(sp) and not (old or {}).get("sets"):             # (found for the first time: what it looks like)
        sp["mode"] = S.FIXED


def _keys_of(scene, rig, objs: list) -> list:
    from .own_chain import parts_below as below
    mine = {_uid(o) for o in parts_below(rig.top, scene)}
    keys = [_uid(o) for o in below([o for o in objs if o is not None]) if _uid(o) in mine]
    if not keys:
        raise RuntimeError(f"Click parts of '{rig.name}' in the main window first")
    return list(dict.fromkeys(keys))


def add_set(scene, rig, objs: list) -> None:
    """The clicked parts are a set: its tracks are the ones of 4 Motion > Tracks and belts among them, else one block that
    stands for a track per clicked thing."""
    from . import tracks
    if rig.top is None:
        raise RuntimeError(TOP_GONE)
    sp = draft(rig)
    keys = _keys_of(scene, rig, objs)
    taken = {k: s["name"] for s in sp["sets"] for k in s["parts"]}
    hit = next((taken[k] for k in keys if k in taken), None)
    if hit is not None:
        raise RuntimeError(f"These parts belong to '{hit}' already: remove that set first")
    model = _Model(scene, rig.top)
    items = [t for t in _tracks_below(scene, rig.top)
             if {_uid(o) for o in [*tracks.parts_of(scene, t), *(tracks.wheel_parts(scene, t) if t.make.on else ())]} & set(keys)]
    blocks: list = []
    if not items:
        # Select hierarchy also selects each link below the clicked track.
        selected = set(objs) - {None}
        for ob in dict.fromkeys(objs):
            if ob is None:
                continue
            parent = build.logical_parent(ob)
            while parent is not None and parent not in selected:
                parent = build.logical_parent(parent)
            if parent is not None:
                continue
            own = _keys_of(scene, rig, [ob])
            if own:
                blocks.append((_name(ob), own))
    clouds = [_track_cloud(model, t)[1] for t in items] or \
        [model.cloud(k) for _n, k in blocks]
    if not sp.get("frame"):
        _frame_of(model, sp, _axes(model, None, clouds), np.zeros(3))
    ts = []
    for it in items:
        ks = [_uid(o) for o in tracks.parts_of(scene, it)]
        ks += [_uid(w.part) for w in it.wheels if w.part is not None]
        ts.append(_measure(model, sp, {"name": it.name, "key": tracks.key_of(it), "parts": ks}))
        keys = list(dict.fromkeys(keys + ks))
    for name, ks in blocks:
        ts.append(_measure(model, sp, {"name": name, "key": "", "parts": ks}))
    ts = [t for t in ts if t is not None]
    if not ts:
        raise RuntimeError("These parts have no length to stand on")
    if blocks:                                                   # only what reaches the ground carries
        low = min(min(z for _x, z in t["shape"]) for t in ts)
        ts = [t for t in ts if min(z for _x, z in t["shape"]) < low + 0.05]
    sp["sets"].append(_new_set(keys, ts))
    _finish(model, sp, copy.deepcopy(sp))
    write(rig, sp)


def drop_set(rig, i: int) -> None:
    sp = draft(rig)
    if 0 <= i < len(sp["sets"]):
        sp["sets"].pop(i)
        S.tidy(sp)
        write(rig, sp)


def turn_round(scene, rig) -> None:
    """The front is at the other end: every number turned by half a turn."""
    sp = draft(rig)
    M = np.diag([-1.0, -1.0, 1.0, 1.0])
    sp["frame"] = [float(v) for v in (frame(sp) @ M).ravel()]
    for s in sp["sets"]:
        s["pivot"] = [-s["pivot"][0], -s["pivot"][1], s["pivot"][2]]
        for t in s["tracks"]:
            t["y"], t["shape"] = -t["y"], [[-x, z] for x, z in reversed(t["shape"])]
    S.tidy(sp)
    write(rig, sp)


def set_pivot(scene, rig, i: int, objs: list) -> None:
    """The clicked part is the pivot of this set: the middle of its round face across the machine, else its own middle."""
    from .auto_joints import shape_of
    sp = draft(rig)
    if not 0 <= i < len(sp["sets"]):
        return
    s = sp["sets"][i]
    model = _Model(scene, rig.top)
    ob = next((model.by[k] for k in _keys_of(scene, rig, objs)), None)
    M = np.linalg.inv(_levelled(model, sp))
    p = _local(model, sp, model.points(ob))
    at = (p.min(0) + p.max(0)) / 2
    a = shape_of(ob.data).axes
    if a is not None and len(a):
        a = np.asarray(a, float).reshape(-1, 7)
        W = M @ model.at(ob)
        q, d = a[:, :3] @ W[:3, :3].T + W[:3, 3], a[:, 3:6] @ W[:3, :3].T
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        k = np.flatnonzero(np.abs(d[:, 1]) > math.cos(math.radians(5.0)))
        if len(k):
            mid = S.middle(s)[0]
            b = q[k[int(np.argmin(np.abs(q[k, 0] - mid)))]]
            at = np.array([b[0], at[1], b[2]])
    x0, x1, y0, y1 = S.box_of(s)
    if not y0 <= at[1] <= y1:                                    # a pin at its side: the set hangs at its middle line
        at[1] = (y0 + y1) / 2
    s["pivot"], s["from"] = [round(float(v), 5) for v in at], "clicked"
    write(rig, sp)


def clear_pivot(scene, rig, i: int) -> None:
    """The pivot the app finds by itself again."""
    sp = draft(rig)
    if 0 <= i < len(sp["sets"]):
        _place_pivot(_Model(scene, rig.top), sp, sp["sets"][i])
        write(rig, sp)


def row_of(item) -> tuple:
    """(rig, number) of a row of ``rig.sets``."""
    from . import item_path
    path = item_path.path_of(item)                               # fresing.track_rides[0].sets[1]
    a, b = path.split("track_rides[", 1)[1].split("].sets[", 1)
    return item.id_data.fresing.track_rides[int(a)], int(b.rstrip("]"))


def row_get(item, what: str):
    rig, i = row_of(item)
    ss = draft(rig)["sets"]
    if what in TENS_ROW:
        t = S.tens_of(ss[i] if i < len(ss) else {})
        return bool(t["on"]) if what == "tens" else float(t[TENS_ROW[what]])
    if i >= len(ss):
        return "" if what == "name" else 0.0
    return ss[i]["name"] if what == "name" else float(ss[i].get(what, S.TILT if what == "tilt" else S.SIDE))


TENS_ROW = {"tens": "on", "tens_stroke": "stroke", "tens_push": "push"}


def row_set(item, what: str, value) -> None:
    rig, i = row_of(item)
    sp = draft(rig)
    if i >= len(sp["sets"]):
        return
    s = sp["sets"][i]
    if what == "name":
        value = str(value).strip()
        if not value:
            return
        taken, base, n = {q["name"] for k, q in enumerate(sp["sets"]) if k != i}, value, 2
        while value in taken:
            value, n = f"{base} {n}", n + 1
        s["name"], s["typed"] = value, True
    elif what in TENS_ROW:
        s["tens"] = {**S.tens_of(s), TENS_ROW[what]: bool(value) if what == "tens" else float(value)}
    else:
        s[what] = float(value)
    write(rig, sp)


def same_for_all(rig, i: int) -> None:
    """This set's tilts for every set."""
    sp = draft(rig)
    if 0 <= i < len(sp["sets"]):
        for s in sp["sets"]:
            s["tilt"], s["side"] = sp["sets"][i]["tilt"], sp["sets"][i]["side"]
        write(rig, sp)


def same_tension(rig, i: int) -> None:
    """This set's tensioner for every set: on, stroke and push (the clicked parts stay each set's own)."""
    sp = draft(rig)
    if 0 <= i < len(sp["sets"]):
        t = S.tens_of(sp["sets"][i])
        for s in sp["sets"]:
            s["tens"] = {**S.tens_of(s), **{k: t[k] for k in ("on", "stroke", "push")}}
        write(rig, sp)


def tension_parts(scene, rig, what: str, objs: list) -> str:
    """The clicked parts are the sets' ``what`` ("wheels" | "rods" | "barrels"), each for the set it lies nearest to; that set's
    tensioner is ticked. RuntimeError in words; what was done, in words."""
    from . import tracks
    sp = draft(rig)
    keys = list(dict.fromkeys(k for o in objs for k in _keys_of(scene, rig, [o])))
    if not keys:
        raise RuntimeError("Click the parts in the main window first")
    if not sp["sets"]:
        raise RuntimeError("There are no sets yet: step 2")
    got: dict = {}
    if what == "wheels":
        for n, s in enumerate(sp["sets"]):
            for t in s["tracks"]:
                item = track_item(scene, t.get("key", ""))
                mine = [w for w in item.wheels if w.part is not None and _uid(w.part) in keys] if item is not None else []
                if not mine:
                    continue
                k = track_chain.driver(scene, item)
                for w in mine:
                    if k is not None and item.wheels[k] == w:
                        raise RuntimeError(f"'{w.name}' drives '{item.name}': the wheel at the other end is the one that slides")
                    if not w.wrapped:
                        raise RuntimeError(f"'{w.name}' is a roller: click the wheel at the end of the track")
                if len(mine) > 1:
                    raise RuntimeError(f"Both ends of '{item.name}' are clicked: click only the wheel that slides")
                w = mine[0]
                got.setdefault(n, []).append(_uid(w.part))
        if not got:
            raise RuntimeError("That is no wheel of a track: click the end wheel that slides")
    else:
        model = _Model(scene, rig.top)
        M = np.linalg.inv(_levelled(model, sp))
        turning = {_uid(w.part) for t in tracks.items(scene) for w in t.wheels if w.part is not None}
        links = {_uid(o) for t in tracks.items(scene) for o in tracks.parts_of(scene, t)}
        long = max(S.box_of(s)[1] - S.box_of(s)[0] for s in sp["sets"] if s["tracks"])
        for k in keys:
            ob = model.by.get(k)
            if ob is None:
                continue
            name = ob.get(build.PROP_NAME, ob.name)
            if k in turning or k in links:                          # (neither slides on its own nor stays)
                raise RuntimeError(f"'{name}' is a {'wheel' if k in turning else 'link'} of a track: click the fork and the rod of the "
                                   "cylinder" if what == "rods" else f"'{name}' is a {'wheel' if k in turning else 'link'} of a track: "
                                   "click the barrel of the cylinder")
            if what == "rods":
                x = (np.array([list(v) + [1.0] for v in ob.bound_box]) @ (M @ model.at(ob)).T)[:, 0]
                if np.ptp(x) > 0.5 * long:
                    raise RuntimeError(f"'{name}' is longer than half the track: a fork or a rod is shorter")
            W = M @ model.at(ob)
            c = W[:3, :3] @ np.mean([list(v) for v in ob.bound_box], 0) + W[:3, 3]

            def far(n, c=c):
                x0, x1, _a, _b = S.box_of(sp["sets"][n])
                return min(math.hypot(max(x0 - c[0], c[0] - x1, 0.0), c[1] - t["y"]) for t in sp["sets"][n]["tracks"])
            n = min((n for n, s in enumerate(sp["sets"]) if s["tracks"]), key=far)
            got.setdefault(n, []).append(k)
    for n, mine in got.items():
        t = S.tens_of(sp["sets"][n])
        t["on"], t[what] = True, mine
        for other in ("rods", "barrels"):                        # (a part either slides or stays)
            if other != what and what != "wheels":
                t[other] = [k for k in t[other] if k not in mine]
        sp["sets"][n]["tens"] = t
    write(rig, sp)
    return ", ".join(sp["sets"][n]["name"] for n in sorted(got))


def clear_tension_parts(rig, what: str) -> None:
    sp = draft(rig)
    for s in sp["sets"]:
        if s.get("tens"):
            s["tens"] = {**S.tens_of(s), what: []}
    write(rig, sp)


MODES = (S.PLANE, S.LEVEL, S.FIXED)              # as the enum counts them


def level_get(rig) -> int:
    mode = draft(rig).get("mode")
    return MODES.index(mode) if mode in MODES else 0


def level_set(rig, value: int) -> None:
    sp = draft(rig)
    was = sp["mode"]
    sp["mode"] = MODES[value]
    if was != sp["mode"] and abs(sp["stroke"] - S.STROKE[was]) < 1e-6:
        sp["stroke"] = S.STROKE[sp["mode"]]
    write(rig, sp)


def stroke_get(rig) -> float:
    return float(draft(rig)["stroke"])


def stroke_set(rig, value: float) -> None:
    sp = draft(rig)
    sp["stroke"] = max(float(value), 0.0)
    write(rig, sp)


def notes(scene, rig) -> list:
    """The Check: ``core.track_sets.check`` + what the scene says."""
    from . import tracks
    if rig.top is None:
        return [S.Note(TOP_GONE, True)]
    sp = draft(rig)
    out = S.check(sp)
    here = {_uid(o) for o in parts_below(rig.top, scene)}
    lost = S.all_parts(sp) - here
    if lost:
        out.append(S.Note(f"{plural(len(lost), 'part')} of the sets {'is' if len(lost) == 1 else 'are'} no longer in the "
                          "model: press Find the sets again", True))
    for r in rigs(scene):
        if r != rig and r.top is not None and is_made(r) and build.model_root_of(r.top) == build.model_root_of(rig.top) \
                and S.all_parts(spec(r)) & S.all_parts(sp):
            out.append(S.Note(f"'{r.name}' already has these tracks: change that one, or remove its set-up first", True))
    for vr in scene.fresing.vehicle_rigs:
        if vr.top is not None and vr.top == rig.top and vr.made:
            out.append(S.Note(f"Vehicle '{vr.name}' already drives on wheels: remove its set-up first", True))
    for s in sp["sets"]:
        if not any(t.get("key") for t in s["tracks"]) and s["tracks"]:
            out.append(S.Note(f"'{s['name']}' stands on {plural(len(s['tracks']), 'plain part')}: it tilts, but no links run. "
                              "Add its links in 4 Motion > Tracks and belts to see them run"))
        if s.get("from") == "middle" and sp.get("mode") != S.FIXED:
            out.append(S.Note(f"No pin was found for '{s['name']}': its pivot lies in the middle of its tracks. Click the pin "
                              "in step 3 when it is elsewhere"))
        for t in s["tracks"]:
            item = track_item(scene, t.get("key", ""))
            if item is not None and (tracks.status(scene, item)[1] == "ERROR"
                                     or any(w.joint and joints.find(scene, w.joint) is None for w in item.wheels)):
                out.append(S.Note(f"Track '{item.name}' lost the joint of a wheel or its loop: remove it in 4 Motion > Tracks "
                                  "and belts, add it again, then Find the sets again", True))
    if not any(n.bad for n in out):
        out += [S.Note(*w) for w in track_chain.tension_words(scene, rig, sp)]
    for n in _taken_over(scene, rig, sp):
        out.append(S.Note(f"Joint '{n}' moves a whole set now: the machine's own joints take it over"))
    return out


def _sorted_joints(scene, rig, sp: dict, s: dict) -> tuple:
    """([joints of the user's that move only some parts of this set], [those that move all of it, but not the frame])."""
    some, whole = [], []
    mine = set(s["parts"])
    for j in scene.fresing.joints:
        if not joints.is_valid(j) or j.motion is None or TAG in j.motion or not joints.members(j):
            continue
        moved = _covers(scene, j)
        if not moved & mine or sp.get("held") in moved:
            continue
        if moved < mine:
            some.append(j.name)
        elif moved >= mine and not moved >= S.all_parts(sp):
            whole.append(j.name)
    return some, whole


def _taken_over(scene, rig, sp: dict) -> list:
    if sp.get("mode") == S.FIXED:
        return []
    return list(dict.fromkeys(n for s in sp["sets"] for n in _sorted_joints(scene, rig, sp, s)[1]))


# ------------------------------------------------------------------------------------------------ making the joints

def set_up(scene, rig):
    """Make the machine's joints from its draft; made before: made again, names kept. RuntimeError in words – then no half
    set-up stays."""
    from . import animation
    if rig.top is None:
        raise RuntimeError(TOP_GONE)
    sp = draft(rig)
    if not sp["sets"]:
        raise RuntimeError("There are no sets yet: step 2")
    bad = [n.text for n in notes(scene, rig) if n.bad]
    if bad:
        raise RuntimeError(bad[0])
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid, i = rig.uid, list(rigs(scene)).index(rig)
    old_names = {k: j.name for k, j in joints_of(scene, rig).items()}
    before = rig.made
    back_to_start(scene, rig)
    sp = _scaled(scene, rig, sp)
    if before or old_names:
        take_off(scene, rig, with_item=False)
        rig = rigs(scene)[i]
    try:
        _make(scene, i, sp, old_names)
    except Exception as exc:  # noqa: BLE001 - whatever stops it, no half set-up stays
        take_off(scene, by_uid(scene, uid), with_item=False)
        raise RuntimeError(f"The machine could not be set up: {exc}") from exc
    rig = rigs(scene)[i]
    write(rig, sp)
    rig.made = rig.data
    joints._update(scene)
    _follow(scene, rig)
    joints._update(scene)
    track_chain.draw_cylinders(scene, rig, sp)
    return rig


def _make(scene, i: int, sp: dict, old_names: dict) -> None:
    rig = rigs(scene)[i]
    uid, top, name = rig.uid, rig.top, rig.name
    model = _Model(scene, top)
    base = body(scene, rig, sp)
    if base is None:
        raise RuntimeError(TOP_GONE)
    jobs = []
    for s in sp["sets"]:
        some, _whole_ = _sorted_joints(scene, rig, sp, s)
        busy = {o.name for n in some for o in joints.members(joints.find(scene, n))}
        obs = [o for o in _whole(model, set(s["parts"])) if o.name not in busy]
        jobs.append((s, some, obs))
    touched = [top, *(o for _s, _n, obs in jobs for o in obs)]

    def new(key, kind, words, objs, at, axis, on, limits):
        j = joints.create(scene, kind, objs, at, axis, name=old_names.get(key) or f"{name} {words}", base=on, ref=on,
                          stack=False, allow_empty=True)
        if limits is None:
            joints._set_raw(j, use_limits=False)
        elif kind == "ROTATE":
            joints._set_raw(j, use_limits=True, rot_min=-limits, rot_max=limits)
        else:
            joints._set_raw(j, use_limits=True, slide_min=-limits, slide_max=limits)
        joints.apply_limits(j, 10.0, clamp=False)
        j.motion[TAG] = f"{uid}:{key}"
        return j.motion

    with joints._batch(scene, objs=touched):
        M = joints.world_of(scene, base) @ Matrix(frame(sp).tolist())
        R = M.to_3x3()
        x, y, z = ((R @ Vector(v)).normalized() for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
        for n, (s, some, obs) in enumerate(jobs):
            at = M @ Vector(s["pivot"])
            for k, t in enumerate(s["tracks"]):
                if track_item(scene, t.get("key", "")) is not None:
                    new(f"s{n}.t{k}.run", "SLIDE", f"{t['name']} run", [], at, x, base, None)
            if sp.get("mode") == S.FIXED:                        # no pivots: the parts stay where the frame has them
                continue
            lift = new(f"s{n}.lift", "SLIDE", f"{s['name']} up", [], at, z, base, float(sp["stroke"]))
            side = float(s.get("side", S.SIDE))
            tilt = new(f"s{n}.tilt", "ROTATE", f"{s['name']} tilt", [] if side > 0 else obs, at, -y, lift,
                       float(s.get("tilt", S.TILT)))
            last = new(f"s{n}.side", "ROTATE", f"{s['name']} side tilt", obs, at, x, tilt, side) if side > 0 else tilt
            held = {o.name for o in obs}
            for jn in some:                                      # a wheel of its own joint rides on the set
                j = joints.find(scene, jn)
                if joints.rides_on(scene, j) is not None and set(o.name for o in joints.moved_objects(scene, joints.rides_on(
                        scene, j))) <= {o.name for o in model.obs if _uid(o) in set(s["parts"])}:
                    continue                                     # it rides on another joint of the set
                p, on_it = j.frame.parent, False
                while p is not None and not on_it:
                    on_it, p = p.name in held or p == last, p.parent
                if not on_it:
                    j.motion[SEAT] = VR._seat_text(scene, j)
                    VR._reseat(scene, j, last)


def _follow(scene, rig) -> None:
    """Every track runs on its own run joint: + = forward. What it followed before is kept for Remove."""
    from . import tracks
    sp, js = spec(rig), joints_of(scene, rig)
    M = np.linalg.inv(place_now(scene, rig, sp))
    for n, s in enumerate(sp["sets"]):
        for k, t in enumerate(s["tracks"]):
            j, item = js.get(f"s{n}.t{k}.run"), track_item(scene, t.get("key", ""))
            if j is None or item is None:
                continue
            if OLD not in j.motion:
                j.motion[OLD] = json.dumps([item.drive, bool(item.reverse), bool(item.enabled)])
            if item.drive != j.name:
                item.drive = j.name
            else:                                                # the joint is a new one under the old name
                tracks.changed(scene, item)
            want = _backwards(scene, item, M)
            if want is not None and bool(item.reverse) != want:
                item.reverse = want


def _backwards(scene, item, M: np.ndarray):
    """Must the track run "the other way", so that + metres drive the machine forward? The links on the ground go to the
    back then. None when its loop cannot be read."""
    from . import tracks
    if tracks.loop_object(scene, item) is None or item.carrier is None:
        return None
    A = tracks.table_of(scene, item)[0]
    C = M @ np.array(logic.world(item.carrier), float)
    P = A @ C[:3, :3].T + C[:3, 3]
    d = np.roll(P, -1, 0) - P
    low = P[:, 2] < P[:, 2].min() + 0.02 * max(np.ptp(P[:, 2]), 1e-6)
    along = float(d[low, 0].sum()) * float(item.drive_flip or 1.0)
    return along > 0.0


def take_off(scene, rig, with_item: bool = True) -> None:
    """The machine's joints go; the parts are back where the CAD has them, tracks run on what they ran on, a wheel's own
    joint sits where it sat."""
    from . import animation
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid = rig.uid
    sp, mine = spec(rig), joints_of(scene, rig)
    track_chain.draw_cylinders(scene, rig, sp, off=True)
    for j in mine.values():
        if not j.follows:
            joints.set_value(j, 0.0)
    for key, j in mine.items():
        if not key.endswith(".run"):
            continue
        a, b = key.split(".")[:2]
        try:
            item = track_item(scene, sp["sets"][int(a[1:])]["tracks"][int(b[1:])].get("key", ""))
        except (IndexError, ValueError):
            item = None
        item = item or next((t for t in scene.fresing.tracks if t.drive == j.name), None)
        if item is None or item.drive != j.name:
            continue
        try:
            was = json.loads(str(j.motion.get(OLD) or "[]"))
        except ValueError:
            was = []
        item.drive = was[0] if was and joints.find(scene, was[0]) is not None else ""
        if len(was) > 1:
            item.reverse = bool(was[1])
    names = [j.name for j in mine.values()]
    motions = {j.motion.name for j in mine.values()}
    freed = [f.name for n in names for f in joints.followers(scene, joints.find(scene, n)) if f.name not in names]
    for n in dict.fromkeys(freed):
        joints._free(scene, joints.find(scene, n))
    if names:
        top = rig.top
        obs = [o for n in names for o in joints.members(joints.find(scene, n))]
        with joints._batch(scene, objs=[o for o in [top, *obs] if o is not None]):
            for rname in [x.name for x in scene.fresing.joints]:     # (giving one back may change the list)
                r = joints.find(scene, rname)
                if r is not None and r.motion is not None and SEAT in r.motion and r.frame is not None and r.frame.parent is not None \
                        and r.frame.parent.name in motions:
                    _give_back(scene, r, top)
            for n in sorted(names, key=lambda n: joints.depth(scene, joints.find(scene, n))):    # the lowest first
                j = joints.find(scene, n)
                pair = [j.motion, j.frame]
                joints._drop_table(j)
                joints._take_out(scene, j)
                for ob in pair:
                    if ob is not None:
                        bpy.data.objects.remove(ob, do_unlink=True)
                s = scene.fresing
                s.joints.remove(next(i for i, x in enumerate(s.joints) if x.name == n))
        for r in scene.fresing.joints:
            if r.frame is not None:
                joints.sync_base(r)
        scene.fresing.joints_index = min(scene.fresing.joints_index, max(0, len(scene.fresing.joints) - 1))
    rig = by_uid(scene, uid)
    if with_item:
        s = scene.fresing
        s.track_rides.remove(list(rigs(scene)).index(rig))
        s.track_rides_index = max(0, min(s.track_rides_index, len(s.track_rides) - 1))
    else:
        rig.made = ""


def _give_back(scene, j, top) -> None:
    kind, _s, what = str(j.motion.get(SEAT) or "").partition(":")
    seat = None
    if kind == "joint":
        b = joints.find(scene, what)
        seat = b.motion if b is not None else None
    elif kind == "part":
        seat = VR._by_uid(top, what)
    VR._reseat(scene, j, seat or next((build.logical_parent(m) for m in joints.members(j)), top))
    del j.motion[SEAT]


# ------------------------------------------------------------------------------------------------ Try it

def incomplete(scene, rig) -> bool:
    if not is_made(rig):
        return False
    want = set()
    sp = spec(rig)
    for n, q in enumerate(sp["sets"]):
        if sp.get("mode") != S.FIXED:
            want |= {f"s{n}.lift", f"s{n}.tilt"} | ({f"s{n}.side"} if float(q.get("side", S.SIDE)) > 0 else set())
        want |= {f"s{n}.t{k}.run" for k, t in enumerate(q["tracks"]) if track_item(scene, t.get("key", "")) is not None}
    js = joints_of(scene, rig)
    return any(k not in js or not joints.is_valid(js[k]) for k in want)


def scale_of(scene, rig, sp: dict | None = None) -> float:
    """How much larger the machine is drawn than when it was measured (1 = the same)."""
    sp = sp or spec(rig)
    ob = body(scene, rig, sp)
    if ob is None or not sp.get("frame"):
        return 1.0
    M = np.array(logic.world(ob), float)[:3, :3] @ frame(sp)[:3, :3]
    k = float(np.linalg.norm(M, axis=0).mean())
    return k if abs(k - 1.0) > 1e-3 else 1.0


def _scaled(scene, rig, sp: dict) -> dict:
    """The text of a machine that was made larger or smaller, in the metres it has now."""
    k = scale_of(scene, rig, sp)
    if k == 1.0:
        return sp
    sp = copy.deepcopy(sp)
    F = frame(sp)
    F[:3, :3] /= k
    sp["frame"] = [float(v) for v in F.ravel()]
    for q in sp["sets"]:
        q["pivot"] = [round(v * k, 5) for v in q["pivot"]]
        for t in q["tracks"]:
            t["y"], t["half"] = t["y"] * k, t["half"] * k
            t["shape"] = [[x * k, z * k] for x, z in t["shape"]]
    return sp


def trouble(scene, rig) -> str:
    """What makes a Build of this machine wrong, in words ('' = nothing)."""
    if incomplete(scene, rig):
        return "A joint of it is gone: press Set it up again in its set-up"
    if scale_of(scene, rig) != 1.0:
        return "It was made larger or smaller: press Set it up again in its set-up"
    return next((n.text for n in notes(scene, rig) if n.bad), "")


def why_not(scene, rig) -> str:
    """Why the machine cannot be moved by hand now ('' = it can)."""
    if not is_made(rig):
        return "Press Set it up first"
    if rig.top is None:
        return TOP_GONE
    if is_stale(rig):
        return "Changed: Set it up again"
    if incomplete(scene, rig):
        return "A joint is gone: Set it up again"
    if scale_of(scene, rig) != 1.0:
        return "Its size changed: Set it up again"
    from . import animation
    if animation.has_keys(scene):
        return "Animation built: stop it first"
    return ""


def go(scene, rig, ds: float) -> None:
    """``ds`` metres forward (backward: negative), straight on: every track runs as far."""
    if why_not(scene, rig) or abs(ds) < 1e-9:
        return
    top = rig.top
    M = place_now(scene, rig)
    x = M[:3, 0] / np.linalg.norm(M[:3, 0])
    W = np.array(logic.world(top), float)
    D = np.linalg.inv(W) @ np.block([[np.eye(3), (x * ds)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) @ W
    VR._sync(rig)
    if not rig.trip:
        rig.start = [v for row in top.matrix_basis for v in row]
    D = VR._trip(rig) @ D
    rig.trip = json.dumps(D.ravel().tolist())
    top.matrix_basis = Matrix((VR._m(list(rig.start)) @ D).tolist())
    rig["gone"] = float(rig.get("gone", 0.0)) + ds
    for k, j in joints_of(scene, rig).items():
        if k.endswith(".run"):
            joints.set_value(j, joints.get_value(j) + ds)


def forward_get(rig) -> float:
    return 0.0 if VR._was_put_back(rig) else float(rig.get("gone", 0.0))


def forward_set(rig, value: float) -> None:
    go(rig.id_data, rig, float(value) - forward_get(rig))


def back_to_start(scene, rig) -> None:
    """Where it stood before it was moved, every set level and every track as drawn."""
    if rig.trip and rig.top is not None:
        VR._sync(rig)
        if rig.trip:
            rig.top.matrix_basis = Matrix(VR._m(list(rig.start)).tolist())
    rig.trip = ""
    rig["gone"] = 0.0
    for j in joints_of(scene, rig).values():
        if not j.follows:
            joints.set_value(j, 0.0)


# ------------------------------------------------------------------------------------------------ on the ground

def rig_of_thing(scene, ob):
    """The one made machine that this object carries (itself, or something above it), or None."""
    if ob is None:
        return None
    got = [r for r in rigs(scene) if is_made(r) and r.top is not None and _is_above(ob, r.top)]
    return got[0] if len(got) == 1 else None


def _height(rig) -> float:
    sp = spec(rig)
    return max((s["pivot"][2] for s in sp["sets"]), default=1.0)


def ground_under(scene, rig, ground, pressed: bool = True) -> T.Raster:
    """The ground as the core reads it: once per 10 cm, from a little over the machine's pivots; three times finer where it is
    bent and round every small thing on it (task 0922a). ``pressed``: live ground as the tracks that press go into it."""
    small = _small(ground)
    for fn in GROUNDS:
        cast = fn(scene, rig)
        if cast is not None:
            return T.Raster(cast, small=small)
    a, b = S.footprint(spec(rig))
    head = max(HEAD, min(0.3 * math.hypot(a, b), 3.0 * _height(rig))) + 0.5       # (a storey of the raster is 1 m: ± 0.5)

    from . import track_soil
    soil = track_soil.pressed(scene, rig, spec(rig), getattr(ground, "ground", ground), pressed)

    def cast(xy, z):
        h, who = ground.under(xy, z + head)
        if soil is not None:                                      # (task 0922a: on the live ground, a little pressed in)
            return soil(h, who)
        # nothing there: the floor counts, but not one far over the machine (it stands on ground that lies lower)
        return np.where((who == -2) & (ground.floor > z + 1.1), np.nan, h)
    return T.Raster(cast, small=small)


def _small(ground) -> np.ndarray:
    """(n, 4) x0, y0, x1, y1 of everything on the ground that is small enough to slip between two looks: stones, kerbs,
    planks."""
    lo, hi = (np.asarray(getattr(getattr(ground, "ground", ground), k, np.zeros((0, 3))), float).reshape(-1, 3) for k in ("lo", "hi"))
    keep = (hi - lo)[:, :2].min(1) < SMALL
    return np.concatenate([lo[keep, :2], hi[keep, :2]], 1)


def ride_along(scene, rig, ground, xy, heading, z0) -> T.Ride:
    """The machine along a way (its origin's place and heading per frame) over ``ground`` (``ground_drag.Ground``)."""
    raster = ground_under(scene, rig, ground)
    sp = spec(rig)
    drawn = track_chain.chains(scene, rig, sp)
    m = track_chain.give_to(S.machine(sp), drawn)
    from . import track_soil
    press = track_soil.presses(scene, sp)
    if press is not None and any(map(any, press)) and not all(map(all, press)):          # (task 0934: only those ticked go in)
        firm = ground_under(scene, rig, ground, pressed=False)
        for s, on in zip(m.sets, press):
            for t, p in zip(s.tracks, on):
                t.ground = None if p else firm
    ride = T.ride(m, xy, heading, raster, z0)
    ride.over = (m, raster, drawn)                                # (what ``track_chain.bake`` lays the shoes on)
    STATS.update(casts=raster.casts, frames=len(xy))
    return ride


def measures(scene, item, ob):
    """For ``drive.measure``: where the machine's own feet are – {front, ref, foot} in ``ob``'s own coordinates."""
    rig = rig_of_thing(scene, ob)
    if rig is None:
        return None
    M = np.linalg.inv(np.array(logic.world(ob), float)) @ place_now(scene, rig)
    return {"front": M[:3, 0], "ref": M[:3, 3], "foot": S.footprint(spec(rig)), "kind": "tracked"}


def places(item, track, surface, z=None):
    """For ``drive.places``: the machine on its sets along the path. None = this thing is no such machine, or the drive
    keeps its height."""
    from . import drive as DR
    scene = item.id_data
    ob = DR.thing_of(scene, item)
    rig = rig_of_thing(scene, ob)
    RIDES.pop(item.name, None)
    if rig is None or item.ride == DR.LEVEL or getattr(surface, "ground", None) is None:
        return None
    xy = np.stack([track.x, track.y], -1)
    z0 = surface.line(xy, z)
    ride = ride_along(scene, rig, surface.ground, xy, np.asarray(track.heading, float), z0)
    RIDES[item.name] = (rig.uid, ride)
    W = np.array(logic.world(ob), float)
    N = DR.standing(item, W)
    own = np.linalg.inv(place_now(scene, rig)) @ W               # the thing's coordinates -> the machine's
    say = trouble(scene, rig)
    return ride.place @ own @ np.linalg.inv(N), [f"'{rig.name}': {say}"] if say else []


def after_drive(k, b, item, ob, track, f0) -> None:
    """For ``drive.BAKE_HOOKS["*"]``: the sets and the tracks of a machine that goes along a path."""
    got = RIDES.get(item.name)
    rig = by_uid(k.scene, got[0]) if got else None
    if rig is None:
        return
    from . import animation
    from . import drive as DR
    label = animation.block_label(b)

    def put(j, values):
        now = k.jstate.get(j.name, 0.0) if _is_run(j) else 0.0    # (a track goes on from where the last step left it)
        new = j.name not in k.jkeys
        if DR.joint_keys(k, j, label, f0, values + now) and new and f0 > 1 and not _is_run(j):
            k.jkeys[j.name][0] = (1, float(values[0]), "CONSTANT", "AUTO")      # it stands on its ground before it goes
    _keys(k.scene, rig, got[1], put)
    track_chain.keep(k, rig, f0, got[1])
    k.driven.setdefault(("tracks", rig.uid), []).append((f0, f0 + len(track) - 1, label))
    _say(k, rig, got[1], f0, item.name)


def _is_run(j) -> bool:
    return str(j.motion.get(TAG) or "").endswith(".run")


def _keys(scene, rig, ride: T.Ride, put) -> None:
    js = joints_of(scene, rig)
    for n in range(ride.tilt.shape[1]):
        for key, v in ((f"s{n}.lift", ride.slide[:, n]), (f"s{n}.tilt", ride.tilt[:, n]), (f"s{n}.side", ride.side[:, n])):
            if key in js and not js[key].follows:
                put(js[key], v)
        for t in range(ride.run[n].shape[1]):
            j = js.get(f"s{n}.t{t}.run")
            if j is not None and not j.follows:
                put(j, ride.run[n][:, t])


def _say(k, rig, ride: T.Ride, f0: int, who: str) -> None:
    from . import animation
    sp, fps = spec(rig), animation.fps_of(k.anim)
    for w in S.words(sp, ride, f0, fps):
        k.warnings.append(f"'{who}': {w}")
    rig.last = S.left_over(sp, ride)


# ---- a machine that slides on a joint, with no drive ----

def _mover(scene, rig):
    """The nearest joint under the machine that is the user's own, or None."""
    ob = body(scene, rig)
    by = {j.motion.name: j for j in scene.fresing.joints if j.motion is not None and j.frame is not None}
    while ob is not None:
        if ob.name in by and TAG not in ob:
            return by[ob.name]
        ob = ob.parent
    return None


def bake_joints(scene, k, frames: int) -> None:
    """Build, after the joints' keys are written: the machines that slide on a joint, then every track's shoes on the ground
    under them (task 0922a)."""
    _bake_sliding(scene, k, frames)
    track_chain.bake(scene, k, frames)


def _bake_sliding(scene, k, frames: int) -> None:
    """Every machine that a joint moves and no drive does goes over the ground, its place keyed on that joint's own motion (its
    delta location and turn; the joint and its value stay)."""
    todo = [r for r in rigs(scene) if is_made(r) and r.top is not None and not is_stale(r)
            and ("tracks", r.uid) not in k.driven]
    if not todo:
        return
    from . import animation, swing, vessel_motion
    from . import drive as DR
    js = {x.motion.name: x for x in scene.fresing.joints if x.motion is not None}
    for rig in todo:
        if any(o in k.driven for o in _up_names(rig.top)):
            continue
        j = _mover(scene, rig)
        if j is None or not _varies(scene, j, k):
            continue
        sp = spec(rig)
        at = swing._from_keys(scene, j, js, frames)
        if at is None:
            k.warnings.append(f"'{rig.name}': something else than joints moves it too: its sets stay level with the frame. "
                              "Give it a drive (4 Motion > Drive along a path) instead")
            continue
        with vessel_motion.at_rest(scene):
            rel = np.linalg.inv(np.array(logic.world(j.motion), float)) @ place_now(scene, rig, sp)
            P = at[j.motion.name] @ rel
            ground = _Quiet(DR._ground(scene), scene, rig)
            up = P[:, 2, 2] / np.linalg.norm(P[:, :3, 2], axis=1)
            if up.min() < math.cos(math.radians(60.0)):
                k.warnings.append(f"'{rig.name}': its joint tips it over: its sets stay level with the frame")
                continue
            heading = np.unwrap(np.arctan2(P[:, 1, 0], P[:, 0, 0]))
            ride = ride_along(scene, rig, ground, P[:, :2, 3], heading, P[:, 2, 3])
        RIDES[j.name] = (rig.uid, ride)
        say = trouble(scene, rig)
        if say:
            k.warnings.append(f"'{rig.name}': {say}")
        F = at[j.frame.name]
        L = np.linalg.inv(F) @ ride.place @ np.linalg.inv(rel)
        B = swing._local(scene, j.motion, js, frames)
        B = np.broadcast_to(B, (frames, 4, 4))
        turn = np.einsum("nij,nkj->nik", _unit(L[:, :3, :3]), _unit(B[:, :3, :3]))
        shift = L[:, :3, 3] - B[:, :3, 3]
        _key_motion(j.motion, _eulers(turn), shift)

        def put(jn, values):
            if jn.name in k.jkeys and len(k.jkeys[jn.name]) > 1:
                k.warnings.append(f"'{jn.name}': '{rig.name}' tilts its sets by the ground; the step that moves this joint too "
                                  "does not count")
            rows = [(f + 1, float(v), "LINEAR", "AUTO") for f, v in enumerate(values)]
            k.jkeys[jn.name] = rows
            k.jstate[jn.name] = rows[-1][1]
            animation._write(animation._channelbag(jn.motion, "OBJECT"), f'["{joints.VALUE}"]', 0, rows)
        _keys(scene, rig, ride, put)
        track_chain.keep(k, rig, 1, ride)
        _say(k, rig, ride, 1, rig.name)


class _Quiet:
    """The ground without the machine itself (``drive._ground`` leaves out only what drives)."""

    def __init__(self, _ground, scene, rig):
        from . import drive as DR
        from . import ground_drag as GD
        self.ground = GD.Ground(scene, DR.moving(scene) | set(GD.members(scene, [rig.top])))
        self.floor = self.ground.floor

    def under(self, xy, start):
        return self.ground.under(xy, start)


def _up_names(ob) -> list:
    out = []
    while ob is not None:
        out.append(ob.name)
        ob = ob.parent
    return out


def _varies(scene, j, k) -> bool:
    """Does this Build move joint ``j`` or one under it?"""
    while j is not None:
        lead = joints.driver_of(scene, j) if j.follows else j
        rows = k.jkeys.get(lead.name, []) if lead is not None else []
        if len(rows) > 1 and max(r[1] for r in rows) - min(r[1] for r in rows) > 1e-9:
            return True
        j = joints.rides_on(scene, j)
    return False


def _unit(R: np.ndarray) -> np.ndarray:
    return R / np.linalg.norm(R, axis=1, keepdims=True)


def _eulers(R: np.ndarray) -> np.ndarray:
    """XYZ angles of (n, 3, 3) turns, without jumps."""
    e = np.stack([np.arctan2(R[:, 2, 1], R[:, 2, 2]), -np.arcsin(np.clip(R[:, 2, 0], -1.0, 1.0)),
                  np.arctan2(R[:, 1, 0], R[:, 0, 0])], 1)
    return np.unwrap(e, axis=0)


def _key_motion(ob, euler, shift) -> None:
    from . import animation
    ob[MOVED] = True
    cb = animation._channelbag(ob, "OBJECT")
    for path, rows in (("delta_rotation_euler", euler), ("delta_location", shift)):
        for i in range(3):
            animation._write(cb, path, i, [(f + 1, float(v), "LINEAR", "AUTO") for f, v in enumerate(rows[:, i])])


def after_clear(scene) -> None:
    """Stop, or the next Build: a joint that carried a machine over the ground moves straight again, every track is as drawn."""
    track_chain.after_clear(scene)
    if not len(rigs(scene)):
        return
    for j in scene.fresing.joints:
        m = j.motion
        if m is not None and MOVED in m:
            m.delta_location, m.delta_rotation_euler = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
            del m[MOVED]


# ------------------------------------------------------------------------------------------------ model update, copy, remove

def after_model_update(scene, by_uid_new: dict, mapping: dict) -> list[str]:
    """Every machine finds its parts again; one whose tracks or pivots moved is set up again on them."""
    out: list = []
    for uid in [r.uid for r in rigs(scene)]:
        rig = by_uid(scene, uid)
        if rig.top_uid not in mapping and by_uid_new.get(rig.top_uid) is None:
            continue
        top_uid = str(mapping.get(rig.top_uid, rig.top_uid))
        top = by_uid_new.get(top_uid)
        if top is None:
            out.append(f"Machine '{rig.name}' is no longer in the model: its track sets are gone too")
            joints.remove_many(scene, [j.name for j in joints_of(scene, rig).values()])
            s = scene.fresing
            s.track_rides.remove(list(rigs(scene)).index(by_uid(scene, uid)))
            s.track_rides_index = max(0, min(s.track_rides_index, len(s.track_rides) - 1))
            continue
        rig.top, rig.top_uid = top, top_uid
        here = {_uid(o) for o in parts_below(top, scene)}

        def to(k):
            n = str(mapping.get(k, k))
            return n if n in here else None
        try:
            out += _update_one(scene, rig, to)
        except Exception as exc:  # noqa: BLE001 - a model update never stops at a machine
            out.append(f"Machine '{by_uid(scene, uid).name}' could not be set up again on the new model: {exc}. Look at it in "
                       "Set up a tracked machine")
    return out


def _refit(scene, rig, sp: dict) -> dict:
    """A text measured again on the model as it is now: outlines and pivots (one that was clicked stays)."""
    model = _Model(scene, rig.top)
    out = copy.deepcopy(sp)
    for s in out["sets"]:
        s["tracks"] = [t for t in (_measure(model, out, t) for t in s["tracks"]) if t is not None]
    out["sets"] = [s for s in out["sets"] if s["tracks"]]
    for s in out["sets"]:
        if s.get("from") != "clicked":
            _place_pivot(model, out, s)
    _ground_it(model, out)
    return out


def _differs(a: dict, b: dict) -> bool:
    """Do two texts put the tracks or pivots elsewhere (more than 0.1 mm)?"""
    if [s["parts"] for s in a["sets"]] != [s["parts"] for s in b["sets"]] or \
            [len(s["tracks"]) for s in a["sets"]] != [len(s["tracks"]) for s in b["sets"]]:
        return True

    def numbers(sp):
        return [v for s in sp["sets"] for v in s["pivot"]] + \
            [v for s in sp["sets"] for t in s["tracks"] for v in (t["y"], t["half"], t["shape"][0][0], t["shape"][-1][0],
                                                                  min(z for _x, z in t["shape"]))] + list(sp["frame"])
    return bool(np.abs(np.array(numbers(a)) - np.array(numbers(b))).max() > 1e-4)


def _update_one(scene, rig, to) -> list[str]:
    out: list = []
    made, stale = is_made(rig), is_stale(rig)
    old, name = spec(rig), rig.name
    data = S.mapped(draft(rig), to)
    for a, b in zip(old["sets"], S.mapped(old, to)["sets"]):
        if a["parts"] and not b["parts"]:
            out.append(f"Machine '{name}': the set '{a['name']}' is not in the model any more")
    data["sets"] = [s for s in data["sets"] if s["parts"]]
    if not made:
        write(rig, data)
        return out
    mine = S.mapped(old, to)
    mine["sets"] = [s for s in mine["sets"] if s["parts"]]
    if not mine["sets"]:
        take_off(scene, rig)
        return out + [f"Machine '{name}' has no sets left: its set-up was taken off"]
    new = _refit(scene, rig, mine)
    if len(new["sets"]) == len(old["sets"]) and not _differs(new, mine) and not incomplete(scene, rig):
        rig.made = _text(mine)
        write(rig, data if stale else mine)
        _follow(scene, rig)
        return out
    write(rig, new)
    set_up(scene, rig)
    out.append(f"Machine '{name}': its tracks or pivots moved or changed: its sets were fitted again")
    return out


def for_copy(scene, names: set, joint_names: list, left: list, onto: bool = False) -> list:
    """As ``vehicle_rig.for_copy``: the machines whose parts are all in the copy, as plain data. Its tracks are not copied
    by the app: the copy's sets tilt, their links stand still until tracks are added to it."""
    out = []
    for rig in rigs(scene):
        if not is_made(rig) or rig.top is None:
            continue
        mine = [j.name for j in joints_of(scene, rig).values()]
        parts = {o.name for o in parts_below(rig.top, scene) if _uid(o) in S.all_parts(spec(rig))}
        if not parts & names:
            continue
        on = spec(rig).get("on") or ""
        if rig.top.name in names and parts <= names and not onto and (not on or on in joint_names):
            joint_names += [n for n in mine if n not in joint_names]
            out.append({"uid": rig.uid, "name": rig.name, "top_uid": rig.top_uid, "data": rig.data, "made": rig.made})
        else:
            joint_names[:] = [n for n in joint_names if n not in mine]
            left.append(f"Machine '{rig.name}' is {'not copied: set it up on the other one' if onto else 'only partly in the copy: its track sets stay behind'}")
    return out


def copy_to(scene, one_rigs: list, uids: dict, by_uid_new: dict, names_j: dict) -> list:
    made = []
    for r in one_rigs:
        top = by_uid_new.get(uids.get(r["top_uid"], ""))
        if top is None:
            continue
        rig = _add(scene, top, r["name"])
        for key in ("data", "made"):
            sp = S.mapped(_load(r[key]), uids.get)
            sp["on"] = names_j.get(sp.get("on") or "", "")
            for s in sp["sets"]:
                for t in s["tracks"]:
                    t["key"] = ""                                # (the copy has no tracks of its own yet)
            if key == "data":
                write(rig, sp)
            else:
                rig.made = _text(sp)
        for n in names_j.values():
            j = joints.find(scene, n)
            t = str(j.motion.get(TAG) or "") if j is not None and j.motion is not None else ""
            if t.startswith(r["uid"] + ":"):
                j.motion[TAG] = f"{rig.uid}:{t.split(':', 1)[1]}"
                if OLD in j.motion:
                    del j.motion[OLD]
            if j is not None and j.motion is not None and SEAT in j.motion:
                kind, _s, what = str(j.motion[SEAT]).partition(":")
                what = (names_j if kind == "joint" else uids).get(what, "")
                j.motion[SEAT] = f"{kind}:{what}" if what else ""
        made.append(rig.uid)
    return made


def going(scene, names: set) -> list:
    """The machines whose top is among the objects ``names`` (a Remove)."""
    return [r for r in rigs(scene) if r.top is not None and r.top.name in names]


def joint_renamed(scene, old: str, new: str) -> None:
    """The user's joint a machine rides on got another name: the text follows."""
    for rig in rigs(scene):
        for key in ("data", "made"):
            sp = _load(getattr(rig, key)) if getattr(rig, key) else None
            if sp is not None and sp.get("on") == old:
                sp["on"] = new
                setattr(rig, key, _text(sp))


def renamed(rig) -> None:
    want = unique_name(rig.id_data, rig.name.strip() or "Machine", skip=rig)
    if want != rig.name:
        rig["name"] = want


def _model_kind(item, d):
    """For ``drive.MODELS["tracked"]``: a machine on sets turns by its own tracks' distance; any other one is the preset."""
    from ..core import drive_car, drive_models
    from . import drive as DR
    plain = drive_models.make("tracked", d.preset)
    rig = rig_of_thing(item.id_data, DR.thing_of(item.id_data, item))
    if rig is None:
        return plain
    sp = spec(rig)
    a, b = S.footprint(sp)
    shoe = 2.0 * max(t["half"] for s in sp["sets"] for t in s["tracks"])
    p = plain.spec
    # a set stands across the turn: the machine's radius on the spot is that of its furthest track
    gauge = max(S.gauge(sp), 2.0 * a if len(sp["sets"]) > 2 else 0.0)
    own = drive_car.TrackedSpec(rig.name, gauge, 2 * a, 2 * b, shoe, p.top, p.acc, p.spin, p.tol)
    return drive_car.Tracked(own)


def register():
    from . import drive as DR
    DR.MODELS.setdefault("tracked", _model_kind)
    if places not in DR.PLACES:
        DR.PLACES.append(places)
    if measures not in DR.MEASURES:
        DR.MEASURES.append(measures)
    hooks = DR.BAKE_HOOKS.setdefault("*", [])
    if after_drive not in hooks:
        hooks.append(after_drive)


def unregister():
    from . import drive as DR
    if DR.MODELS.get("tracked") is _model_kind:
        del DR.MODELS["tracked"]
    for lst, fn in ((DR.PLACES, places), (DR.MEASURES, measures), (DR.BAKE_HOOKS.get("*", []), after_drive)):
        if fn in lst:
            lst.remove(fn)
    RIDES.clear()
