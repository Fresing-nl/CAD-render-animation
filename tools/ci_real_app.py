"""Real-app tests in one go: for the automatic tests on GitHub, and usable on a chat machine.

Installs the extension (built with Linux wheels) and the app template into a real Blender with
its own, fresh settings folder (BLENDER_USER_RESOURCES), then runs:

    ui1    tools/ui_test_app.py   - the real app on a virtual screen, simulated clicks, screenshots
    ui2    tools/ui_test_app2.py  - the remaining buttons, undo/redo
    faces  tools/ui_test_faces.py - painted faces: from CAD, 'Paint faces' with clicks in the view
    decals tools/ui_test_decals.py - logos & stickers: 'Add decal…' with a click, move with the mouse, one copy
    surroundings  tools/ui_test_surroundings.py - sea, deck, halls, props, queue (the deck video, EEVEE)
    surroundingshall  tools/ui_test_surroundings_hall.py - the same in the queue: the deck still (Cycles), the hall video
    studio  tools/ui_test_studio.py - light looks, camera views, blur + sharp spot, turntable in the queue
    callouts  tools/ui_test_callouts.py - labels on parts, picture card and music in a queued MP4, a still with a label
    video  tools/ui_test_video.py - brand kit in the library, logo, title/end card, captions, watermark in a queued MP4 and stills
    rulesets  tools/ui_test_rule_sets.py - rule sets: copy, change, save, switch with preview, undo
    milling  tools/ui_test_milling.py - milling: pick bit and block in the view, the cut follows the timeline; chips
    cylinder tools/ui_test_cylinder.py - cylinders: barrel and rod, clicks on the two pins, follow / drive, undo
    linkage tools/ui_test_linkage.py - mechanisms: Base, Add mechanism (scissor, four-bar), height, undo, Lift height
           step, save and open again, Remove
    gcode  tools/ui_test_gcode.py - CNC machine: axes, tool, workpiece, clicked work zero; Run G-code program step,
           the tip follows the program, tool change, toolpath, save and open again
    waycover tools/ui_test_waycover.py - way covers: Add way cover, axis, Add section x5, Make it, the axis drives the covers, Flip,
           Remove section, save and open again, Remove way cover
    flex   tools/ui_test_flex.py - hoses and drag chains: a click on a hose, Add hose, the arm luffs, Add cable, Find and
           add all, a hose too short warns; a click on one chain link, Add drag chain, X moves, undo, save and open again
    cables tools/ui_test_paths.py - cables and paths: a click on the rope, a mouse click on Add cable, a click on a row of
           What it touches, Remove and Add (+) with the click picker (Esc, hover highlight), Flip side, undo and redo;
           Build animation: the rope follows the luffing frame and the sheaves turn, save and open again, Remove
    spool  tools/ui_test_spool.py - drums and carousels: Add drum and a click on the drum (hover highlight), the fleet
           angle warns, "This joint follows the layer" + "level" typed in its search; Add carousel and a click on the
           turntable, undo and redo, the arm follows, its tick box off and on; Build animation, save and open again
    clash  tools/ui_test_clash.py - clash check: Build, Check for clashes, click the row (frame, red, zoom), Cancel,
           the queue note, Build again clears the result, save and open again
    paths  tools/paths_test_blender.py - paths with spaces, accents, an apostrophe and an en dash
    pccheck  the PC check (Full), started like its Tools-folder shortcut: the launcher inside the installed
           extension, in a background Blender; judged by tools/ci_check_pccheck.py (task 0032)
    update tools/ci_update_test.py --gui - in-app update: an old version with the 0.2.10 app template finds
           this version on a local GitHub-like server, Update now, closes, is updated and starts again

    python3 tools/ci_real_app.py --blender <blender program> --wheels <linux wheels dir> --out <dir>
                                 [--only ui1,paths] [--pcc <pieces json>] [--timeout-min 40]

Needs xvfb-run and ImageMagick ("import") for ui1/ui2. Every test's log and screenshots land in
<out>/<test>/; the verdict per test is printed, written to <out>/summary.md and to the GitHub job
summary. Exit code 1 when any test failed, did not finish, or reported no RESULT line.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

# task 0294: a user who has not chosen a workspace starts in Essentials; these tests and pictures start in All
# functions as before (ui_test_workspaces2.py sets it empty for its own checks)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import test_install_linux  # noqa: E402

SCREEN = "-screen 0 1800x2600x24"
SCREENS = {"layline": ("-screen 0 2560x1440x24", ["-p", "0", "0", "2560", "1440"]),   # task 0532b: the report's pictures
           "sidelook": ("-screen 0 2560x1440x24", ["-p", "0", "0", "2560", "1440"]),  # task 0481a: 2560, then 1920
           "maker": ("-screen 0 1920x1080x24", ["-p", "0", "0", "1920", "1080"])}      # task 0619: fits 1080p
RESULT_RE = re.compile(r"RESULT (\d+)/(\d+)")
# Fewest checks each test must report: a check that silently disappears turns the run red.
# Raise these when a test gets new checks (never lower them without saying why in the commit).
MIN_CHECKS = {"applayout": 19, "ui1": 32, "ui2": 50, "faces": 10, "decals": 13, "surroundings": 21, "surroundingshall": 7, "rulesets": 19, "studio": 21,
              "milling": 25, "video": 14, "callouts": 15, "cylinder": 22, "linkage": 25, "waycover": 16, "gcode": 36,
              "paths": 8, "pccheck": 251, "pccheckheavy": 17, "update": 66, "tour": 183, "tourui": 36, "layout": 66,
              "panel": 39, "start": 46, "startupdate": 13, "setup": 48, "highlight": 74, "usage": 33, "lesson": 43, "lessoni": 38, "lessonb": 30,
              "doublearm": 19, "clash": 21, "vessel": 15, "flex": 31, "cables": 36,
              "spool": 43, "undorebake": 4, "lifting": 29, "liftingmake": 25, "setupcrane": 32, "lock": 20, "quiet": 140, "menus": 34, "left": 59, "settings": 73, "locations": 17, "toolbox": 21,
              "clientkeys": 25, "keys": 32, "search": 20, "demokits": 30, "drawn": 25, "route": 12, "backups": 33, "forms": 29, "uselooks": 21,
              "move": 27, "importagain": 23, "importsettings": 24, "place": 22, "jointfold": 11, "handkeys": 14, "sea": 37, "workspaces2": 22, "copy": 20, "fromproject": 20, "welds": 23, "names": 19, "measure": 17,
              "firstsetup": 59,
              "leadmotions": 27, "materials": 28, "projectlock": 23, "renderstop": 27, "renderview": 17, "partslist": 18, "colours": 14, "xviews": 44, "quicklook": 15, "sales": 20, "trackdrive": 23, "steps": 14, "anim_bars": 24, "libraries": 48, "queuepc": 21, "customer": 18, "assetpicker": 52, "blendkit": 20,
              "jointarrows": 24, "cameracurve": 16, "gearnodes": 45, "layline": 23, "partshow": 53,
              "paintundo": 24, "gear": 42, "owngear": 30, "clickpick": 42, "viewnav": 21, "leadcomposite": 17,
              "sidelook": 49, "maker": 23}
# The whole PC check / tour run by hand (--only pccheck) gets a longer box than --timeout-min; on GitHub they run in
# pieces of ~5 minutes (tasks 0583a / 0583d, --pcc), each with the box of --timeout-min (10 there: under the job's 15).
LONG_MIN = {"pccheck": 60, "pccheckheavy": 25, "tour": 40}
MIN_CHECKS_QUICK = {"ui1": 27, "surroundings": 17, "surroundingshall": 2, "studio": 20, "video": 9, "callouts": 8}   # UITEST_QUICK=1 skips renders and the queue

# Task 0583a: no groups any more – the precheck packs the tests into jobs of ~12 minutes by their recorded times
# (tools/ci_layout.py, tools/ci_layout_times.json), and cuts the PC check (Full, Heavy) and the test tour into pieces of
# lines (--pcc). A new test goes into TESTS and MIN_CHECKS; the precheck fails when a test is in no job or in two.

TESTS = {
    "search": ("Real app: one search inside the app (task 0537c) – Fresing > Search… opens its window, \"turntabel\" typed "
               "gives the Turntable first (a slip), Return twice = Go there opens its panel and points at the button, Guide "
               "opens its section, \"where are my renders\" gives the guide's section first, arrows pick a row, the "
               "Learning hub's field fills the window, Show me opens the crane lesson at its step, Esc closes "
               "(ui_test_search.py)", "ui_test_search.py", True),
    "leadcomposite": ("Real app: a lead motion whose rows run other lead motions – its slider dragged 0 → 100 % moves "
                      "the children's joints as the core says and sets their sliders, Delete of a child takes its bar "
                      "and one Undo brings both back, a step to a named stop builds the stop's values, save + reopen "
                      "keeps it all (ui_test_lead_composite.py)", "ui_test_lead_composite.py", True),
    "clickpick": ("Real app: what one click in the 3D view picks – the front part under the pointer at a part's edge and "
                  "in 12 clicks at one spot, Subassembly then a click again one level deeper and back, Shift+click, "
                  "Ctrl+click and a drag stay Blender's, Measure / Paint faces / Place's arrow take their clicks, the "
                  "right-click menu and Exploded views follow, the Client view selects nothing (ui_test_click_pick.py)",
                  "ui_test_click_pick.py", True),
    "layline": ("Real app: a lay line drawn with plain clicks – the carousel's coil, the loading arm's guide, the "
                "tensioners' rollers, the deck rollers and the chute clicked, Enter; the carousel winds, the arm "
                "follows; Into the sea, a 10 s lay built and played: the cable passes every station and leaves the "
                "carousel where its rope ends (ui_test_lay_line.py)", "ui_test_lay_line.py", True),
    "queuepc": ("Real app: one render queue for the PC – a picture queued in project Alpha shows in a new project Beta's "
                "list, the later start keeps waiting through New and Open, Beta's job moved to the top (the PC's file "
                "follows), Ctrl+Q asks \"2 jobs wait for HH:MM – keep the start?\" instead of quitting, Keep starts a "
                "renderer that waits for the time (ui_test_queue_pc.py)", "ui_test_queue_pc.py", True),
    "cameracurve": ("Real app: the camera path as a curve – Edit in the view on the crane's built flight: a dot dragged, "
                    "the camera follows without a Build, Enter, undo / redo; a press on the line adds a point, X removes "
                    "it, Esc puts the path back (ui_test_camera_curve.py)",
                    "ui_test_camera_curve.py", True),
    "libraries": ("Real app: libraries by address (task 0506) – a new user through the installer's preference step, every "
                  "request through a proxy that answers nothing: no request for Blender's Online Essentials (no red "
                  "line), + Add a library… refuses a wrong address and adds a local test library, Blender fetches its "
                  "listing, the app's reader lists it with licence and size, one asset downloaded; Blender's "
                  "preference file deleted, an offline start: the library is back, \"offline – N on this PC\", no "
                  "request at all; Remove; it stays removed (ui_test_libraries.py)", "ui_test_libraries.py", None),
    "anim_bars": ("Real app: the animation's steps as bars on the time line (task 0480d) – the crane lesson's animation "
                  "+ the trolley after the lift + a camera riding beside it: three bars in two rows, the hover line, a "
                  "bar dragged 12 frames later (starts at a time, built again at once) and one Ctrl+Z, the lift's end "
                  "stretched and Esc, the scrub handle moves only the lift, Blender's clicks still work, the setting "
                  "off draws nothing; the redraw time with 30 steps (ui_test_anim_bars.py)",
                  "ui_test_anim_bars.py", True),
    "steps": ("Real app: animation steps that start together and last the whole animation – + Move joint takes the "
              "first free joint and starts after the one above; a Ride along camera With the one above + The whole "
              "animation; the lift made longer: the camera follows, Build rides to the new end and keeps the user's "
              "own camera key; Start scene lists the newest first (ui_test_steps.py)",
              "ui_test_steps.py", True),
    "trackdrive": ("Real app: a track follows a joint – Follows set to a motor, the radius asked for, From wheel grey "
                   "until a wheel is selected, then the wheel's radius; Add a Run motor step on the motor, Build & play: "
                   "the belt runs with it; cleared: its own speed joint again. Hoses in the clash check – a hose "
                   "through a block found (Check hoses on by default), none with it off (ui_test_track_drive.py)",
                   "ui_test_track_drive.py", True),
    "sales": ("Real app: sales in one click (task 0517) – Morning mist sets the mist weather and a fitted brochure "
              "camera, Overcast studio the Product look from its own side; New scheme from RAL numbers… refuses a wrong "
              "number in its window and saves RAL 5015 as a scheme (colours unchanged); Queue a picture in each "
              "weather… queues one picture per ticked weather; the job cards' windows (a picture queued, Make a part "
              "move with nothing selected says so); the Saved scenes box lists what Use sets (ui_test_sales.py)",
              "ui_test_sales.py", True),
    "quicklook": ("Real app: Quick look records the 3D view as an MP4 in the Renders folder – the whole 4:5 film (540 px), "
                  "then only the piece 0.5 – 1.5 s (exactly its frames), in seconds, the 3D view put back; a Draft "
                  "video queued says its time, the same at Final 1080p asks first and Make it smaller > Draft sets "
                  "Draft (ui_test_quick_look.py)", "ui_test_quick_look.py", True),
    "customer": ("Real app: for the customer – the crane saved as a project, its camera animation built: Animation in "
                 "Web 3D model ticks itself; Export (the modal path) leaves ONE file in \"<project> – for the customer\" "
                 "– the page with the model inside, the .glb in Renders –, says \"Saved to … – for the customer\"; "
                 "Render image saves there too and says so; an untick stays after another Build "
                 "(ui_test_customer.py)", "ui_test_customer.py", True),
    "partslist": ("Real app: Make draws Parts list (CSV)…; a click opens the save browser in the project's folder as "
                  "'<project> parts list.csv', Whole model; Return saves it – read back with the PC's separator, every "
                  "part counted, the totals; Selected sub-assembly lists only its parts (ui_test_parts_list.py)",
                  "ui_test_parts_list.py", True),
    "renderview": ("Real app: Render this view opens its settings window with the Picture's settings; Quality changed to "
                   "Draft and a folder picked, Return renders: Draft at the view's shape in that folder, the Picture's "
                   "settings, light and cameras unchanged; opened again it shows Draft; Esc renders nothing "
                   "(ui_test_render_view_window.py)", "ui_test_render_view_window.py", True),
    "renderstop": ("Real app: a picture can be stopped – no Fresing modal operator on the render window; with REAL X "
                   "events (xdotool, a child app without event simulation) Esc over the picture and a click on ✕ stop "
                   "Blender's own render (the control), Render image and Render this view within 3 s; the line says "
                   "\"Stopped – nothing saved\", no file; a Draft picture shows the time left and \"Saved to "
                   "Pictures…\" (ui_test_render_stop.py)", "ui_test_render_stop.py", True),
    "projectlock": ("Real app: the project's in-use file goes at File > Quit – also with an unsaved change and during a "
                    "render, a colleague's file stays, after a crash the file stays and the 15-minute rule frees it "
                    "(ui_test_projectlock.py)", "ui_test_projectlock.py", True),
    "viewnav": ("Real app: moving the view where the mouse is (task 0564) – on the crane with the sea, 40 wheel ticks over "
                "a part reach it (each tick through the app once, Blender's own zoom still zooms), a middle drag turns "
                "about the point under the mouse (it stays under it), Esc puts the view back, the double-click item and "
                "Home show the whole crane without the sea, Measure open still zooms and turns, a camera view is left "
                "alone, Full access: Home is Blender's Frame All (ui_test_view_nav.py)", "ui_test_view_nav.py", True),
    "measure": ("Real app: Measure in the 3D view – the top bar's button opens its drop-down, M over the view starts it, "
                "two clicks measure (top face to front face 90°), a click on a label copies it, Edge length from the "
                "drop-down, the Client view measures, in Full access M is Blender's and Alt+M measures "
                "(ui_test_measure.py)", "ui_test_measure.py", True),
    "maker": ("Real app: the Surroundings maker (task 0619) on a 1920 x 1080 screen – the window fits, its page and the "
              "floor from above; a made-up DXF hall to scale, Set the scale's two clicks caught on the wall's ends and the "
              "typed distance; a photo of the hall scaled by two clicks (its corners within 0.1 m); Move + Ctrl+Z, Turn + "
              "Esc, Fade, Show in the picture; save, delete the DXF, reopen: the plan packed with its choices; Remove; "
              "the window opens again at its size (ui_test_maker.py)",
              "ui_test_maker.py", True),
    "gear": ("Real app: the Lifting gear window (task 0546) – opened and laid out (timed), a hole lit by hovering, a refused "
             "click with its words, four holes picked by clicks, one Ctrl+Z per point, a marker selects its node, a node "
             "lights its point, Remove, a card, a swivel from the gear strip, Put on the load (the gear drawn, the words), "
             "Take off, Save / Load a saved set, the Client view, Close and open again (ui_test_gear.py)",
             "ui_test_gear.py", True),
    "owngear": ("Real app: the Make lifting gear window (task 0606) – opened and laid out at 1080p size, the H-frame's STEP "
                "read (nothing enters the project), its points proposed, a hole lit by hovering, a click unticks a point "
                "and Ctrl+Z over the window ticks it again, a click adds a hole, the WLL folds the steps, Use once (one "
                "Ctrl+Z / Ctrl+Shift+Z in the main window), the yoke from selected parts, the adjustable beam's positions, "
                "Save to my library, Close and open again at its size (ui_test_own_gear.py)",
                "ui_test_own_gear.py", True),
    "gearnodes": ("Real app: the lifting-gear canvas, top-down (task 0545) – our Home at 100 %, one calm node look, dots and "
                  "use % in amber / red, Shift+A + carry + click snaps with its mark mid-drag, one Ctrl+Z per snap and no "
                  "empty step, a refused drop's long message wrapped in the canvas, a node moved with its branch, the gear "
                  "strip (a click with and without a node selected, hover, 200 %), X by the rules, Ctrl+C / Ctrl+V, the "
                  "Client view, a frame hung by two legs, a drop at 41 / 190 nodes timed; task 0548: the fold × 4 – a click unfolds, Fold alike, an edit on all four legs and one Ctrl+Z, the 190-node set folded / unfolded (ui_test_gear_nodes.py)",
                  "ui_test_gear_nodes.py", True),
    "leadmotions": ("Real app: the Lead motions drop-down – drawn on the top bar in every workspace and the Client view, "
                    "one click opens it, a slider moves the joints, ▶ plays, Keep open and Edit lead motions… open their "
                    "windows, the Client view moves the sliders but cannot edit (ui_test_lead_motions.py)",
                    "ui_test_lead_motions.py", True),
    "names": ("Real app: project names – Ctrl+S on a new project proposes the crane's name in its folder, Blender's own "
              "Save too, Leave empty, Ctrl+Shift+S on a saved project proposes \"(1)\" selected to type over "
              "(ui_test_names.py)", "ui_test_names.py", True),
    "workspaces2": ("Real app: workspaces round 2 – a new user starts in Essentials, the drop-down with stars on top, "
                    "Sales, Use for new projects, kept over a restart (ui_test_workspaces2.py)", "ui_test_workspaces2.py",
                    True),
    "importagain": ("Real app: a dropped STEP file comes in as with Import STEP…, Import again from the cache, a "
                    "model's Up axis + Undo, Remove from cache (ui_test_import_again.py)", "ui_test_import_again.py",
                    True),
    "importsettings": ("Real app: the import settings window (task 0340) – a picked STEP file shows its colours with "
                       "their defaults, Esc imports nothing, Return imports with a switched row and a picked look, "
                       "Update to new revision… keeps the choices and names the new colour (ui_test_import_settings.py)", "ui_test_import_settings.py", True),
    "ui1": ("Real app: import, looks, joints, animation, queue (ui_test_app.py)", "ui_test_app.py", True),
    "ui2": ("Real app: remaining buttons, undo/redo (ui_test_app2.py)", "ui_test_app2.py", True),
    "faces": ("Real app: painted faces (ui_test_faces.py)", "ui_test_faces.py", True),
    "paintundo": ("Real app: Ctrl+Z and Ctrl+Shift+Z while Paint faces runs – a face of a part with two copies, New group, "
                  "a face, New group, a face (the sequence that stopped Blender in 0.2.403), then Ctrl+Z x5 and "
                  "Ctrl+Shift+Z x5 as keys: every step's looks come back; Only this copy, Enter, Ctrl+Z "
                  "(ui_test_paint_undo.py)", "ui_test_paint_undo.py", True),
    "decals": ("Real app: logos & stickers – add with a click, move with the mouse (ui_test_decals.py)",
               "ui_test_decals.py", True),
    "welds": ("Real app: welds – Add weld…, clicks on the two parts' faces, Enter, Esc, the right-click entry, undo / "
              "redo (ui_test_welds.py)", "ui_test_welds.py", True),
    "surroundings": ("Real app: surroundings, props, queue – the deck video (ui_test_surroundings.py)",
                     "ui_test_surroundings.py", True),
    "surroundingshall": ("Real app: surroundings in the queue – a still on a vessel deck (Cycles) and a video in a "
                         "detailed factory hall (EEVEE), the other half of the surroundings test's queue (task 0583d; "
                         "ui_test_surroundings_hall.py)", "ui_test_surroundings_hall.py", True),
    "rulesets": ("Real app: rule sets – copy, save, switch, undo (ui_test_rule_sets.py)",
                 "ui_test_rule_sets.py", True),
    "studio": ("Real app: light looks, views, blur, turntable (ui_test_studio.py)", "ui_test_studio.py", True),
    "video": ("Real app: brand kit, logo, cards, captions, watermark in a queued video (ui_test_video.py)",
              "ui_test_video.py", True),
    "callouts": ("Real app: labels, picture card, music in a queued video (ui_test_callouts.py)",
                 "ui_test_callouts.py", True),
    "milling": ("Real app: milling – pick bit and block, cut follows the timeline (ui_test_milling.py)",
                "ui_test_milling.py", True),
    "cylinder": ("Real app: cylinders – barrel, rod, clicks on the pins, follow / drive (ui_test_cylinder.py)",
                 "ui_test_cylinder.py", True),
    "linkage": ("Real app: mechanisms – scissor lift, four-bar, height, Lift height step (ui_test_linkage.py)",
                "ui_test_linkage.py", True),
    "waycover": ("Real app: way covers – axis, five sections, Make it, the axis drives them (ui_test_waycover.py)",
                 "ui_test_waycover.py", True),
    "flex": ("Real app: hoses and drag chains – click a hose, Add hose, the arm luffs; click one link, Add drag "
             "chain, X moves; undo, save and open (ui_test_flex.py)", "ui_test_flex.py", True),
    "drawn": ("Real app: Draw hose – the picker's hover on the fittings, a click, Backspace, the clicks again, Enter; "
              "the CAD hose replaced, the arm luffs; one click and Esc; undo and redo (ui_test_drawn.py)",
              "ui_test_drawn.py", True),
    "route": ("Real app: Avoid other parts and Shape the route – the hose lies on the block, a press on its line adds a "
              "via point, a drag moves it, Enter; undo and redo; X over the dot, Esc (ui_test_route.py)",
              "ui_test_route.py", True),
    "cables": ("Real app: cables and paths – a mouse click on Add cable, a row of What it touches, Add (+) with a click "
               "in the view, Flip side, undo and redo; Build: the rope follows the luffing frame, the sheaves turn; "
               "save and open (ui_test_paths.py)", "ui_test_paths.py", True),
    "lifting": ("Real app: 8 Lifting plan – first use, a crane placed by mouse, every crane class with its poses, "
                "Remove, the load and its CoG, Hook to here by a click, save and open (ui_test_lifting.py)",
                "ui_test_lifting.py", True),
    "setupcrane": ("Real app: Set up a crane – the AT-40, CC-750 and KB-50 rigged from their bare STEP through the "
                   "Set-up window by names, every step drawn, Check, Save = the built-in rig, placed again Hook to here "
                   "as the built-in (ui_test_setup_crane.py)", "ui_test_setup_crane.py", True),
    "liftingmake": ("Real app: 8 Lifting plan > Equipment > Make a crane… – the dialog, refused numbers, Make in the "
                    "background, the crane in the library, Place now, Cancel leaves nothing (ui_test_lifting_make.py)",
                    "ui_test_lifting_make.py", True),
    "toolbox": ("Real app: a house from House Planner by itself – the app's Toolbox watcher, Bake now switches to the "
                "house's own scene and bakes, the package goes back, the owner's scene again; cancel.json stops a "
                "bake (ui_test_toolbox.py)", "ui_test_toolbox.py", True),
    "undorebake": ("Real app: Undo after a cable re-bake works the cables out again for the motion the scene has "
                   "(ui_test_undo_rebake.py)", "ui_test_undo_rebake.py", True),
    "spool": ("Real app: drums and carousels – Add drum / Add carousel with a click in the view, a joint follows the "
              "layer (search), undo and redo, off and on; Build, save and open (ui_test_spool.py)", "ui_test_spool.py",
              True),
    "gcode": ("Real app: CNC machine and Run G-code program – clicks, tip on the path, tool change "
              "(ui_test_gcode.py)", "ui_test_gcode.py", True),
    "doublearm": ("Real app: double-arm tool changer – click the hub and the hinge, Check, hand-overs "
                  "(ui_test_doublearm.py)", "ui_test_doublearm.py", True),
    "paths": ("Paths with spaces, accents, ' and – (paths_test_blender.py)", "paths_test_blender.py", False),
    "pccheck": ("PC check, Full, from the installed launcher (pccheck/launcher.py); on GitHub in pieces (--pcc)", "",
                "pccheck"),
    "pccheckheavy": ("PC check, Heavy (scaled down), from the installed launcher", "", "pccheck"),
    "tour": ("Test tour, the automatic run (PC check mode Tour) from the installed launcher; on GitHub in pieces of "
             "stops, each building only its sets (--pcc)", "", "pccheck"),
    "layout": ("Real app: the layout kept on open, Live preview kept, the header button (ui_test_layout.py)",
               "ui_test_layout.py", True),
    "tourui": ("Real app: test tour – make, open, Go here and in another project, OK / Problem, Copy results "
               "(ui_test_tour.py)", "ui_test_tour.py", True),
    "clash": ("Real app: clash check – Build, Check for clashes, click the row (frame, red, zoom), Cancel, queue note, "
              "Build again clears it (ui_test_clash.py)", "ui_test_clash.py", True),
    "vessel": ("Real app: vessel motion – tick it, the crane and deck move, sea and camera stay, still parts, scripts "
               "off (blender -Y) (ui_test_vessel.py)", "ui_test_vessel.py", True),
    "update": ("In-app update: old version + 0.2.10 template -> Update now -> new version (ci_update_test.py)",
               "ci_update_test.py", None),
    "panel": ("Real app: the side panel – folded start, titles, Ctrl+click, tabs, workspaces, families, an own "
              "workspace, the Client view's lock with clicks and keys, an older project, Make (ui_test_panel.py)",
              "ui_test_panel.py", True),
    "handkeys": ("Real app: your own key with I over the boom's value field, the Key button, Show its keys opens the "
                 "Graph Editor and Esc goes back (ui_test_hand_keys.py, task 0527)", "ui_test_hand_keys.py", True),
    "jointfold": ("Real app: 4 Motion's Joints fold opens with a click on its title, a clicked joint shows what it "
                  "moves, 'Beyond limits' on the value row and the rows under it stay put (ui_test_joint_fold.py)",
                  "ui_test_joint_fold.py", True),
    "xviews": ("Real app: the Exploded views window (task 0480c) – an old exploded pose opens unchanged; the window opens "
               "with the selection outline off; Explode in one click; one click on a wheel picks its sub-assembly; a "
               "simulated drag tints >= 99 % of the piece's visible pixels mid-drag, the click keeps the move; Ctrl+Z / "
               "redo; task 0600: Drag in the view pressed in the window runs in the main view, never holds the mouse, any window "
               "button ends it (kept, one undo step), Esc puts back, press-and-drag on the piece in the view; Save + "
               "reopen = the same places; a merged sub-assembly moves whole (ui_test_xviews.py)",
               "ui_test_xviews.py", True),
    "sidelook": ("Real app: the side panel's look (task 0481a) – step bars, function rows, the open function's frame, "
                 "the app's fold rows: markers found and painted over, no marker colour left on the screen at 2560 and "
                 "1920 px; one function open at a time, its setting, Ctrl+click; the theme field set and put back; a "
                 "fold's state kept, its dashed line stops at its end; a lesson lights a folded step's row; a clicked "
                 "row; Show all of Blender; a side window untouched; the safe way back and its one console line; Lines "
                 "and shaded rows off / on (ui_test_side_look.py)", "ui_test_side_look.py", True),
    "partshow": ("Real app: a list row shows its parts (task 0476a) – each of the five looks changes the view only on the "
                 "row's parts and the label (Rest faded greys the rest), Edges only keeps the paint within dE 2 away "
                 "from the edges, the edges read on a RAL 6018 crane, the mill's guides fainter under the way covers, "
                 "the size fallbacks' label, a joint drawn through it, Esc / a selection / a render / another project "
                 "end it, a Cycles and an EEVEE picture the same with it, the Client view (ui_test_part_show.py)",
                 "ui_test_part_show.py", True),
    "jointarrows": ("Real app: the clicked joint's arrow in each of the 8 styles (task 0502) changes the view only at the "
                    "arrow and its label, the label reads the joint's name and value, Fainter draws it fainter behind "
                    "the column, the settings are kept in the settings file (ui_test_joint_arrows.py)",
                    "ui_test_joint_arrows.py", True),
    "colours": ("Real app: the app colour (task 0477a) – the theme's accent and the picked joint row in it at start and "
                "after Blue is picked; a magenta and a teal own colour give no false marker spot in the side panel; the "
                "boom joint's show tints >= 99 % of the boom's visible pixels, the other parts unchanged "
                "(ui_test_colours.py)", "ui_test_colours.py", True),
    "sea": ("Real app: the Sea's rows – Custom keeps the old drop-down, an ocean type shows 9 Simple rows (Hs, Tp up "
            "front) and 16 in the fold More, '(changed)' and Back to the type, the status row stays put (ui_test_sea.py)",
            "ui_test_sea.py", True),
    "highlight": ("Real app: the lesson highlight – six looks point at a button, a folded section and a part; "
                  "nothing left after clear (ui_test_highlight.py)", "ui_test_highlight.py", True),
    "start": ("Real app: Start here – the welcome of a new user (three starts, Later, never, Take the test tour), the "
              "Fresing menu in "
              "every workspace (ui_test_start.py)", "ui_test_start.py", True),
    "startupdate": ("Real app: Start here after an update – What's new once with the right functions and test models, "
                    "Make the tour makes only the new and changed sets, then nothing more shows (task 0583d: the "
                    "second half of the start test; ui_test_start_update.py)", "ui_test_start_update.py", True),
    "firstsetup": ("Real app: the first-start set-up – a settings folder without Blender's saved preferences: no "
                   "quick set-up, no splash, the set-up's window; Next clicked through every step (work ticks -> "
                   "workspace, the PC lines, a company's set-up file, the Learning hub started), Close, Set up again…, "
                   "Skip clicked; a company's skip, an update shows What's new, never in the Client view "
                   "(ui_test_first_setup.py)", "ui_test_first_setup.py", True),
    "settings": ("Real app: Fresing Settings – Fresing > Settings… opens one window, each tab clicked draws its page, "
                 "it stays open, opens again on the last tab, My usage… opens it on My usage, the Client view opens it; "
                 "a played animation with no input adds no time to My usage; a setting of each tab kept over a restart "
                 "with the app template, a damaged settings file gives the defaults and a note; Keys: a key changed by pressing "
                 "it works, a clash is refused, kept over the restart (ui_test_settings.py)",
                 "ui_test_settings.py", True),
    "uselooks": ("Real app: Use the new Fresing looks (task 0359) – a project made with the built-in looks, the test pack put "
                 "beside it: the window's list and its two Draft pictures from a background Blender on a copy, Esc = "
                 "Cancel changes nothing, Return = OK makes a backup and changes the group and the world, Ctrl+Z gives "
                 "the old looks back, not in the Client view (ui_test_use_new_looks.py)", "ui_test_use_new_looks.py", True),
    "forms": ("Real app: function windows – Make a crane… opens a window with only its form, stays open after a click in "
              "the main window, no second window, what was typed stays; a second function window beside it; Esc over "
              "one closes it; its size kept in the settings file and used again; Return saves a pose (undo step); a "
              "refused Save says why; the Client view refuses as before; another project closes them "
              "(ui_test_forms.py)", "ui_test_forms.py", True),
    "assetpicker": ("Real app: the asset picker (task 0508) – the Assets window opens on Environments, 360° photos, "
                    "Props and Materials as one window and draws on each tab; a Mine prop used at its real size with "
                    "fr_lib, Ctrl+Z / redo; a prop in mm named \"1000 × too big\" and made 1:1 only on the click; a 360° "
                    "photo used twice is packed once; offline, a library item not on this PC is refused with a plain "
                    "line, no dialog, no extra window, no Asset Browser; the strips start with the last used; Close; "
                    "preferences put back (ui_test_asset_picker.py)", "ui_test_asset_picker.py", True),
    "blendkit": ("Real app: Blendkit (task 0511) – before their add-on the Source list's line says Get… and opens "
                 "blendkit.com/get-blendkit; their pinned release (installed at test time from GitHub, never kept here) "
                 "is on: the line says Open, \"Blendkit (on this PC)\" lists made-up downloads with the licence from "
                 "their own metadata, the company switch hides the line, Open shows Blender's sidebar tab Blendkit and "
                 "Back to the Fresing window returns (ui_test_blendkit.py)", "ui_test_blendkit.py", True),
    "materials": ("Real app: the material picker – More materials… opens one Materials window with only its page, a "
                  "click on a name picks it and a second one uses it, the star and this project's list, Use for the "
                  "group and Ctrl+Z, the filters, Save as my material… with its picture from a background Blender, "
                  "From a Blender material…, the window follows the group, its draw under 20 ms, Close; task 0314: Adjust "
                  "sliders live (node FR adjust), the large picture made again, Open in the shader editor (Full "
                  "access only) "
                  "(ui_test_material_picker.py)", "ui_test_material_picker.py", True),
    "locations": ("Real app: Locations and Exports – two set-up files (company copied, department linked) and the "
                  "user's own folder: a logo and a rule set of each with its badge, the same name twice shown twice, a "
                  "company rule set used, saving asks where, Settings opens on Locations / Exports, a renamed newer "
                  "set-up updates with its change list, a dead server does not slow the start, Save to and also a "
                  "copy (ui_test_locations.py)", "ui_test_locations.py", True),
    "usage": ("Real app: the usage tracker – the favourites bar sorted at a start, a click on a favourite, a click counted "
              "with its panel, the question about an unused panel and Hide, My usage, Back as it came "
              "(ui_test_usage.py)", "ui_test_usage.py", True),
    "lock": ("Real app: the Client view's lock holds – Ctrl+Z after an import, every way back to an Outliner (menu, "
             "Shift+F9, a new window, another workspace, Ctrl+Space), the Set-up step through Ctrl+Z (ui_test_lock.py)",
             "ui_test_lock.py", True),
    "demokits": ("Real app: demo kits – the Make window's list, Add a demo kit…, a broken zip and an old kit refused, "
                 "Add / Remove off in the Client view, the list with no app demo, Make with the test kit in the "
                 "background, Open it, Remove (ui_test_demo_kits.py)", "ui_test_demo_kits.py", True),
    "clientkeys": ("Real app: the Client view – a part selected before, Ctrl+Z, a click, A, a part freed by a script: "
                   "nothing selected; X, Delete, Shift+X, Shift+Delete, Tab and Object > Delete delete nothing; Full "
                   "access: Delete works again (ui_test_client_keys.py)", "ui_test_client_keys.py", True),
    "keys": ("Real app: Blender's keys outside Full access – 27 keys pressed on a selected part change nothing, H / Alt+H "
             "still hide and show, F12 / Ctrl+F12 run the app's render, the right-click menu on a part (Return on its first entry, "
             "each entry), on empty space, in the Client view; Full access: Blender's menu and Delete (ui_test_keys.py)",
             "ui_test_keys.py", True),
    "move": ("Real app: G / R in the 3D view – on the fresh import the boom is locked in place: G moves nothing and the "
             "status bar says how to unlock it; the Unlock popup by the mouse (Esc / outside / × close it, Unlock moves at "
             "once) and Lock it again top left (5 s, a click, its button; UI scale 2); the right-click menu's Unlock so "
             "it can move; then G, X, 100, Enter, G "
             "with the mouse and R, Z, 30, Enter move and turn it and it stays; after Build the message, after Stop it "
             "moves again (ui_test_move.py)", "ui_test_move.py", True),
    "place": ("Real app: Place and Remove – the boom's lock opened, Place open shows the arrows and rings, a + step moves "
              "the boom and its joint and Ctrl+Z puts both back, Move with mouse X 100 Enter moves it 100 mm and it "
              "stays; Delete opens the Remove window (nothing gone yet), Remove takes the crane with its joints and "
              "cylinder, Ctrl+Z brings everything back; the Client view swallows Delete (ui_test_place.py)",
              "ui_test_place.py", True),
    "copy": ("Real app: Copy and Paste – Ctrl+C copies the crane, Ctrl+V pastes 'TEST.CRANE (2)' beside it with joints "
             "'Boom (2)', 'Trolley (2)' and its cylinder, selected and free, the Move / turn window opens and says what "
             "came along, the copy's boom moves by itself; Ctrl+Z takes the copy away in one step; the right-click "
             "menu; Paste here puts it on the clicked spot; the Client view makes no copy (ui_test_copy.py)",
             "ui_test_copy.py", True),
    "fromproject": ("Real app: Add model from project… – the winch with its wire rope and drum written as a project of "
                    "its own (a folder with an accent) is first in Recent projects, the window lists its model with its "
                    "part count, ticked; Beside what is there, Add: 'TEST.PATHS (2)' beside it with its own rope and drum, "
                    "selected and free, nothing of the other project left; Move / turn opens; Ctrl+Z takes it away in "
                    "one step; the Client view refuses (ui_test_from_project.py)", "ui_test_from_project.py", True),
    "lesson": ("Real app: lessons – Fresing > Learn…, Build it yourself on the crane by clicking where the highlight "
               "points and Do it for me, a step done another way, Show me from the learning list at its step, Back, "
               "saved half-way and going on, nothing left after Stop (ui_test_lesson.py)", "ui_test_lesson.py", True),
    "lessoni": ("Real app: lessons, the independent tester's run – Ctrl+Z and redo after Build, the side panel closed and "
                "on another tab, Blender's column shown and hidden, another project opened, saved half-way, the Client "
                "view, both lessons to the end with Play on (ui_test_lesson_independent.py)",
                "ui_test_lesson_independent.py", True),
    "lessonb": ("Real app: the Learn window's Basics chapter (task 0304) – Basics first, How the app works to the end with "
                "Got it and a workspace switched another way, Move the view done by a real middle-mouse drag, Shift-drag, "
                "the wheel, Numpad 1 and Numpad ., Move and place with Show me to the end (ui_test_lesson_basics.py)",
                "ui_test_lesson_basics.py", True),
    "menus": ("Real app: shorter top-bar menus and Blender's side-panel tabs hidden – File / Render / Window / Help drawn "
              "quiet, Help's sub-menu Blender, the Item tab gone with a part selected, another add-on's tab kept, Full "
              "access and back, the Client view's File menu and greyed key settings (ui_test_menus.py)",
              "ui_test_menus.py", True),
    "applayout": ("Real app: started without the app's layout (as Blender's crash box's Restart does) from a made-up "
                  "install folder – the left panel's line, Open Fresing Render's command with --app-template, New "
                  "project opens the Fresing start (ui_test_app_layout.py)", "ui_test_app_layout.py", True),
    "quiet": ("Real app: a quiet window – the 3D view header, tool header, top bar, splash and File > New / Ctrl+N "
              "without Blender's editing parts; Fresing > Show all of Blender / Back, Full access, the Client view, "
              "Edit Mode, a dummy add-on's items kept, projects open quiet, header width measured (ui_test_quiet.py)",
              "ui_test_quiet.py", True),
    "backups": ("Real app: automatic backups – the timer makes one after a change, the project keeps its path, unsaved "
                "mark and undo, the save handlers keep out, none when idle, in the Client view or during a clash check, "
                "Restore, the start question for a saved and an unsaved project (ui_test_backups.py)",
                "ui_test_backups.py", True),
    "setup": ("Real app: the Set-up window – opens with its tab, Next / Back, a click in the main window, save and "
              "open, close (ui_test_setup.py)", "ui_test_setup.py", True),
    "left": ("Real app: two panels – the left panel at a readable width without Blender's tools, its order, fold to the "
             "strip and back, Full access and back, the Client view, scrolling, an old project saved narrow; Make's "
             "output windows open, stay open on a click elsewhere, no second one, close; the Learning hub switch "
             "(ui_test_left.py)", "ui_test_left.py", True),
}


def run(cmd, env, log_path, timeout):
    """Run cmd, write all output to log_path (and echo it). Returns (exit code or None, seconds, text)."""
    t0 = time.time()
    out: list[str] = []
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace", start_new_session=True)

        def pump():
            for line in proc.stdout:
                log.write(line)
                log.flush()
                out.append(line)
                sys.stdout.write(line)
                sys.stdout.flush()

        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)    # Blender and xvfb (a render queue has its own session)
            except ProcessLookupError:
                pass
            proc.wait()
            code = None
        reader.join(timeout=30)
        if code is None:
            log.write(f"\n*** stopped after {timeout / 60:.0f} minutes ***\n")
    return code, time.time() - t0, "".join(out)


def install(blender: str, wheels: str, user_res: str, work: str) -> str:
    """Build the Linux zip, install + enable it in a fresh settings folder, copy the app template."""
    env = dict(os.environ, BLENDER_USER_RESOURCES=user_res)
    zip_path = test_install_linux.build_linux_zip(wheels, os.path.join(work, "build"), blender=blender)
    subprocess.check_call([blender, "--factory-startup", "--command", "extension", "install-file",
                           "-r", "user_default", "-e", zip_path], env=env, timeout=600)
    dst = os.path.join(user_res, "scripts", "startup", "bl_app_templates_user", "fresing_render")
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "app_template", "fresing_render"), dst,
                    ignore=shutil.ignore_patterns("__pycache__"))
    return zip_path


def fake_install(blender: str, folder: str) -> str:
    """Task 0563: a made-up Install.bat folder (``installed.txt`` beside Blender's folder) whose Blender is this one –
    its program linked (or copied) in, everything else beside it linked – so ``bpy.app.binary_path`` lies inside."""
    src = os.path.dirname(os.path.abspath(blender))
    bdir = os.path.join(folder, "blender-dir")
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(folder, "installed.txt"), "w", encoding="utf-8") as fh:
        fh.write("ci\n")
    for name in os.listdir(src):
        dst = os.path.join(bdir, name)
        if os.path.lexists(dst):
            continue
        if os.path.join(src, name) == os.path.abspath(blender):
            try:
                os.link(blender, dst)
            except OSError:
                shutil.copy2(blender, dst)
        else:
            os.symlink(os.path.join(src, name), dst)
    return os.path.join(bdir, os.path.basename(blender))


def judge(key: str, code, text: str, timeout_min: float, quick: bool = False, minimum: int | None = None):
    """Verdict of one test from its exit code (None = stopped at the timeout) and its output.

    Returns (passed, detail, failure lines)."""
    lines = text.splitlines()
    fails = [ln.strip() for ln in lines if re.match(r"^(\[UITEST\] )?FAIL ", ln.strip()) or "ERROR in" in ln]
    m = None
    for m in RESULT_RE.finditer(text):
        pass
    # Python errors outside the test steps (a panel that fails to draw, a handler, an operator)
    # do not show up as a failed check: count them separately.
    stray = [i for i, ln in enumerate(lines) if "Traceback (most recent call last)" in ln and "ERROR in" not in ln]
    if key == "blendkit":             # their add-on's own tracebacks (its helper program is not running here) are theirs
        stray = [i for i in stray if "fresing_render" in "\n".join(lines[i:i + 80])
                 or "blenderkit/" not in "\n".join(lines[i:i + 80])]
    if minimum is None:                           # task 0583a: a piece of the PC check / tour – every line of the piece
        minimum = (MIN_CHECKS_QUICK if quick else {}).get(key, MIN_CHECKS[key])
    if code is None:
        verdict, detail = False, f"did not finish within {timeout_min:.0f} minutes"
    elif m is None:
        verdict, detail = False, f"no RESULT line (Blender exit code {code}): it stopped half-way"
    else:
        passed, total = int(m.group(1)), int(m.group(2))
        verdict = passed == total and total >= minimum
        detail = f"{passed}/{total} passed"
        if total < minimum:
            detail += f", but at least {minimum} checks expected"
    if stray:
        verdict = False
        i = stray[0]
        err = next((ln.strip() for ln in lines[i + 1:i + 40] if re.match(r"^\w*(Error|Exception)\b", ln.strip())), "")
        detail += f"; {len(stray)} Python error(s) outside the test steps"
        fails.append(f"Python error: {err or lines[i].strip()} (see blender_output.log)")
    return verdict, detail, fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", required=True)
    ap.add_argument("--wheels", required=True, help="folder with the Linux OpenCascade wheels")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=",".join(TESTS), help="tests to run, comma-separated (default: all)")
    ap.add_argument("--timeout-min", type=float, default=15, help="per test (they take 1-7 minutes)")
    ap.add_argument("--pcc", default="", help="task 0583a: pieces of the PC check / Heavy / test tour as JSON "
                    "[{\"pcc\": \"full\"|\"heavy\"|\"tour\", \"ids\": [line ids], \"with\": [lines they need], "
                    "\"sets\": [tour sets]}] (tools/ci_layout.py), each run like its whole test with only those lines")
    args = ap.parse_args(argv)

    blender = os.path.abspath(args.blender)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="fr_ci_")
    user_res = os.path.join(work, "blender_user")
    print("== installing the extension and the app template into", user_res, flush=True)
    t0 = time.time()
    install(blender, os.path.abspath(args.wheels), user_res, work)
    print(f"== installed in {time.time() - t0:.0f} s", flush=True)

    base_env = dict(os.environ, BLENDER_USER_RESOURCES=user_res, PYTHONUNBUFFERED="1",
                    TOOLBOX_HOME=os.path.join(work, "Toolbox é"))   # task 0217: never the runner's own home folder
    rows = []
    keys = [k.strip() for k in args.only.split(",") if k.strip()]
    pieces = {}                                      # task 0583a: "pccheck#3" -> {"pcc", "ids", "with", "sets"}
    for n, piece in enumerate(json.loads(args.pcc) if args.pcc else [], 1):
        base = {"full": "pccheck", "heavy": "pccheckheavy", "tour": "tour"}[piece["pcc"]]
        pieces[f"{base}#{n}"] = piece
        keys.append(f"{base}#{n}")
    secs_of = {}                                     # task 0583a: seconds per test, for ci_status.py --record
    for key in keys:
        piece = pieces.get(key)
        key, part = (key.split("#")[0], key) if piece else (key, key)
        run_ids = list(piece["ids"]) + list(piece.get("with", [])) if piece else []
        title, script, gui = TESTS[key]
        if piece:
            title = f"{title.split(',')[0].split(' (')[0]} – piece {part.split('#')[1]}: {len(piece['ids'])} lines"
        folder = os.path.join(out, part)
        os.makedirs(folder, exist_ok=True)
        env = dict(base_env, UITEST_OUT=folder)
        # task 0515: the PC's one render queue lives in the settings folder – each test gets an empty one of its own
        # (the tests before it in the same job would otherwise leave their jobs in its list)
        env["FRESING_QUEUE_STORE"] = os.path.join(folder, "pc_queue", "queue.json")
        if key == "workspaces2":                     # task 0294: a real new user – not chosen means Essentials
            env["FRESING_WORKSPACE_START"] = ""
        if key in ("start", "startupdate"):          # task 0199: the welcome shows although events are simulated
            env.update(FRESING_WELCOME_TEST="1")
            # task 0583d: both begin as a new user – the start file a test before them in the job left is taken away
            # (the update half ran after "start" and found its file: What's new instead of the first-start set-up)
            try:
                os.remove(os.path.join(user_res, "config", "fresing_start.json"))
            except OSError:
                pass
        if key == "firstsetup":                      # task 0276: a new settings folder of its own – no Blender
            first = os.path.join(work, "first setup é")         # preferences, no start file –, the PC lines shortened
            shutil.rmtree(first, ignore_errors=True)
            shutil.copytree(user_res, first, symlinks=True)
            config = os.path.join(first, "config")
            # task 0521: a new user has none of the app's own files either – the tests before it in the same job left
            # their settings file (a workspace chosen) and the start file; and a Documents folder of its own: "start"
            # makes this version's whole Learning hub in the shared one, and the set-up then found it made
            for name in ["userpref.blend"] + [n for n in os.listdir(config) if n.startswith("fresing_")
                                              and n.endswith(".json")] if os.path.isdir(config) else []:
                try:
                    os.remove(os.path.join(config, name))
                except OSError:
                    pass
            home = os.path.join(work, "first setup home é")
            shutil.rmtree(home, ignore_errors=True)
            os.makedirs(os.path.join(home, "Documents"), exist_ok=True)
            env.update(FRESING_WELCOME_TEST="1", BLENDER_USER_RESOURCES=first, HOME=home,
                       FRESING_SETUP_PROBE_LINES="app.start,gpu.device")
        if key == "backups":                         # task 0246: backups and the start question with simulated events
            env.update(FRESING_BACKUP_TEST="1")
        if key in ("usage", "settings"):             # task 0181 / 0271: the usage tracker counts although events are simulated
            env.update(FRESING_USAGE_TEST="1")
        if key == "rulesets":                        # its own rule-set library; folds open so it can click in them
            env.update(FRESING_RULE_SETS_DIR=os.path.join(folder, "library", "Rule sets"), FRESING_UI_OPEN_FOLDS="1")
        script_path = os.path.join(ROOT, "tools", script)
        if gui == "pccheck":                         # as the Tools-folder shortcut starts it (screen: for EEVEE)
            launcher = os.path.join(user_res, "extensions", "user_default", "fresing_render", "pccheck", "launcher.py")
            env.update(FRESING_PCCHECK_DIR=os.path.join(folder, "history"), FRESING_PCCHECK_NO_OPEN="1")
            cmd = ["xvfb-run", "-a", "-s", SCREEN, blender, "--background", "--online-mode", "--python-exit-code", "1",
                   "--python", launcher, "--", folder, {"pccheckheavy": "heavy", "tour": "tour"}.get(key, "full")]
            if key == "pccheckheavy":
                env["FRESING_PCCHECK_HEAVY_SMALL"] = "1"
            if piece:                                  # task 0583a: only this piece's lines (and the tour sets they use)
                env["FRESING_PCCHECK_ONLY"] = ",".join(run_ids)
                if piece.get("sets"):
                    env["FRESING_TOUR_SETS"] = ",".join(piece["sets"])
        elif gui is None:                            # a driver of its own (own settings folder and screen)
            cmd = [sys.executable, script_path, "--gui", "--blender", blender, "--wheels", os.path.abspath(args.wheels),
                   "--out", folder, "--timeout-min", str(args.timeout_min)]
        elif key == "applayout":                    # task 0563: the app's own Blender started without its template
            fake = fake_install(blender, os.path.join(work, "FresingRender é"))
            env["FRESING_APP_LAYOUT_DRY"] = "1"
            cmd = ["xvfb-run", "-a", "-s", SCREEN, fake, "--enable-event-simulate", "--python-exit-code", "1",
                   "--python", script_path]
        elif gui:
            # --python-exit-code: an error while loading the script closes Blender instead of
            # leaving it open with nothing to drive it until the timeout
            screen, window = SCREENS.get(key, (SCREEN, []))
            cmd = ["xvfb-run", "-a", "-s", screen, blender, *window, "--app-template", "fresing_render",
                   "--enable-event-simulate", "--python-exit-code", "1", "--python", script_path]
        else:
            pdir = os.path.join(work, "pad test", "Mijn Projecten é ü", "Klant O'Brien – 2026")
            os.makedirs(pdir, exist_ok=True)
            for src, name in (("test_crane_a.step", "Kraan ontwerp – rev A é.step"),
                              ("test_crane_b.step", "Kraan ontwerp – rev B é.step")):
                shutil.copy2(os.path.join(ROOT, "tests", "data", src), os.path.join(pdir, name))
            env["PATHS_TEST_DIR"] = pdir
            cmd = [blender, "--background", "--python-exit-code", "1", "--python", script_path]
        print(f"\n== {title}", flush=True)
        crash_files = [os.path.join(tempfile.gettempdir(), n) for n in ("blender.crash.txt",)]
        for cf in crash_files:
            if os.path.isfile(cf):
                os.remove(cf)
        minutes = args.timeout_min if piece else max(args.timeout_min, LONG_MIN.get(key, 0))
        code, secs, text = run(cmd, env, os.path.join(folder, "blender_output.log"), minutes * 60)
        if code not in (0, 1):                       # Blender itself stopped (139 = it crashed): show where
            import glob
            for cf in sorted(set(crash_files + glob.glob(os.path.join(tempfile.gettempdir(), "*.crash.txt")))):
                if os.path.isfile(cf):
                    with open(cf, encoding="utf-8", errors="replace") as fh:
                        print(f"-- Blender's crash file {cf} (exit code {code}):\n" + fh.read()[:6000], flush=True)
        verdict, detail, fails = judge(key, code, text, minutes, bool(os.environ.get("UITEST_QUICK")),
                                       len(run_ids) if piece else None)
        if not piece:
            secs_of[key] = round(secs, 1)
        if gui == "pccheck":                         # skips only for "no graphics card", every line there
            import ci_check_pccheck
            block = os.path.join(folder, "history", "last_run.txt")
            text_block = open(block, encoding="utf-8").read() if os.path.isfile(block) else ""
            want = len(run_ids) if piece else {"pccheckheavy": ci_check_pccheck.MIN_LINES_HEAVY,
                                               "tour": ci_check_pccheck.MIN_LINES_TOUR}.get(key, ci_check_pccheck.MIN_LINES_FULL)
            _rows, problems = ci_check_pccheck.judge(text_block, want)
            ci_check_pccheck.print_line_secs(_rows, "linux")
            if problems:
                verdict = False
                detail += "; " + "; ".join(problems[:3])
                fails += problems
        rows.append((title, verdict, detail, secs, fails))
        print(f"== {title}: {'PASS' if verdict else 'FAIL'} - {detail} ({secs:.0f} s)", flush=True)

    if secs_of:                                      # task 0583a: read by ci_status.py --record
        print("REALAPP_SECS " + json.dumps(secs_of, sort_keys=True), flush=True)
    lines = ["### Real app (Linux, virtual screen)", "", "| Test | Result | Time |", "| --- | --- | --- |"]
    for title, ok, detail, secs, _ in rows:
        lines.append(f"| {title} | {'✅' if ok else '❌'} {detail} | {secs / 60:.1f} min |")
    for title, ok, detail, secs, fails in rows:
        if fails:
            lines += ["", f"**{title}** - failing checks:", ""] + [f"- `{f[:200]}`" for f in fails[:30]]
    summary = "\n".join(lines) + "\n"
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(summary + "\n")
    print("\n" + summary)
    for title, ok, detail, _, fails in rows:
        if not ok:
            print(f"::error title={title}::{detail}" + (f" - first failure: {fails[0][:200]}" if fails else ""))
    shutil.rmtree(work, ignore_errors=True)
    return 0 if rows and all(r[1] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
