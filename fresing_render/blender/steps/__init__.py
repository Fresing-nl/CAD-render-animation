"""The step kinds of 6 Animation, one file each (task 0585g, study 0585 row J).

A step kind is a ``Kind``: its id and number (the saved enum value of ``FRAnimBlock.kind``), the words and icon of the
+ menu, a few flags, and the functions that make it what it is – its label, its keys at Build & play, its box in the
side panel, what the + sets on a new step. ``animation.py``, ``ui_motion.py``, ``ops_motion.py`` and ``props.py`` ask
this registry instead of a chain of ``kind ==`` lines.

**A new step kind is one new file** ``steps/<kind>.py`` with a line ``KINDS = (Kind(...),)`` and the next free number
(the last is ``CABLE_LIFT`` = 21; 20 is task 0861's; never a renumber or an insert: Blender stores the number, ``tests/data/compat/fields.json``
freezes them). Its settings still go at the end of ``FRAnimBlock`` in ``props.py``.

- Found by name, like ``blender/registry.py``: every ``steps/*.py`` not starting with ``_`` whose text has a line
  ``KINDS =``, imported in name order; ``all()`` is by number.
- **No ``bpy`` and no ``props`` at import:** ``props.py`` imports this package at its top to build ``BLOCK_KINDS``, so a
  kind file imports only this package at its top and everything else inside its functions.
- The hooks (all optional, plain functions of the kind's file):

  ``label(b) -> str``                    the step's name in the list when it has no Label of its own
  ``instant(b) -> bool``                 no length (Show, Hide, a camera cut); default ``Kind.instant_always``
  ``prepare(scene, anim, b, warnings)``  Build, before the steps are timed: works out a length that is not its own Lasts row
                                         (task 0846c: a drive's plan) and keeps what ``bake`` needs
  ``bake(k, b, f0, f1)``                 its keys; ``k`` = ``animation.Bake`` (the Build's state and shared moves)
  ``draw(context, box, col, scene, a, b)``  its rows in the step box (``col`` = the first split column)
  ``draw_motion(col, b)``                the rows under "Lasts" (default: Motion = the easing)
  ``add(context, a, b)``                 what the + sets on a new step (after ``new_duration``)
  ``duplicate(context, a, src, nb)``     Duplicate: what the copy must not share with ``src``
  ``picked(context, b)``                 Use selected took a subassembly for it
  ``after(scene, anim, blocks, warnings)``  once per Build, after the markers, with this kind's steps that are on (also
                                         none): keys made from all of them at once (task 0579d: the Screen step)
  ``cleared(scene)``                     Stop / Build's own clear of a built animation: put back what ``after`` made
  ``retimed(scene, a)``                  the steps of animation ``a`` got other starts, were switched on / off, removed
                                         or moved (``animation.steps_changed``; every kind with the hook is told)
  ``ways(w, b)``                         a kind that moves joints: how far each goes, as a ``real_speed.Way`` (or None);
                                         ``w`` = the ``real_speed.Walk`` that knows where the joints stand (task 0856e)

- ``camera`` (task 0854b) = what a step does with the camera, ``(b) -> mode``: a kind with it is a camera step (its keys
  are the Animation camera's, one track for all of them). Everything else asks ``steps.camera_mode(b)``, never the id.
- ``time_line`` (task 0856a) = an ``OnTimeLine``: what the kind is when it is put on the time line at a moment, and on
  which track (``blender/key_states.py``; tasks/0856/KEYS-API.md). A kind without one cannot be put there or dragged:
  it is refused in words, never guessed.
"""

from __future__ import annotations

import importlib
import os
import re
from dataclasses import dataclass
from typing import Callable, Optional

LASTS, PROGRAM, PARTS = "LASTS", "PROGRAM", "PARTS"     # ``Kind.length``: where its length comes from
STATE, PLAY, MARK = "STATE", "PLAY", "MARK"             # ``OnTimeLine.role`` (the words of ``core/key_states.py``)


@dataclass(frozen=True)
class OnTimeLine:
    """What a step is on the time line. ``role``, ``track`` and ``covers`` may be functions ``(scene, b)``: a camera
    step is a state (Move to) or plays (Orbit), a Move joint step's track is its joint's. They run for every step at
    every mouse move of a drag: no pass over the scene in them."""
    role: object                        # STATE it arrives at its moment | PLAY it starts there | MARK it happens there
    track: object = ()                  # the path of what it moves: ("motion",), ("motion", joint) …; () = nothing picked
    covers: object = ()                 # the tracks it moves as well (a pose puts the exploded parts back)
    fills: bool = True                  # a state: the move into it takes the whole gap (False: ``new_duration``)
    check: Optional[Callable] = None    # (scene, b) -> why it cannot be put on the time line ("" = it can)
    link: Optional[Callable] = None     # (scene, b, above, write) -> does it start as ``above`` (its track's steps that
    #                                     end before it, first to last) leaves it? ``write``: make it so
    read: Optional[Callable] = None     # (scene, b, before): put the length that follows from its program or parts
    #                                     into ``b.duration`` (kinds whose ``Kind.length`` is not LASTS); ``before`` =
    #                                     the switched-on steps that start earlier, in time
    name_of: Optional[Callable] = None  # (b) -> what is reached, on its key (task 0856c: "Lifted", not "To pose
    #                                     Lifted"); "" or None: the step's name in the list

    @staticmethod
    def _of(value, scene, b):
        return value(scene, b) if callable(value) else value

    def role_of(self, scene, b) -> str:
        return self._of(self.role, scene, b)

    def track_of(self, scene, b) -> tuple:
        return self._of(self.track, scene, b)

    def covers_of(self, scene, b) -> tuple:
        return self._of(self.covers, scene, b)


@dataclass(frozen=True)
class Kind:
    id: str
    number: int
    label: str
    description: str
    icon: str
    add_label: str = ""                 # the + menu's words, when other than ``label``
    motion: bool = False                # moves joints or parts (a Back to CAD step looks past the steps that do not)
    picks_joint: bool = False           # works on one picked joint (Move joint, Run motor)
    own_speed: bool = False             # moves at a speed typed on the step (Run motor): "At real speed" says nothing to it
    target: bool = False                # works on a subassembly picked with Use selected
    length: str = LASTS                 # LASTS: its own Lasts row; PROGRAM: from the program; PARTS: from the parts
    new_duration: float = 2.0           # the + gives a new step this length (s)
    instant_always: bool = False        # no length at all (Show, Hide)
    own_limits_line: bool = False       # says a joint stopped at its limit on its own row (Move joint)
    label_of: Optional[Callable] = None
    instant: Optional[Callable] = None
    prepare: Optional[Callable] = None
    bake: Optional[Callable] = None
    walk: Optional[Callable] = None     # task 0835f: (k, b, f0, f1) as ``bake``, but only what it does to the joints and
    #                                     nothing written outside ``k`` (``film_walk``); a kind that moves joints gives it
    draw: Optional[Callable] = None
    draw_motion: Optional[Callable] = None
    add: Optional[Callable] = None
    duplicate: Optional[Callable] = None
    picked: Optional[Callable] = None
    after: Optional[Callable] = None
    cleared: Optional[Callable] = None
    retimed: Optional[Callable] = None
    ways: Optional[Callable] = None             # task 0856e: how it moves the joints (``real_speed.Way``)
    camera: Optional[Callable] = None           # task 0854b: (b) -> the camera mode of this step ("CUT" … "READY")
    time_line: Optional[OnTimeLine] = None      # task 0856a: how it sits on the time line, pose to pose

    def is_instant(self, b) -> bool:
        return self.instant_always or bool(self.instant is not None and self.instant(b))

    def menu_label(self) -> str:
        return self.add_label or self.label


_BY_ID: dict = {}
_BY_NUMBER: dict = {}
_KIND_LINE = re.compile(r"^KINDS\s*[:=]", re.M)


def register(kind: Kind) -> Kind:
    """Add a kind; a used id or number is refused (``ValueError``)."""
    if kind.id in _BY_ID:
        raise ValueError(f"step kind '{kind.id}' is there already")
    if kind.number in _BY_NUMBER:
        raise ValueError(f"step kind number {kind.number} is taken by '{_BY_NUMBER[kind.number].id}'")
    if not kind.id or kind.number < 0:
        raise ValueError("a step kind needs an id and a number of 0 or more")
    _BY_ID[kind.id] = kind
    _BY_NUMBER[kind.number] = kind
    return kind


def unregister(kind_id: str) -> None:
    """Take a kind out again (tests)."""
    k = _BY_ID.pop(kind_id, None)
    if k is not None:
        _BY_NUMBER.pop(k.number, None)


def get(kind_id: str) -> Optional[Kind]:
    return _BY_ID.get(kind_id)


def camera_mode(b) -> str:
    """What step ``b`` does with the camera: CUT, MOVE, ORBIT, RIDE, PATH, AIM, READY (a ready-made move) – "" for a
    step that is no camera step."""
    k = _BY_ID.get(b.kind)
    return k.camera(b) if k is not None and k.camera is not None else ""


def all() -> list:  # noqa: A001 – the registry's own word
    return [_BY_NUMBER[n] for n in sorted(_BY_NUMBER)]


def ids(**flags) -> tuple:
    """The ids of the kinds whose flags have these values, by number (``ids(motion=True)``)."""
    return tuple(k.id for k in all() if all_true(k, flags))


def all_true(k: Kind, flags: dict) -> bool:
    return not any(getattr(k, f) != v for f, v in flags.items())


def enum_items() -> list:
    """``props.BLOCK_KINDS``: (id, label, description, icon, number) per kind, by number."""
    return [(k.id, k.label, k.description, k.icon, k.number) for k in all()]


def icon(kind_id: str) -> str:
    k = get(kind_id)
    return k.icon if k is not None else "DOT"


def found(folder: str | None = None) -> list:
    """The kind files' module names in ``folder`` (this package's), in name order."""
    folder = folder or os.path.dirname(os.path.abspath(__file__))
    out = []
    for entry in sorted(os.listdir(folder)):
        if not entry.endswith(".py") or entry.startswith("_"):
            continue
        try:
            with open(os.path.join(folder, entry), encoding="utf-8") as f:
                text = f.read()
        except OSError:
            continue
        if _KIND_LINE.search(text):
            out.append(entry[:-3])
    return out


def _load() -> None:
    for name in found():
        mod = importlib.import_module(f"{__name__}.{name}")
        for k in getattr(mod, "KINDS", ()) or ():
            register(k)


_load()
