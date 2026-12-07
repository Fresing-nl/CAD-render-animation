"""The moving 3D models of the landing page's "Turn it yourself" (task 0111).

    ~/venv/bin/python tools/make_site_web_models.py test_atc        # the test mill machining a part (task 0575)
    ~/venv/bin/python tools/make_site_web_models.py test_atc --tool-changes   # only its four tool changes (before)
    ~/venv/bin/python tools/make_site_web_models.py thor            # the Thor robot arm (clones its source once)
    ~/venv/bin/python tools/make_site_web_models.py all [--out <folder>] [--no-site] [--light SOFT|LIVE]

Each model is made the way a user would with the app (Blender as a Python module): the project built, its animation
built, then 5 Scene & Render > Web 3D model with "Animation in the file" and the light chosen below, into
<out>/<id>/<id>.glb + .html. Unless --no-site, tools/build_site.py --web-model then puts it on the page (poster, card,
its own page model/<id>/). Running it again gives the same model (same program, same sheet, same export settings).

Light (task 0111, looked at both on the test mill): "Soft light baked, sun live" – the sky's soft light and the
contact shadows baked, the sun and its shadow live, so a part that moves still casts its shadow where it is. "Live
only" looked flat next to it; "Everything baked" leaves the shadows where they were at the first frame.

A later model (the demo ship at sea, models of study 0113) is one more entry in MODELS with its make function;
the page needs no change.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
DEFAULT_OUT = os.path.join(ROOT, "dist", "web_models")
LIGHT = "SOFT"
FPS = 25

# task 0575: the test mill machines a part from its block (160 x 120 x 30 mm, work zero on its top centre): face,
# pocket, outer contour, spot, drill, chamfer, with six double-arm changes. The changes T4 T1 T5 T3 T5 T1 are planned
# so every tool ends in the pot it started in (the changer swaps: the old tool goes into the new one's pot): T1 in the
# spindle, T4 in pot 3, T5 in pot 4, T3 in pot 5, the magazine at pot 4 – the loop's seam shows the machine as at its
# start, and a new, whole block. Played in CUT_SECONDS (rapids 3 x faster again).
CUT_PROGRAM = """%
(FRESING RENDER LANDING PAGE: THE TEST MILL MACHINES A PART FROM ITS BLOCK)
(BLOCK 160 X 120 X 30, WORK ZERO ON ITS TOP CENTRE)
(T1 D=10. CR=0. - flat end mill)
(T2 D=8. CR=4. - ball end mill)
(T3 D=6. CR=0. TAPER=118deg - drill)
(T4 D=50. CR=0. - face mill)
(T5 D=12. CR=0. TAPER=45deg - chamfer mill)
G21 G90 G54 G17 G40 G49 G80

(1 - FACE MILL: THE TOP FACED 1 MM DOWN, THREE PASSES)
T4 M6
S6000 M3
G0 X-110. Y-40.
G43 Z5. H4
G1 Z-1. F1000
G1 X110. F4000
G0 Y0.
G1 X-110.
G0 Y40.
G1 X110.
G0 Z25.

(2 - END MILL: A POCKET 60 X 40, 5 DEEP, IN THE MIDDLE - TWO LEVELS, THEN ITS WALL)
T1 M6
S12000 M3
G0 X-20. Y-10.
G43 Z5. H1
G1 Z-1. F1000
G1 X-10. Z-3.5 F600
G1 X20. F3600
G1 Y-3.
G1 X-20.
G1 Y4.
G1 X20.
G1 Y10.
G1 X-20.
G1 Y-10.
G1 X-10.
G1 X-20. Z-6. F600
G1 X20. F3600
G1 Y-3.
G1 X-20.
G1 Y4.
G1 X20.
G1 Y10.
G1 X-20.
G1 Y-10.
G1 X0.
G1 Y-15.
G1 X25.
G1 Y15.
G1 X-25.
G1 Y-15.
G1 X0.
G1 Y-10.
G0 Z5.

(3 - END MILL: THE OUTSIDE MILLED TO 150 X 110 WITH ROUND CORNERS, 7 DEEP)
G0 X-80. Y-75.
G1 Z-8. F1000
G1 Y45. F3600
G2 X-65. Y60. I15. J0.
G1 X65.
G2 X80. Y45. I0. J-15.
G1 Y-45.
G2 X65. Y-60. I-15. J0.
G1 X-65.
G2 X-80. Y-45. I0. J15.
G1 Y-35.
G1 X-95.
G0 Z25.

(4 - CHAMFER MILL: THE FOUR HOLES SPOTTED)
T5 M6
S10000 M3
G0 X-55. Y-40.
G43 Z5. H5
G99 G81 X-55. Y-40. Z-4.5 R1. F1000
X55.
Y40.
X-55.
G80
G0 Z25.

(5 - DRILL: FOUR HOLES 6 MM, 15 DEEP, IN PECKS)
T3 M6
S6000 M3
G0 X-55. Y-40.
G43 Z5. H3
G99 G83 X-55. Y-40. Z-15. R1. Q7.5 F800
X55.
Y40.
X-55.
G80
G0 Z25.

(6 - CHAMFER MILL: A 1.5 MM CHAMFER ROUND THE TOP EDGE, OUTSIDE AND IN THE POCKET)
T5 M6
S10000 M3
G0 X-76. Y-70.
G43 Z5. H5
G1 Z-3.5 F1000
G1 Y45. F3000
G2 X-65. Y56. I11. J0.
G1 X65.
G2 X76. Y45. I0. J-11.
G1 Y-45.
G2 X65. Y-56. I-11. J0.
G1 X-65.
G2 X-76. Y-45. I0. J11.
G1 Y-35.
G1 X-90.
G0 Z5.
G0 X0. Y-19.
G1 Z-3.5 F1000
G1 X25. F3000
G3 X29. Y-15. I0. J4.
G1 Y15.
G3 X25. Y19. I-4. J0.
G1 X-25.
G3 X-29. Y15. I0. J-4.
G1 Y-15.
G3 X-25. Y-19. I4. J0.
G1 X0.
G0 Z25.

(7 - BACK TO THE END MILL, THE HEAD UP AND HOME, THE FINISHED PART SHOWN: THE LOOP STARTS AGAIN WITH A NEW BLOCK)
T1 M6
G43 H1
M5
G53 G0 Z0.
G53 G0 X0. Y0.
G4 P2.
M30
%
"""
CUT_POCKETS = ((4, 3), (5, 4), (3, 5))        # tool, pot
CUT_HOLDERS = {4: ("BT40", 0.040), 5: ("BT40", 0.035)}   # the face mill and the chamfer mill: holder, stick-out (m)
CUT_START_POT = 4                              # the magazine's pot at the arm at the start (= at the end)
CUT_SECONDS = 80.0
CUT_RAPID = 3.0

# the test mill's loop before task 0575 (make it with --tool-changes): four double-arm changes. T3 and T1 at pot 5, T2 and T1 at pot 2: every tool ends where it
# started (T1 in the spindle, T2 in pot 2, T3 in pot 5) and the magazine turns 2 -> 5 -> 2, so the loop has no seam
ATC_PROGRAM = """%
(FRESING RENDER LANDING PAGE: FOUR TOOL CHANGES THAT END WHERE THEY STARTED)
(T1 D=10. CR=0. - flat end mill)
(T2 D=8. CR=4. - ball end mill)
(T3 D=6. CR=0. TAPER=118deg - drill)
G21 G90 G54
T3 M6
T1 M6
T2 M6
T1 M6
M30
%
"""
THOR_HIDE = re.compile(r"(Screw|Nut)\d*$")     # Thor's fasteners: left out of the web model (size)
ATC_SPEED = 1.25            # the changer a little quicker than its own times: the loop is about 10.5 s


def _app():
    import addon_utils
    import bpy
    sys.path.insert(0, ROOT)
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
    return fresing_render


def make_test_atc(work: str, log=print, tool_changes: bool = False):
    """The invented test mill (tools/make_test_atc.py) machining a part (CUT_PROGRAM: milling on, the cut block in the
    web model; task 0575) – or, with ``tool_changes``, only its double-arm changer doing ATC_PROGRAM (the page before
    0575). Returns the scene, its animation built."""
    import bpy
    _app()
    from fresing_render.blender import animation, doublearm, gcode, joints, machining, toolchange, tools
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _app()
    gcode._CACHE.clear()
    gcode._INFO.clear()
    sc = bpy.context.scene
    sc.fresing.out_folder = work
    step = os.path.join(ROOT, "fresing_render", "data", "test_atc.step")
    if bpy.ops.fresing.import_step(filepath=step, quality="normal") != {"FINISHED"}:
        raise SystemExit("the test mill did not import")
    name, program = ("site_tool_change.ngc", ATC_PROGRAM) if tool_changes else ("site_cuts_a_part.ngc", CUT_PROGRAM)
    path = os.path.join(work, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(program)
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = ("Tool change" if tool_changes else "Cuts a part"), 0.0, str(FPS)
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    b.gcode_tc_time = 0.0
    b.gcode_changer_speed = ATC_SPEED
    if not tool_changes:
        b.gcode_path = False                 # the cut shows where the tools went; no toolpath tubes
        b.gcode_rapid = CUT_RAPID
        b.gcode_speed, b.gcode_fit = "FIT", CUT_SECONDS
    gcode.step_changed(sc, b)
    doublearm.set_up_test_model(sc, b)
    if not tool_changes:
        for n, pot in CUT_POCKETS:
            row = tools.row_of(sc, n)
            row.pocket = pot
            if n in CUT_HOLDERS:
                row.holder, row.length = CUT_HOLDERS[n]
    bad = [t for ok, t in doublearm.check(sc) if not ok]
    if bad:
        raise SystemExit("the changer is not set up: " + "; ".join(bad))
    _st, values, _n = toolchange.stations(sc, gcode.Machine(sc))
    # starts where the loop ends: pot 2 at the arm (tool changes) / CUT_START_POT
    joints.set_value(toolchange.carousel(sc), values[2 if tool_changes else CUT_START_POT])
    if not tool_changes:                     # the spindle starts where every double-arm change leaves it (its
        cnc = gcode.settings(sc)             # orient angle), so the loop's last frame is its first
        spindle = sc.fresing.joints.get(cnc.spindle_joint)
        if spindle is not None:
            joints.set_value(spindle, cnc.orient_angle)
    why = "" if tool_changes else machining.use_cnc(sc)
    if why:
        raise SystemExit("the test mill's milling did not set up: " + why)
    if not tool_changes:
        _cutting_view(sc, machining.workpiece(sc))
    r = animation.bake(sc, a)
    if r["warnings"]:
        raise SystemExit("; ".join(r["warnings"]))
    if not tool_changes:
        sc.frame_set(sc.frame_start)
        machining.update_if_needed(sc)       # the milled mesh with its cut faces' slot, as the view shows it: the
        if not machining.is_active(sc):      # export takes the cut look from there
            raise SystemExit("the test mill's milling is not on")
    log(f"test_atc: {sc.frame_end - sc.frame_start + 1} frames ({(sc.frame_end - sc.frame_start) / FPS:.1f} s loop)")
    return sc


CUT_VIEW = "Cutting"            # the page's saved view close on the work area (first by name: the page's view 1)
CUT_REACH = ((-0.11, -0.075, 0.0), (0.11, 0.075, 0.15))   # the block's travel (m) and the head over it


def _cutting_view(sc, wp) -> None:
    """A camera close on the work area, as a user adds one (5 Scene & Render > Add camera): the block over its whole
    travel and the spindle head over it. It becomes a saved view of the page; the start view stays the whole mill."""
    import numpy as np

    from fresing_render.blender import cameras
    keep = sc.camera
    mw = np.array(wp.matrix_world)
    box = (mw @ np.array([list(c) + [1.0] for c in wp.bound_box]).T).T[:, :3]
    lo, hi = box.min(axis=0) + CUT_REACH[0], box.max(axis=0) + CUT_REACH[1]
    pts = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    cameras.add_camera(sc, "ISO", lens=50.0, name=CUT_VIEW, points=pts, margin=1.02)
    sc.camera = keep


def make_thor(work: str, log=print, cache: str = ""):
    """Thor from task 0112's project (tools/make_site_projects.py): its sheet's joints, poses and loop, clash-checked."""
    import bpy
    import make_site_projects as msp
    _app()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _app()
    res = msp.build_project("thor", work, quality="draft", check=True, cache=cache, log=log)
    rows = res.get("clash_rows", 0)
    if rows:
        raise SystemExit(f"Thor's animation has {rows} clash rows")
    sc = bpy.context.scene
    from fresing_render.blender import build, logic
    hidden = 0
    for ob in list(build.iter_parts(sc)):     # as a user hides them in 2 Structure: 372 threaded screws and nuts are
        if THOR_HIDE.match(ob.get(build.PROP_NAME) or ""):   # 619,000 of 1,021,000 triangles, 12 MB -> 4.8 MB
            logic.set_hidden(ob, True)
            hidden += 1
    log(f"thor: {hidden} screws and nuts hidden for the web")
    return sc


MODELS = {
    "test_atc": {"make": make_test_atc, "order": 1,
                 "poster": {"t": 62.0, "view": 0},           # task 0575: the Cutting view, pocket and contour done
                 "caption": "An invented test mill machining a part: face, pocket, contour, chamfer, holes, with its "
                            "double-arm tool changer",
                 "caption_tool_changes": "An invented test mill: the double-arm changer swaps tools from its 24-pot "
                                         "side magazine, four changes in a loop"},
    "thor": {"make": make_thor, "order": 2,
             "caption": "The open-source Thor robot arm: six joints and its gripper at work, in a loop"},
}


def export(sc, path: str, light: str = LIGHT, log=print) -> dict:
    from fresing_render.blender import web3d
    sc.frame_set(sc.frame_start)
    t0 = time.time()
    out = web3d.export(sc, path, animation=True, light=light, page=True)
    log(f"exported in {time.time() - t0:.0f} s: {out['text']}")
    if out.get("stock"):
        log(f"the milled block: {out['stock']}")
    if not out.get("animated"):
        raise SystemExit("the export has no animation")
    return out


def make(model: str, out: str = DEFAULT_OUT, site: bool = True, light: str = LIGHT, cache: str = "",
         log=print, tool_changes: bool = False) -> dict:
    """One model: project, export into <out>/<model>/, and (``site``) onto the landing page."""
    if model not in MODELS:
        raise SystemExit(f"unknown model '{model}': use {', '.join(MODELS)} or all")
    spec = MODELS[model]
    folder = os.path.join(out, model)
    work = os.path.join(out, "_work_" + model)
    os.makedirs(folder, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))
    kw = {"cache": cache} if model == "thor" else {"tool_changes": tool_changes} if model == "test_atc" else {}
    sc = spec["make"](work, log=log, **kw)
    res = export(sc, os.path.join(folder, model + ".glb"), light, log)
    if site:
        import build_site
        caption = spec["caption_tool_changes"] if tool_changes and "caption_tool_changes" in spec else spec["caption"]
        poster = {} if tool_changes else spec.get("poster", {})
        build_site.web_model(folder, model, caption, order=spec["order"], poster_at=poster)
        log(f"{model}: on the page (site/media)")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Make the moving 3D models of 'Turn it yourself'")
    ap.add_argument("models", nargs="+", help=f"{', '.join(MODELS)} or all")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--no-site", action="store_true", help="only export, do not put it on the page")
    ap.add_argument("--light", default=LIGHT, choices=("LIVE", "SOFT"))
    ap.add_argument("--cache", default="", help="where the sources are cloned (tools/make_site_projects.py)")
    ap.add_argument("--tool-changes", action="store_true",
                    help="test_atc: only the four tool changes (the page before task 0575), no cutting")
    a = ap.parse_args(argv)
    names = list(MODELS) if a.models == ["all"] else a.models
    for m in names:
        make(m, a.out, site=not a.no_site, light=a.light, cache=a.cache, tool_changes=a.tool_changes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
