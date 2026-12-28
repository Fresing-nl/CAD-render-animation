"""An all-terrain crane drives onto site and sets itself up, as one animation of ordinary steps (task 0847f): it goes to its travel
pose, drives in along a path that ends exactly where it stands now, puts its legs out, its jacks down, lets its hook go from the bumper (``hook_tie.py``), its boom up and its hook down.

``make`` writes a drive (``drive.py``: its path has dots, speeds and stops like any other) and the steps Go to pose, Drive and Move
joint (``core/crane_arrival.py`` = the way in, the order, the times). Nothing new is saved and nothing runs while it plays: the
wheels, the steering and the springs come from the drive (tasks 0847c, 0847g). The crane itself stays as it stood, legs out;
made again it replaces its own steps and leaves every other step of that animation alone.

``blocked`` = what stands in the way: the ground is looked at under every hand's breadth the crane passes over
(``ground_drag.Ground``), and under its pads.
"""

from __future__ import annotations

import math

import numpy as np

from ..core import crane_arrival as A
from ..core import drive as D
from ..core import drive_edit as E
from . import drive, hook_tie, joints, lifting, logic, states, vehicle_presets as VP

AUTO, OWN = "AUTO", "OWN"
NOW, LEGS = "@now", "@legs"         # stands at the end: as it stands now; only on its legs
POSE, DRIVE = "Ready for the road", "Drives in"
ROAD_POSE = "On the road"           # the project's pose it drives in: the travel pose with its hook tied
CELL = 0.2                          # m between two looks at the ground it passes over
HIGH = 0.35                         # m above the ground it drives on: something in the way
DEEP = 0.5                          # m below: no ground to drive on
PAD = 0.05                          # m: more than this between the ground under two pads is worth a word
WAIT = (0.5, 1.0)                   # s it stands before it drives and before its legs come out


# ------------------------------------------------------------------------------------------------ what there is

def anim_name(crane) -> str:
    return f"{crane.name} drives in"


def find(scene, crane):
    """The arrival this crane has: the animation in which it drives in, or None."""
    for a in scene.fresing.animations:
        for b in a.blocks:
            it = drive.get(scene, b.drive) if b.kind == "DRIVE" and b.name == DRIVE else None
            if it is not None and it.thing == crane.root:
                return a
    return None


def own_path(scene, crane):
    """The path the crane has already – its arrival's before one it drives otherwise –, or None."""
    a = find(scene, crane)
    if a is not None:
        return next(drive.get(scene, b.drive) for b in a.blocks if b.kind == "DRIVE" and b.name == DRIVE)
    return next((it for it in drive.items(scene) if it.thing is not None and it.thing == crane.root), None)


def ends(scene, crane) -> list:
    """[(id, words)] how it can stand at the end; the first = by itself."""
    out = [(n, n) for n in lifting.pose_names(crane) if A.ready_to_lift(_pose(crane, n)) and _more(_pose(crane, n))]
    out.append((LEGS, "Only on its legs, the boom down"))
    now = lifting.values(scene, crane)
    if A.ready_to_lift(now):
        out.insert(0, (NOW, "As it stands now"))
    return out


def _more(vals: dict) -> bool:
    return any(abs(v) > 1e-3 for k, v in vals.items() if k not in ("Outriggers", "Jacks"))


def _pose(crane, name: str) -> dict:
    from . import lifting_hook_choice as HC
    data = lifting.item_at(lifting.path_of(crane)).data
    rows = (HC.rig_data(crane, data) if HC.in_use(crane) else data)["rig"].get("poses", [])       # (a hook without rope: task 0833e)
    return next((dict(p.get("values") or {}) for p in rows if p["name"] == name), {})


def _wanted(scene, crane, how: str) -> dict:
    if how == NOW:
        return lifting.values(scene, crane)
    if how != LEGS:
        return _pose(crane, how)
    stood = [_pose(crane, n) for n in lifting.pose_names(crane)]
    v = next((q for q in stood if A.ready_to_lift(q)), None)
    if v is None:
        raise RuntimeError(f"The file of {crane.name} has no pose on its legs")
    return {k: v[k] for k in ("Outriggers", "Jacks")}


def why_not(scene, crane) -> str:
    """Why it cannot be made now ('' = it can). A built animation is taken off by ``make`` itself."""
    from . import animation
    why = VP.why_not_ready(scene, crane)
    if why and animation.has_keys(scene):
        hung = any(ld.rig_state == "HUNG" and ld.hung_on == crane.name for ld in scene.fresing.lifting.loads)
        return f"A load hangs on {crane.name}: set it down first" if hung else ""
    return why


# ------------------------------------------------------------------------------------------------ what stands in the way

def _cells(track_x, track_y, heading, box, size) -> tuple:
    """(points (n, 2) every ``CELL`` m under everything the crane passes over, the nearest frame of each)."""
    lo, hi = np.array(box) - np.array(size) / 2, np.array(box) + np.array(size) / 2
    gx, gy = np.arange(lo[0], hi[0] + CELL / 2, CELL / 2), np.arange(lo[1], hi[1] + CELL / 2, CELL / 2)
    P = np.array([(x, y) for x in gx for y in gy])
    keep = [0]
    for i in range(1, len(track_x)):
        k = keep[-1]
        if math.hypot(track_x[i] - track_x[k], track_y[i] - track_y[k]) + size[0] * abs(heading[i] - heading[k]) > CELL or i == len(track_x) - 1:
            keep.append(i)
    seen: dict = {}
    for i in keep:
        c, s = math.cos(heading[i]), math.sin(heading[i])
        q = np.round(np.stack([track_x[i] + c * P[:, 0] - s * P[:, 1], track_y[i] + s * P[:, 0] + c * P[:, 1]], -1) / CELL).astype(int)
        for row in map(tuple, np.unique(q, axis=0).tolist()):
            seen[row] = i
    return np.array(list(seen), float).reshape(-1, 2) * CELL, np.array(list(seen.values()), int)


def _name(ground, who: int) -> str:
    return "the terrain" if who == -1 else f"'{drive.shown_name(ground.objs[who][0])}'"


def blocked(scene, item, ground=None) -> tuple:
    """(what stands on the way in, in words ('' = nothing); how many of the places looked at are not free)."""
    ground = ground or drive._ground(scene, item)
    track = drive.track_of(scene, item)
    G, _notes = drive.places(item, track, drive.surface_of(scene, item, ground))
    m = drive.measured(item)
    P, near = _cells(track.x, track.y, track.heading, m["box"], m["size"][:2])
    z = G[near, 2, 3]
    tall = max(m["size"][2], 1.0)
    h, who = ground.under(P, z + tall)
    up = (h > z + HIGH) & (who != -1)
    inside = ground.buried(np.c_[P, z + 1.0]) > -np.inf                                  # a wall higher than the crane
    down = (h < z - DEEP) & (who != -1)
    steep = np.abs(np.diff(G[:, 2, 3])) > HIGH
    bad = int((up | inside | down).sum()) + int(steep.sum())
    if not bad:
        return "", 0
    if up.any() or inside.any():
        i = int(np.argmax(up)) if up.any() else -1
        what = _name(ground, int(who[i])) if i >= 0 else "a wall"
        return f"{what} stands in its way", bad
    return "the ground stops on its way", bad


def under_legs(scene, crane, want: dict, ground) -> str:
    """The ground under its pads, in words ('' = level and free)."""
    o = lifting.item_at(lifting.path_of(crane)).data.get("outriggers") or {}
    spread = lifting.LR.outrigger_spread({"outriggers": o}, want)
    try:
        cx, cy, a, pad = float(o["centre"][0]), float(o["centre"][1]), float(o["a"]), max(map(float, o["pad"])) / 2
    except (KeyError, TypeError, ValueError, IndexError):
        return ""
    if not spread:
        return ""
    M = np.array(logic.world(crane.root), float)
    r = np.array([-pad, 0.0, pad])
    P, foot = [], []
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        at = np.array([[cx + sx * a + x, cy + sy * spread / 2 + y, 0.0, 1.0] for x in r for y in r]) @ M.T
        P.append(at[:, :2])
        foot.append(at[:, 2])
    P, foot = np.concatenate(P), np.concatenate(foot)
    h, who = ground.under(P, foot + 1.5)
    off = h - foot
    i = int(np.argmax(off))
    if off[i] > HIGH and who[i] != -1:
        return f"{_name(ground, int(who[i]))} stands where a leg comes down"
    if np.ptp(off) > PAD:
        return f"the ground under its legs is {np.ptp(off) * 100:.0f} cm off level"
    return ""


# ------------------------------------------------------------------------------------------------ make it

def _radius(item) -> float:
    """m: a bend it drives easily, and as fast as it comes."""
    m = drive.model_of(item)
    if getattr(m, "kmax", 0.0) <= 0.0:
        return 12.0
    return A.radius(m.kmax, m.rate, m.spec.a_lat, float(item.speed))


def _path(scene, item, side: str, far: float) -> D.Drive:
    """The item's drive along the way in that ends where the crane stands."""
    from dataclasses import replace
    x, y, _z, heading = drive.home_place(scene, item, drive.thing_of(scene, item))
    radius = _radius(item)
    last = max(0.5 * drive.measured(item)["size"][0], 4.0)
    d = drive.read(item)
    new = D.drawn(d.kind, A.way((x, y), heading, side, far, radius, last), d.preset)
    new = replace(new, extra=dict(d.extra))
    new, i, _j = E.stop_at(new, 0, 0, WAIT[0])
    new, _i, _j = E.stop_at(new, i, len(D.piece_of(new, i).points) - 1, WAIT[1])
    return new


def make(scene, crane, side: str = AUTO, far: float = 25.0, speed: float = 10.0 / 3.6, how: str = "") -> dict:
    """The arrival of ``crane``: {"anim", "drive", "side", "notes": [words]}. ``side`` AUTO = the first free one of left, right and
    behind, OWN = along the path it has; ``far`` m of straight way before the bend, ``speed`` m/s, ``how`` = one of ``ends`` ('' = the
    first). RuntimeError in words: then the crane stands as it stood."""
    from . import animation
    why = why_not(scene, crane) or drive.check_thing(scene, crane.root)
    if VP.road_layout(crane) is None:
        why = f"{crane.name} is no all-terrain crane"
    if why:
        raise RuntimeError(why)
    if side == OWN and own_path(scene, crane) is None:
        raise RuntimeError(f"{crane.name} has no path yet")
    how = how or ends(scene, crane)[0][0]
    want, name, before = _wanted(scene, crane, how), crane.name, lifting.values(scene, crane)
    try:
        role = lifting.rig_of(crane).role
    except lifting.LR.ReachError as exc:
        raise RuntimeError(str(exc)) from exc
    if animation.has_keys(scene):                                      # (it stands as the animation has it: read it again without)
        animation.clear_keys(scene)
        want, before = _wanted(scene, crane, how), lifting.values(scene, crane)
    if not A.ready_to_lift(want):
        raise RuntimeError(f"{name} does not stand on its legs that way: pick another way to stand at the end")
    notes, old = [], find(scene, crane)
    VP.ready(scene, crane, mode="")
    crane = lifting.crane_named(scene, name)
    try:
        item = own_path(scene, crane)
        if side != OWN:
            item, side, note = _way_in(scene, crane, item if _ours(scene, item, old) else None, side, far, speed)
            notes += [note] if note else []
        else:
            text, _n = blocked(scene, item)
            notes += [f"{text}: change its path"] if text else []
        text = under_legs(scene, crane, want, drive._ground(scene, item))
        notes += [text] if text else []
    except (ValueError, RuntimeError) as exc:
        lifting.set_values(scene, crane, before)
        raise RuntimeError(str(exc)) from exc
    road = {**_pose(crane, "Travel"), **hook_tie.values(scene, crane)}
    a = _steps(scene, crane, old, item.name, A.set_up(want, role, start=road, tie=hook_tie.steps(scene, crane)), _road_pose(scene, crane))
    lifting.set_values(scene, crane, {**{k: 0.0 for k in before}, **want})
    joints._update(scene)
    return {"anim": a, "drive": drive.get(scene, item.name), "side": side, "notes": notes}


def _ours(scene, item, old) -> bool:
    """That path was made by the arrival before: it is written anew."""
    return item is not None and old is not None and any(b.name == DRIVE and b.drive == item.name for b in old.blocks)


def _way_in(scene, crane, item, side: str, far: float, speed: float) -> tuple:
    """(the drive, the side it comes from, what stands in the way). A new drive is taken away again when it cannot be."""
    new = item is None
    if new:
        W = np.array(logic.world(crane.root), float)
        ahead = W[:2, 0] / (np.linalg.norm(W[:2, 0]) or 1.0)
        at = W[:2, 3]
        item = drive.add(scene, crane.root, [tuple(at - ahead * 30.0), tuple(at)])
        item.name = drive.free_name(scene, anim_name(crane))
    item.speed = speed
    name, was = item.name, item.data
    try:
        ground, best = drive._ground(scene, item), None
        for one in A.SIDES if side == AUTO else (side,):
            item.data = drive.json.dumps(D.to_data(_path(scene, item, one, far)), separators=(",", ":"))
            text, n = blocked(scene, item, ground)
            if best is None or n < best[1]:
                best = (one, n, text, item.data)
            if not n:
                break
    except (ValueError, RuntimeError):
        item = drive.get(scene, name)
        if new:
            drive.remove(scene, item)
        else:
            item.data = was
        raise
    one, n, text, item.data = best
    drive.changed(scene, item)
    if n and side == AUTO:
        text += ", from every side" if text else ""
    return item, one, f"{text}: drag the dots of its path round it" if text else ""


def _road_pose(scene, crane) -> str:
    """The pose it drives in, as the crane stands now: a pose of the project (its hook tied: no pose of the crane's file has that)."""
    name = lifting.prefix(crane) + ROAD_POSE
    own = {j.name for j in lifting.own_joints(scene, crane)}
    states.save_pose(scene, name, joints=sorted(own), places=False)
    pose = scene.fresing.poses[name]
    for i in reversed(range(len(pose.joints))):
        if pose.joints[i].joint not in own:
            pose.joints.remove(i)
    pose.places.clear()
    pose.joints_only = True
    return name


def _steps(scene, crane, a, path: str, steps: list, pose: str):
    """The steps of the arrival in its animation, first in the list; other steps of it stay."""
    from . import animation
    s = scene.fresing
    if a is None:
        a = s.animations.add()
        a.name = animation.unique_name(scene, anim_name(crane))
        a.tail = 1.0
        a.quality, a.out_resolution, a.out_format = "preview", "hd", "presentation"
    p = lifting.prefix(crane)
    ours = {(POSE, "POSE"), (DRIVE, "DRIVE"), *((w, "JOINT") for w in A.STEP_WORDS)}
    for i in reversed(range(len(a.blocks))):
        if (a.blocks[i].name, a.blocks[i].kind) in ours:
            a.blocks.remove(i)

    def add(kind, name, rule):
        b = a.blocks.add()
        b.kind, b.name, b.start_rule = kind, name, rule
        a.blocks.move(len(a.blocks) - 1, n[0])
        n[0] += 1
        return a.blocks[n[0] - 1]
    n = [0]
    b = add("POSE", POSE, "AT")
    b.pose, b.start, b.duration = pose, 0.0, 0.0
    b = add("DRIVE", DRIVE, "AFTER")
    b.drive = path
    drive.retime(scene, a, b)
    for st in steps:
        j = joints.find(scene, p + st.joint)
        if j is None or j.follows:
            continue
        b = add("JOINT", st.word, "WITH" if st.beside else "AFTER")
        b.joint, b.duration, b.use_from = j.name, st.seconds, True
        if j.kind == "ROTATE":
            b.to_angle = math.radians(st.value)
        else:
            b.to_dist = st.value / 1000.0
    a.blocks_index = 0
    s.animations_index = list(s.animations).index(a)
    animation.resolve_times(a)
    return a


def words(scene, got: dict) -> str:
    """One line for the message after ``make``."""
    a = got["anim"]
    from . import animation
    seconds = max(animation.block_end(b) for b in a.blocks) + a.tail
    where = "along its own path" if got["side"] == OWN else A.WORDS[got["side"]]
    text = f"'{a.name}': it comes {where} and stands ready after {seconds:.0f} s. Press Build & play"
    return text + (". Look: " + "; ".join(got["notes"]) if got["notes"] else "")
