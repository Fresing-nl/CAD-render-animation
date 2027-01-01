"""Full cab fittings. The first swatch in each menu is the part's standard."""
from dataclasses import dataclass
from typing import Callable, Optional

from ..cab_room import Inner
from ..looks.cab_materials import Piece
from ..spec import Field, Option


@dataclass(frozen=True)
class Front(Inner):
    """The mounting dimensions and door drawing travel with the part on the shelf."""
    rise: Optional[float] = None
    projection: float = 0.
    door_trim: Optional[Callable] = None


def finish(families, standard, key="material", label="Material"):
    piece = Piece(tuple(families.split()), "cab_" + standard)
    order = dict.fromkeys((piece.standard, *piece.options()))
    return Field(key, label, tuple(Option(k, k[4:].replace("_", " ").capitalize()) for k in order))


def menu(key, label, *options):
    return Field(key, label, tuple(Option(*pair) for pair in options))


def fitting(slot, key, title, draw, fields, asks=(), **kw):
    return Front(key, title, draw, slot="in_" + slot, weight=0., asks=asks, fields=fields, **kw)


FABRIC = finish("leather imitation cloth suede velour", "twill", label="Cover")
SEAM = menu("sewing", "Stitching", ("double", "Double row"), ("plain", "Plain"),
            ("pipes", "Channels"), ("diamonds", "Diamonds"), ("piping", "Piping"))
