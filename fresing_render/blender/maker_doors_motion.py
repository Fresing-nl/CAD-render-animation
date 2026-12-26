"""The workshop's doors in lead motions (task 0622c; DESIGN §5 and §10 R1 / R8 of prep P0622).

* **"Open the doors"** (``open_doors``, the button ``fresing.maker_open_doors``): ONE lead motion that opens every door
  of the workshop, one after the other – a row per door (sorted by opening id), 0 → fully open (a hinged leaf to 90°,
  or less when it opens less far), overlapping staggered windows (door i of n from i/(n+1) to (i+2)/(n+1) of the
  slider), easing Smooth, stage 1, 8 s. Pressed again it refreshes the same lead motion (doors added or gone since);
  its seconds, description and the animation steps that play it stay.
* **R1 – a door made again keeps its rows.** A change of what a door IS (roller → sectional, a gate's style, a single
  leaf's hand) makes it again with a new joint (``maker_doors``: another kind, often another name). ``after`` – in
  ``maker_workshop.AFTER`` right behind ``maker_doors.finish`` – moves every lead-motion row that named the old joint
  to the new one as a share of travel (fully open stays fully open). What a door's joints were is kept on the scene
  (``RECORD``: joint → opening, shape, upper limit), written after every change of the workshop – derived data, never
  upgraded: a project without it simply has nothing to move at its first change.
* **R8 – a row past its door's limits.** A door that got smaller keeps its joint; its new limits clamp a row that
  reaches past them. ``note`` (in ``lead_motions.NOTES``) gives the lead motion's status one line naming the door.

Nothing here runs while a lead motion plays or an animation is built: the rows are plain joint rows (0309).
"""

from __future__ import annotations

import json
import math

from . import joints, lead_motions
from . import maker_doors as MD
from . import maker_workshop as MW
from ..core import lead_motions as core

NAME = "Open the doors"
SECONDS = 8.0
DESCRIPTION = "The workshop's doors open, one after the other."
LM_TAG = "fr_ws_doors_lm"           # on the lead motion this module made (a refresh finds it again after a rename)
RECORD = "fr_ws_door_joints"        # on the scene: JSON {joint: [opening id, door shape, upper limit]}
HINGED_OPEN = math.radians(90.0)    # a hinged leaf opens this far in "Open the doors" (or less, by its limit)
TIMES: dict = {}                    # the last refresh's / remap's numbers (tests, the report)


# ----------------------------------------------------------------------------------------------------------------------
# "Open the doors"
# ----------------------------------------------------------------------------------------------------------------------

def _open_to(j) -> float:
    """How far "Open the doors" opens a door's joint: a slide to its upper limit, a hinge to 90° (or its limit)."""
    lo, hi = joints.limits(j)
    return hi if j.kind == "SLIDE" else min(hi, HINGED_OPEN)


def rows(scene) -> list:
    """The rows of "Open the doors": one per door that has a joint, sorted by opening id (o2 before o10)."""
    ds = sorted(MD.doors(scene), key=lambda ob: _oid_key(ob[MD.DOOR_TAG]))
    found = [(ob[MD.DOOR_TAG], MD.joint(scene, ob[MD.DOOR_TAG])) for ob in ds]
    found = [(oid, j) for oid, j in found if j is not None]
    n = len(found)
    out = []
    for i, (_oid, j) in enumerate(found):
        a, b = 100.0 * i / (n + 1), 100.0 * (i + 2) / (n + 1)
        out.append(core.Row(j.name, 0.0, _open_to(j), round(a, 4), round(b, 4), "SMOOTH", 1))
    return out


def _oid_key(oid: str):
    digits = "".join(c for c in oid if c.isdigit())
    return (int(digits) if digits else 0, oid)


def find(scene):
    """The lead motion "Open the doors" this module made (by its tag; else one of that name), or None."""
    lms = scene.fresing.lead_motions
    for lm in lms:
        if lm.get(LM_TAG):
            return lm
    return lms.get(NAME)


def open_doors(scene):
    """Make "Open the doors", or refresh it when it is there. Returns ``(lead motion, made: bool)``. Raises
    ``ValueError`` (a sentence) when the workshop has no door that opens."""
    new_rows = rows(scene)
    if not new_rows:
        raise ValueError("The workshop has no doors that open: add a door, a gate, a roller or a sectional door.")
    lm = find(scene)
    made = lm is None
    if made:
        lm = lead_motions.add(scene, NAME, new_rows, seconds=SECONDS, description=DESCRIPTION)
    else:
        lead_motions.set_rows(lm, new_rows)
        s = scene.fresing
        s.lead_index = next(i for i, x in enumerate(s.lead_motions) if x == lm)
    lm[LM_TAG] = True
    TIMES.update(rows=len(new_rows), made=made)
    return lm, made


# ----------------------------------------------------------------------------------------------------------------------
# R1: a door made again – its rows move to its new joint
# ----------------------------------------------------------------------------------------------------------------------

def _read(scene) -> dict:
    try:
        d = json.loads(scene.get(RECORD, "") or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def record(scene) -> dict:
    """{joint name: [opening id, door shape, upper limit]} of every door's joints as they stand now."""
    out = {}
    for door in MD.doors(scene):
        oid = door[MD.DOOR_TAG]
        shape = door.get(MD.SHAPE_TAG, "")
        for name in set(MD.joint_names(scene, oid).values()):
            j = joints.find(scene, name)
            if j is not None:
                out[name] = [oid, shape, float(joints.limits(j)[1])]
    return out


def remap(scene, old: dict) -> int:
    """Rows naming a joint of a door that was made again (its shape changed, or its joint is gone while the door
    stands) go to the door's new joint, their values as a share of travel. Returns how many rows moved."""
    now = {door[MD.DOOR_TAG]: door for door in MD.doors(scene)}
    moves = {}                                   # old joint name -> (new joint, old upper)
    for name, entry in old.items():
        try:
            oid, shape, upper = entry
        except (TypeError, ValueError):
            continue
        door = now.get(oid)
        if door is None:
            continue                             # the door went: its rows stay and say "missing"
        if door.get(MD.SHAPE_TAG, "") == shape and joints.find(scene, name) is not None:
            continue                             # the same door (moved or resized: its limits followed – R8)
        j = MD.joint(scene, oid)
        if j is not None:
            moves[name] = (j, float(upper))
    n = 0
    if not moves:
        return n
    with lead_motions.quiet():
        for lm in scene.fresing.lead_motions:
            for r in lm.rows:
                if lead_motions.is_child(r) or r.joint not in moves:
                    continue
                j, upper = moves[r.joint]
                new = float(joints.limits(j)[1])
                k = new / upper if abs(upper) > 1e-9 else 0.0
                r.joint = j.name
                r["v0"], r["v1"] = float(r.v0) * k, float(r.v1) * k
                n += 1
    return n


def after(scene, ws=None, names=None) -> None:
    """``maker_workshop.AFTER`` (behind ``maker_doors.finish``): move the rows of doors made again, then record the
    doors' joints for the next change."""
    old = _read(scene)
    moved = remap(scene, old) if old else 0
    new = record(scene)
    if new != old:
        if new:
            scene[RECORD] = json.dumps(new, sort_keys=True)
        elif RECORD in scene:
            del scene[RECORD]
    TIMES["remapped"] = moved


# ----------------------------------------------------------------------------------------------------------------------
# R8: a row past its door's limits – one line in the lead motion's status
# ----------------------------------------------------------------------------------------------------------------------

def note(scene, lm) -> str:
    """'' or "past the limits of <door joint>" when a row of ``lm`` moves a door's joint beyond its limits (the door
    got smaller after the row was made: the joint stops at its limit)."""
    rec = _read(scene)
    if not rec:
        return ""
    for r in lm.rows:
        if lead_motions.is_child(r) or r.joint not in rec:
            continue
        j = joints.find(scene, r.joint)
        if j is not None and (joints.outside_limits(j, r.v0) or joints.outside_limits(j, r.v1)):
            return f"past the limits of {j.name}"
    return ""


# ----------------------------------------------------------------------------------------------------------------------

def register() -> None:
    if after not in MW.AFTER:
        i = MW.AFTER.index(MD.finish) + 1 if MD.finish in MW.AFTER else 0
        MW.AFTER.insert(i, after)                # right behind the doors' joints are made
    if note not in lead_motions.NOTES:
        lead_motions.NOTES.append(note)


def unregister() -> None:
    if after in MW.AFTER:
        MW.AFTER.remove(after)
    if note in lead_motions.NOTES:
        lead_motions.NOTES.remove(note)
    TIMES.clear()

