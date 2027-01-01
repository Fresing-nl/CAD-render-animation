"""The user's own vehicles (task 0883m; no Blender): a vehicle put together on the page, kept under a name as a small file.

File: ``.frvehicle``, JSON, ``FORMAT``: the vehicle's choices as a project stores them (``spec.write``), its name and the app that wrote it – no mesh and no
picture: both are made from the choices. Only the user's own logo cannot be: its picture lies in the file under ``"logos"`` (task 0968), {name of the brand kit:
{"type": "png", "data": base64}}, ``{"words": true}`` = the name in letters, ``{"lost": true}`` = its picture could not come along; an app before 0968 leaves it unread. A file holds any type of vehicle, a trailer behind it too. ``read`` refuses with an ``OwnError``, a sentence for the
user. (A set-up of wheels, ``core/vehicle_presets.py``, has the same ending and says ``"vehicle set-up"``: each reader names the other's.)

``READY``: vehicles that come with the app, for who does not want to start from nothing.
"""
from __future__ import annotations

import base64
import json
import os
import re
from dataclasses import dataclass, field

from .. import part_file as PF
from . import combination, paint, spec, train_row

EXT = ".frvehicle"
FORMAT = 1
TAG = "vehicle"
KIND = "own_vehicles"                                  # its folders: ``core/locations.KINDS``
BIGGEST = 200_000                                      # bytes: a real one has 1 – 4 kB, and its logo (also what older apps still open)
LOGO_MOST = 140_000                                    # bytes of all its logos' pictures together: a third more as text
LOGO_WIDE = 8192                                       # pixels a logo may have along and up
LOST, WORDS = "lost", "words"                          # in place of a logo's picture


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

def picture_type(data: bytes) -> str:
    """"png" or "jpg" by what is in it; "" = no picture this app takes as a logo, or one far too large."""
    size, ext = (0, 0), ""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        size, ext = (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")), "png"
    elif data[:3] == b"\xff\xd8\xff":
        i = 2
        while i + 9 < len(data) and data[i] == 0xFF:
            if data[i + 1] in range(0xC0, 0xD0) and data[i + 1] not in (0xC4, 0xC8, 0xCC):
                size, ext = (int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")), "jpg"
                break
            i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return ext if 0 < min(size) and max(size) <= LOGO_WIDE else ""


# The app supplies the same ordered names it uses to draw Own logo. No Blender dependency in the file reader.
kit_names = None


def _own_mark(sp):
    return sp.get("mark") == "logo" or sp.get("mark") == "fr" and sp["paint"].get("scheme") == "company" and sp["paint"].get("kit")


def kits_of(sp: dict) -> list:
    """The names of the logos on it, on what hangs behind it too."""
    return list(dict.fromkeys(str(q["paint"]["kit"]) for q in _whole(sp) if (q.get("paint") or {}).get("kit")))


def with_kits(sp: dict, names: dict) -> dict:
    """The vehicle with its logos called otherwise: {name: new name}."""
    if train_row.is_rail(sp) and train_row.KEY in sp:
        return train_row.mapped(sp, lambda q: with_kits(q, names))
    out = dict(sp)
    k = (sp.get("paint") or {}).get("kit")
    if k and str(k) in names:
        out["paint"] = {**sp["paint"], "kit": names[str(k)]}
    if isinstance(sp.get("trailer"), dict):
        out["trailer"] = with_kits(sp["trailer"], names)
    return out


def _logos_text(logos: dict) -> dict:
    return {n: {"type": picture_type(v), "data": base64.b64encode(v).decode("ascii")} if isinstance(v, bytes) else {v: True} for n, v in logos.items()}


def _logos(d) -> dict:
    """{name: its picture, or ``LOST`` / ``WORDS``} of a file; a damaged one is lost, never the vehicle."""
    out, left = {}, LOGO_MOST
    for n, v in d.items() if isinstance(d, dict) else ():
        if isinstance(v, dict) and v.get(WORDS):
            out[n] = WORDS
            continue
        try:
            data = base64.b64decode(v["data"], validate=True)
        except (KeyError, TypeError, ValueError):
            data = b""
        out[n] = data if len(data) <= left and picture_type(data) else LOST
        left -= len(data) if out[n] is not LOST else 0
    return out


@dataclass
class File:
    """What a file says."""
    sp: dict
    logos: dict = field(default_factory=dict)          # ``_logos``; a name that is missing: an older app wrote the file and says nothing of it
    app: str = ""
    newer: bool = False                                # a newer app than this one wrote it
    unnamed: bool = False                              # Own logo in an older file without the kit's name

    def said(self, has=lambda _name: False) -> list:
        """What the user should know before he uses it. ``has(name)``: is there a logo of that name on this PC?"""
        out = [f"It was saved by a newer Fresing Render ({self.app[:20]}): something on it may be missing or look different here"] if self.newer else []
        if self.unnamed:
            out.append("The file does not name the brand kit for Own logo. Choose the logo again")
        for n in kits_of(self.sp):
            got = self.logos.get(n)
            if any(_own_mark(q) and n == q["paint"].get("kit") for q in _whole(self.sp)) and kit_names is not None and n not in kit_names():
                out.append(f"The brand kit '{n}' is missing on this PC. " + ("Its picture is in the file" if isinstance(got, bytes) else "Choose the logo again"))
            elif not isinstance(got, bytes) and got != WORDS and not has(n):
                out.append(f"The picture of its logo '{n}' did not come along: the name stands there in letters" if got == LOST else
                           f"If '{n}' on it is a logo: its picture is not in this file, so the name stands there in letters. Have it saved again with today's app")
        return out


def _at_rest(sp: dict) -> dict:
    """Its lamps and its quality as usual, those behind it too."""
    if train_row.is_rail(sp) and train_row.KEY in sp:
        return train_row.mapped(sp, _at_rest)
    return {**spec.usual_quality(sp), "state": spec.DEFAULTS["state"], **({"trailer": _at_rest(sp["trailer"])} if isinstance(sp.get("trailer"), dict) else {})}


def _whole(sp) -> list:
    """It and what hangs behind it, front to back."""
    if isinstance(sp, dict) and train_row.is_rail(sp):
        return [c["v"] for c in train_row.cars(sp)]
    out = []
    while isinstance(sp, dict):
        out.append(sp)
        sp = sp.get("trailer")
    return out


def _kit_named(sp: dict) -> dict:
    """Own logo without a kit's name gets the name of the kit it shows on this PC, on what hangs behind it too."""
    if train_row.is_rail(sp) and train_row.KEY in sp:
        return train_row.mapped(sp, _kit_named)
    if isinstance(sp.get("trailer"), dict):
        sp = {**sp, "trailer": _kit_named(sp["trailer"])}
    kit = next(iter(kit_names()), "") if kit_names and sp.get("mark") == "logo" and not sp["paint"].get("kit") else ""
    return {**sp, "paint": {**sp["paint"], "kit": kit}} if kit else sp


def text(sp: dict, name: str, app: str = "", logos: dict | None = None) -> str:
    keep = json.loads(spec.write(_at_rest(_kit_named(sp))))
    return json.dumps({"fresing": TAG, "format": FORMAT, "app": app, "name": name, "type": spec.get(sp["kind"]).group, "vehicle": keep,
                       **({"logos": _logos_text(logos)} if logos else {})},
                      ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False) + "\n"


def _version(t) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", str(t))[:3])


def _no_number(what):
    raise ValueError(what)


def read(data: str, app: str = "") -> dict:
    """The vehicle in a file's text. ``app``: this app's version, to say who is older."""
    return read_file(data, app).sp


def read_file(data: str, app: str = "") -> File:
    """All a file's text says."""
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
    unnamed = [q for q in _whole(sp) if q.get("mark") == "logo" and not q["paint"].get("kit")]
    if unnamed:                                       # never resolve an unnamed saved logo to another PC's first kit
        sp = combination.mapped(sp, lambda q: {**q, "mark": "none"} if q.get("mark") == "logo" and not q["paint"].get("kit") else q)
    return File(_at_rest(sp), _logos(d.get("logos")), str(d.get("app") or ""), newer, bool(unnamed))


def _strange(sp: dict) -> list:
    """What everything after it takes for granted."""
    if train_row.is_rail(sp) and train_row.KEY in sp and not train_row.faults({**sp}):
        return next((bad for q in _whole(sp) for bad in (_strange(q),) if bad), [])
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
    return look(path, app).sp


def look(path: str, app: str = "") -> File:
    """All a file says."""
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
    return read_file(data, app)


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


def write(sp: dict, path: str, app: str = "", logos: dict | None = None) -> None:
    _put(text(sp, name_of(path), app, logos), path)


def save(sp: dict, folder: str, name: str, app: str = "", replace: bool = False, logos: dict | None = None) -> str:
    """Keeps it in the folder under that name -> its file. ``replace``: over the file of that name, else beside it as "<name> (2)".
    ``logos``: {name of a brand kit: its logo's picture as bytes, ``LOST`` or ``WORDS``}, at most ``LOGO_MOST`` bytes."""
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
        write(sp, path, app, logos)
    except OSError as exc:
        raise OwnError(f"The vehicle could not be saved in {folder}: {exc.strerror or exc}. Pick another folder") from exc
    return path


def copy(path: str, folder: str = "", app: str = "") -> str:
    """A second one beside it, or in another folder -> its file. A file that cannot be used is not copied."""
    f = look(path, app)
    return save(f.sp, folder or os.path.dirname(path), name_of(path), f.app if f.newer else app, logos=f.logos)     # (still a newer app's: who gets it next is told too)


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
    """[(id, name, vehicle)] of the vehicles that come with the app, of one type ("" = all but trains). One that this version cannot make is left out."""
    if not _READY:
        with open(READY_FILE, encoding="utf-8") as f:
            for r in json.load(f):
                sp = spec.read(json.dumps(r["vehicle"]))
                if sp is not None and not spec.problems(sp):
                    _READY[r["id"]] = (r["name"], sp)
    if group == "rail":                                                   # (trains: by their rules, core/vehicles/train_uses.py)
        from . import train_uses
        return train_uses.ready()
    return [(i, n, dict(sp)) for i, (n, sp) in _READY.items() if not group or spec.get(sp["kind"]).group == group]
