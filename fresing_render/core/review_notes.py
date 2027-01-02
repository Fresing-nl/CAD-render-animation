"""Film notes (1040a). Plain values only. Seconds from frame 1 in the review folder."""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass

from . import review_store as store
from . import review_things as things

OPEN = ("open", "to fix", "being fixed", "look again")
STATES = {"start": ("to fix", "being fixed"), "fixed": ("being fixed", "look again"),
          "close": ("look again", "closed")}
ANSWERS = {"fix": "to fix", "later": "later", "ignore": "ignored"}
NOTE_ID = re.compile(r"n-([wx]-[0-9a-f]{8,16})-[0-9a-f]{12}")


@dataclass(frozen=True)
class Window:
    id: str
    name: str
    start: float
    end: float
    joint: str = ""
    target: float = 0


def anchor(windows, t, prefer=()):
    """Keep the other simultaneous steps too. In a gap keep both banks of the pause."""
    active = [w for w in windows if w.start <= t <= w.end]
    if active:
        active.sort(key=lambda w: (w.id not in prefer, w.end == t and w.start < t))
        w = active[0]
        length = w.end - w.start
        return dict(t=t, step=w.id, name=w.name, f=(t - w.start) / length if length else 0,
                    length=length, joint=w.joint, target=w.target, also=[x.id for x in active[1:64]])
    left = max((w for w in windows if w.end < t), key=lambda w: w.end, default=None)
    right = min((w for w in windows if w.start > t), key=lambda w: w.start, default=None)
    dt = t - (left.end if left else 0)
    return dict(t=t, after=left.id if left else "", before=right.id if right else "", dt=dt,
                g=dt / (right.start - t + dt) if right else 0)


def locate(point, windows):
    """Return seconds, confidence and a sentence. Never pick one of two equal ids."""
    t = point["t"]
    by_id = {}
    for w in windows:
        by_id[w.id] = w if w.id not in by_id else None
    if "step" in point:
        w = by_id.get(point["step"])
        if not w:
            return t, "lost", f'Cannot find step “{point["name"]}” for certain. Still at {t:.2f} s.'
        length = w.end - w.start
        now = w.start + point["f"] * length
        old = point["length"]
        if abs(length - old) > .1 * old + 1e-6:
            return now, "look", f"{w.name} changed from {old:.2f} to {length:.2f} s. Look again."
        if w.joint != point["joint"] or not math.isclose(w.target, point["target"], abs_tol=1e-6):
            return now, "look", f"The target of {w.name} changed. Look again."
        also = {v.id for v in windows if v.start <= now <= v.end and v.id != w.id}
        if set(point["also"]) != also:
            return now, "look", "Different steps run together here now."
    else:
        left, right = by_id.get(point["after"]), by_id.get(point["before"])
        if (point["after"] and not left) or (point["before"] and not right):
            return t, "lost", f"A step beside this pause is gone. Still at {t:.2f} s."
        start = left.end if left else 0
        if right and right.start <= start:
            return t, "look", "The pause is gone."
        now = start + (point["g"] * (right.start - start) if right else point["dt"])
        if any(w.start <= now <= w.end for w in windows):
            return now, "look", "A step runs here now."
    if abs(now - t) > 1e-5:
        return now, "moved", f"Moved with the film from {t:.2f} to {now:.2f} s."
    return now, "ok", ""


def _seconds(x):
    return type(x) in (float, int) and 0 <= x <= 1_048_574


def _words(x, limit=2000):
    return isinstance(x, str) and len(x) <= limit and store.clean(x) == x


def _valid(note):
    at = note["at"]
    if "arrow" in note:
        arrow = note["arrow"]
        if not isinstance(arrow, list) or len(arrow) != 4 or not all(_seconds(v) and v <= 1 for v in arrow):
            return False
    if not (_seconds(at["t0"]) and _seconds(at["t1"]) and at["t1"] >= at["t0"]):
        return False
    if at["anim"] is not None and (not things.is_link(at["anim"]) or at["anim"]["kind"] != "animation"
                                   or not things.is_id(at["anim"].get("id")) or not _words(at["anim"].get("name"))):
        return False
    if "camera" in at and (not things.is_link(at["camera"]) or at["camera"]["kind"] != "camera"):
        return False
    for p in (at["a"], at["b"]):
        if not _seconds(p["t"]):
            return False
        if "step" in p:
            if not (things.is_id(p["step"]) and _words(p["name"]) and _seconds(p["length"])
                    and _seconds(p["f"]) and p["f"] <= 1 and _words(p["joint"])
                    and type(p["target"]) in (int, float) and math.isfinite(p["target"])
                    and isinstance(p["also"], list) and all(things.is_id(k) for k in p["also"])):
                return False
        elif not (_words(p["before"]) and _words(p["after"]) and _seconds(p["dt"])
                  and _seconds(p["g"]) and p["g"] <= 1):
            return False
    return (all(_words(note[k]) for k in ("scene", "text", "by", "source", "t"))
            and isinstance(note["links"], list) and len(note["links"]) <= 64
            and all(things.is_link(lk) and "name" in lk and "id" in lk for lk in note["links"]))


def apply(note, line, owner):
    """Fold a single event. A request to close is never a close."""
    action = line.get("action")
    if not isinstance(action, str) or not _words(line.get("by", "")):
        return False
    writer = line["w"]
    if line["e"] == "links":
        i = line.get("index")
        can_edit = writer == note["w"] or (note["w"].startswith("x-") and writer == owner)
        if (not can_edit or type(i) is not int or not 0 <= i < len(note["links"])
                or action not in ("keep", "drop")):
            return False
        note["decisions"][i] = "kept" if action == "keep" else "dropped"
        return True
    if line["e"] != "answer" and (writer != note["w"] or line["e"] != "state"):
        return False
    reason, who = line.get("reason", ""), line.get("who", "")
    if not _words(reason) or not _words(who) or (action == "ignore" and not reason):
        return False
    if writer.startswith("x-") or (action in ("later", "ignore", "close") and writer not in (owner, note["w"])):
        note["request"] = f'{line.get("by", "A colleague")} asks to {action}'
        return True
    if action in ANSWERS:
        note.update(assigned_by=line.get("by", ""), what=action, who=who if action == "fix" else "", state=ANSWERS[action])
    elif action == "reopen":
        note.update(state="to fix", what="fix")
    elif action in STATES and note["state"] == STATES[action][0]:
        note["state"] = STATES[action][1]
    else:
        return False
    note.update(reason=reason, answered_by=line.get("by", ""), answered_at=line.get("t", ""), request="")
    return True


def fold(lines, owner, scene):
    notes = {}
    for line in lines:                  # Store.read has put the counters in order
        key = line["id"]
        match = NOTE_ID.fullmatch(key)
        if not match:
            continue
        if line["e"] == "note":
            if key in notes or match[1] != line["w"] or line.get("scene") != scene:
                continue
            try:
                if not _valid(line):
                    continue
            except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
                continue
            notes[key] = dict(line, decisions=["proposed"] * len(line["links"]), state="open", what="", who="",
                              reason="", request="", assigned_by="", answered_by="", answered_at="")
        elif key in notes:
            apply(notes[key], line, owner)
    return list(notes.values())


def loads(data: bytes):
    """RV5 interchange boundary. No file names, commands, ids to resolve or actions."""
    if len(data) > 2_000_000:
        raise store.Refused("The notes file is larger than 2 MB")
    try:
        rows = json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise store.Refused("Cannot read the notes file") from exc
    if not isinstance(rows, list) or len(rows) > 500:
        raise store.Refused("A notes file can hold up to 500 notes")
    for row in rows:
        if not (isinstance(row, dict) and set(row) == {"text", "by", "stamp", "t0", "t1"}
                and _words(row["text"]) and row["text"] and _words(row["by"]) and _words(row["stamp"], 64)
                and _seconds(row["t0"]) and _seconds(row["t1"]) and row["t0"] <= row["t1"]):
            raise store.Refused("A note must contain only words, a writer, a stamp and two times")
    return rows


def dumps(notes):
    rows = [dict(text=n["text"], by=n["by"], stamp=n["id"], t0=n["at"]["t0"], t1=n["at"]["t1"]) for n in notes]
    data = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    loads(data)
    return data


def meeting(notes):
    rows = []
    for n in notes:
        who = n["assigned_by"] if n["who"] == "me" else n["who"]
        links = [name for name, d in zip(n["names"], n["decisions"]) if d != "dropped"]
        title = (n["at"].get("anim") or {}).get("name", "")
        details = " · ".join(filter(None, (title, n["state"], who, n["reason"], n["request"], *links)))
        author = "By the app" if n.get("source", "").startswith("app:") else n["by"]
        rows.append(f'{n["start"]:.2f}–{n["end"]:.2f} s · {author} · {n["text"]}\n    {details} {n["warning"]}')
    return "\n".join(rows)
