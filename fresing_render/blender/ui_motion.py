"""Side panel, phase 2: 4 Motion, saved scenes, 6 Animation, 7 Render queue.

Same layout rules as ui.py: steps top to bottom, the main button big, details of the
selected list item right under the list, rarely used settings folded away.
"""

from __future__ import annotations

import math

import bpy

from . import (animation, ball_pick, build, cylinders, joint_show, joints, linkages, ops_free_way, queue, real_speed, swing,
               ui, workshop_crane, workspaces)
from . import units_fields as UF
from . import steps as step_kinds  # task 0585g (``steps`` here is ui's how-to list)
from . import render_pace  # task 0567
from .steps import _common as step_rows  # task 0856e
from ..core import ball_ends, queue_words, units
from ..core.words import plural
from . import surroundings_first  # task 0905e2: tracks and trains open 4 Motion and 6 Animation too
from . import loops  # task 0857f
from . import joint_sets, ui_joint_sets  # task 0857c
from .ui import (BIG, MEDIUM, _has_model, _Panel, big, big_row, fold, gap, header_status, hint, list_rows, missing,
                 primary, split_props, steps, use_button, where, wrap)

# =============================================================================
# 4 Motion
# =============================================================================


def value_text(j, label: str = "") -> str:
    """A joint's value as the panel shows it: "12.5°" or "40.0 mm" (task 0132). For a follower it is worked out
    from the top joint of its chain (``joints.get_value``): the copy its driver writes into ``fr_value`` can be one
    step behind right after a change (task 0127), so the panel never shows that copy for a follower."""
    v = joints.get_value(j)
    text = units.show(v, "angle", mdec=1) if j.kind == "ROTATE" else units.show(v, "size", mdec=1)
    return f"{label}: {text}" if label else text


def _value_row(layout, j, label: str):
    """The value field of a joint: a field to drag or type for a joint moved by hand, the worked-out value (greyed)
    for a follower. While an animation is built its keys set the joint (task 0422): the field shows the keyed value,
    and a value dragged there is kept only by a key of your own – Key next to it, or I over it (task 0527); without
    one it is gone at the next frame."""
    if j.follows or loops.is_worked(j):              # (task 0857f: a closed ring works it out)
        row = layout.row(align=True)
        row.enabled = False
        row.label(text=value_text(j, label))
        return row
    layout.prop(j.motion, f'["{joints.VALUE}"]', text=label)
    return layout


def key_row(layout, context, j) -> None:
    """Task 0527 (user tests M1, M4): Key (your own key at the playhead), × (takes it away) and Show its keys (the
    Graph Editor on this joint's curve) – one row that is always there; greyed until the animation is built."""
    scene = context.scene
    built = animation.has_keys(scene)
    mine = animation.hand_keys_of(scene, scene.fresing.anim_baked, j) if built else []
    here = any(abs(f - scene.frame_current) < 1e-6 for f, _v in mine)
    row = layout.row(align=True)
    sub = row.row(align=True)
    sub.enabled = not j.follows and not loops.is_worked(j)
    op = sub.operator("fresing.joint_key", text=f"Key at {scene.frame_current}" if built else "Key (I)",
                      icon="DECORATE_KEYFRAME" if here else "DECORATE_ANIMATE")
    op.joint = j.name
    x = sub.row(align=True)
    x.enabled = here
    op = x.operator("fresing.joint_key", text="", icon="X")
    op.joint, op.delete = j.name, True
    sub = row.row(align=True)
    sub.enabled = not j.follows
    sub.operator("fresing.joint_keys", text="Show its keys", icon="GRAPH").joint = j.name


def limits_note(row, beyond: bool, text: str = "Beyond limits",
                why: str = "Beyond its limits now: the joint it follows has taken it past them. Check the ratio, "
                            "or the limits", keep: bool = True) -> None:
    """Task 0290: a short red "⚠ Beyond limits" on the value row (the longer text as its tooltip): never a line of
    its own, so nothing under the row moves while the user drags. ``keep``: its room is kept when all is well too
    (off for a row of text that needs the width: the row stays one row either way)."""
    if not (beyond or keep):
        return
    sub = row.row(align=True)
    sub.alert = True
    sub.ui_units_x = 7.6                     # "⚠ Beyond stroke" whole at the default side-panel width
    if beyond:
        sub.operator("fresing.limits_note", text=text, icon="ERROR", emboss=False).why = why
    else:
        sub.label(text="")


def _no_go(scene, j) -> str:
    """'' or why a crane's slew joint should not stand there: "KB-50: in no-go area House" (task 0858b)."""
    if j.role != "slew" or not len(scene.fresing.lifting.cranes):
        return ""
    from . import lifting, lifting_deck
    why = lifting_deck.joint_state(scene, j.name)
    return f"{j.name.split(lifting.SEP)[0]} points {why}" if why else ""


# ---------------------------------------------------------------------------
# task 0694 (user tests 0664 row 15): which way + is, beside the value ("+ = up") – a rotate joint picked on a pin
# face turned the boom DOWN at +30°, and nothing said which way it would go
# ---------------------------------------------------------------------------

_PLUS: dict = {}                 # {joint name: ((file, members' names, where its frame is), the moved parts' centre in the
#                                  motion empty's space)} – keyed on the frame's whole matrix: a flip keeps its place


def plus_words(kind: str, axis, pivot=None, centre=None) -> str:
    """Which way a joint's + goes, in words ('up', 'down', 'left seen from above', 'to +X' …), from its axis (world
    direction), its pivot and the centre of what it moves (world points; a slide needs only the axis). '' when it
    cannot be said (no length)."""
    ax = [float(v) for v in axis]
    if kind == "ROTATE":
        if pivot is None or centre is None:
            return ""
        r = [float(c) - float(p) for c, p in zip(centre, pivot)]
        v = [ax[1] * r[2] - ax[2] * r[1], ax[2] * r[0] - ax[0] * r[2], ax[0] * r[1] - ax[1] * r[0]]   # axis × r
    else:
        v = ax
    n = math.sqrt(sum(x * x for x in v))
    if n < 1e-9:
        if kind == "ROTATE" and abs(ax[2]) > 0.7:          # (turning about its own centre: say it from above)
            return "left seen from above" if ax[2] > 0 else "right seen from above"
        return ""
    v = [x / n for x in v]
    if abs(v[2]) >= 0.5:
        return "up" if v[2] > 0 else "down"
    if kind == "ROTATE" and abs(ax[2]) > 0.7:
        return "left seen from above" if ax[2] > 0 else "right seen from above"
    k = 0 if abs(v[0]) >= abs(v[1]) else 1
    return f"to {'+' if v[k] > 0 else '-'}{'XY'[k]}"


def plus_way(scene, j) -> str:
    """'+ = up' (and so on) for joint ``j`` as it stands now: the centre of what it moves is read once per joint and
    its members (``joints._boxes``, capped – never a pass over the model per redraw), kept in the joint's own space."""
    if j.frame is None or j.motion is None:
        return ""
    try:
        origin, axis = joints.axis_world(j)
        if j.kind != "ROTATE":
            words = plus_words("SLIDE", axis)
        else:
            names = (bpy.data.filepath, tuple(m.name for m in joints.members(j)),
                     tuple(round(float(x), 4) for row in j.frame.matrix_world for x in row))
            kept = _PLUS.get(j.name)
            if kept is None or kept[0] != names:
                import numpy as np
                boxes = joints._boxes(joints.moved_objects(scene, j))
                if not boxes:
                    return ""
                lo = np.min([b[4] for b in boxes], axis=0)
                hi = np.max([b[5] for b in boxes], axis=0)
                from mathutils import Vector
                c = Vector(((lo + hi) / 2).tolist())
                kept = (names, j.motion.matrix_world.inverted() @ c)
                _PLUS[j.name] = kept
            words = plus_words("ROTATE", axis, origin, j.motion.matrix_world @ kept[1])
    except (ValueError, ReferenceError, RuntimeError):
        return ""
    return f"+ = {words}" if words else ""


def _plus_note(row, scene, j) -> None:
    """The short '+ = up' after the value (its tooltip says more); nothing for a follower or a motor."""
    text = plus_way(scene, j)
    sub = row.row(align=True)
    sub.ui_units_x = 3.6 if len(text) < 10 else 6.4
    if not text:
        sub.label(text="")
        return
    word = text[4:]
    op = sub.operator("fresing.joint_plus_way", text=text, emboss=False)
    op.why = (f"A positive {'angle' if j.kind == 'ROTATE' else 'distance'} moves it {word}; a negative one the other "
              "way" + ("" if joint_sets.of(scene, j) is not None else
                       ". To swap them: open 'Set-up: what moves, axis, type' and click the ⇆ button beside Axis"))


def hold_problem(a, b) -> str:
    """Task 0694 (0667 anim #12): a step that starts at a set time while the step above it that moves the same picked
    parts still runs – Take apart · hold · back's Put together once the take-apart was made slower: parts would fly
    back while others still fly out. Asks the kinds' flags (moves parts, picks a target), never a kind by name.
    "" when it starts after it (the hold kept) or has no such step above it."""
    from ..core import anim_presets

    def moves_target(x):
        k = step_kinds.get(x.kind)
        return k is not None and k.motion and k.target and x.enabled and bool(x.target_uid)

    if b.start_rule != "AT" or not moves_target(b):
        return ""
    i = next((n for n, x in enumerate(a.blocks) if x == b), None)
    if i is None:
        return ""
    times = animation.step_times_of(a)
    for n in range(i - 1, -1, -1):
        x = a.blocks[n]
        if moves_target(x) and x.target_uid == b.target_uid:
            end = times[n].start + times[n].duration
            if times[i].start < end - 1e-3:
                return (f"Starts at {times[i].start:.1f} s, before '{animation.block_label(x)}' above ends "
                        f"({end:.1f} s): both move the same parts at once. Set Starts to "
                        f"{end + anim_presets.HOLD:.1f} s for a {anim_presets.HOLD:.0f} s hold between them")
            return ""
    return ""


def joint_icon(j) -> str:
    if joints.is_motor(j):
        return "FORCE_VORTEX"
    return "CON_ROTLIKE" if j.kind == "ROTATE" else "CON_LOCLIKE"


class FRESING_UL_joints(bpy.types.UIList):
    """Joints; a joint riding on another one is listed right under it, indented. A joint that follows
    another one shows its value greyed out (it cannot be moved by hand) after a link icon."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        from . import ui_review_film
        ui_review_film.row_count(row, context.scene, "joint", item)
        d = joint_sets.depth(context.scene, item)
        if d:
            row.separator(factor=1.2 * d)
        st = joint_sets.of(context.scene, item)     # task 0857c: a ready joint is one row
        if st is not None:
            ui_joint_sets.draw_row(row, st)
            return
        row.prop(item, "name", text="", emboss=False, icon=joint_icon(item))
        worked = loops.is_worked(item)              # task 0857f: a closed ring works it out
        if item.follows or worked:
            row.label(text="", icon="LINKED" if item.follows else "CON_FOLLOWPATH")
        sub = row.row(align=True)
        sub.ui_units_x = 5.0                   # room for "-1234 mm" (4.2 cut "20 mm" to "20 m", 0550); the name the rest
        if item.motion is not None and (item.follows or worked):
            sub.enabled = False
            sub.label(text=value_text(item))        # worked out: the driver's copy can be a step behind
        elif item.motion is not None:
            sub.prop(item.motion, f'["{joints.VALUE}"]', text="")
        else:
            sub.label(text="(broken)", icon="ERROR")

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        flags = [self.bitflag_filter_item] * len(items)
        if self.filter_name:
            needle = self.filter_name.lower()
            found = {it.name for it in items if needle in it.name.lower()}
            for st in joint_sets.every(context.scene):          # (any of its joints finds the row of a ready joint)
                if needle in st.name.lower() or found & set(st.names):
                    found |= set(st.names)
            flags = [f if it.name in found else 0 for f, it in zip(flags, items)]
        order, hidden = joint_sets.rows(context.scene, context.scene.fresing.joints_index)
        for i in hidden:                            # task 0857c: a ready joint has one row
            if i < len(flags):
                flags[i] = 0
        neworder = [0] * len(items)
        for pos, i in enumerate(order):
            if i < len(neworder):
                neworder[i] = pos
        return flags, neworder


def _names(objs, n: int = 2) -> str:
    names = [o.get(build.PROP_NAME, o.name) for o in objs]
    return ", ".join(names[:n]) + (f" +{len(names) - n}" if len(names) > n else "")


class FRESING_PT_motion(_Panel, bpy.types.Panel):
    bl_label = "4  Motion"
    bl_order = 3

    @classmethod
    def poll(cls, context):
        return surroundings_first.has(context.scene, surroundings_first.MODEL)      # (tracks and trains too: task 0905e2)

    def draw_header(self, context):
        self.layout.label(icon="CON_ROTLIKE")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.joints)
        header_status(self.layout, plural(n, "joint") if n else "no joints")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        big(layout, "fresing.pose_reset", "Everything back to CAD position", "LOOP_BACK")
        # the state on ONE row that is always there (0380 row 20: the box that came with a Build pushed every fold
        # down): built = the button that stops it (its tooltip names the animation), else a quiet line
        row = layout.row(align=True)
        if animation.has_keys(scene):
            row.operator("fresing.anim_clear", text="Stop it to move joints by hand", icon="CANCEL")
        else:
            row.label(text="No animation built: joints move by hand", icon="INFO")


class FRESING_PT_joints(_Panel, bpy.types.Panel):
    """Task 0290: adding and setting joints in a fold of its own, like the other functions of 4 Motion."""
    bl_label = "Joints"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="CON_ROTLIKE")

    def draw_header_preset(self, context):
        n = joint_sets.count(context.scene)
        header_status(self.layout, plural(n, "joint") if n else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        if not can_edit_joints(context):                 # task 0321: Sales moves joints, it does not make them
            _draw_move_only(context, layout, s)
            return
        from .ops_motion import selected_movers
        # -- adding a joint: what moves, then the button, then a click on the pivot
        steps(layout, context, ["Click what should move (subassembly or part)",
                                "Add rotate joint or Add slide joint",
                                "Click its pivot hole or shaft in the view"],
              key="fr_how_motion", used=bool(s.joints))
        gap(layout)
        movers = selected_movers(context)
        if movers:
            wrap(layout, context, f"Selected: {_names(movers)}", icon="RESTRICT_SELECT_OFF")
            below, reason = joints.stack_info(scene, movers)
            if reason:
                wrap(layout, context, reason, icon="ERROR", alert=True)
            elif below is not None:
                wrap(layout, context, f"Adds a joint on top of '{below.name}': the moves add up", icon="LINKED")
        else:
            wrap(layout, context, "Nothing selected: click what should move", icon="RESTRICT_SELECT_ON")
        row = big_row(layout, MEDIUM)
        op = row.operator("fresing.joint_pick_axis", text="Add rotate joint", icon="CON_ROTLIKE")
        op.mode, op.kind = "NEW", "ROTATE"
        op = row.operator("fresing.joint_pick_axis", text="Add slide joint", icon="CON_LOCLIKE")
        op.mode, op.kind = "NEW", "SLIDE"
        ui_joint_sets.more_kinds(layout)         # task 0857c: a ball, a universal joint, a screw …
        from . import ui_auto_joints
        ui_auto_joints.button(layout)            # task 0754: the app looks for them

        if s.joints:
            _draw_joints(context, layout, s)


def can_edit_joints(context) -> bool:
    """Task 0321: does the workspace show adding and setting up joints? (Sales shows only moving them.)"""
    from . import workspaces
    return any(workspaces.shows(context.scene, fid) for fid in ("joints.rotate", "joints.slide", "joints.couplings"))


def _draw_move_only(context, layout, s):
    """Task 0321: the joints to move (Sales) – the list and the picked joint's slider, CAD (0) / Min / Max. Nothing
    that adds, removes or sets up a joint."""
    if not s.joints:
        missing(layout, context, "This project has no joints yet: they are made in a workspace with joints, e.g. "
                                 "Machine builder")
        return
    hint(layout, context, "Pick a joint and move it with its slider; Go to pose (Poses, below) puts the machine in a "
                          "saved pose")
    gap(layout)
    layout.template_list("FRESING_UL_joints", "", s, "joints", s, "joints_index",
                         rows=list_rows(joint_sets.count(context.scene), 2, 8))
    j = joint_sets.picked(context.scene)
    if j is None or not joints.is_valid(j):
        return
    gap(layout)
    box = layout.box()
    st = joint_sets.of(context.scene, j)
    box.label(text=st.name if st is not None else j.name, icon=st.kind.icon if st is not None else joint_icon(j))
    if st is not None and st.sliders:
        ui_joint_sets.draw_sliders(box, context, st, j, setup=False)
    if j.follows:
        wrap(box, context, f"Follows {joints.leader_words(j)}: move that joint" if not j.follows2 else
             f"Follows {joints.leader_words(j)}: move one of those", icon="LINKED", inset=12)
        return
    if loops.is_worked(j):
        wrap(box, context, loops.why_not(context.scene, j), icon="LINKED", inset=12)
        return
    if st is None:
        row = box.row(align=True)
        row.scale_y = BIG
        _value_row(row, j, "Angle" if j.kind == "ROTATE" else "Distance")
    row = box.row(align=True)
    for t, label in (("ZERO", "CAD (0)"), ("MIN", "Min"), ("MAX", "Max")):
        sub = row.row(align=True)
        sub.enabled = t == "ZERO" or (j.use_limits and not joints.is_motor(j))
        sub.operator("fresing.joint_value", text=label).target = t


def _arrow_look(context, layout):
    """Task 0551h (user tests 0550 F6): the arrows' six settings next to the arrows – the same ones as Fresing Settings >
    Colours > Joint arrows (drawn by ``ui_settings.draw_joint_arrows``: one source). A closed fold, always there."""
    from . import prefs, ui_settings
    body = fold(layout, "fr_joint_arrow_look", "Arrow look", icon="EMPTY_SINGLE_ARROW")
    if body:
        p = prefs.get()
        if p is not None:
            ui_settings.draw_joint_arrows(body, context, p)


def _draw_joints(context, layout, s):
    gap(layout)
    row = layout.row()
    row.template_list("FRESING_UL_joints", "", s, "joints", s, "joints_index", rows=list_rows(joint_sets.count(context.scene), 2, 8))
    side = row.column(align=True)
    side.operator("fresing.joint_remove", text="", icon="REMOVE")
    layout.prop(s, "show_joints", text="Show joint arrows in the view")
    _arrow_look(context, layout)

    j = joint_sets.picked(context.scene)
    if j is not None:
        gap(layout)
    if j is not None and not joints.is_valid(j):
        box = layout.box()
        box.alert = True
        wrap(box, context, "This joint is broken (its arrow was deleted). Remove it: its parts go back to their "
                           "place", icon="ERROR", alert=True, inset=12)
        box.operator("fresing.joint_remove", text="Remove joint")
    elif j is not None:
        scene = context.scene
        box = layout.box()
        row = box.row()
        st = joint_sets.of(scene, j)                 # task 0857c: a ready joint – its sliders, one of them picked
        row.label(text=j.name if st is None else st.name,
                  icon=joint_icon(j) if st is None else st.kind.icon)
        hidden = joint_show.hidden_count(scene, j)
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.label(text=f"{plural(hidden, 'part')} hidden" if hidden else "")
        below = joints.rides_on(scene, j) if st is None else joint_sets.below(scene, st)
        if below is not None and st is not None:
            wrap(box, context, f"Rides on '{below.name}'", icon="LINKED", inset=12)
        elif below is not None:
            # in a stack: the order matters for rotations, so it is shown with the swap right under it
            wrap(box, context, f"Rides on '{below.name}'", icon="LINKED", inset=12)
            sub = box.row(align=True)
            sub.enabled = not joints.swap_check(scene, j)      # the tooltip says why not
            sub.operator("fresing.joint_swap", text="Swap order", icon="UV_SYNC_SELECT")
        mech = linkages.drives(scene, j)
        if mech is not None:
            wrap(box, context, f"Drives mechanism '{mech.name}'", icon="LINKED", inset=12)
        lead = joints.leader(scene, j)
        if below is not None or mech is not None:
            gap(box, size=0.5)
        if st is not None:
            row = ui_joint_sets.draw_sliders(box, context, st, j)
        else:
            row = box.row(align=True)
            row.scale_y = BIG
            _value_row(row, j, "Angle" if j.kind == "ROTATE" else "Distance")
        if j.follows:
            # the panel stays still (owner 23 Nov 2026): the warning sits on the value row, never on a line of its own
            beyond = j.use_limits and joints.outside_limits(j, joints.get_value(j))
            limits_note(row, beyond)
        else:
            # task 0558 (0550 row 12, owner's P6 (b)): a step of the built animation asked more than its limit
            from . import clamps
            said = clamps.for_joint(scene, j.name)
            if said:
                limits_note(row, True, "Clamped", said + ". Build holds the joint at its limit: change the step, or "
                                                  "the limits (Limits, below)", keep=False)
            elif _no_go(scene, j):                      # task 0858b: a crane's boom over a no-go area
                limits_note(row, True, "No-go area", _no_go(scene, j) + ". Nothing is blocked: turn the crane on, or change "
                                                      "the area in 8 Lifting plan > Equipment", keep=False)
            elif not joints.is_motor(j):
                _plus_note(row, scene, j)           # task 0694: which way + is ("+ = up"), on the value row
        if joints.is_motor(j):
            box.label(text=f"= {joints.get_value(j) / joints.TURN:.2f} turns", icon="FORCE_VORTEX")
        if loops.is_worked(j):                       # (in place of the CAD / Min / Max row: the box stays as high)
            row = box.row(align=True)
            row.label(text="Worked out by its closed ring", icon="CON_FOLLOWPATH")
            row.operator("fresing.loop_show", text="Show ring")
        elif not j.follows:
            row = box.row(align=True)
            for t, label in (("ZERO", "CAD (0)"), ("MIN", "Min"), ("MAX", "Max")):
                sub = row.row(align=True)
                sub.enabled = t == "ZERO" or (j.use_limits and not joints.is_motor(j))
                sub.operator("fresing.joint_value", text=label).target = t
        key_row(box, context, j)                     # task 0527: your own keys, its curve in the Graph Editor
        gap(box, size=0.5)
        if not joints.is_motor(j):
            row = box.row(align=True)
            row.prop(j, "use_limits", text="Limits")
            if j.use_limits:
                if j.kind == "ROTATE":
                    row.prop(j, "rot_min", text="")
                    row.prop(j, "rot_max", text="")
                else:
                    row.prop(j, "slide_min", text="")
                    row.prop(j, "slide_max", text="")
            if not j.follows:
                ops_free_way.draw(box, context, j)           # task 0852j: from the shapes
        row = box.row(align=True)                    # task 0856e: how fast the real machine moves it (0 = not known)
        row.enabled = not loops.is_worked(j)         # (a closed ring works it out: no speed of its own)
        if j.kind == "ROTATE":
            UF.prop(row, j, "real_turn", "Real speed")
        else:
            UF.prop(row, j, "real_slide", "Real speed")
        row.menu("FRESING_MT_usual_speed", text="", icon="DOWNARROW_HLT")
        if j.kind == "ROTATE":
            box.prop(j, "is_motor")
        _draw_coupling(context, box, s, j, lead)
        for h in joints.rest_hints_for(scene, j):     # task 0558 (0550 row 14): after a new joint, at the box's end
            onto = scene.objects.get(h["onto"])
            name = onto.get(build.PROP_NAME, onto.name) if onto is not None else h["onto"]
            wrap(box, context, h["text"], icon="INFO", inset=12)
            op = box.operator("fresing.joint_sits_on", text=f"'{h['sitter']}' sits on {name}", icon="LINKED")
            op.joint, op.onto = h["sitter"], h["onto"]

        # a fold needs the full panel width, so it sits right under the box
        if st is not None:
            ui_joint_sets.draw_setup(layout, context, st)
            return
        body = fold(layout, "fr_joint_setup", "Set-up: what moves, axis, type", icon="PREFERENCES")
        if body:
            mem = joints.moved_objects(context.scene, j)
            wrap(body, context, f"Moves: {_names(mem, 3) or 'nothing'}", icon="OBJECT_DATA")
            above = joints.riders(context.scene, j)
            if above:
                names = ", ".join("'" + r.name + "'" for r in above)
                wrap(body, context, f"Carries: {names}", icon="LINKED")
            row = body.row(align=True)
            row.operator("fresing.joint_members", text="Add", icon="ADD").action = "ADD"
            row.operator("fresing.joint_members", text="Remove", icon="REMOVE").action = "REMOVE"
            row.operator("fresing.joint_members", text="Select", icon="RESTRICT_SELECT_OFF").action = "SELECT"
            hint(body, context, "Add and Remove use the selected parts")
            gap(body, size=0.5)
            row = body.row(align=True)
            from . import update_motion
            if j.motion and j.motion.get(update_motion.CHECK):
                wrap(body, context, j.motion[update_motion.CHECK] + ". Pick the axis again", icon="ERROR")
            row.label(text="Axis")
            op = row.operator("fresing.joint_pick_axis", text="", icon="EYEDROPPER")
            op.mode = "EDIT"
            row.operator("fresing.joint_flip", text="", icon="ARROW_LEFTRIGHT")
            for ax in ("X", "Y", "Z"):
                row.operator("fresing.joint_axis_preset", text=ax).axis = ax
            row = body.row(align=True)
            row.label(text="Type")
            for kind, label in (("ROTATE", "Rotate"), ("SLIDE", "Slide")):
                op = row.operator("fresing.joint_kind", text=label, depress=j.kind == kind)
                op.kind = kind
            if below is None:                         # a joint in a stack sits on the joint under it
                col = split_props(body)
                col.prop(j, "base", text="Sits on")
            if swing.offered(j):                      # task 0803c: a hoist – its load may swing
                gap(body, size=0.5)
                col = split_props(body)
                col.row(align=True).prop(j, "swing", expand=True)
                row = col.row(align=True)             # (an overhead crane of the app's own knows its rope's top)
                row.active = j.swing != "NONE" and not any(workshop_crane.PART in ob for ob in mem)
                row.prop(j, "swing_top", text="Hangs from")


def _draw_coupling(context, box, s, j, lead) -> None:
    """How the joint moves: by itself, or following another joint at a ratio (task 0012)."""
    scene = context.scene
    gap(box, size=0.5)
    if joint_sets.is_worked(scene, j):              # task 0857c: a ready joint works it out
        return
    row = box.row(align=True)
    row.operator("fresing.joint_follow", text="Moves by itself", depress=not j.follows).mode = "FREE"
    row.operator("fresing.joint_follow", text="Follows a joint", depress=bool(j.follows)).mode = "FOLLOW"
    if j.follows:
        col = split_props(box)
        col.prop_search(j, "follows", s, "joints", text="Joint", icon="LINKED")
        if lead is not None and j.couple_table:          # follows by a table (task 0080): no ratio to type
            owner = j.couple_table.split(":", 1)[-1]
            wrap(box, context, f"Follows '{lead.name}' by a table: its drum or carousel '{owner}' works it out "
                               f"({where('spools')})", icon="INFO", inset=12)
        elif lead is not None:
            from . import ui_follow                    # task 0857b: ratio or curve, a second joint, the stop
            ui_follow.draw(context, box, s, j, lead, _ratio_hint(lead, j))
        else:
            wrap(box, context, f"'{j.follows}' is not there any more: pick another joint, or Moves by itself",
                 icon="ERROR", alert=True, inset=12)
    err = j.get("_follow_error", "")
    if err:
        wrap(box, context, err, icon="ERROR", alert=True, inset=12)
    driven = joints.followers(scene, j)
    if driven:
        names = ", ".join("'" + x.name + "'" for x in driven)
        wrap(box, context, f"Drives {names}", icon="LINKED", inset=12)


def _ratio_hint(lead, j) -> str:
    """The ratio in other words: what a rolling wheel or pinion of that size does."""
    r = j.couple_ratio
    if lead.kind == "SLIDE" and j.kind == "ROTATE" and abs(r) > 1e-9:
        per_turn = 360.0 / abs(r)                     # mm of travel for one turn
        return (f"One turn every {units.show(per_turn, 'size', stored='mm', mdec=1)}: a wheel of "
                f"Ø{units.show(per_turn / 3.141592653589793, 'size', stored='mm', mdec=1)} rolling along")
    if lead.kind == "ROTATE" and j.kind == "SLIDE" and abs(r) > 1e-9:
        return (f"{units.show(abs(r), 'size', stored='mm', sig=4)} for each turn: a screw with that pitch, or a "
                f"pinion of Ø{units.show(abs(r) / 3.141592653589793, 'size', stored='mm', mdec=1)} on a rack")
    if lead.kind == j.kind and r < 0:
        return "Negative: it moves the other way (gears, gripper jaws)"
    return ""


# -----------------------------------------------------------------------------
# cylinders (task 0013)
# -----------------------------------------------------------------------------


def _mm(v: float) -> str:
    return units.show(v, "size", mdec=0)


def _op(layout, spec, **kw):
    idname, props = spec
    op = layout.operator(idname, **kw)
    for k, v in props.items():
        setattr(op, k, v)
    return op


def pick_item(layout, context, text: str, objs: list, add, drop, clear=None, keep_one: bool = False,
              empty: str = "not picked yet") -> None:
    """Task 0290: one item of a cylinder (barrel, rod, stages) with several picks: a title row with Add selected
    (and Clear), then one short row per pick with × to drop it. ``add`` / ``drop`` / ``clear``: (operator id,
    {property: value}); ``drop`` gets ``index``. ``keep_one``: the last pick has no × (a barrel needs a part)."""
    row = layout.row(align=True)
    sub = row.row()
    sub.ui_units_x = 3.4
    sub.label(text=text)
    _op(row, add, text="Add selected", icon="ADD")
    if clear is not None:
        sub = row.row(align=True)
        sub.enabled = bool(objs)
        _op(sub, clear, text="", icon="TRASH")
    if not objs:
        r = layout.row()
        r.separator(factor=2.0)
        r.label(text=empty, icon="BLANK1")
        return
    col = layout.column(align=True)
    for i, ob in enumerate(objs):
        r = col.row(align=True)
        r.separator(factor=2.0)
        r.label(text=ob.get(build.PROP_NAME, ob.name), icon="CHECKMARK")
        if keep_one and len(objs) == 1:
            r.label(text="", icon="BLANK1")
        else:
            _op(r, drop, text="", icon="X", emboss=False).index = i


def draw_cyl_picks(layout, context) -> None:
    """The barrel and the rod Add cylinder will use, each one or several picks (also in the Set-up window)."""
    s = context.scene.fresing
    for role, coll, text in (("BARREL", s.cyl_pick_barrel, "Barrel"), ("ROD", s.cyl_pick_rod, "Rod")):
        pick_item(layout, context, text, [r.obj for r in coll if r.obj is not None],
                  ("fresing.cylinder_pick_parts", {"role": role}),
                  ("fresing.cylinder_pick_parts", {"role": role, "action": "DROP"}),
                  ("fresing.cylinder_pick_parts", {"role": role, "action": "CLEAR"}))
        row = layout.row()
        row.separator(factor=2.0)
        row.operator("fresing.cylinder_pick_view", text="Pick in the view…", icon="EYEDROPPER").role = role
        if role == "BARREL" and coll:                     # task 0495: a ring or fitting fixed to the barrel
            extra = cylinders.fixed_parts(context.scene, [r.obj for r in coll if r.obj is not None],
                                     [r.obj for r in s.cyl_pick_rod if r.obj is not None])
            if extra:
                col = layout.column(align=True)
                wrap(col, context, f"Also take the {plural(len(extra), 'part')} fixed to the barrel?", icon="INFO",
                     inset=12)
                col.operator("fresing.cylinder_take_fixed", text=f"Also take {_names(extra)}", icon="ADD")


class FRESING_UL_cylinders(bpy.types.UIList):
    """Cylinders, with how far each rod is out now."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False,
                 icon="CON_STRETCHTO" if item.mode == "DRIVE" else "SPHERE" if item.ends == "BALLS" else "CON_LOCKTRACK")
        sub = row.row()
        sub.alignment = "RIGHT"
        if cylinders.is_valid(item):
            stroke = cylinders.stroke_now(context.scene, item)
            sub.alert = cylinders.outside_stroke(item, stroke)
            if item.one_part:                                # task 0857a: no stroke – does it reach both its balls?
                sub.label(text=ball_ends.short_words(cylinders.reach_over(item, stroke)) or "fits")
            else:
                sub.label(text=_mm(stroke))
        else:
            sub.label(text="(broken)", icon="ERROR")


class FRESING_PT_cylinders(_Panel, bpy.types.Panel):
    bl_label = "Cylinders"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="CON_STRETCHTO")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.cylinders)
        header_status(self.layout, plural(n, "cylinder") if n else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        steps(layout, context, [f"Click the barrel (in the view or {where('structure')}; Shift+click for several), "
                                "press Add selected under Barrel",
                                "Click the rod (one part or several), press Add selected under Rod",
                                "Add cylinder, then click the barrel's pin and the rod's pin – or the balls, when "
                                "it has ball ends",
                                "A rod of one part between two balls (a tie rod, a stabiliser): Add rod, then click it"],
              key="fr_how_cylinders", used=bool(s.cylinders))
        gap(layout)
        draw_cyl_picks(layout, context)
        gap(layout)
        big(layout, "fresing.cylinder_add", "Add cylinder (then click its 2 ends)", "CON_STRETCHTO")
        # task 0495: the reason sits next to the button, in a row that is always there (the panel stays still)
        from .ops_cylinders import add_reason
        why = add_reason(context)
        if why:
            both = bool(s.cyl_pick_barrel and s.cyl_pick_rod)      # missing a pick is a hint, a conflict a problem
            wrap(layout, context, why, icon="ERROR" if both else "INFO", inset=12, alert=both)
        else:
            hint(layout, context, "Ready: press Add cylinder, then click the barrel's pin or ball and the rod's",
                 inset=12)
        layout.operator("fresing.cylinder_rod_add", text="Add rod (one part, 2 balls: click it)", icon="SPHERE")

        if not s.cylinders:
            return
        gap(layout)
        row = layout.row()
        row.template_list("FRESING_UL_cylinders", "", s, "cylinders", s, "cylinders_index",
                          rows=list_rows(len(s.cylinders), 2, 6))
        row.column(align=True).operator("fresing.cylinder_remove", text="", icon="REMOVE")
        c = s.cylinders[s.cylinders_index] if 0 <= s.cylinders_index < len(s.cylinders) else None
        if c is None:
            return
        gap(layout)
        if not cylinders.is_valid(c):
            box = layout.box()
            box.alert = True
            wrap(box, context, "This cylinder is broken (a marker was deleted). Remove it: its parts go back to "
                               "their place", icon="ERROR", alert=True, inset=12)
            box.operator("fresing.cylinder_remove", text="Remove cylinder")
            return
        _draw_cylinder(context, layout, scene, c)


def _draw_cylinder(context, layout, scene, cyl) -> None:
    box = layout.box()
    box.label(text=cyl.name, icon="CON_STRETCHTO")
    if cyl.one_part:
        _draw_rod(context, box, scene, cyl)
        _draw_cylinder_setup(context, layout, cyl)
        return
    row = box.row(align=True)
    row.operator("fresing.cylinder_mode", text="Follows the arm", depress=cyl.mode == "FOLLOW").mode = "FOLLOW"
    row.operator("fresing.cylinder_mode", text="Drives the arm", depress=cyl.mode == "DRIVE").mode = "DRIVE"
    gap(box, size=0.5)
    j, reason = cylinders.arm_joint(scene, cyl)
    stroke = cylinders.stroke_now(scene, cyl)
    # the panel stays still (task 0290): "beyond its stroke" sits on the stroke row, never on a line of its own
    beyond = cylinders.outside_stroke(cyl, stroke)
    why = "The rod is out further than its stroke allows (or in further): check the arm's limits, or the lengths below"
    note = "Beyond stroke"
    if beyond and cyl.ends == "BALLS":                       # task 0857a: by how much, and which way
        note = ball_ends.short_words(cylinders.reach_over(cyl, stroke)).capitalize()
        why = f"{cylinders.reach_problem(cyl, stroke)}. Check the joints' limits, or the lengths below"
    if cyl.mode == "DRIVE" and j is not None:
        row = box.row(align=True)
        row.scale_y = BIG
        row.prop(cyl, "stroke", text="Stroke")
        limits_note(row, beyond, note, why)
        row = box.row(align=True)
        for t, text in (("IN", "Fully in"), ("CAD", "CAD"), ("OUT", "Fully out")):
            row.operator("fresing.cylinder_stroke", text=text).target = t
        wrap(box, context, f"Turns '{j.name}' to match" if j.kind == "ROTATE" else f"Slides '{j.name}' to match",
             icon="LINKED", inset=12)
    else:
        row = box.row(align=True)
        row.label(text=f"Stroke {_mm(stroke)} of {_mm(cyl.full_stroke)}", icon="CON_LOCKTRACK")
        limits_note(row, beyond, note, why, keep=False)
        if cyl.mode == "DRIVE" or j is None:
            wrap(box, context, reason, icon="ERROR" if cyl.mode == "DRIVE" else "INFO", alert=cyl.mode == "DRIVE",
                 inset=12)
    gap(box, size=0.5)
    col = split_props(box)
    col.prop(cyl, "closed_length", text="Closed length")
    col.prop(cyl, "full_stroke", text="Full stroke")
    row = box.row(align=True)
    row.operator("fresing.cylinder_estimate", text="From the model", icon="MOD_LENGTH")
    sub = row.row()
    sub.alignment = "RIGHT"
    sub.label(text="measured" if cyl.measured else "rough guess", icon="CHECKMARK" if cyl.measured else "QUESTION")
    wrap(box, context, f"{'Ball to ball' if cyl.ends == 'BALLS' else 'Pin to pin'} now: "
                       f"{_mm(cylinders.length_now(cyl))}", inset=12)
    _draw_cylinder_setup(context, layout, cyl)


def _draw_rod(context, box, scene, cyl) -> None:
    """A rod of one part (task 0857a): whether it reaches both its balls, on a row that is always there."""
    over = cylinders.reach_over(cyl, cylinders.stroke_now(scene, cyl))
    row = box.row(align=True)
    row.label(text=f"Rod of {_mm(cylinders.length_cad(cyl))}" + ("" if over else ": it fits"), icon="SPHERE")
    limits_note(row, bool(over), ball_ends.short_words(over).capitalize(),
                f"{cylinders.reach_problem(cyl, cylinders.stroke_now(scene, cyl))}. Something that moves its ends does "
                "not move them together: check the joints, or let one follow the other", keep=False)
    hint(box, context, "It follows the two parts its ends sit in", inset=12)


def _draw_cylinder_setup(context, layout, cyl) -> None:
    balls = cyl.ends == "BALLS"
    body = fold(layout, "fr_cylinder_setup", "Set-up: parts and pins", icon="PREFERENCES")
    if body:
        roles = (("BARREL", "Barrel", cylinders.barrel_objs(cyl)), ("ROD", "Rod", cylinders.rod_objs(cyl)),
                 ("STAGES", "Stages", cylinders.stage_objs(cyl)))
        if cyl.one_part:
            roles = (("BARREL", "Rod", cylinders.barrel_objs(cyl)),)
        for role, text, objs in roles:
            pick_item(body, context, text, objs, ("fresing.cylinder_parts", {"action": role}),
                      ("fresing.cylinder_parts", {"action": "DROP", "role": role}),
                      ("fresing.cylinder_parts", {"action": "NO_STAGES"}) if role == "STAGES" else None,
                      keep_one=role != "STAGES", empty="none")
        gap(body, size=0.5)
        what = ("First ball", "Other ball") if cyl.one_part else ("Barrel ball", "Rod ball") if balls else ("Barrel pin",
                                                                                                         "Rod pin")
        for action, text, ob in (("BARREL_PIN", what[0], cyl.frame.parent), ("ROD_PIN", what[1], cyl.pin.parent)):
            row = body.row()
            sub = row.row(align=True)
            sub.ui_units_x = 5.4
            sub.operator("fresing.cylinder_parts", text=text, icon="RESTRICT_SELECT_OFF").action = action
            wrap(row, context, ob.get(build.PROP_NAME, ob.name) if ob is not None else "-", inset=135)
        hint(body, context, "These buttons use the selected parts")
        if balls:
            hint(body, context, f"It turns the shortest way from how it was drawn on '{cylinders.label(cyl.frame.parent)}': "
                                "it does not spin about its own line")
            turned = ball_ends.turn_words(cyl.name, ball_pick.turned_now(cyl))
            if turned:
                wrap(body, context, turned, icon="ERROR", alert=True, inset=12)
        gap(body, size=0.5)
        row = body.row(align=True)
        row.operator("fresing.cylinder_pins", text="Ends again" if balls else "Pins again", icon="EYEDROPPER")
        row.operator("fresing.cylinder_parts", text="Select parts", icon="RESTRICT_SELECT_OFF").action = "SELECT"


# -----------------------------------------------------------------------------
# mechanisms (task 0014)
# -----------------------------------------------------------------------------

MECH_STEPS = {
    "SCISSOR": ["Click the base (the frame it stands on), press Base",
                f"Select every arm and the platform (Shift+click in the view or in {where('structure')})",
                "Add mechanism: the pins and the rollers are found by themselves",
                "Set the height (or the drive angle) below"],
    "FOURBAR": ["Click the base (the part the two arms turn on), press Base",
                "Select the crank, the coupler and the rocker; click the one that drives last",
                "Add mechanism: the four pins are found by themselves"],
    "SLIDER": ["Click the base (with the crank's bearing and the guide), press Base",
               "Select the crank, the rod and the slider; click the crank last",
               "Add mechanism: the pins and the slide are found by themselves"],
    "OTHER": ["Click the base, press Base",
              "Select every moving link (each a subassembly); click the one that drives last",
              "Add mechanism: pins are found where two links share a hole or shaft"],
}


def _mech_icon(m) -> str:
    return {"SCISSOR": "SORT_DESC", "FOURBAR": "MOD_SIMPLEDEFORM", "SLIDER": "CON_LOCLIKE"}.get(m.kind, "LINKED")


class FRESING_UL_mechanisms(bpy.types.UIList):
    """Mechanisms, with the height of a scissor lift or the drive joint's value."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon=_mech_icon(item))
        sub = row.row()
        sub.alignment = "RIGHT"
        if not linkages.is_valid(item):
            sub.label(text="(broken)", icon="ERROR")
        elif item.status:
            sub.label(text="", icon="ERROR")
        elif linkages.has_height(item):
            sub.label(text=_mm(linkages.height_now(context.scene, item)))


class FRESING_PT_mechanisms(_Panel, bpy.types.Panel):
    bl_label = "Mechanisms"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="LINKED")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.mechanisms)
        header_status(self.layout, plural(n, "mechanism") if n else "none")

    def draw(self, context):
        from .ops_linkages import picked_links
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        layout.prop(s, "mech_kind", text="Type")
        steps(layout, context, MECH_STEPS.get(s.mech_kind, MECH_STEPS["OTHER"]),
              key="fr_how_mechanisms", used=bool(s.mechanisms))
        if hasattr(bpy.types, "FRESING_OT_setup_window"):      # the same steps one at a time, in a window of its own
            layout.operator("fresing.setup_window", text="Set-up window…", icon="WINDOW").kind = "MECH"
        gap(layout)
        row = layout.row(align=True)
        sub = row.row(align=True)
        sub.ui_units_x = 3.6
        sub.operator("fresing.mechanism_pick_base", text="Base", icon="RESTRICT_SELECT_OFF")
        if s.mech_base is not None:
            wrap(row, context, linkages.label(s.mech_base), icon="CHECKMARK", inset=120)
            row.operator("fresing.mechanism_pick_base", text="", icon="X").clear = True
        else:
            row.label(text="rest of the subassembly", icon="BLANK1")
        links = picked_links(context)
        if links:
            wrap(layout, context, f"Links: {plural(len(links), 'subassembly')} selected ({_names(links)})",
                 icon="RESTRICT_SELECT_OFF")
        else:
            wrap(layout, context, "No links selected: select the moving parts", icon="RESTRICT_SELECT_ON")
        gap(layout)
        big(layout, "fresing.mechanism_add", "Add mechanism", "LINKED")

        if not s.mechanisms:
            return
        gap(layout)
        row = layout.row()
        row.template_list("FRESING_UL_mechanisms", "", s, "mechanisms", s, "mechanisms_index",
                          rows=list_rows(len(s.mechanisms), 2, 6))
        row.column(align=True).operator("fresing.mechanism_remove", text="", icon="REMOVE")
        mech = s.mechanisms[s.mechanisms_index] if 0 <= s.mechanisms_index < len(s.mechanisms) else None
        if mech is None:
            return
        gap(layout)
        if not linkages.is_valid(mech):
            box = layout.box()
            box.alert = True
            wrap(box, context, f"This mechanism is broken: {linkages.broken_reason(scene, mech)}. Remove it: its "
                               "parts go back to their place", icon="ERROR", alert=True, inset=12)
            box.operator("fresing.mechanism_remove", text="Remove mechanism")
            return
        _draw_mechanism(context, layout, scene, mech)


def _draw_mechanism(context, layout, scene, mech) -> None:
    box = layout.box()
    box.label(text=f"{mech.name} ({linkages.kind_label(mech.kind)})", icon=_mech_icon(mech))
    j = linkages.input_joint(scene, mech)
    if linkages.has_height(mech):
        row = box.row(align=True)
        row.scale_y = BIG
        row.enabled = not j.follows
        row.prop(mech, "height", text="Height")
        row = box.row(align=True)
        row.enabled = not j.follows
        if linkages.has_ends(scene, mech):
            for t, text in (("LOW", "Lowest"), ("CAD", "CAD"), ("HIGH", "Highest")):
                row.operator("fresing.mechanism_height", text=text).target = t
            lo, hi = linkages.height_range(scene, mech)
            wrap(box, context, f"Height {_mm(lo)} … {_mm(hi)} (pin to pin, within the drive joint's limits)", inset=12)
        else:                       # task 0767 (0757 point 1): open slots – no ends found; the same two rows
            row.operator("fresing.mechanism_height", text="CAD").target = "CAD"
            op = row.operator("fresing.mechanism_drive_joint", text="Type the limits", icon="DRIVER_DISTANCE")
            op.limits = True
            wrap(box, context, "No lowest or highest found (the rollers run in open slots?): type the drive "
                               "joint's limits", icon="INFO", inset=12)
        gap(box, size=0.5)
    row = box.row(align=True)
    _value_row(row, j, "Drive angle" if j.kind == "ROTATE" else "Drive")
    row.operator("fresing.mechanism_drive_joint", text="", icon="CON_PIVOT")
    if j.follows:
        wrap(box, context, f"'{j.name}' follows '{j.follows}': move that one", icon="LINKED", inset=12)
    else:
        wrap(box, context, f"Moved by joint '{j.name}' (also in poses, animation steps, by a cylinder)",
             icon="CON_PIVOT", inset=12)
    if mech.status:
        wrap(box, context, mech.status, icon="ERROR", alert=True, inset=12)
    body = fold(layout, "fr_mechanism_setup", "Set-up: links and pins", icon="PREFERENCES")
    if body:
        d = linkages.setup(mech)
        wrap(body, context, f"{plural(len(mech.links) - 1, 'link')}, {plural(len(d.get('pins', [])), 'pin')}"
                            + (f", {plural(len(d['slots']), 'roller')}" if d.get("slots") else "")
                            + (f", {plural(len(d['slides']), 'slider')}" if d.get("slides") else ""),
             icon="INFO")
        for k, ln in enumerate(mech.links):
            if k == 0:
                wrap(body, context, f"Base: {linkages.label(mech.base) if mech.base else '-'}", icon="BLANK1")
                continue
            wrap(body, context, f"{k}. {ln.name}" + ("  (drive)" if ln.empty is None else ""), icon="BLANK1")
        gap(body, size=0.5)
        body.operator("fresing.mechanism_select", text="Select parts", icon="RESTRICT_SELECT_OFF")


class FRESING_UL_poses(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="ARMATURE_DATA")
        use_button(row, "fresing.pose_apply", item.name)


class FRESING_PT_poses(_Panel, bpy.types.Panel):
    bl_label = "Poses & exploded views"
    bl_parent_id = "FRESING_PT_motion"

    def draw_header(self, context):
        self.layout.label(icon="ARMATURE_DATA")

    def draw_header_preset(self, context):
        n = len(context.scene.fresing.poses)          # the long title leaves room for the number alone
        header_status(self.layout, str(n) if n else "none")

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "A pose keeps every joint position and moved part. + saves the model as it is now.")
        gap(layout)
        row = layout.row()
        row.template_list("FRESING_UL_poses", "", s, "poses", s, "poses_index", rows=list_rows(len(s.poses), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.pose_save", text="", icon="ADD")
        col.operator("fresing.pose_remove", text="", icon="REMOVE")
        col.operator("fresing.pose_update", text="", icon="FILE_REFRESH")

        from . import workspaces
        if not workspaces.shows(context.scene, "poses.explode"):       # e.g. the workspace CNC & machining
            return
        gap(layout, line=True)
        layout.label(text="Exploded views", icon="FULLSCREEN_EXIT")
        box = layout.box()                                     # task 0480c (O1): the window holds the exploded views
        n = len(s.exploded_views)
        wrap(box, context, f"{plural(n, 'exploded view')} in this project" if n else
             "Explode in one click, then move any part by hand", icon="OUTLINER_OB_GROUP_INSTANCE", inset=12)
        gap(box, size=0.5)
        big(box, "fresing.xv_window", "Exploded views…", "FULLSCREEN_EXIT")
        box.operator("fresing.xv_from_pose", icon="ARMATURE_DATA")   # greyed unless the pose moved parts apart


# =============================================================================
# saved scenes (under 5 Scene & Render)
# =============================================================================


class FRESING_UL_shots(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        active = context.scene.fresing.active_shot == item.name
        row.prop(item, "name", text="", emboss=False, icon="RADIOBUT_ON" if active else "RADIOBUT_OFF")
        use_button(row, "fresing.shot_apply", item.name)

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        flags = [0 if it.get("fr_queue_only") else self.bitflag_filter_item for it in items]
        if self.filter_name:
            needle = self.filter_name.lower()
            flags = [f if needle in it.name.lower() else 0 for f, it in zip(flags, items)]
        return flags, []


class FRESING_PT_shots(_Panel, bpy.types.Panel):
    bl_label = "Saved scenes"
    bl_parent_id = "FRESING_PT_scene"

    def draw_header(self, context):
        self.layout.label(icon="SCENE_DATA")

    def draw_header_preset(self, context):
        n = sum(1 for sh in context.scene.fresing.shots if not sh.get("fr_queue_only"))
        header_status(self.layout, plural(n, "scene") if n else "none")

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "Colours, pose, visibility, camera, background, weather and the picture's size and "
                              "quality under one name. + saves how it looks now; Use sets all of it.")
        gap(layout)
        n = sum(1 for sh in s.shots if not sh.get("fr_queue_only"))
        row = layout.row()
        row.template_list("FRESING_UL_shots", "", s, "shots", s, "shots_index", rows=list_rows(n, 2, 6))
        col = row.column(align=True)
        col.operator("fresing.shot_save", text="", icon="ADD")
        col.operator("fresing.shot_remove", text="", icon="REMOVE")
        col.operator("fresing.shot_update", text="", icon="FILE_REFRESH")
        if 0 <= s.shots_index < len(s.shots) and not s.shots[s.shots_index].get("fr_queue_only"):
            shot = s.shots[s.shots_index]
            gap(layout)
            box = layout.box()

            col = split_props(box)
            col.prop(shot, "camera", text="Camera")
            row = col.row(align=True)                          # task 0480f: the exploded view it shows, and how far
            row.prop_search(shot, "xview", s, "exploded_views", text="Exploded view", icon="FULLSCREEN_ENTER")
            sub = row.row(align=True)
            sub.active = bool(shot.xview)
            sub.ui_units_x = 3.2
            sub.prop(shot, "xview_shown", text="")
            from . import sales                                # task 0517 (V7): everything Use sets, line by line
            info = box.column(align=True)                      # names can be long: wrapped, never cut off
            info.label(text="Use sets:", icon="CHECKMARK")
            for line in sales.use_lines(context.scene, shot):
                wrap(info, context, line, inset=12)
        gap(layout)
        row = big_row(layout, MEDIUM)
        op = row.operator("fresing.queue_add", text="Queue this", icon="ADD")
        op.kind = "SHOT"
        op = row.operator("fresing.queue_add", text="Queue all", icon="DOCUMENTS")
        op.kind = "ALL_SHOTS"


# =============================================================================
# 6 Animation
# =============================================================================

BUILD_HINT = "Not built yet: Build & play is at the top left."     # task 0278: on the left panel only

def _kind_icon(kind: str) -> str:
    """The icon of a step kind (task 0585g: its file in ``blender/steps/`` says it)."""
    return step_kinds.icon(kind)


def _beyond_limits(j, b) -> str:
    """Task 0460 (B4 row 24): '' when a Move joint step's To (and From, unless From where it is) lie inside the joint's
    limits; else what Build does about it ("To 400° is beyond them: it stops at 38°")."""
    a, z = animation._block_values(j, b)
    unit = joints.unit_label(j.kind)
    unit = unit if unit == "°" else " " + unit
    out = []
    for word, v in (("To", z),) + ((("From", a),) if not b.use_from else ()):
        if joints.outside_limits(j, v):
            out.append(f"{word} {joints.to_display(j.kind, v):.0f}{unit} is beyond them: it stops at "
                       f"{joints.to_display(j.kind, joints.clamp(j, v)):.0f}{unit}")
    return "; ".join(out)


def _follower_note(context, box, scene, j) -> bool:
    """A step cannot move a joint that follows another one: say which one to move instead."""
    if loops.is_worked(j):                           # task 0857f
        wrap(box, context, loops.why_not(scene, j), icon="ERROR", alert=True, inset=12)
        return True
    if j is None or not j.follows:
        return False
    top = joints.driver_of(scene, j)
    who = " or ".join(f"'{t.name}'" for t in joints.tops(scene, j)) if top is not None else "the joint it follows"
    wrap(box, context, f"'{j.name}' follows another joint and moves with it: pick {who} here instead",
         icon="ERROR", alert=True, inset=12)
    return True


class FRESING_UL_anims(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="RENDER_ANIMATION")
        sub = row.row()
        sub.alignment = "RIGHT"
        from . import video                        # task 0851b: the film's one length, cards included
        sub.label(text=f"{video.film_length(item)[0]:.1f} s")


def _secs(t: float) -> str:
    """Seconds in a list row, as short as they go: "2", "2.5" (the step's name needs the room)."""
    return f"{t:.1f}".rstrip("0").rstrip(".")


def _time_row(col, by_rule: bool, alert: bool = False):
    """Task 0480b: one row "Starts [After above] [2.00]" – the rule, then the time; the time is greyed when the rule
    sets it (it shows the worked-out number; task 0767: a time typed there switches the rule to At a time / Own time).
    Returns (row for the rule, row for the time)."""
    row = col.row(align=True)
    row.alert = alert
    rule = row.row(align=True)
    sub = row.row(align=True)
    sub.active = not by_rule                   # task 0767: greyed, yet a time typed there switches the rule
    sub.ui_units_x = 2.6                       # (the rule's words get the rest of the width)
    return rule, sub


class FRESING_UL_blocks(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        kind = step_kinds.get(item.kind)
        if kind is not None and kind.picks_joint and item.joint:
            j = context.scene.fresing.joints.get(item.joint)
            row.alert = j is not None and (bool(j.follows) or loops.is_worked(j))          # it would do nothing: the details say why
        row.prop(item, "enabled", text="")
        row.label(text=animation.block_label(item), icon=_kind_icon(item.kind))
        from . import ui_review_film
        ui_review_film.row_count(row, context.scene, "step", item, data)
        sub = row.row()
        sub.alignment = "RIGHT"
        if not animation.is_instant(item):
            text = f"{_secs(item.start)}–{_secs(item.start + item.duration)} s"
            tail = float(getattr(data, "tail", 0.0) or 0.0)
            if getattr(item, "length_rule", "") == "WHOLE" and tail > 0.0:
                text += f" · {_secs(tail)} s hold"      # task 0558 (0550): "To the end" ends before the film's hold
            sub.label(text=text)
        else:
            sub.label(text=f"at {_secs(item.start)} s")


def _draw_product_video(layout, context, window: bool = False) -> None:
    """The one-click product video (task 0101): the button and its options in a fold. ``window`` (Make > Product
    video's own window, 0328 row 34): the options shown open, no fold – the window is there for them."""
    from . import product_video
    scene = context.scene
    s = scene.fresing
    body = layout.column() if window else fold(layout, "fr_product_video", "Product video settings", "FILE_MOVIE")
    if body:
        col = split_props(body)
        col.prop(s, "pv_seconds", text="Length")
        col.prop(s, "pv_sub", text="Take apart")
        col.prop(s, "pv_motions", text="Motions to show")
        col.prop(s, "pv_title_on", text="Title card")
        if s.pv_title_on:
            col.prop(s, "pv_title", text="Title")
        col.prop(s, "pv_end_on", text="End card")
        col.prop(s, "pv_captions", text="Captions")
        wrap(body, context, "Picture shape and the logo, colours and contact line come from the animation's own "
                            f"settings and {where('brand')}.", icon="INFO", inset=12)
    big(layout, "fresing.product_video", "Make a product video", "FILE_MOVIE")
    a = product_video.find_animation(scene)
    if a is not None:
        wrap(layout, context, f"'{a.name}' is {product_video.length_text(a)}. Then Render animation "
                              "(Make, top right).",
             icon="INFO", inset=12)
    from . import ui_video                                              # task 0566: the Time test, as 6 Animation's
    ui_video.draw_output_time_test(layout, context, a, "PRODUCT", None)


def _essentials_hint(layout, context) -> None:
    """Task 0852d: Essentials stays short – one line says where the film's other things are."""
    if workspaces.current(context.scene).key != "essentials" or workspaces.shows(context.scene, "animation.clash"):
        return
    gap(layout)
    hint(layout, context, "Title card, logo and clash check are in the Animator workspace")
    layout.operator("fresing.workspace_pick", text="Switch to Animator", icon="RENDER_ANIMATION").name = "Animator"


class FRESING_PT_animation(_Panel, bpy.types.Panel):
    bl_label = "6  Animation"
    bl_order = 5
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return surroundings_first.has(context.scene, surroundings_first.MODEL)      # (tracks and trains too: task 0905e2)

    def draw_header(self, context):
        self.layout.label(icon="RENDER_ANIMATION")

    def draw_header_preset(self, context):
        a = animation.active(context.scene)
        from . import video
        header_status(self.layout, f"{video.film_length(a)[0]:.1f} s" if a is not None else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        steps(layout, context, [f"Make joints and poses in {where('motion')}",
                                "+ below adds an animation",
                                "Add steps: joint moves, poses, camera, show/hide",
                                "Build & play, then Render animation"],
              key="fr_how_animation", used=any(len(x.blocks) for x in s.animations))
        gap(layout)
        _draw_product_video(layout, context)
        gap(layout)
        row = layout.row()
        row.template_list("FRESING_UL_anims", "", s, "animations", s, "animations_index",
                          rows=list_rows(len(s.animations), 1, 4))
        col = row.column(align=True)
        col.operator("fresing.anim_add", text="", icon="ADD")
        col.operator("fresing.anim_remove", text="", icon="REMOVE")
        a = animation.active(scene)
        if a is None:
            _essentials_hint(layout, context)
            return
        col = split_props(layout)
        col.prop(a, "start_shot_pick", text="Start scene", icon="SCENE_DATA")     # task 0480b: the newest first
        col.prop(a, "fps", text="Frame rate")
        col.prop(a, "tail", text="Hold at end (s)")

        # -- steps and the selected step
        gap(layout)
        layout.label(text="Steps (overlaps play together)", icon="SEQ_STRIP_DUPLICATE")
        row = layout.row()
        row.template_list("FRESING_UL_blocks", "", a, "blocks", a, "blocks_index",
                          rows=list_rows(len(a.blocks), 3, 8))
        col = row.column(align=True)
        col.menu("FRESING_MT_block_add", text="", icon="ADD")          # task 0480e: the kinds + Ready-made
        col.operator("fresing.block_remove", text="", icon="REMOVE")
        col.separator()
        col.operator("fresing.block_move", text="", icon="TRIA_UP").direction = "UP"
        col.operator("fresing.block_move", text="", icon="TRIA_DOWN").direction = "DOWN"
        col.operator("fresing.block_duplicate", text="", icon="DUPLICATE")
        layout.prop(s, "anim_bars", text="Steps on the time line", icon="SEQ_STRIP_META")   # task 0480d
        row = layout.row(align=True)                          # task 0856c (the same switch is in the time line's header)
        row.active = s.anim_bars
        row.label(text="Drawn as")
        row.prop(s, "bars_view", expand=True)
        from . import more_rows                               # task 0856f (it is in the time line's header too)
        more_rows.button(layout, context, " on the time line")

        if 0 <= a.blocks_index < len(a.blocks):
            b = a.blocks[a.blocks_index]
            gap(layout)
            box = layout.box()
            wrap(box, context, animation.block_label(b), icon=_kind_icon(b.kind), inset=12)
            col = split_props(box)
            kind = step_kinds.get(b.kind)                 # task 0585g: each kind draws its own rows (blender/steps/)
            if kind is not None and kind.draw is not None:
                kind.draw(context, box, col, scene, a, b)
            gap(box, size=0.5)
            col = split_props(box)
            by_start, by_length = animation.follows_rules(b)        # task 0480b: Starts / Lasts beside the times
            problem = animation.time_problem(a, b)
            rule, time = _time_row(col, by_start)
            rule.prop(b, "start_rule", text="Starts")
            time.prop(b, "start_typed", text="")
            length = kind.length if kind is not None else step_kinds.LASTS
            if length == step_kinds.PROGRAM:
                pass                                # its length follows from the program (shown above)
            elif length == step_kinds.PARTS:
                step_rows.easing_row(col, b)                # its length follows from the parts (shown above)
            elif not animation.is_instant(b):
                rule, time = _time_row(col, by_length, alert=bool(problem))
                rule.prop(b, "length_rule", text="Lasts")
                time.prop(b, "duration_typed", text="")
                if kind is not None and kind.draw_motion is not None:
                    kind.draw_motion(col, b)        # (a camera's path ticks and blend, a motor's ramp)
                else:
                    step_rows.easing_row(col, b)
            col.prop(b, "name", text="Label")
            said, fast = real_speed.note(scene, a, b)               # task 0856e: always there once a speed is known
            if said:                                                # (amber, never refused)
                wrap(box, context, said, icon="STRIP_COLOR_02" if fast else "TIME", inset=12)
            problem = problem or hold_problem(a, b)                 # task 0694: the hold of a take-apart lost
            if problem:                             # (rare: at the bottom of the box, so nothing above it moves)
                wrap(box, context, problem, icon="ERROR", alert=True, inset=12)
            if kind is None or not kind.own_limits_line:      # task 0558: a joint step says it on its Limits line
                from . import clamps
                for said in clamps.for_step(scene, b):          # (after a Build only: at the bottom of the box)
                    wrap(box, context, said, icon="ERROR", alert=True, inset=12)

        # -- check it: Build & play is on the left panel (task 0278: once, top left); here the state and the X
        gap(layout)
        if s.anim_baked:
            row = layout.row(align=True)
            if animation.is_stale(scene):                               # task 0422 (0456 row 4): a step changed
                row.label(text="Built · changed – Build & play", icon="ERROR")
            elif scene.get(animation.KEPT) or animation.edited_now(scene):   # 0380 row 27, hunt 10 row 18
                row.label(text="Built with your own keys", icon="CHECKMARK")
            else:
                row.label(text="Built · Space plays it again", icon="CHECKMARK")
            row.operator("fresing.anim_clear", text="", icon="X")       # its tooltip says what it clears
        else:
            kept = animation.kept_edits(scene, a.name)                  # (in the hint's place: the panel stays still)
            if kept:                                                    # hunt 10 row 18: a way to let them go
                row = layout.row(align=True)
                hint(row, context, f"Your own keys of {', '.join(kept)} come back at the next Build & play",
                     inset=70)
                row.operator("fresing.anim_forget", text="Forget", icon="TRASH").name = a.name
            else:
                hint(layout, context, BUILD_HINT)
        layout.operator("fresing.anim_fit_camera", text="Fit camera to the whole motion", icon="FULLSCREEN_ENTER")
        if workspaces.blender_ui(scene):                                # Full access (0380 row 17)
            layout.operator("fresing.anim_graph", text="Edit keys in the Graph Editor", icon="GRAPH")

        # -- the video
        gap(layout)
        layout.label(text="Video", icon="FILE_MOVIE")
        box = layout.box()
        col = split_props(box)
        col.prop(a, "out_resolution", text="Size")
        col.prop(a, "out_format", text="Shape")
        col.prop(a, "video", text="File")
        from . import quick_look                                 # task 0852c: where Fast preview is the slow one
        quick_look.draw_quality(col, a)
        from . import video
        secs, frames, _cards = video.film_length(a)
        box.label(text=f"{secs:.1f} s · {frames} frames", icon="TIME")
        box.label(text=animation.camera_words(scene, a, ui._chars_per_line(context, 40)), icon="VIEW_CAMERA")  # 0852b
        from . import ui_video                                          # task 0559: progress, Stop, the offer
        ui_video.draw_time_test(box, context, a)
        gap(box, size=0.5)
        op = box.operator("fresing.queue_add", text=f"Time test: {a.name}", icon="SORTTIME")
        op.kind, op.name, op.start = "TEST", a.name, True
        from . import film_check                                        # task 0852h: the clash check in its place
        if not film_check.draw_row(box, context, MEDIUM):
            op = big(box, "fresing.queue_add", "Render animation", "RENDER_ANIMATION")
            op.kind, op.name, op.start = "ANIMATION", a.name, True
        from . import ui_video                                          # task 0514 (V5): the short clip
        gap(box, size=0.5)
        ui_video.draw_email_clip(box, context)
        _essentials_hint(layout, context)


# =============================================================================
# 7 Render queue
# =============================================================================

_STATUS_ICON = {"WAITING": "TIME", "RUNNING": "RENDER_ANIMATION", "DONE": "CHECKMARK", "FAILED": "ERROR",
                "STOPPED": "CANCEL"}
_JOB_ICON = {"STILL": "IMAGE_DATA", "ANIMATION": "RENDER_ANIMATION", "TEST": "SORTTIME"}
QUEUE_ROW_INSET = 70        # px of a queue row that hold no words: its icon, the list's frame, the buttons beside it


class FRESING_UL_queue(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.alert = item.status == "FAILED"
        if not queue.may_change(context.scene, item):   # task 0551a: the Client view – another project's job, greyed
            row.active = False
        # the icon says what kind of job it is, so the name has the row ("Animation: Luff and tra…" was cut off);
        # the box under the list shows the whole label
        text = item.label.split(": ", 1)[-1]
        if item.kind == "TEST":                      # task 0822: only its icon told it from the video
            text = f"Time test · {text}"
        if queue.several_projects(context.scene):    # task 0515 (V9): the PC's one queue – each row names its project
            text += f" · {queue.project_label(item)}"
        row.label(text=text, icon=_JOB_ICON.get(item.kind, "DOT"))
        sub = row.row()
        sub.alignment = "RIGHT"
        # task 0445 (B4 row 15): quality, size and the time left on every row – "Draft · 480 × 270 · 23 % · 6 min left"
        # task 0703 (0663 row 13): shorter words when the job's name would be cut ("E-mai…")
        again = item.status in ("STOPPED", "FAILED") and queue.may_change(context.scene, item)
        room = ui._chars_per_line(context, QUEUE_ROW_INSET + (20 if again else 0)) - len(text) - 3
        sub.label(text=queue.row_words(context.scene, item, room=room))
        if again:                                    # task 0852g: Start queue leaves it out until this is pressed
            row.operator("fresing.queue_again", text="", icon="FILE_REFRESH", emboss=False).job_id = item.job_id


def _queue_status(scene) -> tuple[str, str, bool]:
    s = scene.fresing
    run = [j for j in s.queue if j.status == "RUNNING"]
    if run and not queue.is_running(scene):         # task 0703: a renderer that is gone renders nothing
        run = []
    if run:
        if queue.stopping(scene):
            return "stopping…", "NONE", False
        first = queue_words.picture_state(run[0].message, run[0].progress)      # task 0852g
        return first or f"{run[0].progress:.0f}% done", "NONE", False
    wait = sum(1 for j in s.queue if j.status in ("WAITING", "RUNNING"))   # RUNNING here: none renders
    failed = sum(1 for j in s.queue if j.status == "FAILED")
    if failed:
        return f"{failed} failed", "NONE", True
    if wait:
        return f"{wait} waiting", "NONE", False
    stopped = sum(1 for j in s.queue if j.status == "STOPPED")
    if stopped:
        return f"{stopped} stopped", "NONE", False
    if s.queue:
        return "all done", "NONE", False
    return "empty", "NONE", False


def _draw_every_scheme(layout, context, scene) -> None:
    """Every paint scheme (task 0074): the same animation or picture once per ticked scheme."""
    s = scene.fresing
    ticked = sum(1 for sch in s.schemes if sch.queue_on)
    title = "Every paint scheme" + (f" ({ticked} of {len(s.schemes)})" if s.schemes else "")
    body = fold(layout, "fr_queue_schemes", title, icon="COLOR")
    if body is None:
        return
    if not s.schemes:
        missing(body, context, f"No paint schemes yet ({where('schemes')})", op="fresing.scheme_save",
                op_text="Save paint scheme", op_icon="ADD")
        body.operator("fresing.scheme_from_ral", text="New scheme from RAL numbers…", icon="ADD")   # task 0517 (S5)
        return
    row = body.row(align=True)
    row.label(text="Render in:")
    row.operator("fresing.queue_schemes_tick", text="All").on = True
    row.operator("fresing.queue_schemes_tick", text="None").on = False
    flow = body.grid_flow(columns=2, even_columns=True, align=True)
    for sch in s.schemes:
        flow.prop(sch, "queue_on", text=sch.name)
    body.operator("fresing.scheme_from_ral", text="New scheme from RAL numbers…", icon="ADD")   # task 0517 (S5)
    a = animation.active(scene)
    gap(body, size=0.5)
    row = big_row(body, MEDIUM)
    sub = row.row(align=True)
    sub.enabled = ticked > 0 and a is not None
    sub.operator("fresing.queue_schemes", text="Animation", icon="RENDER_ANIMATION").kind = "ANIMATION"
    sub = row.row(align=True)
    sub.enabled = ticked > 0 and scene.camera is not None
    sub.operator("fresing.queue_schemes", text="Current view", icon="IMAGE_DATA").kind = "STILL"
    if a is not None and ticked:
        wrap(body, context, f"'{a.name}' × {plural(ticked, 'scheme')}", icon="INFO")


class FRESING_PT_queue(_Panel, bpy.types.Panel):
    bl_label = "7  Render queue"
    bl_order = 6
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        from . import surroundings_first as SF        # task 0746
        return SF.has(context.scene, SF.ANYTHING)

    def draw_header(self, context):
        self.layout.label(icon="SEQUENCE")

    def draw_header_preset(self, context):
        text, icon, alert = _queue_status(context.scene)
        if text:
            header_status(self.layout, text, icon=icon, alert=alert)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        from . import ui_server
        running = queue.is_running(scene)
        row = layout.row(align=True)
        op = row.operator("fresing.queue_add", text="Current view", icon="ADD")
        op.kind = "STILL"
        op = row.operator("fresing.queue_add", text="All scenes", icon="DOCUMENTS")
        op.kind = "ALL_SHOTS"
        a = animation.active(scene)
        row = layout.row(align=True)
        row.enabled = a is not None
        op = row.operator("fresing.queue_add", text=f"Animation '{a.name}'" if a is not None
                          else "Animation (make one in 6 Animation)", icon="RENDER_ANIMATION")
        op.kind, op.start = "ANIMATION", False       # task 0445 (B4 row 4): a video can wait for the night
        if a is not None:
            op.name = a.name
        from . import ui_locations
        ui_locations.draw_save_to(layout, context, scene)            # task 0272
        _draw_every_scheme(layout, context, scene)
        gap(layout)
        row = layout.row()
        row.template_list("FRESING_UL_queue", "", s, "queue", s, "queue_index", rows=list_rows(len(s.queue), 3, 8))
        col = row.column(align=True)
        col.operator("fresing.queue_remove", text="", icon="REMOVE")
        col.operator("fresing.queue_remove", text="", icon="BRUSH_DATA").finished = True
        col.separator()
        col.operator("fresing.queue_move", text="", icon="TRIA_UP").step = -1      # task 0515: the order it renders
        col.operator("fresing.queue_move", text="", icon="TRIA_DOWN").step = 1
        if 0 <= s.queue_index < len(s.queue):
            job = s.queue[s.queue_index]
            gap(layout)
            box = layout.box()
            box.alert = job.status == "FAILED"
            wrap(box, context, job.label, icon=_STATUS_ICON.get(job.status, "DOT"), alert=job.status == "FAILED",
                 inset=12)
            # task 0515 (V9): the job's project, always on this row (the box keeps its lines in place)
            own = queue.is_own(scene, job)
            wrap(box, context, f"Project: {queue.project_label(job)}" + ("" if own else " (another project)"
                 if queue.client_view(scene) else " (another project – remove or move it here, change it in its "
                 "own project)"),
                 icon="FILE_BLEND", inset=12)
            wrap(box, context, queue.job_facts(scene, job), icon="IMAGE_DATA" if job.kind == "STILL"
                 else "RENDER_ANIMATION", inset=12)       # task 0445: what it renders, at what size
            if job.kind == "TEST":
                wrap(box, context, "Makes no video, only a test picture – press Render animation for the video",
                     icon="INFO", inset=12)
            render_pace.draw_queue_job(box, context, scene, job)    # task 0567: the graphics card's limits
            if job.status == "RUNNING":
                box.progress(factor=job.progress / 100.0, text=queue.left_words(scene, job))
            ui_server.draw_job(box, context, scene, job)            # task 0878b: nothing without a render server
            if job.status == "WAITING":
                if own and job.kind == "ANIMATION":
                    from . import email_clip
                    clip = email_clip.find(scene)
                    if clip is not None and job.animation == clip.name:
                        for line in email_clip.card_lines(scene, clip=clip):
                            wrap(box, context, line, inset=12)
                wrap(box, context, queue.waiting_words(scene, job), icon="TIME", inset=12)
                took = queue.expected_words(scene, job)         # task 0852g
                if took:
                    wrap(box, context, took, icon="SORTTIME", inset=12)
            if job.status in ("STOPPED", "FAILED") and queue.may_change(scene, job):
                row = box.row(align=True)
                row.scale_y = MEDIUM
                row.operator("fresing.queue_again", text="Render again", icon="FILE_REFRESH").job_id = job.job_id
                if not running and not queue.delay_pending() and any(
                        j.status == "WAITING" and queue.may_change(scene, j) for j in s.queue):
                    op = box.operator("fresing.queue_again", text="Retry and start waiting jobs", icon="PLAY")
                    op.job_id, op.with_waiting = job.job_id, True
            if job.message and not (job.status == "WAITING" and job.message == "Waiting"):
                text = job.message
                film = s.animations.get(job.animation) if job.kind == "TEST" else None
                if film is not None and queue.is_own(context.scene, job) and not job.piece_first:
                    from ..core import estimate as E
                    from . import video
                    facts = E.test_facts(text)
                    if facts is not None:
                        text = E.test_line(text, facts[0], cards=video.film_length(film)[2])
                wrap(box, context, text, inset=12)
            if job.output:
                row = box.row(align=True)
                row.scale_y = MEDIUM
                row.operator("fresing.queue_open", text="Open", icon="PLAY" if job.kind == "ANIMATION" else "IMAGE")
                row.operator("fresing.show_in_folder", text="Show in folder", icon="FILE_FOLDER").path = job.output
                if (job.kind == "ANIMATION" and job.status == "DONE" and job.output.lower().endswith(".mp4")
                        and not queue.client_view(scene)):
                    box.operator("fresing.queue_customer_copy", icon="FILE_TICK").job_id = job.job_id
        gap(layout)
        from . import film_check
        ui_server.draw_render_on(layout, context, scene, running)   # task 0878b
        if running:
            row = big_row(layout, MEDIUM)
            if queue.stopping(scene):                # B4 row 18: the press shows
                row.label(text="Stopping after this frame…", icon="PAUSE")
            else:
                row.operator("fresing.queue_stop", text="Stop after this frame", icon="PAUSE")
            sub = row.row(align=True)
            sub.alert = True
            sub.ui_units_x = 4.8                 # "Stop now" needs this much; the longer text gets the rest
            sub.operator("fresing.queue_stop", text="Stop now", icon="CANCEL").now = True
            wrap(layout, context, ui_server.going_words(scene) or "Keeps going if you close the app", icon="INFO")
        elif queue.delay_pending():
            pass                                 # Start now in the box below does it (0068 row 5)
        elif film_check.draw_row(layout, context, BIG):
            pass                                 # task 0852h: the clash check before it starts, in its place
        elif any(j.status == "WAITING" for j in s.queue):
            primary(layout, "fresing.queue_start", "Start queue", "PLAY")
        else:
            row = big_row(layout)
            row.operator("fresing.queue_start", text="Start queue", icon="PLAY")
        if any(j.status in ("WAITING", "RUNNING") for j in s.queue):             # task 0852g
            wrap(layout, context, film_check.line(scene) or ui_server.ready_words(scene, running) or queue.ready_words(scene) or
                 "Ready at: not known yet – a film's Time test says it",
                 icon="TIME")
        out = queue.left_out_words(scene)
        if out:
            wrap(layout, context, out, icon="INFO")
        if queue.delay_pending():
            box = layout.box()
            if queue.delay_waits_for_run(scene):
                wrap(box, context, f"Due at {queue.delay_clock()}: starts when this render ends", icon="TIME",
                     inset=12)
            else:
                wrap(box, context, queue.describe_delay(), icon="TIME", inset=12)
            if running or not film_check.draw_row(box, context, MEDIUM):     # task 0852h
                row = box.row(align=True)
                row.scale_y = MEDIUM
                if not running:
                    row.operator("fresing.queue_start_now", text="Start now", icon="PLAY")
                row.operator("fresing.queue_start_cancel", text="Cancel", icon="CANCEL")
            wrap(box, context, "Keep the PC on until then. Opening another project keeps the start; closing the app "
                 "asks whether to keep it", icon="INFO", inset=12)
        elif not running and any(j.status == "WAITING" for j in s.queue):
            box = layout.box()
            row = box.row(align=True)
            row.prop(s, "queue_delay_mode", expand=True)
            row = box.row(align=True)
            if s.queue_delay_mode == "AT":
                row.prop(s, "queue_at_hour", text="h")
                row.prop(s, "queue_at_minute", text="min")
            else:
                row.prop(s, "queue_delay_hours", text="h")
                row.prop(s, "queue_delay_minutes", text="min")
            box.operator("fresing.queue_start_later", text="Start later", icon="TIME")
        if not queue.delay_pending() and queue._DELAY["note"]:
            wrap(layout, context, queue._DELAY["note"], icon="INFO")
        render_pace.draw_queue_end(layout, context, scene)          # task 0567: sleep / shut down when done
        if s.queue_dir:
            gap(layout)
            layout.operator("fresing.queue_log", text="Open log (time per frame, errors)", icon="TEXT")



class FRESING_MT_block_add(bpy.types.Menu):  # task 0480e; its docstring is the tooltip (task 0766: no task number)
    """Adds a step to the animation: pick its kind, or a ready-made group of steps (apart, explode, turn, fly)."""

    bl_label = "Add step"
    bl_idname = "FRESING_MT_block_add"

    def draw(self, context):
        from ..core import anim_presets as P
        layout = self.layout
        step_kinds.camera_move.add_menu(layout)
        layout.separator()
        layout.label(text="Ready-made", icon="PRESET")
        layout.operator("fresing.anim_ready", text=P.TITLES[P.APART], icon="MOD_EXPLODE").preset = P.APART
        layout.menu("FRESING_MT_ready_explode", text=P.TITLES[P.EXPLODE], icon="FULLSCREEN_ENTER")
        layout.operator("fresing.anim_ready", text=P.TITLES[P.TURN], icon="ORIENTATION_GIMBAL").preset = P.TURN
        layout.operator("fresing.anim_ready", text=P.TITLES[P.FLY], icon="VIEW_CAMERA").preset = P.FLY


class FRESING_MT_ready_explode(bpy.types.Menu):  # task 0480e
    """Explode · hold · back: pick one of the project's exploded views, or make one now."""

    bl_label = "Explode · hold · back"
    bl_idname = "FRESING_MT_ready_explode"

    def draw(self, context):
        from ..core import anim_presets as P
        from . import ops_anim_presets
        layout = self.layout
        for v in context.scene.fresing.exploded_views:
            op = layout.operator("fresing.anim_ready", text=v.name, icon="FULLSCREEN_ENTER")
            op.preset, op.view = P.EXPLODE, v.name
        if len(context.scene.fresing.exploded_views):
            layout.separator()
        op = layout.operator("fresing.anim_ready", text="Make one now (by assembly level)", icon="ADD")
        op.preset, op.view = P.EXPLODE, ops_anim_presets.MAKE_NEW

CLASSES = (
    FRESING_MT_block_add, FRESING_MT_ready_explode,
    FRESING_UL_joints, FRESING_UL_cylinders, FRESING_UL_poses, FRESING_UL_shots, FRESING_UL_anims, FRESING_UL_blocks,
    FRESING_UL_queue, FRESING_UL_mechanisms, FRESING_PT_motion, FRESING_PT_joints, FRESING_PT_cylinders, FRESING_PT_mechanisms,
    FRESING_PT_poses, FRESING_PT_shots, FRESING_PT_animation, FRESING_PT_queue,
)
