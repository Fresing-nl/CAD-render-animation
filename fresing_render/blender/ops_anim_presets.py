"""Ready-made steps in the + of 6 Animation (task 0480e, study 0480 pick B): one click adds a group of ordinary steps
– take apart · hold · back, explode · hold · back, turn around, fly through the cameras. The plan (which steps, their
times) is ``core/anim_presets.py``; here they are written as normal steps after the last one (the user can change
every one afterwards; no new step kind). One undo step per click; refused in the Client view like the + itself
(``panels.install`` puts the lock's poll on every ``fresing.*`` operator).

Nothing here walks the whole model: a take-apart counts the parts of its sub-assembly once (as the + does for an
Assembly sequence), an explode made now only adds the view's row (Build works its places out), the camera steps read
the saved cameras' collection.
"""

from __future__ import annotations

import math
import time
import uuid

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import anim_presets as P
from . import animation, build

STATS: dict = {}            # the last click: {"preset", "seconds", "steps"} (tests, the PC check, the report)
MAKE_NEW = "\x00new"        # the Explode entry "Make one now"


def _cameras(scene) -> list:
    from . import camera_path
    return camera_path.from_cameras(scene)


def _anim(context):
    a = animation.active(context.scene)
    if a is None:
        bpy.ops.fresing.anim_add()
        a = animation.active(context.scene)
    return a


def _target(context):
    """The + menu's pick (``ops_motion._target_subassembly``): the selected sub-assembly, else the Structure row, else the
    model. Read from the view layer, not ``context.active_object``: a project made in the background (the test tour's
    build) has a context without it."""
    from . import logic
    scene = context.scene
    vl = getattr(context, "view_layer", None) or scene.view_layers[0]
    ob = vl.objects.active
    if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.select_get(view_layer=vl):
        return logic.pick_target(scene, ob)
    s = scene.fresing
    if 0 <= s.tree_index < len(s.tree) and s.tree[s.tree_index].obj is not None:
        return s.tree[s.tree_index].obj
    from . import panel_cache
    roots = panel_cache.model_roots(scene)
    return logic.top_level(roots[0]) if roots else None


def _new_view(scene):
    """A new exploded view of the whole model, by assembly level (the window's Explode) – only its row: Build works its
    places out, nothing moves now."""
    from . import xviews
    vs = xviews.views(scene)
    n = len(vs) + 1
    while f"Exploded view {n}" in vs:
        n += 1
    v = vs.add()
    v.name = f"Exploded view {n}"
    v.target, v.kind = "", "LEVELS"            # (set, never guessed: a guess reads the whole model)
    return v


def _write(scene, a, steps: list, fill) -> list:
    """Append ``steps`` (core plan) to ``a`` as normal steps; ``fill(b, st)`` sets what the plan cannot know (the
    target, the path's points). A step that starts "AT" is put ``gap`` seconds after the step above it ends."""
    made = []
    for st in steps:
        b = a.blocks.add()
        b.kind = st.kind
        b.duration = st.duration
        b.easing = st.easing
        b.start_rule = "AFTER" if st.start_rule == "AFTER" else "AT"
        for k, v in st.settings.items():
            if k == "orbit_angle_deg":
                b.orbit_angle = math.radians(v)
            else:
                setattr(b, k, v)
        fill(b, st)
        if st.start_rule == "AT":
            animation.resolve_times(a)
            above = made[-1] if made else None
            end = animation.block_end(above) if above is not None else max(
                (animation.block_end(x) for x in a.blocks if x != b), default=0.0)
            b.start = round(end + st.gap, 3)
        made.append(b)
    a.blocks_index = len(a.blocks) - 1
    animation.resolve_times(a)
    return made


class FRESING_OT_anim_ready(bpy.types.Operator):
    """Adds a ready-made group of steps after the last step. Each is an ordinary step you can change afterwards"""

    bl_idname = "fresing.anim_ready"
    bl_label = "Ready-made steps"
    bl_options = {"REGISTER", "UNDO"}

    preset: EnumProperty(items=[(k, P.TITLES[k], P.TIPS[k]) for k in P.PRESETS], options={"SKIP_SAVE"})
    view: StringProperty(options={"SKIP_SAVE"})       # Explode: the view's name, or MAKE_NEW

    @classmethod
    def description(cls, context, properties):
        if properties.preset == P.EXPLODE and properties.view == MAKE_NEW:
            return ("Makes a new exploded view of the whole model (by assembly level) and adds 3 steps: explode it, "
                    "hold, back together. The view opens again in Fresing > Exploded views…")
        if properties.preset == P.EXPLODE and properties.view:
            return f"Adds 3 steps with the exploded view '{properties.view}': explode it, hold, back together"
        return P.TIPS.get(properties.preset, "")

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        return scene is not None and hasattr(scene, "fresing")

    def execute(self, context):
        t = time.perf_counter()
        scene = context.scene
        from . import panel_cache
        has_model = bool(panel_cache.model_roots(scene)) if self.preset in (P.APART, P.EXPLODE) else True
        n_parts, n_cams, sub, cams, counts = 0, 0, None, [], None
        if self.preset == P.APART and has_model:
            from . import sequence
            sub = _target(context)
            if sub is not None:
                m = sequence.movers(scene, sub)          # the sub-assembly's parts, once (the + does the same)
                n_parts = len(m.parts)
                counts = (n_parts, sum(1 for o in m.parts if sequence.is_fastener(o)), len(m.left_out),
                          len(m.carriers), len(m.hidden))
        if self.preset == P.FLY:
            cams = _cameras(scene)
            n_cams = len(cams)
        why = P.refusal(self.preset, n_parts=n_parts, n_cameras=n_cams, has_model=has_model)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        view = ""
        if self.preset == P.EXPLODE:
            from . import xviews
            v = xviews.view_named(scene, self.view) if self.view and self.view != MAKE_NEW else None
            if v is None:
                if self.view and self.view != MAKE_NEW:
                    self.report({"WARNING"}, f"The exploded view '{self.view}' is gone: pick another one")
                    return {"CANCELLED"}
                v = _new_view(scene)
            view = v.name
        steps = P.plan(self.preset, n_parts=n_parts, n_cameras=n_cams, view=view)
        a = _anim(context)

        def fill(b, st):
            if b.kind == "SEQUENCE":
                b.target_uid = sub.get(build.PROP_UID, sub.name)
                b.target_name = sub.get(build.PROP_NAME, sub.name)
                b.seq_id = uuid.uuid4().hex[:12]
                (b.seq_count, b.seq_fasteners, b.seq_left_out, b.seq_riders, b.seq_hidden) = counts
                from . import sequence
                sequence.sync_duration(b)
            elif b.kind == "CAMERA" and b.camera_mode == "PATH":
                for p in cams:
                    b.path_points.add().co = p

        made = _write(scene, a, steps, fill)
        for b in made:
            if b.kind == "CAMERA" and b.camera_mode == "PATH":
                from . import camera_path
                camera_path.changed(scene, b)            # its line in the view (and a built film follows)
        STATS.update(preset=self.preset, seconds=time.perf_counter() - t, steps=len(made))
        from ..core.words import plural
        msg = f"{P.TITLES[self.preset]}: {plural(len(made), 'step')} added ({P.length(steps):.0f} s)"
        if self.preset == P.APART:              # task 0694 (0667 anim #12): the hold is the gap, not a rule
            msg += (f". Put together starts at a set time, {P.HOLD:.0f} s after the take-apart: make the take-apart "
                    "longer and move Put together's start too (its box says so)")
        self.report({"INFO"}, msg)
        return {"FINISHED"}


CLASSES = (FRESING_OT_anim_ready,)
