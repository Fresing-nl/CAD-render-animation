"""Buttons of "Set up a tracked machine" and of 4 Motion > Machines on track sets (task 0868a). The work: track_ride.py; the
pages: ui_track_ride.py. Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``names`` = object names in place
of what is clicked): the tour, the PC check and the tests use them so."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ..core import track_sets as S
from . import track_ride as TR
from .ops_vehicle_rig import _Op as _Base, clicked

SEP = ";"


class _Op(_Base):
    names: StringProperty(default="", options={"SKIP_SAVE"},
                          description="Object names in place of the clicked parts, separated by ;")

    def execute(self, context):
        try:
            text = self.work(context, context.scene, TR.active(context.scene))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        from .ops_setup import redraw_all
        redraw_all()
        return {"FINISHED"}


class _OnRig(_Op):
    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        rig = TR.active(context.scene)
        if rig is None or rig.top is None:
            cls.poll_message_set("Click the machine's frame first: step 1 of Set up a tracked machine")
            return False
        return True


class FRESING_OT_trackset_setup(bpy.types.Operator):
    """Opens the Set-up window on Set up a tracked machine: a heavy machine whose frame rests on two or more sets of tracks,
    one step at a time – the sets and their pivots are found, you say how far they tilt"""

    bl_idname = "fresing.trackset_setup"
    bl_label = "Set up a tracked machine"
    bl_options = set()

    new: BoolProperty(default=False, options={"SKIP_SAVE"}, description="Another machine, from step 1")

    @classmethod
    def poll(cls, context):
        return _Op.poll.__func__(cls, context)

    def execute(self, context):
        from . import ops_setup
        s = context.scene.fresing
        if self.new and TR.active(context.scene) is not None:
            s.track_rides_index = -1
        ops_setup.set_kind(context.scene, "TRACKED")
        if self.new:
            ops_setup.go(context.scene, 0)
        if bpy.app.background:
            return {"FINISHED"}
        return bpy.ops.fresing.setup_window(kind="TRACKED")


class FRESING_OT_trackset_frame(_Op, bpy.types.Operator):
    """Takes the machine the clicked part belongs to: the part is its frame, and its sets are looked for among the tracks
    of 4 Motion > Tracks and belts"""

    bl_idname = "fresing.trackset_frame"
    bl_label = "Use clicked as the frame"

    def work(self, context, scene, rig):
        rig = TR.pick_frame(scene, clicked(context, self.names))
        return f"{rig.name}: {S.count_words(TR.draft(rig))}"


class FRESING_OT_trackset_find(_OnRig, bpy.types.Operator):
    """Looks for the sets anew, from the tracks of 4 Motion > Tracks and belts. A set you typed a name or a tilt for keeps
    them; one you added by clicking plain parts goes from the list"""

    bl_idname = "fresing.trackset_find"
    bl_label = "Find the sets again"

    def work(self, context, scene, rig):
        TR.find(scene, rig)
        return f"{rig.name}: {S.count_words(TR.draft(rig))}"


class FRESING_OT_trackset_add(_OnRig, bpy.types.Operator):
    """Makes one set of the parts clicked in the main window: a sub-assembly, or all parts that tilt together. Tracks of
    4 Motion > Tracks and belts among them run; without any, each clicked part that reaches the ground stands for a track"""

    bl_idname = "fresing.trackset_add"
    bl_label = "Add clicked as a set"

    def work(self, context, scene, rig):
        TR.add_set(scene, rig, clicked(context, self.names))
        return f"{rig.name}: {S.count_words(TR.draft(rig))}"


class FRESING_OT_trackset_drop(_OnRig, bpy.types.Operator):
    """Takes this set out of the list. Its parts stay in the model, fixed to the frame"""

    bl_idname = "fresing.trackset_drop"
    bl_label = "Remove this set"

    index: IntProperty(default=0, options={"SKIP_SAVE"}, description="Which set")

    def work(self, context, scene, rig):
        TR.drop_set(rig, self.index)
        return ""


class FRESING_OT_trackset_turn(_OnRig, bpy.types.Operator):
    """The machine's front is at the other end: Forward then goes the other way, and Front and Rear change places"""

    bl_idname = "fresing.trackset_turn"
    bl_label = "The front is at the other end"

    def work(self, context, scene, rig):
        TR.turn_round(scene, rig)
        return ""


class FRESING_OT_trackset_pivot(_OnRig, bpy.types.Operator):
    """The part clicked in the main window is this set's pivot: the middle line of its round face across the machine; a part
    without one counts by its middle. The cross takes the pivot the app finds by itself again"""

    bl_idname = "fresing.trackset_pivot"
    bl_label = "Use clicked as the pivot"

    index: IntProperty(default=0, options={"SKIP_SAVE"}, description="Which set")
    clear: BoolProperty(default=False, options={"SKIP_SAVE"}, description="The pivot the app finds by itself again")

    def work(self, context, scene, rig):
        if self.clear:
            TR.clear_pivot(scene, rig, self.index)
        else:
            TR.set_pivot(scene, rig, self.index, clicked(context, self.names))
        return ""


class FRESING_OT_trackset_same(_OnRig, bpy.types.Operator):
    """Gives every set the tilt and side tilt of the first one"""

    bl_idname = "fresing.trackset_same"
    bl_label = "The same for all sets"

    def work(self, context, scene, rig):
        TR.same_for_all(rig, 0)
        return ""


class FRESING_OT_trackset_show(bpy.types.Operator):
    """Selects these parts in the main window: all sets of the machine, or the set of this line"""

    bl_idname = "fresing.trackset_show"
    bl_label = "Show in the model"
    bl_options = {"REGISTER", "UNDO"}

    parts: StringProperty(default="", options={"SKIP_SAVE"}, description="The parts' ids, separated by ;")

    @classmethod
    def poll(cls, context):
        return _Op.poll.__func__(cls, context) and TR.active(context.scene) is not None

    def execute(self, context):
        from .ops_flex import _select
        from .ops_setup import redraw_all
        rig = TR.active(context.scene)
        want = set(self.parts.split(SEP)) if self.parts else S.all_parts(TR.draft(rig))
        obs = [o for o in TR.parts_below(rig.top, context.scene) if TR._uid(o) in want] if rig.top is not None else []
        if not _select(context, obs):
            self.report({"WARNING"}, "These parts are hidden or no longer in the model")
            return {"CANCELLED"}
        redraw_all()
        return {"FINISHED"}


class FRESING_OT_trackset_make(_OnRig, bpy.types.Operator):
    """Makes the machine's joints: every set tilts at its pivot and goes up and down against the frame, every track runs.
    Made before: they are made again, with their names. A built animation is taken off: press Build & play again"""

    bl_idname = "fresing.trackset_make"
    bl_label = "Set it up"

    def work(self, context, scene, rig):
        had = TR.is_made(rig)
        rig = TR.set_up(scene, rig)
        return (f"{rig.name} is set up {'again ' if had else ''}– {S.count_words(TR.spec(rig))}. Try it, or give it a drive")


class FRESING_OT_trackset_remove(_Op, bpy.types.Operator):
    """Takes this machine's set-up off: its tilt and track joints go, its parts and tracks stay as the model has them"""

    bl_idname = "fresing.trackset_remove"
    bl_label = "Remove set-up"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and TR.active(context.scene) is not None

    def work(self, context, scene, rig):
        name = rig.name
        TR.back_to_start(scene, rig)
        TR.take_off(scene, rig)
        return f"The set-up of '{name}' was taken off"


class FRESING_OT_trackset_start(_OnRig, bpy.types.Operator):
    """Puts the machine back where it stood before you moved it, every set level and every track as drawn"""

    bl_idname = "fresing.trackset_start"
    bl_label = "Back to start"

    def work(self, context, scene, rig):
        why = TR.why_not(scene, rig)
        if why:
            raise RuntimeError(why)
        TR.back_to_start(scene, rig)
        return ""


def add_test_tracks(scene, root) -> list:
    """The eight tracks of the test model (tools/make_test_tracksets.py), each as 4 Motion > Tracks and belts adds one."""
    from . import build, logic, tracks
    asms = [o for o in logic.descendants(root) if o.get(build.PROP_NAME) == "TRACK.ASM"]
    by: dict = {}
    for o in asms:
        by[o.name] = {}
        for c in TR.parts_below(o, scene):
            by[o.name].setdefault(str(c.get(build.PROP_NAME)), c)
    names = []
    for k, o in enumerate(sorted(asms, key=lambda o: str(o.get(build.PROP_UID)))):
        p = by[o.name]
        names.append(tracks.add(scene, [p["TRACK DRIVE WHEEL"], p["TRACK IDLER WHEEL"]], p["TRACK LINK"],
                                name=f"Track {k // 2 + 1}{'AB'[k % 2]}").name)
    return names


def example(scene, root, name: str = "Test machine"):
    """The test machine on its four sets, as the buttons do it (the tour, the PC check, the guide's pictures)."""
    from . import build
    add_test_tracks(scene, root)
    deck = next(o for o in TR.parts_below(root, scene) if o.get(build.PROP_NAME) == "DECK")
    rig = TR.pick_frame(scene, [deck])
    rig.name = name
    return TR.set_up(scene, rig)


CLASSES = (FRESING_OT_trackset_setup, FRESING_OT_trackset_frame, FRESING_OT_trackset_find, FRESING_OT_trackset_add,
           FRESING_OT_trackset_drop, FRESING_OT_trackset_turn, FRESING_OT_trackset_pivot, FRESING_OT_trackset_same,
           FRESING_OT_trackset_show, FRESING_OT_trackset_make, FRESING_OT_trackset_remove, FRESING_OT_trackset_start)
