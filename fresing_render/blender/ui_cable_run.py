"""Side panel: 4 Motion > Cable run (task 0879b). Layout rules: ui.py. The work: cable_run.py."""

from __future__ import annotations

import bpy

from ..core import run_ground as G
from ..core import units_text as ut
from ..core.words import plural
from . import cable_run as R
from . import drive as DR
from . import ops_cable_run, units_fields
from .ui import _Panel, big, fold, gap, header_status, hint, list_rows, split_props, steps, wrap

SAY = "It looks at shapes. It is no calculation of forces, grip or strength"


class FRESING_UL_run_sections(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.split(factor=0.38, align=True)
        row.label(text="In water" if item.kind == G.WATER else G.NAMES[item.kind], icon="ANIM")
        row.label(text=f"at {ut.about(item.start)}")
        row.label(text=f"{ut.m(item.depth)} deep" if item.depth > 0 else "tool up")


class FRESING_UL_run_takes(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.split(factor=0.42, align=True)
        row.label(text=next(v[1] for v in R.VIEWS if v[0] == item.view), icon="VIEW_CAMERA")
        row.label(text=f"{ut.about(item.start)} – {ut.about(item.end)}")
        row.label(text=f"{item.seconds:.1f} s")


class FRESING_PT_cable_run(_Panel, bpy.types.Panel):
    bl_label = "Cable run"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="CURVE_PATH")

    def draw_header_preset(self, context):
        w = R.known(context.scene) if R.there(context.scene) else None
        if w is None:
            header_status(self.layout, "line" if R.there(context.scene) else "none")
        elif w.run is None:
            header_status(self.layout, "not ready", icon="ERROR", alert=True)
        else:
            bad = sum(1 for f in w.run.findings if f.tight or f.fault)
            issue = "too tight" if any(f.tight for f in w.run.findings) else "to check"
            header_status(self.layout, f"{bad} {issue}" if bad else ut.about(w.run.length), icon="ERROR" if bad else "NONE", alert=bool(bad))

    def draw(self, context):
        layout, scene = self.layout, context.scene
        R.words_again(scene)
        s = R.settings(scene)
        steps(layout, context, ["Make a ground: Workshop & outdoors > Beach, with its dunes and the sea",
                                "Set the machine on its tracks, give its tool a joint, lay its cables through the guide",
                                "Select the machine, Draw the line…: click from the sea inland, Enter ends it",
                                "Click the part that digs, press This part digs",
                                "Red in the view: check the slot, the bend, the crossing or the uncut stretch",
                                "Add to animation, then Build & play"],
              key="fr_how_cable_run", used=R.there(scene))
        gap(layout)
        big(layout, "fresing.run_draw", "Draw the line…", "GREASEPENCIL")
        if not R.there(scene):
            hint(layout, context, "One line for the whole run: out of the water, over the beach, through the dunes to an open pit. " + SAY + ".")
            return
        row = layout.row(align=True)
        row.operator("fresing.run_draw", text="Add to its end…", icon="ADD").more = True
        row.operator("fresing.run_remove", text="Remove", icon="X")
        w = R.known(scene)
        self._machine(layout, scene)
        self._check(layout, scene, w)
        self._sections(layout, context, scene, s, w)
        self._ground(layout, s)
        self._film(layout, context, scene, s)
        self._state(layout, context, w)

    def _machine(self, layout, scene) -> None:
        from . import soil
        gap(layout)
        top = R.machine_of(scene)
        col = layout.column(align=True)
        row = col.row(align=True)
        row.label(text=DR.shown_name(top) if top is not None else "No machine", icon="OBJECT_DATA" if top is not None else "ERROR")
        row.operator("fresing.run_machine", icon="EYEDROPPER")
        rows = R.digging(scene, top)
        row = col.row(align=True)
        row.label(text=soil.shown_name(rows[0].part) + (f" and {len(rows) - 1} more" if len(rows) > 1 else "") if rows else "Nothing digs yet",
                  icon="RNDCURVE" if rows else "ERROR")
        row.operator("fresing.run_digs", icon="EYEDROPPER")

    def _check(self, layout, scene, w) -> None:
        """Always the same three rows, so nothing moves when a place becomes too tight."""
        gap(layout)
        box = layout.box()
        f = ops_cable_run.tight(scene)
        found = [q for q in w.run.findings if q.tight or q.fault] if w is not None and w.run is not None else []
        row = box.row()
        row.alert = bool(found)
        if w is None or w.run is None:
            row.label(text="Not checked yet: see below", icon="QUESTION")
        elif found:
            q = f or found[0]
            row.label(text=f"At {ut.about(q.s)}: " + (f"bend {ut.about(q.radius)}, needs {ut.about(q.needs)}" if q.tight and q.needs < 1e5 else q.summary)
                      + (f" · {len(found) - 1} more" if len(found) > 1 else ""), icon="ERROR")
        elif w.run.gaps:
            missing = next((g for g in w.run.gaps if g.slot > 0), None)
            if missing is not None:
                row.alert = True
                row.label(text=f"{ut.m(missing.slot)} uncut from {ut.m(missing.start)} to {ut.m(missing.end)}", icon="ERROR")
            else:
                row.label(text=w.run.gaps[0].words, icon="INFO")
        else:
            row.label(text="Everything goes through", icon="CHECKMARK")
        row = box.row(align=True)
        row.enabled = f is not None
        row.operator("fresing.run_mend", text="Round it", icon="SPHERECURVE").how = "round"
        row.operator("fresing.run_mend", text="Lift, turn, lower", icon="FILE_REFRESH").how = "lift"
        row = box.row(align=True)
        row.operator("fresing.run_check", icon="VIEWZOOM")
        sub = row.row(align=True)
        sub.enabled = len([q for q in found if q.tight]) > 1
        op = sub.operator("fresing.run_mend", text="Round every place")
        op.how, op.every = "round", True

    def _sections(self, layout, context, scene, s, w) -> None:
        gap(layout)
        row = layout.row(align=True)
        row.label(text="Sections")
        row.operator("fresing.run_sections", text="Read again", icon="FILE_REFRESH")
        layout.template_list("FRESING_UL_run_sections", "", s, "sections", s, "sections_index", rows=list_rows(len(s.sections), 2, 6))
        if not 0 <= s.sections_index < len(s.sections):
            return
        it = s.sections[s.sections_index]
        col = split_props(layout)
        col.prop(it, "kind")
        units_fields.prop(col, it, "start", "Starts at")
        units_fields.prop(col, it, "depth", "Depth")
        units_fields.prop(col, it, "speed", "Speed")
        units_fields.prop(col, it, "gives", "Walls give")
        row = layout.row()
        row.active = False
        row.label(text=R.smallest_words(scene, it), icon="BLANK1")

    def _ground(self, layout, s) -> None:
        gap(layout)
        col = split_props(layout)
        col.prop(s, "pit")
        sub = col.column(align=True)
        sub.enabled = s.pit
        units_fields.prop(sub, s, "pit_long", "Its length")
        units_fields.prop(sub, s, "pit_wide", "Its width")
        units_fields.prop(sub, s, "pit_deep", "Its depth")
        col.prop(s, "marks", slider=True)
        col.prop(s, "turf", slider=True)

    def _film(self, layout, context, scene, s) -> None:
        gap(layout)
        big(layout, "fresing.run_film", "Add to animation", "RENDER_ANIMATION")
        body = fold(layout, "fr_run_pieces", "Pieces of the film", icon="SEQUENCE", closed=True, state=plural(len(s.takes), "piece"))
        if body is None:
            return
        row = body.row()
        row.template_list("FRESING_UL_run_takes", "", s, "takes", s, "takes_index", rows=list_rows(len(s.takes), 2, 8))
        col = row.column(align=True)
        col.operator("fresing.run_piece", text="", icon="ADD").what = "ADD"
        col.operator("fresing.run_piece", text="", icon="REMOVE").what = "REMOVE"
        col.operator("fresing.run_piece", text="", icon="FILE_REFRESH").what = "AGAIN"
        if 0 <= s.takes_index < len(s.takes):
            it = s.takes[s.takes_index]
            col = split_props(body)
            col.prop(it, "view")
            units_fields.prop(col, it, "start", "From")
            units_fields.prop(col, it, "end", "To")
            col.prop(it, "seconds")
        col = split_props(body)
        col.prop(s, "camera")
        col.prop(s, "caption")
        body.operator("fresing.run_queue", icon="RENDERLAYERS")

    def _state(self, layout, context, w) -> None:
        """What is to know, in full – at the bottom, so nothing above it moves."""
        gap(layout)
        if w is None:
            hint(layout, context, "Something changed: it is looked at again with the next click on the line.")
        elif w.run is None:
            wrap(layout, context, w.why, icon="ERROR", alert=True)
        else:
            for f in sorted(w.run.findings, key=lambda x: not x.fault)[:4]:
                wrap(layout, context, f.words, icon="ERROR" if f.tight or f.fault else "INFO", alert=bool(f.tight or f.fault))
            for q in w.run.gaps[:3]:
                wrap(layout, context, q.words, icon="INFO")
            for words in w.notes:
                wrap(layout, context, words, icon="INFO")
            wrong = R.film_words(context.scene)
            if wrong:
                wrap(layout, context, wrong, icon="INFO")
        hint(layout, context, SAY + ".")


PANELS = (FRESING_PT_cable_run,)
CLASSES = (FRESING_UL_run_sections, FRESING_UL_run_takes)
