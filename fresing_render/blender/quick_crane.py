"""Recognise a crane by following the picked hook back to its base (1044b).

The same Lifting equipment and in-model crane as Set up a crane. No capacity
or working ranges inferred from the appearance of a model.
"""
from __future__ import annotations

import math
import os

import bpy
from bpy.props import FloatVectorProperty, StringProperty
from mathutils import Vector

from ..core import lifting_library as LL, lifting_reach as LR
from . import build, cable_lift, joints, lifting, lifting_deck, lifting_rig_out, lifting_rope, setup_crane as SC
from .ops_drawn import _Picker


def _below(scene, j):
    return joints.rides_on(scene, j) or SC._carrier_of(scene, j.frame.parent)


def chain(scene, hook):
    """From the part's own joint back to the first upright turn, never to the carrier's drive."""
    if hook is None or build.model_root_of(hook) is None:
        raise ValueError("Click a hook on the imported model.")
    if cable_lift.lifting_root(scene, hook):
        raise ValueError(f"'{hook.name}' already belongs to a crane. Pick it in Equipment.")
    j = SC._carrier_of(scene, hook)
    why = (f"'{hook.name}' belongs to no crane. Click the hook under the boom. "
           "Check that the hoist slide sits on the boom and the boom on the slew in Joints.")
    if j is None or j.kind != "SLIDE":
        raise ValueError(why)
    rows = [(j.name, "hoist")]
    while True:
        j = _below(scene, j)
        if j is None or any(n == j.name for n, _ in rows) or SC.app_made(j):
            raise ValueError(why)
        role = j.role
        if role == "NONE":
            if j.kind == "SLIDE":
                role = "extension"
            else:
                role = "slew" if abs(joints.axis_world(j)[1].z) > 0.999 else "boom"
        if role not in ("slew", "luff", "boom", "knuckle", "jib", "extension", "telescope", "swing"):
            raise ValueError(why)
        rows.append((j.name, role))
        if role == "slew":
            break
    out = []
    for name, role in reversed(rows):
        if role == "boom":
            role = "knuckle" if any(r == "luff" for _, r in out) else "luff"
        if role != "swing" and any(r == role for _, r in out):
            raise ValueError(why)
        out.append((name, role))
    if not any(r == "luff" for _, r in out):
        raise ValueError(why)
    return out


def _block(scene, rows, hook):
    parts = joints.members(joints.find(scene, rows[-1][0]))
    if len(parts) != 1:
        raise ValueError(f"Give '{hook.name}' one hook block assembly on the hoist slide.")
    return parts[0]


def _data(scene, rows, root, block, rope):
    links = []
    for name, role in rows:
        j = joints.find(scene, name)
        o, d = joints.axis_world(j)
        limits = [lifting_rig_out._value(j, x) for x in joints.limits(j)] if j.use_limits else None
        link = dict(name=name, role=role, kind=j.kind, parts=[SC.name_of(o) for o in joints.members(j)],
                    point=SC.to_model(root, o).tolist(), direction=SC.dir_to_model(root, d).tolist(),
                    rides_on=links[-1]["name"] if links else None, limits=limits)
        if j.follows:
            if joints.more_of(j):
                raise ValueError(f"'{name}' follows a curve. Use Set up a crane to check the drive.")
            link.update(follows=j.follows, ratio=float(j.couple_ratio))
        links.append(link)
    point = SC.find_hook_point(scene, block, o)
    if point is None:
        raise ValueError(f"Cannot find a hook below '{name}'. Check the hoist axis in Joints.")
    hook = dict(assembly=SC.name_of(block), point=SC.to_model(root, point).tolist(), joint=name, falls=1)
    rig = dict(step=os.path.basename(root.get(build.PROP_SOURCE) or "model.step"), units="mm", angles="deg",
               up_axis=lifting_rig_out.up_axis(root), joints=links, hook=hook, groups={}, poses=[], cylinders=[])
    if rope:
        rig["cables"] = [dict(name="Hoist rope", part=SC.name_of(rope), end_on=hook["assembly"])]
    return LL.new_item("other_crane", "Crane", "Crane " + SC.name_of(block), rig=rig, limits={}, charts=[],
                       source="From model joints. No load chart supplied.")


def _straight_rope(root, block, top):
    """Replace only a uniquely named, straight line on the picked hook's axis."""
    found = []
    for part in SC.parts_of([block]):
        name = SC.name_of(part)
        if not {"rope", "cable", "kabel"}.intersection(name.lower().replace("_", " ").split()):
            continue
        lo, hi = build.world_bounds([part])
        width = max(hi[0] - lo[0], hi[1] - lo[1])
        if (hi[2] - lo[2] > 4 * width and abs(hi[2] - top[2]) < width and
                all(lo[i] <= top[i] <= hi[i] for i in (0, 1)) and len(SC.lookup(root).get(name, [])) == 1):
            found.append(part)
    return found[0] if len(found) == 1 else None


def register_hook(scene, hook, library="", rope=None):
    """Add missing counter-rotations for a plumb hook and validate the equipment before adopting it."""
    from . import animation
    if animation.has_keys(scene):
        raise ValueError("Stop the animation before setting up the crane.")
    if hook is None:
        raise ValueError("The hook is gone. Pick the hook again.")
    root = build.model_root_of(hook)
    with joints.cad_pose(scene):
        lifting._update()
        rows = chain(scene, hook)
        block = _block(scene, rows, hook)
        if rope is None:
            rope = _straight_rope(root, block, joints.axis_world(joints.find(scene, rows[-1][0]))[0])
        if rope and build.model_root_of(rope) != root:
            raise ValueError("Pick the rope of this crane in the same model.")
        for ob in (block, rope):
            if ob and len(SC.lookup(root).get(SC.name_of(ob), [])) != 1:
                raise ValueError(f"More than one '{SC.name_of(ob)}'. Pick a uniquely named assembly in Set up a crane.")
        library = library or lifting.user_folder(make=True)
        if not library:
            raise ValueError("Choose a Lifting equipment folder in Settings before adding this crane.")
        h = joints.find(scene, rows[-1][0])
        base = old = h.frame.parent
        origin = joints.axis_world(h)[0]
        swings = []
        try:
            if not any(r == "swing" for _, r in rows):
                for name, role in rows:
                    if role not in ("luff", "knuckle", "jib"):
                        continue
                    d = joints.axis_world(joints.find(scene, name))[1]
                    j = joints.create(scene, "ROTATE", [], origin, d, base=base, allow_empty=True,
                                      name=joints.unique_name(scene, "Hook swing"))
                    swings.append(j.name)
                    j.role = "swing"
                    joints.set_follows(scene, j, name, ratio=-1.0)
                    base = j.motion
                joints.set_base(scene, joints.find(scene, rows[-1][0]), base)
                rows[-1:-1] = [(n, "swing") for n in swings]
            data = _data(scene, rows, root, block, rope)
            LR.rig_for(data)
            label = data["name"]
            i = 1
            while os.path.exists(os.path.join(library, LL.folder_name(data["name"]))):
                i += 1
                data["name"] = f"{label} {i}"
            path = LL.write_item(data, library).path
        except Exception:
            if swings:
                joints.set_base(scene, joints.find(scene, rows[-1][0]), old)
                joints.remove_many(scene, swings)
            raise
    for name, role in rows:
        joints.find(scene, name).role = role
    return lifting_deck.adopt(scene, path, picked=(root, block))


def _groups(scene, names):
    groups = [scene.objects.get(n) for n in names.split("|")]
    if len(groups) != 4 or None in groups or len(set(groups)) != 4:
        raise ValueError("Pick the three moving assemblies and the hook block.")
    for a, b in zip(groups, groups[1:]):
        p = build.logical_parent(b)
        while p and p != a:
            p = build.logical_parent(p)
        if not p or SC._carrier_of(scene, a) or SC._carrier_of(scene, b):
            raise ValueError(f"Pick a free assembly inside '{a.name}' for the next group.")
    axes = []
    for role, ob in zip(("slew", "luff", "knuckle"), groups):
        choices = SC.axis_candidates(scene, role, [ob])
        if not choices or not choices[0][3] or role != "slew" and not choices[0][4]:
            raise ValueError(f"No clear pin for '{ob.name}'. Pick its axis in Set up a crane.")
        axes.append((role, ob, choices[0]))
    return groups, axes


def fold(scene, names, rope, library):
    groups, axes = _groups(scene, names)
    if not rope or build.model_root_of(rope) != build.model_root_of(groups[0]):
        raise ValueError("Click the straight rope above this hook.")
    lo, hi = build.world_bounds([rope])
    width = max(hi[0] - lo[0], hi[1] - lo[1])
    from . import logic
    bottom, top = build.world_bounds(logic.descendants(groups[-1]))
    if (hi[2] - lo[2] < width * 3 or
            any(not bottom[i] <= (lo[i] + hi[i]) / 2 <= top[i] for i in (0, 1))):
        raise ValueError(f"'{rope.name}' does not look like a vertical rope over this hook. Pick the straight rope.")
    centre = Vector((lo + hi) / 2)
    centre.z = hi[2]
    made = []
    try:
        for role, ob, (_label, o, d, _r, _shared) in axes:
            j = joints.create(scene, "ROTATE", [ob], o, d, name=joints.unique_name(scene, SC.ROLE_WORDS[role]))
            made.append(j.name)
            j.role = role
            SC.orient(scene, role, j)
        j = joints.create(scene, "SLIDE", [groups[-1]], centre, -SC.UP, name=joints.unique_name(scene, "Hoist"))
        made.append(j.name)
        j.role = "hoist"
        crane = register_hook(scene, groups[-1], library, rope)
    except Exception:
        joints.remove_many(scene, made)
        raise
    return crane


def offer(picker, context, ob, index, loc, normal):
    """Review the joint names before either lift accepts a hook that is new to the plan."""
    picker._pending = None
    if cable_lift.lifting_root(context.scene, ob):
        return False
    try:
        rows = chain(context.scene, ob)
        if not lifting.understood():
            raise ValueError("Open 8 Lifting plan and read the planning note before adding a crane.")
    except ValueError as exc:
        picker._status(context, str(exc), alert=True)
        return True
    picker._pending = (ob.name, index, loc, normal)
    names = ", ".join(f"{r}: {j}" for j, r in rows)
    picker._status(context, names + ". Enter adds this crane to Lifting equipment without a chart. Esc cancels.")
    return True


def accept(picker, context):
    # Its own undo step. Esc later cancels the lift and keeps the confirmed equipment.
    try:
        if "FINISHED" not in bpy.ops.fresing.crane_from_hook("EXEC_DEFAULT", True, hook=picker._pending[0]):
            return
    except RuntimeError as exc:
        picker._status(context, str(exc), alert=True)
        return
    picker._clicks.append(picker._pending)
    picker._pending = None
    picker._status(context, "Crane added. " + picker._next_prompt(context))


class _Quick(_Picker):

    @classmethod
    def poll(cls, context):
        return super().poll(context) and lifting.understood()

    def _enter(self, context):
        return self._finish(context) if len(self._clicks) == len(self.prompts) else {"RUNNING_MODAL"}

    def _next_prompt(self, context):
        n = len(self._clicks)
        return self.prompts[n] if n < len(self.prompts) else "Enter to add to Lifting equipment, Esc to cancel"

    def invoke(self, context, event):
        return self._begin(context, self.prompts[0])

    def _make(self, context):
        return self.execute(context)

    def execute(self, context):
        scene = context.scene
        try:
            c = self._add(scene)
        except (ValueError, RuntimeError, LL.LibraryError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        message = f"'{c.name}' added to Lifting. Check the joint limits. No load chart supplied."
        if getattr(self, "rope", ""):
            try:
                lifting_rope.reeve(scene, c)
            except (ValueError, RuntimeError) as exc:
                message += f" Rope not drawn. Check Reeve the rope in Rigging. {exc}"
        self.report({"INFO"}, message)
        return {"FINISHED"}


class FRESING_OT_crane_from_hook(_Quick, bpy.types.Operator):
    """Click a hook to review its joints. Enter saves a new crane in Lifting equipment without a load chart"""

    bl_idname = "fresing.crane_from_hook"
    bl_label = "Crane from hook…"
    hook: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The clicked hook")
    library: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Folder for the new crane")
    prompts = ("Click the hook below the boom",)

    def _click(self, context, ob, index, loc, normal):
        try:
            rows = chain(context.scene, ob)
        except ValueError as exc:
            self._status(context, str(exc), alert=True)
            return {"RUNNING_MODAL"}
        self.hook = ob.name
        self._clicks = [(ob.name, index, loc, normal)]
        self._status(context, ", ".join(f"{r}: {n}" for n, r in rows) + ". " + self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def _add(self, scene):
        return register_hook(scene, scene.objects.get(self.hook), self.library)


class FRESING_OT_crane_fold(_Quick, bpy.types.Operator):
    """Click a part of each nested group from the base outwards, then the hook and straight rope. Review the pins and press Enter to rig the crane"""

    bl_idname = "fresing.crane_fold"
    bl_label = "Rig a folding crane…"
    groups: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The moving assemblies in order")
    rope: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The straight hoist rope")
    library: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Folder for the new crane")
    prompts = ("Click a part of the slewing house", "Click the main boom", "Click the folding boom",
               "Click the hook block", "Click the straight rope above the hook")

    def _click(self, context, ob, index, loc, normal):
        if len(self._clicks) == len(self.prompts):
            return {"RUNNING_MODAL"}
        self._clicks.append((ob.name, index, loc, normal))
        text = ""
        if len(self._clicks) == len(self.prompts):
            parents = [build.logical_parent(context.scene.objects[n]) for n, *_ in self._clicks[:4]]
            self.groups = "|".join(p.name for p in parents if p)
            self.rope = ob.name
            try:
                _, axes = _groups(context.scene, self.groups)
                text = ", ".join(f"{role}: {pick[0]}" for role, _, pick in axes) + ". "
            except ValueError as exc:
                self._clicks.clear()
                text = str(exc) + " "
        self._status(context, text + self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def _add(self, scene):
        return fold(scene, self.groups, scene.objects.get(self.rope), self.library)



def _poses(scene, crane, load, proposal):
    from . import states
    names = [j.name for j in lifting.own_joints(scene, crane)]
    now = lifting.values(scene, crane)
    try:
        for label, values in (("Pickup", proposal.steps[0].before), ("Release", proposal.end)):
            lifting.set_values(scene, crane, {**now, **values})
            base = f"{label} {load.name}"[:48]
            name = base
            i = 1
            while scene.fresing.poses.get(name):
                i += 1
                name = f"{base} {i}"
            states.save_pose(scene, name, joints=names, places=False)
    finally:
        lifting.set_values(scene, crane, now)


def _pickup_room(scene, crane, load, place):
    """Choose the reach with room to wind up before attaching the load.
    Keep the joint limits, chart and clearance selected in Lifting."""
    from ..core import lifting_path as path
    from . import lifting_landing

    rig = lifting.rig_of(crane)
    if getattr(rig, "frame", False):
        return
    now = lifting.values(scene, crane)
    pick = rig.hook(now)
    z = float(pick @ rig.up)
    low, _ = build.world_bounds(lifting.load_parts(load))
    # above_load already includes the load's clearance. Only the difference,
    # lift-off and 5 mm of solver tolerance remain to be allowed for.
    rise = max(0., lifting.plan(scene).path_clearance + max(0., place[2] - low[2])
               + lifting_landing.OFF + .005 - load.clearance)
    if path.at_height(rig, now, z + rise*1000) is not None:
        return
    mass = lifting.load_at(scene, crane, load)
    high = LR.hook_to(rig, pick + rise*1000*rig.up, now, lifting.charts_of(crane), lifting.setup(scene, crane),
                      load_kg=mass.load_kg * mass.contingency + mass.rigging_kg,
                      hook_block_kg=lifting.hook_block_kg(crane), boom_m=lifting.boom_kept(crane))
    if high.ok:
        ready = path.at_height(rig, {**now, **high.values}, z)
        if ready is not None and math.dist(rig.hook(ready), pick) < 1.:
            lifting.set_values(scene, crane, ready)


def carry(scene, hook, part, point, place):
    """Make an ordinary lift path, with both ends on the ground, or leave the previous plan in place."""
    from . import animation, lifting_hook_choice as HC, lifting_path as LP, lifting_rig as RG
    if not hook or not part:
        raise ValueError("A picked part is gone. Pick the hook and load again.")
    if animation.has_keys(scene):
        raise ValueError("Stop the animation before picking up a part.")
    c = cable_lift.crane_at(scene, hook)
    s = scene.fresing
    plan = lifting.plan(scene)
    if cable_lift.lifting_root(scene, part) or SC._carrier_of(scene, part):
        raise ValueError(f"'{part.name}' moves on a joint. Pick a free part to carry.")
    if any(ld.rig_state == "HUNG" and ld.hung_on == c.name for ld in plan.loads):
        raise ValueError(f"'{c.name}' is carrying a load. Take it off the hook in Rigging first.")
    ld = lifting.load_of_object(scene, part)
    if ld and ld.rig_state != "NONE":
        raise ValueError(f"'{ld.name}' already has rigging. Take it off in Rigging first.")
    old = lifting.values(scene, c), HC.in_use(c), c.pose
    previous = plan.crane_index, plan.load_index, plan.path_anim, plan.path_result, tuple(plan.set_down), plan.has_set_down
    counts = len(s.animations), len(s.poses), s.animations_index, s.poses_index
    fresh = ld is None
    if fresh:
        ld = lifting.new_load(scene, [part])
    gear = ld.sling, ld.shackle, len(ld.points)
    try:
        plan.crane_index, plan.load_index = list(plan.cranes).index(c), list(plan.loads).index(ld)
        if not ld.points:
            RG.add_point(scene, ld, part, point)
        lifting._update()
        target = lifting.above_load(scene, ld, rigging=True, crane=c)
        if target is None:
            raise ValueError(f"Check the centre of gravity of '{ld.name}' under Load.")
        answer = lifting.hook_to(scene, c, target, ld)
        if not answer.ok:
            raise ValueError(f"Cannot pick up '{ld.name}'. {answer.reason} Check the crane position and hoist limits.")
        if c.in_ship and not HC.in_use(c):
            _pickup_room(scene, c, ld, place)
        RG.hang(scene, c, ld)
        plan.path_anim = ""
        pr = LP.propose(scene, c, ld, place)
        if not pr.ok:
            raise ValueError(f"Cannot set down '{ld.name}'. {pr.reason} Choose a closer place or move the crane.")
        if not pr.steps or pr.steps[0].kind != "take" or pr.steps[-1].kind != "put":
            end = "pickup" if not pr.steps or pr.steps[0].kind != "take" else "release"
            raise ValueError(f"'{ld.name}' cannot stand at {end}. Check the hoist travel and the surface below the load.")
        winch = c.in_ship and not HC.in_use(c)
        if winch:
            hoist = lifting.rig_of(c).role["hoist"]
            if any(step.kind == "hoist" and set(step.values) - {hoist} for step in pr.steps):
                raise ValueError("The rope cannot lift clear at this reach. Check the hoist limits or move the crane closer.")
            limit = lifting_rope.travel_limit(scene, c, hoist)
            travel = [v[hoist] / 1000 for step in pr.steps for v in (step.before, step.values) if hoist in v]
            if any(x > limit + 1.e-6 or x < -1.e-6 for x in travel):
                raise ValueError(f"Outside the rope travel of 0 to {limit:g} m. Check the hoist limits or choose another landing.")
        _poses(scene, c, ld, pr)
        if winch and not lifting_rope.is_reeved(c):
            try:
                lifting_rope.reeve(scene, c)
            except Exception:
                lifting_rope.unreeve(scene, c)
                raise
        return plan.message
    except Exception:
        na, pose_count, ai, pi = counts
        for items, size in ((s.animations, na), (s.poses, pose_count)):
            while len(items) > size:
                items.remove(len(items) - 1)
        s.animations_index, s.poses_index = ai, pi
        if fresh:
            lifting.remove_load(scene, ld)
        else:
            if ld.rig_state == "HUNG":
                RG.remove(scene, ld)
            ld["sling"], ld["shackle"] = gear[:2]
            while len(ld.points) > gear[2]:
                RG.remove_point(scene, ld, len(ld.points) - 1)
        HC.back(scene, c, old[1])
        lifting.set_values(scene, c, old[0])
        c.pose = old[2]
        plan.crane_index, plan.load_index, plan.path_anim, plan.path_result, plan.set_down, plan.has_set_down = previous
        raise


class FRESING_OT_crane_carry(_Quick, bpy.types.Operator):
    """Click the hook, the lift point on a part and the place to set it down. Make a lift animation and save pickup and release poses. Check the rigging and path before use"""

    bl_idname = "fresing.crane_carry"
    bl_label = "Carry a part…"
    hook: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The clicked hook")
    part: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The part to carry")
    point: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="Lift point on the part")
    place: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="Where the part must stand")
    prompts = ("Click the crane hook", "Click the lift point on the part to carry", "Click where to set it down")

    def _also_point(self, ob):
        return len(self._clicks) == 1 and bool(ob.get("fr_load_box"))

    def _take_back(self):
        if getattr(self, "_pending", None):
            self._pending = None
        else:
            super()._take_back()

    def _enter(self, context):
        if getattr(self, "_pending", None):
            self.hook = self._pending[0]
            accept(self, context)
        return {"RUNNING_MODAL"}

    def _click(self, context, ob, index, loc, normal):
        if not self._clicks:
            if offer(self, context, ob, index, loc, normal):
                return {"RUNNING_MODAL"}
            self.hook = ob.name
        else:
            from . import lifting_rig as RG
            self.part, self.point = ob.name, RG.point_of_click(ob, index, loc, normal)
        self._clicks.append((ob.name, index, loc, normal))
        self._status(context, self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        from . import hover, ops_lifting
        if (len(self._clicks) == 2 and event.type == "LEFTMOUSE" and event.value == "PRESS" and hover.active()):
            ray = ops_lifting._region_ray(context, event)
            if ray is None:
                return {"PASS_THROUGH"}
            scene = context.scene
            hook, part = scene.objects.get(self.hook), scene.objects.get(self.part)
            if not part or not hook or not cable_lift.lifting_root(scene, hook):
                self._end(context)
                self.report({"WARNING"}, "A picked part is gone. Pick the hook and load again.")
                return {"CANCELLED"}
            c = cable_lift.crane_at(scene, hook)
            load = lifting.load_of_object(scene, part)
            names = set(lifting.own_names(scene, c)) | {self.part}
            if load:
                names.update(o.name for o in lifting.load_parts(load))
            hit = ops_lifting.surface_hit(context, *ray, names, float(c.root.matrix_world.translation.z))
            if hit is None:
                self._status(context, "Click a surface under the load, or look down at the ground.", alert=True)
                return {"RUNNING_MODAL"}
            self.place = hit[0]
            return self._finish(context)
        return super().modal(context, event)

    def execute(self, context):
        scene = context.scene
        try:
            msg = carry(scene, scene.objects.get(self.hook), scene.objects.get(self.part), self.point, self.place)
        except (ValueError, RuntimeError, LL.LibraryError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Pickup and release saved. Check the rigging and path. " + msg)
        return {"FINISHED"}


CLASSES = (FRESING_OT_crane_from_hook, FRESING_OT_crane_fold, FRESING_OT_crane_carry)
