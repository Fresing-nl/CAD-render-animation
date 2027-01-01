"""Formed shelving, cargo tracks and restraints in body coordinates (metres)."""

import numpy as np

from .kit import rect

SLOT_PITCH = 0.085
TRACK = 0.052, 0.040


def shelves(b, a, e, y, deep, bays, floor, top, heights, colour):
    """The hooks locate in the front slots, with a folded return on the aisle side."""
    f = y - deep
    for d in np.linspace(a, e, bays + 1):
        if b.v.close:
            holes = [
                rect(d - 0.005, h - 0.014, d + 0.005, h + 0.014, 0) for z in heights for h in (z - 0.032, z + 0.036, z + 0.104, z + 0.172)
            ]
            b.across("SHELF POST", "galv", rect(d - 0.016, floor, d + 0.016, top, 0), f + 0.002, f + 0.005, both=True, holes=holes)
            for x in (d - 0.015, d + 0.015):
                b.box("POST RETURN", "galv", (x - 0.001, x + 0.001), (f + 0.005, f + 0.035), (floor, top), 0, both=True)
            b.box("POST FOOT", "steel", (d - 0.026, d + 0.026), (f - 0.011, f + 0.036), (floor, floor + 0.008), 0, both=True)
            for z in heights:
                b.run(
                    "SHELF HOOK",
                    "steel",
                    [
                        (f + 0.013, z - 0.055),
                        (f + 0.013, z - 0.025),
                        (f - 0.004, z - 0.025),
                        (f - 0.004, z - 0.011),
                        (f - 0.010, z - 0.011),
                        (f - 0.010, z - 0.036),
                        (f + 0.007, z - 0.036),
                        (f + 0.007, z - 0.055),
                    ],
                    d - 0.004,
                    d + 0.004,
                    both=True,
                )
                b.box("SHELF BEARER", "steel", (d - 0.011, d + 0.011), (f + 0.03, y - 0.02), (z - 0.038, z - 0.012), 0, both=True)
        else:
            b.box("SHELF POST", "alu", (d - 0.016, d + 0.016), (f + 0.002, f + 0.038), (floor, top), 0, both=True)
        b.box("SHELF POST", "alu", (d - 0.016, d + 0.016), (y - 0.038, y - 0.002), (floor, top), 0, both=True)
    for z in heights:
        if b.v.close:
            b.run(
                "SHELF",
                "galv",
                [
                    (f + 0.035, z),
                    (y - 0.04, z),
                    (y - 0.04, z - 0.025),
                    (y - 0.043, z - 0.025),
                    (y - 0.043, z - 0.003),
                    (f + 0.038, z - 0.003),
                    (f + 0.038, z - 0.022),
                    (f + 0.035, z - 0.022),
                ],
                a,
                e,
                both=True,
            )
            b.run(
                "SHELF EDGE",
                colour,
                [
                    (f - 0.006, z - 0.028),
                    (f - 0.006, z + 0.03),
                    (f + 0.003, z + 0.03),
                    (f + 0.003, z + 0.024),
                    (f - 0.002, z + 0.024),
                    (f - 0.002, z - 0.004),
                    (f + 0.038, z - 0.004),
                    (f + 0.038, z - 0.008),
                    (f - 0.002, z - 0.008),
                    (f - 0.002, z - 0.028),
                ],
                a,
                e,
                both=True,
            )
            for d in (a, e):
                b.box("SHELF STOP", "alu", (d - 0.003, d + 0.003), (f + 0.03, y - 0.03), (z, z + 0.055), 0, both=True)
        else:
            b.box("SHELF", "galv", (a, e), (f, y + 0.001), (z - 0.012, z), 0, both=True)
            b.box("SHELF EDGE", colour, (a, e), (f - 0.006, f + 0.008), (z - 0.028, z + 0.03), 0, both=True)


def rail(f, a, e, y, z):
    """Punched face with a return to the wall. The two tabs go through the selected slot."""
    us = np.arange(a + 0.07, e - 0.05, SLOT_PITCH)
    f.flat(
        "LASHING RAIL",
        "galv",
        rect(a, z - 0.040, e, z + 0.040, 0),
        y - 0.0155,
        y - 0.012,
        holes=[rect(u - 0.010, z - 0.026, u + 0.010, z + 0.026, 0) for u in us],
    )
    if not len(us):
        return
    u = us[-2] if len(us) > 1 else us[0]
    f.box("TRACK FITTING", "steel", (u - 0.008, u + 0.008), (y - 0.030, y - 0.005), (z - 0.025, z + 0.018), 0)
    f.box("TRACK CATCH", "dark", (u - 0.023, u + 0.023), (y - 0.032, y - 0.016), (z - 0.031, z + 0.027), 0.002)
    f.rod(
        "TRACK EYE",
        "stainless",
        [
            (u - 0.015, y - 0.026, z),
            (u - 0.027, y - 0.047, z),
            (u - 0.021, y - 0.069, z),
            (u + 0.021, y - 0.069, z),
            (u + 0.027, y - 0.047, z),
            (u + 0.015, y - 0.026, z),
        ],
        0.005,
        8,
    )
    f.rod("TRACK PIN", "steel", [(u - 0.028, y - 0.025, z), (u + 0.028, y - 0.025, z)], 0.006, 8)


def load_bar(b, d, y, h):
    """Telescopic shank and lever lock. Rubber pressure feet seat against the side lining."""
    # A 60 mm gap less the two 13 mm corner posts leaves 34 mm for the shank.
    b.rod("CARGO BAR", "alu", [(d, -y + 0.027, h), (d, y - 0.255, h)], 0.0165, 12)
    b.rod("BAR EXTENSION", "steel", [(d, y - 0.26, h), (d, y - 0.027, h)], 0.013, 10)
    for side in (-1, 1):
        b.box("BAR PAD", "rubber", (d - 0.043, d + 0.043), (side * y, side * (y - 0.016)), (h - 0.05, h + 0.05), 0)
        b.rod("BAR FOOT", "galv", [(d, side * (y - 0.013), h), (d, side * (y - 0.032), h)], 0.032, 10)
    b.box("BAR LOCK", "galv", (d - 0.0165, d + 0.0165), (y - 0.34, y - 0.23), (h - 0.025, h + 0.025), 0)
    b.rod("BAR LEVER", "case_red", [(d, y - 0.28, h), (d + 0.007, y - 0.35, h + 0.038), (d + 0.007, y - 0.46, h + 0.038)], 0.009, 8)


def hanging(b, a, e, w, top):
    """Extruded C with a bottom slot, sliding shoes and bent hooks with tapered points."""
    h, width = TRACK
    u, z = width / 2, top - 0.14 - h
    profile = [
        (-0.009, 0),
        (-u, 0),
        (-u, h),
        (u, h),
        (u, 0),
        (0.009, 0),
        (0.009, 0.005),
        (u - 0.004, 0.005),
        (u - 0.004, h - 0.004),
        (-u + 0.004, h - 0.004),
        (-u + 0.004, 0.005),
        (-0.009, 0.005),
    ]
    b.run("MEAT RAIL", "alu", [(w + x, z + t) for x, t in profile], a, e)
    for d in (a + 0.01, e - 0.01):
        b.box("RAIL STOP", "galv", (d - 0.01, d + 0.01), (w - u, w + u), (z - 0.004, z + h), 0)
    for i, d in enumerate(np.arange(a + 0.25, e - 0.10, 0.19)):
        d += 0.047 * np.sin(1.7 * i + 5 * w)
        b.box("HOOK SHOE", "steel", (d - 0.022, d + 0.022), (w - 0.015, w + 0.015), (z + 0.005, z + 0.018), 0)
        if d > e - 0.5:  # nearest slides have a locking collar
            b.rod("HOOK COLLAR", "steel", [(d, w, z - 0.013), (d, w, z)], 0.013, 8)
        s = 1 if (i + round(5 * w)) % 4 else -1
        b.rod(
            "MEAT HOOK",
            "stainless",
            [
                (d, w + s * x, z + t)
                for x, t in (
                    (0, 0.014),
                    (0, -0.082),
                    (0.003, -0.095),
                    (0.010, -0.105),
                    (0.020, -0.112),
                    (0.032, -0.114),
                    (0.044, -0.112),
                    (0.054, -0.105),
                    (0.061, -0.095),
                    (0.064, -0.082),
                    (0.064, -0.067),
                )
            ],
            (0.006,) * 7 + (0.005, 0.004, 0.003, 0.001),
            5,
        )


def castor(b, d, y, floor, height, trolley=False):
    """Fork, wheel and pin. The wheel axis runs across a cage, along the body on a trolley."""
    r, name = (0.050, "TROLLEY WHEEL") if trolley else (0.060, "CAGE WHEEL")

    def at(u, v, h):
        return (d + u, y + v, floor + h) if trolley else (d + v, y + u, floor + h)

    b.rod(name, "rubber", [at(-0.013, 0, r), at(0.013, 0, r)], r, 12, both=trolley)
    b.rod("CASTOR AXLE", "steel", [at(-0.024, 0, r), at(0.024, 0, r)], 0.010, 6, both=trolley)
    if trolley:
        b.rod("CASTOR HUB", "steel", [at(-0.014, 0, r), at(0.014, 0, r)], 0.024, 8, both=True)
    for s in (-1, 1):
        b.box("CASTOR FORK", "galv", *zip(at(s * 0.014, -0.012, r - 0.01), at(s * 0.019, 0.012, height)), 0, both=trolley)
    b.box("CASTOR PLATE", "steel", *zip(at(-0.024, -0.027, height - 0.009), at(0.024, 0.027, height)), 0, both=trolley)


def trolley_front(b, a, e, y, f, deep, end):
    if end:
        # The exposed end of the last cart in a row.
        for u in (y + 0.014, y + deep - 0.014):
            b.box("TROLLEY EDGE", "galv", (e - 0.01, e + 0.004), (u - 0.012, u + 0.012), (f + 0.125, f + 1.03), 0, both=True)
            for h in (f + 0.15, f + 1.005):
                b.rod("TROLLEY RIVET", "steel", [(e + 0.003, u, h), (e + 0.007, u, h)], 0.005, 6, both=True)

    for x in (a + 0.008, e - 0.008):
        b.box("TROLLEY FRAME", "stainless", (x - 0.008, x + 0.008), (y - 0.012, y + 0.001), (f + 0.13, f + 1.03), 0, both=True)
    for h in (0.28, 0.84):
        b.rod("TROLLEY HINGE", "galv", [(a + 0.015, y - 0.013, f + h + t) for t in (-0.04, 0.04)], 0.008, 6, both=True)
    b.rod(
        "TROLLEY HANDLE",
        "steel",
        [(x, y + w, f + 0.942) for x, w in ((a + 0.055, -0.007), (a + 0.055, -0.033), (e - 0.055, -0.033), (e - 0.055, -0.007))],
        0.007,
        6,
        both=True,
    )
    b.box("CARD CLIP", "alu", (a + 0.075, a + 0.225), (y - 0.014, y - 0.009), (f + 0.80, f + 0.81), 0, both=True)


def pallet(b, d, y, z):
    """Five deck boards on three cross boards, nine blocks and three bottom skids."""
    for q in (-0.5275, 0, 0.5275):
        h = 0.0725 if q == 0 else 0.050
        x = d + (np.sign(q) * 0.35 if q else 0)
        b.box("PALLET BOARD", "wood", (x - h, x + h), (y - 0.60, y + 0.60), (z, z + 0.022), 0)
        for w in (-0.5275, 0, 0.5275):
            b.box("PALLET BLOCK", "ply_floor", (x - h, x + h), (y + w - 0.0725, y + w + 0.0725), (z + 0.022, z + 0.100), 0)
        b.box("PALLET BOARD", "wood", (d - 0.40, d + 0.40), (y + q - 0.0725, y + q + 0.0725), (z + 0.100, z + 0.122), 0)
    for x, h in ((-0.3275, 0.0725), (-0.1625, 0.050), (0, 0.0725), (0.1625, 0.050), (0.3275, 0.0725)):
        b.box("PALLET BOARD", "wood", (d + x - h, d + x + h), (y - 0.60, y + 0.60), (z + 0.122, z + 0.144), 0)


def bands(b, d, y, z, height, deep):
    """Two tensioned packing bands pass under the outside deck boards through the fork pockets."""
    for x in (d - 0.17, d + 0.17):
        for s in (-1, 1):
            # Descend over the projecting end of the pallet and wrap under the cross boards.
            profile = [
                (deep, height),
                (deep, 0),
                (0.60, 0),
                (0.60, -0.044),
                (0.6008, -0.044),
                (0.6008, 0.0008),
                (deep + 0.0008, 0.0008),
                (deep + 0.0008, height),
            ]
            b.run("PACKING BAND", "mark_green", [(y + s * w, z + h) for w, h in profile], x - 0.009, x + 0.009)
        for h, w in ((z - 0.0448, 0.6008), (z + height, deep + 0.0008)):
            b.box("PACKING BAND", "mark_green", (x - 0.009, x + 0.009), (y - w, y + w), (h, h + 0.0008), 0)


def crate_face(b, d, y, z, colour):
    """A ribbed end with an open handhold. The shell lip carries the next box."""
    holes = [rect(d - 0.064, z + 0.201, d + 0.064, z + 0.244, 0)]
    holes.append(rect(d - 0.158, z + 0.069, d + 0.158, z + 0.158, 0))
    # Moulded web proud of the pierced face, merging into the stacking rims.
    b.box("CRATE RIB", colour, (d - 0.006, d + 0.006), (y - np.sign(y) * 0.006, y + np.sign(y) * 0.008), (z + 0.026, z + 0.189), 0)
    if not b.square_edges:
        b.box("CRATE RIB", colour, (d - 0.168, d + 0.168), (y - np.sign(y) * 0.003, y + np.sign(y) * 0.006), (z + 0.110, z + 0.119), 0)
    b.across(
        "CRATE GRIP",
        colour,
        rect(d - 0.197, z + 0.023, d + 0.197, z + 0.27, 0),
        min(y, y - np.sign(y) * 0.006),
        max(y, y - np.sign(y) * 0.006),
        holes=holes,
    )


def crate_straps(b, d, y, z, height):
    """Two bands over the rows of crates and through the pallet, clear of the handholds."""
    a, e = y - 0.60, y + 0.60
    low, top = z - 0.044, z + height
    for x in (d - 0.105, d + 0.105):
        b.run(
            "CRATE BAND",
            "strap",
            [
                (a, low),
                (a, top),
                (e, top),
                (e, low),
                (e + 0.002, low),
                (e + 0.002, top + 0.002),
                (a - 0.002, top + 0.002),
                (a - 0.002, low),
            ],
            x - 0.008,
            x + 0.008,
        )
        b.box("CRATE BAND", "strap", (x - 0.008, x + 0.008), (a - 0.002, e + 0.002), (low - 0.002, low), 0)


def shelf_belt(b, a, e, y, z):
    """An elastic retaining strap between the outer slotted uprights."""
    b.box("PARCEL BELT", "dark", (a, e), (y - 0.004, y + 0.002), (z - 0.012, z + 0.012), 0, both=True)
    for d in (a, e):
        b.box("BELT END", "steel", (d - 0.014, d + 0.014), (y - 0.007, y + 0.006), (z - 0.016, z + 0.016), 0, both=True)


def mail_tote(b, a, e, y, deep, z):
    """Thin moulded tote with a punched handhold, a return under the grip and a rolled rim."""
    u = y + deep
    b.box("TOTE", "case_blue", (a, e), (y, u), (z, z + 0.006), 0, both=True)
    b.across(
        "TOTE FRONT",
        "case_blue",
        rect(a, z + 0.005, e, z + 0.18, 0),
        y,
        y + 0.006,
        both=True,
        holes=[rect(a + 0.13, z + 0.115, a + 0.25, z + 0.145, 0.009, 2)],
    )
    b.box("TOTE BACK", "case_blue", (a, e), (u - 0.006, u), (z + 0.005, z + 0.18), 0, both=True)
    for x in (a, e - 0.006):
        b.box("TOTE SIDE", "case_blue", (x, x + 0.006), (y + 0.006, u - 0.006), (z + 0.005, z + 0.18), 0, both=True)
    for w in (y, u):
        b.box("TOTE LIP", "case_blue", (a - 0.006, e + 0.006), (w - 0.008, w + 0.008), (z + 0.164, z + 0.185), 0, both=True)
    b.box("TOTE GRIP", "case_blue", (a + 0.125, a + 0.255), (y - 0.005, y + 0.016), (z + 0.145, z + 0.154), 0, both=True)
