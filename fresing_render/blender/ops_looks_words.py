"""Describe the looks (task 0785): the line in 3 Looks and in the import settings window – "frame RAL 5010, cylinders
chrome" – its preview, and Apply (one undo step). The words are read by ``core/look_words`` (no AI, nothing leaves the
PC); the last words used are kept per user in ``<config>/fresing_look_words.json``.

A look reaches the parts the way "Assign selected" does: a material group named after the look ("RAL 5010 Gentian
blue", "Chrome") that the parts are put in by hand, so a re-sort and a model update keep them.
"""

from __future__ import annotations

import json
import os

import bpy

from ..core import look_words as LW
from ..core.words import plural, verb
from . import build, logic, merged

STORE = "fresing_look_words.json"
STORE_ENV = "FRESING_LOOK_WORDS_STORE"     # tests: another file (also in a background Blender)
MAX_WORDS = 1000

# the preview of the words in the 3 Looks line: {"text", "lines": [str], "problems": [str], "notes": [str]}
STATE: dict = {}
NOTICE: list = []           # what the import's words did, taken by the import's message


# ---------------------------------------------------------------------------------------------------------------------
# the last words, per user
# ---------------------------------------------------------------------------------------------------------------------

def store_path() -> str:
    return os.environ.get(STORE_ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), STORE)


def _usable() -> bool:
    return bool(os.environ.get(STORE_ENV)) or not bpy.app.background


def last_words() -> str:
    if not _usable():
        return ""
    try:
        with open(store_path(), encoding="utf-8") as fh:
            text = json.load(fh).get("words", "")
    except (OSError, ValueError, AttributeError):
        return ""
    return str(text)[:MAX_WORDS]


def keep_words(text: str) -> None:
    if not _usable() or not text.strip():
        return
    try:
        with open(store_path(), "w", encoding="utf-8") as fh:
            json.dump({"words": text[:MAX_WORDS]}, fh)
    except OSError as exc:
        print("Fresing Render: the words were not kept:", exc)


# ---------------------------------------------------------------------------------------------------------------------
# plan and apply
# ---------------------------------------------------------------------------------------------------------------------

def _parts(scene, root=None) -> tuple[list, int]:
    """(the parts the words may paint, how many merged objects are left out). ``root``: one model's parts only."""
    memo: dict = {}
    out, left = [], 0
    for ob in logic.sortable_parts(scene):
        if ob.type != "MESH" or (root is not None and build.model_root_of(ob, memo) != root):
            continue
        if merged.is_merged(ob):
            left += 1
            continue
        out.append(ob)
    return out, left


def plan(scene, text: str, root=None):
    """(the ``look_words.Plan``, {part key: object})."""
    objs, left = _parts(scene, root)
    facts, by_key = [], {}
    for ob in objs:
        asm = build.parent_assembly(ob)
        facts.append(LW.Part(ob.name, ob.get(build.PROP_NAME, ob.name),
                             asm.get(build.PROP_NAME, asm.name) if asm else "", build.path_of(ob),
                             ob.get(build.PROP_COLOR, "")))
        by_key[ob.name] = ob
    got = LW.plan(text, facts)
    if left and got.lines:
        got.problems.append(f"{plural(left, 'merged object')} (one object per sub-assembly) "
                            f"{verb(left, 'is', 'are')} left as {verb(left, 'it is', 'they are')}")
    return got, by_key


def line_text(line) -> str:
    look = LW.look_label(line.material, line.colour)
    names = ", ".join(sorted(set(line.names))[:3])
    more = ", …" if len(set(line.names)) > 3 else ""
    asm = (f", {line.by_assembly} of them for the sub-assembly they sit in" if line.by_assembly else "")
    says = f". {line.says[0].upper()}{line.says[1:]}" if line.says else ""
    return f"{line.subject} – {plural(len(line.keys), 'part')} – {look}  ({names}{more}{asm}){says}"


def _group_for(s, material: str, colour: str):
    """The name of the material group with exactly this look, a new name when another look has taken it."""
    base = LW.look_label(material, colour)
    name, i = base, 2
    while True:
        g = s.groups.get(name)
        if g is None or (g.material == material and g.color == colour):
            return name
        name, i = f"{base} {i}", i + 1


def apply_words(scene, text: str, root=None) -> dict:
    """Give the parts the looks the words say. Returns {"parts": n, "problems": [str], "notes": [str] (what
    the words leave as it is), "lines": [str], "own": n}."""
    got, by_key = plan(scene, text, root)
    s = scene.fresing
    n, own = 0, 0
    from . import faces, materials
    from .props import held_looks
    painted = 0
    if got.lines:
        now = {}                                        # the looks the parts have before anything changes
        for line in got.lines:
            for key in line.keys:
                g = s.groups.get(by_key[key].get(build.PROP_GROUP, ""))
                now[key] = (g.material, g.color) if g is not None else ("", by_key[key].get(build.PROP_COLOR, ""))
        with held_looks():
            for line in got.lines:
                for key in line.keys:
                    ob = by_key[key]
                    material, colour = LW.merge(line, *now[key])
                    name = _group_for(s, material, colour)
                    g = logic.ensure_group(s, name)
                    if g.material != material:
                        g.material = material
                    if g.color != colour:
                        g.color = colour
                    ob["fr_group_manual"] = name
                    n += 1
                    own += materials.own_material_of(ob) is not None
                    painted += faces.has_sets(ob)
        logic.apply_rules(scene)
    problems = list(got.problems)
    if own:
        problems.append(f"{plural(own, 'part')} {verb(own, 'keeps', 'keep')} your own Blender material")
    if painted:
        problems.append(f"painted faces on {plural(painted, 'part')} keep their own look")
    return {"parts": n, "problems": problems, "notes": list(got.notes),
            "lines": [line_text(ln) for ln in got.lines], "own": own,
            "says": [f"{ln.subject}: {ln.says}" for ln in got.lines if ln.says]}


def preview(scene, text: str) -> None:
    STATE.clear()
    if scene is None or not text.strip():
        return
    got, _by_key = plan(scene, text)
    STATE.update(text=text, lines=[line_text(ln) for ln in got.lines], problems=list(got.problems),
                 notes=list(got.notes))


def after_import(scene, root, words: str) -> None:
    """The words typed in the import settings window, on the model just imported."""
    NOTICE.clear()
    if not (words or "").strip() or root is None:
        return
    res = apply_words(scene, words, root)
    keep_words(words)
    note = f"Looks from your words: {plural(res['parts'], 'part')}"
    if res["says"]:
        note += f". {'; '.join(res['says'])}"
    if res["notes"]:
        note += f". Left out: {'; '.join(res['notes'])}"
    if res["problems"]:
        note += f". Not understood: {'; '.join(res['problems'])}"
    NOTICE.append(note)


def take_notice() -> str:
    return NOTICE.pop() if NOTICE else ""


# ---------------------------------------------------------------------------------------------------------------------
# interface
# ---------------------------------------------------------------------------------------------------------------------

def _typed(wm, context) -> None:
    preview(context.scene if context else None, wm.fresing_look_words)


def draw(layout, context) -> None:
    """The "Describe the looks" line of 3 Looks and, once something is typed, what it would do."""
    from .ui import big, wrap
    wm = context.window_manager
    col = layout.column(align=True)
    col.label(text="Describe the looks", icon="FONT_DATA")
    row = col.row(align=True)
    row.prop(wm, "fresing_look_words", text="", placeholder="frame RAL 5010, cylinders chrome")
    row.operator("fresing.looks_words_last", text="", icon="RECOVER_LAST")
    text = wm.fresing_look_words
    if not text.strip():
        return
    if STATE.get("text") != text:
        layout.operator("fresing.looks_words_preview", text="Show what these words do", icon="VIEWZOOM")
        return
    box = layout.box()
    for line in STATE["lines"]:
        wrap(box, context, line, icon="MATERIAL", inset=12)
    for line in STATE["notes"]:
        wrap(box, context, "Left out: " + line, icon="REMOVE", inset=12)
    if STATE["problems"]:
        wrap(box, context, "Not understood: " + "; ".join(STATE["problems"]), icon="ERROR", inset=12)
    if STATE["lines"]:
        big(box, "fresing.looks_words_apply", "Apply these looks", "CHECKMARK")


class FRESING_OT_looks_words_preview(bpy.types.Operator):
    """Reads your words again and lists what each piece would paint. Nothing changes until you press Apply"""

    bl_idname = "fresing.looks_words_preview"
    bl_label = "Show what these words do"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        preview(context.scene, context.window_manager.fresing_look_words)
        return {"FINISHED"}


class FRESING_OT_looks_words_apply(bpy.types.Operator):
    """Gives the parts the looks your words say, as in the list above. Ctrl+Z takes it all back"""

    bl_idname = "fresing.looks_words_apply"
    bl_label = "Apply these looks"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        text = context.window_manager.fresing_look_words
        res = apply_words(context.scene, text)
        if not res["parts"]:
            self.report({"WARNING"}, "No part takes a look from these words")
            return {"CANCELLED"}
        keep_words(text)
        preview(context.scene, text)
        self.report({"INFO"}, f"{plural(res['parts'], 'part')} got a look from your words")
        return {"FINISHED"}


class FRESING_OT_looks_words_last(bpy.types.Operator):
    """Puts the words you used last time in the line (also at the import). Change them or press Apply"""

    bl_idname = "fresing.looks_words_last"
    bl_label = "Use last words"
    bl_options = {"INTERNAL"}

    at_import: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        text = last_words()
        if not text:
            self.report({"INFO"}, "No words used yet: they are kept after the first Apply")
            return {"CANCELLED"}
        wm = context.window_manager
        if self.at_import:
            wm.fresing_import_words = text
        else:
            wm.fresing_look_words = text
            preview(context.scene, text)
        return {"FINISHED"}


CLASSES = (FRESING_OT_looks_words_preview, FRESING_OT_looks_words_apply, FRESING_OT_looks_words_last)


def register() -> None:
    bpy.types.WindowManager.fresing_look_words = bpy.props.StringProperty(
        name="Describe the looks", maxlen=MAX_WORDS, update=_typed, options={"SKIP_SAVE"},
        description="Type which part gets which look, for example \"frame RAL 5010, cylinders chrome, gratings "
                    "galvanised\" (English, Dutch or German), then press Enter to see the list")
    bpy.types.WindowManager.fresing_import_words = bpy.props.StringProperty(
        name="Describe the looks", maxlen=MAX_WORDS, options={"SKIP_SAVE"},
        description="Optional: words for this file's looks, for example \"frame RAL 5010, cylinders chrome\". They are "
                    "used after the CAD paint, on this import only")


def unregister() -> None:
    STATE.clear()
    NOTICE.clear()
    for name in ("fresing_look_words", "fresing_import_words"):
        if hasattr(bpy.types.WindowManager, name):
            delattr(bpy.types.WindowManager, name)
