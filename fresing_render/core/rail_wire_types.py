"""Kinds of overhead line and third rail as rows (task 0904f). No Blender. Sizes: ``tasks/0904/REF-track.md`` 3.1; a number
that is not there is an estimate. Another line = a new row; a country's usual one = a word in ``USUAL``.

``words`` is the plain name a user reads, ``about`` one sentence what it is for (0904c's page shows both with a picture)."""

from __future__ import annotations

from dataclasses import dataclass

NONE = "none"


@dataclass(frozen=True)
class Line:
    """An overhead line. Metres; heights above the rails' tops, measured square to the track.

    ``contact`` wires side by side the bow runs on · ``bearer`` a wire above that carries them · ``helper`` a third one between ·
    ``feeder`` a thick wire along the posts' tops. ``zig`` how far the wire goes left and right in turn, ``span`` the longest
    way between posts, ``above`` bearer over contact wire at a post. ``post``: "h" | "lattice" | "round" | "concrete".
    ``hold``: how a wire hangs at a post – "drop" (from a beam or a stiff arm), "arm" (slanting tubes), "ropes" (across the
    street). ``beam``: over how many tracks side by side a beam goes at least (below that every track has its own post);
    ``wide``: what goes across from there – "beam" | "lattice" | "ropes" (wires from post to post). ``insulator``: "short" | "long".
    ``out``: m from the track's middle to a post's middle."""
    id: str
    words: str
    about: str
    contact: int = 1
    bearer: bool = True
    helper: bool = False
    feeder: bool = False
    height: float = 5.50
    above: float = 1.50
    zig: float = 0.25
    span: float = 60.0
    post: str = "h"
    hold: str = "arm"
    beam: int = 3
    wide: str = "beam"
    insulator: str = "long"
    out: float = 3.10
    colour: str = "zinc"        # zinc | green | grey
    volts: int = 25000
    r_contact: float = 0.0062
    r_bearer: float = 0.0070
    dropper: float = 6.5        # m between droppers


LINES = {k.id: k for k in (
    Line("nl_portal", "Dutch main line, 1,500 V",
         "Steel gates over both tracks with two contact wires side by side; most railways in the Netherlands look like this.",
         contact=2, feeder=True, above=1.60, hold="drop", beam=2, insulator="short", volts=1500, r_bearer=0.0080),
    Line("nl_fast", "Fast line and port line, 25,000 V",
         "One post with a light tube arm for each track; new fast lines and the big freight line to Rotterdam's port.",
         above=1.40, zig=0.20, span=60.0, r_contact=0.0066),
    Line("nl_old", "Older line with lattice posts, 1,500 V",
         "Riveted lattice posts and lattice gates, painted green; for a line or station from before 1960.",
         contact=2, above=1.60, post="lattice", hold="drop", beam=2, wide="lattice", insulator="short", colour="green", volts=1500,
         r_bearer=0.0080),
    Line("de_main", "German line, 15,000 V",
         "Round concrete posts with tube arms; in stations wires go across all tracks from two high posts.",
         above=1.60, zig=0.30, span=70.0, post="concrete", beam=3, wide="ropes", volts=15000),
    Line("be_main", "Belgian line, 3,000 V",
         "Two contact wires with a helper wire between them and the wire that carries them; heavy gates over the tracks.",
         contact=2, helper=True, feeder=True, height=5.30, above=1.65, zig=0.20, span=56.0, hold="drop", beam=2, wide="lattice",
         insulator="short", volts=3000, r_bearer=0.0080),
    Line("fr_main", "French line, 25,000 V",
         "Steel posts with tube arms, one contact wire; also right for Luxembourg.",
         above=1.40, zig=0.20, span=63.0),
    Line("uk_main", "British line, 25,000 V",
         "Low wire on tube arms, steel gates over more than two tracks.",
         height=4.70, above=1.30, zig=0.23, span=60.0),
    Line("us_main", "American line, 25,000 V",
         "High wire on tube arms, so that tall goods wagons pass under it.",
         height=6.70, above=1.40, zig=0.23, span=60.0),
    Line("tram_arm", "Tram, posts with an arm",
         "A single wire on slim round posts beside or between the tracks.",
         bearer=False, zig=0.15, span=33.0, post="round", hold="arm", beam=9, insulator="short", out=2.10, colour="grey", volts=750),
    Line("tram_ropes", "Tram, ropes across the street",
         "A single wire held by thin ropes from posts on both sides of the street.",
         bearer=False, zig=0.15, span=33.0, post="round", hold="ropes", beam=1, wide="ropes", insulator="short", out=4.20,
         colour="grey", volts=750),
    Line("se_main", "Swedish line, 15,000 V", "Green lattice masts carry the wire on inclined arms.",
         height=5.60, above=1.55, post="lattice", colour="green", span=60., volts=15000),
    Line("no_main", "Norwegian line, 15,000 V", "Steel posts with tube arms and a high feeder on the outside.",
         height=5.60, above=1.60, span=55., feeder=True, volts=15000),
    Line("dk_main", "Danish line, 25,000 V", "Round posts and lattice portals carry a single contact wire.",
         height=5.35, above=1.45, span=60., post="round", wide="lattice"),
    Line("jp_main", "Japanese suburban line, 1,500 V", "Close concrete poles with short insulators and a feeder.",
         height=5.10, above=1.25, span=45., post="concrete", beam=2, hold="drop", feeder=True, insulator="short", volts=1500),
    Line("plain", "Plain line", "Nothing special of any country: steel posts, tube arms, one contact wire."),
)}


@dataclass(frozen=True)
class Third:
    """A rail beside the track that gives the current. ``middle``: m from the running edge of the nearest rail to its middle,
    ``top`` / ``under``: m of the face the train touches above the rails' tops. ``cover``: a hood over it."""
    id: str
    words: str
    about: str
    middle: float = 0.405
    face: float = 0.076
    below: bool = False         # the shoe presses from below
    cover: bool = False
    boards: bool = False        # timber boards beside it where people walk
    every: float = 3.0          # m between insulators
    volts: int = 750


THIRDS = {k.id: k for k in (
    Third("third_open", "Third rail, open", "A flat rail beside the track the train slides on from above; southern England.", boards=True),
    Third("third_covered", "Third rail under a hood", "A rail under a yellow plastic hood, touched from below; most metros.",
          middle=0.70, face=0.175, below=True, cover=True),
)}

KINDS = {**LINES, **THIRDS}
# country -> (what a track is for -> kind); a guess, as every "usual" one
_ALL = ("high_speed", "main", "side", "mountain")
USUAL = {
    "NL": {**dict.fromkeys(_ALL, "nl_portal"), "high_speed": "nl_fast"},
    "DE": dict.fromkeys(_ALL, "de_main"),
    "BE": {**dict.fromkeys(_ALL, "be_main"), "high_speed": "fr_main"},
    "FR": dict.fromkeys(_ALL, "fr_main"),
    "GB": dict.fromkeys(_ALL, "uk_main"),
    "US": {},
    "SE": dict.fromkeys(_ALL, "se_main"),
    "NO": dict.fromkeys(_ALL, "no_main"),
    "DK": dict.fromkeys(_ALL, "dk_main"),
    "JP": {**dict.fromkeys(_ALL, "jp_main"), "metro": "jp_main"},
    "": dict.fromkeys(_ALL, "plain"),
}
EVERYWHERE = {"tram": "tram_arm", "metro": "third_covered"}
WIRED = (*_ALL, *EVERYWHERE)            # sidings, ports, factories: only where the user says so (``Wire.tracks``)


def usual(country: str, use: str, near: str = "") -> str:
    """The kind a track usually has; "none" for sidings, ports and factories (most have no wire: REF 3.1). ``near``: the
    kind of the track it leaves – a yard track off a wired line stays without one until the user says so."""
    return USUAL.get(country, USUAL[""]).get(use) or EVERYWHERE.get(use, NONE)
