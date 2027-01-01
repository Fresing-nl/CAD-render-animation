"""The owner's second page of task 0894b: the refuse collector, and what he asked for on the concrete mixer – pictures and tasks/0894_page/b2/index.html.

    ~/venv/bin/python tasks/0894/make_page_b2.py --pictures [--jobs 4] [--only rear,o_ribs] [--part 1/3]
    ~/venv/bin/python tasks/0894/make_page_b2.py
"""
import argparse
import subprocess
import sys

import make_page_b as B

OUT = B.ROOT / "tasks" / "0894_page" / "b2"
BASE = "refuse cab=day guards=metal paint=.80,.80,.78 cabpaint=.03,.12,.30 level=close !colour"
MIXER = "mixer cab=day axles=8x4"
OPT = "@cam=13.2,5.0,2.2,6.0,.1,1.0,38"
SIX = "axles=6x2 length=7.0"

# file name: (what is different from the base, caption) – drawn as the shape is, in plain colours
PICTURES = {
    "rear": ("@rear", "New, rear corner"),
    "front": ("@front", "New, front corner"),
    "lift": ("pose=lift @rear", "New, lifting bins"),
    "side": ("@side", "Side"),
    "tail_close": ("tail=slant step_now=up @cam=11.5,-3.6,1.3,6.0,-.2,.95,38", "Tail with its cylinder, control box, arm and stripes"),
    "comb_close": ("@cam=10.4,1.2,1.3,6.8,.6,.4,45", "Comb, flap and rollers of the bin lifter; lamps and number plate"),
    "hopper_close": ("@cam=10.6,.3,2.4,6.2,0,.7,42", "In the opening: the slide wall with its cylinders, the blade, the trough"),
    "front_close": ("@cam=-1.4,-4.2,2.2,1.2,-.4,1.3,42", "Behind the cab: front frame, oil tank, pipes, broom and shovel, service door"),
    "bins_small": ("pose=lift bin_look=green @cam=12.4,-4.2,2.2,6.6,0,1.2,40", "Two bins of 240 litres"),
    "bin_large": ("pose=lift bins=large tail=slant bin_look=blue @cam=12.4,-4.2,2.2,6.6,0,1.2,40", "One bin of 1,100 litres on the two arms, against the bin stop"),
    "tipped": ("pose=tipped @cam=16.5,6.5,3.6,5.2,0,1.9,38", "Tail up: the push plate has pushed everything out"),
    "length_5": ("design=truck_town axles=4x2 length=5.0 broad=narrow tall=low @side", "Two axles, 5.0 m, low and narrow"),
    "length_7": (f"{SIX} @side", "Three axles, 7.0 m: the usual one"),
    "length_8": ("axles=8x2 length=8.0 tall=high @side", "Four axles, 8.0 m, high"),
    "grey_rear": ("!grey @rear", "Grey, rear"),
    "grey_front": ("!grey @front", "Grey, front"),
    "grey_normal": ("!grey @rear level=near", "Grey, the lighter model for 5 m and further"),
    "o_ribs": (f"style=square {OPT}", "Sides with ribs"),
    "o_board": (f"style=square sign=yes {OPT}", "Ribs with a board for words"),
    "o_slant": (f"tail=slant {OPT}", "Tail slanting at the top"),
    "o_low": (f"tall=low broad=narrow {OPT}", "Low, 2.30 m wide"),
    "o_high": (f"tall=high {OPT}", "High"),
    "o_comb": ("lifter=comb @rear", "Lifter for small bins only"),
    "o_none": ("lifter=none eyes=both step_now=up @rear", "No lifter; camera and mirrors; footboards folded up"),
    "o_galv": ("lift_look=galv step_look=galv handles=steel @rear", "Lifter and footboards galvanised, handles of stainless steel"),
    "o_body": ("lift_look=body step_look=black handles=black @rear", "Lifter in the tail's colour, footboards and handles black"),
    "o_bare": ("stripes=no step=no eyes=none lights=none @rear", "No stripes, footboards, camera or lights"),
    "o_mirrors": ("eyes=mirrors lights=work @rear", "Mirrors on arms; work lights only"),
    "o_hoses": ("hoses=covered @cam=9.8,-4.2,2.8,5.4,-.5,1.9,40", "Hoses over the hinge under covers"),
    "o_door": ("doors=open tools=no @cam=4.6,4.8,2.0,1.4,.7,1.2,42", "Service door open, no broom and shovel"),
    "o_bins": ("pose=lift lifter=comb bin_look=black @cam=12.4,-4.2,2.2,6.6,0,1.2,40", "Black bins on the comb"),
    "o_new": ("used=new @rear", "Dirt of work: none"),
    "o_dirty": ("used=dirty @rear", "Dirt of work: much"),
    "m_short": ("mixer chute=short pose=work @rear", "Chute at work without a loose piece"),
    "m_long": ("mixer chute=long pose=work @rear", "Long chute, with two loose pieces"),
}
# the same in the app's own paint (tools/body_paint_sheet.py): what stands after the kind
PAINT = {f"r_{k}": (f"refuse axles=6x2 ready={k}{more}", c) for k, more, c in (
    ("white", "", "All white"), ("white_green", "", "White, frames and tail green"), ("orange", "", "All orange"), ("blue_white", "", "Blue cab, white container, blue tail"),
    ("green_cream", "", "Green, cream container"), ("red_white", " @rear", "White with a red tail"), ("yellow_grey", " @rear", "Yellow, grey frames"), ("grey_lime", " @rear", "Grey, lime tail"))}
PAINT |= {
    "r_name": ("refuse axles=6x2 ready=orange kit=Halmerick at=side,cab,flaps @side", "Your name or logo on the sides, the doors and the flaps behind the wheels"),
    "r_name_board": ("refuse axles=6x2 ready=white_green style=square sign=yes kit=Halmerick at=side @side", "With ribs: on the board"),
}
PAINT |= {f"d_{k}": (f"{MIXER} drum_look={k} scheme=cab c1=RAL_5010 c2=RAL_9010 second={s} @side", c) for k, s, c in (
    ("plain", "RAL_9010", "One colour"), ("halves", "RAL_5010", "Two colours"), ("wind", "RAL_5010", "A stripe that winds round"), ("bands", "RAL_3020", "Slanting bands"),
    ("ring", "RAL_3020", "Two rings"), ("fields", "RAL_2004", "Fields"), ("steel", "RAL_9010", "Bare steel"))}
PAINT |= {f"p_{k}": (f"{MIXER} ready={k}{v}", c) for k, v, c in (
    ("white_green", "", "White, a green stripe winds round"), ("yellow_black", "", "Yellow and black"), ("blue_white", " @rear", "Blue cab, drum half white, half blue"),
    ("red_grey", " @rear", "Red cab, light grey drum with red rings"), ("orange_grey", "", "Orange with grey fields"), ("grey_lime", "", "Dark grey, lime bands"),
    ("sand_brown", " @rear", "Sand and brown"), ("steel_blue", " @rear", "Blue, the drum bare steel"))}
PAINT |= {
    "l_drum": (f"{MIXER} ready=red_grey drum_look=plain kit=Halmerick at=drum,tank,flaps @side", "On the drum (it turns with it), the water tank and the flaps"),
    "l_rear": (f"{MIXER} ready=blue_white drum_look=plain kit=Halmerick at=drum,cab,flaps @rear", "The same from behind, on a drum in two colours"),
}
CAP = {"before_rear": "Before, rear corner", "before_front": "Before, front corner", "before_lift": "Before, lifting bins"} | {k: c for k, (_t, c) in {**PICTURES, **PAINT}.items()}
some = lambda s: [k for k in {**PICTURES, **PAINT} if k.startswith(s)]                                                 # noqa: E731
BLOCKS = [
    ("Refuse collector: before and after", "The first one (0883i) and the new one.", ["before_rear", "rear", "before_front", "front", "before_lift", "lift"]),
    ("Refuse collector from the side", "Three axles, 7.0 m. The tail hangs behind the frame, as on a real one.", ["side"]),
    ("Close by", "", ["tail_close", "comb_close", "hopper_close", "front_close"]),
    ("At work", "Slide wall, blade, bin lifter, its comb and arms, the tail, the push plate behind it, footboards and service door each move on their own, within their limits.",
     ["bins_small", "bin_large", "tipped"]),
    ("Lengths and heights", "", ["length_5", "length_7", "length_8"]),
    ("Grey", "Without colour one sees whether the shape is right.", ["grey_rear", "grey_front", "grey_normal"]),
    ("Its choices", "", some("o_")),
    ("Ready paints of the refuse collector", "Cab, container, frames and tail together. Every colour can be changed after that.", [k for k in some("r_") if "name" not in k]),
    ("Your name or logo on it", "", ["r_name", "r_name_board"]),
    ("Concrete mixer: drum looks", "You choose the look and both colours.", some("d_")),
    ("Concrete mixer: ready paints", "Cab, frame, drum and hopper together.", some("p_")),
    ("Concrete mixer: your name or logo", "Halmerick is a made-up name. Type yours, or take the logo of a brand kit.", ["l_drum", "l_rear"]),
    ("Concrete mixer: length of the chute", "", ["m_short", "m_long"]),
]
LINKS = [("FAUN Variopress", "https://www.faun.com/wordpress/wp-content/uploads/2025/02/FAUN-VARIOPRESS-EN-25-02.pdf"),
         ("FAUN Skylift (bin lifter)", "https://www.faun.com/wordpress/wp-content/uploads/2026/09/SKYLIFT-EN.pdf"),
         ("Zoeller 2600 (bin lifter)", "https://www.zoeller-kipper.de/wp-content/uploads/2023/11/Datenblatt-2600-EPSILON-GB.pdf")]
META = ("Pictures of a 3D model of a rear-loading refuse collector, before and after, at work, in all its choices, and of paint choices for a concrete mixer. One ticks what is good, writes "
        "remarks and copies one line for the chat.")


def text(name):
    own = PICTURES[name][0]
    base = MIXER + BASE[6:] + " " + own[6:] if own.startswith("mixer ") else f"{BASE} {own if 'axles=' in own else SIX + ' ' + own}"
    return f"{base.replace(' !colour', '') if '!grey' in own else base} as={name}"


def sizes():
    """What each height and width holds, from the model itself."""
    import bpy  # noqa: F401
    from types import SimpleNamespace
    from fresing_render.core.vehicles.bodies import refuse as R
    rows = ""
    for L in (5.0, 6.0, 7.0, 8.0):
        rows += f"<tr><td>{L:.1f} m</td>" + "".join(f"<td>{R.cubes(SimpleNamespace(length=L, tall=t, broad=b, tail="box")):.0f}</td>" for b in ("narrow", "wide") for t in ("low", "usual", "high")) + "</tr>"
    return ('<div class="wide"><table><tr><th>Body</th><th>2.30 m wide, low</th><th>usual</th><th>high</th><th>2.50 m wide, low</th><th>usual</th><th>high</th></tr>' + rows
            + "</table></div><p>What it holds, in m³, worked out from the model. Real ones hold 7 to 30 m³; 20 to 23 m³ on three axles is usual.</p>")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--only", default="")
    a.add_argument("--part", default="1/1", help="the k-th of n equal parts of the pictures")
    o = a.parse_args()
    if o.pictures:
        k, n = map(int, o.part.split("/"))
        todo = [q for q in [*PICTURES, *PAINT] if not o.only or q in o.only.split(",")][k - 1::n]
        small = lambda q: q[:2] in ("o_", "m_")                                                                        # noqa: E731
        for wide, names in (("1100", [q for q in todo if q in PICTURES and not small(q)]), ("760", [q for q in todo if q in PICTURES and small(q)])):
            if names:
                subprocess.check_call([sys.executable, str(B.ROOT / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", wide, "--samples", "20", "--jobs", str(o.jobs), *map(text, names)])
        names = [q for q in todo if q in PAINT]
        if names:
            subprocess.check_call([sys.executable, str(B.ROOT / "tools" / "body_paint_sheet.py"), "--out", str(OUT / "img"), "--width", "760", "--jobs", str(o.jobs), *(f"{PAINT[q][0]} as={q}" for q in names)])
        return 0
    B.write(OUT, "Refuse collector, and more choices on the mixer", META, "</p><p>The mixer itself you already found good: of it only what you asked for is here. The cab is not the final one (0883b).", BLOCKS, CAP, LINKS,
            {"Lengths and heights": sizes})
    gone = [n for _t, _a, names in BLOCKS for n in names if not (OUT / "img" / f"{n}.jpg").is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
