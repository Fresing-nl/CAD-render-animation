"""What a railway track can lie on, in or between (tasks 0904g, 0904i): bridges, a tunnel, walls, a bank with drains and stairs, a pit, stands for wheelsets,
the rails of a port crane. One row per kind: a plain name, one sentence, its looks. The bridges' rows stand in ``rail_bridge_kinds``, a tunnel's mouths in
``rail_tunnel_kinds``. No Blender, no numbers of a design: usual sizes that look right.

Sizes marked as in ``tasks/0904/REF-track.md``: estimates [E] unless a source is named there."""

from __future__ import annotations

from .rail_work_row import Kind, Mouth  # noqa: F401 - others ask for them here

SIDES = {"both": "Both sides", "left": "Left", "right": "Right"}
STEEL = {"green": "Green", "grey": "Grey", "blue": "Blue-grey", "red": "Dark red", "rust": "Bare, rusty"}
DECKS = {"timber": "Open, on timbers", "ballast": "Stones in a trough"}
STUFF = {"few": "Few", "usual": "Usual", "many": "Many"}
CARE = {"": "As the track", "fresh": "Freshly done up", "used": "Used", "old": "Old, not cared for"}
CONCRETE = (("weathered", "Weathered concrete"), ("new", "New concrete"))
WALLS = (("concrete", "Concrete"), ("stone", "Natural stone"), ("brick", "Brick"))

from . import rail_bridge_kinds as _B  # noqa: E402 - they use what stands above
from . import rail_tunnel_kinds as _T  # noqa: E402

BRIDGE = _B.load()              # id -> its module
MOUTH = _T.load()
MOUTHS = {i: m.MOUTH for i, m in MOUTH.items()}
KINDS = {k.id: k for k in (
    *(m.KIND for m in BRIDGE.values()),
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
OPEN = tuple(i for i in (*BRIDGES, "tunnel") if i != "culvert")     # the track touches no ground there (over a box or a pipe the dam goes on)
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


def mouth(chosen: str, look_: str) -> str:
    """The way a tunnel begins: the chosen one, else what goes with its walls."""
    return chosen if chosen in MOUTHS else {"stone": "stone", "brick": "brick"}.get(look_, "wings")
