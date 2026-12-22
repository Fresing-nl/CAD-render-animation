"""Task 0724: the case lists (0670's home projects and deny list, today's operators).

    python3 make_cases.py <tour files folder> one   <out.json>    every operator: undo, redo, compared
    python3 make_cases.py <tour files folder> modal <out.json>    every pick / drag / job: something happens while it runs
    python3 make_cases.py <tour files folder> window <out.json>   every window: the same
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0670"))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("old_cases", os.path.join(HERE, "..", "0670", "make_cases.py"))
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)

HOME = [(r"ops_maker_(scatter|water|terrain)", "outdoor"), (r"ops_bodies", "bodies"),
        (r"multi_strip|ops_multi_window|lifting_multi", "multi_window"), (r"ops_sling_tables", "lifting"),
        (r"shot_proposals", "shots"), (r"ops_screen", "operator"), (r"ops_product_video", "productvideo"),
        (r"maker_doors", "maker_doors"), (r"maker_cranes", "workshop_crane"), (r"ops_xviews|freeways", "crane"),
        ] + old.HOME
DENY = old.DENY | {"client_pin_set"} - {"liquid_bake", "sea_fine_make", "toolpath_make"}


def project(files, titles, home):
    path = os.path.join(files, f"{titles.get(home)}.blend")
    if home == "crane" or not os.path.isfile(path):
        up = os.path.dirname(files)
        path = os.path.join(up, sorted(n for n in os.listdir(up) if n.endswith(".blend"))[0])
    return path


def rows():
    for r in csv.DictReader(open(os.path.join(HERE, "op_inventory.tsv")), delimiter="\t"):
        name = r["idname"].split(".", 1)[1]
        if name not in DENY:
            yield r, r["idname"], next((s for pat, s in HOME if re.search(pat, r["file"])), "crane")


def maker(home):
    """The maker's tools work in the maker's own window."""
    return [["wait", 4], ["op", "fresing.maker"], ["pyw", "ok = len(C.window_manager.windows) > 1", 25],
            ["wait", 0.8], ["target", "second"]] if home in ("maker", "outdoor", "maker_doors") else []


def one(files, titles):
    for r, idn, home in rows():
        modal, form = r["modal"] == "True", r["form"] in ("window", "popup")
        steps = ["open"] + (maker(home) or ([["wait", 3]] if form else [])) + ["push", "push", ["sum", "A"], ["op", idn], ["wait", 0.4]]
        if modal:
            steps += [["click", 0.5, 0.5], ["click", 0.42, 0.55], "enter", "esc"]
        elif form:
            steps += ["enter", ["wait", 0.5], "esc"]
        steps += [["wait", 0.4], ["sum", "B"], ["same", "A"], "undo", ["wait", 0.3], ["same", "A"], "redo",
                  ["wait", 0.3], ["same", "B"], "diag", "undo", "undo", "undo", "redo", "redo", "redo", ["wait", 0.3],
                  ["same", "B"], "diag", "walk"]
        yield {"id": f"{idn}@{home}", "project": project(files, titles, home), "steps": steps}


SAVED = os.path.expanduser("~/crash/work/%s.blend")
CLIENT = ["py", "bpy.ops.fresing.workspace_pick('EXEC_DEFAULT', True, name='Client view')"]
UNCLIENT = ["py", "bpy.ops.fresing.workspace_pick('EXEC_DEFAULT', True, name='All functions')"]
DELPART = ["py", "o = C.view_layer.objects.active; note = o.name if o else '-'; "
                 "bpy.ops.object.select_all(action='DESELECT') if False else None; "
                 "bpy.data.objects.remove(o) if o and o.type == 'MESH' else None; dirty = bpy.ops.ed.undo_push(message='x')"]
UPDATE = ["py", "from pathlib import Path\n"
                "r = next((o for o in scene.objects if o.get('fr_cache')), None)\n"
                "R = mod('blender.reimport')\n"
                "note = str(R.update_model(C, r, str(r['fr_cache'])).get('kept') if r else 'no model')[:80]\n"
                "with override(): bpy.ops.ed.undo_push(message='Update')"]


def busy(files, titles, windows):
    other = os.path.join(files, f"{titles['welds']}.blend")
    for r, idn, home in rows():
        is_win = r["form"] == "window" or re.search(r"_window$|settings$|setup_window|^fresing\.(maker|materials)$", idn)
        if windows != bool(is_win) or (not windows and r["modal"] != "True"):
            continue
        head = ["open"] + (maker(home) or [["wait", 3 if windows else 0.2]]) + ["push", ["op", idn], ["wait", 0.7], ["click", 0.5, 0.5], "modals"]
        tail = [["wait", 0.6], ["click", 0.45, 0.5], ["click", 0.55, 0.45], "undo", "undo", "redo", "redo",
                ["click", 0.5, 0.5], "esc", "esc", "modals", "diag", "walk"]
        tag = re.sub(r"\W", "_", idn)
        sv = SAVED % (tag + home)
        variants = {
            "save": [["sum", "S"], ["save", sv], ["same", "S"]] + tail + [["reopen", sv], ["same", "S"], "diag"],
            "client": [CLIENT, ["wait", 0.5]] + tail + [UNCLIENT, ["wait", 0.5], "undo", "undo", "diag", "walk"],
            "update": [UPDATE, ["wait", 0.5]] + tail,
            "other": [["openother", other]] + tail,
        }
        if windows:
            variants["close"] = ["closewins"] + tail
            variants["two"] = [["op", "fresing.settings"], ["wait", 0.6], "winops", ["op", idn], ["wait", 0.5], "winops"] + tail
        else:
            variants["newwin"] = [["py", "bpy.ops.wm.window_new()"], ["wait", 0.5]] + tail + ["closewins", "walk"]
        for v, body in variants.items():
            yield {"id": f"{idn}@{home}#{v}", "project": project(files, titles, home), "steps": head + body}


if __name__ == "__main__":
    files, what, dest = sys.argv[1:4]
    titles = old.set_titles()
    out = list(one(files, titles) if what == "one" else busy(files, titles, what == "window"))
    json.dump(out, open(dest, "w"))
    print(len(out), what, "cases; projects missing:", [t for t in titles.values()
                                                       if not os.path.isfile(os.path.join(files, t + ".blend"))])
