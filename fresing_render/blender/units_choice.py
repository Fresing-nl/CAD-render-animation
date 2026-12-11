"""The user's units on the screen (task 0536b) – PROTOTYPE of prep P0536b (branch ``prep/0536b-units-choice``).

* **The file** ``<config>/fresing_units.json`` (``core/units_store.py``) is read once at the start (``load``); every
  change is written at once (a click, not a slider: the decimals spinner writes on release) and handed to
  ``core/units.set_current`` – every ``units.show`` after that draws in the new units. Nothing is read or written in a
  background Blender unless ``FRESING_UNITS_FILE`` names a file (tests): the queue, the PC check and the kit are metric.
* **Blender's own fields follow Sizes** (study 0536 route B): every local scene's ``unit_settings`` are set from
  ``units_store.blender_units`` – only where a value differs (task 0536's measure: 70 ms on 11,228 objects, the
  depsgraph sees the scene only, the project is not marked changed). At a switch, after a load (``load_post``) and after
  an undo / redo (an undo step holds the scene's units as they were: ``undo_post`` / ``redo_post`` put the user's back).
* **The owner's checks stay metric** (pick 9): a Learning hub project (``tour.is_tour``) draws Metric while it is open
  (in memory only – the file keeps the user's choice) and its scenes get millimetres.
* **A project's "Units for outputs"** (pick 2): the scene's ID property ``fr_output_units`` (``units_store.OUTPUT_KEY``)
  = the units themselves as JSON (``Choice.as_units``), "" = As my units; written on every local scene of the file (one
  project, one choice), read by ``output_choice`` – 0536i's plan sheet, drawings, 3D page and video labels ask it.

No Scene property with ``update=`` (task 0498: ~150 ms a set at 25k objects); the Settings page's fields are a window
manager property group with ``get`` / ``set`` over the store (nothing kept in a project).
"""

from __future__ import annotations

import os

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, IntProperty, PointerProperty, StringProperty

from ..core import units as U
from ..core import units_store as S

ENV = "FRESING_UNITS_FILE"
PLAN_KEY = "fr_plan_length"         # "mm" / "m": the scene's own length unit before the user's units first replaced it
_S: dict = {"store": None, "metric_here": False, "applied": 0}


# ---------------------------------------------------------------------------
# the store
# ---------------------------------------------------------------------------

def path() -> str:
    return os.environ.get(ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), S.FILE_NAME)


def usable() -> bool:
    return bool(os.environ.get(ENV)) or not bpy.app.background


def store() -> S.Store:
    if _S["store"] is None:
        _S["store"] = S.read(path()) if usable() else S.Store()
        for note in _S["store"].notes:
            print("Fresing Render:", note)
    return _S["store"]


def organisation() -> str | None:
    """The organisation's standard decimal sign – 0536c reads it from the set-up file; None until then."""
    return None


def user_choice() -> U.Choice:
    return store().choice(organisation=organisation(), pc=U.pc_decimal())


def screen_choice() -> U.Choice:
    """What the screen draws now: Metric in a Learning hub project (pick 9), else the user's."""
    if _S["metric_here"]:
        return U.Choice(U.METRIC, pc=U.pc_decimal())
    return user_choice()


def metric_project(scene=None) -> bool:
    scene = scene or getattr(bpy.context, "scene", None)
    try:
        from . import tour
        return tour.is_tour(scene)
    except Exception:  # noqa: BLE001
        return False


def commit(write: bool = True) -> str:
    """After a change: write the file, hand the choice to ``units``, set the scenes, redraw. '' or why not saved."""
    why = ""
    if write and usable():
        try:
            S.write(path(), store())
        except OSError as exc:
            why = f"Your units could not be saved ({exc.strerror or exc}): they hold until Blender closes"
    refresh()
    return why


def refresh() -> None:
    _S["metric_here"] = metric_project()
    U.set_current(screen_choice())
    apply_all()
    redraw()


# ---------------------------------------------------------------------------
# Blender's own fields
# ---------------------------------------------------------------------------

def wanted(scene) -> dict:
    preset = U.METRIC if metric_project(scene) else store().working
    return S.blender_units(preset)


def apply_scene(scene) -> int:
    """Set the scene's units where they differ (setting a value it already has costs an update for nothing); the
    number of values set."""
    us = scene.unit_settings
    n = 0
    if PLAN_KEY not in scene and any(getattr(us, k) != v for k, v in wanted(scene).items()):
        # the plan sheet kept the project's own length unit until 0536i (``lifting_plan.units``): remember it once,
        # before the user's units replace it
        scene[PLAN_KEY] = "mm" if us.length_unit == "MILLIMETERS" else "m"
    for name, value in wanted(scene).items():     # system first: length / mass names depend on it
        if getattr(us, name) != value:
            try:
                setattr(us, name, value)
                n += 1
            except (TypeError, ValueError) as exc:
                print(f"Fresing Render: the scene's {name} could not be set to {value}:", exc)
    return n


def apply_all() -> int:
    n = 0
    for scene in bpy.data.scenes:
        if scene.library is None:
            n += apply_scene(scene)
    _S["applied"] += n
    return n


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()) or ():
        for area in win.screen.areas:
            area.tag_redraw()


@persistent
def _after_load(_dummy=None):
    refresh()


@persistent
def _after_undo(_dummy=None):
    apply_all()


# ---------------------------------------------------------------------------
# a project's units for outputs
# ---------------------------------------------------------------------------

def output_text(scene=None) -> str:
    scene = scene or bpy.context.scene
    v = scene.get(S.OUTPUT_KEY, "") if scene is not None else ""
    return v if isinstance(v, str) else ""


def output_choice(scene=None) -> U.Choice:
    """The units of this project's outputs (plan sheet, drawings, 3D page, video labels – 0536i)."""
    return U.output_choice(S.output_units(output_text(scene)), user_choice())


def set_output(choice: U.Choice | None) -> None:
    """None = As my units. Written on every local scene of the file: one project, one choice."""
    text = S.output_text(choice)
    for scene in bpy.data.scenes:
        if scene.library is not None:
            continue
        if text:
            scene[S.OUTPUT_KEY] = text
        elif S.OUTPUT_KEY in scene:
            del scene[S.OUTPUT_KEY]


# ---------------------------------------------------------------------------
# the Settings page's fields: window-manager properties with get / set over the store
# ---------------------------------------------------------------------------

def _unit_items(kind):
    return [(u.key, f"{u.word}" if u.word == u.title else f"{u.word}  ({u.title})", f"{U.TITLES[kind]} in {u.title}")
            for u in U.KINDS[kind].values()]


def _unit_get(kind):
    keys = list(U.KINDS[kind])
    return lambda self: keys.index(store().working.units[kind])


def _unit_set(kind):
    keys = list(U.KINDS[kind])

    def f(self, i):
        S.set_unit(store(), kind, keys[i])
        commit()
    return f


def _dec_get(kind):
    return lambda self: store().working.decimals.get(kind, store().working.unit(kind).decimals)


def _dec_set(kind):
    def f(self, n):
        S.set_decimals(store(), kind, n)
        commit()
    return f


SIGN_ITEMS = [("FOLLOW", "Follow", "Your organisation's standard, else your PC's Windows setting, else a point"),
              ("COMMA", "Comma  12,5", "Write 12,5 mm"), ("POINT", "Point  12.5", "Write 12.5 mm")]
_SIGN = {"FOLLOW": None, "COMMA": ",", "POINT": "."}


def _sign_get(self):
    return {None: 0, ",": 1, ".": 2}[store().decimal]


def _sign_set(self, i):
    store().decimal = _SIGN[SIGN_ITEMS[i][0]]
    commit()


KNOT_ITEMS = [("kn", "kn", "Knots written kn (ISO 80000-3, ships and offshore). kn = knots · kN = kilonewton"),
              ("kt", "kt", "Knots written kt (aviation and weather, ICAO)")]


def _knot_get(self):
    return U.KNOTS.index(store().knot)


def _knot_set(self, i):
    store().knot = U.KNOTS[i]
    commit()


FRACTION_ITEMS = [(str(n), f"1/{n}″", f"Feet + inches to the nearest 1/{n} inch") for n in U.FRACTIONS]


def _fraction_get(self):
    return U.FRACTIONS.index(store().working.fraction)


def _fraction_set(self, i):
    S.set_fraction(store(), U.FRACTIONS[i])
    commit()


def _output_items(self, context):
    out = [("MINE", "As my units", "Outputs in the units of whoever makes them")]
    out += [(p.name, p.name, f"Outputs always in {p.name}, on every PC") for p in U.BUILTIN]
    out += [(p.name, p.name, "One of your own presets") for p in store().mine]
    label = S.output_label(output_text(getattr(context, "scene", None)))
    if label not in [i[0] for i in out]:
        out.append(("THIS", label, "Kept in this project (made with a preset this PC does not have)"))
    _OUT_ITEMS[:] = out                              # Blender keeps no reference to the strings: hold them
    return out


_OUT_ITEMS: list = []


def _output_get(self):
    label = S.output_label(output_text())
    items = _output_items(self, bpy.context)
    keys = [i[0] for i in items]
    if label == "As my units":
        return 0
    return keys.index(label) if label in keys else keys.index("THIS")


def _output_set(self, i):
    items = _output_items(self, bpy.context)
    key = items[i][0]
    if key == "THIS":
        return
    if key == "MINE":
        set_output(None)
    else:
        p = S.find(store(), key)
        set_output(U.Choice(p, decimal=store().decimal, knot=store().knot, organisation=organisation(),
                            pc=U.pc_decimal()))
    redraw()


def _make_group():
    ann = {
        "decimal": EnumProperty(name="Decimal sign", items=SIGN_ITEMS, get=_sign_get, set=_sign_set,
                                description="The sign between whole numbers and decimals in the app's own texts. "
                                            "Blender's own number fields always show a point"),
        "knot": EnumProperty(name="Knot symbol", items=KNOT_ITEMS, get=_knot_get, set=_knot_set,
                             description="How knots are written: kn (ships, offshore) or kt (aviation, weather)"),
        "fraction": EnumProperty(name="Feet + inches to", items=FRACTION_ITEMS, get=_fraction_get, set=_fraction_set,
                                 description="The smallest fraction of an inch written in feet + inches (2′ 3 1/4″)"),
        "output": EnumProperty(name="Units for outputs", items=_output_items, get=_output_get, set=_output_set,
                               description="The units of this project's plan sheet, drawings, 3D page and video "
                                           "labels. As my units: whoever makes them. A preset: always that one, on "
                                           "every PC (a US client's plan stays in feet)"),
    }
    for kind in U.KINDS:
        ann[f"unit_{kind}"] = EnumProperty(name=U.TITLES[kind], items=_unit_items(kind), get=_unit_get(kind),
                                           set=_unit_set(kind),
                                           description=f"The unit of {U.TITLES[kind].lower()} – "
                                                       f"{U.EXAMPLES[kind]}")
        ann[f"dec_{kind}"] = IntProperty(name="Decimals", min=0, max=6, get=_dec_get(kind), set=_dec_set(kind),
                                         description=f"How many decimals {U.TITLES[kind].lower()} are written with")
    return type("FRUnitsUI", (bpy.types.PropertyGroup,), {"__annotations__": ann})


FRUnitsUI = _make_group()


def ui(context=None):
    return (context or bpy.context).window_manager.fresing_units


# ---------------------------------------------------------------------------
# operators (screen only: allowed in the Client view)
# ---------------------------------------------------------------------------

class FRESING_OT_units_use(bpy.types.Operator):
    """Draws every number in the app in these units: sizes, distances, masses, forces, speeds. Nothing in the project
    changes. Fresing > Units > Per kind… sets each kind on its own"""
    bl_idname = "fresing.units_use"
    bl_label = "Use units"
    bl_options = {"INTERNAL"}
    fr_client_view = "only the user's own screen units change; nothing in the project (task 0536b)"
    name: StringProperty(name="Preset", default="Metric", options={"SKIP_SAVE"})

    def execute(self, context):
        why = S.use(store(), self.name)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        why = commit()
        if why:
            self.report({"WARNING"}, why)
        return {"FINISHED"}


class FRESING_OT_units_save(bpy.types.Operator):
    """Keeps your changed units in your own preset of the same name"""
    bl_idname = "fresing.units_save"
    bl_label = "Save"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536b)"

    @classmethod
    def poll(cls, context):
        st = store()
        src = st.source()
        return src is not None and src.level == "mine" and st.changed()

    def execute(self, context):
        why = S.save(store()) or commit()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_units_save_as(bpy.types.Operator):
    """Keeps the units you use now as a preset of your own, under a name. It shows in Fresing > Units"""
    bl_idname = "fresing.units_save_as"
    bl_label = "Save units as"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536b)"
    fr_form = "popup"                 # one field: the name
    name: StringProperty(name="Name", default="", options={"SKIP_SAVE"})

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=320)

    def draw(self, context):
        self.layout.prop(self, "name")
        bad = S.name_problem(store(), self.name) if self.name else ""
        if bad:
            self.layout.label(text=bad, icon="ERROR")

    def execute(self, context):
        why = S.save_as(store(), self.name) or commit()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_units_delete(bpy.types.Operator):
    """Takes one of your own presets out. The units you use now stay as they are"""
    bl_idname = "fresing.units_delete"
    bl_label = "Delete preset"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536b)"
    name: StringProperty(name="Preset", default="", options={"SKIP_SAVE"})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title=f"Delete '{self.name}'?",
                                                     message="Only this preset goes; your units stay as they are",
                                                     confirm_text="Delete")

    def execute(self, context):
        why = S.delete(store(), self.name) or commit()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_units_tip(bpy.types.Operator):
    """Hides this tip for good. Settings > Units keeps saying it"""
    bl_idname = "fresing.units_tip"
    bl_label = "Got it"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536b)"

    def execute(self, context):
        store().tip = "shown"
        commit()
        return {"FINISHED"}


def tip_due() -> bool:
    """The one-time tip (pick 8, owner 23:03): the user writes with a comma, and Blender's own number fields read
    "2,5" as 2 + 5 = 7. Shown until "Got it"."""
    return not store().tip and user_choice().sign == ","


TIP = ("Your numbers are written with a comma (12,5 mm). Blender's own number fields – part sizes, places, the "
       "camera – show and want a point: type 2.5, not 2,5 (that reads as 2 + 5 = 7). The app's own fields read both")


CLASSES = (FRUnitsUI, FRESING_OT_units_use, FRESING_OT_units_save, FRESING_OT_units_save_as, FRESING_OT_units_delete,
           FRESING_OT_units_tip)


def register():
    bpy.types.WindowManager.fresing_units = PointerProperty(type=FRUnitsUI)
    for lst, fn in ((bpy.app.handlers.load_post, _after_load), (bpy.app.handlers.undo_post, _after_undo),
                    (bpy.app.handlers.redo_post, _after_undo)):
        if fn not in lst:
            lst.append(fn)
    U.set_current(screen_choice())


def unregister():
    for lst, fn in ((bpy.app.handlers.load_post, _after_load), (bpy.app.handlers.undo_post, _after_undo),
                    (bpy.app.handlers.redo_post, _after_undo)):
        if fn in lst:
            lst.remove(fn)
    try:
        del bpy.types.WindowManager.fresing_units
    except AttributeError:
        pass
    _S.update(store=None, metric_here=False)
