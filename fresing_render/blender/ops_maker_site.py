"""The Outdoor tab's **Buildings** step (task 0630b): its buttons, the click that puts a new building down and the
drawing of a yard. The changes are ``maker_site.py``'s plain functions, taking hold of a building in the view is
``maker_site_view.py``, the page ``ui_maker_site.py``.

| Tool | Id | Clicks |
| --- | --- | --- |
| Add building | ``fresing.site_add`` (kind) | a light outline follows the mouse; R turns it; a click puts it down, its floor fitted to the ground |
| Draw yard | ``fresing.yard_draw`` | the yard's corners; the first one again, or Enter, closes it; Backspace: back; Esc drops the corners, a second Esc stops |

**Undo** (CLAUDE.md 8, task 0565): both tools change the project on their own clicks, so each pushes ONE step after a
finished change and has no ``UNDO`` flag; while corners are half drawn Ctrl+Z is swallowed.
"""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty

from ..core import workshop_site as S
from . import machine_floor as MF
from . import maker_site as MS
from . import maker_window
from . import ops_maker_water as OW

SAID = {"text": "", "bad": False, "ws": None}       # the page's message row: the last change's words, and for which text
KINDS = [("shed", "Shed", "A small shed, 4 x 3 m, with one door", "HOME", 0),
         ("store", "Store", "A store, 12 x 8 m, with a roller door", "HOME", 1),
         ("hall", "Hall", "A hall, 30 x 20 m and 8 m to the eaves, with roller doors", "HOME", 2),
         ("office", "Office", "An office, 16 x 10 m, two floors high with windows and a flat roof", "HOME", 3)]
SURFACES = ("concrete", "asphalt", "gravel")
YARD_WORDS = ("Click the yard's corners · the first one again or Enter closes it · Backspace: back · Esc stops")
ADD_WORDS = "Click where it stands · R turns it 15° · Ctrl: no catching · Esc stops"


def _push(message: str) -> None:
    from . import ops_panels
    ops_panels.undo_step(message)


def say(scene, text: str, bad: bool = False) -> None:
    """The page's message row, kept while the workshop is the one it was said about."""
    SAID.update(text=" ".join(str(text).split()), bad=bool(bad), ws=scene.fresing.maker.workshop if text else None)


def said(scene) -> tuple[str, bool]:
    if not SAID["text"] or SAID["ws"] != scene.fresing.maker.workshop:
        return "", False
    return SAID["text"], SAID["bad"]


def field_get(scene, setting: str, default):
    kind, it = MS.picked(scene)
    if it is None:
        return default
    if kind == "bld":
        return {"level": lambda: float(it.level), "x": lambda: float(it.middle[0]),
                "y": lambda: float(it.middle[1]),
                "turn": lambda: math.radians(MS.direction(it))}.get(setting, lambda: default)()
    if setting == "surface":
        return SURFACES.index(it.get("surface", "concrete"))
    return default


def field_set(scene, setting: str, value) -> None:
    """A field changed on the page: the change, or its refusal on the message row. Blender pushes the undo step."""
    kind, it = MS.picked(scene)
    if it is None or field_get(scene, setting, None) == value:
        return
    try:
        words = ""
        with MF.film(scene) as film:
            if kind == "bld" and setting == "level":
                MS.set_level(scene, it.id, float(value))
            elif kind == "bld" and setting in ("x", "y"):
                words = MS.place(scene, it.id, **{setting: float(value)})
            elif kind == "bld" and setting == "turn":
                words = MS.place(scene, it.id, turn=math.degrees(float(value)))
            elif kind == "yard" and setting == "surface":
                MS.set_surface(scene, it["id"], SURFACES[int(value)])
        say(scene, film.add(words), bool(words))
    except MS.ERRORS as exc:
        say(scene, str(exc), bad=True)
    maker_window.redraw()


def _refuse(op, context, exc) -> set:
    text = " ".join(str(exc).split()) or type(exc).__name__
    say(context.scene, text, bad=True)
    op.report({"ERROR"}, text)
    maker_window.redraw()
    return {"CANCELLED"}


def _picked_is(kind: str):
    def poll(cls, context):
        return context.scene is not None and MS.picked(context.scene)[0] == kind
    return classmethod(poll)


# --------------------------------------------------------------------------------------------------- the page's buttons

class FRESING_OT_site_pick(bpy.types.Operator):
    """Picks this building or yard: its settings show under the list and it lights up in the view, with a ring to turn
    it and arrows to move it straight. A click on the building in the view does the same"""

    bl_idname = "fresing.site_pick"
    bl_label = "Pick a building"
    bl_options = {"REGISTER", "UNDO"}

    sid: StringProperty(name="Building", default="", options={"SKIP_SAVE", "HIDDEN"},
                        description="The building or yard to pick")

    def execute(self, context):
        MS.pick(context.scene, self.sid)
        say(context.scene, "")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_site_fit(bpy.types.Operator):
    """Fits the picked building's floor, or the picked yard, to the ground under it: about as much ground is dug away
    as filled in. The line below says how much. The ground, its doors' aprons and the plants follow"""

    bl_idname = "fresing.site_fit"
    bl_label = "Fit to the ground"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        sc = context.scene
        kind, it = MS.picked(sc) if sc is not None else ("", None)
        if kind == "bld" and MS.machines_in(sc, it) and not MF.off_floor(sc, it):
            cls.poll_message_set("The machine stands in this building: its floor stays under it")
            return False
        return it is not None

    def execute(self, context):
        sc = context.scene
        kind, it = MS.picked(sc)
        try:
            with MF.film(sc) as film:
                words = MS.fit(sc, it.id) if kind == "bld" else "The yard " + MS.fit_yard(sc, it["id"])
        except MS.ERRORS as exc:
            return _refuse(self, context, exc)
        words = film.add(words)
        say(sc, words)
        self.report({"INFO"}, words)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_site_turn(bpy.types.Operator):
    """Turns the picked building about its middle; its floor is fitted to the ground again"""

    bl_idname = "fresing.site_turn"
    bl_label = "Turn the building"
    bl_options = {"REGISTER", "UNDO"}

    degrees: FloatProperty(name="Degrees", default=15.0, min=-180.0, max=180.0,
                           description="How far the building turns; more than 0 = anticlockwise seen from above")

    poll = _picked_is("bld")

    def execute(self, context):
        sc = context.scene
        try:
            with MF.film(sc) as film:
                words = MS.move(sc, MS.picked(sc)[1].id, 0.0, 0.0, self.degrees)
        except MS.ERRORS as exc:
            return _refuse(self, context, exc)
        say(sc, film.add(words), bool(words))
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_site_edit(bpy.types.Operator):
    """Opens the Workshop tab with this building's room picked: its walls, roof, doors and windows are changed there"""

    bl_idname = "fresing.site_edit"
    bl_label = "Edit in the Workshop tab"
    bl_options = {"REGISTER", "UNDO"}

    poll = _picked_is("bld")

    def execute(self, context):
        mk = context.scene.fresing.maker
        b = MS.picked(context.scene)[1]
        mk.pick = f"room {b.rooms[0]}"
        mk.tab = "WORKSHOP"
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_site_remove(bpy.types.Operator):
    """Takes the picked building or yard away; the ground under it comes back as you made it. Ctrl+Z brings it back"""

    bl_idname = "fresing.site_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and MS.picked(context.scene)[1] is not None

    def execute(self, context):
        sc = context.scene
        kind, it = MS.picked(sc)
        try:
            with MF.film(sc) as film:
                if kind == "bld":
                    name = MS.remove(sc, it.id)
                else:
                    name = MS.yard_name(it)
                    MS.remove_yard(sc, it["id"])
        except MS.ERRORS as exc:
            return _refuse(self, context, exc)
        say(sc, film.add(f"{name} was removed"))
        if film.words:
            self.report({"INFO"}, film.words)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_MT_site_add(bpy.types.Menu):
    """The ready-made buildings to add; change its size and doors afterwards in the Workshop tab"""

    bl_idname = "FRESING_MT_site_add"
    bl_label = "Add building"

    def draw(self, context):
        for k, name, _tip, icon, _n in KINDS:
            w, d, _e, _r, _p = S.RECIPES[k]
            self.layout.operator("fresing.site_add", icon=icon,
                                 text=f"{name}   {MS._show(w)} × {MS._show(d)}").kind = k


# --------------------------------------------------------------------------------------------- the tools in the view

class FRESING_OT_site_add(OW._WaterTool, bpy.types.Operator):
    """Adds a ready-made building: a light outline follows the mouse in the window's view, a click puts it down with
    its floor fitted to the ground. R turns it, it catches on the other buildings and the road (Ctrl: no catching)"""

    bl_idname = "fresing.site_add"
    bl_label = "Add building"
    bl_options = set()                       # no UNDO: the click pushes its own step (task 0565)

    kind: EnumProperty(name="Building", items=KINDS, default="store", options={"SKIP_SAVE"},
                       description="Which ready-made building")

    @classmethod
    def description(cls, context, properties):
        k = next((x for x in KINDS if x[0] == getattr(properties, "kind", "")), KINDS[1])
        return f"{k[2]}. Click in the view where it stands; its floor is fitted to the ground. R turns it"

    def invoke(self, context, event):
        from . import maker_site_view as V
        out = self.begin(context, ADD_WORDS)
        if out == {"RUNNING_MODAL"}:
            self._hold = V.new_hold(context.scene, self.kind)
            V.STATE["hold"] = self._hold
        return out

    def finish(self, how="CANCELLED"):
        from . import maker_site_view as V
        V.clear()
        return super().finish(how)

    def modal(self, context, event):
        from . import maker_site_view as V
        sc = context.scene
        h = self._hold
        if self.gone() or self._end_asked or MS.terrain(sc) is None:
            return self.finish()
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if h.busy:
            if event.type == "TIMER":
                V.stop_timer(self)
                return self._put(context)
            return {"RUNNING_MODAL"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self.finish()
        if OW._undo_key(event):
            return {"PASS_THROUGH"}
        if h.key(event):
            h.words()
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type not in {"LEFTMOUSE", "LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        h.follow(g[:2], V.metres_per_px(self._area, g) * V.SNAP_PX, not event.ctrl)
        h.words()
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            h.busy = True
            maker_window.say(f"Putting the {h.name} down …")
            V.start_timer(self, context)
        return {"RUNNING_MODAL"}

    def _put(self, context) -> set:
        sc, h = context.scene, self._hold
        x, y = h.middle_now()
        try:
            with MF.film(sc) as film:
                bid = MS.add(sc, self.kind, x, y, h.placed.turn)
        except MS.ERRORS as exc:
            h.busy = False
            say(sc, str(exc), bad=True)
            maker_window.say(f"{exc} · {ADD_WORDS}", bad=True)
            return {"RUNNING_MODAL"}
        _push("Add building")
        b = MS.building(sc, bid)
        more = "" if MS.machines_in(sc, b) else MS.FIT_WORDS.get(b.stamp_id, "")
        say(sc, film.add(f"{b.name} added: floor at {MS._show(b.level)}" + (f", {more}" if more else "")))
        if film.words:
            self.report({"INFO"}, film.words)
        return self.finish("FINISHED")


class FRESING_OT_yard_draw(OW._WaterTool, bpy.types.Operator):
    """Draws a yard: click its corners in the window's view, the first one again (or Enter) closes it. It is asphalt –
    change that below – and lies flat with a light slope, fitted to the ground and to the door apron it runs up to.
    Backspace takes the last corner back, Esc stops. Ctrl+Z takes the yard away again"""

    bl_idname = "fresing.yard_draw"
    bl_label = "Draw yard"
    bl_options = set()                       # no UNDO: every finished yard pushes its own step (task 0565)

    def invoke(self, context, event):
        self._pts = []
        self._made = 0
        out = self.begin(context, YARD_WORDS)
        OW._TOOL["kind"] = "YARD"
        return out

    def _show(self, scene, mouse=None) -> None:
        t = MS.terrain(scene)
        if t is None:
            return
        pts = list(self._pts) + ([mouse[:2]] if mouse is not None else [])
        OW._TOOL.update(line=OW._lifted(t, pts), dots=OW._lifted(t, self._pts), closed=True)
        maker_window.redraw()

    def _make(self, context) -> None:
        sc = context.scene
        try:
            yid = MS.draw_yard(sc, self._pts)
        except MS.ERRORS as exc:
            text = " ".join(str(exc).split())
            say(sc, text, bad=True)
            maker_window.say(text + " · Backspace: back · Esc stops", bad=True)
            return
        self._made += 1
        self._pts = []
        _push("Draw a yard")
        self._show(sc)
        y = MS.picked(sc)[1]
        say(sc, f"{MS.yard_name(y)} made: {MS.yard_words(y)}" if y is not None else f"{yid} made")
        maker_window.say("The yard was made · click to draw another · Esc stops")

    def modal(self, context, event):
        sc = context.scene
        if self.gone() or self._end_asked or MS.terrain(sc) is None:
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if OW._undo_key(event):
            if self._pts:
                maker_window.say("Backspace takes the last corner back; Esc drops them · " + YARD_WORDS)
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            if self._pts:
                self._pts = []
                self._show(sc)
                maker_window.say("The corners were dropped · " + YARD_WORDS)
                return {"RUNNING_MODAL"}
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type == "BACK_SPACE" and event.value == "PRESS":
            if self._pts:
                self._pts.pop()
            self._show(sc)
            maker_window.say(YARD_WORDS)
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS":
            if len(self._pts) >= 3:
                self._make(context)
            else:
                maker_window.say("A yard needs 3 corners · " + YARD_WORDS, bad=bool(self._pts))
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        p = (g[0], g[1])
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if len(self._pts) >= 3:
                first = OW._lifted(MS.terrain(sc), [self._pts[0]])[0]
                if self.pixels(first, (g[0], g[1], g[2] + OW.LIFT)) <= OW.CLOSE_PX:
                    self._make(context)
                    return {"RUNNING_MODAL"}
            if not self._pts or math.dist(self._pts[-1], p) > 1e-3:
                self._pts.append(p)
            n = len(self._pts)
            maker_window.say(f"{n} {'corner' if n == 1 else 'corners'} · " + YARD_WORDS)
        self._show(sc, p)
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_site_pick, FRESING_OT_site_fit, FRESING_OT_site_turn, FRESING_OT_site_edit,
           FRESING_OT_site_remove, FRESING_MT_site_add, FRESING_OT_site_add, FRESING_OT_yard_draw)
