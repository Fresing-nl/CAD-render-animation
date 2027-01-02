"""Before a model update: the window "What the update would lose" (task 1000g; review 0996i).

Update to new revision reads the new file first. When something of the user's work would be lost, or an old part fits two
new ones equally well, this window opens before anything changes: what would go (``update_losses.preview``), and for every
old part with work on it a choice which new part it is now. A choice is worked in at once: the list gets shorter, and what
hangs on the answer (the other row, everything in it) is found by itself. **Update** goes on with the choices, **Cancel**
leaves the project as it is. The window also shows the motion carried along. A scripted or background update never asks; its
report says what was lost.

``first(op, context, root, job)`` is called by both import operators when the file is read: True = the window opens, stop
here. **Update** starts the same import again (``_start``), which finds the file read and ``taken`` the user's answers.
"""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core.words import plural
from . import build, form_window, update_losses

ROWS = 10                        # choices in the window at once (the rest come up as these are answered)
LINES = 14                       # losses listed
NONE = "NONE"

STATE: dict = {}                 # what the window is about: root, folder, call, answers, order, preview, items
STARTING = [False]               # the import that is starting is the one the window's Update started
SURE: dict = {}                  # after Update: {"root": name, "folder": path, "answers": {…}}


def _background() -> bool:  # no timers and no windows then (tests stand in for a window)
    return bpy.app.background


def _norm(path: str) -> str:
    return os.path.normcase(os.path.normpath(path or ""))


def taken(root, folder: str):
    """The answers of the window for this very update ({} = Update without a choice), None: it was not shown."""
    if SURE.get("root") == root.name and SURE.get("folder") == _norm(folder):
        got = dict(SURE["answers"])
        SURE.clear()
        return got
    SURE.clear()
    return None


def begins() -> None:
    """An import starts (both operators call it): answers of an earlier window that never got to its update – stopped, the
    file gone – must not go into this one."""
    if not STARTING[0]:
        SURE.clear()


def first(op, context, root, job) -> bool:
    """Look ahead: True when the window opens (the update waits for it). ``op``: the import operator, its file read."""
    try:
        p = update_losses.preview(context.scene, root, job.cache_dir)
    except Exception as exc:  # noqa: BLE001 – a look ahead that fails never stops an update: the update says why itself
        print("Fresing Render: the look before the model update failed:", exc)
        return False
    # Import adds a still camera. Its presence alone must not interrupt a change of import settings.
    if p.quiet and all(kind == "Camera" and state == "kept" for kind, _, state, _ in p.motion):
        return False
    STATE.clear()
    STATE.update(root=root.name, folder=job.cache_dir, preview=p, answers={}, order=[r.uid for r in p.rows], items={},
                 names={r.uid: r.name for r in p.rows}, call=_call(op, job), file=os.path.basename(job.step_path or ""),
                 path=job.step_path or "")
    _open_soon()
    return True


def _call(op, job) -> tuple:
    """(operator name, its settings) to start the same update again."""
    keys = ("quality", "up_axis", "units", "split", "update_root")
    kw = {k: getattr(op, k) for k in keys if k in op.properties.bl_rna.properties}
    kw["filepath"] = job.step_path or op.filepath
    kw["look"] = True
    return op.bl_idname.split("_OT_")[-1].split(".")[-1], kw


def _in_main(what) -> None:
    from . import ops_setup
    win, area, region = ops_setup.main_view(bpy.context)
    if win is None:
        what()
        return
    with bpy.context.temp_override(window=win, area=area, region=region):
        what()


def _open_soon() -> None:
    """The import's own operator has to end first (it may still run as the reader's timer)."""
    def go():
        if not STATE:
            return None
        from . import ops_setup
        if ops_setup.busy():                       # another window is opening
            return 0.2
        try:
            _in_main(lambda: bpy.ops.fresing.update_look("INVOKE_DEFAULT", folder=STATE["folder"]))
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the window before the model update did not open:", exc)
            _say(f"Model update stopped, nothing changed: {exc}")
        return None
    bpy.app.timers.register(go, first_interval=0.1)


def _say(text: str) -> None:
    bpy.context.scene.fresing.last_message = text
    from . import panels
    panels.redraw()


def _import(name: str, kw: dict) -> None:
    """The same import again, as a click on its button: with its own undo step (Ctrl+Z brings the old model back)."""
    if name == "import_mesh":
        bpy.ops.fresing.import_mesh("EXEC_DEFAULT", True, **kw)
    else:
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, **kw)


def _start(name: str, kw: dict) -> None:
    def go():
        try:
            STARTING[0] = True
            _in_main(lambda: _import(name, kw))
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the model update after its window did not start:", exc)
            _say(f"Model update failed: {exc}")
        finally:
            STARTING[0] = False
        return None
    bpy.app.timers.register(go, first_interval=0.05)


# ---------------------------------------------------------------------------------------------------------------------
# the choices
# ---------------------------------------------------------------------------------------------------------------------

def shown() -> list:
    """The rows of the window, [(old part ID, Row or None)]: the answered ones stay where they are, then what is open."""
    p = STATE.get("preview")
    if p is None:
        return []
    rows = {r.uid: r for r in p.rows}
    answers = STATE["answers"]
    out = [(u, rows.get(u)) for u in STATE["order"] if u in rows or u in answers]
    have = {u for u, _r in out}
    out += [(r.uid, r) for r in p.rows if r.uid not in have]
    return out


def _items(k: int):
    def items(self, context):
        rows = shown()
        if k >= len(rows):
            return [(NONE, "–", "")]
        uid, row = rows[k]
        if row is not None:
            STATE["items"][uid] = [(NONE, "None of these – its work goes", "Nothing of the new file is this part: what "
                                    "hangs on it is lost")] + \
                                  [(u, n, f"{STATE['names'].get(uid, row.name)} is now {n}: {how}") for u, n, how in row.new]
        return STATE["items"].get(uid) or [(NONE, "–", "")]
    return items


def _get(k: int):
    def get(self):
        rows = shown()
        if k >= len(rows):
            return 0
        uid = rows[k][0]
        items = STATE["items"].get(uid) or _items(k)(self, None)
        want = STATE["answers"].get(uid, NONE)
        return next((i for i, it in enumerate(items) if it[0] == want), 0)
    return get


def _set(k: int):
    def put(self, value):
        rows = shown()
        if k >= len(rows):
            return
        uid = rows[k][0]
        items = STATE["items"].get(uid) or []
        if 0 <= value < len(items):
            answer(uid, items[value][0])
    return put


def answer(uid: str, new: str) -> None:
    """The user's choice for one old part; what is lost then is worked out again a moment later."""
    STATE["order"] = [u for u, _r in shown()]
    if new == NONE:
        STATE["answers"].pop(uid, None)
    else:
        for u in [u for u, n in STATE["answers"].items() if n == new]:
            del STATE["answers"][u]                 # one new part cannot be two old ones: the last choice counts
        STATE["answers"][uid] = new
    STATE["stale"] = True
    if _background():
        again()
    elif not bpy.app.timers.is_registered(again):
        bpy.app.timers.register(again, first_interval=0.05)


def again():
    """Work the preview out again with the answers (``answer``)."""
    if not STATE.get("stale"):
        return None
    STATE["stale"] = False
    root = bpy.data.objects.get(STATE["root"])
    if root is None:
        return None
    try:
        STATE["preview"] = update_losses.preview(bpy.context.scene, root, STATE["folder"], answers=STATE["answers"])
        STATE["names"].update({r.uid: r.name for r in STATE["preview"].rows})
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the look before the model update failed:", exc)
    if not _background():
        from . import ops_setup
        ops_setup.redraw_all()
    return None


# ---------------------------------------------------------------------------------------------------------------------
# the window
# ---------------------------------------------------------------------------------------------------------------------

WAY_BACK = ("Cancel leaves the project as it is. After Update, Ctrl+Z brings the old model back with all its work, and the "
            "project as it is now is kept in the backups (File > Backups…)")


class FRESING_OT_update_look(bpy.types.Operator):
    """Goes on with the model update, with the choices made here. Each choice says which new part an old one is now, so its
    joints, steps and looks go to it. Ctrl+Z brings the old model back"""

    bl_idname = "fresing.update_look"
    fr_client_view = "only shows what a model update would lose; Update runs the import's own button"
    fr_form = "window"
    bl_label = "What the update would lose"
    bl_options = {"INTERNAL"}                       # Update starts the import, which makes its own undo step

    folder: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        if not STATE:
            return {"CANCELLED"}
        return form_window.open(self, context, width=560, height=560, title="What the update would lose",
                                confirm="Update", icon="FILE_REFRESH", min_width=460)

    def draw(self, context):
        from .ui import wrap
        layout = self.layout
        p = STATE.get("preview")
        if p is None or bpy.data.objects.get(STATE.get("root", "")) is None:
            layout.label(text="The model is not there any more: close this window")
            return
        root = bpy.data.objects[STATE["root"]]
        layout.label(text=f"{root.get(build.PROP_NAME, root.name)}: update to {STATE['file']}", icon="FILE_REFRESH")
        layout.label(text="Parts")
        wrap(layout, context, update_losses.counted(p) + ". Nothing has changed yet")
        rows = shown()
        if rows:
            box = layout.box()
            box.label(text="Which new part is it now?", icon="QUESTION")
            if any(r is not None and r.equal for _u, r in rows):
                wrap(box, context, "Some old parts fit two new ones equally well. Pick the right one and its work goes "
                                   "along; parts of the same assembly are then found by themselves")
            else:
                wrap(box, context, "These old parts have work on them and were not found. If one only has a new name, "
                                   "place or size, pick it here and its work goes along")
            for k, (uid, row) in enumerate(rows[:ROWS]):
                col = box.column(align=True)
                name = STATE["names"].get(uid, "")
                where = f" in {row.where}" if row is not None and row.where else ""
                col.label(text=f"{name}{where}")
                if row is not None and row.what:
                    wrap(col, context, "On it: " + update_losses.some(row.what, 4))
                col.prop(self, f"now_{k}", text="Is now")
            if len(rows) > ROWS:
                wrap(box, context, f"{len(rows) - ROWS} more come up as you answer these")
        box = layout.box()
        if p.lines:
            box.label(text="Would be lost" + (" – without a choice above" if rows else ""), icon="ERROR")
            for line in p.lines[:LINES]:
                wrap(box, context, "• " + line)
            if len(p.lines) > LINES:
                wrap(box, context, f"… and {plural(len(p.lines) - LINES, 'more line')}")
        else:
            box.label(text="No other work on missing parts found", icon="CHECKMARK")
        from . import update_motion
        update_motion.draw(layout, context, p.motion, lanes=p.lanes)
        wrap(layout, context, WAY_BACK)

    def execute(self, context):
        if not STATE:
            return {"CANCELLED"}
        if bpy.data.objects.get(STATE["root"]) is None:
            self.report({"WARNING"}, "The model to update is no longer in the project")
            return {"CANCELLED"}
        SURE.clear()
        SURE.update(root=STATE["root"], folder=_norm(STATE["folder"]), answers=dict(STATE["answers"]))
        name, kw = STATE["call"]
        STATE.clear()
        _start(name, kw)
        return {"FINISHED"}

    def cancel(self, context):
        from . import ops_import
        if STATE:
            ops_import.forget(STATE.get("path", ""))
            STATE.clear()
            _say("Model update cancelled: nothing changed")


for _k in range(ROWS):              # one drop-down per row: the values live in ``STATE`` (a property's own would be kept)
    FRESING_OT_update_look.__annotations__[f"now_{_k}"] = EnumProperty(
        name="Is now", items=_items(_k), get=_get(_k), set=_set(_k), options={"SKIP_SAVE", "HIDDEN"},
        description="The part of the new file that this old one is now: its joints, steps, look and hidden state go to it")

CLASSES = (FRESING_OT_update_look,)
