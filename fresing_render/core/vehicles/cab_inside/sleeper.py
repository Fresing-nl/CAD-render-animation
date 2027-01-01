"""Common finishes and small fittings for the seven independently chosen sleeper slots."""
from functools import partial

from ..cab_room import Inner
from ..kit import rbox, tube
from ..spec import Field, Option

# Cloth, shell, edge, pull. Use the vehicle looks so the app supplies grain, paint and wear.
FINISH = {
    "work": ("bunk_slate", "grey", "van_trim", "black"),
    "comfort": ("bunk_blue", "trim", "rail_wood", "steel"),
    "show": ("bunk_wine", "headliner", "wood", "chrome"),
}
COLOUR = Field("colour", "Trim colour", tuple(Option(key, name) for key, name in (
    ("set", "As in the set"), ("bunk_slate", "Charcoal"), ("bunk_blue", "Midnight blue"),
    ("bunk_wine", "Wine red"), ("bunk_ivory", "Ivory"))))


def sets(slot, make, asks=(), fields=()):
    for trim, label in (("work", "Work truck"), ("comfort", "Comfort"), ("show", "Show truck")):
        # Keep the original module id for projects that already name the work bunk.
        original = slot == "in_bunk_low" and trim == "work"
        key = "plain_bunk" if original else slot[3:] + "_" + trim
        yield Inner(key, label, partial(make, trim=trim), slot=slot, asks=asks, fields=(COLOUR, *fields),
                    version=2 if original else 1, weight=3 if trim == "work" else 1)


def finish(v, trim):
    fabric, shell, edge, pull = FINISH[trim]
    return (fabric if v.colour == "set" else v.colour), shell, edge, pull


def screw(x, y, z, sign=1, node="body"):
    """A slotted head on a face looking forward (+1) or back (-1)."""
    return [tube("FIXING SCREW", "steel", [(x, y, z), (x + .002 * sign, y, z)], .0045, 8, node),
            rbox("SCREW SLOT", "dark", (.0005, .006, .001), (x + .002 * sign, y, z), 0, 0, node)]
