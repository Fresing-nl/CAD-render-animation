"""The owner's page of task 0894f: booms, recovery, road works – pictures and tasks/0894_page/f/index.html.

    ~/venv/bin/python tasks/0894/make_page_f.py --pictures [--jobs 3] [--only cp_rear,hr_work] [--part 1/3]
    ~/venv/bin/python tasks/0894/make_page_f.py
"""
import argparse
import subprocess
import sys

import make_page_b as B

OUT = B.ROOT / "tasks" / "0894_page" / "f"
BASE = {  # short name: the body, its truck and colours on the pictures
    "cp": "cherry_picker cab=day axles=6x2 length=6.4 ready=yellow", "sb": "slide_bed cab=day axles=4x2 length=6.2 ready=yellow", "hr": "heavy_recovery cab=day axles=8x4 length=6.8 ready=white_red",
    "tt": "tow_truck cab=day axles=4x2 length=4.4 ready=blue_yellow", "rw": "road_works cab=day axles=4x2 length=5.4 ready=orange", "hb": "hot_box cab=day axles=4x2 length=4.6 ready=orange",
    "ts": "tar_sprayer cab=day axles=4x2 length=5.6 ready=alu_orange", "rm": "road_marking cab=day axles=6x2 length=6.6 ready=white"}
NAMES = {"cp": "Cherry picker", "sb": "Sliding bed", "hr": "Heavy recovery", "tt": "Tow truck with wheel lift", "rw": "Road works and crash cushion", "hb": "Pothole mender", "ts": "Tar sprayer", "rm": "Road marking"}
CUSHION = "rear=crash_cushion"

# short name _ picture: (what is different from the base, caption); large ones first, small ones start with o_ after the short name
P = {
    # ---- cherry picker
    "cp_rear": ("@cam=11.4,5.6,2.4,4.6,0,.9,34", "Rear corner"), "cp_front": ("@front", "Front corner"), "cp_side": ("@side", "Side"),
    "cp_close": ("@cam=8.8,-2.6,2.2,5.6,0,1.1,38", "Close: basket, arm, legs"), "cp_turret": ("@cam=4.6,4.4,2.6,2.6,0,1.1,38", "Close: turret, rams, hoses"),
    "cp_work": ("pose=work @cam=30,22,4,3.5,0,11.5,24", "Boom out and up, on its legs"), "cp_far": ("pose=far @cam=31,13,4,2,9.8,5.2,28", "Reaching far to the side"), "cp_over": ("pose=over @cam=30,20,4,5,3,8.4,26", "Arm folded over, basket low"),
    "cp_l1": ("axles=4x2 length=4.4 @side", "4.4 m, 22 m working height"), "cp_l2": ("length=6.4 @side", "6.4 m, three axles"), "cp_l3": ("axles=8x4 length=8.4 @side", "8.4 m, four axles"),
    "cp_o_wide": ("basket=wide @cam=9.6,-3.2,2.4,5.4,0,1.2,36", "Basket that slides wider"), "cp_o_glass": ("basket=glass @cam=9.6,-3.2,2.4,5.4,0,1.2,36", "Basket of glass fibre"),
    "cp_o_chests": ("deck=chests @cam=11.4,5.6,2.4,4.6,0,.9,34", "Deck with tool chests"), "cp_o_plain": ("deck=plain stripes=no lights=no @cam=11.4,5.6,2.4,4.6,0,.9,34", "Plain deck, no stripes, no lights"),
    # ---- sliding bed
    "sb_rear": ("@cam=11.5,5.6,2.4,4.6,0,.5,34", "Rear corner"), "sb_front": ("@front", "Front corner"), "sb_side": ("carries=car @side", "Side, with a car"),
    "sb_close": ("@cam=9.2,2.2,.9,6.2,0,.0,38", "Close: tail, fork, levers"), "sb_down": ("pose=down @cam=15,6.5,2.6,6.4,0,.2,30", "Bed down to the road, ready for the winch"),
    "sb_second": ("pose=second carries=car car_paint=red @cam=16,7.5,2.6,6.6,0,.2,28", "A second car on the fork"), "sb_back": ("pose=back @cam=13,6.4,2.4,5.6,0,.3,32", "Bed slid back"),
    "sb_l1": ("length=5.2 @side", "5.2 m"), "sb_l2": ("length=6.2 @side", "6.2 m"), "sb_l3": ("axles=6x2 length=7.8 @side", "7.8 m, three axles"),
    "sb_o_steel": ("style=steel @cam=11.5,5.6,2.4,4.6,0,.5,34", "Steel bed"), "sb_o_crate": ("carries=crate @cam=11.5,5.6,2.4,4.6,0,.5,34", "A machine's crate on it"),
    "sb_o_nofork": ("fork=no rails=no @cam=11.5,5.6,2.4,4.6,0,.5,34", "No fork, no side rails"), "sb_o_used": ("used=dirty @cam=11.5,5.6,2.4,4.6,0,.5,34", "Worn"),
    # ---- heavy recovery
    "hr_rear": ("@cam=12.0,4.8,2.2,5.2,0,.6,34", "Fixed boom, rear corner"), "hr_front": ("@front", "Front corner"), "hr_side": ("@side", "Side"),
    "hr_close": ("@cam=10.4,-3.0,1.6,6.0,0,.3,36", "Close: underlift folded up, legs, lamps, levers"), "hr_tools": ("doors=open @cam=6.4,6.0,1.6,3.0,1.0,.5,34", "Lockers open"),
    "hr_work": ("pose=work @cam=14,7,3,5.6,0,.6,30", "Boom up, underlift out, on its legs"), "hr_tow": ("pose=tow grip=frames @cam=13,-6,2,6.8,0,-.2,32", "Underlift down with wheel frames"),
    "hr_turn": ("boom=turning length=7.6 @cam=13.2,7.4,3.2,4.4,0,.9,32", "The turning boom, on the road"), "hr_turnwork": ("boom=turning length=7.6 pose=side @cam=16,10,3.4,5,-1,2.2,24", "The turning boom lifting to the side"),
    "hr_l1": ("axles=6x4 length=6.0 @side", "6.0 m, three axles"), "hr_l2": ("length=6.8 @side", "6.8 m, four axles"), "hr_l3": ("axles=10x4 length=8.2 boom=turning @side", "8.2 m, five axles, turning boom"),
    "hr_o_roller": ("shutters=roller @cam=12.0,4.8,2.2,5.2,0,.6,34", "Roller shutters"), "hr_o_bright": ("ready=black_chrome trim=yes @cam=12.0,4.8,2.2,5.2,0,.6,34", "Black with bright strips"),
    "hr_o_plain": ("spare=no lights=no stripes=no @cam=12.0,4.8,2.2,5.2,0,.6,34", "No spare wheel, light bridge or stripes"),
    # ---- tow truck
    "tt_rear": ("@cam=9.0,3.8,1.9,3.8,0,.3,34", "Rear corner"), "tt_front": ("@front", "Front corner"), "tt_side": ("@side", "Side"),
    "tt_close": ("@cam=7.0,-2.0,1.3,3.9,0,.2,36", "Close: wheel lift folded up, boom, two ropes"), "tt_lift": ("pose=lift dollies=no @cam=8.5,-3,2.0,4.6,0,-.1,34", "Wheel lift down, arms closed"),
    "tt_tow": ("pose=tow car_paint=silver @cam=13,6,2.2,5.4,0,.1,30", "Towing a car by its front wheels"), "tt_work": ("pose=work @cam=9.6,5.6,2.4,3.8,0,.9,32", "Boom up"),
    "tt_l1": ("length=4.0 @side", "4.0 m"), "tt_l2": ("length=4.6 @side", "4.6 m"), "tt_l3": ("length=5.4 @side", "5.4 m"),
    "tt_o_open": ("doors=open @cam=5.4,5.0,1.6,2.0,.8,.5,36", "Lockers open"), "tt_o_roller": ("shutters=roller dollies=no @cam=9.0,3.8,1.9,3.8,0,.3,34", "Roller shutters, no dollies"),
    "tt_o_plain": ("stripes=no lights=no @cam=9.0,3.8,1.9,3.8,0,.3,34", "No stripes, no light bar"), "tt_o_suv": ("pose=tow car=suv car_paint=dark @cam=13,6,2.2,5.4,0,.1,30", "Another car: SUV, black"),
    # ---- road works
    "rw_rear": (f"carries=mixed {CUSHION} @cam=12.4,5.8,2.4,5.2,0,.6,34", "Rear corner, cushion folded on itself"), "rw_front": ("@front", "Front corner"), "rw_side": (f"{CUSHION} @side", "Side"),
    "rw_close": ("carries=mixed well=right @cam=9.6,-4.6,2.6,4.2,0,.6,34", "Without a cushion: the cone setter's place at the corner"),
    "rw_work": (f"board=left {CUSHION}:down @cam=15.4,6,3.2,6.6,0,.8,31", "At work: board up, cushion down"), "rw_whole": (f"{CUSHION}:kind~whole @cam=13.4,6,2.6,5.4,0,.9,32", "The other cushion: stands up whole"),
    "rw_wholedown": (f"board=right {CUSHION}:down:kind~whole:boxes~alu:marks~yellow_black @cam=15.4,6,3.2,6.6,0,.8,31", "The same down; bare metal, black and yellow"),
    "rw_board": ("board=left @cam=11.4,.8,2.6,4.2,0,1.6,36", "The board: arrow of lamps, blue disc, stripes"),
    "rw_l1": ("length=4.0 @side", "4.0 m"), "rw_l2": ("length=5.4 @side", "5.4 m"), "rw_l3": ("axles=6x2 length=6.6 @side", "6.6 m, three axles"),
    "rw_o_head": ("style=board carries=signs back=grey @cam=10.6,5.6,2.4,4.2,0,.6,34", "Headboard with a grid; signs, barriers, generator"), "rw_o_open": ("doors=open board=none @cam=5.2,6.0,2.0,1.4,.6,1.0,34", "Cabinet open, no board"),
    "rw_o_roller": ("shutters=roller carries=empty stripes=no @cam=10.6,5.6,2.4,4.2,0,.6,34", "Roller shutter, empty deck, no stripes"), "rw_o_corners": ("board=corners back=white @cam=11.4,.8,2.6,4.2,0,1.6,36", "White board, only the corners flash"),
    "rw_o_black": (f"{CUSHION}:frame~black:boxes~orange @cam=12.4,5.8,2.4,5.2,0,.6,34", "Cushion with a black frame, orange boxes"),
    # ---- pothole mender
    "hb_rear": ("@cam=8.6,3.7,2.0,3.5,0,.5,34", "Rear corner"), "hb_front": ("@front", "Front corner"), "hb_side": ("@side", "Side"),
    "hb_work": ("pose=work @cam=8.6,3.8,1.4,4.0,0,.1,34", "At work: chute down, plate on the road"), "hb_open": ("pose=open @cam=8.4,4.6,4.3,2.9,0,.8,30", "Lids open: hot asphalt"),
    "hb_arm": ("kind=arm @cam=9.4,4.6,2.4,3.6,0,.8,34", "The other kind: with an arm, on the road"), "hb_armwork": ("kind=arm pose=work @cam=11,6,2.4,4.4,0,.7,31", "The arm at work: blows, sprays tar, shoots chippings"),
    "hb_l1": ("length=3.8 @side", "3.8 m"), "hb_l2": ("length=4.6 @side", "4.6 m"), "hb_l3": ("axles=6x4 length=5.8 @side", "5.8 m, three axles"),
    # ---- tar sprayer
    "ts_rear": ("@cam=9.8,3.9,2.2,4.5,0,.6,34", "Rear corner"), "ts_front": ("@front", "Front corner"), "ts_side": ("@side", "Side"),
    "ts_close": ("@cam=8.2,-1.4,1.8,5.0,0,.5,38", "Close: burners, chimneys, pump, levers"), "ts_work": ("pose=work @cam=11,-5.4,2.0,5.0,0,.3,32", "Bar down, its ends folded out: 4.4 m"), "ts_narrow": ("pose=narrow @cam=9.8,3.9,1.6,4.7,0,.2,34", "Bar down, narrow"),
    "ts_l1": ("length=4.6 @side", "4.6 m"), "ts_l2": ("length=5.6 @side", "5.6 m"), "ts_l3": ("axles=6x4 length=7.2 @side", "7.2 m, three axles"),
    "ts_o_body": ("ready=yellow skin=body seat=no stripes=no @cam=9.8,3.9,2.2,4.5,0,.6,34", "Painted tank; no seat, no boards"),
    # ---- road marking
    "rm_rear": ("left=marking_guns right=marking_guns @cam=11.6,5.6,2.6,5.2,0,.8,34", "Rear corner"), "rm_tanks": ("kind=tanks roof=no seat=right right=marking_guns:down:paint~yellow ready=yellow_grey paint=yellow @cam=10.6,-6.4,2.8,4.8,0,.6,32", "The other kind: pressure tanks, no roof, seat right, yellow"), "rm_front": ("left=marking_guns front=sight_arm:down @cam=-6.4,4.6,1.8,1.4,0,.5,30", "Front corner with the sighting arm out"), "rm_side": ("left=marking_guns @side", "Side"),
    "rm_close": ("left=marking_guns:down @cam=3.6,4.6,.5,1.5,1.0,-.35,40", "Close: the marking unit on the road"), "rm_seat": ("@cam=9.2,-3.0,2.4,6.0,0,1.0,34", "Close: the second man's place"),
    "rm_work": ("left=marking_guns:down front=sight_arm:down @cam=9.4,8.4,2.6,3.4,0,.4,31", "At work on the left"),
    "rm_l1": ("axles=4x2 length=5.6 kind=tanks @side", "5.6 m, two axles"), "rm_l2": ("length=6.6 @side", "6.6 m, three axles"), "rm_l3": ("axles=8x4 length=8.0 @side", "8.0 m, four axles"),
    "rm_o_open": ("pose=open stripes=no @cam=8.4,6.2,4.2,3.4,0,1.2,34", "Kettles open, no boards"),
    "rm_o_noarrow": ("arrow=no left=marking_guns right=marking_guns @cam=11.6,5.6,2.6,5.2,0,.8,34", "No arrow of lamps"),
}
for k in BASE:                                                            # grey: is the shape right without colour?
    P[f"{k}_grey"] = ("!grey " + next(w for w in P[f"{k}_rear"][0].split() if w[0] == "@") + (" rear=crash_cushion" if k == "rw" else ""), "Grey, without colour")
CAP = {k: c for k, (_t, c) in P.items()} | {f"{k}_before_{a}": c for k in ("cp", "sb", "hr", "rw") for a, c in (("rear", "Before"), ("work", "Before, at work"))}
LINKS = [("Palfinger P 370 KS (cherry picker)", "https://www.palfinger.com/"), ("EMPL EH/W 200 (heavy recovery, with drawing)", "https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/me4665-empl-recovery-truck-bison-ehw-200-specification.pdf"),
         ("SS90 (cushion that stands up)", "https://webassets.valmont.com/valmontstaging/products/42292-safe-stop-ss90hd-tma-pds_v2.pdf?sfvrsn=2"), ("SS180 (cushion that folds on itself)", "https://webassets.valmont.com/valmontstaging/products/42293-safe-stop-ss180-tma-pds_v2.pdf?sfvrsn=2"),
         ("Hofmann (road marking trucks)", "https://www.hofmannmarking.de/fileadmin/user_upload/prospekte/maschinen/hofmann_lkw_en.pdf")]

ABOUT = {
    "cp": "Turret, boom, arm, basket and the four legs each move on their own, within their limits. The working height goes with the truck's length, in the makers' steps.",
    "sb": "The bed slides back and tips down to the road; the fork behind takes a second car.",
    "hr": "Two kinds: a fixed boom with its winch, or a boom that turns, with two winches. The underlift folds up for the road and takes a truck by its axle or by its wheels.",
    "tt": "New. A small one for cars: the arms close round the front tyres, the boom has two ropes.",
    "rw": "The arrow board stands up and lights an arrow or its corners. Two kinds of cushion, in the real sizes: one folds on itself, the other stands up whole.",
    "hb": "New. Keeps the asphalt hot. Two kinds: with a chute and a plate compactor, or with an arm that blows the hole clean, sprays tar and shoots chippings.",
    "ts": "New. The spray bar lets down and its ends fold out; burners below the tank, a seat for the man at the back.",
    "rm": "New. Kettles for hot paint or pressure tanks for cold paint; the marking unit goes on the left, the right or both; the sighting arm shows the driver where to go."}
BLOCKS = []
for _k, _n in NAMES.items():
    _of = lambda *w: [q for q in CAP if q.startswith(_k + "_") and any(q[3:].startswith(x) for x in w)]                # noqa: E731, B023
    _old, _big = [q for q in CAP if q.startswith(_k + "_before")], [q for q in P if q.startswith(_k + "_") and q[3:5] not in ("o_", "l1", "l2", "l3") and q[3:] != "grey"]
    BLOCKS.append((_n, ABOUT[_k], [*(_old[:1]), _big[0], *(_old[1:]), *_big[1:]]))
    BLOCKS.append((_n + ": lengths and choices", "", [*_of("l1", "l2", "l3"), *_of("o_"), f"{_k}_grey"]))
META = ("Pictures of eight 3D truck models made from makers' sizes: cherry picker, sliding bed, heavy recovery, tow truck, road works with crash cushion, pothole mender, tar sprayer and road marking, before and "
        "after, at work, in three lengths and with their choices. One ticks what is good, writes remarks and copies one line for the chat.")


def text(name):
    own = P[name][0]
    base = dict(w.split("=", 1) for w in BASE[name[:2]].split()[1:])
    more = [w for w in own.split() if "=" not in w or w[0] in "@!"]
    base |= dict(w.split("=", 1) for w in own.split() if "=" in w and w[0] not in "@!")
    if "!grey" in more:
        base.pop("ready")
    else:
        more.append("!colour")
    return " ".join([BASE[name[:2]].split()[0], *(f"{k}={v}" for k, v in base.items()), "level=close", *more, f"as={name}"])


def ready(k):
    """The names of its ready paints and of all it can choose, from the body itself."""
    import html
    import bpy  # noqa: F401
    from fresing_render.core.vehicles import truck_frame as F
    body = BASE[k].split()[0]
    m = F.module("body", body)
    rows = "".join(f"<tr><td>{html.escape(f.label)}</td><td>{html.escape(', '.join(o.label for o in getattr(f, "options", ())) or "from … to")}</td></tr>" for f in m.fields)
    return ('<div class="wide"><style>.own td{white-space:normal}.own td:first-child{min-width:8em}</style><table class="own"><tr><th>To choose</th><th>What there is</th></tr>' + f"<tr><td>Length</td><td>{m.length[0]:.1f} to {m.length[1]:.1f} m</td></tr>" + rows
            + f"<tr><td>Ready paints</td><td>{html.escape(', '.join(r.label for r in m.ready))}</td></tr></table></div>")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--only", default="")
    a.add_argument("--part", default="1/1", help="the k-th of n equal parts of the pictures")
    a.add_argument("--samples", default="20")
    a.add_argument("--missing", action="store_true", help="only those that are not there")
    o = a.parse_args()
    if o.pictures:
        k, n = map(int, o.part.split("/"))
        todo = [q for q in P if not o.only or any(q == w or (w.endswith("*") and q.startswith(w[:-1])) for w in o.only.split(","))]
        todo = [q for q in todo if not (o.missing and (OUT / "img" / f"{q}.jpg").is_file())][k - 1::n]
        small = lambda q: q[3:5] in ("o_", "l1", "l2", "l3")                                                               # noqa: E731
        for wide, names in (("1200", [q for q in todo if not small(q)]), ("800", [q for q in todo if small(q)])):
            if names:
                subprocess.check_call([sys.executable, str(B.ROOT / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", wide, "--samples", o.samples, "--jobs", str(o.jobs), *map(text, names)])
        return 0
    B.write(OUT, "Booms, recovery and road works", META, "The cab is not the final one (0883b). What moves is in the clip; every colour can be changed, and each truck has eight ready paints.", BLOCKS, CAP, LINKS,
            {f"{n}: lengths and choices": (lambda k=k: ready(k)) for k, n in NAMES.items()})
    page = OUT / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("(0894b)</title>", "(0894f)</title>").replace('"0894b"', '"0894f"'), encoding="utf-8")
    gone = [n for _t, _a, names in BLOCKS for n in names if not (OUT / "img" / f"{n}.jpg").is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
