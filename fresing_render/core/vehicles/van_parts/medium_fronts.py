"""Bumpers, headlamps and grilles of the medium van (task 0887c). Drawn in ``vans_new/medium.py``, beside its own."""
from ..slots import Part
from ..vans_new import medium as VAN
from ._nose import shape


def _part(i, label, slot, style, **kw):
    return Part(i, label, shape(VAN, slot, style), slot=slot, fits=("medium",), **kw)


MODULES = (
    _part("medium_bumper_painted", "Painted, grey below", "bumper", "painted", weight=5),
    _part("medium_bumper_skid", "With a skid plate and round fog lamps", "bumper", "skid", openings={"foglamps": None}, weight=1.5),
    _part("medium_lamps_halogen", "Halogen", "headlamps", "halogen", weight=5),
    _part("medium_lamps_line", "LED with a line of light below", "headlamps", "line", weight=2),
    _part("medium_grille_plain", "Plain, grey", "grille", "plain", weight=5),
    _part("medium_grille_bright", "Two bright bars", "grille", "bright", weight=2),
)
