"""The owner's page of the forklifts and warehouse trucks (task 0891c): pictures and ``index.html`` with a tick and a remark per kind.

    ~/venv/bin/python tools/truck_page.py --out tasks/0891_page/c [--only stacker,reach] [--part 1/3] [--samples 14]
    ~/venv/bin/python tools/truck_page.py --out tasks/0891_page/c --page-only
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
LINDE = "https://www.linde-mh.com/media/Datasheets/"

# (id, title, what to look at, {start: its first look}, [(what one sees, start, {pose or choice}, view[, grey])], [(what, real, ours)], [(source, link)])
FRONT, REAR = "low:corner", "low:rear"


def usual(a, b, ends, close=(), more=(), second=FRONT):
    """The pictures each kind has: ``a`` = its start, ``b`` = the second look, ``ends`` = [(words, choices, view)] of what moves."""
    return [("Front", a, {}, FRONT, False), ("The same, grey: only the shape", a, {}, FRONT, True), ("Rear", a, {}, REAR, False), *((w, a, {}, v, False) for w, v in close),
            *((w, a, g, v, False) for w, g, v in ends), ("The second look", b, {}, second, False), *more]


KINDS = [
    ("electric3", "Electric, three wheels", "Small and turns on the spot: its pair of wheels behind stands across.",
     usual("s_e3_16", "s_e3_20", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -5}, "low:side"), ("Forks up, mast back, wheels across", {"to_lift": 3, "to_tilt": 7, "to_steer": 85}, "rear")], [("The pair of wheels, turned", "-1.35 0 .5;-1 .55 .1;1.7")]),
     [("Length to the forks (1.6 t)", "1,861 – 2,077", "1,902"), ("Width", "1,086", "1,110"), ("Roof", "2,053", "2,182 with its beacon"), ("Mast tilts", "5° / 7°", "5° / 7°")], [("Linde E14 – E20", LINDE + "EN_ds_e14_e20_1251_en_a_1024_view.pdf")]),
    ("electric4", "Electric, four wheels", "2 to 5 t, open or with a closed cab.",
     usual("s_e4_25", "s_e4_50", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -5}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 3.2, "to_tilt": 8, "to_steer": 60}, "corner")], [("Seat, wheel, step", "-.75 0 1.05;.1 1 .4;1.9")], second=REAR),
     [("Mast tilts", "5° / 7°", "5° / 8°"), ("Sizes", "read up to 2 t", "2.5 – 5 t worked out from them")], [("Linde E16 – E20", LINDE + "EN_ds_e16_e20_p_1251_en_a_1024_view.pdf")]),
    ("engine", "Gas or diesel, 2 to 5 t", "Gas with an open guard, diesel with a closed cab.",
     usual("s_ic_25g", "s_ic_35d", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -5}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 3.1, "to_tilt": 8, "to_steer": 60}, "corner")], [("The gas bottle", "-1.8 0 1.1;-1 .7 .6;1.5")]),
     [("Length to the forks (2.5 t)", "2,659 – 2,699", "2,585"), ("Width", "1,180", "1,204"), ("Roof", "2,275 – 2,322", "2,353 with its beacon"), ("Mast tilts", "5° / 8°", "5° / 8°")], [("Linde H20 – H35", LINDE + "EN_ds_h20_h35_1202_en_c_1020_view.pdf")]),
    ("old", "Old gas truck", "Square sheet, one cylinder in the middle of the mast, worn paint.",
     usual("s_old_25", "s_old_15", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -6}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 3, "to_tilt": 9, "to_steer": 60}, "corner")], [("Where he sits", "-.8 .3 1.0;-.5 1 .5;1.7")]),
     [("Sizes", "no sheet found", "estimated from today's of the same class")], []),
    ("mid", "Middle, 5 to 9 t", "Open guard and twin front tyres, or a closed cab and single ones.",
     usual("b_mid_8t", "b_mid_5t", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -6}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 3.6, "to_tilt": 10, "to_steer": 60}, "corner")], [("The tail", "-2.6 0 .95;-1 .55 .35;2.3")], second=REAR),
     [("Wheelbase (8 t)", "2,500 – 2,600", "2,360"), ("Width", "2,100", "2,124"), ("Roof", "2,600 – 2,900", "2,620"), ("Mast tilts", "6° / 10°", "6° / 10°"), ("Sizes", "no sheet of 8 t found", "between the sheets of 5 t and 10 t")], []),
    ("heavy", "Heavy, 10 to 18 t, twin tyres", "The 16 t you saw in the first round, made again. Cab up on steps; each fork has its own cylinder.",
     usual("b_heavy_16t", "b_heavy_12t", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -5}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 4, "to_tilt": 10, "to_steer": 60}, "corner")],
           [("Front wheel and steps", "0 1.3 .9;.7 1 .25;2.6"), ("The tail", "-4.1 0 1.45;-1 .5 .55;1.6")]),
     [("Wheelbase (16 t)", "3,300", "3,300"), ("Width", "2,545", "2,558"), ("Over the cab", "3,035", "3,033"), ("Tyres", "12.00-20, twin in front", "12.00-20, twin in front"), ("Mast tilts", "5° / 10°", "5° / 10°")], [("Linde H100 – H180", LINDE + "EN_ds_h100_h180_1401_en_d_1020_view.pdf")]),
    ("steel", "For steel and stone, 25 to 45 t", "A deck to walk on, a high tail; the second look is the low one that drives into ships.",
     usual("b_steel_32t", "b_ship_25t", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -5}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 4, "to_tilt": 10, "to_steer": 60}, "corner")],
           [("Steps and deck", "-1.2 1.6 1.4;-.2 1 .5;3.6")], [("The largest, 45 t", "b_steel_32t", {"size": "45"}, REAR, False)], second=REAR),
     [("Wheelbase (32 t / 25 t)", "4,750 / 4,250", "4,750 / 4,250"), ("Over the roof, low one", "about 2,900", "3,036"), ("Width (32 t)", "not found", "3,868, estimated")],
     [("Konecranes 10 – 65 t", "https://www.konecranes.com/sites/default/files/2025-09/forklift_brochure_en_konecranes_2025_web.pdf")]),
    ("rough", "Rough ground, 2.5 to 5 t", "Big front wheels, high above the ground; open with a roof, or a closed cab.",
     usual("b_rough_3t", "b_rough_5t", [("Forks down, mast forward", {"to_lift": 0, "to_tilt": -10}, "low:side"), ("Forks up, mast back, wheels turned", {"to_lift": 3.7, "to_tilt": 12, "to_steer": 50}, "corner")], [("Hood and tail", "-2.1 0 1.0;-1 .7 .5;2.1")], second=REAR),
     [("Wheelbase (3 t / 5 t)", "1,990 / 2,120", "1,990 / 2,120"), ("Width", "1,920 / 2,080", "1,920 / 2,080"), ("Height", "2,450 / 2,430", "2,450 / 2,431")], [("Manitou M30-2", "https://www.colle.eu/media/3576/manitou-m30-2-en.pdf")]),
    ("reach", "Reach truck", "The driver sits sideways; the mast slides out between the legs.",
     usual("reach_1_6t", "reach_2_5t", [("Mast in, forks down", {"to_reach": 0, "to_lift": 0}, "side"), ("Mast slid out, forks up", {"to_reach": .58, "to_lift": 7}, "side")], [("The driver's place", "-1.05 0 1.25;-.7 -1 .75;1.7")]),
     [("Length without a load", "2,366 – 2,673", "2,490 (1.6 t)"), ("Width", "1,270", "1,270"), ("Roof", "2,110", "2,110"), ("Mast slides out", "572 – 644", "580 – 640")], [("Linde R14 – R25", LINDE + "EN_ds_r14_r25_hd_w_n_1120_en_d_1224_view_1.pdf")]),
    ("order_picker", "Order picker", "One stands on it and fills pallets by hand; step and back pad go up together.",
     usual("order_picker_1_6t", "order_picker_2_5t", [("Step down", {"to_step": 0, "to_lift": 0}, "low:side"), ("Step and forks up", {"to_step": .8, "to_lift": .125}, "low:side")], [("Where he stands", "-1.75 0 .95;-.45 -1 .75;1.35")]),
     [("Length", "2,655", "2,650"), ("Width", "800", "800"), ("Height", "1,422", "about 1,360")], [("Linde N16", LINDE + "EN_ds_n16_li_1115_en_a_0819_view.pdf")]),
    ("stacker", "Stacker, walked", "Stacks pallets; the forks lie over two legs with rollers.",
     usual("stacker_1_4t", "stacker_2t", [("Forks down, tiller up", {"to_lift": 0, "to_tiller": 0}, "side"), ("Forks up, tiller down", {"to_lift": 2.8, "to_tiller": 82}, "side")], [("Tiller, cover, guard", "-1.45 0 .75;-1 .7 .5;1.4")], second=REAR),
     [("Length without the tiller", "1,950", "1,950"), ("Width", "800", "800"), ("Mast, lowered", "1,915", "1,872"), ("Lifts to", "1,844 – 5,316", "1,600 – 5,400")], [("Linde L14 – L20", LINDE + "EN_ds_l14_20_br1173_en_b_0315_view.pdf")]),
    ("pallet_ride", "Pallet truck to ride on", "The step and the side bars fold.",
     usual("pallet_ride_2t", "pallet_ride_2_5t", [("Step down", {"to_platform": 0, "to_lift": 0}, "low:side"), ("Step folded up, forks up", {"to_platform": 88, "to_lift": .125}, "low:rear")], [("Handle and tops", "-1.35 0 1.0;-.8 .8 .7;1.0")]),
     [("Length", "2,276 / 3,526", "2,276 / 3,526"), ("Width", "790", "790"), ("Lifts", "125", "125")], [("Linde T20 / T25", LINDE + "EN_ds_t20_25_ap_sp_1156_en_c_0225_view.pdf")]),
    ("pallet_walk", "Pallet truck, walked", "One walks before it with the tiller; it drives itself.",
     usual("pallet_walk_1_6t", "pallet_walk_2t", [("Forks down, tiller up", {"to_lift": 0, "to_tiller": 0}, "low:side"), ("Forks up, tiller down and turned", {"to_lift": .125, "to_tiller": 70, "to_steer": 40}, "low:rear")], [("Load rollers", "0 0 .08;.6 1 .35;.75")], second=REAR),
     [("Length, tiller up", "2,102", "about 2,050"), ("Width", "720", "700 / 720"), ("Lifts", "125", "125")], [("Linde T16P / T20P", LINDE + "EN_ds_t16_t20_p_1155_en_b_0725_view.pdf")]),
    ("pallet_hand", "Pallet truck by hand", "Pumped with its handle; the forks push their rollers down.",
     usual("pallet_hand_2_5t", "pallet_hand_2t", [("Down", {"to_lift": 0, "to_tiller": 0}, "low:side"), ("Pumped up, handle down", {"to_lift": .12, "to_tiller": 60}, "low:side")], [("Pump and wheels", "-1.05 0 .28;-.8 1 .45;.7")], second=REAR),
     [("Length", "1,550", "1,563"), ("Over the forks", "525", "550"), ("Lifts", "115", "120")], [("Linde M25", LINDE + "EN_ds_m25_br033_01_en_a_0318.pdf")]),
    ("tow", "Tow tractor with trolleys", "None to four trolleys, empty or loaded; each follows on its own drawbar.",
     usual("tow_tractor_6t", "tow_tractor_8t", [("Straight, one trolley empty", {"arm_count_": 1, "arm_load": "none"}, "low:side"), ("Train in a curve", {"to_curve": 20, "to_steer": 30}, "high")], [("Seat, wheel, step", "-.45 0 .85;-.5 1 .55;1.5")]),
     [("Length", "1,830", "1,830 (+ coupling)"), ("Width", "996", "996"), ("Roof", "1,915", "1,915"), ("Deck", "645", "645")], [("Linde P60 / P80", LINDE + "EN_ds_p60_p80_1191_01_en_c_0523_view.pdf")]),
    ("agv", "Stacker without a driver", "A laser on top finds the way, scanners low at the corners see people.",
     usual("stacker_agv_1_2t", "stacker_agv_1_6t", [("Forks down", {"to_lift": 0}, "side"), ("Forks up", {"to_lift": 1.85}, "side")], [("Scanners and screen", "-1.5 0 .65;-1 .75 .35;1.3")], second=REAR),
     [("Length", "1,785", "1,910"), ("Width", "887", "887"), ("Mast, lowered", "1,415", "1,397"), ("Laser", "about 2,200", "2,146")], [("Linde L-Matic core", LINDE + "EN_ds_l_matic_core_1195_01_en_b_0425_view.pdf")]),
    ("side", "Side loader for long loads", "Forks look to the side; the load lies on its deck while it drives.",
     usual("x_side_4t", "x_side_6t_timber", [("Mast in, forks down", {"to_reach": 0, "to_lift": 0}, "low:side"), ("Mast slid out, forks up", {"to_reach": 1.4, "to_lift": 3}, "corner")]),
     [("Tyres", "8.25-15", "8.25-15"), ("Lifts to", "4,000", "4,000"), ("Mast, lowered", "2,850", "2,932")], [("Baumann HX 40", "https://www.lectura-specs.com/en/model/forklifts/side-loader-forklifts-diesel-sideloaders-baumann/hx-40-16-40-1024730")]),
    ("four", "Four-way truck for pipes", "All wheels turn across, so it drives sideways through a narrow aisle with its long load.",
     usual("x_four_4t", "x_four_5t_pipes", [("Mast in", {"to_reach": 0, "to_lift": .3}, "low:side"), ("Mast slid out, wheels across", {"to_reach": 1.2, "to_lift": 2.5, "to_steer": 90}, "corner")]),
     [("Length", "2,300", "2,560"), ("Width", "2,190 – 2,300", "2,509"), ("Deck", "545", "660"), ("Mast slides out", "1,200 – 1,300", "1,200")], [("Combilift C4000", "https://pdf.directindustry.com/pdf/combilift/c-series-c3500-c5000/17581-277511.html")]),
    ("carried", "Carried behind a lorry", "Three driven wheels; it hangs on the lorry's tail by its own forks.",
     usual("x_carried_2_5t", "x_carried_3t", [("Mast in, forks down", {"to_reach": 0, "to_lift": 0}, "low:side"), ("Mast slid out, wheel turned", {"to_reach": .9, "to_lift": 1.5, "to_steer": 60}, "low:rear")], [("The driver's place", "-.95 .75 1;1 .9 .55;1.9")]),
     [("Wheelbase", "1,727", "1,727"), ("Width", "2,527", "2,495"), ("Height", "2,489", "2,592 with its beacon"), ("Mast slides out", "902", "900"), ("Mast tilts", "6° / 7°, the whole mast", "2.5° / 3°, the forks")], [("Hiab Moffett M5", "https://cms.hiab.com/globalassets/documents/local/united-states/m5_50-4-nx---truck-mounted-forklift.pdf")]),
    ("bent", "Narrow aisle, bent in the middle", "The front with the mast swings 90° to either side.",
     usual("x_bent_2t", "x_bent_2_5t_turned", [("Swung to the left, forks up", {"to_steer": 90, "to_lift": 3}, "corner"), ("Swung to the right", {"to_steer": -90, "to_lift": .1}, "low:corner")], [("The pin it swings on", "-.45 0 .55;.3 1 .5;1.7")], second=REAR),
     [("Wheelbase", "1,840 – 1,880", "1,920"), ("Width", "1,070 – 1,300", "1,210"), ("Swings", "90 – 100°", "90°")], [("Bendi B313", "https://trucksdirectuk.co.uk/wp-content/uploads/2024/10/Bendi_B313-Data-spec-sheet-please-click-this-link-to-view.pdf")]),
]


def page() -> str:
    import vehicle_sheet as VS
    e = html.escape
    out = []
    for k, (i, title, about, shots, sizes, links) in enumerate(KINDS, 1):
        figs = "".join(f'<figure><a href="img/{i}_{n}.jpg"><img loading="lazy" src="img/{i}_{n}.jpg" width="760" height="570" alt="{e(title)}: {e(q[0])}"></a><figcaption>{e(q[0])}</figcaption></figure>' for n, q in enumerate(shots, 1))
        rows = "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in sizes)
        src = " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in links)
        out.append(f'<section class="d" id="{i}"><label class="h"><input type="checkbox" data-id="{i}" value="{k}"><h2>{k}. {e(title)}</h2></label><p>{e(about)}</p><div class="two">{figs}</div>'
                   f'<div class="wide"><table><thead><tr><th>mm</th><th>Real</th><th>Ours</th></tr></thead><tbody>{rows}</tbody></table></div>{f'<p class="src">Real ones to compare with: {src}</p>' if src else ""}'
                   f'<label>Anything to change? <input type="text" data-n="{k}" placeholder="Leave empty when it is good"></label></section>')
    style = VS.STYLE + (":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:12px;margin-bottom:14px}"
                        "figure{margin:0}figcaption{font-size:.88em;opacity:.8;margin-top:3px}.two img{width:100%;height:auto;display:block}.wide{overflow-x:auto}table{border-collapse:collapse;font-size:.92em}td,th{text-align:left;padding:3px 14px 3px 0}.src{font-size:.88em}.src a{color:inherit}")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Forklifts and warehouse trucks (0891c)</title><meta name="claude:search" content="Picture sheet of twenty kinds of forklift and warehouse truck drawn for Fresing Render, each from several sides, in grey, with its mast up and down, beside real sizes. Tick what is good, write remarks, copy the picks."><style>{style}</style></head><body>'
            f'<div class="band top"><div class="in"><h1>Forklifts and warehouse trucks</h1><p>{len(KINDS)} kinds, each with what moves at both ends and a second look. Tick what is good; write what should be different. Then press Copy my picks and paste it in the chat. '
            'Our own shapes, no make. Pictures, not load charts.</p></div></div><main class="band"><div class="in">' + "".join(out) +
            '</div></main><div id="bar"><div class="in"><input type="text" id="note" placeholder="A note about all of them"><button id="copy">Copy my picks</button><div id="out"></div></div></div>'
            f'<script>{VS.SCRIPT.replace("__TASK__", json.dumps("0891c"))}</script></body></html>')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="", help="kinds, by commas")
    p.add_argument("--part", default="1/1", help="which share of the kinds: 2/3")
    p.add_argument("--width", type=int, default=760)
    p.add_argument("--samples", type=int, default=14)
    p.add_argument("--missing", action="store_true", help="only pictures that are not there yet")
    p.add_argument("--page-only", action="store_true")
    a = p.parse_args(argv)
    img = os.path.join(a.out, "img")
    os.makedirs(img, exist_ok=True)
    if not a.page_only:
        import bpy                                                     # noqa: F401
        import truck_sheet as T
        only, (k, n) = [q for q in a.only.split(",") if q], (int(q) for q in a.part.split("/"))
        for i, _t, _a, shots, _s, _l in [q for q in KINDS if not only or q[0] in only][k - 1::n]:
            for grey in (False, True):
                todo = [(f"{i}_{m}", q[1], q[2], q[3]) for m, q in enumerate(shots, 1) if q[4] == grey and not (a.missing and os.path.exists(os.path.join(img, f"{i}_{m}.jpg")))]
                if todo:
                    T.shoot(todo, img, a.width, a.samples, grey)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
