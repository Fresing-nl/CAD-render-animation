"""One accessory per file. Dimensions in millimetres in the drawings, metres in the vehicle."""
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from functools import lru_cache


@dataclass(frozen=True)
class Thing:
    label: str
    places: str                 # suitable mounts, in preference order
    size: tuple                  # depth, width, height including fittings and movement
    draw: object
    powered: bool = False
    swings: bool = False


@lru_cache(None)
def catalogue():
    return {p.stem: import_module(f"{__name__}.{p.stem}").THING
            for p in sorted(Path(__file__).parent.glob("*.py")) if not p.name.startswith("_")}
