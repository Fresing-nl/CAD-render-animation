"""Real place step 1 in the maker's existing WINDOW region. Only accepting the draft writes to the project."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import bpy

from ..core import geo, place_store
from ..core.place_map import Editor, degrees, size
from ..core.place_shape import from_json
from . import compat, maker_window, place_fetch as F


TOOLS = {"MOVE": ("Move / edit", "Drag the map or the area. Drag a corner, click a side to add one, right-click to remove."),
         "SQUARE": ("Square", "Drag from one corner to the opposite corner."),
         "CIRCLE": ("Circle", "Drag from the middle to the edge."),
         "LINES": ("Corner by corner", "Click each corner. Enter or the first corner closes the area."),
         "HAND": ("By hand", "Hold the left button and draw around the area. Release to close.")}
ENTER = {"RET", "NUMPAD_ENTER"}


def _last():
    return Path(F.map_folder(), "view.json")


def _editor(scene):
    from . import ops_real_place as op
    mk, at = scene.fresing.maker, op.at(scene)
    if at:
        z = 18
        while z > 2 and max(mk.place_width, mk.place_depth) > 360*geo.tile_metres_per_pixel(at[0], z):
            z -= 1
        e = Editor(*at, z)
        try:
            e.area = at, from_json(mk.place_shape, mk.place_width, mk.place_depth)
        except ValueError:
            pass
        return e
    try:
        lat, lon, z = json.loads(_last().read_text(encoding="utf-8"))
        if abs(lat) <= 85.06 and abs(lon) <= 180 and isinstance(z, int) and 2 <= z <= 19:
            return Editor(lat, lon, z)
    except (OSError, ValueError, TypeError):
        pass
    return Editor()


class View:
    def __init__(self, scene, access):
        self.editor = _editor(scene)
        self.policy, self.keys, _, ask = access
        self.reader = None
        self.pictures = {}
        self.buttons = {}
        self.visible = []
        self.mouse = (0, 0)
        self.focus = self.text = self.query = self.search = self.waiting = self.note = ""
        self.results = []
        self.next_check = self.ready = 0.
        self.closed = False
        if not ask:
            self.connect(scene)

    def connect(self, scene):
        self.reader = F.MapReader(scene, self.policy, self.keys)
        self.focus = "search" if "search" in self.keys else ""

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.reader:
            self.reader.job.cancel()
            try:
                _last().parent.mkdir(parents=True, exist_ok=True)
                _last().write_text(json.dumps((*degrees(*self.editor.centre), self.editor.zoom)), encoding="utf-8")
            except OSError:
                pass
        self.pictures.clear()

    def tick(self):
        if not self.reader:
            return False
        now = time.monotonic()
        if now >= self.next_check:
            self.next_check = now + 1
            if F.map_access() != (self.policy, self.keys, "", False):
                self.close()
                return True
        answer = self.reader.poll()
        visible = dict(self.visible)
        if answer:
            key, result = answer
            if isinstance(key, str):
                if self.waiting == key:
                    self.waiting = ""
                    self.results = result or []
                    self.note = ("Search unavailable. Try a link or coordinates." if result is None else
                                 "" if result else "No places found. Try the town and country.")
            elif key in visible:
                self.pictures[key] = (result, None) if result is not None else None
        if self.search and self.reader.start(self.search):
            self.search = ""
        elif now >= self.ready and not self.reader.thread:
            for k in list(self.pictures):
                if k not in visible:
                    del self.pictures[k]
            for k in visible:
                if k not in self.pictures:
                    self.reader.start(k)
                    break
        return bool(answer)

    def field(self, event, clipboard):
        k = event.type
        if k == "ESC":
            self.focus = self.text = ""
        elif k in ENTER:
            if self.focus == "search":
                if self.text.strip():
                    self.query = self.search = self.waiting = self.text.strip()
                    self.results = []
                    self.note = ""
            else:
                try:
                    self.editor.change(self.focus, float(self.text.replace(",", ".")))
                    self.note = ""
                except ValueError:
                    self.note = "Type a positive size in metres."
                    return
            self.focus = self.text = ""
        elif k == "BACK_SPACE":
            self.text = self.text[:-1]
        elif event.ctrl and k == "A":
            self.text = ""
        elif event.ctrl and k == "V":
            self.text = (self.text + " ".join(clipboard.split()))[:160]
        elif event.unicode and event.unicode.isprintable() and not event.ctrl:
            self.text = (self.text + event.unicode)[:160]

    def choice(self, scene, key):
        e = self.editor
        self.focus = self.text = self.note = ""
        if key == "yes":
            try:
                if F.policy() != self.policy:
                    return "cancel"
                F.agree(self.keys)
                self.connect(scene)
            except F.Refused as ex:
                self.note = str(ex)
        elif key in ("cancel", "apply", "get"):
            return key
        elif key == "search":
            self.focus = key
            self.waiting = self.search = ""
            self.results = []
        elif isinstance(key, int):
            label, lat, lon = self.results[key]
            self.query = label
            e.remember()
            e.area, e.pending, e.tool = None, [], "MOVE"
            e.centre, e.zoom = Editor(lat, lon).centre, 15
            self.results = []
        elif key in TOOLS:
            e.abort()
            e.tool = key
        elif key == "undo":
            e.undo()
        elif key in ("Width", "Depth", "Radius"):
            self.focus = key
        elif key in ("+", "−"):
            e.closer(e.origin, 1 if key == "+" else -1)
        elif key == "retry":
            self.pictures = {k: v for k, v in self.pictures.items() if v}
        return None

    def event(self, context, event, xy):
        e, k = self.editor, event.type
        self.mouse = xy
        if k == "MOUSEMOVE":
            if e.drag:
                e.motion(xy)
                self.ready = time.monotonic() + .15
            return
        if event.value == "RELEASE" and k in {"LEFTMOUSE", "MIDDLEMOUSE"} and e.drag:
            e.motion(xy, True)
            return
        if k == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"}:
            for key, (x, y, w, h) in reversed(self.buttons.items()):
                if x <= xy[0] <= x+w and y <= xy[1] <= y+h:
                    return self.choice(context.scene, key)
            if self.results:
                self.results = []
                return
            self.focus = self.note = self.text = ""
            if self.reader:
                if event.value == "DOUBLE_CLICK" and e.tool == "MOVE":
                    e.closer(xy, 1, True)
                else:
                    e.begin(xy)
            return
        if event.value != "PRESS":
            return
        if event.ctrl and k == "Z":
            e.undo()
        elif k in {"WHEELUPMOUSE", "WHEELDOWNMOUSE"} and self.reader:
            e.closer(xy, 1 if k == "WHEELUPMOUSE" else -1)
            self.ready = time.monotonic() + .18
        elif k in {"MIDDLEMOUSE", "RIGHTMOUSE"} and self.reader:
            e.begin(xy, k)
        elif self.focus:
            self.field(event, context.window_manager.clipboard if event.ctrl and k == "V" else "")
        elif k == "ESC":
            if self.results:
                self.results = []
            elif e.drag or e.tool != "MOVE":
                e.abort()
            else:
                return "cancel"
        elif k in ENTER:
            e.close()

    def selection(self):
        if self.editor.pending or not self.editor.area:
            return None, ""
        at, s = self.editor.area
        if why := s.fault():
            return None, why
        try:
            return place_store.Square.of(*at, *size(s)), ""
        except ValueError as ex:
            return None, str(ex)

    def accept(self, scene):
        from . import ops_real_place as op
        sq, why = self.selection()
        if not sq or compat.blocked(scene):
            self.note = why or "This project is read-only."
            return False
        s = self.editor.area[1]
        mk = scene.fresing.maker
        op.set_square(scene, sq)
        mk["place_text"] = geo.in_words(sq.lat, sq.lon)
        mk.place_shape = "" if s.kind == "SQUARE" else s.to_json()
        op.state(scene).update(choices=(), message="", error="", sure=[])
        op.hide_picture(scene)
        return True


class FRESING_OT_place_map(bpy.types.Operator):
    """Search for a place with Enter or move the map. Draw an area and use it in step 2. Esc leaves the project unchanged"""
    bl_idname = "fresing.place_map"
    bl_label = "Open the map"
    bl_options = {"INTERNAL", "UNDO"}

    @classmethod
    def poll(cls, context):
        return maker_window.window_of(context) is not None and not F.busy()

    def execute(self, context):
        from . import ops_real_place as op
        st = op.state(context.scene)
        access = F.map_access()
        if access[2] or st.get("map_view"):
            return {"CANCELLED"}
        self.uid = context.scene.session_uid
        self.view = st["map_view"] = View(context.scene, access)
        self.timer = context.window_manager.event_timer_add(.065, window=context.window)
        context.window_manager.modal_handler_add(self)
        maker_window.redraw()
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        from . import ops_real_place as op
        self.view.close()
        if op.S.get(self.uid, {}).get("map_view") is self.view:
            op.S[self.uid].pop("map_view")
        context.window_manager.event_timer_remove(self.timer)
        maker_window.redraw()

    def modal(self, context, event):
        from . import ops_real_place as op
        st = op.S.get(self.uid, {})
        v = self.view
        region = maker_window.view_region(maker_window.area_of(context.window))
        if (not region or context.scene.session_uid != self.uid or not st.get("open") or st.get("map_view") is not v
                or context.scene.fresing.maker.tab != "OUTDOOR" or v.closed or F.busy() or op.MP.busy()):
            self.cancel(context)
            return {"CANCELLED"}
        if event.type.startswith("TIMER"):
            if event.type == "TIMER" and v.tick():
                region.tag_redraw()
            return {"PASS_THROUGH"}
        xy = event.mouse_x-region.x, event.mouse_y-region.y
        if not (0 <= xy[0] < region.width and 0 <= xy[1] < region.height) and not v.editor.drag:
            if event.type == "LEFTMOUSE" and event.value == "PRESS":
                v.focus = v.text = ""
            if not v.focus or event.type.endswith("MOUSE") or event.type == "MOUSEMOVE":
                return {"PASS_THROUGH"}
        if event.type in {"NONE", "WINDOW_DEACTIVATE", "INBETWEEN_MOUSEMOVE"}:
            return {"PASS_THROUGH"}
        action = v.event(context, event, xy)
        region.tag_redraw()
        if action == "cancel":
            self.cancel(context)
            return {"CANCELLED"}
        if action in ("apply", "get") and v.accept(context.scene):
            self.cancel(context)
            if action == "get":
                sq = op.square(context.scene)
                if not F.question(sq, op.wants(context.scene, sq))["ask"]:
                    op.fetch(context.scene)
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_place_map,)


def draw(v, ctx):
    """The controls and their hit rectangles are made together in region pixels."""
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    from gpu_extras.presets import draw_texture_2d
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    from ..core.ui_colours import Box
    from . import ops_real_place as op, ui_colours

    w, h = ctx.region.width, ctx.region.height
    e = v.editor
    e.origin = w/2, h/2
    v.buttons.clear()
    pal = ui_colours.palette()
    box = pal.box(Box((.075, .096, .13, 1), (.31, .36, .44, 1), (.97, .98, 1, 1),
                      (.74, .81, .88, 1), (.155, .19, .24, 1), (.25, .31, .4, 1)), 1)
    white = (1., 1., 1., 1.)
    red = (.76, .07, .06, 1.) if pal.ground.light else (1., .42, .37, 1.)
    accent = (*pal.app.floats("fill"), 1.)
    gpu.state.blend_set("ALPHA")
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")

    def fill(points, colour, mode="TRI_FAN"):
        flat.uniform_float("color", colour)
        batch_for_shader(flat, mode, {"pos": points}).draw(flat)

    def rect(x, y, width, height, colour):
        fill([(x, y), (x+width, y), (x+width, y+height), (x, y+height)], colour)

    def label(x, y, text, colour=None, font=15, limit=None):
        blf.size(0, font)
        length = min(w-x-6, limit if limit is not None else w)
        if blf.dimensions(0, text)[0] > length:
            while text and blf.dimensions(0, text+"…")[0] > length:
                text = text[:-1]
            text += "…"
        blf.color(0, *(colour or box.text))
        blf.position(0, x, y, 0)
        blf.draw(0, text)

    def button(key, title, x, y, width, on=False, height=32):
        v.buttons[key] = x, y, width, height
        hover = x <= v.mouse[0] <= x+width and y <= v.mouse[1] <= y+height
        rect(x, y, width, height, accent if on else box.btn_hover if hover else box.btn)
        label(x+10, y+height/2-5, title, white if on else box.text, limit=width-18)

    rect(0, 0, w, h, box.bg)
    if not v.reader:
        rows = place_store.table(v.policy, v.keys)
        x, y = max(14, (w-540)/2), h/2+125
        label(x, y, "Open the map?", font=23)
        label(x, y-34, "Nothing sent yet. These services also see your IP address.", box.grey)
        for i, row in enumerate(rows):
            label(x, y-80-60*i, row["host"], font=17)
            label(x, y-102-60*i, "Sends " + row["sends"] + ".", box.grey)
        label(x, y-207, "Keep private places out. Your answer stays on this PC.")
        button("yes", "Yes, open the map", x, y-266, 176, True, 38)
        button("cancel", "Use a link or coordinates", x+185, y-266, 217, height=38)
        label(x, y-295, v.note, red)
        gpu.state.blend_set("NONE")
        return

    # Keep both the measurements and the estimate readable in a narrower maker window.
    stacked = w < 820 and e.area is not None and not e.pending
    footer = 114 if stacked else 74
    v.visible = [(k, pos) for k, pos in e.tiles(w, h) if pos[1] < h-54 and pos[1]+256 > footer]
    missing = loading = False
    for key, pos in v.visible:
        if key not in v.pictures:
            loading = True
        elif v.pictures[key] is None:
            missing = True
        else:
            pixels, tex = v.pictures[key]
            if tex is None:
                from types import SimpleNamespace
                tex = op._texture(SimpleNamespace(pixels=pixels))
                v.pictures[key] = None, tex
            draw_texture_2d(tex, pos, 256, 256)
    sq, why = v.selection()
    line = [e.pixel(p) for p in e.pending] if e.pending else e.outline()
    if line:
        colour = red if why else accent
        path = line + ([v.mouse] if e.pending else line[:1])
        if len(line) > 2 and not why and not e.pending:
            tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in line]])
            if tris:
                fill([line[i] for tri in tris for i in tri], (*colour[:3], .16), "TRIS")
        for a, b in zip(path, path[1:]):
            length = max(math.dist(a, b), .01)
            dx, dy = (b[1]-a[1])/length, (a[0]-b[0])/length
            for r, col in ((2.8, white), (1.8, colour)):
                fill([(x+dx*t, y+dy*t) for (x, y), t in ((a, r), (a, -r), (b, -r), (b, r))], col)
        for x, y in line[::24 if not e.pending and e.area[1].kind == "CIRCLE" else 1]:
            rect(x-6, y-6, 12, 12, colour)
            rect(x-3, y-3, 6, 6, white)

    rect(0, h-54, w, 54, box.bg)
    if "search" in v.keys:
        text = v.text+"|" if v.focus == "search" else v.query
        button("search", text if text not in ("", "|") else text+"  Town, street, postcode or place", 12, h-44, w-234)
        label(w-210, h-33, "Enter to search", box.grey)
    else:
        label(12, h-33, "Search is off. Drag to move the map.")
    button("cancel", "Close", w-84, h-44, 72)
    rect(12, h-296, 175, 229, box.bg)
    for i, (k, (name, _)) in enumerate(TOOLS.items()):
        button(k, name, 20, h-107-i*36, 159, k == e.tool)
    button("undo", "Undo   Ctrl+Z", 20, h-287, 159)
    for i, sign in enumerate(("+", "−")):
        button(sign, sign, w-48, h-100-i*36, 36)
    rect(0, 0, w, footer, box.bg)
    label(12, footer-24, v.note or why or TOOLS[e.tool][1], red if why or v.note else box.grey, 14)
    if e.area and not e.pending:
        s = e.area[1]
        fields = {"Radius": s.radius} if s.kind == "CIRCLE" else dict(zip(("Width", "Depth"), size(s)))
        x = 12
        for key, metres in fields.items():
            value = v.text+"|" if v.focus == key else f"{metres:,.1f}"
            button(key, f"{key}  {value} m", x, 49 if stacked else 9, 152, v.focus == key)
            x += 158
        if stacked:
            x = 8
        area = s.area_m2()
        words = f"{area/1e4:.2f} ha" if area < 1e6 else f"{area/1e6:.2f} km²"
        if sq:
            est = place_store.expect(sq, op.wants(ctx.scene, sq))
            words += f"    ~{est.mb:.1f} MB   ~{est.seconds:.0f} s"
            button("apply", "Use area", w-242, 9, 96)
            button("get", "Get the map", w-140, 9, 128, True)
        label(x+4, 20, words, red if why or sq and est.level == "warning" else box.text, 14, w-x-250 if sq else None)
    else:
        label(12, 20, "Wheel to zoom   ·   Drag to move   ·   Double-click to centre and zoom   ·   Esc to cancel")
    credit = "© OpenStreetMap contributors   ·   openstreetmap.org/copyright"
    rect(w-430, footer, 430, 24, box.bg)
    label(max(4, w-420), footer+7, credit, box.grey, 13)
    notice = footer + (28 if w < 820 else 11)
    if missing:
        button("retry", "Picture missing · Retry or close and paste a link", 12, notice, 365)
    elif loading or v.waiting:
        rect(12, notice, 142, 30, box.bg)
        label(22, notice+10, "Searching…" if v.waiting else "Loading map…")
    for i, (title, _, _) in enumerate(v.results):
        button(i, title, 12, h-87-34*i, w-234, height=34)
    gpu.state.blend_set("NONE")
