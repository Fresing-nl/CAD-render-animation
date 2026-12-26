"""A module's own settings in the project, found by name (task 0880b).

A task that needs a new setting used to add it to ``props.py``, where most tasks add at the same few places and conflict
with each other. Now the feature's own module in ``blender/`` says it, and nothing else is edited::

    class FRTracker(bpy.types.PropertyGroup):               # the lists' items and groups, in this module too
        part: StringProperty(name="Part")

    SCENE_PROPS = {                                          # -> scene.fresing.trackers, scene.fresing.tracker_pace
        "trackers": CollectionProperty(type=FRTracker),
        "tracker_pace": units_fields.shown_in(FloatProperty(name="Pace", unit="LENGTH", …), "distance"),
    }

The line's name says where they go (``PLACES``):

- ``SCENE_PROPS``  ``scene.fresing`` (one per project) – any setting, a group (PointerProperty) or a list
- ``MAKER_PROPS``  ``scene.fresing.maker`` (the Surroundings maker) – the same
- ``JOINT_PROPS``  every joint – plain settings only (a number, tick, choice, colour or text)
- ``STEP_PROPS``   every animation step – plain settings only
- ``CRANE_PROPS``  every placed crane (8 Lifting plan) – plain settings only (task 0858d)
- ``WINCH_PROPS``  the winch of a placed crane and of a crane being set up – plain settings only

Rules:

- **Stored exactly as if they stood in props.py**: they are put on the same class before Blender registers it. Moving a
  setting from there to a module (or back) changes no saved project, as long as its name stays.
- **A name once released stays** – it is the name in the saved file. The class may be renamed, the setting not.
- The groups and lists are found from the settings (``type=``, and theirs in turn) and registered just before the class
  that holds them. They need no ``CLASSES`` line; one that names them too does no harm.
- **Order:** modules by name, then as each module writes them. Nothing that is in ``props.py`` moves.
- **Joints and steps take plain settings only.** A model update and a copy make joints again from plain data
  (``joints.to_specs`` carries these settings by itself: ``joint_values``), a step is copied setting by setting: a list,
  a group or a pointer to an object would be lost there. Name a part by its ``fr_uid`` in a text. A text that names
  another *joint* is not renamed in a copy (as ``follows`` is): see ``copy._joint_specs``.
- A joint's setting has no ``get=`` / ``set=`` (its value would lie under a name nobody carries over). A step's is no
  set of ticks (``ENUM_FLAG``), bytes or matrix: the copying of steps cannot take them. Duplicate step sets one setting
  after the other, so an ``update=`` that changes another setting of the step can change the copy.
- **Where the line stands:** at the start of a line, in a module right in ``blender/`` (not in ``steps/`` or another
  folder, not in an ``if``): anywhere else it is not found – ``tests/test_module_props.py`` says so.
- A module here may import ``props`` at its top (props never imports it: only ``gather`` does, at the start).
- Every setting gets its line in ``tests/data/compat/fields.json`` as before (``tools/compat_fields.py --record``).

One name used twice, a name ``props.py`` or Blender already has, or two property groups with one class name stop the
start with a plain sentence (``RuntimeError``); ``tests/test_module_props.py`` says it first.
"""

from __future__ import annotations

import importlib
import re
import sys

import bpy

from ..core import units
from . import registry, units_fields

# the line a module writes -> (the class in props.py that gets its settings, how a message names it, groups and lists?)
PLACES = {
    "SCENE_PROPS": ("FRSceneSettings", "the project (scene.fresing)", True),
    "MAKER_PROPS": ("FRMaker", "the Surroundings maker (scene.fresing.maker)", True),
    "JOINT_PROPS": ("FRJoint", "a joint", False),
    "STEP_PROPS": ("FRAnimBlock", "an animation step", False),
    "CRANE_PROPS": ("FRLiftCrane", "a placed crane", False),
    "WINCH_PROPS": ("FRCraneWinch", "a crane's winch", False),
}
LINE = re.compile(r"^(" + "|".join(PLACES) + r")\s*[:=]", re.M)
GROUP_CLASS = re.compile(r"^class\s+(\w+)\s*\([^)]*\bPropertyGroup\b", re.M)
NOT_PLAIN = ("PointerProperty", "CollectionProperty")
LONGEST = 63                 # letters in a setting's name (Blender's limit)

FROM: dict = {}              # (class name, setting) -> the module that says it (after gather)
_OWN: dict = {}              # class name -> the names props.py gives it itself
_DONE = [False]              # the app's own modules were all put in (the texts are read once a start)


def modules() -> list:
    """The modules of blender/ whose text has one of the lines (the registry's one read of the texts)."""
    return registry.declaring(LINE, word="_PROPS")


def _stop(text: str):
    raise RuntimeError(f"Fresing settings: {text}")


def twice(texts: dict) -> list:
    """Two property groups with one class name (``texts``: file -> source), as plain sentences: Blender would quietly
    put the second in place of the first, and the first one's settings would be gone."""
    where: dict = {}
    for name, text in sorted(texts.items()):
        for m in GROUP_CLASS.finditer(text) if "PropertyGroup" in text else ():
            where.setdefault(m.group(1), []).append(name)
    out = []
    for cls, files in sorted(where.items()):
        if len(files) > 1:
            place = f"twice in {files[0]}.py" if len(set(files)) == 1 else "in " + " and ".join(f"{f}.py" for f in files)
            out.append(f"the property group {cls} is written {place} – give one another name")
    return out


def _hosts() -> dict:
    from . import props
    return {place[0]: getattr(props, place[0]) for place in PLACES.values()}


def _check(key, prop, line: str, module: str, host, own, seen) -> None:
    """Stops the start when ``key`` cannot be a setting of ``host``."""
    _cls, words, groups = PLACES[line]
    if not isinstance(key, str) or not key.isidentifier() or key.startswith("_"):
        _stop(f"{module}.py {line}: {key!r} is no name for a setting")
    if len(key.encode("utf-8")) > LONGEST:
        _stop(f"{module}.py {line}: the name {key!r} is longer than {LONGEST} letters (a shown twin adds up to 4)")
    fn = getattr(prop, "function", None)
    if fn is None or not isinstance(getattr(prop, "keywords", None), dict):
        _stop(f"{module}.py {line}: {key!r} is no Blender property (FloatProperty(…), CollectionProperty(…) …)")
    if not groups and fn.__name__ in NOT_PLAIN:
        _stop(f"{module}.py {line}: {key!r} is a group, list or pointer. {words[0].upper() + words[1:]} takes plain "
              "settings only here: a model update or a copy would lose it")
    kw = prop.keywords
    if fn.__name__ in NOT_PLAIN:                 # (Blender itself stops dead on a wrong one)
        t = kw.get("type")
        kinds = (bpy.types.PropertyGroup,) + ((bpy.types.ID,) if fn.__name__ == "PointerProperty" else ())
        if not (isinstance(t, type) and issubclass(t, kinds)):
            _stop(f"{module}.py {line}: the type= of {key!r} is no PropertyGroup class")
    if line == "JOINT_PROPS" and (kw.get("get") or kw.get("set")):
        _stop(f"{module}.py {line}: {key!r} has a get= / set= of its own: a model update or a copy would lose its value")
    if line == "STEP_PROPS" and ("ENUM_FLAG" in (kw.get("options") or ()) or kw.get("subtype") == "BYTE_STRING"
                                 or isinstance(kw.get("size"), (tuple, list))):
        _stop(f"{module}.py {line}: {key!r} is a set of ticks, bytes or a matrix, which the copying of steps cannot take")
    owner = seen.get((host.__name__, key))
    if owner is not None:
        _stop(f"{key!r} of {words} is declared twice ({owner}.py and {module}.py) – give one another name")
    if key in own:
        _stop(f"{key!r} in {module}.py {line} is already a setting of {words} in props.py – give it another name")
    if hasattr(host, key) or key in ("name", "rna_type"):
        _stop(f"{key!r} in {module}.py {line} is a name Blender or props.py uses itself on {words} – give it another "
              "name")


def gather(names=None, package: str | None = None, hosts: dict | None = None, seen: dict | None = None) -> dict:
    """Puts every module's settings on the classes of ``props.py``, before they are registered; {(class, setting):
    module}. Called again: nothing changes. ``hosts`` / ``seen`` (tests): other classes than props.py's."""
    package = package or __package__
    real = hosts is None
    every = real and names is None
    if every and _DONE[0]:
        return dict(FROM)
    if real:
        for text in twice(registry.texts()):
            _stop(text)
    hosts = _hosts() if real else hosts
    seen = FROM if real else ({} if seen is None else seen)
    owned = _OWN if real else {}
    for cname, host in hosts.items():
        if cname not in owned:
            owned[cname] = frozenset(host.__dict__.get("__annotations__", ()))
    done = set(seen.values())                       # (a module is put in whole or not at all: see ``todo``)
    todo = []
    for name in (modules() if names is None else names):
        if name in done:
            continue
        mod = importlib.import_module(f"{package}.{name}")
        for line in PLACES:
            got = getattr(mod, line, None)
            if got is None:
                continue
            if not isinstance(got, dict):
                _stop(f"{name}.py {line} is no dict (name: property)")
            todo += [(name, line, key, value) for key, value in got.items()]
        if not any(isinstance(getattr(mod, line, None), dict) for line in PLACES):
            _stop(f"{name}.py has a line that starts with one of {' / '.join(PLACES)}, but no such name after its import "
                  "(is the line in a text, or does the module import itself?)")
    new, put = dict(seen), []
    for name, line, key, value in todo:                       # everything is checked before anything is put anywhere
        host = hosts[PLACES[line][0]]
        shown = isinstance(value, units_fields.Shown)
        prop = value.prop if shown else value
        _check(key, prop, line, name, host, owned[PLACES[line][0]], new)
        new[(host.__name__, key)] = name
        if shown:
            if value.kind not in units.KINDS:
                _stop(f"{name}.py {line}: {key!r}: {value.kind!r} is no kind of unit ({', '.join(units.KINDS)})")
            for twin in value.names(key):
                _check(twin, prop, line, name, host, owned[PLACES[line][0]], new)
                new[(host.__name__, twin)] = name
        put.append((host, key, prop, value if shown else None))
    for host, key, prop, shown in put:
        host.__annotations__[key] = prop
        if shown is not None:
            units_fields.twin(host, key, shown.kind, shown.stored, **shown.keywords)
    seen.update(new)
    _DONE[0] = _DONE[0] or every
    return dict(seen)


# ---------------------------------------------------------------------------
# the classes, each after the ones it holds
# ---------------------------------------------------------------------------

def _types(cls, only=None) -> list:
    """The property groups that the settings of ``cls`` hold (``only``: just these settings)."""
    out = []
    for base in reversed(cls.__mro__):
        for key, ann in list(base.__dict__.get("__annotations__", {}).items()):
            if only is not None and key not in only:
                continue
            if isinstance(ann, str):                # ``from __future__ import annotations``: as Blender reads it
                if not any(word in ann for word in NOT_PLAIN):
                    continue
                try:
                    ann = eval(ann, vars(sys.modules[base.__module__]), dict(base.__dict__))  # noqa: S307 - own source
                except Exception as exc:  # noqa: BLE001
                    _stop(f"{base.__name__}.{key} in {base.__module__.rsplit('.', 1)[-1]}.py cannot be read: {exc}")
            t = getattr(ann, "keywords", None)
            t = t.get("type") if isinstance(t, dict) else None
            if isinstance(t, type) and issubclass(t, bpy.types.PropertyGroup) and t not in out:
                out.append(t)
    return out


def ordered(classes, found: dict | None = None) -> list:
    """``classes`` (props.py's own, in their order) with the modules' groups, each just before the first class that
    holds it. A class of ``classes`` moves only when a module's group holds it."""
    found = FROM if found is None else found
    own, out, busy = {c.__name__: c for c in classes}, [], []

    def add(cls, only=None):
        if cls in out:
            return
        if cls in busy:
            _stop(" holds ".join(c.__name__ for c in [*busy[busy.index(cls):], cls])
                  + ": a property group cannot hold itself")
        if own.get(cls.__name__, cls) is not cls:
            _stop(f"the property group {cls.__name__} of {cls.__module__.rsplit('.', 1)[-1]}.py has the name of one in "
                  f"{own[cls.__name__].__module__.rsplit('.', 1)[-1]}.py – give it another name")
        own.setdefault(cls.__name__, cls)
        busy.append(cls)
        for t in _types(cls, only):
            add(t)
        busy.pop()
        out.append(cls)

    for cls in classes:
        add(cls, only={key for c, key in found if c == cls.__name__})
    return out


# ---------------------------------------------------------------------------
# a joint made again (a model update, a copy, Use this set-up on…) keeps its modules' settings
# ---------------------------------------------------------------------------

def _joint_keys() -> list:
    twins = units_fields.TWINS
    return [key for c, key in FROM if c == "FRJoint" and f"FRJoint.{key}" not in twins]


def joint_values(j) -> dict:
    """What the project stores of the modules' settings of joint ``j``, as plain data; {} for all at their defaults."""
    out = {}
    for key in _joint_keys():
        v = j.get(key)
        if v is not None:
            out[key] = v.to_list() if hasattr(v, "to_list") else v
    return out


def put_joint_values(j, values: dict | None) -> None:
    """``joint_values`` back onto a joint, without update callbacks (as ``joints._set_raw``)."""
    known = set(_joint_keys())
    for key, v in (values or {}).items():
        if key in known:
            j[key] = v
