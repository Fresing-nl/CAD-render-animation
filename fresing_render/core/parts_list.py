"""The parts list for Excel (task 0568, Make > Parts list (CSV)) – rows and counting, no Blender.

* **One row per different part.** "The same part" = the same STEP file + the same part name (the name the CAD file
  gives the part, e.g. "Bolt M12x40" or Inventor's part file name), never only the shape: two parts of one shape with
  other names are two rows, a part used 40 times is one row with Count 40. Rows are sorted by name (case and accents
  aside, then by file).
* **Columns:** Name · File · Count · Group · Material · Mass each · Mass total · Mass from. A row whose copies sit in
  different groups (or have different looks) lists them all ("Frame / Covers").
* **Mass** only where the app knows it: an entered mass, or volume x the look's density ("estimate (volume x
  density)", the Lifting workspace's own words). A part whose shape is not a closed solid has no volume: its mass
  stays empty, "Mass from" says why – never a guess shown as a fact. Mass each is empty when the copies differ
  (a scaled copy); Mass total still adds them up when every copy is known.
* **The file:** ``core/csv_out`` – the PC's list separator and decimal sign, UTF-8 with the mark Excel reads ø / ü
  with, Windows line ends. Line 1: the project's name and the date; line 2: the column titles (mass in the user's
  unit, the unit in the title); then the rows; a blank line; the totals (rows, parts, mass known for N of M).
"""

from __future__ import annotations

import datetime as _dt
import unicodedata
from dataclasses import dataclass, field

from . import csv_out, units

ESTIMATE = "estimate (volume x density)"
ASSUMED_STEEL = "estimate (look not in the density table: steel assumed)"
NOT_CLOSED = "unknown (not a closed solid)"
MIXED = "estimate (copies differ)"
HEAD = ("Name", "File", "Count", "Group", "Material")
EXTRA_DIGITS = 3            # mass cells: the unit's own decimals + 3 (a bolt in tonnes still shows: 0.00012 t)


@dataclass
class Part:
    """One placed part, as the Blender side reads it. ``mass`` in kg (None = unknown), ``source`` = where it came from
    (``ESTIMATE``, "entered (…)", or why it is unknown)."""
    name: str
    file: str = ""
    group: str = ""
    material: str = ""
    mass: float | None = None
    source: str = ""


@dataclass
class Row:
    name: str
    file: str
    count: int = 0
    groups: list = field(default_factory=list)
    materials: list = field(default_factory=list)
    masses: list = field(default_factory=list)
    sources: list = field(default_factory=list)

    @property
    def group(self) -> str:
        return " / ".join(self.groups)

    @property
    def material(self) -> str:
        return " / ".join(self.materials)

    @property
    def known(self) -> bool:
        """Every copy has a mass."""
        return bool(self.masses) and all(m is not None for m in self.masses)

    @property
    def mass_total(self) -> float | None:
        return float(sum(self.masses)) if self.known else None

    @property
    def mass_each(self) -> float | None:
        if not self.known:
            return None
        lo, hi = min(self.masses), max(self.masses)
        return float(self.masses[0]) if hi - lo <= 1e-6 * max(abs(hi), 1e-12) else None

    @property
    def source(self) -> str:
        if self.known and self.mass_each is None:
            return MIXED if all(s in (ESTIMATE, ASSUMED_STEEL) for s in self.sources) else " / ".join(_unique(self.sources))
        unknown = [s for m, s in zip(self.masses, self.sources) if m is None]
        if unknown:
            return unknown[0] if len(unknown) == len(self.masses) else \
                f"{unknown[0]} for {len(unknown)} of {len(self.masses)}"
        return " / ".join(_unique(self.sources))


def _unique(items) -> list:
    out = []
    for x in items:
        if x and x not in out:
            out.append(x)
    return out


def key_of(p: Part) -> tuple:
    """What makes two placed parts "the same part": file + name (a name's surrounding spaces aside)."""
    return (p.file.strip().casefold(), p.name.strip())


def _sort_key(r: Row) -> tuple:
    base = unicodedata.normalize("NFKD", r.name).encode("ascii", "ignore").decode().casefold()
    return (base, r.name.casefold(), r.name, r.file.casefold())


def rows(parts) -> list[Row]:
    """Placed parts -> one Row per different part (sorted by name)."""
    by: dict = {}
    for p in parts:
        k = key_of(p)
        r = by.get(k)
        if r is None:
            r = by[k] = Row(p.name.strip(), p.file)
        r.count += 1
        if p.group and p.group not in r.groups:
            r.groups.append(p.group)
        if p.material and p.material not in r.materials:
            r.materials.append(p.material)
        r.masses.append(None if p.mass is None else float(p.mass))
        r.sources.append(p.source or "")
    return sorted(by.values(), key=_sort_key)


@dataclass
class Totals:
    rows: int
    parts: int
    known_rows: int
    mass: float              # kg, of the rows whose mass is known


def totals(rs) -> Totals:
    known = [r for r in rs if r.known]
    return Totals(len(rs), sum(r.count for r in rs), len(known), float(sum(r.mass_total for r in known)))


def mass_unit(choice: units.Choice | None = None) -> units.Unit:
    return (choice or units.current()).unit("mass")


def _mass_cell(kg, unit: units.Unit, sep: str):
    """A mass as Excel reads it: fixed decimals (never "1e-05"), trailing zeros dropped, the PC's decimal sign."""
    if kg is None:
        return ""
    t = csv_out.number(float(kg) / unit.factor, unit.decimals + EXTRA_DIGITS, sep)
    dec = csv_out.decimal(sep)
    if dec in t:
        t = t.rstrip("0").rstrip(dec)
    return "0" if t in ("-0", "") else t


def sheet(rs, project: str = "", when: _dt.datetime | None = None, choice: units.Choice | None = None,
          scope: str = "", sep: str | None = None) -> list[list]:
    """The CSV's rows (cells: text or numbers; the masses written already with the PC's decimal sign)."""
    sep = csv_out.separator() if sep is None else sep
    unit = mass_unit(choice)
    when = when or _dt.datetime.now()
    title = f"Parts list – {project or 'project'} – {when:%Y-%m-%d %H:%M}"
    if scope:
        title += f" – {scope}"
    out: list[list] = [[csv_out.safe_cell(title)],
                       list(HEAD) + [f"Mass each ({unit.word})", f"Mass total ({unit.word})", "Mass from"]]
    for r in rs:
        safe = csv_out.safe_cell
        out.append([safe(r.name), safe(r.file), r.count, safe(r.group), safe(r.material),
                    _mass_cell(r.mass_each, unit, sep), _mass_cell(r.mass_total, unit, sep), safe(r.source)])
    t = totals(rs)
    out.append([])
    out.append(["Total", "", t.parts, "", "", "", _mass_cell(t.mass if t.known_rows else None, unit, sep),
                f"{t.rows} different parts, {t.parts} parts; mass known for {t.known_rows} of {t.rows}"])
    return out


def write(path: str, rs, project: str = "", when=None, choice=None, scope: str = "", sep: str | None = None) -> str:
    sep = csv_out.separator() if sep is None else sep
    return csv_out.write(path, sheet(rs, project, when, choice, scope, sep), sep)


def text(rs, project: str = "", when=None, choice=None, scope: str = "", sep: str | None = None) -> str:
    sep = csv_out.separator() if sep is None else sep
    return csv_out.text(sheet(rs, project, when, choice, scope, sep), sep)


def file_name(project: str) -> str:
    """``<project> parts list.csv`` – characters Windows refuses in a file name taken out."""
    stem = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in (project or "project")).strip(" .")
    return f"{stem or 'project'} parts list.csv"


def saved_line(t: Totals) -> str:
    from .words import plural
    return f"Saved: {plural(t.rows, 'row')}, {plural(t.parts, 'part')}"
