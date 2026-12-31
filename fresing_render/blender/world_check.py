"""Read the Outdoor tab's current pieces, leaving the view and project alone (1020a)."""

from types import SimpleNamespace

from ..core import world_check
from . import maker_scatter, maker_terrain, maker_water, maker_workshop


def place(scene):
    """The same inputs as a worked-out Place, also after a Workshop or Outdoor edit."""
    t = maker_terrain.current(scene)
    if t is None:
        raise ValueError(maker_terrain.problem(scene) or "Make the terrain first.")
    plants = maker_scatter.live(scene)
    ws = maker_workshop.get(scene)
    if plants is None and maker_scatter.problem(scene):
        raise ValueError(maker_scatter.problem(scene))
    if ws is None and maker_workshop.has_workshop(scene):
        raise ValueError(maker_workshop.error(scene))
    return SimpleNamespace(terrain=t, scatter=plants, workshop=ws, sea=maker_water.sea_level(scene))


def check(scene, **options):
    return world_check.check(place(scene), **options)


def inspect(scene, **options):
    return world_check.inspect(place(scene), **options)
