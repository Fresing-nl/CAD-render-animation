"""The Lifting gear window's two pages (task 0546): the cards strip on top and the words under the canvas. Each is
drawn in the toolbar region of a 3D view of the window (a region without tabs, as Fresing Settings' page), so they
are registered by ``gear_window.register`` – not in the Fresing tab, not in the left panel."""
from __future__ import annotations

import bpy

from ..core import gear_points as GP
from ..core import lifting_set as LS
from ..core.words import plural
from . import gear_nodes as GN
from . import gear_window as GW
from . import lifting


def _area_is(context, which: str) -> bool:
    win = GW.window_of(context)
    if win is None:
        return False
    a = GW.parts(win)[which]
    return a is not None and context.area is not None and a.as_pointer() == context.area.as_pointer()


def _wrap(layout, context, text, icon="NONE", alert=False):
    from .ui import wrap
    return wrap(layout, context, text, icon=icon, alert=alert)


class FRESING_PT_gear_cards(bpy.types.Panel):
    """The Lifting gear window's cards: start from a card or a saved set; Save, Use once, Put on the load"""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Lifting gear"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return _area_is(context, "strip")

    def draw(self, context):
        from . import gear_pictures as PIC
        from . import ops_gear
        layout = self.layout
        ld = GW.the_load(context.scene)
        locked = GN.lock_on()
        head = layout.row()
        if ld is None:
            head.label(text="No load: make one in 3 Lifting > Load", icon="ERROR")
            return
        kg, _src = lifting.load_mass(context.scene, ld)
        head.label(text=f"{ld.name} · {kg / 1000:.2f} t" if kg else ld.name, icon="OBJECT_DATA")
        head.label(text=GN.CLIENT if locked else
                   "Start from a card – then click a node and a piece in the gear strip; click the holes on the load")
        row = layout.row(align=False)
        cards = row.row(align=False)
        cards.enabled = not locked
        for name, title, _kind, _node in ops_gear.CARDS:
            col = cards.column(align=True)
            kind, node = ops_gear.card_picture(name)
            r = col.row()
            r.alignment = "CENTER"
            r.template_icon(icon_value=PIC.icon_id(kind, node, 128), scale=4.6)
            col.operator("fresing.gear_card", text=title).card = name
        mine = [it for it in ops_gear.own_sets() if it.data.get("kind") == "rigging_set"][:3]
        for it in mine:
            col = cards.column(align=True)
            g = (it.data.get("rigging") or {}).get("graph") or {}
            r = col.row()
            r.alignment = "CENTER"
            r.template_icon(icon_value=PIC.icon_id("group", {"graph": g}, 128), scale=4.6)
            op = col.operator("fresing.gear_load_set", text=f"{it.data.get('name', '')} ({ops_gear.badge(it)})")
            op.item = it.path
        side = row.column(align=True)
        side.ui_units_x = 11
        side.operator_menu_enum("fresing.gear_load_set", "item", text="Load a saved set", icon="FILE_FOLDER")
        side.operator("fresing.gear_save", icon="FILE_TICK")
        side.operator("fresing.gear_use_once", icon="CHECKMARK")
        side.separator()
        b = side.row(align=True)
        b.scale_y = 1.5
        b.operator("fresing.gear_put_on", icon="CON_CHILDOF")
        side.operator("fresing.gear_take_off", icon="X")
        side.separator()
        side.operator("fresing.gear_window_close", icon="PANEL_CLOSE")


class FRESING_PT_gear_words(bpy.types.Panel):
    """The Lifting gear window's words under the canvas: the set's problems, its rating, what Put on the load found"""
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "The set"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return _area_is(context, "words")

    def draw(self, context):
        layout = self.layout
        ld = GW.the_load(context.scene)
        if ld is None:
            return
        g = GW.graph(ld)
        if GN.lock_on():
            layout.label(text=GN.CLIENT, icon="LOCKED")
        if W_msg := GW.W["msg"]:
            _wrap(layout, context, W_msg, icon="ERROR" if GW.W["bad"] else "INFO", alert=GW.W["bad"])
        if not g.nodes:
            layout.label(text=GP.NO_SET, icon="INFO")
            return
        from . import lifting_rig as RG
        probs = LS.problems(g, solving=True, lookup=RG.lookup(context.scene))
        for p in probs[:3]:
            _wrap(layout, context, p, icon="ERROR", alert=True)
        if not probs and GN.STATE.get("summary"):
            icon, alert = GN.summary_look()
            _wrap(layout, context, GN.STATE["summary"], icon=icon, alert=alert)
        ids = GP.numbered(g)
        have = GW.taken(ld)
        row = layout.row()
        row.label(text=f"Lifting points: {len([i for i in ids if i in have])} of {plural(len(ids), 'point')} "
                       "picked on the load", icon="EMPTY_SINGLE_ARROW")
        nid = GN.selected() or GW.W["lit"]
        p = GW.point_of(ld, nid) if nid else None
        if p is not None and p.obj is not None:
            r = layout.row()
            k = GW.number_of(ld, nid)
            part = p.obj.get("fr_name", p.obj.name)
            r.label(text=f"Point {k}: {part} · hole Ø{p.hole * 1000:.0f} mm · plate {p.plate * 1000:.0f} mm")
            r.enabled = not GN.lock_on()
            r.operator("fresing.gear_point_remove", text="Remove", icon="X").node = nid
            if GP.is_eye_bolt(part):
                _wrap(layout, context, "Point " + str(k) + ": " + GP.EYE_BOLT, icon="ERROR")
        newer, name = GW.newer_line(ld, GN.selected()) if GN.selected() else ("", "")
        if newer:                                       # task 0607: its node card says a newer one is in the library
            r = layout.row()
            r.label(text=newer.split(" – ")[0], icon="INFO")
            r.enabled = not GN.lock_on()
            r.operator("fresing.own_gear_use_newer", text="Use the new one").name = name
        for words, st in GW.put_words(ld)[:6]:
            _wrap(layout, context, words, icon={"bad": "ERROR", "warn": "ERROR"}.get(st, "INFO"), alert=st == "bad")


PAGES = (FRESING_PT_gear_cards, FRESING_PT_gear_words)
