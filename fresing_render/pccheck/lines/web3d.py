"""PC-check lines: the web 3D model.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import re
import time

from ..checks import (CRANE_A, DATA, F, line, MILL, SEA_CABLE, SPOOL, WELDMENT, _check, _mill_scene,  # noqa: F401
                      _ob, _tandem_beam)


def _web_page(path: str, browser: str, query: str, seconds: float = 90.0) -> dict:
    """Task 0430 (0414 point 22a, 0062's follow-up): a web 3D page opened in this PC's Edge or Chrome without a window
    (``web3d_env.read_page``, which itself opens a page still loading once more with a longer clock). Strict: a browser
    that gives no answer, a page without WebGL, a page with an error or still loading fails the line with a plain
    reason – they were "not counted" and the line passed. Only a PC without Edge or Chrome skips the page (the
    caller says so)."""
    from ...core import web3d_env as env
    name = os.path.basename(browser)
    try:
        got = env.read_page(path, browser, query, seconds=seconds)
    except RuntimeError as exc:
        raise RuntimeError(f"{name} without a window gave no answer: {exc}") from None
    state = got["state"]
    _check(not (state.startswith("error") and re.search(r"webgl|context|swiftshader", state, re.I)),
           f"{name} without a window has no WebGL for the page ({state[:80]}): the page could not be checked")
    _check(not state.startswith("error"), f"the page reports an error: {state}")
    _check(state != "loading", "the page was still loading after a second, longer opening")
    return got


@line("web3d.export", "Web 3D model: export with baked looks", "0.2.77",
      what="The test mill saved as a web 3D model (.glb, Texture size 1024, compressed as a big model is) and its "
           "one-file page; the file is read back, checked against the glTF rules (part names hidden) and opened by "
           "Blender's own glTF importer. The page's player (task 0134) is opened in Edge or Chrome without a window: "
           "its settings menu, keys help and link, Space pauses a page with motion, and it says it draws without the "
           "graphics card. Task 0135: the part tools on the mill's page – a click picks a part and shows its card, "
           "two clicks measure, Fade the rest works, and the file carries the faces for measuring. Task 0218: "
           "six slices cut every part together and are deleted again. Task 0336: the Turntable camera (the app's) "
           "stays off the page's saved views, the import's own camera is on it", order=1320)
def web3d_export(ctx):
    from ...blender import build, cameras, web3d
    from ...core import web3d as core
    from ...core import web3d_env as env
    scene = ctx.fresh(MILL)
    shown = len([p for p in build.iter_parts(scene) if p.visible_get()])
    tt = cameras.turntable_camera(scene, 30.0, 20.0)       # task 0336: an app-made camera starts unticked
    own = [ob.name for ob in web3d.all_cameras(scene) if ob != tt]
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Test mill web 3D.glb"), size=1024, compress=True, light="LIVE")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    info = core.summary(data)
    _check(info["parts"] == shown, f"{info['parts']} parts in the file, {shown} shown")
    _check(info["textures"] >= 1, "no look was baked into a picture")
    _check(len(data) < 5_000_000, f"the file is {len(data) / 1e6:.1f} MB (at most 5 MB for the test mill)")
    _check(all(n.startswith(("Model", "Part ")) for n in info["names"]), "a part name is in the file")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    _check("FRTHREE" in page and 'id="fr-glb"' in page and "fr-menu" in page,
           "the page has no player or no model inside")
    got_views = [v["name"] for v in env.page_settings(page).get("views", [])]
    _check(tt.name not in got_views and got_views == own and own,
           f"the page's saved views are {got_views}: wanted {own} without the Turntable camera")
    _check(info["compressed"] and "MeshoptDecoder" in page, "the file was not compressed (meshopt)")
    lib = web3d.meshopt_native()
    _check(lib is not None, "Blender's meshopt library was not found: big files are packed less tightly "
                            f"(looked in {web3d.meshopt_paths()[:2]})")
    got = _gltf_triangles(out["path"])                  # Blender's glTF importer reads the compressed file
    _check(got == info["triangles"], f"Blender read {got} triangles back, the file has {info['triangles']}")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("file", len(data) / 1e6, "MB")
    return (f"{out['text']}; {len(got_views)} saved views (Turntable camera left out); read back by Blender's glTF "
            f"importer; {_player_check(out['html'], ctx)}")


@line("web3d.units", "Web 3D model: the page in the project's Units for outputs", "0.2.509",
      what="Task 0536i: the test mill with a label holding live numbers ({load} t, {radius} m), its Units for outputs "
           "set to Imperial: the page carries the choice (feet, inches, pounds) for its measure tool and unit button, "
           "the label's card reads its numbers in pounds and feet, and the model in the page is the same as in "
           "Metric apart from that card – the page's data stays in metres", order=1325)
def web3d_units(ctx):
    from ...blender import build, callouts, units_choice, web3d
    from ...core import units as U
    from ...core import web3d_env as env
    scene = ctx.fresh(MILL)
    part = sorted(build.iter_parts(scene), key=lambda o: o.name)[0]
    c = callouts.add(scene, part, part.matrix_world.translation, text="Load {load} t\nRadius {radius} m")
    keep = callouts.live_values
    callouts.live_values = lambda sc, p: {"load": 12.5, "radius": 2.0} if p == part else keep(sc, p)
    try:
        pages = {}
        for name, choice in (("metric", U.Choice(U.METRIC, decimal=".")), ("imperial", U.Choice(U.IMPERIAL, decimal="."))):
            units_choice.set_output(choice)
            out = web3d.export(scene, os.path.join(ctx.work, "web3d", f"Units {name}.glb"), size=512, hide_names=False, light="LIVE")
            with open(out["html"], encoding="utf-8") as fh:
                pages[name] = env.page_settings(fh.read())
            with open(out["path"], "rb") as fh:
                pages[name + "_glb"] = fh.read()
        card = callouts.label_text(scene, c)
    finally:
        callouts.live_values = keep
        units_choice.set_output(None)
    got = pages["imperial"].get("units") or {}
    _check(got.get("units", {}).get("size") == "in" and got["units"].get("distance") == "ft_in",
           f"the Imperial page's units are {got.get('units')}")
    _check((pages["metric"].get("units") or {}).get("units", {}).get("size") == "mm", "the Metric page is not in mm")
    _check(card == "Load 27\u00a0558 lb\nRadius 6′ 6 3/4″", f"the label reads {card!r} in Imperial")
    _check("27\u00a0558 lb".encode("utf-8") in pages["imperial_glb"], "the label's card is not in pounds on the page")
    return "Imperial page: feet, inches and pounds; the label's card reads 27 558 lb and 6′ 6 3/4″; the model in metres"


@line("web3d.small", "Web 3D model: smaller file – packed motion, WebP, model packed in the page", "0.2.143",
      what="Task 0175: the test mill with a part that slides and turns, one that only turns and one shown and hidden, "
           "saved as a compressed web 3D model with its animation: the keys are packed with meshopt's filters, a "
           "path that never moves and the frames between shown / hidden are left out, every frame stays within "
           "0.1 mm and 0.05°, the look pictures are WebP when Blender writes them smaller and as faithful, and the "
           "page holds the model gzip-packed; opened in Edge or Chrome without a window it unpacks the model and "
           "plays the keys as the app worked them out", order=1330)
def web3d_small(ctx):
    import numpy as np

    from ...blender import build, web3d
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_keys as keys
    scene = ctx.fresh(MILL)
    parts = sorted(build.iter_parts(scene), key=lambda o: o.name)
    slide, turn, blink = parts[3], parts[5], parts[7]
    for ob in (slide, turn):
        ob.rotation_mode = "XYZ"
        ob.keyframe_insert("location", frame=1)
        ob.keyframe_insert("rotation_euler", frame=1)
    slide.location.x += 0.25
    slide.rotation_euler.z += 0.6
    turn.rotation_euler.x += 6.0
    for ob in (slide, turn):
        ob.keyframe_insert("location", frame=41)
        ob.keyframe_insert("rotation_euler", frame=41)
    for frame, hidden in ((1, False), (20, True), (35, False)):
        blink.hide_render = blink.hide_viewport = hidden
        blink.keyframe_insert("hide_render", frame=frame)
        blink.keyframe_insert("hide_viewport", frame=frame)
    scene.frame_start, scene.frame_end = 1, 41
    scene.frame_set(1)
    scene.fresing.anim_baked = "PC check"
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Small file.glb"), size=512, animation=True, compress=True, light="LIVE")
    out = job.run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, binary = core.read_glb(data)
    filters = {((v.get("extensions") or {}).get(core.MESHOPT) or {}).get("filter") for v in doc["bufferViews"]}
    _check({"QUATERNION", "EXPONENTIAL"} <= filters, f"the keys were not packed with meshopt's filters ({filters})")
    _check(out.get("still_tracks", 0) >= 1, "a path that never moves was written all the same")
    anim = doc["animations"][0]
    ch = {}
    for c in anim["channels"]:
        smp = anim["samplers"][c["sampler"]]
        ch[(c["target"]["node"], c["target"]["path"])] = (
            core.accessor_array(doc, binary, smp["input"])[:, 0].astype(np.float64),
            core.accessor_array(doc, binary, smp["output"]).astype(np.float64))
    node = {ob.name: n for ob, n in job._nodes}
    fps = scene.render.fps / scene.render.fps_base
    worst = [0.0, 0.0]
    for f in range(1, 42):
        scene.frame_set(f)
        for ob in (slide, turn):
            n = node[ob.name]
            tt, qq, _s = core.decompose(np.array(ob.matrix_world)[None])
            t = (f - 1) / fps
            p = keys.played(*ch[(n, "translation")], [t], "translation")[0] if (n, "translation") in ch else \
                np.array(doc["nodes"][n]["translation"])
            ang, _far = keys.turn_error(keys.played(*ch[(n, "rotation")], [t], "rotation"), keys.unit(qq))
            worst = [max(worst[0], float(np.linalg.norm(p - tt[0]))), max(worst[1], float(ang[0]))]
    scene.frame_set(1)
    _check(worst[0] <= keys.POS_TOL * 1.05 and worst[1] <= keys.ANGLE_TOL * 1.05,
           f"a part is {worst[0] * 1000:.3f} mm / {np.degrees(worst[1]):.3f}° off its place at a frame")
    webp = out.get("webp", 0)
    pics = "WebP pictures: " + (f"{webp} of {len(doc.get('images', []))}" if webp else
                                "none (the JPGs were smaller or more faithful)")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    _check('data-gzip="1"' in page and env.page_glb(page) == data, "the page does not hold the packed model")
    ctx.metric("file", len(data) / 1e6, "MB")
    browser = env.find_browser()
    if not browser:
        return f"{out['text']}; {pics}; no Edge or Chrome on this PC: the page was not opened"
    t = 0.9
    got = _web_page(out["html"], browser, f"auto=0&frames=2&t={t}&places=1")
    places = got.get("places") or {}
    _check(places, f"the page gave no places of its parts ({got['state'][:60]})")
    n = node[slide.name]
    here = np.array(places[str(n)], np.float64)
    want = keys.played(*ch[(n, "rotation")], [t], "rotation")[0]
    _check(np.abs(here[3:7] - want).max() < 1e-4, "the page plays the packed turns differently from the app")
    return f"{out['text']}; keys within 0.1 mm / 0.05°; {pics}; the page unpacked and played it in " \
           f"{os.path.basename(browser)}{env.tries_note(got)}"


@line("web3d.film", "Web 3D model: Film – the video's camera on the page", "0.2.194",
      what="Task 0252: the crane with a built animation whose camera rides on the boom, flies a path watching the "
           "trolley (with a glide-in), cuts to a second camera and keeps the trolley in the middle, saved as a web 3D "
           "model with its animation and the three Film tick boxes on: the page's Film gives the app's Animation "
           "camera at every frame (within 1 mm per metre of the crane and 0.05°), holds the shot before the cut, and "
           "has the captions, the label and the cards; opened in Edge or Chrome without a window in the Film at a "
           "moment of the ride and halfway into the cut's frame, its camera is the app's (the cut jumps, never glides)", order=1340)
def web3d_film(ctx):
    import bpy
    import numpy as np

    from ...blender import web3d, web3d_film as film_b
    from ...core import web3d_env as env
    from ...core import web3d_film as F
    scene = ctx.fresh(CRANE_A)
    film_b.set_up_test(scene)
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Crane film.glb"), size=512, animation=True,
                       film_captions=True, film_labels=True, film_cards=True, light="LIVE", hide_names=False)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    films = st.get("films") or []
    _check(len(films) == 1, "the page has no Film (the project has a built Animation camera)")
    film = films[0]
    _check(all(k in film for k in ("captions", "labels", "cards")), "the Film's captions, labels or cards are missing")
    cam = film_b.camera(scene)
    dg = bpy.context.evaluated_depsgraph_get()
    w, h = scene.render.resolution_x, scene.render.resolution_y
    mats, vfov = [], []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        ev = cam.evaluated_get(dg)
        mats.append(np.array(ev.matrix_world))
        p = np.array(ev.calc_matrix_camera(dg, x=w, y=h, scale_x=1.0, scale_y=1.0))
        vfov.append(math.degrees(2 * math.atan(1.0 / p[1, 1])))
    scene.frame_set(scene.frame_start)
    pos, q = F.pose(np.array(mats))
    dec = F.decode(film)
    ep, ea, ev_ = F.errors(dec, pos, q, vfov)
    size = float(np.linalg.norm(np.subtract(st["model"]["max"], st["model"]["min"])))
    _check(ep <= 1e-3 * max(size, 1.0) and ea <= 0.05 and ev_ <= 0.05,
           f"the Film is {ep * 1000:.2f} mm / {ea:.3f}° / fov {ev_:.3f}° off the app's camera at a frame")
    cuts = film_b.cut_frames(scene)
    k = cuts[0] - scene.frame_start if cuts else -1
    _check(k > 0 and film["cut"] == [k], f"the cut is not in the Film ({film.get('cut')}, want {k})")
    text = (f"{dec['n']} frames, {len(dec['keys'])} kept, {F.size_bytes(film) / 1000:.1f} KB; worst {ep * 1000:.2f} mm, "
            f"{ea:.3f}°")
    ctx.metric("film", F.size_bytes(film) / 1000, "KB")
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    for frame, want in ((13, 13), (k - 0.5, k - 1)):
        query = f"auto=0&frames=2&film=1&paused=1&time={frame / dec['fps']:.6f}"
        got = _web_page(out["html"], browser, query)
        fs = (got.get("player") or {}).get("film")
        _check(fs and fs.get("on"), f"the page did not open in the Film ({got['state'][:60]})")
        off = float(np.linalg.norm(np.array(fs["camPos"]) - pos[want]))
        ang = math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(fs["camQuat"], q[want]))))))
        what = "at the ride" if want == 13 else "halfway into the cut's frame (the shot before must hold)"
        _check(off <= 1e-3 * max(size, 1.0) and ang <= 0.05,
               f"the page's camera {what} is {off * 1000:.1f} mm / {ang:.2f}° off the app's")
    return f"{text}; the page's camera is the app's at the ride and holds before the cut in {os.path.basename(browser)}"


@line("web3d.lead_motions", "Web 3D model: the lead motions as sliders", "0.2.238",
      what="Task 0310: the crane with its Film animation built and three lead motions ('Boom up and out' in two "
           "windows, 'Boom up', 'Trolley out'), saved as a web 3D model with its animation: the file holds one clip per "
           "joint (the boom, the trolley), kept out of the animation, and the page's Motions; the slider of 'Boom up "
           "and out' at 50 % gives the app's places (within 0.5 mm), and so does 'Boom up' at 50 % after it (the "
           "trolley stays out, as in the app); opened in Edge or Chrome without a window at that 50 %, the page gives "
           "the joint values of the app's lead motion and the app's places, and the animation is paused. Task 0572e: a "
           "fourth lead motion made of lead motions ('Set up': 'Boom up' – not in the menu – over 0–50 %, 'Trolley out' "
           "over 50–100 %, with the stops 'Raised' and 'Out') goes to the page with its child rows, no row of its own "
           "for the hidden child, and at its stops the page gives the app's places", order=1360)
def web3d_lead_motions(ctx):
    import bpy
    import numpy as np

    from ...blender import joints, lead_motions, tour, web3d, web3d_film as film_b
    from ...core import lead_motions as lm
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_lead as lead
    scene = ctx.fresh(CRANE_A)
    film_b.set_up_test(scene, extras=False)
    lead_motions.add(scene, "Boom up and out", [lm.Row("Boom", 0.0, math.radians(30), 0, 60),
                                                lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, 40, 100, "LINEAR")])
    lead_motions.add(scene, "Boom up", [lm.Row("Boom", 0.0, math.radians(35))], seconds=3.0)
    lead_motions.add(scene, "Trolley out", [lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, easing="LINEAR")], seconds=3.0)
    both = lead_motions.add(scene, "Set up", [], seconds=6.0)           # task 0572e: made of the other two
    lead_motions.add_child_row(scene, both, "Boom up", 0.0, 50.0)
    lead_motions.add_child_row(scene, both, "Trolley out", 50.0, 100.0)
    lead_motions.set_stops(both, [lm.Stop("Raised", 50.0), lm.Stop("Out", 100.0)])
    scene.fresing.lead_motions["Boom up"].in_menu = False
    for x in scene.fresing.lead_motions:
        x["position"] = 0.0
    t0 = time.perf_counter()
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Crane lead motions.glb"), size=512, animation=True, light="LIVE")
    out = job.run()
    seconds = time.perf_counter() - t0
    data = open(out["path"], "rb").read()
    _check(not core.problems(data), f"the file is not valid glTF: {core.problems(data)[:1]}")
    doc, binary = core.read_glb(data)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    block = st.get("lead") or {}
    names = [m["name"] for m in block.get("motions", [])]
    _check(names == ["Boom up and out", "Boom up", "Trolley out", "Set up"], f"the page's Motions are {names}")
    mset = block["motions"][3]
    _check([("m" in r) for r in mset["rows"]] == [True, True] and block["motions"][1].get("menu") is False
           and [x["name"] for x in mset.get("stops", [])] == ["Raised", "Out"],
           f"'Set up' has no child rows, the hidden 'Boom up' is still in the menu or the stops are missing: {mset}")
    _check(len(block.get("joints", [])) == 2 and len(doc.get("animations", [])) == 3,
           f"{len(block.get('joints', []))} joint clips and {len(doc.get('animations', []))} clips in the file "
           "(want 2 and the animation)")
    ids = [n for _ob, n in job._nodes]

    def app(moves):                           # the app's places after these slider moves, then back
        keep = {j.name: joints.get_value(j) for j in scene.fresing.joints}
        for name, p in moves:
            lead_motions.apply(scene, scene.fresing.lead_motions[name], p, refresh=True)
        bpy.context.view_layer.update()
        got = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes], np.float64)
        for name, v in keep.items():
            joints.set_value(joints.find(scene, name), v, use_limits=False)
        bpy.context.view_layer.update()
        return got

    worst = 0.0
    for moves in ([("Boom up and out", 50.0)], [("Boom up and out", 100.0), ("Boom up", 50.0)],
                  [("Set up", 50.0)], [("Set up", 100.0)]):
        want = app(moves)
        got = lead.page_places(doc, binary, block, ids, [(names.index(n), p) for n, p in moves])
        off = float(np.abs(got[:, :3, 3] - want[:, :3, 3]).max())
        worst = max(worst, off)
        _check(off <= 5e-4 and float(np.abs(got[:, :3, :3] - want[:, :3, :3]).max()) <= 2e-4,
               f"after {moves} the page's parts are {off * 1000:.2f} mm off the app's")
    text = (f"{len(names)} sliders, {len(block['joints'])} joint clips, {out.get('lead_keys', 0)} keys; worst "
            f"{worst * 1000:.2f} mm; export {seconds:.1f} s")
    ctx.metric("lead_export", seconds, "s")
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    got = _web_page(out["html"], browser, "auto=0&frames=2&places=1&lead=0:50")
    ls = (got.get("player") or {}).get("lead") or {}
    _check(ls.get("on") and (got.get("player") or {}).get("paused"), "the slider did not pause the animation")
    want_v = lead.joint_values(block["motions"], [50.0, 0.0, 0.0, 0.0], [1, 0, 0, 0])
    for j, v in want_v.items():
        _check(ls["joints"][j] is not None and abs(ls["joints"][j] - v) <= 1e-9,
               f"the page's joint {j + 1} is at {ls['joints'][j]}, the app's lead motion gives {v}")
    want = app([("Boom up and out", 50.0)])
    places = got.get("places") or {}
    for k, n in enumerate(ids):
        if str(n) in places:
            x = np.array(places[str(n)], np.float64)
            off = float(np.abs(x[:3] - want[k][:3, 3]).max())
            _check(off <= 5e-4, f"the page's part {n} at 50 % is {off * 1000:.2f} mm off the app's")
    return f"{text}; the page at 50 % gives the app's joint values and places in {os.path.basename(browser)}"


@line("web3d.multi_lift", "Web 3D model: a multi-crane lift on the page – both cranes, the hooks, the load, the shares",
      "0.2.575", what="Task 0613a: 0610's lift (two AT-100s, a 12 t beam on two lift points, proposed) saved as a web 3D "
           "model: the page has the lift's one slider in its Motions (the cranes' own phases out of the menu), the "
           "beam and the reeving's sheaves and drums as parts, each crane's hoist rope (task 0613c: its points within "
           "1 mm of the app's rope), every follower (the hook swing that keeps each hook "
           "plumb) as a joint of its own, and each crane's share for the bars (ST.lead.lifts); at 25 / 50 / 100 % "
           "the page puts every part where the app has it (within 0.5 mm; a hoist drum, which turns many times, "
           "within 10 mm) and the shares are the app's drop-down bars (within 0.05 t); opened in Edge or Chrome "
           "without a window with the slider at 50 %, the page gives the app's places", order=1365)
def web3d_multi_lift(ctx):
    import bpy
    import numpy as np

    from ...blender import lead_motions, lifting_rope, ui_lifting_multi, web3d, web3d_rope
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_lead as lead
    from ...core import web3d_rope as rope_core
    scene, ld, it, _t = _tandem_beam(ctx)
    master = lead_motions.find(scene, it.master)
    for x in scene.fresing.lead_motions:
        x["position"] = 0.0
    bpy.context.view_layer.update()
    t0 = time.perf_counter()
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Beam in tandem.glb"), size=512, animation=False,
                    light="LIVE")
    out = job.run()
    seconds = time.perf_counter() - t0
    data = open(out["path"], "rb").read()
    _check(not core.problems(data), f"the file is not valid glTF: {core.problems(data)[:1]}")
    doc, binary = core.read_glb(data)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    block = st.get("lead") or {}
    names = [m["name"] for m in block.get("motions", [])]
    _check(master.name in names, f"the lift's slider '{master.name}' is not on the page ({names})")
    k = names.index(master.name)
    _check(all(m.get("menu") is False for i, m in enumerate(block["motions"]) if i != k),
           "a crane's own phase is in the page's menu")
    nodes = list(job._nodes)
    have = {ob.name for ob, _n in nodes}
    _check(ld.box.name in have, "the beam is not on the page")
    _check(sum(1 for n in have if n.startswith("FR block sheaves")) == 2, "the hook blocks' sheaves are not on the page")
    fol = [j for j in block["joints"] if "of" in j]
    _check(len(fol) >= 2, f"{len(fol)} followers on the page (want the two hook swings at least)")
    lifts = block.get("lifts") or []
    _check(len(lifts) == 1 and lifts[0]["m"] == k, "the page holds no share bars for the lift")
    ropes = st.get("ropes") or []
    lines = web3d_rope.ropes(scene)
    n = job.result["ropes"], job.result["slings"]        # task 0813: each crane's sling to the beam is a line too
    _check(n == (2, 2) and len(ropes) == 4 and len(lines) == 2,
           f"{n[0]} hoist ropes and {n[1]} slings on the page (want 2 and 2)")
    ids = [n for _ob, n in nodes]
    worst, worst_drum, worst_rope = 0.0, 0.0, 0.0
    for p in (25.0, 50.0, 100.0):
        master.position = p
        bpy.context.view_layer.update()
        want = np.array([np.array(ob.matrix_world) for ob, _n in nodes], np.float64)
        got = lead.page_places(doc, binary, block, ids, [(k, p)])
        off = np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1)
        for (ob, _n), e in zip(nodes, off):
            if ob.name.startswith("FR drum"):
                worst_drum = max(worst_drum, float(e))
                _check(e <= 0.01, f"at {p:.0f} % the drum {ob.name} is {e * 1000:.1f} mm off the app's")
            else:
                worst = max(worst, float(e))
                _check(e <= 5e-4, f"at {p:.0f} % the page's {ob.name} is {e * 1000:.2f} mm off the app's")
        place = dict(zip(ids, got))
        for e, ob in zip(ropes, lines):
            off = np.linalg.norm(rope_core.points(e, [place[n] for n in e["nodes"]]) - lifting_rope.evaluated_line(ob), axis=1)
            worst_rope = max(worst_rope, float(off.max()))
            _check(off.max() <= 1e-3, f"at {p:.0f} % the page's {ob.name} is {off.max() * 1000:.2f} mm off the app's")
        for (c, t, _s, _u, _g, _st), (c2, t2, _s2, _u2, _g2, _st2) in zip(lead.lift_at(lifts[0], p),
                                                                          ui_lifting_multi.rows(scene, it, p)):
            _check(c == c2 and abs(t - t2) <= 0.05, f"at {p:.0f} % the page's bar for {c} shows {t:.2f} t, the "
                   f"app's {c2} {t2:.2f} t")
    ctx.metric("export", seconds, "s")
    ctx.metric("page", round(os.path.getsize(out["html"]) / 1e6, 2), "MB")
    text = (f"{len(block['joints'])} joints ({len(fol)} followers), worst {worst * 1000:.2f} mm (drums "
            f"{worst_drum * 1000:.1f} mm, hoist ropes {worst_rope * 1000:.2f} mm), share table {len(str(lifts[0]))} characters; export {seconds:.1f} s")
    browser = env.find_browser()
    if not browser:
        master.position = 0.0
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    page = _web_page(out["html"], browser, f"auto=0&frames=2&places=1&lead={k}:50")
    master.position = 50.0
    bpy.context.view_layer.update()
    places = page.get("places") or {}
    _check(places, "the page gave no places")
    for ob, n in nodes:
        if str(n) in places and not ob.name.startswith("FR drum"):
            x = np.array(places[str(n)], np.float64)
            off = float(np.abs(x[:3] - np.array(ob.matrix_world)[:3, 3]).max())
            _check(off <= 5e-4, f"in {os.path.basename(browser)} the page's {ob.name} at 50 % is {off * 1000:.2f} mm "
                   "off the app's")
    master.position = 0.0
    return f"{text}; the page at 50 % gives the app's places in {os.path.basename(browser)}"


@line("web3d.lifting", "Web 3D model: the lifting gear on the page – slings round a beam, the spreader, its legs, the link", "0.2.625",
      what="Task 0735: the box beam of test_wrap.step on two web slings under the built-in spreader beam SB-10, hung on an "
           "AT-40 (the set-up of lifting.wrap_spreader), saved as a web 3D model: all six pieces between hook and beam are "
           "on the page, at 0 / 25 / 50 / 75 / 100 % of the slider 'Swing the beam' within 1 mm of the app; opened in "
           "Edge or Chrome without a window with the slider at 50 %, the page gives the app's places", order=1367)
def web3d_lifting(ctx):
    import bpy
    import numpy as np

    from ...blender import lead_motions, lifting
    from ...blender.tour_sets import lifting_wrap as TW
    from ...blender.tour_sets import lifting_wrap_spreader as TS
    from ...core import web3d_env as env
    from ...core.web3d_lead import _trs
    from ..checks import DATA
    scene = ctx.fresh(os.path.join(DATA, "test_wrap.step"))
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", TW.WRAP_CRANE), (*TW.WRAP_CRANE_AT, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    lifting._update()
    TS.set_up_example(scene, c)
    TS.add_slider(scene, c)
    t0 = time.perf_counter()
    got = TS.page(scene, os.path.join(ctx.work, "web3d"), 512)
    ctx.metric("export + compare", round(time.perf_counter() - t0, 2), "s")
    ctx.metric("page", round(os.path.getsize(got["out"]["html"]) / 1e6, 2), "MB")
    _check(len(got["pieces"]) == 8, f"{len(got['pieces'])} pieces of lifting gear on the page (want 8: two slings, the "
           "spreader, its two legs with a shackle each, the link)")
    text = f"{len(got['pieces'])} pieces, worst {got['worst'] * 1000:.2f} mm off the app"
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    k = got["slider"]
    places = _web_page(got["out"]["html"], browser, f"auto=0&frames=2&places=1&lead={k}:50").get("places") or {}
    m = lead_motions.find(scene, TS.SLIDER)
    m.position = 50.0
    bpy.context.view_layer.update()
    try:
        for ob, n in zip(got["pieces"], got["nodes"]):
            _check(str(n) in places, f"the browser's page has no {ob.name}")
            x = np.array(places[str(n)], np.float64)
            off = np.linalg.norm(_trs(x[:3], x[3:7], x[7:])[:3, 3] - np.array(ob.matrix_world)[:3, 3])
            _check(off <= 1e-3, f"in the browser {ob.name} is {off * 1000:.1f} mm off the app's")
    finally:
        m.position = 0.0
        bpy.context.view_layer.update()
    return f"{text}; the page in {os.path.basename(browser)} the same at 50 %"


@line("web3d.workshop", "Web 3D model: the workshop on the page – its doors open with the slider", "0.2.640",
      what="Task 0736: the two-room example workshop round the test mill (the set-up of maker.doors) saved as a web 3D "
           "model: walls, roof, floor, columns and lamps are on the page, and at 0 / 25 / 50 / 100 % of the slider 'Open "
           "the doors' every door part – the roller curtains on their rolls and the sectional's panels too – is within "
           "1 mm of the app; opened in Edge or Chrome without a window with the slider at 50 %, the page gives the app's "
           "places", order=1368)
def web3d_workshop(ctx):
    import bpy
    import numpy as np

    from ...blender import lead_motions, maker_doors, maker_doors_motion, web3d_doors
    from ...core import web3d_env as env
    scene = ctx.fresh(MILL)
    maker_doors.set_up_test(scene)
    scene.camera = maker_doors.test_camera(scene)
    t0 = time.perf_counter()
    got = web3d_doors.page(scene, os.path.join(ctx.work, "web3d"), 512)
    ctx.metric("export + compare", round(time.perf_counter() - t0, 2), "s")
    ctx.metric("page", round(os.path.getsize(got["out"]["html"]) / 1e6, 2), "MB")
    _check(got["bent"] == 3, f"{got['bent']} curtains and panels move on the page, the example has 3")
    text = f"{got['parts']} parts of the workshop, doors at most {got['worst'] * 1000:.2f} mm off the app"
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    places = _web_page(got["out"]["html"], browser, f"auto=0&frames=2&places=1&lead={got['slider']}:50").get("places") or {}
    lm = lead_motions.find(scene, maker_doors_motion.NAME)
    lm.position = 50.0
    bpy.context.view_layer.update()
    seen = 0
    try:
        for ob, n in got["rigid"]:
            _check(str(n) in places, f"the browser's page has no {ob.name}")
            off = np.abs(np.array(places[str(n)], np.float64)[:3] - np.array(ob.matrix_world)[:3, 3]).max()
            _check(off <= 1e-3, f"in the browser {ob.name} is {off * 1000:.1f} mm off the app's")
            seen += 1
    finally:
        lm.position = 0.0
        bpy.context.view_layer.update()
    return f"{text}; {seen} door parts in {os.path.basename(browser)} the same at 50 %"


@line("web3d.look_size", "Web 3D model: a picture material repeats at its real size", "0.2.647",
      what="Task 0737: a 1 m chequer of 4 x 4 squares put on the test crane as a picture material, saved as a web 3D "
           "model: the page's picture holds all 16 squares and repeats every metre, not every 20 cm", order=1372)
def web3d_look_size(ctx):
    import bpy
    import numpy as np

    from ...blender import build, texture_material, web3d
    from ...core import web3d as core
    scene = ctx.fresh(CRANE_A)
    folder = os.path.join(ctx.work, "web3d")
    os.makedirs(folder, exist_ok=True)
    j, i = np.mgrid[0:128, 0:128] // 32
    light = ((i + j) % 2).astype(np.float32)
    path = os.path.join(folder, "chequer.png")
    with open(path, "wb") as fh:
        fh.write(core.png(core.to_bytes(np.stack([0.1 + 0.8 * light] * 3, -1))))
    mat = texture_material.build("PC check chequer", {"colour": path}, 1.0)
    part = max(build.iter_parts(scene), key=lambda o: max(o.dimensions))
    part.data = part.data.copy()
    for k, slot in enumerate(part.material_slots):
        slot.link = "DATA"
        part.data.materials[k] = mat
    out = web3d.Job(scene, os.path.join(folder, "Chequer web 3D.glb"), size=512, page=False, light="LIVE").run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    size = (out.get("looks_sized") or {}).get(mat.name)
    _check(size is not None, "the chequer was baked as a 20 cm square")
    _check(abs(size[0] - 1.0) < 1e-3, f"the chequer repeats every {size[0]} m on the page, not every 1 m")
    doc, binary = core.read_glb(data)
    n = 0
    for m in doc["materials"]:
        info = m["pbrMetallicRoughness"].get("baseColorTexture")
        t = ((info or {}).get("extensions") or {}).get("KHR_texture_transform")
        if t is None or abs(t["scale"][0] * core.UV_Q - core.TILE_M) > 1e-6:
            continue
        raw = core.view_bytes(doc, binary, doc["images"][core.texture_image(doc, info["index"])]["bufferView"])
        img = bpy.data.images.new("fr pccheck chequer", 8, 8)
        try:
            img.pack(data=raw, data_len=len(raw))
            img.source = "FILE"
            w, h = img.size
            a = np.empty(w * h * 4, np.float32)
            img.pixels.foreach_get(a)
        finally:
            bpy.data.images.remove(img)
        a = a.reshape(h, w, 4)[..., 0]
        cells = np.array([[a[(2 * y + 1) * h // 8, (2 * x + 1) * w // 8] for x in range(4)] for y in range(4)]) > 0.5
        good = all(cells[y, x] != cells[y, (x + 1) % 4] and cells[y, x] != cells[(y + 1) % 4, x]
                   for y in range(4) for x in range(4))
        _check(good, "the page's picture is not the chequer: its 16 squares are not dark and light in turn")
        n += 1
    _check(n == 1, f"{n} pictures of 1 m in the file, not 1")
    ctx.metric("export", out["seconds"], "s")
    return f"{out['text']}; the chequer repeats every {size[0]:g} m, {size[2]} px"


@line("web3d.explode", "Web 3D model: exploded views as sliders", "0.2.420",
      what="Task 0480g: the crane with an exploded view (Levels), saved as a web 3D model: the file holds one clip "
           "for the view (tracks only for the parts it moves, the view's name in its extras) and the page lists the "
           "view's slider among the Motions; at 50 % the page puts every part where the app's view at 50 % puts it "
           "(within 0.5 mm) – a piece half way –; the export changes nothing of the project; opened in Edge or Chrome "
           "without a window with the view's slider at 50 %, the page gives the app's places", order=1370)
def web3d_explode(ctx):
    import bpy
    import numpy as np

    from ...blender import web3d, xviews
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_lead as lead
    scene = ctx.fresh(CRANE_A)
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode made no exploded view of the crane")
    view = xviews.active_view(scene)
    xviews.reset(scene)
    bpy.context.view_layer.update()
    before = [(v.name, v.kind, v.spread, v.target, len(v.parts)) for v in scene.fresing.exploded_views]
    places = {o.name: np.array(o.matrix_basis) for o in scene.objects}
    t0 = time.perf_counter()
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Crane exploded.glb"), size=512, animation=False, light="LIVE")
    out = job.run()
    seconds = time.perf_counter() - t0
    data = open(out["path"], "rb").read()
    _check(not core.problems(data), f"the file is not valid glTF: {core.problems(data)[:1]}")
    _check(before == [(v.name, v.kind, v.spread, v.target, len(v.parts)) for v in scene.fresing.exploded_views]
           and all(np.abs(np.array(o.matrix_basis) - places[o.name]).max() < 1e-6 for o in scene.objects),
           "saving the web 3D model changed the project (a view's setting or a part's place)")
    doc, binary = core.read_glb(data)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    block = st.get("lead") or {}
    names = [m["name"] for m in block.get("motions", [])]
    _check(view.name in names and block["motions"][names.index(view.name)].get("xview") == view.name,
           f"the page's Motions ({names}) have no slider for the view '{view.name}'")
    k = names.index(view.name)
    clip = doc["animations"][block["joints"][block["motions"][k]["rows"][0]["j"]]["clip"]]
    _check(clip.get("extras", {}).get("fr_xview") == view.name, "the view's clip does not carry the view's name")
    moving = {c["target"]["node"] for c in clip["channels"]}
    ids = [n for _ob, n in job._nodes]
    _check(0 < len(moving) < len(ids), f"the view's clip moves {len(moving)} of {len(ids)} parts")

    def app(share):                           # the app's places with the view at ``share``, then back
        xviews.show(scene, share, view)
        bpy.context.view_layer.update()
        got = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes], np.float64)
        xviews.reset(scene)
        bpy.context.view_layer.update()
        return got

    a0, a50, a100 = app(0.0), app(0.5), app(1.0)
    got = lead.page_places(doc, binary, block, ids, [(k, 50.0)])
    off = float(np.abs(got[:, :3, 3] - a50[:, :3, 3]).max())
    _check(off <= 5e-4 and float(np.abs(got[:, :3, :3] - a50[:, :3, :3]).max()) <= 2e-4,
           f"at 50 % the page's parts are {off * 1000:.2f} mm off the app's")
    way = np.linalg.norm(a100[:, :3, 3] - a0[:, :3, 3], axis=1)
    far = int(np.argmax(way))
    half = float(np.linalg.norm(got[far, :3, 3] - (a0[far, :3, 3] + a100[far, :3, 3]) / 2))
    _check(way[far] > 0.01 and half <= 5e-4,
           f"at 50 % the piece that travels furthest is {half * 1000:.2f} mm off half way ({way[far]:.3f} m)")
    text = (f"1 view, {len(moving)} parts in its clip, {out.get('xview_keys', 0)} keys; worst {off * 1000:.2f} mm; "
            f"export {seconds:.1f} s")
    ctx.metric("explode_export", seconds, "s")
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    got = _web_page(out["html"], browser, f"auto=0&frames=2&places=1&lead={k}:50")
    places = got.get("places") or {}
    seen = 0
    for i, n in enumerate(ids):
        if str(n) in places:
            x = np.array(places[str(n)], np.float64)
            o = float(np.abs(x[:3] - a50[i][:3, 3]).max())
            _check(o <= 5e-4, f"the page's part {n} at 50 % is {o * 1000:.2f} mm off the app's")
            seen += 1
    _check(seen > 0, "the page gave no places")
    return f"{text}; the page at 50 % gives the app's places in {os.path.basename(browser)}"


def _player_check(page_path: str, ctx) -> str:
    """Task 0134: the page's player in this PC's Edge or Chrome without a window (software drawing): the settings
    menu, the keys help and the link work, Space pauses and plays a page with motion, and the page says it draws
    without the graphics card (a headless browser has none)."""
    from ...core import web3d as core
    from ...core import web3d_env as env
    browser = env.find_browser()
    if not browser:
        return "no Edge or Chrome on this PC: the player was not opened"
    # a page with motion: two plates, one moving (the test mill exports still)
    g = core.Gltf()
    look = g.material({"pbrMetallicRoughness": {"baseColorFactor": [0.5, 0.5, 0.5, 1.0]}})
    import numpy as np
    pos = np.array([[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]], float)
    mesh = g.mesh("p", pos, np.tile(np.array([[0, 127, 0]], np.int8), (4, 1)), None,
                  [(look, np.array([[0, 2, 1], [0, 3, 2]]))], quantize=False)
    g.node({"mesh": mesh})
    g.node({"mesh": mesh, "translation": [3.0, 0.0, 0.0]})
    t = np.linspace(0, 2, 5)
    g.animation("A", t, [(1, "translation", np.array([[3.0, 0.3 * np.sin(x), 0.0] for x in t]))])
    st = env.settings(env.default_choice(), [-1, -1, 0], [4, 1, 0.5], plain=True)
    moving = os.path.join(ctx.work, "web3d", "player check.html")
    with open(moving, "w", encoding="utf-8") as fh:
        fh.write(env.page_html("Player check", g.glb(), st, animated=True))
    found = []
    for path in (page_path, moving):
        got = _web_page(path, browser, "selftest=1")      # task 0430: once, and strict (it tried twice)
        _check(got.get("selftest"), f"the player gave no answer in {os.path.basename(browser)} without a window "
                                    f"(page: {got['state'][:40]})")
        r = dict(got["selftest"], tools=got.get("tools"))
        _check(r.get("menu"), "the page's settings menu did not open")
        _check(r.get("help") and r.get("link"), "the page's keys help or its link to the view does not work")
        _check(r.get("flick"), "a quick flick did not set the page's model spinning (or a slow drag did, or a press "
                               "did not stop it)")
        found.append(r)
    _check(found[1].get("space") is True, "Space did not pause and play the page's motion")
    tools = found[0].get("tools") or {}                 # task 0135: the part tools on the exported page
    _check(tools.get("faces"), "the page has no faces for measuring (Faces for measuring is on by default)")
    _check(tools.get("ok"), f"the page's part tools did not work: {tools}")
    _check(tools.get("edges", 0) > 0, "the page has no edges for measuring (task 0219)")
    warned = found[0].get("warned")
    _check(bool(warned), "the page did not say it draws without the graphics card (a browser without a window "
                         "has none)")
    return (f"player: menu, keys help, link, Space pause, flick spin, 'no graphics card' bar ({warned}); part tools: card, measure, "
            f"fade, {tools.get('slices', 0)} slices, {tools.get('edges', 0)} edges, labels apart in "
            f"{os.path.basename(browser)}")


@line("web3d.moving", "Web 3D model: cables, ropes and coils move with their looks", "0.2.114",
      what="The spool test model (a winch drum and a carousel, a wire rope and a power cable) built and saved as a web "
           "3D model with its animation: the free cables, the rope on the drum and the coil on the carousel are drawn "
           "by the page with their looks and move as in the app (checked at three moments within 3 mm), the CAD "
           "coils the spools hide are left out; the page is opened in Edge or Chrome without a window", order=1380)
def web3d_moving(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, spool, web3d
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_tubes as T
    scene = ctx.fresh(SPOOL)
    made = spool.set_up_test_model(scene)
    animation.bake(scene, scene.fresing.animations[made["animation"]])
    scene.frame_set(scene.frame_start)
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Spools web 3D.glb"), size=512, animation=True, light="LIVE")
    out = job.run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    _check(out["drawn"] == {"HIDDEN": 2, "TUBE": 2, "SPOOL": 2}, f"drawn parts read as {out['drawn']}")
    doc, binary = core.read_glb(data)
    node_ob = {node: ob for ob, node in job._nodes}
    specs = {node_ob[k].name: nd["extras"]["fr_tube"] for k, nd in enumerate(doc["nodes"])
             if (nd.get("extras") or {}).get("fr_tube")}
    _check(len(specs) == 4 and all(sp.get("look") for sp in specs.values()), "not every cable has its look on the page")
    fps = scene.render.fps / scene.render.fps_base
    worst = 0.0
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end - 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for name, sp in specs.items():
            arr = {}
            for k in ("times", "lo", "step", "q", "n0", "s0", "trim_t", "trim", "trim_n0", "s", "slo", "sstep",
                      "nq", "pay_t", "pay"):
                if isinstance(sp.get(k), int) and not isinstance(sp.get(k), bool):
                    a = core.accessor_array(doc, binary, sp[k])
                    arr[k] = a.reshape(-1) if k in ("times", "step", "s0", "trim_t", "s", "slo", "sstep",
                                                    "pay_t", "pay") else a
            page = T.at(sp, arr, (f - scene.frame_start) / fps)
            me = bpy.data.objects[name].evaluated_get(dg).data
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            cen = co.reshape(-1, sp["sides"], 3).mean(axis=1)
            _check(len(cen) == len(page["points"]), f"'{name}' at frame {f}: {len(page['points'])} rings on the page, "
                                                    f"{len(cen)} in the app")
            worst = max(worst, float(np.linalg.norm(cen - page["points"], axis=1).max()))
    _check(worst < 0.003, f"a cable on the page is {worst * 1000:.1f} mm away from the app's")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("file", len(data) / 1e6, "MB")
    note = f"{out['text']}; 4 cables and ropes move with their looks, at most {worst * 1000:.1f} mm from the app"
    browser = env.find_browser()
    if browser and out.get("html"):
        got = _web_page(out["html"], browser, "auto=0&frames=2&t=4&tubes=1", seconds=120)
        _check(got.get("tubes") is not None, "the page gave no cables back (tubes=1)")
        _check(len(got["tubes"]) == 4, f"the page draws {len(got['tubes'])} cables (4 in the file)")
        note += "; the page draws all 4" + env.tries_note(got)
    return note


@line("web3d.under", "Web 3D model under the sea: seabed, cut-away, the camera under water", "0.2.129",
      what="The sea cable test model (a cable over a stern horn into 15 m of water) with the cut-away behind the stern "
           "and the ground in it, saved as a web 3D model with its animation and the sea: the page holds the seabed, "
           "the box where the app has it, the water's clarity, the soil section and the seabed's drift; opened in "
           "Edge or Chrome without a window, the page must show them, with 'Under the sea' and 'Camera under water' in "
           "its settings", order=1390)
def web3d_under(ctx):
    from ...blender import animation, paths_sea, surroundings, web3d, web3d_env
    from ...core import web3d as core
    from ...core import web3d_env as env
    scene = ctx.fresh(SEA_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    made = paths_sea.set_up_test_model(scene)
    s.sea_cutaway = True
    s.sea_cut_ground = True
    animation.bake(scene, s.animations[made["animation"]])
    s.web3d.env_mode = "PROJECT"
    ch = web3d_env.choice(scene)
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Sea cable web 3D.glb"), size=512, surroundings=ch,
                       animation=True, light="LIVE")
    with open(out["path"], "rb") as fh:
        bad = core.problems(fh.read())
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    u = st.get("under")
    _check(u is not None, "the page has no seabed although the project is on the open sea")
    box = surroundings.sea_cut_box(scene)
    _check(u["cut"] is not None and box is not None, "the page has no cut-away box")
    off = max(abs(u["cut"]["origin"][i] - box["origin"][i]) for i in (0, 1))
    _check(off < 0.01 and abs(u["cut"]["length"] - box["length"]) < 0.01,
           f"the page's box is {off:.2f} m from the app's, {u['cut']['length']:.1f} m long ({box['length']:.1f} m)")
    _check(abs(u["clarity"] - s.sea_clarity) < 1e-4, f"the page's clarity is {u['clarity']} m ({s.sea_clarity:.1f} m)")
    _check(u["ground"] is not None, "the page has no soil section in the cut-away")
    _check(u["motion"] is not None, "the page's seabed does not drift while the cable pays out")
    ctx.metric("export", out["seconds"], "s")
    note = (f"{out['text']}; on the page: {out.get('env_items', '')}; box {u['cut']['length']:.0f} x "
            f"{u['cut']['width']:.0f} m, clarity {u['clarity']:.0f} m, soil {u['ground']['depth']:.0f} m deep")
    browser = env.find_browser()
    if not browser:
        return note + "; no Edge or Chrome on this PC: the page itself was not opened"
    got = _web_page(out["html"], browser, "auto=0&frames=3&t=4", seconds=120)
    pl = got.get("player") or {}
    under = pl.get("under") or {}
    _check(under.get("under") and under.get("cut") and under.get("ground") and under.get("dive"),
           f"the page does not show the seabed, the box, the soil or the camera under water: {under}")
    _check("under" in (pl.get("items") or []) and "dive" in (pl.get("items") or []),
           "the page's settings have no 'Under the sea' or 'Camera under water'")
    return note + "; the page shows them (Under the sea and Camera under water in its settings)" + env.tries_note(got)


@line("web3d.welds", "Web 3D model: welds with their ripples and heat tint", "0.2.265",
      what="Task 0369: the test weldment with every weld look (painted, as welded with spatter and rust, stainless, "
           "pickled, aluminium, ground flush) saved as a web 3D model: every bead takes its look baked as a strip "
           "along the weld – its ripples as a normal picture –, the heat zones go on the page as see-through strips "
           "with their tint, a painted heat zone that shows nothing stays off; opened in Edge or Chrome without a "
           "window, the page draws the beads and the heat zones with the app's colours (its tone curve 'app'); "
           "task 0382: each heat zone fades out at an open seam's ends, and the page's studio light has its sun "
           "taken out of the light picture with a soft shadow", order=1400)
def web3d_welds(ctx):
    from ...blender import web3d, welds
    from ...core import web3d as core
    from ...core import web3d_env as env
    scene = ctx.fresh(WELDMENT)
    welds.set_up_test_model(scene)
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Weldment web 3D.glb"), size=512, light="LIVE")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, _bin = core.read_glb(data)
    beads = [m for m in doc["materials"] if (m.get("extras") or {}).get("fr_weld") == "bead"]
    heat = [m for m in doc["materials"] if (m.get("extras") or {}).get("fr_weld") == "heat"]
    rippled = [m for m in beads if "normalTexture" in m]
    _check(len(rippled) >= 5, f"{len(rippled)} of {len(beads)} weld looks carry their ripples (at least 5 wanted)")
    tinted = [m for m in heat if m.get("alphaMode") == "BLEND" and "baseColorTexture" in m["pbrMetallicRoughness"]]
    _check(len(tinted) >= 5, f"{len(tinted)} heat zones with their tint on the page (at least 5 wanted)")
    w = out.get("welds") or {}
    _check(w.get("left_out") == 1, f"the painted weld's heat zone should stay off the page: {w}")
    ctx.metric("export", out["seconds"], "s")
    note = (f"{out['text']}; {len(rippled)} weld looks with ripples, {len(tinted)} heat zones, "
            f"{len(data) / 1e6:.1f} MB")
    browser = env.find_browser()
    if not browser:
        return note + "; no Edge or Chrome on this PC: the page itself was not opened"
    got = _web_page(out["html"], browser, "auto=0&frames=3", seconds=120)
    pl = got.get("player") or {}
    wp = pl.get("welds") or {}
    _check(wp.get("beads", 0) >= len(beads) and wp.get("heat", 0) >= len(tinted),
           f"the page draws {wp} (the file has {len(beads)} weld looks, {len(heat)} heat zones)")
    _check(pl.get("tone") == "app", f"the page's tone curve is {pl.get('tone')!r}, not the app's")
    _check(wp.get("faded", 0) == wp.get("heat", 0),
           f"{wp.get('faded', 0)} of {wp.get('heat', 0)} heat zones fade out at an open seam's ends (task 0382)")
    sl = pl.get("sunLight") or {}
    _check(sl.get("env") == "picture" and 0.0 < sl.get("shadow", 1.0) < 0.6,
           f"the page's studio light: {sl} – wanted the light picture and a soft shadow (task 0382)")
    return note + "; the page draws them" + env.tries_note(got)


@line("web3d.bake", "Web 3D model with baked light", "0.2.89",
      what="The test mill saved as a web 3D model with Light: Soft light baked, sun live (Bake quality Draft): Cycles "
           "bakes the light on this PC's graphics card when it renders with one; every shown part gets its own baked "
           "light; the file is checked against the glTF rules and read back by Blender", order=1410)
def web3d_bake(ctx):
    from ...blender import build, web3d
    from ...core import web3d as core
    from ...core import web3d_env as env
    scene = ctx.fresh(MILL)
    shown = len([p for p in build.iter_parts(scene) if p.visible_get()])
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Test mill baked light.glb"), size=512, light="SOFT",
                       light_quality="DRAFT")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, _bin = core.read_glb(data)
    lit = 0
    for n in doc["nodes"]:
        if not n.get("name", "").startswith("Part "):
            continue
        mesh = n.get("mesh")
        if mesh is None:
            mesh = next((doc["nodes"][c]["mesh"] for c in n.get("children", []) if "mesh" in doc["nodes"][c]), None)
        attrs = doc["meshes"][mesh]["primitives"][0]["attributes"] if mesh is not None else {}
        lit += "TEXCOORD_1" in attrs or "_FR_LIGHT" in attrs
    _check(lit == shown, f"{lit} of {shown} parts carry baked light")
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    _check((st.get("light") or {}).get("light") == "SOFT", "the page does not use the baked light")
    got = _gltf_triangles(out["path"])
    _check(got == core.summary(data)["triangles"], "Blender's glTF importer did not read every triangle back")
    ctx.metric("bake", out["light_seconds"], "s")
    ctx.metric("light", out["light_bytes"] / 1e6, "MB")
    return out["text"]


def _gltf_triangles(path: str) -> int:
    """Triangles Blender's own glTF importer reads from ``path`` (into a scene of its own, removed again)."""
    import addon_utils
    import bpy
    addon_utils.enable("io_scene_gltf2", default_set=True)
    keep = bpy.context.window.scene if bpy.context.window else None
    sc = bpy.data.scenes.new("FR glTF read back")
    try:
        with bpy.context.temp_override(scene=sc):
            if bpy.context.window:
                bpy.context.window.scene = sc
            bpy.ops.import_scene.gltf(filepath=path)
        obs = [o for o in sc.objects if o.type == "MESH"]
        return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    finally:
        if keep is not None:
            bpy.context.window.scene = keep
        meshes = {o.data for o in sc.objects if o.type == "MESH"}
        for o in list(sc.objects):
            bpy.data.objects.remove(o)
        for me in meshes:
            if me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.scenes.remove(sc)


@line("web3d.surroundings", "Web 3D model with its surroundings", "0.2.86",
      what="The crane on the Vessel deck in a rough sea with vessel motion, exported with every surroundings item "
           "on (sea, vessel motion, sky with clouds, haze, rain and spray, sun shadows); the page's settings read "
           "back and checked against the project, then the page opened without a window in Edge or Chrome when the "
           "PC has one (software drawing): it must report no error", order=1420)
def web3d_surroundings(ctx):
    from ...blender import web3d, web3d_env, world
    from ...core import web3d as core
    from ...core import web3d_env as env
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background = "DECK"
    s.sea_state = "ROUGH"
    s.vessel.enabled = True
    world.apply(scene, s)
    w = s.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    w.env_clouds = "SOME"
    w.env_haze = w.env_rain = w.env_shadows = True
    ch = web3d_env.choice(scene)
    _check(ch["sea"] and ch["vessel"], "the fold did not take the sea and vessel motion from the project")
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Crane at sea web 3D.glb"), size=512, surroundings=ch, light="LIVE")
    with open(out["path"], "rb") as fh:
        bad = core.problems(fh.read())
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    st = env.page_settings(page)
    _check(st["sea"] and st["sea"]["state"] == "ROUGH" and st["vessel"], "the page has no rough sea or no vessel motion")
    _check(st["haze"] and st["rain"] and st["rain"]["spray"] and st["shadows"], "haze, rain, spray or shadows are off")
    _check(st["sky"]["clouds"] == "SOME", "the page's sky has no clouds")
    _check("FRTHREE" in page and "FRMath" in page and "https://" not in page.split('id="fr-env"')[0],
           "the page's code is not inside it (it would need the internet)")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("page", os.path.getsize(out["html"]) / 1e6, "MB")
    note = "no Edge or Chrome on this PC: the page itself was not opened"
    browser = env.find_browser()
    if browser:
        t0 = time.perf_counter()
        got = _web_page(out["html"], browser, "auto=0&frames=5", seconds=120)      # task 0430: strict
        state = got["state"]
        _check(state.startswith("ready"), f"the page did not get ready in {os.path.basename(browser)}: {state[:80]}")
        ctx.metric("browser", time.perf_counter() - t0, "s")
        note = f"opened without a window in {os.path.basename(browser)}: {state}" + env.tries_note(got)
    return f"{out['text']}; on the page: {out.get('env_items', '')}; {note}"


@line("web3d.around", "Web 3D model: the quay and its ship, people and props on the page", "0.2.676",
      what="The crane on the quayside with a person beside it, exported with the tick People and props: the quay, the "
           "ship and the person must be on the page, the project must be as it was, and the page opened in Edge or "
           "Chrome when the PC has one must report no error", order=1425)
def web3d_around(ctx):
    import bpy

    from ...blender import surroundings, web3d, web3d_env, world
    from ...blender import web3d_around as around
    from ...core import web3d as core
    from ...core import web3d_env as env
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background = "QUAY"
    world.apply(scene, s)
    surroundings.add_prop(scene, "PERSON")
    w = s.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    _check(not (w.env_ground or w.env_hall or w.env_people), "a tick that must start off is on")
    est = around.estimate(scene)
    _check(est["people"] is not None and est["hall"] is None, "the ticks do not match what the project has")
    w.env_people = True
    before = (len(scene.objects), len(bpy.data.meshes), len(bpy.data.materials))
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Crane on the quay web 3D.glb"), size=256,
                       surroundings=web3d_env.choice(scene), light="LIVE")
    _check(before == (len(scene.objects), len(bpy.data.meshes), len(bpy.data.materials)),
           "the export left something behind in the project")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    pieces = sum("fr_ar" in n.get("extras", {}) for n in core.read_glb(data)[0]["nodes"])
    _check(pieces >= 3, f"only {pieces} pieces of the quay and its ship are on the page")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("page", os.path.getsize(out["html"]) / 1e6, "MB")
    note = "no Edge or Chrome on this PC: the page itself was not opened"
    browser = env.find_browser()
    if browser:
        got = _web_page(out["html"], browser, "auto=0&frames=3", seconds=120)
        _check(got["state"].startswith("ready"), f"the page did not get ready: {got['state'][:80]}")
        note = f"opened without a window in {os.path.basename(browser)}: {got['state']}" + env.tries_note(got)
    return f"{out['text']}; on the page: {out['env_items']}; {pieces} pieces; {note}"


@line("web3d.sea", "Web 3D model: the project's own ocean type on the page", "0.2.646",
      what="Task 0407: the crane on the open sea of type Storm with vessel motion, saved as a web 3D page: the page "
           "holds the type's 64 waves with its colours and white caps, its water is as high as the app's own sea "
           "within 1 cm at 1,000 points over five moments, the ship's motion is the app's, the short waves' picture is "
           "there and under 2 MB; the page is opened in Edge or Chrome without a window and reports no error. A "
           "Custom sea (Calm) gives the page of before", order=1430)
def web3d_sea_type(ctx):
    import bpy
    import numpy as np

    from ...blender import vessel_motion, web3d, web3d_env, world
    from ...core import web3d_env as env
    from ...core import web3d_sea
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background, s.env_detail = "SEA", "DETAILED"    # (Simple is a flat sheet with painted waves: no height to compare)
    s.sea.type = "STORM"
    s.vessel.enabled = True
    world.apply(scene, s)
    s.web3d.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    ch = web3d_env.choice(scene)
    _check(ch["sea_state"] == "TYPE", f"the page would draw a {ch['sea_state']} sea, not the project's own")
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Storm web 3D.glb"), size=512, surroundings=ch, light="LIVE")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    st = env.page_settings(page)
    sea = st["sea"]
    _check(len(sea.get("rows") or []) == 64 and sea["caps"], "the page has not the type's 64 waves or no white caps")
    picture = page.count('id="fr-pic-sea"') and page.split('id="fr-pic-sea"')[1].split("</script>")[0]
    _check(picture and len(picture) < 2_000_000, "the short waves' picture is missing or over 2 MB")
    ob, fps = vessel_motion._sea_object(), scene.render.fps / scene.render.fps_base
    camera, scene.camera = scene.camera, None         # (the app draws its sea round the camera, the page round the model)
    worst, turned = 0.0, 0.0
    try:
        rest = np.empty(len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", rest)
        r = np.hypot(*rest.reshape(-1, 3)[:, :2].T)
        pick = np.nonzero((r > 0.3) & (r < 1.5 * sea["near"]))[0]
        pick = pick[:: max(1, len(pick) // 200)][:200]
        for frame in (1, 60, 200, 900, 2400):
            scene.frame_set(frame)
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh()
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            ev.to_mesh_clear()
            p = co.reshape(-1, 3)[pick] + np.array(ob.matrix_world.translation) - np.array([*sea["origin"], sea["level"]])
            worst = max(worst, float(np.abs(web3d_sea.height(sea, p[:, 0], p[:, 1], frame / fps) - p[:, 2]).max()))
            rig = np.array(vessel_motion.rig("pivot").matrix_world)
            turned = max(turned, float(np.abs(rig - env.vessel_matrix(st["vessel"], frame / fps)).max()))
    finally:
        scene.camera = camera
        scene.frame_set(1)
    _check(worst < 0.01, f"the page's water is {worst * 100:.1f} cm from the app's (at most 1 cm)")
    _check(turned < 1e-3, f"the ship on the page moves otherwise than in the app (off by {turned:.3f})")
    ctx.metric("page", os.path.getsize(out["html"]) / 1e6, "MB")
    s.sea.type = "CUSTOM"
    old = web3d_env.choice(scene)
    _check(old["sea_state"] in ("CALM", "ROUGH"), "a Custom sea does not give the page's Calm or Rough")
    note = "no Edge or Chrome on this PC: the page itself was not opened"
    browser = env.find_browser()
    if browser:
        got = _web_page(out["html"], browser, "auto=0&frames=5&seadetail=1", seconds=120)
        note = f"opened without a window in {os.path.basename(browser)}: {got['state']}" + env.tries_note(got)
    return (f"{out['text']}; on the page: {out.get('env_items', '')}; its water within {worst * 1000:.1f} mm of the "
            f"app's; {note}")


@line("web3d.wake", "Web 3D model: the wake on the page, and none of it without the tick", "0.2.682",
      what="Task 0844a: a workboat (test model) sails ahead at 8 knots, then stops in a film: saved as a web 3D page with "
           "the tick Wake and without. The page with it must hold her trail and add at most 0.5 MB, the one without "
           "nothing of it; opened in Edge or Chrome when the PC has one, the page must draw the water with no error and "
           "have a button Wake beside Sea", order=1565)
def web3d_wake_line(ctx):
    from ...blender import animation, vessel_work, web3d, web3d_env, web3d_wake
    from ...core import web3d_env as env
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    vessel_work.set_up_test_model(scene)
    w = scene.fresing.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    _check(web3d_wake.has(scene) and w.env_wake, "the panel has no tick Wake although the boat sails")

    def save(name, on):
        out = web3d.export(scene, os.path.join(ctx.work, "web3d", f"{name}.glb"), size=256, light="LIVE",
                           surroundings=dict(web3d_env.choice(scene), wake=on, sea_detail=False))
        with open(out["html"], encoding="utf-8") as fh:
            return out, fh.read(), os.path.getsize(out["html"])
    live = env.page_settings(save("Workboat straight web 3D", True)[1])["wake"]
    _check(live["kind"] == "STRAIGHT", "one course at one speed must need no picture")
    anim = scene.fresing.animations.add()
    anim.name, anim.tail = "PC check wake page", 4.0
    blk = anim.blocks.add()
    blk.kind, blk.start, blk.duration, blk.vw_mode = "VESSEL", 4.0, 4.0, "STILL"
    animation.bake(scene, anim)
    w.animation_shown = True
    _out, bare, least = save("Workboat without wake web 3D", False)
    _check("FRWake" not in bare and "wake" not in env.page_settings(bare), "unticked, the page still holds the wake")
    out, page, size = save("Workboat web 3D", True)
    _check(env.page_settings(page)["wake"]["kind"] == "MAP", "the film with a stop has no trail on the page")
    more = (size - least) / 1e3
    _check(more < 500.0, f"the wake adds {more:.0f} kB to the page (at most 500)")
    ctx.metric("the wake in the page", more, "kB")
    note = "no Edge or Chrome on this PC: the page itself was not opened"
    browser = env.find_browser()
    if browser:
        got = _web_page(out["html"], browser, "auto=0&frames=3", seconds=120)
        _check(got["state"].startswith("ready"), f"the page did not get ready: {got['state'][:200]}")
        _check((got["player"] or {}).get("items", [])[:2] == ["sea", "wake"], "the page has no Wake beside Sea")
        note = f"opened without a window in {os.path.basename(browser)}: {got['state']}" + env.tries_note(got)
    return f"the wake adds {more:.0f} kB; unticked nothing of it; {note}"


@line("web3d.sail", "Web 3D model: a vessel that sails and things that float on the page", "0.2.688",
      what="Task 0844b: a workboat (test model) sails past three floating containers: saved as a web 3D page with the tick "
           "Sailing vessels and without. On the page with it every part must stand within 1 cm of where the app has it at five "
           "moments, the page without must hold nothing of it; opened in Edge or Chrome when the PC has one, the page "
           "must draw it with no error and have a button Sailing vessels", order=1566)
def web3d_sail_line(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, build, float_example, web3d, web3d_env, web3d_sail
    from ...core import web3d as core, web3d_env as env, web3d_sail as sail
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    got = float_example.set_up_bumps(scene, build.model_roots(scene)[0])
    got["animation"].blocks[0].duration = 6.0
    animation.bake(scene, got["animation"])
    w = scene.fresing.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    w.animation_shown = True
    _check(web3d_sail.has(scene) and web3d_sail.goes(scene), "the panel has no tick Sailing vessels although the boat sails")

    def save(name, on):
        job = web3d.Job(scene, os.path.join(ctx.work, "web3d", f"{name}.glb"), size=256, hide_names=False, light="LIVE",
                        animation=True, surroundings=dict(web3d_env.choice(scene), sail=on, sea_detail=False))
        out = job.run()
        with open(out["html"], encoding="utf-8") as fh:
            return job, out, fh.read()
    _job, bare, text = save("Boat lies web 3D", False)
    _check("FRSail" not in text and "sail" not in env.page_settings(text), "unticked, the page still holds it")
    job, out, text = save("Boat sails web 3D", True)
    st = env.page_settings(text)
    block = st.get("sail")
    _check(block and len(block["ships"]) == 1 and len(block["floats"]) == 3, "the boat and its containers are not on the page")
    with open(out["path"], "rb") as fh:
        doc = core.read_glb(fh.read())[0]
    still = {ob.name: (np.array(doc["nodes"][k]["matrix"], float).reshape(4, 4).T, (doc["nodes"][k].get("extras") or {}).get("fr_vm", ""))
             for ob, k in job._nodes if "matrix" in doc["nodes"][k]}
    _check(len(still) > 3, "too few parts to compare")
    worst, fps = 0.0, scene.render.fps / scene.render.fps_base
    for part in (0.0, 0.2, 0.45, 0.7, 1.0):
        f = scene.frame_start + round(part * (scene.frame_end - scene.frame_start))
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for name, (M, group) in still.items():
            ob = scene.objects[name]
            G = sail.matrix(block, st.get("vessel"), group, (f - scene.frame_start) / fps) @ M
            worst = max(worst, float(np.abs(G[:3, 3] - np.array(ob.matrix_world)[:3, 3]).max()))
    scene.frame_set(scene.frame_start)
    _check(worst < 0.01, f"a part on the page is {worst * 100:.1f} cm from its place in the app (at most 1 cm)")
    more = (os.path.getsize(out["html"]) - os.path.getsize(bare["html"])) / 1e3
    ctx.metric("the vessels in the page", more, "kB")
    note = "no Edge or Chrome on this PC: the page itself was not opened"
    browser = env.find_browser()
    if browser:
        seen = _web_page(out["html"], browser, "auto=0&frames=3", seconds=120)
        _check(seen["state"].startswith("ready"), f"the page did not get ready: {seen['state'][:200]}")
        _check("sail" in (seen["player"] or {}).get("items", []), "the page has no switch Sailing vessels")
        note = f"opened without a window in {os.path.basename(browser)}: {seen['state']}" + env.tries_note(seen)
    return (f"the boat goes {block['far']:.0f} m on the page, every part within {worst * 1000:.1f} mm of the app; it adds "
            f"{more:.0f} kB, unticked nothing; {note}")


@line("web3d.milling", "Web 3D model: the milled block is cut on the page as the program plays", "0.2.441",
      what="The mill's bit cuts a slot into the block; the project saved as a web 3D model with its animation: the "
           "page gets the block whole at the first frame and cut at every frame after, the same as the app's own cut "
           "(the slot's volume within 6 %)", order=1600)
def web3d_milling(ctx):
    import numpy as np

    from ...blender import machining, web3d
    from ...core import web3d as core
    from ...core import web3d_stock as S
    scene, frames, _stock = _mill_scene(ctx)
    machining.sample(scene)
    scene.frame_set(scene.frame_start)
    out = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Milled web 3D.glb"), size=512, animation=True,
                    page=False, light="LIVE").run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, binary = core.read_glb(data)
    specs = [nd["extras"]["fr_stock"] for nd in doc["nodes"] if (nd.get("extras") or {}).get("fr_stock")]
    _check(len(specs) == 1, f"{len(specs)} milled blocks in the file, not 1")
    sp = specs[0]
    a = {k: core.accessor_array(doc, binary, sp[k]).ravel() for k in ("h0", "ev", "fo")}
    a = {"h0": a["h0"].astype(np.uint16), "ev": a["ev"].astype(np.uint32), "fo": a["fo"].astype(np.uint32)}
    _check(sp["n"] == frames, f"the page has {sp['n']} frames of the block, the animation {frames}")
    _check(S.removed_volume(sp, a, 0) == 0.0, "the block is not whole at the first frame")
    want = (50 * 10 + np.pi * 25) * 5 * 1e-9                   # the slot: 50 mm along X, Ø10, 5 mm deep
    got = S.removed_volume(sp, a, sp["n"] - 1)
    _check(abs(got - want) < 0.06 * want, f"the page's slot is {got * 1e6:.1f} cm³, the app's {want * 1e6:.1f} cm³")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("block", out["stock"]["seconds"], "s")
    return (f"{out['text']}; the block on a {sp['nx']} x {sp['ny']} grid, {out['stock']['changes']:,} changes over "
            f"{frames} frames, slot {got * 1e6:.1f} cm³ (app {want * 1e6:.1f})")
