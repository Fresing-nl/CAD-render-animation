"""Standard kinds, colours and sizes on hoses, cables and drag chains (task 0243). The tables: core/flex_kinds.py.

An item is a hose or drag chain of ``scene.fresing.flex`` (FRFlex, blender/flex.py) or a cable of
``scene.fresing.cables`` (FRCable, blender/paths.py). Its kind is ``hose_kind`` / ``chain_kind`` / ``cable_kind``
("NONE" = as before 0243: the CAD part's look, the numbers as typed), its colour ``kind_colour`` and its size
``size_id`` ("" = Custom), both ids of the kind's lists.

* **A kind** puts the part into the material group of its kind and colour ("Pneumatic tube, blue"; the offshore
  cable and the wire rope keep the groups of the cable looks, "Power cables", "Wire ropes" …), made with the kind's
  material when the group is new – one shared material per kind and colour, which 3 Looks, the web export and the
  render queue treat as any other group. Going back to "NONE" puts the part back where it was (``WAS``). A hose kind
  with a pattern writes ``fr_cable_look`` on the part (blender/cable_looks.py reads it with the tube's ``fr_cable``).
* **A size** writes the numbers at once (diameter + smallest bend; a chain's width, height, link length, the nearest
  of its bend radii and as many links as keep its length) and works the item out once. A number changed by hand
  sets the size to Custom (``edited``).
"""

from __future__ import annotations

import bpy

from ..core import flex_kinds as K
from ..core import units as _units

WAS = "fr_kind_group_was"            # on an FRFlex item: the manual group its part had before a kind was picked
PATTERN = "fr_cable_look"            # = cable_looks.LOOK
_ITEMS: dict = {}                    # enum items are kept alive here (Blender needs the strings to stay)


def is_cable(item) -> bool:
    return hasattr(item, "cable_kind")


def family(item) -> str:
    if is_cable(item):
        return "cable"
    return "chain" if item.kind == "CHAIN" else "hose"


def kind_id(item) -> str:
    if is_cable(item):
        k = item.cable_kind
    elif item.kind == "CHAIN":
        k = item.chain_kind
    else:
        k = item.hose_kind
    return "" if k == "NONE" else k


def can_size(item) -> bool:
    """A chain of CAD links keeps its links' own shape and pitch: no kind or size for it."""
    return is_cable(item) or item.kind != "CHAIN" or bool(item.made_links)


# ---- the two drop-downs whose lists depend on the kind -------------------------------------------------------------

def colour_items(item, _context=None):
    k = K.get(kind_id(item))
    key = ("colour", k.id if k else "")
    if key not in _ITEMS:
        _ITEMS[key] = ([(c.id, c.label, f"{k.label}, {c.label.lower()}", "", i)
                        for i, c in enumerate(k.colours)] if k else [("NONE", "–", "Pick a kind first", "", 0)])
    return _ITEMS[key]


def colour_get(item) -> int:
    k = K.get(kind_id(item))
    if k is None:
        return 0
    ids = [c.id for c in k.colours]
    return ids.index(item.kind_colour) if item.kind_colour in ids else 0


def colour_set(item, value: int) -> None:
    k = K.get(kind_id(item))
    if k is None or not 0 <= value < len(k.colours):
        return
    item.kind_colour = k.colours[value].id
    scene = _scene()
    if scene is not None:
        apply_look(scene, item)


CAD_NUMBER = 999                     # the enum number of "As measured in the CAD file" (task 0376 row D)


def cad_rope(item) -> bool:
    """Task 0376 row D: a cable read from a CAD part whose measured Ø its kind keeps (a wire rope within the
    table's range): its sizes start with "As measured in the CAD file"."""
    return (is_cable(item) and not item.drawn and K.keeps_cad_diameter(kind_id(item), float(item.cad_diameter)))


def size_items(item, _context=None):
    k = K.get(kind_id(item))
    cad = cad_rope(item)
    key = ("size", k.id if k else "", cad)
    if key not in _ITEMS:
        rows = [("CUSTOM", "Custom", "Your own numbers: type them below", "", 0)]
        if k:
            rows = [(s.id, s.label, s.note or s.label, "", i + 1) for i, s in enumerate(k.sizes)] + rows
        if cad:
            rows = [(K.CAD_SIZE, "As measured in the CAD file", "The diameter the CAD part has; the smallest bend "
                     "follows the rope rule (sheave at least 20 x the rope's diameter)", "", CAD_NUMBER)] + rows
        _ITEMS[key] = rows
    return _ITEMS[key]


def size_get(item) -> int:
    k = K.get(kind_id(item))
    if k is None or not item.size_id:
        return 0
    if item.size_id == K.CAD_SIZE and cad_rope(item):
        return CAD_NUMBER
    ids = [s.id for s in k.sizes]
    return ids.index(item.size_id) + 1 if item.size_id in ids else 0


def size_set(item, value: int) -> None:
    k = K.get(kind_id(item))
    scene = _scene()
    if k is not None and value == CAD_NUMBER and cad_rope(item):
        pick_cad(scene, item)
        return
    if k is None or value <= 0 or value > len(k.sizes):
        item.size_id = ""
        return
    pick_size(scene, item, k.sizes[value - 1].id)


def pick_cad(scene, item) -> None:
    """Task 0376 row D: the CAD rope's measured Ø and the bend the kind's rule gives it."""
    d = float(item.cad_diameter)
    _raw(item, "diameter", d)
    _raw(item, "mbr", K.cad_bend(kind_id(item), d))
    item.size_id = K.CAD_SIZE
    _changed(scene, item)


def _scene():
    try:
        return bpy.context.scene
    except AttributeError:
        return None


# ---- picks ---------------------------------------------------------------------------------------------------

def _raw(item, name: str, value) -> None:
    """Set a setting without its update callback (the item is worked out once afterwards)."""
    item[name] = value


def kind_changed(scene, item) -> None:
    """A kind was picked: the colour the item had when the new kind has it too, else the kind's first; the standard
    size nearest the item's numbers; its look and its numbers."""
    k = K.get(kind_id(item))
    if k is None:
        item.size_id = ""
        apply_look(scene, item)
        return
    if item.kind_colour not in [c.id for c in k.colours]:
        item.kind_colour = k.colours[0].id
    if not is_cable(item) and item.kind == "HOSE":
        if k.stiffness >= 0.0:
            _raw(item, "stiffness", k.stiffness)
        if k.sag >= 0.0:
            _raw(item, "sag", k.sag)
    if cad_rope(item):                          # task 0376 row D: the rope keeps its measured Ø
        apply_look(scene, item)
        pick_cad(scene, item)
        return
    if can_size(item):
        sz = K.nearest_size(k.id, od=float(item.diameter),
                            width=float(item.width) if family(item) == "chain" else 0.0)
        if sz is not None:
            pick_size(scene, item, sz.id, look=True)
            return
    apply_look(scene, item)
    _changed(scene, item)


def pick_size(scene, item, size_id: str, look: bool = False) -> None:
    """Write a standard size's numbers into the item and work it out once."""
    k = K.get(kind_id(item))
    sz = K.size(k.id, size_id) if k else None
    if sz is None or not can_size(item):
        item.size_id = ""
        return
    fam = family(item)
    if fam == "chain":
        old_len = float(item.pitch) * int(item.count)
        _raw(item, "width", sz.width)
        _raw(item, "height", sz.height)
        _raw(item, "pitch", sz.pitch)
        r = float(item.radius)
        _raw(item, "radius", K.nearest_radius(sz, r, at_most=r if item.drawn else 0.0))
        if item.made_links and old_len > 0.0:
            _raw(item, "count", max(2, int(round(old_len / sz.pitch))))
    elif fam == "cable":
        _raw(item, "diameter", sz.od)
        _raw(item, "mbr", sz.bend)
    else:
        _raw(item, "diameter", sz.od)
        _raw(item, "min_radius", sz.bend)
    item.size_id = sz.id
    if look:
        apply_look(scene, item)
    _changed(scene, item)


def edited(item) -> None:
    """A number of the size was changed by hand: the size is Custom now (``_kind_busy`` while a pick writes)."""
    if item.size_id and not item.get("_kind_busy"):
        item.size_id = ""


def _changed(scene, item) -> None:
    if scene is None:
        return
    if is_cable(item):
        from . import paths
        paths.changed(scene, item)
    else:
        from . import flex
        if item.kind == "HOSE" and item.drawn and item.cad_length > 0.0 and \
                abs(item.length - item.cad_length) <= 1e-6 * max(item.cad_length, 1.0):
            flex.default_size(scene, item)      # a drawn hose at its length as drawn: worked out for the new bend
        else:
            flex.changed(scene, item)
        if family(item) == "hose":
            _pattern(scene, item)


# ---- the look --------------------------------------------------------------------------------------------------

def cable_group(item):
    """(group name, material id, colour text) a cable's kind and colour put it in; None = the look's own group."""
    k = K.get(kind_id(item))
    if k is None:
        return None
    c = K.colour(k.id, item.kind_colour)
    return K.group_name(k.id, c.id), c.material, c.text


def apply_look(scene, item) -> None:
    """The item's part into the group of its kind and colour (or back where it was), the hose pattern written."""
    if scene is None:
        return
    if is_cable(item):
        k = K.get(kind_id(item))
        from . import paths
        if k is not None:
            c = K.colour(k.id, item.kind_colour)
            want = c.look or "PLAIN"
            if item.look != want:
                item["_busy"] = True
                try:
                    item.look = want
                finally:
                    del item["_busy"]
        paths.changed(scene, item)              # writes the look's numbers and the group (paths._group)
        return
    part = item.part
    if part is None:
        return
    k = K.get(kind_id(item)) if can_size(item) else None
    from . import logic
    s = scene.fresing
    cur = part.get("fr_group_manual", "") or ""
    if k is not None:
        c = K.colour(k.id, item.kind_colour)
        want = K.group_name(k.id, c.id)
        if cur != want:
            if WAS not in item:
                item[WAS] = cur
            new = s.groups.get(want) is None
            part["fr_group_manual"] = want
            g = logic.ensure_group(s, want)
            if new:
                g.material = c.material
                if c.text:
                    g.color = c.text
            logic.apply_rules(scene)
            logic.refresh_group_materials(scene)
    elif WAS in item:
        was = item[WAS]
        del item[WAS]
        if cur in _kind_groups():          # the user put it elsewhere since: it stays
            if was:
                part["fr_group_manual"] = was
            elif "fr_group_manual" in part:
                del part["fr_group_manual"]
            logic.apply_rules(scene)
            logic.refresh_group_materials(scene)
    _pattern(scene, item)


# ---- task 0376 row C: the ID band of a hydraulic hose -------------------------------------------------------------

def has_band(item) -> bool:
    """Its kind has an ID band to pick (a hydraulic hose)."""
    return not is_cable(item) and item.kind == "HOSE" and kind_id(item) in K.BAND_KINDS


def band_hint(item) -> str:
    """Hunt 10 F12 (task 0426): a CAD hose named like a hydraulic hose that is still 'as in the CAD file' – where the ID
    band comes from. Empty for everything else."""
    if is_cable(item) or item.kind != "HOSE" or kind_id(item):
        return ""
    name = (item.name + " " + (item.part.get("fr_name", "") if item.part is not None else "")).lower()
    return "Pick Kind: Hydraulic hose to get the ID band." if "hydraulic" in name else ""


def band_changed(scene, item) -> None:
    """An ID band colour was picked: the numbers on the part."""
    _pattern(scene, item)


def _band(part, item) -> None:
    """``fr_hose_band`` on the hose part: the band's colour and width, or none."""
    from . import cable_looks, idprops
    from ..core import ral
    look = K.band_look(item.id_band, float(item.diameter), ral.srgb_to_linear) if has_band(item) else None
    if look:
        have = list(part[cable_looks.BAND_PROP]) if cable_looks.BAND_PROP in part else []
        if len(have) != 4 or any(abs(a - b) > 1e-9 for a, b in zip(have, look)):
            idprops.store_array(part, cable_looks.BAND_PROP, look)
            part.update_tag()
    elif cable_looks.BAND_PROP in part:
        del part[cable_looks.BAND_PROP]
        part.update_tag()


# ---- task 0376 row D: which sheaves a cable's smallest bend is checked on --------------------------------------------

def mbr_by_rule(item) -> bool:
    """The smallest bend is the kind's rule, not a number the user typed: a CAD rope set to a kind or its measured
    size (task 0376 row D)."""
    return not item.drawn and bool(kind_id(item)) and bool(item.size_id)


def mbr_checked(item, wheels) -> list:
    """For each wheel of a cable: is its bend checked against the cable's smallest bend? Not on a sheave the CAD
    model itself wraps the rope round (the model's own design) while the smallest bend is the kind's rule, not a
    number the user typed: a CAD rope set to a kind or its measured size. Task 0532d: the same rule for the drum or
    carousel it comes off (``lay_stations``: its inner turns are checked unless ``mbr_by_rule``)."""
    rule = mbr_by_rule(item)
    return [not (rule and float(getattr(c, "wrap_cad", -1.0)) > 1e-6) for c in wheels]


def mbr_words(item, wheel_name: str, radius: float, mm, limit: float | None = None, drum: bool = False) -> str:
    """The warning of a bend tighter than the smallest bend, saying which Ø and which sheave it checked; ``mm`` = a
    length with its unit (task 0536f: the user's Sizes unit). ``limit``
    (task 0531): a cable into the sea without a typed MBR is checked against 10 x Ø – in metres, said as such. Task
    0768: a wire rope without a typed MBR is checked by its D/d rule – said as D/d (``drum``: its drum, 18)."""
    from . import paths_sea
    if limit is not None and not float(item.mbr) > 0.0:
        from ..core import offshore_units as U
        if paths_sea.wire_rope(item):
            d = float(item.diameter)
            got = 2.0 * float(radius) / d if d > 0.0 else 0.0
            need = K.ROPE_DRUM_RATIO if drum else K.ROPE_SHEAVE_RATIO
            what = "drum" if drum else "sheave"
            return (f"bends tighter than its smallest bend at '{wheel_name}': {what} D/d {got:.1f} – a wire rope asks "
                    f"at least D/d {need:.0f} on a {what} ({paths_sea.ROPE_MARK}, {K.ROPE_RULE}: type the data "
                    "sheet's in Min. bend)")
        from ..core.catenary import MBR_DIAMETERS
        return (f"bends tighter than its smallest bend at '{wheel_name}': {U.show('bend', radius)} – MBR "
                f"{U.show('bend', limit)} ({MBR_DIAMETERS:.0f} × Ø, from the diameter: type the data sheet's in "
                "Min. bend)")
    text = f"bends tighter than its smallest bend (MBR {mm(item.mbr)}) at '{wheel_name}': {mm(radius)}"
    if kind_id(item) == "ROPE":
        text += f" ({K.sheave_words(float(item.diameter), radius)}; the rule asks at least {K.ROPE_SHEAVE_RATIO:.0f})"
    return text


def _kind_groups() -> set:
    return {K.group_name(k.id, c.id) for k in K.KINDS for c in k.colours}


def _pattern(scene, item) -> None:
    """A hose kind with a pattern: ``fr_cable_look`` on the part from its diameter; else none."""
    from . import idprops
    part = item.part
    if part is None or is_cable(item):
        return
    k = K.get(kind_id(item)) if item.kind == "HOSE" else None
    look = K.pattern_look(k.id, float(item.diameter)) if k is not None else None
    try:
        if item.kind == "HOSE":
            _band(part, item)
        if look:
            have = list(part[PATTERN]) if PATTERN in part else []
            if len(have) != 4 or any(abs(a - b) > 1e-9 for a, b in zip(have, look)):
                idprops.store_array(part, PATTERN, look)
                part.update_tag()
        elif PATTERN in part and part.get(WAS + "_pattern"):
            del part[PATTERN]
            part.update_tag()
        if look:
            part[WAS + "_pattern"] = True
        elif WAS + "_pattern" in part:
            del part[WAS + "_pattern"]
    except ReferenceError:
        pass


def summary(item) -> str:
    """'Pneumatic tube, blue, 8 x 5 mm' for a status line ('' with no kind)."""
    k = K.get(kind_id(item))
    if k is None:
        return ""
    c = K.colour(k.id, item.kind_colour)
    sz = K.size(k.id, item.size_id)
    if item.size_id == K.CAD_SIZE:
        return f"{k.label}, {c.label.lower()}, Ø {_units.show(float(item.diameter), 'size', mdec=1)} as in the CAD file"
    return f"{k.label}, {c.label.lower()}, {sz.label if sz else 'custom size'}"
