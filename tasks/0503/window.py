"""Study 0503 – the gear window (0478's prototype, kept: pick 2 A): opened as the app opens its Set-up / function windows
(``ops_setup.open_window`` with a mark of its own), then split into the cards strip on top (the 3D view's toolbar region
as a page, as Fresing Settings), the node canvas below left and a 3D view of the load below right.

Every screen change runs from timer steps (CLAUDE.md section 8: no area change in a handler, nothing set on a 3D view
before it was drawn)."""
from __future__ import annotations

import os

import bpy

import canvas as GN

MARK = "fr_gear"
SIZE = (1640, 940)          # px at UI scale 1: the window on a 2560 x 1440 screen
STRIP_H = 214               # the cards strip
CANVAS_SHARE = 0.60         # of the width below the strip
GN_TOOLBAR = [True]
APP = {"pkg": None}


def app(name):
    import importlib
    return importlib.import_module(APP["pkg"] + "." + name)


def gear_window():
    for w in bpy.context.window_manager.windows:
        try:
            if w.screen.get(MARK):
                return w
        except ReferenceError:
            pass
    return None


def parts(win):
    """(strip, canvas, view) areas of the gear window, any of them None while it is being laid out."""
    if win is None:
        return None, None, None
    canvas = next((a for a in win.screen.areas if a.type == "NODE_EDITOR"), None)
    views = sorted((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: -a.y)
    strip = views[0] if views else None
    view = views[1] if len(views) > 1 else None
    if canvas is None and len(views) == 1:
        view = None
    return strip, canvas, view


def open_window():
    sm = app("blender.ops_setup")
    pn = app("blender.panels")
    if MARK not in pn.SIDE_MARKS:
        pn.SIDE_MARKS = pn.SIDE_MARKS + (MARK,)          # an app window: no left panel in its toolbar region
    if MARK not in sm.PAGE_MARKS:
        sm.PAGE_MARKS = sm.PAGE_MARKS + (MARK,)          # the page sits in the toolbar region (no Blender tools there)
    win, area, _region = sm.main_view()
    sm.open_window(win, area, mark=MARK, value=1, size=SIZE)


def _split(win, area, direction, factor):
    before = list(win.screen.areas)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area):
        bpy.ops.screen.area_split(direction=direction, factor=factor)
    return [a for a in win.screen.areas if a not in before]


def layout_step(scene) -> bool:
    """One step of laying the window out; True when it is done."""
    win = gear_window()
    if win is None:
        return False
    editors = app("blender.editors")
    if not editors.settled():
        return False
    areas = list(win.screen.areas)
    if len(areas) == 1:
        a = areas[0]
        if a.height < 300:
            return False
        _split(win, a, "HORIZONTAL", 1.0 - STRIP_H / a.height)
        return False
    strip, canvas, view = parts(win)
    if len(areas) == 2:
        low = min(areas, key=lambda x: x.y)
        _split(win, low, "VERTICAL", CANVAS_SHARE)
        return False
    if canvas is None:
        low = sorted((a for a in areas if a.type == "VIEW_3D"), key=lambda x: (x.y, x.x))
        left = low[0]
        left.ui_type = GN.TREE
        sp = left.spaces.active
        sp.node_tree = GN.tree()
        sp.show_region_ui = False
        sp.show_region_toolbar = GN_TOOLBAR[0]          # the gear strip (pictures: click a node, then a piece)
        return False
    # the load's view: once drawn
    sp = view.spaces.active
    for name, value in (("show_region_toolbar", False), ("show_region_ui", False), ("show_region_header", True),
                        ("show_gizmo", True)):
        if getattr(sp, name) != value:
            setattr(sp, name, value)
    sp.overlay.show_overlays = True
    sp.shading.type = "SOLID"
    sp.shading.color_type = "MATERIAL"
    rv = sp.region_3d
    rv.view_perspective = "PERSP"
    from mathutils import Euler
    rv.view_rotation = Euler((1.18, 0.0, 0.62)).to_quaternion()
    rv.view_location = (0.0, 0.0, 1.05)
    rv.view_distance = 4.6
    # the strip: toolbar page as wide as its area
    ssp = strip.spaces.active
    if not ssp.show_region_toolbar:
        ssp.show_region_toolbar = True
    if ssp.show_region_ui:
        ssp.show_region_ui = False
    tools = next((r for r in strip.regions if r.type == "TOOLS"), None)
    if tools is not None and tools.width > 1 and abs(tools.width - (strip.width - 4)) > 6:
        app("blender.ui_left").fit_width(strip, strip.width - 4)
    return True


# ---------------------------------------------------------------------------------------------------------------------
# the cards strip (0478's, the cards of G1 + the mock-up's two)

CARDS = (("1 leg", "1 leg", "chain"), ("2 legs", "2 legs", "master_link"), ("4 legs", "4 legs", "quad_set"),
         ("spreader", "Spreader + 4", "spreader"), ("b", "Hoist + 2 legs", "hoist"),
         ("s", "Spreader on 2 legs", "spreader"))


class FRGEARTD_PT_cards(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"
    bl_label = "Lifting gear"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        win = context.window
        try:
            return bool(win.screen.get(MARK)) and context.area.y >= max(a.y for a in win.screen.areas)
        except (AttributeError, ReferenceError, ValueError):
            return False

    def draw(self, context):
        import pictures as PIC
        layout = self.layout
        layout.label(text="Start from a card – then add gear on the canvas below: it snaps in below the node",
                     icon="INFO")
        row = layout.row(align=False)
        for card, title, kind in CARDS:
            col = row.column(align=True)
            ic = PIC.icon(kind, {"bottom": [0, 0, 0, 0]} if kind == "spreader" else {})
            r = col.row()
            r.alignment = "CENTER"
            if ic:
                r.template_icon(icon_value=ic, scale=4.0)
            col.operator("frgeartd.card", text=title).card = card
        side = row.column(align=True)
        side.scale_y = 1.4
        side.label(text="Save to the library…  ·  Load a saved set… (G2)")
        b = side.row()
        b.scale_y = 1.3
        b.label(text="Put on the load (G2)", icon="CON_CHILDOF")


CLASSES = (FRGEARTD_PT_cards,)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
