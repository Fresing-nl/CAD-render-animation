"""The practice path (task 0766): the lessons to do in order before building a machine set-up by hand – how long each
takes and a tick once it is done. No Blender, no network library.

``PATH`` = (lesson id, the way to take it, minutes, what to watch for) in order; the minutes are what an agent that had
not seen the lessons needed in Build it yourself in the real app on the 4-core web machine, rounded up (task 0766's
check, ``tasks/0766-practice-path.md``): Animate a camera ~2 min, A short film 5.3, Winch 11.6, Lay vessel 11.5.
Crane and Milling were followed but not timed: 15 is an estimate from their 13–14 steps against Winch and Lay.
Task 0771 added the part "Cable lay" (``PARTS``): Winch, Drums, Tensioners, Lay vessel, Cable into the sea, The ship
at sea - the new lessons' minutes measured the same way: a follower in the real app, Build it yourself (task
0771's report: drums 10.6, tensioner 16.1, into_sea 10.7, ship_at_sea ~11).
Task 0772 added second_end (9.5 min) and lay_film (14.5 min), measured the same way.
``LOOK`` = sample projects only to look at (View).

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
    ("basics_animate", "BUILD", 3, "cameras and a camera flight"),
    ("crane", "BUILD", 15, "joints, looks, an animation, a lead motion"),
    ("film", "BUILD", 6, "three cameras, steps after and beside each other"),
    ("mill", "BUILD", 15, "steps 1–5 are the slide axes; the rest is milling"),
    # ----- Cable lay (task 0771) -----
    ("winch", "BUILD", 12, "a drawn wire over sheaves, kept tight, a swivel"),
    ("drums", "BUILD", 11, "a winch drum with its level wind, a carousel with its arm"),
    ("tensioner", "BUILD", 16, "tracks from their wheels, the pads closing on the cable"),
    ("lay", "BUILD", 12, "a cable from a carousel into the sea"),
    ("into_sea", "BUILD", 11, "layback, MBR, the current, the touch-down in view"),
    ("ship_at_sea", "BUILD", 11, "ocean type, vessel motion, the wake, the sea changed after Build"),
    ("second_end", "BUILD", 10, "keep tight, the moving hang-off, let go onto the seabed, a pulley reached later"),
    ("lay_film", "BUILD", 14, "a lay as a client film: lead motion, cameras, captions, logo, the 3D page"),
)

#: the path's parts (task 0771): (title, the first lesson of the part) - the Learn window puts the title above it
PARTS = (
    ("", "basics_animate"),
    ("Cable lay", "winch"),
)

#: sample projects to look at with View (tour sets): (set id, what it shows)
LOOK = (
    ("linkage", "a mechanism"),
    ("gantry", "a CNC gantry"),
    ("moving_cable", "a cable on a moving part"),
    ("spool", "drums and carousels"),
)


def part_starting(lesson_id: str) -> str | None:
    """The title of the path's part that starts with ``lesson_id`` ("" for the first, unnamed part), None when no part
    starts there."""
    return next((title for title, first in PARTS if first == lesson_id), None)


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


def minutes_left(state: dict) -> int:
    """The minutes of the path's lessons not ticked yet (task 0766, the independent tester: "about 88 min in all"
    stayed the same as rows were ticked)."""
    return sum(m for lid, _how, m, _note in PATH if not ticked(state, lid))


def problems(lesson_ids, set_ids) -> list:
    """What the path names that is not there (a test asks it): lessons and View sets."""
    out = [f"practice path: no lesson '{lid}'" for lid, _how, _m, _n in PATH if lid not in lesson_ids]
    out += [f"practice path: no sample project '{sid}'" for sid, _n in LOOK if sid not in set_ids]
    ids = [lid for lid, *_ in PATH]
    out += [f"practice path: part '{t}' starts at '{lid}', not on the path" for t, lid in PARTS if lid not in ids]
    return out
