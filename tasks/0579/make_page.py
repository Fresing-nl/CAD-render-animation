"""Task 0579: writes the pick page tasks/0579_page/index.html (one file: pictures, the test video and the clips inside).

    ~/venv/bin/python tasks/0579/make_page.py <render dir> [numbers json …]

<render dir> holds proto_panel.py's pictures (glass_*, light_*, state_*, still_*, lineup_*, face_*, clip_*.mp4).
"""
from __future__ import annotations

import base64
import io
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(HERE), "0579_page", "index.html")
R = sys.argv[1]
NUM = {}
for p in sys.argv[2:]:
    NUM.update(json.load(open(p)))


def jpg(name, width=None, q=82, crop=None):
    p = os.path.join(R, name)
    if not os.path.exists(p):
        return ""
    im = Image.open(p).convert("RGB")
    if crop:
        im = im.crop(crop)
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def mp4(path):
    if not os.path.exists(path):
        return ""
    return "data:video/mp4;base64," + base64.b64encode(open(path, "rb").read()).decode()


def img(name, alt, width=None, cls="", crop=None):
    s = jpg(name, width, crop=crop)
    if not s:
        return f'<div class="missing">{alt} (not rendered)</div>'
    return f'<figure class="{cls}"><img src="{s}" alt="{alt}"><figcaption>{alt}</figcaption></figure>'


GLASS = [("matt", "Matt / anti-glare"), ("glossy", "Normal glass (glossy)"), ("film", "Touch film (plastic)"),
         ("rugged", "Rugged cover glass (4 mm gap)"), ("dark", "Dark-tinted / privacy"),
         ("bare", "No glass (bare panel)")]


def glass_grid():
    out = []
    for k, t in GLASS:
        out.append('<div class="gcell">' + img(f"glass_{k}_cycles.png", t, 640) +
                   '<div class="crops">' + img(f"glass_{k}_cycles_crop.png", "100 % – monitor", 420) +
                   img(f"glass_{k}_cycles_crop2.png", "100 % – touch panel", 420) + "</div></div>")
    return "\n".join(out)


def light_grid():
    rows = []
    for light, t in (("day", "Day hall"), ("night", "Night"), ("outdoors", "Outdoors, sun")):
        cells = "".join(img(f"light_{light}_{s}_cycles.png", f"{t} · strength {s}", 420) for s in ("1", "2.5", "6"))
        rows.append(f'<div class="row3">{cells}</div>')
    return "\n".join(rows)


def choice(n, title, opts, intro=""):
    h = f'<div class="choice"><h3>{n} · {title}</h3>' + (f"<p class=\"intro\">{intro}</p>" if intro else "")
    for i, (val, label, text) in enumerate(opts):
        star = '<span class="star">★</span> ' if i == 0 else ""
        chk = " checked" if i == 0 else ""
        h += (f'<div class="opt"><label><input type="radio" name="q{n}" value="{val}"{chk}> {star}{label}</label>'
              f"<p>{text}</p></div>")
    return h + "</div>"


PICKS = [
    ("Where the video file lives", [
        ("inside", "Inside the project – up to 100 MB; beside it above that",
         "Blender 5.2.3 cannot keep a movie packed (it says “packed”, the file grows, and after opening the project "
         "again the screen is pink – measured). The app keeps the video's bytes in the project anyway (a hidden "
         "carrier picture: same SHA-256 after reopening) and writes them to its cache when the project opens. One "
         "file to send to a client; every save and backup carries the video."),
        ("beside", "In a folder beside the project (“&lt;project&gt; screens”)",
         "Like the coolant cache: small project, but the folder must travel with it; Save As copies it."),
        ("link", "Where you picked it (a link)",
         "Least work, but the project breaks on another PC – the travel check would have to warn.")]),
    ("Frame rate and size", [
        ("as-is", "Keep the file as it is – frames follow the clock",
         "A 30 or 60 fps video in a 25 fps film plays at its own speed (keys on the offset, measured exact to one "
         "video frame). Above 1920 px wide the screen row offers “Make a lighter copy” (a 4K video adds ~0.28 s to "
         "every frame on 4 cores)."),
        ("convert", "Always convert on adding (film's fps, at most 1920 px)",
         "Simplest playback, but adding a video takes as long as the video and loses quality.")]),
    ("Which glass types", [
        ("six", "All six: matt, glossy, touch film, rugged cover, dark-tinted, no glass", "See the pictures above."),
        ("four", "Four: matt, glossy, rugged cover, no glass", "Fewer to choose from; the film and tint are subtle.")]),
    ("The glass a new screen gets", [
        ("by-kind", "By the kind of screen",
         "Matt on HMI panels, desk monitors and pendants (what industry uses); glossy on wall TVs and tablets."),
        ("matt", "Always matt", "Calm everywhere, never a white lamp across the picture."),
        ("glossy", "Always glossy", "Most “showroom”, but lamps and windows cross the picture.")]),
    ("How bright a screen shines", [
        ("auto", "From the scene's light, with a Brightness slider",
         "The app picks the strength from the light look (pictures: ~2.5 in a day hall, ~1 at night, ~6 in the sun), "
         "the slider multiplies it."),
        ("fixed", "One number per screen", "The user sets it; a night scene with a day value glares.")]),
    ("A screen on a face", [
        ("fit-then-drag", "Click a face – the largest rectangle of the chosen shape, then drag its corners",
         "16:9, 16:10, 4:3, 21:9 or own. Dragging a corner keeps the shape (Shift: free), snaps to the face's edges "
         "and corners, never leaves the face. A face that is not a rectangle gets the largest rectangle that fits."),
        ("whole-face", "The whole face is the screen", "No corners to drag; only for faces that are rectangles."),
        ("numbers", "Sizes and offsets typed in", "As decals today, no dragging.")]),
    ("A video whose shape differs from the screen's", [
        ("fit", "Fit – the whole video, black bars", "Nothing cut off; bars where the shapes differ."),
        ("fill", "Fill – no bars, edges cut off", "The screen is full; a strip of the video is lost."),
        ("stretch", "Stretch", "Full and whole, but circles become ovals.")]),
    ("Ready-made screens – what comes first", [
        ("monitor-first", "The single monitor you size, in five styles; then the control desk; then the video wall",
         "One maker: desktop, HMI panel, wall TV, handheld pendant / tablet, small status display – diagonal in "
         "inches or mm and the shape. The desk with 2–3 screens and the wall of screens use it."),
        ("all", "All ready-made screens in one build", "Longer before anything ships.")]),
    ("How a ready-made screen is built", [
        ("code", "By the app's code from its size",
         "Bezel, depth and buttons keep their millimetres: a 7\" panel's 17 mm frame, a 55\" TV's 13 mm. A model "
         "scaled 3x would give the 21\" panel a 51 mm frame. Pack models can later dress the same sizes."),
        ("pack-scaled", "A model from the assets pack, scaled", "Prettier at its own size, wrong at others.")]),
    ("Start and pause – first build", [
        ("steps-now", "A “Screen” step now (play from …, pause, go on, picture, standby, off); lead-motion pages later",
         "Each screen also has a row: its video, start at, loop, speed. Proven: keys on the offset give the exact "
         "frame in renders, the background queue and both engines; no Python while playing."),
        ("steps-and-pages", "Steps and lead-motion pages together",
         "The HMI shows the page of a lead motion's stop (“Boom up” page). Needs 0572's stops; a bigger first build."),
        ("row-only", "Only the row (the video plays from a time), no steps", "No pause; smallest build.")]),
    ("Screen colours under the app's AgX look", [
        ("accept", "Keep AgX – the screen looks photographed",
         "AgX (the app's view) fades bright, saturated colours toward white: the HMI's green 58·198·119 renders "
         "102·174·125 at strength 1 and 158·208·172 at 2.5. A camera photographing a real screen does the same. "
         "Measured: no saturation, level or AgX-Punchy setting brings the colours back (best mean error 17 against 13 "
         "plain) – so the app keeps the brightness modest (the auto values) and accepts it."),
        ("standard-closeups", "A “True screen colours” tick for close-ups (Standard view for that render)",
         "Colours within 2 of the video at strength 1 (measured), but the whole picture changes: the machine's "
         "highlights look harsher. Per camera / saved shot."),
        ("dim", "Always keep screens dim (strength ≈ 1)", "Closest colours under AgX, but a day hall makes them "
         "look switched half off.")]),
    ("A screen that is on but not playing", [
        ("standby-app", "A calm standby picture made by the app (“Ready”)", "As in the pictures; no set-up."),
        ("dark", "Dark glass", "As “off”."),
        ("own", "A picture of your own", "A still per screen.")]),
    ("Client view", [
        ("with-animation", "Screens play with the animation, plus one Play / Pause of all screens",
         "The Client view's play key already plays the animation; the extra button pauses only the screens and is "
         "never saved."),
        ("animation-only", "Only with the animation", "Nothing new in the Client view.")]),
    ("The 3D page", [
        ("later", "Decide later; meanwhile the screen shows a still on the page",
         "Measured: a one-file page plays a muted video from inside itself (H.264, VP9 and AV1), a seek takes "
         "~75 ms. A 10 s 720p video is ~0.8 MB (+33 % inside the page)."),
        ("video", "A short video on the page (≤ 20 s, ≤ 8 MB a screen, 720p)",
         "Follows the Film's time when the Film plays; loops otherwise."),
        ("still", "Always a still", "Smallest page.")]),
    ("A glow round a bright screen at night", [
        ("none", "No glow – the screen lights the room",
         "Cycles already lights the desk with the screen (pictures: Night)."),
        ("soft", "A soft glow (the compositor's Glare)", "Prettier at night; one more setting and a few ms a frame.")]),
    ("Sound", [
        ("later", "Later",
         "Blender renders no sound from a picture on a surface: sound would be a sound strip in the video editor, cut "
         "and silenced with the Screen steps – its own task."),
        ("with-video", "With the first build", "Longer first build.")]),
]


def main():
    num = NUM
    vid = mp4(os.path.join(HERE, "hmi_720p25.mp4"))
    stand = jpg(os.path.join(HERE, "standby.png"), 640)
    clip_c = mp4(os.path.join(R, "clip_cycles.mp4"))
    clip_e = mp4(os.path.join(R, "clip_eevee.mp4"))
    cost = """<div class="scroll"><table><tr><th>Screen(s) on the 4-core web machine, Cycles</th><th>added per frame</th></tr>
<tr><td>one 720p video</td><td>+35 ms</td></tr><tr><td>one 1080p</td><td>+88 ms</td></tr>
<tr><td>one 4K</td><td>+282 ms</td></tr><tr><td>four 1080p</td><td>+255 – 283 ms</td></tr>
<tr><td>a final frame of the desk (640 × 360, 16 samples, 4 screens)</td><td>%%CLIPMED%% s in all</td></tr></table></div>
<p class="note">Packing: Blender 5.2.3 loses a packed movie when the project is opened again (measured); the app keeps
the video's bytes in a hidden carrier picture instead (same bytes after reopening).</p>"""
    cost = cost.replace("%%CLIPMED%%", str(num.get("clip_median", "?")))
    picks_html = "\n".join(choice(i + 1, t, o) for i, (t, o) in enumerate(PICKS))
    n = len(PICKS)
    html = TEMPLATE
    rep = {
        "%%GLASS%%": glass_grid(), "%%LIGHT%%": light_grid(),
        "%%STATES%%": "".join(img(f"state_{s}_cycles.png", t, 640) for s, t in
                              (("off", "Off – dark glass"), ("standby", "On, no video – standby"),
                               ("video", "Playing"))),
        "%%STILLS%%": "".join(img(f"still_{t}s_cycles.png", c, 640) for t, c in
                              (("0", "0 s – plays from 0:00"), ("3", "3 s – paused at 2 s since 2 s"),
                               ("6", "6 s – went on at 4 s: shows 0:04")))
                      + "".join(img(f"state_{s}_eevee.png", "EEVEE · " + s, 640) for s in ("video",))
                      + "".join(img(f"still_{t}s_eevee.png", f"EEVEE · {t} s", 640) for t in ("3",)),
        "%%LINEUP%%": img("lineup_cycles.png", "Made by code from their size: 4.3\" status · 7\" HMI · 10\" pendant · "
                          "15.6\" HMI · 24\" desktop · 55\" wall – the red pole is 1.75 m", 1280, "wide"),
        "%%FACE%%": "".join(img(f"face_{k}_cycles.png", t, 360) for k, t in
                            (("fit_1.33", "4:3 screen · Fit"), ("fill_1.33", "4:3 · Fill"),
                             ("stretch_1.33", "4:3 · Stretch"), ("fit_2.33", "21:9 · Fit"),
                             ("L", "L-shaped face: largest 16:9 that fits"))),
        "%%VIDEO%%": vid, "%%STANDBY%%": stand,
        "%%CLIPS%%": "".join(f'<figure><video src="{s}" controls muted loop playsinline preload="metadata"></video>'
                             f"<figcaption>{t}</figcaption></figure>" for s, t in
                             ((clip_c, "Cycles, CPU · 10 s"), (clip_e, "EEVEE · 10 s")) if s),
        "%%PICKS%%": picks_html, "%%N%%": str(n), "%%COST%%": cost,
        "%%BUILD%%": BUILD,
    }
    for k, v in rep.items():
        html = html.replace(k, v)
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    open(PAGE, "w").write(html)
    print(PAGE, os.path.getsize(PAGE) // 1024, "KB")


BUILD = """<table>
<tr><th>Task</th><th>What</th><th>Files</th><th>Model</th><th>Waits for</th></tr>
<tr><td>S1 core</td><td>sizes, glass table, play plan → keys, fit / fill / stretch, rectangle on a face, corner drag
rules, tests (from tasks/0579/screen_core.py)</td><td>new <code>core/screens.py</code>, its tests</td>
<td>Opus · Medium</td><td>nothing – can run now, beside every lane</td></tr>
<tr><td>S2 screen on a face</td><td>the screen material, the screen item (per part / per copy, as decals), the
video's carrier + writing it out at open, the screen row, Add screen…, model update carry-over, travel words, tour stop,
PC check, guide</td><td>new <code>blender/screens.py</code>, <code>ops_screens.py</code>, <code>ui_screens.py</code>;
additive <code>props.py</code>, <code>reimport.py</code> (one call), <code>functions.py</code>, <code>places.py</code></td>
<td>Opus · High</td><td>S1; the decals lane free (shares the anchoring)</td></tr>
<tr><td>S3 corners</td><td>the corner-drag modal (handles, snapping, Shift = free)</td><td>new
<code>ops_screen_shape.py</code></td><td>Opus · Medium</td><td>S2</td></tr>
<tr><td>S4 Screen step</td><td>the step kind <code>SCREEN</code> (next free number at the end of
<code>BLOCK_KINDS</code>), its keys at Build, the step's box</td><td><code>props.py</code>, <code>animation.py</code>,
<code>ui_motion.py</code>, <code>blender/screens.py</code></td><td>Opus · High</td><td>S2; the animation lane free</td></tr>
<tr><td>S5 ready-made screens</td><td>the monitor maker (five styles), the control desk, the video wall; placing on
a surface / stand / arm; inches and mm</td><td>new <code>core/screen_models.py</code>, <code>blender/screen_models.py</code></td>
<td>Opus · Medium</td><td>S2 (S1 for sizes); pack twins later (Assets lane)</td></tr>
<tr><td>S6 Client view, pages</td><td>Play / Pause of all screens in the Client view; lead-motion pages (if picked)</td>
<td><code>lock.py</code> (ALLOWED), <code>lead_motions.py</code></td><td>Sonnet · Medium</td><td>S4; 0572b for pages</td></tr>
<tr><td>S7 3D page</td><td>only if picked: the video on the page</td><td><code>web3d.py</code>, <code>fr_page.js</code></td>
<td>Opus · Medium</td><td>S4; the Web 3D lane free</td></tr>
</table>"""

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0579 – A video playing on a screen</title>
<meta name="claude:search" content="A study pick page for showing a playing video on a screen in a 3D render: machine control panels, HMI touch screens, monitors on a control desk, a wall TV. Rendered comparison pictures of screen glass types (matt, glossy, touch film, rugged cover, tinted, none), brightness in day, night and sun, screen sizes, fitting a video onto a face, a working play / pause timeline mock-up and radio-button choices with a Copy bar.">
<style>
:root{color-scheme:light}
html,body{background:#fff;color:#1c2430}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1120px;margin:0 auto;padding:24px 24px 150px;line-height:1.45}
h1{font-size:26px;margin-bottom:4px}h2{margin-top:36px;font-size:20px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
.lead{color:#4a5566}
img,video{max-width:100%;height:auto;display:block;border-radius:4px;background:#222}
figure{margin:0}figcaption{font-size:13px;color:#4a5566;margin:3px 0 10px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.grid2{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.grid5{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}
.row3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.gcell{border:1px solid #e3e7ee;border-radius:6px;padding:8px;margin-bottom:10px}
.gcell .crops{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.glassgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.missing{font-size:13px;color:#888;border:1px dashed #ccc;padding:20px;text-align:center}
.choice{border:1px solid #d6dbe4;border-radius:6px;padding:12px 16px;margin:14px 0;background:#fff}
.choice h3{margin:0 0 6px;font-size:17px}.opt{margin:8px 0 8px 4px}.opt label{font-weight:600;cursor:pointer}
.opt p{margin:2px 0 0 24px;font-size:14px;color:#3d4757}.intro{font-size:14px;color:#3d4757;margin:0}
.star{color:#b06f00}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1c2430;color:#fff;padding:10px 20px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:5}
#bar code{flex:1;min-width:200px;background:#2c3646;color:#fff;padding:6px 10px;border-radius:4px;font-size:14px;overflow-x:auto;white-space:nowrap;user-select:all}
#bar input{width:220px;max-width:100%;padding:5px;background:#fff;color:#1c2430}
#bar button{padding:7px 16px;font-weight:600;cursor:pointer;background:#fff;color:#1c2430;border:0;border-radius:4px}
#bar small{color:#c3ccd9}
table{border-collapse:collapse;font-size:14px;margin:8px 0}td,th{border:1px solid #d6dbe4;padding:4px 8px;text-align:left;vertical-align:top}
th{background:#f3f5f9}.scroll{overflow-x:auto}
.mock{border:2px solid #c9d1dd;border-radius:8px;background:#f4f6f9;padding:12px;display:flex;gap:14px;flex-wrap:wrap}
.panel{background:#fff;border:1px solid #cfd6e0;border-radius:6px;padding:10px 12px;min-width:0}
.steps,.tv{flex:1 1 300px;min-width:0}
.steps h4,.tv h4{margin:0 0 8px;font-size:15px}
.ev{display:flex;gap:6px;align-items:center;font-size:14px;margin:4px 0;flex-wrap:wrap}
.ev select,.ev input{font:inherit;font-size:13px;padding:2px 4px;background:#fff;color:#1c2430;border:1px solid #b7c0cc;border-radius:4px}
.ev input{width:58px}
.btn{font:inherit;font-size:13px;padding:4px 9px;border:1px solid #b7c0cc;background:#fff;color:#1c2430;border-radius:4px;cursor:pointer}
.btn.blue{background:#2d6fb7;color:#fff;border-color:#2d6fb7}
.screenbox{position:relative;background:#111;border:10px solid #23272c;border-radius:6px;aspect-ratio:16/9}
.screenbox video,.screenbox img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;border-radius:0}
#state{font-size:14px;margin-top:6px;min-height:20px}
#t{width:100%;accent-color:#2d8a4e}
.note{font-size:13px;color:#5a6474}
@media (max-width:700px){body{padding:14px 12px 170px}.mock{padding:6px}.steps,.tv{flex-basis:100%}.grid3,.grid5,.row3,.glassgrid{grid-template-columns:1fr 1fr}.grid2{grid-template-columns:1fr}}
</style>
</head>
<body>
<h1>0579 – A video playing on a screen</h1>
<p class="lead">A video on a face you pick, or on a ready-made screen, that plays, pauses and goes on in renders and
animations – for machine controls and showing off a control system. Everything below was rendered in Blender 5.2.3
(Cycles on the processor, EEVEE where marked) on the 4-core web machine, with an invented control desk and an invented
HMI video made for this study. Pick below; ★ = recommended. The bar at the bottom copies your picks.</p>

<h2>Play, pause, go on – proven</h2>
<p>The video sits in an ordinary picture node of the screen's material. Its “offset” is keyed: while the video plays the
offset stands still, while it is paused the offset falls by one per frame. That gives the exact video frame in every
render – measured by reading a frame-number code printed in the video back from the render: 14 of 14 frames right
(play – pause – go on – jump), 7 of 7 in the desk scene, 27 of 27 when scrubbing backwards in random order. No Python
runs while playing, and it works in the background queue (Cycles) and in EEVEE.</p>
<div class="grid3">%%STILLS%%</div>

<h3>Try the rule</h3>
<div class="mock">
 <div class="panel steps"><h4>Screen steps on the time line</h4>
  <div id="evs"></div>
  <button class="btn" id="add">+ step</button> <button class="btn" id="reset">Example</button>
  <p class="note">The page uses the prototype's rule (tasks/0579/screen_core.py), checked against it frame by frame.</p>
 </div>
 <div class="panel tv"><h4>The screen</h4>
  <div class="screenbox"><video id="vid" src="%%VIDEO%%" muted playsinline preload="auto"></video>
   <img id="stb" src="%%STANDBY%%" alt="standby" style="display:none"><div id="blk" style="position:absolute;inset:0;background:#07090b;display:none"></div></div>
  <input type="range" id="t" min="0" max="250" value="0"><div id="state"></div>
  <button class="btn blue" id="play">▶ Play the film</button>
 </div>
</div>

<h2>The clip</h2>
<p>10 s, four screens, a camera that ends on the touch panel; the panel and monitors run their keys (pause from 2 to
4 s).</p>
<div class="grid2">%%CLIPS%%</div>

<h2>Glass types – same light</h2>
<p>Day hall: three light strips above, a tall window on the left. Each glass type is one setting of the same screen
(rugged = a separate cover pane 4 mm in front). Under each: 100 % crops of a 2560 px render.</p>
<div class="glassgrid">%%GLASS%%</div>

<h2>Brightness against the scene's light</h2>
<p>Matt glass; strength 1, 2.5 and 6 in a day hall, at night and outdoors in the sun.</p>
%%LIGHT%%

<h2>Off, standby, playing</h2>
<div class="grid3">%%STATES%%</div>

<h2>Ready-made sizes</h2>
%%LINEUP%%

<h2>On a picked face</h2>
<p>A 16:9 video on a 4:3 screen area: fit, fill, stretch; a 21:9 area; and a face that is not a rectangle.</p>
<div class="grid5">%%FACE%%</div>

<h2>What it costs</h2>
%%COST%%

<h2>Your picks</h2>
%%PICKS%%
<p><label>Anything else: <input id="note" style="width:70%"></label></p>

<h2>Build after the picks</h2>
<div class="scroll">%%BUILD%%</div>

<div id="bar"><b>0579</b><code id="out"></code><button id="copy">Copy</button><small id="fb"></small></div>

<script>
/* ---------- the play rule: screen_core.video_frame_at ---------- */
var FPS = 25, VFPS = 25, VFRAMES = 300, FILM = 250;
var OFF = 0, STANDBY = 1, VIDEO = 2, PICTURE = 3;
function frameAt(plan, f, raw) {
  var state = OFF, vpos = 0, playing = false, speed = 1, tAt = null;
  var ev = plan.events.map(function (e) { return {at: Math.floor(e.at * plan.film_fps + 0.5) / plan.film_fps, what: e.what,
    video_at: e.video_at, speed: e.speed || 1}; });
  ev.sort(function (a, b) { return a.at - b.at; });
  var t = (f - (plan.first_frame || 1)) / plan.film_fps;
  for (var i = 0; i < ev.length; i++) {
    var e = ev[i];
    if (e.at > t + 1e-9) break;
    if (playing) vpos += (e.at - tAt) * speed;
    tAt = e.at;
    if (e.what === "play") { state = VIDEO; playing = true; speed = e.speed; if (e.video_at !== null && e.video_at !== undefined) vpos = e.video_at; }
    else if (e.what === "pause") playing = false;
    else if (e.what === "go_on") { state = VIDEO; playing = true; }
    else if (e.what === "off" || e.what === "standby" || e.what === "picture") { playing = false; state = {off: OFF, standby: STANDBY, picture: PICTURE}[e.what]; }
  }
  if (playing) vpos += (t - tAt) * speed;
  var v = Math.floor(vpos * plan.video_fps + 1e-6);
  if (raw) return [state, v];
  if (plan.loop) v = ((v % plan.video_frames) + plan.video_frames) % plan.video_frames;
  else v = Math.max(0, Math.min(plan.video_frames - 1, v));
  return [state, v];
}
var EX = [{at: 0, what: "play", video_at: 0}, {at: 2, what: "pause"}, {at: 4, what: "go_on"}, {at: 8, what: "standby"}];
var events = JSON.parse(JSON.stringify(EX));
var WHAT = [["play", "Play from"], ["pause", "Pause"], ["go_on", "Go on"], ["standby", "Standby"], ["off", "Off"]];
function plan() { return {film_fps: FPS, video_fps: VFPS, video_frames: VFRAMES, first_frame: 1, loop: false, events: events}; }
function drawEvs() {
  var h = "";
  events.forEach(function (e, i) {
    h += '<div class="ev">at <input type="number" step="0.1" min="0" max="10" value="' + e.at + '" data-i="' + i + '" data-k="at"> s ' +
      '<select data-i="' + i + '" data-k="what">' + WHAT.map(function (w) { return '<option value="' + w[0] + '"' + (w[0] === e.what ? " selected" : "") + ">" + w[1] + "</option>"; }).join("") + "</select>" +
      (e.what === "play" ? ' <input type="number" step="0.1" min="0" max="12" value="' + (e.video_at || 0) + '" data-i="' + i + '" data-k="video_at"> s of the video' : "") +
      ' <button class="btn" data-del="' + i + '">✕</button></div>';
  });
  document.getElementById("evs").innerHTML = h;
  document.querySelectorAll("#evs input,#evs select").forEach(function (el) {
    el.addEventListener("change", function () {
      var e = events[+el.dataset.i], k = el.dataset.k;
      e[k] = k === "what" ? el.value : parseFloat(el.value) || 0;
      if (k === "what" && el.value === "play" && e.video_at === undefined) e.video_at = 0;
      drawEvs(); show();
    });
  });
  document.querySelectorAll("#evs [data-del]").forEach(function (b) { b.onclick = function () { events.splice(+b.dataset.del, 1); drawEvs(); show(); }; });
}
var vid = document.getElementById("vid"), sl = document.getElementById("t");
function show() {
  var f = +sl.value + 1, r = frameAt(plan(), f), s = r[0];
  document.getElementById("stb").style.display = s === STANDBY ? "block" : "none";
  document.getElementById("blk").style.display = s === OFF ? "block" : "none";
  vid.style.visibility = s === VIDEO ? "visible" : "hidden";
  if (s === VIDEO && vid.readyState >= 1) { var want = (r[1] + 0.5) / VFPS; if (Math.abs(vid.currentTime - want) > 0.02) vid.currentTime = want; }
  var nm = ["off", "standby", "playing", "picture"][s];
  var prev = f > 1 ? frameAt(plan(), f - 1)[1] : -1;
  if (s === VIDEO && prev === r[1] && f > 1) nm = "paused";
  document.getElementById("state").textContent = "Film " + ((f - 1) / FPS).toFixed(2) + " s · screen " + nm +
    (s === VIDEO ? " · video at " + (r[1] / VFPS).toFixed(2) + " s (frame " + r[1] + ")" : "");
}
sl.addEventListener("input", show);
vid.addEventListener("loadedmetadata", show);
document.getElementById("add").onclick = function () { events.push({at: 9, what: "go_on"}); drawEvs(); show(); };
document.getElementById("reset").onclick = function () { events = JSON.parse(JSON.stringify(EX)); drawEvs(); show(); };
var timer = null;
document.getElementById("play").onclick = function () {
  if (timer) { clearInterval(timer); timer = null; this.textContent = "▶ Play the film"; return; }
  if (+sl.value >= FILM - 1) sl.value = 0;
  this.textContent = "❚❚ Stop";
  var b = this;
  timer = setInterval(function () { sl.value = +sl.value + 1; show(); if (+sl.value >= FILM - 1) { clearInterval(timer); timer = null; b.textContent = "▶ Play the film"; } }, 40);
};
drawEvs(); show();

/* ---------- picks ---------- */
const N = %%N%%;
function line() {
  let s = "0579 pick:";
  for (let i = 1; i <= N; i++) { const r = document.querySelector('input[name=q' + i + ']:checked'); s += (i > 1 ? " ·" : "") + " " + i + " " + (r ? r.value : "-"); }
  const n = document.getElementById('note').value.trim(); return s + " · note: " + (n || "-");
}
function showPicks() { document.getElementById('out').textContent = line(); }
document.querySelectorAll('input[type=radio],#note').forEach(e => e.addEventListener('input', showPicks));
document.getElementById('copy').onclick = () => {
  const t = line(), b = document.getElementById('copy');
  const done = () => { b.textContent = "Copied"; setTimeout(() => b.textContent = "Copy", 1500) };
  const fallback = () => { const r = document.createRange(); r.selectNodeContents(document.getElementById('out')); const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    document.getElementById('fb').textContent = "Selected – press Ctrl+C"; };
  if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(done, fallback) } else { fallback() }
};
showPicks();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
