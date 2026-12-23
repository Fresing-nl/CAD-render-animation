"""The condition of a machine (task 0807b, the owner's wish of 22 Dec 2026): New, Slightly worn, Worn out – plain Python,
no Blender. ``blender/condition.py`` draws it.

**A property of the part, not of its colour group:** each part carries ``fr_used`` = (how worn 0 … 1, how rusty 0 … 1.5,
the height of the ground it stands on, m). A material group is shared by everything of that colour in the project; one
crane can be worn out beside a new one in the same yellow.

**Where rust sits** (``rust_of``): what is near the wet ground, thin, hot or rubbed bare rusts first – frame, outriggers and
their pads, steps, wheel rims, bolts, pins and lugs, chains and shackles, the hook, the exhaust; cab and bonnet late, an
oiled chrome rod never. Within a part the look puts it at chipped edges, in corners and seams (where water stays) and in
streaks below them."""

from __future__ import annotations

import re

PROP = "fr_used"                      # on a part: (worn, rust, ground z)
ROPE = "fr_used_rope"                 # 1.0 on a part that is wire rope: old grease and rust between its wires
CHOICE = "fr_condition"               # on the top of a machine: "SLIGHT" / "WORN" (none = new)
GROUND = "fr_condition_z"             # there too: the height it stood at when the parts got their numbers

LEVELS = ("NEW", "SLIGHT", "WORN")
LABELS = {"NEW": "New", "SLIGHT": "Slightly worn", "WORN": "Worn out"}
TIPS = {"NEW": "Clean paint, as it left the factory",
        "SLIGHT": "A few years at work: duller paint, chipped edges, dust on the wheels and low parts, a first touch of rust "
                  "where it always starts, a greasy hoist rope",
        "WORN": "A long life outside: faded paint, bare and rusty edges, rust in corners and seams with streaks running down, "
                "dirt on the lower half, a dirty, lightly rusted hoist rope"}
AMOUNT = {"NEW": (0.0, 0.0), "SLIGHT": (0.50, 0.36), "WORN": (1.0, 0.80)}

#: words in a part's name -> its rust, times the level's (the first that fits)
RUST = ((1.75, ("HOLDER", "PAD", "PADS")),
        (0.0, ("CYLINDER ROD", "ROD", "CHROME", "GLASS", "WINDOW", "LENS", "BEACON", "TYRE", "SEAT", "MIRROR", "LABEL", "NAMEPLATE",
               "WOODEN", "WEBBING", "STRAP", "CONE", "JERRYCAN", "MAT", "LIGHT", "LAMP", "HEADLAMP", "WARNING PLATE", "WIND METER",
               "BATTERY", "ADDITIVE", "HORN", "CHOCK", "WIPER", "AERIAL", "PLASTIC", "RUBBER", "HOSE")),
        (0.30, ("JACK",)),
        (1.75, ("EXHAUST", "SHACKLE", "CHAIN", "STOWAGE", "JAW", "MAST")),
        (1.40, ("CHASSIS", "AXLE", "BUMPER", "CROSS", "OUTRIGGER", "STEPS", "LADDER", "RIM", "MUDGUARD", "COUNTERWEIGHT",
                "TRACK", "BOLT", "NUT", "PIN", "LUG", "EYE", "BRACKET", "HOOK", "SHEAVE", "REST", "PLATFORM", "DECK", "FRAME", "STAND")),
        (0.90, ("ROPE", "SLING", "WIRE")),
        (0.55, ("CAB", "BONNET", "BOOM", "HOUSE", "COVER", "DOOR", "CHEST")))


def clean(level) -> str:
    return level if level in LEVELS else "NEW"


def rust_of(name: str) -> float:
    """How fast a part rusts beside others (1 = as most steel parts)."""
    words = re.split(r"[^A-Z0-9]+", str(name or "").upper())
    text = " " + " ".join(words) + " "
    for f, keys in RUST:
        if any(f" {k} " in text for k in keys):
            return f
    return 1.0


def is_rope(name: str) -> bool:
    """A part that is wire rope itself (a hoist rope, a wire sling), not what holds or winds one."""
    words = set(re.split(r"[^A-Z0-9]+", str(name or "").upper()))
    rope = "ROPE" in words or {"WIRE", "SLING"} <= words
    return rope and not words & {"DRUM", "GUIDE", "CLAMP", "SOCKET", "SHEAVE", "END", "ANCHOR", "WEDGE", "WINCH", "PULLEY", "FERRULE"}


def values(level: str, name: str, ground: float = 0.0) -> tuple:
    """What a part of this name carries (``PROP``) at a level."""
    worn, rust = AMOUNT[clean(level)]
    return (worn, min(1.5, rust * rust_of(name)), float(ground))
