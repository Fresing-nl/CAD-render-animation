"""Task 0670: every Fresing operator, read from the source with ast (no Blender), with the signs of risk.

    python3 tasks/0670/op_inventory.py > tasks/0670/op_inventory.tsv
Columns: idname, file, line, undo flag, modal, form window, adds/removes data, timers/handlers, file ops, score.
"""
import ast
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fresing_render")

ADD = re.compile(r"bpy\.data\.\w+\.(new|remove)\(|\.objects\.link\(|\.objects\.unlink\(|\.copy\(\)|"
                 r"libraries\.load|import_step|import_mesh|wm\.append|wm\.link|delete\(|\.remove\(")
TIMER = re.compile(r"bpy\.app\.timers\.register|app\.handlers|draw_handler_add|modal_handler_add|event_timer_add")
FILE = re.compile(r"wm\.open_mainfile|wm\.read_homefile|wm\.revert_mainfile|save_as_mainfile|save_mainfile|"
                  r"wm\.window_new|window_close|wm\.quit_blender")
UNDO_PUSH = re.compile(r"undo_push|swallow_undo")


def src_of(node, text):
    return ast.get_source_segment(text, node) or ""


def main():
    rows = []
    for dp, _, fns in os.walk(ROOT):
        for fn in fns:
            if not fn.endswith(".py"):
                continue
            path = os.path.join(dp, fn)
            text = open(path, encoding="utf-8").read()
            try:
                tree = ast.parse(text)
            except SyntaxError:
                continue
            classes = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}

            def inherited(cls, seen=()):
                for b in cls.bases:
                    bn = b.id if isinstance(b, ast.Name) else ""
                    base = classes.get(bn)
                    if base is None or bn in seen:
                        continue
                    for st in base.body:
                        if isinstance(st, ast.Assign) and len(st.targets) == 1 and \
                                isinstance(st.targets[0], ast.Name) and st.targets[0].id == "bl_options":
                            return src_of(st.value, text)
                    got = inherited(base, seen + (bn,))
                    if got:
                        return got
                return ""

            for node in ast.walk(tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                idname, opts, form = None, inherited(node), ""
                for st in node.body:
                    if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                        n = st.targets[0].id
                        v = src_of(st.value, text)
                        if n == "bl_idname":
                            idname = v.strip("\"'")
                        elif n == "bl_options":
                            opts = v
                        elif n == "fr_form":
                            form = v.strip("\"'")
                if not idname or not idname.startswith("fresing."):
                    continue
                body = src_of(node, text)
                methods = {f.name for f in node.body if isinstance(f, ast.FunctionDef)}
                modal = "modal" in methods
                undo = "UNDO" in opts
                adds = len(ADD.findall(body))
                timers = len(TIMER.findall(body))
                fileops = len(FILE.findall(body))
                pushes = len(UNDO_PUSH.findall(body))
                score = (3 if modal else 0) + (2 if adds else 0) + (1 if timers else 0) + (2 if fileops else 0) \
                    + (1 if form == "window" else 0) + (1 if modal and not pushes else 0)
                rows.append((score, idname, os.path.relpath(path, ROOT), node.lineno, undo, modal, form, adds,
                             timers, fileops, pushes))
    rows.sort(key=lambda r: (-r[0], r[1]))
    print("score\tidname\tfile\tline\tundo\tmodal\tform\tadds\ttimers\tfileops\tundo_push")
    for r in rows:
        print("\t".join(str(x) for x in r))
    print(f"{len(rows)} operators", file=sys.stderr)


if __name__ == "__main__":
    main()
