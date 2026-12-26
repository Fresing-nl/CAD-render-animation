"""Study 0571: the invented two-room workshop – ONE description, used for the floor plans (DXF / PDF / picture) and as
the "truth" the traced walls are compared with. Metres, x to the right, y up the plan, origin at the hall's front-left
outer corner. Nothing here is a real building.

Hall (assembly, 26 x 22 m, eaves 9.0 m, pitched roof with roof lights, a 10 t double-girder overhead crane on a runway
along x) and Shop (machine shop, 14 x 22 m, eaves 6.0 m, flat roof, a mezzanine with offices at the back + stairs).
The wall between them is shared (one wall, two rooms).
"""

from __future__ import annotations

OUTER = 0.30          # outer walls: sandwich panel on a concrete plinth
INNER = 0.20          # the wall between the rooms

# wall centre-line corners (what a user clicks)
NODES = {
    "A": (0.0, 0.0), "B": (26.0, 0.0), "C": (40.0, 0.0),
    "D": (40.0, 22.0), "E": (26.0, 22.0), "F": (0.0, 22.0),
}
WALLS = [("A", "B", OUTER), ("B", "C", OUTER), ("C", "D", OUTER), ("D", "E", OUTER), ("E", "F", OUTER),
         ("F", "A", OUTER), ("B", "E", INNER)]

# openings: (wall a, wall b, centre along the wall from a [m], width, height, sill, kind)
OPENINGS = [
    ("A", "B", 9.0, 5.0, 5.0, 0.0, "roller"),       # the hall's big door (opens as a joint)
    ("A", "B", 20.5, 1.0, 2.1, 0.0, "door"),
    ("B", "C", 7.0, 4.0, 4.2, 0.0, "sectional"),
    ("B", "C", 12.0, 1.0, 2.1, 0.0, "door"),
    ("C", "D", 4.0, 3.0, 1.5, 1.0, "window"),
    ("C", "D", 9.0, 3.0, 1.5, 1.0, "window"),
    ("C", "D", 18.5, 3.0, 1.2, 4.3, "window"),     # mezzanine office window
    ("D", "E", 4.0, 3.0, 1.2, 4.3, "window"),
    ("D", "E", 10.0, 3.0, 1.2, 4.3, "window"),
    ("E", "F", 23.0, 1.0, 2.1, 0.0, "door"),
    ("E", "F", 6.0, 4.0, 1.2, 6.6, "window"),      # high windows in the hall
    ("E", "F", 13.0, 4.0, 1.2, 6.6, "window"),
    ("E", "F", 20.0, 4.0, 1.2, 6.6, "window"),
    ("F", "A", 11.0, 4.0, 4.5, 0.0, "roller"),     # side gate
    ("B", "E", 4.0, 2.0, 2.4, 0.0, "double"),      # double door between the rooms
]

ROOMS = {
    # key = the room's corner nodes (found by the maker), settings the user picks
    "Hall": {"nodes": ("A", "B", "E", "F"), "eaves": 9.0, "roof": "pitched", "pitch_deg": 6.0, "ridge": "x",
             "roof_lights": True, "floor": "concrete", "label": "ASSEMBLY HALL"},
    "Shop": {"nodes": ("B", "C", "D", "E"), "eaves": 6.0, "roof": "flat", "floor": "epoxy",
             "label": "MACHINE SHOP"},
}

# columns of the crane runway (hall, both long walls), HEA 300 at the wall's inside face
RUNWAY_X = [0.5 + 6.25 * k for k in range(5)]
COL_Y = (0.15 + 0.30, 22.0 - 0.15 - 0.30)
COLUMN = 0.30

CRANE = {"room": "Hall", "along": "x", "x0": 0.15, "x1": 25.9, "rail_z": 7.0, "rails_y": COL_Y, "capacity_t": 10.0,
         "girders": 2, "name": "Crane 1"}

MEZZANINE = {"room": "Shop", "x0": 26.1, "x1": 39.85, "y0": 15.0, "y1": 21.85, "deck": 3.2,
             "stairs": {"x0": 29.0, "y": 14.0, "width": 1.0, "dir": "+x"}}

# what else is on the drawing (never built: only to make the plan look like one)
MACHINES = [("VMC", 30.0, 5.0, 3.6, 2.6), ("LATHE", 34.5, 9.0, 4.0, 1.8), ("SAW", 30.5, 10.0, 2.6, 1.2),
            ("WELDING BAY", 3.0, 14.0, 6.0, 5.0), ("ASSEMBLY", 12.0, 7.0, 8.0, 6.0)]
WALKWAYS = [[(14.5, 0.6), (14.5, 4.5), (28.5, 4.5)], [(26.5, 2.5), (38.5, 2.5)]]
MACHINE_SPOT = (31.8, 6.3)      # where the user clicks to put the model (the test mill stands here)
