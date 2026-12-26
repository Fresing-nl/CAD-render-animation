"""The page on which the owner looks at the large van's parts (task 0903c): every choice of every place as a picture with the name it has in the app,
twelve fronts by day and at dusk, the grey picture.

    ~/venv/bin/python tools/van_parts_sheet.py --out tasks/0903_page/c/img      # the pictures (several at once share the work)
    ~/venv/bin/python tools/van_parts_page.py tasks/0903_page/c
"""
from __future__ import annotations

import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.van_page import MORE, pictures, size_of  # noqa: E402,F401
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

# slot -> (where one looks from, what else is chosen so that it shows, a word on it)
PLACES = {
    "bumper": ("nose", "", "The van's own is painted above and grey below. The step has room for a foot, to clean the screen; the skid plate goes with four-wheel drive."),
    "headlamps": ("lamps", "", "Our own lines of light. The dusk pictures are below."),
    "grille": ("nose", "", "The closed one is for the battery van; every van may have it. The badge is ours."),
    "foglamps": ("fogs", "", "The cornering light burns together with the fog lamp: the app has no switch of its own for it yet."),
    "mirrors": ("mirror", "", "Long arms look past a body wider than the cab. Cameras stand out a hand less."),
    "handles": ("handle", "", "On the front doors and the sliding door. The rear door's own handle stays black."),
    "steps": ("low", "", "As long as the van is between its wheels."),
    "strips": ("flank", "", "The amber side markers stay with each, the law asks for them."),
    "arches": ("arch", "", "Laid on the edge of both wheel openings."),
    "railcover": ("rail", "", "Over the rail the sliding door runs in."),
    "rearbumper": ("tail", "", "The step with a tow bar brings the ball: a trailer can be hung on it."),
    "taillamps": ("taillamp", "", "At dusk below."),
    "plateholder": ("plate", "", "Up on the door the recess below is closed with a panel."),
}
# with 0887f's bars and rear things: made in a copy that holds its ``van_fit`` (they are not on this branch)
BARS = (("bar_a", "bumper=bumper_grey, at_front=bar @ nose", "Grey bumper, tube before the grille"), ("bar_b", "bumper=bumper_painted, at_front=bar_low @ nose", "Painted, low tube"), ("bar_c", "bumper=bumper_step, at_front=bar @ nose", "With a step, tube before the grille"),
        ("bar_d", "four, bumper=bumper_four, at_front=guard @ nose", "Skid plate, full guard with winch"))
ABOUT = "Pictures of every bumper, headlamp, grille, mirror, step and rear part a large panel van can get, with twelve whole fronts by day and at dusk. One ticks what is right, writes remarks and copies one line."
# a picture opens large on the page itself
BIG = ("dialog{border:0;padding:0;max-width:min(96vw,1400px);width:96vw;background:var(--bg);color:var(--ink)}dialog::backdrop{background:#000c}dialog p{margin:8px 14px 14px}"
       "dialog button{position:absolute;right:10px;top:10px;min-height:44px;padding:0 16px;border:0;border-radius:6px;background:#12171c;color:#fff;font:inherit;cursor:pointer}")
LARGE = ("{const big=document.getElementById('big');document.addEventListener('click',v=>{const a=v.target.closest('figure a');if(a){v.preventDefault();const i=a.querySelector('img'),g=big.querySelector('img');"
         "g.src=i.src;g.alt=i.alt;big.querySelector('p').textContent=i.alt;big.showModal()}else if(v.target.closest('dialog'))big.close()})}")
e = html.escape


def options():
    """{slot: (its name, [(id, name)])} as the app has them."""
    import bpy  # noqa: F401
    from fresing_render.core import vehicles as V
    sp = V.new("van", design="van_large")
    return {f.id: (f.label, [(o.id, o.label) for o in f.options]) for f in V.fields(sp) if f.id in PLACES}


def wanted():
    """Every picture of the page, as ``van_parts_sheet`` reads it."""
    from tools.van_parts_sheet import FRONTS
    out = ["was_nose: @ nose whole", "now_nose: @ nose", "was_tail: @ tail whole", "now_tail: @ tail", "was_low: @ flank whole", "now_low: @ flank"]
    for i, (_label, got) in options().items():
        out += [f"{i}_{o}: {i}={o} @ {PLACES[i][0]}" if o not in ("standard", "none") else f"{i}_{o}: @ {PLACES[i][0]}" for o, _n in got]
        if i in ("headlamps", "taillamps"):
            out += [f"{i}_{o}_dusk: {i}={o} @ {'face' if i == 'headlamps' else 'taillamp'} dusk" if o != "standard" else f"{i}_{o}_dusk: @ {'face' if i == 'headlamps' else 'taillamp'} dusk" for o, _n in got]
    out += [f"foglamps_{o}_dusk: " + (f"foglamps={o} " if o != "standard" else "") + "@ fogs dusk all" for o, _n in options()["foglamps"][1] if o != "fog_blank"]
    for n, (_name, colour, size, picks) in enumerate(FRONTS, 1):
        what = ", ".join(([size] if size else []) + [f"{k}={v}" for k, v in picks.items()])
        out += [f"front_{n}: {what} @ cab {colour}", f"front_{n}_dusk: {what} @ cab dusk {colour}"]
    from fresing_render.core.vehicles import van_frame as F
    if F.module("thing", "bar"):
        out = [f"{n}: {what}" for n, what, _said in BARS]
        return out
    out += ["grey_a: bumper=bumper_step, headlamps=lamps_halogen, grille=grille_bars, foglamps=fog_round @ nose grey", "grey_b: bumper=bumper_four, headlamps=lamps_led, grille=grille_plain, arches=arches_wide @ nose grey",
            "grey_c: bumper=bumper_painted, headlamps=lamps_strip, grille=grille_closed, foglamps=fog_corner @ nose grey", "grey_d: rearbumper=rear_tow, taillamps=tail_bulbs, plateholder=plate_high @ tail grey"]
    return out


def content():
    from tools.van_parts_sheet import FRONTS
    got = options()
    out = [("same", "Taken apart, the same as before", "Left: the van you said yes to, drawn in one. Right: the same van put together from its core and thirteen pieces.",
            [("was_nose", "Before"), ("now_nose", "In pieces"), ("was_tail", "Before"), ("now_tail", "In pieces"), ("was_low", "Before"), ("now_low", "In pieces")], "two")]
    for i, (label, opts) in got.items():
        out.append((i, label, PLACES[i][2], [(f"{i}_{o}", n) for o, n in opts], "three" if len(opts) != 2 else "two"))
    for i, title in (("headlamps", "Headlamps at dusk, driving"), ("taillamps", "Rear lamps at dusk, driving")):
        out.append((i + "_dusk", title, "", [(f"{i}_{o}_dusk", n) for o, n in got[i][1]], "two"))
    out.append(("fog_dusk", "Fog lamps at dusk, lit", "", [(f"foglamps_{o}_dusk", n) for o, n in got["foglamps"][1] if o != "fog_blank"], "three"))
    names = dict((o, n) for _l, opts in got.values() for o, n in opts)
    said = lambda picks: "; ".join(names[v].lower() for v in picks.values()) or "nothing chosen"                      # noqa: E731
    out.append(("fronts", "Twelve fronts that go together", "Each is only a set of the choices above, with a colour.", [(f"front_{n}", f"{n}. {name}: {said(p)}") for n, (name, _c, _s, p) in enumerate(FRONTS, 1)], "three"))
    out.append(("fronts_dusk", "The same twelve at dusk, lamps on", "", [(f"front_{n}_dusk", f"{n}. {name}") for n, (name, *_x) in enumerate(FRONTS, 1)], "three"))
    out.append(("bars", "Each bumper with a bull bar", "The bars are from task 0887f, still waiting for your look: here only to see that each bumper carries them.", [(n, s) for n, _w, s in BARS], "two"))
    out.append(("grey", "The grey picture", "One grey, a low sun: only the shape speaks.", [("grey_a", "Step, halogen, two bars"), ("grey_b", "Skid plate, plain LED, plain grille, wide arch edges"), ("grey_c", "Painted, light strip, closed grille"),
                                                                                                     ("grey_d", "Step with tow bar, bulbs, plate on the door")], "two"))
    return out


def page(folder):
    each = "".join(f'<section class="d" id="{i}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(t)}"><h2>{n} · {e(t)}</h2></label><p>{e(more)}</p>{pictures(folder, pics, cols)}'
                   f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(t)}"></section>' for n, (i, t, more, pics, cols) in enumerate(content(), 1))
    intro = ("<p>Thirteen places on the large van can now be changed. Every choice is here, with the name it has in the app. Who chooses nothing gets the van you know.</p>"
             "<p><b>Tick what is right</b>, write a remark where something is off, press <b>Copy my picks</b> at the bottom and paste the line in the chat.</p>")
    title = "Parts for the large van"
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><meta name="claude:search" content="{ABOUT}"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}{BIG}</style></head><body>'
            f'<header class="band top"><div class="in"><h1>{title}</h1>{intro}</div></header><main class="band"><div class="in">{each}'
            '<p>The real parts these were drawn after: links in <code>tasks/0903/REF-parts.md</code>. No picture of a make is on this page.</p></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><dialog id="big"><button type="button" aria-label="Close">Close</button><img alt=""><p></p></dialog><script>{SCRIPT.replace("__TASK__", json.dumps("0903c"))}{LARGE}</script></body></html>\n')


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
