"""How used a crane of 8 Lifting looks (task 0807d, owner 22 Dec 2026: "slightly worn and worn out machines", rust where
it starts first, a dirty or lightly rusty cable). No Blender here: which part wears how, and how much per condition.

A part has a **role**, read from its name (all kinds: AT, CC, KB, own cranes with such names) and, when the name says
nothing, from its look. A role says where wear comes from:

* SLIDE   boom sections that run in one another: bare tracks where the pads run, a grease film, hardly any rust
* FRAME   chassis, axles, hubs, outrigger boxes, tanks' brackets, track frames: road dirt from below and the most rust
* FOOT    outrigger pads, jacks, track shoes: scraped bare, muddy, rusty
* BED     the load bed and its boards, decks, steps: scraped by loads and boots, rust in the corners
* WOOD    planks and timber: grey, trodden dirty, oil stains; no rust
* ALU     aluminium tanks, toolboxes, steps, ladders: scratched and dull; no rust
* BODY    cab, bonnets, mudguards, tanks: dirt from below, chipped edges, rust low down only when worn out
* STEEL   the rest of the painted crane: chipped edges, rust with streaks
* BARE    pins, hooks, sheaves, clamps: unpainted steel; rusts in patches, stays bright where things run
* ROPE    wire rope: grease and dust; light rust in stretches and at the end fitting, where the grease goes first
* ROD     chrome rods: dull and oily – never rusty (a rusty rod leaks: such a crane does not lift)
* RUBBER  tyres, hoses, seals: grey with dust, mud on the tyres
* CLEAR   glass and lamps: a film of dust
* SIGN    plates and labels: faded, a little dirt (they stay readable)
"""

from __future__ import annotations

import re

NEW, USED, WORN = "NEW", "USED", "WORN"
#: (id, name, tooltip, icon, saved number)
CONDITIONS = (
    (NEW, "New", "As it left the works: clean paint, bright rope", "NONE", 0),
    (USED, "Slightly worn", "A few years of work: chipped edges, a greasy grey rope, road dirt low down, slide marks on "
                            "the boom sections, a first touch of rust on frame and feet", "NONE", 1),
    (WORN, "Worn out", "Many hard years: faded paint, bare steel where parts run and scrape, rust on the frame, the feet, "
                       "the load bed and round pins, a dirty rope with rust in stretches", "NONE", 2),
)

#: what the shader mixes, 0 … 1 each (the node group "FR crane wear"): paint gone at the edges, rust that runs down in
#: streaks, paint gone chalky, dirt from the road (low down), dust on top, rust in patches, slide marks along the part,
#: scratches every way, grease. (The Wear and Rust sliders of 3 Looks trace rays for every edge and corner: a close shot of
#: a crane took 4 x as long with them, with these about 1.5 x.)
KEYS = ("edge", "streak", "fade", "road", "dust", "patch", "slide", "scrape", "grease")
_T = {
    #            edge streak fade  road  dust  patch slide scrape grease
    "SLIDE": ((0.25, 0.05, 0.10, 0.00, 0.15, 0.00, 0.45, 0.00, 0.35), (0.60, 0.30, 0.45, 0.00, 0.35, 0.10, 1.00, 0.10, 0.70)),
    "FRAME": ((0.35, 0.25, 0.10, 0.60, 0.25, 0.22, 0.00, 0.10, 0.15), (0.80, 0.80, 0.35, 1.00, 0.50, 0.75, 0.00, 0.30, 0.35)),
    "FOOT":  ((0.50, 0.30, 0.15, 0.55, 0.30, 0.25, 0.00, 0.55, 0.00), (0.95, 0.85, 0.40, 0.90, 0.55, 0.70, 0.00, 1.00, 0.00)),
    "BED":   ((0.40, 0.20, 0.15, 0.25, 0.35, 0.12, 0.00, 0.45, 0.00), (0.85, 0.75, 0.45, 0.45, 0.60, 0.50, 0.00, 0.95, 0.05)),
    "WOOD":  ((0.00, 0.00, 0.20, 0.10, 0.25, 0.00, 0.00, 0.00, 0.12), (0.00, 0.00, 0.45, 0.20, 0.38, 0.00, 0.00, 0.00, 0.62)),
    "ALU":   ((0.20, 0.00, 0.10, 0.50, 0.25, 0.00, 0.00, 0.25, 0.05), (0.50, 0.00, 0.35, 0.95, 0.50, 0.00, 0.00, 0.70, 0.15)),
    "BODY":  ((0.20, 0.10, 0.15, 0.50, 0.20, 0.03, 0.00, 0.06, 0.00), (0.75, 0.80, 0.55, 0.95, 0.50, 0.52, 0.00, 0.35, 0.05)),
    "STEEL": ((0.30, 0.18, 0.12, 0.25, 0.20, 0.06, 0.00, 0.10, 0.12), (0.80, 0.80, 0.50, 0.55, 0.45, 0.48, 0.00, 0.40, 0.30)),
    "BARE":  ((0.25, 0.15, 0.00, 0.10, 0.10, 0.10, 0.00, 0.15, 0.35), (0.60, 0.50, 0.00, 0.25, 0.25, 0.35, 0.00, 0.35, 0.55)),
    "ROPE":  ((0.00, 0.00, 0.00, 0.00, 0.10, 0.10, 0.00, 0.00, 0.60), (0.00, 0.00, 0.00, 0.00, 0.20, 0.50, 0.00, 0.00, 0.85)),
    "ROD":   ((0.00, 0.00, 0.00, 0.00, 0.05, 0.00, 0.08, 0.00, 0.10), (0.00, 0.00, 0.00, 0.00, 0.12, 0.00, 0.22, 0.00, 0.32)),
    "RUBBER": ((0.00, 0.00, 0.20, 0.55, 0.30, 0.00, 0.00, 0.00, 0.00), (0.00, 0.00, 0.55, 0.95, 0.55, 0.00, 0.00, 0.00, 0.00)),
    "CLEAR": ((0.00, 0.00, 0.00, 0.10, 0.05, 0.00, 0.00, 0.00, 0.00), (0.00, 0.00, 0.00, 0.22, 0.12, 0.00, 0.00, 0.00, 0.00)),
    "SIGN":  ((0.00, 0.00, 0.15, 0.25, 0.10, 0.00, 0.00, 0.00, 0.00), (0.10, 0.00, 0.35, 0.40, 0.25, 0.00, 0.00, 0.12, 0.00)),
}
ROLES = tuple(_T)

#: the first row that fits a part's name decides
_NAMES = tuple((r, re.compile(p)) for r, p in (
    ("CLEAR", r"WINDOW|\bLAMP$|^HEADLAMP|WORK LIGHT$|^BEACON$|MIRROR FACE"),
    ("WOOD", r"TIMBER|BED FLOOR"),
    ("ALU", r"^TOOLBOX|^FUEL TANK|^SIDE GUARD|TREAD PLATFORM|LADDER"),
    ("SIGN", r"NAMEPLATE|LABEL|TAPE|NUMBER PLATE|HAZARD|SIGN\b"),
    ("ROPE", r"HOIST ROPE|WIRE ROPE END|WIRE ROPE SLING|PENDANT BAR"),
    ("ROD", r"\bROD( [LR])?$(?<!PENDANT ROD)(?<!PENDANT ROD [LR])"),
    ("RUBBER", r"TYRE|HOSE$|RUBBER|WIPER|AIR SPRING|CHOCK$|WEBBING LOOP|ROUND SLING|WEB SLING|STRAP|CONE$|SPREADER PLATE|CONTROL BOX|FLAP$|STEERING WHEEL|DOOR HANDLE|SEAT|DASHBOARD"),
    ("FOOT", r"\bPAD\b|\bPADS\b|JACK|STABILISER LEG|TRACK SHOE|TRACK LINK"),
    ("BED", r"LOAD BED|BED SIDE|TREAD|DECK|PLATFORM|STEP|LADDER|STORAGE CHEST|MAT RACK"),
    ("SLIDE", r"^EXTENSION \d|^BOOM SECTION|BEAM .*STAGE|STABILISER BEAM|OUTRIGGER BEAM"),
    ("FRAME", r"CHASSIS|AXLE|HUB|BUMPER|BRACKET|ENGINE$|DRIVE SHAFT|AIR TANK|CRANE BASE|CARBODY|TRACK FRAME|SPROCKET|IDLER"),
    ("BODY", r"CAB\b|BONNET|MUDGUARD|FUEL TANK|TRUCK FRONT|GRILLE|SIDE GUARD|HOUSE|BATTERY|SUN SHADE|MIRROR|RIM|COOLER|EXTINGUISHER|HOLDER|"
             r"HANGING PLATE"),
    ("BARE", r"\bPIN\b|HOOK|^FORGED|SHEAVE|CLAMP|SWIVEL|SOCKET|CHAIN|SHACKLE|LATCH|CLIP|BOLT|NUT\b|PIPE|SLEWING RING|LASHING RING"),
))


def role_of(name: str, material: str = "", metallic: float = 0.0) -> str:
    """The role of a part by its name; else by its look (``material`` = the library's id, ``metallic`` its metal share)."""
    n = str(name or "").upper().strip()
    for r, p in _NAMES:
        if p.search(n):
            return r
    m = str(material or "")
    if "rubber" in m or "plastic" in m:
        return "RUBBER"
    if "glass" in m or "clear" in m:
        return "CLEAR"
    if "chrome" in m:
        return "ROD"
    return "BARE" if metallic > 0.5 else "STEEL"


def amounts(role: str, condition: str) -> dict:
    """The mix of a role in a condition ({key: 0 … 1}); New = all 0."""
    if condition not in (USED, WORN):
        return dict.fromkeys(KEYS, 0.0)
    return dict(zip(KEYS, _T[role][condition == WORN]))


def key(role: str, condition: str) -> str:
    """What a part (and its worn material) remembers: "WORN|FRAME"; "" for new."""
    return "" if condition not in (USED, WORN) else f"{condition}|{role}"


def parse(text: str) -> tuple[str, str]:
    """(condition, role) of a stored key; (NEW, "") for anything else."""
    c, _, r = str(text or "").partition("|")
    return (c, r) if c in (USED, WORN) and r in _T else (NEW, "")


def road(height: float) -> float:
    """How much road dirt lies at a height over the ground (m), 0 … 1: all of it to 0.35 m, none over 1.9 m."""
    t = min(max((1.9 - height) / 1.55, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)
