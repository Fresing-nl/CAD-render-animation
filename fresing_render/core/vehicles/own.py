"""The user's own vehicles (task 0883m; no Blender): a vehicle put together on the page, kept under a name as a small file.

File: ``.frvehicle``, JSON, ``FORMAT``: the vehicle's choices as a project stores them (``spec.write``), its name and the app that wrote it – no mesh and no
picture: both are made from the choices. A file holds any type of vehicle, a trailer behind it too. ``read`` refuses with an ``OwnError``, a sentence for the
user. (A set-up of wheels, ``core/vehicle_presets.py``, has the same ending and says ``"vehicle set-up"``: each reader names the other's.)

``READY``: vehicles that come with the app, for who does not want to start from nothing.
"""
from __future__ import annotations

import json
import os
import re

from .. import part_file as PF
from . import paint, spec

EXT = ".frvehicle"
FORMAT = 1
TAG = "vehicle"
KIND = "own_vehicles"                                  # its folders: ``core/locations.KINDS``
BIGGEST = 200_000                                      # bytes: a real one has 1 – 4 kB


class OwnError(ValueError):
    """A file or a name that cannot be used; the message is a sentence for the user."""


# ---- names (as the own parts': ``core/part_file``) --------------------------------------------------------------------

def bad_name(name: str) -> str:
    """Why a name cannot be a file's name ("" = it can)."""
    return PF.bad_name(name).replace("Give the part a name", "Give the vehicle a name")


def good_name(text: str) -> str:
    t = PF.good_name(text)
    return "Vehicle" if t == "Part" else t


def there(folder: str, name: str) -> str:
    """The file of that name in a folder, whatever its capitals; "" = the name is free."""
    want = (name.strip() + EXT).casefold()
    try:
        return next((os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.casefold() == want), "")
    except OSError:
        return ""


def free_name(folder: str, name: str) -> str:
    """The name, or "<name> (2)", "(3)" … when a file has it already."""
    name, n = name.strip(), 2
    if not there(folder, name):
        return name
    base = re.sub(r" \(\d+\)$", "", name)[:PF.LONGEST - 6]
    while there(folder, f"{base} ({n})"):
        n += 1
    return f"{base} ({n})"


def name_of(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


# ---- the file -----------------------------------------------------------------------------------------------------------

def text(sp: dict, name: str, app: str = "") -> str:
    keep = json.loads(spec.write({**sp, "state": spec.DEFAULTS["state"]}))
    return json.dumps({"fresing": TAG, "format": FORMAT, "app": app, "name": name, "type": spec.get(sp["kind"]).group, "vehicle": keep},
                      ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False) + "\n"


def _version(t) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", str(t))[:3])


def _no_number(what):
    raise ValueError(what)


def read(data: str, app: str = "") -> dict:
    """The vehicle in a file's text. ``app``: this app's version, to say who is older."""
    try:
        d = json.loads(data, parse_constant=_no_number)
    except (ValueError, RecursionError):
        raise OwnError("This file cannot be read: it is damaged, or no vehicle of Fresing Render") from None
    if isinstance(d, dict) and d.get("fresing") == "vehicle set-up":
        raise OwnError("This is a set-up of wheels for a model of yours, no vehicle: use it in 4 Motion > Vehicles on their wheels > Use a preset")
    if not isinstance(d, dict) or d.get("fresing") != TAG:
        raise OwnError(f"This is no vehicle of Fresing Render ({EXT})")
    f = d.get("format")
    if type(f) is not int or f < 1:
        raise OwnError("This vehicle is damaged: it does not say which format it has")
    if f > FORMAT:
        raise OwnError("This vehicle was saved by a newer Fresing Render: update the app to use it")
    newer = bool(app) and _version(d.get("app")) > _version(app)
    try:
        sp = spec.read(json.dumps(d.get("vehicle")))
        bad = ["its choices are missing"] if sp is None else _strange(sp) or spec.problems(sp)
        if not bad:
            spec.write(sp), spec.shape_key(sp), spec.title(sp), paint.numbers(sp)
    except Exception:  # noqa: BLE001 - a kind reads what nobody can foresee in a file changed by hand
        bad = ["its choices make no vehicle"]
    if bad:
        raise OwnError(f"This vehicle was saved by a newer Fresing Render ({str(d.get('app'))[:20]}): update the app to use it. {bad[0]}" if newer else
                       f"This vehicle cannot be made: {bad[0][:1].lower() + bad[0][1:]}")
    return {**sp, "state": spec.DEFAULTS["state"]}


def _strange(sp: dict) -> list:
    """What everything after it takes for granted."""
    pt = sp.get("paint")
    if not isinstance(pt, dict) or pt.get("scheme") not in paint.SCHEMES:
        return ["This app does not know its paint"]
    for k in ("c1", "c2", "c3", "ink", "shade", *paint.PARTS):
        if k in pt and not isinstance(pt[k], str):
            return ["Its paint cannot be read"]
    if not isinstance(sp.get("seed"), (int, str)) or not isinstance(sp.get("plate", ""), str):
        return ["Its number plate cannot be read"]
    return _strange(sp["trailer"]) if isinstance(sp.get("trailer"), dict) and "paint" in sp["trailer"] else []


def load(path: str, app: str = "") -> dict:
    """The vehicle in a file."""
    name = name_of(path)
    try:
        if os.path.getsize(path) > BIGGEST:
            raise OwnError(f"'{name}' is too big to be a vehicle of Fresing Render")
        with open(path, encoding="utf-8-sig") as f:
            data = f.read()
    except OSError:
        raise OwnError(f"'{name}' cannot be opened: it is gone, or its folder cannot be reached") from None
    except UnicodeDecodeError:
        raise OwnError(f"'{name}' cannot be read: it is damaged, or no vehicle of Fresing Render") from None
    return read(data, app)


def _put(data: str, path: str) -> None:
    """The file, whole or not at all. OSError when it cannot be."""
    tmp = os.path.join(os.path.dirname(path), f".{os.path.basename(path)}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
        PF.put(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def write(sp: dict, path: str, app: str = "") -> None:
    _put(text(sp, name_of(path), app), path)


def save(sp: dict, folder: str, name: str, app: str = "", replace: bool = False) -> str:
    """Keeps it in the folder under that name -> its file. ``replace``: over the file of that name, else beside it as "<name> (2)"."""
    why = bad_name(name)
    if why:
        raise OwnError(why)
    bad = spec.problems(sp)
    if bad:
        raise OwnError(bad[0])
    try:
        os.makedirs(folder, exist_ok=True)
        old = there(folder, name)
        path = old if old and replace else os.path.join(folder, free_name(folder, name) + EXT)
        write(sp, path, app)
    except OSError as exc:
        raise OwnError(f"The vehicle could not be saved in {folder}: {exc.strerror or exc}. Pick another folder") from exc
    return path


def copy(path: str, folder: str = "", app: str = "") -> str:
    """A second one beside it, or in another folder -> its file. A file that cannot be used is not copied."""
    return save(load(path, app), folder or os.path.dirname(path), name_of(path), app)


def rename(path: str, name: str) -> str:
    """Another name for the file -> the file now."""
    why = bad_name(name)
    if why:
        raise OwnError(why)
    folder, name = os.path.dirname(path), name.strip()
    old = there(folder, name)
    if old and os.path.normcase(old) != os.path.normcase(path):
        raise OwnError(f"There is a vehicle '{name_of(old)}' already: take another name")
    new = os.path.join(folder, name + EXT)
    try:
        os.rename(path, new)
    except OSError as exc:
        raise OwnError(f"'{name_of(path)}' could not be renamed: {exc.strerror or exc}") from exc
    return new


def delete(path: str) -> None:
    if not path.lower().endswith(EXT):
        raise OwnError("This is no vehicle's file")
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise OwnError(f"'{name_of(path)}' could not be deleted: {exc.strerror or exc}") from exc


# ---- ready ones ------------------------------------------------------------------------------------------------------------
READY_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "ready_vehicles.json")
_READY: dict = {}


def ready(group: str = "") -> list:
    """[(id, name, vehicle)] of the vehicles that come with the app, of one type. One that this version cannot make is left out."""
    if not _READY:
        with open(READY_FILE, encoding="utf-8") as f:
            for r in json.load(f):
                sp = spec.read(json.dumps(r["vehicle"]))
                if sp is not None and not spec.problems(sp):
                    _READY[r["id"]] = (r["name"], sp)
    return [(i, n, dict(sp)) for i, (n, sp) in _READY.items() if not group or spec.get(sp["kind"]).group == group]
