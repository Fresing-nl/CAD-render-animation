"""Review > Changes (1040b). A page of cached rows, a detail and an explicit confirmation."""
from __future__ import annotations

import bpy
from bpy.props import StringProperty

from ..core import review_changes as C, review_try as values
from ..core.words import plural
from . import review_changes as changes, review_marks as M, review_proposals as P, review_try as T, ui

PAGE = 7
S = {}


def clear():
    S.clear()
    S.update(scene=None, group=-1, page=0, groups=[], selected=set(), detail="", things=False,
             ask=None, said="", why="", dirty=False, stamp="", items={}, waiting={})


clear()


def refresh(scene):
    rows, S["why"], _ = changes.read(scene)
    waiting = {}
    for card in P.waiting():
        if card["scene"] != scene.session_uid:
            continue
        waiting.setdefault(card["run"], []).append(card)
    S.update(scene=scene.session_uid, waiting=waiting, groups=C.groups(rows, S["things"]), items={r["id"]: r for r in rows},
             dirty=False, stamp=scene.get(T.STAMP, ""))
    S["selected"].intersection_update(S["items"])
    if S["group"] >= len(S["groups"]):
        S["group"] = -1
    M.redraw()


def open_tab(scene):
    clear()
    if not T.read_try(scene):
        M.close()
    refresh(scene)


def leave_tab(scene):
    if S["scene"] == scene.session_uid and T.STAMP in scene:
        T.reset_try(scene)
        T._undo_step("Back to now")
    clear()
    P.close()
    M.redraw()


def dirty():
    if S["scene"] is not None:
        S["dirty"] = True


def _later():
    scene = bpy.context.scene
    if scene and S["scene"] == scene.session_uid and S["dirty"] and not M.locked(scene):
        refresh(scene)


def _members():
    return S["groups"][S["group"]][2] if S["group"] >= 0 else []


HELP = {
    "motions": "Go back to the motion checks. An open preview is reset first",
    "open": "See what you, the app or an AI changed. Open a run to see its values",
    "refresh": "Read the project and its review folder again. A later hand edit shows beside the written value",
    "runs": "Group changes by request. Click a request to see its changes",
    "things": "Group changes by the thing they affect. Click a name to see its history",
    "group": "Open this group. Tick the rows you want or select the whole group",
    "page": "Show another page. Your ticks stay with their changes",
    "tick": "Include or leave out this change. Take back asks before changing anything",
    "all": "Select all changes in this group, including those on other pages. Waiting cards stay separate",
    "clear": "Clear the ticks. The project stays as it is",
    "detail": "See the old and new values, who changed them, why and what the app checked",
    "before": "Try the previous value on the model. Back to now ends the try without keeping it",
    "back": "Reset the open try. The value from before the try returns",
    "take": "See what else would change. Confirm to take back the ticked changes together",
    "put": "See what will return. Confirm to put the changes back",
    "yes": "Check the project again and make the changes shown. Ctrl+Z undoes them together",
    "cancel": "Leave these changes as they are and close the question",
    "first": "Keep the first candidate. The other one stays in the history",
    "second": "Keep the second candidate. The other one stays in the history",
    "try_first": "See the first candidate on the model until you go back",
    "try_second": "See the second candidate on the model until you go back",
    "keep": "Keep your current value. The proposal is skipped and the next helper must ask again",
}


class FRESING_OT_review_changes(bpy.types.Operator):
    """Review the change list. Choose a run or a thing to see what happened"""

    bl_idname = "fresing.review_changes"
    bl_label = "Review changes"
    bl_options = {"INTERNAL"}
    fr_with_try = "Looking and resetting work during a try. All writes ask the gate again"
    action: StringProperty(default="open", options={"SKIP_SAVE"}, description="Which part of the list to show")
    key: StringProperty(options={"SKIP_SAVE"}, description="The row or page to open")

    @classmethod
    def description(cls, context, props):
        return HELP.get(props.action, HELP["open"])

    def execute(self, context):
        scene, action, key = context.scene, self.action, self.key
        if M.locked(scene):
            return {"CANCELLED"}
        try:
            if action in ("motions", "open"):
                context.window_manager.fresing_film_tab = "MOTIONS" if action == "motions" else "CHANGES"
                return {"FINISHED"}
            if S["scene"] != scene.session_uid:
                return {"CANCELLED"}
            if action not in ("yes", "take", "put"):
                S["ask"] = None
            S["said"] = ""
            if action in ("things", "runs"):
                S.update(group=-1, page=0, things=action == "things", detail="")
            elif action == "group":
                S.update(group=int(key), page=0, detail="")
            elif action == "page":
                S["page"] = max(0, int(key))
            elif action == "detail":
                S["detail"] = key
            elif action == "all":
                S["selected"] = {r["id"] for r in _members() if not r.get("street") and r["status"] not in ("waiting", "skipped")}
            elif action == "tick":
                S["selected"].symmetric_difference_update([key])
            elif action == "clear":
                S["selected"].clear()
            elif action == "before":
                changes.preview(scene, key)
                T._undo_step("Before this change")
            elif action == "back":
                S["said"] = T.reset_try(scene)
                T._undo_step("Back to now")
            elif action in ("first", "second", "try_first", "try_second"):
                changes.choose(scene, key, int(action.endswith("second")), action.startswith("try_"))
                T._undo_step("Review candidate")
                dirty()
            elif action == "keep":
                changes.keep(scene, key)
            elif action in ("take", "put"):
                ids = [key] if key else sorted(S["selected"])
                S["ask"] = changes.plan(scene, ids, put=action == "put")
            elif action == "yes" and S["ask"]:
                question, S["ask"] = S["ask"], None
                S["said"] = changes.apply(scene, question)
                T._undo_step("Put changes back" if question["put"] else "Take changes back")
                S["selected"].clear()
        except (changes.Refused, T.TryRefused, P.No, ValueError, KeyError, RuntimeError) as exc:
            S.update(said=str(exc), ask=None)
            self.report({"WARNING"}, str(exc))
            refresh(scene)
            return {"CANCELLED"}
        if action in ("refresh", "yes", "before", "back", "keep", "runs", "things") or S["dirty"]:
            refresh(scene)
        M.redraw()
        return {"FINISHED"}


def button(layout, action, text, key="", **kw):
    op = layout.operator("fresing.review_changes", text=text, **kw)
    op.action, op.key = action, str(key)


def _detail(layout, context, r):
    box = layout.box()
    ui.wrap(box, context, r["title"], inset=16)
    if r.get("street"):
        box.label(text=r["status"], icon="INFO")
        ui.wrap(box, context, "Edit again in Real place > Check this street. Ctrl+Z undoes a street just after Apply.", inset=16)
        return
    if r.get("note"):
        ui.wrap(box, context, "Film note · " + r["note"], inset=16)
    box.label(text=f"{r['who']} · {C.when(r['when'])}")
    box.label(text=r["status"], icon="TIME" if r["trying"] else "INFO")
    if r["op"] == "set":
        after = r["proposed"] if r["status"] == "waiting" else r["written"]
        old, new = changes.pair(r, r["before"], after)
        field = values.field(r["kind"], r["field"])
        label = field.words if field else r["field"].replace("_", " ")
        if label not in r["title"].lower():
            box.label(text=label)
        ui.wrap(box, context, f"{old} → {new}", inset=16)
        if r["now"] is not None:
            ui.wrap(box, context, "Now   " + changes.pair(r, r["now"], after)[0], inset=16)
        if r.get("remark"):
            box.label(text=r["remark"])
    if r.get("candidates") and not r["card"]:
        first, second = r["candidates"]
        both = changes.pair(r, first["value"], second["value"])
        row = box.row(align=True)
        for action, c, value in zip(("first", "second"), r["candidates"], both):
            col = row.column()
            col.label(text=c["label"])
            if r["status"] == "waiting":
                button(col, action, value, r["id"])
                button(col, "try_" + action, "Try", r["id"])
            else:
                col.label(text=value)
            if isinstance(c.get("checks"), list):
                for check in c["checks"]:
                    if isinstance(check, dict):
                        col.label(text=str(check.get("says", "")))
                    elif isinstance(check, str):
                        col.label(text=check)
    if r["status"] == "waiting" and r["card"]:
        if r["users"] and r["op"] == "set":
            box.label(text="Choose which value to keep")
            row = box.row(align=True)
            button(row, "keep", "Yours " + old, r["card"])
            row.operator("fresing.proposal_accept", text="Proposed " + new).card = r["card"]
        else:
            box.operator("fresing.proposal_open", text="Open card").card = r["card"]
    elif r["status"] in ("stands", "chosen by you", "taken back") and (not r["missing"] or r.get("restore")):
        row = box.row(align=True)
        put = r["status"] == "taken back"
        if r["field"] in values.FIELDS.get(r["kind"], {}) and not S["stamp"]:
            button(row, "before", "After" if put else "Before", r["id"], icon="HIDE_OFF")
        button(row, "put" if put else "take", "Put back" if put else "Take back", r["id"], icon="LOOP_FORWARDS" if put else "LOOP_BACK")
    if r["why"]:
        ui.wrap(box, context, r["why"], inset=16)
    if not r["checks"]:
        box.label(text="Not checked", icon="RADIOBUT_OFF")
    for check in r["checks"]:
        ui.wrap(box, context, str(check.get("says", "")), inset=16,
                icon="CHECKMARK" if check.get("level") == "fine" else "ERROR")


def draw(layout, context):
    """Return True if this tab drew the panel. The motions tab keeps its own controls and shortcuts."""
    scene = context.scene
    if M.locked(scene):
        return False
    if context.window_manager.fresing_film_tab != "CHANGES":
        return False
    if S["scene"] != scene.session_uid:
        clear()
        S.update(scene=scene.session_uid, dirty=True)
    if S["stamp"] != scene.get(T.STAMP, "") or S["dirty"]:
        dirty()
        if not bpy.app.timers.is_registered(_later):
            bpy.app.timers.register(_later, first_interval=0.01)
        layout.label(text="Reading changes…")
        return True
    if S["stamp"]:
        button(layout, "back", "Being tried · Back to now", icon="LOOP_BACK")
    row = layout.row(align=True)
    button(row, "runs", "By run", depress=not S["things"])
    button(row, "things", "By thing", depress=S["things"])
    button(row, "refresh", "", icon="FILE_REFRESH")
    if S["ask"]:
        box = layout.box()
        q = S["ask"]
        box.label(text=("Put back " if q["put"] else "Take back ") + plural(len(q["selected"]), "change") + "?")
        for text in q["notes"]:
            ui.wrap(box, context, text, inset=16)
        row = box.row(align=True)
        button(row, "cancel", "Cancel")
        button(row, "yes", "Confirm", icon="CHECKMARK")
        return True
    group = S["group"]
    items = _members() if group >= 0 else S["groups"]
    if group >= 0:
        button(layout, "group", S["groups"][group][0], -1, icon="BACK")
    start = S["page"] * PAGE
    col = layout.column(align=True)
    for i, item in enumerate(items[start:start+PAGE], start):
        if group < 0:
            title, count, members = item
            button(col, "group", title, i, icon="TRIA_RIGHT")
            col.label(text=count + " · " + C.when(members[-1]["when"]))
        else:
            row = col.row(align=True)
            rid = item["id"]
            if not item.get("street"):
                button(row, "tick", "", rid, icon="CHECKBOX_HLT" if rid in S["selected"] else "CHECKBOX_DEHLT")
            button(row, "detail", item["title"], rid, depress=S["detail"] == rid)
    if not items:
        ui.hint(layout, context, "Apply a change or use Find joints to start the list")
    if len(items) > PAGE:
        row = layout.row(align=True)
        button(row, "page", "", S["page"] - 1, icon="TRIA_LEFT")
        row.label(text=f"{start+1}–{min(len(items), start+PAGE)} of {len(items)}")
        button(row, "page", "", min((len(items)-1)//PAGE, S["page"]+1), icon="TRIA_RIGHT")
    if group >= 0 or S["selected"]:
        row = layout.row(align=True)
        if group >= 0:
            button(row, "all", "Select group")
        button(row, "clear", f"Clear ({len(S['selected'])})")
    if S["selected"]:
        row = layout.row(align=True)
        button(row, "take", "Take back", icon="LOOP_BACK")
        button(row, "put", "Put back", icon="LOOP_FORWARDS")
    if S["detail"] in S["items"]:
        _detail(layout, context, S["items"][S["detail"]])
    from .ui_review import draw_proposed
    draw_proposed(layout, context, S["waiting"])
    for text in (S["said"], S["why"]):
        if text:
            ui.wrap(layout, context, text)
    return True


CLASSES = (FRESING_OT_review_changes,)
