"""An in-view street check. Only Apply finishes with an undo step. Esc discards the entire draft."""
import bpy
from bpy.props import BoolProperty, StringProperty

from ..core import colours, street_fronts as F, world_looks
from . import maker_window, street_fronts as S, ui_review

LABELS = ("Levels", "Windows above", "Street windows", "Door", "Wall", "Colour", "Roof", "Roof colour", "Dormers", "Shop")
KEYS = "LUWDACRTMS"
NAV = {"LEFT_ARROW": "back", "RIGHT_ARROW": "next", "RET": "apply", "NUMPAD_ENTER": "apply",
       "PAGE_UP": "previous", "PAGE_DOWN": "street", "BACK_SPACE": "reset", "ESC": "cancel"}
REFERENCE = "Local reference"


def _front(card, rect, poly, x, y, w, h):
    """Elevation of the draft at a common floor height. Geometry colours are the map swatches."""
    v = card.values
    n = v["levels"]
    unit = min(w/card.width, h/(n*3+3))
    width = card.width*unit
    x += (w-width)/2
    top = y+3*n*unit
    roof = v["roof"]
    rise = (.35 if roof == "flat" else 2.45)*unit
    inset = width*(.5 if roof == "peak" else .23 if roof == "hip" else 0)

    def swatch(value):
        return (*colours.floats(world_looks.COLOURS.get(value, value if value.startswith("#") else "#999999")), 1.)

    wall, tiles = swatch(v["colour"]), swatch(v["cap"])
    trim, glass, door = map(swatch, ("#e6e5dc", "#395a6d", "#20343f"))
    rect(x, y, width, top-y, wall)
    if v["wall"] == "brick":
        mortar = tuple(.77*t+.13 for t in wall[:3]) + (1.,)
        for k in range(1, n*15):
            rect(x, y+k*.2*unit, width, .025*unit, mortar)
            for j in range(int(card.width/.65)):
                offset = (.65*j+.32*(k%2))*unit
                rect(x+offset, y+(k-1)*.2*unit, .025*unit, .2*unit, mortar)
    poly([(x, top), (x+width, top), (x+width-inset, top+rise), (x+inset, top+rise)], wall if roof == "peak" else tiles)
    if roof == "peak":
        for end in (x, x+width):
            mid = x+width/2
            poly([(end, top), (mid, top+rise), (mid, top+rise+.2*unit), (end, top+.2*unit)], tiles)
        rect(x+width/2-.45*unit, top+.3*unit, .9*unit, unit, trim)
        rect(x+width/2-.37*unit, top+.38*unit, .74*unit, .84*unit, glass)
    else:
        rect(x, top-.08*unit, width, .12*unit, trim)
    for j in range(v["dormers"]):
        u = x+(j+.5)*width/v["dormers"]
        rect(u-.6*unit, top+.25*unit, 1.2*unit, 1.25*unit, trim)
        rect(u-.49*unit, top+.35*unit, .98*unit, 1.04*unit, glass)
        rect(u-.69*unit, top+1.5*unit, 1.38*unit, .12*unit, door)
    for i, line in enumerate(card.pattern()):
        for j, c in enumerate(line):
            if c == "-":
                continue
            from ..core import world_rules, world_draw
            opening = world_draw._opening(c, (card.width-2*world_rules.EDGE)/len(line), 3)
            if not opening:
                continue
            kind, span, tall, sill = opening
            u = x + world_rules.bay_at(j, len(line), card.width)*unit
            z = y + (3*i+sill)*unit
            a, b, f = span*unit, tall*unit, .075*unit
            rect(u-a/2, z, a, b, trim)
            rect(u-a/2+f, z+f, a-2*f, b-2*f, glass if kind == "window" else door)
            if c == "W":
                rect(u-f/2, z, f, b, trim)
                rect(u-a/2, z+b*.66, a, f, trim)


def _draw(op):
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    from gpu_extras.presets import draw_texture_2d
    ctx = bpy.context
    if ctx.area != op.area or ctx.scene.session_uid != op.street.scene:
        return
    region = ctx.region
    left, right, top = ui_review.free(ctx.area, region)
    scale = min((right-left)/1040, top/680, 1.5*ctx.preferences.system.ui_scale)
    if scale <= 0:
        return
    ox, oy = left+(right-left-1020*scale)/2, (top-660*scale)/2
    pal = ui_review._colours()
    box = pal["box"]
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    op.buttons = []
    street = op.street
    c = street.current
    i = street.house
    vertices, shades = [], []

    def flush():
        if vertices:
            batch_for_shader(shader, "TRIS", {"pos": vertices, "color": shades}).draw(shader)
            vertices.clear()
            shades.clear()

    def poly(points, colour):
        for j in (0, 1, 2, 0, 2, 3):
            x, y = points[j]
            vertices.append((ox+x*scale, oy+y*scale, 0))
            shades.append(colour)

    def rect(x, y, w, h, colour):
        poly([(x,y), (x+w,y), (x+w,y+h), (x,y+h)], colour)

    def label(x, y, s, size=17, colour=None, centre=False, width=990):
        flush()
        blf.size(0, max(8, round(size*scale)))
        while len(s)>2 and blf.dimensions(0, s)[0] > width*scale:
            s = s[:-2]+"…"
        pad = blf.dimensions(0, s)[0]/2 if centre else 0
        blf.position(0, ox+x*scale-pad, oy+y*scale, 0)
        blf.color(0, *(colour or box.text))
        blf.draw(0, s)

    def button(x, y, w, title, action, main=False):
        bounds = (ox+x*scale, oy+y*scale, ox+(x+w)*scale, oy+(y+36)*scale)
        op.buttons.append((bounds, action))
        hover = op.hit(*op.mouse) == action
        bg = (pal["main_hover"] if hover else pal["main"]) if main else (box.btn_hover if hover else box.btn)
        rect(x, y, w, 36, bg)
        label(x+w/2, y+12, title, 16, centre=True, width=w-5)

    gpu.state.blend_set("ALPHA")
    try:
        rect(0, 0, 1020, 660, (*box.bg[:3], 1))
        label(22, 621, "Check this street", 23)
        label(246, 622, street.book.piece(c.piece.street).words, 20, pal["fine"], width=410)
        button(681, 612, 44, "<", "previous")
        label(792, 623, f"Street {street.index+1} / {len(street.names)}", 15, centre=True, width=124)
        button(859, 612, 44, ">", "street")
        button(915, 612, 83, "Esc", "cancel")
        rect(20, 599, 978, 1, box.edge)
        label(22, 565, f"House {i+1} / {len(street.cards)}    ·    {c.piece.words}    {c.piece.name}", 19, width=496)
        label(22, 536, f"Map   ·   {c.width:.1f} m wide   ·   {c.piece.values['eaves']:.1f} m to roof   ·   {c.edge[1]}°", 16, box.grey)
        has_pic = op.picture is not None
        rect(22, 158, 488, 361, (*colours.floats("#d8e4e9"), 1.))
        _front(c, rect, poly, 36, 174, 215 if has_pic else 460, 320)
        if has_pic:
            tex, w, h = op.picture
            z = min(241/w, 328/h)
            flush()
            draw_texture_2d(tex, (ox+260*scale, oy+(170+(328-h*z)/2)*scale), w*z*scale, h*z*scale)
            label(430, 126, REFERENCE, 14, centre=True)
        for j, field in enumerate(F.OPTIONS):
            y = 550-j*45
            label(536, y+12, KEYS[j], 14, box.grey)
            label(563, y+12, LABELS[j], 16, pal["look"] if field in c.known else box.text)
            tag = c.confidence.get(field, "")
            if field in c.known:
                tag = "map " + tag
            label(696, y+12, tag, 13, pal["look"] if tag else box.grey, width=82)
            button(780, y, 42, "−", (field, -1))
            value = c.values[field]
            title = ("Yes" if value else "No") if type(value) is bool else str(value).capitalize()
            button(827, y, 124, title, (field, 1), field in c.changed)
            button(956, y, 42, "+", (field, 1, True))
        button(22, 114, 110, "‹ Back", "back")
        button(138, 114, 110, "Next ›", "next")
        button(254, 114, 96, "Reset", "reset")
        if not has_pic:
            label(363, 126, "←  →  houses", 15, box.grey)
        label(22, 79, op.message or "Letters cycle choices. Shift cycles back. Map values ask before replacement.", 16,
              pal["look"] if op.message else box.grey, width=975)
        button(22, 20, 165, "Stop AI" if op.inbox.code else "AI suggestions", "ai")
        label(207, 32, f"{sum(bool(q.changed) for q in street.cards)} edited   ·   One undo for the street", 16, width=380)
        button(615, 20, 170, "Skip house", "skip")
        button(798, 20, 200, "Apply street  ↵", "apply", True)
        if op.ask:
            rect(12, 8, 996, 95, (*box.bg[:3], 1))
            label(22, 68, op.question, 17, pal["look"], width=965)
            button(614, 19, 170, "Go back", "no")
            button(798, 19, 200, "Yes", "yes", True)
            op.buttons = op.buttons[-2:]
    finally:
        gpu.state.blend_set("NONE")


class FRESING_OT_check_street(bpy.types.Operator):
    """Check the houses along a street. Apply keeps them in one undo step. Escape drops the drafts"""
    bl_idname = "fresing.check_street"
    bl_label = "Check this street"
    bl_options = {"INTERNAL", "UNDO"}
    with_picture: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Choose a local picture to show beside the front for this visit only")
    filepath: StringProperty(subtype="FILE_PATH", options={"HIDDEN", "SKIP_SAVE"}, description="Reference picture on this PC, never added to the project")
    filter_glob: StringProperty(default="*.jpg;*.jpeg;*.png", options={"HIDDEN", "SKIP_SAVE"}, description="Show JPEG and PNG pictures")

    def invoke(self, context, event):
        if self.with_picture:
            context.window_manager.fileselect_add(self)
            return {"RUNNING_MODAL"}
        return self.execute(context)

    def execute(self, context):
        from . import ops_real_place
        self.area = maker_window.area_of(context.window)
        if self.area is None:
            return {"CANCELLED"}
        try:
            self.street = S.Street(context.scene)
            self.picture = _reference(self.filepath) if self.with_picture else None
        except (ValueError, RuntimeError, OSError, S.H.Refused) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        finally:
            self.filepath = ""
        ops_real_place.hide_picture(context.scene)
        self.inbox = S.Inbox(self.street)
        self.message = self.ask = ""
        self.buttons = []
        self.mouse = (0, 0)
        self.handle = bpy.types.SpaceView3D.draw_handler_add(_draw, (self,), "WINDOW", "POST_PIXEL")
        context.window_manager.modal_handler_add(self)
        self.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def hit(self, x, y):
        return next((action for (a,b,c,d), action in self.buttons if a <= x <= c and b <= y <= d), None)

    def cancel(self, context):
        if getattr(self, "handle", None) is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.handle, "WINDOW")
            self.handle = self.picture = None
            self.inbox.stop()
            if self.area:
                self.area.tag_redraw()

    def question_for(self, action, question):
        self.ask, self.question = action, question

    def act(self, context, action):
        st = self.street
        c = st.current
        self.message = ""
        if self.ask:
            if action not in ("yes", "no", "cancel"):
                return
            action, self.ask = (self.ask if action == "yes" else "no"), ""
            if action == "enable":
                self.inbox.allow(context.scene)
                context.window_manager.clipboard = (f"Use suggest_front with code {self.inbox.code} for houses 1 to {len(st.cards)}. "
                                                    "Use only my evidence. Skip what you cannot see.")
                self.message = "Request copied. Paste it into your linked AI app with your own instructions."
                return
            if action != "no":
                c.confirm()
                self.inbox.pending.discard(st.house)
        if isinstance(action, tuple):
            field, step = action[:2]
            opts = F.OPTIONS[field]
            v = c.values[field]
            c.set(field, opts[((opts.index(v) if v in opts else -1)+step) % len(opts)])
        elif action in ("reset", "skip"):
            c.reset()
            self.inbox.pending.discard(st.house)
            if action == "skip":
                st.move(1)
        elif action == "ai":
            if self.inbox.code:
                self.inbox.stop()
                self.message = "AI stopped. Its drafts have been cleared."
            elif S.permitted(context.scene):
                self.question_for("enable", "Allow suggestions for this street and copy a request code? The local picture stays here.")
            else:
                self.message = "For suggestions, link your AI app and choose Text and pictures. Hand checking works offline."
        elif action in ("previous", "street"):
            if self.inbox.code:
                raise ValueError("Stop AI before switching streets.")
            st.move(1 if action == "street" else -1, True)
        elif action in ("next", "back", "apply"):
            if action == "apply":
                needs = next((i for i, q in enumerate(st.cards) if q.pending() or i in self.inbox.pending), None)
                if needs is not None and needs != st.house:
                    st.house = needs
                    self.message = "Check this house first. Then apply the street again."
                    return
            if c.pending() or st.house in self.inbox.pending:
                diff = ", ".join(f"{k} {c.original[k]} → {c.values[k]}" for k in c.pending())
                self.question_for(action, ("Replace map values? " + diff) if diff else "Keep these AI answers for this house?")
            elif action == "apply":
                st.apply(context.scene)
                return {"FINISHED"}
            else:
                st.move(1 if action == "next" else -1)
        elif action == "cancel":
            return {"CANCELLED"}

    def modal(self, context, event):
        if not self.area or not maker_window.view_region(self.area) or context.scene.session_uid != self.street.scene:
            self.cancel(context)
            return {"CANCELLED"}
        self.inbox.check(context.scene)
        if event.type == "MOUSEMOVE":
            r = maker_window.view_region(self.area)
            self.mouse = event.mouse_x-r.x, event.mouse_y-r.y
            self.area.tag_redraw()
        if event.value == "PRESS":
            action = NAV.get(event.type)
            if event.type == "LEFTMOUSE":
                r = maker_window.view_region(self.area)
                action = self.hit(event.mouse_x-r.x, event.mouse_y-r.y)
            elif len(event.type) == 1 and event.type in KEYS:
                action = (tuple(F.OPTIONS)[KEYS.index(event.type)], -1 if event.shift else 1)
            if action:
                try:
                    result = self.act(context, action)
                    if result:
                        self.cancel(context)
                        return result
                except (ValueError, RuntimeError, S.H.Refused) as exc:
                    self.message = str(exc)
                self.area.tag_redraw()
        return {"RUNNING_MODAL"}


def _reference(path):
    """A preview buffer has no Blender Image ID, user, packing or save path."""
    import os
    import gpu
    import bpy.utils.previews
    if not path or path.startswith(("//", "\\\\")) or not os.path.isfile(path):
        raise ValueError("Choose a local JPEG or PNG picture.")
    previews = bpy.utils.previews.new()
    try:
        pic = previews.load("local", path, "IMAGE", force_reload=True)
        w, h = pic.image_size
        if not w or not h:
            raise ValueError("Could not read this picture.")
        data = gpu.types.Buffer("FLOAT", w*h*4, list(pic.image_pixels_float))
        return gpu.types.GPUTexture((w,h), format="RGBA8", data=data), w, h
    finally:
        bpy.utils.previews.remove(previews)


CLASSES = (FRESING_OT_check_street,)
