"""Buttons of 4 Motion > Cable run (task 0879b): the line, the machine, the digging part, the sections, mending a tight place, the film's
pieces. The work is ``cable_run.py``'s, the line in the view ``run_dots.py``'s."""

from __future__ import annotations

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty

from ..core import units_text as ut
from ..core.words import plural
from . import cable_run as R
from . import drive as DR
from . import drive_view as V
from . import hover, run_dots
from . import ops_drive as OD

WORDS = "Click along the line, from the sea inland or the other way · Enter ends it · Backspace: back · Esc stops"


def _poll(cls, context, need: bool = True) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None or context.mode != "OBJECT":
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    if need and not R.there(context.scene):
        cls.poll_message_set("Draw the line first")
        return False
    return True


class _Do:
    """What the short buttons share: words of the work are said, nothing half done stays."""
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        try:
            said = self.do(context, context.scene)
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if said:
            self.report({"INFO"}, said)
        V.redraw()
        return {"FINISHED"}


class FRESING_OT_run_draw(bpy.types.Operator):
    """Draws the line of the whole run: click along the ground, Enter ends it. The selected machine lays along it. The ground under
    the line says by itself what is water, beach, dunes and grass"""

    bl_idname = "fresing.run_draw"
    bl_label = "Draw the line"
    bl_options = {"UNDO"}

    more: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Go on at the end of the line that is there")

    @classmethod
    def description(cls, context, properties):
        if properties.more:
            return "Goes on at the end of the line: click along the ground, Enter ends it"
        return " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=False)

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        scene = context.scene
        ob, why = (R.machine_of(scene), "") if self.more else OD.thing_from_selection(context)
        if ob is None:                                            # nothing selected: the machine it has
            ob = R.machine_of(scene)
        if ob is None:
            self.report({"WARNING"}, why or "Select the machine first")
            return {"CANCELLED"}
        if self.more and not R.there(scene):
            self.report({"WARNING"}, "Draw the line first")
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.run_draw("INVOKE_DEFAULT", True, more=self.more)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        try:
            self.tool = OD.Tool(context, area, region, ob)
            if self.more:
                ln = run_dots.line_of(scene)
                if ln is None:
                    raise ValueError("The line cannot be shown: draw it again")
                self.tool.start = tuple(float(v) for v in ln.way[-1])
            self.tool.from_here = self.more
            self.tool.name = "Cable run"
            self.tool.show()
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        V._forget()
        V.STATE["tool"] = self.tool
        hover.watch(self)
        self._said(context, WORDS + ("" if self.more else " · S: start where the machine stands"))
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    _said = OD.FRESING_OT_drive_draw._said
    _end = OD.FRESING_OT_drive_draw._end
    cancel = OD.FRESING_OT_drive_draw.cancel
    modal = OD.FRESING_OT_drive_draw.modal

    def _event(self, context, event, asked):
        if event.value == "PRESS" and (event.type == "C" or event.type == "S" and self.more):
            return {"RUNNING_MODAL"}                               # (a run is no loop)
        return OD.FRESING_OT_drive_draw._event(self, context, event, asked)

    def _done(self, context, _loop):
        tl, scene = self.tool, context.scene
        P = np.asarray(tl.points(), float)
        try:
            if self.more:
                q = R.read(scene)
                R.put(scene, np.concatenate([q["points"], P[1:, :2]]), [*q["own"], *[True] * (len(P) - 1)], q["marks"], q["back"], q["z"])
                R.apply(scene, was=q)
            else:
                R.start(scene, tl.ob, P[:, :2], float(P[0, 2]))
        except RuntimeError as exc:
            raise ValueError(str(exc)) from None
        from . import panels
        panels.open_to("FRESING_PT_cable_run")
        w = R.worked(scene)
        n = len(R.settings(scene).sections)
        self.report({"INFO"}, f"Cable run: {ut.m(float(w.s[-1]), 0) if w.s is not None else ''}, {plural(n, 'section')}")
        return self._end(context, {"FINISHED"})


class FRESING_OT_run_machine(_Do, bpy.types.Operator):
    """The machine that is selected lays along this line"""

    bl_idname = "fresing.run_machine"
    bl_label = "Use selected"

    def do(self, context, scene):
        ob, why = OD.thing_from_selection(context)
        if ob is None:
            raise ValueError(why)
        R.start_with(scene, ob)
        return f"{DR.shown_name(ob)} lays along the line"


class FRESING_OT_run_digs(_Do, bpy.types.Operator):
    """The part you clicked digs the slot. For a chain pick the arm that carries the wheels. It is ticked in 4 Motion > Live ground with Digs a narrow slot, and the machine's tracks with
    Presses the ground"""

    bl_idname = "fresing.run_digs"
    bl_label = "This part digs"

    def do(self, context, scene):
        from . import ops_soil, soil
        obs = ops_soil.picked(context)
        if len(obs) != 1:
            raise ValueError("Click the one part that digs the slot")
        R.digs(scene, obs[0])
        R.apply(scene)
        return f"{soil.shown_name(obs[0])} digs the slot"


class FRESING_OT_run_check(_Do, bpy.types.Operator):
    """Checks bends, slot width, crossings and uncut stretches on the line without building the film or moving soil"""
    bl_idname = "fresing.run_check"
    bl_label = "Check bends"
    bl_options = {"UNDO", "INTERNAL"}  # reading a saved terrain can restore its tile nodes

    def do(self, context, scene):
        w = R.worked(scene)
        if w.run is None:
            raise ValueError(w.why)
        if w.run.faults:
            raise ValueError(w.run.faults[0].words)
        missing = next((g for g in w.run.gaps if g.slot > 0), None)
        if missing is not None:
            return missing.words + " Move the lift or cut the red stretch separately."
        return w.run.gaps[0].words if w.run.gaps else "Everything goes through"


class FRESING_OT_run_sections(_Do, bpy.types.Operator):
    """Reads the sections from the ground under the line again: your own starts and kinds go, depths and speeds stay with their kind of
    ground"""

    bl_idname = "fresing.run_sections"
    bl_label = "Read from the ground"

    def do(self, context, scene):
        R.settings(scene)["own_sections"] = False
        R.apply(scene)
        return f"{plural(len(R.settings(scene).sections), 'section')} along the line"


class FRESING_OT_run_mend(_Do, bpy.types.Operator):
    """Mends the place that is too tight"""

    bl_idname = "fresing.run_mend"
    bl_label = "Mend a tight place"

    how: EnumProperty(name="How", items=[("round", "Round it", "Makes the bend wider until the tool, the cables and the machine go through"),
                                         ("lift", "Lift, turn, lower", "The tool comes up there, the machine turns on the spot, the tool goes "
                                                                       "down again")], options={"SKIP_SAVE"}, description="How it is mended")
    every: BoolProperty(name="Every place", options={"SKIP_SAVE"}, description="Every place that is too tight, not only the first one")

    @classmethod
    def description(cls, context, properties):
        if properties.how == "lift":
            return ("The tool comes up at this place, the machine turns on the spot and the tool goes down again. A piece of slot is missing "
                    "there and the cables lie open over it")
        return ("Makes the bend at this place wider until the tool, the cables and the machine go through. Where it can, the line "
                "still goes through your own points; where it cannot, they give way")

    def do(self, context, scene):
        f = tight(scene)
        if f is None:
            raise ValueError("Nothing is too tight")
        got = R.mend(scene, self.how, None if self.every else f.s)
        if not got.done:
            raise ValueError(got.left[0] if got.left else f"It could not be mended. {f.words}")
        return got.done[0] + (f" {got.done[-1]}" if "gave way" in got.done[-1] else "") + (f" · {got.left[0]}" if got.left else "")


class FRESING_OT_run_here(bpy.types.Operator):
    """Changes the line of the cable run at the place that was clicked with the right mouse button"""

    bl_idname = "fresing.run_here"
    bl_label = "Change the line here"
    bl_options = set()                       # no UNDO: ``drive_view.edit`` pushes the step

    what: EnumProperty(name="What", options={"SKIP_SAVE"}, description="What happens at this place", items=[
        ("TURN", "Turn on the spot here", "The tool comes up, the machine turns on the spot, the tool goes down again"),
        ("GO", "Drive through", "No turn on the spot here: the line is one bend"),
        ("SECTION", "New section from here", "From here on another depth, speed or kind of ground"),
        ("DELETE", "Delete it", "Takes this dot away")])

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    @classmethod
    def description(cls, context, properties):
        return {"TURN": "The tool comes up here, the machine turns on the spot and the tool goes down again",
                "GO": "No turn on the spot here: the line goes through in one bend",
                "SECTION": "From here on you can set another depth, speed or kind of ground",
                "DELETE": "Takes this dot away"}[properties.what]

    def execute(self, context):
        at, V.STATE["menu"] = V.STATE["menu"], None
        if at is None or at[0] is not run_dots.SOURCE:
            self.report({"WARNING"}, "Right-click the cable run's line in the view first")
            return {"CANCELLED"}
        src, line, dot, row = at
        what = self.what
        new = []

        def change(w):
            if what in ("TURN", "GO"):
                new.append(w.mark(dot, row, what == "TURN"))
            elif what == "SECTION":
                new.append(w.cut(row))
            else:
                w.delete(dot)
        if not V.edit(context, src, line, change):
            self.report({"WARNING"}, V.STATE["said"])
            return {"CANCELLED"}
        src.pick(context, line, new[0] if new else None)
        return {"FINISHED"}


class FRESING_OT_run_piece(_Do, bpy.types.Operator):
    """Changes the list of the film's pieces"""

    bl_idname = "fresing.run_piece"
    bl_label = "Pieces of the film"

    what: EnumProperty(name="What", options={"SKIP_SAVE"}, description="What happens to the list", items=[
        ("ADD", "Add", "One more piece after the chosen one"), ("REMOVE", "Remove", "Takes the chosen piece out of the film"),
        ("AGAIN", "Choose them again", "The app chooses the pieces from the line again")])

    @classmethod
    def description(cls, context, properties):
        return {"ADD": "Adds a piece after the chosen one, in the stretch the film does not show yet",
                "REMOVE": "Takes the chosen piece out of the film. That stretch is dug and laid all the same, it is only not shown",
                "AGAIN": "The app chooses the pieces again: the start, every change of the ground, every turn, the end"}[properties.what]

    def do(self, context, scene):
        s = R.settings(scene)
        w = R.worked(scene)
        if w.run is None:
            raise ValueError(w.why)
        if self.what == "AGAIN":
            R.make_takes(scene, w, again=True)
        elif self.what == "REMOVE":
            if len(s.takes) < 2:
                raise ValueError("The film needs one piece")
            s.takes.remove(s.takes_index)
            s["takes_index"] = max(0, min(s.takes_index, len(s.takes) - 1))
        else:
            i = s.takes_index
            a = s.takes[i].end if len(s.takes) else 0.0
            b = s.takes[i + 1].start if i + 1 < len(s.takes) else w.run.length
            if b - a < 1.0:
                raise ValueError("The next piece starts right after this one: no room between them" if i + 1 < len(s.takes) else
                                 "This piece ends where the line ends: choose another one, the new piece comes after it")
            r = s.takes.add()
            mid, half = 0.5 * (a + b), min(0.5 * (b - a), 6.0)
            r["start"], r["end"], r["seconds"] = round(mid - half, 1), round(mid + half, 1), 6.0
            s.takes.move(len(s.takes) - 1, i + 1)
            s["takes_index"] = i + 1
        if self.what != "AGAIN":
            s["own_takes"] = True
        R.film_changed(scene)
        return f"{plural(len(s.takes), 'piece')} in the film"


class FRESING_OT_run_film(_Do, bpy.types.Operator):
    """Puts the run into the animation in 6 Animation as one Drive step, with its own camera. Then press Build & play"""

    bl_idname = "fresing.run_film"
    bl_label = "Add to animation"

    def do(self, context, scene):
        a, b = R.set_up_film(scene)
        return f"In '{a.name}' ({b.duration:.0f} s): press Build & play"


class FRESING_OT_run_queue(_Do, bpy.types.Operator):
    """Puts every piece of the film into the render queue as a video of its own. The stretches between them are worked out and not
    rendered. Build the animation first"""

    bl_idname = "fresing.run_queue"
    bl_label = "Pieces to the render queue"

    @classmethod
    def poll(cls, context):
        if not _poll(cls, context):
            return False
        got = R.kept(context.scene)
        if got is None or got[0].get("anim") != context.scene.fresing.anim_baked:
            cls.poll_message_set("Press Build & play first")
            return False
        from . import animation
        if animation.is_stale(context.scene):                  # (its pieces' pictures are counted from the last Build)
            cls.poll_message_set("Something changed since the last Build: press Build & play again first")
            return False
        return True

    def do(self, context, scene):
        n = R.queue_pieces(scene)
        return f"{plural(n, 'piece')} in the render queue"


class FRESING_OT_run_remove(_Do, bpy.types.Operator):
    """Takes the cable run away: its line, sections and film. The machine, its cables and its digging part stay"""

    bl_idname = "fresing.run_remove"
    bl_label = "Remove the run"

    def do(self, context, scene):
        R.remove(scene)
        return "The cable run is gone"


def tight(scene):
    """The first place that does not fit, or None (from what was worked out last): the tool's first, a cable that lies too tight on the
    ground comes right with them."""
    w = R.known(scene)
    if w is None or w.run is None:
        return None
    bad = [f for f in w.run.findings if f.tight]
    return min(bad, key=lambda f: (f.kind != "tool", f.s0), default=None)


CLASSES = (FRESING_OT_run_draw, FRESING_OT_run_machine, FRESING_OT_run_digs, FRESING_OT_run_check, FRESING_OT_run_sections, FRESING_OT_run_mend,
           FRESING_OT_run_here, FRESING_OT_run_piece, FRESING_OT_run_film, FRESING_OT_run_queue, FRESING_OT_run_remove)
