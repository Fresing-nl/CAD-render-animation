"""The app's own ground looks (task 0627b; no Blender): the 8 plain looks the terrain's ground kinds start with.

One look per kind of ``core/terrain.KINDS``, id ``ground:<kind>``, in the same order (``IDS``). A look is a few plain
numbers – two colours a pattern mixes between, a roughness, the pattern's size in metres, a bump strength and the
pattern kind ("noise" for soft ground, "voronoi" for stones) – that ``blender/ground_looks.group`` turns into a node
group with one BSDF output. Deliberately plain: "must look real" is task 0633, photo grounds from the picker 0632
(their ids are not ``ground:…`` and are not built here). 0638 (a ground to the horizon) uses the same looks so the
horizon's grass is the terrain's grass.

Colours are linear RGB (what a material's Base Color takes), 0 … 1.
"""

from __future__ import annotations

from . import terrain as T

PREFIX = "ground:"
VERSION = 1                 # raise when a look's numbers change: the node groups are made again (``group``)

# kind: (colour a, colour b, roughness, pattern size m, bump strength, pattern)
_LOOKS = {
    "grass": ((0.080, 0.160, 0.035), (0.160, 0.220, 0.060), 0.85, 1.5, 0.25, "noise"),
    "gravel": ((0.300, 0.280, 0.250), (0.450, 0.430, 0.400), 0.90, 0.08, 0.50, "voronoi"),
    "sand": ((0.550, 0.470, 0.330), (0.660, 0.580, 0.420), 0.90, 0.6, 0.15, "noise"),
    "asphalt": ((0.045, 0.047, 0.050), (0.090, 0.090, 0.095), 0.75, 0.05, 0.15, "noise"),
    "concrete": ((0.420, 0.410, 0.390), (0.550, 0.540, 0.510), 0.85, 0.8, 0.08, "noise"),
    "rock": ((0.220, 0.200, 0.180), (0.380, 0.350, 0.320), 0.80, 0.5, 0.60, "voronoi"),
    "mud": ((0.100, 0.070, 0.045), (0.170, 0.120, 0.080), 0.45, 0.7, 0.30, "noise"),
    "snow": ((0.800, 0.820, 0.860), (0.920, 0.930, 0.950), 0.60, 1.0, 0.10, "noise"),
}

IDS: tuple = tuple(PREFIX + k for k in T.KINDS)
PATTERNS = ("noise", "voronoi")


def known(look_id) -> bool:
    """``look_id`` is one of the app's ground looks."""
    return look_id in IDS


def kind_of(look_id: str) -> str:
    """The ground kind a look id names ("ground:gravel" -> "gravel"); a ValueError for any other id."""
    if not known(look_id):
        raise ValueError(f"'{look_id}' is not one of the app's ground looks")
    return look_id[len(PREFIX):]


def look(look_id: str) -> dict:
    """A look's settings: ``a`` / ``b`` (linear RGB the pattern mixes between), ``roughness``, ``scale`` (the
    pattern's size in metres), ``bump`` (strength), ``pattern`` ("noise" | "voronoi"). A copy: change it freely."""
    a, b, rough, scale, bump, pattern = _LOOKS[kind_of(look_id)]
    return {"id": look_id, "a": tuple(a), "b": tuple(b), "roughness": float(rough), "scale": float(scale),
            "bump": float(bump), "pattern": pattern}


def swatch(look_id: str) -> tuple:
    """The look's swatch colour (linear RGB): the middle of its two colours."""
    lk = look(look_id)
    return tuple((x + y) / 2 for x, y in zip(lk["a"], lk["b"]))


def name(look_id: str) -> str:
    """What the look is called ("Gravel")."""
    return T.KINDS[kind_of(look_id)].words


def for_kind(kind: str) -> str:
    """The app's look of a ground kind ("gravel" -> "ground:gravel")."""
    if kind not in T.KINDS:
        raise ValueError(f"There is no ground kind '{kind}'")
    return PREFIX + kind


def key(look_id: str) -> str:
    """What the look's node group is made from, as text: a group whose key differs is made again."""
    lk = look(look_id)
    return f"v{VERSION} " + repr(sorted(lk.items()))
