"""The sling table being made in the table window (task 0657c) – plain Python, no Blender.

``core/sling_standard.py`` (task 0657a) is the table as a file; this is the table **while a person edits it**: a copy
that may be wrong for a moment (a colour half typed, a WLL twice), which the window shows with its refusals in plain
words, and which is saved only when it is right. ``blender/ops_sling_tables.py`` keeps one ``Draft`` for the window and
draws it; every rule lives here so it is tested without Blender (``tests/test_sling_draft.py``).

* a **kind** at a time (round sling / web sling; task 0657e: chain / wire rope), a **row** selected; ``set_field`` changes
  the selected row (a changed WLL – a chain's or rope's size or grade – puts the row in its place, the Default tick stays
  on one row per kind); a new table holds no chain or rope row: ``add_row`` starts one, ``fill`` takes the usual sizes;
* **lengths** are one text ("1, 1.5, 2, 3"); a text that does not read is kept as typed and refused in words;
* ``problems`` = what ``sling_standard.problems`` refuses (plus the name and a table with no row), ``bad_rows`` = which
  rows, ``warnings`` = what is allowed but worth a look (an EN step in another colour);
* ``save`` writes the library item (``lifting_library.write_item``) **with the version raised** (a table that was read
  from a file or saved before; a new one starts at 1), the same ``id`` – and says so in words when the folder cannot be
  written to (``locations.writable``: tried for real, as 0272 does);
* task 0833c: ``save`` looks at what is in the folder first. Anything there that is not the table as it was opened – another
  table, a spreader, a version somebody else saved meanwhile – raises ``Conflict`` with the question in words; saving again
  with ``over=`` that conflict replaces it, and only it. A changed **name** makes a separate table: an ``id`` of its own,
  version 1, the old file untouched. ``dirty`` = there are changes that no file has.
"""

from __future__ import annotations

import copy
import hashlib
import os
import re
import time
import uuid
from dataclasses import dataclass

from . import lifting_library as LL
from . import locations as L
from . import sling_standard as SS

KINDS = SS.KINDS
AUTO = -1                       # the Stripes field's "one per tonne" (a row's ``stripes`` None)


class DraftError(ValueError):
    """A refusal, in plain words."""


class Conflict(DraftError):
    """Something else is where the table would go: the question in words, and what was there when it was asked."""

    def __init__(self, words: str, there: "There"):
        super().__init__(words)
        self.there = there


@dataclass
class There:
    """What a table's folder holds now."""
    mark: str                       # changes with the place and with what the file holds
    path: str = ""
    kind: str = ""                  # "" = nothing the app can read
    name: str = ""
    std: SS.Standard | None = None  # a sling table that reads
    when: str = ""                  # " , saved by anna, 22 Dec 2026 14:05"


_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _when(t) -> str:
    return f"{t.tm_mday} {_MONTHS[t.tm_mon - 1]} {t.tm_year} {t.tm_hour:02d}:{t.tm_min:02d}"


def _saved_words(std: SS.Standard | None, path: str) -> str:
    """' – saved by anna, 22 Dec 2026 14:05': the name if the file says it, the time from the file or its date on disk."""
    by, on = (std.saved_by, std.saved_on) if std is not None else ("", "")
    try:
        on = _when(time.strptime(on[:16], "%Y-%m-%dT%H:%M"))
    except ValueError:
        try:
            on = _when(time.localtime(os.path.getmtime(path)))
        except (OSError, ValueError, OverflowError):
            on = ""
    bits = ([f"by {by}"] if by else []) + ([on] if on else [])
    return " – saved " + ", ".join(bits) if bits else ""


def look_at(folder: str, name: str) -> There | None:
    """What lies where a table of that name would be saved (None: nothing). Capitals do not count, as on Windows."""
    want = LL.folder_name(name).casefold()
    try:
        hit = sorted(n for n in os.listdir(folder) if n.casefold() == want)
    except FileNotFoundError:
        return None
    if not hit:
        return None
    sub = os.path.join(folder, next((n for n in hit if n == LL.folder_name(name)), hit[0]))
    if os.path.isdir(sub) and not os.listdir(sub):
        return None
    try:
        item = LL.read_item(sub, builtin=False)
        path, kind = item.path, item.kind
    except Exception:  # noqa: BLE001 – a file nothing can read is still somebody's file
        item, path, kind = None, "", ""
    raw = b""
    if path:
        with open(path, "rb") as fh:
            raw = fh.read()
    std = None
    if item is not None and kind == SS.KIND and not item.problems:
        try:
            std = SS.read(item.data, "", path)
        except SS.StandardError:
            pass
    return There(hashlib.sha256(os.path.normcase(sub).encode("utf-8", "replace") + b"\0" + raw).hexdigest(), path, kind,
                 item.name if kind else hit[0], std, _saved_words(std, path or sub))


def names_in(folder: str) -> set:
    """The names taken in a folder ('' or one that cannot be read: none)."""
    try:
        return set(os.listdir(folder)) if folder else set()
    except OSError:
        return set()


def free_name(name: str, taken) -> str:
    """The name itself when nothing has it, else "My slings 2", "My slings 3" …"""
    used = set()
    for t in taken:
        try:
            used.add(LL.folder_name(t).casefold())
        except LL.LibraryError:
            pass
    name = str(name).strip()
    m = re.fullmatch(r"(.*\S)\s+(\d{1,3})", name)
    counted = m is not None and LL.folder_name(m.group(1)).casefold() in used      # "My slings 2", not "Yoke 12"
    base, k = (m.group(1), int(m.group(2))) if counted else (name, 1)
    while LL.folder_name(name).casefold() in used:
        k += 1
        name = f"{base} {k}"
    return name


def _clean(v) -> float:
    """A typed number without the tail 32 bits give it (the window's 32.1 arrives as 32.099998474121094)."""
    return float(f"{float(v):.6g}")


def _copy_std(std: SS.Standard) -> SS.Standard:
    return SS.Standard(std.id, std.name, std.version,
                       {k: [SS.Row(**r.__dict__) for r in v] for k, v in std.rows.items()},
                       {k: list(v) for k, v in std.lengths.items()}, std.source, std.level, std.path)


def lengths_text(lengths) -> str:
    return ", ".join(f"{x:g}" for x in lengths)


def read_lengths(text: str) -> list:
    """The lengths of a text, in metres. Separated by commas or spaces ("1, 1.5, 2, 3"); a text with ';' in it is cut at
    the ';' only, so a decimal comma works there ("1,5; 2; 3"). Raises ``DraftError`` in words."""
    t = str(text or "").replace("\n", " ")
    parts = t.split(";") if ";" in t else t.replace(",", " ").split()
    out = []
    for p in (x.strip() for x in parts):
        if not p:
            continue
        try:
            out.append(float(p.replace(",", ".")))
        except ValueError:
            raise DraftError(f"'{p}' is not a length: write the lengths in metres, like 1, 1.5, 2, 3.") from None
    return out


class Draft:
    """One table being edited."""

    def __init__(self, std: SS.Standard, fresh: bool = False):
        self.std = _copy_std(std)
        self.fresh = fresh                       # never saved: its first save keeps version 1
        self.kind = KINDS[0]
        self.sel = 0
        self._text: dict = {}                    # kind -> the lengths text as typed (when it did not read)
        self.opened_name = std.name              # the name it was opened or last saved under
        self.opened_path = std.path
        self.seen = None if fresh else self.std.to_data()    # what its file held then
        self._start = self._now()

    def _now(self) -> dict:
        """All that can be typed, as plain data (to see whether anything was changed)."""
        return {"name": self.std.name, "text": dict(self._text),
                "slings": {k: ([r.to_data(k) for r in self.std.rows.get(k, ())], list(self.std.lengths.get(k, ())))
                           for k in KINDS}}

    @property
    def dirty(self) -> bool:
        """Are there changes no file has?"""
        return self._now() != self._start

    @property
    def separate(self) -> bool:
        """Was it given another name than the table it was opened from: a table of its own when saved."""
        if self.fresh:
            return False
        try:
            return LL.folder_name(self.std.name).casefold() != LL.folder_name(self.opened_name).casefold()
        except LL.LibraryError:                  # no name (yet)
            return False

    # --- what is there -------------------------------------------------------------------------------------------

    def rows(self, kind: str | None = None) -> list:
        return self.std.rows.setdefault(kind or self.kind, [])

    def row(self) -> SS.Row | None:
        r = self.rows()
        return r[self.sel] if 0 <= self.sel < len(r) else None

    def select(self, kind: str | None = None, index: int | None = None) -> None:
        if kind is not None and kind in KINDS and kind != self.kind:
            self.kind = kind
            self.sel = 0
        if index is not None:
            self.sel = max(0, min(int(index), len(self.rows()) - 1)) if self.rows() else 0

    # --- the rows ------------------------------------------------------------------------------------------------

    def add_row(self) -> SS.Row:
        """A new row after the selected one: its WLL the next whole tonne above the table's last free one, its size
        the selected row's (or the kind's first), its colour EN's for that WLL. A chain or rope: ``_next_steel``."""
        rows = self.rows()
        if len(rows) >= SS.MAX_ROWS:
            raise DraftError(f"A table holds at most {SS.MAX_ROWS} rows of one kind.")
        base = self.row() or (rows[-1] if rows else None)
        if self.steel:
            new = self._next_steel(rows, base)
            rows.append(new)
            self._sort(new)
            return new
        wll = float(int(max((r.wll for r in rows), default=0.0)) + 1)
        while any(abs(r.wll - wll) < 1e-6 for r in rows):
            wll += 1
        new = SS.Row(wll, SS.en_colour(wll), base.width if base else 50.0, base.thickness if base else 6.0,
                     base.eye if base else 0.0, base.stripes if base else None)
        rows.append(new)
        self._sort(new)
        return new

    def _sort(self, picked: SS.Row) -> None:
        """The rows in their order, ``picked`` still picked (two rows may be equal for a moment: told apart by identity)."""
        self.rows().sort(key=lambda r: SS.row_key(self.kind, r))
        self.sel = next(i for i, r in enumerate(self.rows()) if r is picked)

    def _next_steel(self, rows: list, base: SS.Row | None) -> SS.Row:
        """The next usual size above the picked row's that the table does not have, of the same grade, with the built-in WLL
        and the picked row's tag colour; the first row of a table: a grade 8 chain of 10 mm, a rope of 16 mm. Above the
        largest usual size: 1 mm more, its WLL by the steel."""
        usual = SS.the_builtin().rows[self.kind]
        if base is None:
            r = next(x for x in usual if x.diameter == (10 if self.kind == "chain" else 16))
            return SS.Row(**r.__dict__)
        have = {SS.row_key(self.kind, r) for r in rows}
        r = next((x for x in usual if x.grade == base.grade and x.diameter > base.diameter
                  and SS.row_key(self.kind, x) not in have), None)
        if r is None:
            r = SS.Row(0.0, diameter=float(int(max(x.diameter for x in rows if x.grade == base.grade)) + 1), grade=base.grade)
            r.wll = _clean(f"{SS.carries(self.kind, r):.3g}")
        return SS.Row(**{**r.__dict__, "colour": base.colour})

    @property
    def steel(self) -> bool:
        """Is the kind shown a chain or a wire rope (its rows are sizes)?"""
        return self.kind in SS.STEEL

    def fill(self) -> None:
        """The usual sizes as the kind's rows, to be made the company's own – into an empty list only."""
        if self.rows():
            raise DraftError("There are rows already: Remove row takes one away.")
        self.std.rows[self.kind] = SS.usual_rows(self.kind)
        if not self.lengths_text():
            self.std.lengths[self.kind] = list(SS.the_builtin().lengths[self.kind])
        self.sel = 0

    def remove_row(self) -> None:
        rows = self.rows()
        if not rows or self.row() is None:
            raise DraftError("Pick the row to remove first.")
        del rows[self.sel]
        self.sel = max(0, min(self.sel, len(rows) - 1))

    def set_field(self, name: str, value) -> None:
        """Change one field of the selected row. ``wll`` re-sorts, ``default`` stays on one row, ``stripes`` of
        ``AUTO`` (-1) is "one per tonne", a colour is kept as typed (the window says what is wrong with it)."""
        r = self.row()
        if r is None:
            return
        if name in ("wll", "diameter"):
            setattr(r, name, _clean(value))
            self._sort(r)
        elif name == "grade":
            r.grade = int(value)
            self._sort(r)
        elif name == "colour":
            r.colour = str(value).strip()
        elif name in ("width", "thickness", "eye", "wll2", "wll4"):
            setattr(r, name, _clean(value))
        elif name == "stripes":
            r.stripes = None if int(value) < 0 else int(value)
        elif name == "label":
            r.label = str(value)[:80]
        elif name == "default":
            if value:
                for x in self.rows():
                    x.default = x is r
            else:
                r.default = False
        else:
            raise KeyError(name)

    def field(self, name: str):
        """The selected row's value of a field (a neutral one when there is no row)."""
        r = self.row()
        if r is None:
            return {"colour": "", "label": "", "default": False, "stripes": AUTO, "grade": 8}.get(name, 0.0)
        if name == "stripes":
            return AUTO if r.stripes is None else int(r.stripes)
        return getattr(r, name)

    # --- the lengths ---------------------------------------------------------------------------------------------

    def lengths_text(self, kind: str | None = None) -> str:
        k = kind or self.kind
        return self._text.get(k, lengths_text(self.std.lengths.get(k, ())))

    def set_lengths_text(self, text: str) -> None:
        try:
            self.std.lengths[self.kind] = sorted(read_lengths(text))
            self._text.pop(self.kind, None)
        except DraftError:
            self._text[self.kind] = str(text)

    def length_error(self, kind: str | None = None) -> str:
        k = kind or self.kind
        if k not in self._text:
            return ""
        try:
            read_lengths(self._text[k])
        except DraftError as exc:
            return str(exc)
        return ""

    # --- what is wrong, what is only worth a look ------------------------------------------------------------------

    def data(self, version: int | None = None) -> dict:
        d = self.std.to_data()
        d["version"] = int(version if version is not None else self.std.version)
        for k in KINDS:                              # a kind with no row is not written; its lengths go with it
            if not self.rows(k):
                d["slings"].pop(k, None)
        return d

    def problems(self) -> list:
        out = []
        if not self.std.name.strip():
            out.append("Give the table a name.")
        for k in KINDS:
            e = self.length_error(k)
            if e:
                out.append(f"{SS.TITLES[k]}s: {e}")
        d = self.data()
        if not d["slings"]:
            out.append("A table needs at least one row: pick a kind above the list, then Add row.")
        else:
            out += SS.problems(d)
        return out

    def bad_rows(self, kind: str | None = None) -> set:
        """The indexes of the rows of a kind that are refused on their own (a wrong number, colour or default)."""
        k = kind or self.kind
        bad = set()
        for i, r in enumerate(self.rows(k)):
            one = {"units": {"mass": "t", "length": "m"}, "slings": {k: {"rows": [r.to_data(k)], "lengths": []}}}
            if SS.problems(one):
                bad.add(i)
        keys = [SS.row_key(k, r) for r in self.rows(k)]
        bad |= {i for i, x in enumerate(keys) if keys.count(x) > 1}
        return bad

    def warnings(self) -> list:
        try:
            return SS.warnings_of(self.std)
        except Exception:                            # a colour half typed: the problems say it
            return []

    # --- saving ------------------------------------------------------------------------------------------------------

    def next_version(self) -> int:
        if self.separate:
            return 1
        return self.std.version if self.fresh else self.std.version + 1

    def _question(self, t: There, same: bool, elsewhere: bool) -> str:
        if same and not elsewhere:
            return (f"'{t.name}' was changed in the folder since you opened it: version {t.std.version} is there now"
                    f"{t.when}. Replace it with yours?")
        if same:
            return f"'{t.name}' is in that folder already: version {t.std.version}{t.when}. Replace it with yours?"
        if t.kind == SS.KIND:
            return f"Another sling table called '{t.name}' is in that folder already{t.when}. Replace it?"
        if t.kind:
            return (f"'{t.name}' in that folder is other lifting equipment ({t.kind.replace('_', ' ')}){t.when}. "
                    "Replace it with this table?")
        return f"'{t.name}' is in that folder already, and it cannot be read{t.when}. Replace it?"

    def save(self, folder: str, over: Conflict | None = None, by: str = "") -> str:
        """Write the table into a Lifting equipment folder with its version raised; its path. Refused in words
        (``DraftError``): a table with problems, no folder, a folder that is gone or cannot be written to. Something else
        there already: ``Conflict`` with the question; ``over=`` that conflict is the user's Replace. ``by`` = who saves
        (written into the file, so the next question can name them)."""
        p = self.problems()
        if p:
            raise DraftError("Not saved: " + " ".join(p))
        if not folder:
            raise DraftError("No folder to save into: add a Lifting equipment folder in Fresing Settings > Locations.")
        if not os.path.isdir(folder):
            raise DraftError(f"Not saved: {folder} is not there now (a share that is not connected, or a folder that was "
                             "moved). Pick another folder under Save to.")
        if not L.writable(folder):
            raise DraftError(f"Not saved: {folder} cannot be written to (it is read-only). Pick another folder under "
                             "Save to – your own one is always possible.")
        try:
            return self._write(folder, over, by)
        except LL.LibraryError as exc:
            raise DraftError(str(exc)) from None
        except OSError as exc:
            raise DraftError(f"Not saved: {folder} did not take the file ({exc.strerror or exc}). Your changes are still "
                             "here: try again, or pick another folder under Save to.") from None

    def _write(self, folder: str, over: Conflict | None, by: str) -> str:
        sid = uuid.uuid4().hex if self.separate else self.std.id
        version = self.next_version()
        t = look_at(folder, self.std.name)
        if t is not None:
            same = t.std is not None and SS.same_table(t.std, sid)
            elsewhere = bool(self.opened_path) and not L.same_path(t.path, self.opened_path)
            if not (same and not elsewhere and t.std.to_data() == self.seen):
                if over is None or over.there.mark != t.mark:
                    raise Conflict(self._question(t, same, elsewhere), t)
            if same:
                version = max(version, t.std.version + 1)
        data = {**self.data(version), "id": sid}
        if by:
            data["saved_by"] = str(by)[:60]
        data["saved_on"] = time.strftime("%Y-%m-%dT%H:%M")
        w = LL.write_item(data, folder, builtin_folder=None)
        self.std.id, self.std.version, self.std.path = sid, version, w.path
        self.fresh = False
        self.opened_name, self.opened_path = self.std.name, w.path
        self.seen = SS.read(data).to_data()
        self._start = self._now()
        return w.path

    def save_beside(self, folder: str, taken=(), by: str = "") -> str:
        """Save under the next free name ("My slings 2") as a table of its own; the path. When it is refused the name
        stays as it was."""
        was = self.std.name
        try:
            self.std.name = free_name(was, set(taken) | names_in(folder))
            return self.save(folder, by=by)
        except LL.LibraryError as exc:
            raise DraftError(str(exc)) from None
        except DraftError:
            self.std.name = was
            raise


def from_standard(std: SS.Standard) -> Draft:
    """A draft of a table read from a file (its first save raises the version). The file is read again when it is there:
    somebody may have saved it since the library was read."""
    if std.path and os.path.isfile(std.path):
        try:
            it = LL.read_item(std.path, builtin=False)
            now = SS.read(it.data, std.level, std.path)
            if not it.problems and SS.same_table(now, std.id):
                std = now
        except Exception:  # noqa: BLE001 – not readable now: as the library had it (a save then asks)
            pass
    return Draft(std, fresh=False)


def new_draft(name: str = "My slings", start: SS.Standard | None = None) -> Draft:
    """A new table (a fresh id, version 1) started from another table, the built-in EN 1492 colour code by default."""
    return Draft(SS.new(name, start), fresh=True)


def copy_of(d: Draft) -> Draft:
    return copy.deepcopy(d)
