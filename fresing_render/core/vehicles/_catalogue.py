"""Finish the vehicle menu once, under Python's import lock (1054e).

Some designs are defined by a family of parts. A machine may bring a new
kind, too. Keep the original file order, including for random selection.
"""
from importlib import import_module

from . import found, spec


def _finish():
    kinds, designs = spec._KINDS.copy(), spec._DESIGNS.copy()
    try:
        for name in found("SHELF"):
            frame = import_module(f"{__package__}.{name}")
            for design in getattr(frame, "designs", tuple)():
                spec.register_design(design)
    except Exception:
        # Python removes a failed import. Undo its registrations too, so that
        # a retry sees neither duplicate designs nor half the machine kinds.
        spec._KINDS, spec._DESIGNS = kinds, designs
        raise


_finish()
spec._ready = True
