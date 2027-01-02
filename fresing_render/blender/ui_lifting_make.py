"""8 Lifting plan > Equipment > Make a crane… (task 0204): the dialog's numbers and its drawing, and the line in the
Equipment panel (the button, the running job's progress with Cancel, then Place now / Enter your chart).

The numbers live on the window manager (``WindowManager.fresing_crane_make``), not in the project: making a crane
writes a library item, it changes nothing in the open project. One property per number of every kind, made from
``lifting_model/params.py`` (label, unit, limits); the dialog shows the kind's numbers in folds. Nothing heavy is
worked out while drawing: the "fits" line is ``params.validate`` (a few ms), cached on the numbers.
"""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import lifting as core
from ..core import units
from ..core import units_text as ut
from ..lifting_model import classes as C
from ..lifting_model import params as P
from .ui import gap

LONG_LABEL = 24             # characters: a longer label is cut off beside its field (470 px): drawn in the field
DIALOG_CHARS = 72           # characters per line in the dialog (470 px wide): ``ui.wrap`` measures the side panel


def lines(layout, text: str, icon: str = "NONE", alert: bool = False, grey: bool = False):
    """Text wrapped at the dialog's width, the icon on the first line."""
    import textwrap
    col = layout.column(align=True)
    col.alert = alert
    col.active = not grey
    for k, ln in enumerate(textwrap.wrap(text, DIALOG_CHARS) or [""]):
        col.label(text=ln, icon=icon if k == 0 else "BLANK1" if icon != "NONE" else "NONE")
    return col

_CACHE: dict = {"key": None, "problems": []}
_ITEMS: dict = {}            # kind -> enum items (kept: Blender needs the strings to live)
UNIT_WORDS = {"m": "m", "mm": "mm", "t": "t", "deg": "°", "m/s": "m/s", "t·m": "t·m", "": ""}
# task 0536e: a field's unit -> (kind, the Metric standard's unit key). While the user's unit for that kind is that key
# and his decimal sign a point, the field is drawn as the number it stores (as before); else as text in his units.
UNIT_KEYS = {"m": ("distance", "m"), "mm": ("size", "mm"), "t": ("mass", "t"), "deg": ("angle", "deg"),
             "m/s": ("speed", "m_s"), "t·m": ("moment", "t_m")}
DECIMALS = {"m": 2, "mm": 0, "t": 2, "deg": 1, "m/s": 1, "t·m": 1}
TYPED: dict = {}             # text property -> the plain-word reason a typed text was not taken (drawn under its fold)
TEXT = "_u"                  # the text twin of a field's property: ``prop_name(kind, key) + TEXT``


def in_my_units(f, choice=None) -> bool:
    """Whether the dialog shows this field as text in the user's units (task 0536e): his unit for its kind is not the
    field's own, or his decimal sign is a comma. A count, or a field in its own unit with a point: the number."""
    if f.unit not in UNIT_KEYS:
        return False
    ch = choice if choice is not None else units.current()
    kind, key = UNIT_KEYS[f.unit]
    return ch.unit(kind).key != key or ch.sign != "."


def field_text(f, x, choice=None) -> str:
    """The number of a field (its own unit) as the dialog's text in the user's units: "34.00 m", "111.5 ft"."""
    if f.is_list:
        xs = P.parse_list(x) if isinstance(x, str) else tuple(x)
        ch = choice if choice is not None else units.current()
        sep = "; " if ch.sign == "," else ", "
        word = P.unit_word(f.unit, ch) if f.unit else ""
        return sep.join(P.unit_text(f.unit, v, word=False, choice=ch) for v in xs) + (f" {word}" if xs and word else "")
    return P.unit_text(f.unit, x, DECIMALS.get(f.unit, 2), choice=choice)


def _pieces(text: str, ch) -> list:
    s = str(text).strip()
    pieces = s.split(";") if (";" in s or ch.sign == ",") else s.split(",")
    return [p.strip() for p in pieces if p.strip()]


def field_read(f, text: str, choice=None, old=None):
    """Typed text in the user's units -> the field's number in its own unit (a list: its metric text "24, 30.5").
    ``units.ReadError`` with a plain reason. ``old``: the value the field holds – a number (or a list's piece) whose
    text is still the one shown keeps it exactly (task 0705, review 0668 A 5: "111.5 ft" given back stored 33.985 m,
    so every edit moved the other values a little)."""
    kind, _key = UNIT_KEYS[f.unit]
    si = P.UNIT_KINDS[f.unit][1]
    ch = choice if choice is not None else units.current()
    if f.is_list:
        words = _pieces(text, ch)
        unit = words[-1].split()[-1] if words and not words[-1].split()[-1][-1:].isdigit() else ""
        before = (P.parse_list(old) if isinstance(old, str) else tuple(old)) if old is not None else ()
        shown = [P.unit_text(f.unit, v, word=False, choice=ch) for v in before]
        lw = P.unit_word(f.unit, ch)
        vals = []
        for i, w in enumerate(words):
            bare = w[:-len(lw)].strip() if lw and w.endswith(lw) and w[:-len(lw)].strip()[-1:].isdigit() else w
            if i < len(shown) and bare == shown[i]:
                vals.append(before[i])          # this piece was not changed
                continue
            if unit and w[-1:].isdigit():
                w = f"{w} {unit}"              # "24, 30, 36 ft": the last word names the unit of all
            vals.append(units.read(w, kind, choice=ch) / si)
        return ", ".join(f"{round(v, 3):g}" for v in vals)
    if old is not None and " ".join(str(text).split()) == " ".join(field_text(f, old, ch).split()):
        return old
    return units.read(text, kind, choice=ch) / si


def _text_prop(kind: str, f):
    num = prop_name(kind, f.key)
    name = num + TEXT

    def get(self):
        return field_text(f, getattr(self, num))

    def set_(self, value):
        try:
            x = field_read(f, value, old=getattr(self, num))
        except units.ReadError as exc:
            TYPED[name] = f"{f.label}: {exc}"
            return
        TYPED.pop(name, None)
        if not f.is_list:
            x = min(max(x, f.lo), f.hi)        # as the number field: Make's line names the limits
        setattr(self, num, x)

    what = (f.tip + ". ") if f.tip else ""
    return StringProperty(name=f.label, get=get, set=set_,
                          description=f"{what}In your units (Fresing > Settings… > Units): type a number, or a number and its "
                                      "unit (12.5 m, 41 ft 6 in). Make refuses what does not fit")


def prop_name(kind: str, key: str) -> str:
    return f"{kind.lower()}_{key}"


def _start_items(self, context):
    kind = self.kind if self else "AT"
    if kind not in _ITEMS:
        _ITEMS[kind] = [(n, n, f"Start from the built-in {n}: its numbers fill the dialog")
                        for n in C.names(kind)]
    return _ITEMS[kind]


def load_class(m, name: str) -> None:
    """The class's numbers into the dialog."""
    c = C.CLASSES[name]
    vals = P.of_class(name)
    for f in P.FIELDS[c.kind]:
        setattr(m, prop_name(c.kind, f.key), f.to_ui(vals[f.key]))


AUTO_NAME = {"name": ""}      # the name the dialog gave (task 0490: it follows Start from until the user types one)


def _start_changed(self, context):
    if self.start in C.CLASSES:
        load_class(self, self.start)
        if not self.name.strip() or self.name == "My crane" or self.name == AUTO_NAME["name"]:
            from . import ops_lifting_make
            AUTO_NAME["name"] = ops_lifting_make.unique_name(f"My {self.start}")
            self.name = AUTO_NAME["name"]


def _kind_changed(self, context):
    names = C.names(self.kind)
    pick = names[1] if len(names) > 1 else names[0]
    self.start = pick                       # loads its numbers (update of ``start``)


def values_of(m) -> dict:
    """The dialog's numbers as ``params`` values (the dataclass's units)."""
    out = {}
    for f in P.FIELDS[m.kind]:
        x = getattr(m, prop_name(m.kind, f.key))
        try:
            out[f.key] = f.from_ui(x)
        except ValueError:
            out[f.key] = x                  # validate names it
    return out


def spec_of(m) -> dict:
    from .. import __version__
    from ..lifting_model.make import SPEC_FORMAT
    return {"format": SPEC_FORMAT, "kind": m.kind, "name": m.name.strip(), "start": m.start,
            "values": values_of(m), "app": __version__}


def problems_of(m) -> list:
    """``params.validate`` of the dialog's numbers (cached on them)."""
    v = values_of(m)
    key = (m.kind, tuple(sorted((k, str(x)) for k, x in v.items())))
    if _CACHE["key"] != key:
        try:
            _CACHE["problems"] = P.validate(m.kind, v)
        except Exception as exc:  # noqa: BLE001 – the dialog must still draw
            _CACHE["problems"] = [P.Problem("error", f"These numbers cannot be worked out: {exc}")]
        _CACHE["key"] = key
    return _CACHE["problems"]


def _annotations() -> dict:
    ann = {
        "kind": EnumProperty(
            name="Type", items=[(k, P.KIND_LABELS[k], C.KIND_WORDS[k].capitalize()) for k in P.KINDS],
            default="AT", update=_kind_changed,
            description="The kind of crane to make: its numbers and folds follow. Then pick the class to start from"),
        "start": EnumProperty(
            name="Start from", items=_start_items, update=_start_changed,
            description="The built-in class whose numbers fill the dialog: change only the numbers you care about"),
        "name": StringProperty(
            name="Name", default="My crane",
            description="The crane's name in your library (a folder of that name in 'Lifting equipment')"),
        "replace": BoolProperty(
            name="Replace", default=False,
            description="Replaces a crane of the same name in your library. Off: a name already used is refused"),
    }
    for kind, fields in P.FIELDS.items():
        for f in fields:
            unit = UNIT_WORDS.get(f.unit, f.unit)
            label = f"{f.label} ({unit})" if unit else f.label
            rng = f"{f.lo:g} … {f.hi:g} {unit}".strip()
            what = (f.tip + ". ") if f.tip else ""
            if f.is_list:
                ann[prop_name(kind, f.key)] = StringProperty(
                    name=label, description=f"{what}A list of lengths in m, rising, separated by commas "
                                            f"(each {rng}). Make refuses what does not fit")
            elif f.integer:
                ann[prop_name(kind, f.key)] = IntProperty(
                    name=label, min=int(f.lo), max=int(f.hi),
                    description=f"{what}Between {rng.replace(' …', ' and').strip()}. Make refuses what does not fit")
            else:
                prec = {"m": 2, "mm": 0, "t": 2, "deg": 1, "m/s": 1, "t·m": 1}.get(f.unit, 2)
                ann[prop_name(kind, f.key)] = FloatProperty(
                    name=label, min=f.lo, max=f.hi, precision=prec, step=10 if f.unit in ("m", "t") else 100,
                    description=f"{what}Between {rng.replace(' …', ' and')}. Make refuses what does not fit")
            if f.unit in UNIT_KEYS and not f.integer:
                ann[prop_name(kind, f.key) + TEXT] = _text_prop(kind, f)
    return ann


FRCraneMake = type("FRCraneMake", (bpy.types.PropertyGroup,), {"__annotations__": _annotations(),
                                                                 "__doc__": "Make a crane: the dialog's numbers"})


def settings(context=None):
    wm = (context or bpy.context).window_manager
    m = wm.fresing_crane_make
    if not m.get("_loaded"):
        m["_loaded"] = True
        load_class(m, m.start or "AT-100")
    return m


# ---------------------------------------------------------------------------------------------------------------------
# drawing

def draw_dialog(layout, context, m) -> None:
    layout.prop(m, "kind")
    layout.prop(m, "start")
    mine = any(in_my_units(f) for f in P.FIELDS[m.kind])
    lines(layout, "Change only the numbers you care about; the rest stay the class's. "
          + ("Numbers in your units (Fresing > Settings… > Units)." if mine else "Lengths in m, masses in t."), grey=True)
    for fold_name in P.FOLDS[m.kind]:
        header, body = layout.panel(f"fr_crane_make_{m.kind}_{fold_name}", default_closed=fold_name != "Boom")
        header.label(text=fold_name)
        if body is None:
            continue
        col = body.column(align=True)
        col.use_property_split = True
        col.use_property_decorate = False
        typed = []
        for f in P.fields_in(m.kind, fold_name):
            name = prop_name(m.kind, f.key) + (TEXT if in_my_units(f) else "")
            if len(f.label) > LONG_LABEL:          # task 0490 (0483 B7 row 11): its label whole, in the field
                row = col.row(align=True)
                row.use_property_split = False
                row.prop(m, name)
            else:
                col.prop(m, name)
            if TYPED.get(prop_name(m.kind, f.key) + TEXT):
                typed.append(TYPED[prop_name(m.kind, f.key) + TEXT])
        for why in typed:
            lines(body, why, icon="ERROR", alert=True)
        draw_fold_extra(body, m, fold_name)
    gap(layout)
    probs = problems_of(m)
    if probs:
        lines(layout, probs[0].text + (f"  (+{len(probs) - 1} more)" if len(probs) > 1 else ""), icon="ERROR",
              alert=True)
    else:
        lines(layout, "Fits: Make draws it, rigs it and works out its SAMPLE chart.", icon="CHECKMARK")
    gap(layout)
    col = layout.column(align=True)
    col.prop(m, "name")
    col.prop(m, "replace")
    from . import ops_lifting_make
    from ..lifting_model import job as J
    why = J.name_problem(ops_lifting_make.make_library(), m.name, m.replace)
    if why:
        lines(layout, why, icon="ERROR", alert=True)
    lines(layout, core.SAMPLE_MARK, icon="ERROR", alert=True)


PICTURE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "lifting_pictures", "outrigger_words.png")


def draw_fold_extra(body, m, fold_name: str) -> None:
    """What a fold shows under its numbers (task 0533, user tests L3): the tail swing the numbers give, the masses
    without the counterweight, the picture of the outrigger words."""
    if fold_name == "Masses":
        lines(body, P.mass_words(m.kind, values_of(m)), icon="INFO", grey=True)
        body.operator("fresing.lifting_make_masses", text="Masses from the class rule", icon="FILE_REFRESH")
    elif fold_name == "Hoist & hook":                  # task 0833e: what the falls lift, and the plate
        words = P.rope_words(m.kind, values_of(m))
        if words:
            lines(body, words, icon="INFO", grey=True)
    elif fold_name == "Counterweight":
        tail = P.tail_swing(m.kind, values_of(m))
        if tail is not None:
            lines(body, f"Tail swing radius: {ut.m(tail, 2)} – the counterweight's rear corner from the slew axis "
                        f"(worked out from these numbers; keep this much room behind the crane).", icon="INFO",
                  grey=True)
    elif fold_name in ("Outriggers", "Stabilisers"):
        from .ui_lifting import _icon_of
        icon = _icon_of(PICTURE)
        if icon:
            body.template_icon(icon_value=icon, scale=9.0)
        lines(body, "Spread = pad centre to pad centre, across. Pad size = a pad's side (a round pad: its "
                    "diameter); the ground pressure is worked out on it.", grey=True)


def draw_in_equipment(layout, context) -> None:
    """One line in 8 Lifting plan > Equipment: Make a crane… (or the running job, or what to do with the crane
    just made)."""
    from . import ops_lifting_make as O
    job = O.running()
    if job is not None:
        row = layout.row(align=True)
        row.label(text=job.text(), icon="TIME")
        row.operator("fresing.lifting_make_cancel", text="Cancel", icon="CANCEL")
        return
    layout.operator("fresing.lifting_make", text="Make a crane…", icon="MODIFIER")
    from .ui import wrap
    last = O.STATE.get("message", "")
    if last:
        wrap(layout, context, last, icon="ERROR" if O.STATE.get("error") else "INFO", alert=bool(O.STATE.get("error")))
    made = O.STATE.get("made", "")
    if made:
        row = layout.row(align=True)
        row.operator("fresing.lifting_place", text="Place now…", icon="IMPORT").path = made
        row.operator("fresing.lifting_chart_csv", text="Enter your chart…", icon="SPREADSHEET").item = made
        layout.operator("fresing.lifting_chart_template", text="Save an empty chart (CSV for Excel)…",
                        icon="EXPORT").item = made          # task 0533 (user tests L1)


CLASSES = (FRCraneMake,)


def register_props() -> None:
    bpy.types.WindowManager.fresing_crane_make = bpy.props.PointerProperty(type=FRCraneMake)


def unregister_props() -> None:
    if hasattr(bpy.types.WindowManager, "fresing_crane_make"):
        del bpy.types.WindowManager.fresing_crane_make
