"""The functions of the family "animation" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

fn(id="animation.people", order=1480, task_ws=('animator', 'video'), title="People walk, carry and meet", family="animation", panel="FRESING_PT_people",
   button="fresing.person_add", guide="people", tour=("people",), pccheck=("people.walk",), since="0.2.128",
   changed="0.2.344")
fn(id="animation.weather_change", order=1580, task_ws=('animator', 'video'), short="Change weather", title="Change the weather at the playhead",
   family="animation", panel="FRESING_PT_weather", button="fresing.weather_change", guide="weather-change",
   tour=("wx_thunder",), pccheck=("weather.thunderstorm",), lesson="weather:4", since="0.2.228",
   changed="0.2.330", workspaces=("offshore", "education"))     # task 0452: overlapping changes are named

# ----- 6 Animation -----
fn(id="animation.add", order=2140, task_ws=('essentials', 'animator', 'builder', 'video'), title="Animation", family="animation", panel="FRESING_PT_animation", button="fresing.anim_add",
   guide="animation", tour=("joint",), lesson="crane:9", since="0.2.10")
fn(id="animation.joint_step", order=2150, task_ws=('essentials', 'animator', 'builder', 'video'), title="Move joint step", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="animation", tour=("joint",), lesson="crane:10", since="0.2.10")
fn(id="animation.build", order=2160, task_ws=('essentials', 'sales', 'animator', 'reviewer', 'builder', 'video'), title="Build & play", family="animation", panel="FRESING_PT_left_quick",
   button="fresing.anim_build", guide="animation", tour=("joint",), pccheck=("animation.user_keys",), lesson="crane:11",
   since="0.2.10", changed="0.2.315")     # task 0278: only on the left panel; tasks 0330, 0387: keep the user's own keys
fn(id="animation.graph_keys", order=2170, short="Edit keys", title="Edit keys in the Graph Editor (Full access)",
   family="animation", panel="FRESING_PT_animation", button="fresing.anim_graph", guide="own-keys",
   pccheck=("animation.user_keys", "animation.edits_kept"), since="0.2.284", changed="0.2.315")     # task 0387 (0380 row 17); 0422
fn(id="animation.starts_with", order=2180, short="Starts / Lasts", title="Steps that start together and last to the end",
   family="animation", panel="FRESING_PT_animation", prop="start_rule", guide="steps-together", tour=("ride_whole", "film"),
   pccheck=("animation.together",), lesson="film:8", since="0.2.375", changed="0.2.684")     # task 0480b (study 0480 pick A)
fn(id="animation.real_speed", order=2185, short="Real speed", title="Steps as fast as the real machine", family="animation",
   panel="FRESING_PT_joints", button="fresing.usual_speed", guide="real-speed", tour=("real_speed",),
   pccheck=("animation.real_speed",), lesson="crane:17", since="0.2.684")     # task 0856e
fn(id="animation.bars", order=2190, short="Step bars", title="Steps on the time line", family="animation",
   panel="FRESING_PT_animation", prop="anim_bars", guide="steps-on-the-time-line", tour=("step_bars",),
   pccheck=("anim.bars",), since="0.2.401")     # task 0480d (study 0480 picks D + E)
fn(id="animation.key_bars", order=2195, task_ws=('animator', 'video'), short="Time line keys",
   title="Poses, cameras and views as keys on the time line", family="animation", panel="FRESING_PT_animation",
   prop="bars_view", guide="keys-on-the-time-line", tour=("key_bars",), pccheck=("anim.key_bars",), since="0.2.660")     # task 0856c
fn(id="animation.add_list", order=2197, task_ws=('essentials', 'animator', 'builder', 'video'), short="Add to film",
   title="Poses, cameras and views on the time line with one click", family="animation", panel="FRESING_PT_add_list",
   button="fresing.key_add", guide="add-to-the-animation", tour=("add_list",), pccheck=("anim.add_list",),
   lesson="crane:12", since="0.2.671")     # task 0856b
fn(id="animation.add_drag", order=2196, task_ws=('animator', 'builder', 'video'), short="Drag to film",
   title="Drag a pose, a camera or a view from the list onto the time line", family="animation", panel="FRESING_PT_add_list",
   button="fresing.key_add", guide="drag-onto-the-time-line", tour=("add_drag",), pccheck=("anim.add_drag",),
   since="0.2.688")     # task 0856d
fn(id="animation.more_rows", order=2199, task_ws=('animator', 'builder', 'video'), short="More rows",
   title="A higher time line with a row for everything in the film", family="animation", panel="FRESING_PT_animation",
   button="fresing.more_rows", guide="more-rows", tour=("add_drag",), pccheck=("anim.more_rows",), since="0.2.692")     # task 0856f
fn(id="animation.add_scenes", order=2198, task_ws=('animator', 'builder', 'video'), short="Scenes to film",
   title="Saved scenes, visibility sets, labels, cards and music on the time line", family="animation",
   panel="FRESING_PT_add_list", button="fresing.key_add", guide="scenes-and-music-on-the-time-line", tour=("film_things",),
   pccheck=("anim.film_things",), since="0.2.681")     # task 0856g
fn(id="animation.motor", order=2200, task_ws=('animator', 'builder', 'video'), title="Run motor step", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="run-motor", pccheck=("couplings.motor",), lesson="lay:6", since="0.2.18")
fn(id="animation.camera_path", order=2210, task_ws=('animator', 'video'), short="Camera path", title="Camera rides along, flies a path, watches a part", family="animation",
   panel="FRESING_PT_animation", button="fresing.path_add_view", guide="camera-path", tour=("camera", "basics_flight"),
   pccheck=("camera.path",), lesson="basics_animate:4", since="0.2.62")
fn(id="animation.camera_moves", order=2215, task_ws=("animator", "video", "sales"), short="Camera moves",
   title="Ready-made camera moves that fit the machine: Orbit, Loop, Push in, Fly-over, Follow, Focus pull; shake", family="animation",
   panel="FRESING_PT_animation", button="fresing.camera_ready_made", guide="camera-moves", tour=("camera_moves", "camera_more_moves"),
   pccheck=("camera.moves", "camera.more_moves"), since="0.2.664", changed="0.2.695")
fn(id="animation.camera_shake", order=2217, task_ws=("animator", "video"), short="Camera shake",
   title="Shake on any camera step: hand-held, walking, vehicle, on deck", family="animation",
   panel="FRESING_PT_animation", prop="cam_shake", guide="camera-shake", tour=("camera_more_moves",),
   pccheck=("camera.more_moves",), since="0.2.695")
fn(id="animation.camera_curve", order=2220, short="Camera curve", title="Edit the camera path as a curve", family="animation",
   panel="FRESING_PT_animation", button="fresing.path_edit", guide="camera-curve", tour=("camera_curve",),
   pccheck=("camera.curve",), since="0.2.388", changed="0.2.668")
fn(id="animation.fade", order=2230, task_ws=('animator', 'video'), short="Fade", title="Fade out and fade in", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="fade", tour=("fade",), pccheck=("motion.fade",), since="0.2.59")
fn(id="animation.carried", order=2235, task_ws=('animator', 'video'), short="Fill and Empty",
   title="The steps Fill and Empty: material comes into a bed, a bucket or a tank, or goes out of it", family="animation",
   panel="FRESING_PT_animation", button="fresing.block_add", guide="carries-material-steps", tour=("carried",),
   pccheck=("motion.carried",), since="next")
fn(id="animation.trails", order=2240, task_ws=('animator', 'video'), title="Trail lines", family="animation", panel="FRESING_PT_trails",
   button="fresing.trail_add", guide="trails", tour=("fade",), pccheck=("motion.fade",), since="0.2.59")
fn(id="animation.sequence", order=2250, task_ws=('animator', 'video'), short="Assembly order", title="Assembly sequence", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="sequence", tour=("sequence", "sequenceframe"),
   pccheck=("animation.sequence", "animation.sequence_frame"), since="0.2.79",
   workspaces=("offshore", "product", "education"),
   manual_estimate=("part", 30, "key each part's way out and its timing"))
fn(id="animation.back_to_cad", order=2260, task_ws=('animator', 'video'), title="Back to CAD step", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="back-to-cad", tour=("backtocad",), pccheck=("animation.back_to_cad",),
   since="0.2.102")
# task 0480f: an exploded view played by a step (P1); a saved scene / the turntable show one at a %; a sequence ends in one
fn(id="animation.xview_step", order=2270, task_ws=('animator', 'video'), short="Play a view", title="Play an exploded view (Explode to view step)",
   family="animation", panel="FRESING_PT_animation", prop="xview", guide="play-exploded-view", tour=("play_view",),
   pccheck=("anim.xview", "motion.apart_on_the_way"), since="0.2.392", changed="0.2.735",
   workspaces=("offshore", "product", "education"))
# task 0480e: ready-made groups of steps in the + (0480 pick B)
fn(id="animation.ready_made", order=2280, task_ws=('animator', 'video'), short="Ready-made steps", title="Ready-made steps: take apart, explode, turn around, fly "
   "through the cameras in one click", family="animation", panel="FRESING_PT_animation", button="fresing.anim_ready",
   guide="ready-made-steps", tour=("ready_made",), pccheck=("anim.presets",), since="0.2.444",
   manual_estimate=("use", 90, "add the steps one by one and set their kinds, targets and times"))
fn(id="animation.weather_step", order=2290, task_ws=('animator', 'video'), title="Weather & time step", family="animation", panel="FRESING_PT_animation",
   prop="wx_preset", guide="weather", tour=("weather_step",), pccheck=("weather.step",), since="0.2.88")
fn(id="animation.vessel_step", order=2300, task_ws=('animator', 'video'), title="Vessel at work step", family="animation", panel="FRESING_PT_animation",
   prop="vw_mode", guide="vessel-work-step", tour=("vessel_work",), since="0.2.127")
fn(id="animation.screen_step", order=2305, task_ws=('animator', 'video'), short="Screen step", title="Screen step: play, pause, go on, standby or switch off a screen", family="animation",
   panel="FRESING_PT_animation", button="fresing.block_add", guide="screen-step", tour=("screen_step",),
   pccheck=("scene.screen_step",), since="0.2.526", workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 300, "key a screen's video to play, hold and go off at the right moments"))   # task 0579d
fn(id="animation.lead_motion_step", order=2360, task_ws=('sales', 'animator', 'video'), short="Lead motion step", title="Lead motion step", family="animation",
   panel="FRESING_PT_animation", prop="lead", guide="lead-motion-step", tour=("lead_motions",),
   pccheck=("motion.lead_motion",), lesson="winch:12", since="0.2.236", changed="0.2.597", workspaces=_WORK + ("lifting",))
fn(id="animation.there_and_back", order=2362, task_ws=('sales', 'animator', 'video'), short="And back again", title="And back again: the film's lead motions back in one click",
   family="animation", panel="FRESING_PT_animation", button="fresing.lead_and_back", guide="there-and-back",
   tour=("there_and_back",), pccheck=("motion.there_and_back",), since="0.2.649", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "add every step again the other way round and type its percentages"))   # task 0852e
fn(id="animation.clash", order=2430, task_ws=('reviewer', 'builder', "animator", "video"), title="Clash check", family="animation", panel="FRESING_PT_clash",
   button="fresing.clash_check", guide="clash", tour=("clash",), pccheck=("animation.clash", "animation.clash_helpers"),
   lesson="ws_reviewer:2", since="0.2.53", changed="0.2.331",
   manual_estimate=("use", 1200, "play the animation slowly and look for parts that run into each other"))
fn(id="animation.film_check", order=2435, title="Clashes seen before the render", family="animation", panel="FRESING_PT_animation",
   button="fresing.film_check_look", guide="clash-before-render", tour=("film_check",),
   pccheck=("animation.film_check",), short="Clashes first", since="0.2.680")
fn(id="animation.clash_hoses", order=2440, title="Clash check: every hose", family="animation", panel="FRESING_PT_clash",
   prop="check_hoses", text="Check hoses", guide="clash-hoses", tour=("hose_clash",), pccheck=("motion.hose_clash",),
   since="0.2.374")
fn(id="animation.clash_model", order=2450, title="Clash check: overlaps in the model itself", family="animation",
   panel="FRESING_PT_clash", prop="model_overlaps", guide="clash-model", pccheck=("animation.clash_model",),
   since="0.2.285", changed="0.2.301")
fn(id="animation.product_video", order=2460, task_ws=('sales', 'animator', 'video'), short="Product video", title="One-click product video", family="animation", panel="FRESING_PT_animation",
   fold="fr_product_video", button="fresing.product_video", guide="product-video", tour=("productvideo",),
   pccheck=("animation.product_video",), since="0.2.81", changed="0.2.546",     # task 0566: a Time test; 0698: framing
   manual_estimate=("use", 3600, "shots, cameras, titles and cuts in a video editor"))
# task 0513 (user tests V1, V2, V3): a quick look of the motion, a piece of the film, the time before every Make
fn(id="animation.quick_look", order=2510, task_ws=('sales', 'animator', 'video'), short="Quick look", title="Quick look: the 3D view's drawing of the film as an MP4, with Cancel",
   family="animation", panel="FRESING_PT_make_anim", button="fresing.make_quick_look", guide="quick-look",
   tour=("quicklook",), pccheck=("video.quick_look",), since="0.2.371", changed="0.2.649")
fn(id="animation.piece", order=2520, task_ws=('sales', 'animator', 'video'), short="Only a piece", title="Only a piece of the film: From – to in seconds",
   family="animation", panel="FRESING_PT_make_anim", prop="piece_on", guide="film-piece", tour=("quicklook",),
   since="0.2.371", changed="0.2.546")                    # task 0698: keeps the film's Time test
fn(id="animation.email_clip", order=2540, task_ws=('sales', 'quick', 'animator', 'video'), short="E-mail clip", title="Short clip for e-mail: 5 s, the whole model, your title and logo",
   family="animation", panel="FRESING_PT_make_anim", button="fresing.email_clip", guide="email-clip", tour=("emailclip",),
   pccheck=("video.email_clip",), since="0.2.384", changed="0.2.546")     # task 0698: Half size (480 x 270)
