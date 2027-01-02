"""Side panel: 6 Animation > Finishing, Brand kit & logo, Watermark (task 0018; the last two moved here from
5 Scene & Render in task 0062, so the video finishing group sits together). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import brand
from ..core.words import plural
from . import animation, video, video_lift
from .ui import _has_project, _Panel, big_row, gap, header_status, hint, split_props, where, wrap


def _card_line(layout, context, s) -> None:
    """Task 0852i: what the title and end card look like, on a row that is always there."""
    logo = video._logo_path(s)
    if logo:
        video.look_later(logo)
    card = video.card_colours(s, load=False)
    chosen = s.is_property_set("brand_color1") or s.is_property_set("brand_color2")
    row = layout.row(align=True)
    if card.logo_bad or card.text_bad:
        what = "Logo, text" if card.logo_bad and card.text_bad else "Logo" if card.logo_bad else "Text"
        row.label(text=f"{what} will not read", icon="ERROR")
    else:
        ground = "light" if brand.luminance(brand.hex_to_rgb(card.ground)) > 0.4 else "dark"
        row.label(text=f"Cards: {ground}, " + ("your colours" if chosen else "picked for you"), icon="INFO")
    sub = row.row()
    sub.enabled = chosen
    sub.alignment = "RIGHT"
    sub.operator("fresing.brand_auto_colors", text="Auto")


class FRESING_PT_brand(_Panel, bpy.types.Panel):
    bl_label = "Brand kit & logo"
    bl_parent_id = "FRESING_PT_animation"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon="BOOKMARKS")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        header_status(self.layout, s.brand_name or ("logo" if s.brand_logo else "none"), limit=12)

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "One kit per company: logo, colours, font and contact line. The logo, title card, "
                              f"end card and captions of your videos use it ({where('finishing')}).")
        gap(layout)
        row = layout.row(align=True)
        row.prop(s, "brand_name", text="Kit")
        row.menu("FRESING_MT_brand_kits", text="", icon="DOWNARROW_HLT")
        col = split_props(layout)
        col.prop(s, "brand_logo", text="Logo")
        col.prop(s, "brand_color1", text="Card colour")
        col.prop(s, "brand_color2", text="Text colour")
        col.prop(s, "brand_font", text="Font")
        col.prop(s, "brand_contact", text="Contact")
        _card_line(layout, context, s)
        if s.brand_logo and not video._logo_path(s):
            wrap(layout, context, "The logo cannot be read: pick a PNG or JPG picture.", icon="ERROR", alert=True,
                 inset=12)
        gap(layout)
        row = layout.row(align=True)
        row.operator("fresing.brand_save", icon="EXPORT")
        row.operator("fresing.brand_delete", text="Delete", icon="TRASH")
        folder, shared, problem = video.kit_folder()
        if problem:
            wrap(layout, context, problem + ".", icon="ERROR", alert=True, inset=12)
        gap(layout, line=True)
        layout.label(text="Logo on still images")
        col = split_props(layout)
        col.prop(s, "still_logo", text="Corner")
        if s.still_logo != "NONE":
            col.prop(s, "still_logo_size", text="Size")
            if not video._logo_path(s):
                wrap(layout, context, "Add a logo above first.", icon="INFO", inset=12)


class FRESING_PT_watermark(_Panel, bpy.types.Panel):
    bl_label = "Watermark"
    bl_parent_id = "FRESING_PT_animation"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon="MOD_MASK")

    def draw_header_preset(self, context):
        on = context.scene.fresing.wm_on
        header_status(self.layout, "on" if on else "off", alert=on)       # red: the next renders carry it

    def draw(self, context):
        layout = self.layout
        s = context.scene.fresing
        hint(layout, context, "Words or a logo across the picture, for drafts you send before the final render. Every "
                              "queue job remembers whether it was added with the watermark on.")
        gap(layout)
        row = big_row(layout, 1.4)
        row.prop(s, "wm_on", text="Watermark on the next renders", toggle=True,
                 icon="CHECKBOX_HLT" if s.wm_on else "CHECKBOX_DEHLT")
        gap(layout)
        col = split_props(layout)
        col.prop(s, "wm_kind", text="Watermark")
        if s.wm_kind == "CUSTOM":
            col.prop(s, "wm_text", text="Own text")
        logo = s.wm_kind in ("FRESING_LOGO", "KIT_LOGO")
        if logo:
            col.prop(s, "wm_place", text="Place")
            col.prop(s, "wm_tint", text="Logo colour")
        col.prop(s, "wm_size", text="Size")
        col.prop(s, "wm_opacity", text="See-through")
        if s.wm_on and logo and not video.watermark_logo(s):
            wrap(layout, context, "The logo cannot be found: " + (f"add a PNG or JPG logo in {where('brand')}."
                 if s.wm_kind == "KIT_LOGO" else "the Fresing logo file is missing, repair the installation."),
                 icon="ERROR", alert=True, inset=12)
        elif s.wm_on and not logo and not video.watermark_words(s):
            wrap(layout, context, "Type your own words above.", icon="ERROR", alert=True, inset=12)


class FRESING_PT_finishing(_Panel, bpy.types.Panel):
    bl_label = "Finishing"
    bl_parent_id = "FRESING_PT_animation"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context) and animation.active(context.scene) is not None

    def draw_header(self, context):
        self.layout.label(icon="SEQUENCE")

    def draw_header_preset(self, context):
        a = animation.active(context.scene)
        if a is None:
            return
        n = sum((a.fin_logo != "NONE", a.fin_title_on, a.fin_end_on, a.fin_captions,
                 a.fin_lift and video_lift.has_lift(context.scene, a)))
        header_status(self.layout, f"{n} on" if n else "off")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        a = animation.active(scene)
        hint(layout, context, "Makes the MP4 ready to post or send. The look comes from the brand kit (Brand kit & "
                              "logo, below). Not in PNG frames.")
        gap(layout)
        col = split_props(layout)
        col.prop(a, "out_format", text="Shape")
        if a.out_format != "presentation":
            col.prop(a, "shape_fit", text="Framing")
        col.prop(a, "fin_logo", text="Logo")
        if a.fin_logo != "NONE":
            col.prop(a, "fin_logo_size", text="Logo size")
            if not video._logo_path(s):
                wrap(layout, context, f"No logo in the brand kit yet ({where('brand')}).",
                     icon="INFO", inset=12)
        gap(layout)
        col = layout.column(align=True)
        col.prop(a, "fin_title_on", text="Title card", toggle=True, icon="TEXT")
        if a.fin_title_on:
            sub = split_props(col)
            sub.prop(a, "fin_title", text="Title")
            sub.prop(a, "fin_subtitle", text="Subtitle")
            sub.prop(a, "fin_title_seconds", text="Seconds")
        col = layout.column(align=True)
        col.prop(a, "fin_end_on", text="End card", toggle=True, icon="IMAGE_RGB_ALPHA")
        if a.fin_end_on:
            sub = split_props(col)
            sub.prop(a, "fin_end_seconds", text="Seconds")
            if not s.brand_contact and not video._logo_path(s):
                wrap(col, context, "The end card shows the logo and the contact line of the brand kit; both are "
                                   "empty.", icon="INFO", inset=12)
        col = layout.column(align=True)
        col.prop(a, "fin_captions", text="Captions from the step labels", toggle=True, icon="ALIGN_CENTER")
        if a.fin_captions:
            n = len(video.steps_of(a))
            wrap(col, context, f"{plural(n, 'step')} with a label will get a caption. Type labels in 6 Animation "
                               "> the selected step.", icon="INFO", inset=12)
        if video_lift.has_lift(scene, a):                                # task 0613d
            layout.column(align=True).prop(a, "fin_lift", text="Each crane's share (multi-crane lift)", toggle=True,
                                           icon="MOD_LENGTH")
        gap(layout)
        draw_in_view(layout, context)                                    # task 0514 (V4)
        gap(layout)
        secs, frames, _cards = video.film_length(a)
        layout.label(text=f"Video: {secs:.1f} s ({plural(frames, 'frame')})", icon="TIME")


def draw_piece(layout, context, a) -> None:
    """Task 0513 (V2): Only a piece – From – to (s) and what it renders: "Renders 12.0 – 14.5 s (60 frames)"."""
    from ..core import estimate
    row = layout.row(align=True)
    row.prop(a, "piece_on", text="Only a piece of the film")
    if not a.piece_on:
        return
    row = layout.row(align=True)
    row.prop(a, "piece_from", text="From (s)")
    row.prop(a, "piece_to", text="To (s)")
    fps = animation.fps_of(a)
    frames = animation.frame_of(a, animation.length_seconds(a))
    layout.label(text=estimate.piece_words(a.piece_from, a.piece_to, fps, frames), icon="SEQ_STRIP_DUPLICATE")


def draw_quick_look(layout, context, a) -> None:
    """Task 0513 (V1): Quick look and its note; Open once one was made. Task 0852c: which look it draws; while it runs
    the same rows hold the progress with Cancel, the quick way and what it says about the time."""
    from ..core import quick_look as Q
    from . import quick_look
    s = context.scene.fresing
    job = quick_look.RUN["job"]
    row = layout.row(align=True)
    row.scale_y = 1.2
    if job is not None:
        row.progress(factor=job.progress, text=job.text)              # the whole width: its words are long
    else:
        look = quick_look.look_now(context)
        row.operator("fresing.make_quick_look", text=f"Quick look (MP4, {Q.LOOKS[look]})", icon="PLAY").name = a.name
        if s.last_quick_look:
            row.operator("fresing.open_file", text="", icon="FILE_MOVIE").path = s.last_quick_look
    row = layout.row(align=True)
    if job is not None:
        if job.solid_seconds is not None:
            row.operator("fresing.quick_look_solid", text=f"Solid: {Q.time_words(job.solid_seconds)}",
                         icon="SHADING_SOLID")
        row.operator("fresing.quick_look_cancel", text="Cancel", icon="CANCEL")
    else:
        for key, icon in ((Q.SOLID, "SHADING_SOLID"), (Q.MATERIAL, "MATERIAL")):
            row.operator("fresing.quick_look_look", text=Q.LOOKS[key], icon=icon, depress=key == look).look = key
    hint(layout, context, job.offer if job is not None and job.offer else quick_look.PANEL_NOTE)


def time_line(scene, a) -> tuple[str, str]:
    """(text, icon) of the line under Render animation. Task 0703 (the owner's 0559 line, 0663 S-a row 2): after the
    click the window says that it started and how far it is – "Rendering now: 23 % · 6 min left – said: about 14 min"
    – or where it waits; else the last time said, or what the button does first."""
    from . import estimate, film_check, queue, ui
    checking = film_check.line(scene)                    # task 0852h
    if checking:
        return checking, "VIEWZOOM"
    words = estimate.last_words("VIDEO:" + a.name)
    place = ui.where("FRESING_PT_queue")
    said = f" – said: {words}" if words else ""
    jobs = [j for j in scene.fresing.queue if j.kind == "ANIMATION" and j.animation == a.name
            and j.status in ("RUNNING", "WAITING")]
    run = next((j for j in jobs if j.status == "RUNNING"), None)
    if run is not None and queue.is_running(scene):
        return f"Rendering now: {queue.left_words(scene, run)}" + said, "RENDER_ANIMATION"
    wait = next((j for j in jobs if j.status == "WAITING"), None)
    if wait is not None:
        return f"Waiting in {place} ({queue.state_words(scene, wait)}){said}", "TIME"
    if words:
        return "Last estimate: " + words, "TIME"
    if estimate.active():
        return "Render animation says its time first, then renders in the background", "TIME"
    return f"Render animation renders in the background ({place})", "TIME"


def draw_time(layout, context, a) -> None:
    """Task 0513 (V3): the last time said for this video (one row that is always there: the panel stays still)."""
    text, icon = time_line(context.scene, a)
    layout.label(text=text, icon=icon)


CLASSES = (FRESING_PT_brand, FRESING_PT_watermark, FRESING_PT_finishing)


def draw_in_view(layout, context) -> None:
    """Task 0514 (V4): the finishing over the camera view – on / off, and which card to look at."""
    s = context.scene.fresing
    col = layout.column(align=True)
    col.prop(s, "finish_in_view", text="Show in the camera view", toggle=True, icon="HIDE_OFF")
    row = col.row(align=True)
    row.enabled = s.finish_in_view
    row.prop(s, "finish_card_view", expand=True)


def draw_email_clip(layout, context) -> None:
    """Task 0514 (V5): Short clip for e-mail – the button and what it makes."""
    from ..core import email_clip as EC
    row = layout.row(align=True)
    row.scale_y = 1.2
    row.operator("fresing.email_clip", text="Short clip for e-mail", icon="URL")
    from . import email_clip
    hint(layout, context, f"{EC.SECONDS:.0f} s at {email_clip.size_words(context.scene)} with your title card, end "
                          "card and logo: "
                          f"{EC.size_words(EC.total_seconds())}.")


def draw_time_test(box, context, a, expect=None) -> None:
    """Task 0559 (0550 F7, rows 9 / 10 / 28): the Video box's Time test – progress and Stop while it renders, its result
    greyed with "Changed – test again" once a setting differs from its own, and Quick look / From – to beside a result
    that says more than ~30 min (owner's pick P4 a). Task 0566: the Turntable and the Product video show it too;
    ``expect`` = (quality, width, height, frames) their windows will render with (the Turntable's own settings, before
    its animation is made again) – and they have no From – to, so the offer is left out there."""
    from ..core import estimate as E
    from . import animation, estimate, queue
    scene = context.scene
    test = queue.last_time_test(scene, a.name)
    if test is None:
        return
    if test.status in ("WAITING", "RUNNING"):
        if test.status == "RUNNING":
            words = E.test_progress(test.progress, queue.time_left(test), test.message)
            wrap(box, context, "Time test: " + words, icon="SORTTIME", inset=12)
            box.operator("fresing.queue_stop", text="Stop the Time test (Esc)", icon="CANCEL").now = True
        else:
            wrap(box, context, "Time test: " + (test.message or "waiting in the queue"), icon="SORTTIME", inset=12)
        return
    if test.status != "DONE":
        return
    if a.get(animation.TEST_OLD) == test.job_id:
        wrap(box, context, "Time test: a step changed since – run it again", icon="INFO", inset=12)
        return
    frames, piece = None, (0, 0)
    if expect is not None:
        quality, w, h, n = expect
    else:
        quality = a.quality
        w, h = estimate._video_size(a.out_format, a.out_resolution)
        fps, frames = estimate._film(a)
        piece = queue.piece_of(a)
        n = (piece[1] - piece[0] + 1) if piece and piece[0] else frames
    # task 0698 (0663 #7): a test of the whole film holds for its From – to piece, said for the piece's frames
    cards = 0 if piece and piece[0] else video.film_length(a)[2]        # task 0851b: a piece has no cards
    changed = E.test_changed(test.quality, test.message, quality, w, h, n, film_frames=frames,
                             test_piece=(test.piece_first, test.piece_last), piece=piece)
    if changed:
        col = box.column()
        col.enabled = False                                      # greyed: it is about another setting
        wrap(col, context, E.test_line(test.message, n, cards=cards), icon="CHECKMARK", inset=12)
        box.label(text=E.CHANGED, icon="INFO")
    else:
        wrap(box, context, E.test_line(test.message, n, cards=cards), icon="CHECKMARK", inset=12)
    if expect is None and E.test_is_long(test.message) and (not changed or a.piece_on):
        row = box.row(align=True)
        row.label(text="Too long?")
        row.operator("fresing.make_quick_look", text="Quick look", icon="PLAY").name = a.name
        row.prop(a, "piece_on", text="From – to", toggle=True)
        if a.piece_on:
            draw_piece(box, context, a)


def time_test_running(scene) -> bool:
    """A Time test of this project renders now (what Esc over the side panel stops)."""
    from . import queue
    try:
        return any(j.kind == "TEST" and j.status == "RUNNING" and queue.is_own(scene, j) for j in scene.fresing.queue)
    except (AttributeError, ReferenceError):
        return False


def draw_output_time_test(layout, context, a, output: str, expect) -> None:
    """Task 0566: the Time test of the Turntable / Product video – its button, then 0559's progress, Stop and result.
    ``a`` = the output's animation. Task 0851b: the button names the film it tests; the Product video's is only there
    once a product video is, the Turntable's makes its animation first."""
    from . import queue
    if a is None and output == "PRODUCT":
        return
    running = a is not None and queue.last_time_test(context.scene, a.name) is not None and \
        queue.last_time_test(context.scene, a.name).status in ("WAITING", "RUNNING")
    row = layout.row(align=True)
    row.enabled = not running
    op = row.operator("fresing.output_time_test", text=f"Time test: {a.name if a is not None else 'Turntable'}",
                      icon="SORTTIME")
    op.output = output
    if a is not None:
        draw_time_test(layout, context, a, expect)
