"""From a style's words to 1018b's looks (task 1018c): ``"tiles_barrel red"`` -> ("roof", "tiles_mission #a65a3a").

A face carries (field, word); ``choice`` gives the field and the choice ``blender/building_looks.material`` takes. Colours go
over as ``#rrggbb``, so this module needs nothing of 1018b's. Fields only the drawing knows – ``cloth plant panel dark grid`` –
are made in ``blender/buildings.py``.
"""

from __future__ import annotations

from functools import lru_cache

OWN = ("cloth", "plant", "panel", "dark", "grid", "run")

BRICK = {"red": "#8c4c39", "orange": "#a65f3f", "brown": "#5c3e34", "dark": "#403835", "yellow": "#b89a68", "grey": "#85817a", "white": "#cdc8bd",
         "cream": "#c9b68f", "black": "#2f2b2a"}
CLAY = {"red": "#9a4a30", "orange": "#a86343", "brown": "#6d4334", "dark": "#3a3636", "black": "#2f2e30", "yellow": "#b98d63", "grey": "#6a6662"}
BARREL = {"red": "#b06a48", "orange": "#b87a52", "brown": "#7d5340", "yellow": "#c4a077", "dark": "#6b4a3c"}
CONCRETE_TILE = {"dark": "#45474a", "grey": "#77777a", "brown": "#5b4437", "red": "#7f4536", "black": "#3a3c3f"}
SLATE = {"dark": "#474e58", "blue": "#474e58", "grey": "#5d6063", "black": "#393d43", "green": "#59635a", "brown": "#6b6157"}
WOOD = {"oak": "#8a5f38", "brown": "#5b4030", "dark": "#3d2e24", "black": "#26221f", "white": "#e9e8e2", "cream": "#ddd3b7", "red": "#7a2c20",
        "green": "#234435", "grey": "#8b8880", "yellow": "#c99a48", "blue": "#2c4a66"}
METAL = {"grey": "#8b9194", "dark": "#3a3f43", "black": "#25272a", "white": "#e3e3de", "brown": "#6a4d3a", "green": "#6f9a88", "red": "#7a2f26",
         "blue": "#35536b", "cream": "#d8d0bb"}
PLAIN = {"white": "#e6e2d8", "cream": "#dfcfa9", "yellow": "#dcc07a", "grey": "#a9a8a3", "red": "#b0654d", "brown": "#8a6a50", "dark": "#5a5856",
         "black": "#3a3938", "green": "#a7b197", "blue": "#9fb2bd", "orange": "#cf9f56", "oak": "#8a5f38"}
STONE = {"cream": "#cbbd9e", "grey": "#9a9890", "yellow": "#b59a72", "red": "#94604e", "white": "#d2ccbd", "brown": "#8f7a60", "dark": "#666a6d",
         "blue": "#666a6d"}

# family -> (1018b's look, its colours, the colour without a word)
WALL = {"brick": ("brick", BRICK, "red"), "render_smooth": ("render_smooth", PLAIN, "white"), "render_rough": ("render_rough", PLAIN, "white"),
        "limewash": ("limewash", PLAIN, "cream"), "stone_ashlar": ("stone_ashlar", STONE, "cream"), "stone_rubble": ("stone_rubble", STONE, "cream"),
        "half_timber": ("half_timber", PLAIN, "white"), "boards_upright": ("boards_up", WOOD, "brown"), "boards_lying": ("boards_lying", WOOD, "white"),
        "shingles": ("slate", {**SLATE, "brown": "#7a6350", "oak": "#8a6a4a"}, "brown"), "wall_tiles": ("tiles_plain", CLAY, "red"),
        "azulejo": ("azulejo", CLAY, "#7391aa"),
        "curtain_wall": ("curtain", METAL, "dark"), "concrete": ("concrete", STONE, "grey"), "concrete_panel": ("concrete", STONE, "grey"),
        "block": ("concrete", STONE, "grey"), "sheet": ("sheet_seam", METAL, "grey"), "sandwich": ("sheet_seam", METAL, "white")}
ROOF = {"tiles_pan": ("tiles_pan", CLAY, "red"), "tiles_barrel": ("tiles_mission", BARREL, "red"), "tiles_flat": ("tiles_plain", CLAY, "red"),
        "tiles_interlock": ("tiles_concrete", CLAY, "red"), "tiles_concrete": ("tiles_concrete", CONCRETE_TILE, "dark"), "slate": ("slate", SLATE, "dark"),
        "reed": ("reed", {"brown": "#81705a", "grey": "#77716a", "yellow": "#b08f5c"}, "brown"), "sheet_seam": ("sheet_seam", METAL, "grey"),
        "sheet": ("sheet_seam", METAL, "grey"), "fibre_cement": ("sheet_seam", {**METAL, "grey": "#8f8e88"}, "grey"),
        "shingles": ("slate", {**SLATE, "brown": "#7a6350"}, "grey"), "bitumen": ("bitumen", {"dark": "#343537", "grey": "#6c6d6c", "green": "#4c5a50"}, "dark"),
        "gravel": ("bitumen", {"grey": "#8d8a83", "dark": "#5f5d58"}, "grey"), "green_roof": ("bitumen", {"green": "#5a6a3e"}, "green"),
        "glass": ("sheet_seam", {"grey": "#9fb0b4"}, "grey"), "sandwich": ("sheet_seam", METAL, "grey")}
RIDGE = {"tiles_pan": "ridge_tiles", "tiles_mission": "ridge_tiles", "tiles_plain": "ridge_tiles", "tiles_concrete": "ridge_tiles", "slate": "ridge_metal",
         "reed": "ridge_reed", "sheet_seam": "ridge_metal", "bitumen": "ridge_metal"}
DRAWN = {"louvres": "shutter_louvre", "boards": "", "ribs": "door_garage", "panels": "door_panel"}
CLOTH = {"0": "#b23b2e", "1": "#2f5a4a", "2": "#c9a24a", "3": "#e4ddcd", "4": "#32506e"}


def _colour(words, table, standard) -> str:
    for w in words:
        if w.startswith("#"):
            return w
        if w in table:
            return table[w]
    return table.get(standard, standard)


@lru_cache(maxsize=4096)
def choice(field: str, look: str) -> tuple:
    """(field, choice) of a face: never fails, whatever the words are."""
    words = look.split()
    drawn = ""
    if words and words[0] in DRAWN:
        drawn = words.pop(0)
    family = words[0] if words else ""
    rest = words[1:]
    if field in OWN:
        return field, look
    if field == "glass":
        use = family or "home"
        return "glass", {"home": "glass_home", "work": "glass_office", "office": "glass_office", "shop": "glass_shop", "frosted": "glass_frosted",
                         "public": "glass_office", "farm": "glass_home", "store": "glass_dark", "dark": "glass_dark"}.get(use, "glass_home")
    if field == "roof" and family == "glass":
        return "glass", "glass_home"
    if field in ("roof", "ridge"):
        lid, table, std = ROOF.get(family) or (WALL.get(family) if family in WALL and WALL[family][0] == "sheet_seam" else None) or ROOF["tiles_concrete"]
        c = _colour(rest, table, std)
        return (field, f"{lid} {c}") if field == "roof" else ("ridge", RIDGE[lid] + ("" if lid in ("reed", "slate") else f" {c}"))
    if family in WALL and field in ("wall", "trim", "sill", "plinth", "gable", "ground", "base", "chimney", "frame", "gutter", "beam"):
        lid, table, std = WALL[family]
        if family == "brick":
            lid = "brick_flemish" if "flemish" in rest else "brick_english" if "english" in rest else "brick"
        return "wall", f"{lid} {_colour(rest, table, std)}"
    if field == "beam":
        return "beam", f"beam {_colour(rest, WOOD, 'dark')}"
    if family == "stone" or field in ("sill", "plinth") and family not in ("timber", "paint", "plastic", "steel", "aluminium", "zinc", "copper", "iron"):
        return "sill", f"sill_stone {_colour(rest, STONE, 'grey')}"
    if field == "shutter":
        c = _colour(rest, WOOD, "green")
        return "shutter", f"{'shutter_louvre' if drawn == 'louvres' else 'shutter_boards' if drawn == 'boards' else 'frame_timber'} {c}"
    if field == "door":
        c = _colour(rest, METAL if family in ("steel", "iron", "aluminium") else WOOD, "brown" if family == "timber" else "grey")
        if drawn:
            return "door", f"{'door_boards' if drawn == 'boards' else DRAWN[drawn]} {c}"
        return "door", f"{'frame_steel' if family in ('steel', 'iron') else 'frame_alu' if family == 'aluminium' else 'frame_timber'} {c}"
    if field == "gutter" and family in ("zinc", "copper", "steel", "aluminium", "iron", ""):
        return "gutter", f"gutter {_colour(rest, METAL, 'grey')}"
    if family == "plastic":
        return "frame", f"frame_plastic {_colour(rest, {'white': '#ecedeb', 'cream': '#e4dcc4', 'grey': '#3b4045', 'dark': '#3b4045', 'green': '#2a4538', 'brown': '#7a5333'}, 'white')}"
    if family in ("steel", "iron", "zinc", "copper"):
        return "frame", f"frame_steel {_colour(rest, METAL, 'black')}"
    if family == "aluminium":
        return "frame", f"frame_alu {_colour(rest, {**METAL, 'grey': '#a9acae'}, 'grey')}"
    return "frame", f"frame_timber {_colour(rest, WOOD, 'white')}"


def hex_of(ch: str) -> str:
    """The colour in a choice, for a plain material."""
    return next((w for w in ch.split() if w.startswith("#")), "")
