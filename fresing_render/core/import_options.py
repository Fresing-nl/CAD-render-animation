"""Import settings of a STEP file (task 0340): **Paint** or **Material** for every colour of the file. Pure Python.

Words used here
---------------
* **Paint** – the part (or face) shows its CAD colour on a paint look ("Paint, satin" unless another is chosen).
* **Material** – the part shows the look of its CAD material (steel, stainless, aluminium …); the CAD colour is not
  used. A part without a material name then has only its name to go by (fasteners, part types, else Unsorted).
* A **row** is one colour of the file ("#RRGGBB"). The parts that carry it and the faces painted in it are its *uses*.
* A material's **own colour** is the colour a CAD program writes on a bare part of that material – the colour of its
  appearance (``OWN_COLOURS``).

The rule (owner's OK 30 Nov 2026, task 0340 report section 4)
------------------------------------------------------------
``part_default`` – a part's colour:

* a named appearance (Fusion writes them): a paint / enamel / powder coat / RAL name → Paint; a metal, plastic,
  rubber or glass name → Material (the name wins over the colour); an unknown name ("Orange") → Paint;
* no appearance name (Inventor writes none): the material decides – a paint material → Paint; plastics, rubber, glass,
  wood → Material (their own look; dyed plastics in their CAD colour, as before); a metal whose colour is a material's
  own colour → Material, any other colour → Paint (painted as a whole part, or in the assembly);
* no material name (colour only: AP203, supplier files, "Generic") → Paint – the sorting gives the part's name the
  first say, as before (a cylinder's rod stays chrome).

``face_default`` – a face with a colour of its own: the same colour as its part → no use (it looks like the part); a
material's own colour or a metal / plastic name → Material (a bare machined face on a painted part); else Paint.

A row's default is what most of its uses say (a part counts once per placed copy, a painted face set once per copy).
The user's choice per row (the import popup) is stored with the model; "CAD material only" makes every row Material.

The sorting (``blender/logic.py``) puts a part whose row says Paint in the colour's group, "Colour #RRGGBB" – the
group the default rules already give a coloured part, so a colour has ONE group however its parts got it (task 0287
names those groups in words). The order agreed with the owner: fasteners and the user's own rules first, then the
CAD paint (for a part with a material also before the part types: a painted tube of a weldment is paint), then part
types, the CAD material, the colour. A bare part (Material) in a part type that paints the CAD colour is sorted by its
CAD material instead; a part without a material is sorted as before.

    >>> part_default("S355J2", colour="#DFE0DB")
    'MATERIAL'
    >>> part_default("S355J2", colour="#DD7100")
    'PAINT'
    >>> part_default("Steel - Satin", appearance="Steel - Satin", material="Steel", colour="#A0A0A0")
    'MATERIAL'
    >>> face_default("#DD7100", "#DFE0DB")
    'PAINT'
    >>> face_default("#DFE0DB", "#DD7100")
    'MATERIAL'
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache

from . import cad_materials, colour_words, units

PAINT = "PAINT"
MATERIAL = "MATERIAL"
CHOICES = (PAINT, MATERIAL)

FINISH_PAINT = "PAINT"          # Keep CAD paint (default)
FINISH_MATERIAL = "MATERIAL"    # CAD material only

# Two colours are the same within this many 8-bit levels per channel. Inventor and Fusion write exact n/255 values and
# OpenCascade reads them to 4 decimals; other writers' rounding stays within one level. A light-grey paint (RAL 7035)
# and a metal's own colour differ by 5 levels or more in at least one channel.
TOLERANCE = 2
FACE_TOLERANCE = 1.5            # as ``blender/faces.COLOUR_TOLERANCE`` (×255): a face in its part's colour

# The colour a CAD program writes on a bare part (its material's appearance), exact 8-bit values, and where each value
# comes from. Any of them on a metal part means Material: nobody paints a part exactly in a metal's measured colour.
# For files WITHOUT appearance names (Inventor); Fusion names its appearances, and the name decides there – so Fusion's
# "Steel - Satin" #A0A0A0 is not listed: it is RAL 7004 Signal grey within 2 levels (a grey paint must stay Paint).
OWN_COLOURS: tuple[tuple[str, str, str], ...] = (
    ("#DFE0DB", "steel", "Inventor 2027, the owner's S355J2 (his test file, 30 Nov 2026)"),
    ("#F5F5F6", "aluminium", "Autodesk metal 'Aluminum' = Fusion 'Aluminum - Satin' (public Fusion files)"),
    ("#CBCBCB", "stainless", "Autodesk metal 'Stainless' (Autodesk Rendering help, About Metal Material)"),
    ("#BFBDBB", "iron", "Autodesk metal 'Iron' (Autodesk Rendering help, About Metal Material)"),
    ("#F3CB7C", "brass", "Autodesk metal 'Brass' (Autodesk Rendering help, About Metal Material)"),
    ("#EDCEC3", "copper", "Autodesk metal 'Copper' (Autodesk Rendering help, About Metal Material)"),
    ("#BFBAB3", "titanium", "Autodesk metal 'Titanium' (Autodesk Rendering help, About Metal Material)"),
)

# The paint looks the import popup offers (library ids of ``materials_lib``; each keeps the CAD colour)
PAINT_LOOKS = ("paint_satin", "paint_gloss", "paint_matte", "powder_coat", "cast_iron_painted")
DEFAULT_PAINT_LOOK = "paint_satin"
_PAINT_IDS = {"paint_gloss", "paint_satin", "paint_matte", "powder_coat", "cast_iron_painted", "paint_marine",
              "paint_marine_growth", "paint_marine_streaks"}
# own look whatever the CAD colour says (not painted in practice)
_FIXED_IDS = {"rubber_black", "foam", "felt", "wood", "glass_clear", "polycarbonate_clear", "acrylic_frosted"}

_HEX = re.compile(r"#[0-9A-Fa-f]{6}")


def norm_hex(colour) -> str:
    """'#RRGGBB' upper case from a hex string or an sRGB triple (0–1); '' for nothing."""
    if not colour:
        return ""
    if isinstance(colour, str):
        return colour.upper() if _HEX.fullmatch(colour) else ""
    r, g, b = (max(0, min(255, round(float(c) * 255))) for c in colour[:3])
    return f"#{r:02X}{g:02X}{b:02X}"


def _rgb255(hexv: str) -> tuple[int, int, int]:
    return int(hexv[1:3], 16), int(hexv[3:5], 16), int(hexv[5:7], 16)


def same(a: str, b: str, tol: float = TOLERANCE) -> bool:
    """Two hex colours within ``tol`` 8-bit levels on every channel."""
    if not a or not b or not _HEX.fullmatch(a) or not _HEX.fullmatch(b):
        return False
    return all(abs(p - q) <= tol for p, q in zip(_rgb255(a), _rgb255(b)))


def own_colour(colour: str, material: str = ""):
    """(metal, where the value comes from) when ``colour`` is a material's own colour, else None. With ``material``
    (a CAD material name) only that material's own colour counts: a steel part painted white is paint, even though
    aluminium's own colour is a white (review of task 0340); a name the library does not place in a family takes any."""
    colour = norm_hex(colour)
    family = metal_family(material) if material else ""
    for hexv, metal, source in OWN_COLOURS:
        if same(colour, hexv) and (not family or family == metal):
            return metal, source
    return None


_FAMILY = (("stainless", "stainless"), ("aluminium", "aluminium"), ("cast_iron", "iron"), ("brass", "brass"),
           ("bronze", "copper"), ("copper", "copper"), ("steel", "steel"), ("black_oxide", "steel"))


@lru_cache(maxsize=4096)
def metal_family(material: str) -> str:
    """The metal of ``OWN_COLOURS`` a CAD material name belongs to ("steel" for S355J2, "aluminium" for 6061 …), ''
    when the library does not know it or it is no such metal (zinc, chrome, galvanized …)."""
    if re.search(r"\bTITAN", material.upper()):
        return "titanium"
    hit = cad_materials.lookup(material) if material else None
    if hit is None:
        return ""
    for start, metal in _FAMILY:
        if hit[0].startswith(start):
            return metal
    return ""


@lru_cache(maxsize=4096)
def kind_of(name: str) -> str:
    """What a CAD material or appearance name says about the look: "paint", "coloured" (takes the CAD colour: plastics,
    tinted glass, coloured anodizing), "fixed" (rubber, foam, wood, clear glass – its own look), "metal", or "" (no
    name, or a name the library does not know)."""
    hit = cad_materials.lookup(name) if name else None
    if hit is None:
        return ""
    mat = hit[0]
    if mat in _PAINT_IDS:
        return "paint"
    if cad_materials.takes_cad_colour(mat):
        return "coloured"
    if mat in _FIXED_IDS:
        return "fixed"
    return "metal"


def part_default(look: str = "", appearance: str = "", material: str = "", colour: str = "") -> str | None:
    """PAINT or MATERIAL for a part's colour (None: the part has no colour).

    ``look``: the name that decides the part's look (the reader's ``material``: a known appearance, else the material);
    ``appearance`` / ``material``: the raw names from the file ('' when there are none)."""
    colour = norm_hex(colour)
    if not colour:
        return None
    if appearance and not cad_materials.is_placeholder(appearance):
        k = kind_of(appearance)
        if k == "paint" or not k:                  # a named paint, or a colour appearance ("Orange")
            return PAINT
        return MATERIAL                            # a metal / plastic / rubber appearance: the name wins
    k = kind_of(material) or kind_of(look)
    if k == "paint":
        return PAINT
    if k in ("coloured", "fixed"):
        return MATERIAL
    if k == "metal":
        return MATERIAL if own_colour(colour, material or look) else PAINT
    return PAINT                                   # colour only


def face_default(colour: str, part_colour: str = "", look: str = "", material: str = "") -> str | None:
    """PAINT or MATERIAL for a face with a colour of its own; None when it is its part's colour (it looks like the
    part). ``look``: the appearance name of the face's style, if the file has one; ``material``: the part's CAD
    material (a face in another metal's own colour – a white marking on painted steel – is paint)."""
    colour, part_colour = norm_hex(colour), norm_hex(part_colour)
    if not colour or (part_colour and same(colour, part_colour, FACE_TOLERANCE)):
        return None
    if look and not cad_materials.is_placeholder(look):
        k = kind_of(look)
        return PAINT if k == "paint" or not k else MATERIAL
    return MATERIAL if own_colour(colour, material) else PAINT


def decide(choice: str, default: str, finish: str = FINISH_PAINT) -> str:
    """The decision a row gives: MATERIAL for every row when the finish is "CAD material only", else the user's
    choice, else the rule's default."""
    if finish == FINISH_MATERIAL:
        return MATERIAL
    if choice in CHOICES:
        return choice
    return default if default in CHOICES else PAINT


def paint_group(colour: str) -> str:
    """The group of a painted part or face: "Colour #RRGGBB", as the default colour rule names it (``core/rules.py``;
    task 0287 names these groups in words)."""
    return f"Colour {norm_hex(colour)}"


def is_generic_rule(target: str, field_name: str = "", part_types: bool = False) -> bool:
    """True for a rule the CAD paint goes before: the CAD-material rule ("{cad_material}") and the colour rule
    ("Colour {color}") – rules about what any part is made of or coloured – and, with ``part_types``, the part-type
    rule ("{part_type}"): the order the owner agreed is fasteners → CAD paint → part types → CAD material → colour, for
    a part with a material (a painted tube of a weldment is paint, not a "shaft"). Fastener rules and rules the user
    wrote with a group name of their own come first."""
    return "{cad_material}" in target or "{color}" in target or (part_types and "{part_type}" in target)


# ---------------------------------------------------------------------------------------------------------------------
# rows
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Row:
    """One colour of a file and how it is used."""
    hex: str
    parts: int = 0                      # placed parts with this colour
    faces: int = 0                      # painted face sets (one per part copy) in this colour
    paint_votes: int = 0
    material_votes: int = 0
    own: str = ""                       # where the colour is known as a material's own colour ('' if it is not)
    metal: str = ""                     # … and that material ("steel")
    materials: list = field(default_factory=list)   # CAD material names of the parts (a few, for the tooltip)
    cast: int = 0                       # how many of the material names noted were cast iron …
    not_cast: int = 0                   # … and how many were not (Painted cast iron: every one cast iron)
    shade: str = ""                     # " (lighter)" … when another colour of the file reads the same in words
    choice: str = ""                    # the user's choice: PAINT / MATERIAL ('' = the default)
    look: str = ""                      # the look picked in the row's fold-out ('' = the default look)

    @property
    def default(self) -> str:
        """What most uses say; a tie is Paint (the CAD file shows the colour)."""
        return MATERIAL if self.material_votes > self.paint_votes else PAINT

    @property
    def words(self) -> str:
        """The colour in words; a material's own colour says so ("Light grey (bare steel)") – never a paint's name."""
        if self.metal:
            return f"{colour_words.plain(self.hex)} (bare {self.metal}){self.shade}"
        return colour_words.words(self.hex) + self.shade

    def vote(self, decision: str | None, n: int = 1) -> None:
        if decision == PAINT:
            self.paint_votes += n
        elif decision == MATERIAL:
            self.material_votes += n


def _row(rows: dict, colour: str, material: str = "") -> Row:
    """The row of ``colour``; a part of ``material`` whose own colour it is makes it a bare-material row ("Light grey
    (bare steel)")."""
    row = rows.get(colour)
    if row is None:
        row = rows[colour] = Row(colour)
    if not row.own and material:
        hit = own_colour(colour, material)
        if hit is not None and metal_family(material):
            row.metal, row.own = hit
    return row


def _note_material(row: Row, name: str) -> None:
    if not name:
        return
    if is_cast_iron(name):
        row.cast += 1
    else:
        row.not_cast += 1
    if name not in row.materials and len(row.materials) < 4:
        row.materials.append(name)


def is_cast_iron(name: str) -> bool:
    """A CAD material name the library reads as cast iron (EN-GJL-250, GG25, Gusseisen, "Cast Iron" …)."""
    hit = cad_materials.lookup(name) if name else None
    return hit is not None and hit[0] == "cast_iron"


DEFAULT_PAINT_LOOK = "paint_satin"
CAST_PAINT_LOOK = "cast_iron_painted"


def paint_look_for(all_cast: bool, paint_look: str) -> str:
    """The look of a colour that comes in as Paint: the window's Paint look – but a colour whose parts are all cast
    iron gets "Cast iron, painted" while the Paint look is left at its default (the rule the owner agreed, step 1)."""
    if all_cast and paint_look == DEFAULT_PAINT_LOOK:
        return CAST_PAINT_LOOK
    return paint_look


def sort_rows(rows) -> list[Row]:
    """Most parts first, then most faces, then by colour (the brief: by part count); colours that read the same in
    words told apart."""
    out = sorted(rows, key=lambda r: (-r.parts, -r.faces, r.hex))
    tell_apart(out)
    return out


def tell_apart(rows: list[Row]) -> None:
    """Rows whose colours read the same in words (two oranges a level apart are both "RAL 2000 Yellow orange") get
    " (darker)" / " (lighter)" – or " (shade 1)" … for more – so the window's rows never read the same."""
    same_words: dict[str, list] = {}
    for r in rows:
        r.shade = ""
        same_words.setdefault(r.words, []).append(r)
    for group in same_words.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda r: colour_words.to_lab(r.hex)[0])
        if len(group) == 2:
            group[0].shade, group[1].shade = " (darker)", " (lighter)"
        else:
            for i, r in enumerate(group, 1):
                r.shade = f" (shade {i})"


def rows_from_tree(info: dict, face_counts: dict | None = None) -> list[Row]:
    """The colour rows of an import, from its ``tree.json`` (``nodes``, ``meshes``).

    ``face_counts``: {mesh index: {hex: faces}} – the faces of each mesh with a colour of their own (Blender: its CAD
    face sets); without it each colour of a mesh's palette counts one face."""
    nodes = info.get("nodes") or []
    meshes = info.get("meshes") or []
    rows: dict[str, Row] = {}
    for n in nodes:
        if n.get("kind") != "part":
            continue
        colour = norm_hex(n.get("color"))
        look, appearance, material = n.get("material") or "", n.get("appearance") or "", n.get("material_name") or ""
        if colour:
            row = _row(rows, colour, material or look)
            row.parts += 1
            row.vote(part_default(look, appearance, material, colour))
            _note_material(row, material or look)
        mid = n.get("mesh", -1)
        if not isinstance(mid, int) or not 0 <= mid < len(meshes):
            continue
        palette = [norm_hex(c) for c in meshes[mid].get("palette") or []]
        names = dict(zip(palette, meshes[mid].get("palette_names") or []))
        counts = (face_counts or {}).get(mid)
        if counts is None:
            counts = {c: 1 for c in palette}
        for fc, nf in counts.items():
            d = face_default(fc, colour, names.get(fc, ""), material or look)
            if d is None:
                continue
            row = _row(rows, norm_hex(fc))
            row.faces += nf
            row.vote(d)
    return sort_rows(rows.values())


def rows_from_scan(scan: dict) -> list[Row]:
    """The colour rows of a file from ``importer.step_meta.scan`` (before the import; the popup's rows)."""
    rows: dict[str, Row] = {}
    for p in scan.get("parts") or []:
        colour = norm_hex(p.get("colour"))
        n, copies = int(p.get("count") or 0), max(1, int(p.get("copies") or 1))
        material, appearance = p.get("material") or "", p.get("appearance") or ""
        if colour and n:
            row = _row(rows, colour, material)
            row.parts += n
            row.vote(part_default(material, appearance, material, colour), n)
            _note_material(row, material)
        for fc, nf in (p.get("faces") or {}).items():
            d = face_default(fc, colour, (p.get("face_names") or {}).get(fc, ""), material)
            if d is None:
                continue
            row = _row(rows, norm_hex(fc))
            row.faces += int(nf) * copies
            row.vote(d, copies)
    occ_materials = scan.get("occurrence_materials") or {}
    for hexv, n in (scan.get("occurrences") or {}).items():
        row = _row(rows, norm_hex(hexv))
        row.parts += int(n)
        row.vote(MATERIAL if own_colour(hexv) else PAINT, int(n))    # set in the assembly: Paint unless own colour
        for material in occ_materials.get(hexv) or {}:
            _note_material(row, material)                            # the placed part's material (Material shows it)
    return sort_rows(r for r in rows.values() if r.hex)


def matched(hexes, stored: dict) -> dict:
    """{hex of ``hexes``: stored value} – each stored colour on the same colour, or, when the file does not have it,
    on the nearest colour at most a level off that has no stored value of its own (a new revision written a level
    off). Two colours of one file a level apart keep their own choices; keys that are no colour are left out."""
    clean = {}
    for key, val in (stored or {}).items():
        h = norm_hex(key) if isinstance(key, str) else ""
        if h:
            clean[h] = val
    hexes = [norm_hex(h) for h in hexes]
    out = {h: clean[h] for h in hexes if h in clean}
    for h, val in clean.items():
        if h in out:
            continue
        free = [x for x in hexes if x not in out and x not in clean and same(h, x, 1)]
        if free:
            best = min(free, key=lambda x: sum(abs(p - q) for p, q in zip(_rgb255(h), _rgb255(x))))
            out[best] = val
    return out


def merge(rows: list[Row], stored: dict) -> tuple[list[Row], list[str]]:
    """Put the stored choices ({hex: (choice, look)}) on the rows of a new reading of the file. Returns (rows, the hex
    colours that are new – they keep the rule's default and are named in the update report)."""
    hits = matched([r.hex for r in rows], stored)
    new = []
    for row in rows:
        hit = hits.get(row.hex)
        if hit is None:
            new.append(row.hex)
            continue
        row.choice, row.look = hit[0] or "", hit[1] or ""
    return rows, new


# ---------------------------------------------------------------------------------------------------------------------
# task 0342: part size, bolts / nuts / washers, sub-assemblies, floor – what is left out, in plain data
# ---------------------------------------------------------------------------------------------------------------------

SIZE_PRESETS = (5.0, 10.0, 25.0)        # mm: "Leave out parts smaller than …"
FASTENERS_INCLUDE, FASTENERS_SIMPLE, FASTENERS_LEAVE = "INCLUDE", "SIMPLE", "LEAVE"
FASTENER_CHOICES = (FASTENERS_INCLUDE, FASTENERS_SIMPLE, FASTENERS_LEAVE)
REASONS = ("subassembly", "fasteners", "size", "hidden", "welds", "no_faces")
REASON_WORDS = {"subassembly": "in sub-assemblies you unticked", "fasteners": "bolts, nuts and washers",
                "size": "smaller than {mm} mm", "hidden": "hidden inside other parts", "welds": "weld bodies (Welds off)",
                "no_faces": "with only lines or points, no faces (nothing to show)"}     # task 0759: whatever the settings


def reason_text(reason: str, n: int, min_mm: float = 0.0) -> str:
    """"4876 bolts, nuts and washers", "12 parts smaller than 10 mm" … – a report line's start."""
    from .words import plural
    if reason == "fasteners":
        return plural(n, "bolt, nut or washer", "bolts, nuts and washers")
    if reason == "welds":
        return plural(n, "weld body", "weld bodies") + " (Welds off)"
    return f"{plural(n, 'part')} {REASON_WORDS.get(reason, reason).format(mm=_mm(min_mm))}"


def leave_options(min_mm: float = 0.0, fasteners: str = FASTENERS_INCLUDE, skip=(), hidden: bool = False) -> dict:
    """The leave-out record the STEP reader takes (``step_reader.leave_options`` keeps the same form): the defaults
    leave nothing out and give {} – the import is exactly as before. ``hidden`` (task 0341): parts hidden inside
    others are left out after meshing (``core/hidden_inside.py``)."""
    out: dict = {}
    try:
        mm = float(min_mm or 0.0)
    except (TypeError, ValueError):
        mm = 0.0
    if mm > 0 and mm == mm and mm != float("inf"):
        out["min_mm"] = round(mm, 3)
    f = (fasteners or "").upper()
    if f == FASTENERS_SIMPLE:
        out["fasteners"] = "simple"
    elif f == FASTENERS_LEAVE:
        out["fasteners"] = "leave"
    if isinstance(skip, str):                 # one uid, not a bag of letters
        skip = (skip,)
    skip = sorted({str(u) for u in (skip or ()) if u})
    if skip:
        out["skip"] = skip
    if hidden:
        out["hidden"] = True
    return out


def fastener_copies(scan: dict) -> int:
    """Placed bolts, nuts, washers … in a scan (``step_meta.scan``), found by their names."""
    from . import fasteners
    n = 0
    seen: dict = {}
    for p in scan.get("parts") or []:
        name = p.get("name") or ""
        if name not in seen:
            try:
                seen[name] = fasteners.parse(name) is not None
            except Exception:  # noqa: BLE001 – an odd name is no fastener
                seen[name] = False
        if seen[name]:
            n += int(p.get("copies") or p.get("count") or 1)
    return n


def sizes_from_tree(info: dict) -> list | None:
    """Every placed part's size (its own box's largest side, mm) from a stored import's ``tree.json`` – the parts it
    left out by their size too; None when the store cannot tell (a part without a box, sub-assemblies or fasteners
    left out: those parts were never measured)."""
    meshes = info.get("meshes") or []
    sizes = []
    for n in info.get("nodes") or []:
        if n.get("kind") != "part":
            continue
        mid = n.get("mesh", -1)
        box = meshes[mid].get("bbox") if isinstance(mid, int) and 0 <= mid < len(meshes) else None
        if not box:
            return None
        sizes.append(1000.0 * max(float(box[1][k]) - float(box[0][k]) for k in range(3)))
    for row in info.get("left_out") or []:
        if row.get("reason") != "size":
            return None                     # left out for another reason: their sizes are not known
        sizes.append(float(row.get("size_mm") or 0.0))
    return sizes


def count_smaller(sizes, min_mm: float) -> int:
    """How many parts are smaller than ``min_mm`` (a box read from a coarse mesh is a hair smaller than the shape's:
    the reader's own box decides at the import, so this is "about")."""
    return sum(1 for s in sizes if s < min_mm)


def tree_left(rows: list, ticked) -> int:
    """Placed parts left out by the unticked rows of a sub-assembly tree (``step_meta.assembly_tree`` rows: [uid,
    name, depth, parts, parent]); a row under an unticked one counts with it, once."""
    ticked = list(ticked)
    n = 0
    out = [False] * len(rows)
    for i, row in enumerate(rows):
        parent = row[4]
        out[i] = (0 <= parent < len(rows) and out[parent]) or not ticked[i]
        if out[i] and not (0 <= parent < len(rows) and out[parent]):
            n += int(row[3])
    return n


def summary(left_out: list, min_mm: float = 0.0, welds: int = 0) -> list:
    """The import report's lines for what was left out: [(reason, count, words, names)] in ``REASONS`` order; names =
    "M12 nut ×40, M12 washer ×80, …" (most first, a few)."""
    from collections import Counter
    by: dict = {}
    for row in left_out or []:
        by.setdefault(row.get("reason") or "subassembly", []).append(row.get("name") or "")
    out = []
    for reason in REASONS:
        if reason == "welds":
            if welds:
                out.append((reason, int(welds), REASON_WORDS[reason], ""))
            continue
        names = by.get(reason)
        if not names:
            continue
        common = Counter(names).most_common()
        text = ", ".join(f"{nm} ×{k}" if k > 1 else nm for nm, k in common[:6]) + (" …" if len(common) > 6 else "")
        words = REASON_WORDS[reason].format(mm=_mm(min_mm))
        out.append((reason, len(names), words, text))
    return out


def _mm(v: float) -> str:
    return units.show(v, "size", stored="mm", unit="mm", sig=6, word=False, choice=units.PLAIN)


def left_out_uids(info: dict) -> set:
    """The uids a stored import left out (``tree.json``'s ``left_out``)."""
    return {row.get("uid", "") for row in info.get("left_out") or [] if row.get("uid")}


def clean_saved(data) -> dict:
    """The choices "Use these next time without asking" keeps (Settings), in one form; nothing per file (no colour
    rows, no sub-assemblies)."""
    data = data if isinstance(data, dict) else {}
    out = {"finish": data.get("finish") if data.get("finish") in (FINISH_PAINT, FINISH_MATERIAL) else FINISH_PAINT,
           "paint_look": data.get("paint_look") if data.get("paint_look") in PAINT_LOOKS else DEFAULT_PAINT_LOOK,
           "welds": bool(data.get("welds", True)),
           "quality": data.get("quality") if data.get("quality") in ("draft", "normal", "fine") else "normal",
           "up_axis": data.get("up_axis") if data.get("up_axis") in ("Z", "Y") else "Z",
           "fasteners": data.get("fasteners") if data.get("fasteners") in FASTENER_CHOICES else FASTENERS_INCLUDE,
           "floor": bool(data.get("floor", True)),
           "hidden": bool(data.get("hidden", False)),                 # task 0341
           "merge": bool(data.get("merge", False)),
           "merge_level": merge_level(data.get("merge_level", 1)),
           "split": bool(data.get("split", False))}                   # task 0760
    try:
        mm = float(data.get("min_mm") or 0.0)
    except (TypeError, ValueError):
        mm = 0.0
    out["min_mm"] = mm if 0 < mm < 1e6 else 0.0
    return out


# ---------------------------------------------------------------------------------------------------------------------
# task 0341: one object per sub-assembly
# ---------------------------------------------------------------------------------------------------------------------

MAX_LEVEL = 20


def merge_level(value) -> int:
    """A level in one form: 1 (the sub-assemblies right under the model) … ``MAX_LEVEL``."""
    try:
        v = int(value)
    except (TypeError, ValueError):
        return 1
    return max(1, min(MAX_LEVEL, v))


def split_names(value) -> dict:
    """Task 0760: the parts split (True) or made one part again (False) by hand, {part name: bool}, from a stored JSON
    text or a dict; anything else is {}."""
    if isinstance(value, str):
        try:
            value = json.loads(value) if value else {}
        except ValueError:
            return {}
    if not isinstance(value, dict):
        return {}
    return {str(k): bool(v) for k, v in value.items() if k and isinstance(v, (bool, int))}


def split_of(data, names=None) -> dict:
    """Task 0760: what a build splits – {"all": the import's tick, "names": the right-click choices} – from a
    hand-over or a model's stored settings; ``names`` (a model's own, kept through every update) when given, else the
    hand-over's."""
    data = data if isinstance(data, dict) else {}
    got = split_names(names) if names is not None else split_names(data.get("split_names"))
    return {"all": bool(data.get("split", False)), "names": got}


def merge_of(data) -> int:
    """The level a hand-over or a model's stored settings merge at; 0 = every part its own object."""
    if not isinstance(data, dict) or not data.get("merge"):
        return 0
    return merge_level(data.get("merge_level", 1))


def merge_estimate(rows: list, parts: int, level: int, ticked=None) -> tuple:
    """(sub-assemblies that become one object each, the parts in them, objects in all – about) for a scan's
    sub-assembly rows ([uid, name, depth, parts, parent], ``step_meta.assembly_tree``; depth 0 = level 1) when every
    sub-assembly at ``level`` is one object; the parts above that level stay as they are. ``ticked``: the tick of each
    row (an unticked one is left out with what is in it)."""
    level = merge_level(level)
    out = [False] * len(rows)
    top = [-1] * len(rows)                         # the row at ``level`` each row is in (-1: none)
    n_subs = in_subs = left = 0
    merged_rows = []
    for i, row in enumerate(rows):
        parent = row[4]
        has_parent = 0 <= parent < len(rows)
        top[i] = top[parent] if has_parent and top[parent] >= 0 else -1
        gone = (has_parent and out[parent]) or (ticked is not None and i < len(ticked) and not ticked[i])
        out[i] = gone
        if gone:
            if not (has_parent and out[parent]):
                left += int(row[3])
                if top[i] >= 0:
                    in_subs -= int(row[3])         # left out of a merged one: not in it (review of 0341)
            continue
        if int(row[2]) == level - 1 and int(row[3]) > 0:
            top[i] = i
            merged_rows.append(i)
            n_subs += 1
            in_subs += int(row[3])
    kept = max(0, int(parts) - left)
    return n_subs, in_subs, max(0, kept - in_subs) + n_subs


def levels_of(rows: list) -> int:
    """How many levels of sub-assemblies a scan's rows have (0: none)."""
    return max((int(r[2]) + 1 for r in rows), default=0)
