"""The kinds of workshop the generator makes (task 0860a), as numbers – from a garden shed to a shipyard hall. Pure
Python, no Blender. ``core/workshop_gen.py`` reads them; nothing else needs to.

The numbers are typical sizes for pictures (study 0635, ``tasks/0635-study-workshop-generator.md`` section 1), not a
design. Metres, tonnes, degrees.

**A number the user has seen must give the same workshop for ever.** So ``TABLES`` holds one table per version of the
rules, and a table that was on ``main`` is never changed again: an improved rule is a NEW version – copy the newest table
under the next number, change the copy, and tell ``workshop_gen`` how that version works (``tasks/0860/GEN-API.md``
section 6; ``tests/test_workshop_gen.py`` holds old numbers to what they gave).

A kind's keys:

=============  =========================================================================================================
``words``      its name in the window; ``tip`` what it is
``size``       S / M / L -> (bays along the length, width); a shed: (length, width)
``bay``        between two frames; None = no frames (a shed)
``module``     a width comes in steps of this
``limits``     what a typed size, or a typed number of doors, may be
``eaves``      S / M / L -> (lowest, highest); a crane or a high door may raise it by up to ``lift``
``roofs``      ((roof, lowest pitch, highest pitch), weight)
``wall``       the outer walls' thickness; ``plinth`` = the plinth's height
``door``       S / M / L -> (kind, width, height) of the big doors; ``doors`` = how many; ``front`` = where they may be
``personnel``  personnel doors: how many (more come by themselves where the way out would be long)
``windows``    "low" (at eye height), "high" (a strip under the eaves), "none"
``lights``     chance of roof lights in a sloped roof
``crane``      S / M / L -> (chance, capacities, how many on the runway at most)
``annex``      chance of a lower part with offices at the far end; ``mezz`` S / M / L -> chance of a mezzanine
``looks``      (set of looks of ``core/workshop_sets.py``, weight)
``things``     what stands inside
=============  =========================================================================================================
"""

from __future__ import annotations

SIZES = ("S", "M", "L")
SIZE_WORDS = {"S": "Small", "M": "Medium", "L": "Large"}
ORDER = ("shed", "small", "machine", "fabrication", "assembly", "warehouse", "shipyard")

_NO = {"S": (0.0, (), 0), "M": (0.0, (), 0), "L": (0.0, (), 0)}
_NONE = {"S": 0.0, "M": 0.0, "L": 0.0}

_V1 = {
    "shed": dict(
        words="Shed", tip="A garden or yard shed: one door, a window, a bench.",
        size={"S": (3.0, 2.4), "M": (4.0, 3.0), "L": (6.0, 4.0)}, bay=None, module=0.2,
        limits={"length": (2.0, 12.0), "width": (1.8, 8.0), "eaves": (1.9, 3.0),
                "doors": (1, 1), "door_width": (0.8, 2.6), "door_height": (1.8, 2.6)},
        eaves={"S": (2.1, 2.3), "M": (2.2, 2.4), "L": (2.3, 2.6)}, lift=0.3,
        roofs=((("pitched", 18.0, 32.0), 5), (("mono", 5.0, 10.0), 2), (("flat", 0.0, 0.0), 1)),
        wall=0.10, plinth=0.12,
        door={"S": ("door", 0.9, 2.0), "M": ("door", 0.9, 2.0), "L": ("double", 1.6, 2.0)}, doors=(1, 1),
        front=(("gable", 1), ("side", 1)), personnel=(0, 0), windows="low", lights=0.0, crane=_NO, annex=0.0,
        mezz=_NONE, looks=(("timber", 4), ("farm", 4), ("brickworks", 1)), things=("workbench", "shelf", "bin")),
    "small": dict(
        words="Small workshop", tip="A garage or a one-man workshop with one big door.",
        size={"S": (2, 7.0), "M": (3, 9.0), "L": (4, 12.0)}, bay=4.5, module=0.5,
        limits={"length": (5.0, 40.0), "width": (4.0, 18.0), "eaves": (2.6, 7.0),
                "doors": (0, 6), "door_width": (2.0, 6.0), "door_height": (2.0, 5.0)},
        eaves={"S": (3.2, 3.8), "M": (3.5, 4.2), "L": (4.0, 4.8)}, lift=1.8,
        roofs=((("pitched", 10.0, 16.0), 4), (("pitched", 28.0, 38.0), 2), (("flat", 0.0, 0.0), 1)),
        wall=0.25, plinth=0.3,
        door={"S": ("sectional", 2.8, 2.7), "M": ("sectional", 3.0, 3.0), "L": ("sectional", 3.5, 3.5)}, doors=(1, 1),
        front=(("gable", 2), ("side", 1)), personnel=(1, 1), windows="low", lights=0.2,
        crane={"S": (0.0, (1.0,), 1), "M": (0.0, (1.0,), 1), "L": (0.0, (1.0, 2.0), 1)}, annex=0.0, mezz=_NONE,
        looks=(("brickworks", 3), ("concrete70", 2), ("farm", 1), ("logistics", 1), ("assembly", 1), ("timber", 2)),
        things=("workbench", "cabinet", "bin", "pallet")),
    "machine": dict(
        words="Machine shop", tip="A row of low windows, a big door, offices at one end.",
        size={"S": (4, 15.0), "M": (6, 20.0), "L": (8, 24.0)}, bay=6.0, module=1.0,
        limits={"length": (10.0, 120.0), "width": (8.0, 36.0), "eaves": (3.5, 14.0),
                "doors": (0, 12), "door_width": (2.0, 10.0), "door_height": (2.0, 9.0)},
        eaves={"S": (5.0, 5.6), "M": (5.5, 6.2), "L": (6.0, 7.0)}, lift=3.5,
        roofs=((("pitched", 5.0, 8.0), 6), (("flat", 0.0, 0.0), 2), (("sawtooth", 20.0, 27.0), 2)),
        wall=0.30, plinth=1.0,
        door={"S": ("sectional", 4.0, 4.0), "M": ("sectional", 4.0, 4.5), "L": ("sectional", 4.5, 4.5)}, doors=(1, 2),
        front=(("gable", 2), ("side", 1)), personnel=(1, 2), windows="low", lights=0.6,
        crane={"S": (0.3, (1.0, 2.0, 3.2), 1), "M": (0.5, (2.0, 3.2, 5.0), 1), "L": (0.6, (3.2, 5.0, 8.0), 1)},
        annex=0.7, mezz={"S": 0.2, "M": 0.4, "L": 0.5},
        looks=(("assembly", 3), ("logistics", 2), ("concrete70", 2), ("brickworks", 1), ("timber", 1)),
        things=("workbench", "cabinet", "bin", "pallet")),
    "fabrication": dict(
        words="Fabrication hall", tip="Welding and steel work: high windows, wide doors at the end, a crane.",
        size={"S": (6, 18.0), "M": (9, 24.0), "L": (13, 30.0)}, bay=6.0, module=1.0,
        limits={"length": (15.0, 200.0), "width": (10.0, 45.0), "eaves": (5.0, 20.0),
                "doors": (0, 20), "door_width": (2.0, 16.0), "door_height": (2.0, 14.0)},
        eaves={"S": (8.5, 9.5), "M": (9.5, 11.0), "L": (10.5, 12.0)}, lift=2.5,
        roofs=((("pitched", 5.0, 8.0), 1),), wall=0.30, plinth=1.5,
        door={"S": ("roller", 5.0, 5.0), "M": ("roller", 5.5, 5.5), "L": ("roller", 6.0, 6.0)}, doors=(1, 3),
        front=(("gable", 1),), personnel=(1, 2), windows="high", lights=0.8,
        crane={"S": (1.0, (5.0, 8.0, 10.0), 1), "M": (1.0, (10.0, 12.5, 16.0), 2), "L": (1.0, (16.0, 20.0, 25.0), 2)},
        annex=0.4, mezz={"S": 0.1, "M": 0.25, "L": 0.3},
        looks=(("shipyard", 3), ("concrete70", 2), ("logistics", 2), ("assembly", 1)),
        things=("steel_rack", "screen", "bin", "workbench", "pallet")),
    "assembly": dict(
        words="Assembly hall", tip="High and clean: big machines are put together here under heavy cranes.",
        size={"S": (6, 24.0), "M": (10, 30.0), "L": (14, 34.0)}, bay=7.5, module=1.0,
        limits={"length": (20.0, 250.0), "width": (12.0, 60.0), "eaves": (7.0, 30.0),
                "doors": (0, 20), "door_width": (2.0, 25.0), "door_height": (2.0, 22.0)},
        eaves={"S": (13.0, 15.0), "M": (15.0, 18.0), "L": (17.0, 20.0)}, lift=3.0,
        roofs=((("pitched", 5.0, 7.0), 3), (("flat", 0.0, 0.0), 1)), wall=0.35, plinth=1.5,
        door={"S": ("roller", 8.0, 8.0), "M": ("roller", 9.0, 9.0), "L": ("roller", 10.0, 10.0)}, doors=(1, 2),
        front=(("gable", 1),), personnel=(2, 3), windows="high", lights=0.8,
        crane={"S": (1.0, (25.0, 32.0, 40.0), 1), "M": (1.0, (32.0, 40.0, 50.0), 2), "L": (1.0, (40.0, 50.0), 2)},
        annex=0.6, mezz={"S": 0.4, "M": 0.5, "L": 0.5},
        looks=(("assembly", 5), ("logistics", 3), ("shipyard", 1)), things=("workbench", "cabinet", "pallet", "bin")),
    "warehouse": dict(
        words="Warehouse", tip="A row of loading doors along the yard, racking inside, no windows.",
        size={"S": (5, 24.0), "M": (10, 36.0), "L": (16, 60.0)}, bay=7.5, module=1.0,
        limits={"length": (15.0, 300.0), "width": (10.0, 120.0), "eaves": (4.5, 20.0),
                "doors": (0, 40), "door_width": (2.0, 8.0), "door_height": (2.0, 8.0)},
        eaves={"S": (8.0, 9.0), "M": (10.0, 11.0), "L": (11.0, 12.5)}, lift=1.0,
        roofs=((("pitched", 4.0, 6.0), 1), (("flat", 0.0, 0.0), 1)), wall=0.30, plinth=1.2,
        door={"S": ("sectional", 3.0, 3.2), "M": ("sectional", 3.0, 3.2), "L": ("sectional", 3.0, 3.2)},
        doors=(2, 40), share=(0.45, 0.85), front=(("side", 1),), personnel=(1, 3), windows="none", lights=0.9,
        crane=_NO, annex=0.45, mezz={"S": 0.25, "M": 0.0, "L": 0.0}, max_span=30.0,
        looks=(("logistics", 6), ("assembly", 1), ("concrete70", 2)), things=("racking", "pallet")),
    "shipyard": dict(
        words="Shipyard hall", tip="A ship's section goes through its door: 24 m high and more.",
        size={"S": (8, 30.0), "M": (12, 34.0), "L": (18, 50.0)}, bay=10.0, module=1.0,
        limits={"length": (40.0, 400.0), "width": (18.0, 90.0), "eaves": (14.0, 45.0),
                "doors": (0, 10), "door_width": (2.0, 60.0), "door_height": (2.0, 38.0)},
        eaves={"S": (24.0, 28.0), "M": (28.0, 32.0), "L": (32.0, 38.0)}, lift=4.0,
        roofs=((("pitched", 5.0, 6.0), 3), (("flat", 0.0, 0.0), 1)), wall=0.40, plinth=2.0,
        door={"S": ("roller", 20.0, 18.0), "M": ("roller", 24.0, 22.0), "L": ("roller", 36.0, 27.0)}, doors=(1, 1),
        front=(("gable", 1),), personnel=(2, 4), windows="high", lights=0.6,
        crane={"S": (1.0, (40.0, 50.0), 2), "M": (1.0, (50.0,), 2), "L": (1.0, (50.0,), 2)}, annex=0.6,
        mezz=_NONE, looks=(("shipyard", 6), ("logistics", 1), ("assembly", 1)),
        things=("steel_rack", "screen", "pallet", "bin")),
}

TABLES = {1: _V1}
RULES = max(TABLES)                     # what a new workshop is made with


def table(rules: int = RULES) -> dict:
    return TABLES[rules]


# ----------------------------------------------------------------------------------------------------------------------
# sizes every kind shares
# ----------------------------------------------------------------------------------------------------------------------

PERSONNEL = (1.0, 2.1)
WINDOW_LOW = (1.2, 1.0)                 # height, sill
WINDOW_SHED = (0.9, 0.7, 1.0)           # width, height, sill
# the column section that goes with an eaves height, and its depth and width (European wide-flange sections)
COLUMNS = ((5.0, "HEA 160", 0.152, 0.160), (8.0, "HEA 240", 0.230, 0.240), (12.0, "HEA 300", 0.290, 0.300),
           (18.0, "HEA 400", 0.390, 0.300), (1e9, "HEA 500", 0.490, 0.300))

# what stands inside: length, depth, height – the same names as the props where there is one (0860d makes the shapes)
THINGS = {"workbench": (2.0, 0.75, 0.9), "cabinet": (1.0, 0.5, 2.0), "bin": (1.2, 0.8, 0.8), "pallet": (1.2, 0.8, 1.0),
          "shelf": (1.5, 0.4, 1.8), "screen": (2.0, 0.5, 1.9), "steel_rack": (6.0, 1.4, 3.0),
          "racking": (2.8, 2.3, 6.0), "desk": (1.6, 0.8, 0.75)}
THING_WORDS = {"workbench": "Workbench", "cabinet": "Tool cabinet", "bin": "Waste bin", "pallet": "Pallet",
               "shelf": "Shelf", "screen": "Welding screen", "steel_rack": "Steel rack", "racking": "Pallet racking",
               "desk": "Desk"}
