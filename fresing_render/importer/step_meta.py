"""Material and appearance names per part, read straight from the STEP file text.

Why not through OpenCascade: its STEP reader does read material names (XCAF materials), but
in the Python binding (OCP 8.0) looking up which part a material belongs to crashes the
process (``FindAttribute`` with the material reference node), and the appearance names
are not kept at all (XCAF gets colours only, no visual materials from STEP). So this module
reads the few entities it needs itself and maps them to products by name.

What is read
------------
* Material names, written by Autodesk (Fusion, Inventor) and by OpenCascade as
  ``PROPERTY_DEFINITION('material property','material name',#product_definition)`` with a
  ``REPRESENTATION('material name',(DESCRIPTIVE_REPRESENTATION_ITEM('Rubber',...)))``, and
  ``MATERIAL_DESIGNATION('Aluminium',(...))`` (AP214/AP242).
* Appearance names: the name of the surface style on a part's body
  (``STYLED_ITEM`` -> ``FILL_AREA_STYLE('Aluminum - Satin',...)``). Autodesk writes its
  appearance names there; most other programs leave them empty.
* Appearance names of single faces (a style on one face of a body, e.g. a Fusion appearance
  dragged onto a face): OpenCascade gives the colour of such a face but not the name, so the
  names are returned by colour (``faces``); a colour used with two names is left out.

AP203 files (``CONFIG_CONTROL_DESIGN``) carry neither; the scan then stops after a quick
look at the file.

    >>> read("model.step")                                         # doctest: +SKIP
    {'Component1': {'material': 'Rubber', 'appearance': 'Rubber - Soft'}, ...}
"""

from __future__ import annotations

import os
import re
import sys
import time
from collections import Counter

try:
    from . import packed
except ImportError:                    # its own program (``scan_job``), or the reader's
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import packed                      # noqa: E402

# entity types this module needs
_WANTED = (
    "PRODUCT", "PRODUCT_DEFINITION_FORMATION", "PRODUCT_DEFINITION_FORMATION_WITH_SPECIFIED_SOURCE",
    "PRODUCT_DEFINITION", "PRODUCT_DEFINITION_WITH_ASSOCIATED_DOCUMENTS", "PRODUCT_DEFINITION_SHAPE",
    "SHAPE_DEFINITION_REPRESENTATION", "SHAPE_REPRESENTATION_RELATIONSHIP",
    "PROPERTY_DEFINITION", "PROPERTY_DEFINITION_REPRESENTATION", "REPRESENTATION",
    "DESCRIPTIVE_REPRESENTATION_ITEM", "MATERIAL_DESIGNATION",
    "STYLED_ITEM", "OVER_RIDING_STYLED_ITEM", "PRESENTATION_STYLE_ASSIGNMENT", "PRESENTATION_STYLE_BY_CONTEXT",
    "SURFACE_STYLE_USAGE",
    "SURFACE_SIDE_STYLE", "SURFACE_STYLE_FILL_AREA", "FILL_AREA_STYLE", "FILL_AREA_STYLE_COLOUR", "COLOUR_RGB",
)
# longest names first, so the alternation never stops at a shorter prefix ("PRODUCT" in "PRODUCT_DEFINITION")
_ENTITY = re.compile(
    r"#(\d+)\s*=\s*(" + "|".join(sorted(_WANTED, key=len, reverse=True)) + r"|[A-Z_]*SHAPE_REPRESENTATION)\s*\(")
_STYLE_NAME = re.compile(rb"\s*\(\s*'[^']")


def _worth_reading(data: bytes) -> bool:
    """Quick check (plain byte searches, ~0.1 s for 80 MB): does the file name materials or styles?"""
    if any(data.find(k) >= 0 for k in (b"MATERIAL_DESIGNATION", b"'material", b"'Material", b"'MATERIAL")):
        return True
    for key in (b"COLOUR_RGB", b"FILL_AREA_STYLE", b"SURFACE_SIDE_STYLE"):
        pos = data.find(key)
        tries = 0
        while pos >= 0 and tries < 2000:              # unnamed styles are all alike: a sample is enough
            if _STYLE_NAME.match(data, pos + len(key)):
                return True
            pos = data.find(key, pos + len(key))
            tries += 1
    return False
_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[Ee][-+]?\d+)?")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_DIGITS = re.compile(r"\d+")


# --------------------------------------------------------------------------------------------
# parsing
# --------------------------------------------------------------------------------------------

class Ref(int):
    """An entity reference (#123)."""


def decode(text: str) -> str:
    """A STEP string (between the quotes) as Python text: '' quotes, \\X2\\ and \\X\\ escapes,
    and raw UTF-8 bytes (written by some programs although the standard says ISO 8859-1)."""
    s = text.replace("''", "'")
    if "\\" in s:
        s = re.sub(r"\\X2\\((?:[0-9A-Fa-f]{4})+)\\X0\\", lambda m: bytes.fromhex(m.group(1)).decode("utf-16-be"), s)
        s = re.sub(r"\\X4\\((?:[0-9A-Fa-f]{8})+)\\X0\\", lambda m: bytes.fromhex(m.group(1)).decode("utf-32-be"), s)
        s = re.sub(r"\\X\\([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), s)
        s = re.sub(r"\\S\\(.)", lambda m: chr(ord(m.group(1)) + 128), s)
        s = s.replace("\\\\", "\\")
    try:
        s = s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return s


def parse_args(text: str, pos: int):
    """Parse the parameter list that starts at ``text[pos] == '('``.

    Returns (list, position after the closing parenthesis). Strings become str, references
    Ref, numbers float, lists list, $ and * None, enumerations their name, typed values
    ("POSITIVE_RATIO_MEASURE(930.)") their inner list."""
    assert text[pos] == "("
    stack: list[list] = [[]]
    i = pos + 1
    n = len(text)
    while i < n:
        c = text[i]
        if c == "'":
            j = i + 1
            while True:
                j = text.index("'", j)
                if j + 1 < n and text[j + 1] == "'":
                    j += 2
                    continue
                break
            stack[-1].append(decode(text[i + 1:j]))
            i = j + 1
        elif c == "#":
            m = _DIGITS.match(text, i + 1)
            stack[-1].append(Ref(int(m.group(0))))
            i = m.end()
        elif c == "(":
            stack.append([])
            i += 1
        elif c == ")":
            done = stack.pop()
            if not stack:
                return done, i + 1
            stack[-1].append(done)
            i += 1
        elif c in "$*":
            stack[-1].append(None)
            i += 1
        elif c == ".":
            if i + 1 < n and text[i + 1].isdigit():
                m = _NUMBER.match(text, i)
                stack[-1].append(float(m.group(0)))
                i = m.end()
            else:
                j = text.index(".", i + 1)
                stack[-1].append(text[i + 1:j])
                i = j + 1
        elif c in "+-" or c.isdigit():
            m = _NUMBER.match(text, i)
            stack[-1].append(float(m.group(0)))
            i = m.end()
        elif c.isalpha() or c == "_":
            m = _WORD.match(text, i)              # typed value: KEYWORD( ... )
            i = m.end()
            while i < n and text[i] in " \t\r\n":
                i += 1
            if i < n and text[i] == "(":
                inner, i = parse_args(text, i)
                stack[-1].append(inner[0] if len(inner) == 1 else inner)
        else:                                     # commas, white space, line breaks
            i += 1
    raise ValueError("unterminated parameter list")


def _entities(text: str):
    """Yield (id, type, args) for the wanted simple entities (not complex '#n=(A()B())' ones)."""
    for m in _ENTITY.finditer(text):
        if m.group(2) == "CONTEXT_DEPENDENT_SHAPE_REPRESENTATION":
            continue                              # an assembly placement, not a part's geometry
        try:
            args, _end = parse_args(text, m.end() - 1)
        except (ValueError, AttributeError, IndexError):
            continue
        yield int(m.group(1)), m.group(2), args


# --------------------------------------------------------------------------------------------
# reading
# --------------------------------------------------------------------------------------------

def _text_of(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _refs(value) -> list:
    if isinstance(value, Ref):
        return [value]
    if isinstance(value, list):
        return [v for v in value if isinstance(v, Ref)]
    return []


def read(path: str, faces: dict | None = None) -> dict:
    """{product name: {"material": name or "", "appearance": name or ""}} for the products in
    a STEP file that carry a material or an appearance name. Products whose name is used by
    several products with different materials are left out (no guessing).

    ``faces``: if given, filled with {(r, g, b): appearance name} for styles on single faces
    (sRGB 0-1, rounded to 3 decimals)."""
    data = packed.read_bytes(path)
    if not _worth_reading(data):
        return {}
    return read_text(data.decode("latin-1"), faces)


def read_text(text: str, faces: dict | None = None) -> dict:
    product: dict[int, str] = {}           # PRODUCT -> name (or id when the name is empty)
    formation: dict[int, int] = {}         # formation -> PRODUCT
    pdef: dict[int, int] = {}              # PRODUCT_DEFINITION -> formation
    pds: dict[int, int] = {}               # PRODUCT_DEFINITION_SHAPE -> definition
    rep_items: dict[int, list] = {}        # representation -> items
    rep_of_pds: list[tuple[int, int]] = [] # (PRODUCT_DEFINITION_SHAPE, representation)
    rep_links: list[tuple[int, int]] = []  # plain SHAPE_REPRESENTATION_RELATIONSHIP
    propdef: dict[int, tuple] = {}         # PROPERTY_DEFINITION -> (name, description, definition)
    pdr: list[tuple[int, int]] = []        # (PROPERTY_DEFINITION, representation)
    dri: dict[int, tuple] = {}             # DESCRIPTIVE_REPRESENTATION_ITEM -> (name, description)
    designations: list[tuple] = []         # (material name, [items])
    styled: list[tuple] = []               # ([style assignments], item)
    psa: dict[int, list] = {}
    ssu: dict[int, int] = {}
    sss: dict[int, tuple] = {}
    ssfa: dict[int, int] = {}
    fas: dict[int, tuple] = {}
    fasc: dict[int, tuple] = {}
    rgb: dict[int, str] = {}
    rgb_values: dict[int, tuple] = {}

    for eid, etype, a in _entities(text):
        try:
            if etype == "PRODUCT":
                product[eid] = _text_of(a[1]) or _text_of(a[0])
            elif etype.startswith("PRODUCT_DEFINITION_FORMATION"):
                formation[eid] = a[2]
            elif etype.startswith("PRODUCT_DEFINITION_WITH") or etype == "PRODUCT_DEFINITION":
                pdef[eid] = a[2]
            elif etype == "PRODUCT_DEFINITION_SHAPE":
                pds[eid] = a[2]
            elif etype == "SHAPE_DEFINITION_REPRESENTATION":
                rep_of_pds.append((a[0], a[1]))
            elif etype == "SHAPE_REPRESENTATION_RELATIONSHIP":
                rep_links.append((a[2], a[3]))
            elif etype.endswith("SHAPE_REPRESENTATION") or etype == "REPRESENTATION":
                rep_items[eid] = _refs(a[1])
            elif etype == "PROPERTY_DEFINITION":
                propdef[eid] = (_text_of(a[0]), _text_of(a[1]), a[2])
            elif etype == "PROPERTY_DEFINITION_REPRESENTATION":
                pdr.append((a[0], a[1]))
            elif etype == "DESCRIPTIVE_REPRESENTATION_ITEM":
                dri[eid] = (_text_of(a[0]), _text_of(a[1]))
            elif etype == "MATERIAL_DESIGNATION":
                designations.append((_text_of(a[0]), _refs(a[1])))
            elif etype.endswith("STYLED_ITEM"):
                styled.append((_refs(a[1]), a[2]))
            elif etype.startswith("PRESENTATION_STYLE"):
                psa[eid] = _refs(a[0])
            elif etype == "SURFACE_STYLE_USAGE":
                ssu[eid] = a[1]
            elif etype == "SURFACE_SIDE_STYLE":
                sss[eid] = (_text_of(a[0]), _refs(a[1]))
            elif etype == "SURFACE_STYLE_FILL_AREA":
                ssfa[eid] = a[0]
            elif etype == "FILL_AREA_STYLE":
                fas[eid] = (_text_of(a[0]), _refs(a[1]))
            elif etype == "FILL_AREA_STYLE_COLOUR":
                fasc[eid] = (_text_of(a[0]), a[1])
            elif etype == "COLOUR_RGB":
                rgb[eid] = _text_of(a[0])
                if all(isinstance(v, float) for v in a[1:4]):
                    rgb_values[eid] = (round(a[1], 3), round(a[2], 3), round(a[3], 3))
        except (IndexError, TypeError):
            continue                              # a damaged or unusual entity: skip it

    def name_of_pd(pd: int) -> str:
        return product.get(formation.get(pdef.get(pd, -1), -1), "")

    def pd_of(ref) -> int | None:
        """A product definition from a reference to it or to its PRODUCT_DEFINITION_SHAPE."""
        if ref in pdef:
            return ref
        if ref in pds and pds[ref] in pdef:
            return pds[ref]
        return None

    # ---- materials ------------------------------------------------------------------------------
    materials: dict[int, str] = {}
    for prop, rep in pdr:
        if prop not in propdef:
            continue
        pname, pdesc, definition = propdef[prop]
        label = f"{pname} {pdesc}".lower()
        if "material" not in label or "density" in label:
            continue
        pd = pd_of(definition)
        if pd is None:
            continue
        for item in rep_items.get(rep, ()):
            if item in dri:
                name, desc = dri[item]
                value = name or desc
                if value:
                    materials.setdefault(pd, value)
                    break
    for name, items in designations:
        if not name:
            continue
        for item in items:
            pd = pd_of(item)
            if pd is None and item in propdef:
                pd = pd_of(propdef[item][2])
            if pd is not None:
                materials.setdefault(pd, name)

    # ---- appearances ---------------------------------------------------------------------------
    pd_of_rep: dict[int, int] = {}
    for p, rep in rep_of_pds:
        pd = pd_of(p)
        if pd is not None:
            pd_of_rep.setdefault(rep, pd)
    for r1, r2 in rep_links:                      # a part's SHAPE_REPRESENTATION -> its B-rep
        if r1 in pd_of_rep and r2 not in pd_of_rep:
            pd_of_rep[r2] = pd_of_rep[r1]
        elif r2 in pd_of_rep and r1 not in pd_of_rep:
            pd_of_rep[r1] = pd_of_rep[r2]
    pd_of_item: dict[int, int] = {}
    for rep, items in rep_items.items():
        pd = pd_of_rep.get(rep)
        if pd is not None:
            for item in items:
                pd_of_item.setdefault(item, pd)

    def style_name(assignment: int) -> str:
        for usage in psa.get(assignment, ()):
            side = ssu.get(usage)
            if side not in sss:
                continue
            side_name, elements = sss[side]
            for el in elements:
                fill = ssfa.get(el)
                if fill in fas:
                    fill_name, colours = fas[fill]
                    names = [fill_name, side_name]
                    for c in colours:
                        if c in fasc:
                            names += [fasc[c][0], rgb.get(fasc[c][1], "")]
                    for n in names:
                        if n:
                            return n
            if side_name:
                return side_name
        return ""

    def style_colour(assignment: int):
        for usage in psa.get(assignment, ()):
            side = ssu.get(usage)
            for el in sss.get(side, ("", ()))[1]:
                fill = ssfa.get(el)
                for c in fas.get(fill, ("", ()))[1]:
                    if c in fasc and fasc[c][1] in rgb_values:
                        return rgb_values[fasc[c][1]]
        return None

    looks: dict[int, Counter] = {}
    face_names: dict[tuple, set] = {}
    for assignments, item in styled:
        pd = pd_of_item.get(item)
        for a in assignments:
            n = style_name(a)
            if not n:
                continue
            if pd is not None:
                looks.setdefault(pd, Counter())[n] += 1
            elif faces is not None:              # a style on one face (or another sub-item)
                c = style_colour(a)
                if c is not None:
                    face_names.setdefault(c, set()).add(n)
            break
    if faces is not None:
        for c, names in face_names.items():
            if len(names) == 1:
                faces[c] = next(iter(names))

    # ---- per product name ----------------------------------------------------------------------
    out: dict[str, dict] = {}
    clash: set[str] = set()
    for pd in set(materials) | set(looks):
        name = name_of_pd(pd)
        if not name:
            continue
        entry = {"material": materials.get(pd, ""),
                 "appearance": looks[pd].most_common(1)[0][0] if pd in looks else ""}
        if name in out and out[name] != entry:
            clash.add(name)
        out.setdefault(name, entry)
    for name in clash:
        del out[name]
    return out


# --------------------------------------------------------------------------------------------
# task 0340: the quick look at a file before it is imported (the import settings' colour rows)
# --------------------------------------------------------------------------------------------

_SCAN_WANTED = _WANTED + (
    "NEXT_ASSEMBLY_USAGE_OCCURRENCE", "CLOSED_SHELL", "OPEN_SHELL", "MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS",
    "SHELL_BASED_SURFACE_MODEL", "DRAUGHTING_PRE_DEFINED_COLOUR",
)
_SCAN_ENTITY = re.compile(
    r"#(\d+)\s*=\s*(" + "|".join(sorted(_SCAN_WANTED, key=len, reverse=True)) + r"|[A-Z_]*SHAPE_REPRESENTATION)\s*\(")
_FILE_NAME = re.compile(r"FILE_NAME\s*\((.*?)\)\s*;", re.S)
_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_SCHEMA = re.compile(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']*)'")
# the colours a DRAUGHTING_PRE_DEFINED_COLOUR may name (ISO 10303-46)
_PRE_DEFINED = {"black": "#000000", "red": "#FF0000", "green": "#00FF00", "blue": "#0000FF", "yellow": "#FFFF00",
                "magenta": "#FF00FF", "cyan": "#00FFFF", "white": "#FFFFFF"}


def _hex(r: float, g: float, b: float) -> str:
    """The colour as the STEP reader names it: 4 decimals first, then 0 … 255 (OpenCascade writes 0.1 as
    9.999999991362E-02 – rounded straight to 255ths that is #19, the reader's #1A; review of task 0340)."""
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(round(float(c), 4) * 255))) for c in (r, g, b))


def scan(path: str) -> dict:
    """What the import settings need from a STEP file, read from its text before the import (task 0340): its parts with
    their placed copies, colours (the body's, the faces'), material and appearance names, and the colours set on
    assembly occurrences. Unlike ``read`` it also reads files whose styles have no names (Inventor writes none).

    Returns {"parts": [{"name", "count", "bodies" (its solids, a set of loose faces counting one; task 0760), "colour",
    "material", "appearance", "faces": {hex: faces}, "face_names": {hex: appearance}}], "occurrences": {hex: placed copies}, "occurrence_materials": {hex: {material:
    copies}} (the placed parts' materials), "system": originating system, "schema",
    "seconds"}. Colours are "#RRGGBB"; counts are placed copies (a part used 4 times counts 4)."""
    t0 = time.time()
    data = packed.read_bytes(path)
    out = scan_text(data.decode("latin-1"))
    out["seconds"] = round(time.time() - t0, 3)
    return out


def scan_text(text: str) -> dict:
    """``scan`` on the file's text (see there)."""
    product: dict[int, str] = {}
    formation: dict[int, int] = {}
    pdef: dict[int, int] = {}
    pds: dict[int, int] = {}                  # PRODUCT_DEFINITION_SHAPE -> its definition (a PD or an occurrence)
    rep_items: dict[int, list] = {}
    rep_of_pds: list[tuple[int, int]] = []
    rep_links: list[tuple[int, int]] = []
    propdef: dict[int, tuple] = {}
    pdr: list[tuple[int, int]] = []
    dri: dict[int, tuple] = {}
    designations: list[tuple] = []
    styled: list[tuple] = []                  # (style assignments, item, over-ridden item or None)
    psa: dict[int, list] = {}
    psa_context: dict[int, int] = {}          # PRESENTATION_STYLE_BY_CONTEXT -> its context
    ssu: dict[int, int] = {}
    sss: dict[int, tuple] = {}
    ssfa: dict[int, int] = {}
    fas: dict[int, tuple] = {}
    fasc: dict[int, tuple] = {}
    rgb_name: dict[int, str] = {}
    rgb_hex: dict[int, str] = {}
    nauo: dict[int, tuple] = {}               # occurrence -> (relating PD, related PD)
    nauo_name: dict[int, str] = {}            # occurrence -> its own name (task 0342: a part without a product name)
    shell_faces: dict[int, list] = {}
    solid_shells: dict[int, list] = {}
    surface_models: set = set()               # task 0760: SHELL_BASED_SURFACE_MODELs (loose surfaces, one body)

    for m in _SCAN_ENTITY.finditer(text):
        etype = m.group(2)
        if etype == "CONTEXT_DEPENDENT_SHAPE_REPRESENTATION":
            continue
        try:
            a, _end = parse_args(text, m.end() - 1)
        except (ValueError, AttributeError, IndexError):
            continue
        eid = int(m.group(1))
        try:
            if etype == "PRODUCT":
                product[eid] = _text_of(a[1]) or _text_of(a[0])
            elif etype.startswith("PRODUCT_DEFINITION_FORMATION"):
                formation[eid] = a[2]
            elif etype.startswith("PRODUCT_DEFINITION_WITH") or etype == "PRODUCT_DEFINITION":
                pdef[eid] = a[2]
            elif etype == "PRODUCT_DEFINITION_SHAPE":
                pds[eid] = a[2]
            elif etype == "SHAPE_DEFINITION_REPRESENTATION":
                rep_of_pds.append((a[0], a[1]))
            elif etype == "SHAPE_REPRESENTATION_RELATIONSHIP":
                rep_links.append((a[2], a[3]))
            elif etype.endswith("SHAPE_REPRESENTATION") or etype == "REPRESENTATION":
                rep_items[eid] = _refs(a[1])
            elif etype == "PROPERTY_DEFINITION":
                propdef[eid] = (_text_of(a[0]), _text_of(a[1]), a[2])
            elif etype == "PROPERTY_DEFINITION_REPRESENTATION":
                pdr.append((a[0], a[1]))
            elif etype == "DESCRIPTIVE_REPRESENTATION_ITEM":
                dri[eid] = (_text_of(a[0]), _text_of(a[1]))
            elif etype == "MATERIAL_DESIGNATION":
                designations.append((_text_of(a[0]), _refs(a[1])))
            elif etype == "OVER_RIDING_STYLED_ITEM":
                styled.append((_refs(a[1]), a[2], a[3] if len(a) > 3 else None))
            elif etype == "STYLED_ITEM":
                styled.append((_refs(a[1]), a[2], None))
            elif etype == "PRESENTATION_STYLE_BY_CONTEXT":
                psa[eid] = _refs(a[0])
                psa_context[eid] = a[1]
            elif etype == "PRESENTATION_STYLE_ASSIGNMENT":
                psa[eid] = _refs(a[0])
            elif etype == "SURFACE_STYLE_USAGE":
                ssu[eid] = a[1]
            elif etype == "SURFACE_SIDE_STYLE":
                sss[eid] = (_text_of(a[0]), _refs(a[1]))
            elif etype == "SURFACE_STYLE_FILL_AREA":
                ssfa[eid] = a[0]
            elif etype == "FILL_AREA_STYLE":
                fas[eid] = (_text_of(a[0]), _refs(a[1]))
            elif etype == "FILL_AREA_STYLE_COLOUR":
                fasc[eid] = (_text_of(a[0]), a[1])
            elif etype == "COLOUR_RGB":
                rgb_name[eid] = _text_of(a[0])
                if all(isinstance(v, float) for v in a[1:4]):
                    rgb_hex[eid] = _hex(*a[1:4])
            elif etype == "DRAUGHTING_PRE_DEFINED_COLOUR":
                hexv = _PRE_DEFINED.get(_text_of(a[0]).lower())
                if hexv:
                    rgb_hex[eid] = hexv
            elif etype == "NEXT_ASSEMBLY_USAGE_OCCURRENCE":
                nauo[eid] = (a[3], a[4])
                nauo_name[eid] = _text_of(a[1]) or _text_of(a[0])
            elif etype in ("CLOSED_SHELL", "OPEN_SHELL"):
                shell_faces[eid] = _refs(a[1])
            elif etype == "MANIFOLD_SOLID_BREP":
                solid_shells[eid] = _refs(a[1])
            elif etype == "BREP_WITH_VOIDS":
                solid_shells[eid] = _refs(a[1]) + _refs(a[2])
            elif etype == "SHELL_BASED_SURFACE_MODEL":
                solid_shells[eid] = _refs(a[1])
                surface_models.add(eid)
        except (IndexError, TypeError):
            continue

    def pd_of(ref):
        if ref in pdef:
            return ref
        if ref in pds and pds[ref] in pdef:
            return pds[ref]
        return None

    def name_of_pd(pd: int) -> str:
        return product.get(formation.get(pdef.get(pd, -1), -1), "")

    # materials per product definition (as ``read_text``)
    materials: dict[int, str] = {}
    for prop, rep in pdr:
        if prop not in propdef:
            continue
        pname, pdesc, definition = propdef[prop]
        label = f"{pname} {pdesc}".lower()
        if "material" not in label or "density" in label:
            continue
        pd = pd_of(definition)
        if pd is None:
            continue
        for item in rep_items.get(rep, ()):
            if item in dri:
                value = dri[item][0] or dri[item][1]
                if value:
                    materials.setdefault(pd, value)
                    break
    for name, items in designations:
        for item in items:
            pd = pd_of(item)
            if pd is None and item in propdef:
                pd = pd_of(propdef[item][2])
            if pd is not None and name:
                materials.setdefault(pd, name)

    # which product an item (solid, shell, face) belongs to
    pd_of_rep: dict[int, int] = {}
    for p, rep in rep_of_pds:
        pd = pd_of(p)
        if pd is not None:
            pd_of_rep.setdefault(rep, pd)
    for _round in range(3):                   # SHAPE_REPRESENTATION -> its B-rep (a chain of links)
        for r1, r2 in rep_links:
            if r1 in pd_of_rep and r2 not in pd_of_rep:
                pd_of_rep[r2] = pd_of_rep[r1]
            elif r2 in pd_of_rep and r1 not in pd_of_rep:
                pd_of_rep[r1] = pd_of_rep[r2]
    pd_of_item: dict[int, int] = {}
    for rep, items in rep_items.items():
        pd = pd_of_rep.get(rep)
        if pd is not None:
            for item in items:
                pd_of_item.setdefault(item, pd)
    face_pd: dict[int, int] = {}
    if any(item not in pd_of_item for _s, item, _o in styled):   # only files with styles on faces need this walk
        for solid, shells in solid_shells.items():
            pd = pd_of_item.get(solid)
            if pd is None:
                continue
            for sh in shells:
                for f in shell_faces.get(sh, ()):
                    face_pd.setdefault(f, pd)
        for sh, faces in shell_faces.items():              # shells that are items themselves
            pd = pd_of_item.get(sh)
            if pd is not None:
                for f in faces:
                    face_pd.setdefault(f, pd)

    def style_of(assignment: int):
        """(hex colour, name) of a surface style."""
        for usage in psa.get(assignment, ()):
            side = ssu.get(usage)
            if side not in sss:
                continue
            side_name, elements = sss[side]
            for el in elements:
                fill = ssfa.get(el)
                if fill not in fas:
                    continue
                fill_name, colours = fas[fill]
                for c in colours:
                    if c in fasc and fasc[c][1] in rgb_hex:
                        names = [fill_name, side_name, fasc[c][0], rgb_name.get(fasc[c][1], "")]
                        return rgb_hex[fasc[c][1]], next((n for n in names if n), "")
        return None, ""

    # placed copies: walk the assembly tree from its tops
    children: dict[int, list] = {}
    related: set = set()
    occ_of_pds: dict[int, int] = {}            # a placement's PRODUCT_DEFINITION_SHAPE -> its occurrence
    for occ, (parent, child) in nauo.items():
        children.setdefault(parent, []).append(child)
        related.add(child)
    for p, d in pds.items():
        if d in nauo:
            occ_of_pds[p] = d
    parents_of: dict[int, list] = {}            # PD -> the PD of each occurrence it is placed in (one per placement)
    for occ, (par, ch) in nauo.items():
        parents_of.setdefault(ch, []).append(par)
    memo: dict[int, int] = {}

    def placed(pd: int) -> int:
        """How many times a product definition is placed in the whole tree (a top counts once)."""
        stack, visiting = [pd], set()
        while stack:
            node = stack[-1]
            if node in memo:
                stack.pop()
                continue
            visiting.add(node)
            todo = [p for p in parents_of.get(node, ()) if p not in memo and p not in visiting]
            if todo:
                stack.extend(todo)
                continue
            ps = parents_of.get(node)
            memo[node] = sum(memo.get(p, 1) for p in ps) if ps else 1
            visiting.discard(node)
            stack.pop()
        return memo[pd]

    body: dict[int, dict] = {}
    body_faces: dict[int, dict] = {}           # PD -> {colour of a body: that body's faces} (task 0759)
    appearance: dict[int, dict] = {}
    faces: dict[int, dict] = {}
    face_names: dict[int, dict] = {}
    occurrences: dict[str, int] = {}
    occ_materials: dict[str, dict] = {}        # colour on an occurrence -> {the placed part's material: copies}
    overridden: dict[int, int] = {}            # PD -> copies whose occurrence colour replaces the body colour
    occ_colour: dict[int, str] = {}            # occurrence -> the colour set on it in the assembly (the first one)
    pds_of_rep: dict[int, int] = {}            # representation -> its PRODUCT_DEFINITION_SHAPE (the first)
    for p, rep in rep_of_pds:
        pds_of_rep.setdefault(rep, p)
    for assignments, item, over in styled:
        hexv = name = None
        ctx = None
        for a in assignments:
            hexv, name = style_of(a)
            ctx = psa_context.get(a)
            if hexv:
                break
        if not hexv:
            continue
        if ctx is not None:                    # a colour set on an occurrence (an override in the assembly)
            pds_ref = pds_of_rep.get(ctx)
            occ = occ_of_pds.get(pds_ref) if pds_ref is not None else None
            if occ is not None:
                occ_colour.setdefault(occ, hexv)       # (a writer may repeat it)
                continue
        pd = pd_of_item.get(item)
        if pd is not None:
            body.setdefault(pd, {})
            body[pd][hexv] = body[pd].get(hexv, 0) + 1
            if item in solid_shells:                   # task 0759: how many faces this body's colour covers
                n_f = sum(len(shell_faces.get(sh, ())) for sh in solid_shells[item])
                got = body_faces.setdefault(pd, {})
                got[hexv] = got.get(hexv, 0) + n_f
            if name:
                appearance.setdefault(pd, {})[name] = appearance.get(pd, {}).get(name, 0) + 1
            continue
        pd = face_pd.get(item)
        if pd is not None:
            faces.setdefault(pd, {})
            faces[pd][hexv] = faces[pd].get(hexv, 0) + 1
            if name:
                face_names.setdefault(pd, {})[hexv] = name
            continue
        # styled, but on nothing this scan can place (a face of an oriented shell, a void …): left out

    if occ_colour:
        # every placed part under an occurrence with a colour takes it, the outermost one first – a welding part
        # painted in its welding assembly paints every part inside (as the STEP reader reads it, task 0340)
        kids: dict[int, list] = {}
        for occ, (par, ch) in nauo.items():
            kids.setdefault(par, []).append((occ, ch))
        stack = [(pd, "", 0) for pd in pdef if pd not in related]
        painted: dict[tuple, int] = {}
        steps = 0
        while stack and steps < 2_000_000:
            pd, colour, depth = stack.pop()
            steps += 1
            if pd in kids:
                if depth < 64:
                    stack.extend((ch, colour or occ_colour.get(occ, ""), depth + 1) for occ, ch in kids[pd])
            elif colour:
                painted[(pd, colour)] = painted.get((pd, colour), 0) + 1
        for (pd, hexv), k in painted.items():
            occurrences[hexv] = occurrences.get(hexv, 0) + k
            overridden[pd] = overridden.get(pd, 0) + k
            mat = materials.get(pd, "")
            if mat:
                got = occ_materials.setdefault(hexv, {})
                got[mat] = got.get(mat, 0) + k

    item_pds = set(pd_of_item.values())
    solids: dict[int, int] = {}                # PD -> its bodies: a part of several bodies (a multi-body part, an
    true_solids: dict[int, int] = {}           # Inventor weldment's "Welds") – task 0759: each body's colour on its
    surfaced: set = set()                      # own faces, as the STEP reader now reads it
    for solid in solid_shells:
        pd = pd_of_item.get(solid)
        if pd is not None:
            solids[pd] = solids.get(pd, 0) + 1
            if solid in surface_models:
                surfaced.add(pd)
            else:
                true_solids[pd] = true_solids.get(pd, 0) + 1

    def bodies_of(pd) -> int:
        """Task 0760: the bodies a split would make, as the reader counts them – each solid, and the loose surfaces
        together as one more (a part of surfaces only is one body)."""
        n = true_solids.get(pd, 0)
        return n + 1 if n and pd in surfaced else n
    parts = []
    for pd in pdef:
        if pd in children:                     # an assembly
            continue
        if pd not in body and pd not in faces and pd not in materials and pd not in item_pds:
            continue
        n = placed(pd)
        part_faces = dict(faces.get(pd, {}))
        if solids.get(pd, 0) > 1 and body_faces.get(pd):
            bf = body_faces[pd]                # the colour of the most faces is the part's, the others its faces'
            colour = max(bf.items(), key=lambda kv: kv[1])[0]
            for hexv, k in bf.items():
                if hexv != colour:
                    part_faces[hexv] = part_faces.get(hexv, 0) + k
        else:
            colour = max(body[pd].items(), key=lambda kv: kv[1])[0] if pd in body and solids.get(pd, 0) <= 1 else ""
        if not colour and part_faces:          # no body colour: the face colour most faces have (as the reader)
            colour = max(part_faces.items(), key=lambda kv: kv[1])[0]
        app = max(appearance[pd].items(), key=lambda kv: kv[1])[0] if pd in appearance else ""
        parts.append({"name": name_of_pd(pd), "count": max(0, n - overridden.get(pd, 0)), "copies": n,
                      "colour": colour, "material": materials.get(pd, ""), "appearance": app,
                      "faces": part_faces, "face_names": face_names.get(pd, {}), "bodies": bodies_of(pd)})
    return {"parts": parts, "occurrences": occurrences, "occurrence_materials": occ_materials,
            "tree": assembly_tree(pdef, nauo, nauo_name, name_of_pd),
            "system": originating_system(text[:20000]),
            "schema": (_SCHEMA.search(text[:20000]) or [None, ""])[1]}


TREE_ROWS = 50_000          # rows of the sub-assembly tree at most (a model with more is shown in part)


def assembly_tree(pdef: dict, nauo: dict, nauo_name: dict, name_of_pd, limit: int = TREE_ROWS) -> list:
    """The sub-assemblies of the file as the STEP reader places them (task 0342): one row per placed sub-assembly,
    depth first in the file's order – [uid, name, depth, placed parts inside, row of its parent (-1: a top row)].

    The uid is the reader's (``step_reader.add_node``): the path of names from the top, each with its number among
    siblings of that name ("TOPSIDE#1/DECK 1#1/STAIRS#2"), so a sub-assembly unticked in the import settings is found
    again while the file is read. A single top assembly is not a row (unticking it would leave nothing); its
    children are the top rows. Leaf parts are counted, never listed."""
    kids: dict[int, list] = {}
    related = set()
    for occ in sorted(nauo):                  # the file's order of the occurrences
        par, ch = nauo[occ]
        kids.setdefault(par, []).append((occ, ch))
        related.add(ch)
    parts_in: dict[int, int] = {}

    def count(pd: int) -> int:                # placed leaf parts under a product definition (shared ones once each)
        stack = [(pd, False)]
        while stack:
            node, done = stack.pop()
            if node in parts_in:
                continue
            if node not in kids:
                parts_in[node] = 1
                continue
            if done:
                parts_in[node] = sum(parts_in.get(ch, 0) for _o, ch in kids[node])
                continue
            stack.append((node, True))
            stack.extend((ch, False) for _o, ch in kids[node] if ch not in parts_in and ch != node)
        return parts_in.get(pd, 0)

    tops = [pd for pd in pdef if pd not in related]
    rows: list = []
    top_counts: dict = {}
    order = []
    for pd in tops:                           # numbers among siblings follow the file's order, not the stack's
        name = name_of_pd(pd) or "Unnamed"
        top_counts[name] = top_counts.get(name, 0) + 1
        order.append(f"{name}#{top_counts[name]}")
    single = len(tops) == 1 and tops[0] in kids
    walk = [(pd, uid, 0, -1) for pd, uid in zip(tops, order)][::-1]
    steps = 0
    while walk and len(rows) < limit and steps < 5_000_000:
        pd, uid, depth, parent_row = walk.pop()
        steps += 1
        if pd not in kids:
            continue
        row = parent_row
        if not (single and depth == 0):
            row = len(rows)
            rows.append([uid, uid.rsplit("/", 1)[-1].rsplit("#", 1)[0], depth - (1 if single else 0), count(pd),
                         parent_row])
        counts: dict = {}
        children = []
        for occ, ch in kids[pd]:
            name = name_of_pd(ch) or nauo_name.get(occ, "") or "Unnamed"
            counts[name] = counts.get(name, 0) + 1
            children.append((ch, f"{uid}/{name}#{counts[name]}", depth + 1, row))
        if depth < 64:
            walk.extend(reversed(children))
    return rows


def originating_system(head: str) -> str:
    """The program that wrote the file (FILE_NAME's originating_system: "Autodesk Inventor 2027", "Autodesk
    Translation Framework v15.15.0.0" = Fusion …), '' when the header does not say."""
    m = _FILE_NAME.search(head)
    if not m:
        return ""
    strings = re.findall(r"'((?:[^']|'')*)'", _COMMENT.sub("", m.group(1)))
    return decode(strings[-2]) if len(strings) >= 2 else ""


if __name__ == "__main__":                     # task 0340: the pre-scan of a big file, in a helper process
    import json
    if len(sys.argv) == 3 and sys.argv[1] == "--scan":
        try:
            result = scan(sys.argv[2])
        except Exception as exc:               # noqa: BLE001 – the window says the file could not be read
            result = {"error": f"{type(exc).__name__}: {exc}"}
        sys.stdout.write(json.dumps(result))
        sys.stdout.flush()
