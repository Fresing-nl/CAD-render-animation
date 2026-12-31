"""Own parts (task 0859i): a part of the library kept under a name, as a small file. No Blender.

A kept part = its kind, the kind's version that drew it, its settings, the looks that are not the kind's own, a name, and how
big it was (``size``, mm) – **no mesh**: it is drawn from its settings each time it is placed. So an improved shape never
changes the file; it shows when the part is placed again, and ``newer`` says beforehand what differs in size. Parts that stand
in a project already are not touched by any of this.

File: ``.frpart``, JSON, ``FORMAT``. ``read`` refuses with a ``PartFileError``, a sentence for the user."""
from __future__ import annotations

import json
import math
import os
import re
import time
from dataclasses import dataclass, field

import numpy as np

from . import parts as core
from .locations import RESERVED
from .parts import num, say, shapes

EXT = ".frpart"
FORMAT = 1
TAG = "library part"
KIND = "parts"                            # its folders: ``core/locations.KINDS``
BIGGEST = 2_000_000                       # bytes: a real one has 1 – 20 kB
LONGEST = 80                              # characters of a name
LOOK_FIELDS = ("material", "color", "mat_key", "wear", "rust", "fin_size", "fin_angle", "fin_amount", "fin_base", "fin_kind",
               "adj_shine", "adj_metal", "adj_dirt", "adj_relief", "adj_coat")


class PartFileError(ValueError):
    """A file or a name that cannot be used; the message is a sentence for the user."""


@dataclass
class Kept:
    name: str
    kind: str                             # its kind's id
    v: int                                # the kind's version that drew it
    s: dict                               # its settings, as that version wants them
    looks: list = field(default_factory=list)            # [{"group", "parts": [keys], "look": {field: value}, "own": {…}}]
    size: tuple = ()                      # (x, y, z) mm of the shape it had
    note: str = ""                        # what was made to fit while it was read

    def settings(self) -> dict:
        """The settings as today's kind wants them."""
        k = core.get(self.kind)
        return k.settle(k.upgrade(self.s, self.v) if self.v < k.version else self.s).s


# ---- its size ------------------------------------------------------------------------------------------------------------

_SIZES: dict = {}


def box_of(kind, s: dict) -> tuple:
    """(lowest corner, highest corner) mm of a part's shape in its own frame, kept."""
    key = kind.id, kind.version, json.dumps(s, sort_keys=True)
    if key not in _SIZES:
        v = np.concatenate([shapes.mesh_of(p).v for ps in kind.parts(s).values() for _look, p in ps.values()])
        while len(_SIZES) > 60:
            _SIZES.pop(next(iter(_SIZES)))
        _SIZES[key] = tuple(v.min(axis=0).tolist()), tuple(v.max(axis=0).tolist())
    return _SIZES[key]


def size_of(kind, s: dict) -> tuple:
    """(x, y, z) mm."""
    lo, hi = box_of(kind, s)
    return tuple(round(b - a, 2) for a, b in zip(lo, hi))


def size_words(size) -> str:
    return " x ".join(num(round(x, 1)) for x in size) + " mm"


def differs(was, now) -> str:
    """What a new shape does to the size: "248 x 100 x 3000 mm instead of 240 x 100 x 3000 mm"."""
    if not was:
        return ""
    if all(abs(a - b) < 0.05 for a, b in zip(was, now)):
        return f"the size stays {size_words(now)}"
    return f"{size_words(now)} instead of {size_words(was)}"


def newer(p: Kept) -> str:
    """What to say of a part kept when the app drew its kind another way ("" = it is drawn as it was kept)."""
    k = core.get(p.kind)
    if p.v >= k.version:
        return ""
    try:
        words = differs(p.size, size_of(k, p.settings()))
    except shapes.Impossible as e:
        words = str(e)
    return say(f"Kept with an older shape, placed with today's: {words}" if words else "Kept with an older shape, placed with today's")


# ---- names -----------------------------------------------------------------------------------------------------------------

def bad_name(name: str) -> str:
    """Why a name cannot be a file's name ("" = it can)."""
    n = name.strip()
    if not n:
        return "Give the part a name"
    if len(n) > LONGEST:
        return f"The name is too long: {LONGEST} characters at most"
    wrong = sorted({c for c in n if c in '<>:"/\\|?*'})
    if wrong:
        return f"A name cannot have {' '.join(wrong)} in it: Windows does not allow it in a file name"
    if any(ord(c) < 32 or 0xD800 <= ord(c) < 0xE000 for c in n):
        return "The name has a character that cannot be in a file name"
    if n.startswith(".") or n.endswith("."):
        return "A name cannot begin or end with a dot"
    if n.split(".")[0].strip().casefold() in RESERVED:
        return f"'{n}' is a name Windows keeps for itself: take another one"
    return ""


def good_name(text: str) -> str:
    """A name made of any text: 'Pipe 4"' -> "Pipe 4 in"."""
    t = re.sub(r'(?<=\d)\s*["”″]', " in", str(text))
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "-", t).strip(" .-")[:LONGEST].strip(" .-")
    return "Part" if bad_name(t) else t


def there(folder: str, name: str) -> str:
    """The file of that name in a folder, whatever its capitals; "" = the name is free."""
    want = (name.strip() + EXT).casefold()
    try:
        return next((os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.casefold() == want), "")
    except OSError:
        return ""


def free_name(folder: str, name: str) -> str:
    """The name, or "<name> (2)", "(3)" … when a file has it already."""
    name = name.strip()
    if not there(folder, name):
        return name
    n = 2
    while there(folder, f"{name[:LONGEST - 6]} ({n})"):
        n += 1
    return f"{name[:LONGEST - 6]} ({n})"


# ---- the file ----------------------------------------------------------------------------------------------------------------

def text(p: Kept, app: str = "") -> str:
    return json.dumps({"fresing": TAG, "format": FORMAT, "app": app, "name": p.name, "kind": p.kind, "v": p.v, "s": p.s,
                       "looks": p.looks, "size": list(p.size)}, ensure_ascii=False, indent=1, allow_nan=False) + "\n"


def _no_number(what):
    raise ValueError(what)


def _damaged(why: str) -> PartFileError:
    return PartFileError(f"This part is damaged: {why}")


def _real(v) -> bool:
    try:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))
    except OverflowError:
        return False


def read(data: str) -> Kept:
    """The part in a file's text."""
    try:
        d = json.loads(data, parse_constant=_no_number)
    except (ValueError, RecursionError):
        raise PartFileError("This file cannot be read: it is damaged, or no part of Fresing Render") from None
    if not isinstance(d, dict) or d.get("fresing") != TAG:
        raise PartFileError(f"This is no part of Fresing Render ({EXT})")
    f, v = d.get("format"), d.get("v")
    if type(f) is not int or f < 1:
        raise _damaged("it does not say which format it has")
    if f > FORMAT:
        raise PartFileError("This part was kept by a newer Fresing Render: update the app to use it")
    if not isinstance(d.get("kind"), str) or type(v) is not int or v < 1:
        raise _damaged("it does not say what kind of part it is")
    k = core.kinds().get(d["kind"])
    if k is None:
        raise PartFileError(f"This version of the app has no part of the kind '{d['kind'][:40]}': update the app to use it")
    if v > k.version:
        raise PartFileError(f"This {k.label.lower()} was kept by a newer Fresing Render, which draws it another way: update the app to use it")
    s = d.get("s")
    if not isinstance(s, dict):
        raise _damaged("its settings are missing")
    if v == k.version:                                                   # (an older one: its kind reads it, ``upgrade``)
        _check(k, s)
    p = Kept(str(d.get("name") or k.label).strip()[:LONGEST], k.id, v, s, _looks(d.get("looks")), _size(d.get("size")))
    try:
        t = k.settle(k.upgrade(s, v) if v < k.version else s)
        json.dumps(t.s, allow_nan=False)
    except Exception:  # noqa: BLE001 - a kind reads what nobody can foresee in a file changed by hand
        raise _damaged("its settings make no part") from None
    if v == k.version and {a: b for a, b in t.s.items() if a in s} != s:
        p.note = say("Some of its settings cannot be: made to fit", t.note)
    return p


def _check(k, s: dict) -> None:
    fields = {f.key: f for f in k.fields}
    for key, v in s.items():
        f = fields.get(key)
        if key not in k.start:
            raise PartFileError(f"This {k.label.lower()} has a setting this version of the app does not know ('{str(key)[:40]}'): update the app to use it")
        if f is None or not f.choices and f.lo is None:                  # a tick, a text, points
            if type(v) is not type(k.start[key]):
                raise _damaged(f"its {f.label if f else key} cannot be read")
        elif f.choices:
            if v not in [c[0] for c in f.choices]:
                raise PartFileError(f"This {k.label.lower()} has '{str(v)[:40]}' for {f.label}, which this version of the app does not know: "
                                    "the file is damaged, or the app needs an update")
        elif not _real(v):
            raise _damaged(f"its {f.label} is no number")


def _size(v) -> tuple:
    return tuple(float(x) for x in v) if isinstance(v, list) and len(v) == 3 and all(_real(x) and x >= 0 for x in v) else ()


def _looks(rows) -> list:
    """The looks that can be read; a look is no reason to refuse a part."""
    out = []
    for r in rows if isinstance(rows, list) else ():
        if not isinstance(r, dict) or not isinstance(r.get("group"), str) or not r["group"].strip() or not isinstance(r.get("look"), dict) \
                or not isinstance(r.get("parts"), list):
            continue
        look = {k: v for k, v in r["look"].items() if k in LOOK_FIELDS and (isinstance(v, str) or _real(v))}
        own = r.get("own")
        one = {"group": r["group"].strip()[:60], "parts": [x for x in r["parts"] if isinstance(x, str)], "look": look}
        if isinstance(own, dict) and all(isinstance(own.get(k), str) for k in ("name", "title", "data")):
            one["own"] = {k: own[k] for k in ("name", "title", "data")}
        if one["parts"]:
            out.append(one)
    return out


def load(path: str) -> Kept:
    """The part in a file; its name is the file's (a file may be renamed)."""
    name = os.path.splitext(os.path.basename(path))[0]
    try:
        if os.path.getsize(path) > BIGGEST:
            raise PartFileError(f"'{name}' is too big to be a part of Fresing Render")
        with open(path, encoding="utf-8-sig") as f:
            p = read(f.read())
    except OSError:
        raise PartFileError(f"'{name}' cannot be opened: it is gone, or its folder cannot be reached") from None
    except UnicodeDecodeError:
        raise PartFileError(f"'{name}' cannot be read: it is damaged, or no part of Fresing Render") from None
    p.name = name
    return p


def write(p: Kept, path: str, app: str = "") -> None:
    """The file, whole or not at all. OSError when it cannot be."""
    data = text(p, app)
    tmp = os.path.join(os.path.dirname(path), f".{os.path.basename(path)}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
        put(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def put(tmp: str, path: str) -> None:
    """``os.replace``, tried again for ~1 s: Windows refuses while another program (a virus scan) has the file open."""
    for k in range(20):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if k == 19 or os.path.isdir(path):
                raise
            time.sleep(0.05)
