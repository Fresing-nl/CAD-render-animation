"""The sling table being made in the table window (task 0657c) – plain Python, no Blender.

``core/sling_standard.py`` (task 0657a) is the table as a file; this is the table **while a person edits it**: a copy
that may be wrong for a moment (a colour half typed, a WLL twice), which the window shows with its refusals in plain
words, and which is saved only when it is right. ``blender/ops_sling_tables.py`` keeps one ``Draft`` for the window and
draws it; every rule lives here so it is tested without Blender (``tests/test_sling_draft.py``).

* a **kind** at a time (round sling / web sling), a **row** selected; ``set_field`` changes the selected row (a changed
  WLL puts the row in its place, the Default tick stays on one row per kind);
* **lengths** are one text ("1, 1.5, 2, 3"); a text that does not read is kept as typed and refused in words;
* ``problems`` = what ``sling_standard.problems`` refuses (plus the name and a table with no row), ``bad_rows`` = which
  rows, ``warnings`` = what is allowed but worth a look (an EN step in another colour);
* ``save`` writes the library item (``lifting_library.write_item``) **with the version raised** (a table that was read
  from a file or saved before; a new one starts at 1), the same ``id`` – and says so in words when the folder cannot be
  written to (``locations.writable``: tried for real, as 0272 does).
"""

from __future__ import annotations

import copy

from . import lifting_library as LL
from . import locations as L
from . import sling_standard as SS

KINDS = SS.TEXTILE
AUTO = -1                       # the Stripes field's "one per tonne" (a row's ``stripes`` None)


class DraftError(ValueError):
    """A refusal, in plain words."""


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
        self.original = std.version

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
        the selected row's (or the kind's first), its colour EN's for that WLL."""
        rows = self.rows()
        if len(rows) >= SS.MAX_ROWS:
            raise DraftError(f"A table holds at most {SS.MAX_ROWS} rows of one kind.")
        base = self.row() or (rows[-1] if rows else None)
        wll = float(int(max((r.wll for r in rows), default=0.0)) + 1)
        while any(abs(r.wll - wll) < 1e-6 for r in rows):
            wll += 1
        new = SS.Row(wll, SS.en_colour(wll), base.width if base else 50.0, base.thickness if base else 6.0,
                     base.eye if base else 0.0, base.stripes if base else None)
        rows.append(new)
        rows.sort(key=lambda r: r.wll)
        self.sel = rows.index(new)
        return new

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
        if name == "wll":
            r.wll = float(value)
            self.rows().sort(key=lambda x: x.wll)
            self.sel = next(i for i, x in enumerate(self.rows()) if x is r)
        elif name == "colour":
            r.colour = str(value).strip()
        elif name in ("width", "thickness", "eye"):
            setattr(r, name, float(value))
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
            return {"colour": "", "label": "", "default": False, "stripes": AUTO}.get(name, 0.0)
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
            out.append("A table needs at least one row: Add a row for a round or a web sling.")
        else:
            out += SS.problems(d)
        return out

    def bad_rows(self, kind: str | None = None) -> set:
        """The indexes of the rows of a kind that are refused on their own (a wrong number, colour or default)."""
        k = kind or self.kind
        bad = set()
        for i, r in enumerate(self.rows(k)):
            one = {"slings": {k: {"rows": [r.to_data()], "lengths": []}}}
            if SS.problems(one):
                bad.add(i)
        wlls = [round(r.wll, 6) for r in self.rows(k)]
        bad |= {i for i, w in enumerate(wlls) if wlls.count(w) > 1}
        return bad

    def warnings(self) -> list:
        try:
            return SS.warnings_of(self.std)
        except Exception:                            # a colour half typed: the problems say it
            return []

    # --- saving ------------------------------------------------------------------------------------------------------

    def next_version(self) -> int:
        return self.std.version if self.fresh else self.std.version + 1

    def save(self, folder: str) -> str:
        """Write the table into a Lifting equipment folder with its version raised; its path. Refused in words:
        a table with problems, no folder, a folder that cannot be written to."""
        p = self.problems()
        if p:
            raise DraftError("Not saved: " + " ".join(p))
        if not folder:
            raise DraftError("No folder to save into: add a Lifting equipment folder in Fresing Settings > Locations.")
        if not L.writable(folder):
            raise DraftError(f"Not saved: {folder} cannot be written to (it is read-only). Pick another folder under "
                             "Save to – your own one is always possible.")
        version = self.next_version()
        try:
            w = LL.write_item(self.data(version), folder, builtin_folder=None)
        except LL.LibraryError as exc:
            raise DraftError(str(exc)) from None
        self.std.version = version
        self.fresh = False
        self.std.path = w.path
        return w.path


def from_standard(std: SS.Standard) -> Draft:
    """A draft of a table read from a file (its first save raises the version)."""
    return Draft(std, fresh=False)


def new_draft(name: str = "My slings", start: SS.Standard | None = None) -> Draft:
    """A new table (a fresh id, version 1) started from another table, the built-in EN 1492 colour code by default."""
    return Draft(SS.new(name, start), fresh=True)


def copy_of(d: Draft) -> Draft:
    return copy.deepcopy(d)
