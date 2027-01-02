"""Buttons of 4 Motion > Truck crane (task 0897b): "Lift something…" – click the thing, click where it goes –, a new place for one step, the thing of a
step. The work is ``loader_crane.py``'s, the outline in the view is drawn by ``drive_view.py`` (``Line``)."""

from __future__ import annotations

import math
from types import SimpleNamespace

import bpy
import numpy as np
from bpy.props import IntProperty

from ..core import loader_crane_move as L
from . import build, drive_view as V, hover
from . import loader_crane as LC

WORDS = {"TRUCK": "Click the truck · Esc stops", "THING": "Click the thing to lift · Enter or Esc ends it",
         "PLACE": "Click where it goes · Wheel turns it · Ctrl+Wheel: higher, lower · Backspace: another thing · Esc stops"}
TURN = math.radians(15)
RAISE = .1
NEAR_PX = 6


def _poll(cls, context) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None or context.mode != "OBJECT":
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    return True


def _step(context):
    from . import animation
    a = animation.active(context.scene)
    if a is None or not 0 <= a.blocks_index < len(a.blocks):
        return None, None
    b = a.blocks[a.blocks_index]
    return (a, b) if b.kind == "TRUCK_CRANE" else (None, None)


def thing_of(scene, ob):
    """What goes along when a crane takes hold of ``ob``: the prop, the subassembly that is free to move, else the whole machine; None = nothing of the kind."""
    from . import ground_drag as GD
    from . import place, vehicles
    if ob is None:
        return None
    root = vehicles.of(ob)
    if root is not None:
        return root
    top = GD._top_prop(ob)
    if top is not None:
        return top
    if ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
        return None
    up = ob
    while up is not None and up.get(build.PROP_KIND) in build.MODEL_KINDS:
        if place.is_root(up):
            return up
        if not place.locked(up):
            return up
        up = build.logical_parent(up)
    return build.model_root_of(ob)


def under_mouse(context, region, rv3d, m):
    """(the object the ray meets, the place) – a truck of the app's, a library prop and a machine's part answer with themselves."""
    from bpy_extras import view3d_utils
    from mathutils import Matrix
    from . import vehicles
    scene, dg = context.scene, context.evaluated_depsgraph_get()
    o, d = view3d_utils.region_2d_to_origin_3d(region, rv3d, m), view3d_utils.region_2d_to_vector_3d(region, rv3d, m)
    hit, loc, _n, _i, ob, W = hover.ray(scene, dg, o, d)
    if not hit or ob is None:
        return None, None
    ob = getattr(ob, "original", ob)
    got = vehicles.of_hit(scene, ob, W)
    if got is None and (ob.name not in scene.objects or not np.allclose(np.array(ob.matrix_world), np.array(W), atol=1e-3)):
        for e in scene.objects:                                       # a library prop: the empty that shows the collection
            c = e.instance_collection if e.type == "EMPTY" and e.instance_type == "COLLECTION" else None
            if c is not None and ob.name in c.all_objects and np.allclose(
                    np.array(e.matrix_world @ Matrix.Translation(-c.instance_offset) @ ob.matrix_world), np.array(W), atol=1e-3):
                got = e
                break
    return got or ob, tuple(loc)


class Tool:
    """What is being clicked: plain Python state, read by ``drive_view``'s drawing."""

    def __init__(self, context, area, region, root, step=None):
        self.scene, self.area, self.region = context.scene, area, region
        self.root = self.ob = None
        self.stage, self.mouse, self.last, self.line, self.done = "TRUCK", None, None, None, 0
        self.turn, self.lift = 0.0, 0.0
        self.step = step                                              # (animation, step): this one gets a new place
        if root is not None:
            self.take_truck(root)
        if step is not None:
            self.take_thing(self.scene.objects.get(step[1].crane_thing))
            self.turn = step[1].crane_turn

    # -- the three clicks
    def take_truck(self, root) -> None:
        if root is None:
            raise ValueError("Click a truck with a loader crane. A truck gets one in its options: Crane > Loader crane")
        self.root, self.truck, self.stage = root, LC.of(root), "THING"
        R = np.array(root.matrix_world, float)
        self.R = R / np.r_[np.linalg.norm(R[:3, :3], axis=0), 1.0]
        self.to_crane = np.linalg.inv(self.R @ self.truck.at)

    def take_thing(self, ob) -> None:
        why = LC.check_thing(self.scene, self.root, ob)
        if why:
            raise ValueError(why)
        from . import ground_drag as GD
        self.ob, self.stage, self.turn, self.lift = ob, "PLACE", 0.0, 0.0
        P, _t = LC.points_of(self.scene, ob)
        q = SimpleNamespace(crane_weight=self.step[1].crane_weight if self.step else 0.0)
        W = np.array(ob.matrix_world, float)
        self.box, _own = LC.thing_in(self.scene, ob, np.eye(4), W, q, P)
        self.planned = self._planned(ob)
        now = self.planned.pop(ob.name, None)
        if now is not None:                                           # an earlier step puts it somewhere else: from there
            self.box = now
        skip = set(GD.members(self.scene, [ob, *(o for o in map(self.scene.objects.get, self.planned) if o is not None)]))
        self.below = GD.Ground(self.scene, skip | set(o.name for o in LC.pieces_of(self.root).values()))

    def _planned(self, ob) -> dict:
        """{thing: its box} where the steps so far leave them (the scene shows them where they start)."""
        from . import animation
        a = animation.active(self.scene)
        run = LC.after(self.scene, a, before=self.step[1] if self.step else None) if a is not None else None
        out = {}
        for name, W in (run.worlds.items() if run is not None else ()):
            o = self.scene.objects.get(name)
            if o is not None:
                out[name] = LC.thing_in(self.scene, o, np.eye(4), W, SimpleNamespace(crane_weight=0.0), run.points[name][0])[0]
        return out

    # -- where the mouse is
    def heights(self, xy, z0: float) -> np.ndarray:
        z = self.below.under(xy, z0)[0].copy()
        for q in self.planned.values():
            c, s = math.cos(q.yaw), math.sin(q.yaw)
            d = xy - (q.x, q.y)
            on = (np.abs(d[:, 0] * c + d[:, 1] * s) <= q.hx) & (np.abs(d[:, 1] * c - d[:, 0] * s) <= q.hy) & (q.top <= z0 + .3)
            z[on] = np.maximum(z[on], q.top)
        return z

    def aim(self, m) -> None:
        if self.stage != "PLACE":
            self.line = None
            return
        from bpy_extras import view3d_utils
        rv3d = V.rv3d_of(self.area)
        o = np.array(view3d_utils.region_2d_to_origin_3d(self.region, rv3d, m), float)
        v = np.array(view3d_utils.region_2d_to_vector_3d(self.region, rv3d, m), float)
        z = self.below.ray(o, v)
        best = (z - o[2]) / v[2] if z is not None and abs(v[2]) > 1e-6 else np.inf
        for q in self.planned.values():                              # a thing that will stand there by then
            if abs(v[2]) > 1e-6:
                t = (q.top - o[2]) / v[2]
                p = o + v * t
                c, s = math.cos(q.yaw), math.sin(q.yaw)
                if 0 < t < best and abs((p[0] - q.x) * c + (p[1] - q.y) * s) <= q.hx and abs((p[1] - q.y) * c - (p[0] - q.x) * s) <= q.hy:
                    best = t
        if not 0 < best < 5000:
            self.mouse = None
            return
        p = o + v * best
        self.put(p[0], p[1], p[2])

    def put(self, x, y, z) -> None:
        """The thing at a place: on what is under its whole underside."""
        q, a = self.box, self.box.yaw + self.turn
        X, Y = np.meshgrid(np.linspace(-1, 1, 7) * max(q.hx - .02, .01), np.linspace(-1, 1, 7) * max(q.hy - .02, .01))
        xy = np.c_[X.ravel() * math.cos(a) - Y.ravel() * math.sin(a) + x, X.ravel() * math.sin(a) + Y.ravel() * math.cos(a) + y]
        self.mouse = float(x), float(y), float(self.heights(xy, z + .25).max()) + self.lift
        self.show()

    def show(self) -> None:
        rings, breaks = [], []
        if self.mouse is not None:
            q = self.box
            rings += _box(*self.mouse, q.hx, q.hy, q.high, q.yaw + self.turn)
        for q in self.planned.values():
            rings += _box(q.x, q.y, q.z, q.hx, q.hy, q.high, q.yaw)
        n = 0
        for r in rings:
            breaks.append(n)
            n += len(r)
        self.line = V.Line("crane", np.concatenate(rings) if rings else np.zeros((0, 3)), [], True, "", tuple(breaks), heads=False)

    def quick(self) -> str:
        """What can be said at once about the place under the mouse; the rest is worked out at the click."""
        if self.mouse is None:
            return ""
        c, q = self.truck.crane, self.box
        far = 0.0
        for p, what in (((q.x, q.y, q.z), "It stands"), (self.mouse, "That is")):
            a = self.to_crane @ (*p, 1.0)
            r = math.hypot(a[0], a[1])
            if c.winch:
                from ..core.loader_crane_hoist import reach
                try:
                    reach(c, L.ready_row(c), r, float(a[2]) + q.high + q.slings())
                except L.No as exc:
                    return str(exc)
                far = max(far, r)
                continue
            near, most = L.far_at(c, float(a[2]) + q.high + q.slings() + c.seat)
            if r > most or r < near:
                return f"{what} {r:.1f} m from the crane; up there it gets {'as near as ' + format(near, '.1f') if r < near else 'as far as ' + format(most, '.1f')} m"
            far = max(far, r)
        if q.kg > c.capacity(far):
            return f"Too heavy out there: about {L._t(q.kg)}, and {L._t(float(c.capacity(far)))} at {far:.1f} m"
        return ""

    def words(self) -> list:
        if self.stage == "TRUCK":
            return ["Click the truck"]
        name = LC.shown(self.root)
        if self.stage == "THING":
            return [f"{name}: click the next thing to lift" if self.done else f"{name}: click the thing to lift", "Enter ends it" if self.done else ""]
        a = self.to_crane @ (*self.mouse, 1.0) if self.mouse is not None else None
        return [f"{LC.shown(self.ob)}: click where it goes" + (f" · {math.hypot(a[0], a[1]):.1f} m from the crane" if a is not None else ""), "Wheel turns it"]


def _box(x, y, z, hx, hy, high, yaw) -> list:
    c, s = math.cos(yaw), math.sin(yaw)
    P = [(x + a * c - b * s, y + a * s + b * c) for a, b in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    z += .01
    out = [np.array([(*p, h) for p in (*P, P[0])]) for h in (z, z + high)]
    return out + [np.array([(*p, z), (*p, z + high)]) for p in P]


class FRESING_OT_crane_lift(bpy.types.Operator):
    """The crane of the selected truck lifts something: click the thing, then click where it goes – the ground, the bed, another truck, a floor.
    Legs, booms, slings and the way over what stands in between come by themselves, as steps in 6 Animation"""

    bl_idname = "fresing.crane_lift"
    bl_label = "Lift something…"
    bl_options = {"REGISTER"}

    step: IntProperty(default=-1, options={"HIDDEN", "SKIP_SAVE"}, description="The step that gets a new place (-1: a new lift)")

    @classmethod
    def description(cls, context, properties):
        if properties.step >= 0:
            return "Click another place for what this step lifts. The way there is worked out anew"
        return " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None:
            return {"CANCELLED"}
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.crane_lift("INVOKE_DEFAULT", True, step=self.step)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        scene = context.scene
        _stop_film(context)
        try:
            step, root = None, first_truck(context)
            if self.step >= 0:
                a, b = _step(context)
                if b is None or LC.problem(scene, b):
                    raise ValueError(LC.problem(scene, b) if b is not None else "Pick the step first")
                step, root = (a, b), scene.objects.get(b.crane_truck)
            if root is None and not LC.trucks(scene):
                raise ValueError("There is no truck with a loader crane yet: put one in with Add a vehicle…, or choose Crane > Loader crane in a truck's options")
            self.tool = Tool(context, area, region, root, step)
        except (ValueError, L.No, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        V._forget()
        V.STATE["tool"] = self.tool
        hover.watch(self)
        self._said(context)
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _said(self, context, end=False) -> None:
        try:
            context.workspace.status_text_set(None if end else WORDS[self.tool.stage])
        except (AttributeError, ReferenceError):
            pass

    def _end(self, context):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None
        V.say("")
        self._said(context, True)
        V.redraw()
        return {"FINISHED"} if self.tool.done else {"CANCELLED"}      # (each lift has its own undo step already)

    def cancel(self, context):
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked or V.STATE["tool"] is not self.tool:
            self._end(context)
            return hover.passed(asked or "done")
        try:
            return self._event(context, event)
        except (ValueError, L.No) as exc:
            V.say(exc, bad=True)
            V.redraw()
            return {"RUNNING_MODAL"}
        except Exception as exc:  # noqa: BLE001 - the project is as after the last lift
            print("Fresing Render (lift something):", exc)
            self.report({"WARNING"}, f"The lift was not made: {exc}")
            return self._end(context)

    def _event(self, context, event):
        tl, t = self.tool, event.type
        press = event.value == "PRESS"
        if press and t in {"ESC", "RIGHTMOUSE", "RET", "NUMPAD_ENTER"}:
            return self._end(context)
        m = (event.mouse_x - tl.region.x, event.mouse_y - tl.region.y)
        inside = 0 <= m[0] < tl.region.width and 0 <= m[1] < tl.region.height
        if t == "MOUSEMOVE":
            V.STATE["mouse"] = m
            tl.aim(m)
            self._quick()
            return {"PASS_THROUGH"}
        if t in {"WHEELUPMOUSE", "WHEELDOWNMOUSE"} and tl.stage == "PLACE" and inside:
            up = 1 if t == "WHEELUPMOUSE" else -1
            if event.ctrl:
                tl.lift = max(0.0, round(tl.lift + up * RAISE, 3))
            else:
                tl.turn += up * TURN
            tl.aim(m)
            self._quick()
            return {"RUNNING_MODAL"}
        if t == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"}:
            if not inside:
                return {"PASS_THROUGH"}                            # a button beside the view
            if tl.last is not None and math.dist(tl.last, m) < NEAR_PX and event.value == "DOUBLE_CLICK":
                return {"RUNNING_MODAL"}
            tl.last = m
            V.say("")
            return self._click(context, m)
        if press and t == "BACK_SPACE" and tl.stage == "PLACE" and tl.step is None:
            tl.stage, tl.ob, tl.line = "THING", None, None
            V.say("")
            self._said(context)
            V.redraw()
            return {"RUNNING_MODAL"}
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith(("NDOF", "TIMER")):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}

    def _quick(self) -> None:
        why = self.tool.quick() if self.tool.stage == "PLACE" else ""
        V.say(why, bad=bool(why))
        V.redraw()

    def _click(self, context, m):
        tl, scene = self.tool, context.scene
        if tl.stage != "PLACE":
            ob, _at = under_mouse(context, tl.region, V.rv3d_of(tl.area), m)
            if tl.stage == "TRUCK":
                tl.take_truck(LC.truck_of(ob))
            else:
                tl.take_thing(thing_of(scene, ob))
        else:
            tl.aim(m)
            if tl.mouse is None:
                raise ValueError("Click on the ground, a bed, a floor")
            self._lift(context)
            if tl.step is not None:
                return self._end(context)
        self._said(context)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _lift(self, context) -> None:
        tl = self.tool
        from .ops_panels import undo_step
        a, b, why = lift(context.scene, tl.root, tl.ob, tl.mouse, tl.turn, tl.step)
        if why:
            raise ValueError(why)
        tl.done += 1
        text = f"{LC.label(b)}: {b.duration:.0f} s. {LC.estimate(b) if tl.done == 1 else ''}".rstrip(" .")
        undo_step("Lift something")
        self.report({"INFO"}, text + " – Build & play in 6 Animation shows it")
        if tl.step is None:
            tl.stage, tl.ob, tl.line = "THING", None, None


def lift(scene, root, ob, to, turn=0.0, step=None) -> tuple:
    """The lift as steps, tried out: (animation, step, "" or why not – then nothing has changed)."""
    from . import animation
    if step is None:
        was, n = LC.spec_of(root).get("crane_pose"), len(scene.fresing.animations)
        LC.make_ready(scene, root)
        a, b = LC.add_lift(scene, root, ob, to, turn)
        why = LC.try_out(scene, a, b)
        if why:
            LC.drop_lift(scene, a, b, was, new=len(scene.fresing.animations) > n)
            return a, None, why
        return a, b, ""
    a, b = step
    old = tuple(b.crane_to), b.crane_turn
    b.crane_to, b.crane_turn = to, turn
    why = LC.try_out(scene, a, b)
    if why:
        b.crane_to, b.crane_turn = old
        LC.try_out(scene, a, b)
    animation.resolve_times(a)
    return a, b, why


def first_truck(context):
    """The truck the crane tool starts with: the selected one, else the only one there is."""
    for ob in (context.active_object, *context.selected_objects):
        root = LC.truck_of(ob) if ob is not None else None
        if root is not None:
            return root
    its = LC.trucks(context.scene)
    return its[0] if len(its) == 1 else None


def _stop_film(context) -> None:
    """What stands where an animation moved it is no start: a built film comes off first."""
    from . import animation
    if context.scene.fresing.anim_baked:
        if context.screen is not None and context.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        animation.clear_keys(context.scene)
        context.view_layer.update()


class FRESING_OT_crane_thing(bpy.types.Operator):
    """The machine or prop that is selected is what this step lifts from now on"""

    bl_idname = "fresing.crane_thing"
    bl_label = "Use selected"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context) and _step(context)[1] is not None

    def execute(self, context):
        a, b = _step(context)
        ob = thing_of(context.scene, context.active_object)
        why = LC.check_thing(context.scene, context.scene.objects.get(b.crane_truck), ob)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        b.crane_thing = ob.name
        why = LC.try_out(context.scene, a, b)
        if why:
            self.report({"WARNING"}, why)
        return {"FINISHED"}


class FRESING_OT_crane_plain(bpy.types.Operator):
    """The truck's crane becomes one piece with the truck again, folded for the road: lighter for a truck that only drives. Its lift steps go"""

    bl_idname = "fresing.crane_plain"
    bl_label = "Only folded again"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _poll(cls, context):
            return False
        root = first_truck(context)
        if root is None or not LC.is_ready(root):
            cls.poll_message_set("Select a truck whose crane lifts something")
            return False
        return True

    def execute(self, context):
        from . import vehicles
        root = first_truck(context)
        _stop_film(context)
        for a in context.scene.fresing.animations:
            for i in reversed([i for i, b in enumerate(a.blocks) if b.kind == "TRUCK_CRANE" and b.crane_truck == root.name]):
                a.blocks.remove(i)
            a.blocks_index = max(0, min(a.blocks_index, len(a.blocks) - 1))
        vehicles.change(context.scene, root, crane_pose="bed" if LC.of(root).crane.stiff else "folded")
        return {"FINISHED"}


CLASSES = (FRESING_OT_crane_lift, FRESING_OT_crane_thing, FRESING_OT_crane_plain)
