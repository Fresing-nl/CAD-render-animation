"""Interior ironmongery. Sizes in metres, references in tasks/1037/e/REF.md."""

from . import kit

GAS_RADIUS = 0.15
GUARD = 0.086
SKIRT = 0.49
FOOT_HALF = 0.055, 0.044


def cylinder(b, d, y, f):
    """Dished steel heads with a welded equator, rolled foot and open valve guard."""

    def turn(label, mat, profile):
        p = kit.revolve(label, mat, profile, 24, "z", closed=True)
        b.put(p.moved(t=(-d, y, f)), both=True)

    r = GAS_RADIUS
    turn(
        "GAS BOTTLE",
        "red_hose",
        [
            (0.041, 0.059),
            (0.11, 0.076),
            (0.14, 0.109),
            (r, 0.145),
            (r, 0.49),
            (0.142, 0.534),
            (0.12, 0.562),
            (0.083, 0.58),
            (0.04, 0.597),
            (0.018, 0.597),
            (0.018, 0.059),
        ],
    )
    turn("BOTTLE FOOT", "case_red", [(0.106, 0.03), (0.114, 0.03), (0.114, 0.082), (0.106, 0.082)])
    turn("BOTTLE WELD", "case_red", [(r, 0.302), (r + 0.002, 0.305), (r, 0.308)])
    for s in (-1, 1):
        b.rod(
            "VALVE GUARD",
            "red_hose",
            [
                (d + s * GUARD, y + u, f + z)
                for u, z in ((-0.042, 0.566), (-0.042, 0.703), (-0.032, 0.714), (0.037, 0.714), (0.053, 0.690), (0.053, 0.55))
            ],
            0.010,
            8,
            both=True,
        )
    b.rod("VALVE WHEEL", "brass", [(d, y, f + 0.663), (d, y, f + 0.683)], 0.034, 12, both=True)
    b.rod("GAS UNION", "brass", [(d, y - 0.064, f + 0.645), (d, y - 0.083, f + 0.645)], 0.015, 6, both=True)


def sockets(b, d, y, z):
    """One lid clipped shut, one open with the contact wells visible."""
    b.box("SOCKET BOX", "dark", (d - 0.08, d + 0.08), (y - 0.036, y + 0.002), (z - 0.045, z + 0.045), 0.006, both=True)
    for i, x in enumerate((d - 0.038, d + 0.038)):
        b.rod("LID HINGE", "steel", [(x - 0.028, y - 0.043, z + 0.034), (x + 0.028, y - 0.043, z + 0.034)], 0.005, 6, both=True)
        if i:
            b.box("SOCKET LID", "black", (x - 0.032, x + 0.032), (y - 0.042, y - 0.036), (z - 0.033, z + 0.034), 0, both=True)
            b.box("LID TAB", "grey", (x - 0.015, x + 0.015), (y - 0.048, y - 0.040), (z - 0.033, z - 0.025), 0, both=True)
        else:
            b.run(
                "SOCKET LID",
                "black",
                [(y - 0.039, z + 0.036), (y - 0.10, z + 0.062), (y - 0.103, z + 0.056), (y - 0.042, z + 0.03)],
                x - 0.032,
                x + 0.032,
                both=True,
            )
            b.rod("SOCKET INSERT", "plate_white", [(x, y - 0.035, z), (x, y - 0.041, z)], 0.025, 12, both=True)
            for s in (-1, 1):
                b.rod("PIN WELL", "black", [(x + s * 0.0095, y - 0.041, z), (x + s * 0.0095, y - 0.042, z)], 0.0035, 6, both=True)


def lamp(b, a, e, y, z, both, half=0.05):
    if b.v.close:
        for x in (a + 0.014, e - 0.014):
            b.box("LAMP CAP", "dark", (x - 0.014, x + 0.014), (y - half, y + half), (z - 0.027, z + 0.013), 0, both=both)
        for u in (y - half + 0.003, y + half - 0.003):
            b.box("LAMP BEZEL", "alu", (a + 0.028, e - 0.028), (u - 0.003, u + 0.003), (z - 0.026, z - 0.019), 0, both=both)


def canopy(b, d, y, e, z, top):
    """Pinned sockets at the wall and eaves. Tape stitched over the panel seams."""
    b.rod("CANOPY SEAM", "grey", [(d, y, z - 0.007), (d, e - 0.018, top - 0.007)], 0.006, 5, both=True)
    for u, h in ((y + 0.04, z), (e - 0.045, top)):
        b.box("RAFTER SOCKET", "galv", (d - 0.039, d + 0.039), (u - 0.037, u + 0.037), (h - 0.075, h - 0.009), 0, both=True)
        b.rod("RAFTER PIN", "steel", [(d - 0.046, u, h - 0.04), (d + 0.046, u, h - 0.04)], 0.009, 6, both=True)


def platform(b, L, y, z0, hi, tip):
    """Tread channels and edge markers carried by the two leaves, including when tilted."""
    # When stowed, the tip's flutes reach to L - .057. Allow 1.5 mm between the two treads.
    h = hi - tip + 0.08
    while h < hi - 0.05:
        b.box("PLATFORM GRIP", "bar_cast", (L - 0.0555, L - 0.0535), (-y + 0.106, y - 0.106), (h, h + 0.016), 0, node="way")
        h += 0.16
    for node, a, e, x in (("way", z0 + 0.04, hi - 0.035, L - 0.054), ("way_tip", hi - tip + 0.04, hi - 0.035, L - 0.062)):
        if e <= a:
            continue
        sign = 1 if node == "way_tip" else -1
        b.box(
            "PLATFORM EDGE", "yellow_hose", (x - 0.0005 * sign, x + 0.001 * sign), (y - 0.097, y - 0.068), (a, e), 0, both=True, node=node
        )
        for h in (a + 0.026, e - 0.026):
            b.rod("EDGE SCREW", "steel", [(x + 0.0025 * sign, y - 0.082, h), (x, y - 0.082, h)], 0.006, 6, both=True, node=node)


def stall(b, at, outline, length, f):
    """Replaceable rubber skirt and edge strips, pivot stem and bolted foot."""
    b.upright("STALL SKIRT", "dark", outline(0.03, length - 0.03, 0.005), f + 0.55 - SKIRT, f + 0.555)
    for u in (0.06, length - 0.06):
        for h in (0.59, 1.38):
            b.rod("PAD FASTENER", "stainless", [(*at(u, x), f + h) for x in (-0.026, 0.026)], 0.011, 8)
    for h in (0.63, 1.34):
        b.rod("PIVOT SLEEVE", "steel", [(*at(0), f + h + t) for t in (-0.055, 0.055)], 0.031, 12)
        b.rod("PIVOT BRACKET", "galv", [(*at(0), f + h), (at(0)[0], at(0)[1] - 0.062, f + h)], 0.016, 8)
    b.upright("STALL FOOT", "steel", outline(length - FOOT_HALF[0], length + FOOT_HALF[0], FOOT_HALF[1]), f, f + 0.014)
    for side in (-1, 1):
        b.rod("PAD PIPING", "black", [(*at(u, side * 0.022), f + 1.39) for u in (0.028, length - 0.028)], 0.004, 6)


def gate(b, d, w, z, height, t):
    for q in (0.12, 0.80):
        h = z + height * q
        b.rod("GATE PIN", "steel", [(d, w, h - 0.045), (d, w, h + 0.045)], 0.011, 10, both=True)
    b.rod("GATE BOLT", "stainless", [(d + 0.023, -0.082, t - 0.085), (d + 0.023, 0.082, t - 0.085)], 0.009, 8)
    b.rod("BOLT GRIP", "black", [(d + 0.023, 0.06, t - 0.085), (d + 0.058, 0.06, t - 0.04)], 0.011, 8)
    b.box("KICK RETURN", "galv", (d - 0.009, d + 0.009), (0.02, w), (z + 0.042, z + 0.06), 0, both=True)


def spotlight(b, d, y, z):
    for s in (-1, 1):
        b.rod(
            "LAMP YOKE",
            "steel",
            [
                (d, y + 0.12, z - 0.113),
                (d + s * 0.094, y + 0.115, z - 0.125),
                (d + s * 0.094, y + 0.015, z - 0.291),
                (d + s * 0.06, y + 0.015, z - 0.291),
            ],
            0.009,
            6,
            both=True,
        )
        b.rod("YOKE BOLT", "galv", [(d + s * 0.09, y + 0.015, z - 0.291), (d + s * 0.104, y + 0.015, z - 0.291)], 0.014, 6, both=True)
    b.rod(
        "LAMP LEAD",
        "black",
        [(d, y + 0.11, z - 0.24), (d + 0.06, y + 0.20, z - 0.20), (d + 0.09, y + 0.19, z - 0.115), (d + 0.045, y + 0.12, z - 0.10)],
        0.006,
        5,
        both=True,
        spline=3,
    )


def book_rail(b, a, e, y, z, node):
    """A retaining rod trapped in ferrules in the two gables."""
    b.rod("BOOK RAIL", "stainless", [(x, y, z) for x in (a, e)], 0.007, 6, both=True, node=node)
    for x in (a, e):
        b.box("RAIL FERRULE", "steel", (x - 0.009, x + 0.009), (y - 0.012, y + 0.012), (z - 0.012, z + 0.012), 0, both=True, node=node)


def couch(b, p, q, y, f, node):
    """Cushion piping, headrest pivot and the edges of the removable access panel."""
    b.rod("COUCH PIPING", "dark", [(x, y - 0.70, f + 0.595) for x in (p + 0.03, q - 0.03)], 0.003, 6, both=True, node=node)
    for r, mat, end in ((0.035, "galv", 0.705), (0.012, "steel", 0.712)):
        b.rod("HEADREST PIVOT", mat, [(p + 0.51, y - w, f + 0.62) for w in (0.676, end)], r, 12, both=True, node=node)
    b.across(
        "COUCH PANEL", "plate_white", kit.rect(p + 0.22, f + 0.09, q - 0.22, f + 0.48, 0.02, 3), y - 0.627, y - 0.619, both=True, node=node
    )
    for x in (p + 0.26, q - 0.26):
        for z in (f + 0.13, f + 0.44):
            b.rod("PANEL SCREW", "steel", [(x, y - 0.63, z), (x, y - 0.626, z)], 0.006, 6, both=True, node=node)


def rack_lip(b, d, y, z):
    """Turned up edge and return to keep the removable cash boxes on their shelf."""
    b.run(
        "RACK LIP",
        "alu",
        [
            (y - 0.491, z - 0.004),
            (y - 0.491, z + 0.034),
            (y - 0.482, z + 0.034),
            (y - 0.482, z + 0.031),
            (y - 0.488, z + 0.031),
            (y - 0.488, z - 0.004),
        ],
        d + 0.010,
        d + 0.590,
        both=True,
    )


def drawer_wheel(b, d, y, f, node):
    b.rod("DRAWER CASTOR", "black", [(d + x, y, f + 0.019) for x in (-0.014, 0.014)], 0.019, 12, both=True, node=node)
    for s in (-1, 1):
        b.box("DRAWER FORK", "steel", (d + s * 0.014, d + s * 0.018), (y - 0.01, y + 0.01), (f + 0.012, f + 0.051), 0, both=True, node=node)


def gas_feed(b, c, d, w, y, k, f):
    """Separate flexible pigtails to the two inlets of a changeover valve on the lining."""
    x = c + 0.34
    end = x + (0.062 if k else -0.062)
    if b.v.close and not k:
        b.box("GAS SELECTOR", "steel", (x - 0.072, x + 0.072), (y - 0.055, y + 0.002), (f + 0.765, f + 0.835), 0, both=True)
        b.rod("SELECTOR KNOB", "black", [(x, y - 0.053, f + 0.8), (x, y - 0.078, f + 0.8)], 0.021, 12, both=True)
    if b.v.close:
        b.rod("GAS INLET", "brass", [(end, y - 0.037, f + 0.738), (end, y - 0.037, f + 0.77)], 0.012, 6, both=True)
    b.rod(
        "GAS HOSE",
        "yellow_hose",
        [
            (d, w - 0.070, f + 0.645),
            (d, w - 0.098, f + 0.728),
            (d, w + 0.021, f + 0.776),
            (end, y - 0.037, f + 0.745) if b.v.close else (end, y, f + 0.80),
        ],
        0.008,
        8,
        both=True,
        spline=5 if b.v.close else 0,
    )
