"""What turnouts look like in each part of the world (task 0904h; note ``tasks/0904/POINTS-API.md``). No Blender.

``REGIONS`` = one row of values per part of the world: what lies under a turnout, how its rails are held, what moves it and shows how it
lies, what keeps it free of snow, its check rails and its frog, what a level crossing is paved with (for 0904e). ``of(country)`` = the row
a net's country takes; a country without its own takes its neighbour's, and ``says(country)`` says so. The shapes for the words in a row:
``rail_region_shapes.py``. Angles and lengths of turnouts stay where they were: ``rail_types.POINTS``.

Every value has a mark (``Region.source``): "read" = the page was opened, "search" = from a search's extract, "guess" = ours. The links:
``tasks/0904/REF-track.md`` part 8.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import rail_types as RT

VERSION = 1                 # raise when a row changes: projects draw theirs again
READ, SEARCH, GUESS = "read", "search", "guess"
WOODS = ("oak", "tarred", "synthetic")                              # what a sawn long sleeper is made of
HOLDS = ("clamp", "clip", "spike", "blade")
MACHINES = ("flat", "slim", "round", "hollow", "casting", "case")
LEVERS = ("plate", "ball", "sprung", "block", "stand")
SIGNS = ("lantern", "lenses", "arrow", "disc")
HEATERS = ("strip", "blower", "none")
FROGS = ("built", "cast")
SURFACES = ("rubber", "concrete", "timber", "asphalt")
FIELDS = ("wood", "cast", "hold", "machine", "lever", "sign", "heater", "check_up", "frog", "surface")         # each has a source


@dataclass(frozen=True)
class Region:
    """``wood``: (width, height, what) of a sawn long sleeper · ``cast``: (width, height) of a concrete one · ``under``: what lies under a
    turnout in a track on concrete sleepers: "wood", "cast", "synthetic" or "" = as the turnout's own row says · ``check_up``: m a check rail
    stands above the rail · ``lamp``: whether an old turnout moved by hand has its sign."""
    id: str
    words: str
    wood: tuple
    cast: tuple
    under: str
    hold: str
    machine: str
    lever: str
    sign: str
    lamp: bool
    heater: str
    check_up: float
    frog: str
    surface: str
    source: tuple            # ((field, mark), …); what is not there is a guess

    def mark(self, field: str) -> str:
        return dict(self.source).get(field, GUESS)


REGIONS = {r.id: r for r in (
    Region("NL", "the Netherlands", (0.26, 0.16, "oak"), (0.30, 0.22), "", "clamp", "flat", "plate", "lantern", True, "strip", 0.020, "built", "concrete",
           (("wood", READ), ("machine", SEARCH), ("lever", READ), ("sign", READ), ("heater", READ))),
    Region("DE", "Germany", (0.26, 0.16, "oak"), (0.30, 0.22), "cast", "clamp", "slim", "plate", "lantern", True, "strip", 0.020, "built", "rubber",
           (("wood", SEARCH), ("machine", SEARCH), ("lever", READ), ("heater", SEARCH))),
    Region("FR", "France", (0.26, 0.15, "oak"), (0.30, 0.22), "wood", "blade", "round", "ball", "lantern", True, "strip", 0.020, "cast", "asphalt",
           (("machine", SEARCH), ("lever", SEARCH))),
    Region("GB", "the United Kingdom", (0.305, 0.150, "tarred"), (0.30, 0.20), "cast", "clip", "hollow", "sprung", "disc", False, "strip", 0.0, "cast", "rubber",
           (("machine", SEARCH),)),
    Region("SE", "Sweden", (0.26, 0.16, "tarred"), (0.30, 0.22), "cast", "clip", "slim", "block", "lantern", True, "strip", 0.020, "cast", "rubber",
           (("lever", SEARCH), ("heater", SEARCH))),
    Region("US", "North America", (0.229, 0.178, "tarred"), (0.28, 0.23), "wood", "spike", "casting", "stand", "lenses", False, "blower", 0.0, "cast", "concrete",
           (("wood", SEARCH), ("hold", SEARCH), ("machine", SEARCH), ("lever", READ), ("heater", SEARCH), ("frog", READ), ("surface", SEARCH))),
    Region("JP", "Japan", (0.230, 0.140, "tarred"), (0.24, 0.19), "synthetic", "blade", "case", "plate", "arrow", True, "strip", 0.0, "cast", "concrete",
           (("wood", SEARCH),)),
    Region("XD", "desert lines", (0.26, 0.16, "tarred"), (0.30, 0.23), "cast", "clip", "hollow", "stand", "lenses", False, "none", 0.020, "cast", "concrete",
           (("heater", GUESS),)),
    Region("XH", "heavy-haul lines", (0.26, 0.18, "tarred"), (0.30, 0.25), "cast", "clip", "hollow", "stand", "lenses", False, "none", 0.0, "cast", "concrete",
           (("cast", SEARCH), ("frog", SEARCH))),
)}
LIKE = {"BE": "NL", "NO": "SE", "DK": "SE", "": "NL"}               # country -> whose row it takes


def of(country: str) -> Region:
    """The row a country's turnouts take."""
    return REGIONS[country if country in REGIONS else LIKE.get(country, "NL")]


def says(country: str) -> str:
    """One sentence for somebody who picks a country: whose turnouts it has when it has none of its own; "" when it has."""
    if country in REGIONS:
        return ""
    r = of(country)
    if not country:
        return f"No country: turnouts look as in {r.words}."
    words = RT.COUNTRIES[country].words if country in RT.COUNTRIES else country
    return f"{words}: turnouts look as in {r.words} (a guess)."


def _concrete(t: RT.TrackType) -> bool:
    s = RT.SLEEPERS[t.sleeper]
    return s.long > 0 and s.id not in RT.SAWN and s.id != "steel"


def cast(r: Region, t: RT.TrackType, row: str) -> bool:
    """Whether a turnout's long sleepers are of concrete: ``row`` = what the turnout's own row says."""
    if row == "concrete" and r.under != "synthetic":
        return True
    return r.under == "cast" and _concrete(t)


def wood(r: Region, t: RT.TrackType) -> tuple:
    """(width, height, what) of the sawn long sleepers in a track of this kind."""
    w, h, what = r.wood
    return (w, h, "synthetic") if r.under == "synthetic" and _concrete(t) else (w, h, what)


def hold(r: Region, t: RT.TrackType) -> str:
    """How the rails are held on them: nobody drives a spike into concrete."""
    return "clip" if r.hold == "spike" and _concrete(t) else "spike" if r.id == "JP" and t.fastening == "spike" else r.hold
