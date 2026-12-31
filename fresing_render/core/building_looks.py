"""Looks for houses and other buildings (task 1018b): which looks there are, their sizes, colours and ages.

Pure Python, no Blender – the way of ``core/workshop_looks.py`` (the workshop's looks, which stay as they are). A face
of a building carries a **choice**: ``"<look id>"`` or ``"<look id> <colour>"`` – the colour one of the look's own
**tones** (``"brick yellow"``), a RAL code or ``#rrggbb``. ``resolve`` turns it into a recipe with its numbers and a
**material key**: one Blender material per key and age, shared by every building that wears it.

**What makes two buildings with the same look differ** is not in the material: the drawing gives every face the
building's number (``HOUSE``), and the recipes work out shade, dirt, repairs and moss from it – so a street of two
hundred houses needs some twenty materials. The attributes and what they hold: ``tasks/1018/LOOKS-API.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import ral

# ----------------------------------------------------------------------------------------------------------------------
# what the drawing gives the looks (mesh attributes; blender/building_looks.py writes and reads them)
# ----------------------------------------------------------------------------------------------------------------------
HOUSE = "fr_house"          # face, vector: (the building's number 0 … 1, the height of its wall's top or the length of
                            #   its roof's slope in m, a number of the part's own 0 … 1: this door, this shutter)
DRIP = "fr_drip"            # corner, vector: (0 … 1 along the sill above, metres below it, 1 = under a sill)
PANE = "fr_pane"            # corner, vector: (metres from the window's left, metres above its foot, 0)
WINDOW = "fr_window"        # face, vector: (the window's width, its height, its number 0 … 1)
LIT = "fr_house_lit"        # scene, vector: the share of lit windows in homes, offices and shops (``lit``)

AGES = {"new": 0.08, "lived": 0.40, "old": 0.75, "rundown": 1.10}
AGE_WORDS = {"new": "New", "lived": "Lived in", "old": "Old", "rundown": "Run down"}
FIELDS = ("roof", "ridge", "wall", "beam", "frame", "sill", "shutter", "door", "glass", "gutter", "plinth")


@dataclass(frozen=True)
class Look:
    id: str
    words: str
    fits: tuple                     # which of ``FIELDS`` it may stand in
    recipe: str                     # blender/building_looks.py RECIPES
    tones: dict = field(default_factory=dict)       # colour word -> "#rrggbb"; the first is the standard
    numbers: dict = field(default_factory=dict)     # the recipe's sizes in metres
    porous: float = 0.5             # how much darker it gets in the rain (the app's wet look)
    tip: str = ""

    @property
    def colour(self) -> str:
        return next(iter(self.tones.values()), "")


CLAY = {"red": "#9a4a30", "orange": "#a86343", "brown": "#6d4334", "black": "#2f2e30", "sand": "#b98d63"}
SLATES = {"blue": "#474e58", "grey": "#5d6063", "green": "#59635a", "purple": "#54474f"}
RENDERS = {"white": "#e6e2d8", "cream": "#dfcfa9", "ochre": "#cf9f56", "terracotta": "#bd7350", "rose": "#d3a08c",
           "yellow": "#dcc07a", "grey": "#a9a8a3", "blue": "#9fb2bd", "green": "#a7b197"}
PAINT = {"white": "#e9e8e2", "cream": "#ddd3b7", "green": "#234435", "blue": "#2c4a66", "red": "#6b2320",
         "grey": "#5a6063", "black": "#222427", "brown": "#50362a"}
WOOD = {"natural": "#a37b4f", "brown": "#5b4030", "black": "#26221f", "red": "#7a2c20", "white": "#dedbd2",
        "grey": "#8b8880", "yellow": "#c99a48"}
BRASS = "#a1834a"  # Old door furniture in building_pieces.doors uses this tint in the steel slot.
METAL = {"zinc": "#8b9194", "anthracite": "#3a3f43", "copper": "#6f9a88", "aluminium": "#a8abad", "brown": "#4a3c33"}
BRICK_TONES = {"red": "#8c4c39", "orange": "#a65f3f", "brown": "#5c3e34", "yellow": "#b89a68", "grey": "#85817a",
               "dark": "#403835"}
BONDS = ("stretcher", "flemish", "english")
_BRICK = {"brick": 0.21, "course": 0.0625, "joint": 0.0115}


def _brick(bond: str, words: str, tip: str) -> Look:
    return Look("brick" if bond == "stretcher" else f"brick_{bond}", words, ("wall", "plinth", "sill"), "brick",
                BRICK_TONES, dict(_BRICK, bond=bond), 0.55, tip)


LOOKS = (
    # -- roofs --------------------------------------------------------------------------------------------------------
    Look("tiles_pan", "Pan tiles", ("roof",), "tiles_wave", CLAY,
         {"tile": 0.20, "course": 0.30, "depth": 0.040, "lift": 0.018, "shape": "pan"}, 0.45,
         "Clay pan tiles with their S-wave – the Netherlands, Flanders, north Germany, Denmark, east England."),
    Look("tiles_mission", "Barrel tiles", ("roof",), "tiles_wave",
         {"mixed": "#b87a52", "red": "#a65a3a", "sand": "#c4a077", "brown": "#7d5340"},
         {"tile": 0.23, "course": 0.36, "depth": 0.070, "lift": 0.012, "shape": "barrel", "mixed": 1.0}, 0.45,
         "Half-round clay tiles, hollow and hood in turn, every one another shade – Italy, Spain, the south of France."),
    Look("tiles_plain", "Plain tiles", ("roof", "wall"), "tiles_flat", CLAY,
         {"tile": 0.165, "course": 0.10, "gap": 0.003, "lift": 0.012, "shape": "square"}, 0.45,
         "Small flat clay tiles laid double in half bond – England, Normandy; also hung on a wall."),
    Look("azulejo", "Glazed wall tiles", ("wall",), "azulejo", {"blue": "#7391aa", "green": "#668278", "ochre": "#b58161"},
         {"tile": .14, "gap": .003}, .1, "Square Portuguese tiles with a painted rosette and a narrow grout joint."),
    Look("tiles_beaver", "Beaver-tail tiles", ("roof", "wall"), "tiles_flat", CLAY,
         {"tile": 0.18, "course": 0.155, "gap": 0.003, "lift": 0.014, "shape": "round"}, 0.45,
         "Flat clay tiles with a rounded foot, like scales – south Germany, Austria, Switzerland, Alsace."),
    Look("tiles_concrete", "Concrete tiles", ("roof",), "tiles_wave",
         {"anthracite": "#45474a", "brown": "#5b4437", "red": "#7f4536", "grey": "#77777a"},
         {"tile": 0.30, "course": 0.335, "depth": 0.026, "lift": 0.022, "shape": "double", "concrete": 1.0}, 0.5,
         "Large interlocking concrete tiles with two waves – most houses from the sixties on."),
    Look("slate", "Slate", ("roof", "wall"), "tiles_flat", SLATES,
         {"tile": 0.25, "course": 0.20, "gap": 0.004, "lift": 0.006, "shape": "square", "slate": 1.0}, 0.3,
         "Thin split slates, slightly shiny, each a touch apart – Britain, Brittany, the Ardennes, the Rhineland."),
    Look("reed", "Thatch", ("roof",), "reed", {"weathered": "#81705a", "fresh": "#b08f5c", "grey": "#77716a"}, {}, 0.5,
         "Thick reed with its cut ends down the slope – farmhouses and villas along the North Sea."),
    Look("sheet_seam", "Metal with standing seams", ("roof", "wall"), "sheet_seam", METAL,
         {"pitch": 0.53, "seam": 0.025, "width": 0.012, "length": 6.0}, 0.1,
         "Zinc, copper or coated metal in trays with upright seams – Paris roofs, the Alps, new houses."),
    Look("bitumen", "Bitumen roofing", ("roof",), "bitumen", {"dark": "#343537", "grey": "#6c6d6c", "green": "#4c5a50"},
         {"roll": 1.0, "lap": 0.10, "length": 7.5}, 0.4, "Rolls of roofing felt with their laps – flat roofs."),
    Look("ridge_tiles", "Ridge tiles", ("ridge",), "ridge", CLAY, {"length": 0.36, "joint": 0.012}, 0.45,
         "Half-round tiles on the ridge and the hips, bedded in mortar. Takes the roof's colour."),
    Look("ridge_metal", "Metal ridge and edge", ("ridge", "gutter"), "metal", METAL, {}, 0.1,
         "Folded metal on a ridge, a verge or a parapet."),
    Look("ridge_reed", "Thatch ridge", ("ridge",), "reed", {"weathered": "#6c5c48"}, {"ridge": 1.0}, 0.5,
         "The heavier cap of reed or heather on a thatched ridge."),
    # -- walls --------------------------------------------------------------------------------------------------------
    _brick("stretcher", "Brick, stretcher bond", "Only long sides, half a brick apart – cavity walls, since about 1920."),
    _brick("flemish", "Brick, Flemish bond", "Long and short sides in turn in every course – town houses before 1900."),
    _brick("english", "Brick, English bond", "A course of long sides, a course of short – solid walls of old houses, works."),
    Look("render_smooth", "Smooth render", ("wall", "plinth"), "render", RENDERS, {"grain": 0.0010}, 0.45,
         "Smooth painted render, a little uneven."),
    Look("render_rough", "Rough render", ("wall", "plinth"), "render", RENDERS, {"grain": 0.0045, "rough": 1.0}, 0.5,
         "Roughcast or scraped render: a coarse grain that catches low sun."),
    Look("limewash", "Limewash, patched", ("wall",), "limewash",
         {"ochre": "#cfa76c", "rose": "#cf9880", "white": "#e8e2d3", "terracotta": "#c07d58", "yellow": "#dcbf7d",
          "blue": "#8fadc4"}, {}, 0.55,
         "Old coloured limewash in clouds, worn to the coats and the plaster below – Italy, Spain, Greece."),
    Look("stone_rubble", "Rubble stone", ("wall", "plinth"), "rubble",
         {"honey": "#b49b72", "grey": "#8b8880", "brown": "#7d6a55", "white": "#c5beae"}, {"stone": 0.24}, 0.5,
         "Unequal field stones in wide mortar – villages in France, the Alps, Scotland, Italy."),
    Look("stone_ashlar", "Cut stone", ("wall", "plinth", "sill"), "ashlar",
         {"cream": "#cbbd9e", "grey": "#9a9890", "sand": "#b59a72", "red": "#94604e"},
         {"block": 0.70, "course": 0.32, "joint": 0.005}, 0.5,
         "Squared stone blocks with thin joints – town blocks, churches, corners and plinths."),
    Look("half_timber", "Half-timbering, drawn", ("wall",), "half_timber",
         {"white": "#e2dccb", "ochre": "#cda463", "rose": "#c99a85"},
         {"bay": 1.15, "storey": 2.7, "post": 0.17}, 0.5,
         "Dark oak posts, rails and braces with plastered fields. For a building far away; close by the beams are real "
         "and wear the beam's look."),
    Look("boards_up", "Boards, upright", ("wall", "door", "shutter"), "boards", WOOD,
         {"board": 0.16, "gap": 0.008, "length": 4.8, "upright": 1.0}, 0.55, "Upright boards with open joints."),
    Look("boards_lying", "Boards, lying", ("wall",), "boards", WOOD,
         {"board": 0.16, "gap": 0.006, "length": 4.2, "lap": 0.016}, 0.55,
         "Lapped boards laid flat, each throwing a thin shadow – Scandinavia, New England, the Zaan."),
    Look("curtain", "Curtain wall", ("wall",), "curtain", METAL,
         {"bay": 1.35, "storey": 3.5, "mullion": 0.06, "spandrel": 0.95}, 0.0,
         "Glass and panels between slim metal posts, floor after floor, with the rooms behind – offices, towers."),
    # -- the pieces ----------------------------------------------------------------------------------------------------
    Look("beam", "Oak beam", ("beam",), "wood_piece", {"dark": "#3d2e24", "natural": "#8a6a48", "black": "#231f1c",
         "grey": "#857d72", "red": "#6d2a20"}, {"rough": 1.0}, 0.5, "The posts and rails of half-timbering, roof ends."),
    Look("frame_timber", "Timber frame", ("frame", "shutter", "door"), "painted_wood", PAINT, {}, 0.2,
         "Painted wood: brush marks, on an old house cracks and bare wood at the foot."),
    Look("frame_plastic", "Plastic frame", ("frame", "gutter"), "plastic",
         {"white": "#ecedeb", "cream": "#e4dcc4", "anthracite": "#3b4045", "green": "#2a4538", "wood": "#7a5333"}, {},
         0.0, "Smooth plastic, a little shiny; yellows and gets dull."),
    Look("frame_steel", "Steel frame", ("frame", "door"), "steel",
         {"black": "#25272a", "white": "#e3e3de", "green": "#2b4539", "grey": "#5b6063"}, {}, 0.05,
         "Slim painted steel, rust at the foot of an old one."),
    Look("frame_alu", "Aluminium frame", ("frame", "door"), "alu",
         {"anthracite": "#383e42", "silver": "#a9acae", "bronze": "#54443a", "white": "#e6e7e5"}, {}, 0.0,
         "Powder-coated or anodised aluminium."),
    Look("sill_stone", "Stone sill", ("sill", "plinth"), "cast", {"blue": "#666a6d", "grey": "#96938b",
         "sand": "#b5a487"}, {}, 0.45, "Bluestone, sandstone or precast sills, steps and copings."),
    Look("concrete", "Concrete", ("plinth", "sill", "wall"), "cast", {"grey": "#96938c", "light": "#b3b0a8"},
         {"concrete": 1.0}, 0.55, "Cast concrete: plinths, balconies, lintels."),
    Look("shutter_louvre", "Louvred shutter", ("shutter",), "louvre", dict(PAINT, natural="#8f6a45"),
         {"slat": 0.045, "rail": 0.08, "stile": 0.06}, 0.2, "Slatted shutters – the Mediterranean, France."),
    Look("shutter_boards", "Boarded shutter", ("shutter",), "board_leaf", dict(PAINT, natural="#8f6a45"),
         {"board": 0.11, "gap": 0.005, "ledge": 0.10}, 0.25, "Boards with two ledges – the Alps, farms, old towns."),
    Look("door_panel", "Panelled door", ("door",), "door_panel", dict(PAINT, natural="#7b4f2e"),
         {"stile": 0.11, "rows": 3}, 0.2, "A painted door with panels set back."),
    Look("door_boards", "Boarded door", ("door",), "board_leaf", dict(PAINT, natural="#7b5a3a"),
         {"board": 0.13, "gap": 0.006, "ledge": 0.0}, 0.3, "Upright boards – barns, cottages, side doors."),
    Look("door_garage", "Garage door", ("door",), "door_ribs", dict(PAINT, natural="#8a6038"),
         {"panel": 0.5, "rib": 0.125}, 0.05, "Sections half a metre high with fine ribs."),
    Look("gutter", "Gutter and down pipe", ("gutter",), "metal", METAL, {}, 0.1,
         "Zinc, copper or coated metal, dull and streaked with age."),
    # -- glass ---------------------------------------------------------------------------------------------------------
    Look("glass_home", "Window of a home", ("glass",), "glass_room", {}, {"use": "home"}, 0.0,
         "A room behind the glass: curtains, blinds, plants, furniture, a lamp in the evening."),
    Look("glass_office", "Window of an office", ("glass",), "glass_room", {}, {"use": "office"}, 0.0,
         "A deep room with ceiling lights, desks and slatted blinds."),
    Look("glass_shop", "Shop window", ("glass",), "glass_room", {}, {"use": "shop"}, 0.0,
         "A lit shop with shelves; no name, no sign."),
    Look("glass_frosted", "Frosted glass", ("glass",), "glass_frosted", {}, {}, 0.0,
         "Bathrooms, front doors: light, no view."),
    Look("glass_dark", "Glass, nothing behind", ("glass",), "glass_dark", {}, {}, 0.0,
         "Dark glass: attics, sheds, empty houses, everything far away."),
)
LOOK = {lk.id: lk for lk in LOOKS}
DEFAULTS = {"roof": "tiles_pan", "ridge": "ridge_tiles", "wall": "brick", "beam": "beam", "frame": "frame_timber",
            "sill": "sill_stone", "shutter": "shutter_louvre", "door": "door_panel", "glass": "glass_home",
            "gutter": "gutter", "plinth": "concrete"}
#: the ridge a roof wears when it names none: (look, takes the roof's own colour)
RIDGE_OF = {"tiles_wave": ("ridge_tiles", True), "tiles_flat": ("ridge_tiles", True), "reed": ("ridge_reed", False),
            "sheet_seam": ("ridge_metal", True), "bitumen": ("ridge_metal", False)}
RIDGE_FOR = {"slate": ("ridge_metal", False)}
USES = ("home", "office", "shop")


@dataclass(frozen=True)
class Resolved:
    look: Look
    colour: tuple               # sRGB 0 … 1 (() = the recipe's own)
    key: str
    note: str = ""              # why the choice was not used

    @property
    def recipe(self) -> str:
        return self.look.recipe


def parse(choice: str):
    """``"brick yellow"`` -> ("brick", "yellow"); ``""`` -> ("", "")."""
    head, _, rest = " ".join((choice or "").split()).partition(" ")
    return head, rest


def colour_of(text: str, look: Look):
    """sRGB 0 … 1 of a tone, a RAL code or ``#rrggbb``; None when it does not read."""
    t = look.tones.get((text or "").strip().lower(), (text or "").strip())
    p = ral.parse_colour(t) if t else None
    return tuple(p[1][:3]) if p else None


def resolve(field_name: str, choice: str = "") -> Resolved:
    """The look of a face. A choice that does not read is the field's standard, and ``note`` says so: a building never
    fails over a look."""
    if field_name not in FIELDS:
        raise KeyError(f"no such place for a look: {field_name!r}")
    lid, text = parse(choice)
    lk, note = LOOK.get(lid), ""
    if lid and lk is None:
        note = f"the look {lid!r} is not known: the standard is used"
    elif lk is not None and field_name not in lk.fits:
        note, lk = f"{lk.words} does not go on a {field_name}: the standard is used", None
    if lk is None:
        lk, text = LOOK[DEFAULTS[field_name]], ""
    if not lk.tones:                                    # glass: no colour of its own
        return Resolved(lk, (), lk.id, note)
    c = colour_of(text, lk) if text else None
    if c is None:
        if text:
            note = note or f"the colour {text!r} does not read: the look's own colour is used"
        c = colour_of(lk.colour, lk)
    return Resolved(lk, c, lk.id + ":" + "".join(f"{round(x * 255):02x}" for x in c), note)


def ridge_of(roof_choice: str) -> str:
    """The choice for the ridge, the hips and the edge of a roof."""
    r = resolve("roof", roof_choice)
    lid, own = RIDGE_FOR.get(r.look.id) or RIDGE_OF[r.recipe]
    return f"{lid} #{r.key.split(':')[1]}" if own else lid


def choices(field_name: str) -> list:
    """(id, words, tooltip) of what may stand there, the standard first."""
    out = [lk for lk in LOOKS if field_name in lk.fits]
    out.sort(key=lambda lk: lk.id != DEFAULTS[field_name])
    return [(lk.id, lk.words, lk.tip) for lk in out]


# ----------------------------------------------------------------------------------------------------------------------
# the lamps behind the windows
# ----------------------------------------------------------------------------------------------------------------------
#: the share of rooms with a lamp on when it is dark, by the hour (straight between them; an estimate, no measurement)
EVENING = {"home": ((0, .12), (1, .05), (4, .03), (6, .15), (7.5, .45), (9, .30), (16, .35), (18, .55), (20, .62),
                    (22, .45), (23, .25), (24, .12)),
           "office": ((0, .05), (5, .05), (7, .35), (9, .85), (17, .80), (18.5, .40), (20, .18), (22, .08), (24, .05)),
           "shop": ((0, .15), (7, .20), (9, 1.0), (18, 1.0), (20, .60), (22, .25), (24, .15))}
#: … and in full daylight, as a share of that
BY_DAY = {"home": 0.08, "office": 0.70, "shop": 1.0}
#: without a clock: about eight in the evening
NO_CLOCK = tuple(round(next(b for a, b in EVENING[u] if a == 20), 3) for u in USES)
DUSK = (-2.0, 6.0)          # the sun's height between which lamps come on (``core.lamps.DUSK_EL``)


def lit(hour: float, sun_el: float) -> tuple:
    """The share of lit windows in (homes, offices, shops) at a clock time and a height of the sun in degrees."""
    h = float(hour) % 24.0
    t = min(max((sun_el - DUSK[0]) / (DUSK[1] - DUSK[0]), 0.0), 1.0)
    dark = 1.0 - t * t * (3.0 - 2.0 * t)
    out = []
    for u in USES:
        pts = EVENING[u]
        for (h0, a), (h1, b) in zip(pts, pts[1:]):
            if h0 <= h <= h1:
                share = a + (b - a) * (h - h0) / (h1 - h0)
                break
        out.append(round(share * (BY_DAY[u] + (1.0 - BY_DAY[u]) * dark), 4))
    return tuple(out)


# Only these need another material when the drawing asks for close-up (1018n).
CLOSE_RECIPES = frozenset({"brick", "render", "limewash", "ashlar", "rubble", "cast", "painted_wood",
                           "board_leaf", "louvre", "door_panel", "wood_piece", "metal", "sheet_seam", "alu", "steel",
                           "boards", "canvas", "clear", "plastic", "glass_room", "glass_frosted", "glass_dark"})

# Distances in metres on the real faces, written only on a close copy.
MEMBER = "fr_close_member"     # face: local position of a rail or slat inside a shared piece
LOCAL = "fr_close_local"       # corner: x and y along the two sides, height on uprights, 1 elsewhere
SECTION = "fr_close_section"   # face: lengths of the sides, 1 for the end of a member
CLEAR = Look("clear", "Clear pane", ("panel",), "clear", porous=0.)
CANVAS = Look("canvas", "Canvas", ("cloth",), "canvas",
              {"red": "#a63a30", "green": "#2f5a4a", "blue": "#35506e", "cream": "#e2d8c2",
               "yellow": "#c99a48", "white": "#e8e6e0"}, {"warp": 0.0011, "weft": 0.00094}, 0.6)


def canvas(choice: str) -> Resolved:
    """1018c's cloth words. Keep them out of the three older levels' palettes."""
    words = choice.split()
    stripe = "striped" in words
    colour = colour_of(words[-1], CANVAS) if words else None
    colour = colour or colour_of("cream", CANVAS)
    key = ("striped" if stripe else "plain") + ":" + "".join(f"{round(x * 255):02x}" for x in colour)
    return Resolved(CANVAS, colour, key)


# Ways to finish a wall. The key of a saved look and the stone cutter's
# course heights stay as they were. Only the nearest copy consults this table.
# Different steps decorrelate finishes without using colour, care or distance.
FINISHES = {
    "brick": ("flush", 1), "brick_english": ("flush", 1), "brick_flemish": ("flush", 1),
    "render_smooth": ("combed", 3), "render_rough": ("dash", 6),
    "limewash": ("laps", 9), "concrete": ("formwork", 11),
    "sill_stone": ("tooled", 19), "stone_ashlar": ("tooled", 19), "stone_rubble": ("tooled", 19),
}


def finish(lid: str, house: float) -> str:
    """The same treatment around a corner and across differently toned blocks."""
    if lid not in FINISHES or not house:
        return ""
    name, step = FINISHES[lid]
    roll = (house * step) % 1
    if roll < .5:
        return name
    if roll < .8:
        if name == "flush":
            return "struck"
        if name == "combed":
            return "trowelled"
    return ""
