"""Buttons of "Set up a tracked machine" and of 4 Motion > Machines on track sets (task 0868a). The work: track_ride.py; the
pages: ui_track_ride.py. Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``names`` = object names in place
of what is clicked): the tour, the PC check and the tests use them so."""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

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
    4 Motion > Tracks and belts among them run; without any, each clicked part that reaches the ground stands for a track. A selected assembly counts once even with its parts selected"""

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


class FRESING_OT_trackset_tens_same(_OnRig, bpy.types.Operator):
    """Gives every set the tensioner of the first one: on or off, its stroke and how hard it pushes"""

    bl_idname = "fresing.trackset_tens_same"
    bl_label = "The same tensioner for all sets"

    def work(self, context, scene, rig):
        TR.same_tension(rig, 0)
        return ""


class FRESING_OT_trackset_tens_parts(_OnRig, bpy.types.Operator):
    """The parts clicked in the main window belong to the hydraulic tensioners: each goes to the track it lies nearest to, and that
    set's tensioner is ticked. The cross forgets them for all sets"""

    bl_idname = "fresing.trackset_tens_parts"
    bl_label = "Use clicked for the tensioner"

    what: EnumProperty(items=[("wheels", "Wheel", "The end wheel that slides"), ("rods", "Fork and rod", "What slides with it"),
                              ("barrels", "Barrel", "What stays where it is")],
                       default="rods", options={"SKIP_SAVE"}, description="What the clicked parts are")
    clear: BoolProperty(default=False, options={"SKIP_SAVE"}, description="Forget the clicked ones, for all sets")

    def work(self, context, scene, rig):
        if self.clear:
            TR.clear_tension_parts(rig, self.what)
            return ""
        return f"Tensioner of {TR.tension_parts(scene, rig, self.what, clicked(context, self.names))}"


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



TEST_WAY = [(0.0, 0.0), (10.0, 0.0), (19.0, 2.0)]           # m: up the ramp, then a bend over the rough beach
TEST_SPEED = 1.2                                            # m/s


def test_heights(x, y):
    """The test ground: a ramp of 1 : 6 from x = 8 m, then a rough beach (hollows and humps up to about 10 cm)."""
    import numpy as np
    up = 0.8 * np.clip((x - 8.0) / 4.8, 0.0, 1.0)
    rough = np.clip((x - 13.0) / 3.0, 0.0, 1.0)
    return up + rough * (0.09 * np.sin(0.9 * x) * np.cos(0.5 * y) + 0.02 * np.sin(1.7 * x + 1.1 * y))


def set_up_test(scene, root):
    """The test machine on a terrain of its own – flat, a ramp, a rough beach – with a drive over it. -> (its machine, the
    drive, the animation, its Drive step). Nothing is built."""
    import bpy

    from . import drive, maker_terrain
    rig = example(scene, root)
    t = maker_terrain.make(scene, 64.0, 32.0, 0.5, centre=(8.0, 0.0))
    maker_terrain.take_the_floor(scene)
    win = t.whole()
    X, Y = t.grid(win)
    t.base[win] = test_heights(X, Y)
    t._changed(win)
    for x in range(12, 40, 4):
        for y in range(-12, 13, 6):
            t.paint_dab(2, float(x), float(y), 5.0, amount=1.0)          # sand
    maker_terrain.update(scene)
    bpy.context.view_layer.update()
    item = drive.add(scene, rig.top, TEST_WAY)
    d = drive.read(item)
    d.preset = "Excavator"                                              # (quicker than the crawler crane it starts as)
    drive.write(scene, item, d)
    item.speed = TEST_SPEED
    a, b = drive.add_step(scene, item)
    return rig, item, a, b


def test_check(scene, rig, frames=None) -> dict:
    """The links as drawn against the ground, along the built animation: the most a track sinks and hangs (m), the most a set
    tilts at its pivot (degrees), the way the frame went (m)."""
    import bpy
    import numpy as np

    from . import maker_terrain, tracks
    t = maker_terrain.current(scene)
    if frames is None:
        frames = np.unique(np.linspace(scene.frame_start, scene.frame_end, 9).astype(int))
    out = {"sinks": 0.0, "hangs": 0.0, "tilt": 0.0}
    js = TR.joints_of(scene, rig)
    at = []
    for f in frames:
        scene.frame_set(int(f))
        dg = bpy.context.evaluated_depsgraph_get()
        at.append(np.array(rig.top.matrix_world.translation))
        out["tilt"] = max([out["tilt"], *(abs(math.degrees(j.motion["fr_value"])) for k, j in js.items() if k.endswith(".tilt"))])
        for it in tracks.items(scene):
            low = []
            for o in tracks.parts_of(scene, it):
                e = o.evaluated_get(dg)
                c = np.empty(len(e.data.vertices) * 3, np.float32)
                e.data.vertices.foreach_get("co", c)
                M = np.array(e.matrix_world, float)
                P = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
                low.append(P[:, 2] - t.height(P[:, 0], P[:, 1]))
            gap = float(np.concatenate(low).min())
            out["sinks"], out["hangs"] = max(out["sinks"], -gap), max(out["hangs"], gap)
    out["went"] = float(sum(np.linalg.norm(b - a) for a, b in zip(at, at[1:])))
    return out


CLASSES = (FRESING_OT_trackset_setup, FRESING_OT_trackset_frame, FRESING_OT_trackset_find, FRESING_OT_trackset_add,
           FRESING_OT_trackset_drop, FRESING_OT_trackset_turn, FRESING_OT_trackset_pivot, FRESING_OT_trackset_same,
           FRESING_OT_trackset_tens_same, FRESING_OT_trackset_tens_parts,
           FRESING_OT_trackset_show, FRESING_OT_trackset_make, FRESING_OT_trackset_remove, FRESING_OT_trackset_start)
