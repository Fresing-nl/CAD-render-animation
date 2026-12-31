"""The pieces a building is drawn with (task 1018c): one file a family, found by their names. Pure Python, no Blender. How to
write one: ``tasks/1018/DRAW-API.md``.

    op = opening(kind="window", w=1.8, h=1.5, level=2, words=ST.piece(b, "W"))      everything of one window, in its own frame
    op.shared        the part every window like it has in common: one mesh for a whole street
    op.body          the part that wears the house's own wall, and the panes: goes into the building's own mesh

A module of this folder names its pieces in ``PIECES = {"ledge/stone": function, …}`` – the family is the word of the style
(``building_styles.OPENING_WORDS``), then its value. A value nobody drew yet gets the family's plain one (``PLAIN``) and is
named in ``Drawn.said``: a building never fails over a piece.
"""

from __future__ import annotations

import importlib
import json
import pkgutil

import numpy as np

from .mesh import Mesh, Pack, outline, rise

BLOCK, LIGHT, FULL, CLOSE = 0, 1, 2, 3
SHARED_MOST = 40000                          # triangles of one shared piece at CLOSE; a heavier one is drawn as at FULL
ARC = {BLOCK: 6, LIGHT: 6, FULL: 12, CLOSE: 24}     # corners of an arched head: the hole and all that lies round it take the same

# what a face belongs to; the building's place (``main/0/2/1``) is kept beside it. New ones at the end
WHATS = ("wall", "gable", "plinth", "reveal", "glass", "frame", "door", "handle", "bell", "step", "ledge", "lintel", "surround", "shutter",
         "hinge", "canopy", "porch", "balcony", "rail", "box", "band", "corner", "eaves", "gutter", "downpipe", "verge", "roof", "ridge",
         "valley", "dormer", "chimney", "pot", "parapet", "coping", "post", "timber", "louvre", "gate", "niche", "awning", "sign", "aircon",
         "flowers", "boarded", "washing", "plants", "chairs", "dish", "solar", "roof window", "antenna", "vents", "climber", "scaffold",
         "fence", "path", "flashing", "blind", "tiles", "grid", "vent")
WHAT = {w: i for i, w in enumerate(WHATS)}
STEP = 64                                    # a face's tag = the place's number * STEP + what

# family -> the word drawn when the wanted one is missing
PLAIN = {"lintel": "none", "ledge": "stone", "surround": "band", "shutters": "panel", "rail": "bars", "over": "canopy", "panel": "flush",
         "balcony": "slab", "box": "square", "boxroof": "flat", "eaves": "gutter", "verge": "flush", "chimney": "plain", "fence": "low wall",
         "kind": "window", "life": "none"}

_found: dict = {}


def pieces() -> dict:
    """Every piece by its name, from every module of this folder."""
    if not _found:
        for m in sorted(x.name for x in pkgutil.iter_modules(__path__)):
            _found.update(getattr(importlib.import_module(f"{__name__}.{m}"), "PIECES", {}))
    return _found


def find(family: str, word: str, said: set | None = None):
    """The function that draws it; the family's plain one, and a sentence in ``said``, when there is none."""
    got = pieces().get(f"{family}/{word}")
    if got is None and word != "none":
        if said is not None:
            said.add(f"Nobody has drawn the {family} {word!r} yet: the plain one stands there.")
        got = pieces().get(f"{family}/{PLAIN.get(family, 'none')}")
    return got


class Op:
    """One opening being drawn. x = 0 … w, z = 0 … h; y = 0 is the wall's face, the frame lies ``depth`` behind it."""

    def __init__(self, kind, w, h, level, words, room=(0.3, 0.3), floor=0.0, wall_h=0.4, use="home", up=1.0, said=None):
        self.kind, self.w, self.h, self.level, self.words = kind, w, h, level, words
        self.left, self.right = room         # free wall beside it, before the next opening or the wall's end
        self.floor = floor                   # how far the ground (of an upper storey: its floor) lies below the opening's foot
        self.up = up                         # free wall above it, up to the next opening or the eaves
        self.wall_h = wall_h
        self.use = use
        self.full = level >= FULL            # 3 m away and nearer
        self.close = level >= CLOSE          # 1 m away: a piece without a drawing of its own for it is the full one
        self.said = said if said is not None else set()
        self.shared, self.body = Mesh(), Mesh()
        self.head = words.get("head", "flat")
        self.depth = float(words.get("depth", 0.1))
        self.f = float(words.get("frame", 0.06))
        self.arc = ARC[level]
        self._variant = (0, "lived in", "timber")
        self._used = False

    def _value(self, index):
        self._used = True
        return self._variant[index]

    number = property(lambda self: self._value(0))
    care = property(lambda self: self._value(1))
    frame = property(lambda self: self._value(2))

    def word(self, key, default="none"):
        return self.words.get(key, default)

    def tag(self, what: str) -> None:
        self.shared.tag = self.body.tag = WHAT[what]

    def shape(self, inset=0.0, foot=None, h=None):
        return outline(self.w, self.h if h is None else h, self.head, inset, foot, self.arc)

    @property
    def spring(self) -> float:
        return self.h - rise(self.w, self.h, self.head)

    def draw(self, family: str, word: str) -> None:
        fn = find(family, word, self.said)
        if fn:
            fn(self)


class Piece:
    """An opening drawn once: ``shared`` and ``body`` as packs."""

    def __init__(self, op: Op):
        self.shared, self.body, self.said = op.shared.pack(), op.body.pack(), frozenset(op.said)

    def same(self, other) -> bool:
        return all(a.looks == b.looks and all(_equal(getattr(a, k), getattr(b, k)) for k in Pack.KEYS)
                   for a, b in ((self.shared, other.shared), (self.body, other.body)))


def _equal(a, b) -> bool:
    return a is b or a is not None and b is not None and np.array_equal(a, b)


_kept: dict = {}
KEEP_MOST = 6000


def key_of(kind, w, h, level, words, room, floor, use, up) -> tuple:
    # Wear on the step or slab is used only at CLOSE. The reference full
    # piece must have the same key as a house drawn directly at full.
    if level < CLOSE and "_masonry" in words:
        words = {k: v for k, v in words.items() if k != "_masonry"}
    return kind, w, h, level, json.dumps(words, sort_keys=True), room, floor, use, up


def _drawn(key_at, level: int, draw, variant=()) -> tuple:
    """(key, Piece), kept. ``key_at(level)`` = its key, ``draw(level)`` = its Op. At CLOSE a piece that looks no different from the full
    one **is** the full one (one mesh for both); one heavier than ``SHARED_MOST`` is drawn as at FULL and says so."""
    key = key_at(level)
    # A piece which never asks for the variant keeps the ordinary key.
    base = key
    if level >= CLOSE:
        key += (variant,)
    got = _kept.get(base) or _kept.get(key)
    if got is not None:
        return got
    op = draw(level)
    if not op._used:
        key = base
    got = key, Piece(op)
    if level >= CLOSE:
        full, mine = _drawn(key_at, FULL, draw), got[1]
        many = mine.shared.triangles()
        if mine.same(full[1]):                                       # a railing along a whole front can be too much as it is
            got = full if many <= SHARED_MOST else _drawn(key_at, LIGHT, draw)
        elif many > SHARED_MOST:
            mine = Piece(draw(FULL))
            mine.said |= {f"{key[0]} has {many} triangles close by, more than {SHARED_MOST}: it is drawn as from 3 m."}
            got = key, mine
    if len(_kept) > KEEP_MOST:
        _kept.clear()
    _kept[key] = got
    return got


def opening(kind, w, h, level, words, room=(0.3, 0.3), floor=0.0, use="home", up=1.0, *, number=0, care="lived in", frame="timber") -> tuple:
    """(key, Piece) – made once for every size and words, however many windows want it."""
    variant = (int(number) % 12, care, frame) if level >= CLOSE else ()

    def draw(lv):
        op = Op(kind, w, h, lv, words, room, floor, use=use, up=up)
        if lv >= CLOSE:
            op._variant = variant
        op.draw("kind", kind)
        return op
    return _drawn(lambda lv: key_of(kind, w, h, lv, words, room, floor, use, up), level, draw, variant)


def single(name: str, *args, level: int = FULL, number=0, care="lived in", frame="timber") -> tuple:
    """(key, Piece) of a piece that is no opening: a shutter's leaf, a dish, a chair. ``args`` = plain numbers and words."""
    variant = (int(number) % 12, care, frame) if level >= CLOSE else ()

    def draw(lv):
        op = Op(name, 1.0, 1.0, lv, {})
        if lv >= CLOSE:
            op._variant = variant
        fn = pieces().get(name)
        if fn is None:
            op.said.add(f"Nobody has drawn {name!r} yet: it is left out.")
        else:
            fn(op, *args)
        return op
    return _drawn(lambda lv: (name, lv, *args), level, draw, variant)


__all__ = ("BLOCK", "LIGHT", "FULL", "CLOSE", "SHARED_MOST", "ARC", "WHATS", "WHAT", "STEP", "PLAIN", "Op", "Piece", "Pack", "pieces", "find", "opening", "single")
