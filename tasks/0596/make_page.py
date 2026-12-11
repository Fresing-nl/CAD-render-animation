"""Task 0596: writes the clickable mock-up tasks/0596/mockup.html (from mockup_src.html) and the pick page
tasks/0596_page/index.html (one offline file, the mock-up inside it) from results/ and img/.

    python3 tasks/0596/make_page.py          (needs ImageMagick's `convert` for the pictures)
"""
from __future__ import annotations

import base64
import html
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "0596_page", "index.html")
MOCK = os.path.join(HERE, "mockup.html")
E = html.escape

STYLE = open(os.path.join(HERE, "..", "0593", "make_page.py"), encoding="utf-8").read()
_ns: dict = {}
exec(STYLE[STYLE.index("STYLE = open"):STYLE.index("CHOICES = [")].replace(
    'os.path.join(HERE, "..", "0589_page", "index.html")',
    repr(os.path.join(HERE, "..", "0589_page", "index.html"))), {"os": os}, _ns)
STYLE = _ns["STYLE"].replace("</style>", """
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px}.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.grid2 figure,.grid3 figure{margin:0}.grid3 figcaption,.grid2 figcaption{font-size:12.5px}
iframe.mock{width:100%;height:1000px;border:1px solid #c9d2df;border-radius:8px}
td.num{text-align:right;white-space:nowrap}
.tag{display:inline-block;font-size:11.5px;padding:0 6px;border-radius:8px;background:#eef2f7;color:#334}
@media (max-width:800px){.grid2,.grid3{grid-template-columns:1fr}}
</style>""")
SCRIPT = _ns["SCRIPT"].replace('"0593 pick: "', '"0596 pick: "')

CHOICES = [
    ("window", "Where the helper's answers show (the mock-up's directions)", [
        ("ab", True, "Ask in Search (0593's Ask box); an answer with pictures or many steps opens the Helper window (A + B)",
         "One place to ask; looks, shots and motion get room for swatches, three pictures and a slider."),
        ("a", False, "Only the Ask line in Search (0593 as it is)", "Smallest; three shot pictures and a photo get cramped."),
        ("b", False, "Only a Helper window (Fresing › Helper…)", "Room for everything; one more window to find."),
        ("c", False, "Beside the model: cards in the left panel, marks on the model, shots under the view",
         "Most visual; the left panel is narrow and the marks hide parts of the model."),
    ]),
    ("looks", "Looks from your words", [
        ("rules_then_model", True, "The app's rules first (names, STEP paint); the helper reads your words for the rest and "
         "asks about what is left", "Measured: 94–98 % of placed parts right after one answer (stand-in model)."),
        ("rules_only", False, "Rules only, no AI: a words table in the app (RAL codes, colour and material words, part words)",
         "Works without a key: 86 % / 95 % of placed parts – but only for words the table knows."),
        ("model_only", False, "The helper decides every look by itself", "Ignores what the app already knows for sure."),
    ]),
    ("photo", "A photo of the real machine", [
        ("tick", True, "Only when you tick it for one photo; every colour shown on the photo, a proposal you accept",
         "The photo leaves the PC (≈ 0.5–1.3 US ct). Measured: the colour family right for 5 of 6 parts, the exact RAL for none – your RAL codes win."),
        ("never", False, "Not at all", "Nothing but text ever leaves the PC."),
        ("local", False, "Only on the PC: the app reads colours from a photo you line up with the model, no AI",
         "Nothing leaves the PC; you click each part on the photo yourself."),
    ]),
    ("shots", "Who makes the shots", [
        ("rules", True, "The app's own rules make three shots (no AI needed); the helper only picks, explains and "
         "nudges by your “more like this”", "Measured: 600 shots, 0 rule breaks; 0.2 % of project pairs alike."),
        ("model", False, "The helper chooses camera numbers by its own taste", "Varies more; to test in A0; may break rules."),
        ("pictures", False, "The helper looks at small previews and picks the best",
         "Three small renders leave the PC (≈ 0.5 US ct); slower."),
    ]),
    ("first", "What comes first in the Helper lane", [
        ("shots", True, "“Propose three shots” as a button in the Cameras window – no AI, no key",
         "Useful at once; the helper later calls the same rules."),
        ("looks", False, "Looks from words (needs 0593's A-tasks and a key)", "Biggest gain on a fresh import."),
        ("motion", False, "Motion requests (pacing rules + lead motions)", "Builds on 0572 and 0580."),
    ]),
]


def jpeg(path, width=900, q=82):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "x.jpg")
        subprocess.run(["convert", path, "-resize", f"{width}x>", "-quality", str(q), out], check=True)
        return "data:image/jpeg;base64," + base64.b64encode(open(out, "rb").read()).decode()


def img(name):
    return os.path.join(HERE, "img", name)


def fig(name, caption, width=900):
    return (f"<figure><img src='{jpeg(img(name), width)}' alt='{E(caption)}'>"
            f"<figcaption>{E(caption)}</figcaption></figure>")


def load(name):
    p = os.path.join(HERE, "results", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


PART = {"BOOM": "boom", "PEDESTAL": "ped", "BASE": "base", "TROLLEY": "trol", "COVER": "cover",
        "HYDRAULIC CYLINDER.BARREL": "cyl"}
NICE = {"BOOM": "Boom", "PEDESTAL": "Pedestal", "BASE": "Base", "TROLLEY": "Trolley", "COVER": "Cover",
        "HYDRAULIC CYLINDER.BARREL": "Cylinder barrel"}


def short(s):
    where = "studio" if s["place"] == "COLOR" else s["place"].lower()
    return f"{s['light'].lower()}, {where}, {s['lens']} mm"


def mock_data(run, photo, cost):
    c = run["crane"]
    usd = lambda k: cost["requests"][k]["usd"]                     # noqa: E731
    ct = lambda k: (f"≈ {usd(k)['Sonnet 5.5']['cache'] * 100:.1f} US ct on Sonnet 5.5 "    # noqa: E731
                    f"({usd(k)['Opus 5.5']['cache'] * 100:.1f} on Opus) – an estimate")
    words = c["words"]
    looks = [
        {"parts": ["boom", "ped"], "colour": "RAL 1003", "material": "paint satin", "apply": {"groups": ["boom", "ped"], "wear": .25},
         "why": "Your words: “yellow RAL 1003 boom and pedestal”; light wear from “in service a few years”."},
        {"parts": ["base", "trol"], "colour": "RAL 7016", "material": "paint satin", "apply": {"groups": ["base", "trol"], "wear": .25},
         "why": "“anthracite” – RAL 7016 is the usual anthracite; say so if yours is another."},
        {"parts": ["cover"], "colour": "RAL 5010", "material": "paint satin", "apply": {"groups": ["cover"], "wear": .15},
         "why": "Your words: “the cover in RAL 5010 blue”."},
        {"parts": ["cyl"], "colour": "RAL 9005", "material": "paint satin", "apply": {"groups": ["cyl"], "wear": .1},
         "why": "“a black cylinder”: the barrel; the rod stays chrome."},
        {"kind": "ask", "text": "Hook block: not in your words. Keep it light grey?", "parts": ["hook"],
         "options": ["keep", "RAL 1003", "RAL 9005"]},
    ]
    motion, at = [], {"add_joint": [[271, 199], [430, 190]], "add_cylinder": [[330, 250]]}
    k = {"add_joint": 0}
    for card in run["clip"]["cards"]:
        t, a, r = card["tool"], card["args"], card["result"]
        s = {"text": r["did"]}
        if t == "add_joint":
            s["apply"] = {"joint": "boom" if a["name"] == "Boom" else "trol"}
            s["at"] = at["add_joint"][k["add_joint"]]
            k["add_joint"] += 1
            s["why"] = f"Turns about {a['axis'].split(':')[1]}" if a["kind"] == "ROTATE" else "Slides along the boom, rides on it"
            s["why"] += f"; plus = {a['plus']}; {a['low']} … {a['high']}"
        elif t == "add_cylinder":
            s["at"] = at["add_cylinder"][0]
            s["text"] = "Cylinder ‘Luffing cylinder’ on its two pins"
            s["why"] = r["did"].split("; ", 1)[1] if "; " in r["did"] else ""
        elif t == "set_joint":
            s["kind"] = "test"
            v = a["value"]
            s["apply"] = {"boom": v} if a["joint"] == "Boom" else {"trol": v}
            bits = []
            if "left_behind" in r:
                bits.append("left behind: " + (", ".join(r["left_behind"]) or "nothing"))
            if "distance_to_Boom_axis_mm" in r:
                d0, d1 = r["distance_to_Boom_axis_mm"]
                bits.append(f"{d0 / 1000:.1f} → {d1 / 1000:.1f} m from the boom's pin")
            s["text"] = "Test move: " + r["did"].replace("'", "") + (" – " + "; ".join(bits) if bits else "")
            s["why"] = "Moves it to check, then back. Look at the model before you accept."
            s["at"] = "boom" if a["joint"] == "Boom" else "trol"
        elif t == "lead_motion":
            s["apply"] = {"lead": a["name"]}
            s["text"] = r["did"].split(" – ")[0]
            s["why"] = "One slider; drag it to check. Times from the app's pacing rules (far end ≤ 0.6 m/s, smooth start)."
        elif t == "build_animation":
            s["apply"] = {"anim": a["animation"]}
            tm = run["clip"]["timing"]
            s["text"] = (f"Animation ‘{a['animation']}’: hold {tm['hold_before']:.1f} s, the lead motion {tm['lead_s']:.1f} s, "
                         f"orbit {tm['orbit_deg']:.0f}° in {tm['orbit_s']:.0f} s, hold {tm['tail']:.1f} s – {tm['frames']} frames")
            s["why"] = "Built; " + ("no warnings" if not r.get("warnings") else "; ".join(r["warnings"]))
        motion.append(s)
    lead = [cd for cd in run["clip"]["cards"] if cd["tool"] == "lead_motion"][0]["args"]["rows"]
    sl = run["clip"]["slider_checks"]
    checks = [{"ok": True, "text": "Boom 30°: nothing left behind, the cylinder follows"},
              {"ok": True, "text": "Trolley 1.5 m out: 3.4 → 4.9 m from the boom's pin"},
              {"ok": True, "text": f"Slider 50 %: boom {sl['50%']['Boom']}°, trolley {sl['50%']['Trolley']} mm"},
              {"ok": True, "text": f"Slider 100 %: boom {sl['100%']['Boom']:.0f}°, trolley {sl['100%']['Trolley']:.0f} mm"}]
    prow = []
    for i, r in enumerate([r for r in photo.get("rows", []) if r.get("seen_px")], 1):
        b = r["balanced"]
        sure = "hi" if b["de_true"] <= 6 else "mid" if b["de_true"] <= 12 else "lo"
        prow.append({"n": i, "part": NICE[r["part"]], "ral": b["plain"], "hex": b["hex"], "sure": sure,
                     "sure_text": f"nearest {b['nearest_ral']}: " + {"hi": "close", "mid": "check it", "lo": "unsure"}[sure],
                     "agrees": b["same_plain"], "x": r["at"][0], "y": r["at"][1]})
    pic = cost["pictures_usd"]["photo_1920x1080"]
    data = {
        "asks": {"looks": words, "shots": "Three shots of the crane for the brochure.", "motion": run["clip"]["ask"]},
        "cost": {"looks": ct("looks_crane"), "shots": ct("shots_crane"), "motion": ct("motion_crane")},
        "looks": looks, "motion": motion, "checks": checks,
        "lead": {"boom": 30, "boom_from": lead[0][3] / 100, "boom_to": lead[0][4] / 100, "trol": 1500,
                 "trol_from": lead[1][3] / 100, "trol_to": lead[1][4] / 100},
        "rounds": [[dict(s, short=short(s)) for s in c["shots"]], [dict(s, short=short(s)) for s in c["shots_round2"]]],
        "photo": {"cost": f"{pic['Sonnet 5.5'] * 100:.1f} US ct", "rows": prow,
                  "dots": [{"n": r["n"], "x": r["x"], "y": r["y"]} for r in prow],
                  "note": "The app read each part's colour from the photo (its cast taken out). A photo gives the colour "
                          "family, not the paint code: RAL codes in your words win. Which part is where in a photo is the "
                          "model's job – not measured yet (needs a key)."},
    }
    return data


def build_mock(run, photo, cost):
    pics = {"shot1": jpeg(img("crane_shot1_960.jpg"), 320, 78), "shot2": jpeg(img("crane_shot2_960.jpg"), 320, 78),
            "shot3": jpeg(img("crane_shot3_960.jpg"), 320, 78), "endpose": jpeg(img("crane_clip_end_pose_960.jpg"), 360, 78),
            "photo": jpeg(img("photo_phone_960.jpg"), 420, 80) if os.path.exists(img("photo_phone_960.jpg")) else ""}
    src = open(os.path.join(HERE, "mockup_src.html"), encoding="utf-8").read()
    data = mock_data(run, photo, cost)
    page = src.replace("@@IMG@@", json.dumps(pics)).replace("@@DATA@@", json.dumps(data, ensure_ascii=False))
    open(MOCK, "w", encoding="utf-8").write(page)
    return page


def stage_table(mat):
    stages = list(mat["skid"]["stages"])
    h = ["<table><tr><th>What the helper has</th><th>Skid: placed parts</th><th>Skid: names</th>"
         "<th>Router: placed parts</th><th>Router: names</th></tr>"]
    for st in stages:
        a, b = mat["skid"]["stages"][st], mat["router"]["stages"][st]
        h.append(f"<tr><td>{E(st)}</td><td class=num>{a['placed_right']}/{a['placed']} ({a['placed_pct']} %)</td>"
                 f"<td class=num>{a['names_right']}/{a['names']} ({a['names_pct']} %)</td>"
                 f"<td class=num>{b['placed_right']}/{b['placed']} ({b['placed_pct']} %)</td>"
                 f"<td class=num>{b['names_right']}/{b['names']} ({b['names_pct']} %)</td></tr>")
    h.append("</table>")
    return "".join(h)


def photo_table(photo):
    h = ["<table><tr><th>Part</th><th>True paint</th><th>Read as is</th><th>Cast taken out</th></tr>"]
    for r in photo.get("rows", []):
        if not r.get("seen_px"):
            continue
        cell = lambda k: (f"<span style='display:inline-block;width:12px;height:12px;background:{r[k]['hex']};"   # noqa: E731
                          f"border:1px solid #0005;vertical-align:-1px'></span> {E(r[k]['plain'])}"
                          + (" ✔" if r[k]["same_plain"] else " ✘")
                          + f"<br><small>{E(r[k]['nearest_ral'])} · ΔE {r[k]['de_true']:.0f}</small>")
        h.append(f"<tr><td>{E(NICE[r['part']])}</td><td>{E(r['true'])}<br><small>{E(r['plain_true'])}</small></td>"
                 f"<td>{cell('raw')}</td><td>{cell('balanced')}</td></tr>")
    h.append("</table>")
    return "".join(h)


def photo_short(photo):
    """One sentence on the photo route's measured colours (results/photo_pick.json)."""
    sm = photo.get("summary")
    if not sm:
        return ""
    b, r = sm["balanced"], sm["raw"]
    return (f"read from a phone-like photo of the test crane, the colour in plain words (yellow, dark grey, dark blue …) "
            f"was right for <b>{b['same_plain']} of {b['parts']}</b> painted parts – but the exact RAL for "
            f"<b>none</b> (middle part ΔE {r['de_median']:.0f}: sun, shade, the camera's tone curve and its colour cast "
            f"all move the colour).")


def main():
    run, photo, cost = load("looks_run.json"), load("photo_pick.json"), load("cost.json")
    mat, shots = load("materials.json"), load("shots.json")
    mock = build_mock(run, photo, cost)
    p = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
         "<meta name='viewport' content='width=device-width,initial-scale=1'>"
         "<title>0596 – the AI helper, round 2: looks, shots, motion</title>" + STYLE + "</head><body>"]
    p.append("<h1>The AI helper, round 2: looks like the real machine, shots a person would make, easy to animate</h1>"
             "<p class='lead'>Study 0596, 10 Dec 2026 – findings only. Built on study 0593's ★ answers. Everything on "
             "invented test models; no AI answered (no key in this session) – the helper's calls were written out by "
             "hand and the app's real functions ran them.</p>")
    p.append(open(os.path.join(HERE, "page_short.html"), encoding="utf-8").read().replace("@@PHOTO_SHORT@@",
                                                                                          photo_short(photo)))
    p.append("<h2>The helper's window – clickable mock-up</h2><p class='note'>Three directions (A · B · C), dark and "
             "light, three requests. Accept / Skip / Undo the steps and watch the crane change. Also as its own file: "
             "<code>tasks/0596/mockup.html</code>.</p>")
    p.append(f"<iframe class='mock' title='mock-up' srcdoc='{E(mock, quote=True)}'></iframe>")
    # looks
    p.append("<h2>1 · Looks like the real machine</h2><p class='note'>Two invented machines with mixed English / Dutch / "
             "German names (a hydraulic skid, a CNC router). “Right” = the right kind of look (paint, galvanised, stainless "
             "…) and, for paint, within ΔE 10 of the true colour. The model's calls are a stand-in written by hand.</p>")
    if mat:
        p.append(stage_table(mat))
    p.append("<div class='grid2'>" + fig("crane_names_only_960.jpg", "Test crane, names only: everything the app does not "
             "know is light grey.", 640) + fig("crane_shot1_960.jpg", "The same crane after the words "
             "“yellow RAL 1003 boom and pedestal, anthracite base and trolley, the cover in RAL 5010 blue, a black "
             "cylinder; in service a few years” (hero shot).", 640) + "</div>")
    p.append("<div class='grid2'>" + fig("crane_crop1.png", "100 % crop of the 2560 px still: the boom's paint, light wear.", 640)
             + fig("crane_crop2.png", "100 % crop: the cylinder rod (chrome) and the barrel.", 640) + "</div>")
    if photo:
        p.append("<h3>The photo route – how close a colour from a photo lands</h3><p class='note'>A “photo” of the crane "
                 "(rendered outdoors, then a phone's warm cast and ½ stop under). The pixels of each part were read where "
                 "the part is seen; ΔE = the difference to the true paint (below ~5 hard to tell apart, above ~10 a "
                 "different colour). ✔ = the colour in plain words is the true one. Which part is where in a real photo is the "
                 "model's job and is <b>not</b> measured here.</p>")
        p.append("<div class='grid2'>" + fig("photo_phone_960.jpg", "The “phone photo”: warm cast, ½ stop under.", 640)
                 + "<div>" + photo_table(photo) + "</div></div>")
    # shots
    p.append("<h2>2 · Shots a person would make – original each time</h2><p class='note'>Three proposals per model from the "
             "app's own rules (three-quarter view, eye height for its shape, lens, key light from the other side, "
             "background against the paint, 70–85 % fill). Rendered at 2560 px; shown small here.</p>")
    for m in ("crane", "gantry"):
        p.append("<div class='grid3'>" + "".join(
            fig(f"{m}_shot{i}_960.jpg", f"{m.title()} {i}: {run.get(m, {}).get('shots', [{}] * 3)[i - 1].get('why', '')}", 600)
            for i in (1, 2, 3)) + "</div>")
    if shots:
        p.append(f"<p>Over <b>{shots['projects']}</b> invented projects: <b>{shots['proposals']}</b> shots, "
                 f"<b>{shots['rule_breaks']}</b> rule breaks; heroes alike in <b>{shots['hero_alike_pct']} %</b> of project "
                 f"pairs ({shots['distinct_heroes']} different heroes); “Three others” changed the hero in "
                 f"{shots['show_me_others_changes_hero']}/200. Three “more like this” on a dark, low shot: dark shots "
                 f"{shots['taste_dark_share_before']:.0%} → {shots['taste_dark_share_after']:.0%}.</p>")
    # motion
    tm = run.get("clip", {}).get("timing", {})
    p.append("<h2>3 · Easy to animate</h2><p class='note'>“" + E(run.get("clip", {}).get("ask", "")) + "” → joints, test moves "
             "with 0593's “left behind / distance” checks, one lead motion, an orbit, a check picture.</p>")
    p.append("<div class='grid2'>" + fig("crane_clip_end_pose_v1_960.jpg", "First run – the check picture caught it: the "
             "camera was fitted to the crane at rest, so at the end pose the boom's tip and the trolley left the picture.",
             640) + fig("crane_clip_end_pose_960.jpg", "After the fix (the camera holds the whole motion: start, middle, "
             "end) – the end pose, rendered at 2560 px.", 640) + "</div>")
    p.append("<div class='grid2'><div></div>" + "<div><table>" + "".join(
        f"<tr><td>{E(k)}</td><td class=num>{v}</td></tr>" for k, v in
        [("hold before", f"{tm.get('hold_before', 0):.1f} s"), ("boom 30° (far end 2.6 m)", f"{tm.get('boom_s', 0)} s"),
         ("trolley 1.5 m", f"{tm.get('trolley_s', 0)} s"), ("lead motion (overlap 15 %)", f"{tm.get('lead_s', 0):.1f} s"),
         ("slow orbit 60°", f"{tm.get('orbit_s', 0):.0f} s"), ("hold after", f"{tm.get('tail', 0):.1f} s"),
         ("frames at 25 fps", tm.get("frames", ""))]) + "</table></div></div>")
    clip = img("crane_clip.mp4")
    if os.path.exists(clip) and os.path.getsize(clip) < 3_000_000:
        p.append("<video controls muted loop style='width:100%;max-width:900px' src='data:video/mp4;base64,"
                 + base64.b64encode(open(clip, "rb").read()).decode() + "'></video><p class='note'>The clip (small, "
                 "few samples – a check, not a finished render).</p>")
    p.append(open(os.path.join(HERE, "page_ways.html"), encoding="utf-8").read())
    p.append("<h2>Your picks</h2><p class='note'>★ = recommended. The bar at the bottom copies your picks as one line "
             "to paste into the lead chat.</p>")
    for i, (name, title, opts) in enumerate(CHOICES, 1):
        p.append(f"<div class='choice'><h3>{i} · {E(title)}</h3>")
        for val, star, label, more in opts:
            p.append(f"<div class='opt'><label><input type='radio' name='{name}' value='{val}'"
                     f"{' checked' if star else ''}> {'<span class=star>★</span> ' if star else ''}{E(label)}</label>"
                     f"<p>{E(more)}</p></div>")
        p.append("</div>")
    p.append("<div id='bar'><code id='out'></code><input id='note' placeholder='a note (optional)'>"
             "<button id='copy'>Copy</button><span id='copied'></span></div>")
    p.append(SCRIPT + "</body></html>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(p))
    print(OUT, os.path.getsize(OUT) // 1024, "KB;", MOCK, os.path.getsize(MOCK) // 1024, "KB")


if __name__ == "__main__":
    main()
