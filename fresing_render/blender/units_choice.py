"""The user's units on the screen (task 0536b; prototype of prep P0536b).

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
JOB_KEY = "fr_units_job"        # task 0705: the user's units on the screen when a render was queued (in the job's copy)
_S: dict = {"store": None, "metric_here": False, "applied": 0, "org_gen": None, "org_lines": [], "job": None}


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
        _S["org_gen"] = None
        org_sync(write=False)
    return _S["store"]


def organisation() -> str | None:
    """The organisation's standard decimal sign (task 0536c): the department's set-up file's, else the company's;
    None when no set-up file sets one."""
    return store().org_decimal


# ---------------------------------------------------------------------------
# the organisation's presets and standard (task 0536c) – from the set-up files (``blender/locations.py``)
# ---------------------------------------------------------------------------

def org_blocks() -> tuple:
    """([units_store.OrgBlock] of the set-ups in use, the ids added, the ids read). Nothing in a background run (the
    queue, the PC check and the kit stay metric) unless ``FRESING_UNITS_FILE`` is set (tests)."""
    if not usable():
        return [], set(), set()
    try:
        from . import locations
        if not locations.usable():
            return [], set(), set()
        installed = {e.get("id") for e in locations.state()["setups"]}
        found = locations.setups()
    except Exception as exc:  # noqa: BLE001 - the units never stop the app
        print("Fresing Render: the organisation's units were not read:", exc)
        return [], set(), set()
    blocks = [S.OrgBlock(s.id, s.level, s.badge, list(s.units.get("presets") or []), s.units.get("standard", ""),
                         s.units.get("decimal")) for s, _b, _u in found]
    return blocks, installed, {s.id for s, _b, _u in found}


def org_sync(write: bool = True) -> bool:
    """Hand the set-ups' units to the store when the set-ups changed (``locations.generation``); True when the units
    on the screen changed. A removed set-up's preset in use is kept as the user's own (one line, ``org_lines``)."""
    st = _S["store"]
    if st is None:
        return False
    try:
        from . import locations
        gen = locations.generation()
    except Exception:  # noqa: BLE001
        gen = 0
    if gen == _S["org_gen"]:
        return False
    _S["org_gen"] = gen
    before = (st.working.to_dict(), st.from_name, st.org_decimal, len(st.mine))
    blocks, installed, readable = org_blocks()
    lines = S.set_org(st, blocks, installed, readable)
    for line in lines:
        print("Fresing Render:", line)
        _S["org_lines"].append(line)
    changed = before != (st.working.to_dict(), st.from_name, st.org_decimal, len(st.mine))
    if write and (changed or st.chosen):
        # a user who chose keeps his choice in the file once there is a standard to differ from (Metric too)
        commit(write=bool(lines) or st.chosen)
    return changed


def org_changed() -> None:
    """``locations._changed`` calls this: a set-up was added, updated or removed."""
    if _S["store"] is None:
        return
    try:
        org_sync()
    except Exception as exc:  # noqa: BLE001 - never a traceback from a set-up change
        print("Fresing Render: the organisation's units were not taken in:", exc)


def org_choice() -> U.Choice | None:
    """The organisation's standard as a Choice (a new project's Units for outputs), or None when there is none."""
    st = store()
    p = S.find(st, st.org_standard) if st.org_standard else None
    if p is None:
        return None
    return U.Choice(p, decimal=st.decimal, knot=st.knot, organisation=st.org_decimal, pc=U.pc_decimal())


def user_choice() -> U.Choice:
    if _S["job"] is not None:
        return _S["job"]
    return store().choice(organisation=organisation(), pc=U.pc_decimal())


# ---------------------------------------------------------------------------
# a queued render takes the user's units (task 0705, user tests 0663 S-b 1: a film's measurement label read "1.61 m"
# while the view, the stills and the 3D page said 5′ 3 5/16″ – the queue's background Blender reads no units file)
# ---------------------------------------------------------------------------

def stamp_job() -> list:
    """Before the queue saves the project's copy for its renderer: the units on the screen now written on every local
    scene (``JOB_KEY``, the units themselves as JSON). Returns what ``unstamp_job`` puts back – the project itself
    never keeps it."""
    text = S.output_text(screen_choice())
    undo = []
    for scene in bpy.data.scenes:
        if scene.library is None:
            undo.append((scene, scene.get(JOB_KEY)))
            scene[JOB_KEY] = text
    return undo


def unstamp_job(undo: list) -> None:
    for scene, old in undo:
        try:
            if old is None:
                if JOB_KEY in scene:
                    del scene[JOB_KEY]
            else:
                scene[JOB_KEY] = old
        except ReferenceError:
            pass


def job_choice():
    """The units a job's copy was queued with (a background Blender that opened it), or None."""
    if not bpy.app.background:
        return None
    for scene in bpy.data.scenes:
        data = S.output_units(scene.get(JOB_KEY)) if scene.library is None else None
        if data:
            return U.output_choice(data, U.Choice(U.METRIC, pc=U.pc_decimal()))
    return None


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


def chosen(write: bool = True) -> str:
    """``commit`` for the user's own click: what stands written in the picture in the user's unit follows at once, as an
    undo step of its own (task 0941). Not for ``org_sync``, which may run while the queue saves the project."""
    why = commit(write)
    if _tell_marks():
        _undo_step("Units in the picture")
    return why


def _tell_marks() -> bool:
    """True when marks were written again."""
    from . import ground_cut_marks
    return any([ground_cut_marks.unit_changed(scene) for scene in bpy.data.scenes
                if scene.library is None and hasattr(scene, "fresing")])


def refresh() -> None:
    _S["metric_here"] = metric_project()
    U.set_current(screen_choice())
    apply_all()
    redraw()


# ---------------------------------------------------------------------------
# Blender's own fields
# ---------------------------------------------------------------------------

def wanted(scene) -> dict:
    preset = U.METRIC if metric_project(scene) else _S["job"].preset if _S["job"] is not None else store().working
    return S.blender_units(preset)


def apply_scene(scene, want: dict | None = None) -> int:
    """Set the scene's units where they differ (setting a value it already has costs an update for nothing); the
    number of values set. ``want``: ``units_store.blender_units`` of another preset (the checks' own scene)."""
    us = scene.unit_settings
    want = want or wanted(scene)
    n = 0
    for name, value in want.items():              # system first: length / mass names depend on it
        if getattr(us, name) != value:
            try:
                setattr(us, name, value)
                n += 1
            except (TypeError, ValueError) as exc:
                print(f"Fresing Render: the scene's {name} could not be set to {value}:", exc)
    return n


def apply_all() -> int:
    """Every local scene. The scene shown goes last: in Blender 5.2.3 setting ``system`` on another scene also
    changes the shown scene's length unit (measured in task 0536b: INCHES became FEET in a file of three scenes)."""
    n = 0
    shown = getattr(bpy.context, "scene", None)
    local = [sc for sc in bpy.data.scenes if sc.library is None]
    local.sort(key=lambda sc: sc == shown)
    for scene in local:
        n += apply_scene(scene)
    _S["applied"] += n
    return n


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()) or ():
        for area in win.screen.areas:
            area.tag_redraw()


def _later():
    try:
        refresh()
    except Exception as exc:  # noqa: BLE001 - never a traceback at a load
        print("Fresing Render: the units were not put on the project:", exc)
    return None


def start_outputs(scene=None) -> bool:
    """Task 0536c: a new project's Units for outputs start on the organisation's standard (pick 2) – written once,
    when the file is new (never saved) and holds no choice yet; "As my units" when there is no standard."""
    if bpy.data.filepath or not usable():
        return False
    local = [sc for sc in bpy.data.scenes if sc.library is None]
    if not local or any(S.OUTPUT_KEY in sc for sc in local):
        return False
    ch = org_choice()
    if ch is None:
        return False
    set_output(ch)
    return True


@persistent
def _after_load(_dummy=None):
    _S["job"] = job_choice()
    try:
        start_outputs()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the organisation's units for outputs were not set:", exc)
    refresh()
    # the app template's own new-file handler sets millimetres after this one (load_factory_startup_post): put the
    # user's units on once every handler has run
    if not bpy.app.background and not bpy.app.timers.is_registered(_later):
        bpy.app.timers.register(_later, first_interval=0.0)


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
    # the unit word only (the closed drop-down fits its column at the default width); the title is the item's tooltip
    return [(u.key, u.word, f"{U.TITLES[kind]} in {u.title}") for u in U.KINDS[kind].values()]


def _unit_get(kind):
    keys = list(U.KINDS[kind])
    return lambda self: keys.index(store().working.units[kind])


def _unit_set(kind):
    keys = list(U.KINDS[kind])

    def f(self, i):
        S.set_unit(store(), kind, keys[i])
        chosen()
    return f


def _dec_get(kind):
    return lambda self: store().working.decimals.get(kind, store().working.unit(kind).decimals)


def _dec_set(kind):
    def f(self, n):
        S.set_decimals(store(), kind, n)
        chosen()
    return f


SIGN_ITEMS = [("FOLLOW", "Follow", "Your organisation's standard, else your PC's Windows setting, else a point"),
              ("COMMA", "Comma  12,5", "Write 12,5 mm"), ("POINT", "Point  12.5", "Write 12.5 mm")]
_SIGN = {"FOLLOW": None, "COMMA": ",", "POINT": "."}


def _sign_get(self):
    return {None: 0, ",": 1, ".": 2}[store().decimal]


def _sign_set(self, i):
    store().decimal = _SIGN[SIGN_ITEMS[i][0]]
    chosen()


KNOT_ITEMS = [("kn", "kn", "Knots written kn (ISO 80000-3, ships and offshore). kn = knots · kN = kilonewton"),
              ("kt", "kt", "Knots written kt (aviation and weather, ICAO)")]


def _knot_get(self):
    return U.KNOTS.index(store().knot)


def _knot_set(self, i):
    store().knot = U.KNOTS[i]
    chosen()


FRACTION_ITEMS = [(str(n), f"1/{n}″", f"Feet + inches to the nearest 1/{n} inch") for n in U.FRACTIONS]


def _fraction_get(self):
    return U.FRACTIONS.index(store().working.fraction)


def _fraction_set(self, i):
    S.set_fraction(store(), U.FRACTIONS[i])
    chosen()


def _output_items(self, context):
    out = [("MINE", "As my units", "Outputs in the units of whoever makes them")]
    out += [(p.name, p.name, f"Outputs always in {p.name}, on every PC") for p in U.BUILTIN]
    out += [(o.key, o.preset.name, f"{o.badge}'s preset (read-only)") for o in store().org]
    out += [(p.name, p.name, "One of your own presets") for p in store().mine]
    label = S.output_label(output_text(getattr(context, "scene", None)))
    if label not in [i[1] for i in out]:
        out.append(("THIS", label, "Kept in this project (made with a preset this PC does not have)"))
    _OUT_ITEMS[:] = out                              # Blender keeps no reference to the strings: hold them
    return out


_OUT_ITEMS: list = []


def _output_get(self):
    label = S.output_label(output_text())
    items = _output_items(self, bpy.context)
    if label == "As my units":
        return 0
    names = [i[1] for i in items]
    return names.index(label) if label in names else len(items) - 1


def _output_set(self, i):
    items = _output_items(self, bpy.context)
    key = items[i][0]
    if key == "THIS":
        return
    if key == "MINE":
        set_output(None)
    else:
        p = S.find(store(), key)
        if p is None:
            return
        set_output(U.Choice(p, decimal=store().decimal, knot=store().knot, organisation=organisation(),
                            pc=U.pc_decimal()))
    _undo_step("Units for outputs")
    redraw()


def _undo_step(message: str) -> None:
    """Task 0705 (review 0668 A 13): "Units for outputs" is a window-manager field that writes the scenes – Blender
    pushes no undo step for it, so a later Ctrl+Z took the change back with whatever came after it."""
    if bpy.app.background:
        return
    try:
        bpy.ops.ed.undo_push(message=message)
    except RuntimeError:
        pass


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
        why = chosen()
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
        why = S.save(store()) or chosen()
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
    name: StringProperty(name="Name", default="", options={"SKIP_SAVE"},
                         description="The preset's name (up to 40 letters; not Metric, Imperial or Custom)")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=320)

    def draw(self, context):
        self.layout.prop(self, "name")
        bad = S.name_problem(store(), self.name) if self.name else ""
        if bad:
            self.layout.label(text=bad, icon="ERROR")

    def execute(self, context):
        why = S.save_as(store(), self.name) or chosen()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_units_rename(bpy.types.Operator):
    """Gives one of your own presets another name. The units in it stay as they are"""
    bl_idname = "fresing.units_rename"
    bl_label = "Rename preset"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536b)"
    fr_form = "popup"                 # one field: the new name
    name: StringProperty(name="Preset", default="", options={"SKIP_SAVE"})
    new_name: StringProperty(name="New name", default="", options={"SKIP_SAVE"},
                             description="The preset's new name (up to 40 letters; not Metric, Imperial or Custom)")

    def invoke(self, context, event):
        self.new_name = self.name
        return context.window_manager.invoke_props_dialog(self, width=320, title=f"Rename '{self.name}'")

    def draw(self, context):
        self.layout.prop(self, "new_name")
        bad = S.name_problem(store(), self.new_name, renaming=self.name) if self.new_name != self.name else ""
        if bad:
            self.layout.label(text=bad, icon="ERROR")

    def execute(self, context):
        if S.clean_name(self.new_name) == self.name:
            return {"CANCELLED"}
        why = S.rename(store(), self.name, self.new_name) or chosen()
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
        why = S.delete(store(), self.name) or chosen()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_units_copy(bpy.types.Operator):
    """Copies your organisation's unit preset into your own presets as "<name> (copy)", so you can change and save
    it. The organisation's preset stays as it is"""
    bl_idname = "fresing.units_copy"
    bl_label = "Copy to mine"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536c)"
    name: StringProperty(name="Preset", default="", options={"SKIP_SAVE"})

    def execute(self, context):
        st = store()
        key = self.name or (st.from_name if S.is_org(st.from_name) else "")
        why = S.copy_to_mine(st, key)
        if not why:
            st.chosen = True
            why = chosen()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        self.report({"INFO"}, f"Copied to your own presets: {st.mine[-1].name}")
        return {"FINISHED"}


class FRESING_OT_units_tip(bpy.types.Operator):
    """Hides this tip for good. Settings > Units keeps saying it"""
    bl_idname = "fresing.units_tip"
    bl_label = "Got it"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes the user's own units file only (task 0536b)"

    def execute(self, context):
        store().tip = "shown"
        chosen()
        return {"FINISHED"}


def tip_due() -> bool:
    """The one-time tip (pick 8, owner 23:03): the user writes with a comma, and Blender's own number fields read
    "2,5" as 2 + 5 = 7. Shown until "Got it"."""
    return not store().tip and user_choice().sign == ","


TIP = ("Your numbers are written with a comma (12,5 mm). Every number field – part sizes, places, the camera, and "
       "the fields with the unit in brackets – shows and wants a point: type 2.5, not 2,5 (that reads as 2 + 5 = 7). "
       "Numbers the app reads itself (Place, Exploded views) take both")


# ---------------------------------------------------------------------------
# the check the test tour (stop units_tab) and the PC check (app.units) share
# ---------------------------------------------------------------------------

def _file_bytes(p: str):
    try:
        with open(p, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def check() -> str:
    """The menu line is drawn, Settings > Units draws, Imperial on a temporary file of its own writes "0.531 in" and
    reads back, a scene of its own gets INCHES and keeps its plan-sheet unit, a project's output units are kept –
    and the user's own file and screen are left exactly as they were. Raises RuntimeError with a plain reason."""
    import tempfile

    from . import ui_settings, ui_topbar, ui_units

    def need(ok, why):
        if not ok:
            raise RuntimeError(why)

    menus = []

    class Rec(ui_settings._Any):
        def menu(self, menu, *a, **k):
            menus.append((menu, k.get("text", "")))
            return self

    ui_topbar.TOPBAR_MT_fresing.draw(type("M", (), {"layout": Rec()})(), bpy.context)
    need(any(m == ui_units.MENU and t.startswith("Units: ") for m, t in menus), "Units ▸ is not in the Fresing menu")
    need("units" in ui_settings.draw_all(bpy.context), "the tab Units does not draw")
    was_file, was_label = _file_bytes(path()), store().label()
    # (the scene shown keeps its units: checked at the end)
    with tempfile.TemporaryDirectory(prefix="fresing_units_") as d:
        tmp = os.path.join(d, S.FILE_NAME)
        st = S.Store()
        need(not S.use(st, "Imperial"), "Imperial is not a preset")
        S.write(tmp, st)
        back = S.read(tmp)
        need(back.label() == "Imperial", f"the units file read back as {back.label()}")
        size = U.show(0.0135, "size", choice=back.choice())
        need(size == "0.531 in", f"13.5 mm in Imperial reads {size}")
        dist = U.show(1.61, "distance", choice=back.choice())            # task 0705: feet + inches
        need(dist == "5′ 3 3/8″", f"1.61 m in Imperial reads {dist}")
        job = S.output_units(S.output_text(back.choice()))               # what a queued job carries
        need(bool(job) and U.output_choice(job, U.Choice(U.METRIC)).unit("distance").key == "ft_in",
             "a queued render's units do not read back as Imperial")
        S.set_unit(back, "distance", "m")
        need(back.label() == "Imperial (changed)", f"a changed kind reads {back.label()}")
        need(not S.save_as(back, "Check") and back.label() == "Check", "Save as… did not keep an own preset")
        need(not S.rename(back, "Check", "Check 2") and back.label() == "Check 2", "an own preset was not renamed")
        S.use(back, "Metric")
        need(not S.delete(back, "Check 2"), "an own preset was not deleted")
        S.write(tmp, back)
        need(not os.path.exists(tmp), "a plain Metric user still has a units file")
        sc = bpy.data.scenes.new("FR units check")
        try:
            sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "MILLIMETERS"
            apply_scene(sc, S.blender_units(st.working))
            us = sc.unit_settings
            need((us.system, us.length_unit) == ("IMPERIAL", "INCHES"),
                 f"Blender's own fields did not follow: {us.system} {us.length_unit}")
            from . import lifting_plan
            sc[S.OUTPUT_KEY] = S.output_text(st.choice())
            out = U.output_choice(S.output_units(sc[S.OUTPUT_KEY]), U.Choice(U.METRIC))
            need(out.unit("size").key == "in", "the project's Units for outputs were not kept")
            need(lifting_plan.units(sc).unit("distance").key == "ft_in",
                 "the plan sheet does not follow the project's Units for outputs")
        finally:
            bpy.data.scenes.remove(sc)
            # Blender 5.2.3: setting ``system`` on one scene can change the length unit of the scene shown (measured
            # in task 0536b: FEET instead of INCHES) – put every scene back as the user's units want it
            apply_all()
    org = org_check()
    need(_file_bytes(path()) == was_file and store().label() == was_label, "the user's own units were changed")
    shown = getattr(bpy.context, "scene", None)
    if shown is not None:
        need(all(getattr(shown.unit_settings, k) == v for k, v in wanted(shown).items()),
             "the open project's units were not put back")
    return (f"Imperial: 13.5 mm = {size}, Blender's fields in inches; {org}; your units: {was_label}, "
            f"not changed")


def org_check() -> str:
    """Task 0536c, the PC check's organisation case: a made-up company set-up file in a temporary folder (never the
    user's own set-ups) with a preset "US site" as its standard and a comma: read back, a new user gets it (inches,
    "0,531 in"), the user's own choice wins, Copy to mine, and the set-up removed keeps the units as "(kept)"."""
    import tempfile

    from ..core import locations as L

    def need(ok, why):
        if not ok:
            raise RuntimeError(why)

    site = U.IMPERIAL.copy(name="US site", level="company")
    with tempfile.TemporaryDirectory(prefix="fresing_units_org_") as d:
        f = os.path.join(d, "Units check.frsetup")
        L.write_setup(f, L.Setup(id="units-check", name="Units check", level="company",
                                 units={"presets": [site], "standard": "US site", "decimal": ","}))
        s = L.read_setup(f)
    need([p.name for p in s.units.get("presets", [])] == ["US site"] and s.units.get("standard") == "US site",
         f"the set-up file's units read back as {s.units}")
    block = S.OrgBlock(s.id, s.level, s.badge, s.units["presets"], s.units["standard"], s.units.get("decimal"))
    st = S.Store()
    S.set_org(st, [block], {s.id}, {s.id})
    need(st.label() == "US site" and st.badge() == "Company", f"a new user got {st.label()} ({st.badge()!r})")
    txt = U.show(0.0135, "size", choice=st.choice())
    need(txt == "0,531 in", f"13.5 mm with the company's standard reads {txt}")
    need(S.save(st) != "", "the company's preset could be overwritten")
    need(not S.copy_to_mine(st, st.from_name) and st.label() == "US site (copy)", "Copy to mine did not work")
    st2 = S.Store()
    S.use(st2, "Metric")
    S.set_org(st2, [block], {s.id}, {s.id})
    need(st2.label() == "Metric", "the user's own choice did not win over the company's standard")
    st3 = S.Store()
    S.set_org(st3, [block], {s.id}, {s.id})
    lines = S.set_org(st3, [], set(), set())
    need(st3.label() == "US site (kept)" and lines, f"a removed set-up left {st3.label()}")
    return f"company standard: 13.5 mm = {txt}, kept as '{st3.label()}' when removed"


CLASSES = (FRUnitsUI, FRESING_OT_units_use, FRESING_OT_units_save, FRESING_OT_units_save_as, FRESING_OT_units_rename,
           FRESING_OT_units_delete, FRESING_OT_units_copy, FRESING_OT_units_tip)


def HANDLERS():
    h = bpy.app.handlers
    return ((h.load_post, _after_load), (h.load_factory_startup_post, _after_load), (h.undo_post, _after_undo),
            (h.redo_post, _after_undo))


def register():
    bpy.types.WindowManager.fresing_units = PointerProperty(type=FRUnitsUI)
    for lst, fn in HANDLERS():
        if fn not in lst:
            lst.append(fn)
    U.set_current(screen_choice())


def unregister():
    for lst, fn in HANDLERS():
        if fn in lst:
            lst.remove(fn)
    try:
        del bpy.types.WindowManager.fresing_units
    except AttributeError:
        pass
    _S.update(store=None, metric_here=False, job=None)
