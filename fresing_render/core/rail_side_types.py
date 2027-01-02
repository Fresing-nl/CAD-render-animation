"""Kinds of things that stand beside a track, as rows (task 0904f2). No Blender. Sizes: ``tasks/0904/REF-track.md`` 3.2, 3.3, 3.5 and
3.7; a number that is not there is an estimate. ``words`` is the plain name a user reads, ``about`` one sentence what it is for (0904c's page
shows both with a picture). Another country = a row in ``SIGNALS`` and ``PLATFORMS``. No railway's own colours, names or logos."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Kind:
    """``group``: "thing" (stands at one place, the app puts it there by itself) | "platform" | "fence" | "wall" (from … to beside a track).
    ``off``: m from the track's middle to its own, ``round``: m of room it needs round its middle, ``high``: m, 0 = every one its own."""
    id: str
    words: str
    about: str
    group: str = "thing"
    off: float = 0.0
    round: float = 0.4
    high: float = 0.0


KINDS = {k.id: k for k in (
    Kind("signal", "Signal", "Tells the driver to stop, to be careful or to go; its lamps change by themselves when a train passes.", off=2.95, round=0.5),
    Kind("low_signal", "Low signal", "A small box on the ground that lets a slow train out of a siding.", off=2.05, round=0.35),
    Kind("speed", "Speed board", "Says how fast a train may go from here on.", off=2.95, round=0.3),
    Kind("km", "Kilometre board", "A small number board every hundred metres, so that people know where on the line they are.", off=3.30, round=0.3),
    Kind("balise", "Track beacon", "A yellow box between the rails that tells a passing train where it is.", round=0.3),
    Kind("cabinet", "Cabinet", "A grey steel box with the cables and relays of a signal or a turnout.", off=4.60, round=0.8),
    Kind("crossbuck", "Crossing sign", "A cross and warning lights facing traffic approaching the track.", off=5., round=.65),
    Kind("house", "Equipment house", "A small concrete house for the switchgear of a whole group of turnouts.", off=8.0, round=2.3),
    Kind("trough", "Cable trough", "A concrete gutter with loose lids along the track; all cables lie in it.", off=3.85, round=0.25),
    Kind("end_board", "End board", "A red board with a lamp behind the buffer stop: the track ends here.", round=0.3),
    Kind("platform", "Platform", "Where people get on and off, with an edge line, guide strip, lamps, shelter and stairs.", "platform"),
    Kind("fence_mesh", "Bar mesh fence", "Green or zinc steel mesh between thin posts; the usual fence along a railway.", "fence", 8.0, high=1.8),
    Kind("fence_pales", "Steel pale fence", "Upright steel pales with points; keeps people out of a yard or a depot.", "fence", 6.0, high=2.0),
    Kind("fence_wood", "Timber fence", "Round posts with three rails; for a quiet line between fields.", "fence", 8.0, high=1.15),
    Kind("fence_rail", "Railing", "A low railing of steel tube; beside a path or behind a platform.", "fence", 5.0, high=1.05),
    Kind("wall_local", "Local noise wall", "Use the usual panels of the line’s country.", "wall", 5.5, high=2.5),
    Kind("wall_concrete", "Noise wall, concrete", "Ribbed concrete slabs between steel posts; the most common noise wall.", "wall", 5.0, high=2.0),
    Kind("wall_metal", "Noise wall, metal", "Steel or aluminium boxes with small holes that swallow the sound.", "wall", 5.0, high=2.0),
    Kind("wall_glass", "Noise wall, glass", "Glass panes on a concrete foot, where people want to keep their view.", "wall", 5.0, high=2.5),
    Kind("wall_wood", "Noise wall, timber", "Planks between steel posts; for a line through a village or a wood.", "wall", 5.0, high=2.0),
    Kind("wall_stone", "Noise wall, stone baskets", "Wire baskets full of broken stone, stacked like bricks.", "wall", 5.5, high=2.0),
)}
THINGS = tuple(k.id for k in KINDS.values() if k.group == "thing")
FENCES = tuple(k.id for k in KINDS.values() if k.group == "fence")
WALLS = tuple(k.id for k in KINDS.values() if k.group == "wall")
# what a user can leave out in one go: name -> the kinds
GROUPS = {"signals": ("signal", "low_signal"), "boards": ("speed", "km", "end_board"), "beacons": ("balise",), "cabinets": ("cabinet", "house"),
          "trough": ("trough",), "fences": ("fence",)}

ASPECTS = {"stop": "Stop", "caution": "Careful: the next signal shows stop", "go": "Go", "off": "Dark"}
LAMPS = {"red": (1.0, 0.030, 0.012), "yellow": (1.0, 0.42, 0.020), "green": (0.030, 1.0, 0.32), "white": (1.0, 0.92, 0.75)}


@dataclass(frozen=True)
class Signal:
    """A main signal's head: its lamps (m to the right as the driver sees them, m up from the head's middle, colour) and which are lit for
    what (``ASPECTS``). ``shape``: the part that is its board (``rail_side_shapes``), ``middle``: m of the head above the rails' tops,
    ``side``: +1 it stands right of a train, -1 left. ``digit``: a box for a lit number under it."""
    lamps: tuple
    lit: dict
    shape: str
    middle: float = 4.30
    side: int = 1
    digit: bool = False
    size: float = 0.180         # m a lens is wide
    second: float = 0.0         # m further down a second, smaller head with one red lamp hangs


_THREE = {"stop": (2,), "caution": (1,), "go": (0,), "off": ()}
SIGNALS = {
    "NL": Signal(((0.0, 0.40, "green"), (0.0, 0.0, "yellow"), (0.0, -0.40, "red")), _THREE, "head_rim", digit=True),
    "DE": Signal(((-0.18, -0.10, "green"), (0.18, -0.10, "yellow"), (0.0, 0.26, "red")), _THREE, "head_square", 4.60),
    "BE": Signal(((0.16, 0.08, "green"), (-0.16, 0.42, "yellow"), (0.0, -0.24, "red"), (0.16, -0.50, "yellow")),
                 {"stop": (2,), "caution": (1, 3), "go": (0,), "off": ()}, "head_wide", 4.40, -1),
    "FR": Signal(((0.0, 0.38, "green"), (0.0, -0.38, "yellow"), (0.0, 0.0, "red")), _THREE, "head_oval", 4.40, -1),
    "GB": Signal(((0.0, 0.18, "green"), (0.0, -0.18, "yellow"), (0.0, -0.54, "red"), (0.0, 0.54, "yellow")), _THREE, "head_stack", 3.90, -1),
    "US": Signal(((0.0, 0.30, "green"), (0.0, 0.0, "yellow"), (0.0, -0.30, "red")), _THREE, "head_oval", 5.80, second=1.45),
    "SE": Signal(((0., .45, "green"), (0., -.15, "green"), (0., .15, "red"), (0., -.45, "white")),
                 {"stop": (2,), "caution": (0, 1), "go": (0,), "off": ()}, "head_stack", 4.10, -1),
    "NO": Signal(((0., -.36, "green"), (0., 0., "green"), (0., .36, "red")),
                 {"stop": (2,), "caution": (0,), "go": (0, 1), "off": ()}, "head_oval", 4.45),
    "DK": Signal(((0., -.39, "green"), (0., .39, "yellow"), (0., 0., "red")), _THREE, "head_rim", 4.25, digit=True),
    "JP": Signal(((0., .33, "green"), (0., 0., "yellow"), (0., -.33, "red")), _THREE, "head_oval", 4.8, -1, size=.205),
    "": Signal(((0.0, 0.40, "green"), (0.0, 0.0, "yellow"), (0.0, -0.40, "red")), _THREE, "head_rim"),
}
LOW = Signal(((0.0, 0.13, "green"), (0.10, -0.08, "yellow"), (-0.10, -0.08, "red")), _THREE, "low_box", 0.42, size=0.100)
# speed boards: the board's part, its colour, the digits' colour, what the number says (km/h, tens of km/h, miles an hour)
BOARDS = {"NL": ("board_square", (0.70, 0.42, 0.02), "ten"), "DE": ("board_square", (0.72, 0.72, 0.70), "ten"), "BE": ("board_square", (0.72, 0.72, 0.70), "ten"),
          "FR": ("board_square", (0.72, 0.72, 0.70), "km"), "GB": ("board_round", (0.72, 0.72, 0.70), "mile"), "US": ("board_square", (0.70, 0.42, 0.02), "mile"),
          "SE": ("board_round", (.78, .50, .025), "km"), "NO": ("board_square", (.77, .45, .02), "ten"),
          "DK": ("board_round", (.82, .76, .64), "km"), "JP": ("board_square", (.85, .84, .80), "km"),
          "": ("board_square", (0.72, 0.72, 0.70), "km")}


@dataclass(frozen=True)
class Platform:
    """``high``: m of its edge above the rails' tops, ``edge``: m from the track's middle to it. ``band``: the coloured line (m from the edge to
    its middle, how wide, colour), ``guide``: the strip a white stick feels (m from the edge to its middle, how wide, "ribs" | "studs", colour).
    ``step``: m the edge slabs stand out over the wall."""
    high: float
    edge: float
    band: tuple = (0.425, 0.10, "white")
    guide: tuple = (1.50, 0.30, "ribs", "white")
    step: float = 0.30


PLATFORMS = {
    "NL": Platform(0.760, 1.700),
    "DE": Platform(0.760, 1.680, (0.90, 0.15, "white"), (1.40, 0.60, "ribs", "white")),
    "BE": Platform(0.760, 1.680, (0.10, 0.10, "white"), (1.20, 0.60, "ribs", "white")),
    "FR": Platform(0.550, 1.680, (0.90, 0.15, "white"), (0.55, 0.40, "studs", "white")),
    "GB": Platform(0.915, 1.480, (0.90, 0.08, "yellow"), (0.96, 0.40, "studs", "buff"), 0.20),
    "US": Platform(1.219, 1.650, (0.70, 0.05, "yellow"), (0.32, 0.61, "studs", "yellow"), 0.10),
    "SE": Platform(.550, 1.700, (.70, .12, "white"), (.96, .30, "studs", "white")),
    "NO": Platform(.760, 1.700, (.65, .10, "yellow"), (.88, .30, "ribs", "buff")),
    "DK": Platform(.550, 1.680, (.80, .10, "white"), (1.10, .30, "studs", "buff")),
    "JP": Platform(1.100, 1.650, (.24, .08, "white"), (.80, .30, "studs", "yellow"), .18),
    "": Platform(0.760, 1.680),
}
LOW_PLATFORM = {"tram": Platform(0.280, 1.310, (0.06, 0.10, "white"), (0.60, 0.30, "ribs", "white"), 0.0),
                "metro": Platform(1.000, 1.560, (0.425, 0.10, "yellow"), (0.75, 0.30, "ribs", "white"), 0.12)}


def signal(country: str) -> Signal:
    return SIGNALS.get(country, SIGNALS[""])


def platform(country: str, use: str) -> Platform:
    return LOW_PLATFORM.get(use) or PLATFORMS.get(country, PLATFORMS[""])


def left_hand(country: str) -> bool:
    """Whether trains run on the left track of two."""
    return country in ("GB", "FR", "BE", "SE", "JP")


def board_number(country: str, speed: float) -> str:
    """What a speed board says for a speed in km/h."""
    how = BOARDS.get(country, BOARDS[""])[2]
    if how == "mile":
        return str(max(5, 5 * round(speed / 1.609 / 5)))
    return str(max(1, round(speed / 10))) if how == "ten" else str(max(5, 5 * round(speed / 5)))
