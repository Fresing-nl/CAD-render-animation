"""Film tab, note pictures, replay and the ruler above 0856's bars (1040a)."""
from __future__ import annotations

import os
import time

import bpy
import bpy.utils.previews
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import colours, places
from ..core import review_notes as N
from ..core import review_store as S
from ..core.words import plural
from . import anim_bars, animation, build, panels, review_marks, ui, ui_colours
from . import review_notes as notes
from . import ui_review_remarks as remarks
from . import ui_review_ai as ai
from . import review_things as R

PAGE = 5
STATE = {"key": "", "page": 0, "filter": False, "focus": "", "preview": None}
_KEYS = []
_DRAW = []
_HIDDEN = {"HIDDEN", "SKIP_SAVE"}


def _stop(context):
    if context.screen and context.screen.is_animation_playing:
        bpy.ops.screen.animation_cancel(restore_frame=False)


def _redraw():
    review_marks.redraw()
    anim_bars.redraw_timelines()


def _open(context, key=""):
    from . import ui_left
    context.window_manager.fresing_film_tab = "FILM"
    if ui_left.folded() and not bpy.app.background:
        bpy.ops.fresing.left_fold()
    panels.open_to("FRESING_PT_review")
    STATE.update(key=key, page=0, focus="", filter=False)
    _redraw()


def _picture(context):
    from . import quick_look
    a = animation.active(context.scene)
    if bpy.app.background or not a or not context.scene.camera:
        return None
    w, h = quick_look.size_of(a)
    k = 320 / max(w, h)
    job = quick_look.Job(context, a)
    try:
        return job._draw((int(w * k), int(h * k)), "SOLID").copy()
    finally:
        if job._off is not None:
            job._off.free()


def mark(px, shape, x, y):
    """A high contrast double edge on the kept still. Origin bottom left, x/y in percent."""
    import numpy as np
    if shape == "NONE":
        return
    h, w = px.shape[:2]
    yy, xx = np.ogrid[:h, :w]
    dx = xx - round((w - 1) * x / 100)
    dy = yy - round((h - 1) * y / 100)
    if shape == "CIRCLE":
        distance = abs(np.hypot(dx, dy) - 13)
    else:
        u = dx if x < 50 else -dx
        v = dy if y < 50 else -dy
        distance = np.minimum(np.where((u >= 0) & (u < 32), abs(u - v), 100),
                              np.where((u >= 0) & (u < 14) & (v >= 0) & (v < 14), np.minimum(u, v), 100))
    px[distance <= 3, :3] = 0
    px[distance <= 1.5, :3] = 255


def _arrow(px, arrow):
    """Page coordinates start at top left, Blender's picture at bottom left."""
    import numpy as np
    h, w = px.shape[:2]
    x, y, u, v = arrow
    tip = np.array([u * (w - 1), (1 - v) * (h - 1)])
    tail = np.array([x * (w - 1), (1 - y) * (h - 1)])
    direction = tail - tip
    back = direction * (14 / max(np.linalg.norm(direction), 1))
    side = np.array([-back[1], back[0]]) * .5
    yy, xx = np.ogrid[:h, :w]
    dist = np.full((h, w), np.inf)
    for start in (tail, tip + back + side, tip + back - side):
        dx, dy = start - tip
        t = np.clip(((xx-tip[0])*dx + (yy-tip[1])*dy) / max(1, dx*dx + dy*dy), 0, 1)
        dist = np.minimum(dist, np.hypot(xx-tip[0]-t*dx, yy-tip[1]-t*dy))
    px[dist <= 3, :3] = 0
    px[dist <= 1.5, :3] = 255


def _clear_preview():
    old = STATE["preview"]
    if old:
        bpy.utils.previews.remove(old[1])
    STATE["preview"] = None


def _preview(scene, n, now=None):
    _clear_preview()
    if bpy.app.background:
        return
    if n.get("arrow") and now is not None:
        icons = bpy.utils.previews.new()
        STATE["preview"] = (n["id"], icons, scene.session_uid, bpy.data.filepath)
        _arrow(now, n["arrow"])
        p = icons.new("now")
        p.image_size = (now.shape[1], now.shape[0])
        p.image_pixels = now.view("int32").ravel().tolist()
        return
    if n.get("picture") is not True:
        return
    path = notes.picture_path(R.folder(), n["id"])
    if not os.path.isfile(path):
        return
    icons = bpy.utils.previews.new()
    STATE["preview"] = (n["id"], icons, scene.session_uid, bpy.data.filepath)
    icons.load("then", path, "IMAGE")
    if now is not None:
        p = icons.new("now")
        p.image_size = (now.shape[1], now.shape[0])
        p.image_pixels = now.view("int32").ravel().tolist()


def _part(context):
    ob = context.active_object
    return ob if ob and ob.select_get() and ob.get(build.PROP_KIND) in ("part", "assembly") else None


class FRESING_OT_film_note(bpy.types.Operator):
    """Stops here and keeps your words with the current picture and selected part. Pick an end for a stretch"""

    bl_idname = "fresing.film_note"
    bl_label = "Note on the film"
    bl_options = {"INTERNAL", "UNDO"}
    fr_form = "popup"  # Short, at the stopped frame, with the picture still in sight.

    text: StringProperty(name="Note", description="What needs a second look here", maxlen=2000, options={"SKIP_SAVE"})
    end: IntProperty(name="Last frame", description="Leave this frame for a single moment, or end the note later",
                     min=0, options={"SKIP_SAVE"})
    selected: BoolProperty(name="Link the selected part", default=True, description="Suggest this part and what moves it")
    shape: EnumProperty(name="Mark", description="Draw on the kept picture only", items=[
        ("NONE", "None", "Keep a plain picture"), ("CIRCLE", "Circle", "Ring the spot"),
        ("ARROW", "Arrow", "Point to the spot")])
    x: FloatProperty(name="Across %", default=50, min=0, max=100, description="Spot from the left edge of the picture")
    y: FloatProperty(name="Up %", default=50, min=0, max=100, description="Spot from the bottom edge of the picture")

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return bool(scene and not notes.locked(scene) and animation.active(scene))

    def _target(self, context):
        if hasattr(self, "_picked"):
            return context.scene.objects.get(self._picked)
        return _part(context)

    def invoke(self, context, event):
        if (event.type == "N" and not context.screen.is_animation_playing
                and context.window_manager.fresing_film_tab != "FILM"):
            return {"PASS_THROUGH"}
        if not bpy.data.filepath:
            self.report({"WARNING"}, "Save the project first to keep its film notes")
            return {"CANCELLED"}
        _stop(context)
        self.end = context.scene.frame_current
        self.shape = "NONE"
        self.text = ""
        self.selected = True
        self.x, self.y = 50, 50
        part = _part(context)
        spot = part.matrix_world.translation if part else None
        self._local = None
        if event.type == "N" and context.area.type == "VIEW_3D" and context.region.type == "WINDOW":
            from . import hover
            hit = hover.pick(context, event)
            if hit and (not part or hit[0] == part):
                part, _, spot, _ = hit
                self._local = list(part.matrix_world.inverted_safe() @ spot)
        self._picked = part.name if part else ""
        if spot is not None and context.scene.camera:
            from bpy_extras.object_utils import world_to_camera_view
            p = world_to_camera_view(context.scene, context.scene.camera, spot)
            if p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1:
                self.x, self.y = p.x * 100, p.y * 100
                if self._local is not None:
                    self.shape = "CIRCLE"
        return context.window_manager.invoke_props_dialog(self, width=350, confirm_text="Keep note")

    def draw(self, context):
        col = self.layout.column()
        col.activate_init = True
        col.prop(self, "text", text="")
        col.prop(self, "end", text=f"Frame {context.scene.frame_current} to")
        part = self._target(context)
        if part:
            col.prop(self, "selected", text=part.name)
        col.row().prop(self, "shape", expand=True)
        if self.shape != "NONE":
            row = col.row(align=True)
            row.prop(self, "x")
            row.prop(self, "y")

    def execute(self, context):
        scene = context.scene
        try:
            picture = _picture(context)
            if picture is not None:
                mark(picture, self.shape, self.x, self.y)
        except (RuntimeError, ValueError, OSError):
            picture = None
        try:
            part = self._target(context) if self.selected else None
            spot = dict(mark=self.shape, x=self.x, y=self.y, local=getattr(self, "_local", None) if part else None)
            key = notes.add(scene, self.text, end=self.end or None, part=part, picture=picture, spot=spot)
            _open(context, key)
            _preview(scene, next(n for n in notes.refresh(scene) if n["id"] == key))
        except (ValueError, OSError, StopIteration) as exc:
            self.report({"WARNING"}, str(exc) or "The note could not be read back")
            return {"CANCELLED"}
        if picture is None:
            self.report({"WARNING"}, "Note kept without a picture. Check the film camera and 3D view.")
        return {"FINISHED"}


TIPS = {
    "open": "Returns to this note’s moment. Its links lead to the rows on the right",
    "go": "Shows the linked thing at this moment and picks its row on the right",
    "keep": "Confirms this link and counts the note on its row",
    "drop": "Leaves this link out. Click its tick to put it back",
    "fix": "Records who will fix it. Choosing AI sends nothing",
    "later": "Sets this aside for later. Make will count it separately",
    "ignore": "Records why this needs no change. The note stays in the list",
    "start": "Marks work as started. Mark it fixed when ready to look again",
    "fixed": "Asks for a second look. Play this stretch before closing",
    "close": "Closes the note after checking. Only its writer or the project owner can close it",
    "reopen": "Puts this back on the list to fix. Say what still needs work",
    "copy": "Copies this list as plain text. Paste it into a document to print for the meeting",
    "show": "Opens Film at the open notes of this animation. You can still render the film",
    "filter": "Switches between all notes and those still open",
    "focus": "Shows open notes linked to this row in Review",
    "page": "Shows another page of film notes",
    "all": "Returns to every note in this scene",
}


def _filtered(scene, rows):
    a = animation.active(scene)
    film = R.id_of("animation", a) if a else ""
    for n in reversed(rows):
        if STATE["filter"] and n["state"] not in N.OPEN:
            continue
        focus = STATE["focus"]
        if focus == "film":
            if not film or n["film"] != film:
                continue
        elif focus and not any(lk["id"] == focus and d != "dropped" for lk, d in zip(n["links"], n["decisions"])):
            continue
        yield n


class FRESING_OT_film_answer(bpy.types.Operator):
    """Opens the note or records your answer in the project’s review folder"""

    bl_idname = "fresing.film_answer"
    bl_label = "Film note"
    bl_options = {"INTERNAL", "UNDO"}
    fr_form = "popup"  # One line for a name or the reason beside the note.

    key: StringProperty(options=_HIDDEN)
    action: StringProperty(options=_HIDDEN)
    index: IntProperty(options=_HIDDEN)
    who: StringProperty(name="Colleague", description="Who will fix this note", options={"SKIP_SAVE"})
    reason: StringProperty(name="Reason", description="Why it can be ignored or still needs a fix", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return TIPS.get(props.action, cls.__doc__)

    def invoke(self, context, event):
        if self.who == "?" or self.action in ("ignore", "reopen"):
            self.reason = ""
            self.who = ""
            return context.window_manager.invoke_props_dialog(self, width=320)
        return self.execute(context)

    def draw(self, context):
        self.layout.activate_init = True
        self.layout.prop(self, "who" if self.action == "fix" else "reason")

    def execute(self, context):
        scene = context.scene
        if notes.locked(scene):
            return {"CANCELLED"}
        action = self.action
        if action in ("focus", "show", "all"):
            _open(context)
            STATE.update(focus=self.key if action == "focus" else ("film" if action == "show" else ""),
                         filter=action != "all")
        elif action == "filter":
            STATE.update(filter=not STATE["filter"], page=0, key="")
        elif action == "page":
            STATE.update(page=max(0, self.index), key="")
        elif action == "copy":
            context.window_manager.clipboard = N.meeting(list(_filtered(scene, notes.refresh(scene))))
            self.report({"INFO"}, "Film notes copied for the meeting")
        else:
            try:
                if action in ("go", "open"):
                    _stop(context)
                    n = next(n for n in notes.refresh(scene) if n["id"] == self.key)
                    notes.jump(context, n, self.index if action == "go" else -1)
                    STATE["key"] = self.key
                    if action == "open":
                        now = None
                        if n.get("arrow"):
                            try:
                                now = _picture(context)
                            except (OSError, RuntimeError, ValueError):
                                pass
                        _preview(scene, n, now)
                else:
                    notes.change(scene, self.key, action, who=self.who, reason=self.reason, index=self.index)
                    notes.refresh(scene)
            except (StopIteration, ValueError, OSError, RuntimeError) as exc:
                self.report({"WARNING"}, str(exc) or "This note is gone")
                return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}


class FRESING_OT_film_replay(bpy.types.Operator):
    """Shows the old and current stills together and plays just the noted frames once. Esc stops here"""

    bl_idname = "fresing.film_replay"
    bl_label = "Play this stretch"
    bl_options = {"INTERNAL"}

    key: StringProperty(options=_HIDDEN)

    def execute(self, context):
        scene = context.scene
        a = animation.active(scene)
        n = next((n for n in notes.refresh(scene) if n["id"] == self.key), None)
        if (not n or not a or n["film"] != R.id_of("animation", a)
                or scene.fresing.anim_baked != a.name or scene.get(animation.STALE)):
            self.report({"WARNING"}, "Build this animation first to see the new film")
            return {"CANCELLED"}
        _stop(context)
        self._first = animation.frame_of(a, n["start"])
        self._last = animation.frame_of(a, n["end"])
        self._scene = scene.session_uid
        self._fps = animation.fps_of(a)
        scene.frame_set(self._first)
        try:
            _preview(scene, n, _picture(context))
        except (ValueError, RuntimeError, OSError):
            self.report({"WARNING"}, "Cannot show the two pictures")
        if self._first == self._last or bpy.app.background:
            return {"FINISHED"}
        self._timer = context.window_manager.event_timer_add(1 / self._fps, window=context.window)
        context.window_manager.modal_handler_add(self)
        self._then = time.monotonic()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        scene = context.scene
        if scene.session_uid != self._scene or notes.locked(scene) or event.type in ("ESC", "SPACE"):
            self.cancel(context)
            return {"FINISHED"}
        if event.type == "TIMER":
            f = min(self._last, self._first + int((time.monotonic() - self._then) * self._fps))
            if f != scene.frame_current:
                scene.frame_set(f)
            if f == self._last:
                self.cancel(context)
                return {"FINISHED"}
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        context.window_manager.event_timer_remove(self._timer)


def _button(row, action, text, key="", index=0, who="", icon="NONE", down=False):
    op = row.operator("fresing.film_answer", text=text, icon=icon, depress=down)
    op.action, op.key, op.index, op.who, op.reason = action, key, index, who, ""


def row_count(row, scene, kind, item, parent=None):
    counts = notes.cached(scene).get("counts")
    if counts:
        uid = R.id_of(kind, item)
        count = counts.get((kind, uid, R.id_of("animation", parent) if parent else ""))
        if count:
            _button(row, "focus", plural(count, "note"), uid)


def make_line(layout, scene, a):
    if notes.locked(scene):
        return
    mine = R.id_of("animation", a)
    rows = [n for n in notes.cached(scene).get("notes", ()) if mine and n["film"] == mine]
    count = sum(n["state"] in N.OPEN for n in rows)
    later = sum(n["state"] == "later" for n in rows)
    if count or later:
        row = layout.row(align=True)
        suffix = f" · {later} later" if later else ""
        row.label(text=f"{plural(count, 'note')} still open{suffix}", icon="INFO")
        _button(row, "show" if count else "all", "Show them")


def _detail(layout, context, n):
    key = n["id"]
    box = layout.box()
    ui.wrap(box, context, n["text"], inset=16)
    who = n["assigned_by"] if n["who"] == "me" else n["who"]
    author = n["by"] or "Me"
    if n["source"].startswith("app:"):
        author = "By the app"
        remarks.detail(box, context.scene, n)
    elif n["source"].startswith("ai:"):
        author = "By the AI"
    elif n["source"] != "me":
        author += " · " + n["source"]
    if n.get("dated") is False:
        author += " · received"
    ui.wrap(box, context, f'{author} · {n["t"][:19].replace("T", " ")} UTC', inset=16)
    if n["w"].startswith("x-"):
        if n.get("arrow"):
            x, y = n["arrow"][2:]
            box.label(text=f"Arrow · {x:.0%} across, {y:.0%} down")
        ui.wrap(box, context, "Share only this reviewer’s notes, arrows and answers with reasons.", inset=16)
        box.operator("fresing.film_reply", text="Save answers…", icon="FILE_TICK").key = key
    ui.wrap(box, context, " · ".join(filter(None, (n["state"].capitalize(), who, n["reason"], n["request"]))), inset=16)
    if n["warning"]:
        ui.wrap(box, context, n["warning"], inset=16, icon="INFO")
    view = STATE["preview"]
    if view and view[0] == key and view[2:] == (context.scene.session_uid, bpy.data.filepath):
        row = box.row(align=True)
        for label in view[1].keys():
            col = row.column(align=True)
            col.template_icon(icon_value=view[1][label].icon_id, scale=4.5 if len(view[1]) == 2 else 7)
            col.label(text="Kept" if label == "then" else "Now")
    if n["state"] in ("look again", "closed"):
        box.operator("fresing.film_replay", text="Compare & play", icon="PLAY").key = key
    for i, (lk, d) in enumerate(zip(n["links"], n["decisions"])):
        row = layout.row(align=True)
        go = row.row(align=True)
        go.enabled = d != "dropped" and n["available"][i]
        icon = {"joint": "CON_PIVOT", "group": "MATERIAL", "part": "MESH_CUBE", "camera": "CAMERA_DATA",
                "step": "TIME"}.get(lk["kind"], "OBJECT_DATA")
        _button(go, "go", n["names"][i], key, i, icon=icon)
        _button(row, "keep", "", key, i, icon="CHECKMARK" if d == "kept" else "CHECKBOX_HLT" if d == "proposed" else "CHECKBOX_DEHLT",
                down=d == "kept")
        _button(row, "drop", "", key, i, icon="X", down=d == "dropped")
    if n["state"] == "to fix":
        _button(layout, "start", "Start fixing", key, icon="PLAY")
    elif n["state"] == "being fixed":
        _button(layout, "fixed", "Fixed, look again", key, icon="VIEWZOOM")
    elif n["state"] == "look again":
        _button(layout, "close", "Close note", key, icon="CHECKMARK")
    if n["state"] in ("look again", "closed", "later", "ignored"):
        _button(layout, "reopen", "Needs more work", key)
    else:
        _button(layout, "fix", "I fix it", key, who="me", icon="CHECKMARK")
        row = layout.row(align=True)
        for who, text in (("", "Fix"), ("?", "Colleague…"), ("ai", "AI")):
            if who != "ai" or ai.film.available(context.scene):
                _button(row, "fix", text, key, who=who)
        row = layout.row(align=True)
        _button(row, "later", "Keep for later", key)
        _button(row, "ignore", "Ignore…", key)


def tab(layout, context):
    scene = context.scene
    if notes.locked(scene):
        return False
    layout.row(align=True).prop(context.window_manager, "fresing_film_tab", expand=True)
    if context.window_manager.fresing_film_tab != "FILM":
        return False
    layout.operator("fresing.film_note", text="New note  ·  N", icon="ADD")
    cache = notes.cached(scene)
    if not bpy.data.filepath:
        ui.wrap(layout, context, "Save the project first to keep its film notes.")
        return True
    if cache.get("error"):
        ui.wrap(layout, context, cache["error"], icon="INFO")
        return True
    layout.operator("fresing.film_share", icon="URL")
    layout.operator("fresing.film_take", icon="IMPORT")
    remarks.controls(layout, context)
    ai.controls(layout, context)
    rows = list(_filtered(scene, cache.get("notes", [])))
    nav = layout.row(align=True)
    _button(nav, "all", "All", down=not STATE["filter"] and not STATE["focus"])
    _button(nav, "filter", "Open", down=STATE["filter"])
    _button(nav, "copy", "Copy list", icon="COPYDOWN")
    page = min(STATE["page"], max(0, (len(rows) - 1) // PAGE))
    if len(rows) > PAGE:
        nav = layout.row(align=True)
        _button(nav, "page", "", index=max(0, page - 1), icon="TRIA_LEFT")
        nav.label(text=f"{page + 1} / {(len(rows) + PAGE - 1) // PAGE}")
        _button(nav, "page", "", index=min(page + 1, (len(rows) - 1) // PAGE), icon="TRIA_RIGHT")
    if not rows:
        ui.wrap(layout, context, "No open notes here." if STATE["filter"] else
                "Play the film and press N where something needs a second look.")
    col = layout.column(align=True)
    for n in rows[page * PAGE:(page + 1) * PAGE]:
        key = n["id"]
        icon = "ERROR" if n["place"] == "lost" else ("TIME" if n["state"] in N.OPEN else "CHECKMARK")
        by = " · by the app" if n["source"].startswith("app:") else ""
        if n["w"].startswith("x-"):
            by = " · " + n["by"][:18]
        if n["source"].startswith("ai:"):
            by = " · by the AI"
        _button(col, "open", f'{n["start"]:.2f} s{by}  {n["text"][:60]}', key, icon=icon, down=key == STATE["key"])
    selected = next((n for n in rows if n["id"] == STATE["key"]), None)
    if selected:
        _detail(layout, context, selected)
    return True


def _marks():
    scene, area, region = bpy.context.scene, bpy.context.area, bpy.context.region
    if not scene or not anim_bars.is_timeline(area):
        return
    rows = notes.cached(scene).get("notes")
    a = animation.active(scene)
    if not rows or not a:
        return
    uid = R.id_of("animation", a)
    view = anim_bars.View(region, animation.fps_of(a))
    scale = anim_bars.scale()
    y = region.height - 20 * scale  # bars begin 22 px below the top, both Moves and States
    p = ui_colours.palette()
    inks = {state: colours.floats(p.meaning[name]) for state, name in (
        ("open", "error red"), ("to fix", "warning amber"), ("being fixed", "measuring blue"),
        ("look again", "picking magenta"), ("later", "joint arrow yellow"))}
    boxes = []
    for n in rows:
        if uid and n["film"] == uid:
            x, end = view.x_of(n["start"]), view.x_of(n["end"])
            ink = (*inks.get(n["state"], p.tick), 1.0)
            boxes.append(((x - 2 * scale, y, x + 2 * scale, y + 6 * scale), ink))
            if end > x:
                boxes.append(((x, y, end, y + 2 * scale), ink))
    anim_bars._boxes(boxes)


def _tick():
    scene = bpy.context.scene
    if not scene or notes.locked(scene):
        notes.invalidate()
        _clear_preview()
        return .5
    old = notes.cached(scene)
    if not notes.scene_key(scene) or (old and bpy.context.screen and bpy.context.screen.is_animation_playing):
        return .5
    if old and not old.get("dirty") and time.monotonic() - old["read_at"] < 15:
        return .5
    before, error = old.get("notes"), old.get("error")
    rows = notes.refresh(scene)
    if before != rows or error != notes.CACHE["error"]:
        _redraw()
    return .5


@bpy.app.handlers.persistent
def _changed(scene, depsgraph):
    if notes.CACHE.get("scene") == scene.session_uid and not notes.CACHE.get("dirty"):
        if any(depsgraph.id_type_updated(k) for k in ("OBJECT", "SCENE", "COLLECTION")):
            notes.CACHE["dirty"] = True


def _switch(self, context):
    from . import ui_review_changes as changes
    if self.fresing_film_tab == "CHANGES":
        if not notes.locked(context.scene):
            changes.open_tab(context.scene)
        return
    if changes.S["scene"] is not None:
        changes.leave_tab(context.scene)
    if self.fresing_film_tab == "FILM" and review_marks.S["on"]:
        from . import review_try
        if review_try.blocked(context.scene):
            self.fresing_film_tab = "MOTIONS"
            return
        review_marks.close()


_HANDLERS = (("depsgraph_update_post", _changed), ("load_post", notes.loaded), ("undo_post", notes.invalidate), ("redo_post", notes.invalidate),
             ("save_pre", notes.before_save), ("save_post", notes.invalidate))


def register():
    remarks.register_controls()
    ai.register_controls()
    bpy.types.WindowManager.fresing_film_tab = EnumProperty(
        name="Review", description="Check motions, leave film notes or review changes", options={"SKIP_SAVE"},
        items=[("MOTIONS", "Motions", "Check the motions one by one"), ("FILM", places.REVIEW_FILM, "Review the film by moment"),
               ("CHANGES", places.REVIEW_CHANGES, "Review and take back changes by run or by thing")],
        update=_switch)
    for name, fn in _HANDLERS:
        getattr(bpy.app.handlers, name).append(fn)
    if bpy.app.background:
        return
    bpy.app.timers.register(_tick, first_interval=.5, persistent=True)
    _DRAW.append(bpy.types.SpaceDopeSheetEditor.draw_handler_add(_marks, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc:
        for name, space in (("3D View", "VIEW_3D"), ("Dopesheet", "DOPESHEET_EDITOR")):
            km = kc.keymaps.new(name=name, space_type=space)
            _KEYS.append((km, km.keymap_items.new("fresing.film_note", "N", "PRESS", head=True)))


def unregister():
    ai.unregister_controls()
    remarks.unregister_controls()
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for name, fn in _HANDLERS:
        callbacks = getattr(bpy.app.handlers, name)
        if fn in callbacks:
            callbacks.remove(fn)
    while _DRAW:
        bpy.types.SpaceDopeSheetEditor.draw_handler_remove(_DRAW.pop(), "WINDOW")
    while _KEYS:
        km, kmi = _KEYS.pop()
        km.keymap_items.remove(kmi)
    del bpy.types.WindowManager.fresing_film_tab
    _clear_preview()
    notes.invalidate()


CLASSES = (FRESING_OT_film_note, FRESING_OT_film_answer, FRESING_OT_film_replay)
