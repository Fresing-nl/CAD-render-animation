"""The condition of a machine (tasks 0807b – d, 0848; the owner's wish of 22 Dec 2026): New, Slightly worn, Worn out – plain
Python, no Blender. ``blender/condition.py`` draws it.

**Numbers on the part, not on its colour group:** each part carries how much it gets of each kind of wear (``PROPS``). A
material group is shared by everything of that colour in the project; one crane can be worn out beside a new one in the
same yellow, and it works on the user's own machine as on a crane of 8 Lifting.

**Where it wears** follows what inspectors look at on used cranes. A part has a **role**, read from its name – or, when the
name says nothing, from its look –, and a role says what comes first there:

* SLIDE    boom and outrigger sections that run in one another: bright tracks where the pads run, a grease film, hardly rust
* BEAM     outrigger beams of a carrier: the same tracks, and rust where water and mud sit
* FRAME    chassis, axles, hubs, track frames: dirt from the road and much rust
* FOOT     jacks and their pads: scraped bare, muddy, rusty
* TREAD    track shoes, chains, sprockets, rollers: rubbed bright on their edges through mud and rust
* BED      load bed, chests, racks: scraped by loads, rust in the corners;  STEPS walkways, ladders, decks: boots
* WEIGHT   counterweights: slabs are knocked together at every move, rust runs down from their edges
* JOINT    lugs and pin joints: water stands in them;  HOT the exhaust: heat burns the paint off;  PENDANT stays
* RING     slewing ring, winches: old grease;  SHEAVE, HOOK, BLOCK: bright where the rope and the slings run
* STEEL    the rest of the painted steel;  BODY cab, bonnets, houses, tanks;  SMALL lamps' feet, handles, meters
* BARE     pins, bolts, clamps;  GEAR shackles, chains
* ROPE     wire rope: dark old grease, rust in stretches of its length and at its end fitting
* ROD      chrome rods: dull and oily, never rusty (a rusty rod leaks: such a crane does not lift)
* WOOD, ALU, RUBBER, TYRE, CLOTH, CLEAR (glass, lamps), SIGN: age in their own way, without rust
"""

from __future__ import annotations

import re

CHOICE = "fr_condition"               # on the top of a machine: "SLIGHT" / "WORN" (none = new)

LEVELS = ("NEW", "SLIGHT", "WORN")
LABELS = {"NEW": "New", "SLIGHT": "Slightly worn", "WORN": "Worn out"}
TIPS = {"NEW": "Clean paint, as it left the factory",
        "SLIGHT": "A few years at work: chipped edges, slide marks on the boom sections, dust on the wheels and low parts, a "
                  "first touch of rust where it always starts, a greasy grey hoist rope",
        "WORN": "Many hard years: faded paint, bare steel where parts run and scrape, rust on the frame, the feet, the "
                "counterweight and round the pins with streaks running down, a dirty hoist rope with rust in stretches"}

#: what a part gets, 0 … 1 each: paint gone at the edges, scratches every way, slide marks along the part, edges rubbed
#: bright, paint gone chalky, dirt from the ground up, dust on top, rust in patches, rust running down in streaks, grease
KEYS = ("edge", "scrape", "slide", "polish", "fade", "dirt", "dust", "rust", "streak", "grease")

#: how much of it a slightly worn part has: bright treads and dust come first, rust last
SHARE = dict(edge=0.42, scrape=0.42, slide=0.45, polish=0.85, fade=0.32, dirt=0.60, dust=0.50, rust=0.32, streak=0.28, grease=0.55)

ROLES = {
    #           edge scrape slide polish fade dirt  dust  rust streak grease
    "SLIDE":   (0.60, 0.10, 1.00, 0.00, 0.45, 0.15, 0.35, 0.10, 0.30, 0.70),
    "BEAM":    (0.70, 0.20, 0.60, 0.00, 0.45, 0.25, 0.35, 0.66, 0.50, 0.50),
    "FRAME":   (0.80, 0.30, 0.00, 0.00, 0.35, 1.00, 0.50, 0.75, 0.80, 0.35),
    "FOOT":    (0.95, 1.00, 0.00, 0.30, 0.40, 0.90, 0.55, 0.70, 0.85, 0.00),
    "TREAD":   (0.80, 0.60, 0.00, 1.00, 0.00, 1.00, 0.70, 0.45, 0.30, 0.15),
    "BED":     (0.85, 0.95, 0.00, 0.00, 0.45, 0.45, 0.60, 0.50, 0.75, 0.05),
    "STEPS":   (0.85, 0.80, 0.00, 0.45, 0.35, 0.35, 0.45, 0.50, 0.50, 0.00),
    "WEIGHT":  (1.00, 0.50, 0.00, 0.00, 0.55, 0.30, 0.45, 0.70, 0.85, 0.05),
    "JOINT":   (0.90, 0.30, 0.00, 0.15, 0.45, 0.25, 0.35, 0.68, 0.85, 0.45),
    "HOT":     (0.60, 0.20, 0.00, 0.00, 0.40, 0.10, 0.20, 0.95, 0.60, 0.00),
    "PENDANT": (0.50, 0.20, 0.00, 0.00, 0.40, 0.00, 0.20, 0.62, 0.60, 0.15),
    "RING":    (0.50, 0.10, 0.00, 0.30, 0.15, 0.20, 0.35, 0.35, 0.30, 0.90),
    "SHEAVE":  (0.50, 0.20, 0.00, 0.90, 0.00, 0.10, 0.20, 0.40, 0.30, 0.45),
    "HOOK":    (0.60, 0.60, 0.00, 0.65, 0.10, 0.10, 0.15, 0.45, 0.30, 0.15),
    "BLOCK":   (1.00, 0.80, 0.00, 0.10, 0.50, 0.15, 0.30, 0.55, 0.80, 0.30),
    "STEEL":   (0.80, 0.40, 0.00, 0.00, 0.50, 0.55, 0.45, 0.48, 0.80, 0.30),
    "BODY":    (0.75, 0.35, 0.00, 0.00, 0.55, 0.95, 0.50, 0.42, 0.80, 0.05),
    "SMALL":   (0.40, 0.20, 0.00, 0.00, 0.40, 0.30, 0.30, 0.25, 0.30, 0.05),
    "BARE":    (0.60, 0.35, 0.00, 0.20, 0.00, 0.25, 0.25, 0.38, 0.50, 0.55),
    "GEAR":    (0.60, 0.50, 0.00, 0.30, 0.20, 0.20, 0.25, 0.58, 0.40, 0.25),
    "ROPE":    (0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.20, 0.60, 0.00, 0.85),
    "ROD":     (0.00, 0.00, 0.22, 0.00, 0.00, 0.00, 0.12, 0.00, 0.00, 0.32),
    "WOOD":    (0.00, 0.00, 0.00, 0.00, 0.45, 0.20, 0.38, 0.00, 0.00, 0.62),
    "ALU":     (0.50, 0.70, 0.00, 0.10, 0.35, 0.95, 0.50, 0.00, 0.00, 0.15),
    "RUBBER":  (0.00, 0.00, 0.00, 0.00, 0.55, 0.50, 0.50, 0.00, 0.00, 0.00),
    "TYRE":    (0.00, 0.00, 0.00, 0.00, 0.55, 0.95, 0.55, 0.00, 0.00, 0.00),
    "CLOTH":   (0.00, 0.00, 0.00, 0.00, 0.50, 0.35, 0.30, 0.00, 0.00, 0.15),
    "CLEAR":   (0.00, 0.00, 0.00, 0.00, 0.00, 0.22, 0.12, 0.00, 0.00, 0.00),
    "SIGN":    (0.10, 0.12, 0.00, 0.00, 0.35, 0.40, 0.25, 0.00, 0.00, 0.00),
}

#: the first row that fits a part's name decides (whole words, so PINION is no PIN)
_NAMES = tuple((r, re.compile(p)) for r, p in (
    ("SIGN", r"NAMEPLATE|\bLABEL|\bTAPE\b|NUMBER PLATE|WARNING (PLATE|STRIPE)|HAZARD|\bSIGNS?\b"),
    ("SMALL", r"\b(LAMP|BEACON|LIGHT) (BASE|BRACKET|POST|CAP)\b|CAMERA$|WIND METER|ANEMOMETER|\bHORN\b|CONSOLE"),
    ("CLEAR", r"GLASS|WINDOW|WINDSCREEN$|\bLENS\b|\b(HEAD)?LAMPS?\b|\bLIGHTS?$|BEACON|MIRROR FACE"),
    ("WOOD", r"TIMBER|WOOD|LOAD BED FLOOR|CRANE MAT|OUTRIGGER MAT$|\bPLANK|\bPALLET"),
    ("CLOTH", r"(ROUND|WEB|SOFT) (SLING|LOOP)|WEBBING|\bSTRAPS?\b|BROOM"),
    ("TYRE", r"\bT[YI]RES?\b"),
    ("RUBBER", r"\bHOSES?$|RUBBER|WIPER|AIR SPRING|CHOCK$|\bCONE\b|CONTROL BOX|\bFLAP$|STEERING WHEEL|"
               r"DOOR HANDLE|\bSEAT\b|DASHBOARD|JERRYCAN$|ADDITIVE|AERIAL|PLASTIC|\bCABLE\b(?! REEL)"),
    ("ROPE", r"HOIST ROPE|WIRE ROPE( END| SLING)?$|WIRE SLING( EYE)?( \d+)?$|WINCH LINE$|\bFR (ROPE|DRUM ROPE)\b"),
    ("PENDANT", r"PENDANT (BAR|ROD)|BACK STAY"),
    ("ROD", r"\bROD( [LR])?$|CHROME"),
    ("ALU", r"ALUMINI?UM"),
    ("HOT", r"EXHAUST|CHIMNEY|MUFFLER"),
    ("STEPS", r"\bSTEPS?\b|LADDER|WALKWAY|PLATFORM|\bDECK\b|STAIR|HANDRAIL|\bRAILING"),
    ("TREAD", r"TRACK (SHOE|LINK|ROLLER|PAD)|SPROCKET|\bIDLER|TOP ROLLER"),
    ("FOOT", r"\bJACK\b|(JACK|LEG|REST) PADS?\b|STABILISER LEG|\bFOOT PLATE"),
    ("WEIGHT", r"COUNTERWEIGHT(?! CYLINDER)|BALLAST|LINE WEIGHT"),
    ("SHEAVE", r"SHEAVE( [A-Z]?\d*)?$|\bPULLEY"),
    ("BLOCK", r"HOOK BLOCK$|SHEAVE CHEEK|BLOCK KEEPER"),
    ("HOOK", r"\bHOOK$|HOOK LATCH|\bFR HOOK\b"),
    ("JOINT", r"\bLUG\b|\bCOUPLING\b|GANTRY FOOT|ANCHOR PLATE"),
    ("BARE", r"\bPINS?\b|\bBOLTS?\b|\bNUTS?\b|\bSCREWS?\b|\bWASHERS?\b|CLAMP|SWIVEL|SOCKET|\bCLIP\b|\bSHAFT$|HYDRAULIC PIPE|LASHING RING|"
             r"FERRULE|WEDGE"),
    ("GEAR", r"SHACKLE|\bCHAIN\b|^FORGED|LIFTING EYE|\bSLING\b(?! RACK)|SHOVEL"),
    ("RING", r"SLEWING RING|TURNTABLE|\bWINCH\b|\bDRUM\b|\bGEARS?\b"),
    ("BED", r"LOAD BED|BED SIDE|TOOL ?BOX|\bCHEST\b|\bRACK\b|\bLOCKER|STORAGE BOX|STOWAGE|MAT HOLDER"),
    ("BEAM", r"OUTRIGGER BEAM"),
    ("SLIDE", r"^EXTENSION \d|^BOOM SECTION \d|BEAM .*STAGE|STABILISER BEAM"),
    ("FRAME", r"CHASSIS|\bAXLE\b|\bHUB\b|BUMPER|BRACKET|ENGINE$|DRIVE SHAFT|AIR TANK|CRANE BASE|CARBODY|TRACK FRAME|TRAVEL DRIVE|"
              r"CROSS BEAM|OUTRIGGER BOX"),
    ("SMALL", r"HANDLE|LATCH|\bCAP\b|LEVER|\bREEL\b|BATTERY|MIRROR|EXTINGUISHER|\bPEG\b|CATCH|\bGRIP\b|HOLDER"),
    ("BODY", r"\bCAB\b|BONNET|MUDGUARD|TRUCK FRONT|GRILLE|LOUVRE|SIDE GUARD|\bHOUSE\b|HOUSING|SUN SHADE|\bRIM\b|COOLER|\bFAN\b|\bTANK\b|\bCOVER\b|"
             r"\bDOOR\b|HANGING PLATE"),
))
_PIN = re.compile(r"\bPINS?\b|\bSHEAVE CHEEKS?\b")

#: PROPS: four of three numbers with the amounts, then where the part sits in the machine **as it was drawn** – dirt stays on a part
#: however the machine moves
USED = "fr_used"                      # (paint faded, dirt from below, dust on top); there = the part is worn
EDGE = "fr_used_edge"                 # (edges chipped, scratches, edges rubbed bright)
RUST = "fr_used_rust"                 # (rust, streaks, grease)
UP = "fr_used_up"                     # the machine's up in the part's own directions
ALONG = "fr_used_along"               # the part's long way, as long as its slide marks are strong (0 … 1)
AT = "fr_used_at"                     # (its origin's height, its lowest spot's height, m; heights times this for the dirt)
PROPS = (USED, EDGE, RUST, UP, ALONG, AT)

ROPE_ATTR = "fr_rope"                 # on the drawn hoist rope's points: (1 + metres from its fixed end, 0, 0) – its rust
#                                       travels with the rope as the hook goes up and down

DIRT_TOP = 1.9                        # m: no dirt from the road above this on a truck; a small machine: its share of height
DIRT_FULL = 0.35


def clean(level) -> str:
    return level if level in LEVELS else "NEW"


def plain(name) -> str:
    """A part's name for the rules: big letters, words apart, no "v3" and ".001" behind it."""
    n = re.sub(r"\.\d{3}$", "", str(name or "").upper())
    return re.sub(r"\s+V\d+$", "", re.sub(r"[^A-Z0-9]+", " ", n).strip())


#: looks that do not rust: whatever steel part the name speaks of, it ages as these do
_LOOKS = {k: r for r, ids in (
    ("RUBBER", "rubber_black plastic_gloss plastic_matte pom_white pom_black cable_black belt_rubber foam rubber_grip soft_touch "
               "cable_power cable_served hose_hydraulic hose_sleeve"),
    ("ROD", "chrome chrome_rod nickel_plated"), ("WOOD", "wood"), ("CLOTH", "felt fabric leather sling_round sling_web"),
    ("CLEAR", "glass_clear polycarbonate_clear glass_tinted acrylic_frosted pu_tube_clear emission_light"),
    ("ALU", "stainless_brushed stainless_polished aluminium_machined aluminium_anodized aluminium_anodized_color "
            "aluminium_anodized_black aluminium_profile aluminium_sawn copper brass bronze zinc_diecast carbon_fibre"),
    ("ROPE", "wire_rope wire_rope_galv")) for k in ids.split()}
_STEELS = frozenset(("SLIDE", "FRAME", "FOOT", "BED", "STEPS", "WEIGHT", "JOINT", "STEEL", "BODY", "SMALL", "BARE", "GEAR", ""))


def role_of(name: str, material: str = "", metallic: float = 0.0) -> str:
    """The role of a part by its name and its look (``material`` = the library's id, ``metallic`` its metal share)."""
    n = plain(name)
    role = next((r for r, p in _NAMES if p.search(n)), "")
    if role == "SHEAVE" and _PIN.search(n):
        role = "BARE"
    look = _LOOKS.get(str(material or "").lower(), "")
    if look and role in _STEELS:
        return look
    return role or ("BARE" if metallic > 0.5 else "STEEL")


def amounts(role: str, level: str) -> dict:
    """What a part of this role gets at a level ({key: 0 … 1}); New = all 0."""
    level = clean(level)
    if level == "NEW":
        return dict.fromkeys(KEYS, 0.0)
    row = dict(zip(KEYS, ROLES.get(role, ROLES["STEEL"])))
    return row if level == "WORN" else {k: round(v * SHARE[k], 4) for k, v in row.items()}


def vectors(a: dict) -> dict:
    """The amounts as a part carries them ({property: three numbers})."""
    return {USED: (a["fade"], a["dirt"], a["dust"]), EDGE: (a["edge"], a["scrape"], a["polish"]),
            RUST: (a["rust"], a["streak"], a["grease"])}


def dirt_scale(height: float) -> float:
    """Heights are multiplied by this before the dirt is laid: a machine under 3 m high gets its share of it."""
    return max(1.0, min(3.0 / max(float(height), 0.05), 40.0))


def average(a: dict) -> tuple:
    """(share of brown over the colour, share of pale, metal left, gloss lost) – a worn part as one even tone (the 3D page)."""
    # (in steps: like parts at many heights stay few looks, and their shape is sent once per look)
    brown = min(0.75, 0.30 * a["dirt"] + 0.18 * a["dust"] + 0.34 * a["rust"] + 0.12 * a["streak"] + 0.30 * a["grease"])
    brown = round(brown * 8.0) / 8.0
    pale = round(0.30 * a["fade"] * 20.0) / 20.0
    return brown, pale, round(1.0 - 0.7 * brown, 3), round(min(1.0, 1.3 * pale + brown), 3)
