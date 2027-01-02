"""Side panel: 4 Motion > Tracks and belts (task 0079). Same layout rules as ui.py."""

from __future__ import annotations

import math

import bpy

from ..core import units_text as ut
from ..core.words import plural
from . import chain_make, joints, tracks
from .ui import BIG, _has_project, _Panel, big, gap, header_status, list_rows, split_props, steps, where, wrap

ICON = "MOD_ARRAY"
LEVEL_ICONS = {"OK": "CHECKMARK", "WARN": "ERROR", "ERROR": "ERROR", "OFF": "INFO"}


def counts(scene) -> tuple[str, bool]:
    its = list(tracks.items(scene))
    if not its:
        return "–", False
    bad = sum(1 for it in its if tracks.status(scene, it)[1] in ("WARN", "ERROR"))
    return (plural(bad, "warning"), True) if bad else (plural(len(its), "track"), False)


def grip_text(scene, tr) -> str:
    """"Grips 'Lay cable' – pads closed 20 mm" when this track is half of a grip, else ''."""
    from . import grips, paths
    key = tracks.key_of(tr)
    for cb in paths.items(scene):
        for c in grips.grips_of_item(cb):
            if key in grips.track_keys(c):
                return f"Grips '{paths.label(cb)}' – pads closed {ut.mm(float(c.gap_cad) - float(cb.diameter), 0)}"
    return ""


def wheel_text(w) -> str:
    """'Ø 785 · 180°' for a wheel the chain bends round, 'Ø 120 · –' for one it runs past (Ø at the chain's pins)."""
    d = f"Ø {ut.mm(2.0 * w.radius, 0, word=False)}"                # (task 0536f: a narrow list column – the number)
    return f"{d} · {ut.deg(math.degrees(w.wrap), 0)}" if w.wrapped else f"{d} · –"


class FRESING_UL_tracks(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        text, level = tracks.status(context.scene, item)
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        row.prop(item, "name", text="", emboss=False, icon=ICON)
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if level == "OFF":
            sub.label(text="off")
        elif level in ("WARN", "ERROR"):
            sub.alert = True
            sub.label(text="check", icon="ERROR")
        else:
            sub.label(text=f"{item.parts}", icon="CHECKMARK")


class FRESING_UL_track_wheels(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        split = layout.split(factor=0.62, align=True)
        split.label(text=item.name, icon="MESH_CYLINDER", translate=False)
        sub = split.row(align=True)
        sub.alignment = "RIGHT"
        sub.alert = bool(item.note)
        sub.label(text=wheel_text(item))


def _new(layout, scale=None) -> None:
    """The panel's three ways to a track: two the app makes, one from the CAD file's own links."""
    kw = {} if scale is None else {"scale": scale}
    big(layout, "fresing.track_make", "Make a track", "ADD", **kw)
    big(layout, "fresing.digging_chain_make", "Make a digging chain", "ADD", **kw)
    big(layout, "fresing.track_add", "Add track", "ADD", **kw)


def _made(layout, context, it) -> None:
    """The settings of a track or digging chain the app makes (task 0868b). The rows stay where they are: a warning is
    written on the line it belongs to."""
    scene, mk = context.scene, it.make
    col = layout.column(align=True)
    col.label(text=f"{plural(it.links, 'link')} of {ut.mm(it.pitch, 1 if it.pitch < 0.1 else 0)}, "
                   f"{mk.teeth} round the sprocket")
    if len(it.wheels) == 2:
        col.operator("fresing.track_more_pairs", icon="DUPLICATE")
    if mk.boom:
        text, open_ = chain_make.boom_text(scene, it)
        wrap(col, context, text, icon="INFO" if open_ else "CHECKMARK")
    gap(layout)
    col = split_props(layout)
    if mk.what == "TRACK":
        col.prop(mk, "kind")
    else:
        col.prop(mk, "pattern")
        col.prop(mk, "scraper", text="Scraper every")
    col.prop(mk, "width")
    col.prop(mk, "shoe", text="Shoe length" if mk.what == "TRACK" else "Link length")
    sub = col.row()
    sub.active = mk.what != "TRACK" or mk.kind != "FLAT"
    sub.prop(mk, "height", text=("Lugs" if mk.kind == "RUBBER" else "Grousers") if mk.what == "TRACK" else "Tooth height")
    col = layout.column(align=True)
    col.prop(mk, "rollers")
    if mk.block is None:
        col.prop(mk, "sprocket")
        col.operator("fresing.track_read_again", icon="FILE_REFRESH")
    else:
        col.prop(mk, "swap")


class FRESING_PT_tracks(_Panel, bpy.types.Panel):
    bl_label = "Tracks and belts"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        text, alert = counts(context.scene)
        if alert:                               # ("1 warning" with its icon was cut off beside the title:
            n = len(context.scene.fresing.tracks)     # how many need a look, red, as Hoses and drag chains says it)
            text = f"{text.split(' ')[0]} of {n}"
        header_status(self.layout, "none" if text == "–" else text, alert=alert, limit=11)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        steps(layout, context, ["Only wheels or a plain block in the model: press 'Make a track' (or 'Make a digging "
                                "chain') and click the wheel at each end, or the block; the app makes the links",
                                "Links in the model: press 'Add track', click the wheels round the loop, Enter, one link, "
                                "then a pad or plate if it has them, Enter",
                                "The pads run with the cable through the track; else give its speed joint a "
                                f"Run motor step in {where('animation')}, then press Build & play"],
              key="fr_how_tracks", used=bool(len(s.tracks)))
        gap(layout)
        if not len(s.tracks):                   # (bigger while the list is empty: the panel's one action; grey)
            _new(layout, BIG)
            return

        row = layout.row()
        row.template_list("FRESING_UL_tracks", "", s, "tracks", s, "tracks_index",
                          rows=list_rows(len(s.tracks), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.track_remove", text="", icon="REMOVE")
        col.operator("fresing.track_select", text="", icon="RESTRICT_SELECT_OFF")
        gap(layout)
        _new(layout)

        it = tracks.active(scene)
        if it is None:
            return
        gap(layout)
        wrap(layout, context, tracks.label(it), icon=ICON)
        text, level = tracks.status(scene, it)
        if level == "OFF":
            wrap(layout, context, "Off: it is not drawn. Tick it in the list to switch it on." if it.make.on else
                 "Off: it shows as in the CAD file and stands still. Tick it in the list to switch it on.", icon="INFO")
        else:
            wrap(layout, context, text[:1].upper() + text[1:], icon=LEVEL_ICONS[level],
                 alert=level in ("WARN", "ERROR"))
        col = layout.column(align=True)
        grip = grip_text(scene, it)
        near = None if grip else tracks.own_speed_beside(scene, it)
        if grip or near or not it.make.on:                    # (a made chain mostly has nothing to do with a cable)
            row = col.row()
            row.enabled = bool(grip or near)
            row.label(text=grip or (f"Grips no cable: nearest {ut.mm(near[1], 0)} away" if near else "Grips no cable"),
                      icon="AUTOMERGE_ON" if grip else "BLANK1")
        if it.make.on:
            _made(layout, context, it)
        else:
            col.label(text=f"{plural(it.links, 'link')} of {ut.mm(it.pitch, 0)}")
        if it.parts > it.links:
            col.label(text=f"{plural(it.parts - it.links, 'pad or plate', 'pads and plates')} ride on them")
        if not it.make.on:
            col.label(text=f"Loop {ut.m(it.length, 3)}, chain {ut.m(it.chain_length, 3)}")
        # -- its speed
        gap(layout)
        col = split_props(layout)
        if it.make.on:
            col.prop(it.make, "speed", text="Runs at")
        sub = col.row()
        sub.active = not it.drive                      # (kept for when Follows is cleared)
        sub.prop_search(it, "joint", s, "joints", text="Speed")
        col.prop_search(it, "drive", s, "joints", text="Follows")
        dj = joints.find(scene, it.drive) if it.drive else None
        if dj is not None and dj.kind == "ROTATE":     # task 0529: chain = radius x turn
            w = tracks.drive_wheel(it, dj)
            row = col.row(align=True)
            if w is not None:
                row.label(text=f"Turns '{w.name}': its teeth set the chain's run")
            else:
                row.prop(it, "drive_radius", text="Radius")
                row.operator("fresing.track_drive_radius", text="From wheel")
        if near:
            layout.operator("fresing.track_follow_cable", icon="AUTOMERGE_ON")
        layout.prop(it, "reverse", text="Runs the other way")
        lead = tracks.lead_name(it)
        if lead and joints.find(scene, lead) is not None:
            layout.operator("fresing.track_motor_step", text="Add a Run motor step", icon="ADD")
        if not len(it.wheels):                         # (a track in place of a block has its own)
            return
        # -- its wheels
        gap(layout)
        layout.label(text=f"Wheels ({len(it.wheels)})", icon="MESH_CYLINDER")
        layout.template_list("FRESING_UL_track_wheels", "", it, "wheels", it, "wheels_index",
                             rows=list_rows(len(it.wheels), 2, 6))
        if 0 <= it.wheels_index < len(it.wheels):
            w = it.wheels[it.wheels_index]
            box = layout.box()
            box.label(text=w.name, icon="MESH_CYLINDER", translate=False)
            c = box.column(align=True)
            wrap(c, context, "The chain bends round it: it turns one tooth per link" if w.wrapped else
                 "The chain runs past it: it turns as fast as the chain", inset=12)
            if w.joint:
                wrap(c, context, f"Turns on '{w.joint}'" + (" (made by the app)" if w.made_joint else ""), inset=12)
            if w.ratio:
                lj = joints.find(scene, tracks.lead_name(it))
                c.label(text=f"{abs(w.ratio):.4f}° per mm" if lj is not None and lj.kind == "SLIDE"
                        else f"{abs(w.ratio):.4f} turns per turn")
            if w.note:
                wrap(box, context, w.note, icon="ERROR", inset=12, alert=True)
        for note in [n for n in it.notes.split("\n") if n][:3]:
            wrap(layout, context, note, icon="INFO")


PANELS = (FRESING_PT_tracks,)
CLASSES = (FRESING_UL_tracks, FRESING_UL_track_wheels) + PANELS
