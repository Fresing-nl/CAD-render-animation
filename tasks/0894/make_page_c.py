"""The owner's page for the car transporter (task 0894c): the pictures (tools/truck_special_sheet.py) and tasks/0894_page/c/index.html.

    ~/venv/bin/python tasks/0894/make_page_c.py --pictures [--jobs 3] [--only 4,6]
    ~/venv/bin/python tasks/0894/make_page_c.py
"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
OUT = ROOT / "tasks" / "0894_page" / "c"
C, G = " !colour level=close", " !grey level=close"

# (id, title, what it is, [(picture text after "car_transporter", caption)])
PARTS = (
    ("full", "Full: five cars", "8.40 m body on a two-axle truck with a low cab. The app finds the places and the angles of the decks itself.",
     [("@front" + C, "front"), ("@rear" + C, "rear"), ("@front" + G, "grey, front"), ("@rear" + G, "grey, rear"), ("@side" + G, "grey, side"), ("@rear !grey level=near", "grey, rear, as drawn from further off")]),
    ("empty", "Empty and half full", "Empty, the pieces lie flat in the upper deck. Half: the upper deck is loaded first.",
     [("carries=none @front" + C, "empty"), ("carries=none @top" + C, "empty, from above: two punched tracks, open in the middle"), ("carries=none @rear" + G, "empty, grey"), ("carries=half @front" + C, "half: upper deck only")]),
    ("loading", "Loading", "The rear of the upper deck comes down on its arms, plates slide out between the pieces, the ramps are pulled out until even a low nose gets up.",
     [("pose=loading carries=half @rear" + C, "upper deck down, first car on it"), ("pose=loading carries=none @side" + G, "the same from the side, empty, grey"), ("pose=loading decks=one carries=none @rear" + C, "one deck, ramps out")]),
    ("lengths", "Three lengths, two to four axles", "5.00 to 9.40 m in steps of 5 cm. The lower deck steps over the wheels wherever they stand. Longer than about 8.40 m carries no more cars: the law's 12.00 m counts the load, and the wheels move back under the last car.",
     [("length=6.0 @side" + C, "6.00 m, two axles"), ("length=7.5 @side" + C, "7.50 m, two axles"), ("length=9.4 axles=6x2 @side" + C, "9.40 m, three axles"), ("length=9.0 axles=8x4 @side" + C, "9.00 m, four axles")]),
    ("cars", "Low cars and high cars", "What is on it, or car by car. Every car stays under 4.00 m and clear of the others; what does not fit is said.",
     [("load=low @side" + C, "sports cars"), ("load=offroad @side" + C, "off-road cars"), ("load=vans @side" + C, "small vans"), ("load=high_below @side" + C, "low above, high below"),
      ("load=small @side" + C, "small cars"), ("load=hatch @side" + C, "hatchbacks"), ("load=estate @side" + C, "estate cars"), ("load=electric @side" + C, "electric cars")]),
    ("close", "Close by", "Front post with its spindle and ladder · wheel strap, ratchet and chock · lever box and lifting arm · rear end.",
     [("@close=.3,1.2,1.6,3.0" + C, "front post, spindle, ladder"), ("@close=2.0,.9,.3,2.2" + C, "wheel strap and chock"), ("@close=6.3,1.2,.8,2.8" + C, "lever box, lifting arm and its ram"), ("carries=none @close=8.4,.5,-.1,2.6" + C, "rear lamps, tube the ramps hang on"),
      ("carries=none @close=3.0,1.0,2.2,2.6" + C, "upper deck: edge, punched track, ropes"), ("lift=scissor @close=6.0,1.2,1.2,3.4" + C, "scissors instead of an arm")]),
    ("choices", "The other choices", "Everything one can choose that is not shown above.",
     [("lift=scissor @rear" + C, "on scissors"), ("steel=painted @front" + C, "decks in the body's colour"), ("top=cover @front" + C, "curtains and a roof"), ("top=cover pose=loading carries=none @rear" + C, "covered, open at the rear for loading"),
      ("decks=one load=hatch @front" + C, "one deck"), ("over=no @front" + C, "no car over the cab"), ("look=covers @front" + C, "cars in their transport covers"), ("places=three @front" + C, "three cars asked for"), ("hitch=drawbar @rear" + C, "with a coupling for a trailer")]),
    ("real", "Real vehicles on it", "Its places are data: the app's own van stands on it here. Your own car takes its place by its size; the cars of 0836e3 follow when they are there.",
     [("length=6.5 decks=one +vans @front" + C, "the app's van"), ("length=6.5 decks=one +vans @rear" + C, "the app's van, rear")]),
)
WEAR = "Rubber marks where tyres turn, grease on the spindles."


def text(t):
    return f"car_transporter {t}"


def numbers() -> str:
    """How many of each kind find a place, by length (worked out now)."""
    import bpy                                                             # noqa: F401
    import truck_special_sheet as S
    from fresing_render.core.vehicles import car_decks as D, truck_frame as F
    from fresing_render.core.vehicles.bodies import car_transporter as T
    e = html.escape
    kinds = ("small", "hatch", "estate", "electric", "suv", "van", "sports")
    rows = ""
    for t, say in (("length=5.0", "5.00 m, 2 axles"), ("length=6.0", "6.00 m, 2 axles"), ("length=7.5", "7.50 m, 2 axles"), ("length=8.4", "8.40 m, 2 axles"), ("length=9.4 axles=6x2", "9.40 m, 3 axles")):
        v = F.FRAME.layout(S.spec(text(t))[0]).body_values()
        rows += f"<tr><th>{e(say)}</th>" + "".join(f"<td>{len(D.arrange(T.carrier(v), (D.CARS[k],) * 5).stands)}</td>" for k in kinds) + "</tr>"
    return '<div class="wide"><table><tr><th>Body</th>' + "".join(f"<th>{e(D.CARS[k].label)}</th>" for k in kinds) + f"</tr>{rows}</table></div>"


def refusals() -> str:
    import truck_special_sheet as S
    out = []
    for t in ("load=offroad places=four", "length=5.0 load=low places=three", "length=8.4 load=vans places=three"):
        try:
            S.spec(text(t))
        except ValueError as q:
            out.append(str(q))
    return "".join(f"<li>{html.escape(q)}.</li>" for q in dict.fromkeys(out))


def main():
    from truck_special_sheet import name_of
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--only", default="", help="numbers of the sections")
    o = a.parse_args()
    if o.pictures:
        todo = [text(t) for n, p in enumerate(PARTS, 1) if not o.only or str(n) in o.only.split(",") for t, _c in p[3]]
        return subprocess.call([sys.executable, str(ROOT / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", "900", "--samples", "20", "--jobs", str(o.jobs), *todo])
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    pic = lambda t, c: f'<figure><a href="img/{name_of(t)}"><img src="img/{name_of(t)}" width="900" height="504" loading="lazy" alt="{e(c)}"></a><figcaption>{e(c)}</figcaption></figure>'  # noqa: E731
    more = {"cars": f"<h3>How many find a place</h3><p>Of one kind each; mixed loads can be one more.</p>{numbers()}<h3>What it says when they do not fit</h3><ul>{refusals()}</ul>", "close": f"<p>{e(WEAR)}</p>"}
    each = ""
    for n, (i, title, about, shots) in enumerate(PARTS, 1):
        each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{i}"><h2>{n} · {e(title)}</h2></label><p>{e(about)}</p>{more.get(i, "")}<div class="six">{"".join(pic(text(t), c) for t, c in shots)}</div>'
                 f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    contents = " · ".join(f'<a href="#d{n}">{n} {e(p[1])}</a>' for n, p in enumerate(PARTS, 1))
    css = STYLE + "table{border-collapse:collapse;margin:0 0 14px;font-size:15px}td,th{text-align:left;padding:4px 18px 4px 0;border-bottom:1px solid var(--line)}.wide{overflow-x:auto}"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>The car transporter (0894c)</title><meta name="claude:search" content="Pictures of a car transporter truck made in 3D, to be approved part by part: full, empty, loading, three lengths, low and high cars, close-ups and choices. Each part has a tick box and a remark; a bar at the bottom copies the picks as one line."><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>The car transporter</h1><p>Made again from numbers and real pieces. Tick every part that is good, write a remark where it is not, '
        'then press Copy my picks and paste the line in the chat.</p><p>The cars are plain ones of our own, without a make. The cab and the chassis are other tasks\' work and not for your OK here.</p></div></header>'
        f'<section class="band"><div class="in"><p>{contents}</p></div></section><main class="band"><div class="in">{each}</div></main>'
        '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="What is missing? (optional)" aria-label="What is missing">'
        f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0894c"))}</script></body></html>\n', encoding="utf-8")
    gone = [t for p in PARTS for t, _c in p[3] if not (OUT / "img" / name_of(text(t))).is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
