"""The page for the owner's OK of task 0893b: ``tasks/0893_page/b/`` (by hand, not part of the app).

    ~/venv/bin/python tasks/0893/shots_b.py tasks/0893_page/b/img part=0/2 &  … part=1/2                (the large pictures)
    ~/venv/bin/python tasks/0893/shots_b.py tasks/0893_page/b/img/o every wide=300 samples=8 part=0/3 &  …  (one small picture for every choice)
    ~/venv/bin/python tasks/0893/make_page_b.py                                                          (index.html from what is there)
"""
from __future__ import annotations

import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tasks", "0893_page", "b")
SAME = 1.2                                                                   # below this mean difference (0 … 255) two small pictures show the same
# (body, title, words, ((picture, what it shows), …))
PARTS = [
    ("curtain", "Curtain side: roofs that open", "The roof slides together to the front, the rear or both; or it lifts 0.45 m for loading; or the whole cover with its sides slides away over a flat bed. Posts can slide, and each side opens as far as you say.",
     (("cu_roof_shut", "closed"), ("cu_roof_front", "roof slid to the front"), ("cu_roof_both", "roof slid to both ends"), ("cu_roof_lifts", "roof lifted"), ("cu_cover_half", "whole cover, half open"), ("cu_cover_open", "whole cover, open"), ("cu_half_side", "side half open"), ("cu_wall", "closed rear wall with a door"))),
    ("beverage", "Beverage body", "Two to six shutters a side, each one open as far as you say, or the wall that swings up.", (("bv_bays", "everything open"), ("bv_some", "each by itself"), ("bv_shut", "closed"))),
    ("livestock", "Livestock body", "One to three decks, gates inside, air slats open or shut per row, longer or shorter ramp, a closed part at the front.", (("bv_live_ramp", "ramp down"), ("bv_live_three", "three decks, slats open"), ("bv_live_front", "closed front part"))),
    ("car_box", "Closed car box", "One, two or three cars, also on two decks. The rear wall is a ramp or a lift. Winch, wheel tracks, straps or nets, side door, escape hatch. The car planner can load it; for that it lets a lift lie down as a ramp.",
     (("cb_ramp", "ramp down"), ("cb_shut", "closed"), ("cb_three", "three cars"), ("cb_three_down", "upper deck let down"), ("cb_lift", "lift"), ("cb_lift_road", "lift on the road"), ("cb_lift_deck", "lift at the upper deck"), ("cb_side", "side door and hatch"))),
    ("race_team", "Race team truck", "A car above, workshop below, office at the front. One car: two do not fit behind the office on 9.6 m. Set up: awning with floor, side that slides out, stairs, flags, roof rail, lift for a car. A real workshop height under a car does not fit below 4 m on this truck: the deck goes up when it is set up, so one can stand.",
     (("rt_shut", "closed for the road"), ("rt_half", "half open"), ("rt_set", "set up, from behind"), ("rt_front", "set up, from the front"), ("rt_left", "the side that slides out"), ("in_race", "workshop, from inside"), ("in_tyres", "tyre rack"))),
    ("horse_box", "Horse box with a cabin", "One to six slanted stalls, ramp at the rear or in the side, cabin with bench and kitchen.", (("hb_rear", "ramp at the rear"), ("hb_side", "ramp in the side"), ("in_horse", "stalls, seen into"), ("in_tack", "cabin with the tack locker"), ("hb_shut", "closed"))),
    ("food_truck", "Food truck and market stall", "One or two serving flaps, a kitchen with hood and gas bottles, or a glass counter with goods.", (("ft_food", "hot food"), ("ft_market", "market"), ("ft_rear", "two flaps"), ("in_food", "kitchen, from inside"), ("ft_shut", "closed"))),
    ("stage", "Stage truck", "The side opens as roof and floor, with a second leaf, legs, truss with lamps, loudspeakers, steps.", (("st_set", "set up"), ("st_other", "on the left, one leaf"), ("st_shut", "closed"))),
    ("mobile_room", "Mobile office, clinic, library", "Three uses with their own furniture, a side that slides out, an awning, legs.", (("mr_office", "office"), ("mr_slide", "clinic, side slid out"), ("mr_library", "library"), ("in_office", "office, from inside"), ("in_clinic", "clinic, from inside"), ("in_library", "library, from inside"), ("mr_shut", "closed"))),
    ("parcel", "Parcel body to walk through", "Sliding door at the front corner, shelves on both sides, roof that lets light in.", (("ot_parcel", "open"), ("ot_parcel_in", "inside"))),
    ("money", "Money transport", "Welded bands, narrow windows, hatch, lock with two doors, safes, cameras. Kept plain on purpose; no company's look.", (("ot_money", "open"), ("in_money", "safes, from inside"), ("ot_money_shut", "closed"))),
    ("catering", "Airport catering", "The box rises on scissors to an aircraft's door, a platform slides out in front, trolleys inside.", (("ot_catering", "lifted"), ("ot_catering_down", "down, open at the rear"), ("in_catering", "trolleys, seen into"))),
    ("reefer", "Refrigerated body: two rooms, meat rails", "Two rooms, each with its own cold, and a thick wall with a door between them; or rails with hooks under the roof.", (("ot_two_rooms", "two rooms"), ("ot_meat", "rails with hooks"))),
    ("box", "Roll cages as a load", "In the box, the refrigerated body and the curtain side.", (("ot_cages", ""),)),
]


# round 2: what the reading of real ones changed, body by body
NEW = {
    "curtain": "posts that slide are in two pieces and reach the rail wherever the roof stands; the load and the pushed curtain no longer stand in the posts.",
    "beverage": "the side folds up like a real one and clears the load and the roof; crates with rims, slots and bottle caps; two rows with a wall between them.",
    "livestock": "the ramp is longer, with an end that folds: 20 degrees, was steeper; gates in two leaves, drinking bowls.",
    "car_box": "the lift runs in guides with shoes, arms and a chain; winch with rollers, hook and eye; chocks before the wheels.",
    "race_team": "workshop drawers 700 mm wide, spanners and hammers on hooks, boxes with small parts, vice, sockets, air bottle with regulator and hose, power outlets, a desk, stairs on the tent's floor.",
    "horse_box": "ramp of 20 degrees with panels and feet, an open tack locker with two saddles, halters, a kitchen.",
    "food_truck": "the kitchen: fridge, cooker, grill, hood with filters, sink, warm pans; a platform outside, so that guests stand at the right height.",
    "stage": "opens in its order: roof, floor, then the leaf (new setting Set up so far); legs that telescope, rams, curtains behind, microphones, monitors.",
    "mobile_room": "desks with screens and drawers, folders and plants, blinds; a clinic with couch, bin and a curtain on its track; a library with books of all sizes and low shelves for children.",
    "parcel": "parcels and totes stand between the posts, with labels and tape.",
    "money": "closed safes with locks, open racks with money boxes, a lock between two doors.",
    "catering": "the platform comes down only when the box is above the cab, and the app says so; two pairs of scissors with rams; trolleys with doors, brakes and wheels, held by bars.",
    "reefer": "strip curtain, air guard, a duct for the cold air; loads and rails stop at the wall between the rooms.",
    "box": "cages in three kinds with uneven boxes and labels, held by bars in the wall.",
}


def options() -> dict:
    """{body: [(field's label, [(picture, the choice as the app names it), …], do they look different)]}"""
    import bpy                                                               # noqa: F401
    import numpy as np
    from PIL import Image
    sys.argv = [sys.argv[0], "every"]
    sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
    import shots_b as B
    from fresing_render.core.vehicles import truck_frame as F
    out = {}
    for name in B.every():
        k, f, x = name[2:].split("__")
        q = next(i for i in F.module("body", k).fields if i.id == f)
        say = next(o.label for o in q.options if o.id == x) if q.sort == "one" else f"{x} {q.unit}".strip()
        rows = out.setdefault(k, {})
        rows.setdefault(q.label, []).append((name, say))
    see = lambda n: np.asarray(Image.open(os.path.join(OUT, "img", "o", n + ".jpg")).convert("RGB"), float)      # noqa: E731
    return {k: [(label, pics, max((np.abs(see(a[0]) - see(b[0])).mean() for a in pics for b in pics), default=0) > SAME or len(pics) == 1) for label, pics in rows.items()] for k, rows in out.items()}


def page():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from PIL import Image
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    lost = [n for *_t, shots in PARTS for n, _s in shots if not os.path.isfile(os.path.join(OUT, "img", n + ".jpg"))]
    if lost:
        raise SystemExit("not made yet: " + ", ".join(lost))
    every, count = options(), 0

    def fig(name, say, where="img"):
        w, h = Image.open(os.path.join(OUT, where, name + ".jpg")).size
        return f'<figure><button type="button" class="big"><img src="{where}/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(say)}"></button><figcaption>{e(say)}</figcaption></figure>'
    main_ = ""
    for n, (k, t, words, shots) in enumerate(PARTS, 1):
        rows, same = "", []
        for label, pics, differ in every.get(k, ()):
            count += len(pics)
            if differ:
                rows += f'<h4>{e(label)}</h4><div class="opts">{"".join(fig(p, s, "img/o") for p, s in pics)}</div>'
            else:
                same.append(f"{label} ({', '.join(s for _p, s in pics)})")
        if same:
            rows += f"<p><b>Too small to see at this size, or inside where the camera does not look:</b> {e('; '.join(same))}.</p>"
        main_ += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(t)}"><h2>{n} · {e(t)}</h2></label><p>{e(words)}</p><p><b>New in this round:</b> {e(NEW[k])}</p><div class="two">{"".join(fig(p, s) for p, s in shots)}</div>'
                  f'<details><summary>All options, named as in the app</summary>{rows}</details>'
                  f'<input type="text" data-n="{n}" placeholder="What should change on {n}? (optional)" aria-label="What should change on {n}"></section>')
    css = STYLE + (".two{display:grid;gap:14px;margin-bottom:16px;grid-template-columns:1fr 1fr}.opts{display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(180px,1fr))}h4{margin:14px 0 6px}details{margin:0 0 14px}summary{cursor:pointer;font-weight:600;padding:8px 0}"
                   "@media(max-width:600px){.two{gap:6px}.opts{grid-template-columns:1fr 1fr}.d{padding:12px}}:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.big{padding:0;border:0;background:none;display:block;width:100%;cursor:zoom-in}"
                   "figure{margin:0}figure img{width:100%;height:auto;display:block}dialog{border:0;padding:0;background:none;max-width:96vw;width:1200px}dialog::backdrop{background:#0009}")
    js = SCRIPT.replace("__TASK__", '"0893b round 2"') + ('''\nconst dlg=document.getElementById("large"),pic=document.getElementById("pic");$("main .big").forEach(b=>b.onclick=()=>{pic.src=b.firstChild.src;pic.alt=b.firstChild.alt;dlg.showModal()});dlg.onclick=()=>dlg.close();
{const f=[...document.querySelectorAll("input")],k="picks-0893b-2";
try{const w=JSON.parse(localStorage.getItem(k)||"[]");f.forEach((e,i)=>{if(w[i]==null)return;if(e.type==="checkbox"||e.type==="radio"){if(w[i]&&!e.checked)e.click()}else if(w[i]){e.value=w[i];e.dispatchEvent(new Event("input",{bubbles:true}))}})}catch(_){}
const keep=()=>{try{localStorage.setItem(k,JSON.stringify(f.map(e=>/checkbox|radio/.test(e.type)?e.checked:e.value)))}catch(_){}};addEventListener("input",keep);addEventListener("change",keep)}''')
    text = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>More closed truck bodies</title><meta name="claude:search" content="Pictures of new closed truck bodies: opening curtain roofs, car box, race team, horse box, food truck, stage, mobile rooms, parcel, money, airport catering, two cold rooms. Tick what is good, write what should change, and copy one line."><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>More closed truck bodies, round 2</h1><p><b>Your words:</b> "More realistic parts in the interiors of the storage and such."</p><p>Tick what is good, write what should change, then press Copy my picks and paste the line in the chat. A click on a picture shows it large. Under each body, "All options" shows every choice.</p>'
            '<p><b>Not done of what the comparison with real ones asked:</b> a lifting platform at the rear of the livestock body, fans in it, gutters and a waste tank under the animals, posts showing inside plain boxes, covers over the shutter drums, cables of the stage lamps, drains in the cold bodies, joints in the floor.</p><p>The pictures show the trucks with the detail for close-ups; at normal distance the app leaves out the smallest things. The sizes come from search results or are estimated: no maker\'s drawing was read (tasks/0893/REF-closed-more.md says which is which). Closed bodies take doors, windows and hatches where you want them.</p></div></header>'
            f'<main class="band"><div class="in">{main_}</div></main><dialog id="large"><button type="button" class="big" aria-label="Close"><img id="pic" src="img/cb_ramp.jpg" alt=""></button></dialog>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>'
            f"<script>{js}</script></body></html>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(len(PARTS), "points,", count, "options")
    for k, rows in every.items():
        print(k, "| same:", ", ".join(label for label, _p, d in rows if not d))


if __name__ == "__main__":
    page()
