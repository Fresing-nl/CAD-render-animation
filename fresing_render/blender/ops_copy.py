"""Copy and Paste (task 0293): right-click > Copy / Paste here, 2 Structure > Place > Copy / Paste, Ctrl+C / Ctrl+V
outside Full access (in Full access they stay Blender's). The rules: the top of ``copy.py``."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, FloatVectorProperty, StringProperty

from ..core.words import plural

from . import build, copy, remove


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
    return found


class FRESING_OT_use_setup_on(bpy.types.Operator):
    """Puts the joints, mechanisms, cylinders, cables with their drums and rollers, hoses and way covers of this
    sub-assembly onto the ones in the model that are the same (the same parts, in the same places in it – wherever they
    stand). Set one winch or roller up by hand, then use its set-up on the others: a window lists them, all ticked.
    Ctrl+Z takes it away again"""

    bl_idname = "fresing.use_setup_on"
    fr_form = "window"
    bl_label = "Use this set-up on…"
    bl_options = {"REGISTER", "UNDO"}

    source: StringProperty(options={"SKIP_SAVE", "HIDDEN"})         # the object set up by hand (else the selection)
    targets: StringProperty(options={"SKIP_SAVE", "HIDDEN"})        # names, one per line (scripts; else the ticks)
    lines: StringProperty(options={"SKIP_SAVE", "HIDDEN"})          # the window's other lines, worked out at invoke

    @classmethod
    def poll(cls, context):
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
            col = layout.column(align=True)
            for r in rows:
                col.prop(r, "use", text=r.label)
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
        else:
            rows = context.window_manager.fresing_same
            names = [r.target for r in rows if r.use]
        if not names:
            _say(self, context, "Nothing ticked: nothing was put on", "WARNING")
            return {"CANCELLED"}
        try:
            r = same_setup.apply(scene, src, names)
        except RuntimeError as exc:
            _say(self, context, f"Use this set-up on: {exc}", "WARNING")
            return {"CANCELLED"}
        context.window_manager.fresing_same.clear()
        _say(self, context, ". ".join(same_setup.summary(r)) + ". Ctrl+Z takes it away")
        return {"FINISHED"}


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

