"""The asset picker's items, no Blender (task 0508; study 0286 layout 1 + 3, owner's picks 4 Dec 2026).

One window (the Materials window of task 0273, grown) shows five kinds as tabs – Materials, Environments, 360° photos,
Props, Parts (task 0859b: Fresing's parts library only) – from every source: Fresing (the built-in looks and the Fresing assets pack, always first), the online sources
once their task is in (0509 Poly Haven, 0510 ambientCG, 0511 Blendkit), each library by address (0506), Company,
each Department and Mine (0507's folders). Each source hands the window ``Item`` s (``blender/libraries.py``'s source
hook); everything here is plain Python and tested in ``tests/test_asset_picker.py``.

* **Keys** are stable across starts (the panels' strips keep the last used per user): ``fresing:<kind>:<id>``,
  ``address:<library address>#<asset name>``, ``<level>:<file path>`` (company / department / mine), and the online
  sources' own (``polyhaven:<id>`` …).
* **Searching** happens on this PC (``filter_items``): no search word ever leaves it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import libraries as LB

KINDS = ("material", "environment", "hdri", "prop", "part", "vehicle")
TABS = (("MATERIALS", "material", "Materials", "MATERIAL"),
        ("ENVIRONMENTS", "environment", "Environments", "WORLD"),
        ("PHOTOS", "hdri", "360° photos", "IMAGE_BACKGROUND"),
        ("PROPS", "prop", "Props", "COMMUNITY"),
        ("PARTS", "part", "Parts", "TOOL_SETTINGS"),      # task 0859b: the parts library; not in the Client view
        ("VEHICLES", "vehicle", "Vehicles", "AUTO"))      # task 0883m: the user's own vehicles and ready ones; not in the Client view
TAB_OF = {t[1]: t[0] for t in TABS}
KIND_OF_TAB = {t[0]: t[1] for t in TABS}
TITLE = "Assets"                       # the window's title and its name in the menus (task 0508)
KIND_WORDS = {"material": "material", "environment": "environment", "hdri": "360° photo", "prop": "prop", "part": "part", "vehicle": "vehicle"}
LEVEL_SOURCES = ("company", "department", "mine")
ALL = "ALL"


@dataclass
class Item:
    key: str                           # stable: see the module's docstring
    kind: str                          # material / environment / hdri / prop / part
    name: str
    source: str                        # a key of ``libraries.SOURCES`` ("pack" = Fresing: the built-in looks + the pack)
    source_label: str                  # what the badge says: "Fresing", the library's own name, "Mine", a department
    licence: str = LB.UNKNOWN
    may_travel: str = "ask"            # yes / no / ask
    on_pc: bool = True                 # False = "⤓": it is downloaded first
    size_bytes: int = 0                # the file's size (0 = unknown)
    size_m: tuple | None = None        # its real size in metres (x, y, z), when known
    tags: tuple = ()
    description: str = ""
    author: str = ""
    picture: str = ""                  # a picture file, "" = none (the window draws ``icon``)
    icon: str = "QUESTION"             # a Blender icon name when there is no picture
    file: str = ""                     # the local file Use reads (a .blend, an .exr / .hdr), "" for a built-in
    url: str = ""                      # where a "⤓" item is downloaded from
    sha256: str = ""
    library: str = ""                  # a library by address: its name in the list
    sidecar: dict = field(default_factory=dict)    # what ``fr_lib`` gets (``libraries.stamp``)
    code: str = ""                     # a built-in: its id ("FACTORY", "PALLET", "fresing:test_hall" …)
    note: str = ""                     # one plain line under the details ("newer version online – Update" …)

    @property
    def badge(self) -> str:
        return LB.licence_badge(self.licence)

    @property
    def builtin(self) -> bool:
        return self.source == "pack"


def source_value(item: Item) -> str:
    """The Source filter's value an item belongs to: its source, a library by its name, a department by its badge."""
    if item.source == "address":
        return "address:" + (item.library or item.source_label)
    if item.source == "department":
        return "department:" + item.source_label
    return item.source


def source_rows(items, shown_sources, libraries=(), departments=()) -> list:
    """The Source list on the window's left: ``[(value, label, count)]`` – All, then Fresing, the online sources that
    are shown, each library by address, Company, each Department, Mine. A row with nothing yet still shows (count 0)
    once its source is there, so the list stays still while folders are read."""
    count: dict = {}
    for it in items:
        v = source_value(it)
        count[v] = count.get(v, 0) + 1
    rows = [(ALL, "All", len(items))]
    for key, label in shown_sources:
        if key == "address":
            for name in libraries:
                rows.append(("address:" + name, name, count.get("address:" + name, 0)))
        elif key == "department":
            for name in departments:
                rows.append(("department:" + name, name, count.get("department:" + name, 0)))
        else:
            rows.append((key, label, count.get(key, 0)))
    return rows


def _haystack(it: Item) -> str:
    return " ".join([it.name, it.description, it.source_label, it.author, " ".join(it.tags)]).casefold()


def matches(it: Item, text: str = "", source: str = ALL, on_pc_only: bool = False) -> bool:
    if on_pc_only and not it.on_pc:
        return False
    if source and source != ALL and source_value(it) != source:
        return False
    hay = _haystack(it)
    return all(w in hay for w in (text or "").casefold().split())


def filter_items(items, text: str = "", source: str = ALL, on_pc_only: bool = False) -> list:
    """The items the window shows: every search word found (name, description, tags, source, author), the source
    picked on the left, and with Show "On this PC" only what is downloaded. Searched here – nothing is sent anywhere."""
    return [it for it in items if matches(it, text, source, on_pc_only)]


def size_text(size_m) -> str:
    """"1.20 × 0.80 × 0.14 m" (width × depth × height), "" when unknown."""
    if not size_m:
        return ""
    try:
        return " × ".join(f"{float(x):.2f}" for x in size_m) + " m"
    except (TypeError, ValueError):
        return ""


def bytes_text(n: int) -> str:
    if not n:
        return ""
    for unit, div in (("GB", 1 << 30), ("MB", 1 << 20), ("kB", 1 << 10)):
        if n >= div:
            return f"{n / div:.1f} {unit}"
    return f"{n} bytes"


def on_pc_text(it: Item) -> str:
    size = bytes_text(it.size_bytes)
    if it.builtin:
        return "yes (built in)"
    if it.on_pc:
        return "yes" + (f" ({size})" if size else "")
    return "no – downloads on Use" + (f" ({size})" if size else "")


def strip(builtins: list, used_keys: list, items_by_key: dict, n: int = 5, n_builtin: int = 3) -> list:
    """The panels' picture strip (layout 3): ``n_builtin`` built-ins first, then the last used that are not among
    them (only items still there), then more built-ins while room is left. Returns items."""
    out = list(builtins[:n_builtin])
    keys = {it.key for it in out}
    for k in used_keys:
        it = items_by_key.get(k)
        if it is not None and it.key not in keys and len(out) < n:
            out.append(it)
            keys.add(it.key)
    for it in builtins[n_builtin:]:
        if len(out) >= n:
            break
        if it.key not in keys:
            out.append(it)
            keys.add(it.key)
    return out[:n]


# the panels' strips: a cell is narrow, so a built-in has a short name there (the tooltip has the whole one)
SHORT = {"SEA": "Sea", "DECK": "Deck", "QUAY": "Quay", "FACTORY": "Factory", "CNC": "CNC hall",
         "ASSEMBLY": "Assembly", "WAREHOUSE": "Warehouse", "WORKSHOP_CRANE": "Crane hall", "SHOWROOM": "Stand",
         "PERSON": "Person", "CONTAINER": "Container",
         "PALLET": "Pallet", "BARRIER": "Barrier", "IBC": "IBC tank", "GAS_RACK": "Gas rack",
         "TOOL_TROLLEY": "Trolley", "SPEED_BUMP": "Speed bump", "KERB": "Kerb", "LAMP_MAST": "Light mast"}


def strip_label(item: Item, n: int) -> tuple:
    """The name under a strip's picture as two lines of at most ``n`` characters each, so Blender never cuts it: a
    built-in's short name (``SHORT``), else the name broken at spaces; what still does not fit ends in "…" (the
    button's tooltip names the whole item)."""
    n = max(3, int(n))
    name = SHORT.get(item.code, item.name) if item.builtin else item.name
    words = name.split()
    first = ""
    while words and len((first + " " + words[0]).strip()) <= n:
        first = (first + " " + words.pop(0)).strip()
    if not first:                                    # one word longer than a line
        first = words.pop(0)[:n - 1] + "…"
    rest = " ".join(words)
    if len(rest) > n:
        rest = rest[:n - 1].rstrip() + "…"
    return first, rest


def from_sidecar(path: str, kind: str, level: str, badge: str, side: dict | None, name: str, size: int = 0,
                 picture: str = "") -> Item:
    """An item of a Company / Department / Mine folder: its ``asset.json`` when there is one, else a plain file of
    the user's ("?" licence, travel "ask")."""
    side = side or {}
    return Item(key=f"{level}:{path}", kind=kind, name=side.get("name") or name, source=level,
                source_label=badge, licence=side.get("licence") or LB.UNKNOWN,
                may_travel=LB.travel_text(side.get("pass_on")), on_pc=True, size_bytes=size,
                size_m=tuple(side["size_m"]) if side.get("size_m") else None, author=side.get("author", ""),
                picture=picture, icon={"hdri": "IMAGE_BACKGROUND", "environment": "WORLD",
                                       "prop": "MESH_CUBE", "material": "MATERIAL"}.get(kind, "FILE"),
                file=path, sha256=side.get("sha256", ""), sidecar=side)


def from_asset(a, lib: dict, folder: str, have: set, kind: str) -> Item:
    """An item of a library by address (0506's listing in Blender's cache): ``have`` = its files on this PC."""
    import os
    thumb = os.path.join(folder, *a.thumbnail.split("/")) if a.thumbnail else ""
    url = lib["url"].rstrip("/") + "/" + a.file if a.file else ""
    return Item(key=f"address:{lib['url']}#{a.name}", kind=kind, name=a.name, source="address",
                source_label=lib["name"], licence=a.licence, may_travel=LB.travel_text(a.pass_on),
                on_pc=bool(a.file) and a.file in have, size_bytes=a.file_size, size_m=a.size_m,
                tags=tuple(a.tags), description=a.description, author="" if a.author == LB.UNKNOWN else a.author,
                picture=thumb if thumb and os.path.isfile(thumb) else "",
                icon={"hdri": "IMAGE_BACKGROUND", "environment": "WORLD", "prop": "MESH_CUBE",
                      "material": "MATERIAL"}.get(kind, "FILE"),
                file=os.path.join(folder, *a.file.split("/")) if a.file else "", url=url, sha256=a.file_hash,
                library=lib["name"], sidecar=LB.sidecar_of_asset(a, lib))
