"""Study 0635 prototype: the kinds of workshop and what makes each look right, as numbers (would be the table in
``core/workshop_gen.py``). Metres, tonnes, degrees. The report's section 1 names the sources behind these ranges; they
are typical values for pictures, not a design.

Per kind:
  size       S / M / L -> (bays along the length, span) – the length is bays x ``bay``
  bay        frame spacing (the column grid along the length); None = no frames (a shed)
  eaves      S / M / L -> (low, high)
  roofs      weighted: ("pitched", lowest pitch, highest pitch) | ("flat",)
  walls / roof_mats / floors   weighted material names (0621's list will replace these names)
  door       S / M / L -> (kind, width, height) of the big door; doors = how many (low, high)
  windows    "low" (eye height), "high" (a strip under the eaves), "none"
  crane      S / M / L -> (chance, capacities to pick from, how many at most)
  annex      chance of a lower second room (offices / stores) at the far gable
  mezz       S / M / L -> chance of a mezzanine with stairs
  things     what stands inside (placed things the user can move or delete)
"""

from __future__ import annotations

SIZES = ("S", "M", "L")

KINDS = {
    "shed": dict(
        title="Shed", bay=None, module=0.2,
        size={"S": (3.0, 2.4), "M": (4.0, 3.0), "L": (6.0, 4.0)},           # length, width (no bays)
        eaves={"S": (1.9, 2.1), "M": (2.0, 2.2), "L": (2.1, 2.4)},
        roofs=[(("pitched", 15, 25), 3), (("flat",), 1)],
        walls=[("timber_boards", 4), ("metal_green", 2), ("metal_grey", 2)],
        roof_mats=[("roof_felt", 3), ("roof_sheet_grey", 2), ("roof_sheet_red", 1)],
        floors=[("concrete", 1)], wall_t=0.10, plinth=0.12,
        door={"S": ("door", 0.9, 1.95), "M": ("door", 0.9, 2.0), "L": ("double", 1.6, 2.0)}, doors=(1, 1),
        personnel=(0, 0), windows="low", window_share=0.5, roof_lights=0.0,
        crane={"S": (0, (), 0), "M": (0, (), 0), "L": (0, (), 0)}, annex=0.0,
        mezz={"S": 0, "M": 0, "L": 0}, things=("shelf", "bin"), lamps="bulkhead"),
    "small": dict(
        title="Small workshop", bay=4.5, module=0.5,
        size={"S": (2, 7.0), "M": (3, 9.0), "L": (4, 12.0)},
        eaves={"S": (3.2, 3.8), "M": (3.5, 4.2), "L": (4.0, 4.8)},
        roofs=[(("pitched", 10, 15), 4), (("flat",), 1)],
        walls=[("brick_red", 3), ("brick_yellow", 1), ("metal_grey", 3), ("metal_blue", 2), ("metal_white", 1)],
        roof_mats=[("roof_sheet_grey", 3), ("roof_sheet_red", 1), ("roof_fibre_cement", 2)],
        floors=[("concrete", 3), ("epoxy", 1)], wall_t=0.25, plinth=0.3,
        door={"S": ("sectional", 3.0, 3.0), "M": ("sectional", 3.0, 3.0), "L": ("sectional", 3.5, 3.5)}, doors=(1, 1),
        personnel=(1, 1), windows="low", window_share=0.6, roof_lights=0.2,
        crane={"S": (0, (), 0), "M": (0, (), 0), "L": (0.25, (1.0, 2.0), 1)}, annex=0.0,
        mezz={"S": 0, "M": 0, "L": 0}, things=("workbench", "cabinet", "bin", "pallet"), lamps="linear"),
    "machine": dict(
        title="Machine shop", bay=6.0, module=1.0,
        size={"S": (4, 15.0), "M": (6, 20.0), "L": (8, 24.0)},
        eaves={"S": (5.0, 5.6), "M": (5.5, 6.2), "L": (6.0, 7.0)},
        roofs=[(("pitched", 5, 8), 3), (("flat",), 1)],
        walls=[("metal_grey", 3), ("metal_white", 2), ("metal_blue", 2), ("sandwich_white", 2)],
        roof_mats=[("roof_sheet_grey", 4), ("roof_membrane", 1)],
        floors=[("epoxy", 3), ("concrete", 1)], wall_t=0.30, plinth=1.2,
        door={"S": ("sectional", 4.0, 4.2), "M": ("sectional", 4.0, 4.5), "L": ("sectional", 4.5, 4.5)}, doors=(1, 2),
        personnel=(1, 2), windows="low", window_share=0.5, roof_lights=0.5,
        crane={"S": (0.3, (1.0, 2.0, 3.2), 1), "M": (0.5, (2.0, 3.2, 5.0), 1), "L": (0.6, (3.2, 5.0), 1)}, annex=0.7,
        mezz={"S": 0.2, "M": 0.4, "L": 0.5}, things=("workbench", "cabinet", "bin", "pallet", "walkway"),
        lamps="linear"),
    "fabrication": dict(
        title="Fabrication hall", bay=6.0, module=1.0,
        size={"S": (6, 18.0), "M": (9, 24.0), "L": (13, 30.0)},
        eaves={"S": (8.5, 9.5), "M": (9.5, 11.0), "L": (10.5, 12.0)},
        roofs=[(("pitched", 5, 8), 1)],
        walls=[("metal_grey", 3), ("metal_blue", 2), ("metal_green", 1), ("metal_white", 1)],
        roof_mats=[("roof_sheet_grey", 1)],
        floors=[("concrete", 1)], wall_t=0.30, plinth=1.5,
        door={"S": ("roller", 5.0, 5.0), "M": ("roller", 5.5, 5.5), "L": ("roller", 6.0, 6.0)}, doors=(1, 3),
        personnel=(1, 2), windows="high", window_share=0.5, roof_lights=0.8,
        crane={"S": (1.0, (5.0, 8.0, 10.0), 1), "M": (1.0, (10.0, 12.5, 16.0), 2), "L": (1.0, (16.0, 20.0, 25.0), 2)},
        annex=0.4, mezz={"S": 0.1, "M": 0.25, "L": 0.3},
        things=("steel_rack", "screen", "bin", "workbench", "pallet", "walkway"), lamps="highbay"),
    "assembly": dict(
        title="Assembly hall", bay=7.5, module=1.0,
        size={"S": (6, 24.0), "M": (10, 30.0), "L": (14, 36.0)},
        eaves={"S": (13.0, 15.0), "M": (15.0, 18.0), "L": (17.0, 20.0)},
        roofs=[(("pitched", 5, 7), 1)],
        walls=[("metal_grey", 3), ("metal_white", 2), ("metal_blue", 1), ("sandwich_white", 1)],
        roof_mats=[("roof_sheet_grey", 1)],
        floors=[("concrete", 2), ("epoxy", 1)], wall_t=0.35, plinth=2.0,
        door={"S": ("roller", 8.0, 8.0), "M": ("roller", 9.0, 9.0), "L": ("roller", 10.0, 10.0)}, doors=(1, 2),
        personnel=(2, 3), windows="high", window_share=0.6, roof_lights=0.8,
        crane={"S": (1.0, (32.0, 40.0), 1), "M": (1.0, (50.0, 63.0, 80.0), 2), "L": (1.0, (80.0, 100.0), 2)},
        annex=0.6, mezz={"S": 0.4, "M": 0.5, "L": 0.5},
        things=("workbench", "cabinet", "pallet", "bin", "walkway"), lamps="highbay"),
    "warehouse": dict(
        title="Warehouse", bay=7.5, module=1.0,
        size={"S": (5, 24.0), "M": (10, 36.0), "L": (16, 60.0)},
        eaves={"S": (8.0, 9.0), "M": (10.0, 11.0), "L": (11.0, 12.5)},
        roofs=[(("pitched", 4, 6), 2), (("flat",), 2)],
        walls=[("metal_grey", 2), ("metal_white", 3), ("sandwich_white", 2), ("metal_blue", 1)],
        roof_mats=[("roof_sheet_grey", 2), ("roof_membrane", 2)],
        floors=[("concrete", 1)], wall_t=0.30, plinth=1.2,
        door={"S": ("sectional", 3.0, 3.2), "M": ("sectional", 3.0, 3.2), "L": ("sectional", 3.0, 3.2)},
        doors=(2, 99),                                   # a row of dock doors: as many as fit, see workshop_gen
        personnel=(1, 3), windows="none", window_share=0.0, roof_lights=0.9,
        crane={"S": (0, (), 0), "M": (0, (), 0), "L": (0, (), 0)}, annex=0.3,
        mezz={"S": 0.1, "M": 0.2, "L": 0.2}, things=("racking", "pallet", "walkway"), lamps="highbay",
        max_span=30.0),                                  # wider: inner column rows and a flat roof
    "shipyard": dict(
        title="Shipyard hall", bay=10.0, module=1.0,
        size={"S": (8, 30.0), "M": (12, 40.0), "L": (18, 50.0)},
        eaves={"S": (24.0, 28.0), "M": (28.0, 34.0), "L": (32.0, 38.0)},
        roofs=[(("pitched", 5, 6), 1)],
        walls=[("metal_grey", 2), ("metal_blue", 3), ("metal_white", 2)],
        roof_mats=[("roof_sheet_grey", 1)],
        floors=[("concrete", 1)], wall_t=0.40, plinth=2.0,
        door={"S": ("roller", 22.0, 20.0), "M": ("roller", 30.0, 24.0), "L": ("roller", 38.0, 28.0)}, doors=(1, 1),
        personnel=(2, 4), windows="high", window_share=0.7, roof_lights=0.6,
        crane={"S": (1.0, (50.0, 80.0), 2), "M": (1.0, (100.0, 150.0), 2), "L": (1.0, (150.0, 200.0), 2)},
        annex=0.5, mezz={"S": 0.0, "M": 0.0, "L": 0.0},
        things=("steel_rack", "screen", "pallet", "bin", "walkway"), lamps="highbay"),
}

ORDER = ("shed", "small", "machine", "fabrication", "assembly", "warehouse", "shipyard")

# real sizes shared by every kind (0258): personnel door, window, stairs
PERSONNEL = (1.0, 2.1)
WINDOW_LOW = (1.5, 1.2, 1.0)          # width, height, sill
WINDOW_SHED = (0.9, 0.7, 1.0)
WINDOW_HIGH_H = 1.2
