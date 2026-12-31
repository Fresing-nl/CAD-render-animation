"""Regenerate the two presentations and the motion samples from the model."""

import json
import re
import sys
from pathlib import Path

import bpy  # noqa: F401

HERE = Path(__file__).resolve().parent
TASKS = HERE.parents[1]
sys.path.insert(0, str(TASKS.parent))

from fresing_render.core.boats.backhoe import Plan
from fresing_render.core.boats.backhoe_scow import Scow

INTRO = [
    ("Meant to reach", "Show a backhoe dredger that can dig, load a barge and move to the next cut on three legs."),
    (
        "Reached",
        "ONE of the three work ships here, the backhoe in three sizes. Follow a 34-second scoop and a six-minute step in either direction.",
    ),
    (
        "Not part of it",
        "The other two ships and the menus (0890g) are separate. These views leave out disturbed water, hull trim and folding the longest legs for transport.",
    ),
    ("Next", "After your OK the lead can put this ship in line. The first thing to check is the shape and reach of the arm."),
]

GROUPS = [
    (
        "The 48 m pontoon",
        [
            ("bow", "Two guides at the bow and a walking guide aft", 5),
            ("side", "With the bucket clear of the water", 16),
            ("aft", "The receiving hold runs along the port side", 21),
            ("deck", "At eye height on the starboard walk", 116),
            ("grey", "Below the waterline with all three legs down", 3),
            ("dusk", "The barge and working deck at dusk", 8),
        ],
    ),
    (
        "Three metres away",
        [
            ("drive", "Pinned end of the horizontal walking ram", 24),
            ("walk", "The aft guide and its moving service lines", 23),
            ("scale", "Front guide, scales and climbing locks", 3),
            ("hinge", "Heel fork and lifting rams", 0),
            ("elbow", "Pipe runs and flexible loops over the elbow", 3),
            ("bucket", "Bucket cheeks and teeth seen from below", 4),
            ("cab", "Raised cab beside the boom", 0),
            ("bridge", "Inside the wheelhouse facing the survey desk", 8),
            ("winch", "Mooring winch on the receiving side", 28),
            ("lines", "Crossed springs between the hulls", 116),
        ],
    ),
    (
        "Other sizes and work positions",
        [
            ("small", "35.87 m · drawing in along the bottom", 5),
            ("large", "72 m · turning the bucket out over the hold", 8),
            ("tip", "The large bucket discharges into an open barge", 4),
            ("furrow", "48 m · the first three seconds of the cut with the water hidden", 4),
            ("step", "48 m · stepping astern with the barge clear", 24),
        ],
    ),
]


def samples(mode):
    rows = []
    for i in range(341 if mode == "dig" else 361):
        p = Plan(48, 16.8, 1.55, mode, i / 10 if mode == "dig" else 0, i if mode != "dig" else 0, 35)
        pins = [p.point(key) for key in ("heel", "elbow", "wrist", "tooth")]
        s = Scow(p)
        row = [p.advance, p.ease_down, p.carrier, p.legs[0][2], p.legs[2][2], p.retained, p.landed, s.draught, *(c for pt in pins for c in pt)]
        rows.append([round(float(c), 4) for c in row])
    return rows


def main():
    source = (TASKS / "1024/h/REF.md").read_text(encoding="utf-8")
    photos = dict(re.findall(r"\[P(\d+)\]\((https://commons[^)]+)\)", source))
    markdown = ["# 0890e4 · Backhoe dredger", ""]
    html = [
        """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Backhoe dredger · 0890e4</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1180px;padding:4vw;background:#f6f5f0;color:#142e37;font:17px/1.5 system-ui,sans-serif}
h1,h2{letter-spacing:-.035em;line-height:1.12}h1{font-size:clamp(34px,6vw,68px);margin:.2em 0 .5em}h2{font-size:1.7em;margin:1.5em 0 .7em}
header{max-width:880px}header p{margin:.5em 0}b,small,a{color:#006668}small{font-weight:bold;letter-spacing:.13em}
img,canvas{display:block;width:100%;height:auto}figure{margin:0 0 1.4em;background:white;break-inside:avoid}
figcaption{padding:12px 16px}a{display:block;font-size:.88em}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,385px),1fr));gap:18px}
article:first-of-type figure:first-child{grid-column:1/-1}
section{margin:1em 0;padding:16px;background:#102e39;color:#fff}section p{margin:.45em 0}
input{width:100%;accent-color:#ffc156;min-height:32px}button,select{background:#ffbf56;border:0;border-radius:4px;padding:.5em .9em;font:inherit;color:#102e39;cursor:pointer}
output{font-variant-numeric:tabular-nums}label{display:block}footer{margin:2em 0;padding:1.5em 0;border-top:2px solid #006668}
</style></head><body><header><small>0890e4　/　OFFSHORE WORK</small><h1>Backhoe dredger</h1>"""
    ]
    for label, sentence in INTRO:
        markdown += [f"**{label}**　{sentence}", ""]
        html.append(f"<p><b>{label}</b>　{sentence}</p>")
    html.append("""</header><h2>Follow the cut</h2>
<p>Side and plan views of the 48 m ship, sampled from the same pin positions as the model. Drag either slider. The hatched bed stays still as the pontoon travels.</p>
<section><canvas id="cut" width="1040" height="768" aria-label="Bucket and receiving hold"></canvas>
<label for="scoop">Scoop　<output id="scoopValue"></output></label><input id="scoop" type="range" min="0" max="340" value="120">
<button type="button" id="scoopPlay">Play scoop</button></section>
<section><canvas id="travel" width="1040" height="350" aria-label="Support transfer and walking carriage"></canvas>
<label for="step">Step　<output id="stepValue"></output></label><input id="step" type="range" min="0" max="360" value="165">
<button type="button" id="stepPlay">Play at 12×</button>
<select aria-label="Travel direction" id="direction"><option value="astern">← Astern</option><option value="ahead">Bow first →</option></select></section>""")
    markdown += ["[Open the HTML source](index.html) · To try both sliders, open index.html from a local copy of this folder.", ""]
    for title, views in GROUPS:
        html.append(f"<h2>{title}</h2><article>")
        markdown += [f"## {title}", ""]
        for key, text, ref in views:
            url = photos[str(ref)]
            html.append(
                f'<figure><a href="{key}.jpg"><img src="{key}.jpg" alt="{text}"></a><figcaption>{text}<a href="{url}">Compare with photograph P{ref} ↗</a></figcaption></figure>'
            )
            markdown += [f"![{text}]({key}.jpg)", f"{text} · [Compare with photograph P{ref}]({url})", ""]
        html.append("</article>")
    note = "The three sizes use a sliding rear leg. Real machines also use a tilting leg or wires. The section follows the turning arm. The line in the wheelhouse shows the same tooth position. The sea in the pictures is for scale."
    html.append(f'<footer>{note}</footer><script src="poses.js"></script><script src="player.js"></script></body></html>')
    markdown += [note]
    (HERE / "README.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    (HERE / "index.html").write_text("\n".join(html) + "\n", encoding="utf-8")
    data = {mode: samples(mode) for mode in ("dig", "ahead", "astern")}
    (HERE / "poses.js").write_text("const poses = " + json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
