"""The travel check (task 0512, study 0286 pick travel-check) – no Blender.

Before a project, a 3D page or a Viewer file leaves the PC, the app lists what may not be passed on: an asset whose
licence says no, an asset whose licence nobody knows (a page or a Viewer file only), a Blendkit model under its
Royalty Free licence in a public page. It reads only what the asset libraries wrote down (0507's stamp ``fr_lib`` on a
datablock, the ``asset.json`` beside a kept item, a library's own listing) – it never uploads, reports or asks anything
on the network.

``check(items, target)`` -> ``Result``: the rows that are listed (the window shows them), and info lines that need no
answer (a Blendkit Royalty Free model in a project sent to a client). ``question(result, target)`` is the window's
first line. ``item_of_stamp`` / ``item_of_sidecar`` / ``item_of_listing`` make an ``Item`` from what 0507 / 0506 wrote.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from . import libraries as lib
from .words import plural

TARGETS = ("project", "page", "viewer")
TARGET_WORDS = {"project": "a project copy you send", "page": "a public web 3D page", "viewer": "a Viewer file"}
CHOICES = ("leave", "grey", "anyway")
CHOICE_WORDS = {"leave": "Leave them out", "grey": "Replace by a grey box", "anyway": "Export anyway (your responsibility)"}

# what kind of thing a datablock is, in words (one / many)
KIND_WORDS = {
    "object": ("model", "models"), "collection": ("environment", "environments"), "material": ("material", "materials"),
    "image": ("picture", "pictures"), "world": ("sky", "skies"), "node_group": ("node group", "node groups"),
    "library": ("linked file", "linked files"),
    "floor_plan": ("floor plan", "floor plans"),          # task 0619: your own drawing under the floor
    "workshop": ("workshop", "workshops"),                # task 0620e: the building of the Surroundings maker
    "video": ("video", "videos"),                         # task 0579b3: a screen's video kept beside the project
    "review": ("review folder", "review folders"),        # task 0776: the review folder beside the project
    "place": ("place folder", "place folders"),           # task 0863b: the fetched map and heights beside the project
}
PLAN_WHY = "your company's own drawing – leave it out unless the receiver may see your floor plan"
WORKSHOP_WHY = ("the building you made in the Surroundings maker goes along (it is a building, not your drawing) – "
                "remove the workshop first if the receiver may not see it")
FINE_SOURCES = ("pack", "own", "company")          # Fresing's own, the user's own, the organisation's
CC0 = ("cc0", "cc0-1.0", "cc0_1.0", "cc_zero", "cc-zero", "cc0 1.0", "cc0 1.0 universal", "public domain")
ROYALTY_FREE = ("royalty_free", "royalty free", "royalty-free", "rf")
UNKNOWN = lib.UNKNOWN


@dataclass
class Item:
    name: str
    kind: str                 # a key of KIND_WORDS
    source: str               # a key of core/libraries.SOURCES, or "unknown"
    licence: str = UNKNOWN
    pass_on: str = UNKNOWN    # "yes" / "no" / "unknown" (the stamp's words)
    author: str = UNKNOWN
    ref: tuple = ()           # for the Blender side: where the datablock is (never read here)
    note: str = ""            # task 0579b3: a video's own words (what to do)


@dataclass
class Row:
    item: Item
    why: str                  # plain words: why it is listed, or the info line


@dataclass
class Result:
    target: str
    listed: list = field(default_factory=list)      # rows the user answers for (Leave out / Grey box / anyway)
    info: list = field(default_factory=list)        # rows that need no answer

    @property
    def asks(self) -> bool:
        return bool(self.listed)


def _norm(text) -> str:
    return " ".join(str(text or "").strip().lower().split())


def is_cc0(licence) -> bool:
    return _norm(licence) in CC0


def is_royalty_free(licence) -> bool:
    return _norm(licence) in ROYALTY_FREE


def source_label(item: Item) -> str:
    src = lib.BY_KEY.get(item.source)
    return src.label if src is not None and src.label else "an outside library" if item.source == "address" else ""


def verdict(item: Item, target: str) -> tuple[str, str]:
    """("listed" | "info" | "fine", plain words) for one item. The rules (owner's pick 4 Dec 2026 + study 0286):
    the licence says no → listed everywhere; Fresing's own, the user's own, the organisation's, CC0 or "may be passed
    on" → fine; Blendkit Royalty Free → an info line in a project sent to a client (Blendkit's terms allow it as part
    of the project), listed for a page or a Viewer file until Blendkit answers; nothing known → listed for a page or a
    Viewer file as "unknown – check its licence", fine in a project."""
    if target not in TARGETS:
        raise ValueError(f"no target {target!r}")
    lic = item.licence if item.licence and item.licence != UNKNOWN else ""
    if item.kind == "floor_plan":                        # task 0619: listed every time (default: Leave them out)
        return "listed", PLAN_WHY
    if item.kind == "workshop":                          # task 0620e (owner's Q1): listed, kept – an info line
        return "info", WORKSHOP_WHY
    if item.kind == "video":                             # task 0579b3: never a licence question – what to do
        return "info", item.note
    if item.kind == "review":                            # task 0776: never in a copy or a page – said for a copy
        return ("info", item.note) if target == "project" else ("fine", "")
    if item.kind == "place":                             # task 0863b: the folder stays here, its credit goes everywhere
        return "info", item.note if target == "project" else f"name the source where it is seen: {item.author}"
    if item.kind == "library" and target == "project":
        return "info", "a linked file: it is not inside the copy – send it along only if its licence allows"
    if item.pass_on == "no":
        return "listed", f"its licence ({lic or 'see the library'}) does not allow passing it on"
    if item.source in FINE_SOURCES or is_cc0(lic) or item.pass_on == "yes":
        return "fine", ""
    if item.source == "blendkit" and is_royalty_free(lic):
        if target == "project":
            return "info", ("Blendkit Royalty Free: may go to a client as part of the project (Blendkit's terms); "
                            "your client may not use it on its own")
        return "listed", "Blendkit Royalty Free: not in a public page or Viewer file until Blendkit agrees"
    if target == "project":
        return "fine", ""
    return "listed", "unknown – check its licence"


def check(items, target: str) -> Result:
    """The rows the window lists and the info lines, each item once (by its kind and name), in the items' order."""
    if target not in TARGETS:
        raise ValueError(f"no target {target!r}")
    res = Result(target)
    seen = set()
    for it in items:
        key = (it.kind, it.name, it.ref)
        if key in seen:
            continue
        seen.add(key)
        state, why = verdict(it, target)
        if state == "listed":
            res.listed.append(Row(it, why))
        elif state == "info":
            res.info.append(Row(it, why))
    return res


def question(result: Result) -> str:
    """The window's first line: "These 2 Blendkit models may not be put in a web 3D page"."""
    rows = result.listed
    n = len(rows)
    if not n:
        return ""
    kinds = {r.item.kind for r in rows}
    sources = {source_label(r.item) for r in rows}
    if len(kinds) == 1:
        one, many = KIND_WORDS.get(next(iter(kinds)), ("item", "items"))
    else:
        one, many = "item", "items"
    src = next(iter(sources)) if len(sources) == 1 else ""
    words = plural(n, one, many).split(" ", 1)[1]
    head = ("This" if n == 1 else f"These {n}") + (f" {src}" if src and src != "an outside library" else "")
    return f"{head} {words} may not be put in {TARGET_WORDS[result.target]}"


def row_text(row: Row) -> str:
    """One row of the window: "Sample pallet (model, Blendkit) – Blendkit Royalty Free: …"."""
    it = row.item
    one = KIND_WORDS.get(it.kind, ("item", "items"))[0]
    src = source_label(it)
    return f"{it.name} ({one}{', ' + src if src else ''}) – {row.why}"


# ------------------------------------------------------------------------------------------------ making items


def item_of_stamp(name: str, kind: str, stamp: dict, ref: tuple = ()) -> Item:
    """An item from 0507's ``fr_lib`` stamp (``core/libraries.read_stamp``)."""
    return Item(name=name, kind=kind, source=stamp.get("source") or UNKNOWN,
                licence=stamp.get("licence") or UNKNOWN, pass_on=stamp.get("pass_on") or UNKNOWN,
                author=stamp.get("author") or UNKNOWN, ref=ref)


def item_of_video(screen: str, name: str, folder: str, missing: bool) -> Item:
    """Task 0579b3: a screen's video kept beside the project (above 100 MB) – missing (what to do), or, for a project
    copy, the folder that goes along with it."""
    if missing:
        note = (f"its video {name} is kept beside the project and is missing – put it back in the folder "
                f"\"{folder}\" next to the project, or pick it again (Add video…)")
    else:
        note = f"its video {name} is kept beside the project – send the folder \"{folder}\" along with the copy"
    return Item(name=screen, kind="video", source=UNKNOWN, note=note)


def review_note(folder: str, lines: int, writers: int) -> str:
    """Task 0776 (DESIGN 0749 §8): what a project copy never takes along – the review folder beside the project."""
    held = f" ({plural(lines, 'line')} from {plural(writers, 'writer')})" if lines else ""
    return (f"the review notes stay here: the folder \"{folder}\"{held} is not in the copy – if you send the whole "
            "folder, leave it out (it holds the changes, checks and your colleagues' notes)")


def place_note(folder: str, there: bool) -> str:
    """Task 0863b: what a project copy does not take along of a real place, and what must go with it."""
    return ((f"the folder \"{folder}\" is not in the copy: send it along when the place must be made again there; "
             if there else "") + "the ground, streets and buildings made from the map go along under OpenStreetMap's licence "
            "(ODbL) – leave its credit with them")


def item_of_sidecar(name: str, kind: str, side: dict, ref: tuple = ()) -> Item:
    """An item from an ``asset.json`` (``core/libraries.read_sidecar``): the same facts as the stamp."""
    return item_of_stamp(name, kind, lib.stamp_value(side), ref)


def cache_folder_of(path: str, cachedir: str) -> str:
    """The library cache folder (``<cachedir>/remote-assets/<16 hex>``) a file lies in, or "" when it lies in none."""
    if not path or not cachedir:
        return ""
    root = os.path.normcase(os.path.abspath(os.path.join(cachedir, lib.CACHE_FOLDER)))
    p = os.path.normcase(os.path.abspath(path))
    if not p.startswith(root + os.sep):
        return ""
    first = p[len(root) + 1:].split(os.sep, 1)[0]
    return os.path.join(os.path.abspath(os.path.join(cachedir, lib.CACHE_FOLDER)), first) if first else ""


def item_of_listing(name: str, path: str, folder: str, ref: tuple = ()) -> Item:
    """A linked file inside a library's cache: what the library's own listing says about the file (licence, may it
    travel); a file the listing does not name is "unknown"."""
    lst = lib.listing(folder)
    rel = os.path.relpath(os.path.abspath(path), folder).replace(os.sep, "/")
    for a in (lst.assets if lst is not None else []):
        if a.file and a.file.replace("\\", "/") == rel:
            return Item(name=name, kind="library", source="address", licence=a.licence, pass_on=a.pass_on,
                        author=a.author, ref=ref)
    return Item(name=name, kind="library", source="address", ref=ref)


def is_blendkit_path(path: str) -> bool:
    """A file Blendkit's add-on downloaded: it keeps them in a folder named "blendkit" (its global folder, or the
    project's own sub-folder)."""
    parts = os.path.normcase(os.path.abspath(path or "")).replace("\\", "/").split("/")
    return any(p.strip("_.") == "blendkit" for p in parts[:-1])


def item_of_linked_file(name: str, path: str, cachedir: str, ref: tuple = ()) -> Item | None:
    """A project's linked library file as an item, or None when it is the user's own file (no record of a library):
    its ``asset.json`` first (a kept item), then a library cache's listing, then a Blendkit download folder."""
    side = lib.sidecar_beside(path) if path else None
    if side is not None:
        return item_of_sidecar(name, "library", side, ref)
    folder = cache_folder_of(path, cachedir)
    if folder:
        return item_of_listing(name, path, folder, ref)
    if is_blendkit_path(path):
        return Item(name=name, kind="library", source="blendkit", ref=ref)
    return None
