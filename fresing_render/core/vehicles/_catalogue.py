"""Finish the vehicle menu once, under Python's import lock (1054e).

Some designs are defined by a family of parts. A machine may bring a new
kind, too. Keep the original file order, including for random selection.
"""
from importlib import import_module

from . import found, spec

for name in found("SHELF"):
    frame = import_module(f"{__package__}.{name}")
    for design in getattr(frame, "designs", tuple)():
        spec.register_design(design)

spec._ready = True
