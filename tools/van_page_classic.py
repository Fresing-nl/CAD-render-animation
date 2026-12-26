"""The page on which the owner looks at the classic van (task 0887i): its pictures, the glass table, links to the real ones.

    ~/venv/bin/python tools/van_page_classic.py tasks/0887_page/i --draw            (every picture anew, two programs at a time: about 25 minutes on 4 cores)
    ~/venv/bin/python tools/van_page_classic.py tasks/0887_page/i --draw corner_split,grey   (only these)
    ~/venv/bin/python tools/van_measure_classic.py tasks/0887_page/i/classic_measures.json
    ~/venv/bin/python tools/van_page_classic.py tasks/0887_page/i                   (the page)

No picture of a real vehicle is on it, only links."""
from __future__ import annotations

import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.van_page import e, number, page, pictures  # noqa: E402

BUS, LATE = "glazed", "glazed van_face=curved"
RED, GREEN, BLUE, ORANGE, WHITE = "RAL 3013", "RAL 6021", "RAL 5024", "RAL 2001", "RAL 9010"
NEAR_LAMP, NEAR_LID = "2.7,1.75,1.05 .72,.40,.78 45 .7", "-5.4,1.2,1.05 -3.2,0,.75 50 .7"
# name: (what it is, colour, colour above the line, shot or camera, more words for van_sheet)
DRAW = {
    "corner_split": (BUS, RED, WHITE, "corner"), "corner_curved": (LATE, GREEN, WHITE, "corner"), "front_split": (BUS, RED, WHITE, "front"), "front_curved": (LATE, GREEN, WHITE, "front"),
    "side_split": (BUS, RED, WHITE, "side"), "side_curved": (LATE, GREEN, WHITE, "side"), "rear_split": (BUS, RED, WHITE, "rear"), "rear_curved": (LATE, GREEN, WHITE, "rear"),
    "camper": (LATE + " roof=extra_high van_awning=out van_curtains=orange", ORANGE, WHITE, "6.6,-6.2,2.3 -1.0,-.9,1.35 40 .66"), "camper_down": (BUS + " roof=medium van_curtains=cream", BLUE, WHITE, "corner"),
    "sky": (BUS + " van_sky=windows rim=whitewall van_age=restored", RED, WHITE, "corner"), "closed": ("closed", "RAL 7035", "", "corner"), "closed_curved": ("closed van_face=curved", BLUE, "", "corner"), "crew": ("crew", GREEN, WHITE, "corner"),
    "pickup": ("chassis van_face=curved", "RAL 5009", "", "corner"), "pickup_crew": ("chassis_crew", "RAL 6011", "", "corner"), "pickup_canvas": ("chassis body_tilt=canvas", "RAL 7035", "", "rear"),
    "grey_split": (BUS, "", "", "corner", "--grey"), "grey_curved": (LATE, "", "", "corner", "--grey"), "grey_split_rear": (BUS, "", "", "rear", "--grey"), "grey_curved_rear": (LATE, "", "", "rear", "--grey"),
    "lamp_split": (BUS, RED, WHITE, NEAR_LAMP), "lamp_curved": (LATE, GREEN, WHITE, NEAR_LAMP), "lid_split": (BUS, RED, WHITE, NEAR_LID), "lid_curved": (LATE, GREEN, WHITE, NEAR_LID),
    "door_split": (BUS, RED, WHITE, "door"), "wheel": (LATE, GREEN, WHITE, "wheel"),
    "restored": (BUS + " van_age=restored", BLUE, WHITE, "corner"), "kept": (BUS + " van_age=kept", BLUE, WHITE, "corner"), "faded": (BUS + " van_age=faded", BLUE, WHITE, "corner"), "rusty": (BUS + " van_age=rusty", BLUE, WHITE, "corner"),
    "parts_split": (BUS + " bumper=classic_guards bumper_guard=bar headlamps=classic_yellow mirrors=classic_round rim=whitewall", BLUE, WHITE, "corner"),
    "parts_curved": (LATE + " bumper=classic_chrome headlamps=classic_led grille=classic_bars mirrors=classic_round rim=slots", ORANGE, WHITE, "corner"), "parts_spare": ("glazed van_face=curved badge=classic_spare bumper=classic_guards", GREEN, WHITE, "front"),
    "dusk": (BUS, RED, WHITE, "corner", "--dusk"), "dusk_rear": (LATE, GREEN, WHITE, "rear", "--dusk"),
    "levels": (BUS, RED, WHITE, "4.6,-9.2,2.1 -1.0,2.2,.7 38 .5", f"--row={BUS}:close,{BUS}:near,{BUS}:light,{BUS}:distant", "--apart=2.6")}


def draw(folder, only=()):
    """The pictures into ``folder/img``; a made van is kept for the next picture of it."""
    keep = tempfile.mkdtemp()

    def one(name):
        size, colour, second, shot, *more = DRAW[name]
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "van_sheet.py"), "classic", "--size", size, "--colour", colour, "--second", second, *(["--cam", shot] if " " in shot else ["--shots", shot]),
                            "--width", "1200", "--samples", "24", "--level", "close", "--keep", keep, "--out", d, *more], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            got, = [f for f in os.listdir(d) if f.endswith((".jpg", ".png"))]
            subprocess.run(["convert", os.path.join(d, got), "-quality", "86", os.path.join(folder, "img", name + ".jpg")], check=True)
        print(name, flush=True)
    os.makedirs(os.path.join(folder, "img"), exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        list(pool.map(one, only or DRAW))


def table(rows):
    body = "".join(f'<tr><td>{e(w)}</td><td class="n">{number(r, u)}</td><td class="n">{number(o, u)}</td><td class="n">{d:+.1f}{"°" if u == "°" else ""}</td></tr>' for w, r, o, d, u in rows)
    return f'<table><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th></tr></thead><tbody>{body}</tbody></table>'


COMMONS = "https://commons.wikimedia.org/wiki/"
LINKS = json.load(open(os.path.join(ROOT, "tasks", "0887_page", "i", "links.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "tasks", "0887_page", "i", "links.json")) else []


def classic(folder):
    with open(os.path.join(folder, "classic_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": pictures(folder, names, cols)                                             # noqa: E731
    worst = lambda k: max(abs(r[3]) for r in m[k] if r[4] == "mm" and "maker's" not in r[0])                  # noqa: E731
    out = [
        ("faces", "The two faces", "Left the early one, with its windscreen in two halves (until 1967). Right the later one, with one curved windscreen (until 1979).",
         pic([("corner_split", "Early: front corner"), ("corner_curved", "Later: front corner"), ("front_split", "Early: front"), ("front_curved", "Later: front"), ("side_split", "Early: side"), ("side_curved", "Later: side"),
              ("rear_split", "Early: rear corner"), ("rear_curved", "Later: rear corner")])),
        ("camper", "Camper", "", pic([("camper", "Lifting roof up, awning out, curtains"), ("camper_down", "The same roof, down")])),
        ("bodies", "The other bodies", "Closed van, bus and crew van come with either face, and so do the pick-ups.",
         pic([("sky", "Bus with small roof windows, white-wall tyres"), ("closed", "Closed van"), ("closed_curved", "Closed van, later face"), ("crew", "Crew van"), ("pickup", "Pick-up"), ("pickup_crew", "Pick-up with crew cab"), ("pickup_canvas", "Pick-up with canvas")])),
        ("near", "Close", "Badge, lamp rings and dividing line are our own.", pic([("lamp_split", "Early: lamp, line, bumper"), ("lamp_curved", "Later: lamp and grille"), ("lid_split", "Early: engine lid"), ("lid_curved", "Later: engine lid with its pressed arch"),
                                                                       ("door_split", "Windows in their rubber"), ("wheel", "Wheel and arch")])),
        ("grey", "The grey picture", "One grey, a low sun: only the shape speaks.", pic([("grey_split", "Early: front corner"), ("grey_curved", "Later: front corner"), ("grey_split_rear", "Early: rear corner"), ("grey_curved_rear", "Later: rear corner")])),
        ("age", "Paint and condition", "Every colour can be restored, well kept, faded or rusty; one colour or two along the dividing line.", pic([("restored", "Restored"), ("kept", "Well kept"), ("faded", "Faded"), ("rusty", "Rusty")])),
        ("parts", "Parts to change", "Bumpers, headlamps, grille, mirrors, badge and wheels.", pic([("parts_split", "Bumper with a rail, yellow lamps, round mirrors, white-wall tyres"), ("parts_curved", "Chromed bumper, modern lamps, bars in the grille, silver wheels"),
                                                                                       ("parts_spare", "Spare wheel on the nose, bumper with posts")])),
        ("dusk", "At dusk, lamps on", "", pic([("dusk", "Front"), ("dusk_rear", "Rear")])),
        ("levels", "Near and far", "", pic([("levels", "Close-up, Normal, Traffic, and the shape for further away")], "one")),
        ("table", "The glass, measured", f"The real numbers were worked out from thirteen photos of real vans together; that is good to 10 – 20 mm. Length, width and height are the maker's. Asked: within 30 mm, and within 2° for a slope. "
         f"Largest difference of a pane: {worst('split'):.0f} mm early, {worst('curved'):.0f} mm later.",
         "<h3>Early, windscreen in two halves</h3>" + table(m["split"]) + "<h3>Later, one curved windscreen</h3>" + table(m["curved"]))]
    intro = ("<p>Drawn after the Volkswagen bus of 1950 to 1979, with both its faces. The square one (1979 to 1992) can come later as a third face.</p>"
             "<p>Does it look right to you? Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    return page("The classic van", intro, out, [(t, u, "") for t, u in LINKS], "0887i")


def main(argv=None):
    a = argv or sys.argv[1:]
    if "--draw" in a:
        draw(a[0], [q for q in "".join(a[a.index("--draw") + 1:]).split(",") if q])
        return 0
    with open(os.path.join(a[0], "index.html"), "w", encoding="utf-8") as f:
        f.write(classic(a[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
