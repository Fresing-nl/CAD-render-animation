"""Things for quays, ports and industrial yards (task 1015d): what there is and how one is asked for. No Blender.

A family is a file of this folder with a line ``THINGS = (…)``: it is found by itself. How to ask: ``tasks/1015/THINGS-API.md``
(the same for the garden's things of task 1015c); Blender draws them: ``blender/yard_things.py``.
"""

from __future__ import annotations

import difflib
import functools
import importlib
import pkgutil
import re
from dataclasses import dataclass, replace

import numpy as np

from .looks import LOOKS  # noqa: F401
from .base import CLOSE, COLOURS, FAR, LEVELS, LIMITS, NEAR, Args, Draw, Mesh, Thing, turn_z

__all__ = ["CLOSE", "COLOURS", "FAR", "LEVELS", "LIMITS", "NEAR", "Info", "Thing", "ask", "colour_of", "draw", "families", "info", "nearest",
           "shape_key", "things"]

_OWN = ("thing", "size", "colour", "wear", "number")


@functools.lru_cache(maxsize=1)
def families() -> dict:
    """{family's file: its things} – every module of this folder with a line ``THINGS``."""
    out = {}
    for m in sorted(m.name for m in pkgutil.iter_modules(__path__)):
        rows = getattr(importlib.import_module(f"{__name__}.{m}"), "THINGS", None)
        if rows:
            # Keep the quay model distinct from the domestic hose reel.
            out[m] = tuple(replace(t, id="quay_hose_reel") if t.id == "hose_reel" else t for t in rows)
    return out


@functools.lru_cache(maxsize=1)
def things() -> dict:
    """{id: Thing} of all families."""
    out = {}
    for rows in families().values():
        for t in rows:
            if t.id in out:
                raise ValueError(f"Two things are called {t.id}")
            out[t.id] = t
    return out


@functools.lru_cache(maxsize=1024)
def nearest(name: str) -> str:
    """The id closest to a word ("bollards" → "bollard")."""
    name = re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")
    T = things()
    if name in T:
        return name
    asked = {w.rstrip("s") for w in name.split("_") if w}
    best, most = "", -1.0
    for t in T.values():
        words = {w.rstrip("s") for w in re.split(r"[^a-z0-9]+", f"{t.id} {t.label} {t.words}".lower()) if w}
        score = 2.0 * len(asked & words) / max(1, len(asked)) + difflib.SequenceMatcher(None, name.replace("_", ""), t.id.replace("_", "")).ratio() + 2.0 * (name.replace("_", "").rstrip("s") == t.id.replace("_", "").rstrip("s"))
        if score > most:
            best, most = t.id, score
    return best


def ask(thing: str, size=None, colour: str = "", wear: float = 0.3, number: int = 0, **choices) -> dict:
    """A thing asked for, as a plain dict that can be kept in JSON. An unknown thing: ``KeyError``; a wrong choice: ``ValueError``."""
    if thing == "hose_reel":  # 1015d picture scripts
        thing = "quay_hose_reel"
    t = things()[thing]
    whole = [float(x) for x in t.size]
    if size is not None and t.least is not None:
        size = [float(x) for x in (size if hasattr(size, "__len__") else (size,))]
        if not all(np.isfinite(size)):
            raise ValueError(f"A size of {t.label} is no number")
        for k, x in enumerate(size[:len(whole)]):
            lo = t.least[k] if k < len(t.least) else whole[k]
            hi = t.most[k] if k < len(t.most) else whole[k]
            whole[k] = min(max(x, lo), hi)
    if colour and colour not in COLOURS and not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise ValueError(f"No colour {colour!r}")
    wear = float(wear)
    if not np.isfinite(wear):
        raise ValueError("wear is no number")
    out = {"thing": thing, "size": [round(x, 3) for x in whole], "colour": colour, "wear": round(min(max(wear, 0.0), 1.0), 3), "number": int(number)}
    for k, v in choices.items():
        if k not in t.choices:
            raise ValueError(f"{t.label} has no choice {k!r}")
        if v not in t.choices[k]:
            raise ValueError(f"{t.label}: {k} can be {', '.join(map(str, t.choices[k]))}, not {v!r}")
        out[k] = v
    return out


def _args(a: dict) -> tuple:
    t = things()[a["thing"]]
    picks = {k: a.get(k, v[0]) for k, v in t.choices.items()}
    return t, Args(t, a.get("size") or t.size, picks, int(a.get("number", 0)) % max(1, t.forms))


def shape_key(a: dict) -> tuple:
    """Two asks with the same key share one shape: colour, wear and most numbers are not in it."""
    t, g = _args(a)
    return (t.id, round(g.w, 3), round(g.d, 3), round(g.h, 3), *g.picks.values(), g.form)


def colour_of(a: dict) -> tuple:
    """The thing's own colour, linear (r, g, b)."""
    word = a.get("colour") or ""
    if not word:
        own = things()[a["thing"]].colours
        own = own(a) if callable(own) else own
        word = own[(int(a.get("number", 0)) * 7919 + 13) // 5 % len(own)]
    h = COLOURS.get(word, word)
    s = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in s)


def draw(a: dict, level: str = NEAR) -> Mesh:
    """The thing's shape at one level."""
    return _drawn(things()[a["thing"]], lambda: _args(a)[1], level)


def _drawn(t: Thing, args, level: str) -> Mesh:
    """Drawn as fine as the limit of its group allows: a thing with very many parts saves on their roundness first."""
    most = LIMITS[t.group][level]
    for thrift in range(4):
        g = args()
        d = Draw(level, seed=g.form, thrift=thrift)
        t.draw(d, g)
        if d.triangles() <= most:
            break
    d.keep(most)
    return d.mesh()


@dataclass(frozen=True)
class Info:
    outline: tuple               # what it covers on the ground, corner by corner, anticlockwise
    height: float
    box: tuple                   # (lowest corner, highest corner)
    free: tuple                  # outlines beside it that must stay empty
    door: tuple | None           # (x, y, width)
    at_wall: str
    back: float                  # the wall's face for one that hangs or leans: y
    on: str
    deep: float                  # how far below the ground it is drawn
    flat: bool                   # a mark on the ground: nothing to bump into


@functools.lru_cache(maxsize=4096)
def _info(key: tuple) -> tuple:
    T = things()[key[0]]
    picks = dict(zip(T.choices, key[4:-1]))
    g = Args(T, key[1:4], picks, key[-1])
    lo, hi = _drawn(T, lambda: Args(T, key[1:4], picks, key[-1]), NEAR).box()
    free = tuple(tuple((float(x), float(y)) for x, y in o) for o in T.free(g)) if T.free else ()
    return tuple(map(float, lo)), tuple(map(float, hi)), free


def info(a: dict) -> Info:
    """What whoever places it must know, measured on the shape itself."""
    t = things()[a["thing"]]
    lo, hi, free = _info(shape_key(a))
    r3 = [round(x, 4) for x in (*lo, *hi)]
    x0, y0, z0, x1, y1, z1 = r3
    return Info(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), z1, ((x0, y0, z0), (x1, y1, z1)), free, None, t.at_wall, y1, t.on, max(0.0, -z0), t.flat)


def placed(outline, at, heading: float) -> list:
    """An outline where the thing stands."""
    R = turn_z(heading)[:2, :2]
    return [tuple(R @ np.asarray(p, float) + np.asarray(at[:2], float)) for p in outline]
