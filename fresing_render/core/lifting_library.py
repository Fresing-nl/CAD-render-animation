"""Lifting equipment library (task 0190, Lifting lane L2): the user's own cranes, forklifts, hoists and rigging gear as
plain files – plain Python, no Blender.

One item = one folder: ``<name>/<name>.json`` + the model (``.step``/``.stp``, ``.glb``, ``.obj``, ``.fbx``) + an
optional picture (``.png``/``.jpg``/``.jpeg``/``.webp``). Copying the folder shares the item. The user's library is
``prefs.library_dir("Lifting equipment")`` (the Blender side passes it in); the built-ins are read-only in
``fresing_render/data/lifting/<class>/`` (task 0191) and carry ``"sample": true``.

The file (study 0180 section 4)::

    {
      "format": "fresing-lifting-equipment",   # required
      "format_version": "1.0",                 # "major.minor"; a higher major is refused, a lower one upgraded
      "kind": "mobile_crane",                  # required: what it is (KINDS lists the known ones; others are kept)
      "class": "AT-100",                       # size class (the app's class names, never a make)
      "name": "AT-100",                        # required: the name shown in the app
      "units": {"mass": "t", "length": "m"},   # every mass / length below is in these (t, kg, lb / m, mm, ft)
      "mass": {"carrier": 30.0, ...},          # mass per moving group (or one number)
      "cog": {"carrier": [0.5, 0, 1.2], ...},  # centre of gravity per group (or one [x, y, z]) in the model's frame
      "rig": {...},                            # the render-kit sheet's joints / cylinders / poses, by part names
      "charts": [                              # load charts, one per configuration (lifting.chart_from_dict)
        {"config": {"boom": 30.4, "counterweight": 40, "outriggers": 7.0, "hs": 1.5},
         "radius": [8, 10, 12], "capacity": [36.0, 29.5, null],     # null = a gap: not allowed there
         "wind_max": 9.8, "includes_hook_block": false, "interpolate": false}],
      "hook_blocks": [{"name": "main", "mass": 0.85, "sheaves": 5}],
      "outriggers": {...}, "tracks": {...}, "axles": {...},          # footprint data for checks C5 / C6
      "wll": 8.0,                              # rigging gear: working load limit (or {"straight": 8.0, "choke": 6.4})
      "limits": {...},                         # slew range, angles …
      "sample": true,                          # built-ins and unchanged copies of them: SAMPLE DATA
      "derived_from": "sha256:…",              # a copy of a sample: the sample's chart hash (chart_hash)
      "source": "maker chart no. …, entered by …, date"
    }

Config keys: ``boom``, ``jib``, ``outriggers`` in the length unit, ``counterweight`` in the mass unit, ``hs``
(significant wave height) always in metres; other keys are kept as they are. Fields this version does not know are
kept on write and named in a note. Messages are plain sentences; refused chart entries name their row.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field

from . import lifting

FORMAT = "fresing-lifting-equipment"
FORMAT_VERSION = "1.0"
MAJOR = 1
# task 0479: format 1.1 = only additions – kind "rigging_set" (``rigging.graph``: a set as nodes + links,
# core/lifting_set.py) and the gear kinds of the Lifting gear window. A file of those kinds is written as 1.1, every
# other file stays 1.0 (so an older app reads it without a note). This app reads up to READS.
READS = "1.1"
KINDS_1_1 = ("rigging_set", "lever_hoist", "beam_clamp", "eye_bolt", "swivel_point", "hook", "master_link",
             "quad_set", "heave_unit",
             "a_frame")          # task 0858b: an A-frame on a ship's deck (core/lifting_frame.py)

MODEL_EXTS = (".step", ".stp", ".glb", ".obj", ".fbx")
PICTURE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
BUILTIN_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "lifting")

KINDS = (
    "mobile_crane", "crawler_crane", "knuckle_boom_crane", "other_crane", "offshore_crane", "vessel_crane", "overhead_crane",
    "tower_crane", "forklift", "telehandler", "chain_hoist", "spreader_beam", "lifting_frame", "sling", "shackle",
    "hook_block", "lifting_tool",
    "sling_standard",            # task 0657a: a company's sling table – no gear piece, written as 1.1
) + KINDS_1_1
FIELDS = (
    "format", "format_version", "kind", "class", "name", "units", "mass", "cog", "rig", "charts", "hook_blocks",
    "outriggers", "tracks", "axles", "wll", "limits", "sample", "derived_from", "source", "made_from",
    "footprint",                 # task 0203: an own crane without outriggers or tracks – its support area (m)
    "reeving",                   # task 0232: the hoist rope's falls over head and block sheaves, the winch drum (mm)
    "rigging",                   # task 0232: a sling set's, shackle's or spreader's own numbers (core/lifting_gear)
    "slings", "id", "version",   # task 0657a: a sling table (core/sling_standard)
    "saved_by", "saved_on",      # task 0833c: who saved a sling table, and when
    "winch",                     # task 0858b: the hoist winch's numbers and modes (core/lifting_deck.winch_problems)
    "tilt_charts",               # task 0858b: an A-frame's load per tilt angle (core/lifting_frame.Table)
    "stands_on",                 # task 0858b: "vessel" = it is made to stand on a ship's deck
)
FRAME_CHART = "For an A-frame use Set up a crane… > Load per tilt."
SAMPLE_STILL = ("These are still the sample's charts: the SAMPLE mark stays. Enter the chart of your real equipment "
                "first.")
NEWER = "Made with a newer Fresing Render (format {v}) – update the app"


class LibraryError(ValueError):
    """A refusal, in plain words."""


# ---------------------------------------------------------------------------------------------------------------------
# Small helpers

def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _no_constants(name):
    raise ValueError(f"{name} is not a number")


MAX_DIGITS = 40     # a whole number in an equipment file: longer is damage, and the sums with it would stop the app
MAX_DEPTH = 64      # lists and objects inside each other (a real file has about 6)


class _Damaged(ValueError):
    """Valid JSON that no real equipment file holds (``str`` says what)."""


def _json_int(text: str) -> int:
    if len(text.lstrip("-")) > MAX_DIGITS:
        raise _Damaged(f"it has a number of {len(text.lstrip('-'))} digits")
    return int(text)


def _load_json(path: str):
    """The file's JSON; a ValueError for anything that cannot be read, numbers and nesting no real file has too."""
    deep = "its lists are nested too deeply"
    with open(path, encoding="utf-8-sig") as fh:
        try:
            data = json.load(fh, parse_constant=_no_constants, parse_int=_json_int)
        except RecursionError:
            raise _Damaged(deep) from None
    level = [data]
    for _ in range(MAX_DEPTH):
        level = [v for x in level if isinstance(x, (dict, list))
                 for v in (x.values() if isinstance(x, dict) else x)]
        if not level:
            return data
    raise _Damaged(deep)


class UnitConflict(LibraryError):
    """Two different units for the same quantity in one declaration."""


def _one_unit(previous, unit, quantity):
    if previous is not None and previous != unit:
        raise UnitConflict(f"Both {previous} and {unit} are given for {quantity} – write only one {quantity} unit.")
    return unit


def units_of(data: dict, *, missing: str = "") -> tuple[str, str]:
    """The file's mass and length units. A sling table supplies a refusal for missing units; other files default to t, m."""
    u = data.get("units", {}) if isinstance(data, dict) else None
    if isinstance(u, dict):
        mass = u.get("mass", None if missing else "t")
        length = u.get("length", None if missing else "m")
    elif isinstance(u, (list, tuple, str)):
        mass = length = None
        parts = re.split(r"[\s,;/]+", u.strip()) if isinstance(u, str) else u
        for p in parts:
            if not isinstance(p, str):
                raise LibraryError(missing or "Each unit must be text.")
            if p in lifting.MASS_UNITS:
                mass = _one_unit(mass, p, "mass")
            elif p in lifting.LENGTH_UNITS:
                length = _one_unit(length, p, "length")
            elif p:
                raise LibraryError(f"Unknown unit '{p}' (masses: t, kg, lb; lengths: m, mm, ft).")
        if not missing:
            mass, length = mass or "t", length or "m"
    else:
        raise LibraryError(missing or """'units' must look like {"mass": "t", "length": "m"}.""")
    if missing and (mass is None or length is None):
        raise LibraryError(missing)
    if not isinstance(mass, str) or mass not in lifting.MASS_UNITS:
        raise LibraryError(f"Unknown mass unit '{mass}' (use t, kg or lb).")
    if not isinstance(length, str) or length not in lifting.LENGTH_UNITS:
        raise LibraryError(f"Unknown length unit '{length}' (use m, mm or ft).")
    return mass, length


def _version(v) -> tuple[int, int] | None:
    if not isinstance(v, str):
        return None
    m = re.fullmatch(r"\s*(\d+)(?:\.(\d+))?\s*", v)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else None


_BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def folder_name(name: str) -> str:
    """A folder / file name for an item's name that works on Windows."""
    s = _BAD_CHARS.sub("_", str(name)).strip().rstrip(". ")
    if not s:
        raise LibraryError("The item needs a name.")
    if s.split(".")[0].upper() in _RESERVED:
        s += "_"
    return s


def _inside(path: str, folder: str) -> bool:
    try:
        p, f = os.path.realpath(path), os.path.realpath(folder)
        return os.path.commonpath([p, f]) == f
    except ValueError:  # other drive on Windows
        return False


# ---------------------------------------------------------------------------------------------------------------------
# Upgrades: format major -> function that turns a dict of that major into the next one (in memory)

def _from_0(d: dict) -> dict:
    """Format 0 (the study's draft, no "format_version"): ``units`` was a list ["t", "m"]."""
    d = dict(d)
    if isinstance(d.get("units"), (list, tuple, str)):
        mass, length = units_of(d)
        d["units"] = {"mass": mass, "length": length}
    d["format_version"] = "1.0"
    return d


_UPGRADES = {0: _from_0}


# ---------------------------------------------------------------------------------------------------------------------
# The item

@dataclass
class Item:
    """One piece of equipment as read: its file's data (upgraded in memory) and what was found wrong with it."""

    data: dict
    folder: str = ""
    path: str = ""
    builtin: bool = False
    problems: list = field(default_factory=list)  # refusals: the item is listed but not used in checks
    warnings: list = field(default_factory=list)
    notes: list = field(default_factory=list)      # unknown fields, upgrades
    newer: bool = False                            # a newer format major: not read further, never written
    upgraded_from: str | None = None
    model: str | None = None
    picture: str | None = None
    unit_conflict: str = ""       # also disqualifies a matching row already stamped into a project

    @property
    def kind(self) -> str:
        return str(self.data.get("kind", "")) if isinstance(self.data, dict) else ""

    @property
    def cls(self) -> str:
        return str(self.data.get("class", "")) if isinstance(self.data, dict) else ""

    @property
    def name(self) -> str:
        if isinstance(self.data, dict) and isinstance(self.data.get("name"), str) and self.data["name"].strip():
            return self.data["name"]
        return os.path.basename(self.folder.rstrip("/\\")) if self.folder else ""

    @property
    def sample(self) -> bool:
        return is_sample(self)

    @property
    def ok(self) -> bool:
        return not self.problems


def new_item(kind: str, cls: str, name: str, mass_unit: str = "t", length_unit: str = "m", **fields) -> dict:
    """A new equipment file's data (not written yet)."""
    d = {"format": FORMAT, "format_version": FORMAT_VERSION, "kind": kind, "class": cls, "name": name,
         "units": {"mass": mass_unit, "length": length_unit}, "charts": [], "sample": False, "source": ""}
    d.update(fields)
    units_of(d)
    return d


def unknown_fields(data: dict) -> list[str]:
    return [k for k in data if k not in FIELDS] if isinstance(data, dict) else []


def _check_vec(v) -> bool:
    return isinstance(v, (list, tuple)) and len(v) == 3 and all(_num(x) for x in v)


def _read_charts(data: dict, mass: str, length: str, problems: list) -> list:
    charts = data.get("charts", [])
    if charts is None:
        return []
    if not isinstance(charts, list):
        problems.append("'charts' must be a list of charts.")
        return []
    out = []
    for i, d in enumerate(charts):
        if not isinstance(d, dict):
            problems.append(f"Chart {i + 1}: cannot be read (not a table of radius and capacity).")
            continue
        if not isinstance(d.get("radius", []), list) or not isinstance(d.get("capacity", []), list):
            problems.append(f"Chart {i + 1}: 'radius' and 'capacity' must be lists.")
            continue
        if not isinstance(d.get("config", {}), dict):
            problems.append(f"Chart {i + 1}: 'config' must look like {{\"boom\": 30.4}}.")
            continue
        bad = [k for k in ("boom", "jib", "outriggers", "counterweight", "hs")
               if k in d.get("config", {}) and not _num(d["config"][k])]
        if bad:
            problems.append(f"Chart {i + 1}: '{bad[0]}' in its configuration must be a number "
                            f"({d['config'][bad[0]]!r}).")
            continue
        if d.get("wind_max") is not None and not _num(d.get("wind_max")):
            problems.append(f"Chart {i + 1}: 'wind_max' must be a number (m/s).")
            continue
        try:
            c = lifting.chart_from_dict(d, mass, length)
        except (TypeError, ValueError, AttributeError) as e:
            problems.append(f"Chart {i + 1}: cannot be read ({e}).")
            continue
        if not c.name:
            c.name = d.get("name") or (_config_words(c.config) if c.config else f"chart {i + 1}")
        out.append(c)
    return out


def _config_words(config: dict) -> str:
    """'boom 30.4 m, counterweight 40 t' (SI config)."""
    parts = []
    for k, v in config.items():
        if not _num(v):
            parts.append(f"{k} {v}")
        elif k in ("boom", "jib", "outriggers", "hs"):
            parts.append(f"{'Hs' if k == 'hs' else k} {v:g} m")
        elif k == "counterweight":
            parts.append(f"{k} {lifting.tonnes(v):g} t")
        else:
            parts.append(f"{k} {v:g}")
    return ", ".join(parts)


def validate(data, builtin: bool = False) -> Item:
    """Check a file's data (already upgraded): problems refuse the item, warnings and notes do not."""
    item = Item(data=data if isinstance(data, dict) else {}, builtin=builtin)
    p, w = item.problems, item.warnings
    if not isinstance(data, dict):
        p.append("Not a Fresing Render lifting equipment file (the file is not a JSON object).")
        return item
    if data.get("format") != FORMAT:
        p.append(f"Not a Fresing Render lifting equipment file (\"format\" must be \"{FORMAT}\").")
        return item
    for k in ("kind", "name"):
        if not isinstance(data.get(k), str) or not data[k].strip():
            p.append(f"'{k}' is missing: every item needs a {k}.")
    if "class" in data and not isinstance(data["class"], str):
        p.append("'class' must be text (for example \"AT-100\").")
    if isinstance(data.get("kind"), str) and data["kind"].strip() and data["kind"] not in KINDS:
        item.notes.append(f"Kind '{data['kind']}' is not one the app knows yet: it is kept, but shown as 'other'.")
    try:
        mass, length = units_of(data)
    except UnitConflict as e:
        item.unit_conflict = str(e)
        p.append(str(e))
        return item                    # no chart or table can be checked in guessed units
    except LibraryError as e:
        p.append(str(e))
        mass, length = "t", "m"
    m = data.get("mass")
    if m is not None:
        vals = m.values() if isinstance(m, dict) else [m]
        if not all(_num(v) and v >= 0 for v in vals):
            p.append("'mass' must be a number of 0 or more, or one per moving group.")
    cog = data.get("cog")
    if cog is not None:
        vals = cog.values() if isinstance(cog, dict) else [cog]
        if not all(_check_vec(v) for v in vals):
            p.append("'cog' must be [x, y, z], or one [x, y, z] per moving group.")
    wll = data.get("wll")
    if wll is not None:
        vals = wll.values() if isinstance(wll, dict) else [wll]
        if not vals or not all(_num(v) and v > 0 for v in vals):
            p.append("'wll' must be a number above 0, or one per way of use (straight, choke, basket …).")
    hb = data.get("hook_blocks")
    if hb is not None:
        if not isinstance(hb, list) or not all(isinstance(b, dict) and _num(b.get("mass")) and b["mass"] >= 0
                                               for b in hb):
            p.append("'hook_blocks' must be a list of blocks, each with a mass of 0 or more.")
    for k in ("rig", "limits", "outriggers", "tracks", "axles", "reeving", "rigging"):
        if k in data and not isinstance(data[k], (dict, list)) and data[k] is not None:
            p.append(f"'{k}' must be a table (a JSON object or list).")
    if "sample" in data and not isinstance(data["sample"], bool):
        p.append("'sample' must be true or false.")
    if "derived_from" in data and data["derived_from"] is not None and not isinstance(data["derived_from"], str):
        p.append("'derived_from' must be text (the sample's chart hash).")
    if "source" in data and not isinstance(data["source"], str):
        p.append("'source' must be text.")
    if data.get("kind") == "rigging_set":
        _check_set(data, p)
    if data.get("kind") == "sling_standard":                # task 0657a: a company's sling table
        from . import sling_standard as SS
        p += SS.problems(data)
    if data.get("kind") in OWN_KINDS:                       # task 0605: own gear's additions
        _check_own(data, p)
    if "winch" in data or "tilt_charts" in data or "stands_on" in data:      # task 0858b
        from . import lifting_deck, lifting_frame
        p += lifting_deck.file_problems(data) + lifting_frame.table_problems(data)
    charts = _read_charts(data, mass, length, p)
    if charts:
        e, ww = lifting.validate_charts(charts)
        p += e
        w += ww
    unknown = unknown_fields(data)
    if unknown:
        item.notes.append("Fields this version does not know are kept but not used: " + ", ".join(unknown) + ".")
    if builtin and data.get("sample") is not True:
        w.append("A built-in without the sample mark: it is treated as SAMPLE DATA all the same.")
    return item


def version_for(data: dict) -> str:
    """The format version a file is written in (task 0479): 1.1 for the kinds 1.1 added, else 1.0."""
    if isinstance(data, dict) and own_1_1(data):            # task 0605: own gear's additions
        return READS
    return READS if isinstance(data, dict) and data.get("kind") in KINDS_1_1 + ("sling_standard",) else FORMAT_VERSION


def _check_set(data: dict, problems: list) -> None:
    """A rigging set's graph (task 0479): the problems ``core/lifting_set`` finds, solver limits left out."""
    from . import lifting_set as LS
    r = data.get("rigging")
    g = r.get("graph") if isinstance(r, dict) else None
    if not isinstance(g, dict):
        problems.append("A rigging set needs its gear: 'rigging' must hold a 'graph' of nodes and links.")
        return
    problems += LS.problems(g, solving=False, groups=_set_lookup)


def _set_lookup(ref: str):
    """A group node's saved set (a built-in only: a user's set is found by the window, which knows the folders)."""
    from . import lifting_gear as LG
    it = LG.find_in_catalogue(ref)
    return it.data if it is not None else None


def write_set(graph, name: str, library: str, *, source: str = "", builtin_folder: str | None = BUILTIN_DIR,
              **fields) -> Written:
    """Save a rigging set (a ``lifting_set.Graph`` or its data) into a library folder – Mine, Department or Company,
    whichever folder the caller passes, as every item is saved. Written as format 1.1."""
    from . import lifting_set as LS
    g = graph.data() if isinstance(graph, LS.Graph) else graph
    data = new_item("rigging_set", fields.pop("cls", ""), name, rigging={"graph": g}, source=source, **fields)
    data.pop("charts", None)
    return write_item(data, library, builtin_folder=builtin_folder)


def graph_of(item_or_data):
    """The set of a rigging-set item as a ``lifting_set.Graph``; any other gear item read as a set by
    ``lifting_set.from_old`` (a sling set: master link → its legs). The file is not changed."""
    from . import lifting_set as LS
    d = item_or_data.data if isinstance(item_or_data, Item) else item_or_data
    if d.get("kind") == "rigging_set":
        return LS.Graph((d.get("rigging") or {}).get("graph"))
    if d.get("kind") == "sling":
        return LS.from_old(sling=d)
    if d.get("kind") == "shackle":
        return LS.from_old(shackle=d)
    if d.get("kind") in ("spreader_beam", "lifting_frame"):
        return LS.from_old(spreader=d)
    raise LibraryError(f"'{d.get('name', '')}' is not a set of lifting gear.")


def from_data(data, builtin: bool = False) -> Item:
    """An item from a file's data: format version checked, older formats upgraded in memory, then validated."""
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        return validate(data, builtin)
    raw = data.get("format_version")
    ver = (0, 0) if raw is None else _version(raw)
    if ver is None:
        item = Item(data=data, builtin=builtin)
        item.problems.append(f"Unknown format version '{raw}' (expected something like \"{FORMAT_VERSION}\").")
        return item
    if ver[0] > MAJOR:
        item = Item(data=data, builtin=builtin, newer=True)
        item.problems.append(NEWER.format(v=raw) + ": it is not checked.")
        return item
    upgraded = None
    d = data
    try:
        while ver[0] < MAJOR:
            d = _UPGRADES[ver[0]](d)
            upgraded = upgraded or (raw if raw is not None else "0")
            ver = _version(d["format_version"])
    except UnitConflict:
        return validate(data, builtin)    # retain the original declaration and the same refusal for format 0
    except (KeyError, LibraryError, TypeError) as e:
        item = Item(data=data, builtin=builtin)
        item.problems.append(f"Format {raw} cannot be upgraded ({e}).")
        return item
    item = validate(d, builtin)
    if upgraded is not None:
        item.upgraded_from = upgraded
        item.notes.append(f"Made with an older Fresing Render (format {upgraded}): upgraded here, written as "
                          f"{FORMAT_VERSION} when you save it.")
    elif ver[0] == MAJOR and ver[1] > int(READS.split(".")[1]):
        item.notes.append(f"Made with a newer Fresing Render (format {raw}): what it added is kept but not used.")
    return item


def _find(folder: str, exts, stem: str) -> str | None:
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return None
    from ..importer import packed              # task 0848: ``KB-20.step.gz`` is found as ``KB-20.step``
    names = [packed.name_of(n) for n in names if os.path.isfile(os.path.join(folder, n))]
    hits = [n for n in names if os.path.splitext(n)[1].lower() in exts]
    same = [n for n in hits if os.path.splitext(n)[0] == stem]
    pick = (same or hits or [None])[0]
    return os.path.join(folder, pick) if pick else None


def _json_of(folder: str) -> str | None:
    base = os.path.basename(os.path.normpath(folder))
    own = os.path.join(folder, base + ".json")
    if os.path.isfile(own):
        return own
    try:
        js = sorted(n for n in os.listdir(folder) if n.lower().endswith(".json") and not n.startswith("."))
    except OSError:
        return None
    for n in js:  # the one JSON that is an equipment file
        try:
            d = _load_json(os.path.join(folder, n))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and d.get("format") == FORMAT:
            return os.path.join(folder, n)
    return os.path.join(folder, js[0]) if len(js) == 1 else None


def read_item(path: str, builtin: bool | None = None) -> Item:
    """Read one item from its folder (or its .json). Never raises for a broken file: the item carries its problems.

    ``builtin``: None = decided from where the file lies (inside ``BUILTIN_DIR``)."""
    folder = path if os.path.isdir(path) else os.path.dirname(path)
    if builtin is None:
        builtin = _inside(folder, BUILTIN_DIR)
    js = path if os.path.isfile(path) else _json_of(folder)
    if js is None:
        item = Item(data={}, folder=folder, builtin=builtin)
        item.problems.append("No equipment file (.json) in the folder.")
        return item
    try:
        data = _load_json(js)
    except UnicodeDecodeError:
        item = Item(data={}, folder=folder, path=js, builtin=builtin)
        item.problems.append("The file cannot be read: it is not UTF-8 text.")
        return item
    except ValueError as e:
        item = Item(data={}, folder=folder, path=js, builtin=builtin)
        why = str(e) if isinstance(e, _Damaged) else f"it is not valid JSON ({e})"
        item.problems.append(f"The file cannot be read: {why}.")
        return item
    except OSError as e:
        item = Item(data={}, folder=folder, path=js, builtin=builtin)
        item.problems.append(f"The file cannot be opened ({e.strerror or e}).")
        return item
    try:
        item = from_data(data, builtin)
    except Exception as e:  # noqa: BLE001 - task 0835a: one broken file never stops the others
        item = Item(data={}, folder=folder, path=js, builtin=builtin)
        item.problems.append(f"The file cannot be read ({type(e).__name__}: {e}).")
        return item
    item.folder, item.path = folder, js
    stem = os.path.splitext(os.path.basename(js))[0]
    item.model = _find(folder, MODEL_EXTS, stem)
    item.picture = _find(folder, PICTURE_EXTS, stem)
    return item


def list_items(user_folder: str | None = None, builtin_folder: str | None = BUILTIN_DIR) -> list[Item]:
    """Every item in the user's library and the built-in folder (read-only), user's first, each sorted by name.

    A folder that is missing gives nothing; a broken item is listed with its problem."""
    out = []
    for folder, builtin in ((user_folder, False), (builtin_folder, True)):
        if not folder or not os.path.isdir(folder):
            continue
        for n in sorted(os.listdir(folder), key=str.lower):
            sub = os.path.join(folder, n)
            if n.startswith(".") or not os.path.isdir(sub):
                continue
            out.append(read_item(sub, builtin=builtin))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Sample mark

def chart_hash(item_or_data) -> str:
    """A hash of the rated data – the charts (configuration, radius, capacity) and the WLL – in SI, so a change of units
    alone keeps it. ``derived_from`` of a copy holds the sample's."""
    data = item_or_data.data if isinstance(item_or_data, Item) else item_or_data
    mass, length = units_of(data)
    fm = lifting.MASS_UNITS[mass]
    if data.get("kind") == "a_frame":
        # Match the tables used by rated(), independent of row metadata, table order and unused radius charts.
        from . import lifting_frame, lifting_reach
        try:
            tables = lifting_frame.tables_of(data)
        except lifting_reach.ReachError as exc:
            raise LibraryError(str(exc)) from exc
        rated = {"charts": [], "wll": None}
        if tables:
            rated["tilt"] = [dict(t.config, tilt=t.tilt, still=_kg(t.still), moving=_kg(t.moving)) for t in tables]
        return _rating_hash(rated)
    charts = [_chart_rating(c) for c in _read_charts(data, mass, length, [])]
    charts.sort(key=lambda c: json.dumps(c, sort_keys=True))
    wll = data.get("wll")
    if isinstance(wll, dict):
        wll = {k: round(v * fm, 3) if _num(v) else v for k, v in sorted(wll.items())}
    elif _num(wll):
        wll = round(wll * fm, 3)
    rated = {"charts": charts, "wll": wll}
    if data.get("tilt_charts"):                              # task 0858b: an A-frame's loads per tilt angle (kg)
        rated["tilt"] = [{k: ([None if v is None else round(v * fm, 3) if _num(v) else v for v in t[k]]
                              if k in ("still", "moving") and isinstance(t[k], list) else t[k]) for k in sorted(t)}
                         if isinstance(t, dict) else t for t in data["tilt_charts"]]
    return _rating_hash(rated)


def _chart_rating(c):
    return {
        "config": {k: (round(v, 6) if _num(v) else v) for k, v in sorted(c.config.items())},
        "radius": [round(r, 6) if _num(r) else r for r in c.radius],
        "capacity": [None if x is None else (round(x, 3) if _num(x) else x) for x in c.capacity],
    }


def _kg(values):
    return [None if v is None else round(v, 3) for v in values]


def _rating_hash(rated: dict) -> str:
    text = json.dumps(rated, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def is_sample(item_or_data) -> bool:
    """True for SAMPLE DATA: a built-in, an item marked ``sample``, or a copy whose charts still equal the sample's.

    L4 / L7 show "SAMPLE DATA – NOT FOR REAL LIFTS" (``lifting.SAMPLE_PAGE_MARK``) and the boom decal for these."""
    if isinstance(item_or_data, Item):
        if item_or_data.builtin:
            return True
        data = item_or_data.data
    else:
        data = item_or_data
    if not isinstance(data, dict):
        return False
    if data.get("sample") is True:
        return True
    d = data.get("derived_from")
    if isinstance(d, str) and d:
        try:
            return chart_hash(data) == d
        except LibraryError:
            return True
    return False


def clear_sample(item_or_data) -> str:
    """Take the SAMPLE mark off (in memory; save to keep it). Refused while the charts equal the sample's, and always
    for a built-in. Returns the sentence to show."""
    if isinstance(item_or_data, Item):
        if item_or_data.builtin:
            raise LibraryError("A built-in item always stays SAMPLE DATA: copy it to your library, then enter your "
                               "own chart.")
        data = item_or_data.data
    else:
        data = item_or_data
    d = data.get("derived_from")
    if data.get("kind") == "a_frame" and data.get("sample") and (not d or not data.get("tilt_charts")):
        raise LibraryError(FRAME_CHART + " The SAMPLE mark stays.")
    if isinstance(d, str) and d and chart_hash(data) == d:
        raise LibraryError(SAMPLE_STILL)
    data["sample"] = False
    if any(c.sample for c in _read_charts(data, *units_of(data), [])):
        return "The SAMPLE mark stays on the unchanged sample charts."
    return "The SAMPLE mark is off: the charts are your own now."


# ---------------------------------------------------------------------------------------------------------------------
# Write and copy

@dataclass
class Written:
    path: str
    notes: list


def _atomic_write(path: str, data: dict) -> None:
    folder = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False, allow_nan=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _refuse_builtin(path: str, builtin_folder: str | None) -> None:
    for b in {BUILTIN_DIR, builtin_folder} - {None, ""}:
        if _inside(path, b):
            raise LibraryError("The built-in equipment cannot be changed: copy it to your library first.")


def write_item(item_or_data, library: str, *, builtin_folder: str | None = BUILTIN_DIR) -> Written:
    """Write an item to ``<library>/<name>/<name>.json`` (the folder is made), atomically: a temporary file in the same
    folder, then replaced. Refused: into the built-in folder, a built-in item, a newer format, an item with problems,
    and ``sample`` false while the charts still equal the sample's. Upgraded items are written as the current format.
    Fields this version does not know are kept; the notes name them."""
    was = None
    if isinstance(item_or_data, Item):
        item = item_or_data
        was = item.upgraded_from
        if item.builtin:
            raise LibraryError("The built-in equipment cannot be changed: copy it to your library first.")
        if item.newer:
            raise LibraryError(NEWER.format(v=item.data.get("format_version"))
                               + ": saving it here would lose what it holds.")
        data = item.data
    else:
        data = item_or_data
    if not library:
        raise LibraryError("No folder for lifting equipment you can save into: add one in Fresing Settings > Locations.")
    data = dict(data)
    data["format"] = FORMAT
    v = _version(data.get("format_version")) if data.get("format_version") is not None else (0, 0)
    if v is not None and v[0] > MAJOR:
        raise LibraryError(NEWER.format(v=data.get("format_version"))
                           + ": saving it here would lose what it holds.")
    checked = from_data(data)
    if checked.problems:
        raise LibraryError("Not saved: " + " ".join(checked.problems))
    data = dict(checked.data)
    if data.get("sample") is False and isinstance(data.get("derived_from"), str) and data["derived_from"] \
            and chart_hash(data) == data["derived_from"]:
        raise LibraryError("Not saved: " + SAMPLE_STILL)
    data["format_version"] = version_for(data)
    name = folder_name(data["name"])
    folder = os.path.join(library, name)
    _refuse_builtin(folder, builtin_folder)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".json")
    _atomic_write(path, data)
    notes = [n for n in checked.notes if not n.startswith("Made with an older")]
    was = was if was is not None else checked.upgraded_from
    if was is not None:
        notes.append(f"Written in format {FORMAT_VERSION} (was {was}).")
    return Written(path, notes)


def copy_item(item: Item, library: str, new_name: str, *, builtin_folder: str | None = BUILTIN_DIR) -> Item:
    """Copy an item (its file, model and picture) to the user's library under a new name. A copy of SAMPLE DATA stays
    SAMPLE DATA and records the sample's chart hash in ``derived_from``; the mark comes off with ``clear_sample`` once
    its charts are the user's own."""
    if item.newer:
        raise LibraryError(NEWER.format(v=item.data.get("format_version")) + ": it cannot be copied.")
    if item.problems:
        raise LibraryError("Not copied: " + " ".join(item.problems))
    name = folder_name(new_name)
    target = os.path.join(library, name)
    _refuse_builtin(target, builtin_folder)
    if os.path.exists(target):
        raise LibraryError(f"'{name}' is already in the library: pick another name.")
    data = json.loads(json.dumps(item.data))
    data["name"] = str(new_name).strip()
    if is_sample(item):
        data["sample"] = True
        own = item.data.get("derived_from")
        data["derived_from"] = own if isinstance(own, str) and own else chart_hash(item)
    from ..importer import packed
    os.makedirs(target)
    try:
        stem = os.path.splitext(os.path.basename(item.path))[0] if item.path else ""
        for p in (item.model, item.picture):
            if p and packed.isfile(p):
                base, ext = os.path.splitext(os.path.basename(p))
                packed.copy(p, os.path.join(target, (name if base == stem else base) + ext))
        write_item(data, library, builtin_folder=builtin_folder)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return read_item(target, builtin=False)


# ---------------------------------------------------------------------------------------------------------------------
# Item -> checks

def _checked(item_or_data) -> Item:
    item = item_or_data if isinstance(item_or_data, Item) else from_data(item_or_data)
    if item.newer:
        raise LibraryError(NEWER.format(v=item.data.get("format_version")) + ": it is not checked.")
    if item.problems:
        raise LibraryError(item.problems[0])
    return item


def charts_of(item_or_data) -> list:
    """The item's charts as ``lifting.Chart`` in SI (kg, m), ready for ``lifting.pick_chart`` / ``crane_use``.
    A sample's charts carry ``sample=True``. Refused (LibraryError) for an item with problems or a newer format."""
    item = _checked(item_or_data)
    mass, length = units_of(item.data)
    charts = _read_charts(item.data, mass, length, [])
    s = is_sample(item)
    for c in charts:
        c.sample = c.sample or s
    return charts


def wll_of(item_or_data, use: str | None = None) -> float | None:
    """The working load limit in kg (None: the item has none). With a WLL per way of use, name it (``use``); without a
    name the first one ("straight") is given."""
    item = _checked(item_or_data)
    wll = item.data.get("wll")
    if wll is None:
        return None
    fm = lifting.MASS_UNITS[units_of(item.data)[0]]
    if isinstance(wll, dict):
        if use is None:
            use = "straight" if "straight" in wll else next(iter(wll))
        if use not in wll:
            raise LibraryError(f"No WLL for '{use}' (the file has: {', '.join(wll)}).")
        return wll[use] * fm
    return wll * fm


def hook_blocks_of(item_or_data) -> list[tuple[str, float]]:
    """(name, mass in kg) of each hook block."""
    item = _checked(item_or_data)
    fm = lifting.MASS_UNITS[units_of(item.data)[0]]
    return [(str(b.get("name", f"block {i + 1}")), b["mass"] * fm)
            for i, b in enumerate(item.data.get("hook_blocks") or [])]


# ---------------------------------------------------------------------------------------------------------------------
# Chart entry: a table or CSV -> charts, refused with the row number

_CONFIG_WORDS = {
    "boom": "boom", "boom length": "boom", "main boom": "boom", "jib": "jib", "fly jib": "jib", "luffing jib": "jib",
    "counterweight": "counterweight", "counter weight": "counterweight", "cw": "counterweight", "ballast": "counterweight",
    "outriggers": "outriggers", "outrigger": "outriggers", "outrigger spread": "outriggers", "spread": "outriggers",
    "hs": "hs", "wave height": "hs", "significant wave height": "hs",
}
_SEA_STATE = ("a sea state is a number of a scale, not a wave height: write the wave height it stands for, like "
              "'Hs 1.5 m'")
_LENGTH_KEYS = ("boom", "jib", "outriggers")
_GAP = {"", "-", "–", "—", "n/a", "na", "x"}


@dataclass
class Entry:
    """Charts entered from a table or CSV. ``charts`` in SI; ``lines[i][j]`` = the table row / CSV line of chart i's
    row j. Refused when ``errors`` is not empty."""

    charts: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    lines: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def dicts(self, mass_unit: str = "t", length_unit: str = "m") -> list[dict]:
        """The charts in an equipment file's form and units."""
        out = []
        for c in self.charts:
            d = lifting.chart_to_dict(c, mass_unit, length_unit)
            for k in ("name", "sample", "wind_max"):
                if not d.get(k):
                    d.pop(k, None)
            if not d.get("includes_hook_block"):
                d.pop("includes_hook_block")
            out.append(d)
        return out


def _parse_number(cell, decimal_comma: bool):
    """(value, unit or None) from a cell; value None for a gap. Raises ValueError for anything else."""
    if cell is None:
        return None, None
    if isinstance(cell, tuple) and len(cell) == 2:  # already read (chart_csv)
        return cell
    if _num(cell):
        return float(cell), None
    s = str(cell).strip().replace(" ", "").replace(" ", "")
    if s.lower() in _GAP:
        return None, None
    m = re.fullmatch(r"([-+]?[\d.,]+)([a-zA-Z]*)", s)
    if not m:
        raise ValueError(s)
    n, unit = m.group(1), m.group(2) or None
    if "," in n and "." in n:  # the later one is the decimal mark, the other groups thousands
        dec = "," if n.rfind(",") > n.rfind(".") else "."
        n = n.replace("." if dec == "," else ",", "").replace(",", ".")
    elif "," in n:
        if not decimal_comma and re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+", n):
            n = n.replace(",", "")
        else:
            n = n.replace(",", ".")
    v = float(n)
    if not math.isfinite(v):
        raise ValueError(s)
    if unit is not None:
        unit = unit.lower()
        if unit in ("lbs",):
            unit = "lb"
        if unit not in lifting.MASS_UNITS and unit not in lifting.LENGTH_UNITS:
            raise ValueError(s)
    return v, unit


def _config_key(word: str) -> str:
    w = re.sub(r"\s+", " ", word.strip().lower())
    return _CONFIG_WORDS.get(w, w.replace(" ", "_"))


def _config_si(config: dict, mass_unit: str, length_unit: str, where: str, errors: list) -> dict:
    """A config typed in the entry's units (or with its own unit per value) -> SI, as lifting.Chart holds it."""
    out = {}
    for k, v in config.items():
        key = _config_key(str(k))
        if key == "sea_state":                              # task 0858b: 3 on the scale was read as waves of 3 m
            errors.append(f"{where}: {_SEA_STATE}.")
            continue
        unit = None
        if isinstance(v, str):
            try:
                v, unit = _parse_number(v, decimal_comma=True)
            except ValueError:
                errors.append(f"{where}: '{k}' must be a number ({v!r}).")
                continue
            if v is None:
                continue
        if not _num(v):
            out[key] = v
            continue
        if key == "hs":
            f = lifting.LENGTH_UNITS[unit] if unit in lifting.LENGTH_UNITS else 1.0  # Hs: metres
        elif key in _LENGTH_KEYS:
            if unit in lifting.MASS_UNITS:
                errors.append(f"{where}: '{k}' is a length, not a mass ({v:g} {unit}).")
                continue
            f = lifting.LENGTH_UNITS[unit or length_unit]
        elif key == "counterweight":
            if unit in lifting.LENGTH_UNITS:
                errors.append(f"{where}: '{k}' is a mass, not a length ({v:g} {unit}).")
                continue
            f = lifting.MASS_UNITS[unit or mass_unit]
        else:
            f = 1.0
        out[key] = v * f
    return out


def chart_rows(rows, mass_unit: str = "t", length_unit: str = "m", lines=None) -> Entry:
    """Charts from a table's rows ``(config, radius, capacity)`` (or dicts with those keys). ``config`` is a dict
    (``{"boom": 30.4, "counterweight": 40}``); rows of one configuration form one chart, in the order typed. An empty
    capacity is a gap. Units of radius / capacity: ``mass_unit`` / ``length_unit`` (a cell may carry its own: "36 t").

    Refused (``errors``): a radius that is not a number above 0 or not rising, a capacity of 0 or less or not a number,
    a capacity that rises with the radius, a sea (Hs) column holding more than a calmer one. Warned: a longer boom
    holding more at the same radius. Every message names the row (``lines`` gives other row numbers, e.g. CSV lines)."""
    entry = Entry()
    try:
        fm, fl = lifting.MASS_UNITS[mass_unit], lifting.LENGTH_UNITS[length_unit]
    except KeyError:
        entry.errors.append(f"Unknown units '{mass_unit}' / '{length_unit}' (masses: t, kg, lb; lengths: m, mm, ft).")
        return entry
    groups: dict = {}
    for i, row in enumerate(rows):
        n = lines[i] if lines is not None else i + 1
        where = f"Row {n}"
        if isinstance(row, dict):
            config, r, c = row.get("config") or {}, row.get("radius"), row.get("capacity")
        else:
            try:
                config, r, c = row
            except (TypeError, ValueError):
                entry.errors.append(f"{where}: give a configuration, a radius and a capacity.")
                continue
        if config is None:
            config = {}
        if not isinstance(config, dict):
            entry.errors.append(f"{where}: the configuration must look like {{\"boom\": 30.4}}.")
            continue
        cfg = _config_si(config, mass_unit, length_unit, where, entry.errors)
        try:
            rv, ru = _parse_number(r, decimal_comma=True)
        except ValueError:
            rv, ru = "bad", None
        if rv is None or rv == "bad" or rv <= 0 or ru in lifting.MASS_UNITS:
            entry.errors.append(f"{where}: the radius must be a number above 0 ({r!r}).")
            continue
        try:
            cv, cu = _parse_number(c, decimal_comma=True)
        except ValueError:
            entry.errors.append(f"{where}: the capacity must be a number above 0, or empty for a gap ({c!r}).")
            continue
        if cu in lifting.LENGTH_UNITS:
            entry.errors.append(f"{where}: the capacity is a mass, not a length ({c!r}).")
            continue
        if cv is not None and cv <= 0:
            entry.errors.append(f"{where}: the capacity must be above 0 ({cv:g}); leave it empty for a gap.")
            continue
        radius = rv * (lifting.LENGTH_UNITS[ru] if ru else fl)
        cap = None if cv is None else cv * (lifting.MASS_UNITS[cu] if cu else fm)
        key = json.dumps(sorted(cfg.items()), default=str)
        if key not in groups:
            groups[key] = (lifting.Chart(radius=[], capacity=[], config=cfg), [])
        chart, ls = groups[key]
        if chart.radius and radius <= chart.radius[-1] + lifting.EPS:
            entry.errors.append(f"{where}: radii must rise from row to row ({radius / fl:g} {length_unit} after "
                                f"{chart.radius[-1] / fl:g} {length_unit}, row {ls[-1]}).")
            continue
        if cap is not None:
            prev = next(((pc, pl) for pc, pl in zip(reversed(chart.capacity), reversed(ls)) if pc is not None), None)
            if prev is not None and cap > prev[0] + lifting.EPS:
                entry.errors.append(f"{where}: the capacity rises with the radius ({cap / fm:g} {mass_unit} after "
                                    f"{prev[0] / fm:g} {mass_unit} in row {prev[1]}).")
                continue
        chart.radius.append(radius)
        chart.capacity.append(cap)
        ls.append(n)
    for chart, ls in groups.values():
        if all(c is None for c in chart.capacity):
            label = _config_words(chart.config) if chart.config else "the chart"
            entry.errors.append(f"Rows {ls[0]}–{ls[-1]}: {label} has no capacity at all.")
        entry.charts.append(chart)
        entry.lines.append(ls)
    if not entry.charts and not entry.errors:
        entry.errors.append("The table has no rows.")
    if not entry.errors:
        e, w = lifting.validate_charts(entry.charts)
        entry.errors += [_with_rows(m, entry) for m in e]
        entry.warnings += [_with_rows(m, entry) for m in w]
    return entry


def _with_rows(message: str, entry: Entry) -> str:
    """Add the rows of the radius a cross-chart message names ('At 12 m …')."""
    m = re.match(r"At ([\d.e+-]+) m", message)
    if not m:
        return message
    r = float(m.group(1))
    rows = [ls[j] for c, ls in zip(entry.charts, entry.lines) for j, x in enumerate(c.radius) if abs(x - r) < 1e-6]
    if not rows:
        return message
    return f"Rows {', '.join(str(x) for x in sorted(rows))}: " + message[0].lower() + message[1:]


def _column_unit(cell: str, *, wave=False):
    """One unit for this column. The m or ft of a wave height is separate from the load unit."""
    unit = None
    for part in re.findall(r"\b(?:t|kg|lbs?|m|mm|ft)\b", cell.lower()):
        part = "lb" if part == "lbs" else part
        if wave and part in lifting.LENGTH_UNITS:
            continue
        quantity = "mass" if part in lifting.MASS_UNITS else "length"
        unit = _one_unit(unit, part, quantity)
    if unit or wave:
        return unit
    unknown = re.search(r"[\[(]\s*([a-zA-Z]+)\s*[\])]", cell)
    return unknown.group(1).lower() if unknown else None


def _parse_config_line(cells: list[str], where: str, errors: list) -> dict:
    """'boom 30.4 m; counterweight=40 t; Hs 1.5' -> {"boom": "30.4m", …} (values with their unit, as text)."""
    text = ";".join(c for c in cells if c is not None)
    text = text.lstrip("#").strip()
    out = {}
    for part in re.split(r"[;\t]|,(?=\s*[A-Za-z])", text):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"([A-Za-z][A-Za-z _-]*?)\s*[=:]?\s*([-+]?\d[\d.,]*\s*[A-Za-z]*)", part)
        if not m:
            errors.append(f"{where}: cannot read the configuration '{part}' (write it like 'boom 30.4 m').")
            continue
        out[m.group(1)] = m.group(2)
    return out


def _wave_columns(cells, where: str, errors: list):
    """Task 0858b: ([wave height in m or None for still water, per capacity column], mass unit or None) of a column
    header with wave heights; None when it is no such header."""
    if len(cells) < 2 or not re.match(r"\s*#?\s*(radius|outreach|reach)", cells[0], re.I):
        return None
    if not any(re.search(r"\bhs\b|wave|sea state", c, re.I) for c in cells[1:]):
        return None
    out, unit = [], None
    for c in cells[1:]:
        m = re.search(r"(?:\bhs\b|wave height)\s*[=:]?\s*([\d.,]+)\s*(m|ft)?\b", c, re.I)
        if m:
            hs = _parse_number(m.group(1), True)[0] * (lifting.LENGTH_UNITS["ft"] if (m.group(2) or "").lower() == "ft"
                                                       else 1.0)
        elif re.search(r"still|calm|no waves", c, re.I):
            hs = None
        else:
            errors.append(f"{where}: " + (_SEA_STATE if re.search("sea state", c, re.I) else
                                          f"cannot read the column '{c}' (write it like 'Hs 1.5 m' or 'still water')") + ".")
            out.append(float(-1 - len(out)))                 # (the columns still count: no second message per row)
            continue
        if hs in out:
            errors.append(f"{where}: two columns for " + ("still water." if hs is None else f"Hs {hs:g} m."))
        out.append(hs)
        u = _column_unit(c, wave=True)
        if u:
            unit = _one_unit(unit, u, "mass")
    return out, unit


def chart_csv(text: str, mass_unit: str = "t", length_unit: str = "m") -> Entry:
    """Charts from CSV text (pasted, or a file's content): ``radius;capacity`` or ``radius,capacity`` per line.

    - Separator: ``;`` (then a decimal comma is allowed: ``8,5``), a tab, or ``,`` (then decimal points).
    - A line that does not start with a number is a header: a column header (``radius (m);capacity (t)`` – sets the
      units: t / kg / lb, m / ft) or a configuration (``boom 30.4 m; counterweight 40 t``) that starts a new chart.
    - An empty capacity (or ``-``) is a gap. Lines starting with ``//`` are comments; empty lines are skipped.
    - Task 0858b: a chart for work at sea has a column per wave height: ``radius (m);Hs 0.5 m;Hs 1 m;Hs 1.5 m`` (a column
      ``still water`` is the chart without waves); each column becomes a chart with its ``hs``.
    Messages name the CSV line."""
    entry = Entry()
    if text.startswith("﻿"):
        text = text[1:]
    lines = text.splitlines()
    body = [ln for ln in lines if ln.strip()]
    if not body:
        entry.errors.append("The CSV is empty.")
        return entry
    data = [ln for ln in body if not ln.strip().startswith("//")] or body   # notes may name every separator (0533)
    if any(";" in ln for ln in data):
        delim, dec_comma = ";", True
    elif any("\t" in ln for ln in data):
        delim, dec_comma = "\t", True
    else:
        delim, dec_comma = ",", False
    rows, nums, config = [], [], {}
    waves = None                                            # the wave height of each capacity column, None = one column
    m_unit = l_unit = None         # only explicit headers count as declarations
    for n, raw in enumerate(lines, start=1):
        s = raw.strip()
        if not s or s.startswith("//"):
            continue
        cells = next(csv.reader(io.StringIO(raw.strip(" \r\n") if delim == "\t" else s), delimiter=delim))
        cells = [c.strip() for c in cells]
        while len(cells) > (2 if waves is None else 1 + len(waves)) and cells[-1] == "":
            cells.pop()
        first = cells[0] if cells else ""
        if s.startswith("#") or not re.match(r"[-+]?[\d.,]", first):
            low = s.lower()
            if any(w in low for w in ("radius", "capacity", "outreach", "reach", "load")):
                try:
                    got = _wave_columns(cells, f"Line {n}", entry.errors)
                    if got is not None:
                        waves, unit = got
                    else:
                        waves = None
                        unit = _column_unit(cells[1]) if len(cells) >= 2 else None
                    u = _column_unit(first)
                    if u in lifting.LENGTH_UNITS:
                        l_unit = _one_unit(l_unit, u, "length")
                    elif u is not None:
                        entry.errors.append(f"Line {n}: unknown length unit '{u}' for the radius (use m or ft).")
                    if unit in lifting.MASS_UNITS:
                        m_unit = _one_unit(m_unit, unit, "mass")
                    elif unit is not None:
                        entry.errors.append(f"Line {n}: unknown mass unit '{unit}' for the capacity (use t, kg or lb).")
                except UnitConflict as exc:
                    entry.errors.append(f"Line {n}: {exc}")
                    return entry
                continue
            config = _parse_config_line(cells, f"Line {n}", entry.errors)
            continue
        if waves is not None:                               # task 0858b: a capacity per wave height
            cells += [""] * (1 + len(waves) - len(cells))
            if len(cells) != 1 + len(waves):
                entry.errors.append(f"Line {n}: the radius and {len(waves)} capacities expected, found {len(cells)} "
                                    "columns.")
                continue
            try:
                got = [_parse_number(c, dec_comma) for c in cells]
            except ValueError:
                entry.errors.append(f"Line {n}: the radius and capacities must be numbers ({', '.join(cells)}).")
                continue
            for hs, c in zip(waves, got[1:]):
                rows.append((dict(config, **({} if hs is None else {"hs": hs})), got[0], c))
                nums.append(n)
            continue
        if len(cells) != 2:
            entry.errors.append(f"Line {n}: two columns expected (radius and capacity), found {len(cells)}.")
            continue
        # decimal-comma cells are read here, so the table reader sees plain numbers
        try:
            r = _parse_number(cells[0], dec_comma)
            c = _parse_number(cells[1], dec_comma)
        except ValueError:
            entry.errors.append(f"Line {n}: the radius and capacity must be numbers ('{cells[0]}', '{cells[1]}').")
            continue
        rows.append((dict(config), r, c))
        nums.append(n)
    if entry.errors:
        return entry
    out = chart_rows(rows, m_unit or mass_unit, l_unit or length_unit, lines=nums)
    out.errors = [_as_lines(e) for e in out.errors]
    out.warnings = [_as_lines(w) for w in out.warnings]
    return out


def _as_lines(message: str) -> str:
    for a, b in (("Rows ", "Lines "), ("Row ", "Line "), (" row ", " line ")):
        message = message.replace(a, b)
    return message


def read_chart_csv(path: str, mass_unit: str = "t", length_unit: str = "m") -> Entry:
    """``chart_csv`` of a file (UTF-8, or Windows-1252 as Excel writes it)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return chart_csv(text, mass_unit, length_unit)


def previous_chart_settings(data: dict, entry: Entry) -> list:
    """(Hook block included, wind limit) per incoming set-up, or None when there is no single answer."""
    def key(chart):
        # Both sets of configurations are in SI. Ignore only round-off from converting the file units.
        return tuple(sorted((k, round(v, 9) if _num(v) else v) for k, v in chart.config.items()))

    old = {}
    for c in _read_charts(data, *units_of(data), []):
        old.setdefault(key(c), set()).add((c.includes_hook_block, c.wind_max))
    matches = [old.get(key(c), ()) for c in entry.charts]
    return [next(iter(found)) if len(found) == 1 else None for found in matches]


def set_charts(data: dict, entry: Entry, replace: bool = True) -> dict:
    """Put an entry's charts into an item's data, in the item's units. Refused when the entry was refused."""
    if data.get("kind") == "a_frame":
        raise LibraryError(FRAME_CHART)
    if entry.errors:
        raise LibraryError("The chart was not taken: " + " ".join(entry.errors))
    mass, length = units_of(data)
    new = entry.dicts(mass, length)
    if replace:
        samples = [_chart_rating(c) for c in _read_charts(data, mass, length, []) if c.sample or data.get("sample")]
        for chart, incoming, settings in zip(new, entry.charts, previous_chart_settings(data, entry)):
            if samples and _chart_rating(incoming) in samples:
                chart["sample"] = True
            if settings is not None:
                chart["includes_hook_block"], chart["wind_max"] = settings
    data["charts"] = new if replace else list(data.get("charts") or []) + new
    return data


# ---------------------------------------------------------------------------------------------------------------------
# task 0533 (user tests L1): an empty chart to fill in Excel, and the format in words

FORMAT_LINES = (
    "A chart file is a table: one row per radius, two columns.",
    "Column 1: the radius in m (or ft). Column 2: the capacity in t (or kg, lb).",
    "A header row names the units: 'radius (m); capacity (t)'.",
    "A row 'boom 30.4 m; counterweight 40 t; outriggers 7.2 m' starts the next chart (one per set-up).",
    "Example row: '8; 45' = at 8 m the crane lifts 45 t.",
    "At sea: one capacity column per wave height, 'radius (m); Hs 0.5 m; Hs 1 m; Hs 1.5 m'.",
    "An empty capacity is a gap; rows starting with // are notes.",
    "Separator ; (then 8,5 is allowed), a tab, or , (then 8.5).",
)


def list_separator() -> tuple[str, str]:
    """(list separator, decimal mark) Excel uses on this PC: Windows' own settings (Control Panel > Region), so a
    double-click opens the CSV in columns; elsewhere ';' and ','. A ',' separator always takes a '.' decimal mark."""
    sep, dec = ";", ","
    try:
        import winreg  # Windows only
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as k:
            got_sep = str(winreg.QueryValueEx(k, "sList")[0] or "").strip()
            got_dec = str(winreg.QueryValueEx(k, "sDecimal")[0] or "").strip()
        if got_sep in (";", ",", "\t"):
            sep = got_sep
        if got_dec in (",", "."):
            dec = got_dec
    except (ImportError, OSError, IndexError, TypeError):
        pass
    if sep == ",":
        dec = "."
    return sep, dec


def _num_text(x: float, dec: str) -> str:
    t = f"{float(x):g}"
    return t.replace(".", ",") if dec == "," else t


def _config_cells(config: dict, dec: str) -> list[str]:
    """A chart's set-up as cells the reader takes back ('boom 30.4 m', 'counterweight 40 t'); words it cannot read
    back (a '360°' slew range) become a note."""
    out = []
    for k, v in config.items():
        if not _num(v):
            continue
        if k in ("boom", "jib", "outriggers"):
            out.append(f"{k} {_num_text(v, dec)} m")
        elif k == "hs":
            out.append(f"Hs {_num_text(v, dec)} m")
        elif k == "counterweight":
            out.append(f"{k} {_num_text(lifting.tonnes(v), dec)} t")
        else:
            out.append(f"{k} {_num_text(v, dec)}")
    return out


def chart_template(charts=(), sep: str = ";", dec: str = ",", name: str = "") -> str:
    """The empty chart (CSV text, Windows line ends): the format as notes, the header row, and for each of
    ``charts`` (core ``Chart``s – the crane's set-ups) its set-up row and its radii with the capacity left empty.
    Without charts: one example set-up with radii 3 … 30 m. Filled in, ``chart_csv`` reads it back; left empty it is
    refused ("has no capacity at all")."""
    rows = [f"// Load chart{' of ' + name if name else ''} for Fresing Render – fill in column 2 (the capacity) "
            "from your crane's data sheet"]
    rows += ["// " + ln for ln in FORMAT_LINES]
    rows.append(sep.join(["radius (m)", "capacity (t)"]))
    charts = list(charts or ())
    if not charts:
        rows.append(sep.join(["boom 30 m", "counterweight 40 t", f"outriggers {_num_text(7.2, dec)} m"]))
        rows.append("// change the set-up row to your crane's; add one per boom length, counterweight and spread")
        rows += [sep.join([_num_text(r, dec), ""]) for r in (3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30)]
    for c in charts:
        cells = _config_cells(c.config or {}, dec)
        if cells:
            rows.append(sep.join(cells))
        rows += [sep.join([_num_text(r, dec), ""]) for r in c.radius]
    return "\r\n".join(rows) + "\r\n"


def write_chart_template(path: str, charts=(), name: str = "", sep: str | None = None, dec: str | None = None) -> str:
    """Write ``chart_template`` (UTF-8 with a byte-order mark: Excel then reads 'ö' and '–' right). Returns the
    path."""
    if sep is None or dec is None:
        s, d = list_separator()
        sep, dec = sep or s, dec or d
    text = chart_template(charts, sep, dec, name)
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write(text)
    os.replace(tmp, path)
    return path



# ---------------------------------------------------------------------------------------------------------------------
# Task 0605 – own lifting gear: format 1.1, only additions (core/lifting_own.py writes and reads them).
#
# A spreader beam, lifting frame or lifting tool made from the user's own model may also hold, all optional:
#   top level   ``mass_from`` "model" | "plate" (which mass the item's ``mass`` is), ``revision`` (1, 2 … – raised at
#               every save; a project's own copy of the item knows by it that the library has a newer one)
#   ``rigging`` ``tool`` ("yoke" | "special": what kind of lifting tool), ``top_spare`` (top holes not in use),
#               ``top_names`` / ``bottom_names``, and beside ``top`` / ``bottom`` / ``top_spare`` the lists
#               ``<list>_wll`` (the file's mass unit; null = the item's own), ``<list>_bore`` (mm, the hole's Ø)
#               and ``<list>_plate`` (mm, the plate at the hole) – one entry per point, null where not known;
#               ``positions`` (which bottom points are used together: ``name``, ``bottom`` [[x, y, z] …], ``wll``,
#               ``top_sling_angle_max``, ``bottom_wll`` / ``bottom_bore`` / ``bottom_plate`` / ``bottom_names``) and
#               ``position`` (the one in use: ``bottom`` repeats it); ``top_sling_angle_max`` (degrees, the largest
#               angle of a top sling to the plumb – the "sling to vertical" angle of a beam's plate).
# An app that does not know these reads the item as before: ``wll`` is the lowest of its positions, ``top`` the top
# points in use, ``bottom`` the position in use. A file with none of them stays 1.0.

OWN_KINDS = ("spreader_beam", "lifting_frame", "lifting_tool")
OWN_FIELDS = ("mass_from", "revision")
OWN_RIGGING = ("tool", "top_spare", "top_names", "bottom_names", "positions", "position", "top_sling_angle_max",
               "top_wll", "top_bore", "top_plate", "bottom_wll", "bottom_bore", "bottom_plate",
               "top_spare_wll", "top_spare_bore", "top_spare_plate")
MASS_FROM = ("model", "plate")
FIELDS = FIELDS + OWN_FIELDS


def own_1_1(data) -> bool:
    """Does a spreader's, frame's or lifting tool's file hold what format 1.1 added for own gear?"""
    if not isinstance(data, dict) or data.get("kind") not in OWN_KINDS:
        return False
    r = data.get("rigging")
    return any(k in data for k in OWN_FIELDS) or (isinstance(r, dict) and any(k in r for k in OWN_RIGGING))


def _own_num(x) -> bool:
    """``_num`` that also takes a whole number too large for a float (JSON may hold one) as no number."""
    try:
        return _num(x)
    except OverflowError:
        return False


def _vec_list(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, (list, tuple)) and len(x) == 3 and all(_own_num(c) for c in x)
                                       for x in v)


def _whole(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _check_beside(r: dict, base: str, where: str, problems: list) -> None:
    """The lists beside a list of points: one entry per point, null where a number is not known."""
    pts = r.get(base)
    n = len(pts) if isinstance(pts, list) else 0
    for key, what in (("wll", "a WLL above 0"), ("bore", "a hole Ø above 0 (mm)"),
                      ("plate", "a plate thickness above 0 (mm)")):
        v = r.get(f"{base}_{key}")
        if v is None:
            continue
        if not isinstance(v, list) or len(v) != n or not all(x is None or (_own_num(x) and x > 0) for x in v):
            problems.append(f"'{base}_{key}'{where} must have one entry per point of '{base}': {what}, or null where "
                            f"it is not known.")
    if base != "top_spare":
        v = r.get(f"{base}_names")
        if v is not None and (not isinstance(v, list) or len(v) != n or not all(isinstance(x, str) for x in v)):
            problems.append(f"'{base}_names'{where} must have one name per point of '{base}'.")


def _angle_ok(v) -> bool:
    return _own_num(v) and 0 < v < 90


def _check_own(data: dict, problems: list) -> None:
    """What format 1.1 added for own gear (task 0605); a file without any of it passes untouched."""
    mf = data.get("mass_from")
    if mf is not None and mf not in MASS_FROM:
        problems.append("'mass_from' must be \"model\" or \"plate\".")
    rev = data.get("revision")
    if rev is not None and not (_whole(rev) and 1 <= rev < 2 ** 31):
        problems.append("'revision' must be a whole number of 1 or more.")
    r = data.get("rigging")
    if not isinstance(r, dict):
        return
    if "tool" in r and not isinstance(r["tool"], str):
        problems.append("'tool' must be text (\"yoke\" or \"special\").")
    if r.get("top_spare") is not None and not _vec_list(r["top_spare"]):
        problems.append("'top_spare' must be a list of [x, y, z] in metres.")
    for base in ("top", "bottom", "top_spare"):
        _check_beside(r, base, "", problems)
    a = r.get("top_sling_angle_max")
    if a is not None and not _angle_ok(a):
        problems.append("'top_sling_angle_max' must be above 0 and below 90: the largest angle of a top sling to the "
                        "plumb, in degrees.")
    pos = r.get("positions")
    if pos is not None:
        if not isinstance(pos, list) or not pos or not all(isinstance(x, dict) for x in pos):
            problems.append("'positions' must be a list of positions, each with its bottom points.")
            return
        for i, row in enumerate(pos):
            where = f" of position {i + 1}"
            if not _vec_list(row.get("bottom")) or not row["bottom"]:
                problems.append(f"Position {i + 1} needs its bottom points: 'bottom' must be a list of [x, y, z] in "
                                f"metres.")
                continue
            if "name" in row and not isinstance(row["name"], str):
                problems.append(f"The name{where} must be text.")
            if row.get("wll") is not None and not (_own_num(row["wll"]) and row["wll"] > 0):
                problems.append(f"The WLL{where} must be a number above 0.")
            if row.get("top_sling_angle_max") is not None and not _angle_ok(row["top_sling_angle_max"]):
                problems.append(f"The sling angle limit{where} must be above 0 and below 90 (degrees to the plumb).")
            _check_beside(row, "bottom", where, problems)
    at = r.get("position")
    if at is not None:
        n = len(pos) if isinstance(pos, list) else 0
        if not (_whole(at) and 0 <= at < max(n, 1)):
            problems.append("'position' must be the number of one of the positions (the first is 0).")
