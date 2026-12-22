"""A crane's condition (task 0807c, owner 22 Dec 2026): **New**, **Slightly worn** or **Worn out** – what each part of a
crane gets, worked out from its name. No Blender here: ``blender/crane_wear.py`` draws it.

Used machines do not age evenly, so every part has a *place*, and every place its own amounts (0 … 1 on a worn-out crane):

* ``rust``   red rust: patches, chips that rust, streaks that run down
* ``mud``    dried mud and dust, thickest at the part's foot
* ``grease`` dark, shiny lubricant that caught dust: ropes, slewing ring, winches, pins
* ``chips``  paint knocked off edges and scratches
* ``polish`` steel rubbed bright because it runs on something: treads, sheave grooves, the hook's seat, steps
* ``fade``   paint bleached by the sun

Where the rust sits follows what inspectors look at on used cranes: pin joints and lugs (water stands in them), the
counterweight's edges (slabs are knocked together at every move), track chains and shoes, pendants and ropes, the exhaust
(the heat burns the paint off), walkways and steps (boots wear the paint off). A cylinder's chromed rod and the glass stay
clean – a crane that works is looked after there.
"""

from __future__ import annotations

NEW, USED, WORN = "NEW", "USED", "WORN"

#: (id, label, tooltip, saved number) – Blender stores the number: never change one
CONDITIONS = (
    (NEW, "New", "Clean paint and bright steel, as delivered", 0),
    (USED, "Slightly worn", "A few years of work: dusty tracks with bright treads, chipped edges on the counterweight and "
                            "the pin joints, first rust there, a greasy rope", 1),
    (WORN, "Worn out", "Many hard years: faded and chipped paint, rust at the pin joints, on the counterweight, the "
                       "pendants and the exhaust, streaks running down, muddy tracks, a dirty rope with rust on it", 2),
)

KEYS = ("rust", "mud", "grease", "chips", "polish", "fade")

#: how much of a place's worn-out amount a slightly worn crane has: bright treads and dust come first, rust last
SHARE = {USED: dict(rust=0.62, mud=0.72, grease=0.75, chips=0.70, polish=0.85, fade=0.45),
         WORN: dict.fromkeys(KEYS, 1.0)}


def _p(rust=0.0, mud=0.0, grease=0.0, chips=0.0, polish=0.0, fade=0.0) -> dict:
    return dict(rust=rust, mud=mud, grease=grease, chips=chips, polish=polish, fade=fade)


PLACES = {
    "tread": _p(rust=0.50, mud=0.75, polish=0.95),
    "chain": _p(rust=0.65, mud=0.60, grease=0.35, polish=0.60),
    "track frame": _p(rust=0.50, mud=0.85, chips=0.65, fade=0.45),
    "drive": _p(rust=0.40, mud=0.55, grease=0.60, chips=0.45, fade=0.30),
    "under": _p(rust=0.45, mud=0.50, grease=0.20, chips=0.55, fade=0.45),
    "ground pad": _p(rust=0.60, mud=0.75, chips=0.60, polish=0.40),
    "ring": _p(rust=0.35, mud=0.15, grease=0.95, polish=0.30),
    "counterweight": _p(rust=0.85, mud=0.15, chips=0.95, fade=0.55),
    "exhaust": _p(rust=0.95, chips=0.60, fade=0.40),
    "joint": _p(rust=0.80, grease=0.45, chips=0.85, polish=0.15, fade=0.40),
    "pin": _p(rust=0.55, grease=0.65, polish=0.35),
    "boom": _p(rust=0.38, mud=0.05, chips=0.60, fade=0.75),
    "head": _p(rust=0.50, grease=0.40, chips=0.70, fade=0.60),
    "pendant": _p(rust=0.70, grease=0.15, chips=0.50, fade=0.40),
    "rope": _p(rust=0.85, mud=0.20, grease=0.60),
    "rope end": _p(rust=0.75, grease=0.35, polish=0.15),
    "winch": _p(rust=0.35, mud=0.05, grease=0.75, chips=0.50, fade=0.15),
    "sheave": _p(rust=0.45, grease=0.45, polish=0.90),
    "hook": _p(rust=0.45, grease=0.15, chips=0.60, polish=0.65),
    "hook block": _p(rust=0.55, grease=0.30, chips=0.95, polish=0.10, fade=0.50),
    "steps": _p(rust=0.60, mud=0.25, chips=0.80, polish=0.55, fade=0.30),
    "rail": _p(rust=0.40, chips=0.65, polish=0.20, fade=0.60),
    "box": _p(rust=0.55, mud=0.10, chips=0.85, fade=0.60),
    "gear": _p(rust=0.60, mud=0.10, grease=0.30, chips=0.70, polish=0.20, fade=0.30),
    "textile": _p(mud=0.45, grease=0.15, fade=0.60),
    "house": _p(rust=0.32, mud=0.12, grease=0.15, chips=0.40, fade=0.70),
    "vent": _p(rust=0.35, mud=0.25, grease=0.55, chips=0.30, fade=0.40),
    "cab": _p(rust=0.22, mud=0.12, chips=0.30, fade=0.60),
    "wheel": _p(rust=0.35, mud=0.70, chips=0.40, fade=0.30),
    "tyre": _p(mud=0.75, fade=0.30),
    "barrel": _p(rust=0.25, mud=0.05, grease=0.45, chips=0.50, fade=0.50),
    "rod": _p(grease=0.30),
    "sign": _p(rust=0.05, mud=0.15, chips=0.20, fade=0.85),
    "small": _p(rust=0.30, mud=0.10, chips=0.40, fade=0.40),
    "clean": _p(mud=0.08),
    "other": _p(rust=0.38, mud=0.12, grease=0.10, chips=0.50, fade=0.55),
}

#: the first word (or words) found in the part's name decides, so the special ones come first
RULES = (
    ("TRACK SHOE", "tread"), ("TRACK LINK", "chain"), ("SPROCKET", "chain"), ("IDLER", "chain"), ("ROLLER", "chain"),
    ("TRACK FRAME STEP", "steps"), ("TRACK FRAME", "track frame"), ("TRAVEL DRIVE", "drive"),
    ("NAMEPLATE", "sign"), ("LABEL", "sign"), ("SIGN", "sign"), ("STRIPE", "sign"),
    ("GLASS", "clean"), ("WINDOW", "clean"), ("LENS", "clean"), ("CONSOLE", "clean"), ("SEAT", "clean"),
    ("WIPER", "clean"), ("CAMERA", "clean"), ("SCREEN", "clean"),
    ("EXTINGUISHER", "small"), ("ANEMOMETER", "small"), ("WIND METER", "small"), ("STATUS LAMP", "small"),
    ("SOFT LOOP", "textile"), ("LIFELINE", "rail"), ("BROOM", "textile"), ("SLING RACK", "box"), ("LOCKER", "box"), ("FUEL TANK", "box"),
    ("FUEL CAP", "small"), ("POWER PACK ENGINE", "house"), ("POWER PACK", "box"), ("SHOVEL", "gear"), ("COOLER", "vent"),
    ("ROPE SOCKET", "rope end"), ("ROPE WEDGE", "rope end"), ("WIRE ROPE", "rope end"), ("ROPE ANCHOR", "rope end"),
    ("WINCH DRUM", "winch"), ("WINCH LINE", "rope end"), ("WINCH", "winch"), ("DRUM", "winch"),
    ("ROPE", "rope"),
    ("SHEAVE CHEEK", "hook block"), ("SHEAVE PIN", "pin"), ("SHEAVE", "sheave"),
    ("PAD", "ground pad"), ("CRANE MAT", "ground pad"),
    ("PENDANT PIN", "pin"), ("PENDANT", "pendant"), ("BACK STAY", "pendant"),
    ("BLOCK HOOK", "hook"), ("LATCH", "hook"), ("HOOK BLOCK NUT", "pin"), ("HOOK BLOCK", "hook block"),
    ("SHACKLE", "gear"), ("SLING", "gear"), ("CHAIN", "gear"), ("RACK", "box"), ("TOOL BOX", "box"),
    ("BOX", "box"), ("BLOCK", "hook block"),
    ("LUG", "joint"), ("COUPLING", "joint"), ("GANTRY FOOT", "joint"),
    ("PIN", "pin"), ("SHAFT", "pin"), ("BOLT", "pin"),
    ("COUNTERWEIGHT", "counterweight"), ("BALLAST", "counterweight"),
    ("EXHAUST", "exhaust"), ("SLEWING RING", "ring"), ("TURNTABLE", "ring"),
    ("WALKWAY", "steps"), ("PLATFORM", "steps"), ("LADDER", "steps"), ("STEP", "steps"), ("STAIR", "steps"),
    ("LOAD BED", "steps"), ("DECK", "steps"),
    ("HANDRAIL", "rail"), ("RAIL", "rail"), ("HANDLE", "small"),
    ("LOUVRE", "vent"), ("RADIATOR", "vent"),
    ("CYLINDER ROD", "rod"), ("BARREL", "barrel"), ("CYLINDER", "barrel"), ("JACK", "under"),
    ("CAB", "cab"), ("HOUSE", "house"), ("BONNET", "house"), ("ENGINE", "house"),
    ("TYRE", "tyre"), ("WHEEL", "wheel"), ("BUMPER", "under"),
    ("BOOM HEAD SECTION", "boom"), ("JIB HEAD SECTION", "boom"), ("HEAD", "head"), ("BOOM TIP", "head"),
    ("CARBODY", "under"), ("CHASSIS", "under"), ("OUTRIGGER", "under"), ("STABILISER", "under"), ("BASE FRAME", "under"),
    ("BOOM", "boom"), ("JIB", "boom"), ("EXTENSION", "boom"), ("STRUT", "boom"), ("GANTRY", "boom"),
    ("LAMP", "small"), ("BEACON", "small"), ("MIRROR", "small"),
)


def place_of(name: str) -> str:
    """The place of a part by its name ("TRACK SHOE L v2" → "tread"); "other" when no word is known."""
    up = str(name or "").upper()
    for word, place in RULES:
        if word in up:
            return place
    return "other"


def amounts(name: str, condition: str) -> dict:
    """What a part gets: {rust, mud, grease, chips, polish, fade}, all 0 on a new crane."""
    share = SHARE.get(condition)
    if share is None:
        return dict.fromkeys(KEYS, 0.0)
    p = PLACES[place_of(name)]
    return {k: round(p[k] * share[k], 4) for k in KEYS}


def vectors(a: dict) -> tuple:
    """The two custom properties a part carries: (rust, mud, grease), (chips, polish, fade)."""
    return (a["rust"], a["mud"], a["grease"]), (a["chips"], a["polish"], a["fade"])


def label(condition: str) -> str:
    return next((c[1] for c in CONDITIONS if c[0] == condition), CONDITIONS[0][1])
