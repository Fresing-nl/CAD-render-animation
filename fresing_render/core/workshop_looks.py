"""The workshop maker's looks (task 0621a; designed in prep P0621, ``tasks/0621_prep/DESIGN.md`` §3).

Pure Python, no Blender: which look a face of a workshop gets. A face of ``core/workshop.py`` carries a **surface
kind** (``workshop.KINDS``) and a **material choice** (a plain string in the settings dict: ``Wall.material``,
``Wall.lining``, ``Room.roof_material``, ``Room.floor``, ``Opening.material``; ``""`` = the default). This module turns
the pair into a **recipe** (the node tree ``blender/maker_looks.py`` builds) with its numbers, and a **material key**
(one Blender material per key, shared by every face and part that uses it).

The choice string: ``"<look id>"`` or ``"<look id> <colour>"`` – the colour a RAL code (``"RAL 7016"``), ``#rrggbb`` or,
for brick, one of ``BRICK_TONES``. Anything that does not read is the kind's default (``resolve`` says so in
``note``) – a project never fails to build over a look.

How a look reaches the faces that carry no choice of their own: a wall's ``plinth``, ``reveal`` and ``wall_top`` follow
its outer look (``FOLLOW``: a clad wall's reveals are flashings in the cladding's colour, a brick wall's are brick), the
roof's inside and edge follow the roof, the gutter and trim take the roof's colour.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import ral
from . import workshop as W

# how much weathering every look shows (dirt at the foot, streaks, faded patches): the workshop's one setting
# ``Workshop.weather`` (owner's answer Q2, 11 Dec 2026: New · Used · Old, standard Used)
AGE = {"new": 0.15, "used": 0.55, "old": 1.0}
assert tuple(AGE) == W.WEATHERS

# ----------------------------------------------------------------------------------------------------------------------
# the looks a user can pick
# ----------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Look:
    id: str
    words: str                      # in the tab's drop-down
    fits: tuple                     # the choice fields it may stand in: "wall", "lining", "roof", "floor", "leaf",
                                    #   "glass" ("marking": 0624's markings)
    recipe: str                     # the node tree (blender/maker_looks.py RECIPES)
    colour: str = ""                # the standard colour ("" = the recipe's own, e.g. brick, concrete)
    numbers: dict = field(default_factory=dict)     # the recipe's sizes in metres (pitch, depth, module …)
    tip: str = ""                   # the tooltip: what it is, where it is usual


LOOKS = (
    # -- outer walls --------------------------------------------------------------------------------------------------
    Look("sandwich", "Sandwich panels (horizontal)", ("wall", "lining"), "sandwich", "RAL 9002",
         {"module": 1.0, "rib": 0.1, "rib_depth": 0.0012, "joint": 0.012},
         "Insulated steel panels laid flat, 1 m high with a fine rib – the usual wall of a modern hall."),
    Look("trapezoid", "Trapezoid sheet (vertical)", ("wall", "roof"), "trapezoid", "RAL 9006",
         {"pitch": 0.207, "depth": 0.035, "crest": 0.045, "valley": 0.11, "sheet": 1.035},
         "Profiled steel sheet with the ribs upright (35/207) – halls, sheds and roofs."),
    Look("corrugated", "Corrugated sheet", ("wall", "roof"), "corrugated", "galvanised",
         {"pitch": 0.0762, "depth": 0.018, "sheet": 0.838},
         "Wavy galvanised or painted sheet (18/76) – barns, older sheds, lean-tos."),
    Look("brick", "Brick", ("wall", "lining"), "brick", "red",
         {"brick": 0.21, "course": 0.0625, "joint": 0.012, "bond": "stretcher"},
         "Fired brick in stretcher bond, 210 x 50 mm with 12 mm joints (waal format)."),
    Look("concrete_panel", "Precast concrete panels", ("wall", "lining"), "concrete_panel", "",
         {"panel": 3.0, "joint": 0.02, "tie": 0.6},
         "Storey-high concrete panels 3 m wide with open joints and the formwork's tie marks."),
    Look("block", "Concrete blocks, painted", ("wall", "lining"), "block", "RAL 9010",
         {"block": 0.44, "course": 0.215, "joint": 0.01},
         "Concrete blocks 440 x 215 mm with a coat of paint – small workshops, inner walls."),
    Look("timber", "Timber boards", ("wall",), "timber", "#4a3a2c",
         {"board": 0.145, "gap": 0.006},
         "Upright stained boards – a shed or a barn."),
    # task 0820b: more outer walls (the first eight stand first in the drop-down: a list, no new slider)
    Look("cassette", "Flat metal panels", ("wall",), "cassette", "RAL 9016",
         {"panel": 1.0, "height": 3.0, "joint": 0.02},
         "Smooth metal panels 1 x 3 m with open shadow joints and no screws in sight – offices, clean halls."),
    Look("cassette_mix", "Coloured panels, three shades", ("wall",), "cassette", "RAL 5012",
         {"panel": 1.0, "height": 3.0, "joint": 0.02, "mix": 1.0},
         "Smooth metal panels in three shades of one colour, mixed – the front of a new logistics hall."),
    Look("perforated", "Perforated panels", ("wall",), "perforated", "RAL 9006",
         {"panel": 1.0, "height": 3.0, "joint": 0.02, "hole": 0.03, "pitch": 0.05},
         "Metal panels full of 30 mm round holes in front of a dark wall – a car park, a modern front."),
    Look("standing_seam", "Standing seam", ("wall", "roof"), "standing_seam", "#878d90",
         {"pitch": 0.5, "seam": 0.025, "width": 0.012},
         "Flat zinc or aluminium trays 500 mm wide with a 25 mm upright seam between them."),
    Look("larch", "Timber cladding (horizontal)", ("wall", "lining"), "larch", "#b28a60",
         {"board": 0.14, "gap": 0.006, "length": 4.0},
         "Larch boards laid flat, 140 mm high; outside they turn silver grey over the years."),
    Look("plaster", "Plaster", ("wall", "lining"), "plaster", "RAL 9001", {},
         "Smooth painted plaster, a little uneven – older halls, offices, inner walls."),
    Look("brick_painted", "Painted brick, old", ("wall",), "brick_painted", "RAL 9001",
         {"brick": 0.21, "course": 0.0625, "joint": 0.012, "flake": 1.0},
         "Brickwork under an old coat of paint that flakes off: the red brick shows through."),
    Look("cast_concrete", "Exposed concrete, cast on site", ("wall", "lining", "steel"), "cast_concrete", "#a3a099",
         {"board": 0.12, "lift": 2.5, "width": 5.0, "tie": 1.25},
         "Grey concrete with the marks of the boards it was cast in, joints every 2.5 m and tie holes."),
    # -- inner walls --------------------------------------------------------------------------------------------------
    Look("liner", "Panel liner (white)", ("lining",), "sandwich", "RAL 9010",
         {"module": 1.0, "rib": 0.1, "rib_depth": 0.0008, "joint": 0.008},
         "The inside skin of sandwich panels: white, fine ribs, a joint every metre."),
    Look("steel_rails", "Bare cladding on steel rails", ("lining",), "trapezoid", "RAL 9002",
         {"pitch": 0.207, "depth": 0.035, "crest": 0.045, "valley": 0.11, "sheet": 1.035},
         "No inner wall: the back of the cladding with the steel rails that carry it, every 1.8 m up the wall."),
    Look("half_paint", "Painted lower half", ("lining",), "half_paint", "RAL 6021", {"height": 1.5, "line": 0.04},
         "White above, a coat of oil paint in a colour up to 1.5 m with a dark line between – factories up to the 1970s."),
    Look("brick_white", "Whitewashed brick", ("lining",), "brick_painted", "RAL 9010",
         {"brick": 0.21, "course": 0.0625, "joint": 0.012, "flake": 0.35},
         "Bare brickwork with a coat of whitewash: the bond shows, here and there the brick."),
    # -- roofs --------------------------------------------------------------------------------------------------------
    Look("roof_sandwich", "Roof sandwich panels", ("roof",), "trapezoid", "RAL 7016",
         {"pitch": 0.333, "depth": 0.04, "crest": 0.03, "valley": 0.25, "sheet": 1.0},
         "Insulated roof panels with high ribs every 333 mm."),
    Look("bitumen", "Bitumen roofing", ("roof",), "bitumen", "#2b2c2e",
         {"roll": 1.0, "lap": 0.1},
         "Dark bitumen sheets in 1 m rolls with welded laps – the usual flat roof."),
    Look("fibre_cement", "Corrugated fibre cement", ("roof",), "fibre_cement", "#8c8b86",
         {"pitch": 0.177, "depth": 0.051, "sheet": 1.097},
         "Grey corrugated fibre-cement sheets with weathering – older halls and barns."),
    Look("roof_tiles", "Roof tiles", ("roof",), "tiles", "#9c5238",
         {"tile": 0.21, "course": 0.34, "depth": 0.035},
         "Clay pan tiles, each a shade of its own – old works, farm sheds. For a sloping roof."),
    Look("roof_green", "Green roof (sedum)", ("roof",), "green_roof", "#6d7a3c", {},
         "Low sedum plants in green, yellow and red-brown – flat roofs and slopes up to about 25 degrees."),
    Look("roof_solar", "Solar panels", ("roof",), "solar", "#10141d",
         {"module": 1.134, "height": 1.722, "gap": 0.02, "frame": 0.012},
         "Solar panels in whole modules on the standard roof; they keep clear of its edges and roof lights."),
    # -- floors (0637's used floor: one function, see blender/maker_looks.floor) -------------------------------------
    Look("concrete", "Concrete, power-floated", ("floor",), "floor", "#9e9b94",
         {"coating": False, "joints": 6.0}, "Bare power-floated concrete with saw-cut joints every 6 m."),
    Look("epoxy", "Epoxy coating, grey", ("floor",), "floor", "RAL 7038",
         {"coating": True, "joints": 6.0}, "A grey epoxy coat on concrete – workshops and machine halls."),
    Look("epoxy_green", "Epoxy coating, green", ("floor",), "floor", "#6b8577",
         {"coating": True, "joints": 6.0}, "A green epoxy coat on concrete."),
    # task 0820b: the bare concrete further on in its life, and two old factory floors
    Look("concrete_worn", "Concrete, worn", ("floor",), "floor", "#8b857b",
         {"coating": False, "joints": 6.0, "wear": 1.6, "dirt": 1.3, "clouds": 2.4},
         "Bare concrete after decades of traffic: polished dark lanes, open joints, cracks."),
    Look("concrete_stained", "Concrete, stained", ("floor",), "floor", "#98938a",
         {"coating": False, "joints": 6.0, "wear": 1.1, "dirt": 1.2, "stains": 5.0, "clouds": 1.6},
         "Bare concrete with oil stains everywhere – repair shops, farm sheds."),
    Look("concrete_patched", "Concrete, patched", ("floor",), "floor", "#9b978f",
         {"coating": False, "joints": 6.0, "wear": 1.2, "dirt": 1.1, "patches": 4.0},
         "Bare concrete with many repaired rectangles in another grey."),
    Look("floor_tiles", "Industrial tiles", ("floor",), "floor_tiles", "#7c4b39",
         {"tile": 0.2, "row": 0.1, "joint": 0.005},
         "Hard-fired tiles 200 x 100 mm – food plants, old machine halls."),
    Look("wood_blocks", "Wood blocks (end grain)", ("floor",), "wood_blocks", "#614630",
         {"tile": 0.14, "row": 0.08, "joint": 0.002},
         "Small wood blocks standing on end, dark with oil – the floor of old machine shops."),
    # -- doors and windows --------------------------------------------------------------------------------------------
    Look("door_steel", "Steel door", ("leaf",), "door_steel", "RAL 7016", {},
         "A painted steel door leaf."),
    Look("roller_slats", "Roller door slats", ("leaf",), "roller", "RAL 9006", {"slat": 0.1},
         "Steel slats 100 mm high – the curtain of a roller door."),
    Look("sectional_panels", "Sectional door panels", ("leaf",), "sectional", "RAL 9002",
         {"panel": 0.5, "rib": 0.125}, "Insulated panels 500 mm high with a ribbed face."),
    Look("door_timber", "Timber boards", ("leaf",), "door_timber", "#5d4530", {"board": 0.12, "gap": 0.006},
         "Upright boards, oiled or painted – the doors of an old works, a barn or a timber hall."),
    Look("glass_clear", "Clear glass", ("glass",), "glass", "", {}, "Double glazing: clear, a faint green edge."),
    Look("glass_opal", "Opal glass", ("glass",), "glass_opal", "", {}, "Frosted / opal glazing: light, no view."),
    # -- markings (0624) ----------------------------------------------------------------------------------------------
    Look("marking_yellow", "Yellow line", ("marking",), "marking", "RAL 1023", {}, "A painted walkway line, worn."),
    Look("marking_white", "White line", ("marking",), "marking", "RAL 9016", {}, "A painted line, worn."),
    # -- the frame (task 0820b): no row of its own; a structure that is no steel says it in its faces' choice ----------
    Look("glulam", "Laminated timber", ("steel",), "glulam", "#c39a66", {"lamella": 0.04},
         "Glued laminated timber: spruce lamellas 40 mm thick."),
)
LOOK = {lk.id: lk for lk in LOOKS}

# the looks that are not a choice: they follow the faces' own look (FOLLOW) or have one look only
FIXED = {
    "flashing": Look("flashing", "Flashing", (), "flashing", "RAL 9006", {}),
    "concrete_plinth": Look("concrete_plinth", "Concrete plinth", (), "concrete_plinth", "", {}),
    "roof_liner": Look("roof_liner", "Roof liner", (), "roof_liner", "RAL 9010", {"pitch": 0.207}),
    "deck_liner": Look("deck_liner", "Steel deck underside", (), "roof_liner", "RAL 9010", {"pitch": 0.25}),
    "rooflight": Look("rooflight", "Roof light", (), "rooflight", "", {"pitch": 0.25}),
    "slab": Look("slab", "Slab edge", (), "concrete_plinth", "", {}),
    "frame": Look("frame", "Aluminium frame", (), "powder", "RAL 7016", {}),
    "hardware": Look("hardware", "Galvanised steel", (), "galvanised", "", {}),
    "column": Look("column", "Painted steel", (), "powder", "RAL 7035", {}),
    "column_base": Look("column_base", "Galvanised plate", (), "galvanised", "", {}),
    "lamp_body": Look("lamp_body", "Lamp housing", (), "powder", "RAL 9006", {}),
    "lamp_glow": Look("lamp_glow", "Lamp glow", (), "glow", "", {}),
    "gutter": Look("gutter", "Gutter", (), "gutter", "RAL 9006", {}),
    # task 0624a: the roof steel's and the mezzanine's own looks (the owner's answers 14 Dec 2026: Q3 the deck and the
    # treads galvanised chequer plate, Q7 the handrails safety yellow; the steel light grey like 0620's columns)
    "steel": Look("steel", "Painted structural steel", (), "powder", "RAL 7035", {}),
    "handrail": Look("handrail", "Safety-yellow handrail", (), "powder", "RAL 1023", {}),
    "tread": Look("tread", "Galvanised chequer plate", (), "chequer", "galvanised", {"pitch": 0.03}),
    # task 0820b: other ceilings than the liner (a tiled roof lies on boards; a set names one: ``OWN``)
    "roof_boards": Look("roof_boards", "Roof boarding", (), "roof_boards", "#b08a5e", {"board": 0.14}),
    "roof_concrete": Look("roof_concrete", "Concrete roof slab", (), "cast_concrete", "#a3a099",
                          {"board": 0.12, "lift": 2.5, "width": 5.0, "tie": 1.25}),
    "deck": Look("deck", "Galvanised chequer plate", (), "chequer", "galvanised", {"pitch": 0.03}),
    # task 0820a: concrete roof beams, a loading dock's concrete and rubber (timber arches: 0820b's "glulam")
    "precast": Look("precast", "Precast concrete", (), "concrete_plinth", "", {}),
    "rubber": Look("rubber", "Black rubber", (), "powder", "RAL 9005", {}),
}

# task 0630b: what lies outside (the core's parts "apron …" and "yard …"): their surfaces, no choice for a room's floor
YARD = {
    "concrete": Look("yard_concrete", "Concrete slabs outdoors", (), "yard", "#a5a199", {"joint": 4.0}),
    "asphalt": Look("yard_asphalt", "Asphalt", (), "yard", "#424345", {}),
}

BRICK_TONES = {            # sRGB of the middle brick, the spread is the recipe's
    "red": (0.44, 0.21, 0.15), "brown": (0.33, 0.20, 0.14), "yellow": (0.72, 0.58, 0.38), "grey": (0.42, 0.41, 0.40),
    "dark": (0.20, 0.15, 0.13),
}
NAMED = {"galvanised": (0.62, 0.64, 0.65)}

# which choice field a kind reads (core/workshop.py's table)
FIELD = {
    "wall_out": "wall", "wall_top": "wall", "reveal": "wall", "plinth": "wall",
    "wall_in": "lining", "dado": "lining",
    "roof_out": "roof", "roof_in": "roof", "roof_edge": "roof", "roof_light": "roof", "gutter": "roof", "trim": "roof",
    "floor": "floor", "slab": "floor",
    "leaf": "leaf", "glass": "glass",
    "marking": "marking",                          # task 0624a
}

# the standard choice per field – by the eaves height where a shed and a hall differ
DEFAULTS = {"wall": "sandwich", "lining": "liner", "roof": "trapezoid RAL 7016", "floor": "concrete",
            "leaf": "", "glass": "glass_clear", "marking": "marking_yellow", "steel": ""}
SAW_GLASS = "glass_clear"   # task 0624a: a saw-tooth roof's glazing (the owner's answer Q1: clear, daylight shows inside)
SHED = {"wall": "trapezoid RAL 7016", "lining": "block", "roof": "corrugated", "floor": "concrete"}   # eaves <= 3 m
FLAT_ROOF = "bitumen"
LEAF_FOR = {"door": "door_steel", "double": "door_steel", "roller": "roller_slats", "sectional": "sectional_panels",
            "gate": "door_steel", "window": ""}
SHEET_RECIPES = ("sandwich", "trapezoid", "corrugated")     # thin profiled sheet: flashings at its edges
assert set(SHEET_RECIPES) == set(W.SHEET_LOOKS)          # the core's list for the flashings (it does not import us)
# a sheet look on a roof is drawn by the roofs' own recipe (moss at the eaves, streaks down the slope – and one owner
# per family file: blender/maker_looks_roofs.py), its material apart from the same sheet on a wall
ROOF_RECIPES = {"trapezoid": "roof_trapezoid", "corrugated": "roof_corrugated", "standing_seam": "roof_standing_seam"}
# task 0820b: smooth metal walls – their reveals, copings and corners are folded sheet in their colour, as the profiled
# sheets' (but no corner flashings of their own: the core's ``SHEET_LOOKS``)
FOLDED = SHEET_RECIPES + ("cassette", "perforated", "standing_seam")
MASONRY = ("brick", "concrete_panel", "block", "brick_painted", "cast_concrete")       # their plinth is the wall itself
METAL_ROOFS = ("trapezoid", "corrugated", "standing_seam")                            # gutters and edges in their colour
#: a roof look that stands ON a roof (``core/workshop_fittings``): the roof under it wears the standard
ON_ROOF = ("roof_solar",)
#: what a room may say of its own (``Room.more["looks"]``, written by ``core/workshop_sets``): the frame's colours
#: (a colour, or a look that fits "steel"), the ceiling (``CEILINGS``) and how old its building looks
OWN = "looks"
OWN_COLOURS = {"steel": "steel", "column": "column", "frame": "frame", "lamp_body": "lamp_body"}
CEILINGS = ("roof_liner", "deck_liner", "roof_boards", "roof_concrete")
# the faces seen from inside (task 0621b): their material is apart from the same look outside – a brick wall with a
# brick lining, the standard hall's concrete plinth outside and its dado inside – since the recipes draw them
# differently (``blender/maker_looks.INSIDE``: no rain streaks, the liner's white darker, a kerb at the foot)
INSIDE_KINDS = ("wall_in", "dado", "roof_in")
DADO_FOR = {"liner": "concrete_plinth", "sandwich": "concrete_plinth", "steel_rails": "concrete_plinth",
            "larch": "concrete_plinth"}   # else the lining's own look, a little darker


@dataclass(frozen=True)
class Resolved:
    kind: str
    look: Look
    colour: tuple            # sRGB 0–1
    key: str                 # one Blender material per key
    note: str = ""           # why the choice was not used (an unknown look, a look that does not fit here)
    own_recipe: str = ""     # a recipe of its own for this kind of face (a sheet on a roof: ``ROOF_RECIPES``)
    age: str = ""            # task 0820b: the weather word of its own building ("" = the workshop's)

    @property
    def recipe(self) -> str:
        return self.own_recipe or self.look.recipe


def parse(choice: str):
    """``"trapezoid RAL 7016"`` -> ("trapezoid", "RAL 7016"); ``"brick yellow"`` -> ("brick", "yellow"); ``""`` ->
    ("", "")."""
    s = " ".join((choice or "").split())
    if not s:
        return "", ""
    head, _, rest = s.partition(" ")
    return head, rest


def colour_of(text: str, look: Look):
    """sRGB 0–1 of a colour word, or None when it does not read."""
    t = (text or "").strip()
    if not t:
        t = look.colour
    if not t:
        return None
    if look.recipe == "brick" and t.lower() in BRICK_TONES:
        return BRICK_TONES[t.lower()]
    if t.lower() in NAMED:
        return NAMED[t.lower()]
    p = ral.parse_colour(t)
    return tuple(p[1]) if p else None


def default_choice(field_name: str, eaves: float | None = None, roof: str = "pitched", opening: str = "") -> str:
    if field_name == "leaf":
        return LEAF_FOR.get(opening, "door_steel")
    if field_name == "roof" and roof == "flat":        # a flat roof is bitumen on a shed too
        return FLAT_ROOF
    if eaves is not None and eaves <= 3.0 and field_name in SHED:
        return SHED[field_name]
    return DEFAULTS[field_name]


def _key(look: Look, colour) -> str:
    c = "".join(f"{round(x * 255):02x}" for x in colour) if colour else ""
    return f"{look.id}:{c}" if c else look.id


def resolve(kind: str, choice: str = "", eaves: float | None = None, roof: str = "pitched", opening: str = "",
            field_name: str | None = None) -> Resolved:
    """The look of a face of ``kind`` whose choice field holds ``choice``.

    ``eaves`` / ``roof`` pick the standard where a shed and a hall differ; ``opening`` = the opening's kind (a leaf's
    standard); ``field_name`` = the choice field the face follows when it is not its kind's own (a wall's coping and
    corner flashings – kind ``trim`` – follow the wall: "wall")."""
    note = ""
    fixed = {"frame": "frame", "hardware": "hardware", "column": "column", "column_base": "column_base",
             "lamp_body": "lamp_body", "lamp_glow": "lamp_glow",
             "steel": "steel", "handrail": "handrail", "tread": "tread", "deck": "deck",      # task 0624a
             "deck_under": "deck_liner",
             "concrete": "precast", "rubber": "rubber"}                                        # task 0820a
    if kind == "timber":                              # task 0820a: timber arches wear 0820b's laminated timber
        own = LOOK["glulam"]
        return Resolved(kind, own, colour_of("", own), _key(own, colour_of("", own)) + "/frame")
    if kind in fixed:
        lk = FIXED[fixed[kind]]
        if choice and kind in ("steel", "column"):    # task 0820b: a structure of another material says so
            lid, ctext = parse(choice)
            own = LOOK.get(lid)
            if own is not None and "steel" in own.fits:
                c = colour_of(ctext, own) or colour_of("", own)
                return Resolved(kind, own, c, _key(own, c) + "/frame")
        return Resolved(kind, lk, colour_of("", lk), _key(lk, colour_of("", lk)))
    if kind == "roof_light" and roof == "sawtooth":   # task 0624a: a saw-tooth's glazing is clear glass (owner's Q1)
        lk = LOOK[SAW_GLASS]
        return Resolved(kind, lk, colour_of("", lk), _key(lk, colour_of("", lk)))
    fld = field_name or FIELD.get(kind)
    if fld is None:
        raise KeyError(f"no look for the surface kind {kind!r}")
    std = default_choice(fld, eaves, roof, opening)
    lid, ctext = parse(choice)
    lk = LOOK.get(lid)
    if lid and lk is None:
        note = f"the look {lid!r} is not known: the standard is used"
    elif lk is not None and fld not in lk.fits:
        note = f"{lk.words} is no {fld} look: the standard is used"
        lk = None
    if lk is None:
        lid, ctext = parse(std)
        lk = LOOK[lid]
    if lk.id in ON_ROOF:              # task 0820b: the roof under the solar panels
        lid, ctext = parse(FLAT_ROOF if roof == "flat" else DEFAULTS["roof"])
        lk = LOOK[lid]
    colour = colour_of(ctext, lk)
    if colour is None and ctext:
        note = note or f"the colour {ctext!r} does not read: the look's own colour is used"
        colour = colour_of("", lk)
    lk, colour = _follow(kind, lk, colour, fld)
    if kind == "roof_out" and lk.recipe in ROOF_RECIPES:      # the same sheet on a roof: the roofs' own recipe
        rid = ROOF_RECIPES[lk.recipe]
        return Resolved(kind, lk, colour, f"{_key(lk, colour)}/roof", note, rid)
    if kind in INSIDE_KINDS:          # task 0621b: inside the look differs (no rain, a darker white, a kerb at the foot)
        return Resolved(kind, lk, colour, f"{_key(lk, colour)}/in", note)
    return Resolved(kind, lk, colour, _key(lk, colour), note)


def outside(kind: str, choice: str) -> Resolved:
    """Task 0630b: the look of a face of an apron or a yard – its surface (``W.YARD_SURFACES``), top and edges alike."""
    lk = YARD.get(choice, YARD["concrete"])
    c = colour_of("", lk)
    return Resolved(kind, lk, c, _key(lk, c))


def _follow(kind: str, lk: Look, colour, fld: str):
    """The faces that follow a look: a wall's plinth / reveal / top, the roof's inside / edge / gutter / trim, the
    dado, a slab edge."""
    def fixed(name, c=None):
        f = FIXED[name]
        return f, c if c is not None else colour_of("", f)

    r = lk.recipe
    if kind == "plinth":
        if r in MASONRY:
            return lk, colour
        return fixed("concrete_plinth")
    if kind in ("reveal", "wall_top"):
        if r in FOLDED:
            return fixed("flashing", colour)
        return lk, colour
    if kind == "dado":
        if lk.id in DADO_FOR:
            return fixed(DADO_FOR[lk.id])
        return lk, colour
    if kind == "roof_in":
        if r == "tiles":                           # task 0820b: tiles lie on boards
            return fixed("roof_boards")
        return fixed("deck_liner" if r in ("bitumen", "green_roof") else "roof_liner")
    if kind == "trim" and fld == "wall":           # a wall's coping and corner flashings: the cladding's colour
        return fixed("flashing", colour if r in FOLDED else colour_of("RAL 7016", FIXED["flashing"]))
    if kind in ("roof_edge", "trim"):
        return fixed("flashing", colour if r in METAL_ROOFS or (r == "tiles" and kind == "trim")
                     else colour_of("RAL 7016", FIXED["flashing"]))
    if kind == "gutter":
        return fixed("gutter", colour if r in METAL_ROOFS else None)
    if kind == "roof_light":
        return fixed("rooflight")
    if kind == "slab":
        return fixed("slab")
    return lk, colour


def choices(field_name: str) -> list:
    """(id, words, tooltip) of the looks a choice field offers, the standard first."""
    std = parse(default_choice(field_name))[0]
    out = [lk for lk in LOOKS if field_name in lk.fits]
    out.sort(key=lambda lk: lk.id != std)
    return [(lk.id, lk.words, lk.tip) for lk in out]


def own_looks(room) -> dict:
    """What a room says of its own (``OWN``), read carefully: only the entries this module knows, as words."""
    raw = room.more.get(OWN) if isinstance(getattr(room, "more", None), dict) else None
    if not isinstance(raw, dict):
        return {}
    out = {k: raw[k] for k in OWN_COLOURS if isinstance(raw.get(k), str) and raw[k]}
    if raw.get("ceiling") in CEILINGS:
        out["ceiling"] = raw["ceiling"]
    if raw.get("age") in AGE:
        out["age"] = raw["age"]
    return out


def forget_ages(ws) -> bool:
    """Every building in the workshop's one weather again (its Weather row was clicked). True when one had its own."""
    had = False
    for r in ws.rooms:
        raw = r.more.get(OWN) if isinstance(r.more, dict) else None
        if isinstance(raw, dict) and "age" in raw:
            del raw["age"]
            had = True
    return had


def own_ages(ws) -> bool:
    """True when a building of the workshop has an age of its own."""
    return any(own_looks(r).get("age") for r in ws.rooms)


def dress(r: Resolved, own: dict, choice: str = "") -> Resolved:
    """A face's look with what its building says of its own: the frame's colour, the ceiling, the age. A colour that
    does not read is left out; a structure that names its material itself (``choice``) keeps it."""
    say = own.get(OWN_COLOURS.get(r.kind, ""), "")
    if say and not choice:
        if parse(say)[0] in LOOK:
            r = resolve(r.kind, say)
        else:
            c = colour_of(say, r.look)
            if c is not None:
                r = replace(r, colour=c, key=_key(r.look, c))
    elif r.kind == "roof_in" and own.get("ceiling"):
        lk = FIXED[own["ceiling"]]
        c = colour_of("", lk)
        r = replace(r, look=lk, colour=c, key=f"{_key(lk, c)}/in", own_recipe="")
    return replace(r, age=own["age"]) if own.get("age") else r


class Context:
    """What the faces of one workshop need to know beyond their own (kind, choice): the rooms beside each wall (a
    shed's standard by the eaves), each room's roof, each opening's kind and the choices that following faces take
    (a plinth its wall's, a gutter its roof's). Made once per build from the settings only (no geometry)."""

    def __init__(self, ws):
        self.ws = ws
        self.walls = {w.id: w for w in ws.walls}
        self.rooms = {r.id: r for r in ws.rooms}
        self.openings = {o.id: o for o in ws.openings}
        self.top = max((r.eaves for r in ws.rooms), default=6.0)
        edges: dict = {}
        for r in ws.rooms:
            ns = list(r.nodes)
            for a, b in zip(ns, ns[1:] + ns[:1]):
                edges.setdefault(frozenset((a, b)), []).append(r)
        self.beside = {w.id: edges.get(frozenset((w.a, w.b)), []) for w in ws.walls}
        at: dict = {}
        for w in ws.walls:
            for n in (w.a, w.b):
                at.setdefault(n, []).append(w)
        self.at_node = at
        # task 0820b: what a set gave each room (``OWN``); a part of no one room takes it when every room says the same
        self.own = {r.id: own_looks(r) for r in ws.rooms}
        said = list(self.own.values())
        self.has_own = any(said)
        self.common = said[0] if said and all(o == said[0] for o in said) else {}

    def own_of(self, part_name: str) -> dict:
        """What the building of a part says of its own (``OWN``): its frame's colours, its ceiling, its age."""
        if not self.has_own:
            return {}
        head, _, ident = part_name.partition(" ")
        if head in ("yard", "apron", "markings"):
            return {}
        if ident in self.own and head not in ("wall", "flashings", "rails", "node", "opening"):
            return self.own[ident]
        walls = [ident] if head in ("wall", "flashings", "rails") else []
        if head == "node":
            walls = [w.id for w in self.at_node.get(ident, [])]
        elif head == "opening":
            o = self.openings.get(ident.split()[0]) if ident else None
            walls = [o.wall] if o is not None else []
        rooms = [r for wid in walls for r in self.beside.get(wid) or []]
        for r in sorted(rooms, key=lambda r: -r.eaves):        # a wall between two rooms: the higher one's
            if self.own.get(r.id):
                return self.own[r.id]
        return {} if rooms else self.common

    def wall_eaves(self, wid: str) -> float:
        rs = self.beside.get(wid) or []
        return max((r.eaves for r in rs), default=self.top)

    def face(self, part_name: str, kind: str, choice: str) -> Resolved:
        """The look of one face of the part ``part_name`` (``core/workshop.part_names``)."""
        r = self._face(part_name, kind, choice)
        own = self.own_of(part_name)
        return dress(r, own, choice) if own else r

    def _face(self, part_name: str, kind: str, choice: str) -> Resolved:
        head, _, ident = part_name.partition(" ")
        if head in ("yard", "apron"):
            return outside(kind, choice)
        if head == "solar" and kind == "roof_out":     # task 0820b: the modules on a roof
            lk = LOOK["roof_solar"]
            return Resolved(kind, lk, colour_of("", lk), lk.id)
        if head == "wall" and ident in self.walls:
            w = self.walls[ident]
            eaves = self.wall_eaves(ident)
            if kind == "plinth" and not choice:        # 0618 gives the plinth no choice: it follows its wall
                choice = w.material
            if kind == "trim":                         # a coping, a corner flashing, the plinth drip
                return resolve(kind, choice or w.material, eaves=eaves, field_name="wall")
            return resolve(kind, choice, eaves=eaves)
        if head == "flashings" and ident in self.walls and self.own_of(part_name):
            # task 0820b: a set's hall has corner flashings in the walls' colour, on sandwich panels too
            return resolve(kind, choice or self.walls[ident].material, eaves=self.wall_eaves(ident), field_name="wall")
        if head == "node":
            ws_at = self.at_node.get(ident, [])
            eaves = max((self.wall_eaves(w.id) for w in ws_at), default=self.top)
            return resolve(kind, choice, eaves=eaves)
        if head in ("roof", "trim", "floor", "lamps", "columns") and ident in self.rooms:
            r = self.rooms[ident]
            if kind in ("gutter", "trim") and not choice:      # gutters, ridge caps: the roof's colour
                choice = r.roof_material
            return resolve(kind, choice, eaves=r.eaves, roof=r.roof)
        if head == "opening":
            o = self.openings.get(ident.split()[0]) if ident else None
            if o is not None:
                eaves = self.wall_eaves(o.wall)
                if kind in ("reveal", "wall_top", "plinth") and o.wall in self.walls:
                    return resolve(kind, choice or self.walls[o.wall].material, eaves=eaves)
                return resolve(kind, choice, eaves=eaves, opening=o.kind)
        return resolve(kind, choice, eaves=self.top)


def materials_of(parts: dict, ws) -> dict:
    """Every (part name, kind, choice) the parts use -> its ``Resolved`` (what ``blender/maker_looks`` builds and puts
    in each part's slots). ``ws`` = the workshop (for the eaves, the roofs, the openings' kinds, a wall's choice)."""
    ctx = Context(ws)
    out = {}
    for name, part in parts.items():
        for k, m in dict.fromkeys(zip(part.K, part.M)):
            out[(name, k, m)] = ctx.face(name, k, m)
    return out
