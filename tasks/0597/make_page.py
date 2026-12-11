"""Task 0597: writes the pick page `tasks/0597_page/index.html` (one offline file + its pictures in `img/`).

Run: ~/venv/bin/python tasks/0597/make_page.py      then: node tasks/0597/check_page.js
The pictures come from the pieces' own `img/` folders (wake, under, travel, r1, floaters, shore); big ones get a
1200 px copy for the page and open at full size on a click."""

import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_parts as parts  # noqa: E402
import page_tasks as tasks  # noqa: E402
from page_frame import esc, fig, page, pics, question, table, ul, video  # noqa: E402
from page_texts import CHECK, LEAD, QUESTIONS, SEARCH, SHORT, UNDER_TEXT, WAKE_TEXT  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "0597_page")
IMG = os.path.join(OUT, "img")
MISSING = []


def take(piece, name, small=1200):
    """Copies tasks/0597/<piece>/img/<name> into the page; returns (shown, full or None)."""
    src = os.path.join(HERE, piece, "img", name)
    if not os.path.exists(src):
        MISSING.append("%s/%s" % (piece, name))
        return None, None
    dst = "%s_%s" % (piece, name)
    shutil.copyfile(src, os.path.join(IMG, dst))
    if name.endswith((".mp4",)):
        return "img/" + dst, None
    w = int(subprocess.run(["identify", "-format", "%w", src], capture_output=True, text=True).stdout or 0)
    if w > small * 1.25 and name.endswith(".jpg"):
        thumb = dst[:-4] + "_s.jpg"
        subprocess.run(["convert", src, "-resize", "%dx" % small, "-quality", "86", os.path.join(IMG, thumb)], check=True)
        return "img/" + thumb, "img/" + dst
    return "img/" + dst, None


def f(piece, name, caption, cls="h"):
    shown, full = take(piece, name)
    if not shown:
        return ""
    return fig(shown, caption, cls, full=full, alt=re.sub("<[^>]+>", "", caption))


def v(piece, name, caption, poster=None, cls="w"):
    shown, _ = take(piece, name)
    if not shown:
        return ""
    p = take(piece, poster)[0] if poster else None
    return video(shown, caption, cls, poster=p)


def results(piece, name):
    try:
        with open(os.path.join(HERE, piece, "results", name)) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def pair(name, what, crop_text=None):
    """Today and round 2 of one wake picture side by side, with their 100 % crops under them."""
    out = pics(f("wake", "today_%s.jpg" % name, "<span class='now'>Today</span> – " + what),
               f("wake", "round2_%s.jpg" % name, "<span class='new'>Round 2</span> – " + what))
    if crop_text:
        out += pics(f("wake", "crop_today_%s.png" % name, "Today, at 100 % – " + crop_text),
                    f("wake", "crop_round2_%s.png" % name, "Round 2, at 100 % – " + crop_text))
    return out


def wake_times():
    """Today and round 2 of every final picture in one row, then the clip."""
    res = results("wake", "renders_final.json")
    r = res.get("pictures", {})
    rows = []
    for name in ("top_turn", "aft_day", "stern_close", "aft_overcast", "fast_day", "dp_current"):
        a, b = r.get("today_" + name), r.get("round2_" + name)
        if not (a and b and "render_s" in a and "render_s" in b):
            continue
        rows.append([esc(name.replace("_", " ")), "%s × %s, %s samples" % (b["width"], b["height"], b["samples"]),
                     b.get("threads", "?"), "%.1f min" % (a["render_s"] / 60.0), "%.1f min" % (b["render_s"] / 60.0)])
    c = res.get("clip", {})
    if c.get("render_s", {}).get("round2"):
        rows.append(["the clip", "%s × %s, %s samples, %s frames" % (c["width"], c["height"], c["samples"], c["frames"]),
                     c.get("threads", "?"), "–", "%.1f min (%.1f s a frame)" % (
                         c["render_s"]["round2"] / 60.0, c["seconds_per_frame"]["round2"])])
    return table(["Picture", "Size", "Cores", "Today", "Round 2"], rows) if rows else ""


def wake():
    C = WAKE_TEXT
    return (
        "<h2 id='wake'>1. The wake round 2 – today and new, side by side</h2>"
        "<p>You asked (29 Nov) for: the <b>slick</b> behind the ship – calmer, glassier, lighter turquoise; a <b>long "
        "trail that fades over minutes</b> and lies where the vessel really sailed; the <b>narrow wake of a fast "
        "boat</b>; and <b>propeller churn</b>. All four are in the prototype. Same camera, same sea, same samples left "
        "and right; click a picture for the full 2560 px.</p>"
        + pair("top_turn", C["top_turn"])
        + pair("aft_day", C["aft_day"], "the trail's edge against the rough water")
        + pair("stern_close", C["stern_close"], "the propellers' two streams")
        + pair("aft_overcast", C["aft_overcast"])
        + pair("fast_day", C["fast_day"], "behind the transom")
        + (pair("dp_current", C["dp_current"]) if os.path.exists(os.path.join(HERE, "wake", "img", "round2_dp_current.jpg")) else "")
        + pics(v("wake", "turn.mp4", C["clip"], poster="turn_poster.jpg"))
        + "<h3>How it works</h3>"
        + ul([
            "Today the wake is a formula in the ship's own frame: a band straight aft, whatever she did before. The "
            "water cannot remember where she was.",
            "Round 2: at Build the app writes <b>one small still picture of the sea from above</b> (\"where did the "
            "stern pass, and when\"). The water's material reads it: how long ago did she pass here? From that age "
            "come the white foam (gone in about half a minute, tied to the sea's own <i>Foam fade</i> so old and new "
            "foam are one sea), the turquoise of the bubbles (1–3 minutes) and the calm slick (22 % left after 10 "
            "minutes). In the slick the short waves are damped and no white caps form.",
            "One keyed number more than today, no Python while playing, works with scripts off. The map of a "
            "10-minute sail at 10 kn takes <b>0.03–0.16 s</b> to make and 0.8 MB in the cache folder – never in the "
            "project.",
            "<b>It costs next to nothing to render</b>: the twelve full-size pictures took 4 % longer with round 2 "
            "in sum (−10 % to +15 % per picture – as much scatter as cost; table below). The water material has "
            "1,169 nodes against today's 1,213.",
            "The fast boat: the wake's angle follows speed and length (19.5° for the ship, 13° for a 23 m crew boat "
            "at 25 kn, 10° for a 9 m RIB at 20 kn and 8° at 25 kn), the boat trims and lifts, and the trough behind the transom is real shape in "
            "the sea's own mesh."])
        + pics(f("wake", "diagram_map.png", "The picture the app keeps of a sail: distance to the track, and when "
                 "the stern passed.", "w"),
               f("wake", "diagram_lifetimes.png", "How long each part of the wake stays."),
               f("wake", "diagram_angle.png", "The wake's angle against speed and length."))
        + "<h3>What is not good yet</h3>" + ul(C["weak"])
        + "<h3>Render times of the pictures above</h3>" + wake_times()
        + "<p class='d'>Cycles on the processor of the 4-core web machine (no graphics card). The first five pairs "
          "shared the machine with two other helpers, so their times are upper values. Your RTX 3090 will be much "
          "faster – not measured.</p>"
        + "<h3>What the 3D page needs for it (0407)</h3>"
        + ul(["the map as one texture (512 px on the long side is enough for a 3 km sail);",
              "per frame: the time, how far the stern has come, the speed now;",
              "the same few formulas in the page's water shader (foam, bubbles, slick, arms, churn) – a few lines "
              "each. A second texture only when the track crosses itself."]))


def under():
    C = UNDER_TEXT
    cost = table(["Part", "Extra render time", "Advice"], C["cost"])
    return (
        "<h2 id='under'>7. The camera under water</h2>"
        "<p>Today a camera under the app's sea sees an almost black surface from below, and the seabed and hull lit "
        "as if in air – there is no water. The prototype gives the sea a <b>water body</b>: it takes the clarity and "
        "the ocean type's colour the app already has, and nothing is made per frame.</p>"
        + pics(f("under", "today_hull.jpg", "<span class='now'>Today</span> – under the hull."),
               f("under", "under_hull.jpg", "<span class='new'>Round 2</span> – the same camera: water, the surface "
                 "from below, light on the hull."))
        + pics(f("under", "split_day.jpg", C["split"]),
               f("under", "under_bed.jpg", "Light dancing on the seabed (clarity 12 m)."))
        + pics(f("under", "clarity_4.jpg", "Clarity 4 m", "t"), f("under", "clarity_12.jpg", "Clarity 12 m", "t"),
               f("under", "clarity_30.jpg", "Clarity 30 m", "t"))
        + pics(f("under", "under_shafts.jpg", "Light shafts towards the sun – the slow option."),
               f("under", "tropical.jpg", "Tropical type, clarity 30 m."))
        + pics(v("under", "under.mp4", "From 3 m under water up through the surface (4 s, small).", poster="under_poster.jpg", cls="h"))
        + cost + ul(C["notes"])
        + "<p class='d'>" + parts.MACHINE + "</p>")


def in_short():
    return ("<h2 id='short'>In short</h2><div class='card'>" + ul(SHORT) + "</div>")


def choices():
    out = ["<h2 id='choices'>11. Choices for you</h2><p>The ★ is my recommendation and is ticked. Change what you "
           "want, then press <b>Copy</b> at the bottom and paste the line in the lead chat.</p>"]
    for q in QUESTIONS:
        out.append(question(*q))
    out.append("<h3>Anything else</h3><textarea id='notes' placeholder='Notes for the lead (optional)'></textarea>")
    return "".join(out)


def for_lead():
    return "<h2 id='lead'>12. For the lead</h2>" + ul(LEAD)


def build():
    os.makedirs(IMG, exist_ok=True)
    for name in os.listdir(IMG):
        os.remove(os.path.join(IMG, name))
    for piece, names in (("travel", ["encounter.png", "far_vessel.png"]), ("r1", ["drive_path.png", "current_crab.png"]),
                         ("floaters", ["roll_before_after.png", "cost.png", "hit.png", "drift.png"]),
                         ("shore", ["rays.png", "surface_t.png", "runup.png", "shore.mp4"])):
        for n in names:
            src = os.path.join(HERE, piece, "img", n)
            if os.path.exists(src):
                shutil.copyfile(src, os.path.join(IMG, n))
            else:
                MISSING.append("%s/%s" % (piece, n))
    body = ("<h1>Vessels on the sea, round 2 – study 0597</h1>"
            "<p class='d'>10 Dec 2026 · findings only, nothing is built yet · replaces study 0312's page (23 Nov, "
            "never published – its pictures showed the old sea). Every picture is from a prototype on invented "
            "models: the public demo ship with her deck crane, an invented RIB, an invented coast.</p>"
            + in_short() + wake() + parts.round1() + parts.travel() + parts.drive() + parts.floaters() + parts.shore()
            + under() + parts.presets()
            + "<h2 id='numbers'>9. Checked by someone else</h2>" + CHECK
            + tasks.ticks() + choices() + for_lead())
    html = page("Vessels on the sea, round 2 – study 0597", SEARCH, body)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    size = sum(os.path.getsize(os.path.join(IMG, n)) for n in os.listdir(IMG))
    print("page: %d kB, pictures: %d files, %.1f MB" % (len(html) // 1000, len(os.listdir(IMG)), size / 1e6))
    if MISSING:
        print("MISSING: " + ", ".join(MISSING))


if __name__ == "__main__":
    build()
