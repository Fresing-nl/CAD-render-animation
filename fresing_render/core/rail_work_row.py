"""One row of what a railway track can lie on, in or between (tasks 0904g, 0904i): ``Kind``, and ``Mouth`` for the ways a tunnel can begin. No Blender, imports
nothing: the kinds' own files and ``rail_work_kinds`` both read it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    words: str
    group: str                  # bridge | tunnel | bank | hall | port
    looks: tuple = ()           # ((id, name), …), the first is the usual one
    span: float = 0.0           # m: usual (piers, stairs, stands, a crane's rails); 0: it has none
    span_words: str = ""
    span_range: tuple = (0.0, 0.0)
    sides: bool = False         # it can stand on one side only
    decks: tuple = ()           # what the track lies on there, the first is the usual one
    least: float = 4.0          # m it is long at least
    most: float = 0.0           # m it is long at most (0: as long as you like)
    years: tuple = (0, 9999)    # built from … to: what the proposal goes by
    countries: tuple = ()       # where it is seen most
    for_what: tuple = ()        # road | water | track | dip | brook: what it passes over best
    wall: str = ""              # "stone" | "brick": what its "wall" faces are when the look is a colour
    posts: str = "deck"         # an overhead line's posts: "deck" stand on it | "console" on brackets outside it | "past" none on it | "roof" the wire hangs from it


@dataclass(frozen=True)
class Mouth:
    """A way a tunnel begins. ``front``: m of its own work before the hill's face (a hood, a gallery, a ramp); ``wall``: "" = the tunnel's own look."""
    id: str
    name: str
    words: str
    front: float = 0.0
    wall: str = ""
    years: tuple = (0, 9999)
    countries: tuple = ()
    roof: bool = True           # the front has a roof over the track (a wire hangs from it)
