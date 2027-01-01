"""Look up a planner's name on the correct shelf (1031c). A request is not a placement."""
from __future__ import annotations

from functools import lru_cache

from . import garden_things as G

# The same word can mean a different object in the garden or on the quay.
STREET = {"bench": "street_bench", "bin": "collection_bin", "cabinet": "electric_cabinet", "skip": "street_skip"}
FURNITURE = ("bin", "cabinet", "skip")
LAND = {"bench": "wayside_bench", "swing": "play_swing"}
STAGES = {"sown": "young", "growing": "high", "harvested": "stubble"}


def street(kind: str, profile: str, text: str = "") -> dict | None:
    name = STREET.get(kind, kind)
    choices = G.things("street_things")[name].choices
    options = {}
    if "country" in choices:
        options["country"] = profile
    if kind == "speed" and text:
        if str(text) not in choices["limit"]:
            return None                    # never put a different speed on a mapped sign
        options["limit"] = str(text)
    return G.ask(name, **options)


@lru_cache(maxsize=None)
def footprint(kind: str, profile: str) -> tuple:
    outline = G.info(street(kind, profile)).outline
    return tuple(2 * max(map(abs, axis)) for axis in zip(*outline))


def reserved(kind: str, profile: str, size) -> tuple:
    """Keep the original dimensions, allowing extra room for a wider model such as a bin cage."""
    if kind not in FURNITURE:
        return size[:2]
    w, d = footprint(kind, profile)
    return max(size[0], w), max(size[1], d)


def land(kind: str, piece: dict) -> dict | None:
    if kind == "crop":
        crop = piece.get("crop")
        stage = STAGES.get(piece.get("stage"))
        model = G.things("land_things").get(crop)
        if not model or stage not in model.choices.get("stage", ()):
            return None                    # retain the field paint for an unsupported crop
        return G.ask(crop, stage=stage)
    return G.ask(LAND.get(kind, kind))
