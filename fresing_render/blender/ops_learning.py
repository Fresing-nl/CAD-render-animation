"""Learn as you go: the buttons (task 0208) – the question's "Show me", the learning list's window, the right-click
"Add to my learning list", the quiet "Next to learn". They change nothing in the model (``lock.ALLOWED_PREFIXES``)."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import functions as F
from ..core import learning as core
from ..core.words import plural
from . import learning, usage


def _title(fid: str) -> str:
    return core.one_line(fid)


class FRESING_OT_learn_show(bpy.types.Operator):
    """Shows a function you have not used: in the user guide, or in the Learning hub (its first stop is set up and the
    button pointed at). The function is put on your learning list too (not while the question is open: it stays)"""

    bl_idname = "fresing.learn_show"
    bl_label = "Show me"
    bl_options = {"UNDO", "INTERNAL"}

    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    how: EnumProperty(items=[("GUIDE", "Show me in the guide", "Opens the user guide at this function's section"),
                             ("TOUR", "Show me in the Learning hub",
                              "Sets up the Learning hub's stop for this function and points at its button")],
                      options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        if props is None:
            return cls.__doc__
        if props.how == "TOUR":
            opts = core.options(props.fid)
            return ("Sets up the Learning hub's stop for this function and points at its button. The function goes on "
                    "your learning list (from the question: the question stays open)" if opts["tour"] else opts["why_no_tour"])
        return ("Opens the user guide at this function's section. The function goes on your learning list (from the "
                "question: the question stays open, so you can come back and choose)")

    def execute(self, context):
        if self.fid not in F.FUNCTIONS:
            return {"CANCELLED"}
        panel = usage.prompt()
        if self.how == "TOUR":
            why = learning.show_in_tour(context, self.fid)
            if why:
                self.report({"WARNING"}, why)
                return {"CANCELLED"}
        else:
            if not learning.open_guide(F.FUNCTIONS[self.fid].guide):
                self.report({"ERROR"}, "This function has no guide section yet")
                return {"CANCELLED"}
        if panel and core.target_of_panel(panel) == self.fid:
            usage.mark_shown(self.how)                           # task 0317: the question stays, nothing is listed
        else:
            core.add(usage.state(), self.fid)
            learning.save()
        _redraw()
        return {"FINISHED"}


class FRESING_OT_learn_add(bpy.types.Operator):
    """Puts this function on your learning list (Fresing > My learning list…): the guide and the Learning hub are one
    click away there, and it is ticked by itself once you use it on a few days"""

    bl_idname = "fresing.learn_add"
    bl_label = "Add to my learning list"
    bl_options = {"INTERNAL"}

    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        if self.fid not in F.FUNCTIONS:
            return {"CANCELLED"}
        if core.add(usage.state(), self.fid):
            learning.save()
            self.report({"INFO"}, f"'{_title(self.fid)}' is on your learning list (Fresing > My learning list…)")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_learn_add_new(bpy.types.Operator):
    """Puts the new and improved functions of this update on your learning list"""

    bl_idname = "fresing.learn_add_new"
    bl_label = "Add the new functions to my learning list"
    bl_options = {"INTERNAL"}

    since: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        n = core.add_many(usage.state(), core.new_since(self.since))
        learning.save()
        self.report({"INFO"}, f"{plural(n, 'function')} added to your learning list" if n
                    else "Nothing new to add (they are on your list already)")
        return {"FINISHED"}


class FRESING_OT_learn_done(bpy.types.Operator):
    """Ticks this function off your learning list (click again to take the tick away)"""

    bl_idname = "fresing.learn_done"
    bl_label = "Done"
    bl_options = {"INTERNAL"}

    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        item = core.find(usage.state(), self.fid)
        if item is None:
            return {"CANCELLED"}
        core.set_done(usage.state(), self.fid, not item["done"])
        learning.save()
        return {"FINISHED"}


class FRESING_OT_learn_remove(bpy.types.Operator):
    """Takes this function off your learning list"""

    bl_idname = "fresing.learn_remove"
    bl_label = "Remove"
    bl_options = {"INTERNAL"}

    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        core.remove(usage.state(), self.fid)
        learning.save()
        return {"FINISHED"}


class FRESING_OT_learn_next(bpy.types.Operator):
    """Answers the quiet "Next to learn" line. Learn: the function goes on your learning list and its guide section
    opens. Not interested: it is not suggested again"""

    bl_idname = "fresing.learn_next"
    bl_label = "Learn"
    bl_options = {"INTERNAL"}

    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    choice: EnumProperty(items=[("learn", "Learn", "Puts it on your learning list and opens its guide section"),
                                ("no", "Not interested", "It is not suggested again")], options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return {"learn": "Puts this function on your learning list and opens its guide section",
                "no": "This function is not suggested again"}.get(getattr(props, "choice", ""), cls.__doc__)

    def execute(self, context):
        if self.fid not in F.FUNCTIONS:
            return {"CANCELLED"}
        core.answer_next(usage.state(), self.fid, self.choice)
        learning.save()
        if self.choice == "learn":
            learning.open_guide(F.FUNCTIONS[self.fid].guide)
        _redraw()
        return {"FINISHED"}


_MODE_ITEMS = [("SHOW", "Show me", "The app does each step while you watch"),
               ("BUILD", "Build it yourself", "You do each step where it glows")]


def _open_later(lesson_id: str, mode: str, at: int | None = None) -> None:
    """A new project and the lesson, a moment after the button (not inside a window that is closing)."""
    from . import lesson

    def go():
        try:
            lesson.open_lesson(lesson_id, mode, at=at)
        except Exception as exc:  # noqa: BLE001 - said in the status bar, the app goes on
            print("Fresing Render (lesson):", exc)
            try:
                bpy.context.scene.fresing.last_message = f"The lesson could not start: {exc}"
            except Exception:  # noqa: BLE001
                pass
        return None
    bpy.app.timers.register(go, first_interval=0.05)


class FRESING_OT_learn_lesson(bpy.types.Operator):
    """Opens the lesson that teaches this function, at its own step, in a new project with the sample model: the
    steps before it are done for you. Show me: the app does the step while you watch; Build it yourself: you do it"""

    bl_idname = "fresing.learn_lesson"
    bl_label = "Lesson"
    bl_options = {"INTERNAL"}

    fid: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    mode: EnumProperty(items=_MODE_ITEMS, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        from . import lesson
        les, k = lesson.of_function(props.fid) if props is not None else (None, -1)
        if les is None:
            return "This function has no lesson yet: lessons come for more sample projects with later updates"
        how = "the app does it while you watch" if props.mode == "SHOW" else "you do it, the app points"
        return (f"Opens the lesson '{les.title}' at step {k + 1} in a new project with the sample model: {how}. "
                "Your open project is not changed (save it first)")

    @classmethod
    def poll(cls, context):
        return True

    def execute(self, context):
        from . import lesson
        les, k = lesson.of_function(self.fid)
        if les is None:
            self.report({"INFO"}, "This function has no lesson yet")
            return {"CANCELLED"}
        panel = usage.prompt()
        if panel and core.target_of_panel(panel) == self.fid:
            usage.mark_shown("LESSON")                           # task 0317: the question stays, nothing is listed
        else:
            core.add(usage.state(), self.fid)
            learning.save()
        _open_later(les.id, self.mode, at=k)
        return {"FINISHED"}

    def invoke(self, context, event):
        if bpy.data.is_dirty:              # the lesson starts a new project: ask first (the independent tester, finding 1)
            return context.window_manager.invoke_confirm(
                self, event, title="Start the lesson in a new project?", confirm_text="Start the lesson",
                message="This project has changes that are not saved: they are lost. Save it first to keep them.")
        return self.execute(context)


class FRESING_OT_learn_start(bpy.types.Operator):
    """Starts a lesson in a new project with the sample model (your open project is not changed: save it first).
    Show me: the app does each step while you watch. Build it yourself: you do each step where it glows"""

    bl_idname = "fresing.learn_start"
    bl_label = "Start the lesson"
    bl_options = {"INTERNAL"}

    lesson: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    mode: EnumProperty(items=_MODE_ITEMS, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        from . import lesson
        les = lesson.LESSONS.get(props.lesson) if props is not None else None
        if les is None:
            return "Lesson coming: this sample project gets its lesson with a later update. View shows it finished"
        if props.mode == "SHOW":
            return (f"Show me: a new project with the plain model, then the app does each of the {len(les.steps)} "
                    "steps itself – the button glows, a card beside the part says what happens, Next goes on")
        return (f"Build it yourself: a new project with the plain model; you do each of the {len(les.steps)} steps "
                "where it glows, the lesson goes on once the project shows it done. Do it for me does a step for you")

    def execute(self, context):
        from . import lesson
        if self.lesson not in lesson.LESSONS:
            return {"CANCELLED"}
        _open_later(self.lesson, self.mode)
        return {"FINISHED"}

    def invoke(self, context, event):
        if bpy.data.is_dirty:              # the lesson starts a new project: ask first (the independent tester, finding 1)
            return context.window_manager.invoke_confirm(
                self, event, title="Start the lesson in a new project?", confirm_text="Start the lesson",
                message="This project has changes that are not saved: they are lost. Save it first to keep them.")
        return self.execute(context)


class FRESING_OT_learn_view(bpy.types.Operator):
    """View: opens the Learning hub's finished project of this sample at its first stop (Go). When the Learning hub is not
    made yet, it is made first (in the background, a few minutes)"""

    bl_idname = "fresing.learn_view"
    bl_label = "View"
    bl_options = {"UNDO", "INTERNAL"}

    set: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        import os

        from . import ops_tour, tour
        if self.set not in tour.SETS:
            return {"CANCELLED"}
        path = tour.set_path(tour.default_folder(), ops_tour._version(), self.set)
        if not os.path.isfile(path):
            self.report({"INFO"}, "The Learning hub is made first (a few minutes): then press View again")
            return bpy.ops.fresing.tour_take("EXEC_DEFAULT")
        ops_tour.TEST["on"] = False               # a learner's hub: no OK / Problem / marks (B3 row 8)
        first = next((st for st in tour.STOPS if st.set == self.set), None)
        if first is not None:
            ops_tour._PENDING["stop"] = first.id
        if os.path.normcase(os.path.abspath(bpy.data.filepath or "")) == os.path.normcase(path) and first:
            ops_tour._PENDING.pop("stop", None)
            return bpy.ops.fresing.tour_go("EXEC_DEFAULT", stop=first.id)
        bpy.ops.wm.open_mainfile(filepath=path)
        return {"FINISHED"}

    def invoke(self, context, event):
        from . import tour
        # View opens another project: ask first (B3 row 1, lost work) – but not inside the hub itself, whose projects
        # are the app's own and only ever change by a click on a part (B4 row 27, the same rule as tour_open)
        if bpy.data.is_dirty and not tour.is_tour(context.scene):
            return context.window_manager.invoke_confirm(
                self, event, title="Open the sample project?", confirm_text="View",
                message="This project has changes that are not saved: they are lost. Save it first to keep them.")
        return self.execute(context)


class FRESING_OT_learn_project(bpy.types.Operator):
    """Opens a copy of one of the Fresing projects (they come with the Fresing assets pack) as a new project. The pack's
    own file is never opened or changed; save your open project first"""

    bl_idname = "fresing.learn_project"
    bl_label = "Open a copy"
    bl_options = {"INTERNAL"}

    project: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return ("Opens a copy of this Fresing project as a new file in Documents\\Fresing Render\\Learning projects (your "
                "open project is not changed: save it first). The copy is yours: change it and save it with Ctrl+S; "
                "opening a copy again makes another file")

    def execute(self, context):
        asset = next((a for a in learning.pack_projects() if a.id == self.project), None)
        if asset is None:
            self.report({"INFO"}, "This Fresing project is not available now (the Fresing assets pack is off or gone)")
            return {"CANCELLED"}
        path = learning.project_copy(asset)
        if not path:
            self.report({"WARNING"}, "The project could not be copied from the pack – it may be damaged")
            return {"CANCELLED"}
        _open_file_later(path)
        return {"FINISHED"}

    def invoke(self, context, event):
        if bpy.data.is_dirty:
            return context.window_manager.invoke_confirm(
                self, event, title="Open the project in a new project?", confirm_text="Open a copy",
                message="This project has changes that are not saved: they are lost. Save it first to keep them.")
        return self.execute(context)


def _open_file_later(path: str) -> None:
    """Open a file from a timer: the Learn window (a function window) closes first, as for a lesson."""
    def go():
        try:
            bpy.ops.wm.open_mainfile(filepath=path)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render (learning): could not open", path, "–", exc)
        return None
    bpy.app.timers.register(go, first_interval=0.2)


def teaches(set_id: str) -> str:
    """One line: what a learning set teaches (its lesson's line, else its stops' titles)."""
    from . import lesson, tour
    les = lesson.LESSONS.get(set_id)
    if les is not None:
        return les.teaches
    titles = [st.title for st in tour.STOPS if st.set == set_id]
    return ", ".join(titles[:3]) + (" …" if len(titles) > 3 else "")


class FRESING_OT_learn_lessons(bpy.types.Operator):
    """Learn the app on sample projects: View shows a finished one, Show me lets the app do each step while you
    watch, Build it yourself lets you do each step while the app points"""

    bl_idname = "fresing.learn_lessons"
    fr_form = "window"
    bl_label = "Learn"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=740, height=780, title="Learn", confirm=None, icon="HELP")

    def execute(self, context):
        CHOSEN["mode"] = ""
        return {"FINISHED"}

    def cancel(self, context):
        CHOSEN["mode"] = ""

    def draw(self, context):
        draw_lessons(self.layout)


CHOSEN = {"mode": ""}         # task 0260: the way chosen on the left panel's switch (its buttons show pressed)


def draw_lessons(layout) -> None:
    """The Learn window: the sets with a lesson first (three buttons), then every other set with View."""
    from . import lesson, tour
    chosen = CHOSEN["mode"]
    col = layout.column(align=True)
    for line in ("Three ways to learn on a sample project. View: the finished project (the Learning hub).",
                 "Show me: the app does each step while you watch. Build it yourself: you do each step, the app",
                 "points and goes on when it is done. Both start a new project: save your own work first."):
        row = col.row()
        row.active = False
        row.label(text=line)
    if offshore_now():                                 # task 0771: the offshore workspace's hub points at its part
        row = layout.row()
        row.label(text="Offshore & cable laying: the practice path's part Cable lay is yours – six lessons below",
                  icon="MOD_CURVE")
    draw_practice(layout, chosen)                      # task 0766: the path to take, in order
    # task 0304: Basics first (how the app works), then the sample projects' lessons, then one per workspace
    layout.separator()
    layout.label(text="Basics – how the app works, on the test crane", icon="HOME")
    box = layout.box()
    for les in lesson.in_chapter(lesson.BASICS):
        _lesson_row(box, les, les.set, chosen)
    layout.separator()
    layout.label(text="Sample projects", icon="LIGHT")
    box = layout.box()
    for set_id, ts in tour.SETS.items():
        les = lesson.LESSONS.get(set_id)
        if les is None:
            continue
        _lesson_row(box, les, set_id, chosen, title=ts.title)
    head, body = layout.panel("fr_learn_workspaces", default_closed=True)
    head.label(text=f"Workspaces – one short lesson each ({len(lesson.in_chapter(lesson.WORKSPACES))})",
               icon="PRESET")
    if body is not None:
        box = body.box()
        for les in lesson.in_chapter(lesson.WORKSPACES):
            _lesson_row(box, les, "", chosen)
    projects = learning.pack_projects()                # task 0363: not drawn without the pack
    if projects:
        from ..core import assets_small
        layout.separator()
        layout.label(text="Fresing projects – made by Fresing, they come with the Fresing assets pack", icon="ASSET_MANAGER")
        box = layout.box()
        for a in projects:
            row = box.row(align=True)
            split = row.split(factor=0.76, align=True)
            split.label(text=_clip(assets_small.title_of(a), 52), icon="FILE_BLEND")
            split.operator("fresing.learn_project", text="Open a copy", icon="FILE_FOLDER").project = a.id
    head, body = layout.panel("fr_learn_more", default_closed=True)
    head.label(text="More sample projects – View now; Show me and Build it yourself: lesson coming", icon="TIME")
    if body is not None:
        flow = body.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for set_id, ts in tour.SETS.items():
            if set_id in lesson.LESSONS or set_id == "basics":     # (Basics: its lessons are listed above)
                continue
            cell = flow.row(align=True).split(factor=0.76, align=True)
            cell.label(text=_clip(ts.title, 44))
            cell.operator("fresing.learn_view", text="View", icon="HIDE_OFF", depress=chosen == "VIEW").set = set_id


def offshore_now() -> bool:
    """Task 0771: the open project is in the Offshore & cable laying workspace (or one made from it)."""
    try:
        from . import workspaces
        w = workspaces.current(bpy.context.scene)
        return "offshore" in (w.key, w.based_on)
    except Exception:  # noqa: BLE001 - no scene, a broken own workspace: no line
        return False


def draw_practice(layout, chosen: str = "") -> None:
    """Task 0766: the practice path – the lessons to do in order (Build it yourself), the minutes each took a new user,
    a tick when done; then the sample projects only to look at."""
    from . import lesson, tour
    from ..core import practice
    folder = lesson.practice_dir()
    state = practice.read(folder) if folder else {"done": {}}
    path = [(lesson.LESSONS[lid], how, m, note) for lid, how, m, note in practice.PATH if lid in lesson.LESSONS]
    done = sum(practice.ticked(state, les.id) for les, *_ in path)
    layout.separator()
    left = practice.minutes_left(state)
    layout.label(text=f"Practice path – {done} of {len(path)} done" + (f", about {left} min left" if left else ""),
                 icon="SORTSIZE")
    box = layout.box()
    for n, (les, how, minutes, note) in enumerate(path, 1):
        part = practice.part_starting(les.id)
        if part:                                            # task 0771: "Cable lay" above its first lesson
            box.label(text=part, icon="MOD_CURVE")
        row = box.row(align=True)
        split = row.split(factor=0.62, align=True)
        tick = practice.ticked(state, les.id)
        split.label(text=_clip(f"{n}. {les.title} – about {minutes} min", 48),     # short: the note goes under it
                    icon="CHECKBOX_HLT" if tick else "CHECKBOX_DEHLT")
        op = split.operator("fresing.learn_start", text="Build it yourself" if not tick else "Again",
                            icon="TOOL_SETTINGS", depress=chosen == "BUILD")
        op.lesson, op.mode = les.id, how
        sub = box.row()
        sub.active = _light_ground()
        sub.label(text="      " + _clip(note, 70))
    looks = [(sid, what) for sid, what in practice.LOOK if sid in tour.SETS]
    if looks:
        row = box.row(align=True)
        row.label(text="Then look at:")
        for sid, what in looks:
            row.operator("fresing.learn_view", text=what.capitalize(), icon="HIDE_OFF").set = sid


def _light_ground() -> bool:
    """The theme's side panel is light (then a dimmed text on a box is too faint: it is drawn in full colour)."""
    try:
        from . import ui_colours
        return bool(ui_colours.ground().light)
    except Exception:  # noqa: BLE001 - no theme
        return False


def _lesson_row(box, les, view_set: str, chosen: str, title: str = "") -> None:
    """One lesson of the Learn window: its title, View (when it has a finished project: ``view_set``), Show me, Build
    it yourself, and under it what it teaches."""
    row = box.row(align=True)
    split = row.split(factor=0.42, align=True)
    split.label(text=_clip(f"{title or les.title} ({len(les.steps)} steps)", 44))
    right = split.row(align=True)
    view = right.row(align=True)
    view.enabled = bool(view_set)                      # a workspace lesson has no finished project to View
    view.operator("fresing.learn_view", text="View", icon="HIDE_OFF", depress=chosen == "VIEW").set = view_set
    op = right.operator("fresing.learn_start", text="Show me", icon="PLAY", depress=chosen == "SHOW")
    op.lesson, op.mode = les.id, "SHOW"
    op = right.operator("fresing.learn_start", text="Build it yourself", icon="TOOL_SETTINGS",
                        depress=chosen == "BUILD")
    op.lesson, op.mode = les.id, "BUILD"
    sub = box.row()
    sub.active = _light_ground()               # task 0709: grey on the box's grey was 3.9:1 in Fresing Light
    sub.label(text="      " + _clip(les.teaches, 96))


class FRESING_OT_learn_window(bpy.types.Operator):
    """Your learning list: the functions you wanted to learn, each with its guide section and its Learning hub stop.
    They are ticked by themselves when you use them on a few days. Counted and kept on this PC only"""

    bl_idname = "fresing.learn_window"
    fr_form = "window"
    bl_label = "My learning list"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        self._told = core.take_told(usage.state())            # said once
        learning.save()
        from . import form_window
        return form_window.open(self, context, width=640, height=480, title="My learning list", confirm=None,
                                icon="BOOKMARKS", extra={"_told": self._told})

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        draw_list(self.layout, getattr(self, "_told", []))


def draw_list(layout, told=()) -> None:
    s = usage.state()
    items = core.part(s)["list"]
    for fid in told:
        row = layout.row()
        row.label(text=core.say_learned(fid) + " – ticked off your list", icon="CHECKMARK")
    if not items:
        col = layout.column(align=True)
        for line in ("Nothing on your list yet.",
                     "Right-click any button > Add to my learning list, or use the question about an unused panel."):
            row = col.row()
            row.active = False
            row.label(text=line)
        return
    box = layout.box().column(align=True)
    for item in items:
        fid = item["id"]
        f = F.FUNCTIONS.get(fid)
        if f is None:
            continue
        row = box.row(align=True)
        split = row.split(factor=0.42, align=True)
        left = split.row(align=True)
        left.alignment = "LEFT"
        left.label(text=_clip(f.title, 34), icon="CHECKBOX_HLT" if item["done"] else "CHECKBOX_DEHLT")
        right = split.row(align=True)
        g = right.row(align=True)
        g.enabled = bool(f.guide)
        g.operator("fresing.learn_show", text="Guide").fid = fid
        t = right.row(align=True)
        t.enabled = bool(f.tour)
        op = t.operator("fresing.learn_show", text="Hub")
        op.fid, op.how = fid, "TOUR"
        lesson = right.row(align=True)
        lesson.enabled = bool(f.lesson)
        op = lesson.operator("fresing.learn_lesson", text="Show me")
        op.fid, op.mode = fid, "SHOW"
        op = lesson.operator("fresing.learn_lesson", text="Build")
        op.fid, op.mode = fid, "BUILD"
        right.operator("fresing.learn_done", text="Done" if not item["done"] else "Undo").fid = fid
        right.operator("fresing.learn_remove", text="", icon="X").fid = fid
        if item["auto"]:
            sub = box.row()
            sub.active = False
            sub.label(text="    ticked by itself: used on " + plural(core.part(s)["need_days"], "day"))


def _clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _redraw() -> None:
    from . import panels
    panels.redraw()


# ---------------------------------------------------------------------------
# right-click on any button
# ---------------------------------------------------------------------------

def button_function(context) -> str:
    """The function of the button under the mouse ('' = none)."""
    op = getattr(context, "button_operator", None)
    prop = getattr(context, "button_prop", None)
    idname = ""
    if op is not None:
        try:
            idname = learning.idname_of(op.bl_rna.identifier)
        except Exception:  # noqa: BLE001
            idname = ""
    ident = getattr(prop, "identifier", "") if prop is not None else ""
    if not idname.startswith("fresing.") and not ident:
        return ""
    fid = learning.function_of_button(idname if idname.startswith("fresing.") else "", ident)
    return fid if core.teachable(fid) else ""


def _draw_context(self, context):
    try:
        fid = button_function(context)
    except Exception:  # noqa: BLE001 - a menu never breaks over this
        return
    if not fid:
        return
    layout = self.layout
    layout.separator()
    on = core.find(usage.state(), fid) is not None
    row = layout.row()
    row.enabled = not on
    row.operator("fresing.learn_add", text="On my learning list" if on else "Add to my learning list",
                 icon="BOOKMARKS").fid = fid


def _draw_fresing_menu(layout) -> None:
    n = len(core.open_items(usage.state()))
    layout.operator("fresing.learn_window", text="My learning list…" + (f" ({n})" if n else ""), icon="BOOKMARKS")


CLASSES = (FRESING_OT_learn_show, FRESING_OT_learn_add, FRESING_OT_learn_add_new, FRESING_OT_learn_done,
           FRESING_OT_learn_remove, FRESING_OT_learn_next, FRESING_OT_learn_lesson, FRESING_OT_learn_window,
           FRESING_OT_learn_start, FRESING_OT_learn_view, FRESING_OT_learn_lessons, FRESING_OT_learn_project)


def register() -> None:
    menu = bpy.types.UI_MT_button_context_menu
    menu.remove(_draw_context)
    menu.append(_draw_context)


def unregister() -> None:
    bpy.types.UI_MT_button_context_menu.remove(_draw_context)
