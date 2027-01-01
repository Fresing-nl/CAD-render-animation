"""Recognise a crane by following the picked hook back to its base (1044b).

The same Lifting equipment and in-model crane as Set up a crane. No capacity
or working ranges inferred from the appearance of a model.
"""
from __future__ import annotations

import os

import bpy
from bpy.props import StringProperty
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
    why = f"'{hook.name}' needs a hoist slide on a turning boom and slew. Check Sits on in Joints."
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


CLASSES = (FRESING_OT_crane_from_hook, FRESING_OT_crane_fold)
