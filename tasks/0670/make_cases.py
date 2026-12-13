"""Task 0670: phase 1 cases – every Fresing operator on the test-tour project it belongs to, then undo / redo keys.

    python3 tasks/0670/make_cases.py <tour files folder> <out cases.json> [--part i/n]
"""
import ast
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")

# operator file -> tour set id (the project it is used in); anything else: the crane (hub)
HOME = [
    (r"ops_doublearm", "doublearm"), (r"ops_gcode|ops_machining|ops_coolant|ops_toolpath", "mill"),
    (r"ops_liquid", "liquid"), (r"ops_lifting_make", "lifting_make"), (r"ops_setup_crane", "crane_setup"),
    (r"ops_lifting|ops_gear|ops_own_gear|lifting_multi|ui_own_gear", "lifting"),
    (r"ops_paths_sea", "sea_cable"), (r"ops_paths", "cables"), (r"ops_spool", "spool"), (r"ops_tracks", "tracks"),
    (r"ops_flex|ops_route", "hoses"), (r"ops_cylinders", "cylinder"), (r"ops_linkages", "linkage"),
    (r"ops_waycover", "waycover"), (r"ops_decals", "decals"), (r"ops_welds", "welds"),
    (r"ops_maker_terrain", "outdoor"), (r"ops_maker|ui_maker_workshop|maker_simple", "maker"),
    (r"ops_tc_person", "operator"), (r"ops_people", "people"), (r"ops_vessel_work", "vessel_work"),
    (r"ops_vessel_motion|ops_sea", "vessel"), (r"ops_surroundings", "props"), (r"ops_weather", "weather"),
    (r"ops_house", "house"), (r"ops_measure", "measure"), (r"ops_section", "cutaway"), (r"ops_copy", "copy"),
    (r"ops_from_project", "from_project"), (r"ops_place|place_popups|blender/place\.py", "place"),
    (r"ops_clash", "clash"), (r"ops_drawn", "leave_out"), (r"ops_import|import_settings", "import"),
    (r"ops_panels", "faces"), (r"ops_product_video", "productvideo"),
]
DENY = {
    "render", "render_view", "key_render", "key_last_render", "queue_start", "queue_start_now", "queue_start_later",
    "queue_quit", "queue_open", "product_video", "pc_check", "self_test", "tour_make", "tour_run", "tour_test",
    "tour_open", "tour_folder", "tour_take", "demo_make", "demo_project", "demo_open", "demo_kit_add", "update_check",
    "update_install", "update_release_page", "update_show_log", "assets_download", "asset_download",
    "assets_update_check", "blendkit_get", "blendkit_open", "open_folder", "show_in_folder", "open_file",
    "open_app_folder", "about_open", "whats_new_guide", "web3d_export", "web3d_build", "web3d_view", "email_clip",
    "brochure", "liquid_bake", "house_bake", "sea_fine_make", "make_estimate_start", "make_estimate_start_paced",
    "output_time_test", "gpu_windows_page", "toolbox_start", "toolbox_report", "screen_video", "toolpath_show_folder",
    "usage_folder", "workspace_folder", "rule_set_folder", "loc_show", "cache_show", "instructions", "learn_project",
    "first_setup_pc", "close_go", "toolpath_make", "lifting_plan_sheet", "pc_check_cancel", "time_test_esc",
    "ambientcg_credit", "learn_start", "hub_show", "toolpath_save_as", "release_notes",
}


def set_titles():
    out = {}
    for fn in os.listdir(os.path.join(ROOT, "fresing_render", "blender", "tour_sets")):
        text = open(os.path.join(ROOT, "fresing_render", "blender", "tour_sets", fn), encoding="utf-8").read()
        for m in re.finditer(r'@tour_set\(\s*(HUB_SET|"(\w+)")\s*,\s*"([^"]+)"', text):
            out["crane" if m.group(1) == "HUB_SET" else m.group(2)] = m.group(3)
    return out


def main():
    files, dest = sys.argv[1], sys.argv[2]
    titles = set_titles()
    rows = list(csv.DictReader(open(os.path.join(HERE, "op_inventory.tsv")), delimiter="\t"))
    cases = []
    for r in rows:
        idn = r["idname"]
        if idn.split(".", 1)[1] in DENY:
            continue
        home = next((s for pat, s in HOME if re.search(pat, r["file"])), "crane")
        title = titles.get(home)
        path = os.path.join(files, f"{title}.blend") if home != "crane" else None
        if path is None or not os.path.isfile(path):
            path = os.path.join(os.path.dirname(files), [n for n in os.listdir(os.path.dirname(files))
                                                         if n.endswith(".blend")][0])
        modal = r["modal"] == "True"
        steps = ["open", "push", ["op", idn], ["wait", 0.5]]
        if modal:
            steps += [["click", 0.5, 0.5], ["click", 0.42, 0.55], "state", "undo", "undo", "redo"]
        steps += ["state", "undo", "redo", "esc", "esc", "state", "undo", "undo", "undo", "state", "redo", "redo",
                  "redo", "state", "walk"]
        cases.append({"id": f"{idn}@{home}", "project": path, "score": int(r["score"]), "steps": steps})
    json.dump(cases, open(dest, "w"), indent=0)
    print(len(cases), "cases")


if __name__ == "__main__" and "--phase2" not in sys.argv and "--phase3" not in sys.argv:
    main()


def phase2(files, dest):
    """Every function window and modal: open it, then File > Revert / Open another / New / undo past the start while
    it is open; quit with "Don't save" for the windows."""
    titles = set_titles()
    other = os.path.join(files, f"{titles['welds']}.blend")
    rows = list(csv.DictReader(open(os.path.join(HERE, "op_inventory.tsv")), delimiter="\t"))
    cases = []
    for r in rows:
        idn = r["idname"]
        if idn.split(".", 1)[1] in DENY:
            continue
        kind = "window" if r["form"] == "window" or re.search(r"_window$|settings$|setup_window", idn) else (
            "modal" if r["modal"] == "True" else "")
        if not kind:
            continue
        home = next((s for pat, s in HOME if re.search(pat, r["file"])), "crane")
        path = os.path.join(files, f"{titles.get(home)}.blend")
        if not os.path.isfile(path):
            path = os.path.join(os.path.dirname(files), [n for n in os.listdir(os.path.dirname(files))
                                                         if n.endswith(".blend")][0])
        head = ["open", "push", ["op", idn], ["wait", 1.0], ["click", 0.5, 0.5], "state"]
        for variant, tail in (("revert", ["revert", "state", "walk", "undo", "undo", "walk"]),
                              ("openother", [["openother", other], "state", "walk", "undo", "redo", "walk"]),
                              ("new", ["new", "state", "walk", "undo", "walk"]),
                              ("undopast", ["undo", "undo", "undo", "undo", "redo", "redo", "redo", "redo", "esc",
                                            "undo", "undo", "state", "walk"])):
            cases.append({"id": f"{idn}@{home}#{variant}", "project": path, "steps": head + tail})
        if kind == "window":
            cases.append({"id": f"{idn}@{home}#quit", "project": path, "steps": head + ["quitdontsave"]})
    json.dump(cases, open(dest, "w"), indent=0)
    print(len(cases), "phase 2 cases")


if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[3] == "--phase2":
    phase2(sys.argv[1], sys.argv[2])


def phase3(files, dest):
    """0565's shape for every modal: it runs, clicks on parts change the project, a button with Undo pushes a step in
    the middle (New group made the material that the crash read), more clicks, then Ctrl+Z twice and a walk."""
    titles = set_titles()
    rows = list(csv.DictReader(open(os.path.join(HERE, "op_inventory.tsv")), delimiter="\t"))
    cases = []
    for r in rows:
        idn = r["idname"]
        if idn.split(".", 1)[1] in DENY or r["modal"] != "True":
            continue
        home = next((s for pat, s in HOME if re.search(pat, r["file"])), "crane")
        path = os.path.join(files, f"{titles.get(home)}.blend")
        if not os.path.isfile(path):
            path = os.path.join(os.path.dirname(files), [n for n in os.listdir(os.path.dirname(files))
                                                         if n.endswith(".blend")][0])
        for mid in ("fresing.group_add", "fresing.camera_add"):
            steps = ["open", "push", ["op", idn], ["wait", 0.8], ["clickpart", 0], ["clickpart", 1],
                     ["exec", mid], ["clickpart", 2], ["clickpart", 3], ["exec", mid], ["clickpart", 4], "state",
                     "undo", "undo", "state", "walk", "undo", "redo", "redo", "redo", "walk", "esc", "esc", "undo",
                     "undo", "undo", "state", "walk", "redo", "redo", "redo", "redo", "walk"]
            cases.append({"id": f"{idn}@{home}#mid-{mid.split('.')[1]}", "project": path, "steps": steps})
    json.dump(cases, open(dest, "w"), indent=0)
    print(len(cases), "phase 3 cases")


if __name__ == "__main__" and "--phase3" in sys.argv:
    phase3(sys.argv[1], sys.argv[2])
