"""Bumpers, headlamps and what stands between the lamps of the electric van (task 0887c). Drawn in ``vans_new/electric.py``, beside its own."""
from ..slots import Part
from ..vans_new import electric as VAN
from ._nose import shape


def _part(i, label, slot, style, **kw):
    return Part(i, label, shape(VAN, slot, style), slot=slot, fits=("electric",), **kw)


MODULES = (
    _part("electric_bumper_grey", "Grey field, for the working day", "bumper", "grey", weight=3),
    _part("electric_bumper_skid", "Long slots and a skid plate", "bumper", "skid", weight=1.5),
    _part("electric_lamps_round", "Round lenses in rings of light", "headlamps", "round", weight=3),
    _part("electric_lamps_line", "Four small lenses in a row", "headlamps", "line", weight=2),
    _part("electric_strip_field", "Dark field with strokes", "grille", "field", weight=3),
    _part("electric_strip_bright", "One bright bar", "grille", "bright", weight=2),
)
