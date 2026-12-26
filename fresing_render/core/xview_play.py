"""Playing an exploded view (task 0480f, the owner's picks P1 + S1 of study 0480) – the parts without Blender.

An exploded view (``core/xviews.py``) keeps, for each of its pieces, an offset in the piece's CAD parent's frame; at a
share ``shown`` (0 … 1) the piece stands at ``T(offset x shown) @ rest``. Playing it means:

* **Explode to view** (an animation step): each piece of the view from its place at From % to its place at To %;
  a piece the view does not move gets no key.
* **A saved scene / the turntable**: the view shown at N % (stored as the view's name and the %, never the places).
* **An Assembly sequence that ends in a view** (S1): each part flies to where the view puts it – its own offset plus
  those of the sub-assemblies above it (they carry it), each turned into the world by its CAD parent's turn – instead
  of the sequence's own spread. Order and times stay the sequence's.
"""

from __future__ import annotations

import numpy as np

MOVED = 1e-9                 # m: an offset shorter than this moves nothing (a piece "kept in place")


def share(percent: float) -> float:
    """A % of a step, a scene or the turntable as a share 0 … 1 (clamped)."""
    return min(max(float(percent), 0.0), 100.0) / 100.0


def shares(b_from: float, b_to: float) -> tuple[float, float]:
    """(from, to) of an Explode to view step as shares."""
    return share(b_from), share(b_to)


def moves(offset) -> bool:
    """Does a piece with this offset (metres) move at all?"""
    return float(np.linalg.norm(np.asarray(offset, float))) > MOVED


def world_offset(chain) -> np.ndarray:
    """S1: how far a part is from its CAD place (world, metres) when the view is shown at 100 %. ``chain`` = for the
    part and every sub-assembly above it: (the 3 x 3 turn of its CAD parent in the world, its offset in that frame, or
    None when the view does not move it). Offsets are pure moves, so they add up."""
    out = np.zeros(3)
    for rot, off in chain:
        if off is None:
            continue
        out += np.asarray(rot, float).reshape(3, 3) @ np.asarray(off, float)
    return out


def pct(v: float) -> str:
    return f"{min(max(float(v), 0.0), 100.0):.0f} %"


def shown_words(view: str, shown: float) -> str:
    """'Crane taken apart at 60 %' – a saved scene's or the turntable's view (the Start scene list, the scene's box)."""
    return f"{view} at {pct(shown)}"


def step_label(view: str, b_from: float, b_to: float) -> str:
    """An Explode to view step's name in the list."""
    if not view:
        return "Explode to view"
    a, z = share(b_from), share(b_to)
    if a == 0.0 and z == 1.0:
        return f"Explode to {view}"
    if a == 1.0 and z == 0.0:
        return f"Together from {view}"
    return f"{view} {pct(b_from)} → {pct(b_to)}"


def gone_words(view: str) -> str:
    """A step, scene or turntable whose view was deleted: said, never a silent nothing."""
    return f"the exploded view '{view}' is gone (deleted): pick another one"
