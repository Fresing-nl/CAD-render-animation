"""Presets of vehicles on their wheels (task 0847b): a set-up kept in a file and put on another model – no Blender.

**A preset** = a vehicle's text (``vehicle_rig.py``: wheels, steering, suspension, springs, speeds) without the project: its
part ids are short names of its own, and for each of its parts it knows the name, the place and the size in the vehicle.

**On another model** (``match``) every place of the preset looks for its part: the same name, size and place = sure; the same name and
size somewhere else (a longer wheelbase) = sure as long as there are as many of them; anything less = a question with the
candidates (``Ask``). ``apply`` makes the text for that model; the places its parts really stand at are measured anew there by the
caller (``blender/vehicle_presets.py``).

File: ``.frvehicle``, JSON, ``FORMAT``. ``PresetError`` says in words why one cannot be read.
"""

from __future__ import annotations

import copy
import json
import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import vehicle_rig as V
from .words import plural

EXT = ".frvehicle"
FORMAT = 1
KIND = "vehicle set-up"
NEAR = 0.02                     # m: a part this near its place in the preset stands there
ALIKE = 0.02                    # share of its size (and 3 mm) a part may differ and still be the same one
CLOSE = 0.35                    # share: a part this different can still be asked about
MOST_ASKED = 8                  # candidates offered per question
SPEEDS = {"top": (0.1, 100.0), "back": (0.1, 30.0), "acc": (0.05, 20.0), "dec": (0.05, 20.0)}      # m/s, m/s²
LIKE = {"CAR": ("car", ""), "TRUCK": ("truck", ""), "CRANE": ("crane", ""), "FORKLIFT": ("forklift", "")}
LOCAL = ("frame", "round", "sig", "joints", "left_out")       # of one model, not of the vehicle


class PresetError(ValueError):
    """A file that cannot be used; the message is a sentence for the user."""


@dataclass
class Preset:
    name: str
    spec: dict                          # a vehicle's text with the preset's own part names
    parts: dict                         # own part name -> {"name", "box": [lo xyz, hi xyz] in the vehicle's frame, m}
    notes: list = field(default_factory=list)


# ------------------------------------------------------------------------------------------------ speeds

def speeds_of(spec: dict) -> dict:
    """{"top", "back", "acc", "dec"} in m/s and m/s²: the text's own, else those of a usual vehicle of its class."""
    from . import drive_car  # noqa: F401 - (registers its kinds)
    from . import drive_models
    from . import vehicle_ride as R
    q = drive_models.make(*LIKE[R.class_of(spec)]).spec
    out = {k: float(getattr(q, k)) for k in SPEEDS}
    out.update(_speeds(spec.get("speeds")))
    return out


def _speeds(d) -> dict:
    out = {}
    for k, (lo, hi) in SPEEDS.items():
        v = d.get(k) if isinstance(d, dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            out[k] = min(max(float(v), lo), hi)
    return out


# ------------------------------------------------------------------------------------------------ making and reading one

def renamed(spec: dict, to) -> dict:
    """The text with every part id through ``to`` (id -> id, or None = that part leaves its list)."""
    out = copy.deepcopy(spec)
    for lst in V.part_lists(out):
        lst[:] = [n for n in (to(k) for k in lst) if n]
    return out


def make(spec: dict, names: dict, name: str) -> Preset:
    """A preset of a vehicle that is set up; ``names``: part id -> its name in the model."""
    sig = spec.get("sig") or {}
    if not sig:
        raise PresetError("Set the vehicle up first: press Set it up")
    ids = list(dict.fromkeys(k for lst in V.part_lists(spec) for k in lst))
    own = {k: f"p{n + 1}" for n, k in enumerate(ids)}
    sp = renamed({k: v for k, v in spec.items() if k not in LOCAL}, own.get)
    sp["speeds"] = {k: round(v, 4) for k, v in speeds_of(spec).items()}
    sp["name"] = name
    return Preset(name, sp, {own[k]: {"name": str(names.get(k, "")), "box": [float(x) for x in sig[k]]} for k in ids if k in sig})


def text(p: Preset) -> str:
    return json.dumps({"fresing": KIND, "format": FORMAT, "name": p.name, "vehicle": p.spec, "parts": p.parts},
                      ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def read(data: str) -> Preset:
    """A preset from a file's text; what is left out of it is said in ``notes``. PresetError in words."""
    try:
        d = json.loads(data)
    except (ValueError, RecursionError):
        raise PresetError("This file cannot be read: it is damaged, or no vehicle preset") from None
    if isinstance(d, dict) and d.get("fresing") == "vehicle":              # (0883m: same ending, another thing)
        raise PresetError("This is a vehicle made in Fresing Render, no set-up of wheels: open it in 5 Scene & Render > Vehicles > Add vehicle…, under Mine")
    if not isinstance(d, dict) or d.get("fresing") != KIND:
        raise PresetError("This is no vehicle preset (.frvehicle) of Fresing Render")
    f = d.get("format")
    if not isinstance(f, int) or isinstance(f, bool) or f < 1:
        raise PresetError("This vehicle preset is damaged: it does not say which format it has")
    if f > FORMAT:
        raise PresetError("This vehicle preset was saved by a newer Fresing Render: update the app to use it")
    sp = d.get("vehicle")
    bad = V.problems(sp)
    if bad:
        raise PresetError(f"This vehicle preset is damaged: {bad[0]}")
    wrong = [n.text for n in V.check(sp) if n.bad]
    if wrong:
        raise PresetError(f"This vehicle preset cannot be set up: {wrong[0]}")
    parts, notes = {}, []
    for k, q in (d.get("parts") or {}).items() if isinstance(d.get("parts"), dict) else ():
        b = q.get("box") if isinstance(q, dict) else None
        if isinstance(b, list) and len(b) == 6 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                                                       for x in b) and all(b[i] <= b[i + 3] for i in range(3)):
            parts[str(k)] = {"name": str(q.get("name") or ""), "box": [float(x) for x in b]}
    lost = V.all_parts(sp) - set(parts)
    if lost:
        raise PresetError(f"This vehicle preset is damaged: {plural(len(lost), 'part')} without a place")
    if sp.get("speeds") is not None:
        got = _speeds(sp["speeds"])
        if got != sp["speeds"]:
            notes.append("a speed that cannot be was left out or made to fit")
        sp["speeds"] = got
    for k in LOCAL:
        sp.pop(k, None)
    name = str(d.get("name") or sp.get("name") or "Vehicle").strip()[:80]
    return Preset(name, sp, parts, notes)


# ------------------------------------------------------------------------------------------------ on another model

def plain(name: str) -> str:
    """A part's name without what a CAD program adds to a copy or a version: "Tyre v8", "Tyre:2", "Tyre (3)", "Tyre.001"."""
    s = re.sub(r"[_\s]+", " ", str(name)).strip().lower()
    while True:
        t = re.sub(r"(?:\s+v\d+|\s*:\d+|\s*\(\d+\)|\.\d{3})$", "", s).strip()
        if t == s or not t:
            return s
        s = t


@dataclass
class Ask:
    """A place of the preset the app is not sure about: ``part`` (the preset's name of it), in words, the candidates' ids –
    the likeliest first."""
    part: str
    words: str
    ids: list


@dataclass
class Match:
    turn: np.ndarray                    # 4 x 4: the vehicle's frame -> the frame ``parts`` came in
    ids: dict                           # the preset's part -> the model's id: sure
    asks: list
    gone: list                          # the preset's parts that are not in this model

    @property
    def sure(self) -> bool:
        return not self.asks


def places(spec: dict) -> dict:
    """{part: "Front left wheel" …}: what each part of a text is, in words."""
    out: dict = {}
    say = dict((r, w) for rows in V.ROLES.values() for r, w, _n in rows)
    say.update(dict(V.MORE_ROLES), knuckle="upright")
    for i, a in enumerate(spec["axles"]):
        beam = a.get("beam") or {}
        for r, w in (("parts", "axle"), ("springs", "axle's spring"), ("track_rod", "track rod")):
            for k in beam.get(r) or ():
                out[k] = f"{V.axle_name(spec, i)} {w}"
        for s in V.sides_of(a):
            d = a["sides"][s]
            for k in d["wheel"]["parts"]:
                out[k] = f"{V.wheel_words(spec, i, s)} wheel"
            for r in V.ROLE_KEYS:
                for k in d.get(r) or ():
                    out[k] = f"{V.wheel_words(spec, i, s)} {say.get(r, r)}"
    for k, w in (("steering_wheel", "Steering wheel"), ("rack", "Steering rack")):
        for q in (spec.get(k) or {}).get("parts") or ():
            out[q] = w
    return out


def _boxes(parts: list) -> np.ndarray:
    return np.array([[*p[2], *p[3]] for p in parts], float).reshape(-1, 6)


def _turned(B: np.ndarray, k: int) -> np.ndarray:
    """Boxes seen in a frame turned by k x 90° about z."""
    for _ in range(k % 4):
        B = np.column_stack([B[:, 1], -B[:, 3], B[:, 2], B[:, 4], -B[:, 0], B[:, 5]])
    return B


def _quarter(k: int) -> np.ndarray:
    M = np.eye(4)
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[k % 4]
    M[:2, :2] = [[c, -s], [s, c]]
    return M


def match(preset: Preset, parts: list) -> Match:
    """``parts``: [(id, name, lo xyz, hi xyz)] of the model in any level frame (z up, m). Which of them the preset's are."""
    want = list(preset.parts)
    if not want or not parts:
        return Match(np.eye(4), {}, [], want)
    W = np.array([preset.parts[k]["box"] for k in want], float)
    wn = [plain(preset.parts[k]["name"]) for k in want]
    have, hn = _boxes(parts), [plain(p[1]) for p in parts]
    same_name = np.array([[a == b and bool(a) for b in hn] for a in wn])
    ws = W[:, 3:] - W[:, :3]
    best = None
    for k in range(4):
        H = _turned(have, k)
        hs = H[:, 3:] - H[:, :3]
        dev = np.abs(ws[:, None] - hs[None]).max(2)
        big = np.maximum(ws.max(1), 1e-3)[:, None]
        alike = dev <= np.maximum(0.003, ALIKE * big)
        cw, ch = (W[:, :3] + W[:, 3:]) / 2, (H[:, :3] + H[:, 3:]) / 2
        d = ch[None] - cw[:, None]
        pairs = np.nonzero(same_name & alike)
        if not len(pairs[0]):
            pairs = np.nonzero(alike)
        shift, votes = _shift(d[pairs])
        off = np.linalg.norm(d - shift, axis=2)
        there = alike & (off < NEAR)
        n = int((there & same_name).any(1).sum()) * 2 + int(there.any(1).sum())
        if best is None or n > best[0]:
            best = (n, k, shift, alike, off, dev / big)
    _n, k, shift, alike, off, rel = best
    M = np.eye(4)
    M[:3, 3] = shift
    turn = _quarter(k) @ M                                     # vehicle -> turned frame -> the parts' own frame
    say = places(preset.spec)
    ids: dict = {}
    free = np.ones(len(parts), bool)

    def take(i: int, j: int) -> None:
        ids[want[i]] = parts[j][0]
        free[j] = False
    for i in np.argsort([off[i][same_name[i] & alike[i]].min(initial=9e9) for i in range(len(want))], kind="stable"):
        c = np.nonzero(same_name[i] & alike[i] & (off[i] < NEAR) & free)[0]
        if len(c):
            take(int(i), int(c[np.argmin(off[i][c])]))
    # the same part elsewhere (a longer wheelbase, a wider track): as many of them as the preset has -> in order, sure
    for name in dict.fromkeys(wn):
        rows = [i for i in range(len(want)) if wn[i] == name and want[i] not in ids]
        cols = [j for j in range(len(parts)) if free[j] and any(same_name[i, j] and alike[i, j] for i in rows)]
        if rows and len(rows) == len(cols):
            for i, j in _pairs(off, rows, cols):
                if alike[i, j]:
                    take(i, j)
    # the rest is asked: a part that stands there under another name or is called so but looks a little different
    asks, gone = [], []
    for i in range(len(want)):
        if want[i] in ids:
            continue
        reach = max(0.5, 1.5 * float(ws[i].max()))
        c = [j for j in range(len(parts)) if free[j] and (same_name[i, j] and rel[i, j] < CLOSE or
                                                          rel[i, j] < CLOSE and off[i, j] < min(reach, 0.25) or alike[i, j] and off[i, j] < reach)]
        c.sort(key=lambda j: off[i, j] + 2.0 * rel[i, j] - (0.5 if same_name[i, j] else 0.0))
        if c:
            asks.append(Ask(want[i], f"{say.get(want[i], 'Part')} – '{preset.parts[want[i]]['name']}' in the preset", [parts[j][0] for j in c[:MOST_ASKED]]))
        else:
            gone.append(want[i])
    return Match(turn, ids, asks, gone)


def _shift(d: np.ndarray) -> tuple:
    """(the shift most pairs agree on, how many): the densest spot of the differences."""
    if not len(d):
        return np.zeros(3), 0
    if len(d) > 4000:
        d = d[:: len(d) // 4000 + 1]
    best = (0, d[0])
    cells: dict = {}
    for q in np.round(d / 0.05).astype(int):
        cells[tuple(q)] = cells.get(tuple(q), 0) + 1
    for cell in sorted(cells, key=lambda c: -cells[c])[:12]:
        near = np.abs(d - np.array(cell) * 0.05).max(1) < 0.06
        if int(near.sum()) > best[0]:
            best = (int(near.sum()), np.median(d[near], axis=0))
    return best[1], best[0]


def _pairs(off: np.ndarray, rows: list, cols: list) -> list:
    out, rows, cols = [], list(rows), list(cols)
    while rows and cols:
        i, j = min(((i, j) for i in rows for j in cols), key=lambda q: off[q])
        out.append((i, j))
        rows.remove(i)
        cols.remove(j)
    return out


def apply(preset: Preset, ids: dict) -> tuple:
    """(the text for the model, [what is not there, in words]); ``ids``: the preset's part -> the model's (sure ones and the
    answers; one that is missing is not in this model). PresetError when no wheel is left."""
    say, notes = places(preset.spec), []
    used: set = set()

    def to(k):
        n = ids.get(k)
        if n is None or n in used:
            return None
        used.add(n)
        return n
    sp = renamed(preset.spec, to)
    for i, a in enumerate(preset.spec["axles"]):
        for s in V.sides_of(a):
            if not sp["axles"][i]["sides"][s]["wheel"]["parts"]:
                del sp["axles"][i]["sides"][s]
                notes.append(f"the {V.wheel_words(preset.spec, i, s).lower()} wheel is not in this model")
    if not any(V.sides_of(a) for a in sp["axles"]):
        raise PresetError(f"No wheel of '{preset.name}' was found in this model: set it up with Set up a vehicle…")
    lost = sorted({say[k].lower() for k in V.all_parts(preset.spec) if ids.get(k) is None and k in say and not say[k].endswith("wheel")})
    notes += [f"no {w}" for w in lost]
    for k in ("steering_wheel", "rack"):
        if k in sp and not sp[k].get("parts"):
            sp.pop(k)
    return sp, notes
