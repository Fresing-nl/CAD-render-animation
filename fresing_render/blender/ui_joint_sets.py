"""How ready joints show in 4 Motion > Joints (task 0857c): the list More kinds… (a picture and a line per kind), a ready
joint's row in the joint list, its sliders in the box under it, a screw's numbers, what it moves and the joints it is made
of. Drawn by ``ui_motion.py``; the work is ``joint_sets.py``. Pictures: ``data/joint_kinds/<kind>.png``
(``tools/make_joint_pictures.py``)."""

from __future__ import annotations

import os
import textwrap

import bpy

from ..core import joint_sets as J
from ..core.words import plural
from . import joint_sets, joints
from .ui import fold, gap, hint, split_props, wrap

PICTURES = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "joint_kinds")
_S: dict = {"icons": None}


def picture(kind: str) -> int:
    """The icon number of a kind's picture (0: none)."""
    if _S["icons"] is None:
        import bpy.utils.previews
        pc = bpy.utils.previews.new()
        for k in J.KINDS:
            path = os.path.join(PICTURES, f"{k.lower()}.png")
            if os.path.isfile(path):
                pc.load(k, path, "IMAGE")
        _S["icons"] = pc
    got = _S["icons"].get(kind)
    return got.icon_id if got is not None else 0


def unregister() -> None:
    if _S["icons"] is not None:
        import bpy.utils.previews
        bpy.utils.previews.remove(_S["icons"])
        _S["icons"] = None


class FRESING_PT_joint_kinds(bpy.types.Panel):
    """Joints that are made of two or three: a ball, a universal joint, a screw, a shaft that turns and slides, a part on a
    flat face, a pin in a slot. Each is set up from a few clicks and moves as one"""
    bl_label = "More kinds of joints"
    bl_space_type = "VIEW_3D"
    bl_region_type = "HEADER"
    bl_ui_units_x = 21

    def draw(self, context):
        layout = self.layout
        for k in J.KINDS.values():
            row = layout.row()
            icon = picture(k.key)
            pic = row.column()
            pic.ui_units_x = 5
            if icon:
                pic.template_icon(icon_value=icon, scale=4.0)
            col = row.column(align=True)
            col.scale_y = 0.9
            head = col.row()
            head.scale_y = 1.25
            head.operator("fresing.joint_set_add", text=k.name, icon=k.icon).kind = k.key
            for line in textwrap.wrap(k.line, 56):
                col.label(text=line)
            first = "Select what moves, then click" if k.moves_first else "Click"
            sub = col.column(align=True)
            sub.active = False
            for line in textwrap.wrap(f"{first} {CLICKS[k.key]}", 56):
                sub.label(text=line)


CLICKS = {J.BALL: "the ball or its socket", J.UNIVERSAL: "the first shaft, the second shaft, the cross",
          J.SCREW: "the spindle, then its nut", J.CYLINDRICAL: "the shaft or its hole", J.FLAT: "the face it lies on",
          J.SLOT: "the pin, then the slot"}


def more_kinds(layout) -> None:
    layout.popover(panel=FRESING_PT_joint_kinds.__name__, text="More kinds…", icon="LINKED")


# ---------------------------------------------------------------------------------------------------------------------
# the list
# ---------------------------------------------------------------------------------------------------------------------

def draw_row(row, st) -> None:
    """One row of the joint list for a whole set."""
    j = next(iter(st.by.values()))
    row.prop(j, "set_name", text="", emboss=False, icon=st.kind.icon)
    sl = st.sliders
    sub = row.row(align=True)
    sub.ui_units_x = 5.0
    if len(sl) == 1 and not sl[0][1].follows:
        sub.prop(sl[0][1].motion, f'["{joints.VALUE}"]', text="")
        return
    from .ui_motion import value_text
    sub.enabled = False
    if len(sl) > 1:
        sub.label(text=plural(len(sl), "slider"))
    else:
        sub.label(text=value_text(sl[0][1] if sl else st.by["out" if "out" in st.by else "along"]))


# ---------------------------------------------------------------------------------------------------------------------
# the box under the list
# ---------------------------------------------------------------------------------------------------------------------

def draw_sliders(box, context, st, j, setup: bool = True):
    """The set's sliders; the picked one (``j``) is what the rows below are about: its row is given back (for a note)."""
    from .ui import BIG
    from .ui_motion import _value_row
    many, picked = len(st.sliders) > 1, None
    for r, x in st.sliders:
        row = box.row(align=True)
        picked = row if x.name == j.name else picked
        row.scale_y = BIG
        if many:
            tag = row.row(align=True)
            tag.ui_units_x = 4.5
            tag.operator("fresing.joint_set_slider", text=r.words.capitalize(), depress=x.name == j.name).joint = x.name
        _value_row(row, x, "" if many else r.words.capitalize())
    for r, x in ((r, st.by[r.key]) for r in st.kind.roles if r.worked and r.key in st.by):
        from .ui_motion import value_text
        row = box.row(align=True)
        row.enabled = False
        row.label(text=value_text(x, r.words.capitalize()), icon="LINKED")
    if not st.sliders:
        wrap(box, context, f"Turned by '{st.lead.name}': move that joint", icon="LINKED", inset=12)
    if st.kind.key == J.BALL:
        box.operator("fresing.ball_turn", text="Turn by hand", icon="ORIENTATION_GIMBAL")
    if st.kind.key == J.SCREW and setup:
        _screw(box, st)
    if many:
        words = next((r.words for r, x in st.sliders if x.name == j.name), "")
        hint(box, context, f"Below: {words} (click another name above to set that one)")
        return box.row(align=True)                                # (beside a name and a value there is no room for the note)
    return picked if picked is not None else box.row(align=True)


def _screw(box, st) -> None:
    j = st.by["along"]
    col = split_props(box)
    col.prop(j, "set_pitch", text="Pitch (mm)")
    row = box.row(align=True)
    row.prop(j, "set_hand", expand=True)
    box.label(text="Moves")
    row = box.row(align=True)
    for key, text in ((J.NUT_SLIDES, "Both"), (J.SPINDLE_MOVES, "Spindle"), (J.NUT_MOVES, "Nut")):
        row.operator("fresing.screw_moves", text=text, depress=j.set_moves == key).moves = key


def draw_setup(layout, context, st) -> None:
    """The folds under the box: what it moves and sits on; the joints it is made of."""
    from .ui_motion import _names, value_text
    scene = context.scene
    body = fold(layout, "fr_joint_set_setup", "Set-up: what moves", icon="PREFERENCES")
    if body:
        for words, j in joint_sets.holders(st):
            wrap(body, context, f"{words or 'Moves'}: {_names(joints.members(j), 3) or 'nothing'}", icon="OBJECT_DATA")
            row = body.row(align=True)
            for text, icon, action in (("Add", "ADD", "ADD"), ("Remove", "REMOVE", "REMOVE"),
                                       ("Select", "RESTRICT_SELECT_OFF", "SELECT")):
                op = row.operator("fresing.joint_members", text=text, icon=icon)
                op.action, op.joint = action, j.name
        hint(body, context, "Add and Remove use the selected parts")
        above = [r for j in st.joints for r in joints.riders(scene, j) if r.set_id != st.id]
        if above:
            wrap(body, context, "Carries: " + ", ".join(f"'{r.name}'" for r in above), icon="LINKED")
        gap(body, size=0.5)
        col = split_props(body)
        for words, j in joint_sets.seats(st):
            if joints.rides_on(scene, j) is None:             # (in a stack: it sits on the joint under it)
                col.prop(j, "base", text=f"{words} sits on" if words else "Sits on")
    body = fold(layout, "fr_joint_set_made", "The joints it is made of", icon="LINKED")
    if body:
        col = body.column(align=True)
        for r in st.kind.roles:
            j = st.by.get(r.key) or (st.lead if r.key in ("in", "turn") else None)
            if j is None:
                continue
            row = col.row(align=True)
            row.active = not r.worked
            row.label(text=j.name, icon="CON_ROTLIKE" if j.kind == "ROTATE" else "CON_LOCLIKE")
            sub = row.row(align=True)
            sub.alignment = "RIGHT"
            sub.label(text=value_text(j), icon="LINKED" if j.follows else "NONE")
        hint(body, context, "Steps, poses and the 3D page call them by these names")
        body.operator("fresing.joint_set_apart", text="Take apart", icon="UNLINKED")


CLASSES = (FRESING_PT_joint_kinds,)
