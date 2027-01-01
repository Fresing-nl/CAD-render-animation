"""The page for the owner's OK of task 0893d: ``tasks/0893_page/d/`` (by hand, not part of the app).

    ~/venv/bin/python tasks/0893/shots_d.py tasks/0893_page/d/img/now  part=0/2 &  … part=1/2      (this checkout)
    ~/venv/bin/python tasks/0893/shots_d.py tasks/0893_page/d/img/was  root=<a checkout of main> part=0/2 &  …
    ~/venv/bin/python tasks/0893/make_page_d.py                                                    (index.html from what is there)
"""
from __future__ import annotations

import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tasks", "0893_page", "d")
# (title, words, ((picture, what it shows), …))
PARTS = [
    ("Hinged door", "Frame with screws, rubber, hinges with pins, handle in a pan that folds out, bars to a lock above and below, a scuff plate and a knob inside, a step that folds.",
     (("t_door_shut", "shut"), ("t_door_open", "open"), ("c_door_grip", "its handle"), ("c_door_hinge", "its hinge"))),
    ("Double door", "The same, with a lock bar outside on the second leaf and rubber where the two meet.", (("t_double_shut", "shut"), ("t_double_open", "open"))),
    ("Sliding door", "A rail above with its cover, carriers with rollers, a stop, a rail below.", (("t_sliding_shut", "shut"), ("t_sliding_open", "open"))),
    ("Roller shutter", "Real slats in guides, a foot with rubber and lock, the drum behind and the strap that pulls it down.", (("t_shutter_shut", "shut"), ("t_shutter_open", "open"))),
    ("Hatch", "Two hinges, rubber, two paddle locks, gas springs.", (("t_hatch_shut", "shut"), ("t_hatch_open", "open"))),
    ("Flap", "One long hinge, stiff ribs behind, locks and gas springs.", (("t_flap_shut", "shut"), ("t_flap_open", "open"))),
    ("Window", "A frame with rubber, the pane tilts out on two stays. Question: today a window tilts or is fixed; do you also want one that slides?", (("t_window_shut", "shut"), ("t_window_open", "open"))),
    ("Vent", "Slats in a screwed frame. It does not open.", (("t_vent_shut", ""),)),
    ("Work lamp", "Housing with cooling ribs, bracket, lenses, its cable into the wall. It does not open.", (("t_lamp_shut", ""),)),
    ("Ladder in the wall", "A trough with rungs that grip. It does not open.", (("t_ladder_shut", ""),)),
    ("Awning", "A case on brackets, arms with elbows, cloth with its front edge.", (("t_awning_shut", "rolled in"), ("t_awning_open", "out"))),
    ("Fold-out step", "A sheet with raised holes and a yellow edge, on two arms that hang clear of the side guard.", (("t_step_shut", "in"), ("t_step_open", "out"))),
    *((title, words, tuple((f"{n}_{v}", say) for v, say in (("rear_corner", "from behind"), ("front_corner", "from the front"), ("rear", "the rear"), ("inside", "inside"))) + more) for n, title, words, more in (
        ("box", "The box", "Lock bars with bearings, cams and handles, hinges, rubbers, cast corners, gutter, joints between the sheets, what is under the floor.",
         (("c_lock", "handles"), ("c_cam", "lock at the sill"), ("c_corner", "corner and lamps"), ("c_top", "roof edge"), ("c_roller", "roller door"), ("c_under", "under the floor"))),
        ("reefer", "The refrigerated body", "Thick doors with more rubbers, stainless frame, cooling unit with grille and pipes. Inside: flat white roof, ribbed aluminium floor with a foot strip and drains, fans at the front.",
         (("c_unit", "cooling unit"), ("c_reefer_open", "sill and floor"))),
        ("furniture", "The furniture body", "As the box, with its band and side door.", ()))),
    ("Tail lift", "Arms, cylinders, platform with ribs, a sloping edge, warning flags, foot switches.", (("c_lift", "folded up"), ("c_lift_down", "down"))),
    ("Rails, rings and lamps inside", "Lashing rails with holes, rings in the floor, kick plate, light strips.", (("c_rails", ""),)),
]


def page():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from PIL import Image
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    lost = [f"{k}/{n}" for _t, _w, shots in PARTS for n, _s in shots for k in ("was", "now") if not os.path.isfile(os.path.join(OUT, "img", k, n + ".jpg"))]
    lost += [f"{k}/box_near" for k in ("was", "now") if not os.path.isfile(os.path.join(OUT, "img", k, "box_near.jpg"))]
    if lost:
        raise SystemExit("not made yet: " + ", ".join(lost))

    def fig(k, name, say):
        w, h = Image.open(os.path.join(OUT, "img", k, name + ".jpg")).size
        say = ("Before" if k == "was" else "Now") + (", " + say if say else "")
        return f'<figure class="{k}"><button type="button" class="big"><img src="img/{k}/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(say)}"></button><figcaption>{e(say)}</figcaption></figure>'

    def pairs(shots):
        return '<div class="two">' + "".join(fig("was", n, s) + fig("now", n, s) for n, s in shots) + "</div>"
    main_ = "".join(
        f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(t)}"><h2>{n} · {e(t)}</h2></label><p>{e(w)}</p>{pairs(shots)}'
        f'<input type="text" data-n="{n}" placeholder="What should change on {n}? (optional)" aria-label="What should change on {n}"></section>' for n, (t, w, shots) in enumerate(PARTS, 1))
    css = STYLE + (".two{display:grid;gap:14px;margin-bottom:16px;grid-template-columns:1fr 1fr}.now figcaption{color:var(--ink);font-weight:600}@media(max-width:600px){.two{gap:6px}.d{padding:12px}}"
                   ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.big{padding:0;border:0;background:none;display:block;width:100%;cursor:zoom-in}"
                   "dialog{border:0;padding:0;background:none;max-width:96vw;width:1200px}dialog::backdrop{background:#0009}")
    js = SCRIPT.replace("__TASK__", '"0893d"') + ('\nconst dlg=document.getElementById("large"),pic=document.getElementById("pic");$("main .big,.near .big").forEach(b=>b.onclick=()=>{pic.src=b.firstChild.src;pic.alt=b.firstChild.alt;dlg.showModal()});'
                                                'dlg.onclick=()=>dlg.close();')
    text = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Truck boxes in more detail</title><meta name="claude:search" content="Before and after pictures of closed truck bodies and the doors, hatches, windows and other things in their walls, shut and open. Tick what is good, write what should change, and copy one line."><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>Truck boxes in more detail</h1><p>Left is before, right is now. Tick what is good, write what should change, then press Copy my picks and paste the line in the chat. A click on a picture shows it large.</p>'
            '<p>The pictures show the Close-up level. The app shows the lighter Normal level until task 0885b brings Close-up in; the pair below shows what that looks like. Dirt and scuffs come with task 0921b. The cab belongs to another task.</p></div></header>'
            f'<section class="band near"><div class="in"><h2>As the app shows it today (Normal)</h2>{pairs((("box_near", "the box at Normal"),))}</div></section>'
            f'<main class="band"><div class="in">{main_}</div></main><dialog id="large"><button type="button" class="big" aria-label="Close"><img id="pic" src="img/now/box_rear.jpg" alt=""></button></dialog>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>'
            f"<script>{js}</script></body></html>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(len(PARTS), "points")


if __name__ == "__main__":
    page()
