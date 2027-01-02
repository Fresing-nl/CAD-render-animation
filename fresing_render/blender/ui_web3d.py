"""Side panel: 5 Scene & Render > Web 3D model (task 0099). Same layout rules as ui.py."""

from __future__ import annotations

import os

import bpy

from . import units_fields as UF
from ..core import web3d as core
from . import animation, ui, vessel_motion, web3d, web3d_around, web3d_env, web3d_film, web3d_sail, web3d_wake
from .ui import BIG, MEDIUM, _has_project, _Panel, big, big_row, gap, header_status, hint, split_props, wrap


def _milling_note(scene) -> str:
    """Task 0575: a milled block goes onto the page cut as the program plays (with Animation in the file)."""
    from . import machining
    if not machining.is_active(scene):
        return ""
    return " Milling: the cut block is on the page as the program plays (with Animation; cuts from above only)."


class FRESING_PT_web3d(_Panel, bpy.types.Panel):
    bl_label = "Web 3D model"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon="WORLD")

    def draw_header_preset(self, context):
        w = web3d.settings(context.scene)
        if web3d.runtime(context.scene).get("running"):
            header_status(self.layout, "exporting")
        elif w.last_size and os.path.exists(w.last_path):
            header_status(self.layout, core.header(w.last_size))
        else:
            header_status(self.layout, "not exported")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        w = web3d.settings(scene)
        rt = web3d.runtime(scene)
        hint(layout, context, "A page of the machine as it is shown now, with its looks, in one file: it opens by "
                              "double-click in any web browser – drag to turn, scroll to zoom.")
        draw_export(layout, context, w, rt)
        draw_before(layout, context, scene)                          # task 0852n
        from . import ui_locations
        ui_locations.draw_save_to(layout, context, scene)            # task 0272
        gap(layout)
        col = split_props(layout)
        row = col.row(align=True)
        row.prop(w, "texture_size", text="Texture size", expand=True)
        col.prop(w, "hide_names", text="Hide part names")
        col.prop(w, "view_names", text="View names")
        draw_units_line(col, context)            # task 0536i: the page's numbers follow the project's choice
        draw_views(context, layout, scene, w)     # task 0336: tick which cameras become views
        col = split_props(layout)
        col.prop(w, "measure_faces", text="Faces for measuring")
        col.prop(w, "compress", text="Smaller file")
        built = animation.has_keys(scene)
        anim_on = web3d.include_animation(scene)  # task 0516 (S3): ticked by itself once the camera moves
        if built:
            col.prop(w, "animation_shown", text="Animation")
        else:                                     # task 0336 (0328 row 15): say why it is greyed, offer the Build
            row = col.split(factor=0.4, align=True)
            left = row.row()
            left.alignment = "RIGHT"
            left.label(text="Animation")
            row.operator("fresing.web3d_build", text="Build & play first", icon="PLAY")
        if built and web3d_film.camera(scene) is None:
            wrap(col, context, "No Film button: the built animation's camera does not move. To get one, pick an animation "
                      "whose camera moves (6 Animation), then Build & play first.", icon="SEQUENCE")
        if web3d_film.camera(scene) is not None:  # task 0252: the page's Film button and what it shows over it
            sub = col.column(align=True)
            sub.enabled = anim_on
            sub.prop(w, "film_captions", text="Film: captions")
            sub.prop(w, "film_labels", text="Film: labels")
            sub.prop(w, "film_cards", text="Film: title and end card")
            wrap(col, context, "The page gets a Film button: the motion seen through the video's camera"
                 + ("" if anim_on else " (tick Animation)") + ".", icon="SEQUENCE")
        from . import web3d_lead                  # task 0310: the lead motions as sliders on the page
        lms = [lm.name for lm in web3d_lead.wanted(scene)]
        lms += [v.name for v in getattr(scene.fresing, "exploded_views", [])]   # task 0480g: the exploded views too
        if lms:
            col.prop(w, "lead_sliders", text="Motion sliders")
            if w.lead_sliders:
                from ..core.words import plural
                shown = ", ".join(lms[:3]) + (", …" if len(lms) > 3 else "")
                wrap(col, context, f"Motions on the page ({plural(len(lms), 'slider')}): {shown}", icon="OPTIONS")
                if web3d_lead.rings_near(scene):                     # task 0857f: said before Export
                    wrap(col, context, "Closed ring: each slider moves it exactly. Two sliders used together can leave it a "
                                       "little open on the page; the animation and the film are exact.", icon="INFO")
        gap(layout)
        draw_surroundings(context, layout, w)
        draw_light(context, layout, w)
        draw_player(context, layout)

        gap(layout)
        from . import pattern                     # task 0798
        note = pattern.left_out_line(scene, "the web model") if pattern.has_light(scene) else ""
        if note:
            wrap(layout, context, note, icon="INFO")
        wrap(layout, context, "Not in the web model: edge wear, the shine along brushed or turned metal, tool marks, "
                              "the cutaway of parts (the sea's cut-away is on the page), chips and coolant (as at the frame shown)"
                              + ("." if w.env_mode == "PROJECT" else
                                 ", the surroundings (see Surroundings on the page).")
                              + _milling_note(scene), icon="INFO")
        if web3d.has_marine_looks():              # task 0161: those parts are baked one by one
            gap(layout)
            wrap(layout, context, "Marine looks (growth, streaks, worn blade edge) are baked part by part where the "
                                  "parts stand: slower, a bigger file; the line above says how fine.", icon="INFO")
            layout.label(text="Marine detail")
            layout.row(align=True).prop(w, "marine_detail", expand=True)
            est = web3d.marine_estimate(context.scene)
            if est:
                n, f = est["NORMAL"], est["FINE"]
                cur = est[w.marine_detail]
                from ..core.words import plural
                from . import lightbake
                text = (f"{w.marine_detail.capitalize()}: about {cur['mm']:.0f} mm per pixel, file about "
                        f"+{core.mb(cur['bytes'])}, {plural(cur.get('bakes', 0), 'part')} baked (copies share one), "
                        f"bake {lightbake.duration(cur['seconds'])} (estimate)")
                if w.marine_detail == "NORMAL" and f["mm"] < n["mm"] * 0.8:
                    text += (f". Fine: {f['mm']:.0f} mm per pixel, +{core.mb(f['bytes'] - n['bytes'])}, "
                             f"+{f['seconds'] - n['seconds']:.0f} s; heavier on phones")
                wrap(layout, context, text, inset=12, icon="TIME")


def units_text(scene) -> str:
    """Task 0536i: "Units for outputs: Imperial" – "As my units (Metric)" when the project keeps the user's own."""
    from . import units_choice as UC
    from ..core import units_store as S
    label = S.output_label(UC.output_text(scene))
    if label == "As my units":
        label += f" ({UC.store().label()})"
    return "Units for outputs: " + label


def draw_units_line(layout, context) -> None:
    """The export window's line on the units the page writes its numbers in, with a button to the project's choice
    (Settings > Units, 0536b's place)."""
    row = layout.row(align=True)
    row.label(text=units_text(context.scene), icon="DRIVER_DISTANCE")
    op = row.operator("fresing.settings", text="", icon="PREFERENCES")
    op.tab = "units"


def draw_export(layout, context, w, rt) -> None:
    """Export… (with Open page and the folder) or the progress – at the TOP of the panel (task 0393, 0380 row 16): the
    settings under it grow with the lead motions, the Film ticks and the views, and in the Make window (a fixed
    height) the buttons at the bottom lay half or wholly below its edge."""
    if rt.get("running"):
        row = big_row(layout, MEDIUM)
        row.label(text=f"{rt.get('text', 'Working')} … {rt.get('progress', 0.0) * 100:.0f}%", icon="SORTTIME")
        row.operator("fresing.web3d_cancel", text="Cancel", icon="CANCEL")
        return
    done = bool(w.last_text and (os.path.exists(w.last_path) or os.path.exists(w.last_html)))
    page = bool(done and w.last_html and os.path.exists(w.last_html))
    send = web3d.send_file(w) if page else ""             # task 0516: the one file to send (the page, or its .zip)
    row = big_row(layout, BIG)
    big(row, "fresing.web3d_export", "Export…", "EXPORT", BIG)   # through big(): tools/ui_test_panel.py spies on it
    sub = row.row(align=True)
    sub.enabled = page
    sub.operator("fresing.open_file", text="Open page", icon="URL").path = w.last_html if page else ""
    sub = row.row(align=True)
    sub.enabled = done
    sub.operator("fresing.show_in_folder", text="", icon="FILE_FOLDER").path = (send or w.last_path) if done else ""
    if done:
        from ..core import customer as outputs
        box = layout.box()
        box.label(text=os.path.basename(send or w.last_path), icon="FILE_3D")
        row = box.row(align=True)                          # task 0516 (S1): "Saved to … · Show in folder"
        row.label(text=outputs.saved_words(send or w.last_path).split(":")[0])
        row.operator("fresing.show_in_folder", text="Show in folder", icon="FILE_FOLDER").path = send or w.last_path
        if send.lower().endswith(".zip"):
            wrap(box, context, "The page is over 100 MB: send the .zip (the page packed).", inset=12, icon="INFO")
        wrap(box, context, w.last_text, inset=12)
    else:
        from . import render
        from ..core import customer as outputs
        line = outputs.where_line(render.finished_dir(context.scene), bool(bpy.data.filepath))
        if line:
            wrap(layout, context, line, icon="FILE_FOLDER")
    _caps_hint(layout, context, w)


def _estimate_line(layout, context, text, reserve, inset=0, alert=False):
    """Reserve the same number of wrapped lines while waiting and when the numbers arrive."""
    import textwrap
    width = ui._chars_per_line(context, inset + 22)
    col = wrap(layout, context, text, icon="TIME", inset=inset, alert=alert)
    for _ in range(len(textwrap.wrap(text, width)), len(textwrap.wrap(reserve, width))):
        col.label(text="", icon="BLANK1")


def draw_before(layout, context, scene) -> None:
    """Task 0852n: how long the export takes on this PC and what will not be on the page – two lines that are always
    there, so nothing moves when they change."""
    from ..core import web3d_around as core_around
    estimate = web3d_around.panel_time(scene)
    text = "Estimating export time…"
    if estimate is not None:
        lo, hi, known = estimate
        text = f"Export takes {core_around.span_words(lo, hi, known)}" + (
            ", as the last one on this PC went" if known else ": a range until this PC has made one")
    _estimate_line(layout, context, text, "Export takes 999 min – 9999 hours: a range until this PC has made one")
    left = web3d.left_before(scene)
    wrap(layout, context, f"Not on the page: {'; '.join(left)}" if left else "Not on the page: only the finest looks, "
         "named below", icon="INFO")


def _caps_hint(layout, context, w) -> None:
    """Task 0364: one grey line at the bottom when the pack's licence lowers something in this export."""
    from . import web3d_env
    scene = context.scene
    text = web3d_env.caps_line(scene, web3d_env.choice(scene) or web3d_env.plain_choice(scene), int(w.texture_size))
    if text:
        hint(layout, context, text)


def draw_views(context, layout, scene, w):
    """The fold "Page views" (task 0336, 0328 row 31): a tick per camera; folded, the header says how many
    and the line under it names them (task 0179: nothing goes out unseen)."""
    cams = web3d.all_cameras(scene)
    if not cams:
        return
    on = [ob for ob in cams if web3d.on_page(ob)]
    head, body = layout.panel("fr_web3d_views", default_closed=True)
    head.label(text="Page views")
    head.label(text=f"{len(on)} of {len(cams)}")
    numbered = w.view_names == "NUMBERED"
    if body is None:
        names = web3d.view_names(scene, numbered=numbered)
        if names:
            shown = ", ".join(names[:3]) + (", …" if len(names) > 3 else "")
            wrap(layout, context, f"On the page: {shown}", inset=12)
        else:
            wrap(layout, context, "No saved views on the page: open this fold to tick cameras.", inset=12)
        return
    col = body.column(align=True)
    k = 0
    for ob in cams:
        tick = web3d.on_page(ob)
        k += tick
        text = ob.name + (" (the app's)" if web3d.app_camera(ob) else "")
        if tick and numbered:
            text = f"View {k}: {text}"
        op = col.operator("fresing.web3d_view", text=text, emboss=False,
                          icon="CHECKBOX_HLT" if tick else "CHECKBOX_DEHLT")
        op.name = ob.name
    row = body.row(align=True)
    op = row.operator("fresing.web3d_view", text="All", icon="CHECKBOX_HLT")
    op.every, op.on = True, True
    op = row.operator("fresing.web3d_view", text="None", icon="CHECKBOX_DEHLT")
    op.every, op.on = True, False


PLAYER = (                                # task 0134: what the page offers the visitor (one short list)
    ("PREFERENCES", "Gear: surroundings on/off, quality, pictures a second, graphics card, auto-turn, sun"),
    ("PLAY", "Motion: Space plays and pauses, a time line to drag, speed ½× 1× 2×"),
    ("SEQUENCE", "Film: the motion seen through the video's camera (only with Animation ticked and a built "
                 "Animation camera); a drag leaves it, Film takes you back"),
    ("OPTIONS", "Motions: one slider per lead motion (top bar > Lead motions) with ▶ and Back to start; a slider "
                "pauses the animation, Play gives it back"),
    ("CAMERA_DATA", "Saved views: one per ticked camera (Page views), by its name or numbered (View names); "
                    "a phone (upright or sideways) shows one ‹ name › control and a list of all"),
    ("FULLSCREEN_ENTER", "Fullscreen (F), Reset view (R), Screenshot (S), Copy link to this view (L), keys (?)"),
    ("HIDE_ON", "Clean look (H): every control hidden, a faint button brings them back"),
    ("ERROR", "Says so when the browser draws without the graphics card, and how to fix it"),
)

def draw_player(context, layout):
    """The fold "On the page" (task 0134): what the exported page lets the visitor do."""
    head, body = layout.panel("fr_web3d_player", default_closed=True)
    head.label(text="On the page")
    if body is None:
        return
    for icon, text in PLAYER:
        wrap(body, context, text, icon=icon)
    wrap(body, context, "The page draws only when something moves, at most 60 pictures a second, and remembers "
                        "the visitor's choices.", inset=12)

def draw_light(context, layout, w):
    """The fold "Baked light" (task 0107): folded, its choice in the header."""
    head, body = layout.panel("fr_web3d_light", default_closed=not ui._OPEN_FOLDS)
    head.label(text="Light")
    head.label(text={"LIVE": "live", "SOFT": "soft light baked", "ALL": "all baked"}[w.light])
    if body is None:
        return
    body.prop(w, "light", text="")
    if w.light == "LIVE":
        wrap(body, context, "The page lights the parts itself: smallest file, fastest export.", inset=12)
        return
    body.label(text="Bake quality")
    body.row(align=True).prop(w, "light_quality", expand=True)
    col = split_props(body)
    col.prop(w, "light_texels", text="Points per metre")
    text, long = "Estimating bake time and file size…", False
    if web3d_around.panel_time(context.scene) is not None:
        est = web3d.light_estimate(context.scene)
        where = "graphics card" if est["gpu"] else "processor"
        long = web3d.long_bake(web3d_around.bake_seconds(est))
        known = web3d_around.light_time(context.scene, est)[2]
        text = (f"Bake {web3d_around.words(est)} on this PC's {where} "
                f"({'as its last one went' if known else 'a range: no bake on this PC yet'}), file about "
                f"+{core.mb(est['bytes'])}; {est['texels_per_m']:.0f} points per metre.")
    _estimate_line(body, context, text, "Bake 999 min – 9999 hours on this PC's graphics card "
                   "(a range: no bake on this PC yet), file about +9999.9 MB; 9999 points per metre.", 12, long)
    if web3d.needs_light_question(context.scene):
        wrap(body, context, "Everything baked: the shadows stay where they are while the parts or the vessel "
                            "move. Soft light baked keeps the sun's shadows moving.", inset=12, icon="ERROR")

def project_has_sea(scene) -> bool:
    """Task 0718 (0665 F7, owner's pick 3): the project has a sea, or a vessel that moves on one."""
    try:
        return bool(web3d_env.project_sea(scene) or vessel_motion.effective(scene))
    except Exception:  # noqa: BLE001 - a redraw never fails on it
        return False


def _start_as_project(scene) -> None:
    """A project with a sea starts the page's surroundings as "As in the project" – once a session, from a timer (a
    draw may not write); a visitor who picks None afterwards keeps it."""
    rt = web3d.runtime(scene)
    if rt.get("env_auto") or web3d.settings(scene).env_mode == "PROJECT":
        rt["env_auto"] = True
        return
    rt["env_auto"] = True
    name = scene.name
    bpy.app.timers.register(lambda: _set_project_mode(name), first_interval=0.05)


def _set_project_mode(name: str):
    sc = bpy.data.scenes.get(name)
    if sc is not None and web3d.settings(sc).env_mode == "NONE":
        web3d.settings(sc).env_mode = "PROJECT"          # its update fills the ticks from the project
    return None


def draw_around(col, scene, w) -> None:
    """Task 0852n: the ticks Ground, Hall, People and props, each with what it adds to the page and to the time."""
    from ..core import web3d_around as core_around
    est = web3d_around.estimate(scene)
    ratio = web3d_around.times().ratio.get("rest", 1.0)
    for key in core_around.TICKS:
        row = col.split(factor=0.56, align=True)
        row.use_property_split = False
        e = est[key]
        row.enabled = e is not None
        if key == "ground":
            row.prop(w, "env_ground", text="Ground")
        elif key == "hall":
            row.prop(w, "env_hall", text="Hall")
        else:
            row.prop(w, "env_people", text="People and props")
        row.label(text="none here" if e is None else
                  f"+{core.mb(e['bytes'])}, {core_around.adds_words(e['seconds'] * ratio)}")
    hint(col, bpy.context, f"Each says about what it adds. Round the machine at most {core_around.LIMIT_TRIANGLES:,} triangles and about "
                           f"{core_around.LIMIT_MB:.0f} MB go along; what is furthest stays behind first.")


def draw_surroundings(context, layout, w):
    """The fold "Surroundings on the page" (task 0106): folded, its state in the header."""
    scene = context.scene
    has_sea = project_has_sea(scene)
    head, body = layout.panel("fr_web3d_env", default_closed=not (ui._OPEN_FOLDS or has_sea))   # task 0718 (0665 F7)
    head.label(text="Surroundings on the page")
    if has_sea:
        _start_as_project(scene)
    if body is None:
        return
    body.row().prop(w, "env_mode", expand=True)
    if w.env_mode != "PROJECT":
        wrap(body, context, "The machine alone on a light background, as before.", inset=12)
        return
    col = split_props(body)
    col.prop(w, "env_sea", text="Sea")
    sub = col.row(align=True, heading="Waves")
    sub.use_property_split = False                    # (else the first button's text becomes the row's label)
    sub.enabled = w.env_sea
    typed = web3d_env.own_type(scene)                 # task 0407: the project's own ocean type, else Calm / Rough
    for state in (("TYPE",) if typed else ()) + ("CALM", "ROUGH"):
        sub.prop_enum(w, "env_sea_state", state, text="Project's" if state == "TYPE" else None)
    if typed:
        sub = col.row()
        sub.enabled = w.env_sea and w.env_sea_state == "TYPE"
        sub.prop(w, "env_sea_detail", text="Fine waves")
    if web3d_wake.has(scene):                         # task 0844a: only when the project's water shows one
        sub = col.row()
        sub.enabled = w.env_sea
        sub.prop(w, "env_wake", text="Wake")
    sub = col.row()
    sub.enabled = w.env_sea and vessel_motion.effective(scene)
    sub.prop(w, "env_vessel", text="Vessel motion")
    if web3d_sail.has(scene):                         # task 0844b: only when a vessel sails or something floats
        sub = col.row()
        sub.enabled = w.env_sea and w.env_vessel and web3d.include_animation(scene)
        sub.prop(w, "env_sail", text=web3d_sail.title(scene))
    draw_around(col, scene, w)
    col.prop(w, "env_sky", text="Sky")
    if w.env_sky:
        col.prop(w, "env_sky_source", text="Sky from")
        photo = web3d_env.light_kind(scene.fresing) not in ("SKY", "OVERCAST")
        if w.env_sky_source == "TIME" or not photo:
            sub = col.column(align=True)
            sub.enabled = w.env_sky_source == "TIME"
            UF.prop(sub, w, "env_sun_height", text="Sun height")
            sub.prop(w, "env_sun_direction", text="Sun direction")
            col.prop(w, "env_clouds", text="Clouds")
    row = col.row(align=True)
    row.prop(w, "env_haze", text="Haze")
    sub = row.row(align=True)
    sub.enabled = w.env_haze
    sub.prop(w, "env_haze_strength", text="")
    row = col.row(align=True)
    row.prop(w, "env_rain", text="Rain")
    sub = row.row(align=True)
    sub.enabled = w.env_rain
    sub.prop(w, "env_rain_strength", text="")
    col.prop(w, "env_shadows", text="Live sun shadows")
    body.label(text="Page quality")
    body.row(align=True).prop(w, "env_quality", expand=True)
    col = split_props(body)
    col.prop(w, "env_auto", text="Auto quality")
    body.operator("fresing.web3d_env_from_project", text="Take from the project", icon="FILE_REFRESH")


PANELS = (FRESING_PT_web3d,)
CLASSES = PANELS
