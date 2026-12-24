"""Settings shown in the user's units (task 0536d, study 0536 route B, "shown" fields).

A setting keeps its stored value as it always was (SI, or the unit it stores today: mm, t, rpm, mm/min, knots …) –
nothing in a project changes. Beside it the app registers a **shown twin**: a FloatProperty with ``get`` / ``set``
(no ``update=``, nothing saved) whose number is the stored value in the user's unit of its kind
(``core/units.py``; ``units_choice.screen_choice`` – Metric in a Learning hub project). A panel draws the twin with
the unit in its label: ``units_fields.prop(col, owner, "sea_depth", "Water depth")`` -> "Water depth (ft)".

* **Which unit.** The user's unit of the kind – except while that unit is the Metric standard of the kind: then the
  field keeps the unit it stores (a slide speed stays in mm/s, a cable speed in m/min), as ``core/units_text.like``
  keeps an old text's decimals. Feet + inches show as decimal feet (distances) or inches (sizes) – a number field.
* **Two twins per setting:** ``<twin>`` with the stored setting's precision and step (what Metric showed before),
  ``<twin>_i`` with the shown unit's own decimals (0.531 in, not 0.5 in). ``prop`` draws the one that fits.
* **Typing** (measured, task 0536d): a shown field is read by Blender's own expression reader – "2.5" and "5/2" work,
  a unit word ("100 mm") is refused and the value stays, "2,5" is read as 2 + 5 in every Blender number field (the
  decimal-comma trap of study 0536 §7; Settings > Units says it).
* **A switch** costs nothing here: a twin works its number out when it is drawn; ``units_choice.refresh`` redraws.

``twin(cls, key, kind, stored=…)`` is called in the module that defines ``cls``, after the class, before it is
registered (``blender/registry.py`` registers later). ``TWINS`` lists them all ("<Class>.<twin>"): they are left out
of the saved-fields list (``compat.saved_fields``) and the tooltip report reads their descriptions as any other.
"""

from __future__ import annotations

import math
import re
import sys

from bpy.props import FloatProperty

from ..core import units as U

# "<Class>.<twin name>" -> (stored setting, kind, stored unit)
TWINS: dict[str, tuple[str, str, str | None]] = {}
KEY_OF: dict[str, str] = {}                 # a twin's name -> the stored setting it draws (the highlight)
# (class name, stored key) -> twin name
_NAMES: dict[tuple[str, str], str] = {}
FORM_OF: dict[str, str] = {}      # a function window's values (a group made at its first opening) -> the class with the twins
_F: dict = {}                     # (id(choice), kind, stored) -> (factor, unit word, imperial?)
# a unit written in a stored setting's name or tooltip: left out of the twin's (the label says the unit)
_UNIT_WORDS = r"(?:mm/min|mm/s²|mm/s|m/min|m/s|°/s²|°/min|mm|m|t|kN|rpm|knots|kg|°)"
_IN_PARENS = re.compile(r"\s*\(" + _UNIT_WORDS + r"\)")
_IN_TEXT = re.compile(r",? in (?:metres|millimetres|tonnes|knots|degrees|the unit shown beside it)(?=[ .,;)]|$)")


def _choice() -> U.Choice:
    return U._CURRENT[0] if U._CURRENT else U.current()


def shown_unit(kind: str, stored: str | None = None, choice: U.Choice | None = None):
    """(factor, word, imperial): the shown number = stored value x factor; the unit's word for the label; whether
    it is an imperial unit (the ``_i`` twin). Cached per choice (a choice is a new object after every switch)."""
    ch = choice or _choice()
    key = (id(ch), kind, stored)
    got = _F.get(key)
    if got is not None and got[3] is ch:
        return got[:3]
    f, word, imp = U.field_unit(kind, stored, ch)
    if len(_F) > 256:
        _F.clear()
    _F[key] = (f, word, imp, ch)
    return f, word, imp


def label(text: str, kind: str, stored: str | None = None) -> str:
    """"Water depth (ft)": a field's label with the unit it shows."""
    word = shown_unit(kind, stored)[1]
    return f"{text} ({word})" if text else f"({word})"


def unit_word(kind: str, stored: str | None = None) -> str:
    return shown_unit(kind, stored)[1]


def _getter(key: str, kind: str, stored):
    def get(self):
        return float(getattr(self, key)) * shown_unit(kind, stored)[0]
    return get


def _setter(key: str, kind: str, stored):
    def set_(self, value):
        value = float(value) / shown_unit(kind, stored)[0]
        old = float(getattr(self, key))
        if abs(old - value) > 1e-9 * max(1.0, abs(old)):
            setattr(self, key, value)
    return set_


def shown(key: str, kind: str, stored: str | None = None):
    """(get, set) of a shown field over the stored setting ``key`` (study 0536's "shown" field)."""
    return _getter(key, kind, stored), _setter(key, kind, stored)


_CLEAN = [
    (re.compile(r",? in (?:mm|m) per (?:second²|second|minute)"), ""),     # "in mm per minute"
    (re.compile(r",? in (?:m|mm|t)(?= \(|[.,:;)]|$)"), ""),                   # "…, in m." / "mass in t ("
    (re.compile(r", (?:m|t|mm)(?= \(| –|[.:;)]|$)"), ""),                     # "…legs, m (hook" / "…, t (added"
    (re.compile(r"\((?:mm|m|t); "), "("),                                   # "(mm; LinuxCNC's …)"
    (re.compile(r"\s*\((?:in mm|in m|degrees)\)"), ""),
]


def _plain(text: str) -> str:
    """A stored setting's name or tooltip without the unit written in it: the twin's label says the unit."""
    out = _IN_TEXT.sub("", _IN_PARENS.sub("", text or ""))
    for pattern, by in _CLEAN:
        out = pattern.sub(by, out)
    return out.replace("  ", " ").replace(" –.", ".").strip()


def _stored_keywords(cls, key: str) -> dict:
    ann = cls.__dict__.get("__annotations__", {}).get(key)
    if isinstance(ann, str):                 # ``from __future__ import annotations``: as Blender does at register
        ann = eval(ann, vars(sys.modules[cls.__module__]))  # noqa: S307 - the app's own source
    kw = getattr(ann, "keywords", None)
    if kw is None:
        raise ValueError(f"{cls.__name__}.{key} is not a property of the class")
    return kw


def twin(cls, key: str, kind: str, stored: str | None = None, *, name: str | None = None, as_: str | None = None,
         description: str | None = None, precision: int | None = None, step: float | None = None) -> str:
    """Register the shown twins of ``cls.key`` (before ``cls`` is registered); the twin's name. ``stored``: the unit
    the setting stores when it is not SI (``core/units.STORED``); a Blender LENGTH setting stores metres."""
    kw = _stored_keywords(cls, key)
    twin_name = as_ or key + "_u"
    get, set_ = shown(key, kind, stored)
    base_prec = kw.get("precision", 2) if precision is None else precision
    lo = kw.get("min", kw.get("soft_min"))
    biggest = max((shown_unit(kind, stored, U.Choice(p, decimal="."))[0] for p in U.BUILTIN), default=1.0)
    common = {"name": _plain(name if name is not None else kw.get("name", key)),
              "description": description if description is not None else _plain(kw.get("description", "")),
              "get": get, "set": set_}
    if lo is not None and lo >= 0:
        common["soft_min"] = 0.0
    hi = kw.get("soft_max", kw.get("max"))
    if hi is not None:
        common["soft_max"] = float(hi) * biggest
    ann = cls.__dict__.get("__annotations__")
    if ann is None:
        ann = cls.__annotations__ = {}
    imp_unit = U.KINDS[kind][U.IMPERIAL_UNITS[kind]]
    if imp_unit.key == "ft_in":
        imp_unit = U.KINDS[kind]["ft"]
    imp_prec = max(int(imp_unit.decimals), 1 if kind in ("distance", "size") else 0)
    f_imp = shown_unit(kind, stored, U.IMPERIAL_CHOICE)[0]
    if f_imp > 0:                       # no less than the stored precision shows (a cable's 0.01 m/min = 0.0004 mph)
        imp_prec = max(imp_prec, int(base_prec) - int(round(math.log10(f_imp))))
    st = kw.get("step", 3) if step is None else step
    ann[twin_name] = FloatProperty(precision=min(max(int(base_prec), 0), 6), step=st, **common)
    ann[twin_name + "_i"] = FloatProperty(precision=min(imp_prec, 6), step=st, **common)
    TWINS[f"{cls.__name__}.{twin_name}"] = (key, kind, stored)
    KEY_OF[twin_name] = KEY_OF[twin_name + "_i"] = key
    TWINS[f"{cls.__name__}.{twin_name}_i"] = (key, kind, stored)
    _NAMES[(cls.__name__, key)] = twin_name
    return twin_name


class Shown:
    """A setting with its shown twins, for a module's ``SCENE_PROPS`` … (task 0880b): ``shown_in``."""

    def __init__(self, prop, kind: str, stored: str | None, keywords: dict):
        self.prop, self.kind, self.stored, self.keywords = prop, kind, stored, keywords

    def names(self, key: str) -> tuple:
        name = self.keywords.get("as_") or key + "_u"
        return name, name + "_i"


def shown_in(prop, kind: str, stored: str | None = None, **keywords) -> Shown:
    """``twin`` for a setting a module declares by name (``blender/module_props.py``): ``"reach":
    shown_in(FloatProperty(…), "distance")``. Same arguments as ``twin`` after its class and key."""
    return Shown(prop, kind, stored, keywords)


def twins(cls, kind: str, stored: str | None = None, *keys: str) -> None:
    for k in keys:
        twin(cls, k, kind, stored)


def _cls_name(owner, key: str) -> str | None:
    cls = type(owner).__name__
    if (cls, key) in _NAMES:
        return cls
    ident = getattr(getattr(owner, "bl_rna", None), "identifier", "")
    ident = FORM_OF.get(ident, ident)
    return ident if (ident, key) in _NAMES else None


def name_of(owner, key: str) -> str | None:
    """The twin that draws ``owner.key`` in the user's units now (the ``_i`` one while the unit is imperial)."""
    cls = _cls_name(owner, key)
    if cls is None:
        return None
    got = _NAMES[(cls, key)]
    _key, kind, stored = TWINS[f"{cls}.{got}"]
    return got + "_i" if shown_unit(kind, stored)[2] else got


def prop(layout, owner, key: str, text: str | None = None, **kw):
    """Draw ``owner.key`` as its shown twin with the unit in the label: ``prop(col, s, "sea_depth", "Water
    depth")`` -> "Water depth (m)" / "Water depth (ft)". ``text=""``: the unit alone in brackets."""
    cls = _cls_name(owner, key)
    if cls is None:                           # not a shown setting: Blender's own field
        if text is not None:
            kw["text"] = text
        return layout.prop(owner, key, **kw)
    name = name_of(owner, key)
    _key, kind, stored = TWINS[f"{cls}.{name}"]
    if text is None:
        text = owner.bl_rna.properties[name].name
    return layout.prop(owner, name, text=label(text, kind, stored), **kw)


def is_twin(group: str, name: str) -> bool:
    return f"{group}.{name}" in TWINS


def read_typed(text: str, kind: str, stored: str | None = None) -> float:
    """A number typed in a modal (Place, X-views): the stored value, read in the user's unit for ``kind``
    (``units.read``: "2,5", "2 ft 3 in", "100 mm" …). Raises ``units.ReadError`` with a plain reason."""
    f, word, _imp = shown_unit(kind, stored)
    ch = _choice()
    if f == 1.0 and stored and word == stored and ch.unit(kind).key != stored:
        # Metric's standard and the field keeps its own unit: a bare number is in that unit
        si = U.read(text, kind, choice=ch.replace(preset=ch.preset.copy(units={**ch.preset.units,
                                                                                 kind: _key_of(kind, stored)})))
        return si / U._stored_factor(kind, stored)
    return U.read(text, kind, stored=stored, choice=ch)


def _key_of(kind: str, stored: str) -> str:
    for u in U.KINDS[kind].values():
        if stored in (u.key, u.word):
            return u.key
    return U.METRIC_UNITS[kind]


_PARTIAL = re.compile(r"^-?[0-9]*[.,]?$")


def typed_number(text: str, kind: str, stored: str | None = None) -> float | None:
    """What a modal's typed keys say so far, as the stored value: 0 for nothing yet ("", "-", "2," on its way to
    "2,5"), None when the last key makes no number (the modal drops it)."""
    t = (text or "").strip()
    try:
        return read_typed(t, kind, stored)
    except U.ReadError:
        if not _PARTIAL.match(t):
            return None
        head = t.rstrip(".,")
        return read_typed(head, kind, stored) if head.strip("-") else 0.0


def show_number(value: float, kind: str, stored: str | None = None, decimals: int = 1) -> str:
    """A stored value as the number a modal's header shows beside the unit word (``unit_word``)."""
    f, _word, imp = shown_unit(kind, stored)
    v = float(value) * f
    d = decimals if not imp else max(decimals, U.KINDS[kind][U.IMPERIAL_UNITS[kind]].decimals
                                     if U.IMPERIAL_UNITS[kind] != "ft_in" else decimals)
    ch = _choice()
    return U._number(v, d, ch, False)
