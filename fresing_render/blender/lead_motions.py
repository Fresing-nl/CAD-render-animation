"""Lead motions (task 0309): one slider per machine function, in Blender.

A lead motion lives in ``scene.fresing.lead_motions`` (``props.FRLeadMotion``: name, description, seconds, position,
rows). Its slider (``position``, 0 … 100 %) sets the values of the joints its rows name – through
``joints.set_value``, as the joint box does – so whatever follows a joint today (couplings, tables, cylinders,
mechanisms, hoses, cables) follows here too: their own depsgraph handlers do that live; in a background run (tests,
the queue) ``apply`` refreshes them itself, as Go to pose does. Only the joints of that one lead motion are touched.

The numbers (the value of each joint at a slider position, windows, easing, stages) are worked out in plain Python by
``core/lead_motions.py``; this file reads the rows into it and writes the joints.

Rules (also in the guide's "Lead motions"):

* **Two lead motions on one joint:** the last one moved wins. The other one's slider stays where it was and the menu
  says "moved by <the other one>" next to it (``status``). A joint moved by hand since: "moved by hand".
* **A joint that is gone** (removed in a model update, deleted) leaves its row, marked "missing" in red; the rest of
  the lead motion still works. A renamed joint is followed (``joint_renamed``, called by ``joints.rename``).
* **A joint that follows another joint** is never set (its leader decides): its row is marked "follows …".
* **Lead motion steps** (6 Animation) bake to the same joint keys a Move joint step makes – one per frame, worked out
  by the same numbers as the slider (``bake_step``). A Lead motion step and another step that move the same joint at
  the same time: the later-starting step wins from its start (the rule every step already follows), with the Build
  warning "Two steps move … at the same time".
"""

from __future__ import annotations

import json
from contextlib import contextmanager

import bpy

from ..core import lead_motions as core
from . import joints
from ..core import units

LAST_KEEP = 20                       # how many "moved last" lead motions are remembered (for "moved by …")
_QUIET = [0]                         # >0: rows are being made: a row change does not move the model
TIMING = {"last_ms": 0.0, "count": 0}    # the last slider change's time (tests, the PC check, the report)


@contextmanager
def quiet():
    """Rows changed inside this block do not move the model (making a lead motion from poses, a recording)."""
    _QUIET[0] += 1
    try:
        yield
    finally:
        _QUIET[0] -= 1


# ---------------------------------------------------------------------------
# lookups
# ---------------------------------------------------------------------------

def find(scene, name: str):
    return scene.fresing.lead_motions.get(name) if name else None


def active(scene):
    s = scene.fresing
    if 0 <= s.lead_index < len(s.lead_motions):
        return s.lead_motions[s.lead_index]
    return None


def owner_of(item):
    """The lead motion a row belongs to (from the row's path: fresing.lead_motions[3].rows[0])."""
    scene = item.id_data
    try:
        path = item.path_from_id()
    except (ValueError, AttributeError):
        return None
    if not path.startswith("fresing.lead_motions["):
        return None
    i = int(path[len("fresing.lead_motions["):].split("]", 1)[0])
    lms = scene.fresing.lead_motions
    return lms[i] if 0 <= i < len(lms) else None


def scene_of(lm):
    return lm.id_data


def to_core(lm) -> core.LeadMotion:
    rows = [core.Row(r.joint, float(r.v0), float(r.v1), float(r.start), float(r.end), r.easing, int(r.stage))
            for r in lm.rows]
    return core.LeadMotion(lm.name, rows, float(lm.seconds), lm.description)


def row_problem(scene, r) -> str:
    """'' when the row's joint can be moved; else a short reason in plain words (shown in red)."""
    if not r.joint:
        return "pick a joint"
    j = joints.find(scene, r.joint)
    if j is None or j.motion is None:
        return "missing"
    if j.follows:
        return f"follows {j.follows}"
    return ""


def usable(scene, lm) -> list:
    """The rows' joints that can be moved: [(row, joint)]."""
    out = []
    for r in lm.rows:
        if row_problem(scene, r):
            continue
        out.append((r, joints.find(scene, r.joint)))
    return out


def free_joints(scene) -> list:
    """The joints a lead motion can list: every joint that does not follow another one."""
    return [j for j in scene.fresing.joints if not j.follows and j.motion is not None]


def current(scene, names=None) -> dict:
    """{joint: value} of the free joints now (all, or those named)."""
    out = {}
    for j in free_joints(scene):
        if names is None or j.name in names:
            out[j.name] = joints.get_value(j)
    return out


def unit_text(scene, joint: str, v: float) -> str:
    import math
    j = joints.find(scene, joint)
    if j is not None and j.kind == "SLIDE":
        return units.show(v, "size", mdec=0)
    return units.show(v, "angle", mdec=0)


# ---------------------------------------------------------------------------
# moving the model
# ---------------------------------------------------------------------------

def values_at(lm, pct: float) -> dict:
    """{joint: value} of this lead motion at slider position ``pct`` (missing joints included: callers filter)."""
    return core.values(to_core(lm), pct)


def apply(scene, lm, pct: float | None = None, refresh: bool | None = None) -> int:
    """Set the joints of ``lm`` to their values at ``pct`` (default: its slider). Returns how many joints were set.
    ``refresh``: work out mechanisms, hoses and cables now (default: in a background run; in the app their own
    handlers follow the joints live)."""
    import time
    t0 = time.perf_counter()
    pct = float(lm.position) if pct is None else float(pct)
    vals = values_at(lm, pct)
    n = 0
    took_off(scene, any(r.joint in vals and abs(joints.get_value(j) - vals[r.joint]) > 1e-7
                        for r, j in usable(scene, lm)))
    for r, j in usable(scene, lm):
        if r.joint in vals:
            joints.set_value(j, vals[r.joint])
            n += 1
    _moved(scene, lm)
    if refresh is None:
        refresh = bpy.app.background
    if refresh and n:
        follow(scene)
    if n and scene.fresing.bounds_valid:          # (a scene setting written only when it changes: a write costs an
        scene.fresing.bounds_valid = False        # update of the scene on a big model)
    TIMING["last_ms"] = (time.perf_counter() - t0) * 1000.0
    TIMING["count"] += 1
    return n


BUILT_OFF = "The animation was taken off because a lead motion moved the model. Press Build & play to play it again."
BUILT_OFF_LOCKED = ("A lead motion is moving the model: the animation was set aside and comes back at Back to start")
REBUILD = "fr_lead_rebuild"            # on the scene: the Client view set a Build aside for a lead motion (task 0389)


def set_aside(scene) -> bool:
    """Task 0389 (hunt 9 row 5): a Build set aside by a lead motion in the Client view, to come back at Back to start."""
    from . import animation
    if scene.get(REBUILD) and animation.has_keys(scene):
        return False                       # built again since (task 0423): the flag is old
    return bool(scene.get(REBUILD))


def took_off(scene, moves: bool) -> bool:
    """A lead motion is about to move joints of a built animation: take the Build off first, as a joint's own slider
    does (bug hunt 0328 row 8: the boom moved, then snapped back at the next frame while the slider still said
    100 %). Says so in the scene's last message. Returns True when it took the Build off."""
    from . import animation
    if scene.get(REBUILD) and animation.has_keys(scene):
        del scene[REBUILD]                 # task 0423: built again since – never keep a stale flag in the file
    if not moves or not animation.has_keys(scene):
        return False
    animation.clear_keys(scene)
    locked = False
    try:
        from . import workspaces
        locked = bool(workspaces.locked(scene))
    except Exception:  # noqa: BLE001
        pass
    if locked:
        scene[REBUILD] = 1                 # the Client view cannot build: Back to start puts the Build back
    try:
        scene.fresing.last_message = BUILT_OFF_LOCKED if locked else BUILT_OFF
    except (AttributeError, TypeError):
        pass
    return True


def follow(scene) -> None:
    """Mechanisms, hoses and cables follow the joints now (as Go to pose does; also with no 3D view)."""
    from . import flex, linkages, paths
    linkages.refresh_all(scene)
    flex.refresh(scene)
    paths.refresh(scene)


def set_position(lm, pct: float, move: bool = True) -> None:
    """Put the slider at ``pct``; ``move`` = also move the model (else only the slider)."""
    pct = min(max(float(pct), 0.0), 100.0)
    if move:
        lm.position = pct                          # (its update moves the joints)
    else:
        lm["position"] = pct


def position_changed(lm) -> None:
    """The slider moved (a drag, ▶, a script): the joints follow."""
    if _QUIET[0]:
        return
    try:
        apply(scene_of(lm), lm)
    except Exception as exc:  # noqa: BLE001 – never break a slider drag
        print("Fresing Render: lead motion:", exc)


def row_changed(row) -> None:
    """A row's joint, values, window or easing changed: the model follows where the slider stands."""
    if _QUIET[0]:
        return
    lm = owner_of(row)
    if lm is None:
        return
    try:
        apply(scene_of(lm), lm)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: lead motion:", exc)


def back_to_start(scene) -> int:
    """Every lead motion to 0 %, in reverse order of the list (so the first one's start values win at the end)."""
    n = 0
    for lm in reversed(list(scene.fresing.lead_motions)):
        lm["position"] = 0.0
        n += apply(scene, lm, 0.0, refresh=False)
    if n and bpy.app.background:
        follow(scene)
    rebuild(scene)                       # the Client view's set-aside Build comes back (task 0389)
    return n


def rebuild(scene) -> bool:
    """Put back the Build the Client view set aside for a lead motion (task 0389). True when it was built again."""
    if not scene.get(REBUILD):
        return False
    del scene[REBUILD]
    from . import animation
    a = animation.active(scene)
    if a is None:
        return False
    animation.bake(scene, a)
    try:
        scene.fresing.last_message = f"'{a.name}' is back"
    except (AttributeError, TypeError):
        pass
    return True


# ---------------------------------------------------------------------------
# "moved by …"
# ---------------------------------------------------------------------------

def _last(scene) -> list:
    try:
        data = json.loads(scene.fresing.lead_last or "[]")
        return [str(x) for x in data if isinstance(x, str)]
    except (ValueError, TypeError):
        return []


def _moved(scene, lm) -> None:
    last = _last(scene)
    if last and last[0] == lm.name:
        return
    last = [lm.name] + [n for n in last if n != lm.name]
    scene.fresing.lead_last = json.dumps(last[:LAST_KEEP])


def status(scene, lm) -> str:
    """'' when the model stands where the slider says; else "moved by <lead motion>" or "moved by hand"."""
    rows = usable(scene, lm)
    if not rows:
        return ""
    want = values_at(lm, lm.position)
    for r, j in rows:
        if abs(joints.get_value(j) - want.get(r.joint, 0.0)) > 1e-5 * max(1.0, abs(r.v1 - r.v0)):
            break
    else:
        return ""
    s = scene.fresing
    pairs = [(n, core.joints_of(to_core(s.lead_motions[n]))) for n in _last(scene) if n in s.lead_motions]
    who = core.moved_by(lm.name, [r.joint for r, _j in rows], pairs)
    return f"moved by {who}" if who else "moved by hand"


# ---------------------------------------------------------------------------
# making a lead motion
# ---------------------------------------------------------------------------

def unique_name(scene, base: str = "Lead motion") -> str:
    names = {lm.name for lm in scene.fresing.lead_motions}
    if base not in names:
        return base
    i = 2
    while f"{base} {i}" in names:
        i += 1
    return f"{base} {i}"


def add(scene, name: str = "", rows=(), seconds: float = core.SECONDS, description: str = ""):
    """A new lead motion at the end of the list (its slider at 0 %); ``rows``: core.Row items. Becomes the active one."""
    s = scene.fresing
    with quiet():
        lm = s.lead_motions.add()
        lm.name = unique_name(scene, name.strip() or "Lead motion")
        lm["_old_name"] = lm.name
        lm.seconds = seconds
        lm.description = description
        set_rows(lm, rows)
    s.lead_index = len(s.lead_motions) - 1
    return lm


def set_rows(lm, rows) -> None:
    """Replace the rows (core.Row items) without moving the model."""
    with quiet():
        lm.rows.clear()
        for r in rows:
            x = lm.rows.add()
            x.joint = r.joint
            x["v0"], x["v1"] = float(r.v0), float(r.v1)
            x.start, x.end, x.easing, x.stage = float(r.start), float(r.end), r.easing, int(r.stage)


def _order(scene) -> list:
    return [j.name for j in scene.fresing.joints]


def from_poses(scene, lm, pose_a: str, pose_b: str) -> int:
    """Rows from two saved poses: every free joint whose value differs between them. The model goes to the start
    pose's values (the slider at 0 %). Returns the number of rows; raises RuntimeError with a plain reason."""
    from . import states
    s = scene.fresing
    a, b = s.poses.get(pose_a), s.poses.get(pose_b)
    if a is None or b is None:
        raise RuntimeError("Pick a start pose and an end pose (4 Motion > Poses saves them)")
    if a == b:
        raise RuntimeError("Pick two different poses: the start and the end")
    va, _da = states.pose_targets(scene, a)
    vb, _db = states.pose_targets(scene, b)
    free = {j.name for j in free_joints(scene)}
    va = {k: v for k, v in va.items() if k in free}
    vb = {k: v for k, v in vb.items() if k in free}
    for k in set(va) ^ set(vb):                   # a joint only one pose names: it stays where it is in the other
        j = joints.find(scene, k)
        (vb if k in va else va).setdefault(k, joints.get_value(j))
    rows = core.rows_between(va, vb, _order(scene))
    if not rows:
        raise RuntimeError(f"'{pose_a}' and '{pose_b}' have every joint in the same place: nothing would move")
    set_rows(lm, rows)
    set_position(lm, 0.0, move=True)
    return len(rows)


def record_start(scene) -> int:
    """Record, step 1: remember where every joint is now. Returns how many joints."""
    vals = current(scene)
    scene.fresing.lead_rec = json.dumps(vals)
    return len(vals)


def recording(scene) -> bool:
    return bool(scene.fresing.lead_rec)


def record_end(scene, lm) -> int:
    """Record, step 2: the joints that moved since Set start become the rows (start → now). The slider stands at
    100 % (where the model is). Returns the number of rows; raises RuntimeError with a plain reason."""
    try:
        start = json.loads(scene.fresing.lead_rec or "")
    except ValueError:
        raise RuntimeError("Press Set start first, with the machine where the motion starts") from None
    end = current(scene)
    start = {k: float(v) for k, v in start.items() if k in end}
    rows = core.rows_between(start, end, _order(scene))
    if not rows:
        raise RuntimeError("No joint moved since Set start: move the joints to where the motion ends, then Set end")
    set_rows(lm, rows)
    set_position(lm, 100.0, move=False)
    scene.fresing.lead_rec = ""
    return len(rows)


def add_row(scene, lm, joint_name: str):
    """A row for one joint: from where it is now to its upper limit (or 45° / 500 mm on). Returns the row."""
    import math
    j = joints.find(scene, joint_name)
    if j is None:
        raise RuntimeError("Pick a joint from the list")
    if j.follows:
        raise RuntimeError(f"'{j.name}' follows '{j.follows}' and moves with it: add '{j.follows}' instead")
    v0 = joints.get_value(j)
    if j.use_limits:
        lo, hi = joints.limits(j)
        v1 = hi if abs(hi - v0) > 1e-9 else lo
    else:
        v1 = v0 + (math.radians(45) if j.kind == "ROTATE" else 0.5)
    with quiet():
        r = lm.rows.add()
        r.joint = j.name
        r["v0"], r["v1"] = float(v0), float(v1)
    lm.rows_index = len(lm.rows) - 1
    return r


def apply_stages(lm, overlap: float = 10.0) -> None:
    """Order by stages: every row's window from its stage (stage 1 first …), each stage ``overlap`` % into the next."""
    wins = core.stage_windows([r.stage for r in lm.rows], overlap)
    with quiet():
        for r, (a, b) in zip(lm.rows, wins):
            r.start, r.end = a, b
    row_changed(lm.rows[0]) if len(lm.rows) else None


def joint_renamed(scene, old: str, new: str) -> None:
    """``joints.rename``: rows follow the joint's new name."""
    with quiet():
        for lm in scene.fresing.lead_motions:
            for r in lm.rows:
                if r.joint == old:
                    r.joint = new


# ---------------------------------------------------------------------------
# animation steps
# ---------------------------------------------------------------------------

def _active_anim(scene):
    s = scene.fresing
    if 0 <= s.animations_index < len(s.animations):
        return s.animations[s.animations_index]
    return None


def add_step(scene, anim, lm, p_from: float = 0.0, p_to: float = 100.0, start: float | None = None,
             seconds: float | None = None, use_from: bool = False, label: str = ""):
    """A Lead motion step in ``anim``: at the end of its steps (or at ``start``)."""
    from . import animation
    if start is None:
        start = max((animation.block_end(b) for b in anim.blocks), default=0.0)
    b = anim.blocks.add()
    b.kind = "LEAD"
    b.lead = lm.name
    b.start = round(float(start), 2)
    b.duration = float(seconds if seconds is not None else lm.seconds)
    b.lead_use_from = use_from
    b.lead_from, b.lead_to = float(p_from), float(p_to)
    b.easing = "SMOOTH"
    if label:
        b.name = label
    anim.blocks_index = len(anim.blocks) - 1
    return b


def show_every_function(scene, anim) -> int:
    """One step per lead motion out (0 → 100 %) and back, one after another, at the end of the animation; with
    captions on, the way out gets the lead motion's name (its description when it has one) as its label."""
    from . import animation
    lms = [lm for lm in scene.fresing.lead_motions if usable(scene, lm)]
    start = max((animation.block_end(b) for b in anim.blocks), default=0.0)
    plan = core.show_every_function([(lm.name, lm.seconds) for lm in lms], start)
    for name, a, b, t, sec in plan:
        lm = scene.fresing.lead_motions[name]
        label = (lm.description.strip() or lm.name) if (anim.fin_captions and a < b) else ""
        add_step(scene, anim, lm, a, b, start=t, seconds=sec, label=label)
    return len(plan)


def step_label(b) -> str:
    a = "where it is" if b.lead_use_from else f"{b.lead_from:.0f} %"
    return f"{b.lead or 'Lead motion'}: {a} → {b.lead_to:.0f} %"


def _moves(scene, x) -> set:
    """The joints a step sets (Move joint, Run motor, Lead motion, Pose); others: none."""
    s = scene.fresing
    if x.kind in ("JOINT", "MOTOR"):
        return {x.joint} if x.joint else set()
    if x.kind == "LEAD":
        lm = find(scene, x.lead)
        return {r.joint for r in lm.rows} if lm is not None else set()
    if x.kind == "POSE":
        pose = s.poses.get(x.pose)
        return {v.joint for v in pose.joints} if pose is not None else set()
    return set()


def _before(anim, b) -> list:
    """The enabled steps Build works out before ``b`` (sorted by start, as Build does)."""
    order = sorted((x for x in anim.blocks if x.enabled), key=lambda x: x.start)
    out = []
    for x in order:
        if x == b:
            break
        out.append(x)
    return out


def set_by(scene, anim, b, joint: str) -> str:
    """The label of the last step before ``b`` that moves ``joint`` (task 0460: the step a lead step takes over), or
    ''."""
    from . import animation
    who = ""
    for x in _before(anim, b):
        if joint in _moves(scene, x):
            who = animation.block_label(x)
    return who


def _start_state(scene, anim) -> dict:
    """{joint: value} where Build starts: the pose it put back (a Build stands) or the joints now, then the start
    scene's pose."""
    from . import animation, states
    s = scene.fresing
    st = {j.name: joints.get_value(j) for j in s.joints if not j.follows}
    if animation.has_keys(scene) and s.anim_restore_saved:
        for v in s.anim_restore_pose.joints:
            if v.joint in st:
                st[v.joint] = float(v.value)
    shot = s.shots.get(anim.start_shot) if anim.start_shot else None
    if shot is not None:
        pose = shot.own_pose if shot.pose == states.CURRENT else s.poses.get(shot.pose)
        for v in (pose.joints if pose is not None else ()):
            if v.joint in st:
                st[v.joint] = float(v.value)
    return st


def places_before(scene, anim, b) -> tuple[dict, dict]:
    """Task 0460: (where the joints stand when ``b`` starts, {lead motion: slider %}) – worked out from the steps
    before it without a Build (Move joint, Run motor, Lead motion, Pose; other steps leave the joints as they are).
    The step row's note reads it, so it is there before Build."""
    from . import animation
    s = scene.fresing
    st = _start_state(scene, anim)
    pos: dict = {}
    for x in _before(anim, b):
        if x.kind == "JOINT":
            j = s.joints.get(x.joint)
            if j is None or j.follows or j.name not in st:
                continue
            st[j.name] = joints.clamp(j, animation._block_values(j, x)[1])
        elif x.kind == "MOTOR":
            j = s.joints.get(x.joint)
            if j is not None and not j.follows and j.name in st and x.duration > 0.0:
                st[j.name] += animation.motor_total(j, x)
        elif x.kind == "POSE":
            pose = s.poses.get(x.pose)
            for v in (pose.joints if pose is not None else ()):
                j = s.joints.get(v.joint)
                if j is not None and not j.follows and j.name in st:
                    st[j.name] = joints.clamp(j, float(v.value))
        elif x.kind == "LEAD":
            lm = find(scene, x.lead)
            if lm is None:
                continue
            names = {j.name for _r, j in usable(scene, lm)}
            end = core.values(to_core(lm), float(x.lead_to))
            for n, v in end.items():
                if n in names and n in st:
                    st[n] = v
            pos[lm.name] = float(x.lead_to)
    return st, pos


def step_start(scene, lm, b, current: dict, lead_pos: dict) -> tuple[float, dict]:
    """(slider % the step starts at, {joint: offset} it eases away): From where it is = from the joints' places
    (``core.start_from``); From % = that position, and offsets are where the joints jump."""
    names = {j.name for _r, j in usable(scene, lm)}
    cur = {n: v for n, v in current.items() if n in names}
    c = to_core(lm)
    if b.lead_use_from:
        return core.start_from(c, cur, near=lead_pos.get(lm.name, float(lm.position)))
    p0 = float(b.lead_from)
    v = core.values(c, p0)
    return p0, {n: cur[n] - v[n] for n in cur if n in v and abs(cur[n] - v[n]) > core.SAME}


def start_note(scene, anim, b) -> tuple[str, bool]:
    """Task 0460: the line under a Lead motion step, there before Build: where it starts and, when a joint is not on
    the lead motion there, which earlier step left it so and what the step does about it. (text, is a warning)."""
    lm = find(scene, b.lead)
    if lm is None or not usable(scene, lm):
        return "", False
    st, pos = places_before(scene, anim, b)
    p0, off = step_start(scene, lm, b, st, pos)
    if not off:
        return (f"Starts at {p0:.0f} % – where the joints are" if b.lead_use_from
                else f"Starts at {p0:.0f} %"), False
    n = next(iter(off))
    who = set_by(scene, anim, b, n)
    after = f" after '{who}'" if who else ""
    at = unit_text(scene, n, st[n])
    more = f" (+{len(off) - 1} more)" if len(off) > 1 else ""
    if b.lead_use_from:
        return (f"'{n}' stands at {at}{after}{more}, off '{lm.name}': the step starts near {p0:.0f} % and eases "
                "it on"), True
    return f"'{n}' jumps from {at}{after}{more} to {p0:.0f} % when the step starts", True


def bake_step(scene, anim, b, f0: int, f1: int, jstate: dict, jkeys: dict, busy_until: dict, warnings: list,
              merge, lead_pos: dict) -> None:
    """Keys for a Lead motion step: the slider position eases from → to over the step, every joint of the lead
    motion gets its value on every frame – the same numbers the slider gives (``core.values``). ``lead_pos`` keeps
    each lead motion's slider position along the animation. From where it is (task 0460): the step starts at the
    slider position the joints' places fit (``core.start_from``); a joint that is still off it eases on over the step,
    so nothing jumps and the earlier step's last key stays."""
    from . import animation
    lm = find(scene, b.lead)
    label = animation.block_label(b)
    if lm is None:
        warnings.append(f"'{label}': lead motion '{b.lead}' not found" if b.lead else f"'{label}': pick a lead motion")
        return
    rows = usable(scene, lm)
    for r in lm.rows:
        why = row_problem(scene, r)
        if why:
            warnings.append(f"'{label}': the row '{r.joint or '?'}' of '{lm.name}' is left out ({why})")
    if not rows:
        return
    c = to_core(lm)
    names = []
    for _r, j in rows:
        if j.name not in names and j.name in jstate:
            names.append(j.name)
    p0, off = step_start(scene, lm, b, {n: jstate[n] for n in names}, lead_pos)
    p1 = float(b.lead_to)
    span = max(1, f1 - f0)
    for n in names:
        if busy_until.get(n, 0) > f0:
            warnings.append(f"Two steps move '{n}' at the same time; the later one takes over")
        busy_until[n] = max(f1, f0 + 1)
        if n in off:
            who = set_by(scene, anim, b, n)
            after = f" after '{who}'" if who else ""
            if b.lead_use_from:
                warnings.append(f"'{label}': '{n}' stands at {unit_text(scene, n, jstate[n])}{after}, off "
                                f"'{lm.name}': it eases on over the step")
            else:
                warnings.append(f"'{label}': '{n}' is not where '{lm.name}' has it at {p0:.0f} %{after}: it jumps "
                                "there when the step starts")
    keep = off if b.lead_use_from else {}       # From %: the step starts at the slider's own values (a jump)
    per_frame = {n: [] for n in names}
    for f in range(f0, f0 + span + 1):
        v = core.step_values_from(c, p0, p1, b.easing, (f - f0) / span, keep)
        for n in names:
            per_frame[n].append((f, v[n]))
    from . import clamps
    for n in names:
        rows_n = per_frame[n]
        jn = joints.find(scene, n)
        if jn is not None and jn.use_limits:       # task 0558: a value cut by the joint's limit, said in words
            out = [v for _f, v in rows_n if joints.outside_limits(jn, v)]
            if out:
                far = max(out, key=lambda v: abs(v - joints.clamp(jn, v)))
                clamps.note(b, jn, far)
        keys = jkeys.setdefault(n, [(1, jstate[n], "CONSTANT", "AUTO")])
        last = len(rows_n) - 1
        for i, (f, v) in enumerate(rows_n):
            # a frame between two equal values adds nothing: one key at each end of a still part is enough
            if 0 < i < last and abs(rows_n[i - 1][1] - v) < 1e-12 and abs(rows_n[i + 1][1] - v) < 1e-12:
                continue
            merge(keys, f, v, "LINEAR" if i < last else "CONSTANT")
        jstate[n] = rows_n[-1][1]
    lead_pos[lm.name] = p1
