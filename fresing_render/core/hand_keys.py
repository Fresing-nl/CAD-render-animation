"""Hand keys (task 0527, user tests M1): the keys an animator sets on a joint with I while an animation is built.

No Blender here. A hand key is (frame, value) on one joint of one animation; Build lays the steps' keys first and the
hand keys on top (``lay``): a hand key replaces a key of the steps on its frame, and the key before it, when that key
holds its value (CONSTANT), runs smoothly into the hand key instead (BEZIER) – so the joint moves through the hand key
rather than jumping to it. The hand key itself runs smoothly (BEZIER) to the key after it. The same rule is used when
the key is set (the curve already built) and at every Build, so both give the same keys.

The store (``read`` / ``dump``): JSON on the scene, {animation: {joint id: {"name": joint name, "keys": [[frame,
value], …]}}} – the user's own work, kept until Forget (6 Animation) or Alt+I takes it away; Stop animation keeps it.

A step that moves the joint and gets another start or length carries the hand keys inside it along (``carry``): the
windows of the steps that moved the joint at its last Build (step id, first frame, last frame) against the same steps
now. ``carry`` gives None when they cannot be matched one to one (a step added, removed, switched off, or two steps
that changed places): the keys then stay on their frames.
"""

from __future__ import annotations

import bisect
import json

KEY = "fr_anim_hand"               # on the scene: the hand keys (this module's store)
STEP_WINDOWS = "fr_anim_step_windows"   # on the scene: {animation: {joint id: [[step id, first, last frame], …]}}
STEP_ID = "fr_step_id"             # on an animation step (``FRAnimBlock``): its id for the windows above
SPANS = "#steps"                   # in an animation's windows (task 0551d): {step id: [first, last frame]} of every
#                                    switched-on step at that Build (a joint id never starts with '#')

SMOOTH = "BEZIER"                  # the hand key's own interpolation, and the held key's before it
HOLD = "CONSTANT"


def lay(keys: list, hand) -> list:
    """The steps' ``keys`` (sorted (frame, value, interpolation, easing[, handles]) tuples, as Build makes them) with the
    hand keys ``hand`` ((frame, value) pairs) laid on top. Returns a new sorted list; ``keys`` is not changed."""
    out = [tuple(k) for k in keys]
    for f, v in sorted((float(f), float(v)) for f, v in hand):
        frames = [k[0] for k in out]
        i = bisect.bisect_left(frames, f - 1e-6)
        key = (_frame(f), v, SMOOTH, "AUTO")
        if i < len(out) and abs(out[i][0] - f) < 1e-6:
            out[i] = key
        else:
            out.insert(i, key)
        if i > 0 and out[i - 1][2] == HOLD:
            prev = out[i - 1]
            out[i - 1] = (prev[0], prev[1], SMOOTH, prev[3])     # (its free handles, if any, are worked out again)
    return out


def _frame(f: float):
    r = round(f)
    return int(r) if abs(f - r) < 1e-6 else f


def put(entry_keys: list, frame: float, value: float) -> list:
    """The hand keys ``entry_keys`` with (``frame``, ``value``) set: a key on the same frame is replaced."""
    out = [[float(f), float(v)] for f, v in entry_keys if abs(float(f) - frame) > 1e-6]
    out.append([float(frame), float(value)])
    return sorted(out)


def drop(entry_keys: list, frame: float) -> tuple[list, bool]:
    """The hand keys without the one on ``frame``; True when there was one."""
    out = [[float(f), float(v)] for f, v in entry_keys if abs(float(f) - frame) > 1e-6]
    return out, len(out) != len(entry_keys)


def read(text) -> dict:
    """The store from its JSON text; anything broken reads as no hand keys (never an error)."""
    try:
        d = json.loads(text or "{}")
    except (TypeError, ValueError):
        return {}
    if not isinstance(d, dict):
        return {}
    out = {}
    for anim, joints in d.items():
        if not isinstance(joints, dict):
            continue
        clean = {}
        for jid, e in joints.items():
            try:
                keys = sorted([float(f), float(v)] for f, v in e.get("keys", []))
            except (TypeError, ValueError, AttributeError):
                continue
            if keys:
                clean[str(jid)] = {"name": str(e.get("name", "")), "keys": keys}
        if clean:
            out[str(anim)] = clean
    return out


def dump(store: dict) -> str:
    """The store as JSON text ('' when it holds nothing)."""
    store = {a: {j: e for j, e in js.items() if e.get("keys")} for a, js in store.items()}
    store = {a: js for a, js in store.items() if js}
    return json.dumps(store, sort_keys=True) if store else ""


def count(store: dict, anim: str) -> int:
    return sum(len(e["keys"]) for e in (store.get(anim) or {}).values())


def carry(frames, old: list, new: dict):
    """Where hand keys on ``frames`` go when the steps that moved their joint got other times.

    ``old``: [[step id, first, last frame], …] of the joint's last Build; ``new``: {step id: (first, last frame)} of
    the same steps now (a step that is gone or switched off is not in it). Returns the new frames (same order), or None
    when the steps cannot be matched one to one – then the keys stay where they are. A frame between two windows is
    spread evenly; after the last window it shifts with it; before the first it is spread between frame 1 and the
    window's new start (frame 1 stays frame 1). Task 0551d: the keys always keep their order – when a step moved to the
    very start leaves no room for the keys before it, or any other map would put two keys on one frame or swap them,
    None (they stay where they are)."""
    if not old:
        return None
    ids = [w[0] for w in old]
    if len(set(ids)) != len(ids) or any(not i or i not in new for i in ids):
        return None
    pairs = [((float(w[1]), float(w[2])), tuple(float(x) for x in new[w[0]])) for w in old]
    by_old = [i for i, _ in sorted(enumerate(pairs), key=lambda p: p[1][0])]
    by_new = [i for i, _ in sorted(enumerate(pairs), key=lambda p: p[1][1])]
    if by_old != by_new:                          # two steps changed places: no one-to-one map
        return None
    xs, ys = [], []
    for i in by_old:
        (a, b), (c, d) = pairs[i]
        for x, y in ((a, c), (b, d)):
            if xs and x == xs[-1] and y == ys[-1]:
                continue
            if xs and (x <= xs[-1] or y <= ys[-1]):
                return None
            xs.append(x)
            ys.append(y)
    if xs[0] > 1.0 and ys[0] > 1.0:
        xs.insert(0, 1.0)
        ys.insert(0, 1.0)
    elif xs[0] > 1.0 and any(float(f) < xs[0] - 1e-6 for f in frames):
        return None                               # (task 0694) the step moved to the very start: no room before it

    out = []
    for f in frames:
        f = float(f)
        if f < xs[0]:
            g = f
        elif f > xs[-1]:
            g = f + (ys[-1] - xs[-1])
        else:
            k = bisect.bisect_right(xs, f) - 1
            k = min(k, len(xs) - 2)
            x0, x1, y0, y1 = xs[k], xs[k + 1], ys[k], ys[k + 1]
            g = y0 + (f - x0) * (y1 - y0) / (x1 - x0) if x1 > x0 else y0
        r = round(g)
        out.append(float(r) if abs(g - r) < 1e-3 else g)
    order = sorted(range(len(out)), key=lambda i: float(frames[i]))
    for a, b in zip(order, order[1:]):            # (task 0551d) the keys keep their order, none land on one frame
        if float(frames[b]) - float(frames[a]) > 1e-6 and out[b] - out[a] <= 1e-6:
            return None
    return out


def predict(old: list, spans, now: dict) -> dict:
    """{step id: (first, last frame)} the joint's windows ``old`` ([[step id, first, last], …] of its last Build) will
    have at the next Build (task 0551d): each window keeps its share of its step – ``spans`` = {step id: [first, last]}
    of the whole steps at that Build, ``now`` = the same of the steps now. A step that kept its time keeps the joint's
    window exactly. Without ``spans`` (a Build before 0551d) the step's whole window, as before."""
    out = {}
    spans = spans if isinstance(spans, dict) else {}
    for w in old:
        if not w or w[0] not in now:
            continue
        sid, a, b = w[0], float(w[1]), float(w[2])
        n0, n1 = (float(x) for x in now[sid])
        span = spans.get(sid)
        if not span or len(span) != 2:
            out[sid] = (n0, n1)
            continue
        s0, s1 = float(span[0]), float(span[1])
        if abs(s0 - n0) < 1e-6 and abs(s1 - n1) < 1e-6:
            out[sid] = (a, b)
            continue
        k = (n1 - n0) / (s1 - s0) if s1 - s0 > 1e-9 else 1.0
        a2, b2 = round(n0 + (a - s0) * k), round(n0 + (b - s0) * k)
        out[sid] = (float(a2), float(max(b2, a2 + 1)))
    return out


def moves_text(joint: str, pairs) -> str:
    """One line of the question before a Build: ``pairs`` = [(old frame, new frame), …] of one joint."""
    parts = [f"{_fmt(a)} → {_fmt(b)}" for a, b in pairs]
    word = "key" if len(pairs) == 1 else "keys"
    return f"joint '{joint}': your {word} at frame {', '.join(parts)} (its step got another time)"


def _fmt(f: float) -> str:
    return f"{f:g}"
