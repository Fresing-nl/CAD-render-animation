"""Place the machine (task 0620d): in the Surroundings maker's view the model follows the mouse, a click puts it down.

Only the **model roots** move (``panel_cache.model_roots``; never a part – 0468), all models together, keeping their
places to each other (owner's Q4, 11 Dec 2026). R, or the wheel with Ctrl, turns it 15°; Esc or a right click puts it
back. A root is never a free move, so a Build keeps the place. The click makes the floor's wear map again once (task
0725: the truck lanes keep clear of where it stands), never while the mouse moves. One undo step at the click (CLAUDE.md 8, task 0565:
Ctrl+Z is swallowed while the tool runs, and no ``UNDO`` flag – the step is pushed by hand).
"""

from __future__ import annotations

import math

import bpy

from ..core import units
from . import maker_window
from . import maker_workshop as MW
from .ops_maker_plan import NAVIGATE, floor_at

STEP = 15.0                          # degrees a turn goes


def put(roots: list, was: list, centre, x: float, y: float, turn_deg: float) -> None:
    """The roots as they were (``was`` = their matrices), moved so their middle is at (x, y), turned about it."""
    from mathutils import Matrix, Vector
    to = Matrix.Translation(Vector((x, y, centre.z))) @ Matrix.Rotation(math.radians(turn_deg), 4, "Z") \
        @ Matrix.Translation(-centre)
    for r, m in zip(roots, was):
        r.matrix_world = to @ m


def put_down(scene, roots: list, was: list, centre, x: float, y: float, turn_deg: float) -> str:
    """The click (task 0834c): the things back where they stood, then moved there the way 2 Structure > Place moves them
    – hoses, cables and drums follow, a built animation is taken off. A part or sub-assembly stays a free move (task
    0700). Returns the words ("" = nothing to say)."""
    from mathutils import Matrix, Vector
    from . import machine_floor as MF
    from . import place, vessel_motion
    for r, m in zip(roots, was):
        r.matrix_world = m
    bpy.context.view_layer.update()
    to = Matrix.Translation(Vector((x, y, centre.z))) @ Matrix.Rotation(math.radians(turn_deg), 4, "Z") \
        @ Matrix.Translation(-centre)
    if all(place.is_root(r) for r in roots):
        return MF.carry(scene, roots, to)
    film = place._take_build_off(scene)
    with vessel_motion.at_rest(scene):
        bpy.context.view_layer.update()
        for r, m in [(r, r.matrix_world.copy()) for r in roots]:
            r.matrix_world = to @ m
        place._after(scene)
    return MF.FILM_OFF if film else ""


class FRESING_OT_ws_machine(bpy.types.Operator):
    """Puts the machine where you want it in the workshop: move the mouse and it follows, click to put it down.
    R or Ctrl and the wheel turn it by 15°. Esc puts it back. Only the model moves – its parts and joints stay as
    they are, so Build keeps the place. To place only a part or a sub-assembly (a skid of a load), select it in the
    main window first"""

    bl_idname = "fresing.ws_machine"
    bl_label = "Place the machine"
    bl_options = set()
    WORDS = "Move the mouse: the machine follows · click to put it down · R or Ctrl+wheel turns it 15° · Esc puts it back"

    @classmethod
    def poll(cls, context):
        return context.scene is not None

    def invoke(self, context, event):
        from mathutils import Vector
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        self._roots, words = MW.place_targets(context.scene)   # task 0700: the selected part, else every model
        if not self._roots:
            self.report({"INFO"}, "There is no model to place – import a STEP file first")
            return {"CANCELLED"}
        self._area = area
        self._was = [r.matrix_world.copy() for r in self._roots]
        c = Vector((0.0, 0.0, 0.0))
        for m in self._was:
            c += m.translation
        self._centre = c / len(self._was)
        self._turn = 0.0
        self._at = (self._centre.x, self._centre.y)
        maker_window.say(self.WORDS)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _back(self):
        for r, m in zip(self._roots, self._was):
            try:
                r.matrix_world = m
            except ReferenceError:
                pass
        maker_window.done()

    def _label(self) -> str:
        return f"{units.show(self._at[0], 'distance')}, {units.show(self._at[1], 'distance')} · {self._turn % 360:.0f}°"

    def modal(self, context, event):
        turn = 0.0
        if event.type in NAVIGATE and not (event.ctrl and event.type.startswith("WHEEL")):
            return {"PASS_THROUGH"}
        if event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._back()
            return {"CANCELLED"}
        if event.type == "R" and event.value == "PRESS":
            turn = STEP
        elif event.ctrl and event.type in {"WHEELUPMOUSE", "WHEELINMOUSE"}:
            turn = STEP
        elif event.ctrl and event.type in {"WHEELDOWNMOUSE", "WHEELOUTMOUSE"}:
            turn = -STEP
        elif event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}                           # (Ctrl+Z too: nothing is stored yet)
        self._turn += turn
        try:
            f = floor_at(context, event, self._area)
        except ReferenceError:
            f = None
        if f is not None:
            self._at = (f[0], f[1])
        elif event.type == "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        try:
            put(self._roots, self._was, self._centre, self._at[0], self._at[1], self._turn)
        except ReferenceError:
            maker_window.done()
            return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS" and f is not None:
            maker_window.done()
            film = put_down(context.scene, self._roots, self._was, self._centre, self._at[0], self._at[1], self._turn)
            from . import maker_looks_floors          # task 0725: the floor's truck lanes clear of it – once, here
            try:
                maker_looks_floors.machine_moved(context.scene)
            except Exception:  # noqa: BLE001 – the floor's wear never stops the placing
                pass
            said = ""
            from . import maker_site                  # task 0630b: the building it stands in now: its floor under it
            try:
                with maker_site.MF.film(context.scene) as f:
                    said = maker_site.machine_placed(context.scene, self._roots)
                film = film or f.words
            except Exception as e:  # noqa: BLE001 – the machine is placed all the same
                print(f"Fresing Render: the building round the machine was not levelled ({e})")
            from .ops_panels import undo_step
            undo_step("Place the machine")
            self.report({"INFO"}, " · ".join(x for x in ("The machine is placed: " + self._label(), said, film) if x))
            return {"FINISHED"}
        maker_window.say(self.WORDS, None, self._at, "", self._label())
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_ws_machine,)
