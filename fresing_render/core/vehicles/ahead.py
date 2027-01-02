"""The shapes of vehicles that take long, made ahead (task 0836g; no Blender).

A truck's cab or a van's body takes 10 – 30 s at each of its two levels, a swapped part a few seconds, once per PC; everything else of a vehicle takes hundredths of a second.
``missing(specs, folder)`` = the ones that are not on the disk yet, as jobs of plain data; ``job`` makes one (in a helper program,
``clash_pool.Pool``: a job goes there as text, never as an object). ``blender/vehicle_ahead.py`` runs them.
"""
from __future__ import annotations

import os

from . import bake, modular, spec

LEVELS = ("near", "light")


def _groups(sp: dict, levels, parts: bool = False) -> list:
    """[(pieces that are made in one go, the levels of each file)] of what takes long. A cab with a part swapped is cut into a core and pieces,
    all out of one calculation; a swapped part (a bumper, a grille) is one by itself and is kept with both levels in one file.
    ``parts``: as a vehicle whose wheels, doors … move (one that is coupled): cut out of one calculation, both levels in one file."""
    d = spec.design_of(sp)
    if d is None or d.frame is None:
        return []
    lay = d.frame.drawn(sp, parts)
    got = lay.pieces()
    cab = [p for p in got if p.kind == "cab"]
    more = []
    if spec.is_full(sp):                                              # full detail besides (task 1017a): the cab again, and whatever else draws more there
        rich = modular.pieces_at(lay, modular.FULL)
        more = [([p for p in rich if p.kind == "cab"], (modular.FULL,))] + [([p], (modular.level_of(p.module, modular.FULL),)) for p in rich if p.kind in ("part", "inside", "behind", "body", "head", "bogie", "set") and (p.kind in ("part", "inside", "behind") or p.module.full)]
    return more + [(cab, lv) for lv in ([LEVELS] if parts else [(level,) for level in levels]) if cab] + [([p], LEVELS) for p in got if p.kind == "part"]


def _paths(pieces, levels, folder: str, parts: bool = False) -> list:
    return [bake.piece_path(p, folder, parts, levels) for p in pieces]


def missing(specs, folder: str, levels=LEVELS, parts: bool = False) -> list:
    """Jobs (vehicle as text, which of its groups, the levels asked for, folder, in moving parts), each shape once, the longest first."""
    out, seen, known = [], set(), set()
    for sp in specs if folder else ():
        k = spec.shape_key(sp), spec.is_full(sp)
        if k in known:
            continue
        known.add(k)
        for i, (pieces, lv) in enumerate(_groups(sp, levels, parts)):
            new = [q for q in _paths(pieces, lv, folder, parts) if q not in seen]
            seen.update(new)
            if not all(map(os.path.exists, new)):
                out.append((not any(p.kind == "cab" for p in pieces), (spec.write(sp), i, tuple(levels), folder, parts)))
    return [j for _short, j in sorted(out, key=lambda q: q[0])]


def job(_shared: dict, j: tuple):
    """Make one and keep it on the disk (a generator, as ``clash_pool`` wants it)."""
    text, i, levels, folder, parts = j
    yield 0.0
    sp = spec.read(text)
    near, far = spec.design_of(sp).frame.limits
    pieces, lv = _groups(sp, levels, parts)[i]
    for p in pieces:
        bake.cached_piece(p, near, far.get(p.kind, 0) if lv[0] == "near" else 0, folder, parts, lv)
    return True
