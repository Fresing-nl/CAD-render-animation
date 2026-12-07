"""The few objects the app stamps itself, found without a walk over every object (task 0555, study 0552 F4).

People's items, the sea's stored layout, the CNC operator with its trolley / spots / tool holders, the tool copies and
the air cone each looked through ``bpy.data.objects`` at every Build and Stop (five hooks, ~1.5 s on 100,000
objects). Now ONE map – kind → object names – is made by one pass the first time it is asked and kept while the file
has the same number of objects: a new or removed object changes ``len(bpy.data.objects)`` and the map is made again;
code that stamps an object that already exists calls ``bump()``. A kept name is looked up again and its stamp read
again, so a stale name never gives a wrong object (the map is made again instead). A project with none of them keeps
an empty map and pays ~0. Nothing here is saved in the project.
"""
from __future__ import annotations

import bpy

KINDS = ("item", "sea_layout", "tc", "tool", "cone")
_M: dict = {"count": None, "kinds": None}
STATS = {"passes": 0}            # tests: how many walks over every object were made


def bump() -> None:
    """An existing object got (or lost) a stamp without the object count changing: walk again at the next ask."""
    _M["count"] = None


def _stamped(kind: str, ob) -> bool:
    from . import air, gcode, people, tc_person, vessel_work
    if kind == "item":
        return ob.get(people.ITEM_TAG) in people.core.ITEMS
    if kind == "sea_layout":
        return ob.get("fr_env") == "sea" and bool(ob.get(vessel_work.LAYOUT_KEY))
    if kind == "tc":
        return bool(ob.get(tc_person.TAG)) or tc_person.CARRY in ob or tc_person.ON_TROLLEY in ob
    if kind == "tool":
        return ob.get(gcode.TAG) == "tool"
    return ob.get(air.TAG) == "cone"


def _walk() -> dict:
    STATS["passes"] += 1
    from . import air, gcode, people, tc_person
    stamps = {people.ITEM_TAG, "fr_env", tc_person.TAG, tc_person.CARRY, tc_person.ON_TROLLEY, gcode.TAG, air.TAG}
    kinds: dict = {k: [] for k in KINDS}
    for ob in bpy.data.objects:
        if stamps.isdisjoint(ob.keys()):                    # a part has other keys, none of these: the common case
            continue
        for k in KINDS:
            if _stamped(k, ob):
                kinds[k].append(ob.name)
    return kinds


def _names(kind: str) -> list:
    n = len(bpy.data.objects)
    if _M["count"] != n or _M["kinds"] is None:
        _M["kinds"] = _walk()
        _M["count"] = n
    return _M["kinds"][kind]


def objects(kind: str) -> list:
    """The objects of a kind, in ``bpy.data.objects`` order. A kept name that is gone or lost its stamp makes the map
    again, once."""
    for _try in (0, 1):
        obs = [bpy.data.objects.get(n) for n in _names(kind)]
        if all(o is not None and _stamped(kind, o) for o in obs):
            return obs
        bump()
    return [o for o in obs if o is not None and _stamped(kind, o)]
