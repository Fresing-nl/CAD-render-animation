"""Task 0593: what the app offers a model – every fresing.* operator read from the source (no Blender), sorted into
"never offer", "needs a click on the model", "UI only" and "could be a tool", plus the function list's numbers.

usage: python3 inventory.py <repo> [--json out.json]
"""
from __future__ import annotations

import ast
import glob
import json
import os
import re
import sys

# never offered to a model (study 0593, section 3): takes something away, writes over a file, reaches the network,
# runs or opens another program / project, changes the app's settings, or leaves the Client view's lock
NEVER = [
    (r"(remove|delete|clear|unlink|discard|forget|wipe|purge|reset_all|uninstall)", "takes something away"),
    (r"(save$|save_as|save_over|save_file|export|write|backup)", "writes a file"),
    (r"(update_|download|online|email|poly_haven|web_|upload|send|toolbox|share)", "reaches the network or another tool"),
    (r"(open_file|open_folder|show_in_folder|open_app|about_open|launch|run_script|python|blender_all|blender_key)",
     "opens a file, a folder or another program"),
    (r"(client_unlock|unlock|lock_|workspace_pick|settings|prefs|key_change|key_reset|keys|presence)",
     "the app's own settings or the Client view's lock"),
    (r"(demo|tour|pc_check|self_test|lesson|hub|learn|welcome|whats_new|release_notes)",
     "opens another project or a check"),
    (r"(queue_start|start_now|start_later|render_when_cool)", "starts a long render (the user's own click)"),
    (r"(new_project|import_step|import_mesh|reimport|model_update)", "reads a file the user picks"),
]
UI_ONLY = r"(fold|panel_|tab|popover|_menu|next_|show_panel|left_|make_window|form_|search|hover|highlight|go_there|redraw|copy_|scroll|zoom|view_)"


def ops(repo: str) -> list:
    out = []
    for path in sorted(glob.glob(os.path.join(repo, "fresing_render", "**", "*.py"), recursive=True)):
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            idname, opts, methods, props = "", "", set(), 0
            for b in node.body:
                if isinstance(b, ast.Assign) and any(getattr(t, "id", "") == "bl_idname" for t in b.targets):
                    idname = getattr(b.value, "value", "") if isinstance(b.value, ast.Constant) else ""
                if isinstance(b, ast.Assign) and any(getattr(t, "id", "") == "bl_options" for t in b.targets):
                    opts = ast.unparse(b.value)
                if isinstance(b, ast.FunctionDef):
                    methods.add(b.name)
                if isinstance(b, ast.AnnAssign):
                    props += 1
            bases = " ".join(ast.unparse(x) for x in node.bases)
            if not idname.startswith("fresing.") or "Operator" not in bases and "_Pick" not in bases and "Mixin" not in bases \
                    and not methods & {"execute", "invoke", "modal"}:
                continue
            doc = (ast.get_docstring(node) or "").replace("\n", " ")
            out.append({"id": idname, "file": os.path.relpath(path, repo), "doc": doc[:200], "undo": "UNDO" in opts,
                        "execute": "execute" in methods, "invoke": "invoke" in methods, "modal": "modal" in methods,
                        "pick": "_Pick" in bases or "picked" in methods, "props": props})
    seen, uniq = set(), []
    for o in out:
        if o["id"] not in seen:
            seen.add(o["id"])
            uniq.append(o)
    return uniq


IN_PROJECT = {"shot_save", "pose_save", "vis_save", "joint_keys", "block_add"}   # stays inside the project: undoable


def sort(o: dict) -> tuple:
    name = o["id"].split(".", 1)[1]
    if name in IN_PROJECT:
        return "tool", "changes the project only (one undo step)"
    for pat, why in NEVER:
        if re.search(r"(^|_)" + pat, name):
            return "never", why
    if re.search(r"(^|_)" + UI_ONLY, name):
        return "ui", "moves the panel or the view; changes nothing in the project"
    if o["pick"] or (o["modal"] and not o["execute"]):
        return "click", "needs a click on the model (a tool needs the part / point as an argument)"
    return "tool", "could be offered as a tool once it takes plain arguments"


def main():
    repo = sys.argv[1]
    sys.path.insert(0, os.path.join(repo, "fresing_render"))
    import core.functions as F        # noqa: E402
    rows = ops(repo)
    counts: dict = {}
    for o in rows:
        o["class"], o["why"] = sort(o)
        counts[o["class"]] = counts.get(o["class"], 0) + 1
    fns = list(F.FUNCTIONS.values())
    by_button = {f.button for f in fns if f.button}
    summary = {
        "operators": len(rows), "by_class": counts,
        "undo_flag": sum(1 for o in rows if o["undo"]), "modal": sum(1 for o in rows if o["modal"]),
        "functions": len(fns), "functions_with_button": sum(1 for f in fns if f.button),
        "functions_with_setting": sum(1 for f in fns if f.prop), "distinct_buttons": len(by_button),
        "functions_with_lesson_step": sum(1 for f in fns if f.lesson),
        "functions_with_guide_anchor": sum(1 for f in fns if f.guide),
        "buttons_never": sorted(b for b in by_button if any(o["id"] == b and o["class"] == "never" for o in rows)),
    }
    print(json.dumps(summary, indent=1))
    if "--json" in sys.argv:
        json.dump({"summary": summary, "operators": rows}, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=0)


if __name__ == "__main__":
    main()
