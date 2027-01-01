"""The kinds of mountain (task 1035a), as numbers: what ``core/mountain_shape`` draws below the 30 m of the height data and
what ``blender/mountain_pieces`` paints it with. **No Blender.** A new kind is a new row; no code knows a kind by its name.
Where the numbers come from: ``tasks/1035/REF-a.md`` (photos, tables, and which are guesses).

Units: metres, degrees, shares 0 … 1. Colours are linear RGB, as ``core/ground_looks``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    # what makes it known from 5 km, 500 m, 5 m (shown to the user, checked on the pictures)
    far: str
    near: str
    close: str

    # ---- shape
    gully: tuple = (95.0, 46.0, 22.0)       # m from one gully to the next: the large ones, their branches, theirs
    cut: tuple = (0.10, 0.09, 0.07)         # how deep each is, as a share of that distance x the slope
    crest: float = 0.6                      # 0 = round ridges, 1 = knife edges
    vee: float = 1.0                        # the spur between two gullies: < 1 sharp, > 1 round
    soil: tuple = (34.0, 44.0)              # up to the first slope (deg) all soil, from the second on all bare rock
    wall: float = 50.0                      # deg: from here rock stands as a wall and gets pieces of its own

    # ---- the rock's layers and joints
    beds: tuple = ()                        # ((thickness, hardness 0 … 1), …) from the bottom up, again and again
    stairs: tuple = ()                      # … and the thick ones that make steps in the whole slope
    bed_share: float = 0.0                  # how much of these steps is drawn (0 = none)
    dip: tuple = (0.0, 0.0)                 # deg the layers lean, compass direction they fall to
    fold: float = 0.0                       # m the layers wave up and down over some 400 m
    joint: tuple = (9.0, 3.2, 1.1)          # m: the rock's blocks, large to small
    tilt: float = 0.5                       # 0 = blocks with faces along the wall, 1 = broken any way
    stick: float = 1.6                      # m from the deepest crack to the face that stands out most (half in, half out)
    upright: float = 1.0                    # > 1: blocks taller than wide (columns, flutes); < 1: flat ones
    plates: float = 0.3                     # how much one sees thin layers in it close by
    smooth: float = 0.0                     # 1 = ground by ice: large smooth slabs, few edges

    # ---- what lies on it
    scree: float = 0.6                      # how much falls: 0 = none
    scree_deg: tuple = (27.0, 38.0)         # the slopes it lies on
    stone: tuple = (0.12, 0.9)              # m: the stones of the scree, small … large
    blocks: float = 6.0                     # large blocks per 1000 m2 of scree's foot
    field: float = 0.0                      # block fields on gentle slopes: share of the land they take
    ledge: float = 0.5                      # grass on the ledges of the walls
    snow: float = 1.0                       # 0 = never any
    snow_shift: float = 0.0                 # m its snow lies higher (+) or lower than its latitude says
    ice: bool = False                       # glaciers may be guessed where no map says
    tree_shift: float = 0.0                 # m the tree line lies higher (+) or lower than its latitude says
    tree_width: float = 160.0               # m of height over which the wood thins out
    wood: tuple = ()                        # ((plant id, share), …) of the wood, for who has no better list (1035j)
    woods: float = 0.8                      # how much of the land under the tree line has wood on it
    dwarf: tuple = ()                       # … of the belt above it
    stream: float = 3.0e4                   # m2 of land above it that make a stream in a gully (0 = dry)

    # ---- looks
    rock: tuple = ((0.150, 0.143, 0.132), (0.235, 0.225, 0.208), (0.070, 0.067, 0.064))     # usual, pale (fresh), dark (wet, old)
    tint: tuple = ()                        # one colour per bed (multiplies); () = none
    lichen: tuple = ((0.120, 0.125, 0.085), 0.25)
    streak: float = 0.35                    # dark water streaks down the walls
    scree_col: tuple = (0.215, 0.205, 0.190)
    turf: tuple = ((0.085, 0.098, 0.030), (0.165, 0.142, 0.060))        # green, dry
    soil_col: tuple = (0.120, 0.092, 0.064)
    grain: float = 1.0                      # how rough close by
    stain: tuple = ((0.2, 0.12, 0.07), 0.0) # rust or ochre where a piece broke off: colour, share of the rock
    holes: float = 0.0                      # hollows that water has eaten into it (limestone)
    joints_far: float = 1.0                 # how much of its cracks still shows from far away
    bush: float = 0.0                       # m: the green is not grass but shrub and fern of this size
    treads: float = 0.0                     # small level steps across grassy slopes (sheep and frost)


KINDS: dict[str, Kind] = {k.id: k for k in (
    Kind("high_alps", "High Alps",
         "Sharp horns and saw-tooth ridges, snow and ice above 2,800 m, a green trough valley below.",
         "Ribs and gullies that all run down to grey scree fans; snow left in the gullies.",
         "Split grey gneiss and slate, cracks a hand wide, orange and grey-green lichen.",
         gully=(120.0, 52.0, 24.0), cut=(0.13, 0.12, 0.09), crest=1.0, vee=0.85, soil=(33.0, 43.0), wall=49.0,
         beds=((9.0, 0.7), (5.0, 0.35), (12.0, 0.9), (4.0, 0.3)), stairs=((30.0, 0.8), (18.0, 0.4)), bed_share=0.25, dip=(38.0, 160.0), fold=30.0,
         joint=(11.0, 3.6, 1.2), tilt=0.35, plates=0.0, stick=3.6, upright=1.5, scree=0.9, stone=(0.10, 1.0), field=0.05, blocks=7.0, ledge=0.45, ice=True,
         wood=(("spruce", 0.55), ("larch", 0.45)), woods=0.7, dwarf=(("dwarf_pine", 0.7), ("juniper", 0.3)),
         rock=((0.142, 0.130, 0.115), (0.235, 0.217, 0.192), (0.055, 0.052, 0.050)), stain=((0.165, 0.112, 0.070), 0.05), lichen=((0.150, 0.130, 0.060), 0.22),
         scree_col=(0.205, 0.188, 0.165)),
    Kind("fjord_wall", "Norwegian fjord wall",
         "A deep trough with walls that stand in the water, a high rounded plateau above, thin white falls.",
         "Large slabs ground smooth by ice, dark wet streaks from top to bottom, birch on every ledge.",
         "Banded grey gneiss, rounded edges, moss in the cracks.",
         gully=(170.0, 66.0, 28.0), cut=(0.14, 0.12, 0.07), crest=0.3, vee=1.15, soil=(42.0, 54.0), wall=53.0,
         beds=((14.0, 0.8), (3.0, 0.4)), stairs=((44.0, 0.95), (15.0, 0.2), (70.0, 1.0), (20.0, 0.25)), bed_share=0.6, dip=(13.0, 300.0), fold=45.0,
         joint=(17.0, 6.0, 1.6), tilt=0.3, plates=0.0, stick=3.2, upright=1.6, smooth=0.12, scree=0.8, stone=(0.2, 1.8), field=0.03, blocks=9.0, ledge=0.85,
         tree_shift=-150.0, wood=(("silver_birch", 0.75), ("spruce", 0.25)), woods=0.85, dwarf=(("mountain_birch", 0.6), ("dwarf_birch", 0.4)), stream=2.2e4,
         rock=((0.115, 0.111, 0.106), (0.215, 0.208, 0.198), (0.026, 0.026, 0.028)), lichen=((0.075, 0.080, 0.048), 0.4), streak=1.0, stain=((0.140, 0.098, 0.066), 0.02),
         scree_col=(0.185, 0.180, 0.172), turf=((0.062, 0.088, 0.024), (0.125, 0.118, 0.045))),
    Kind("british_hills", "Scottish and Welsh hills",
         "Long rounded backs of brown and green without a tree, broken by a few dark crags.",
         "Grass and heather down to the burn; crags in short steps, screes of small grey stones.",
         "Rough dark rock with pale lichen rings, tussocks between.",
         gully=(110.0, 48.0, 20.0), cut=(0.17, 0.14, 0.08), crest=0.15, vee=1.35, soil=(31.0, 41.0), wall=45.0,
         beds=((7.0, 0.8), (6.0, 0.35), (4.0, 0.7), (9.0, 0.3)), stairs=((22.0, 0.85), (18.0, 0.25)), bed_share=0.7, dip=(14.0, 120.0), fold=18.0,
         joint=(7.0, 2.6, 0.9), tilt=0.35, plates=0.0, stick=3.0, upright=1.1, scree=0.55, stone=(0.08, 0.6), field=0.04, blocks=4.0, ledge=0.9,
         tree_shift=-250.0, tree_width=120.0, wood=(("scots_pine", 0.6), ("silver_birch", 0.4)), woods=0.07, dwarf=(("heather", 0.7), ("bilberry", 0.3)), stream=2.5e4,
         rock=((0.090, 0.086, 0.081), (0.165, 0.158, 0.148), (0.042, 0.041, 0.042)), lichen=((0.300, 0.305, 0.270), 0.25), streak=0.5, treads=1.0,
         scree_col=(0.175, 0.168, 0.160), turf=((0.082, 0.096, 0.030), (0.150, 0.118, 0.052))),
    Kind("south_limestone", "Limestone of the south",
         "A flat high land that breaks off in one or two long white walls, with a wooded slope under each.",
         "Pale walls with grey and orange streaks, caves under the roofs, dry scrub on the ledges.",
         "White limestone, sharp runnels, orange where a piece broke off.",
         gully=(105.0, 44.0, 20.0), cut=(0.10, 0.10, 0.07), crest=0.35, vee=1.1, soil=(35.0, 46.0), wall=48.0,
         beds=((16.0, 1.0), (3.0, 0.25), (11.0, 0.95), (6.0, 0.3), (22.0, 1.0), (4.0, 0.2)), stairs=((46.0, 1.0), (15.0, 0.2), (72.0, 1.0), (30.0, 0.2)), bed_share=0.8, dip=(4.0, 200.0), fold=8.0,
         joint=(10.0, 3.4, 1.2), tilt=0.15, plates=0.5, holes=1.0, stick=3.6, upright=1.5, scree=0.7, stone=(0.06, 0.5), blocks=5.0, ledge=0.5,
         snow_shift=250.0, tree_shift=-250.0, wood=(("forest_pine", 0.45), ("oak", 0.35), ("hazel", 0.2)), woods=0.6, dwarf=(("juniper", 0.6), ("thorn_bush", 0.4)), stream=0.0,
         rock=((0.390, 0.365, 0.320), (0.560, 0.530, 0.470), (0.170, 0.165, 0.158)),
         tint=((1.0, 1.0, 1.0), (0.80, 0.74, 0.64), (1.05, 1.02, 0.97), (0.86, 0.79, 0.66), (1.0, 0.98, 0.95), (0.78, 0.70, 0.58)),
         lichen=((0.190, 0.188, 0.178), 0.35), streak=0.9, stain=((0.400, 0.255, 0.125), 0.22), scree_col=(0.440, 0.415, 0.365), turf=((0.088, 0.092, 0.036), (0.225, 0.182, 0.092)),
         soil_col=(0.215, 0.165, 0.110)),
    Kind("desert_table", "Desert table and canyon",
         "Flat-topped red tables with an upright rim over a skirt of rubble, on a bare plain.",
         "Level bands of red, orange and cream; upright cracks and pillars in the rim, blocks on the skirt.",
         "Sandstone in thin plates, black desert varnish running down, sand in every corner.",
         gully=(80.0, 34.0, 15.0), cut=(0.13, 0.13, 0.10), crest=0.4, vee=0.9, soil=(34.0, 43.0), wall=46.0,
         beds=((46.0, 0.95), (5.0, 0.2), (3.0, 0.75), (7.0, 0.25), (4.0, 0.7), (6.0, 0.2)), stairs=((30.0, 0.9), (18.0, 0.15), (52.0, 1.0), (24.0, 0.25), (16.0, 0.8), (22.0, 0.1)), bed_share=0.9, dip=(1.0, 40.0), fold=3.0,
         joint=(13.0, 4.5, 1.4), tilt=0.05, plates=0.9, joints_far=0.25, stick=3.8, upright=3.4, scree=0.35, stone=(0.10, 1.2), field=0.06, blocks=14.0, ledge=0.0,
         snow=0.0, tree_shift=900.0, tree_width=400.0, wood=(), dwarf=(("sagebrush", 0.6), ("creosote", 0.4)), stream=0.0,
         rock=((0.400, 0.158, 0.076), (0.520, 0.245, 0.130), (0.120, 0.052, 0.034)),
         tint=((0.96, 0.92, 0.90), (0.80, 0.68, 0.64), (1.12, 1.18, 1.22), (0.86, 0.74, 0.70), (1.05, 1.25, 1.45), (0.74, 0.62, 0.58)),
         lichen=((0.060, 0.032, 0.026), 0.0), streak=1.0, scree_col=(0.390, 0.175, 0.095),
         turf=((0.385, 0.165, 0.084), (0.440, 0.215, 0.118)), soil_col=(0.420, 0.200, 0.108)),
    Kind("volcano", "Volcano",
         "One cone that steepens to the top, crater in it, grooves that spread out from it like a fan.",
         "Dark ash slopes at one angle, lava ribs between the grooves, small side cones.",
         "Black and rust-red cinders, blistered lava with sharp edges.",
         gully=(130.0, 50.0, 20.0), cut=(0.17, 0.13, 0.07), crest=0.3, vee=1.0, soil=(42.0, 54.0), wall=44.0,
         beds=((5.0, 0.9), (4.0, 0.15), (9.0, 0.9), (7.0, 0.2)), dip=(0.0, 0.0), fold=14.0,
         joint=(5.0, 1.9, 0.7), tilt=0.6, plates=0.0, stick=2.8, upright=1.1, scree=1.6, scree_deg=(20.0, 40.0), stone=(0.04, 0.5), blocks=3.0, ledge=0.0,
         snow_shift=700.0, tree_shift=-1750.0, tree_width=350.0, wood=(("forest_pine", 1.0),), woods=0.35, dwarf=(("thorn_bush", 0.6), ("gorse", 0.4)), stream=0.0,
         rock=((0.058, 0.047, 0.042), (0.110, 0.084, 0.070), (0.022, 0.019, 0.018)),
         tint=((1.0, 1.0, 1.0), (1.6, 0.95, 0.78), (0.85, 0.86, 0.88), (1.5, 1.05, 0.80)),
         lichen=((0.220, 0.215, 0.180), 0.12), streak=0.2, scree_col=(0.052, 0.041, 0.037), stain=((0.128, 0.056, 0.038), 0.12),
         turf=((0.038, 0.034, 0.026), (0.030, 0.025, 0.022)), soil_col=(0.120, 0.060, 0.042)),
    Kind("tropical", "Green tropical mountain",
         "Narrow green blades of ridges and deep flutes, green to the very top, cloud on them.",
         "Upright green flutes side by side, bare brown rock only where it slid.",
         "Fern and moss over weathered red-brown basalt.",
         gully=(85.0, 40.0, 19.0), cut=(0.22, 0.20, 0.15), crest=1.0, vee=0.65, soil=(59.0, 72.0), wall=65.0,
         beds=((6.0, 0.7), (5.0, 0.35)), dip=(5.0, 90.0), fold=12.0,
         joint=(4.6, 1.5, 0.5), tilt=1.0, plates=0.0, stick=2.6, upright=0.8, scree=0.08, stone=(0.1, 0.8), blocks=1.0, ledge=1.0,
         snow=0.0, tree_shift=0.0, tree_width=500.0, wood=(("meranti", 0.35), ("kapok", 0.2), ("tree_fern", 0.25), ("fan_palm", 0.2)), woods=0.9, dwarf=(("tree_fern", 0.65), ("fan_palm", 0.35)), stream=1.5e4,
         rock=((0.098, 0.070, 0.050), (0.165, 0.120, 0.085), (0.034, 0.028, 0.024)), bush=2.2, lichen=((0.050, 0.068, 0.020), 0.4), stain=((0.150, 0.070, 0.040), 0.12), streak=0.5,
         scree_col=(0.130, 0.092, 0.066), turf=((0.028, 0.055, 0.011), (0.060, 0.080, 0.020)), soil_col=(0.150, 0.066, 0.036)),
    Kind("wooded_range", "Low wooded range",
         "Soft dark backs one behind the other, wood to the top, meadows in the valley.",
         "One roof of trees; a few block fields and small crags look out of it.",
         "Mossy rounded granite blocks, brown leaves.",
         gully=(140.0, 58.0, 24.0), cut=(0.08, 0.06, 0.03), crest=0.0, vee=1.5, soil=(38.0, 48.0), wall=46.0,
         joint=(5.0, 2.2, 0.9), tilt=0.3, plates=0.0, stick=2.4, upright=0.8, smooth=0.35, scree=0.2, stone=(0.3, 1.6), field=0.07, blocks=4.0, ledge=0.9,
         tree_shift=0.0, wood=(("spruce", 0.45), ("beech", 0.35), ("silver_fir", 0.2)), woods=0.9, dwarf=(("bilberry", 1.0),), stream=3.0e4,
         rock=((0.175, 0.160, 0.142), (0.265, 0.245, 0.215), (0.070, 0.066, 0.060)), lichen=((0.075, 0.095, 0.028), 0.6), streak=0.4,
         scree_col=(0.200, 0.188, 0.168), turf=((0.050, 0.070, 0.020), (0.110, 0.100, 0.040))),
)}


def kind(k) -> Kind:
    if isinstance(k, Kind):
        return k
    if k not in KINDS:
        raise ValueError(f"There is no kind of mountain '{k}'")
    return KINDS[k]


# ------------------------------------------------------------------------------------- by latitude: trees, snow, ice

# (degrees from the equator, height m): between them a straight line. Sources and guesses: tasks/1035/REF-a.md
TREE_LINE = ((0, 3500), (20, 3900), (30, 3900), (38, 2900), (43, 2150), (46.5, 2100), (50, 1500), (57, 800), (61, 1050), (65, 750), (69, 450), (72, 0))
ICE_LINE = ((0, 5000), (15, 5400), (30, 5700), (38, 3900), (46.5, 2950), (50, 2500), (57, 1750), (62, 1550), (68, 1150), (75, 500), (82, 0))
# the lowest lasting snow as metres under the ice line: January … December of the northern half
SNOW_DOWN = (2350, 2250, 2050, 1650, 1150, 650, 250, 0, 150, 750, 1550, 2150)
SIDE = 150.0                        # m: snow lies so much lower on the side away from the sun and higher on the other


def _line(table, lat: float) -> float:
    a = min(abs(float(lat)), 90.0)
    for (l0, h0), (l1, h1) in zip(table, table[1:]):
        if a <= l1:
            return h0 + (h1 - h0) * (a - l0) / (l1 - l0)
    return float(table[-1][1])


def tree_line(k, lat: float) -> float:
    """m above the sea where the wood ends (the middle of the belt in which it thins out)."""
    return _line(TREE_LINE, lat) + kind(k).tree_shift


def snow_line(k, lat: float, month: float) -> float:
    """m above the sea from which snow lies in that ``month`` (1 … 12, parts of a month allowed); inf = never any."""
    k = kind(k)
    if k.snow <= 0:
        return math.inf
    m = (float(month) - 1.0 + (6.0 if lat < 0 else 0.0)) % 12.0
    i = int(m)
    down = SNOW_DOWN[i] + (SNOW_DOWN[(i + 1) % 12] - SNOW_DOWN[i]) * (m - i)
    down *= min(abs(lat) / 40.0, 1.0)                       # near the equator the months are alike
    return _line(ICE_LINE, lat) - down + k.snow_shift


def ice_line(k, lat: float) -> float:
    return _line(ICE_LINE, lat) + max(kind(k).snow_shift, 0.0)


# ------------------------------------------------------------------------------------------------- which kind is it

def guess(z, step: float, lat: float, country: str = "", dry: float = 0.5, volcano: bool = False) -> tuple:
    """(kind id, how sure 0 … 1, why) for heights ``z`` (m above the sea, every ``step`` m) at latitude ``lat``. ``dry`` 0
    (rain forest) … 1 (desert), ``volcano`` = the map has one here. A guess: the user's choice wins."""
    import numpy as np
    z = np.asarray(z, float)
    gy, gx = np.gradient(z, step)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    high, rise, steep = float(np.percentile(z, 99)), float(np.percentile(z, 99) - np.percentile(z, 1)), float(np.percentile(slope, 90))
    c = country.upper()
    if volcano:
        return "volcano", 0.9, "the map has a volcano here"
    if dry > 0.8:
        return "desert_table", 0.6, "a desert"
    if abs(lat) < 24 and dry < 0.6:
        return "tropical", 0.7, "between the tropics, with rain"
    if c in ("GB", "IE") or (54 < lat < 59 and high < 1400 and c not in ("NO", "SE")):
        return ("british_hills", 0.8 if c else 0.5, "Britain or Ireland") if rise > 150 else ("wooded_range", 0.3, "low hills")
    if (c == "NO" or abs(lat) > 58) and rise > 400:
        return "fjord_wall", 0.7, "a steep high land in the far north"
    if high > tree_line("high_alps", lat) + 250 and steep > 33:
        return "high_alps", 0.7, "steep, and well above the tree line"
    if abs(lat) < 45.2 and steep > 30:
        return "south_limestone", 0.45, "a steep land of the south"
    return "wooded_range", 0.5, "below the tree line"


def problems() -> list:
    """What is wrong in the table, in words (a test asks: none)."""
    out = []
    for k in KINDS.values():
        if len(k.gully) != len(k.cut) or any(a <= b for a, b in zip(k.gully, k.gully[1:])):
            out.append(f"{k.id}: the gullies must become smaller, each with its depth")
        if not 0 < k.soil[0] < k.soil[1] < 90 or not 30 <= k.wall < 90:
            out.append(f"{k.id}: slopes")
        if k.tint and len(k.tint) != len(k.beds):
            out.append(f"{k.id}: one colour per layer")
        if not k.far or not k.near or not k.close:
            out.append(f"{k.id}: what one knows it by")
        for c in (*k.rock, *k.turf, k.scree_col, k.soil_col, k.lichen[0]):
            if not all(0.0 <= v <= 0.9 for v in c):
                out.append(f"{k.id}: a colour outside 0 … 0.9")
        if len(k.gully) and max(k.cut) > 0.3:
            out.append(f"{k.id}: gullies deeper than the slope they are in")
    return out
