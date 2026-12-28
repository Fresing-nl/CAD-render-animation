"""8 Lifting plan > Equipment > Make a crane… (task 0204): the dialog, the maker as a background program (progress,
Cancel – the app keeps redrawing), the crane into the library, then Place now; and Enter your chart… for an item of
your own (a CSV table, L2's chart entry: the SAMPLE mark comes off once the charts are your own).

Why a dialog and not the Set-up window: making a crane is one form (type, start from a class, numbers, name) with no
steps to go through, and the Set-up window is the place of 0203's step-by-step rigging of your own STEP crane.
"""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, CollectionProperty, FloatProperty, IntProperty, StringProperty

from ..core import lifting_library as LL
from ..lifting_model import job as J
from ..lifting_model import params as P
from . import lifting
from . import ui_lifting_make as U

STATE: dict = {"job": None, "message": "", "error": False, "made": ""}


def running():
    j = STATE.get("job")
    return j if j is not None and not j.done else None


def _redraw() -> None:
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def _ok(context) -> bool:
    return lifting.understood()


def make_library() -> str:
    """The "Lifting equipment" folder Make writes into: the first one you can write to, Mine first (task 0272: made
    when it is not there yet); '' only when every such folder is switched off or read-only."""
    lib = lifting.user_folder(make=True)
    if lib:
        lifting.library(force=True)
    return lib


def cancel_all() -> None:
    """At unregister / quit: a running maker stopped, its temporary folder deleted."""
    job = running()
    if job is not None:
        job.cancel()


def unique_name(base: str) -> str:
    lib = make_library()
    if not lib or J.name_problem(lib, base) == "":
        return base
    for k in range(2, 1000):
        cand = f"{base} {k}"
        if J.name_problem(lib, cand) == "":
            return cand
    return base


def start(context, spec: dict, replace: bool = False) -> J.MakeJob:
    """The job started (MakeError naming every reason it cannot)."""
    from ..importer import runner
    if running() is not None:
        raise J.MakeError("A crane is being made already: wait for it or cancel it.")
    job = J.MakeJob(spec, make_library(), runner.python_executable(), replace=replace)
    job.start()
    STATE.update(job=job, message="", error=False, made="")
    return job


def make_now(spec: dict, library: str, replace: bool = False) -> J.MakeJob:
    """Make a crane and wait for it (the test tour, the PC check, scripts). MakeError naming why it failed."""
    from ..importer import runner
    job = J.MakeJob(spec, library, runner.python_executable(), replace=replace)
    job.start()
    job.wait()
    if job.error:
        raise J.MakeError(job.error)
    return job


TOUR_CRANE = "AT-100 with 5 sections"


def tour_spec() -> dict:
    """The test tour's and the PC check's crane: the AT-100's numbers with 5 boom sections instead of 7 and the boom
    50 m fully out instead of 60 m (with 5 sections 60 m is refused: they would not keep enough of themselves in
    each other)."""
    v = P.of_class("AT-100")
    v.update(sections=5, Lmax=50000.0)
    return {"kind": "AT", "name": TOUR_CRANE, "start": "AT-100", "values": v}


def finish(context, job: J.MakeJob) -> None:
    """After the job: the message, the library read again, the new crane picked (Place… shows it)."""
    if job.error:
        STATE.update(message=("Making the crane was cancelled: nothing was written." if job.error == "cancelled"
                              else job.error), error=job.error != "cancelled", made="")
    else:
        lifting.library(force=True)
        try:
            lifting.plan(context.scene).pick = job.item_path
        except Exception:  # noqa: BLE001
            pass
        STATE.update(message=f"{job.name} is in your library ({job.seconds:.1f} s). Its chart is a SAMPLE: enter the "
                             "chart of your real crane before you plan a lift.", error=False, made=job.item_path)
    _redraw()


def _place_now_popup(context, path: str, name: str) -> None:
    def draw(menu, _context):
        lay = menu.layout
        lay.operator_context = "INVOKE_DEFAULT"
        lay.operator("fresing.lifting_place", text=f"Place {name} now…", icon="IMPORT").path = path
        lay.operator("fresing.lifting_chart_template", text="Save an empty chart (CSV for Excel)…",
                     icon="EXPORT").item = path
        lay.operator("fresing.lifting_chart_csv", text="Enter the chart of your real crane…",
                     icon="SPREADSHEET").item = path
    try:
        context.window_manager.popup_menu(draw, title=f"{name} is in your library", icon="CHECKMARK")
    except Exception:  # noqa: BLE001 – no window (background)
        pass


class FRESING_OT_lifting_make(bpy.types.Operator):
    """Makes a ready-rigged crane from numbers: pick a type, start from a built-in class, change the numbers you care
    about, press Make. It is drawn in the background and lands in your library with a SAMPLE chart"""
    bl_idname = "fresing.lifting_make"
    fr_form = "window"
    bl_label = "Make a crane"
    bl_options = {"REGISTER"}

    _timer = None

    @classmethod
    def poll(cls, context):
        return _ok(context) and running() is None

    def invoke(self, context, event):
        m = U.settings(context)
        if not m.name.strip() or m.name == "My crane" or m.name == U.AUTO_NAME["name"]:
            m.name = unique_name(f"My {m.start}")
            U.AUTO_NAME["name"] = m.name              # task 0490 (0483 B7 row 10): follows Start from
        from . import form_window
        return form_window.open(self, context, width=490, height=700, title="Make a crane", confirm="Make",
                                icon="MOD_BUILD")

    def draw(self, context):
        U.draw_dialog(self.layout, context, U.settings(context))

    def execute(self, context):
        m = U.settings(context)
        if not make_library():
            from . import locations
            self.report({"ERROR"}, locations.no_folder_text("lifting"))
            return {"CANCELLED"}
        try:
            job = start(context, U.spec_of(m), m.replace)
        except J.MakeError as exc:
            self.report({"ERROR"}, str(exc))
            STATE.update(message=str(exc), error=True)
            return {"CANCELLED"}
        if bpy.app.background or context.window is None:
            job.wait()
            finish(context, job)
            if job.error:
                self.report({"ERROR"}, job.error)
                return {"CANCELLED"}
            self.report({"INFO"}, f"Made {job.name}")
            return {"FINISHED"}
        self._timer = context.window_manager.event_timer_add(0.25, window=context.window)
        context.window_manager.modal_handler_add(self)
        _redraw()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        job = STATE.get("job")
        if job is None or job.poll():
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
            if job is not None:
                finish(context, job)
                if not job.error:
                    _place_now_popup(context, job.item_path, job.name)
            return {"FINISHED"} if job is not None and not job.error else {"CANCELLED"}
        _redraw()
        return {"PASS_THROUGH"}


class FRESING_OT_lifting_make_cancel(bpy.types.Operator):
    """Stops making the crane: nothing is written to your library"""
    bl_idname = "fresing.lifting_make_cancel"
    bl_label = "Cancel making the crane"

    @classmethod
    def poll(cls, context):
        return running() is not None

    def execute(self, context):
        job = running()
        if job is not None:
            job.cancel()
            finish(context, job)
        return {"FINISHED"}


class FRESING_OT_lifting_make_masses(bpy.types.Operator):
    """Fills the masses (and the hook block) from the start class's rule, scaled by the sizes you changed. Change
    them afterwards if you know better"""
    bl_idname = "fresing.lifting_make_masses"
    bl_label = "Masses from the class rule"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        m = U.settings(context)
        v = U.values_of(m)
        try:
            got = P.suggest_masses(m.kind, v, m.start)
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            self.report({"ERROR"}, f"No masses: {exc}")
            return {"CANCELLED"}
        for k, x in got.items():
            f = P.field(m.kind, k)
            setattr(m, U.prop_name(m.kind, k), min(f.hi, max(f.lo, f.to_ui(x))))
        return {"FINISHED"}


def chart_start_folder() -> str:
    """Where the chart's file window starts (0483 B7 row 5): the user's Documents, no file name – not the folder of
    the project that happens to be open."""
    from . import locations
    return os.path.join(locations.documents(), "")


def _needs_tilt(operator, item):
    if item is None or item.kind != "a_frame":
        return False
    operator.report({"WARNING"}, LL.FRAME_CHART)
    return True


class FRESING_OT_lifting_chart_csv(bpy.types.Operator):
    """Reads the chart of your real crane from a CSV table (radius, capacity; a line per configuration: boom,
    counterweight, outriggers) into this crane of your library. The SAMPLE mark comes off once its charts are your own"""
    bl_idname = "fresing.lifting_chart_csv"
    bl_label = "Enter your chart…"
    bl_options = {"REGISTER"}

    item: StringProperty(options={"SKIP_SAVE"}, description="The equipment item ('' = the picked one)")
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.csv;*.txt", options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def _path(self, context) -> str:
        return self.item or lifting.plan(context.scene).pick

    def invoke(self, context, event):
        it = lifting.item_at(self._path(context)) if self._path(context) else None
        if _needs_tilt(self, it):
            return {"CANCELLED"}
        if it is None or it.builtin:
            self.report({"WARNING"}, "Pick a crane of your own library first (a built-in always stays a sample)")
            return {"CANCELLED"}
        self.filepath = chart_start_folder()            # Documents, never the project's (a learning project's) folder
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        draw_format(self.layout)

    def execute(self, context):
        path = self._path(context)
        try:
            if path and _needs_tilt(self, lifting.item_at(path)):
                return {"CANCELLED"}
            msg = enter_chart(path, self.filepath)
        except _AskSettings as exc:
            if bpy.app.background:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            bpy.ops.fresing.lifting_chart_settings("INVOKE_DEFAULT", item=path, filepath=self.filepath)
            return {"FINISHED"}
        except (LL.LibraryError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return _chart_saved(self, msg)


def draw_format(layout) -> None:
    """The chart file's format, in the file window's side region (task 0533, user tests L1)."""
    import textwrap
    col = layout.column(align=True)
    col.label(text="The chart file (CSV)", icon="SPREADSHEET")
    for ln in LL.FORMAT_LINES:
        for k, part in enumerate(textwrap.wrap(ln, 38)):
            col.label(text=("• " if k == 0 else "   ") + part)
    sep, dec = LL.list_separator()
    col.separator()
    col.label(text=f"This PC's Excel: separator '{'tab' if sep == chr(9) else sep}', decimal '{dec}'")


class FRESING_OT_lifting_chart_template(bpy.types.Operator):
    """Saves an empty chart to fill in with Excel: the set-ups (boom, counterweight, outriggers) and radii of the
    picked crane with the capacity column empty, the format written at the top. Fill in the capacities from your
    crane's data sheet, save, then Enter your chart… reads it"""
    bl_idname = "fresing.lifting_chart_template"
    bl_label = "Save an empty chart (CSV for Excel)…"
    bl_options = {"REGISTER"}

    item: StringProperty(options={"SKIP_SAVE"}, description="The equipment item ('' = the picked one)")
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.csv", options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def _item(self, context):
        path = self.item or lifting.plan(context.scene).pick
        try:
            return lifting.item_at(path) if path else None
        except Exception:  # noqa: BLE001 - no item: the example template
            return None

    def invoke(self, context, event):
        it = self._item(context)
        if _needs_tilt(self, it):
            return {"CANCELLED"}
        name = (it.name if it is not None else "My crane") + " chart.csv"
        self.filepath = os.path.join(chart_start_folder(), "".join("_" if ch in '<>:"/\\|?*' else ch for ch in name))
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        draw_format(self.layout)

    def execute(self, context):
        it = self._item(context)
        if _needs_tilt(self, it):
            return {"CANCELLED"}
        path = self.filepath
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            charts = LL.charts_of(it) if it is not None else []
        except LL.LibraryError:
            charts = []
        try:
            LL.write_chart_template(path, charts, it.name if it is not None else "")
        except OSError as exc:
            self.report({"ERROR"}, f"The empty chart was not saved: {exc}")
            return {"CANCELLED"}
        n = len(charts)
        msg = (f"Empty chart saved: {os.path.basename(path)} ({n} set-up{'s' if n != 1 else ''}"
               f"{' of ' + it.name if it is not None else ', an example'}). Fill in the capacities in Excel, save, "
               "then Enter your chart….")
        STATE.update(message=msg, error=False)
        self.report({"INFO"}, msg)
        _redraw()
        return {"FINISHED"}


class _AskSettings(LL.LibraryError):
    """The CSV cannot tell us whether the hook block counts or which wind limit applies."""


def _read_chart(item_path, csv_path):
    it = LL.read_item(item_path)
    if it.builtin:
        raise LL.LibraryError("A built-in item always stays SAMPLE DATA: make or copy one into your library first.")
    if it.kind == "a_frame":
        raise LL.LibraryError(LL.FRAME_CHART)
    entry = LL.read_chart_csv(csv_path, *LL.units_of(it.data))
    if entry.errors:
        raise LL.LibraryError(" ".join(entry.errors[:3]))
    return it, entry


def enter_chart(item_path: str, csv_path: str, *, confirmed=None, rows=()) -> str:
    """Replace the radius charts, keeping the matching set-ups' settings. Ask before writing new or mixed ones."""
    it, entry = _read_chart(item_path, csv_path)
    settings = LL.previous_chart_settings(it.data, entry)
    if confirmed is not None:
        if confirmed != (it.data, entry) or len(rows) != len(settings):
            raise LL.LibraryError("The crane or chart changed. Enter your chart again.")
        for chart, old, row in zip(entry.charts, settings, rows):
            if old is None:
                chart.includes_hook_block = row.hook
                chart.wind_max = round(row.wind, 3) or None
    elif None in settings or len(set(settings)) > 1:
        raise _AskSettings("Check the hook block and wind limit for each set-up before replacing the charts.")
    data = LL.set_charts(dict(it.data), entry)
    msg = LL.clear_sample(data)
    LL.write_item(data, os.path.dirname(os.path.dirname(it.path)))
    return f"{it.name}: chart entered. {msg}"


def _chart_saved(operator, msg):
    lifting.library(force=True)
    STATE.update(message=msg, error=False)
    operator.report({"INFO"}, msg)
    _redraw()
    return {"FINISHED"}


class FRChartSettingsRow(bpy.types.PropertyGroup):
    matched: BoolProperty(options={"HIDDEN"})
    hook: BoolProperty(name="Chart includes the hook block",
                       description="Tick if the maker already counts the hook block in this chart")
    wind: FloatProperty(name="Wind limit, m/s", min=0, precision=3,
                        description="Enter the highest wind speed the maker allows, or 0 if no limit is given")


class FRESING_UL_chart_settings(bpy.types.UIList):
    """One line per configuration, including those from a file with many boom lengths or wave heights"""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        line = layout.row(align=True)
        line.label(text=item.name)
        fields = line.row(align=True)
        fields.enabled = not item.matched
        fields.prop(item, "hook", text="Block included")
        fields.prop(item, "wind", text="Wind, m/s")


class FRESING_OT_lifting_chart_settings(bpy.types.Operator):
    """Check the hook block and wind limit for each set-up before replacing the crane's charts"""
    bl_idname = "fresing.lifting_chart_settings"
    bl_label = "Check chart settings"
    bl_options = {"INTERNAL"}
    fr_form = "popup"  # confirm the settings missing from the CSV before writing

    item: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    filepath: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    rows: CollectionProperty(type=FRChartSettingsRow, options={"SKIP_SAVE"})
    index: IntProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return _ok(context)

    def invoke(self, context, event):
        try:
            it, entry = _read_chart(self.item, self.filepath)
            self._source = it.data, entry
            previous = LL.previous_chart_settings(it.data, entry)
        except (LL.LibraryError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        for chart, old in zip(entry.charts, previous):
            row = self.rows.add()
            row.name = LL._config_words(chart.config) or "No set-up named"
            row.matched = old is not None
            if old is not None:
                row.hook, row.wind = old[0], old[1] or 0
        return context.window_manager.invoke_props_dialog(self, width=620, confirm_text="Replace charts")

    def draw(self, context):
        layout = self.layout
        layout.label(text="Check whether the chart includes the hook block. Leave wind at 0 if unknown.")
        layout.label(text="Matching set-ups keep their settings.")
        layout.template_list("FRESING_UL_chart_settings", "", self, "rows", self, "index", rows=min(len(self.rows), 8))
        if self.rows:
            layout.label(text=self.rows[self.index].name)

    def execute(self, context):
        if not hasattr(self, "_source"):
            return {"CANCELLED"}
        try:
            msg = enter_chart(self.item, self.filepath, confirmed=self._source, rows=self.rows)
        except (LL.LibraryError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return _chart_saved(self, msg)


CLASSES = (FRESING_OT_lifting_make, FRESING_OT_lifting_make_cancel, FRESING_OT_lifting_make_masses,
           FRESING_OT_lifting_chart_csv, FRESING_OT_lifting_chart_template, FRChartSettingsRow,
           FRESING_UL_chart_settings, FRESING_OT_lifting_chart_settings)
