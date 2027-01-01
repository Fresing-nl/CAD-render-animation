"""Fences, walls and hedges of many kinds (task 1015f; hand-over note ``tasks/1015/BARRIER-API.md``). No Blender.

**One file a kind, found by itself**: every module here whose name has no underscore in front holds ``KIND = Kind(...)``. A new
kind is a new file. ``_kit.py`` draws (boards, wires, stones, leaves on a line over the ground), ``_hedge.py``, ``_wall.py`` and
``_fence.py`` hold what several kinds share, ``_looks.py`` says what they are made of, ``where.json`` which kinds stand where.

``extra_pieces.Barrier`` (and a garden's edge) asks for a kind by its id; the five older words (hedge, brick, stone, concrete,
wood) are kinds too, so a saved place keeps its fences. ``draw`` draws one of them whole: its stretches, its gates, its ends.

**Levels:** CLOSE (seen from 1 m: every brick, wire and leaf), NORMAL (from 4 m on), FAR (a few faces a metre)."""

from __future__ import annotations

import importlib
import json
import os
import pkgutil
from dataclasses import dataclass

import numpy as np

CLOSE, NORMAL, FAR = LEVELS = ("CLOSE", "NORMAL", "FAR")
FAMILIES = ("fence", "wall", "hedge")
SEASONS = ("summer", "winter")
AGE = 0.25                 # how old a barrier is when nobody says: a few years


@dataclass(frozen=True)
class Kind:
    """One kind. Sizes in m."""
    id: str
    name: str                       # as the owner reads it
    about: str                      # one line, for a tooltip
    family: str                     # FAMILIES
    draw: object                    # fn(run: _kit.Run): one unbroken stretch
    high: float = 1.8               # usual height
    wide: float = 0.05              # usual thickness
    post: tuple = ("bw_oak", 0.10)  # what a gate hangs on: (look, thick)
    leaf: str = "boards"            # the gate's leaf: _kit.LEAVES
    map: tuple = ()                 # what a map calls it: words of fence_type, wall, material, genus
    ground: bool = False            # it makes a step in the ground on its left
    defaults: tuple = ()            # stock settings shared with its gate
    order: int = 50                 # its place in a list


_ALL: dict = {}


def kinds() -> dict:
    """{id: Kind} of every file, in the order of a list: fences, walls, hedges."""
    if not _ALL:
        found = []
        for m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
            if not m.name.startswith("_"):
                k = importlib.import_module(f"{__name__}.{m.name}").KIND
                found.append(k)
        found.sort(key=lambda k: (FAMILIES.index(k.family), k.order, k.name))
        if len({k.id for k in found}) != len(found):
            raise ValueError("Two kinds of fence have one id")
        _ALL.update((k.id, k) for k in found)
    return _ALL


def looks() -> tuple:
    """((look id, words, colour), …) of what they are made of."""
    from . import _looks
    return tuple((k, v[0], v[1]) for k, v in _looks.LOOKS.items())


def draw(M, no: dict, t, points, closed: bool, kind: str, high: float, wide: float = 0.0, gates=(), age: float = AGE,
         season: str = "summer", seed: int = 0, level: str = NORMAL, details=None) -> None:
    """A barrier of ``kind`` along ``points`` put into the mesh ``M`` (``road_decks.Mesh``; ``no``: look id -> number in it).
    ``gates`` as ``area_pieces.Fence`` has them."""
    from . import _kit
    K = kinds()[kind]
    if level not in LEVELS:
        raise ValueError(f"A level is one of {', '.join(LEVELS)}")
    details = {**dict(K.defaults), **(details or {})}
    if K.family == "hedge":
        from ..fence_rules import PLANTS
        if kind in PLANTS:
            winter, months, density = PLANTS[kind]
            details["growth"] = (winter, density if details.get("month", 6) in months else 0)
    line = _kit.Line(points, closed)
    wide = wide or K.wide
    stops = [(m - w / 2, m + w / 2) for m, w, *_ in gates]
    s = 0.0
    for a, b in [*stops, (line.length, None)]:
        if a - s > 0.05:
            K.draw(_kit.Run(M, no, t, line, s, a, high, wide, age, season, seed, level,
                            (s > 0 or not closed or bool(gates), b is not None or not closed or bool(gates)), (s > 0, b is not None), details))
        s = b
    for g in gates:
        _kit.gate(_kit.Run(M, no, t, line, g[0] - g[1] / 2, g[0] + g[1] / 2, high, wide, age, season, seed, level, (True, True), details=details), K, g)


# ------------------------------------------------------------------------------------------------------ which kinds where

_WHERE: dict = {}


def where() -> dict:
    """``where.json``: {"countries": {code: {place: {kind: share}}}, "like": {code: code}, "words": {word: {kind: share}}}."""
    if not _WHERE:
        with open(os.path.join(os.path.dirname(__file__), "where.json"), encoding="utf-8") as f:
            _WHERE.update(json.load(f))
    return _WHERE


def mix(country: str = "", place: str = "back") -> dict:
    """{kind id: share, adding up to 1} for a place (``where()["places"]``) in a country (two letters; one the table does not
    have takes its neighbour's, else the plain one's)."""
    W = where()
    if place not in W["places"]:
        raise ValueError(f"There is no place '{place}' in the table: {', '.join(W['places'])}")
    c = str(country or "").upper()
    row = W["countries"].get(c) or W["countries"].get(W["like"].get(c, "")) or {}
    got = row.get(place) or W["countries"][""][place]
    all_ = sum(got.values())
    return {k: v / all_ for k, v in got.items()}


def pick(country: str = "", place: str = "back", number: float = 0.5) -> str:
    """One kind of ``mix`` by a number 0 … 1 (the same number, the same kind)."""
    m = mix(country, place)
    x = np.cumsum(list(m.values()))
    return list(m)[min(int(np.searchsorted(x, float(number) * x[-1], side="right")), len(m) - 1)]


def of_word(word: str, number: float = 0.5) -> str:
    """The kind for one of 1020d's words for a plot's boundary or its hedge ("low wall", "timber", "beech" …), "" = nothing."""
    key = str(word).strip().lower().replace(" ", "_")
    if key in ("none", ""):
        return ""
    if key in kinds():
        return key
    m = where()["words"].get(key.replace("_", " "))
    if not m:
        raise ValueError(f"Unknown fence kind {word!r}")
    x = np.cumsum(list(m.values()))
    return list(m)[min(int(np.searchsorted(x, float(number) * x[-1], side="right")), len(m) - 1)]


def of_map(tags: dict, family: str) -> str:
    """The kind a map's own words name (``fence_type``, ``wall``, ``material``, ``genus``, ``species``), "" when they say nothing."""
    # A full botanical name is more precise than its genus. For example,
    # Prunus spinosa is blackthorn even when genus=Prunus also appears.
    if family == "hedge":
        species = "_".join(str(tags.get("species", "")).lower().split())
        for k in kinds().values():
            if k.family == family and species in k.map:
                return k.id
    v = " ".join(str(tags.get(k, "")) for k in ("fence_type", "wall", "material", "species", "genus")).lower()
    v = set(v.replace(";", " ").replace(",", " ").split())
    for k in kinds().values():
        if k.family == family and v & set(k.map):
            return k.id
    return ""
