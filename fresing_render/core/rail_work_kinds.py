"""What a railway track can lie on, in or between (task 0904g): a bridge, a tunnel, walls, a bank with drains and stairs, a pit, stands for wheelsets,
the rails of a port crane. One row per kind: a plain name, one sentence, its looks. No Blender, no numbers of a design: usual sizes that look right.

Sizes marked as in ``tasks/0904/REF-track.md``: estimates [E] unless a source is named there."""

from __future__ import annotations

from dataclasses import dataclass

SIDES = {"both": "Both sides", "left": "Left", "right": "Right"}
STEEL = {"green": "Green", "grey": "Grey", "blue": "Blue-grey", "red": "Dark red", "rust": "Bare, rusty"}
DECKS = {"timber": "Open, on timbers", "ballast": "Stones in a trough"}


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    words: str
    group: str                  # bridge | tunnel | bank | hall | port
    looks: tuple = ()           # ((id, name), …), the first is the usual one
    span: float = 0.0           # m: usual (piers, stairs, stands, a crane's rails); 0: it has none
    span_words: str = ""
    span_range: tuple = (0.0, 0.0)
    sides: bool = False         # it can stand on one side only
    decks: tuple = ()           # what the track lies on there, the first is the usual one
    least: float = 4.0          # m it is long at least


CONCRETE = (("weathered", "Weathered concrete"), ("new", "New concrete"))
WALLS = (("concrete", "Concrete"), ("stone", "Natural stone"), ("brick", "Brick"))
KINDS = {k.id: k for k in (
    Kind("concrete", "Concrete bridge", "A smooth concrete beam on piers. The usual bridge over a road, a dip or another track, as long as you like.", "bridge", CONCRETE,
         28.0, "Between piers", (8.0, 60.0), least=6.0),
    Kind("girder", "Steel beam bridge", "Two steel beams under the rails. Short and light, seen on older lines, yards and works.", "bridge", tuple(STEEL.items()),
         20.0, "Between piers", (6.0, 40.0), decks=("timber", "ballast"), least=5.0),
    Kind("truss", "Steel lattice bridge", "The train drives through a steel frame. For wide water, one span of 30 to 110 m.", "bridge", tuple(STEEL.items()),
         60.0, "Between piers", (24.0, 110.0), decks=("timber", "ballast"), least=24.0),
    Kind("tunnel", "Tunnel", "The track goes into the hill through a portal and comes out at the other end.", "tunnel", WALLS, least=15.0),
    Kind("wall", "Retaining walls", "Upright walls in place of the slopes of a dam or a cutting, where there is little room.", "bank", WALLS, sides=True),
    Kind("bank", "Drains and stairs", "What a dam or a cutting really has: a ditch or a gutter at its foot and stairs down the slope.", "bank", CONCRETE,
         60.0, "Between stairs", (10.0, 1000.0), sides=True, least=8.0),
    Kind("pit", "Inspection pit", "A lit pit between the rails to work under a train, with steps at both ends. For a workshop's floor.", "hall", CONCRETE, least=8.0),
    Kind("stands", "Wheelset stands", "Racks beside the track with spare wheels and axles, as in a workshop.", "hall",
         (("yellow", "Yellow"), ("grey", "Grey"), ("blue", "Blue")), 2.2, "Between stands", (1.6, 10.0), sides=True, least=2.0),
    Kind("craneway", "Port crane's rails", "One thick rail on each side of the track for a quay crane or a gantry crane to stand over it.", "port", CONCRETE,
         18.0, "Between the rails", (6.0, 60.0), least=10.0),
)}
BRIDGES = tuple(k.id for k in KINDS.values() if k.group == "bridge")
OPEN = (*BRIDGES, "tunnel")     # the track touches no ground there
NEED_GROUND = ("tunnel", "wall", "bank")


def look(kind: str, chosen: str) -> str:
    looks = [i for i, _n in KINDS[kind].looks]
    return chosen if chosen in looks else looks[0]


def deck(kind: str, chosen: str) -> str:
    d = KINDS[kind].decks
    return chosen if chosen in d else d[0] if d else ""


def span(kind: str, chosen: float) -> float:
    k = KINDS[kind]
    return min(max(chosen, k.span_range[0]), k.span_range[1]) if chosen > 0 else k.span
