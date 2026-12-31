"""Steel beams under the track."""

from .. import rail_bridge_shapes as B
from ..rail_work_row import Kind

KIND = Kind("girder", "Steel beams under the track", "Two welded steel beams under each track, open timbers or stones on them, on stone or brick piers.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 20.0, "Between piers", (6.0, 40.0), least=5.0,
            decks=("timber", "ballast"), years=(1880, 9999), countries=("us", "de", "nl"), for_what=("water", "dip"), posts="console")


def beam(s, span):
    return min(max(0.9, span / 11.0), 3.4) + B.COVER_PLATE


def build(m, s, at, under, ground):
    B.girders(m, s, at, under)
