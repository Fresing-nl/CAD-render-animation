"""Multi-crane lifts (task 0610, piece C): which crane holds which lift point when the load hangs from a gear-window
set (0546) – a STUB until piece C fills it in."""

from __future__ import annotations


def core_parts(scene, it, load):
    """(holds, spreaders, links) for ``MM.Lift`` walked from the load's gear-window set, or None (Rigging's sling: the
    lift's own hold rows)."""
    return None


def spreader_objects(scene, it) -> list:
    """[[objects of spreader 1], …]: what the hang empties of bodies 1, 2 … carry."""
    return []
