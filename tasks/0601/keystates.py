"""Study 0601 – prototype of "pose to pose" (key states) on top of today's animation steps. NOT app code.

A key state at time t is an ORDINARY step of today's kinds whose END is t (start + duration = t). Nothing new is
saved: start / duration / pose / xview_from / xview_to / camera / lead_to keep their meaning (study 0416 (b)). What is
new is only who writes them: a drop, a moved key or a removed key writes the start and duration of that step and of
the next key on the same track.

Tracks (one chain of key states each; kinds on different tracks overlap freely, as steps do today):
    motion          Go to pose, Lead motion (stop / %), Back to CAD
    camera          Camera (move, or a cut)
    xview:<name>    Explode to view <name> at a %
Instant kinds (Show, Hide) and fades are single marks, no chain.

Run inside the real app through tasks/0601/server.py (``mod`` = the app's module by name).
"""
import bpy

EPS = 1e-4
MODES = ("FILL", "OWN", "SPEED")           # between two keys: the move fills the gap | takes its own time right before
#                                            the key and holds before | as long as the slowest joint needs at real speed
SPEED = {"ROTATE": 0.35, "SLIDE": 0.25}    # rad/s (20 deg/s) and m/s: study defaults, a pick on the page


def _m(name):
    import importlib
    import sys
    tail = "fresing_render.blender.animation"
    full = next(k for k in sys.modules if k.endswith(tail))      # the app's package, whatever Blender named it
    return importlib.import_module(full[:-len("animation")] + name)


def track_of(b) -> str:
    if b.kind in ("POSE", "LEAD", "CAD"):
        return "motion"
    if b.kind == "CAMERA":
        return "camera"
    if b.kind == "XVIEW":
        return "xview:" + b.xview
    return ""


def end_of(b) -> float:
    return _m("animation").block_end(b)


def keys(anim, track: str) -> list:
    """The key states of one track: (time, index of the step), by time."""
    out = [(end_of(b), i) for i, b in enumerate(anim.blocks) if b.enabled and track_of(b) == track]
    return sorted(out)


def _values(scene, b) -> dict:
    """joint name -> value a motion key holds (a pose's joints; a lead motion's at its %)."""
    if b is None:
        return {j.name: 0.0 for j in scene.fresing.joints}
    if b.kind == "POSE":
        pose = scene.fresing.poses.get(b.pose)
        return dict(_m("states").pose_targets(scene, pose)[0]) if pose else {}
    return {}


def speed_seconds(scene, prev, new_values: dict, speed=SPEED) -> float:
    """How long the move takes when every joint runs at its real speed: the slowest joint decides."""
    before = _values(scene, prev)
    need = 0.0
    for j in scene.fresing.joints:
        if j.name in new_values:
            d = abs(new_values[j.name] - before.get(j.name, 0.0))
            need = max(need, d / speed.get(j.kind, 0.3))
    return need


def drop_key(scene, anim, kind: str, name: str, t: float, mode: str = "FILL", own: float = 2.0, pct: float = 100.0,
             easing: str = "SMOOTH", cut: bool = False) -> dict:
    """Drop ``name`` (a pose, a camera object's name, an exploded view, a lead motion) on the time line at ``t`` s.
    Returns what was written, in words a result line could show."""
    A = _m("animation")
    track = {"POSE": "motion", "LEAD": "motion", "CAD": "motion", "CAMERA": "camera"}.get(kind, "xview:" + name)
    ks = keys(anim, track)
    same = next((i for tt, i in ks if abs(tt - t) < EPS), None)
    prev = max(((tt, i) for tt, i in ks if tt < t - EPS), default=None)
    nxt = min(((tt, i) for tt, i in ks if tt > t + EPS), default=None)
    prev_end = prev[0] if prev else 0.0
    prev_b = anim.blocks[prev[1]] if prev else None
    said = []
    if same is not None:                      # a drop on a key that is there: that key now holds the new state
        b = anim.blocks[same]
        said.append("replaced the key at %.2f s" % t)
    else:
        b = anim.blocks.add()
        b.kind = kind
        b.start_rule, b.length_rule = "AT", "OWN"
    b.easing = easing
    if kind == "POSE":
        b.pose = name
    elif kind == "XVIEW":
        b.xview = name
        b.xview_from = prev_b.xview_to if prev_b is not None else 0.0
        b.xview_to = pct
    elif kind == "CAMERA":
        b.camera = scene.objects.get(name)
        b.camera_mode = "CUT" if (cut or (prev is None and t < EPS)) else "MOVE"
    elif kind == "LEAD":
        b.lead = name
        b.lead_use_from, b.lead_to = True, pct
    if same is None:
        if A.is_instant(b):
            start = t
        elif mode == "OWN":
            start = max(prev_end, t - own)
        elif mode == "SPEED" and kind == "POSE":
            need = speed_seconds(scene, prev_b, _values(scene, b))
            start = max(prev_end, t - need)
            if t - prev_end < need - EPS:
                said.append("needs %.1f s at real speed, only %.1f s free: faster than real" % (need, t - prev_end))
        else:
            start = prev_end
        b.start = round(start, 3)
        b.duration = 0.0 if A.is_instant(b) else round(t - start, 3)
        if nxt is not None:                   # dropped between two keys: the next move now starts from this state
            n = anim.blocks[nxt[1]]
            if not A.is_instant(n) and n.start < t:
                n.start, n.duration = round(t, 3), round(nxt[0] - t, 3)
                said.append("the move to the next key now starts here")
            if kind == "XVIEW":
                n.xview_from = pct
    anim.blocks_index = list(anim.blocks).index(b) if same is None else same
    A.resolve_times(anim)
    return {"track": track, "start": round(b.start, 3), "end": round(end_of(b), 3), "said": said}


def move_key(scene, anim, track: str, t_old: float, t_new: float) -> bool:
    """Drag a key state along the time line: its move ends later / earlier, the next move starts there."""
    A = _m("animation")
    ks = keys(anim, track)
    at = next((n for n, (tt, _i) in enumerate(ks) if abs(tt - t_old) < EPS), None)
    if at is None:
        return False
    lo = ks[at - 1][0] if at else 0.0
    hi = ks[at + 1][0] if at + 1 < len(ks) else 1e9
    t_new = min(max(t_new, lo), hi)           # a key never passes its neighbours (a pick: or it swaps places)
    b = anim.blocks[ks[at][1]]
    if A.is_instant(b):
        b.start = round(t_new, 3)
    else:
        b.start = round(min(b.start, t_new), 3)
        b.duration = round(t_new - b.start, 3)
    if at + 1 < len(ks):
        n = anim.blocks[ks[at + 1][1]]
        if not A.is_instant(n):
            n.start, n.duration = round(t_new, 3), round(ks[at + 1][0] - t_new, 3)
    A.resolve_times(anim)
    return True


def remove_key(scene, anim, track: str, t: float) -> bool:
    """Take a key state out: the move to the next key starts where the removed one started."""
    A = _m("animation")
    ks = keys(anim, track)
    at = next((n for n, (tt, _i) in enumerate(ks) if abs(tt - t) < EPS), None)
    if at is None:
        return False
    b = anim.blocks[ks[at][1]]
    start = b.start
    if at + 1 < len(ks):
        n = anim.blocks[ks[at + 1][1]]
        if not A.is_instant(n):
            n.start, n.duration = round(start, 3), round(ks[at + 1][0] - start, 3)
            if n.kind == "XVIEW":
                n.xview_from = b.xview_from
    anim.blocks.remove(ks[at][1])
    A.resolve_times(anim)
    return True


def _ease(u: float, easing: str) -> float:
    u = min(max(u, 0.0), 1.0)
    if easing == "LINEAR":
        return u
    if easing == "EASE_IN":
        return u * u
    if easing == "EASE_OUT":
        return 1.0 - (1.0 - u) ** 2
    return u * u * (3.0 - 2.0 * u)


def scrub(scene, anim, t: float) -> int:
    """Show the motion track at time ``t`` WITHOUT a Build: the joints are set to the state between the two keys
    round t (the same joints.set_value a slider uses). Returns how many joints were set."""
    J = _m("joints")
    ks = keys(anim, "motion")
    cur = {j.name: 0.0 for j in scene.fresing.joints}
    for tt, i in ks:
        b = anim.blocks[i]
        if b.kind != "POSE":
            continue
        target = _values(scene, b)
        if t >= tt:
            cur.update(target)
            continue
        if t > b.start:
            u = _ease((t - b.start) / max(b.duration, 1e-9), b.easing)
            for k, v in target.items():
                cur[k] = cur.get(k, 0.0) + (v - cur.get(k, 0.0)) * u
        break
    n = 0
    for j in scene.fresing.joints:
        if j.name in cur and not j.follows:
            J.set_value(j, cur[j.name])
            n += 1
    return n


def table(anim) -> list:
    """Every key state, per track: what a "key states" view of the time line would draw."""
    out = []
    for b in anim.blocks:
        tr = track_of(b)
        if tr:
            what = b.pose if b.kind == "POSE" else (b.camera.name if b.kind == "CAMERA" and b.camera else
                                                   "%s %d %%" % (b.xview, b.xview_to) if b.kind == "XVIEW" else b.lead)
            out.append((tr, round(end_of(b), 2), b.kind, what, round(b.start, 2), round(b.duration, 2), b.easing))
    return sorted(out)
