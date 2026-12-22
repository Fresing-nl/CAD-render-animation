"""Copy and Paste (task 0293): right-click > Copy / Paste here, 2 Structure > Place > Copy / Paste, Ctrl+C / Ctrl+V
outside Full access (in Full access they stay Blender's). The rules: the top of ``copy.py``."""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatVectorProperty, StringProperty

from ..core.words import plural

from . import build, copy, longjob, remove


def _poll(cls, context) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None:
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    return True


def clipboard(scene) -> list:
    """The objects Copy remembered that are still in this project (never the same names in another project)."""
    if copy.CLIP.get("scene") != scene.name:
        return []
    out = []
    uids = list(copy.CLIP.get("uids") or [])
    for k, n in enumerate(copy.CLIP["names"]):
        ob = scene.objects.get(n)
        u = uids[k] if k < len(uids) else ""
        if ob is None or (u and ob.get(build.PROP_UID) != u):     # replaced by a model update: by its part ID
            ob = next((o for o in scene.objects if u and o.get(build.PROP_UID) == u), None)
        if ob is not None and ob not in out:
            out.append(ob)
    return out


def can_paste(scene) -> bool:
    """Something to paste: this project's own Copy, or a Copy made in another project (task 0524, the clipboard
    file every app on this PC shares)."""
    from . import clip_file
    return bool(clipboard(scene)) or clip_file.can_paste()


OPENED = [""]                          # what opening Move / turn after a paste gave (tests)


def _open_place():
    try:
        OPENED[0] = str(bpy.ops.fresing.place_window("INVOKE_DEFAULT"))
    except RuntimeError as exc:              # a window opening already: the copy is made all the same
        print("Fresing Render: Paste: Move / turn not opened:", exc)


def do_paste(op, context, at=None, open_place: bool = True) -> set:
    """Paste (the button, Paste here and Ctrl+V – each pushes its own undo step: an operator called from another one
    pushes none, CLAUDE.md 8)."""
    from . import clip_file
    scene = context.scene
    objs = clipboard(scene)
    note = clip_file.note_for(scene, bool(objs))     # task 0524: a Copy made in another project (or app window)
    if not objs and note is None:
        _say(op, context, "Nothing to paste: copy a model, subassembly or part first", "WARNING")
        return {"CANCELLED"}
    try:
        p = clip_file.paste(scene, note, at=at) if note is not None else copy.paste(scene, objs, at=at)
    except RuntimeError as exc:
        _say(op, context, f"Paste: {exc}", "ERROR")
        return {"CANCELLED"}
    if not p["roots"]:
        _say(op, context, "; ".join(p["left"]) or "Nothing was copied", "WARNING")
        return {"CANCELLED"}
    for o in scene.objects:
        o.select_set(False)
    tops = [bpy.data.objects[n] for n in p["roots"]]
    from . import ops_place
    for t in tops:                           # the copy can be placed at once
        ops_place.set_lock(t, False)
        t.select_set(True)
    context.view_layer.objects.active = tops[0]
    _say(op, context, copy.summary(p)[0] + ". Ctrl+Z takes it away")
    if open_place and not bpy.app.background and getattr(context, "window", None) is not None:
        # task 0779: not at once – with 4 Motion > Joints open its rows still point at the joints as they lay before the
        # copy's were added, and a window opened before they are drawn again stopped Blender (every time)
        bpy.app.timers.register(_open_place, first_interval=0.2)
    return {"FINISHED"}


def _say(op, context, msg: str, kind: str = "INFO") -> None:
    context.scene.fresing.last_message = msg
    copy.NOTE[0] = msg
    op.report({kind}, msg)


class FRESING_OT_copy(bpy.types.Operator):
    """Remembers the selected model, subassembly or parts, to paste a copy of it (Paste, Paste here, Ctrl+V) – in this
    project or in another one you open next (also in a second Fresing Render window). The copy brings its joints,
    cylinders, mechanisms, way covers, hoses, cables with their drums, welds, labels and logos – what reaches outside
    it is left out"""

    bl_idname = "fresing.copy"
    fr_try_gate = "copies what is selected"  # task 0777
    bl_label = "Copy"

    names: StringProperty(options={"SKIP_SAVE", "HIDDEN"})          # object names, one per line (else the selection)

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def execute(self, context):
        scene = context.scene
        objs = ([bpy.data.objects[n] for n in self.names.split("\n") if n in bpy.data.objects] if self.names
                else list(context.selected_objects))
        top = remove.chosen(scene, objs)
        if not top:
            _say(self, context, "Select a model, subassembly or part first: click it in the view or a row of "
                                "2 Structure", "WARNING")
            return {"CANCELLED"}
        copy.remember(scene, top)
        what = top[0].get(build.PROP_NAME, top[0].name) + (f" and {len(top) - 1} more" if len(top) > 1 else "")
        from . import clip_file                       # task 0524: also for Paste in another project
        why = clip_file.write(scene, top, what)
        _say(self, context, f"Copied '{what}': Paste (or Ctrl+V) puts a copy beside it, right-click > Paste here "
                            "where you click" + (f" ({why})" if why else "; or open another project and paste it "
                                                                      "there"))
        return {"FINISHED"}


class FRESING_OT_paste(bpy.types.Operator):
    """Pastes a copy of what you copied – with its joints, cylinders, mechanisms, way covers, hoses, cables with their
    drums, welds, labels and logos – beside the original (Paste here: where you right-clicked), then opens Move / turn
    for it. Copied in another project: it lands at its own coordinates, with its looks. What reaches outside the copy is left
    out (the window says what). Ctrl+Z takes it away again"""

    bl_idname = "fresing.paste"
    bl_label = "Paste"
    bl_options = {"REGISTER", "UNDO"}

    here: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})              # at ``point`` (right-click > Paste here)
    point: FloatVectorProperty(size=3, options={"SKIP_SAVE", "HIDDEN"})
    open_place: BoolProperty(default=True, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        if not _poll(cls, context):
            return False
        if not can_paste(context.scene):
            cls.poll_message_set("Copy something first: select a model, subassembly or part, then Copy (or Ctrl+C)")
            return False
        return True

    def execute(self, context):
        return do_paste(self, context, tuple(self.point) if self.here else None, self.open_place)


class FRESING_OT_copy_key(bpy.types.Operator):
    """Ctrl+C in the 3D view outside Full access: Copy what is selected (in Full access the key is Blender's own)"""

    bl_idname = "fresing.copy_key"
    fr_try_gate = "copies what is selected"  # task 0777
    bl_label = "Copy (Ctrl+C)"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        from . import lock
        return (lock.keys_quiet() and context.mode == "OBJECT" and not lock.ON[0]
                and getattr(context.scene, "fresing", None) is not None)

    def execute(self, context):
        return bpy.ops.fresing.copy()


class FRESING_OT_paste_key(bpy.types.Operator):
    """Ctrl+V in the 3D view outside Full access: Paste a copy of what you copied – beside it, or from another project
    at its own coordinates (in Full access the key is Blender's own)"""

    bl_idname = "fresing.paste_key"
    bl_label = "Paste (Ctrl+V)"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        from . import lock
        return (lock.keys_quiet() and context.mode == "OBJECT" and not lock.ON[0]
                and getattr(context.scene, "fresing", None) is not None)

    def execute(self, context):
        if not can_paste(context.scene):
            self.report({"INFO"}, "Nothing to paste: select a model, subassembly or part and press Ctrl+C first")
            return {"CANCELLED"}
        return do_paste(self, context)


class FRSameRow(bpy.types.PropertyGroup):
    """A row of "Use this set-up on…" (task 0769): a sub-assembly that is the same as the source, ticked (on the
    window manager, never saved)."""
    target: StringProperty()
    label: StringProperty()
    use: BoolProperty(name="Use", default=True,
                      description="Ticked: the set-up is put on this one too. Untick the ones that must stay as they are")
    # task 0835c: which way a joint that follows something outside goes there, when that cannot be known
    asked: BoolProperty(default=False)
    way: EnumProperty(name="Which way", default="ASK", items=[
        ("ASK", "Not answered", "Kept as on the one you set up, and named in the message so you can check it", 0),
        ("SAME", "Same way", "With what it follows going one way, it turns or slides in its own coordinates the same way "
                             "as on the one you set up", 1),
        ("OTHER", "Other way", "It turns or slides the other way than on the one you set up (its ratio changes sign and "
                               "its lowest and highest limit swap)", 2)],
        description="Where this one stands does not say which way it goes with what it follows. Choose it, or leave it "
                    "open and check it afterwards")


def same_source(context, name: str = ""):
    """The sub-assembly (or part) whose set-up is used: ``name`` (the right-click's target), else the one thing
    selected – a sub-assembly picked in the view selects its parts: the top of them."""
    ob = bpy.data.objects.get(name) if name else None
    if ob is None:
        top = remove.chosen(context.scene, list(context.selected_objects))
        ob = top[0] if len(top) == 1 else None
    return ob if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS else None


def fill_same(context, source) -> dict:
    """The window's rows: every sub-assembly that is the same as ``source``, ticked."""
    from . import same_setup
    rows = context.window_manager.fresing_same
    rows.clear()
    found = same_setup.find(context.scene, source)
    for d in found["same"]:
        r = rows.add()
        r.target, r.label, r.use = d["name"], same_setup._shown(d), True
    found["asked"] = []
    names_j = same_setup.what(context.scene, source)["_joints"]
    if names_j and found["same"]:
        there = [context.scene.objects[d["name"]] for d in found["same"]]
        way = same_setup.ways(context.scene, source, names_j, there)
        for r in rows:
            open_ = same_setup.asked(way[r.target])
            r.asked = bool(open_)
            found["asked"] += [n for n in open_ if n not in found["asked"]]
    return found


class FRESING_OT_use_setup_on(bpy.types.Operator):
    """Puts the joints, mechanisms, cylinders, cables with their drums and rollers, hoses and way covers of this
    sub-assembly onto the ones in the model that are the same (the same parts, in the same places in it – wherever they
    stand). Set one winch or roller up by hand, then use its set-up on the others: a window lists them, all ticked.
    Many at once show their progress at the bottom of the window, Esc stops. Ctrl+Z takes it away again"""

    bl_idname = "fresing.use_setup_on"
    fr_form = "window"
    bl_label = "Use this set-up on…"
    bl_options = {"REGISTER", "UNDO"}

    source: StringProperty(options={"SKIP_SAVE", "HIDDEN"})         # the object set up by hand (else the selection)
    targets: StringProperty(options={"SKIP_SAVE", "HIDDEN"})        # names, one per line (scripts; else the ticks)
    other_way: StringProperty(options={"SKIP_SAVE", "HIDDEN"})      # scripts: which of them go the other way (names)
    lines: StringProperty(options={"SKIP_SAVE", "HIDDEN"})          # the window's other lines, worked out at invoke
    ask: StringProperty(options={"SKIP_SAVE", "HIDDEN"})            # the joints whose way is asked (the window's)

    _gen = None
    _timer = None
    _r = None
    _last = 0.0

    @classmethod
    def poll(cls, context):
        if JOB["running"]:
            cls.poll_message_set("It is still being put on the last ones (Esc stops)")
            return False
        return _poll(cls, context)

    def invoke(self, context, event):
        from . import same_setup
        src = same_source(context, self.source)
        if src is None or build.logical_parent(src) is None:
            _say(self, context, "Pick the sub-assembly you set up (a winch, a roller …): click it, then right-click > "
                                "Use this set-up on…", "WARNING")
            return {"CANCELLED"}
        self.source = src.name
        found = fill_same(context, src)
        one = same_setup.what(context.scene, src)
        lines = []
        if not same_setup._count(one):
            lines.append(f"{same_setup.label(src)} has nothing to put on yet: give it its joints (cylinders, "
                         "mechanisms, cables …) first")
        lines += [f"Not the same: {n} – {why}" for n, why in found["not_same"]]
        lines += [f"Already set up: {n} – {why}" for n, why in found["busy"]]
        lines += [f"Stays on {same_setup.label(src)}: {x}" for x in dict.fromkeys(one["left"])]
        self.lines = "\n".join(lines)
        self.ask = ", ".join(f"'{n}'" for n in found["asked"][:3])
        n = len(found["same"])
        title = f"Use the set-up of {same_setup.label(src)} on…"
        from . import form_window
        return form_window.open(self, context, width=440, height=260 + 22 * min(n, 12), title=title,
                                confirm="Make" if n else None, icon="LINKED")

    def draw(self, context):
        from . import same_setup
        from .ui import wrap
        layout = self.layout
        src = bpy.data.objects.get(self.source)
        if src is None:
            layout.label(text="It is not there any more: close this window")
            return
        rows = context.window_manager.fresing_same
        one = same_setup.what(context.scene, src)
        bits = [plural(len(one.get(k, ())), w) for k, w in (("_joints", "joint"), ("_cylinders", "cylinder"),
                                                             ("_mechanisms", "mechanism"), ("_cables", "cable"),
                                                             ("_flex", "hose"), ("_covers", "way cover"))
                if one.get(k)]
        last = same_setup.LAST.get("find") or {}
        here = last.get("source_place", "") if last.get("source") == src.name else ""
        wrap(layout, context, f"{same_setup.label(src)}" + (f" – {here} (this one)" if here else "") + ": "
             + (", ".join(bits) or "nothing set up yet"), icon="LINKED")
        if not len(rows):
            wrap(layout, context, "No other sub-assembly in this project is the same (the same parts, in the same "
                                  "places in it).", icon="INFO")
        else:
            wrap(layout, context, f"The same ({len(rows)}) – each gets it where it stands. Untick what must stay "
                                  "as it is:")
            if self.ask:
                wrap(layout, context, f"Which way {self.ask} goes with what it follows cannot be known from where these "
                                      "stand. Choose it here, or leave it open and check it: move what it follows and "
                                      "look.", icon="QUESTION")
            col = layout.column(align=True)
            for r in rows:
                if not r.asked:
                    col.prop(r, "use", text=r.label)
                    continue
                row = col.row(align=True)
                row.prop(r, "use", text=r.label)
                sub = row.row(align=True)
                sub.enabled = r.use
                sub.prop_enum(r, "way", "SAME")
                sub.prop_enum(r, "way", "OTHER")
        for line in (self.lines or "").split("\n"):
            if line:
                wrap(layout, context, line, icon="DOT")

    def execute(self, context):
        from . import same_setup
        scene = context.scene
        src = same_source(context, self.source)
        if src is None:
            _say(self, context, "Pick the sub-assembly you set up first", "WARNING")
            return {"CANCELLED"}
        if self.targets:
            names = [n for n in self.targets.split("\n") if n]
            answers = {n: True for n in self.other_way.split("\n") if n}
        else:
            rows = context.window_manager.fresing_same
            names = [r.target for r in rows if r.use]
            answers = {r.target: r.way == "OTHER" for r in rows if r.asked and r.way != "ASK"}
        if not names:
            _say(self, context, "Nothing ticked: nothing was put on", "WARNING")
            return {"CANCELLED"}
        steps = same_setup.apply_steps(scene, src, names, answers, chunks=len(names) >= MANY)
        try:
            r = next(steps)                      # (raises when nothing can go on: nothing was changed then)
        except RuntimeError as exc:
            _say(self, context, f"Use this set-up on: {exc}", "WARNING")
            return {"CANCELLED"}
        context.window_manager.fresing_same.clear()
        if r["done"] >= r["of"] or bpy.app.background or context.window is None:
            for r in steps:
                pass
            return self._done(context, r)
        # the rest in steps, with the progress at the bottom of the window and Esc (task 0835c)
        self._gen, self._r = steps, r
        JOB.update(running=True, undone=False, done=r["done"], of=r["of"])
        bpy.app.handlers.undo_post.append(_undone)
        bpy.app.handlers.redo_post.append(_undone)
        self._timer = context.window_manager.event_timer_add(0.05, window=context.window)
        context.window_manager.modal_handler_add(self)
        self._progress(context)
        return {"RUNNING_MODAL"}

    def _done(self, context, r):
        from . import same_setup
        _say(self, context, ". ".join(same_setup.summary(r)) + ". Ctrl+Z takes it away")
        return {"FINISHED"}

    def _progress(self, context):
        r = self._r
        JOB["done"] = r["done"]
        text = f"Use this set-up on…: {r['done']} of {r['of']} – Esc stops"
        context.scene.fresing.last_message = text
        _status(context, text)
        for win in context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()

    def _stop(self, context):
        JOB["running"] = False
        if self._gen is not None:
            self._gen.close()
            self._gen = None
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        for lst in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
            if _undone in lst:
                lst.remove(_undone)
        _status(context, None)

    def cancel(self, context):
        """Another project was opened, or Blender closes: nothing more is written."""
        self._stop(context)

    def _part(self, context, why: str):
        """Stopped between two lots: the ones done keep their set-up, the others have nothing – one undo step."""
        from . import same_setup
        r = self._r
        same_setup.finish(context.scene, r)
        same_setup.LAST["apply"] = dict(r)
        _say(self, context, f"{why}: {r['done']} of {r['of']} have the set-up, the others are as they were. "
                            "Ctrl+Z takes it away from those too", "WARNING")
        return {"FINISHED"}

    def modal(self, context, event):
        if JOB["undone"]:                        # (an undo from another window: what was read is not there any more)
            self._stop(context)
            context.scene.fresing.last_message = "Use this set-up on: stopped by the undo"
            return {"CANCELLED"}
        if longjob.swallow_undo(self, context, event, "putting on of the set-up"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC":
            self._stop(context)
            return self._part(context, "Stopped")
        if event.type in VIEWING:
            return {"PASS_THROUGH"}
        if event.type != "TIMER":
            return {"RUNNING_MODAL"}             # (a click or a key would change what is being read)
        now = time.perf_counter()
        if now - self._last < 0.08:              # the view, the text and an Esc come between two lots
            return {"PASS_THROUGH"}
        try:
            self._r = next(self._gen)
            finished = "seconds" in self._r
        except StopIteration:
            finished = True
        except Exception as exc:  # noqa: BLE001 - never leave it "running", and what is there gets its undo step
            self._stop(context)
            return self._part(context, f"It stopped ({exc})")
        if finished:
            self._stop(context)
            return self._done(context, self._r)
        self._last = time.perf_counter()
        self._progress(context)
        return {"PASS_THROUGH"}


MANY = 25                                        # from here on Use this set-up on… shows its progress, with Esc
JOB = {"running": False, "undone": False, "done": 0, "of": 0}
VIEWING = {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN",
           "TRACKPADZOOM", "WINDOW_DEACTIVATE", "TIMER_REPORT", "TIMER_REGION", "TIMER0", "TIMER1", "TIMER2"}


def _undone(*_args) -> None:
    JOB["undone"] = True


def _status(context, text) -> None:
    try:
        context.workspace.status_text_set(text)
    except (AttributeError, RuntimeError):
        pass


CLASSES = (FRESING_OT_copy, FRESING_OT_paste, FRESING_OT_copy_key, FRESING_OT_paste_key, FRSameRow,
           FRESING_OT_use_setup_on)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass

