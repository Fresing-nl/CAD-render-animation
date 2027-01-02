"""5 Scene & Render > Screens (task 0579b1): a video playing on a flat face of the model – Add screen…, the list of
the project's screens, the picked screen's settings. The Screens window (0579b2) and the video's buttons (0579b3)
are drawn here by their ids once they are there."""

from __future__ import annotations

import os

import bpy

from ..core.words import plural
from . import build, keep_open, screens
from .ops_screens import picked, set_picked
from .ui import MEDIUM, _Panel, big, fold, gap, header_status, hint, missing, split_props, steps, wrap

LIST_MAX = 60                     # rows drawn in the list; more are named in one line

# the list's rows, kept while the file has the same screens: (owner kind, owner name, index, key, part name)
_ROWS: dict = {"sig": None, "rows": []}


def _has_op(cls_name: str) -> bool:
    """A button of another piece (0579b2's window, 0579b3's video) is drawn only once its operator is there."""
    return getattr(bpy.types, cls_name, None) is not None


def _signature(scene) -> tuple:
    return (scene.fresing_screen.count, len(bpy.data.objects), len(bpy.data.meshes))


def rows(scene) -> list:
    """(part copy, screen) of every screen of the scene, in the list's order – read from the whole file only when the
    screens or the file's objects changed (a redraw looks each row up by its place: no pass over the file)."""
    sig = _signature(scene)
    out = []
    if sig == _ROWS["sig"]:
        for kind, owner, i, key, part in _ROWS["rows"]:
            coll = (bpy.data.meshes if kind == "M" else bpy.data.objects).get(owner)
            items = coll.fresing_screens if coll is not None else ()
            if i >= len(items) or items[i].key != key:
                out = None
                break
            out.append((bpy.data.objects.get(part) if part else None, items[i]))
        if out is not None:
            return out
    if not sig[0]:
        _ROWS.update(sig=sig, rows=[])
        return []
    got = screens.all_screens(scene)
    keep = []
    for part, it in got:
        owner = it.id_data
        coll = owner.fresing_screens
        i = next(k for k, x in enumerate(coll) if x.key == it.key)
        keep.append(("M" if isinstance(owner, bpy.types.Mesh) else "O", owner.name, i, it.key,
                     part.name if part is not None else ""))
    _ROWS.update(sig=sig, rows=keep)
    return got


def _part_name(part) -> str:
    return part.get(build.PROP_NAME, part.name) if part is not None else "?"


def picked_row(scene, all_rows):
    """(part, screen) shown in the box: the one picked in the list, else the first on the clicked part, else the
    first of the list."""
    key = picked()
    for part, it in all_rows:
        if it.key == key:
            return part, it
    ob = bpy.context.active_object
    if ob is not None and ob.get(build.PROP_KIND) == "part":
        for part, it in all_rows:
            if part is not None and part.name == ob.name:
                return part, it
    return all_rows[0] if all_rows else (None, None)


def _video_text(item) -> str:
    if item.video is not None:
        return item.video.get(screens.CARRIER_NAME, item.video.name)
    if item.video_beside:
        where = "missing – put it back beside the project" if screens.video_missing(item) else "beside the project"
        return os.path.basename(bpy.path.abspath(item.video_beside)) + f" ({where})"
    return ""


def size_text(w: float, h: float, choice=None) -> str:
    """A screen's width × height (m) in the user's Sizes unit (task 0705, user tests 0663 S-b 11: it stayed
    "302 × 170 mm" in Imperial): whole millimetres as before, inches with one decimal, feet + inches as marks."""
    from ..core import units as U
    ch = choice if choice is not None else U.current()
    u = ch.unit("size")
    if u.key == "ft_in":
        return f"{U.show(w, 'size', choice=ch)} × {U.show(h, 'size', choice=ch)}"
    d = 1 if u.key in U.IMPERIAL_KEYS else None
    nums = [U.show(x, "size", choice=ch, word=False, mdec=0, decimals=d) for x in (w, h)]
    return f"{nums[0]} × {nums[1]} {u.word}"


def draw_row(layout, context, item, part) -> None:
    """The picked screen's settings (0579b2's window draws the same rows)."""
    box = layout.box()
    scope = "every copy" if screens.on_all_copies(item) else "this copy only"
    x0, y0, x1, y1 = item.rect
    size = size_text(abs(x1 - x0), abs(y1 - y0))
    wrap(box, context, f"{item.name} on {_part_name(part)}  ·  {size}  ·  {scope}", icon="WINDOW", inset=12)
    if item.lost:
        wrap(box, context, "Its face changed in a model update: press 'Place again' and click a flat face of its "
                           "part", icon="ERROR", inset=12, alert=True)
        row = box.row(align=True)
        row.scale_y = MEDIUM
        row.operator("fresing.screen_add", text="Place again", icon="RESTRICT_SELECT_OFF").key = item.key
        return

    from .ops_screen_models import draw_model   # task 0579e: a ready-made screen's size, shape and stand
    draw_model(box, context, item)

    # what it plays
    name = _video_text(item)
    row = box.row(align=True)
    if _has_op("FRESING_OT_screen_video"):
        row.label(text=name or "No video yet", icon="FILE_MOVIE")
        row.operator("fresing.screen_video", text="Use another…" if name else "Add video…",
                     icon="FILEBROWSER").key = item.key
    else:
        row.label(text=name or "No video yet: it shows its standby picture", icon="FILE_MOVIE")
    if _has_op("FRESING_OT_screen_lighter"):
        info = screens.movie_info(item)
        if info and info[2] > 1920:
            box.operator("fresing.screen_lighter", text="Make a lighter copy", icon="MOD_DECIM").key = item.key
    gap(box)

    # its shape and glass
    col = split_props(box)
    row = col.row(align=True)
    row.prop(item, "shape")
    row.operator("fresing.screen_turn", text="", icon="FILE_REFRESH").key = item.key
    col.operator("fresing.screen_shape", text="Shape in the view", icon="FULLSCREEN_ENTER").key = item.key   # 0579c
    if item.shape == "OWN":
        col.prop(item, "own_w")
        col.prop(item, "own_h")
    col.prop(item, "fit")
    col.prop(item, "glass")
    col.prop(item, "brightness", slider=True)
    gap(box)

    # what it shows when the animation starts
    col = split_props(box)
    col.prop(item, "start")
    if item.start == "VIDEO":
        col.prop(item, "start_at")
        col.prop(item, "speed")
        col.prop(item, "loop")
    elif item.start == "PICTURE" and item.picture is None:
        hint(box, context, "No picture picked yet: it shows its standby picture", inset=12)
    col = split_props(box)
    col.prop(item, "hidden")


class FRESING_PT_screens(_Panel, bpy.types.Panel):
    bl_label = "Screens"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="WINDOW")

    def draw_header_preset(self, context):
        s = context.scene.fresing_screen
        if s.placing:
            header_status(self.layout, "click a face…", alert=True)
        else:
            header_status(self.layout, plural(s.count, "screen") if s.count else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing_screen
        if scene.fresing.model_count <= 0:
            missing(layout, context, "No model yet: a screen goes on a flat face of a part. Import a model first "
                                     "(1 Import).")
            return
        if s.placing:
            box = layout.box()
            wrap(box, context, "Click a flat face of a part: the screen is made as large as fits on it. Esc or "
                               "right-click: cancel.", icon="WINDOW", alert=True)
            big(layout, "fresing.screen_add_cancel", "Cancel", "X")
            return
        all_rows = rows(scene)
        steps(layout, context, ["Press 'Add screen…' and click a flat face of a part (a display, a panel)",
                                "Pick its video in the box that opens below",
                                "It plays from the animation's start, in the view and in renders"],
              key="fr_how_screens", used=bool(all_rows))
        gap(layout)
        layout.prop(s, "only_copy")
        row = layout.row(align=True)
        row.scale_y = MEDIUM
        row.operator("fresing.screen_add", text="Add screen…", icon="WINDOW")
        if _has_op("FRESING_OT_screens_window"):
            row.operator("fresing.screens_window", text="Screens…", icon="WINDOW")
        layout.menu("FRESING_MT_screen_ready", text="Add ready-made screen", icon="DESKTOP")      # task 0579e
        keep_open.tick(layout)
        if not all_rows:
            return

        gap(layout)
        part, active = picked_row(scene, all_rows)
        col = layout.column(align=True)
        for p, it in all_rows[:LIST_MAX]:
            row = col.row(align=True)
            on = active is not None and it.key == active.key
            row.operator("fresing.screen_row", text="", depress=on,
                         icon="RADIOBUT_ON" if on else "RADIOBUT_OFF").key = it.key
            row.prop(it, "name", text="")
            sub = row.row(align=True)
            sub.active = False
            sub.label(text=_part_name(p))
            if it.lost:
                sub = row.row(align=True)
                sub.alert = True
                sub.label(text="", icon="ERROR")
            row.prop(it, "hidden", text="", icon="HIDE_ON" if it.hidden else "HIDE_OFF", emboss=False)
            row.operator("fresing.screen_remove", text="", icon="X", emboss=False).key = it.key
        if len(all_rows) > LIST_MAX:
            col.label(text=f"… and {len(all_rows) - LIST_MAX} more")
        if active is not None:
            if picked() != active.key:
                set_picked(active.key)
            draw_row(layout, context, active, part)
        body = fold(layout, "fr_screens_more", "Good to know", "INFO")
        if body is not None:
            hint(body, context, "A video up to 100 MB goes inside the project, so it travels with it (also in every "
                                "save and backup). The screen shines as a real screen would in the scene's light; "
                                "Brightness changes it on top.")


PANELS = (FRESING_PT_screens,)
