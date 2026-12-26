"""A company's sling tables in the app (task 0657b; designed in ``tasks/0657_prep/DESIGN.md`` §2.2 – 2.5).

``core/sling_standard.py`` (task 0657a) is the table itself – its file, its checks, ``choose`` / ``look`` / ``stamp`` /
``newer``. This module is where the app meets it:

* **the tables** = the lifting equipment library's items of kind ``sling_standard`` (``lifting.library()``: Company,
  Department, Mine – the folders of Fresing Settings > Locations, so a company's set-up file brings its table), each
  read with its folder's level; an item the library refused is left out (its reason shows in the library's list);
* **the table in use** (``in_use``) = the setting ``sling_table`` (kept in ``fresing_settings.json`` like every
  Fresing setting; a set-up file's ``settings`` may set it): "" = Automatic (the first Company table, then Department,
  then Mine, else the built-in EN 1492 colour code), a table's id (``sling_standard.key_of``), or ``sling_standard.BUILTIN_ID``;
* **the stamp**: a sling picked in the Lifting gear window (the Size / Length rows – ``stamp_node``) is written into
  its node with its table's row, so a project keeps its look on a PC without the company folder and a newer table
  changes nothing by itself (``newer_line`` says so; ``use_newer`` takes it for every sling of that table – one undo
  step, the operator's). A new round / web sling from the strip or a card takes the company table's Default row
  (``new_numbers``, ``stamp_new``); with the built-in table a new sling stays as before (its look is EN's by WLL).

The ratings never read the stamped look keys (``lifting_set.numbers``): only the WLL and the length the user picked.
"""
from __future__ import annotations

import copy

from bpy.props import StringProperty

from ..core import sling_standard as SS
from ..core import lifting_set as LS

KEY = "sling_table"                           # the setting's name (``prefs`` / ``fresing_settings.json``)
TEXTILE = SS.TEXTILE
NOT_LISTED = "not in your list"               # a typed length the table does not keep (owner's Q3)

PREFS = {
    KEY: StringProperty(
        name="Sling colours and sizes", default="",
        description="Which sling table the Lifting gear window uses for round and web slings' colours, sizes and "
                    "lengths: empty = Automatic (your company's table, then your department's, then your own, else "
                    "the EN 1492 colour code); otherwise a table's id. A sling keeps the colour and size it was given "
                    "when it was picked")}

_T: dict = {"src": None, "out": []}


def _level_of(path: str) -> str:
    """company / department / mine of the folder a table lies in ("mine" when it lies in none of them)."""
    import os
    from . import locations
    fp = os.path.normcase(os.path.abspath(path or ""))
    try:
        for loc in locations.folders("lifting"):
            root = os.path.normcase(os.path.abspath(loc.path)).rstrip("\\/")
            if fp.startswith(root + os.sep):
                return loc.level
    except Exception:  # noqa: BLE001 – Locations not ready (background, tests): the table still reads
        pass
    return "mine"


def tables(force: bool = False) -> list:
    """Every readable sling table of the lifting equipment library (``sling_standard.Standard``), in the library's
    order (Company, Department, Mine). Read again when the library is read again."""
    from . import lifting
    items = lifting.library(force)
    if _T["src"] is items and not force:
        return _T["out"]
    out = []
    for it in items:
        if it.kind != SS.KIND or it.problems or it.builtin:
            continue
        try:
            out.append(SS.read(it.data, _level_of(it.path), it.path))
        except SS.StandardError:
            continue
    _T.update(src=items, out=out)
    return out


def chosen() -> str:
    """The setting: '' (Automatic), a table's id or the built-in's."""
    from . import prefs
    try:
        p = prefs.get()
        return str(getattr(p, KEY, "") or "") if p is not None else ""
    except Exception:  # noqa: BLE001
        return ""


def in_use(force: bool = False) -> SS.Standard:
    """The table the gear window offers: the chosen one, else Company → Department → Mine, else EN 1492."""
    return SS.choose(tables(force), chosen())


def from_words(std: SS.Standard) -> str:
    """'From: Example Lifting Ltd slings v3' / 'EN 1492 colour code (built-in)'."""
    return f"From: {SS.BUILTIN_NAME}" if std.builtin else f"From: {std.name} v{std.version}"


# ---------------------------------------------------------------------------------------------------------------------
# a node's size and length

def colour_words(colour) -> str:
    """'blue' for an EN name, the plain name of a "#RRGGBB" ('dark green'), '' for anything else."""
    if not SS.is_colour(colour):
        return ""
    c = str(colour).strip()
    if not c.startswith("#"):
        return c.lower()
    from ..core import colour_words as CW
    try:
        return CW.plain(SS.screen_hex(c)).lower() or c.upper()
    except Exception:  # noqa: BLE001
        return c.upper()


def size_words(kind: str, node: dict, std: SS.Standard | None = None) -> str:
    """The Size row's text of a node: '3.2 t · blue · 62 mm'."""
    lk = SS.look(kind, node, std)
    try:
        w = float((node or {}).get("wll", 2.0))
    except (TypeError, ValueError):
        w = 2.0
    return f"{w:g} t · {colour_words(lk['colour']) or 'grey'} · {float(lk['width']):g} mm"


def length_of(node: dict) -> float:
    try:
        return float((node or {}).get("length", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def length_listed(kind: str, node: dict, std: SS.Standard) -> bool:
    """True when the node's length is one of the table's lengths (or the table keeps no list)."""
    ls = std.lengths.get(kind) or []
    return not ls or any(abs(x - length_of(node)) < 1e-6 for x in ls)


def from_line(kind: str, node: dict, std: SS.Standard) -> str:
    """The grey line under the Size row: where the sling's look comes from, and a length off the list."""
    n = node or {}
    s = n.get("std")
    if isinstance(s, dict) and s.get("name"):
        words = f"From: {s['name']} v{int(s.get('version', 1) or 1)}"
    elif std.builtin or SS.is_colour(n.get("colour")):
        words = f"From: {SS.BUILTIN_NAME}"
    else:
        words = f"EN 1492 colour code – pick a size from {std.name}"
    if not length_listed(kind, n, std):
        words += f" · {length_of(n):g} m is {NOT_LISTED}"
    return words


def stamped(node: dict, kind: str, wll=None, length=None, std: SS.Standard | None = None) -> dict:
    """The node with the table's row of ``wll`` (default: its own WLL) and ``length`` (default: its own) – a new dict.
    Raises ``sling_standard.StandardError`` in words (no such WLL in the table, a length out of 0.2 – 100 m)."""
    std = std if std is not None else in_use()
    n = dict(node or {})
    w = float(n.get("wll", SS.DEFAULT_WLL) if wll is None else wll)
    ln = length_of(n) if length is None else float(length)
    if not (0.2 <= ln <= 100.0):
        raise SS.StandardError(f"A sling's length is 0.2 – 100 m, not {ln:g} m.")
    return SS.stamp(n, kind, w, std, length=ln)


def stamp_node(ld, nid: str, wll=None, length=None) -> str:
    """Give the sling node ``nid`` of the load's set the table row of ``wll`` and / or the length (the window's Size and
    Length rows). Returns the words for the window ('' when nothing changed). Raises ValueError in words. The undo
    step is the caller's (the operator's own)."""
    from . import gear_nodes as GN
    g = GN.graph(ld)
    n = g.node(nid)
    if n is None or n.get("kind") not in TEXTILE:
        raise ValueError("Select a round sling or a web sling on the canvas first.")
    kind = n["kind"]
    std = in_use()
    try:
        new = stamped(n, kind, wll, length, std)
    except SS.StandardError as exc:
        raise ValueError(str(exc)) from None
    if new == n:
        return ""
    n.clear()
    n.update(new)
    g.touch()
    GN.set_graph(ld, g, "sling")
    words = f"{SS.TITLES[kind]}: {size_words(kind, new, std)} · {length_of(new):g} m"
    if not length_listed(kind, new, std):
        words += f" ({NOT_LISTED})"
    return words


# ---------------------------------------------------------------------------------------------------------------------
# new slings: the strip and the cards

def _new_stamp(kind: str, numbers: dict | None, std: SS.Standard, keep_wll: bool) -> dict | None:
    if kind not in TEXTILE or std.builtin:
        return numbers
    base = copy.deepcopy(numbers) if numbers is not None else _defaults(kind)
    if base.get("ref") or SS.is_colour(base.get("colour")):
        return numbers                       # a sling from the library, or one already stamped: as it is
    row = std.row(kind, float(base.get("wll", SS.DEFAULT_WLL))) if keep_wll else None
    if row is None and keep_wll and std.rows.get(kind):
        w = float(base.get("wll", SS.DEFAULT_WLL))
        row = min(std.rows[kind], key=lambda r: (abs(r.wll - w), r.wll))
    row = row or std.default_row(kind)
    if row is None:
        return numbers
    return SS.stamp(base, kind, row.wll, std, length=length_of(base) or None)


def _defaults(kind: str) -> dict:
    from ..core import gear_layout as GL
    return copy.deepcopy(GL.DEFAULTS.get(kind, {}))


def new_numbers(kind: str, numbers: dict | None = None) -> dict | None:
    """A new piece's numbers from the strip: a round or web sling gets the company table's Default row (owner's Q4: the
    row it marks, else 2 t or the nearest); anything else, a sling from the library and the built-in table: as given."""
    try:
        return _new_stamp(kind, numbers, in_use(), keep_wll=False)
    except Exception as exc:  # noqa: BLE001 – a table never stops a drop
        print("Fresing Render: a sling table could not stamp a new sling:", exc)
        return numbers


def stamp_new(g) -> int:
    """A card's slings stamped from the company table in use: each keeps its WLL when the table has it, else takes the
    table's nearest row. Returns how many were stamped (the built-in table stamps none)."""
    try:
        std = in_use()
    except Exception:  # noqa: BLE001
        return 0
    if std.builtin:
        return 0
    k = 0
    for n in g.nodes:
        kind = n.get("kind")
        if kind not in TEXTILE:
            continue
        new = _new_stamp(kind, {x: v for x, v in n.items() if x not in ("id", "kind")}, std, keep_wll=True)
        if new is not None and SS.is_colour(new.get("colour")) and not SS.is_colour(n.get("colour")):
            n.update(new)
            k += 1
    return k


# ---------------------------------------------------------------------------------------------------------------------
# a newer table

def newer_line(ld, nid: str) -> tuple[str, str]:
    """('Example Lifting Ltd slings v4 is newer – 2 t is now dark green', table id) when the sling ``nid`` was stamped
    from a table the library now holds in a newer version with another row for it – else ('', ''). Nothing changes
    until Use the new one is clicked."""
    from . import gear_nodes as GN
    n = GN.graph(ld).node(nid) if nid else None
    if n is None or n.get("kind") not in TEXTILE:
        return "", ""
    best = SS.newer(n, tables())
    if best is None:
        return "", ""
    w = float(n.get("wll", 0) or 0)
    row = best.row(n["kind"], w)
    if row is None:
        return f"{best.name} v{best.version} is newer – it has no {w:g} t any more", SS.key_of(best, tables())
    parts = [colour_words(row.colour) or row.colour]
    old = SS.look(n["kind"], n)
    if abs(float(old.get("width", 0)) - row.width) > 1e-6:
        parts.append(f"{row.width:g} mm")
    return f"{best.name} v{best.version} is newer – {w:g} t is now {', '.join(parts)}", SS.key_of(best, tables())


def use_newer(ld, sid: str) -> str:
    """Every sling of the load's set stamped from the table ``sid`` takes its newest version's row (its WLL and length
    kept). Returns the words; raises ValueError in words. The undo step is the caller's."""
    from . import gear_nodes as GN
    std = SS.find(tables(), sid)
    if std is None:
        raise ValueError("That sling table is not in your library any more.")
    g = GN.graph(ld)
    done, left = 0, 0
    for n in g.nodes:
        s = n.get("std")
        if n.get("kind") not in TEXTILE or not isinstance(s, dict) \
                or not SS.same_table(std, s.get("id"), s.get("name") or ""):
            continue
        if std.row(n["kind"], float(n.get("wll", 0) or 0)) is None:
            left += 1
            continue
        new = SS.stamp(n, n["kind"], float(n["wll"]), std, length=length_of(n) or None)
        if new != n:
            n.clear()
            n.update(new)
            done += 1
    if not done and not left:
        return ""
    if done:
        g.touch()
        GN.set_graph(ld, g, "sling")
    words = f"{std.name} v{std.version}: {done} sling{'s' if done != 1 else ''} updated"
    if left:
        words += f"; {left} kept as {'they were' if left != 1 else 'it was'} (the table has no such WLL any more)"
    return words
