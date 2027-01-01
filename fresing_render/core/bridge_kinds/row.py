"""A kind of great bridge: its row (task 1035e)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    words: str
    least: float                 # m: the spans it is built for
    most: float
    share: float = 0.5           # of its length the great opening usually takes
    around: float = 1.0          # its length with what it needs beside the opening, per m of span
    moves: bool = False
    bends: bool = False          # it follows a road that bends
    paint: str = "grey"
    order: int = 50
