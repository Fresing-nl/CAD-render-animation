"""A column crane inside a closed van (task 0897a), beside the rear doors or the sliding door: folded it stands out of the way, at work its arm reaches out of the open door.
Drawn by ``_post.py``, no higher than the roof lets it be."""
from __future__ import annotations

from . import _post as P
from ..cranes import _kit as K
from ..truck_frame import Crane, Field, Number, Option
from .column import SIZE, WINCH, high, mass


def wrong(v):
    if v.pose == "work" and v.door_open != "yes":
        name = "rear doors" if v.door == "rear_door" else "sliding door"
        yield f"The {name} of this van cannot be opened yet, so the crane beside {'them' if name[-1] == 's' else 'it'} cannot work" if v.door_open == "never" else f"The {name} must stand open for this crane to work", ("pose", "doors")


MODULE = Crane("door", "Small crane beside a door", lambda v: K.make(v, P.Work), weight=.25, places=("rear_door", "side_door"), room=lambda v: P.TAKES, across=lambda v: P.TAKES + .06,
               fields=(Field("size", "Lifts", tuple(o for i in ("p250", "p150", "p500") for o in SIZE.options if o.id == i)), WINCH,
                       Field("pose", "Stands", (Option("folded", "Folded, the arm along the post", 9), Option("work", "At work, out of the door", 0))),
                       Number("turn", "At work: turned from the rear, + to the right", -120, 120, 5, "°"), Number("reach", "At work: reach", .6, 1.6, .05), Number("lift", "At work: hook above the road", 0, 2, .1)),
               mass=mass, high=high, wrong=wrong, width=lambda v: 1.0, axles=lambda v: 2, asks=("frame_z", "crane_at", "corner", "wide", "inside_high", "door", "door_open"))
