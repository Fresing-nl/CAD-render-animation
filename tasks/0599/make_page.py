"""Study 0599: writes the pick page tasks/0599_page/index.html (+ img/) from the research rows and the numbers.

  python make_page.py [<folder with the rendered PNGs and the walk frames>]

Reads ``licences/*.json`` (the licence rows the three research agents wrote, each read at its source) and
``results/*.json`` (what the prototype's ``render_ppe.py``, ``measure_ppe.py`` and ``pack_path.py`` measured –
``tasks/0599_proto/`` on the study's branch).  With a folder the pictures
are made again (ImageMagick ``convert``, ``ffmpeg`` for the clip); without one the pictures in ``img/`` are kept.
"""
import html
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "0599_page")
IMG = os.path.join(PAGE, "img")
SRC = sys.argv[1] if len(sys.argv) > 1 else None
DATE = "10 Dec 2026"
MACHINE = "4-core web machine, no graphics card, Blender 5.2.3 as a Python module, Cycles on the processor"


def load(*path, default=None):
    p = os.path.join(HERE, *path)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def e(s):
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------------------------------------------------- pictures


def make_pictures():
    os.makedirs(IMG, exist_ok=True)
    for f in sorted(os.listdir(SRC)):
        name, ext = os.path.splitext(f)
        if ext != ".png":
            continue
        src = os.path.join(SRC, f)
        subprocess.run(["convert", src, "-resize", "1280x>", "-quality", "84", "-strip",
                        os.path.join(IMG, name + ".jpg")], check=True)
        if not name.startswith("pack_walk"):          # every 2560 px still opens at its full size
            subprocess.run(["convert", src, "-resize", "2560x>", "-quality", "86", "-strip",
                            os.path.join(IMG, name + "_big.jpg")], check=True)
    walk = os.path.join(SRC, "walk")
    if os.path.isdir(walk):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-i", os.path.join(walk, "%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27", "-movflags", "+faststart",
                        os.path.join(IMG, "walk.mp4")], check=True)
        frames = sorted(os.listdir(walk))
        subprocess.run(["convert", os.path.join(walk, frames[len(frames) // 3]), "-quality", "80", "-strip",
                        os.path.join(IMG, "walk.jpg")], check=True)


def pic(name, caption, alt=None):
    """A picture that opens large on a click (the 2560 px one when there is one)."""
    if not os.path.exists(os.path.join(IMG, name + ".jpg")):
        return f"<p class=note>(picture {e(name)} not made)</p>"
    big = name + "_big.jpg" if os.path.exists(os.path.join(IMG, name + "_big.jpg")) else name + ".jpg"
    return (f"<figure><a class=zoom href='img/{big}'><img loading=lazy src='img/{name}.jpg' "
            f"alt='{e(alt or caption)}'></a><figcaption>{caption}</figcaption></figure>")


# ---------------------------------------------------------------------------------------------------- licence table
GROUPS = ["Bodies and characters", "Rigs and tools", "PPE and clothes models", "Textures and materials",
          "Motion data", "Model sites and marketplaces", "Paid / closed character systems", "AI generators"]
# what the bundle's own file says, read by the worker itself (the research agent could not read the web line)
HBM = dict(
    group="Bodies and characters",
    source="Blender Studio – Human Base Meshes bundle v1.4.1: realistic bodies (3D scans), heads, plain parts "
           "(study 0303's source)",
    links=[["Bundle downloads (file list)", "https://download.blender.org/demo/asset-bundles/human-base-meshes/"],
           ["Blender's demo files page (licence line – not readable by tools)",
            "https://www.blender.org/download/demo-files/"],
           ["Blender Studio terms", "https://studio.blender.org/terms-and-conditions/"]],
    read="partly read", date=DATE,
    licence="Inside the bundle's own file (opened here): every marked asset carries the licence 'CC0', and its README "
            "text says 'All provided assets are public domain under the CC0 license'. The licence line on blender.org "
            "itself: not read – the site refuses tools (403). The zip holds no licence file.",
    a="yes if CC0 holds – to confirm in a browser",
    b="yes if CC0 holds – to confirm in a browser",
    c="yes if CC0 holds: CC0 puts no condition on pictures, videos or web pages",
    asks="Nothing (CC0). The realistic bodies are 3D scans of real people: CC0 gives no right to a person's likeness "
         "– so the face is replaced by a non-scan head.",
    own="yes for everything Fresing adds; the base itself stays free for everyone",
    verdict="ship in the pack – after your browser check",
    note="File human-base-meshes-bundle-v1.4.1.zip, 50,643,039 bytes, sha256 811f43ac…582b3515. One stray text in the "
         "file names the Rain rig as CC-BY 4.0: the two stylised bodies stay out (next row). Blender Studio's default "
         "for its own material is CC-BY 4.0 'unless notified otherwise' – that is why the web line matters.")


def vclass(v):
    v = v.lower()
    if v.startswith("ship in the app"):
        return "app"
    if v.startswith("ship in the pack"):
        return "pack"
    if v.startswith("user"):
        return "own"
    if v.startswith("not read"):
        return "nr"
    return "no"


VLABEL = {"app": "ship in the app", "pack": "ship in the pack", "own": "user's own download only", "no": "no",
          "nr": "not read – no verdict"}


def rows():
    a = load("licences", "rows_A.json", default=[])
    b = load("licences", "rows_B.json", default=[])
    out = [HBM]
    for r in a + b:
        if r["source"].startswith("Blender Human Base Meshes bundle - realistic"):
            continue                      # replaced by HBM above (the same facts + what the file itself says)
        if r["source"].startswith("Kenney, Quaternius, KayKit"):
            continue                      # the same sources have their own rows under "Bodies and characters"
        out.append(r)
    return out


def cell(label, text):
    return f"<td data-l='{e(label)}'>{e(text)}</td>"


def licence_table():
    rs = rows()
    count = {k: 0 for k in VLABEL}
    reads = {"read": 0, "partly read": 0, "not read": 0}
    h = ["<table class=lic id=lic><thead><tr><th>Source</th><th>Verdict</th><th>Read at its source</th>"
         "<th>Licence, as read</th><th>(a) In the public app (GPL)</th><th>(b) In the pack (sold)</th>"
         "<th>(c) Users' outputs</th><th>(d) What it asks · can it become Fresing's own</th></tr></thead><tbody>"]
    for g in GROUPS:
        part = [r for r in rs if r["group"] == g]
        if not part:
            continue
        h.append(f"<tr class=grp><th colspan=8>{e(g)}</th></tr>")
        for r in part:
            k = vclass(r["verdict"])
            count[k] += 1
            reads[r["read"]] = reads.get(r["read"], 0) + 1
            links = " · ".join(f"<a href='{e(u)}' rel=noopener>{e(t)}</a>" for t, u in r["links"])
            rd = {"read": "ok", "partly read": "part", "not read": "nr"}[r["read"]]
            verdict = r["verdict"] if k in ("pack", "app") and "–" in r["verdict"] else VLABEL[k]
            src = f"<b>{e(r['source'])}</b>"
            if links:
                src += f"<br><span class=links>{links}</span>"
            if r.get("note"):
                src += f"<br><span class=small>{e(r['note'])}</span>"
            if k != "nr":
                src += "<br><button class=more type=button>the four uses</button>"
            h.append(
                f"<tr data-v={k}><td data-l='Source'>{src}</td>"
                f"<td data-l='Verdict'><span class='v {k}'>{e(verdict)}</span></td>"
                f"<td data-l='Read at its source'><span class='rd {rd}'>{e(r['read'])}</span> {e(r['date'])}</td>"
                + cell("Licence, as read", r["licence"]) + cell("(a) In the public app", r["a"])
                + cell("(b) In the pack", r["b"]) + cell("(c) Users' outputs", r["c"])
                + f"<td data-l='(d) Asks · own'>{e(r['asks'])}<br><i>Fresing's own: {e(r['own'])}</i></td></tr>")
    h.append("</tbody></table>")
    return "\n".join(h), count, reads, len(rs)


def family_table():
    rs = load("licences", "rows_C.json", default=[])
    h = ["<table><tr><th>Licence</th><th>Read</th><th>In the public GPL app</th><th>In a pack that is sold</th>"
         "<th>Your users' outputs</th><th>What it asks · Fresing's own</th></tr>"]
    for r in rs:
        links = " · ".join(f"<a href='{e(u)}' rel=noopener>{e(t)}</a>" for t, u in r["links"])
        h.append(f"<tr><td><b>{e(r['source'])}</b><br>{e(r['licence'])}<br><span class=links>{links}</span></td>"
                 f"<td>{e(r['read'])}<br>{e(r['date'])}</td><td>{e(r['a'])}</td><td>{e(r['b'])}</td><td>{e(r['c'])}</td>"
                 f"<td>{e(r['asks'])}<br><i>{e(r['own'])}</i><br><span class=small>{e(r['note'])}</span></td></tr>")
    h.append("</table>")
    return "\n".join(h)


# ----------------------------------------------------------------------------------------------------------- numbers
def n(x, d=0):
    return f"{x:,.{d}f}"


OLD = {"none": (10.5, 816), "lowpoly": (12.2, 832), "today": (14.2, 914), "realistic": (20.3, 3752)}   # study 0303
CROWD = [("none", "Empty stage (no people)"), ("lowpoly", "Low poly, no PPE"), ("today", "Today's person, no PPE"),
         ("realistic", "Realistic, plain clothes"), ("lowpoly_ppe", "Low poly + site PPE"),
         ("today_ppe", "Today's person + site PPE"), ("realistic_ppe", "Realistic + site PPE"),
         ("realistic_transfer", "Realistic + survival suit, harness, life jacket")]


def crowd_table():
    base = load("results", "crowd_none.json")
    if not base:
        return "<p class=note>(not measured)</p>", {}
    got = {}
    h = ["<table><tr><th>40 people in one picture</th><th>Triangles per person</th><th>Making them</th>"
         "<th>Render</th><th>Over the empty stage</th><th>Peak memory</th><th>Study 0303 (23 Nov)</th></tr>"]
    for k, label in CROWD:
        r = load("results", f"crowd_{k}.json")
        if not r:
            continue
        got[k] = r
        old = f"{OLD[k][0]} s · {n(OLD[k][1])} MB" if k in OLD else "–"
        h.append(f"<tr><td>{e(label)}</td><td>{n(r.get('triangles_one', 0)) if k != 'none' else '–'}</td>"
                 f"<td>{r['make_s']:.1f} s</td><td><b>{r['render_s']:.1f} s</b></td>"
                 f"<td>{r['render_s'] - base['render_s']:+.1f} s</td><td><b>{n(r['peak_mb'])} MB</b></td>"
                 f"<td>{old}</td></tr>")
    h.append("</table>")
    return "\n".join(h), got


LOOKS = [("today", "Today's person"), ("lowpoly", "Low poly"), ("realistic", "Realistic")]
OUTFITS = [("no PPE", "No PPE"), ("WORKSHOP", "Workshop"), ("SITE", "Site"), ("OFFSHORE", "Offshore deck"),
           ("HEIGHT", "Work at height"), ("TRANSFER", "Vessel transfer")]


def sizes_table():
    s = load("results", "sizes.json")
    if not s:
        return "<p class=note>(not measured)</p>"
    h = ["<table><tr><th>One person</th>" + "".join(f"<th>{e(t)}</th>" for _, t in OUTFITS) + "</tr>"]
    for k, label in LOOKS:
        tri, mb = [], []
        for o, _ in OUTFITS:
            r = s.get(f"{k}:{o}")
            tri.append(f"<td>{n(r['triangles'])}</td>" if r else "<td>–</td>")
            mb.append(f"<td>{r['saved_mb']:.2f} MB</td>" if r else "<td>–</td>")
        h.append(f"<tr><td><b>{e(label)}</b> – triangles</td>{''.join(tri)}</tr>")
        h.append(f"<tr><td>{e(label)} – in a saved project</td>{''.join(mb)}</tr>")
    h.append("</table>")
    return "\n".join(h)


ITEMS = [
    # key(s), title, what the code makes, rides on, set
    (("hat", "chinstrap"), "Hard hat with chin strap",
     "Shell with a brim or a peakless height helmet, a ridge, a headband gap; a four-point strap under the chin. "
     "Sized to the head it sits on.", "the head bone (rigid)", "1 · site"),
    (("vest",), "Hi-vis vest",
     "One piece round the trunk, open at the front with a dark edge; two 50 mm reflective bands round the body and "
     "one over each shoulder.", "bends with the trunk (the body's own weights)", "1 · site"),
    (("boots",), "Safety boots", "Toe cap, thick sole with a heel, a shaft with a collar; over the figure's own foot.",
     "foot and shin bones", "1 · site"),
    (("gloves",), "Gloves", "The figure's own hands in glove colour plus a cuff – so the finger poses keep working.",
     "the hand's own bones and finger keys", "1 · site"),
    (("glasses",), "Safety glasses", "Two clear lenses, a brow bar, side arms to the ears.", "the head bone (rigid)",
     "1 · site"),
    (("coverall",), "Coverall",
     "Low poly and today's person: their own clothes in the coverall's colour, with a collar, zip and reflective bands. "
     "Realistic: a shell 16 mm off the body with folds, the body under it left out.",
     "bends with the body (its own weights)", "2 · workshop / offshore"),
    (("ears",), "Ear defenders", "Two cups with cushions on a headband, or on clips at a helmet.",
     "the head bone (rigid)", "2 · workshop / offshore"),
    (("lifejacket",), "Life jacket", "An inflatable-style collar round the neck down the chest, a waist belt, a buckle.",
     "bends with the chest", "2 · workshop / offshore"),
    (("harness", "lanyard"), "Fall-arrest harness with lanyard",
     "Shoulder, chest, waist and leg straps, a back ring and side rings; a lanyard with an energy absorber and a hook.",
     "straps bend with the body; the lanyard hangs from the back ring", "2 · workshop / offshore"),
    (("suit",), "Offshore survival suit", "A looser shell (34 mm off the body) with a hood collar, dark knees, seat and "
     "cuffs, reflective bands on arms and legs.", "bends with the body (its own weights)", "2 · workshop / offshore"),
]


def items_table():
    s = load("results", "sizes.json") or {}
    det = {}
    low = {}
    for key, r in s.items():
        tgt = low if key.startswith("lowpoly") else det
        if key.startswith("today") and any(k in r["per_item"] for k in ("coverall", "suit")):
            r = dict(r, per_item={k: v for k, v in r["per_item"].items() if k not in ("coverall",)})
        for k, v in r["per_item"].items():
            tgt[k] = max(tgt.get(k, 0), v)
    h = ["<table><tr><th>Item</th><th>What the code makes</th><th>How it rides the rig</th>"
         "<th>Triangles (detailed · low poly)</th><th>Set</th></tr>"]
    for keys, title, what, rides, st in ITEMS:
        d = sum(det.get(k, 0) for k in keys)
        lo = sum(low.get(k, 0) for k in keys)
        h.append(f"<tr><td><b>{e(title)}</b></td><td>{e(what)}</td><td>{e(rides)}</td>"
                 f"<td>{n(d) if d else '–'} · {n(lo) if lo else '–'}</td><td>{e(st)}</td></tr>")
    h.append("</table>")
    return "\n".join(h)


def facts_list(key, limit=None):
    f = load("licences", "ppe_facts.json", default={})
    xs = f.get(key, [])[:limit]
    return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in xs) + "</ul>"


def vest_table():
    v = load("results", "vest_areas.json")
    if not v:
        return ""
    h = ["<table><tr><th>Vest of the prototype</th><th>Fluorescent cloth</th><th>Reflective bands</th></tr>"]
    for k, r in v.items():
        h.append(f"<tr><td>{e(k)} m</td><td>{r['ppe_vest'] + r.get('ppe_trim', 0) * 0:.2f} m²</td>"
                 f"<td>{r['ppe_band']:.2f} m²</td></tr>")
    h.append("<tr><td><i>Class 2 asks at least (secondary sources)</i></td><td><i>0.50 m²</i></td><td><i>0.13 m²</i></td></tr>"
             "<tr><td><i>Class 1 asks at least</i></td><td><i>0.14 m²</i></td><td><i>0.10 m²</i></td></tr></table>")
    return "\n".join(h)


# --------------------------------------------------------------------------------------------------- tasks, choices
TASKS = [
    ("P0", True, "PPE kit – the API piece",
     "Opus · High", "M", "People", "your picks",
     "The prototype's “measure the figure, then tailor” as app code: <code>core/ppe.py</code> (new, no Blender, own "
     "tests): the body's measure, the ten items, outfits, colour schemes. The saved settings of a person (items, "
     "scheme) get their names. Nothing visible yet – every later piece builds on it."),
    ("P1", True, "Site PPE on today's person",
     "Opus · Medium", "M", "People", "P0",
     "Hard hat with chin strap, hi-vis vest, safety boots, gloves, safety glasses as ticks in the person's settings; an "
     "outfit “Site”; PC-check line, test-tour stop, guide. Carrying (0157) and the tool change (0156) keep working: "
     "gloves keep the finger poses."),
    ("P2", True, "Workshop and offshore PPE",
     "Opus · High", "M", "People", "P1",
     "Coverall, ear defenders, life jacket, fall-arrest harness with lanyard, survival suit; outfits Workshop, Offshore "
     "deck, Work at height, Vessel transfer. Head room and body width of a dressed person go into the walk paths' "
     "checks."),
    ("P3", True, "Colours per outfit and per company",
     "Sonnet · Medium", "S", "People", "P1",
     "A colour scheme per outfit (hat, vest, coverall, suit, life jacket) and company presets kept with the user's "
     "library folders. No fixed meaning for a hat colour – sites differ."),
    ("P4", True, "Low-poly look (0303's A and G)",
     "Opus · Medium", "M", "People", "P0",
     "The low-poly figure as a second look of today's person (own file <code>core/props_lowpoly.py</code>), a Look "
     "choice, PPE as colour blocks; the web 3D export and the clash check use it. Can run beside P1 (other files)."),
    ("P5", True, "Pack people – contract round 2",
     "Opus · High", "S–M", "Assets", "P0",
     "What this study found in 0362's contract: the height is checked at the crown, not at the top of whatever is on "
     "the head; a pack body has its own id beside the outfit; the code kit rides on a pack body; finger poses are "
     "checked for real. Shared file <code>blender/assets_scene.py</code> – one owner."),
    ("A1", True, "Pack set “Realistic bodies” (0303's B and C)",
     "Opus · High", "L", "Assets", "your browser check · P5 · picks 2 and 3",
     "In the private working repository: two to four bodies fitted to the 17 bones, the non-scan face, finger poses "
     "that grip, skin; <code>OWNERSHIP.md</code>, <code>CREDITS.txt</code>, its own pick page with pictures for you. "
     "The app shows today's person under the same id when the pack is not there."),
    ("E", False, "Body variety (0303's E)",
     "Sonnet · Medium", "S–M", "Assets", "A1",
     "Slim / average / heavy, short hair without a helmet, a mix button for a group. MakeHuman's CC0 shapes are a "
     "source worth a try here (licence read; not tried in this study)."),
    ("F", False, "Cloth folds close up (0303's F)",
     "Opus · High", "M", "People", "P2 · study 0588's picks",
     "Folds at elbows, knees and waist from the soft-parts study's method instead of the prototype's simple ripples. "
     "Only matters nearer than about 4 m."),
    ("H", False, "Bring your own figure (0303's H)",
     "Opus · Medium", "M", "People", "P5",
     "A figure the user downloaded himself (MakeHuman / MPFB, Mixamo, MetaHuman, Reallusion – “user's own download "
     "only” in the table) read into a project and mapped onto the 17 bones. Never shipped by Fresing."),
]

CHOICES = [
    ("looks", "1 · Which looks to build", [
        ("ppe+lowpoly", True, "PPE on today's person and the low-poly look now; realistic bodies as a pack set after it",
         "Everything that is code and free first (P0–P4). The realistic set (A1) follows when the licence line is "
         "confirmed."),
        ("ppe", False, "Only PPE on today's person for now", "Smallest step: P0–P3. Low poly and realistic wait."),
        ("all", False, "All three looks at once", "P0–P5 and A1 together – more chats at the same time, the pack set "
         "still waits for the browser check."),
    ]),
    ("base", "2 · The base of the realistic bodies", [
        ("hbm", True, "Blender Studio's Human Base Meshes, after your browser check",
         "The base 0303 used; fitted and walked in the prototype. The file says CC0; the web line is yours to confirm "
         "(steps above)."),
        ("makehuman", False, "MakeHuman / MPFB's CC0 base instead",
         "Licence read at its source and clear, made by hand (no scan of a person), shapes for body variety. Not "
         "tried in this study – the fitting work starts again."),
        ("wait", False, "No realistic bodies for now", "Only the code looks; A1 is not started."),
    ]),
    ("face", "3 · The face of a realistic person", []),          # filled in below (after the pictures were looked at)
    ("first", "4 · Which PPE first", [
        ("site", True, "The site set first: hard hat with chin strap, hi-vis vest, boots, gloves, glasses",
         "These five are in every other outfit too. Then the workshop and offshore items (P2)."),
        ("offshore", False, "Offshore first: survival suit, life jacket, harness, helmet, boots, gloves",
         "The vessel and wind pictures first; the vest and the workshop follow."),
        ("all", False, "All ten in one task", "One bigger task (P1 + P2 together), nothing visible until it is done."),
    ]),
    ("clothes", "5 · Clothes on the realistic bodies", [
        ("kit", True, "The same code kit, tailored on the pack body",
         "One kit for every look and every body, colours and items stay settings, works without the pack. Close up it "
         "looks like the pictures here: clean, a little stiff."),
        ("dressed", False, "Dressed figures made by hand in the pack, one per outfit",
         "The best look close up (real folds). Every outfit on every body is its own pack item; colours and single "
         "items are much harder to change."),
        ("both", False, "Code kit now, hand-made hero outfits later", "The kit first; one or two hand-made outfits for "
         "close shots when the pack set exists."),
    ]),
    ("colours", "6 · Colours", [
        ("schemes", True, "A scheme per outfit plus company presets",
         "Hat, vest, coverall, suit and life jacket colours as one scheme; a company saves its own. No fixed meaning "
         "of hat colours."),
        ("fixed", False, "Fixed outfits only", "The six outfits as shown; no colour settings."),
        ("free", False, "Every item's colour free per person", "Most freedom, more settings per person."),
    ]),
    ("ccby", "7 · Sources that ask for a credit (CC-BY)", [
        ("no", True, "Only CC0 and MIT material in the app and the pack",
         "Nothing a customer has to credit. CC-BY sources stay “the user's own download”."),
        ("pack", False, "CC-BY allowed in the pack, with a credits file",
         "Opens a few more sources (one single SMPL body, hard hats on Sketchfab). The credit duty travels with every "
         "copy – also into your users' projects and pages."),
    ]),
    ("cloth", "8 · Cloth close up", [
        ("now", True, "Shells with simple folds now, better folds after the soft-parts study (0588)",
         "What the pictures show ships first; task F improves it later."),
        ("wait", False, "Wait with the coverall and suit on realistic bodies until the folds are good",
         "Hat, vest, boots, gloves, glasses come now; shells later."),
    ]),
]
FACE = [
    ("made", "The non-scan head as the start, reshaped by Fresing's own numbers – you approve every face",
     "The pack task (A1) opens the eyes and sets nose, jaw, brow and cheeks from a table Fresing writes; its pick page "
     "shows you each face before it ships. A face is judged by eye, so the approval is yours."),
    ("generic", "The bundle's non-scan head as it comes", "The fourth face in the picture. Least work – but most of "
     "it lies within 2–3 mm of the scan, so it is not proof of “nobody”."),
    ("own", "Today's person's face, made in code, on the realistic body",
     "Fresing's own from the first point and furthest from the scan; the simplest look (the fifth face, not finished "
     "in the prototype)."),
    ("covered", "Realistic people never bare-headed: always hat and glasses over a plain face",
     "Hides most of the face in every picture; no close portraits."),
]


def choices_html(face_star="made"):
    h = []
    for key, title, opts in CHOICES:
        if key == "face":
            opts = [(k, k == face_star, t, p) for k, t, p in FACE]
            opts.sort(key=lambda o: not o[1])
        h.append(f"<div class=choice><h3>{e(title)}</h3>")
        for value, star, label, text in opts:
            h.append(f"<div class=opt><label><input type=radio name='{key}' value='{value}'{' checked' if star else ''}> "
                     f"{'<span class=star>★</span> ' if star else ''}{label}</label><p>{text}</p></div>")
        h.append("</div>")
    return "\n".join(h)


def tasks_html():
    h = ["<table class=tasks><tr><th>Build</th><th>Task</th><th>What you get</th><th>Model · effort</th><th>Size</th>"
         "<th>Lane</th><th>Waits for</th></tr>"]
    for key, on, title, model, size, lane, waits, text in TASKS:
        h.append(f"<tr><td><label><input type=checkbox class=task value='{key}'{' checked' if on else ''}> "
                 f"<b>{key}</b></label></td><td><b>{title}</b></td><td>{text}</td><td>{e(model)}</td><td>{e(size)}</td>"
                 f"<td>{e(lane)}</td><td>{e(waits)}</td></tr>")
    h.append("</table>")
    return "\n".join(h)


CSS = """
/* VOICE: a calm study sheet – the licence table first, then pictures, then the choices
   COLOUR and TYPE: white page, dark text, an amber star, a green copy bar; system sans
   LAYOUT: one column up to 1180 px; wide tables scroll sideways, the licence table turns into cards on a phone */
:root{color-scheme:light}
html,body{background:#fff;color:#1c2430}
*{box-sizing:border-box;min-width:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1180px;margin:0 auto;padding:24px 24px 170px;line-height:1.5;overflow-x:clip}
h1{font-size:30px;line-height:1.1;margin:0 0 6px}h2{margin-top:40px;font-size:21px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
h3{font-size:17px;margin-top:22px}.lead,.note{color:#3d4757}.small{font-size:12.5px;color:#4a5566}
.legal{background:#fff7e0;border:1px solid #e6cf8a;border-radius:6px;padding:8px 12px;margin:10px 0}
img{max-width:100%;height:auto;display:block;border-radius:4px}video{max-width:100%;border-radius:4px;display:block}
figure{margin:14px 0}figcaption{font-size:13px;color:#4a5566;margin:4px 0 12px}
a.zoom{display:block;cursor:zoom-in}
table{border-collapse:collapse;font-size:13.5px;display:block;overflow-x:auto;margin:10px 0}
th,td{border:1px solid #d6dbe4;padding:5px 7px;vertical-align:top;text-align:left}th{background:#f2f4f8}
code{background:#f2f4f8;padding:0 3px;border-radius:3px;font-size:92%}
.links a{font-size:12.5px}.grp th{background:#e3e9f3;font-size:14px}
.v,.rd{display:inline-block;border-radius:10px;padding:1px 9px;font-weight:600;font-size:12.5px;white-space:nowrap}
.v.app{background:#d9f0dc;color:#17561f}.v.pack{background:#d5edf1;color:#0d4f5c;white-space:normal}
.v.own{background:#fdecc4;color:#6f4a00}.v.no{background:#f8d7d7;color:#7d1818}.v.nr{background:#e6e8ec;color:#3d4757}
.rd.ok{background:#d9f0dc;color:#17561f}.rd.part{background:#fdecc4;color:#6f4a00}.rd.nr{background:#e6e8ec;color:#3d4757}
#filter{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}
#filter button{border:1px solid #b9c2d0;background:#fff;border-radius:16px;padding:5px 12px;font:inherit;font-size:13.5px;cursor:pointer;min-height:34px}
#filter button[aria-pressed=true]{background:#1c2430;color:#fff;border-color:#1c2430}
table.lic{font-size:12.8px}table.lic td:nth-child(1){min-width:200px}table.lic td:nth-child(4),table.lic td:nth-child(8){min-width:150px}
table.lic td:nth-child(5),table.lic td:nth-child(6),table.lic td:nth-child(7){min-width:105px}
table.lic td:nth-child(2){min-width:96px}.v{white-space:normal!important}button.more{display:none}
.choice{border:1px solid #d6dbe4;border-radius:6px;padding:12px 16px;margin:14px 0}
.choice h3{margin:0 0 6px}.opt{margin:8px 0 8px 4px}.opt label{font-weight:600;cursor:pointer}
.opt p{margin:2px 0 0 26px;font-size:14px;color:#3d4757}.star{color:#b06f00}
input[type=radio],input[type=checkbox]{width:18px;height:18px;vertical-align:-3px}
ol.steps li{margin:4px 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.two figure{margin:0}
pre{background:#f2f4f8;padding:10px 12px;border-radius:5px;font-size:12.5px;overflow-x:auto;line-height:1.4}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1f3a2a;color:#e8f3ea;padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;z-index:5}
#bar code{background:#2c4d39;color:#fff;flex:1 1 380px;padding:6px 8px;font-size:13px;overflow-wrap:anywhere}
#bar input{flex:0 1 220px;padding:6px;border-radius:3px;border:0;font:inherit}
#bar button{background:#6cbf6c;color:#10240f;border:0;border-radius:3px;padding:7px 16px;font:inherit;font-weight:700;cursor:pointer;min-height:36px}
#big{position:fixed;inset:0;background:rgba(10,14,20,.93);display:none;z-index:9;overflow:auto;cursor:zoom-out}
#big img{max-width:none;border-radius:0;margin:auto}#big.fit img{max-width:100%;max-height:100vh}
#big.on{display:flex}
@media (max-width:760px){
 body{padding:14px 12px 230px}h1{font-size:25px}.two{grid-template-columns:1fr}
 table.lic{display:block;border:0}table.lic thead{display:none}
 table.lic tbody,table.lic tr,table.lic td,table.lic th{display:block;width:auto;min-width:0!important}
 table.lic tr{border:1px solid #c9d2df;border-radius:6px;margin:10px 0;padding:4px 0;background:#fff}
 table.lic tr.grp{border:0;margin:18px 0 0;padding:0}
 table.lic td{border:0;border-top:1px solid #edf0f5;padding:6px 10px}table.lic td:first-child{border-top:0}
 table.lic td[data-l]::before{content:attr(data-l);display:block;font-size:11.5px;font-weight:700;color:#5a6577;text-transform:uppercase;letter-spacing:.03em}
 table.lic td[data-l='Source']::before{display:none}
 table.lic td:nth-child(n+5){display:none}table.lic tr.open td:nth-child(n+5){display:block}
 button.more{display:inline-block;margin-top:6px;border:1px solid #b9c2d0;background:#f7f9fc;border-radius:14px;padding:4px 12px;font:inherit;font-size:13px;min-height:32px;cursor:pointer}
 button.more::after{content:' ▾'}tr.open button.more::after{content:' ▴'}
}
"""

JS = """
{
const $ = id => document.getElementById(id);
function line(){
  const parts=[];
  document.querySelectorAll(".choice").forEach((ch,i)=>{
    const r=ch.querySelector("input[type=radio]:checked"); if (r) parts.push(`${i+1} ${r.value}`);
  });
  const t=[...document.querySelectorAll("input.task:checked")].map(x=>x.value);
  const n=$("note").value.trim();
  return "0599 pick: "+parts.join(" · ")+" · tasks "+(t.join(" ")||"none")+(n?" · note: "+n:"");
}
function upd(){ $("out").textContent=line(); }
document.querySelectorAll(".choice input, input.task").forEach(i=>i.addEventListener("change",upd));
$("note").addEventListener("input",upd);
$("copy").addEventListener("click",async()=>{
  const t=line();
  try{ await navigator.clipboard.writeText(t); $("copied").textContent="Copied"; }
  catch(err){ const r=document.createRange(); r.selectNodeContents($("out")); const s=getSelection(); s.removeAllRanges(); s.addRange(r); $("copied").textContent="Selected – press Ctrl+C"; }
});
upd();
// the licence table's filter
document.querySelectorAll("#filter button").forEach(b=>b.addEventListener("click",()=>{
  document.querySelectorAll("#filter button").forEach(x=>x.setAttribute("aria-pressed", x===b));
  const want=b.dataset.v.split(" ");
  document.querySelectorAll("#lic tr[data-v]").forEach(tr=>{ tr.hidden = !(want[0]==="all" || want.includes(tr.dataset.v)); });
  document.querySelectorAll("#lic tr.grp").forEach(g=>{
    let n=g.nextElementSibling, any=false;
    while(n && !n.classList.contains("grp")){ if(!n.hidden) any=true; n=n.nextElementSibling; }
    g.hidden=!any;
  });
}));
document.querySelectorAll("button.more").forEach(b=>b.addEventListener("click",()=>b.closest("tr").classList.toggle("open")));
// pictures open large on a click: first fitted to the window, a second click shows every pixel, a third closes
const big=$("big"), bi=big.querySelector("img");
document.querySelectorAll("a.zoom").forEach(a=>a.addEventListener("click",ev=>{
  ev.preventDefault(); bi.src=a.href; big.className="on fit";
}));
big.addEventListener("click",()=>{ if(big.classList.contains("fit") && bi.naturalWidth>innerWidth*1.15) big.className="on"; else big.className=""; });
document.addEventListener("keydown",ev=>{ if(ev.key==="Escape") big.className=""; });
}
"""


def build(face_star="made"):
    table, count, reads, total = licence_table()
    crowd, got = crowd_table()
    pack = load("results", "pack_path.json") or {}
    walk = load("results", "walk.json") or {}
    text = load("results", "text.json") or {}          # sentences written after the pictures and numbers were read
    T = lambda k, d="": text.get(k, d)                 # noqa: E731
    may = count["app"] + count["pack"]
    short_cost = T("short_cost")
    pack_html = T('pack_html', '<p class=note>(not run)</p>').replace(
        '{PW50}', pic('pack_walk_50', 'From the app: two pack people (1.65 and 1.85 m) and one of today’s persons, halfway along their paths.')).replace(
        '{PW85}', pic('pack_walk_85', 'Near the end of the walk.'))
    parts = []
    A = parts.append
    A(f"""<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>0599 – people, round 2: licences and PPE clothes</title>
<meta name="claude:search" content="A study pick page about people (workers) in an engineering render app: a licence table of {total} sources of 3D human bodies, rigs, motion data, PPE models and textures, each read at its source with a verdict (ship in the app, ship in the paid assets pack, user's own download only, no), Creative Commons CC0 and CC-BY, GPL, MIT; rendered comparison pictures of three looks of a person (today's, low poly, realistic) in work clothes and PPE: hard hat with chin strap, hi-vis vest, coverall, offshore survival suit, life jacket, safety boots, gloves, safety glasses, ear defenders, fall-arrest harness; a generic face; render cost of 40 people; build tasks with tick boxes, radio-button choices with recommendations and a Copy bar.">
<style>{CSS}</style></head><body>
<h1>People, round 2 – licences and PPE clothes</h1>
<p class=lead>Study 0599, {DATE} – findings only. It replaces study 0303's page, which was never published.</p>
<p class=legal><b>Not legal advice – each licence was read at its source on {DATE}.</b> A page that could not be opened is
marked “not read” and gets no verdict; nothing here is from memory or from a copy elsewhere. Licences change: the
build tasks read their source once more on the day they use it.</p>

<h2>In short</h2><ul>
<li><b>What may ship is a short, clear list:</b> material under CC0 (“no rights reserved”) or MIT. Read at the source
and fine for the app, for a pack you sell and for your users' pictures and videos: MakeHuman / MPFB's bodies, Quaternius'
base characters and animations, Mesh2Motion, KayKit, Poly Haven, ambientCG (all CC0) and Microsoft's Rocketbox (MIT).
Of {total} sources, {may} may ship, {count['own']} are “the user's own download only”, {count['no']} are a no,
{count['nr']} could not be read.</li>
<li><b>The realistic bodies of study 0303</b> (Blender Studio's Human Base Meshes): the bundle's own file says CC0 on
every asset. The licence line on blender.org itself could not be read – the site refuses tools. <b>One two-minute
check for you in a browser</b> (steps below) before the pack task starts.</li>
<li><b>No PPE model that may ship was found anywhere.</b> No CC0 hard hat, hi-vis vest, safety boots, harness, survival
suit, ear defenders, safety glasses or coverall (59 model pages opened on Sketchfab: 20 ask for a credit, none is CC0).
So the PPE is <b>made in code</b>: Fresing's own, fits the app's licence, works without the pack.</li>
<li><b>The prototype dresses all three looks in all ten PPE items</b> with one piece of code: it measures the figure
and tailors the clothes to it. Pictures below at 2, 6 and 20 m, a hi-vis close-up, the offshore set, a walk clip.</li>
{short_cost}
<li><b>The face:</b> the realistic bodies are scans of real people. The scan's face is replaced by a head that was
modelled, not scanned – nobody's face. Pictures below.</li>
<li><b>The app's own pack path</b> (task 0362) took the dressed realistic figure from a test pack and walked it at
three heights. Three gaps in its contract showed up (task P5).</li>
<li><b>Mixamo, MetaHuman, Reallusion and everything that asks for a credit</b> stay “the user's own download”: never in
the app or the pack.</li>
<li><b>What the prototype does not do well yet:</b> {T('short_faults', 'the realistic shoulders are boxy, folds are simple ripples, the realistic hands do not grip yet.')}</li>
</ul>

<h2>Licences – every source, read at its source</h2>
<p>{total} sources, each opened at its own address on {DATE}: <b>{reads.get('read', 0)} read</b>,
{reads.get('partly read', 0)} partly read (the row says which part), {reads.get('not read', 0)} not read (the site
refuses tools or is not allowed on this machine). The four columns (a)–(d) are the four uses your brief asks for. The
seven lines that decide most (Poly Haven, Quaternius, Mesh2Motion, ambientCG, MakeHuman, MPFB, Rocketbox) were opened a
second time by the worker itself: the same words.</p>
<p class=small><span class='v app'>ship in the app</span> may be in the public repository and so in the pack too ·
<span class='v pack'>ship in the pack</span> may be in the pack you sell ·
<span class='v own'>user's own download only</span> the app may read what a user fetched himself, Fresing ships none of it ·
<span class='v no'>no</span> · <span class='v nr'>not read – no verdict</span></p>
<div id=filter role=group aria-label='Show'>
<button data-v='all' aria-pressed=true>All {total}</button>
<button data-v='app pack' aria-pressed=false>May ship ({may})</button>
<button data-v='own' aria-pressed=false>User's own download ({count['own']})</button>
<button data-v='no' aria-pressed=false>No ({count['no']})</button>
<button data-v='nr' aria-pressed=false>Not read ({count['nr']})</button></div>
{table}

<h3>One check for you: the bundle's licence line</h3>
<p>Everything else about the realistic bodies was read. This one line sits on a page that answers tools with “403” –
a person's browser opens it.</p>
<ol class=steps>
<li>Open <a href='https://www.blender.org/download/demo-files/' rel=noopener>blender.org/download/demo-files</a> in
your browser.</li>
<li>Click the tab <b>Asset Bundles</b> (or press Ctrl+F and type <b>Human Base Meshes</b>).</li>
<li>Read the line under <b>Human Base Meshes</b>. It should name the licence <b>CC0</b> (or “public domain”).</li>
<li>Save the page (Ctrl+S) or make a screenshot with today's date and send it to the lead chat: it goes into the pack
set's <code>OWNERSHIP.md</code>.</li>
</ol>
<p><b>If it says CC0:</b> the verdict “ship in the pack” stands. <b>If it says CC-BY or nothing:</b> tell the lead –
then choice 2 below becomes MakeHuman's base, whose licence page was read in full. Doubts about a single asset go to
Blender Studio in writing (its remixing page names cloudsupport@blender.org).</p>

<h3>What the licence kinds mean for Fresing</h3>
{family_table()}
<p class=small>The app is GPL: the GPL covers the program, not in general what a user makes with it. A line “your
pictures, videos and exported pages are yours” in the app's and the pack's licence text would say so in plain words
– that text is not part of this study.</p>

<h3>Names, logos and shapes to keep away from</h3>
{facts_list('marks')}

<h2>The route into the pack</h2>
<table>
<tr><th>Part</th><th>Where it lives</th><th>Whose it is</th><th>Without the pack</th></tr>
<tr><td><b>Today's person</b> and the <b>low-poly person</b></td><td>Code in the free app</td><td>Fresing's, GPL</td>
<td>Always there</td></tr>
<tr><td><b>The ten PPE items</b>, outfits, colour schemes</td><td>Code in the free app (one kit for every look and
body)</td><td>Fresing's, GPL – nothing from outside</td><td>Always there</td></tr>
<tr><td><b>Realistic bodies</b> (fitted to the rig, non-scan face, finger poses, skin)</td><td>Items of the Fresing
assets pack, made in the private working repository</td><td>Fresing's work on a CC0 base. Fresing owns what it adds;
the base stays free for everyone</td><td>Today's person under the same id – the project opens and renders</td></tr>
<tr><td><b>Cloth and skin pictures</b>, if any</td><td>Pack</td><td>Fresing's own, or CC0 from Poly Haven / ambientCG
reworked</td><td>Plain colours from code</td></tr>
</table>
<h3>How a CC0 base becomes Fresing's own item</h3>
<p>The pack set's folder in the private repository gets two files (study 0344's rule). Proposed content:</p>
<pre>sets/people_realistic/OWNERSHIP.md
  Base:      human-base-meshes-bundle-v1.4.1.zip from download.blender.org
             50,643,039 bytes · sha256 811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515
             assets used: "Realistic Male Body", "Realistic Female Body", "Head - Generic Topology" (names as in the file)
  Licence:   CC0 – as read in the file on {DATE}; the web page's line: screenshot of &lt;date&gt; by the owner
  Not used:  the two stylised bodies (a text in the file names the Rain rig, CC-BY 4.0)
  Changes:   fitted to Fresing's 17 bones and rest pose · weights · face replaced by the non-scan head and reshaped ·
             finger poses · skin and eyes · scaled so the crown is at the asked height
  Made with: Blender 5.2.3 and the scripts in this folder (commit …)   ·   No AI-made part / which part
  Likeness:  no scan face kept; the owner looked at every face on &lt;date&gt; and approved it
  Approved:  Sebastian, &lt;date&gt;

sets/people_realistic/CREDITS.txt      (a courtesy – CC0 asks for none)
  Body base meshes: Blender Studio's Human Base Meshes bundle (CC0). Reworked by Fresing.</pre>
<p>Nothing from outside goes into the public repository: the realistic bodies are pack items only, and the PPE and the
two code looks are written from nothing. <code>THIRD-PARTY-NOTICES.md</code> therefore gets no new entry from the
people tasks in the app; the pack's own notice file names the base.</p>

<h3>The app's pack path today (task 0362) – tried</h3>
{pack_html}

<h2>The face</h2>
<p>The realistic bodies are 3D scans of two real people. A licence cannot give away a person's face, so the pack never
ships a scan's face. Four ways to get a face that is nobody's:</p>
{pic('heads_bare', T('cap_heads_bare', 'The same body with five faces, bare head.'))}
{pic('heads_hat', T('cap_heads_hat', 'The same five with hard hat, chin strap and safety glasses – how a person is seen most of the time.'))}
{pic('heads_generic', T('cap_heads_generic', 'Male and female body: the scan face and the non-scan head side by side.'))}
{T('face_html')}

<h2>The three looks in work clothes and PPE</h2>
<p>Left to right in every picture: <b>today's person</b> · <b>low poly</b> · <b>realistic</b>. One kit made all the
clothes; nothing was placed by hand. Click a picture to see it large.</p>
{pic('rows_site_2m', 'Site outfit at 2 m: hard hat with chin strap, hi-vis vest, coverall, gloves, safety glasses, boots.')}
<div class=two>{pic('rows_site_6m', 'The same at 6 m.')}{pic('rows_site_20m', 'At 20 m – how people stand beside a machine in most pictures.')}</div>
{pic('rows_site_back', 'From behind: the two bands round the body and the two over the shoulders.')}
<h3>Hi-vis close up</h3>
<div class=two>{pic('hivis_close', 'Realistic body, site outfit, 2 m away with a long lens. This close the prototype’s faults show: stepped edges on the shoulder bands (they are painted on the vest’s faces) and a box-shaped coverall shoulder.')}{pic('hivis_close_back', 'The same from behind.')}</div>
{pic('hivis_three', 'The vest alone on the three looks.')}
<h3>Work at height</h3>
{pic('rows_height_2m', 'Fall-arrest harness with lanyard, height helmet, orange coverall with bands, at 2 m.')}
<div class=two>{pic('rows_height_6m', 'At 6 m.')}{pic('rows_height_20m', 'At 20 m.')}</div>
{pic('rows_height_back', 'From behind: the back ring, the lanyard with its energy absorber and hook.')}
<h3>The offshore set</h3>
{pic('offshore_three', 'Vessel transfer on the three looks: survival suit, life jacket, harness, helmet with chin strap, gloves, boots.')}
<div class=two>{pic('offshore_three_back', 'From behind.')}{pic('offshore_close', 'Close up on the realistic body.')}</div>
{pic('offshore_outfits', 'The three offshore outfits on the realistic body: deck work · work at height · vessel transfer.')}
<h3>Every item by itself, and colours</h3>
{pic('items', 'The items one by one on the realistic body in a grey coverall: hard hat with chin strap · glasses · ear defenders · vest · coverall · survival suit · life jacket · boots · gloves · harness with lanyard. Fault: without boots the trouser legs stop short of the bare feet.')}
{pic('colours', 'The same site outfit in five colour sets on the three looks – a scheme is a setting, a company can save its own.')}
<h3>Walking</h3>
{T('walk_html', '<p class=note>(not made)</p>')}

<h2>PPE – what was made and what comes first</h2>
{items_table()}
<p><b>Order proposed:</b> set 1 (site) first – its five items are part of every other outfit –, then set 2. A source
that may ship exists for none of the ten, so all are code. Poly Haven's CC0 life jacket (9,000 triangles), rubber
boots and garden gloves are scans of single objects in one fixed shape: no use on a body that moves.</p>
<h3>How the clothes ride the rig (tasks 0157 carrying, 0156 tool change)</h3>
<ul>
<li><b>Hard parts follow one bone:</b> hat, glasses and ear defenders the head; boots the foot and shin. They never
bend.</li>
<li><b>Soft parts take the body's own weights</b> at the nearest point of the body under them, so a sleeve bends
exactly where the arm bends. No second rig, nothing to keep in step.</li>
<li><b>Gloves are the figure's own hands</b> in another colour plus a cuff: the six finger poses (open, grip, point)
keep working, so carrying and the tool change need no change.</li>
<li><b>The lanyard hangs</b> from the harness; clipping its hook to a rail and keeping it there while the person moves
is a job for the cable code – not in the prototype.</li>
<li><b>Room:</b> a hard hat adds about 33 mm on top, a survival suit about 35 mm all round, a life jacket about 60 mm
in front. A walk path's “needs 0.25 m on each side” covers the width; the head-room check must take the hat.</li>
</ul>
<h3>The hi-vis look (EN ISO 20471) – a look, never a claim</h3>
<p>The standard's own text is paid and was not read; these numbers are from pages of EU-OSHA, a test institute and two
clothing makers that agree. The prototype's vest follows them: bands 50 mm wide, level, more than 50 mm apart, the
lowest more than 50 mm above the hem.</p>
{facts_list('hivis', 8)}
{vest_table()}
<p class=small>Areas measured on the prototype's meshes. The app should never print a class or the standard's number on
a person: a render is a picture, not a certificate.</p>
<h3>Hard-hat colours: no rule that holds everywhere</h3>
{facts_list('hats')}
<p>So a hat's colour is a free setting inside a colour scheme (choice 6), with no meaning built in.</p>
<h3>The offshore set, as the pages read describe it</h3>
{facts_list('offshore', 10)}
<p class=small>Not verified (pages not readable or not found): {e('; '.join((load('licences', 'ppe_facts.json', default={}).get('not_verified') or [])[:8]))}.</p>

<h2>Cost and size – measured</h2>
<p class=note>Measured on the {MACHINE}. Your PC renders on its RTX 3090 and will be several times faster – that is an
expectation, not measured; memory on the card is the number to watch with many realistic people.</p>
<h3>40 people in one picture (study 0303's test again: 960 × 540, 64 samples, people 1.4 m apart, camera 25 m away)</h3>
{crowd}
{T('crowd_html')}
<h3>One person: triangles and size in a saved project</h3>
{sizes_table()}
{T('sizes_html')}

<h2>Build tasks – tick what you want</h2>
<p class=note>Cut by study 0585's rules: the API piece first, then pieces that each own their files. The ticks go
into the copy line.</p>
{tasks_html()}
<p class=small>0303's letters: A and G → P4 · B and C → A1 · D → P0–P3 · E, F, H stay. Shared files, one owner each:
<code>core/props_detail.py</code> (P1), <code>blender/props_scale.py</code> (P1, then P4), <code>core/person_rig.py</code>
and <code>blender/person_rig.py</code> (not changed – the kit binds through them), <code>core/people.py</code> and
<code>blender/people.py</code> (P2: head room and width), <code>blender/assets_scene.py</code> (P5),
<code>THIRD-PARTY-NOTICES.md</code> (no change).</p>

<h2>Choices for you</h2>
<p class=note>★ = recommended. The bar at the bottom copies your picks as one line to paste into the lead chat.</p>
{choices_html(face_star)}

<h2>For the lead</h2>
<ul>
<li>Numbers and the licence research: <code>tasks/0599/</code> (<code>results/</code>; <code>licences/</code> holds the
three research agents' notes and rows with every address opened; <code>make_page.py</code> writes this page). The
prototype's scripts: <code>tasks/0599_proto/</code> on the branch <code>claude/funny-cerf-79ndhf</code> only. Nothing of
the app changed. The Human Base Meshes bundle is not in the repository.</li>
<li>Study 0303's page and branch are replaced by this page; its build tasks A–H map as written above.</li>
<li>Before A1 starts: the owner's browser check of the bundle's licence line (steps above). Until then the verdict
is conditional.</li>
<li>Contract findings for P5 (0362): {T('lead_contract', 'see the pack path section')}.</li>
<li>Sources not read are listed in the table (filter “Not read”): none of them is needed for the route proposed. A
build task that wants one reads it first.</li>
<li>Every build task that touches a source reads its licence again on its day and writes file, hash and date down –
Quaternius has had a stricter own licence for some new kits since 28 Aug 2026, MakeHuman's asset repository has been
offline since autumn 2026, Sketchfab's terms changed on 27 Oct 2026.</li>
</ul>

<div id=big><img alt=''></div>
<div id='bar'><code id='out'></code><input id='note' placeholder='a note (optional)'><button id='copy'>Copy</button><span id='copied'></span></div>
<script>{JS}</script></body></html>
""")
    os.makedirs(PAGE, exist_ok=True)
    with open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8") as f:
        f.write("".join(parts))
    return count, reads, total


if __name__ == "__main__":
    if SRC:
        make_pictures()
    star = (load("results", "text.json") or {}).get("face_star", "made")
    print(build(star))
