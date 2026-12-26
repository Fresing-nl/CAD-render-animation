"""Task 0570: write the pick page ``tasks/0570_page/`` (index.html + img/) from the renders in ``tasks/0570/out``.

    python3 tasks/0570/make_page.py

Pictures: the renders are 1280 x 720 at the app's Preview quality (see the report: Final at 1920 / 2560 px takes far
over 6 minutes a picture on the web machine); each goes in as a JPEG of the same size, some with a 100 % crop.
"""

from __future__ import annotations

import html
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PAGE = os.path.join(os.path.dirname(HERE), "0570_page")
IMG = os.path.join(PAGE, "img")


def jpg(src: str, name: str, crop: str = "", width: int = 0) -> str:
    """Copy a render into img/ as a JPEG; ``crop`` = ImageMagick geometry (WxH+X+Y) of a 100 % crop."""
    os.makedirs(IMG, exist_ok=True)
    dst = os.path.join(IMG, name)
    args = ["convert", src]
    if crop:
        args += ["-crop", crop, "+repage"]
    if width:
        args += ["-resize", f"{width}x"]
    args += ["-strip", "-quality", "82", dst]
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        subprocess.run(args, check=True)
    return "img/" + name


def results(name: str) -> dict:
    out = {}
    p = os.path.join(OUT, name)
    if os.path.exists(p):
        for line in open(p):
            d = json.loads(line)
            key = (d.get("model"), d.get("kind") or d.get("proto"), "+".join(d.get("fix") or []) or d.get("variant", ""))
            if key in out:          # the second view of the same job (the wide deck pictures)
                key = (key[0], key[1] + "_wide", key[2])
            out[key] = d
    return out


BEFORE = results("before.jsonl") or results("../results_before.jsonl")
AFTER = results("after.jsonl") or results("../results_after.jsonl")
PROTO = results("proto.jsonl") or results("../results_proto.jsonl")

# ---- today's backgrounds -----------------------------------------------------------------------------------------

KINDS = [
    ("COLOR", "Plain colour", "Clean and quick; the right look for a product shot.",
     ["The backdrop burns out to pure white: the machine looks cut out and pasted on.",
      "The shadow is faint and very long (the studio's low key light) – the machine hardly stands on anything.",
      "A big machine (AT-100) comes out small in an empty white field."],
     "Keep. A soft floor tone (a few % grey) and a tighter contact shadow; frame big machines closer (Scene lane).",
     "low", ""),
    ("TRANSPARENT", "Transparent", "Renders like Plain colour, with a see-through background for the user's own.",
     ["Same as Plain colour (it is the same studio until the picture is saved).",
      "The shadow catcher's faint long shadow carries into the user's own background.",
      "–"],
     "Keep as it is; the contact-shadow change of Plain colour helps here too.", "none", ""),
    ("SKY", "Sky", "Sky light and a sun: good light, but nothing under the machine.",
     ["Looking down, everything under the horizon is a flat grey plane – 'grey nothing'.",
      "The hard sun shadow lies on that grey plane: reads as a test render, not a place.",
      "No scale: nothing tells how big the machine is."],
     "F5: a ground to the horizon – grass far, a gravel pad under the machine.", "low (2 materials, 24 triangles)", "F5"),
    ("HDRI", "360° photo", "With a photo picked it is as good as the photo; without one it is a dark studio.",
     ["Without a photo: a dark grey void with a dim machine.",
      "Nothing in the app says 'pick a photo' in the picture itself.",
      "The photo's ground is never under the machine's shadow (0311's photo ground is still open)."],
     "Show a ground like F5 until a photo is picked; the photo libraries (0506–0512) bring the rest.", "low", ""),
    ("SEA", "Sea", "Good water. The machine stands on nothing in it.",
     ["A white foam patch round the machine's foot reads as snow or ice, not water round a structure.",
      "The machine stands in the open sea with no foundation, vessel or platform: it only makes sense for a "
      "monopile or jacket.", "A land machine (AT-100) in the open sea makes no sense at all."],
     "Draw a foundation top (a transition piece) under the machine, or steer the user to Vessel deck; the foam patch "
     "only where a structure meets the water (Sea lane).", "low–medium", ""),
    ("DECK", "Vessel deck", "A working deck with containers and railings – readable for the crane.",
     ["The hull is a box: from any wider view the 'vessel' reads as a pontoon or a barge.",
      "The deck is one flat grey plate; the deckhouse a stack of white boxes.",
      "The railings are thin and far apart; no bulwark, no bitts, no deck gear."],
     "F3: a ship's hull (bow, stern, sheer, bulwark) round the same deck.", "low (+≈ 1,600 triangles)", "F3"),
    ("QUAY", "Quayside", "Sound concrete and water, but empty.",
     ["A wide empty concrete apron, very bright – nothing moored, nothing to lift from or to.",
      "The tall shed sits between camera and machine on the big model (AT-100): half the picture is a white box.",
      "Clean concrete with no wear, stains or wet edge."],
     "F4: a vessel moored along the quay, stained and wet dock concrete.", "low (+≈ 2,100 triangles)", "F4"),
    ("FACTORY", "Factory hall", "A tidy hall; the most 'render-like' of the halls.",
     ["Flat, shadowless light: the studio light comes in through the walls (they are see-through for every ray, so "
      "the camera can look in); the light lines in the roof light nothing.",
      "Spotless white floor and walls – no wear, no work.", "A big machine sees the hall from outside: a doll's house "
      "in a dark grey void."],
     "F1: the hall keeps its own light (walls see-through for the camera only, lamps under the light lines). "
     "F2: a used floor.", "F1: 1.45–1.9 × the time (too slow as it is); F2: free", "F1 F2"),
    ("CNC", "CNC workshop", "Green floor and a row of machines – reads as a workshop.",
     ["The same flat light as the factory hall.", "The CNC machines are plain boxes in one row.",
      "Clean floor, nothing on the benches."],
     "F1 + F2 (shared with every hall); later: pack machines with more shape (Assets lane).", "as F1+F2", "F1 F2"),
    ("ASSEMBLY", "Assembly hall", "Space for big machines, a crane runway – but the crane is scenery and the hall is "
     "empty.",
     ["The overhead crane cannot move (scenery only) and is not a crane of the Lifting plans.",
      "Sparse: a few benches and pallets far away; flat light.",
      "A tall machine: the camera ends up outside the hall."],
     "F1 + F2, and the new Workshop with a working crane (below) as its successor.", "as F1+F2", "F1 F2"),
    ("WAREHOUSE", "Warehouse", "The best of the halls: racks full of goods give scale and depth.",
     ["Flat light (as every hall).", "Racks repeat the same boxes – visible in a close shot.",
      "Slow: 105,000–167,000 triangles of racks and goods, the slowest hall to render (158 s for the test crane)."],
     "F1 + F2; racks as instances (one rack mesh, many copies) to save build time and memory.", "as F1+F2", "F1 F2"),
]

FIXES = [
    ("F1", "Hall light", "FACTORY", "crane",
     "The hall's walls stay see-through for the camera, but block light: the hall is lit by lamps under its light "
     "lines and a little by its windows and skylights. Shadows under the machine, light pools on the floor, darker "
     "corners."),
    ("F2", "Used hall floor", "CNC", "crane",
     "Worn paint where traffic goes, tyre tracks along the hall, a few oil stains, a little gloss – one app-made "
     "material per floor colour."),
    ("F3", "Ship's hull under the deck", "DECK", "at100",
     "The deck plate, containers, railings and house stay; the box hull gives way to a hull with a bow, a stern, "
     "sheer and a bulwark (an invented hull, red below the waterline)."),
    ("F4", "Life on the quay", "QUAY", "crane",
     "An invented vessel moored along the quay with its lines on the bollards; the apron gets stained, wet-edged "
     "dock concrete."),
    ("F5", "A ground under the sky", "SKY", "at100",
     "Grass to the horizon and a gravel pad under the machine instead of the grey plane: the sun's shadow falls on "
     "a place."),
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def t(d: dict | None, k: str = "render_s") -> str:
    return "–" if not d or d.get(k) is None else f"{d[k]:.0f} s"


def fig(src: str, cap: str, extra: str = "") -> str:
    return (f'<figure><a href="{src}" class="zoom"><img src="{src}" alt="{esc(cap)}" loading="lazy"></a>'
            f'<figcaption>{esc(cap)}{extra}</figcaption></figure>')


def radios(name: str, options: list, star: str) -> str:
    out = [f'<div class="pick" data-name="{esc(name)}">']
    for value, label in options:
        st = " ★" if value == star else ""
        chk = " checked" if value == star else ""
        out.append(f'<label><input type="radio" name="{esc(name)}" value="{esc(value)}"{chk}> {esc(label)}{st}</label>')
    out.append("</div>")
    return "".join(out)


def page() -> str:
    h = []
    h.append(HEAD)
    # ---- section 1
    h.append('<h2 id="today">1 · Today\'s 11 backgrounds, judged</h2>')
    h.append('<p class="note">Each picture: the app\'s own background on the test crane and on the Lifting AT-100 in '
             'its Working pose, the app\'s own camera fit, 1280 × 720, <b>Preview</b> quality (128 samples). Render '
             'times on the web machine (4 cores, no graphics card). Click a picture to see it full size.</p>')
    for kind, title, gist, faults, fix, cost, fixes in KINDS:
        bc = os.path.join(OUT, f"before_crane_{kind}.png")
        ba = os.path.join(OUT, f"before_at100_{kind}.png")
        dc, da = BEFORE.get(("crane", kind, "")), BEFORE.get(("at100", kind, ""))
        h.append(f'<section class="bg" id="k-{kind}"><h3>{esc(title)} <small>({kind})</small></h3>')
        h.append(f'<p>{esc(gist)}</p><div class="row">')
        if os.path.exists(bc):
            h.append(fig(jpg(bc, f"before_crane_{kind}.jpg"), f"Test crane – {t(dc)}"))
        if os.path.exists(ba):
            h.append(fig(jpg(ba, f"before_at100_{kind}.jpg"), f"AT-100 – {t(da)}"))
        h.append('</div><ol class="faults">' + "".join(f"<li>{esc(f)}</li>" for f in faults if f != "–") + "</ol>")
        h.append(f'<p class="fix"><b>Fix:</b> {esc(fix)} <span class="cost">Cost: {esc(cost)}</span>'
                 + (f' <a href="#fixes">→ prototyped: {esc(fixes)}</a>' if fixes else "") + "</p></section>")
    # ---- section 2: fixes
    h.append('<h2 id="fixes">2 · Five fixes, prototyped – before and after</h2>')
    h.append('<p class="note">Prototypes in <code>tasks/0570/fixes.py</code>, applied to the background the app built '
             '(nothing in the app changed). Same camera, size and quality as the before picture.</p>')
    for code, title, kind, model, what in FIXES:
        pairs = []
        for m, k in ((model, kind),) + EXTRA_PAIRS.get(code, ()):
            fx = FIX_ARGS[code]
            a_png = os.path.join(OUT, f"after_{m}_{k}.png")
            b_png = os.path.join(OUT, f"before_{m}_{k}.png")
            if os.path.exists(a_png) and os.path.exists(b_png):
                db, da = BEFORE.get((m, k, "")), AFTER.get((m, k, fx))
                if k.endswith("_wide"):
                    db = AFTER.get((m, k.replace("_wide", ""), ""))
                pairs.append((m, k, b_png, a_png, db, da))
        h.append(f'<section class="fixbox" id="fix-{code}"><h3>{code} · {esc(title)}</h3><p>{esc(what)}</p>')
        for m, k, b_png, a_png, db, da in pairs:
            ratio = ""
            if db and da and db.get("render_s") and da.get("render_s"):
                ratio = f" ({da['render_s'] / db['render_s']:.2f} ×)"
            h.append('<div class="row">' + fig(jpg(b_png, f"b_{m}_{k}.jpg"), f"Before – {m} {k} – {t(db)}")
                     + fig(jpg(a_png, f"a_{m}_{k}.jpg"), f"After – {t(da)}{ratio}") + "</div>")
        for src, crop, cap in CROPS.get(code, ()):
            p = os.path.join(OUT, src)
            if os.path.exists(p):
                h.append('<div class="row">' + fig(jpg(p, "crop_" + src.replace(".png", ".jpg").replace("/", "_"),
                                                       crop=crop), cap) + "</div>")
        h.append(radios(code, [("yes", "Build it"), ("later", "Later / redo cheaper"), ("no", "No")],
                        "later" if code == "F1" else "yes") + "</section>")
    # ---- section 3: new backgrounds
    h.append(NEW_INTRO)
    for sec in NEW:
        h.append(sec())
    h.append(RANK_TABLE)
    h.append(TAIL)
    return "\n".join(h)


FIX_ARGS = {"F1": "hall_light+hall_floor", "F2": "hall_light+hall_floor", "F3": "deck_hull", "F4": "quay_life",
            "F5": "sky_ground"}
EXTRA_PAIRS = {"F1": (("crane", "ASSEMBLY"), ("at100", "ASSEMBLY")), "F2": (("crane", "WAREHOUSE"),),
               "F3": (("crane", "DECK"),), "F4": (("at100", "QUAY"),), "F5": (("crane", "SKY"),)}
CROPS = {
    "F2": (("after_crane_CNC.png", "640x300+0+420", "100 % crop of the after picture: the used floor"),),
    "F3": (("after_at100_DECK.png", "640x300+620+280", "100 % crop of the after picture: the new hull's stern and side"),),
}


def proto_fig(name: str, cap: str, key=None, crop: str = "") -> str:
    p = os.path.join(OUT, "proto", name)
    if not os.path.exists(p):
        return f'<p class="missing">({esc(name)} not rendered)</p>'
    d = PROTO.get(key) if key else None
    extra = f" – {t(d)}" if d else ""
    return fig(jpg(p, "p_" + name.replace(".png", ".jpg").replace(".", "_", name.count(".") - 1), crop=crop),
               cap + extra)


def new_workshop() -> str:
    clip = os.path.join(PAGE, "img", "workshop_clip.mp4")
    v = ('<figure><video src="img/workshop_clip.mp4" controls loop muted playsinline preload="metadata" '
         'poster="img/p_workshop_hero.jpg"></video><figcaption>The clip: bridge, trolley, then the hook down and up '
         '– the three joints keyed, nothing else.</figcaption></figure>') if os.path.exists(clip) else ""
    return ('<section class="new" id="n-workshop"><h3>Workshop with a working overhead crane <small>(owner)</small></h3>'
            '<div class="row">' + proto_fig("workshop_hero.png", "The workshop round the test crane", ("crane", "workshop", ""))
            + v + "</div>" + WORKSHOP_TEXT
            + radios("workshop", [("yes", "Build it (first of the new ones)"), ("later", "Later"), ("no", "No")], "yes")
            + "<p><b>The crane's home:</b></p>"
            + radios("crane_split", [("shared", "One crane module, used by this background, 0571's maker and "
                                                 "Lifting L8"), ("bg_only", "Only in this background for now")],
                     "shared")
            + "</section>")


def new_drydock() -> str:
    return ('<section class="new" id="n-drydock"><h3>Drydock <small>(owner)</small></h3>' + DRYDOCK_TEXT
            + '<div class="row3">'
            + proto_fig("drydock_deck.png", "A · Graving dock, machine on the ship's deck", ("crane", "drydock", "deck"))
            + proto_fig("drydock_floor.png", "B · Graving dock, machine on the dock floor", ("crane", "drydock", "floor"))
            + proto_fig("drydock_floating.png", "C · Floating dock", ("crane", "drydock", "floating"))
            + "</div>"
            + radios("drydock", [("deck", "A · machine on the ship's deck"), ("floor", "B · machine on the dock floor"),
                                 ("both", "A and B (one background, a switch)"), ("floating", "C · floating dock"),
                                 ("later", "Later")], "both")
            + "</section>")


def new_site() -> str:
    return ('<section class="new" id="n-site"><h3>Building site <small>(0311 ★)</small></h3><div class="row">'
            + proto_fig("site_at100.png", "Building site round the AT-100", ("at100", "site", ""))
            + proto_fig("site_crane.png", "Building site round the test crane", ("crane", "site", ""))
            + "</div>" + SITE_TEXT
            + radios("site", [("yes", "Build it"), ("later", "Later"), ("no", "No")], "yes") + "</section>")


def new_yard() -> str:
    return ('<section class="new" id="n-yard"><h3>Industrial yard <small>(0311 ★)</small></h3><div class="row">'
            + proto_fig("yard_crane.png", "Industrial yard round the test crane", ("crane", "yard", ""))
            + proto_fig("yard_at100.png", "Industrial yard round the AT-100", ("at100", "yard", ""))
            + "</div>" + YARD_TEXT
            + radios("yard", [("yes", "Build it"), ("later", "Later"), ("no", "No")], "yes") + "</section>")


NEW = [new_workshop, new_drydock, new_site, new_yard]

WORKSHOP_TEXT = """
<p>A hall sized round the machine (today's assembly hall), with a <b>double-girder overhead crane that really
moves</b>: the bridge runs along the hall, the trolley across, the hook goes up and down. They are three ordinary
joints of the app – <b>Bridge</b>, <b>Trolley</b>, <b>Hoist</b> – and the two rope falls follow the hoist (6 rope pieces
each, as the way covers follow their axis). So the crane plays in Lead motions and in an animation step like any
machine, and the clip above is nothing but three keyed joints. Around it: welding bays with orange curtains, a
cantilever rack with steel, plates on trestles, gas bottles, a tool trolley, an open roller door with the yard
outside.</p>
<p>The crane is made by the app (24 m span here, 5.2 m lift, 15,900 triangles), imported like a STEP model and
marked as scenery (<code>fr_scenery</code>, as the demo's wind park): it is not counted as the machine, so the hall
keeps fitting the user's model.</p>
<p><b>One crane, three users:</b> a pure crane module (shapes + rig sheet: span, rail height, lift, capacity class,
single / double girder, pendant / radio) is shared by (1) <b>this background</b> – a ready hall with a ready crane;
(2) <b>0571's maker</b> – the same crane on a runway the user draws in his own workshop; (3) <b>Lifting L8</b> – the
same crane as a library item with its WLL, so a lift plan can use the hall's crane and check it.</p>
"""

DRYDOCK_TEXT = """
<p>What would a user put in a drydock? Three honest answers: (A) a machine being <b>mobilised on a ship's deck</b>
while the ship stands dry – the cable-lay and offshore crane users; (B) a machine standing <b>on the dock floor</b>
beside a ship being built or repaired – yard equipment, big cranes, the scale of a ship behind; (C) the same in a
<b>floating dock</b> – a U-shaped pontoon lying in the harbour. A and B are one graving dock (dock walls with steps,
keel blocks, a gate, cranes on rails, the yard round it) with a switch where the machine stands; C is a second build.
The ship is <b>invented</b> (the same hull as F3's) – never a real shipyard, a real vessel or any real equipment.</p>
<p>Built from today's pieces + 4 new app-made materials (dock concrete stained towards its foot, keel-block oak,
dock water, hull paint). A project stores only the choice and its settings; the dock is rebuilt.</p>
"""

SITE_TEXT = """
<p>Gravel ground with grass beyond, a site fence, site huts (stacked containers), a skip, rebar and pallets, barriers,
sand and gravel heaps, a far mobile crane, a ring of trees. 0311's first pick; for cranes, lifting plans and machines
being delivered. Today's pieces + gravel, grass, sand, asphalt, fence mesh, bark and leaves materials (all
app-made).</p>
"""

YARD_TEXT = """
<p>An asphalt yard with parking bays, the hall's outside wall with its doors, a fence, lamp posts, containers,
pallets, an IBC and a gas rack. For machines and vehicles outdoors next to a hall – the "outside" of the
workshop.</p>
"""

NEW_INTRO = """
<h2 id="new">3 · New backgrounds</h2>
<p class="note">Prototypes in <code>tasks/0570/proto_layouts.py</code> (the layouts), <code>protomats.py</code>
(new app-made materials) and <code>proto_crane.py</code> (the working crane), built through the app's own
background code. Pictures 1280 × 720 Preview; the drydock's B and C mocks 960 × 540.</p>
"""

RANK_TABLE = """
<h3 id="rank">The ranked list</h3>
<div class="tablewrap"><table class="rank">
<tr><th>#</th><th>Background</th><th>Who needs it</th><th>Built from</th><th>Cost</th></tr>
<tr><td>1 ★</td><td>Workshop with a working overhead crane</td><td>everyone with a machine made in a hall; lifting
plans in a hall (L8)</td><td>today's pieces + the shared crane module</td><td>medium</td></tr>
<tr><td>2 ★</td><td>Drydock A + B (graving dock, a switch)</td><td>offshore cranes, cable lay, ship equipment, big
yard machines</td><td>today's pieces + 4 materials</td><td>medium</td></tr>
<tr><td>3 ★</td><td>Building site</td><td>cranes, lifting plans, deliveries</td><td>today's pieces + ground
materials</td><td>low</td></tr>
<tr><td>4 ★</td><td>Industrial yard</td><td>machines and vehicles outdoors</td><td>today's pieces</td><td>low</td></tr>
<tr><td>5</td><td>Fabrication / assembly quay with a crawler crane</td><td>offshore wind, big lifts</td><td>QUAY +
F4 + a crawler crane from the Lifting library as scenery</td><td>low</td></tr>
<tr><td>6</td><td>Onshore wind farm</td><td>wind, blade lifts</td><td>0311's prototype; turbines from
<code>demo_model/turbine.py</code></td><td>medium</td></tr>
<tr><td>7</td><td>Test bay / pit</td><td>machines being tested (load tests, FAT)</td><td>a hall + a pit + test weights</td>
<td>low</td></tr>
<tr><td>8</td><td>Showroom / exhibition stand</td><td>sales pictures</td><td>the studio + a stand floor, walls with the
brand kit</td><td>low</td></tr>
<tr><td>9</td><td>Harbour basin (extends QUAY)</td><td>cable lay, offshore loading</td><td>QUAY + F4</td><td>low</td></tr>
<tr><td>10</td><td>Drydock C · floating dock</td><td>ship equipment</td><td>today's pieces</td><td>low</td></tr>
<tr><td>11</td><td>Road &amp; crossroads, beach / landfall, meadow</td><td>vehicles, landfall</td><td>0311 – after the
maker (0571) for curves, slopes and plants</td><td>maker</td></tr>
<tr><td>–</td><td>Forest edge, snow, desert</td><td>rarely</td><td>the maker / weather</td><td>–</td></tr>
</table></div>
<p>Pick the next ones after the four above:</p>
"""

HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>0570 · Backgrounds round 2 – pick page</title>
<style>
:root{color-scheme:light}html,body{background:#fff}
body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:#1d232a;margin:0;padding:0 16px 120px}
main{max-width:1200px;margin:0 auto}
h1{font-size:26px;margin:24px 0 4px}h2{margin-top:40px;border-bottom:2px solid #e2e6ea;padding-bottom:4px}
h3 small{font-weight:400;color:#6a737d}
.note{color:#4b545c;font-size:14px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}.row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
figure{margin:0}figure img,figure video{width:100%;height:auto;display:block;border:1px solid #d8dde2;border-radius:4px}
figcaption{font-size:13px;color:#4b545c;margin-top:2px}
section{padding:6px 0 14px;border-bottom:1px solid #eef0f2}
.faults{margin:6px 0}.fix .cost{color:#6a737d;font-size:14px;margin-left:6px}
.pick{display:flex;flex-wrap:wrap;gap:6px 14px;background:#f5f7f9;border:1px solid #e2e6ea;border-radius:6px;
padding:8px 10px;margin:8px 0}
.pick label{white-space:nowrap}.tablewrap{overflow-x:auto}
table.rank{border-collapse:collapse;width:100%;font-size:14px}table.rank td,table.rank th{border:1px solid #dfe3e7;
padding:4px 6px;text-align:left;vertical-align:top}
#bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #0b6bcb;padding:8px 12px;
display:flex;gap:10px;align-items:center}
#bar code{flex:1;font-size:13px;overflow:auto;white-space:nowrap;background:#f5f7f9;padding:6px;border-radius:4px}
#bar button{font:inherit;padding:6px 14px;background:#0b6bcb;color:#fff;border:0;border-radius:4px;cursor:pointer}
#zoom{position:fixed;inset:0;background:rgba(255,255,255,.97);display:none;overflow:auto;z-index:9;cursor:zoom-out}
#zoom img{display:block;margin:0 auto;max-width:none}
.missing{color:#a33}
@media (max-width:700px){.pick label{white-space:normal}.row,.row3{grid-template-columns:1fr}body{padding:0 10px 140px}#bar{flex-wrap:wrap}}
</style></head><body><main>
<h1>0570 · Backgrounds round 2 – pick page</h1>
<p>Every one-click background judged on two invented models, five fixes tried, and four new backgrounds built as
prototypes: the <b>workshop with a working overhead crane</b>, the <b>drydock</b>, the <b>building site</b> and the
<b>industrial yard</b>. Pick per block; ★ is my recommendation (already ticked). The bar at the bottom copies your
picks for the lead chat.</p>
<p class="note">Measured on the web machine: 4 cores, no graphics card, Cycles on the processor. Your RTX 3090 is
many times faster – the times only compare backgrounds with each other.</p>
<p><a href="#today">1 · Today's 11</a> · <a href="#fixes">2 · Five fixes</a> · <a href="#new">3 · New backgrounds</a>
· <a href="#rank">Ranked list</a></p>
"""

TAIL = """
<p>Next after the four (pick any):</p>
<div class="pick" data-name="next" data-multi="1">
<label><input type="checkbox" name="next" value="fabquay" checked> Fabrication quay with a crawler crane ★</label>
<label><input type="checkbox" name="next" value="windfarm"> Onshore wind farm</label>
<label><input type="checkbox" name="next" value="testbay"> Test bay / pit</label>
<label><input type="checkbox" name="next" value="showroom"> Showroom / stand</label>
<label><input type="checkbox" name="next" value="harbour"> Harbour basin</label>
</div>
</main>
<div id="bar"><code id="pickline"></code><button id="copy" type="button">Copy</button></div>
<div id="zoom"><img alt=""></div>
<script>
const line=document.getElementById('pickline');
function update(){const parts=[];document.querySelectorAll('.pick').forEach(p=>{const n=p.dataset.name;
if(p.dataset.multi){const v=[...p.querySelectorAll('input:checked')].map(i=>i.value);parts.push(n+'='+(v.join('+')||'none'));}
else{const c=p.querySelector('input:checked');parts.push(n+'='+(c?c.value:'?'));}});
line.textContent='0570 pick: '+parts.join(', ');}
document.addEventListener('change',update);update();
document.getElementById('copy').onclick=async()=>{const t=line.textContent;try{await navigator.clipboard.writeText(t);}
catch(e){const r=document.createRange();r.selectNodeContents(line);const s=getSelection();s.removeAllRanges();s.addRange(r);
document.execCommand('copy');}document.getElementById('copy').textContent='Copied';
setTimeout(()=>document.getElementById('copy').textContent='Copy',1500);};
const z=document.getElementById('zoom');
document.querySelectorAll('a.zoom').forEach(a=>a.onclick=e=>{e.preventDefault();z.querySelector('img').src=a.href;
z.style.display='block';});z.onclick=()=>{z.style.display='none';};
document.addEventListener('keydown',e=>{if(e.key==='Escape')z.style.display='none';});
</script></body></html>
"""

if __name__ == "__main__":
    os.makedirs(PAGE, exist_ok=True)
    with open(os.path.join(PAGE, "index.html"), "w") as f:
        f.write(page())
    print("written", os.path.join(PAGE, "index.html"), len(os.listdir(IMG)), "pictures")
