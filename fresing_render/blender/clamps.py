"""A step's value cut by its joint's limit, said in words (task 0558; 0550 row 12, owner's pick P6 (b)).

A joint with Limits on stops at its limit whatever a step asks: a program to X 20 on a joint with Max 10 mm keys 20 and
Blender holds it at 10. Build keeps the FIRST such cut per joint and step and the side panel shows one line in the
step's box and in the joint's row: "Clamped by the joint's limit at 10 mm – the step takes it to 20 mm". A G-code step
also names the machine's travel check (4 Motion > CNC machine > Machine).

What Build found is kept on the scene as ``fr_clamps`` (derived: the next Build writes it again) and is shown only while
that same animation is built. Joint and pose steps are read from their settings after the Build (``after_bake``); Move cylinder, Lead
motion and G-code steps ``note`` it while they make their keys (their values come from a program or a slider).
"""

from __future__ import annotations

import json

from ..core import units
from . import joints

KEY = "fr_clamps"
_PENDING: list = []                 # what steps noted during the Build going on


def text_of(j, v: float) -> str:
    if j.kind == "ROTATE":
        return units.show(v, "angle", mdec=2, trim=True)
    return units.show(v, "size", mdec=2, trim=True)


def _limit_hit(j, v: float):
    """The limit ``v`` is cut to, or None when it is within (or the joint has no limits / is a motor / follows)."""
    if j is None or j.follows or not joints.outside_limits(j, v):
        return None
    return joints.clamp(j, v)


def note(b, j, wanted: float, where: str = "", gcode: bool = False) -> None:
    """A step (``b``) asked ``j`` for ``wanted`` beyond its limit (called during a Build; the first per step + joint
    is kept)."""
    lim = _limit_hit(j, wanted)
    if lim is None:
        return
    from .animation import _step_id, block_label
    sid = _step_id(b)
    if any(r["step"] == sid and r["joint"] == j.name for r in _PENDING):
        return
    _PENDING.append({"step": sid, "label": block_label(b), "joint": j.name, "limit": float(lim),
                     "wanted": float(wanted), "where": where, "gcode": bool(gcode)})


def note_stroke(b, j, cuts) -> None:
    """Keep both ends in metres, so the step and joint also show the reached stroke after Build."""
    from .animation import _step_id, block_label
    _PENDING.append({"step": _step_id(b), "label": block_label(b), "joint": j.name, "strokes": cuts})


def stroke_text(cuts) -> str:
    def size(v):
        return units.show(v, "size", mdec=2, trim=True)
    return " ".join(f"The step asks for a stroke of {size(wanted)}. The rod stops at {size(actual)} because {why}."
                    for wanted, actual, why in cuts)


def drop_pending() -> None:
    _PENDING.clear()


def after_bake(scene, anim, info: dict | None = None) -> list:
    """After a Build of ``anim``: the clamps of its joint and pose steps, with what the other steps noted; kept on the
    scene and added to the Build's warnings once each. Returns the rows."""
    from . import animation, states
    rows = list(_PENDING)
    _PENDING.clear()
    s = scene.fresing
    seen = {(r["step"], r["joint"]) for r in rows}

    def add(b, j, wanted):
        lim = _limit_hit(j, wanted)
        if lim is None:
            return
        sid = animation._step_id(b)
        if (sid, j.name) in seen:
            return
        seen.add((sid, j.name))
        rows.append({"step": sid, "label": animation.block_label(b), "joint": j.name, "limit": float(lim),
                     "wanted": float(wanted), "where": "", "gcode": False})

    for b in anim.blocks:
        if not b.enabled:
            continue
        try:
            if b.kind == "JOINT":
                j = s.joints.get(b.joint)
                if j is None or j.follows:
                    continue
                a, z = animation._block_values(j, b)
                add(b, j, z)
                if not b.use_from:
                    add(b, j, a)
            elif b.kind == "POSE":
                pose = s.poses.get(b.pose)
                if pose is None:
                    continue
                values, _d = states.pose_targets(scene, pose)
                for j in s.joints:
                    if j.name in values:
                        add(b, j, values[j.name])
        except (AttributeError, KeyError, RuntimeError, TypeError):
            continue
    scene[KEY] = json.dumps({"anim": anim.name, "rows": rows})
    if info is not None:
        ws = info.setdefault("warnings", [])
        for r in rows:
            ws.append(f"'{r['label']}': {line_for(scene, r)}")
    return rows


def rows(scene) -> list:
    """The clamps of the animation built now ([] when none is built, or another one)."""
    raw = scene.get(KEY)
    if not isinstance(raw, str):
        return []
    try:
        data = json.loads(raw)
    except ValueError:
        return []
    built = getattr(scene.fresing, "anim_baked", "")
    if not built or data.get("anim") != built:
        return []
    return [r for r in data.get("rows", []) if isinstance(r, dict) and "joint" in r]


def line_for(scene, r: dict) -> str:
    """One line: "Clamped by the joint's limit at 10 mm – the step takes 'X' to 20 mm"."""
    if r.get("strokes"):
        return stroke_text(r["strokes"])
    j = joints.find(scene, r["joint"])
    if j is None:
        return f"Clamped by the joint's limit – '{r['joint']}'"
    lim, want = text_of(j, r["limit"]), text_of(j, r["wanted"])
    if r.get("gcode"):
        at = f" ({r['where']})" if r.get("where") else ""
        return (f"Clamped by the joint's limit at {lim} – the program takes '{j.name}' to {want}{at}. "
                "The machine's travel check: CNC machine > Machine")
    return f"Clamped by the joint's limit at {lim} – the step takes '{j.name}' to {want}"


def for_step(scene, b) -> list[str]:
    from .animation import _step_id
    sid = _step_id(b)
    if not sid:
        return []
    return [line_for(scene, r) for r in rows(scene) if r.get("step") == sid]


def for_joint(scene, name: str) -> str:
    """The first clamp of joint ``name`` in the built animation, with its step's name ("" when none)."""
    for r in rows(scene):
        if r.get("joint") == name:
            if r.get("strokes"):
                return f"'{r['label']}' – {stroke_text(r['strokes'])}"
            j = joints.find(scene, name)
            if j is None:
                return ""
            return f"Clamped at {text_of(j, r['limit'])} in '{r['label']}' (asked {text_of(j, r['wanted'])})"
    return ""
