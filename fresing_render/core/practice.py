"""The practice path (task 0766): the lessons to do in order before building a machine set-up by hand – how long each
takes and a tick once it is done. No Blender, no network library.

``PATH`` = (lesson id, the way to take it, minutes, what to watch for) in order; the minutes are what an agent that had
not seen the lessons needed in the real app, rounded up (task 0766's check, ``tasks/0766-practice-path.md``). ``LOOK``
= sample projects only to look at (View).

What is kept: ``<config>/fresing_practice.json`` = {"done": {lesson id: {"mode": "BUILD" | "SHOW", "minutes": n,
"on": "YYYY-MM-DD"}}} – a lesson counts as done when it reached its last step in Build it yourself (Show me only
watches: it is noted, but gives no tick).
"""

from __future__ import annotations

import json
import os

FILE = "fresing_practice.json"

#: (lesson id, the way – "BUILD" Build it yourself / "SHOW" Show me –, minutes, a short note)
PATH = (
    ("basics_animate", "BUILD", 6, "cameras and a camera flight"),
    ("crane", "BUILD", 20, "joints, looks, an animation, a lead motion"),
    ("film", "BUILD", 12, "three cameras, steps after and beside each other"),
    ("mill", "BUILD", 15, "steps 1–5 are the slide axes; the rest is milling"),
    ("winch", "BUILD", 15, "a drawn wire over sheaves, kept tight, a swivel"),
    ("lay", "BUILD", 20, "a cable from a carousel into the sea"),
)

#: sample projects to look at with View (tour sets): (set id, what it shows)
LOOK = (
    ("linkage", "a mechanism"),
    ("gantry", "a CNC gantry"),
    ("moving_cable", "a cable on a moving part"),
    ("spool", "drums and carousels"),
)


def path_file(config_dir: str) -> str:
    return os.path.join(config_dir, FILE)


def read(config_dir: str) -> dict:
    """The kept state (an empty one when there is no file or it cannot be read)."""
    try:
        with open(path_file(config_dir), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {"done": {}}
    done = data.get("done") if isinstance(data, dict) else None
    out = {}
    for k, v in (done.items() if isinstance(done, dict) else ()):
        if isinstance(k, str) and isinstance(v, dict) and v.get("mode") in ("BUILD", "SHOW"):
            try:
                minutes = max(0, min(10_000, int(v.get("minutes", 0))))
            except (TypeError, ValueError, OverflowError):
                minutes = 0
            out[k] = {"mode": v["mode"], "minutes": minutes, "on": str(v.get("on", ""))[:10]}
    return {"done": out}


def write(config_dir: str, state: dict) -> None:
    os.makedirs(config_dir, exist_ok=True)
    tmp = path_file(config_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"done": state.get("done", {})}, fh, indent=1, sort_keys=True)
    os.replace(tmp, path_file(config_dir))


def finished(state: dict, lesson_id: str, mode: str, seconds: float, today: str) -> dict:
    """The state with ``lesson_id`` reached its end in ``mode`` after ``seconds``. A Build it yourself result is never
    replaced by a Show me one (Show me only watches)."""
    done = dict(state.get("done", {}))
    was = done.get(lesson_id)
    if mode == "SHOW" and was is not None and was.get("mode") == "BUILD":
        return {"done": done}
    done[lesson_id] = {"mode": mode, "minutes": max(1, int(round(seconds / 60.0))), "on": today[:10]}
    return {"done": done}


def ticked(state: dict, lesson_id: str) -> bool:
    """Done the path's way: Build it yourself reached its end."""
    v = state.get("done", {}).get(lesson_id)
    return v is not None and v.get("mode") == "BUILD"


def total_minutes() -> int:
    return sum(m for _id, _how, m, _note in PATH)


def problems(lesson_ids, set_ids) -> list:
    """What the path names that is not there (a test asks it): lessons and View sets."""
    out = [f"practice path: no lesson '{lid}'" for lid, _how, _m, _n in PATH if lid not in lesson_ids]
    out += [f"practice path: no sample project '{sid}'" for sid, _n in LOOK if sid not in set_ids]
    return out
