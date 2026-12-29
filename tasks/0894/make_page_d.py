"""The owner's page of task 0894d: fire engine, turntable ladder, rescue truck, tank engine, command vehicle – pictures and tasks/0894_page/d/index.html.

    ~/venv/bin/python tasks/0894/make_page_d.py --pictures [--jobs 3] [--only e_front,r_rear] [--part 1/3] [--kind e]
    ~/venv/bin/python tasks/0894/make_page_d.py
"""
import argparse
import re
import subprocess
import sys

import make_page_b as B

OUT = B.ROOT / "tasks" / "0894_page" / "d"
KIND = {"e": ("fire_engine", "Fire engine"), "l": ("fire_ladder", "Turntable ladder"), "r": ("fire_rescue", "Rescue truck with crane"), "t": ("fire_tank", "Tank engine for rough ground"),
        "c": ("fire_command", "Command vehicle")}
REAR, SIDE = "@rear", "@side"
OPEN = "shutters=open back=open flaps=down"
GREY = {"grey_front": ("!grey @front", "Grey, front"), "grey_rear": ("!grey @rear", "Grey, rear")}

# file name after the kind's letter: (what is different from the usual one, caption). ">" at the start = in the app's own paint (tools/body_paint_sheet.py)
SHOTS = {
    "e": {
        "front": (">ready=german @front", "Front corner"), "rear": (">ready=german @rear", "Rear corner"), "open": (">ready=german shutters=open flaps=down back=open @rear", "All shutters up, footboards down"),
        "side": (">ready=german @side", "Side"),
        "left_close": ("shutters=left flaps=down @cam=-2.8,7.4,1.6,-2.9,.6,1.3,37", "Lockers on the left"), "right_close": ("shutters=right flaps=down @cam=-2.8,-7.4,1.6,-2.9,-.6,1.3,37", "Lockers on the right"),
        "pump_close": ("back=open @cam=-9.6,.5,1.6,-4.0,.0,.95,42", "The pump behind the rear shutter"), "crew_close": ("crew_door=open @cam=-1.9,5.8,1.6,-1.0,.6,.95,38", "The crew cabin with its door open"),
        "roof_close": ("mast=up monitor_up=25 monitor_turn=-30 @cam=4.5,5.5,5.6,-2.4,0,2.9,44", "Roof: water cannon, ladder, suction hoses, box; mast up"),
        "len_a": ("length=4.6 crew=no axles=4x2 @side", "Two axles, 7.9 m, no crew cabin"), "len_b": ("axles=4x4 @side", "Two axles, 8.7 m: the usual one"), "len_c": ("length=6.2 axles=6x4 @side", "Three axles, 9.5 m"),
        "o_plain": ("shutter_look=paint monitor=no ladder=no suction=no box=no trolleys=none marks=none @rear", "Shutters painted, bare roof, no hose trolleys"),
        "o_slant": ("marks=slant hatch=blue shutter_look=alu trolleys=one @rear", "Slanting stripes, blue hatched rear, one trolley"),
        "o_squares": ("marks=squares hatch=white climb=no @rear", "Squares, white hatched rear, no ladder at the rear"),
        "o_rack": ("back=open pump=rack trolleys=none hatch=none blue=no bar=no @rear", "A rack instead of the pump; no hatching, amber bar or blue lights at the rear"),
        "o_half": ("shutters=open lift=45 scene=no @front", "Shutters part open, no lamps along the sides"), "o_nomast": ("mast=none monitor=no box=no @front", "No mast, no water cannon"),
        "p_german": (">ready=german @front", "German: red, white frames, yellow line"), "p_german_day": (">ready=german_day @rear", "German: day-glow red"), "p_dutch": (">ready=dutch @front", "Dutch: blue and white stripes"),
        "p_british": (">ready=british @rear", "British: yellow squares"), "p_red_white": (">ready=red_white @front", "Red and white"), "p_yellow": (">ready=yellow @front", "Yellow"), "p_plain": (">ready=plain @front", "All red"),
        "p_name": (">ready=german name=Halmerick @side", "With a name of your own"),
        "blue": (">ready=dutch @cam=6.4,3.6,2.5,1.0,0,1.75,34", "The blue bar on the cab, lamps in the grille"),
    },
    "l": {
        "front": (">ready=german @front", "Front corner, on the road"), "rear": (">ready=german @rear", "Rear corner"), "side": (">ready=german @side", "Side"),
        "work": (">ready=german pose=work raised=62 out=60 turned=-60 @cam=23,23,3.0,-3.0,-3.0,9.2,28", "At work, legs out"), "bent": ("pose=work raised=55 out=65 bend=60 turned=0 @side", "The last piece bent over a roof"),
        "cage_close": ("monitor=yes @cam=6.4,3.4,3.7,2.4,.0,2.9,36", "Rescue cage with a water cannon, over the cab"), "turret_close": ("@cam=-9.6,4.4,3.4,-5.0,0,1.7,44", "Turntable, seat for the driver, cylinders"),
        "legs_close": ("pose=legs @cam=-3.4,7.6,1.8,-4.4,1.0,.75,33", "Legs out, their feet on plates"), "locker_close": ("shutters=left @cam=-3.6,7.4,1.9,-4.2,.6,1.15,34", "Lockers in the podium"),
        "len_a": ("length=5.7 axles=4x2 @side", "Two axles, 8.9 m"), "len_b": ("@side", "Two axles, 9.5 m: the usual one"), "len_c": ("length=7.2 axles=4x2 @side", "Two axles, 10.4 m"),
        "o_five": ("cage=five line=white @front", "Cage for five, white line"), "o_red": ("line=red marks=slant hatch=blue @rear", "Red line, slanting stripes, blue hatched rear"),
        "o_bare": ("line=none marks=none hatch=none blue=no bar=no shutter_look=paint @rear", "No line, marks, amber bar or blue lights at the rear; shutters painted"),
        "o_squares": ("marks=squares hatch=white shutters=right @rearright", "Squares, white hatched rear, open on the right"),
        "p_german": (">ready=german @front", "German: red, white frames, yellow line"), "p_german_day": (">ready=german_day @rear", "German: day-glow red"), "p_dutch": (">ready=dutch @front", "Dutch: blue and white stripes"),
        "p_british": (">ready=british @rear", "British: yellow squares"), "p_red_white": (">ready=red_white @front", "Red and white"), "p_plain": (">ready=plain @front", "All red"),
    },
    "r": {
        "front": (">ready=german edge=yes @front", "Front corner, crane folded behind the cab"), "rear": (">ready=german edge=yes @rear", "Rear corner"), "open": (">ready=german edge=yes shutters=open flaps=down back=open @cam=-14.5,9,3.6,-1.8,0,2.0,42", "Shutters up, footboards down, mast up"),
        "side": (">ready=german @side", "Side"),
        "left_close": ("shutters=left flaps=down @cam=-2.8,7.4,1.6,-3.1,.6,1.4,37", "Lockers on the left"), "right_close": ("shutters=right @cam=-2.8,-7.4,1.6,-3.1,-.6,1.4,37", "Lockers on the right"),
        "back_close": ("back=open @cam=-11,.6,1.8,-5.0,0,1.2,48", "The rack behind the rear shutter; folded step, shackles"), "roof_close": ("lids=open edge=yes @cam=2.6,5.0,6.4,-3.6,0,2.9,46", "Boxes on the roof, open"),
        "len_a": ("length=4.2 axles=4x2 crane=none @side", "Two axles, 6.6 m, no crane"), "len_b": ("axles=4x4 @side", "Two axles, 8.2 m: the usual one"), "len_c": ("length=6.8 axles=6x4 @side", "Three axles, 10.0 m"),
        "o_one": ("boxes=one edge=yes mast=none @front", "One box, a ladder beside it, no mast"), "o_none": ("boxes=none steps=no climb=no edge=no @rear", "Two ladders, no steps or ladder at the rear"),
        "o_slant": ("marks=slant hatch=blue shutter_look=paint @rear", "Slanting stripes, painted shutters"), "o_bare": ("marks=none hatch=none blue=no bar=no scene=no @rear", "No marks, amber bar, side lamps or blue lights at the rear"),
        "p_german": (">ready=german @front", "German: day-glow red, white below"), "p_german_red": (">ready=german_red @rear", "German: red, yellow line"), "p_dutch": (">ready=dutch @front", "Dutch: blue and white stripes"),
        "p_british": (">ready=british @rear", "British: yellow squares"), "p_blue": (">ready=blue @front", "Blue and white: disaster relief"), "p_plain": (">ready=plain @front", "All red"),
    },
    "t": {
        "front": (">ready=german bumper=yes @front", "Front corner"), "rear": (">ready=german @rear", "Rear corner"), "work": (">ready=german shutters=open back=open bumper=yes monitor_up=30 monitor_turn=-35 bumper_up=15 @front", "Both water cannons raised, shutters up"),
        "side": (">ready=german @side", "Side"),
        "roof_close": ("monitor_up=35 monitor_turn=-25 @cam=3.4,4.6,5.2,-2.2,0,2.9,46", "The large water cannon, the tank's hatches"), "bumper_close": ("bumper=yes bumper_up=20 @cam=5.6,2.2,1.1,2.1,.25,.2,38", "The small one on the bumper"),
        "pump_close": ("back=open @cam=-10.2,.6,1.7,-4.6,0,1.1,46", "The pump, folded step, shackles"), "right_close": ("shutters=right @cam=-2.8,-7.4,1.6,-3.0,-.6,1.35,37", "Lockers on the right"),
        "len_a": ("length=4.4 water=w4 @side", "Two axles, 6.8 m, 4,000 l"), "len_b": ("@side", "Two axles, 7.9 m: the usual one"), "len_c": ("length=6.9 axles=6x4 water=w6 @side", "Three axles, 9.3 m, 6,000 l"),
        "o_bare": ("monitor=no ladder=no suction=no gauge=no climb=no steps=no @rear", "No water cannon, ladders, hoses, gauge or steps"), "o_mast": ("mast=low bumper=yes bumper_turn=30 marks=squares hatch=white @front", "Folded mast, squares, small cannon turned"),
        "o_slant": ("marks=slant hatch=blue shutter_look=paint @rear", "Slanting stripes, painted shutters"), "o_none": ("marks=none hatch=none blue=no bar=no scene=no flaps=down shutters=left @rear", "No marks, amber bar, side lamps or blue lights at the rear"),
        "p_german": (">ready=german @front", "German: red, white frames, yellow line"), "p_german_day": (">ready=german_day @rear", "German: day-glow red"), "p_dutch": (">ready=dutch @front", "Dutch: blue and white stripes"),
        "p_british": (">ready=british @rear", "British: yellow squares"), "p_forest": (">ready=forest @front", "Yellow, for forest fires"), "p_plain": (">ready=plain @front", "All red"),
    },
    "c": {
        "front": (">ready=german @front", "Front corner"), "rear": (">ready=german @rear", "Rear corner"), "work": (">ready=german door=open awning=2.4 mast=up @cam=9.5,-12.5,3.2,-2.6,-.4,2.4,40", "At work: door, steps, awning, mast"),
        "side": (">ready=german @side", "Side"),
        "door_close": ("door=open awning=2.0 @cam=1.6,-7.4,1.8,-1.7,-1.0,1.25,40", "Door and steps"), "room_close": ("door=open @cam=-.95,-3.4,1.8,-1.1,1.2,1.25,36", "Looking in: desks with screens"),
        "roof_close": ("mast=up dome=yes @cam=4.6,5.2,5.4,-2.8,0,2.9,44", "Roof: cooling unit, dish up, aerials, dome"), "flaps_close": ("flaps=down back=open @cam=-11.5,6.0,2.2,-3.6,.3,1.2,46", "Lockers below and at the rear"),
        "len_a": ("length=4.4 @side", "Two axles, 6.5 m"), "len_b": ("@side", "Two axles, 8.0 m: the usual one"), "len_c": ("length=7.4 axles=6x2 @side", "Three axles, 9.5 m"),
        "o_table": ("desk=table door=open @cam=-.95,-3.4,1.8,-1.1,1.2,1.25,36", "Two tables with benches"), "o_bare": ("awning_fit=no mast=none dish=no cooler=no aerials=no climb=no @rearright", "No awning, mast, dish, cooling unit, aerials, ladder"),
        "o_dome": ("dome=yes hatch=white @front", "Red and white dome (United Kingdom: the officer in charge is here)"), "o_none": ("hatch=none blue=no bar=no @rear", "No hatching, amber bar or blue lights at the rear"),
        "p_german": (">ready=german @front", "German: red, white line"), "p_german_white": (">ready=german_white @rear", "German: white, day-glow red line"), "p_dutch": (">ready=dutch @front", "Dutch: blue and white stripes"),
        "p_british": (">ready=british @rear", "British: yellow squares, dome"), "p_white_blue": (">ready=white_blue @front", "White and blue: disaster relief"), "p_plain": (">ready=plain @front", "All red"),
    },
}
ABOUT = {
    "e": "Two axles, all wheels driven, 8.7 m long, crew cabin for seven behind the cab. Shutters, footboards, crew door, mast, water cannon each move on their own.",
    "l": "The ladder turns all round, rises to 75°, draws out in four pieces to about 30 m; the last piece bends down. The four legs come out by themselves when it works.",
    "r": "The crane is the truck's own choice “Crane”: behind the cab, at the rear or none. Chequer-plate boxes and a mast on the roof.",
    "t": "Much water, few people: 4,000 to 6,000 litres, single tyres for rough ground, a large water cannon on the roof and, if you like, a small one on the bumper.",
    "c": "A room to lead from: desks with screens you can see through the windows, a door with steps, an awning, mast and dish.",
}
PICTURES = {f"{k}_{n}": (t, c) for k in SHOTS for n, (t, c) in {**SHOTS[k], **GREY}.items()}
CAP = {n: c for n, (_t, c) in PICTURES.items()}
BLOCKS = []
for _k, (_body, _label) in KIND.items():
    _of = lambda *starts: [n for n in PICTURES if n[0] == _k and n[2:].startswith(starts)]                                                       # noqa: E731, B023
    BLOCKS += [(_label, ABOUT[_k], _of("front", "rear", "open", "work", "bent", "side")), (f"{_label}: close by", "", _of("left_", "right_", "pump_", "crew_", "roof_", "cage_", "turret_", "legs_", "locker_", "back_", "bumper_", "door_", "room_", "flaps_", "blue")),
               (f"{_label}: lengths, and grey", "", _of("len_", "grey_")), (f"{_label}: its choices", "Several choices in one picture.", _of("o_")), (f"{_label}: ready paints", "Every colour, word and stripe can be changed after that.", _of("p_"))]
LINKS = [("Magirus HLF 20 (fire engine)", "https://www.magirusgroup.com/de/en/serving-heroes/deliveries/detail/delivery/hlf-20-for-dinslaken-01-2019/"),
         ("Magirus M32L-AS (turntable ladder)", "https://www.magirusgroup.com/de/en/serving-heroes/deliveries/detail/delivery/m32l-as-for-aalen-11-2022/"),
         ("Magirus rescue truck", "https://www.magirusgroup.com/de/serving-heroes/deliveries/detail/delivery/rescue-vehicle-for-reutlingen-11-2019/"),
         ("Ziegler TLF 4000 (tank engine)", "https://www.ziegler.de/media/filer_public/dd/1a/dd1a1c4f-41a0-40ac-8be8-5d7119c3ef7d/ziegler-datenblatt-tlf4000-deu-web.pdf")]
META = "Pictures of 3D models of five fire and rescue trucks in all their choices and paints. One ticks what is good, writes remarks and copies one line for the chat."
INTRO = "These kinds are new: there was no fire truck before. Names and badges are made up. The cab is not the final one (0883b)."


def backwards(t):
    """Cameras are written with x forward, as the app has it; ``truck_special_sheet.py`` counts x backwards."""
    def turned(m):
        q = [float(c) for c in m[1].split(",")]
        return "@cam=" + ",".join(f"{c:g}" for c in (-q[0], q[1], q[2], -q[3], *q[4:]))
    return re.sub(r"@cam=(\S+)", turned, t)


def text(n):
    t = PICTURES[n][0]
    t = t if t[0] == ">" else backwards(t)
    more = " cab=day " if "axles" not in t else " "
    return f"{KIND[n[0]][0]}{more if t[0] != '>' else ' '}{t.lstrip('>')}" + ("" if t[0] == ">" else " level=close" + ("" if "!grey" in t else " !colour")) + f" as={n}"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--only", default="")
    a.add_argument("--kind", default="")
    a.add_argument("--part", default="1/1", help="the k-th of n equal parts of the pictures")
    o = a.parse_args()
    if o.pictures:
        k, n = map(int, o.part.split("/"))
        todo = [q for q in PICTURES if (not o.only or q in o.only.split(",")) and (not o.kind or q[0] in o.kind)][k - 1::n]
        small = lambda q: q[2:4] in ("o_", "p_", "gr", "le")                                                                                      # noqa: E731
        for tool, own in (("truck_special_sheet.py", False), ("body_paint_sheet.py", True)):
            for wide in (True, False):
                names = [q for q in todo if (PICTURES[q][0][0] == ">") == own and small(q) != wide]
                if names:
                    subprocess.check_call([sys.executable, str(B.ROOT / "tools" / tool), "--out", str(OUT / "img"), "--width", "1100" if wide else "760", "--samples", "20", "--jobs", str(o.jobs), *map(text, names)])
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    B.write(OUT, "Fire and rescue trucks", META, INTRO, BLOCKS, CAP, LINKS, {})
    page = OUT / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("0894b", "0894d"), encoding="utf-8")
    gone = [n for _t, _a, names in BLOCKS for n in names if not (OUT / "img" / f"{n}.jpg").is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
