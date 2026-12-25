"""Side panel: 4 Motion > Ready moves (task 0884j): what a truck, trailer or van can do, each a slider, and the ready sequences. Layout rules: ui.py."""

from __future__ import annotations

import bpy

from ..core import lead_motions as L
from . import ops_vehicle_moves as OM, vehicle_combos as VC, vehicle_moves as VM, vehicle_scenes as VS, vehicles
from .ui import _Panel, big, gap, header_status, hint, steps, where
from .ui_lead_motions import _stop_chips

_OFFERED: dict = {}                      # what a vehicle is offered, kept while it and what hangs behind it stay the same
ICONS = {"couple": "LINKED", "deliver": "HOME", "tip": "SORT_ASC", "load_low": "IMPORT", "neck_off": "UNLINKED", "open": "FULLSCREEN_ENTER"}


def offered(scene, top) -> list:
    train = [top, *[c.trailer for c in VC.chain(scene, top) if c.trailer is not None]]
    key = (VC.lead_of(scene, top).name, *((o.name, str(o.get(vehicles.TEXT, ""))) for o in train))
    if key not in _OFFERED:
        if len(_OFFERED) > 200:
            _OFFERED.clear()
        _OFFERED[key] = VS.offered(scene, top)
    return _OFFERED[key]


class FRESING_PT_vehicle_moves(_Panel, bpy.types.Panel):
    bl_label = "Ready moves"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_INSTANCE")

    def draw_header_preset(self, context):
        n = len(VM.listed(context.scene))
        header_status(self.layout, str(n) if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        its = VM.listed(scene)
        steps(layout, context, ["Click a truck, trailer or van from the app's own vehicles",
                                "Press Find its moves: each door, ramp, lift and leg gets a slider",
                                "Pull a slider, press ▶, or press + to put it in the animation",
                                f"Or press a ready sequence: ordinary steps in {where('animation')}"],
              key="fr_how_vehicle_moves", used=bool(its))
        gap(layout)
        top = OM.chosen(context)
        if top is None:
            hint(layout, context, "Click a truck, trailer or van first. The app's own stand in the Surroundings maker and in the vehicle generator.")
            return
        rig = VM.rig_of(scene, top)
        moves = VM.moves_of(scene, rig)
        layout.label(text=VM.short_name(top), icon="AUTO")
        if not moves:
            big(layout, "fresing.moves_find", "Find its moves", "VIEWZOOM").vehicle = top.name
        else:
            self._moves(layout, context, rig, moves)
        gap(layout)
        layout.label(text="Ready sequences")
        col = layout.column(align=True)
        for q in offered(scene, top):
            if q.asks == "wall":
                op = col.operator("fresing.combo_back_in", text=q.title + "…", icon=ICONS.get(q.id, "PLAY"))
                op.then = q.id
            else:
                op = col.operator("fresing.moves_scene", text=q.title + ("…" if q.asks else ""), icon=ICONS.get(q.id, "PLAY"))
                op.scene_id, op.vehicle = q.id, top.name

    @staticmethod
    def _moves(layout, context, rig, moves) -> None:
        scene = context.scene
        index = {m.name: i for i, m in enumerate(scene.fresing.lead_motions)}
        old = VM.stale(scene, rig)
        col = layout.column(align=True)
        for ident, lm in moves:
            row = col.row(align=True)
            split = row.split(factor=0.42, align=True)
            split.label(text=lm.name.rpartition(": ")[2])
            split.prop(lm, "position", text="", slider=True)
            row.operator("fresing.lead_play", text="", icon="PLAY_REVERSE" if L.play_target(lm.position) < 50 else "PLAY").index = index[lm.name]
            op = row.operator("fresing.moves_step", text="", icon="ADD")
            op.vehicle, op.move = rig.top.name, ident
            if len(lm.stops) > 2:                                          # (closed and open are the slider's own ends)
                _stop_chips(col, lm, index[lm.name])
        gap(layout)
        layout.operator("fresing.moves_check", text="Is anything in the way?", icon="VIEWZOOM").vehicle = rig.top.name
        bad, text = OM.SAID.get(rig.uid, (False, "Not looked at yet"))
        if bad:                                                            # one line, always there; the message at the bottom of the window has all of it
            layout.label(text=text, icon="ERROR")
        else:
            row = layout.row()
            row.enabled = False
            row.label(text=text)
        row = layout.row(align=True)
        row.alert = bool(old)
        row.operator("fresing.moves_find", text="Make them again", icon="FILE_REFRESH").vehicle = rig.top.name
        row.operator("fresing.moves_remove", text="Remove", icon="X").vehicle = rig.top.name


CLASSES = (FRESING_PT_vehicle_moves,)
