"""Equipment in the mobile workshop. Dimensions in metres, from tasks/1037/e/REF.md."""

from .interior_wheels import ratchet

JACK_LENGTH = 0.78
CAN_LENGTH, CAN_DEPTH, CAN_HEIGHT = 0.345, 0.165, 0.468


def jack(b, d, y, f):
    """Stowed flat in two floor channels. The pump handle clips beside the frame."""

    def rod(label, mat, pts, r, n=8):
        b.rod(label, mat, [(d + x, y + u, f + h) for x, u, h in pts], r, n, both=True)

    def pin(x, h, r, w, mat="steel"):
        rod("JACK PIN", mat, [(x, -w, h), (x, w, h)], r)

    for s in (-1, 1):
        u = y + s * 0.125
        b.across(
            "JACK FRAME",
            "case_red",
            [
                (d + x, f + h)
                for x, h in ((0.035, 0.035), (0.73, 0.035), (0.756, 0.115), (0.69, 0.18), (0.48, 0.18), (0.25, 0.068), (0.035, 0.06))
            ],
            u - 0.006,
            u + 0.006,
            both=True,
        )
        for x, r in ((0.05, 0.040), (0.708, 0.036)):
            rod("JACK WHEEL", "black", [(x, s * w, r) for w in (0.132, 0.161)], r, 12)
            b.box("JACK STOP", "galv", (d + x - 0.06, d + x - 0.042), (u - 0.042, u + 0.042), (f, f + 0.036), 0, both=True)
        b.box("JACK STOP", "galv", (d + 0.01, d + JACK_LENGTH), (y + s * 0.17 - 0.004, y + s * 0.17 + 0.004), (f, f + 0.035), 0, both=True)
    b.across(
        "JACK ARM",
        "case_red",
        [(d + x, f + h) for x, h in ((0.075, 0.035), (0.53, 0.08), (0.56, 0.14), (0.50, 0.15), (0.17, 0.065), (0.075, 0.06))],
        y - 0.066,
        y + 0.066,
        both=True,
    )
    for mat, z, r in (("steel", 0.057, 0.072), ("rubber", 0.069, 0.061)):
        rod("JACK SADDLE", mat, [(0.116, 0, z), (0.116, 0, z + 0.014)], r, 14)
    rod("JACK RAM", "steel", [(0.69, 0, 0.066), (0.55, 0, 0.108)], 0.038)
    rod("JACK HANDLE", "chrome", [(0.06, 0.099, 0.070), (0.72, 0.099, 0.193)], 0.014)
    rod("JACK GRIP", "black", [(0.58, 0.099, 0.167), (0.74, 0.099, 0.197)], 0.018)
    pin(0.687, 0.177, 0.015, 0.125)
    rod("PUMP SOCKET", "steel", [(0.661, 0, 0.131), (0.745, 0, 0.235)], 0.031, 10)
    rod("SOCKET BORE", "black", [(0.743, 0, 0.233), (0.750, 0, 0.242)], 0.025, 10)
    for x in (0.083, 0.116, 0.149):
        rod("SADDLE GROOVE", "dark", [(x, -0.037, 0.083), (x, 0.037, 0.083)], 0.003, 5)
    for x, h in ((0.05, 0.040), (0.708, 0.036), (0.535, 0.121)):
        pin(x, h, 0.015, 0.169, "galv")
    for s in (-1, 1):
        b.box("JACK CLIP", "galv", (d + 0.48, d + 0.51), (y + s * 0.15 - 0.005, y + s * 0.15 + 0.005), (f, f + 0.194), 0, both=True)
    b.box("JACK CLIP", "galv", (d + 0.48, d + 0.51), (y - 0.155, y + 0.155), (f + 0.18, f + 0.194), 0, both=True)


def fuel_can(b, d, y, f):
    """Two stampings, pressed ribs, rolled seam and three hollow handles in a wall cradle."""
    a, e, w = d - CAN_LENGTH / 2, d + CAN_LENGTH / 2, y - CAN_DEPTH
    outline = [
        (a, f + 0.015),
        (a + 0.015, f),
        (e - 0.015, f),
        (e, f + 0.015),
        (e, f + 0.367),
        (e - 0.016, f + 0.39),
        (a + 0.143, f + 0.4),
        (a + 0.022, f + 0.37),
        (a, f + 0.35),
    ]
    b.across("FUEL CAN", "case_green", outline, w, y, both=True, bevel=0.006)
    for s in (-1, 1):
        b.rod(
            "CAN PRESSING",
            "case_green",
            [(d + s * x, w, f + z) for x, z in ((-0.132, 0.055), (-0.048, 0.145), (-0.038, 0.213), (-0.126, 0.326))],
            0.009,
            6,
            both=True,
        )
    for offset in (0.032, 0.082, 0.132):
        b.rod(
            "CAN HANDLE",
            "case_green",
            [
                (a + x, w + offset, f + h)
                for x, h in ((0.111, 0.384), (0.151, 0.444), (0.18, CAN_HEIGHT - 0.013), (0.287, 0.455), (0.315, 0.439), (0.33, 0.378))
            ],
            0.013,
            8,
            both=True,
        )
    b.rod("CAN CAP", "black", [(a + 0.06, w + 0.08, f + 0.368), (a + 0.051, w + 0.08, f + 0.399)], 0.037, 12, both=True)
    b.box("CAN CLASP", "steel", (a + 0.044, a + 0.058), (w + 0.031, w + 0.127), (f + 0.394, f + 0.407), 0.002, both=True)
    b.box("CAN CRADLE", "galv", (a - 0.007, e + 0.007), (w - 0.012, w + 0.002), (f, f + 0.043), 0, both=True)
    b.box("CAN SEAM", "case_green", (a - 0.002, e + 0.002), (w + 0.080, w + 0.085), (f + 0.015, f + 0.35), 0, both=True)
    b.box("CAN BELT", "strap", (a - 0.004, e + 0.004), (w - 0.014, w - 0.009), (f + 0.165, f + 0.20), 0, both=True)
    for x in (a - 0.004, e + 0.004):
        b.box("CAN BELT", "strap", (x - 0.002, x + 0.002), (w - 0.013, y + 0.002), (f + 0.165, f + 0.20), 0, both=True)
    ratchet(b, d + 0.05, w - 0.014, f + 0.182, wall=True)


def parked(b, a, end, y, floor):
    """Only free wall beyond the rack, stopping before the lift and its controls."""
    if not b.v.close or end - a < 0.82:
        return
    jack(b, a, y - 0.425, floor)
    fuel_can(b, a + 0.28, y, floor)


def drawer(b, a, e, y, lo, hi, open_by):
    """Folded lip and label carrier. One pulled out far enough to see the runners and stop."""
    f = y - open_by
    b.box("CUPBOARD DOOR", "case_blue", (a, e), (f - 0.016, f + 0.001), (lo, hi), 0, both=True)
    b.run(
        "CUPBOARD GRIP",
        "alu",
        [
            (f - 0.016, hi - 0.039),
            (f - 0.016, hi - 0.012),
            (f - 0.045, hi - 0.012),
            (f - 0.045, hi - 0.028),
            (f - 0.041, hi - 0.028),
            (f - 0.041, hi - 0.016),
            (f - 0.020, hi - 0.016),
            (f - 0.020, hi - 0.039),
        ],
        a + 0.018,
        e - 0.018,
        both=True,
    )
    if hi - lo > 0.09:
        b.box("DRAWER LABEL", "plate_white", (a + 0.05, a + 0.12), (f - 0.018, f - 0.015), (hi - 0.071, hi - 0.046), 0, both=True)
    if open_by:
        b.box("DRAWER BED", "dark", (a + 0.009, e - 0.009), (f, y + 0.001), (lo + 0.012, lo + 0.021), 0, both=True)
        for k in range(7):
            x = a + 0.06 + k * 0.039
            b.rod("DRAWER SOCKET", "chrome", [(x, f + 0.055, lo + 0.021), (x, f + 0.055, lo + 0.045)], 0.009 + k * 0.001, 6, both=True)
        for x in (a + 0.014, e - 0.014):
            b.box("DRAWER SIDE", "steel", (x - 0.005, x + 0.005), (f, y + 0.001), (lo + 0.018, hi - 0.01), 0, both=True)
            b.box("DRAWER RUNNER", "galv", (x - 0.011, x + 0.011), (f + 0.005, y + 0.003), (lo + 0.025, lo + 0.047), 0, both=True)
            b.box("RUNNER STOP", "black", (x - 0.012, x + 0.012), (f + 0.003, f + 0.012), (lo + 0.022, lo + 0.050), 0, both=True)


def outline(b, d, y, t, long, e):
    """Painted silhouette of the ring, shank and open jaw behind its hook."""
    g = t - long
    line = [
        (e + 0.005, t + 0.009),
        (e + 0.007, t - 2 * e),
        (0.012, t - 2 * e - 0.01),
        (0.012, g + 0.018),
        (e + 0.006, g - 0.007),
        (e + 0.003, g - 0.041),
        (e * 0.33, g - 0.041),
        (e * 0.33, g - 0.018),
    ]
    b.across("TOOL OUTLINE", "dark", [(d + x, z) for x, z in line] + [(d - x, z) for x, z in line[::-1]], y - 0.001, y + 0.001, both=True)


def vice_fixings(b, d, y, z):
    b.rod("VICE SWIVEL", "case_blue", [(d, y + 0.09, z), (d, y + 0.09, z + 0.020)], 0.090, 24, both=True)
    b.rod("SWIVEL RING", "steel", [(d, y + 0.09, z + 0.019), (d, y + 0.09, z + 0.026)], 0.084, 24, both=True)
    for x in (d - 0.071, d + 0.071):
        for u in (y + 0.056, y + 0.124):
            b.rod("VICE BOLT", "steel", [(x, u, z + 0.019), (x, u, z + 0.033)], 0.009, 6, both=True)
    for x in (d - 0.085, d + 0.085):
        b.rod("VICE STOP", "steel", [(x - 0.006, y - 0.06, z + 0.068), (x + 0.006, y - 0.06, z + 0.068)], 0.009, 8, both=True)


def tool_clip(b, d, y, t, hammer):
    """Bent pegs support the hammer head. The driver collar rests in a folded clip."""
    if hammer:
        for x in (d - 0.03, d + 0.03):
            b.rod(
                "HAMMER PEG", "galv", [(x, y - 0.012, t - 0.044), (x, y - 0.052, t - 0.044), (x, y - 0.052, t - 0.030)], 0.005, 6, both=True
            )
    else:
        b.rod("TOOL COLLAR", "steel", [(d, y - 0.027, t - 0.10), (d, y - 0.027, t - 0.085)], 0.016, 8, both=True)
        for x in (d - 0.010, d + 0.010):
            b.box("TOOL CLIP", "galv", (x - 0.004, x + 0.004), (y - 0.048, y - 0.012), (t - 0.108, t - 0.100), 0, both=True)


def air_reel(b, d, y, f):
    """Reel cheeks, centre pin and a regulator neck between tank and hose."""
    for q in (y - 0.059, y - 0.166):
        b.rod("REEL FLANGE", "case_red", [(d, q, f + 1.20), (d, q + 0.007, f + 1.20)], 0.14, 20, both=True)
    b.rod("REEL ARBOR", "steel", [(d, y - 0.19, f + 1.20), (d, y - 0.046, f + 1.20)], 0.023, 8, both=True)
    b.rod("REGULATOR NECK", "galv", [(d, y - 0.27, f + 1.0), (d, y - 0.27, f + 1.04)], 0.025, 10, both=True)
