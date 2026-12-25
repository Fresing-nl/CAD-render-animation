"""The functions of the family "video" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

fn(id="animation.finishing", order=2370, task_ws=('sales', 'animator', 'video', "builder"), title="Video finishing: title, end card, captions", family="video",
   panel="FRESING_PT_finishing", prop="fin_title_on", guide="finishing", tour=("finishing",), lesson="lay_film:7", since="0.2.23")
fn(id="animation.lift_shares", order=2375, task_ws=('animator', 'video'), short="Crane shares", title="Each crane's share over a video", family="video",
   panel="FRESING_PT_finishing", prop="fin_lift", guide="lift-shares", tour=("multi_lift_film",), pccheck=("video.multi_lift",),
   since="0.2.616")   # task 0613d
fn(id="animation.cards", order=2380, task_ws=('animator', 'video'), short="Picture cards", title="Picture cards in a video", family="video", panel="FRESING_PT_cards",
   button="fresing.card_add", guide="pictures-music", tour=("finishing",), since="0.2.27")
fn(id="animation.music", order=2390, task_ws=('sales', 'animator', 'video'), title="Music under a video", family="video", panel="FRESING_PT_music",
   prop="music_on", guide="pictures-music", tour=("finishing",), pccheck=("video.labels",), lesson="ws_video:2", since="0.2.27")
fn(id="animation.labels", order=2400, task_ws=('animator', 'reviewer', 'video'), short="Labels", title="Labels with lines", family="video", panel="FRESING_PT_labels",
   button="fresing.callout_add", guide="labels", tour=("labels",), pccheck=("video.labels",), lesson="ws_animator:2", since="0.2.27")
fn(id="animation.brand", order=2410, task_ws=('sales', 'animator', 'video', "builder"), title="Brand kit & logo", family="video", panel="FRESING_PT_brand",
   button="fresing.brand_save", guide="brand-kit", tour=("finishing",), pccheck=("video.finishing", "video.cards"),
   lesson="lay_film:9", since="0.2.23", changed="0.2.671")
fn(id="animation.watermark", order=2420, task_ws=('sales', 'animator', 'video'), title="Watermark", family="video", panel="FRESING_PT_watermark", prop="wm_on",
   guide="watermark", tour=("finishing",), pccheck=("video.finishing",), since="0.2.23")
# task 0514 (user tests V4, V5): the finishing before the video, the e-mail clip
fn(id="animation.finish_in_view", order=2530, task_ws=('sales', 'animator', 'video', "builder"), short="In camera view", title="Labels, logo and title card shown in the camera view",
   family="video", panel="FRESING_PT_finishing", prop="finish_in_view", guide="finish-in-view", tour=("finishview",),
   pccheck=("video.email_clip",), since="0.2.384", changed="0.2.411")   # task 0559: the choice Still
