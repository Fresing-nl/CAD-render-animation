"""Area E: the twelve modals task 0565 listed – per class: bl_options, PASS_THROUGH, undo pushes, Ctrl+Z handling,
swallow_undo – at a git revision (default: the working tree). Usage: python3 modal_scan.py [rev]"""
import ast, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
IDS = {"path_edit": "ops_camera_path.py", "cylinder_pick_view": "ops_cylinders.py", "decal_move": "ops_decals.py",
       "cnc_arm_check": "ops_doublearm.py", "cnc_pocket_click": "ops_gcode.py", "cnc_rotary_check": "ops_gcode.py",
       "lead_play": "ops_lead_motions.py", "lead_test": "ops_lead_motions.py", "lifting_place": "ops_lifting.py",
       "lifting_move": "ops_lifting.py", "lifting_point_add": "ops_lifting_rig.py", "person_path_draw": "ops_people.py",
       "flex_route": "ops_route.py"}
rev = sys.argv[1] if len(sys.argv) > 1 else None
for idn, fn in IDS.items():
    path = f"fresing_render/blender/{fn}"
    src = (subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:{path}"], capture_output=True, text=True).stdout
           if rev else (ROOT / path).read_text())
    tree = ast.parse(src)
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        if f'"fresing.{idn}"' not in ast.get_source_segment(src, cls):
            continue
        seg = ast.get_source_segment(src, cls)
        opts = next((ast.get_source_segment(src, s.value) for s in cls.body if isinstance(s, ast.Assign)
                     and getattr(s.targets[0], "id", "") == "bl_options"), "-")
        flags = [k for k in ("PASS_THROUGH", "undo_push", "undo_step", "swallow_undo", "'Z'", '"Z"', "ctrl")
                 if k in seg]
        print(f"{idn:20s} opts={opts:28s} {flags}")
