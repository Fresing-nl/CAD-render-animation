"""Ready rows of vehicles that stay together (task 0905a). Lengths: ``tasks/0905/REF-trains.md``."""
from __future__ import annotations

from ..train_frame import Field, Option, Unit


def cars(*n):
    return (Field("cars", "Cars", tuple(Option(str(k), str(k)) for k in n)),)


def row(first, middle, last=None, some=None):
    """A row between two ends: ``some`` = {number in the row: another middle car}."""
    def make(v):
        n = int(v.cars) - 2
        return ((first, {}, False), *(((some or {}).get(k, middle), {}, False) for k in range(n)), (last or first, {}, True))
    return make


def shared(v):
    """Two power cars, between them a row on shared bogies: the first car has a bogie of its own, the last too."""
    n = int(v.cars) - 2
    return (("fast_power", {}, False), ("fast_shared_end", {}, False), *(("fast_shared_mid", {}, False),) * (n - 2), ("fast_shared_end", {"rear": "rests"}, True), ("fast_power", {}, True))


def regional(v):
    """The first middle car stands on two shared bogies, each further one on its own rear one and on the car ahead."""
    n = int(v.cars) - 2
    return (("regional_end", {}, False), ("regional_mid", {}, False), *(("regional_mid", {"front": "rests"}, False),) * (n - 1), ("regional_end", {}, True))


def tram(v):
    n = (int(v.bodies) - 3) // 2
    return (("tram_end", {}, False), *((("tram_mid", {}, False), ("tram_short", {}, False)) * n), ("tram_mid", {}, False), ("tram_end", {}, True))


def two(first, second=None):
    """Two halves on three bogies: the first one's rear bogie carries both."""
    return lambda v: ((first, {}, False), (second or first, {"rear": "rests"}, True))


TWO = dict(kind="rail_wagon", close=False)
MODULES = (
    Unit("intercity", "Intercity train", cars=row("intercity_end", "intercity_mid"), weight=4, fields=cars(4, 3, 5, 6, 8)),
    Unit("double_deck", "Double deck intercity train", cars=row("double_end", "double_mid"), weight=5, fields=cars(6, 4), about="108 or 162 m"),
    Unit("fast", "High speed train", cars=row("fast_end", "fast_mid", some={1: "fast_wire", 4: "fast_wire"}), weight=3, fields=cars(8, 6), about="200 m, motors all along it"),
    Unit("fast_shared", "High speed train, shared bogies", cars=shared, weight=2, fields=cars(10, 8), about="200 m: a power car at each end, two decks between"),
    Unit("regional", "Regional train", cars=regional, weight=6, fields=cars(3, 4), about="60 or 76 m"),
    Unit("light", "Light train with an engine room", cars=lambda v: (("light_end", {}, False), ("light_power", {}, False), ("light_end", {}, True)), weight=2, about="39 m, for side lines"),
    Unit("metro", "Metro train", kind="rail_metro", cars=row("metro_end", "metro_mid"), weight=4, fields=cars(6, 3), about="116 or 60 m"),
    Unit("tram", "Tram, low floor", kind="rail_tram", cars=tram, weight=5, fields=(Field("bodies", "Bodies", (Option("5", "5"), Option("7", "7"), Option("3", "3"))),), about="30 m: short bodies on bogies carry the long ones"),
    Unit("container_80", "Container wagon, 80 ft in two halves", cars=two("container_80_half"), weight=4, **TWO),
    Unit("container_90", "Container wagon, 90 ft in two halves", cars=two("container_90_half"), weight=5, **TWO),
    Unit("pocket", "Pocket wagon for two trailers", cars=two("pocket_half"), weight=4, **TWO),
    Unit("cars", "Car carrier", cars=lambda v: (("cars_half", {}, False), ("cars_half", {}, True)), weight=3, **TWO),
    Unit("heavy", "Twenty-axle wagon, the load hangs in it", cars=lambda v: (("heavy_half", {}, False), ("heavy_load", {}, False), ("heavy_half", {}, True)), weight=.2, **TWO),
    Unit("steam", "Steam engine and tender", kind="rail_loco", cars=lambda v: (("steam_goods", {}, False), ("tender", {}, False)), weight=.5),
)
