"""The Multi-crane lift window's page and its buttons (task 0611; study 0573 picks 2, 4, 6, 7).

The page (``FRESING_PT_multi_page``, the toolbar region of the window's left 3D view – ``multi_window.is_page``) draws
``multi_window.SECTIONS`` in order: 1 Lift (New from the active load and the placed cranes), 2 Hooks (a crane per lift
point, Nearest crane), 3 The load's way (a recipe – Upend with a tailing crane / Tandem – or poses by hand: Go · Set ·
Remove, Add pose where the handle stands), 4 Limits (entered by the user; "Enter the offered limits" writes 75 % / 2°
with the user's name – never the app's), Propose · Check, 5 Events (folded: they are on the strip as chips too).
0609's problem sentences show under the rows. Every button that changes the project is one undo step (``UNDO``).

``FRMultiWindowFields`` (on the window manager: never saved, never undone) holds the recipe's numbers while they are
typed; Use the recipe writes them into the lift's draft (``FRMultiLift.draft``), which is saved.
"""

from __future__ import annotations

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import lifting_multi as MM
from ..core.words import plural
from . import lifting, lifting_multi as ML
from . import multi_window as MW

OFFER_LIMIT = 75.0           # pick 5: offered, never put in by itself
OFFER_PLUMB = 2.0            # pick 9


def _it(context):
    return MW.the_lift(context.scene)


# --------------------------------------------------------------------------------------------------------------------
# the window's own choices (window manager: never saved, never undone)

class FRMultiWindowFields(bpy.types.PropertyGroup):
    recipe: EnumProperty(name="Recipe", items=[(k, t, d) for k, t, d in MW.RECIPES], default="TANDEM",
                         description="How the load goes: a recipe fills the poses below (you may touch them up "
                                     "after), or move the handle and add the poses yourself")
    main: StringProperty(name="Main crane", description="Upending: the crane on the load's top lift points (it keeps "
                                                        "the load)")
    tail: StringProperty(name="Tailing crane", description="Upending: the crane on the load's foot; it lets go when the "
                                                           "load hangs upright")
    lift_off: FloatProperty(name="Lift off", default=0.5, min=0.0, soft_max=5.0, unit="LENGTH",
                            description="Upending: how far the load is lifted straight up first, before it turns")
    move: FloatProperty(name="Top moves", default=0.0, soft_min=-20.0, soft_max=20.0, unit="LENGTH",
                        description="Upending: how far the top lift points travel along the load in plan while it "
                                    "turns upright")
    set_down: FloatProperty(name="Set down", default=0.0, min=0.0, soft_max=10.0, unit="LENGTH",
                            description="How far the load comes down at the end (0: it stays up)")
    lift_by: FloatProperty(name="Lift by", default=1.0, min=0.0, soft_max=20.0, unit="LENGTH",
                           description="Tandem: how far the load goes straight up first")
    dx: FloatProperty(name="Travel x", default=0.0, soft_min=-50.0, soft_max=50.0, unit="LENGTH",
                      description="Tandem: how far the load travels level along x")
    dy: FloatProperty(name="Travel y", default=3.0, soft_min=-50.0, soft_max=50.0, unit="LENGTH",
                      description="Tandem: how far the load travels level along y")
    turn: FloatProperty(name="Turn", default=0.0, soft_min=-180.0, soft_max=180.0,
                        description="Tandem: how far the load turns about the upright line through its centre of "
                                    "gravity while it travels, in degrees")


def fields(context):
    return context.window_manager.fresing_multi_window


def fields_from_draft(context, it) -> None:
    """The page's recipe fields show the draft's numbers (a reopen, another lift)."""
    d = MW.draft(it)
    f = fields(context)
    if d["recipe"] in {k for k, _t, _d in MW.RECIPES} and f.recipe != d["recipe"]:
        f.recipe = d["recipe"]
    for k, v in d["args"].items():
        if hasattr(f, k) and v is not None:
            try:
                if getattr(f, k) != v:
                    setattr(f, k, v)
            except (TypeError, ValueError):
                pass


# --------------------------------------------------------------------------------------------------------------------
# operators

class FRESING_OT_multi_window(bpy.types.Operator):
    """Opens the Multi-crane lift window: hook each crane to the load, give the load its way (a recipe, or poses you
    move with the handle), Propose, then drag the lift's slider along the strip and see each crane's share"""

    bl_idname = "fresing.multi_window"
    bl_label = "Multi-crane lift…"
    bl_options = {"REGISTER", "UNDO"}
    lift: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    load: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        sc = context.scene
        it = ML.find(sc, self.lift) if self.lift else None
        load = self.load
        if it is None and not load:
            ld = lifting.active_load(sc)
            it = ML.of_load(sc, ld) if ld is not None else None
            load = ld.name if ld is not None and it is None else ""
        if it is None and load:
            it = ML.of_load(sc, load)
        why = MW.open_window(context, it, load)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        it = MW.the_lift(sc)
        if it is not None and ML._load(sc, it) is not None:
            MW.ghost(sc, it)                                       # the pose handle (this button's undo step)
            fields_from_draft(context, it)
        return {"FINISHED"}


def auto_holds(scene, it) -> int:
    """Each lift point of the load to the nearest crane (by its place in plan) – the user changes any of them."""
    from . import lifting_rig as RG
    load = ML._load(scene, it)
    cranes = []
    for r in it.cranes:
        c = ML._crane(scene, r.crane)
        if c is not None and c.root is not None:
            cranes.append((r.crane, np.array(c.root.matrix_world.translation)[:2]))
    if load is None or not cranes:
        return 0
    n = 0
    for p in load.points:
        w = np.asarray(RG.point_world(p), float)[:2]
        k = min(cranes, key=lambda c: float(np.linalg.norm(c[1] - w)))[0]
        ML.hold(it, p.name, k)
        n += 1
    return n


class FRESING_OT_multi_new(bpy.types.Operator):
    """Makes a multi-crane lift of the load on the placed cranes (2 or 3; a fourth is refused) and gives each lift point
    to the crane nearest to it"""

    bl_idname = "fresing.multi_new"
    bl_label = "New multi-crane lift"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sc = context.scene
        name = MW.W["load"]
        ld = next((x for x in lifting.plan(sc).loads if x.name == name), None) if name else None
        ld = ld or lifting.active_load(sc)
        cranes = list(lifting.plan(sc).cranes)
        try:
            if ld is None:
                raise ValueError("Make the load first: 8 Lifting plan > Load.")
            if len(cranes) < 2:
                raise ValueError("A multi-crane lift needs two or three cranes: place them under 8 Lifting plan > "
                                 f"Equipment ({plural(len(cranes), 'crane')} placed now).")
            if not len(ld.points):
                raise ValueError(f"{ld.name} has no lift points yet: add them under 8 Lifting plan > Rigging.")
            it = ML.add(sc, ld, cranes)
        except (ValueError, MM.LiftError) as e:
            MW.say(str(e), True)
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        MW.show(it)
        auto_holds(sc, it)
        MW.ghost(sc, it)
        MW.say(f"“{it.name}”: {plural(len(it.cranes), 'crane')}, each lift point on its nearest crane. Now the "
               "load's way.")
        return {"FINISHED"}


class FRESING_OT_multi_holds_auto(bpy.types.Operator):
    """Gives each lift point of the load to the crane nearest to it; change any of them in the list"""

    bl_idname = "fresing.multi_holds_auto"
    bl_label = "Nearest crane"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _it(context) is not None

    def execute(self, context):
        it = _it(context)
        n = auto_holds(context.scene, it)
        MW.say(f"{plural(n, 'lift point')} on the nearest crane.")
        return {"FINISHED"}


class FRESING_OT_multi_hold(bpy.types.Operator):
    """This crane's hook holds this lift point"""

    bl_idname = "fresing.multi_hold"
    bl_label = "Hold"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}
    point: StringProperty(options={"HIDDEN"})
    crane: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        it = _it(context)
        if it is None or self.crane not in {r.crane for r in it.cranes}:
            return {"CANCELLED"}
        ML.hold(it, self.point, self.crane)
        return {"FINISHED"}


class FRESING_OT_multi_role(bpy.types.Operator):
    """Upending: makes this crane the main crane (it keeps the load) or the tailing crane (it lets go when the load
    hangs upright)"""

    bl_idname = "fresing.multi_role"
    bl_label = "Crane's role"
    bl_options = {"INTERNAL"}                      # the window's own fields: nothing of the project changes
    role: StringProperty(options={"HIDDEN"})
    crane: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        f = fields(context)
        it = _it(context)
        names = [r.crane for r in it.cranes] if it is not None else []
        other = "tail" if self.role == "main" else "main"
        setattr(f, self.role, self.crane)
        if getattr(f, other) == self.crane:          # the two roles stay two different cranes
            setattr(f, other, next((c for c in names if c != self.crane), ""))
        MW.redraw()
        return {"FINISHED"}


class FRESING_OT_multi_recipe(bpy.types.Operator):
    """Fills the load's poses from the recipe and its numbers above; the handle goes to the last pose. Touch any pose up
    after: move the handle, then Set on its row"""

    bl_idname = "fresing.multi_recipe"
    bl_label = "Use the recipe"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _it(context) is not None

    def execute(self, context):
        sc, it = context.scene, _it(context)
        f = fields(context)
        try:
            if f.recipe == "UPEND":
                poses = MW.use_recipe(sc, it, "UPEND", main=f.main or None, tail=f.tail or None,
                                      lift_off=f.lift_off, move=f.move, set_down=f.set_down)
            else:
                poses = MW.use_recipe(sc, it, "TANDEM", lift_by=f.lift_by, dx=f.dx, dy=f.dy, turn=f.turn,
                                      set_down=f.set_down if f.set_down > 0 else None)
        except MM.LiftError as e:
            MW.say(str(e), True)
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        last = next((p for p in reversed(poses) if p.matrix is not None), None)
        if last is not None:
            MW.ghost_to(sc, it, np.asarray(last.matrix, float))
        shown = [p.name for p in poses if not p.via]
        MW.say(f"{plural(len(shown), 'pose')}: {', '.join(shown)}. Propose works the cranes' motions out.")
        return {"FINISHED"}


class FRESING_OT_multi_pose(bpy.types.Operator):
    """Add: keeps where the pose handle stands as the load's next pose. Go: puts the handle on this pose. Set: this
    pose becomes where the handle stands. Remove: takes the pose out"""

    bl_idname = "fresing.multi_pose"
    bl_label = "Pose"
    bl_options = {"REGISTER", "UNDO"}

    what: EnumProperty(items=[("ADD", "Add", "Keep where the handle stands as the next pose"),
                              ("GO", "Go", "Put the handle on this pose"),
                              ("SET", "Set", "This pose becomes where the handle stands"),
                              ("REMOVE", "Remove", "Take this pose out")])
    index: IntProperty(default=-1)

    @classmethod
    def description(cls, context, props):
        return {"ADD": "Keeps where the pose handle stands as the load's next pose (move the handle in the lift's "
                       "view with its arrows, G or R first)",
                "GO": "Puts the pose handle on this pose: the ghost of the load shows it",
                "SET": "This pose becomes where the pose handle stands now",
                "REMOVE": "Takes this pose out of the load's way"}.get(props.what, cls.__doc__)

    @classmethod
    def poll(cls, context):
        return _it(context) is not None

    def execute(self, context):
        sc, it = context.scene, _it(context)
        try:
            return self._run(sc, it)
        except MM.LiftError as e:                     # the load or a crane gone: say it, never a traceback
            MW.say(str(e), True)
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}

    def _run(self, sc, it):
        n = len(MW.draft_poses(it))
        if self.what != "ADD" and not 0 <= self.index < n:
            return {"CANCELLED"}
        if self.what == "ADD":
            i = MW.add_pose(sc, it)
            MW.say(f"{MW.draft_poses(it)[i].name} kept: {MW.pose_words(MW.draft_poses(it)[i])}.")
        elif self.what == "GO":
            MW.go_pose(sc, it, self.index)
        elif self.what == "SET":
            MW.set_pose(sc, it, self.index)
        else:
            MW.remove_pose(it, self.index)
        return {"FINISHED"}


class FRESING_OT_multi_offer(bpy.types.Operator):
    """Puts the offered limits in – 75 % of each crane's chart in the tandem lift and 2° off plumb – with your name as
    who entered them, where none is entered yet. The app never decides a limit: change them to what your lift plan
    says"""

    bl_idname = "fresing.multi_offer"
    fr_form = "popup"                 # one short field (a name) over the window it was pressed in
    bl_label = "Enter the offered limits"
    bl_options = {"REGISTER", "UNDO"}

    by: StringProperty(name="Entered by", default="",
                       description="Your name: it is printed beside the limits on the plan sheets")

    @classmethod
    def poll(cls, context):
        return _it(context) is not None

    def invoke(self, context, event):
        it = _it(context)
        self.by = next((r.limit_by for r in it.cranes if r.limit_by), "") or it.plumb_by
        return context.window_manager.invoke_props_dialog(self, title="Enter the offered limits",
                                                          confirm_text="Enter")

    def execute(self, context):
        it = _it(context)
        by = self.by.strip()
        if not by:
            MW.say("Type your name: a limit is entered by someone, never by the app.", True)
            self.report({"ERROR"}, "Type your name: a limit is entered by someone, never by the app.")
            return {"CANCELLED"}
        for r in it.cranes:
            if r.limit <= 0:
                r.limit, r.limit_by = OFFER_LIMIT, by
        if it.plumb_limit <= 0:
            it.plumb_limit, it.plumb_by = OFFER_PLUMB, by
        MW.say(f"Limits entered by {by}: change any of them to what your lift plan says.")
        return {"FINISHED"}


class FRESING_OT_multi_window_propose(bpy.types.Operator):
    """Works out each crane's lead motions and the lift's slider from the load's way above (one undo step)"""

    bl_idname = "fresing.multi_window_propose"
    bl_label = "Propose"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _it(context) is not None

    def execute(self, context):
        import time
        sc, it = context.scene, _it(context)
        t0 = time.perf_counter()
        try:
            pr = MW.propose(sc, it)
        except (MM.LiftError, ValueError) as e:
            MW.say(str(e), True)
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        MW.W["propose_s"] = time.perf_counter() - t0
        try:
            ML.check(sc, it)                       # the events and the band: the strip shows them at once
        except MM.LiftError:
            pass
        words = list(pr.problems) + list(pr.notes)
        MW.say(words[0] if words else "Proposed: drag Now along the strip to try it.", bool(pr.problems))
        return {"FINISHED"}


class FRESING_OT_multi_window_check(bpy.types.Operator):
    """Checks the lift along its whole slider: the events (lift-off, hand-overs, slack ropes) and where a few cm of
    hook move tonnes – shown on the strip and in Events below"""

    bl_idname = "fresing.multi_window_check"
    bl_label = "Check"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        it = _it(context)
        return it is not None and bool(it.made)

    def execute(self, context):
        sc, it = context.scene, _it(context)
        try:
            ck = ML.check(sc, it)
        except MM.LiftError as e:
            MW.say(str(e), True)
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        words = list(ck.problems) + list(ck.notes)
        from . import gear_rating                   # task 0833a: what the check leaves out is said with it
        MW.say(words[0] if words else f"Checked: {plural(len(ck.events), 'event')}. {gear_rating.SEVERAL_PLAN}",
               bool(ck.problems))
        return {"FINISHED"}


class FRESING_OT_multi_go(bpy.types.Operator):
    """Puts the lift's slider at this moment: the cranes and the load go there"""

    bl_idname = "fresing.multi_go"
    bl_label = "Go"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}
    at: FloatProperty()

    def execute(self, context):
        it = _it(context)
        if it is None:
            return {"CANCELLED"}
        MW.set_now(context.scene, it, self.at)
        MW.redraw()
        return {"FINISHED"}


class FRESING_OT_multi_event_name(bpy.types.Operator):
    """Your name for this moment of the lift: the slider's stop, the strip and the plan sheets use it"""

    bl_idname = "fresing.multi_event_name"
    fr_form = "popup"                 # one short field (a name) over the window it was pressed in
    bl_label = "Rename"
    bl_options = {"REGISTER", "UNDO"}
    event: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    name: StringProperty(name="Name", description="Your name for this moment of the lift")

    def invoke(self, context, event):
        it = _it(context)
        e = next((x for x in it.events if x.event == self.event), None) if it is not None else None
        if e is None:
            return {"CANCELLED"}
        self.name = e.name
        return context.window_manager.invoke_props_dialog(self, title="Rename the event", confirm_text="Rename")

    def execute(self, context):
        it = _it(context)
        name = self.name.strip()
        if it is None or not name:
            return {"CANCELLED"}
        try:
            ML.rename_event(context.scene, it, self.event, name)
        except KeyError:
            return {"CANCELLED"}
        MW.redraw()
        return {"FINISHED"}


class FRESING_OT_multi_window_close(bpy.types.Operator):
    """Closes the Multi-crane lift window: the lift stays in the project (its slider is in the Lead motions drop-down),
    the pose handle goes"""

    bl_idname = "fresing.multi_window_close"
    bl_label = "Close"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        it = _it(context)
        if it is not None:
            MW.remove_ghost(context.scene, it)
        bpy.app.timers.register(MW.close, first_interval=0.05)    # its own step (CLAUDE.md 8: closing a window)
        return {"FINISHED"}


# --------------------------------------------------------------------------------------------------------------------
# the page

def _title(layout, n: int, text: str, icon: str) -> None:
    row = layout.row()
    row.label(text=f"{n}  {text}", icon=icon)


def _problems(layout, context, words) -> None:
    from .ui import wrap
    for w in words:
        wrap(layout, context, w, icon="ERROR", alert=True)


STRAIGHT = "In the film the load hangs straight: it does not swing on more than one crane."      # task 0803b


def draw_lift(layout, context, it, n) -> None:
    from .ui import hint, missing
    sc = context.scene
    _title(layout, n, "Lift", "CON_TRACKTO")
    if it is None:
        name = MW.W["load"] or getattr(lifting.active_load(sc), "name", "")
        missing(layout, context, f"No multi-crane lift of {name or 'the load'} yet.", "fresing.multi_new",
                "New multi-crane lift", op_icon="ADD")
        return
    box = layout.box().column(align=True)
    box.label(text=f"{it.name} · {it.load}", icon="CUBE")
    for r in it.cranes:
        box.label(text=r.crane, icon="OUTLINER_OB_ARMATURE")
    hint(box, context, STRAIGHT, inset=20)
    _problems(layout, context, [w for w in (MW.shared_words(sc, it),) if w])


def draw_hooks(layout, context, it, n) -> None:
    _title(layout, n, "Hooks: which crane holds which lift point", "EMPTY_SINGLE_ARROW")
    if it is None:
        return
    box = layout.box().column(align=True)
    names = [r.crane for r in it.cranes]
    held = {h.point: h.crane for h in it.holds}
    load = ML._load(context.scene, it)
    points = [p.name for p in load.points] if load is not None else list(held)
    for pt in points:
        split = box.split(factor=0.3, align=True)
        split.label(text=pt)
        row = split.row(align=True)
        for c in names:
            o = row.operator("fresing.multi_hold", text=c, depress=held.get(pt) == c)
            o.point, o.crane = pt, c
    if not points:
        box.label(text="The load has no lift points: add them under Rigging", icon="INFO")
    box.operator("fresing.multi_holds_auto", icon="SNAP_ON")


def draw_way(layout, context, it, n) -> None:
    _title(layout, n, "The load's way", "CURVE_PATH")
    if it is None:
        return
    box = layout.box().column()
    f = fields(context)
    box.prop(f, "recipe", text="")
    if f.recipe == "UPEND":
        names = [r.crane for r in it.cranes]
        for role, title, now in (("main", "Main crane", f.main or names[0]),
                                 ("tail", "Tailing crane", f.tail or next((c for c in names if c != (f.main or
                                                                                                  names[0])), ""))):
            split = box.split(factor=0.3, align=True)
            split.label(text=title)
            row = split.row(align=True)
            for c in names:
                o = row.operator("fresing.multi_role", text=c, depress=now == c)
                o.role, o.crane = role, c
        row = box.row(align=True)
        row.prop(f, "lift_off")
        row.prop(f, "move")
        box.prop(f, "set_down")
    elif f.recipe == "TANDEM":
        row = box.row(align=True)
        row.prop(f, "lift_by")
        row.prop(f, "turn")
        row = box.row(align=True)
        row.prop(f, "dx")
        row.prop(f, "dy")
        box.prop(f, "set_down")
    if f.recipe != "HAND":
        box.operator("fresing.multi_recipe", icon="IMPORT")
    col = box.column(align=True)
    for i, p in MW.shown_poses(it):
        row = col.row(align=True)
        row.label(text=p.name)
        o = row.operator("fresing.multi_pose", text="", icon="RESTRICT_SELECT_OFF")
        o.what, o.index = "GO", i
        o = row.operator("fresing.multi_pose", text="", icon="FILE_REFRESH")
        o.what, o.index = "SET", i
        o = row.operator("fresing.multi_pose", text="", icon="X")
        o.what, o.index = "REMOVE", i
        sub = col.row()
        sub.active = False
        sub.label(text="   " + MW.pose_words(p))
    o = box.operator("fresing.multi_pose", text="Add pose: where the handle stands", icon="ADD")
    o.what = "ADD"


def draw_limits(layout, context, it, n) -> None:
    _title(layout, n, "Limits (entered by you, never by the app)", "CHECKMARK")
    if it is None:
        return
    box = layout.box().column(align=True)
    for r in it.cranes:
        row = box.row(align=True)
        row.label(text=r.crane)
        row.prop(r, "limit", text="Tandem %")
        row.prop(r, "limit_by", text="", placeholder="entered by")
    row = box.row(align=True)
    row.prop(it, "plumb_limit")
    row.prop(it, "plumb_by", text="", placeholder="entered by")
    row = box.row(align=True)
    row.prop(it, "apart_m")
    row.prop(it, "apart_by", text="", placeholder="entered by")
    box.operator("fresing.multi_offer", icon="PASTEDOWN")


def draw_go(layout, context, it, n) -> None:
    from .ui import big_row, gap
    if it is None:
        return
    gap(layout)
    row = big_row(layout)
    row.operator("fresing.multi_window_propose", icon="PLAY")
    row.operator("fresing.multi_window_check", icon="VIEWZOOM")
    from . import ui_lifting_multi as UM
    words, _fp, _fresh = UM.seen(context.scene, it)          # what Propose / Check / the timer kept: no work here
    from . import lifting_multi_sea                          # task 0858f
    text, bad = lifting_multi_sea.line(context.scene, it)
    if text and text + "." not in words:
        from .ui import wrap
        wrap(layout, context, text + ".", icon="ERROR" if bad else "MOD_OCEAN", alert=bad)
    _problems(layout, context, words)


def draw_events(layout, context, it, n) -> None:
    from .ui import fold
    if it is None:
        return
    ev = MW.events_of(it)
    body = fold(layout, "fr_multi_events", f"{n}  Events", icon="MARKER_HLT", closed=True,
                state=plural(len(ev), "event") if ev else "Check finds them")
    if body is None:
        return
    col = body.column(align=True)
    for at, name, eid in ev:
        row = col.row(align=True)
        row.operator("fresing.multi_go", text=f"{at:.0f} %").at = at
        row.label(text=name)
        if eid:
            row.operator("fresing.multi_event_name", text="", icon="GREASEPENCIL").event = eid
    if not ev:
        col.label(text="Press Check to find them")


DRAW = {"lift": draw_lift, "hooks": draw_hooks, "way": draw_way, "limits": draw_limits, "go": draw_go,
        "events": draw_events}


class FRESING_PT_multi_page(bpy.types.Panel):
    """The Multi-crane lift window's page: the lift, its hooks, the load's way, the limits, Propose / Check, events"""

    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Multi-crane lift"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return MW.is_page(context)

    def draw(self, context):
        import time
        from .ui import gap, wrap
        t0 = time.perf_counter()
        lay = self.layout
        it = MW.the_lift(context.scene)
        n = 0
        for key, _title_, _icon in MW.SECTIONS:
            fn = DRAW.get(key)
            if fn is None:
                continue
            if key != "go":
                n += 1
                if n > 1:
                    gap(lay)
            fn(lay, context, it, n)
            if it is None and key == "lift":
                break
        if MW.W["said"]:
            gap(lay)
            wrap(lay, context, MW.W["said"], icon="ERROR" if MW.W["said_bad"] else "INFO", alert=MW.W["said_bad"])
        gap(lay)
        lay.operator("fresing.multi_window_close", icon="X")
        MW.W["page_ms"].append((time.perf_counter() - t0) * 1000.0)
        del MW.W["page_ms"][:-50]


CLASSES = (FRMultiWindowFields, FRESING_OT_multi_window, FRESING_OT_multi_new, FRESING_OT_multi_holds_auto,
           FRESING_OT_multi_hold, FRESING_OT_multi_role, FRESING_OT_multi_recipe, FRESING_OT_multi_pose, FRESING_OT_multi_offer, FRESING_OT_multi_window_propose,
           FRESING_OT_multi_window_check, FRESING_OT_multi_go, FRESING_OT_multi_event_name,
           FRESING_OT_multi_window_close, FRESING_PT_multi_page)
