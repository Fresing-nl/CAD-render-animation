"""The words an AI and the user say for walls, roofs, styles and kinds of a building in a real place, and what today's plain
houses can wear of them (task 1021a). The words are those of 1018's buildings (``core/building_styles``): a look is
``"<family> <colour> <more>"``, "brick red", "render_smooth #d9a441". ``to_workshop`` gives the Workshop's nearest material and
whether it is the same; ``from_workshop`` says in these words what a wall or roof wears now. No Blender.
"""

from __future__ import annotations

import re
from functools import lru_cache

COLOURS = {"red": "#8f4232", "brown": "#5e4334", "dark": "#3a3532", "yellow": "#c9a767", "white": "#eeece4", "cream": "#e6dcc2",
           "grey": "#8d8c88", "black": "#26262a", "oak": "#9a7748", "green": "#4f6b4c", "blue": "#4a6785", "orange": "#c0703c"}
COLOUR = re.compile(r"(" + "|".join(COLOURS) + r"|#[0-9a-fA-F]{6})")
WALLS = {   # family -> (words, the workshop's look, does it look the same)
    "brick": ("brick", "brick", True), "render_smooth": ("smooth render", "plaster", True),
    "render_rough": ("rough render", "plaster", False), "limewash": ("limewash", "brick_white", False),
    "stone_ashlar": ("cut stone", "cast_concrete", False), "stone_rubble": ("rough stone", "cast_concrete", False),
    "half_timber": ("timber frame", "plaster", False), "boards_upright": ("upright boards", "timber", True),
    "boards_lying": ("lying boards", "larch", True), "shingles": ("shingles", "timber", False),
    "wall_tiles": ("wall tiles", "brick", False), "curtain_wall": ("glass front", "cassette", False),
    "concrete": ("concrete", "cast_concrete", True), "concrete_panel": ("concrete panels", "concrete_panel", True),
    "block": ("painted blocks", "block", True), "sheet": ("sheet metal", "trapezoid", True),
    "sandwich": ("sandwich panels", "sandwich", True)}
ROOFS = {
    "tiles_pan": ("pan tiles", "roof_tiles", True), "tiles_barrel": ("barrel tiles", "roof_tiles", False),
    "tiles_flat": ("flat tiles", "roof_tiles", False), "tiles_interlock": ("interlocking tiles", "roof_tiles", True),
    "tiles_concrete": ("concrete tiles", "roof_tiles", True), "slate": ("slate", "roof_tiles", False), "reed": ("reed", "roof_tiles", False),
    "sheet_seam": ("standing seam", "standing_seam", True), "sheet": ("sheet metal", "trapezoid", True),
    "fibre_cement": ("fibre cement", "fibre_cement", True), "shingles": ("shingles", "bitumen", False),
    "bitumen": ("bitumen", "bitumen", True), "gravel": ("gravel", "bitumen", False), "green_roof": ("green roof", "roof_green", True),
    "glass": ("glass", "roof_sandwich", False), "sandwich": ("sandwich panels", "roof_sandwich", True)}
USUAL = {"slate": "dark", "reed": "brown", "tiles_pan": "red", "tiles_barrel": "orange", "tiles_flat": "red", "tiles_interlock": "red",
         "tiles_concrete": "grey"}
SLOPED_ONLY = ("tiles_pan", "tiles_barrel", "tiles_flat", "tiles_interlock", "tiles_concrete", "slate", "reed", "shingles")
FLAT_ONLY = ("gravel",)
KINDS = ("detached", "semi", "row", "flats", "gallery", "tower", "block", "shop", "hotel", "petrol", "office", "industry", "carpark",
         "church", "school", "station", "farm", "barn", "silo")
KIND_WORDS = {"detached": "detached house", "semi": "semi-detached house", "row": "terraced house", "flats": "block of flats",
              "gallery": "gallery flats", "tower": "tower block", "block": "city block", "shop": "shop with homes above",
              "hotel": "hotel", "petrol": "petrol station", "office": "office", "industry": "works or warehouse", "carpark": "car park",
              "church": "church", "school": "school", "station": "station", "farm": "farm", "barn": "barn", "silo": "silo"}
STYLES = ("gb_thirties", "it_old_town", "nl_thirties")      # 1018a's first ones; ``styles`` asks its folder when it is there
ROOF_SHAPES = ("flat", "gable", "hip", "halfhip", "mansard", "gambrel", "mono", "spire", "barrel")
ROOF_WORDS = {"flat": "flat", "gable": "gable", "hip": "hipped", "halfhip": "half-hipped", "mansard": "mansard", "gambrel": "gambrel",
              "mono": "mono-pitch", "spire": "spire", "barrel": "barrel"}
# 1018's roof -> (the workshop's, the same shape)
ROOF_AS = {"flat": ("flat", True), "gable": ("pitched", True), "hip": ("hipped", True), "halfhip": ("hipped", False),
           "mansard": ("pitched", False), "gambrel": ("pitched", False), "mono": ("mono", True), "spire": ("hipped", False),
           "barrel": ("barrel", True)}
CARE = ("new", "lived in", "old", "run down", "renovated")


@lru_cache(1)
def _styles_module():
    try:
        from . import building_styles
        return building_styles if hasattr(building_styles, "ids") else None
    except ImportError:
        return None


def styles() -> tuple:
    st = _styles_module()
    return tuple(st.ids()) if st is not None else STYLES


def fitting(kind: str = "", country: str = "", year: int = 0) -> list:
    """The styles that fit a kind of building there, the best first (all of them while 1018's files are not in)."""
    st = _styles_module()
    if st is None:
        return list(STYLES)
    try:
        return [i for i, _share in st.fitting(kind, country, int(year or 0))]
    except (TypeError, ValueError, KeyError):
        return list(styles())


def kinds() -> tuple:
    try:
        from . import building_kinds
        return tuple(k for k in building_kinds.kinds()) if hasattr(building_kinds, "kinds") else tuple(building_kinds.KINDS)
    except ImportError:
        return KINDS


def care_words() -> tuple:
    try:
        from . import building
        return tuple(building.CARE)
    except (ImportError, AttributeError):
        return CARE


def families(field: str) -> tuple:
    st = _styles_module()
    if st is not None:
        return tuple(st.WALL_LOOKS if field == "walls" else st.ROOF_LOOKS)
    return tuple(WALLS if field == "walls" else ROOFS)


def problem(field: str, look) -> str:
    """What is wrong with a look for ``field`` ("walls" | "roof_look"); "" = nothing."""
    known = families(field)
    what = "wall" if field == "walls" else "roof"
    if not isinstance(look, str) or not look.strip() or len(look) > 60:
        return f"A {what} look is a word from the list and a colour, such as '{'brick red' if what == 'wall' else 'tiles_pan red'}'"
    w = look.split()
    if w[0] not in known:
        return f"There is no {what} look '{w[0]}': it is one of {', '.join(known)}"
    if len(w) > 1 and not COLOUR.fullmatch(w[1]):
        return f"'{w[1]}' is no colour here: {', '.join(COLOURS)}, or #rrggbb"
    if len(w) > 3 or any(not re.fullmatch(r"[a-z0-9_]{1,24}", q) for q in w[2:]):
        return "After the colour comes at most one more small word"
    return ""


def words(look: str) -> str:
    """"brick red" -> "red brick"; for a card and a sentence."""
    w = (look or "").split()
    if not w:
        return "nothing known"
    name = (WALLS.get(w[0]) or ROOFS.get(w[0]) or (w[0].replace("_", " "),))[0]
    return f"{w[1]} {name}" if len(w) > 1 and not w[1].startswith("#") else f"{name} {w[1]}" if len(w) > 1 else name


def to_workshop(field: str, look: str) -> tuple:
    """(the workshop's material, is it the same look) – never fails: a family it does not know gives the nearest."""
    w = (look or "").split()
    if not w:
        return "", True
    table = WALLS if field == "walls" else ROOFS
    _words, own, same = table.get(w[0], ("", "plaster" if field == "walls" else "roof_tiles", False))
    colour = w[1] if len(w) > 1 else USUAL.get(w[0], "")
    if own == "brick":
        from .workshop_looks import BRICK_TONES
        if colour in BRICK_TONES or not colour:
            return f"brick {colour or 'red'}", same
        return f"brick_painted {COLOURS.get(colour, colour)}", same
    if own == "brick_white":
        return "brick_white" if colour in ("", "white") else f"plaster {COLOURS.get(colour, colour)}", False
    if own in ("roof_green",):
        return own, same
    if own == "roof_tiles" and colour == "red" or not colour:
        return own, same
    return f"{own} {COLOURS.get(colour, colour)}", same


_BACK = {"brick": "brick", "plaster": "render_smooth", "brick_white": "limewash", "brick_painted": "brick", "timber": "boards_upright",
         "larch": "boards_lying", "concrete_panel": "concrete_panel", "cast_concrete": "concrete", "block": "block",
         "trapezoid": "sheet", "corrugated": "sheet", "sandwich": "sandwich", "cassette": "curtain_wall", "cassette_mix": "curtain_wall",
         "perforated": "sheet", "standing_seam": "sheet", "steel_rails": "sheet", "liner": "sandwich"}
_BACK_ROOF = {"roof_tiles": "tiles_pan", "bitumen": "bitumen", "trapezoid": "sheet", "corrugated": "sheet", "standing_seam": "sheet_seam",
              "fibre_cement": "fibre_cement", "roof_green": "green_roof", "roof_sandwich": "sandwich", "roof_solar": "sheet"}
_USUAL = {"plaster": "white", "brick_white": "white", "roof_tiles": "red", "bitumen": "black", "timber": "dark", "larch": "oak"}


def nearest_colour(rgb) -> str:
    def far(name):
        h = COLOURS[name]
        return sum((int(h[1 + 2 * k:3 + 2 * k], 16) / 255 - rgb[k]) ** 2 for k in range(3))
    return min(COLOURS, key=far)


@lru_cache(4096)
def from_workshop(field: str, material: str, eaves: float = 6.0, roof: str = "flat") -> str:
    """What a wall or roof wears now, in 1018's words ("" for none that has one)."""
    from . import workshop_looks as WL
    choice = material or WL.default_choice("wall" if field == "walls" else "roof", eaves, roof)
    head, rest = WL.parse(choice)
    fam = (_BACK if field == "walls" else _BACK_ROOF).get(head, "")
    if not fam:
        return ""
    if head == "brick":
        return f"brick {rest if rest in COLOURS else 'red'}"
    if not rest and head in _USUAL:
        return f"{fam} {_USUAL[head]}"
    look = WL.LOOK.get(head)
    rgb = WL.colour_of(rest, look) if look is not None else None
    return f"{fam} {nearest_colour(rgb)}" if rgb is not None else fam
