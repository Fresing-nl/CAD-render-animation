"""Task 0580: writes the pick page tasks/0580_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0580/make_page.py <real-app picture folder> <numbers json …>

<real-app picture folder> = proto_real.py's output (still_*, steer_*, path_*, ride_*, thumb_*.png, results.json).
"""
from __future__ import annotations

import base64
import html
import io
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(HERE), "0580_page", "index.html")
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


def fig(name, alt, width=None, crop=None, cls=""):
    s = jpg(name, width, crop=crop)
    if not s:
        return f'<div class="missing">{alt} (not rendered)</div>'
    return f'<figure class="{cls}"><img src="{s}" alt="{html.escape(alt)}"><figcaption>{alt}</figcaption></figure>'


# ---- the picks: (key, title, intro, [(value, label, text)], multi) – the first option is ★ ----
PICKS = [
    ("click", "What a click on a camera in the list does", "", [
        ("look", "The main view looks through it; the render camera stays as it is",
         "The 3D view gets its own camera (Blender's “local camera” of a view) – the scene is not touched. "
         "“Use for pictures” (or Render this view) makes it the render camera. Measured on the 11,228-part stress model: "
         "this click costs what a view change costs; switching the scene's camera costs ~0.8 s more on 4 cores, "
         "because Blender rebuilds the scene's relations (see Speed)."),
        ("render", "As today's ▶: it also becomes the scene's render camera",
         "One camera for everything, but each click rebuilds the scene's relations: 0.8 s at 11k parts, more at 100k."),
        ("eye", "Only move the view to the camera's eye (no camera view)",
         "Cheapest, but the picture's frame and the camera's exact lens are not shown.")]),
    ("rows", "What the list shows per camera", "", [
        ("picked-picture", "Names in groups; a small picture of the picked camera only",
         "The picture is made when a camera is picked and kept until it moves. A picture costs 50–170 ms on the test "
         "crane, but ~8 s on the 11k-part model on the web machine's software drawing – far less on a graphics card "
         "(not measured), still not something to make for 20 rows at once."),
        ("all-pictures", "A small picture on every row", "Nicest list, but on a big model it fills slowly."),
        ("names", "Names only", "Fastest; you see the view only by clicking.")]),
    ("take", "Take the current view", "", [
        ("exact", "Exactly what the 3D view shows, on the picked camera (one Ctrl+Z puts it back)",
         "0308's way (Render this view): the picture is fitted round the view. Proven in the real app: the camera at "
         "the view's eye within 0.004 mm, one Ctrl+Z exact. It works on any camera a step uses – a moved "
         "Fly-to camera is re-keyed at once (pick 6)."),
        ("today", "Today's “Where I look now” (a new camera, lens halved)",
         "Keeps 90 % of the view for a 16:9 picture and 71 % for A4 upright (the rest is cut off), and always makes a "
         "new camera.")]),
    ("move", "Moving a camera by hand", "", [
        ("steer", "Steer: the view takes the camera's place, you fly it, Done puts the camera there",
         "The picture's frame is drawn in the view while you steer, the app's own view moves (0564) work as always. "
         "Done = ONE undo step whatever you did; Esc puts it back. Proven in the real app: start 0 mm / 0°, three "
         "view moves, Done exact, one Ctrl+Z exact. Numbers (place, turn, lens) in a fold for exact work."),
        ("lock", "Blender's “Lock camera to view” switch",
         "Moves the camera with every view move. Measured: 3 moves needed 2 Ctrl+Z (Blender groups them), the first "
         "was 1 mm off, and in the Client view it does nothing (the cameras are locked there)."),
        ("numbers", "Numbers only", "Exact, but slow to find a good view.")]),
    ("gizmo", "Arrows on the camera in the view (drag to move / turn)", "", [
        ("later", "Later – Steer covers it", "Arrows on a camera far from the model are hard to reach."),
        ("now", "With the first build", "One more modal and drawing; Blender's own arrows are hidden outside Full access.")]),
    ("rekey", "A camera that a built animation uses is moved", "", [
        ("rekey", "The built camera follows at once (only the camera's keys are made again)",
         "Today a moved Fly-to camera leaves the built animation where it was, with no “out of date” mark (measured: "
         "0 mm moved, rebake does nothing for Cut / Move / Orbit). Keying only the camera: 7 ms on the crane, "
         "2.2 s on 11k parts (a whole camera-only Build there)."),
        ("stale", "Mark the animation out of date (Build again)", "The user builds when ready."),
        ("ask", "Ask each time", "One more question per move.")]),
    ("shots", "Saved scenes that use the camera", "", [
        ("follow", "They follow the camera (as today); the window lists them under “Used by”",
         "A saved scene points at its camera: moving the camera changes every saved scene that uses it. The list "
         "makes it visible; “Copy as a new camera” first when one should stay."),
        ("ask", "Ask “Change it for all N users, or make a copy?”", "Safer, one more step.")]),
    ("ride", "Ride along: Take the current view at any moment", "", [
        ("carry", "Allowed at any frame: the seat is carried back to where the part stands when the animation starts",
         "Measured on the crane, boom 40° up at 2.2 s: taken as it is the seat lands 513 mm and 31° off at Build; "
         "carried back it is exact (0 mm, 0°)."),
        ("start", "Only at the animation's first frame", "Simplest; the user goes to frame 1 first.")]),
    ("path", "A flying camera's points", "", [
        ("list", "A list in the window (Go to · = the current view · ×), Add the current view, the path drawn while the "
                 "window is open, plus 0528's Drag in the view",
         "Measured: a point set from the view in 19 ms in the real app; the built camera passes within 13 mm "
         "(frame sampling) without a new Build. Today only the LAST point can be removed (Remove last point)."),
        ("drag", "Only dragging in the view (today)", "No list, no exact point from the view.")]),
    ("app", "Cameras the app makes (turntable, product video, e-mail clip, the Animation camera)", "", [
        ("group", "Their own group “Made by the app”: look only, “Copy as my camera”",
         "Today they show among your cameras in 5 Scene & Render > Camera and go into “Make path from saved "
         "cameras”; the product video's are made again each time, the turntable's re-aimed at each Make – editing them "
         "is lost. The Animation camera is shown with its steps (“Moving cameras”)."),
        ("mixed", "Listed with yours (as today)", "Edits on them are lost at the next Make.")]),
    ("client", "In the Client view", "", [
        ("look", "Look only: click through cameras, Go to camera view; no Take, Steer or New",
         "The Client view already allows switching and saving scenes; moving cameras there would change the "
         "seller's project."),
        ("none", "Not in the Client view", "Clients use saved scenes."),
        ("full", "Everything", "Clients can rearrange cameras.")]),
    ("new", "Making a new camera", "", [
        ("menu", "One “New camera ▾” menu: From the current view · A standard view (Front, Iso …) · A move…",
         "“A move…” opens the ready-made moves (0313) as a Camera step with its camera. Every new camera is picked in "
         "the list at once."),
        ("buttons", "Today's grid of standard views + Where I look now", "Takes 4 rows; moves elsewhere.")]),
    ("lens", "Lens", "", [
        ("presets", "Field + presets 24 · 35 · 50 · 85 mm (wide → tele)", "One click for the usual looks; 0313 picked "
                    "the same idea (24/50/85/135)."),
        ("words", "Words: Wide · Normal · Close", "Plain, but hides the number."),
        ("field", "The field only", "As today.")]),
    ("layout", "How the window is laid out (shared with 0579b's Screens window)", "", [
        ("stacked", "The list on top, the picked camera below – a narrow window beside the view",
         "As Exploded views (440 px wide): the 3D view stays large, which matters while you steer or take the view. "
         "The pictures above are this layout (460 × 1080)."),
        ("side", "The list on the left, the picked camera on the right – a wide window",
         "Both visible without scrolling, but the window covers ~40 % of a 1920 px screen's view.")]),
    ("where", "Where the window opens from", "", [
        ("both", "5 Scene & Render > Camera (“Cameras…”) and a Camera step's box (“Edit in Cameras”)",
         "The Camera box keeps only the active camera's row and the button; the long row list moves into the window."),
        ("camera", "Only the Camera box", "The Camera step's box keeps its own fields.")]),
]

MOVES = [  # 0313's ranked short list – which come with the first build of “A move…”
    ("orbit", "Orbit (how far round, height, way, distance; the model or a part)", True),
    ("push", "Push in / Pull out to a clicked part", True),
    ("crane", "Crane up / down", True),
    ("hero", "Hero arc (low, wide lens)", True),
    ("slide", "Slide past", True),
    ("topdown", "Top-down to side", True),
    ("follow", "Follow a moving part (today's Ride along, chase / level / lag)", False),
    ("focus", "Focus pull (part to part)", False),
    ("flyover", "Fly-over", False),
    ("shake", "Shake on any move (handheld / walk / vehicle)", False),
]


def choice(n, key, title, intro, opts):
    h = f'<div class="choice" id="c-{key}"><h3>{n} · {title}</h3>' + (f'<p class="intro">{intro}</p>' if intro else "")
    for i, (val, label, text) in enumerate(opts):
        star = '<span class="star">★</span> ' if i == 0 else ""
        chk = " checked" if i == 0 else ""
        h += (f'<div class="opt"><label><input type="radio" name="{key}" value="{val}" data-n="{n}"{chk}> '
              f"{star}{label}</label><p>{text}</p></div>")
    return h + "</div>"


def moves_choice(n):
    rows = "".join(f'<label class="mv"><input type="checkbox" value="{k}"{" checked" if on else ""}> '
                   f'{"<span class=star>★</span> " if on else ""}{t}</label>' for k, t, on in MOVES)
    return (f'<div class="choice" id="c-moves"><h3>{n} · Ready-made moves in the first build of “A move…”</h3>'
            '<p class="intro">0313 ranked these (its page was never published; this replaces it). Each move only places '
            "the points of a Fly a path step plus an aim and a lens, so the window's point list edits every move. "
            "★ = the first six; the others follow.</p>" + f'<div class="mvs">{rows}</div></div>')


def num(path, default="?"):
    d = NUM
    for k in path.split("."):
        if not isinstance(d, dict) or k not in d:
            return default
        d = d[k]
    return d


def speed_table():
    def row(label, key, unit="ms", f=lambda v: v):
        a, b = num("stress." + key, None), num("ship100k." + key, None)
        fa = "–" if a is None else f"{f(a)} {unit}"
        fb = "–" if b is None else f"{f(b)} {unit}"
        return f"<tr><td>{label}</td><td class=n>{fa}</td><td class=n>{fb}</td></tr>"

    r1 = lambda v: round(v) if v >= 10 else round(v, 1)  # noqa: E731
    return ("<div class=scroll><table><tr><th>Bpy module, 4-core web machine, no graphics card</th>"
            "<th>stress model<br>11,228 parts</th><th>invented ship<br>98,933 parts (draft)</th></tr>"
            + row("Open the window: the list + what uses each camera", "open_window_list_ms", f=r1)
            + row("Click: scene's camera switched + one scene update (median)", "click_camera_ms_median", f=r1)
            + row("… an update when nothing changed", "update_nothing_ms_median", f=r1)
            + row("… a camera moved + one scene update (median)", "camera_moved_update_ms_median", f=r1)
            + row("Take the current view onto a camera (with the update)", "take_view_ms_median", f=r1)
            + row("Point of a flying camera = the view (the camera's keys only)", "path_point_from_view_ms",
                  f=lambda v: r1(sorted(v)[len(v) // 2]))
            + row("A camera-only animation built (Move to + Fly a path)", "build_camera_only_ms", f=r1)
            + row("One small picture (Workbench 192 × 108, software drawing)", "thumbnail_ms",
                  f=lambda v: r1(sorted(v)[len(v) // 2]))
            + "</table></div>")


def click_table():
    cs = NUM.get("click_real", {})
    if not cs:
        return ""
    names = [(m, t) for m, t in (("stress", "stress model 11,228 parts"), ("ship100k", "ship 98,933 parts")) if m in cs]
    head = "".join(f"<th>{t}: median<br>(above a plain redraw)</th>" for _m, t in names)
    rows = ""
    for k, t in (("a_scene_camera_ms", "a · the scene's render camera switched"),
                 ("b_view_camera_ms", "b · the view's own camera (★ pick 1)"),
                 ("c_view_to_eye_ms", "c · the view moved to the camera's eye")):
        cells = "".join(f"<td class=n>{cs[m][k][0] / 1000:.2f} s ({(cs[m][k][0] - cs[m]['redraw_only_ms']) / 1000:+.2f} s)</td>"
                        for m, _t in names)
        rows += f"<tr><td>{t}</td>{cells}</tr>"
    plain = "".join(f"<td class=n>{cs[m]['redraw_only_ms'] / 1000:.2f} s</td>" for m, _t in names)
    return ("<div class=scroll><table><tr><th>Real Blender 5.2.3, one click + one full redraw (software drawing, "
            f"1920 × 1080)</th>{head}</tr><tr><td>a plain redraw, nothing changed</td>{plain}</tr>{rows}</table></div>")


BUILD = """<div class=scroll><table>
<tr><th>Task</th><th>What</th><th>Files</th><th>Model</th><th>Waits for</th></tr>
<tr><td>W0 shared window</td><td>the “list on top, picked item below” function window both windows use: groups, a picked
row, a picture of the picked item, Used by rows with a jump arrow, its tests</td><td>new <code>blender/item_window.py</code>
(on top of <code>form_window</code>); Exploded views moves onto it later</td><td>Opus · Medium</td><td>nothing – whichever of
0580 / 0579b builds first makes it, the other uses it</td></tr>
<tr><td>C1 the Cameras window</td><td>list in groups (yours / moving / made by the app), click = the view's own camera,
Go to camera view, Use for pictures, Take the current view (exact), New camera ▾, lens + presets, fit, blur and sharp spot,
Used by + jump, Copy as my camera, Remove; the Camera box slimmed; Client view look only; tour stop, PC check, guide, lesson
step</td><td>new <code>blender/cameras_window.py</code>, <code>ops_cameras_window.py</code>, <code>ui_cameras_window.py</code>;
additive <code>cameras.py</code>, <code>lock.py</code> (ALLOWED), <code>functions.py</code>, <code>places.py</code>,
<code>form_window.WINDOWS</code></td><td>Opus · High</td><td>W0; the Scene &amp; Render lane free</td></tr>
<tr><td>C2 Steer</td><td>the steer modal: view at the camera's eye, the picture's frame drawn, Done = one undo step, Esc;
the app's view moves inside it</td><td>new <code>ops_camera_steer.py</code></td><td>Opus · High</td><td>C1</td></tr>
<tr><td>C3 moving cameras</td><td>the steps under the Animation camera, point list (Go to, = the current view, ×, Add after
the picked one), path drawn while the window is open, Ride's seat from the view carried back, Watch part pick; camera keys
made again when a used camera moves (all camera modes, not only Ride / Path / Watch)</td><td><code>camera_path.py</code>,
<code>rebake.py</code> (cameras), <code>blender/cameras_window.py</code></td><td>Opus · High</td><td>C1; the animation lane free
(<code>animation.py</code> only if re-keying needs it)</td></tr>
<tr><td>C4 “A move…”</td><td>0313's task A: the Camera move step with the ★ moves, exact arcs, end directions from the move;
opened from New camera ▾; lens presets</td><td>new <code>core/camera_moves.py</code>; <code>props.py</code>,
<code>ui_motion.py</code>, <code>animation.py</code> (shared)</td><td>Opus · High</td><td>C3</td></tr>
<tr><td>C5 the rest of 0313</td><td>Follow, focus pull, shake, fly-over; hand-over as plain keys</td><td><code>core/camera_moves.py</code>
and the step's box</td><td>Opus · Medium</td><td>C4</td></tr>
</table></div>"""


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0580 – The Cameras window</title>
<meta name="claude:search" content="A study pick page for a Cameras window in a 3D render app: a list of every camera to click through, a large Go to camera view button, Take the current view, steering a camera by flying the view, lens presets, and the points of flying and riding cameras. A clickable mock-up of the window beside screenshots of a working prototype on a small invented crane, measured speeds on big models, and radio-button choices with a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: the app's own dark tool window beside the view it steers
   PICTURE: the clickable window mock-up next to the real prototype's view
   COLOUR and TYPE: white page, the app's dark grey window, its green button, an amber star; system sans
   LAYOUT: one column up to 1120 px; the mock-up stacks on a phone */
:root{color-scheme:light}
html,body{background:#fff;color:#1c2430}
*{box-sizing:border-box;min-width:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1120px;margin:0 auto;padding:24px 24px 160px;line-height:1.5;overflow-x:clip}
h1{font-size:30px;line-height:1.1;margin:0 0 6px}h2{margin-top:38px;font-size:21px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
h3{font-size:17px}
.lead{color:#3d4757;max-width:820px}
img{max-width:100%;height:auto;display:block;border-radius:4px;background:#222}
figure{margin:0}figcaption{font-size:13px;color:#4a5566;margin:4px 0 12px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.missing{font-size:13px;color:#888;border:1px dashed #ccc;padding:20px;text-align:center}
.choice{border:1px solid #d6dbe4;border-radius:6px;padding:12px 16px;margin:14px 0}
.choice h3{margin:0 0 6px}.opt{margin:8px 0 8px 4px}.opt label,.mv{font-weight:600;cursor:pointer}
.opt p{margin:2px 0 0 26px;font-size:14px;color:#3d4757}.intro{font-size:14px;color:#3d4757;margin:0 0 6px}
.mvs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 16px}.mv{font-size:14px}
.star{color:#b06f00}
input[type=radio],input[type=checkbox]{width:18px;height:18px;vertical-align:-3px}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1c2430;color:#fff;padding:10px 20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;z-index:5}
#out{flex:1 1 300px;background:#2c3646;color:#fff;padding:6px 10px;border-radius:4px;font:13px/1.4 monospace;overflow-x:auto;white-space:nowrap;user-select:all}
#note{flex:1 1 200px;max-width:340px;padding:7px;font-size:16px;background:#fff;color:#1c2430;border:0;border-radius:4px}
#copy{padding:9px 18px;font-weight:600;font-size:15px;cursor:pointer;background:#fff;color:#1c2430;border:0;border-radius:4px}
#copied{color:#9fe0b3;font-size:13px;min-width:60px}
table{border-collapse:collapse;font-size:14px;margin:8px 0}td,th{border:1px solid #d6dbe4;padding:5px 8px;text-align:left;vertical-align:top}
th{background:#f3f5f9}td.n{text-align:right;white-space:nowrap}.scroll{overflow-x:auto}
.short li{margin:4px 0}
/* the mock-up */
.mock{display:flex;gap:12px;flex-wrap:wrap;background:#1d1d1d;border-radius:8px;padding:10px}
.win{flex:0 1 330px;background:#2b2b2b;color:#ddd;font:13px/1.35 Arial,sans-serif;border-radius:6px;padding:8px;border:1px solid #444}
.win .ttl{display:flex;justify-content:space-between;color:#eee;padding:2px 2px 8px}
.win .grp{color:#aaa;font-size:12px;margin:8px 2px 3px}
.row{display:flex;gap:6px;align-items:center;background:#545454;border-radius:3px;margin:2px 0;padding:5px 8px;cursor:pointer;color:#eee;border:0;width:100%;text-align:left;font:inherit;min-height:30px}
.row:hover{background:#646464}.row.on{background:#4a8a3a}
.row .s{margin-left:auto;color:#ccc;font-size:12px;white-space:nowrap}.row.sub{padding-left:22px;background:#4a4a4a}
.row.sub.on{background:#4a8a3a}.row.app{background:#3f3f3f;color:#bbb}
.box{background:#333;border-radius:4px;margin-top:8px;padding:8px}
.box .name{font-weight:bold;color:#fff;margin-bottom:6px}
.btn{display:block;width:100%;margin:3px 0;padding:7px;border:0;border-radius:3px;background:#555;color:#eee;font:inherit;cursor:pointer;min-height:32px}
.btn.go{background:#4a8a3a;color:#fff;font-weight:bold}.btn:hover{filter:brightness(1.15)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:4px}.four{display:grid;grid-template-columns:repeat(4,1fr);gap:3px}
.four .btn.on{background:#4a8a3a}
.hint{color:#9a9a9a;font-size:12px;margin:4px 0}
.used{display:flex;justify-content:space-between;gap:6px;color:#ccc;margin:3px 0}.used a{color:#9cc8ff;text-decoration:none;cursor:pointer}
.view{flex:1 1 420px;position:relative;background:#3a3a3a;border-radius:6px;overflow:hidden;min-height:260px;display:flex;align-items:flex-start;justify-content:center;padding-top:40px}
.view img{width:100%;height:auto;object-fit:contain;border-radius:0}
#vtag{position:absolute;left:10px;top:10px;background:rgba(0,0,0,.65);color:#fff;font-size:13px;padding:4px 8px;border-radius:4px;max-width:calc(100% - 20px)}
#toast{position:absolute;left:10px;right:10px;bottom:10px;background:rgba(20,40,20,.9);color:#cfeccf;font-size:13px;padding:6px 10px;border-radius:4px;display:none}
.thumb{width:100%;border-radius:3px;margin:4px 0}
@media (max-width:700px){body{padding:14px 12px 190px}h1{font-size:25px}.grid2,.grid3,.mvs{grid-template-columns:minmax(0,1fr)}.win,.view{flex-basis:100%}.view{min-height:200px}}
</style>
</head>
<body>
<h1>0580 – The Cameras window</h1>
<p class="lead">One window for every camera: click through them, place new ones, move them by flying the view, take the
current view, and edit the cameras that move – Fly to, Fly a path, Ride along. Everything below was tried in a real-Blender
prototype on the invented test crane (the window, Take, Steer, path points, the ride's seat) and timed on two big invented
models. ★ = recommended; the bar at the bottom copies your picks.</p>

<h2>In short</h2>
<ul class="short">
<li><b>Take the current view</b> today keeps only 90 % of the view for a 16:9 picture (71 % for A4 upright) and always makes a
<i>new</i> camera. The window's Take puts the <b>picked</b> camera exactly where the view is (0.004 mm), one Ctrl+Z puts it back.</li>
<li><b>Steer</b> (fly the view, Done) moved a camera 1.6 m in three view moves as <b>one</b> undo step; Blender's “Lock camera
to view” needed 2 Ctrl+Z for 3 moves and does nothing in the Client view.</li>
<li><b>A moved camera and a built animation:</b> today the built camera does not follow (0 mm) and nothing says it is out of
date. Re-keying only the camera takes 7 ms on the crane, ~2 s on 11k parts.</li>
<li><b>Ride along</b>: a seat taken from the view while the boom is up lands 513 mm / 31° off; carried back to the
animation's start it is exact.</li>
<li><b>Clicking through</b> must not switch the scene's render camera: on 11k parts that costs ~0.8 s per click (Blender
rebuilds the scene's relations); the view's own camera does not.</li>
<li>The window reuses the Exploded-views pattern (list on top, picked item below); with 0579b's Screens window it should share one
helper (W0 below).</li>
</ul>

<h2>Try the window</h2>
<p>Click the rows and buttons. The view on the right shows what the prototype showed (real screenshots from the test crane);
the line at the bottom of the view says what the real window would do.</p>
<div class="mock">
 <div class="win" id="win">
  <div class="ttl"><span>📷&#xFE0E; Cameras</span><span>✕</span></div>
  <div class="two"><span class="hint" style="margin:6px 2px">Click a camera to look through it</span><button class="btn" data-do="new">＋ New camera ▾</button></div>
  <div id="list"></div>
  <div class="box" id="box"></div>
 </div>
 <div class="view"><img id="vimg" alt="the view"><div id="vtag"></div><div id="toast"></div></div>
</div>

<h2>The prototype in the real app</h2>
<p>A real function window (the app's <code>form_window</code>, 460 × 1080) drawn by a prototype operator in the installed app,
2560 × 1440 under a virtual screen. Below each screen, the window at 100 %.</p>
<div class="grid2">
%%SHOTS%%
</div>

<h2>Speed on big models</h2>
<p>Measured on the 4-core web machine (Intel Xeon, no graphics card; Blender 5.2.3). Big models: the invented stress model
(11,228 parts) and the invented 100k-part ship (98,933 parts, draft import); no pictures of them.</p>
%%SPEED%%
%%CLICK%%
<p class="note">Opening the window is instant on both (a pass over the cameras and the steps, not over the parts). What costs
is anything that changes the scene's relations – switching the render camera – and the small pictures on a machine without a
graphics card. On the owner's RTX 3090 the pictures and redraws will be far faster (expectation, not measured).</p>

<h2>Your picks</h2>
%%PICKS%%

<h2>Build tasks</h2>
%%BUILD%%

<div id="bar"><code id="out"></code><input id="note" placeholder="note (optional)" aria-label="note"><button id="copy">Copy</button><span id="copied"></span></div>

<script>
{
const T = %%THUMBS%%;
const P = %%PICS%%;
const CAMS = [
 {id:"fr", g:"Your cameras", name:"Front right", used:[["Saved scene ‘Brochure’","5 Scene & Render > Saved scenes"]], t:0, lens:50},
 {id:"hl", g:"Your cameras", name:"Hero low", used:[["Saved scene ‘Hero shot’","5 Scene & Render > Saved scenes"],["Boom up · Fly to the hero view (4.0 s)","6 Animation – the step"]], t:1, lens:50},
 {id:"fa", g:"Your cameras", name:"From above", used:[], t:2, lens:35},
 {id:"ob", g:"Your cameras", name:"On the boom", used:[["Boom up · Rides on the boom (seat)","6 Animation – the step"]], t:3, lens:24},
 {id:"anim", g:"Moving cameras", name:"Boom up", s:"Animation camera", kind:"anim"},
 {id:"ride", g:"Moving cameras", name:"rides on BOOM", s:"0.0 s", kind:"ride", sub:1},
 {id:"path", g:"Moving cameras", name:"flies a path · 3 points", s:"2.0 s", kind:"path", sub:1},
 {id:"move", g:"Moving cameras", name:"flies to Hero low", s:"4.0 s", kind:"move", sub:1},
 {id:"tt", g:"Made by the app", name:"Turntable", s:"look only", kind:"app"},
 {id:"pv", g:"Made by the app", name:"Product video · spot 1", s:"look only", kind:"app"},
];
let pick = "hl", lens = {}, look = "";
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
function say(t){ const e=$("toast"); e.textContent=t; e.style.display="block"; }
function view(src, tag){ $("vimg").src = src; $("vtag").textContent = tag; }
function list(){
  let h="", g="";
  for (const c of CAMS){
    if (c.g!==g){ g=c.g; h+=`<div class="grp">${esc(g)}</div>`; }
    const cls = "row"+(c.sub?" sub":"")+(c.kind==="app"?" app":"")+(c.id===pick?" on":"");
    const s = c.s || (c.used&&c.used.length? `used by ${c.used.length}` : "");
    h+=`<button class="${cls}" data-pick="${c.id}">${esc(c.name)}<span class="s">${esc(s)}</span></button>`;
  }
  $("list").innerHTML=h;
}
function lensRow(c){
  const L = lens[c.id] || c.lens;
  return `<div class="hint">Lens ${L} mm</div><div class="four">`+[24,35,50,85].map(v=>`<button class="btn${v===L?" on":""}" data-lens="${v}">${v}</button>`).join("")+`</div>`;
}
function box(){
  const c = CAMS.find(x=>x.id===pick); let h="";
  if (!c.kind){
    h=`<div class="name">${esc(c.name)}</div><img class="thumb" src="${T[c.t]}" alt="">
    <button class="btn go" data-do="go">◉ Go to camera view</button>
    <div class="two"><button class="btn" data-do="take">⤓ Take the current view</button><button class="btn" data-do="steer">✋ Steer…</button></div>
    <div class="hint">Take: the camera jumps to where the 3D view looks now (Ctrl+Z puts it back). Steer: move the view, Done puts the camera there.</div>
    ${lensRow(c)}<div class="two"><button class="btn" data-do="fit">Fit the model</button><button class="btn" data-do="fitsel">Fit the selection</button></div>
    <div class="hint">▸ Place and turn (numbers) · ▸ Background blur · Sharp at</div>
    <div class="grp">Used by</div>${c.used.length?c.used.map(u=>`<div class="used"><span>${esc(u[0])}</span><a data-jump="${esc(u[1])}">→</a></div>`).join(""):'<div class="hint">nothing – free to move</div>'}
    <div class="two"><button class="btn" data-do="use">Use for pictures</button><button class="btn" data-do="copy">Copy as a new camera</button></div>`;
  } else if (c.kind==="anim"){
    h=`<div class="name">Animation “Boom up” – its camera</div><div class="hint">Built from the Camera steps below; pick a step to edit it. Look only.</div>
    <button class="btn go" data-do="go">◉ Go to camera view</button>`;
  } else if (c.kind==="path"){
    h=`<div class="name">The camera flies round, watching the trolley</div><div class="hint">Boom up · 2.0 – 4.0 s</div>
    <button class="btn go" data-do="go">◉ Go to camera view</button>
    ${[1,2,3].map(k=>`<div class="used"><span>Point ${k}</span><span><a data-pt="go${k}">Go to</a> · <a data-pt="set${k}">= the current view</a> · <a data-pt="x${k}">✕</a></span></div>`).join("")}
    <div class="two"><button class="btn" data-do="addpt">＋ Add the current view</button><button class="btn" data-do="drag">Drag in the view</button></div>
    <div class="hint">Look: at a part (TROLLEY) · ☐ Closed loop · Slow start · Slow stop</div>`;
  } else if (c.kind==="ride"){
    h=`<div class="name">The camera rides on the boom</div><div class="hint">Boom up · 0.0 – 2.0 s · Rides on: BOOM</div>
    <button class="btn go" data-do="go">◉ Go to camera view</button>
    <button class="btn" data-do="seat">⤓ Seat = the current view</button><img class="thumb" src="${T[3]}" alt="">
    <div class="hint">Works at any frame: the seat is carried back to where the boom stands when the animation starts.</div>`;
  } else if (c.kind==="move"){
    h=`<div class="name">Fly to the hero view</div><div class="hint">Boom up · 4.0 s · to the camera ‘Hero low’</div>
    <button class="btn go" data-do="go">◉ Go to camera view</button><button class="btn" data-do="tohero">Edit ‘Hero low’ ↑</button>
    <div class="hint">Moving ‘Hero low’ re-keys this step at once (pick 6).</div>`;
  } else {
    h=`<div class="name">${esc(c.name)}</div><div class="hint">Made by the app – made again at its next Make, so it is look only here.</div>
    <button class="btn go" data-do="go">◉ Go to camera view</button><button class="btn" data-do="copy">Copy as my camera</button>`;
  }
  $("box").innerHTML=h;
}
function show(){
  const c = CAMS.find(x=>x.id===pick);
  if (!c.kind) view(T[c.t], `Looking through ‘${c.name}’ – the render camera stays ‘Front right’`);
  else if (c.kind==="path") view(P.path, "The path drawn while the window is open – numbered points");
  else if (c.kind==="ride") view(P.ride, "Through the riding camera at 1.6 s");
  else if (c.kind==="move") view(T[1], "Through ‘Hero low’, where the step flies to");
  else view(P.still, "The prototype window in the app");
  $("toast").style.display="none";
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-pick],[data-do],[data-lens],[data-jump],[data-pt]"); if (!b || !$("win").contains(b) && !b.dataset.pick) return;
  const c = CAMS.find(x=>x.id===pick);
  if (b.dataset.pick){ pick=b.dataset.pick; list(); box(); show(); return; }
  if (b.dataset.lens){ lens[pick]=+b.dataset.lens; box(); say(`Lens ${b.dataset.lens} mm – one undo step`); return; }
  if (b.dataset.jump){ say(`→ opens ${b.dataset.jump} with this item selected`); return; }
  if (b.dataset.pt){ const k=b.dataset.pt.slice(-1), w=b.dataset.pt.slice(0,-1);
    say(w==="go"?`The view jumps to point ${k} (its place, lens and look)`:w==="set"?`Point ${k} = the current view – the built camera follows at once, no Build (19 ms)`:`Point ${k} removed`); return; }
  const d=b.dataset.do;
  const M = {go:()=>{ view(c.kind?P.ride:T[c.t], `Camera view: ‘${c.name}’`); say("Go to camera view – Blender's own view moves until you leave it"); },
    take:()=>say(`‘${c.name}’ now sits exactly where the view looks (0.004 mm) – Ctrl+Z puts it back`),
    steer:()=>{ view(P.steer, `Steering ‘${c.name}’ – Done (Enter) / Esc (picture: the prototype steering ‘Hero low’)`); say("Fly with the usual view moves; the orange frame is the picture. Done = one undo step"); },
    fit:()=>say("The camera backs off until the whole model fits the picture"), fitsel:()=>say("…until the selected parts fit"),
    use:()=>say(`‘${c.name}’ is now the camera Render image uses`), copy:()=>say("A copy is added under Your cameras and picked"),
    new:()=>say("New camera ▾: From the current view · A standard view (Front, Iso …) · A move…"),
    addpt:()=>say("A point from the current view, after the picked one"), drag:()=>say("Dots in the view: drag, click the line to add, X removes (0528)"),
    seat:()=>say("Seat taken from the view and carried back to the boom's start pose: exact at Build"),
    tohero:()=>{ pick="hl"; list(); box(); show(); }};
  (M[d]||(()=>0))();
});
list(); box(); show();
// the picks
const N = %%N%%;
function line(){
  const parts=[];
  document.querySelectorAll(".choice").forEach((ch,i)=>{
    const r=ch.querySelector("input[type=radio]:checked");
    if (r) parts.push(`${i+1} ${r.value}`);
    else parts.push(`${i+1} moves: `+[...ch.querySelectorAll("input[type=checkbox]:checked")].map(x=>x.value).join(" "));
  });
  const n=$("note").value.trim();
  return "0580 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
}
function upd(){ $("out").textContent=line(); }
document.querySelectorAll(".choice input").forEach(i=>i.addEventListener("change",upd));
$("note").addEventListener("input",upd);
$("copy").addEventListener("click",async()=>{
  const t=line();
  try{ await navigator.clipboard.writeText(t); $("copied").textContent="Copied"; }
  catch(err){ const r=document.createRange(); r.selectNodeContents($("out")); const s=getSelection(); s.removeAllRanges(); s.addRange(r); $("copied").textContent="Selected – press Ctrl+C"; }
});
upd();
}
</script>
</body>
</html>
"""


def main():
    shots = [
        ("still", "A camera picked: its picture, Go to camera view, Take / Steer, lens, Used by"),
        ("steer", "Steer: the view at the camera's eye, the picture's frame in orange"),
        ("path", "A flying camera: its points in the window and numbered in the view"),
        ("ride", "Ride along: the seat from the view, at 1.6 s with the boom moving"),
    ]
    cells = []
    for k, t in shots:
        cells.append(fig(f"{k}_screen.png", t, 1280) +
                     fig(f"{k}_window.png", "The window at 100 %", None, cls="w100"))
    thumbs = [jpg(f"thumb_{k}.png", 512) for k in range(4)]
    pics = {"path": jpg("path_screen.png", 1100, crop=(540, 60, 2270, 1300)),
            "ride": jpg("ride_screen.png", 1100, crop=(540, 60, 2270, 1300)),
            "steer": jpg("steer_screen.png", 1100, crop=(540, 60, 2270, 1300)),
            "still": jpg("still_screen.png", 1100, crop=(0, 60, 1770, 1300))}
    picks = []
    for i, (key, title, intro, opts) in enumerate(PICKS):
        picks.append(choice(i + 1, key, title, intro, opts))
    picks.append(moves_choice(len(PICKS) + 1))
    rep = {"%%SHOTS%%": "\n".join(f'<div>{c}</div>' for c in cells), "%%SPEED%%": speed_table(),
           "%%CLICK%%": click_table(), "%%PICKS%%": "\n".join(picks), "%%BUILD%%": BUILD,
           "%%THUMBS%%": json.dumps(thumbs), "%%PICS%%": json.dumps(pics), "%%N%%": str(len(PICKS) + 1)}
    h = TEMPLATE
    for k, v in rep.items():
        h = h.replace(k, v)
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    open(PAGE, "w").write(h)
    print(PAGE, os.path.getsize(PAGE) // 1024, "KB")


if __name__ == "__main__":
    main()
