"""Study 0478 – the gear window (prototype): opened as the app opens its Set-up / function windows
(``ops_setup.open_window`` with a mark of its own), then split into the cards strip on top (the 3D view's toolbar region
as a page, as Fresing Settings), the node canvas below left and a 3D view of the load below right.

Every screen change runs from timer steps (CLAUDE.md section 8: no area change in a handler, nothing set on a 3D view
before it was drawn)."""
from __future__ import annotations

import os

import bpy

import gear_nodes as GN
import graph as G

MARK = "fr_gear"
SIZE = (1640, 940)          # px at UI scale 1: the window on a 2560 x 1440 screen
STRIP_H = 214               # the cards strip
CANVAS_SHARE = 0.60         # of the width below the strip
_PREV = {"coll": None}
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
        tree = GN.canvas(scene)
        sp.node_tree = tree
        sp.show_region_ui = False
        sp.show_region_toolbar = False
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
# the cards strip
# ---------------------------------------------------------------------------------------------------------------------

def card_pictures(folder):
    """A small front view of each card's gear (the stand-in preview's layout), drawn with numpy, saved as PNG."""
    import numpy as np
    import preview
    import bpy.utils.previews
    if _PREV["coll"] is None:
        _PREV["coll"] = bpy.utils.previews.new()
    os.makedirs(folder, exist_ok=True)
    W, H = 200, 150
    for card in G.CARDS:
        g = G.template(card)
        flat, pos, down = preview._pos(g)
        img = np.zeros((H, W, 4), np.float32)
        img[...] = (0.20, 0.21, 0.22, 1.0)
        xs = [p.x for p in pos.values()]
        zs = [p.z for p in pos.values()]
        x0, x1, z0, z1 = min(xs) - 0.3, max(xs) + 0.3, min(zs) - 0.25, max(zs) + 0.15

        def px(p):
            return (int((p.x - x0) / (x1 - x0) * (W - 1)), int((p.z - z0) / (z1 - z0) * (H - 1)))

        def line(a, b, col, r=1):
            n = max(abs(a[0] - b[0]), abs(a[1] - b[1]), 1)
            for t in np.linspace(0, 1, n + 1):
                x, y = int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t)
                img[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1] = col
        # the load
        a, b = px(type(pos[next(iter(pos))])((-1.0, 0, 0.0))), px(type(pos[next(iter(pos))])((1.0, 0, 0.15)))
        img[a[1]:b[1] + 1, a[0]:b[0] + 1] = (0.15, 0.32, 0.62, 1)
        nodes = {n["id"]: n for n in flat["nodes"]}
        for nid, p in pos.items():
            for c, _k in down[nid]:
                line(px(p), px(pos[c]), (0.92, 0.70, 0.12, 1))
        for nid, p in pos.items():
            fam = G.KINDS[nodes[nid]["kind"]].family
            q = px(p)
            r = 4 if fam in ("start", "hoist", "frame") else 2
            col = (0.55, 0.85, 0.45, 1) if fam == "start" else (0.95, 0.95, 0.95, 1)
            img[max(0, q[1] - r):q[1] + r + 1, max(0, q[0] - r):q[0] + r + 1] = col
        name = "card_" + card.replace(" ", "_").replace("+", "and")
        im = bpy.data.images.get(name) or bpy.data.images.new(name, W, H, alpha=True)
        im.pixels.foreach_set(img.ravel())
        path = os.path.join(folder, name + ".png")
        im.filepath_raw = path
        im.file_format = "PNG"
        im.save()
        bpy.data.images.remove(im)
        if name not in _PREV["coll"]:
            _PREV["coll"].load(name, path, "IMAGE")


class FRGEAR_PT_cards(bpy.types.Panel):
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
        layout = self.layout
        top = layout.row()
        top.label(text="Start from a card – then change it on the canvas below", icon="INFO")
        row = layout.row(align=False)
        coll = _PREV["coll"]
        for card in G.CARDS:
            col = row.column(align=True)
            name = "card_" + card.replace(" ", "_").replace("+", "and")
            if coll is not None and name in coll:
                col.template_icon(icon_value=coll[name].icon_id, scale=5.2)
            op = col.operator("frgear.template", text=card.capitalize())
            op.card = card
        side = row.column(align=True)
        side.scale_y = 1.4
        side.operator("frgear.stub", text="Use once", icon="CHECKMARK").what = "Use once"
        side.operator("frgear.stub", text="Save to the library…", icon="FILE_TICK").what = "Save to the library"
        side.operator("frgear.stub", text="Load a saved set…", icon="FILEBROWSER").what = "Load a saved set"
        b = side.row()
        b.scale_y = 1.3
        b.operator("frgear.put_on_load", text="Put on the load", icon="CON_CHILDOF", depress=True)


class FRGEAR_OT_stub(bpy.types.Operator):
    """(Prototype: not made in this study)"""
    bl_idname = "frgear.stub"
    bl_label = "Not in the prototype"
    what: bpy.props.StringProperty()

    def execute(self, context):
        self.report({"INFO"}, f"{self.what}: not in the prototype (G2)")
        return {"FINISHED"}


CLASSES = (FRGEAR_PT_cards, FRGEAR_OT_stub)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    if _PREV["coll"] is not None:
        bpy.utils.previews.remove(_PREV["coll"])
        _PREV["coll"] = None
