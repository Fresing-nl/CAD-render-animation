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
APPLIED: list = []                   # task 0884j: [fn(scene, lm)] – a slider has set its joints (a tail lift stops on the ground)
NOTES: list = []                     # task 0622c: [fn(scene, lm) -> ""] – a line for ``status`` (a door's row past
                                     # its limits); the first that says something is shown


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
    from . import item_path
    scene = item.id_data
    try:
        path = item_path.path_of(item)
    except (ValueError, AttributeError):
        return None
    if not path.startswith("fresing.lead_motions["):
        return None
    i = int(path[len("fresing.lead_motions["):].split("]", 1)[0])
    lms = scene.fresing.lead_motions
    return lms[i] if 0 <= i < len(lms) else None


def scene_of(lm):
    return lm.id_data


def is_child(r) -> bool:
    """A row that runs another lead motion (task 0572b: ``FRLeadRow.kind`` LEAD)."""
    return r.kind == "LEAD"


def to_core(lm) -> core.LeadMotion:
    """The lead motion as the core reads it: joint rows as ``core.Row``, rows that run another lead motion as
    ``core.ChildRow`` (task 0572b), its stops and "Show in the menu". A joint-only lead motion gives exactly what it
    gave before."""
    rows = []
    for r in lm.rows:
        if is_child(r):
            rows.append(core.ChildRow(r.child, float(r.start), float(r.end), float(r.child_from), float(r.child_to),
                                      r.easing, int(r.stage)))
        else:
            rows.append(core.Row(r.joint, float(r.v0), float(r.v1), float(r.start), float(r.end), r.easing,
                                 int(r.stage)))
    stops = [core.Stop(st.name, float(st.at)) for st in lm.stops]
    return core.LeadMotion(lm.name, rows, float(lm.seconds), lm.description, stops, bool(lm.in_menu))


def lib_of(scene):
    """The lookup every core call that works a composite out takes (``lib``): a lead motion's name → its core form,
    or None when there is none. Each lead motion is read once per lookup (a drag event makes one): a joint-only lead
    motion never asks it."""
    lms = scene.fresing.lead_motions
    seen: dict = {}

    def look(name):
        if name not in seen:
            m = lms.get(name) if isinstance(name, str) and name else None
            seen[name] = to_core(m) if m is not None else None
        return seen[name]
    return look


def all_core(scene) -> dict:
    """{name: core lead motion} of every lead motion – the lookup as a dict, for the checks that look upwards (a loop,
    too deep) and the Delete question (``core.used_in``)."""
    return {m.name: to_core(m) for m in scene.fresing.lead_motions}


def leaf_joints(scene, lm, lib=None) -> list:
    """The joint names this lead motion moves, children's included, each once in row order (missing ones too)."""
    return [n for n in core.joints_of(to_core(lm), lib or lib_of(scene)) if n]


def _joint_problem(scene, name: str) -> str:
    if not name:
        return "pick a joint"
    j = joints.find(scene, name)
    if j is None or j.motion is None:
        return "missing"
    if j.follows:
        return f"follows {j.follows}"
    from . import loops
    return "worked out by its ring" if loops.is_worked(j) else ""          # task 0857f


def child_problem(scene, lm, r) -> str:
    """A row that runs another lead motion: '' or 0572a's sentence (missing, itself, a loop, too deep)."""
    if not r.child:
        return "pick a lead motion"
    lib = all_core(scene)
    if lm is not None:
        lib[lm.name] = to_core(lm)
    if r.child not in lib:
        return f"“{r.child}” is no longer there – pick another lead motion or remove the bar."
    ok, why = core.can_hold(lm.name if lm is not None else "", r.child, lib)
    return "" if ok else why


def row_problem(scene, r, lm=None) -> str:
    """'' when the row's joint can be moved; else a short reason in plain words (shown in red). A row that runs a
    lead motion: '' or the reason it is skipped (``child_problem``)."""
    if is_child(r):
        return child_problem(scene, lm if lm is not None else owner_of(r), r)
    return _joint_problem(scene, r.joint)


def problems(scene, lm) -> list:
    """One line per bad row that runs a lead motion (0572a's ``core.problems``, word for word)."""
    if not any(is_child(r) for r in lm.rows):
        return []
    lib = all_core(scene)
    c = to_core(lm)
    lib[lm.name] = c
    return core.problems(c, lib)


def usable(scene, lm, lib=None) -> list:
    """The joints this lead motion moves (children's included) that can be moved: [joint item], in row order."""
    out = []
    for n in leaf_joints(scene, lm, lib):
        if not _joint_problem(scene, n):
            out.append(joints.find(scene, n))
    return out


def left_out(scene, lm, lib=None) -> list:
    """What a lead motion leaves out: [(name, reason)] – its rows that run a missing / looping lead motion, then every
    joint (its own or a child's) that is missing or follows another joint."""
    return [(n, w) for n, w, _owner in left_out_owned(scene, lm, lib)]


def left_out_owned(scene, lm, lib=None) -> list:
    """``left_out`` with the lead motion each row is in: [(name, reason, owner)] – a missing joint of a child is a row
    of that child, not of the one played (task 0695, 0667 lead 5: "the row 'Bolt 1' of 'All'" was a row of 'Bolts')."""
    out = [(r.child or "?", child_problem(scene, lm, r), lm.name) for r in lm.rows if is_child(r)]
    out = [(n, w, o) for n, w, o in out if w]
    if any(not r.joint for r in lm.rows if not is_child(r)):
        out.append(("?", "pick a joint", lm.name))
    look = lib or lib_of(scene)
    owners = core.joint_owners(to_core(lm), look)
    for n in leaf_joints(scene, lm, look):
        w = _joint_problem(scene, n)
        if w:
            out.append((n, w, owners.get(n, lm.name)))
    return out


def free_joints(scene) -> list:
    """The joints a lead motion can list: every joint that does not follow another one and no closed ring works out."""
    from . import loops
    return [j for j in scene.fresing.joints if not j.follows and j.motion is not None and not loops.is_worked(j)]


def current(scene, names=None) -> dict:
    """{joint: value} of the free joints now (all, or those named)."""
    out = {}
    for j in free_joints(scene):
        if names is None or j.name in names:
            out[j.name] = joints.get_value(j)
    return out


def unit_text(scene, joint: str, v: float, choice=None) -> str:
    """A joint value in its unit (``choice``: the project's Units for outputs on the 3D page, task 0536i; else the
    user's)."""
    j = joints.find(scene, joint)
    if j is not None and j.kind == "SLIDE":
        return units.show(v, "size", mdec=0, choice=choice)
    return units.show(v, "angle", mdec=0, choice=choice)


# ---------------------------------------------------------------------------
# moving the model
# ---------------------------------------------------------------------------

def values_at(lm, pct: float, lib=None) -> dict:
    """{joint: value} of this lead motion at slider position ``pct`` (missing joints included: callers filter); a
    composite's children through the lookup (task 0572b)."""
    return core.values(to_core(lm), pct, lib or lib_of(scene_of(lm)))


def apply(scene, lm, pct: float | None = None, refresh: bool | None = None) -> int:
    """Set the joints of ``lm`` to their values at ``pct`` (default: its slider). Returns how many joints were set.
    ``refresh``: work out mechanisms, hoses and cables now (default: in a background run; in the app their own
    handlers follow the joints live)."""
    import time
    t0 = time.perf_counter()
    pct = float(lm.position) if pct is None else float(pct)
    lib = lib_of(scene)
    c = to_core(lm)
    vals = core.values(c, pct, lib)
    n = 0
    js = [j for j in usable(scene, lm, lib) if j.name in vals]
    took_off(scene, any(abs(joints.get_value(j) - vals[j.name]) > 1e-7 for j in js))
    for j in js:
        joints.set_value(j, vals[j.name])
        n += 1
    _children_follow(scene, c, pct, lib)
    for fn in APPLIED:
        fn(scene, lm)
    _moved(scene, lm)
    if refresh is None:
        refresh = bpy.app.background
    if refresh and n:
        follow(scene)
    if n and scene.fresing.bounds_valid:          # (a scene setting written only when it changes: a write costs an
        scene.fresing.bounds_valid = False        # update of the scene on a big model)
    TIMING["last_ms"] = (time.perf_counter() - t0) * 1000.0
    TIMING["count"] += 1
    from . import lead_strip                     # task 0572c: the edit window's strip shows the new rows / slider
    lead_strip.redraw()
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


def _children_follow(scene, c, pct: float, lib) -> None:
    """Pick 8 (task 0572b): the sliders of the lead motions a composite runs follow it (children of children too), so
    their ▶ starts where they really are. Only the slider is set: the child's own update does not run."""
    if not any(core.is_child(r) for r in c.rows):
        return
    for name, p in core.child_positions(c, pct, lib).items():
        m = find(scene, name)
        if m is not None:
            m["position"] = min(max(float(p), 0.0), 100.0)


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
    from . import lead_strip                     # task 0572c: Record bars notes a slider moved by hand
    lead_strip.note(lm)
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


def _span(lm) -> dict:
    """{joint: how far the lead motion's own joint rows move it} – the tolerance of ``status`` (a child's joints: 1)."""
    out: dict = {}
    for r in lm.rows:
        if not is_child(r):
            out.setdefault(r.joint, abs(r.v1 - r.v0))
    return out


def stands(scene, lm, lib=None, js=None) -> bool:
    """The model stands where this lead motion's slider says."""
    lib = lib or lib_of(scene)
    js = usable(scene, lm, lib) if js is None else js
    want = values_at(lm, lm.position, lib)
    span = _span(lm)
    return all(abs(joints.get_value(j) - want.get(j.name, 0.0)) <= 1e-5 * max(1.0, span.get(j.name, 1.0)) for j in js)


def status(scene, lm) -> str:
    """'' when the model stands where the slider says; else "moved by <lead motion>" or "moved by hand". A line of
    ``NOTES`` comes first (a row past its joint's limits would otherwise read "moved by hand")."""
    for fn in NOTES:
        try:
            note = fn(scene, lm)
        except Exception:  # noqa: BLE001 – a note's fault never stops the panel
            note = ""
        if note:
            return note
    lib = lib_of(scene)
    js = usable(scene, lm, lib)
    if not js or stands(scene, lm, lib, js):
        return ""
    s = scene.fresing
    pairs = [(n, core.joints_of(to_core(s.lead_motions[n]), lib)) for n in _last(scene) if n in s.lead_motions]
    who = core.moved_by(lm.name, [j.name for j in js], pairs)
    return f"moved by {who}" if who else "moved by hand"


# ---------------------------------------------------------------------------
# making a lead motion
# ---------------------------------------------------------------------------

def unique_name(scene, base: str = "Lead motion", skip=None) -> str:
    """``base``, or "<base> 2", "<base> 3" … when it is taken. ``skip``: a lead motion that does not count (the new one
    itself – its default name is "Lead motion", so the first one was called "Lead motion 2", task 0695)."""
    names = {lm.name for lm in scene.fresing.lead_motions if skip is None or lm != skip}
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
        lm.name = unique_name(scene, name.strip() or "Lead motion", skip=lm)
        lm["_old_name"] = lm.name
        lm.seconds = seconds
        lm.description = description
        set_rows(lm, rows)
    s.lead_index = len(s.lead_motions) - 1
    settle_windows()
    return lm


WINDOWS = ("fresing.lead_edit", "fresing.lead_keep_open")   # the windows whose page holds a button per lead motion
SETTLED = {"count": 0}                                       # how often the windows were drawn again at once (tests)


def settle_windows() -> None:
    """Task 0786 (0764's gap 1): the windows that show a lead motion's sliders draw their page again AT ONCE after the
    list grew or shrank. Blender keeps the lead motions in one block of memory and moves it when the list grows: every
    button drawn before points into the old block until the window is drawn again. Blender handles the events that come
    before that drawing (the mouse moving on after the +, a ▶ ticking) against those buttons – the Now slider's getter
    then read a freed lead motion and the app stopped (reproduced in tools/ui_test_lead_plus.py: + while a lead motion
    that runs others plays, the mouse over the page). Drawn again here, no button points into the old block."""
    if bpy.app.background:
        return
    try:
        from . import form_window
        wins = [w for k in WINDOWS for w in form_window.windows(k)]
    except Exception:  # noqa: BLE001
        return
    for win in wins:
        try:
            with bpy.context.temp_override(window=win, screen=win.screen):
                bpy.ops.wm.redraw_timer(type="DRAW_WIN", iterations=1)
            SETTLED["count"] += 1
        except Exception as exc:  # noqa: BLE001 – never break the + for a drawing
            print("Fresing Render: lead motions: redraw:", exc)


def set_rows(lm, rows) -> None:
    """Replace the rows (core.Row items, or core.ChildRow for a row that runs a lead motion) without moving the
    model."""
    with quiet():
        ids: dict = {}                                 # task 0776: a row on the same joint (or lead motion) keeps its id
        for old in lm.rows:
            v = old.get("fr_id")
            if isinstance(v, str) and v:
                ids.setdefault((old.kind, old.child if old.kind == "LEAD" else old.joint), []).append(v)
        lm.rows.clear()
        for r in rows:
            x = lm.rows.add()
            got = ids.get(("LEAD", str(r.child)) if core.is_child(r) else ("JOINT", r.joint))
            if got:
                x["fr_id"] = got.pop(0)
            if core.is_child(r):
                x.kind = "LEAD"
                x.child = str(r.child)
                x.child_from, x.child_to = float(r.child_from), float(r.child_to)
            else:
                x.joint = r.joint
                x["v0"], x["v1"] = float(r.v0), float(r.v1)
            x.start, x.end, x.easing, x.stage = float(r.start), float(r.end), r.easing, int(r.stage)
    if not _QUIET[0]:
        settle_windows()


def set_stops(lm, stops) -> None:
    """Replace the named stops (core.Stop items: name, at %) – the model does not move."""
    lm.stops.clear()
    for st in stops:
        x = lm.stops.add()
        x["_old_name"] = x.name = str(st.name)
        x.at = float(st.at)
    if not _QUIET[0]:
        settle_windows()


def add_child_row(scene, lm, child: str, start: float = 0.0, end: float = 100.0, p_from: float = 0.0,
                  p_to: float = 100.0):
    """A row that runs the lead motion ``child`` (task 0572b; 0572c's Add calls it): constant speed (LINEAR), so the
    child moves as its own slider moves it. Refused with 0572a's sentence (itself, missing, a loop, too deep) as a
    RuntimeError. Returns the row; the model follows where the slider stands."""
    lib = all_core(scene)
    lib[lm.name] = to_core(lm)
    ok, why = core.can_hold(lm.name, child, lib)
    if not ok:
        raise RuntimeError(why)
    with quiet():
        r = lm.rows.add()
        r.kind = "LEAD"
        r.child = child
        r.child_from, r.child_to = float(p_from), float(p_to)
        r.start, r.end = float(start), float(end)
        r.easing = "LINEAR"
    lm.rows_index = len(lm.rows) - 1
    row_changed(r)
    settle_windows()
    return r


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
    from . import loops
    if loops.is_worked(j):                                   # task 0857f
        raise RuntimeError(loops.why_not(scene, j))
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
    settle_windows()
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
                if not is_child(r) and r.joint == old:
                    r.joint = new


def child_renamed(scene, old: str, new: str) -> None:
    """A lead motion was renamed (``props._renamer("lead")``): the rows that run it follow (task 0572b)."""
    if scene is None or not old or old == new:
        return
    with quiet():
        for lm in scene.fresing.lead_motions:
            for r in lm.rows:
                if is_child(r) and r.child == old:
                    r.child = new


def stop_renamed(scene, lm_name: str, old: str, new: str) -> int:
    """A stop of ``lm_name`` was renamed: Lead motion steps that go to it follow (task 0572b; 0572c's window renames
    stops through it, a rename in any list too – ``FRLeadStop.name``'s update). Returns how many steps changed."""
    n = 0
    if scene is None or not old or old == new:
        return 0
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "LEAD" and b.lead == lm_name and b.lead_stop == old:
                b.lead_stop = new
                n += 1
    return n


def stop_item_renamed(stop) -> None:
    """``FRLeadStop.name``'s update: the old name is kept on the item (as ``props._renamer`` keeps it)."""
    old = stop.get("_old_name", "")
    new = stop.name
    stop["_old_name"] = new
    from . import item_path
    try:
        path = item_path.path_of(stop)
    except (ValueError, AttributeError):
        return
    if not path.startswith("fresing.lead_motions["):
        return
    scene = stop.id_data
    i = int(path[len("fresing.lead_motions["):].split("]", 1)[0])
    lms = scene.fresing.lead_motions
    if 0 <= i < len(lms):
        stop_renamed(scene, lms[i].name, old, new)


def rows_words(lm) -> str:
    """The list's count of a lead motion's rows (task 0786, 0764 gap 3): "2 joints", "2 lead motions", "1 joint, 1 lead
    motion" – a row that runs another lead motion is no joint."""
    from ..core.words import plural
    kids = sum(1 for r in lm.rows if is_child(r))
    js = len(lm.rows) - kids
    if kids and js:
        return f"{plural(js, 'joint')}, {plural(kids, 'lead motion')}"
    return plural(kids, "lead motion") if kids else plural(js, "joint")


def child_choices(scene, lm) -> list:
    """The lead motions ``lm`` may run, in list order (task 0786, 0764 gap 3: the picker offered the lead motion itself):
    not itself, none that runs it already (a loop), none that would make it too deep – ``core.can_hold``'s rules."""
    if lm is None:
        return []
    lib = all_core(scene)
    lib[lm.name] = to_core(lm)
    return [m.name for m in scene.fresing.lead_motions
            if m.name != lm.name and core.can_hold(lm.name, m.name, lib)[0]]


def used_in(scene, name: str) -> list:
    """The lead motions that run ``name`` (directly or deeper), in list order – the Delete question names them."""
    return core.used_in(name, all_core(scene))


def remove(scene, index: int) -> list:
    """Delete the lead motion at ``index`` (task 0572b): the rows that run it in other lead motions go too – their
    places on those sliders stay as pauses (the other rows keep their windows). Returns the names of the lead motions
    that lost a row. One undo step brings both back (the operator's)."""
    s = scene.fresing
    if not 0 <= index < len(s.lead_motions):
        return []
    name = s.lead_motions[index].name
    changed = []
    with quiet():
        for lm in s.lead_motions:
            if lm.name == name:
                continue
            gone = [i for i, r in enumerate(lm.rows) if is_child(r) and r.child == name]
            for i in reversed(gone):
                lm.rows.remove(i)
            if gone:
                lm.rows_index = min(lm.rows_index, len(lm.rows) - 1)
                changed.append(lm.name)
    s.lead_motions.remove(index)
    s.lead_index = min(s.lead_index, len(s.lead_motions) - 1)
    settle_windows()
    return changed


def delete_question(scene, name: str) -> str:
    """Delete's question when other lead motions run ``name`` ('' when none does)."""
    users = used_in(scene, name)
    if not users:
        return ""
    return f"“{name}” is used in {', '.join(users)} – remove its bars there too?"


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
    plan = core.show_every_function([(lm.name, lm.seconds) for lm in lms], start,
                                    leave_out=core.not_in_menu(lms))   # task 0572d: hidden ones are not played
    for name, a, b, t, sec in plan:
        lm = scene.fresing.lead_motions[name]
        label = (lm.description.strip() or lm.name) if (anim.fin_captions and a < b) else ""
        add_step(scene, anim, lm, a, b, start=t, seconds=sec, label=label)
    return len(plan)


def and_back(scene, anim) -> list:
    """"And back again" (task 0852e): the steps that take this film's lead motions back to where it found them, added
    after its movements (``core.there_and_back``). Each starts From where it is, so nothing jumps; they are ordinary
    steps: a later change of the way out does not change them. Returns the new steps' labels ([] = all are back)."""
    from . import animation
    way, busy, lib = [], [], lib_of(scene)
    for b in sorted((x for x in anim.blocks if x.enabled), key=lambda x: x.start):
        lm = find(scene, b.lead) if b.kind == "LEAD" else None
        if lm is not None and usable(scene, lm, lib):
            p0 = float(b.lead_from)
            if b.lead_use_from:
                p0 = step_start(scene, lm, b, *places_before(scene, anim, b))[0]
            way.append((lm.name, p0, step_to(scene, b, lm)[0], float(b.start), float(b.duration), b.easing))
        elif b.kind in animation.MOTION_KINDS or b.kind == "MOTOR":
            busy.append((float(b.start), float(animation.block_end(b))))
    labels = []
    for name, to, start, seconds, easing in core.there_and_back(way, busy):
        b = add_step(scene, anim, find(scene, name), 0.0, to, start=start, seconds=seconds, use_from=True)
        b.easing = easing
        labels.append(animation.block_label(b))
    return labels


def step_label(b) -> str:
    a = "where it is" if b.lead_use_from else f"{b.lead_from:.0f} %"
    to = b.lead_stop if b.lead_stop else f"{b.lead_to:.0f} %"
    return f"{b.lead or 'Lead motion'}: {a} → {to}"


def step_to(scene, b, lm=None) -> tuple[float, str]:
    """(slider % a Lead motion step goes to, '' or the warning): its stop when it names one (``core.stop_named``,
    task 0572b), else To. A stop that is gone: the step goes to To, and says so."""
    if not b.lead_stop:
        return float(b.lead_to), ""
    lm = lm if lm is not None else find(scene, b.lead)
    st = core.stop_named(to_core(lm), b.lead_stop) if lm is not None else None
    if st is not None:
        return min(max(float(st.at), 0.0), 100.0), ""
    return float(b.lead_to), (f"the stop “{b.lead_stop}” of “{b.lead}” is no longer there – the step goes to "
                              f"{b.lead_to:.0f} %")


def _moves(scene, x) -> set:
    """The joints a step sets (Move joint, Run motor, Lead motion, Pose); others: none."""
    s = scene.fresing
    if x.kind in ("JOINT", "MOTOR"):
        return {x.joint} if x.joint else set()
    if x.kind == "LEAD":
        lm = find(scene, x.lead)
        return set(leaf_joints(scene, lm)) if lm is not None else set()
    if x.kind == "POSE":
        pose = s.poses.get(x.pose)
        from . import loops
        return {v.joint for v in pose.joints if not ((j := s.joints.get(v.joint)) and loops.is_worked(j))} \
            if pose is not None else set()                                      # (a closed ring's own joints: no step's)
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


def start_state(scene, anim) -> dict:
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
    st = start_state(scene, anim)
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
            lib = lib_of(scene)
            names = {j.name for j in usable(scene, lm, lib)}
            to, _w = step_to(scene, x, lm)
            end = core.values(to_core(lm), to, lib)
            for n, v in end.items():
                if n in names and n in st:
                    st[n] = v
            pos[lm.name] = to
    return st, pos


def step_start(scene, lm, b, current: dict, lead_pos: dict) -> tuple[float, dict]:
    """(slider % the step starts at, {joint: offset} it eases away): From where it is = from the joints' places
    (``core.start_from``); From % = that position, and offsets are where the joints jump."""
    lib = lib_of(scene)
    names = {j.name for j in usable(scene, lm, lib)}
    cur = {n: v for n, v in current.items() if n in names}
    c = to_core(lm)
    if b.lead_use_from:
        return core.start_from(c, cur, near=lead_pos.get(lm.name, float(lm.position)), lib=lib)
    p0 = float(b.lead_from)
    v = core.values(c, p0, lib)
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
    lib = lib_of(scene)
    rows = usable(scene, lm, lib)
    for n, why, owner in left_out_owned(scene, lm, lib):
        warnings.append(f"'{label}': the row '{n}' of '{owner}' is left out ({why})")
    p1, why = step_to(scene, b, lm)
    if why:
        warnings.append(f"'{label}': {why}")
    if not rows:
        return
    c = to_core(lm)
    names = []
    for j in rows:
        if j.name not in names and j.name in jstate:
            names.append(j.name)
    p0, off = step_start(scene, lm, b, {n: jstate[n] for n in names}, lead_pos)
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
    easing, go = b.easing, (lambda p: p)
    if easing == "MACHINE":                     # (its ramp may be typed in seconds: the way done is worked out here)
        easing, go = "LINEAR", animation.ease_of(b, span / animation.fps_of(anim))
    for f in range(f0, f0 + span + 1):
        v = core.step_values_from(c, p0, p1, easing, go((f - f0) / span), keep, lib)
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
