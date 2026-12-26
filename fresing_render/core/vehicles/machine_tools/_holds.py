"""Which pieces of the attachments hold something (task 0908e), for ``core/carried_marks.py`` (tasks/0898/MATERIAL-API.md, section 1).

    for piece in layout.pieces():
        got = holds(piece)                       # None, or ("BUCKET", {"usual": "Wet sand"}) …
        if got: text = cm.mark(got[0], **got[1])      # on the part that is this piece, in the piece's own axes (``Posed.at``, ``.rot``)

The insides are found from the piece's own shape, whichever way it hangs. A bucket whose floor is bars (sorting, mowing) is not here: nothing stays in it for
``carried_marks``, whose insides given as numbers must stand level (open point for 0898b).
"""
from __future__ import annotations

HOLDS = {
    ("buckets", "digging"): ("BUCKET", "Wet sand"), ("buckets", "ditch"): ("BUCKET", "Mud"), ("earth", "cable"): ("BUCKET", "Wet sand"), ("earth", "grading"): ("BUCKET", "Mud"),
    ("earth", "trapezoid"): ("BUCKET", "Clay"), ("earth", "rock"): ("BUCKET", "Rubble"), ("rock", "sifter"): ("BUCKET", "Rubble"), ("digger_tools", "clamshell"): ("GRAB", "Wet sand"),
}


def holds(piece):
    """None, or (the kind of inside, what ``carried_marks.mark`` is told more) of a piece of a tool."""
    got = HOLDS.get((piece.module.id, getattr(piece.v, "part", None)))
    return None if got is None else (got[0], {"usual": got[1], "up": None})
