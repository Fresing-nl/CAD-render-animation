"""A column crane on a corner of the bed (task 0897a), 150 - 1,000 kg, its winch worked by hand or by a motor. Drawn by ``_post.py``."""
from __future__ import annotations

from . import _post as P
from ..cranes import _kit as K
from ..truck_frame import Crane, Field, Number, Option

SIZE = Field("size", "Lifts", tuple(Option(i, P.POSTS[i].label, w) for i, w in (("p500", 4), ("p150", 1), ("p250", 3), ("p1000", 1))))
WINCH = Field("winch", "Winch", (Option("hand", "Worked by hand", 5), Option("electric", "Electric", 4)))
POSE = Field("pose", "Stands", (Option("folded", "Folded, the arm along the post", 7), Option("bed", "The arm over the bed", 3), Option("work", "At work", 0)))


def mass(v) -> float:
    return round(P.POSTS[v.size].tonnes + (.014 if v.winch == "electric" else 0), 3)


def high(v) -> float:
    q = P.post(v)
    return round(q.high + .085 * q.s + .05, 3)


MODULE = Crane("column", "Column crane with a winch", lambda v: K.make(v, P.Work), weight=.5, places=("rear_right", "rear_left", "front_right", "front_left"), room=lambda v: P.TAKES, across=lambda v: P.TAKES + .06,
               fields=(SIZE, WINCH, POSE, K.AT_WORK[0], Number("reach", "At work: reach", .6, 1.8, .05), Number("slope", "At work: the arm's slope", 0, 60, 10, "°"), Number("lift", "At work: hook above the road", 0, 3, .1)),
               mass=mass, high=high, width=lambda v: 2.0, axles=lambda v: 2, asks=("frame_z", "crane_at", "corner", "wide", "bed"),
               needs=(("open", "A column crane stands on an open bed"), ("floor", "A column crane stands on a flat bed's floor")))
