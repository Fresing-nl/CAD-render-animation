"""The Lifting gear window's two pages (task 0546): the cards strip on top and the words under the canvas. Each is
drawn in the toolbar region of a 3D view of the window (a region without tabs, as Fresing Settings' page), so they
are registered by ``gear_window.register`` – not in the Fresing tab, not in the left panel."""
from __future__ import annotations

import bpy

from ..core import gear_layout as GL
from ..core import gear_points as GP
from ..core import lifting_set as LS
from ..core import places
from ..core import units_text as UT
from ..core.words import plural
from . import gear_nodes as GN
from . import gear_window as GW
from . import lifting
from . import ops_gear as OG
from . import lifting
from . import lifting_rig as RG
from . import lifting_wrap as LW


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
            head.label(text=f"No load: make one in {places.where('lifting_load')}", icon="ERROR")
            return
        kg, _src = lifting.load_mass(context.scene, ld)
        head.label(text=f"{ld.name} · {UT.t(kg / 1000, 2)}" if kg else ld.name, icon="OBJECT_DATA")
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
        ends = LW.end_ids(g)                                 # task 0604d: slings round a part keep their spot on the load
        probs = LS.problems(LW.filled(g, ld) if ends else g, solving=True, lookup=RG.lookup(context.scene))
        for p in probs[:3]:
            _wrap(layout, context, p, icon="ERROR", alert=True)
        if not probs and GN.STATE.get("summary"):
            text, icon, alert = GN.summary_now()
            _wrap(layout, context, text, icon=icon, alert=alert)
            from . import lifting_sea
            if lifting_sea.on(context.scene):               # task 0833d
                _wrap(layout, context, lifting_sea.said(context.scene), icon="INFO")
        ids = GP.numbered(g)
        have = GW.taken(ld)
        row = layout.row()
        if ends and not ids:
            got = len([i for i in ends if LW.point_of(ld, i) is not None])
            row.label(text=f"Slings round a part: {got} of {plural(len(ends), 'spot')} picked on the load",
                      icon="EMPTY_SINGLE_ARROW")
        else:
            row.label(text=f"Lifting points: {len([i for i in ids if i in have])} of {plural(len(ids), 'point')} "
                           "picked on the load", icon="EMPTY_SINGLE_ARROW")
        nid = GN.selected() or GW.W["lit"]
        p = GW.point_of(ld, nid) if nid else None
        if p is not None and p.obj is not None:
            r = layout.row()
            k = GW.number_of(ld, nid)
            part = p.obj.get("fr_name", p.obj.name)
            r.label(text=f"Point {k}: {part} · hole Ø{UT.mm(p.hole)} · plate {UT.mm(p.plate)}")
            r.enabled = not GN.lock_on()
            r.operator("fresing.gear_point_remove", text="Remove", icon="X").node = nid
            if GP.is_eye_bolt(part):
                _wrap(layout, context, "Point " + str(k) + ": " + GP.EYE_BOLT, icon="ERROR")
        if p is None and nid and (g.node(nid) or {}).get("kind") == LS.ROUND_PART:
            draw_end(layout, context, ld, g, nid)                 # task 0604d: a sling round a part – its settings
        sel = GN.selected()
        if sel and (g.node(sel) or {}).get("kind") == LS.HEAVE_UNIT:
            draw_unit(layout, context, ld, g, sel)             # task 0858g
        if sel and (g.node(sel) or {}).get("kind") in LS.LEGS:
            draw_sling(layout, context, ld, g, sel)                # task 0657b: its size and length from the table (0657e:
            #                                                        a chain leg and a wire rope leg too)
        newer, name = GW.newer_line(ld, GN.selected()) if GN.selected() else ("", "")
        if newer:                                       # task 0607: its node card says a newer one is in the library
            r = layout.row()
            r.label(text=newer.split(" – ")[0], icon="INFO")
            r.enabled = not GN.lock_on()
            r.operator("fresing.own_gear_use_newer", text="Use the new one").name = name
        for words, st in GW.put_words(ld)[:6]:
            _wrap(layout, context, words, icon={"bad": "ERROR", "warn": "ERROR"}.get(st, "INFO"), alert=st == "bad")


def draw_unit(layout, context, ld, g, nid) -> None:
    """The selected passive heave unit (task 0858g): its numbers, how far it stands out under this load, and "Type own
    numbers…". Three rows that are always there (the panel stays still)."""
    from .ui import hint
    from ..core import gear_swell as SW
    u = SW.unit_of(g.node(nid) or {}, RG.lookup())
    box = layout.box()
    col = box.column(align=True)
    if u.problems:
        col.label(text=u.problems[0], icon="ERROR")
    else:
        col.label(text=f"Load {UT.t((u.load_min or 0) / 1000)} – {UT.t((u.load_max or 0) / 1000)} · "
                       f"stroke {UT.m(u.stroke, 2)} · {UT.kg(u.mass)}")
        col.label(text=f"{UT.m(u.length_in, 2)} in, {UT.m(u.length_out, 2)} out · own period "
                       + (f"{u.period:.1f} s" if u.period else "not known"))
        mass, _src = lifting.load_mass(context.scene, ld)
        pos = SW.position(u, SW.carried(LS.flatten(g), nid, float(mass), RG.lookup()))
        state = f"fully {pos.end}" if pos.end else "in its stroke"
        col.label(text=f"Under this load: {UT.m(pos.length, 2)} long, {state}")
    r = box.row()
    r.enabled = not GN.lock_on()
    r.operator("fresing.gear_unit_numbers", text="Type own numbers…", icon="GREASEPENCIL").node = nid
    hint(box, context, "Counted as a heavy link: how the load moves under it is not checked")


def draw_sling(layout, context, ld, g, nid) -> None:
    """The selected sling's, chain's or wire rope's Size and Length (task 0657b, the owner's Q1 and Q3; 0657e): picked from
    the sling table in use (your company's, else the EN 1492 colour code and the built-in sizes), a length off the list typed; under them one grey line saying
    where its colour and size come from – always there (the panel stays still) – and, when the library holds a newer
    version of its table, the line that offers it."""
    from . import sling_tables as ST
    n = g.node(nid) or {}
    kind = n.get("kind", "round_sling")
    from .ui import hint
    std = ST.in_use()
    box = layout.box()
    col = box.column(align=True)
    col.enabled = not GN.lock_on()
    row = col.split(factor=0.58, align=True)
    a = row.split(factor=0.22, align=True)
    a.label(text="Size")
    a.menu("FRESING_MT_gear_sling_size", text=ST.size_words(kind, n, std))
    b = row.split(factor=0.34, align=True)
    b.label(text="Length")
    r = b.row(align=True)
    r.menu("FRESING_MT_gear_sling_length", text=f"{ST.length_of(n):g} m")
    r.operator("fresing.gear_leg_length", text="", icon="GREASEPENCIL").node = nid
    hint(box, context, ST.from_line(kind, n, std))
    words, sid = ST.newer_line(ld, nid)
    if words:                                         # at the bottom of the box: nothing under it moves
        r = box.row()
        r.label(text=words, icon="INFO")
        r.enabled = not GN.lock_on()
        r.operator("fresing.gear_slings_use_newer", text="Use the new one").table = sid


def _choice(layout, nid, key, label, options, current, split=0.30):
    """One label, then a button for each choice (the current one pressed in)."""
    sp = layout.split(factor=split)
    sp.label(text=label)
    r = sp.row(align=True)
    for text, value in options:
        op = r.operator("fresing.gear_end_set", text=text, depress=value == current)
        op.node, op.key, op.value = nid, key, value
    return r


def _degrees(layout, nid, key, label, value, split=0.30, enabled=True):
    """A turn typed with ‹ 15° › buttons: the middle button shows the value and sets it back to 0."""
    sp = layout.split(factor=split)
    sp.label(text=label)
    r = sp.row(align=True)
    r.enabled = enabled
    for text, v in (("‹ 15°", value - OG.TURN_STEP), (f"{value:g}°", 0.0), ("15° ›", value + OG.TURN_STEP)):
        op = r.operator("fresing.gear_end_set", text=text)
        op.node, op.key, op.value = nid, key, f"{OG._norm_turn(v):g}"
    return r


def draw_end(layout, context, ld, g, nid) -> None:
    """The selected "Round a part" end's few choices (task 0604d, the owner's picks 3 and 5): hitch, wraps, the plane's
    turn (typed, ‹ 15° ›), the choke point, pads, Over the balance point, Pick the spot again, and its own check lines.
    Five rows that are always there (the panel stays still): what does not apply is greyed, never left out."""
    n = g.node(nid) or {}
    wrap = LW.point_of(ld, nid)
    box = layout.box()
    col = box.column(align=True)
    col.enabled = not GN.lock_on()
    head = col.split(factor=0.62)
    who = g.title(nid)
    who = who[:1].upper() + who[1:]
    part = ""
    if wrap is not None and wrap.obj is not None:
        part = " round " + wrap.obj.get("fr_name", wrap.obj.name)
    head.label(text=(who + part) if wrap is not None else f"{who}: click the part on the right to pick the spot",
               icon="CON_CHILDOF")
    head.operator("fresing.gear_end_repick", icon="RESTRICT_SELECT_OFF").node = nid
    two = col.split(factor=0.62, align=True)                       # hitch | wraps on one row
    now = "across" if LS.across(g, nid) else n.get("hitch", "choke")
    r = _choice(two, nid, "hitch", "Hitch", (("Choke", "choke"), ("Basket", "basket")), now, 0.274)
    r = r.row(align=True)                                          # task 0655e: greyed when it cannot (the tooltip says why)
    r.enabled = now == "across" or not GL.across_refusal(g, nid, RG.lookup())
    op = r.operator("fresing.gear_end_set", text="2 padeyes", depress=now == "across")
    op.node, op.key, op.value = nid, "hitch", "across"
    _choice(two, nid, "wraps", "Wraps", (("Once", "1"), ("Twice", "2")), str(n.get("wraps", 1)), 0.34)
    _degrees(col, nid, "turn", "Turn the plane", float(n.get("turn", 0.0) or 0.0), 0.17)
    at = n.get("choke_at")
    sp = col.split(factor=0.17)
    sp.label(text="Choke point")
    r = sp.row(align=True)
    for text, value in (("Towards the hook", ""), ("Where I put it", f"{float(at or 0.0):g}")):
        op = r.operator("fresing.gear_end_set", text=text, depress=value == ("" if at is None else f"{float(at):g}"))
        op.node, op.key, op.value = nid, "choke_at", value
    v = float(at or 0.0)
    for text, val in (("‹ 15°", v - OG.TURN_STEP), (f"{v:g}°", 0.0), ("15° ›", v + OG.TURN_STEP)):
        b = r.row(align=True)
        b.enabled = at is not None
        op = b.operator("fresing.gear_end_set", text=text)
        op.node, op.key, op.value = nid, "choke_at", f"{OG._norm_turn(val):g}"
    pads = bool(n.get("pads", False))
    last = col.split(factor=0.5, align=True)
    op = last.operator("fresing.gear_end_set", text="Pads on the edges",
                       icon="CHECKBOX_HLT" if pads else "CHECKBOX_DEHLT")
    op.node, op.key, op.value = nid, "pads", "0" if pads else "1"
    b = last.row()
    b.enabled = wrap is not None
    b.operator("fresing.gear_end_balance", icon="MOD_DYNAMICPAINT").node = nid
    name = str(n.get("name") or "")
    for st, words in LW.check_spots(ld):
        if f"sling {name} " in words:
            _wrap(box, context, words, icon="ERROR", alert=st == "red")


PAGES = (FRESING_PT_gear_cards, FRESING_PT_gear_words)
