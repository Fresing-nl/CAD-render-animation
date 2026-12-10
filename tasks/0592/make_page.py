"""Task 0592: writes the pick page tasks/0592_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0592/make_page.py

Reads the report in tasks/0592-study-conveyors.md (its ### sections become the page's text) and the pictures in
tasks/0592/img/.
"""
from __future__ import annotations

import base64
import html
import os
import re

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.dirname(HERE)
PAGE = os.path.join(TASKS, "0592_page", "index.html")
REPORT = os.path.join(TASKS, "0592-study-conveyors.md")

PICKS = [
    ("way", "How the products move", [
        ("logic", "The app's own conveyor logic, products drawn by Geometry Nodes",
         "Exact, the same every time, no carton ever in another; ~0.3 ms a frame for 200 cartons, ~0.6 ms for 1,350 on "
         "screen; works in renders, the queue and with scripts off. Measured on the test line."),
        ("physics", "Blender's rigid-body physics",
         "Real contact (cartons push each other), but measured: 199 of 200 cartons tipped at the stopper or the gate, a "
         "different result with other settings, 5–8 ms a frame, and it still needs the logic for when things open and close."),
        ("both", "The logic, plus physics only for drops later",
         "The logic for everything on the conveyors; a short physics 'settle' where products fall into a bin or onto a "
         "pile – a later, small extra.")]),
    ("first", "What to build first", [
        ("line", "The whole test line: belts, rollers, curves, stopper, 90° transfer, a simple pick-and-place",
         "Products from a part of the STEP or a box of a size; about 5 tasks, two of them side by side "
         "(K0 – K4, ~8–10 worker-days)."),
        ("straight", "Only straight belts and rollers with stoppers first",
         "K0 – K2 in a smaller form; curves, transfers and the gripper later."),
        ("wait", "Wait for the automation company's answers", "Ask them which conveyors and products their machines have.")]),
    ("drive", "Who moves the stopper, the transfer and the gripper", [
        ("flow", "The flow: the logic keys their joints at the right moments",
         "The stopper drops when the next place is free, the gripper goes when a product is there – the user sets "
         "only rules and speeds."),
        ("anim", "The animation: the user animates them, the products only follow",
         "More work for the user; products may then stand in each other if the timing is off."),
        ("each", "Selectable per station", "Both ways; more to build and to test.")]),
    ("robot", "Pick-and-place by robot arms", [
        ("shared", "One shared 'take / give' rule with the robot study 0591",
         "A robot's program says when it takes and gives a product; the conveyor logic hands it over. One rule for "
         "grippers, robots and later the PLC."),
        ("own", "Only the conveyor's own simple gripper", "Robots later, separately.")]),
    ("web", "Products on the 3D web page", [
        ("yes", "Yes, as thinned key tracks like today's moving parts",
         "Estimate: about 2 MB before compression for the test line's 200 cartons over 6.7 minutes (a 30 s loop ~150 kB); a task of its own (K5)."),
        ("no", "No, only in pictures and videos", "Nothing to build for the page.")]),
]

ORDER = ["In short", "What exists in the app today", "The ways compared", "The prototype (branch only; `tasks/0592/proto/`)",
         "Set-up by the user", "Taking and giving back (grippers, robots)", "Proposed tasks", "For the lead"]

FIGS = {
    "The prototype": [
        ("line_2560.png", "image/png", "The invented test line at second 63 (2560 px, Cycles Draft on the processor, the "
         "app's studio light): belt → 90° transfer (a carton lifted, moving sideways) → roller conveyor with the "
         "stopper (yellow pin) and the queue behind it → the gripper carrying a carton → the outfeed with its curve "
         "into the bin. All cartons are Geometry Nodes instances of the CAD carton."),
        ("crop_100.png", "image/png", "A 100 % crop of the close view (same moment): the transfer strips up under the "
         "carton, the carton keeps its turn going sideways; the queue at the stopper 10 mm apart."),
        ("clip.gif", "image/gif", "8 seconds of the flow (frames 1500–1700, tiny Draft size, 16 samples)."),
    ],
}


def sections():
    text = open(REPORT, encoding="utf-8").read()
    text = text[text.index("## Report"):]
    out = {}
    for part in re.split(r"^### ", text, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        out[title.strip()] = body
    return out


def img(name, mime):
    p = os.path.join(HERE, "img", name)
    if not os.path.exists(p):
        return ""
    return f"data:{mime};base64," + base64.b64encode(open(p, "rb").read()).decode()


def md(body):
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)                 # pictures go in by hand
    return markdown.markdown(body, extensions=["tables"])


def choice(n, key, title, opts):
    h = f'<div class="choice"><h3>{n} · {html.escape(title)}</h3>'
    for i, (val, label, text) in enumerate(opts):
        star = '<span class="star">★</span> ' if i == 0 else ""
        chk = " checked" if i == 0 else ""
        h += (f'<div class="opt"><label><input type="radio" name="{key}" value="{val}"{chk}> {star}'
              f"{html.escape(label)}</label><p>{html.escape(text)}</p></div>")
    return h + "</div>"


def main():
    s = sections()
    body = []
    for title in ORDER:
        b = md(s[title])
        short = re.sub(r"\s*\(.*$", "", title).replace("`", "")
        for name, mime, cap in FIGS.get(short, []):
            src = img(name, mime)
            if src:
                cls = ' class="clip"' if name.endswith(".gif") else ""
                b += (f'<figure><img{cls} src="{src}" alt="{html.escape(cap)}"><figcaption>{html.escape(cap)}'
                      f"</figcaption></figure>")
        body.append(f'<h2 id="{re.sub(r"[^a-z]+", "-", short.lower()).strip("-")}">{html.escape(short)}</h2>{b}')
        if title == "In short":
            picks = "".join(choice(i + 1, k, t, o) for i, (k, t, o) in enumerate(PICKS))
            body.append(f"<h2>Your picks</h2><p class='note'>★ = recommended. The bar at the bottom copies your picks "
                        f"as one line to paste into the lead chat.</p>{picks}")
    page = TEMPLATE.replace("%%BODY%%", "\n".join(body))
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    open(PAGE, "w", encoding="utf-8").write(page)
    print(PAGE, os.path.getsize(PAGE) // 1024, "KB")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0592 – Conveyors and product flow</title>
<meta name="claude:search" content="A study pick page: how a 3D render app for STEP machine models could show products travelling through a machine – belts, roller conveyors, a stopper, a 90° transfer, pick-and-place – with an own conveyor logic drawn by Geometry Nodes compared with keyed objects and Blender's rigid-body physics (prototype numbers, pictures), with radio-button choices and a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: cartons flowing through an invented line, and what it costs to show them
   COLOUR and TYPE: white page, dark text, an amber star, a green copy bar; system sans
   LAYOUT: one column up to 1060 px; tables scroll sideways on a phone */
:root{color-scheme:light}
html,body{background:#fff;color:#1c2430}
*{box-sizing:border-box;min-width:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1060px;margin:0 auto;padding:24px 24px 150px;line-height:1.5;overflow-x:clip}
h1{font-size:30px;line-height:1.1;margin:0 0 6px}h2{margin-top:36px;font-size:21px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
h3{font-size:17px}.lead,.note{color:#3d4757}
img{max-width:100%;height:auto;display:block;border-radius:4px}img.clip{width:640px}
figure{margin:12px 0}figcaption{font-size:13px;color:#4a5566;margin:4px 0 12px}
table{border-collapse:collapse;font-size:13.5px;display:block;overflow-x:auto;margin:10px 0}
th,td{border:1px solid #d6dbe4;padding:5px 7px;vertical-align:top;text-align:left}th{background:#f2f4f8}
code{background:#f2f4f8;padding:0 3px;border-radius:3px;font-size:92%}
.choice{border:1px solid #d6dbe4;border-radius:6px;padding:12px 16px;margin:14px 0}
.choice h3{margin:0 0 6px}.opt{margin:8px 0 8px 4px}.opt label{font-weight:600;cursor:pointer}
.opt p{margin:2px 0 0 26px;font-size:14px;color:#3d4757}.star{color:#b06f00}
input[type=radio]{width:18px;height:18px;vertical-align:-3px}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1f3a2a;color:#e8f3ea;padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#bar code{background:#2c4d39;color:#fff;flex:1 1 380px;padding:6px 8px;font-size:13px}
#bar input{flex:0 1 220px;padding:6px;border-radius:3px;border:0;font:inherit}
#bar button{background:#6cbf6c;color:#10240f;border:0;border-radius:3px;padding:7px 16px;font:inherit;font-weight:700;cursor:pointer;min-height:36px}
@media (max-width:700px){body{padding:14px 12px 200px}h1{font-size:25px}}
</style>
</head>
<body>
<h1>0592 – Conveyors and product flow</h1>
<p class="lead">Products (cartons, bottles, workpieces on pallets) travelling through a machine in Fresing Render: on belts
and rollers, round curves, over a 90° transfer, held by a stopper, picked and placed by a gripper. What exists, four
ways compared, and a working prototype on an invented test line with 200 cartons. ★ = recommended; the bar at the
bottom copies your picks.</p>
%%BODY%%
<div id="bar"><code id="out"></code><input id="note" placeholder="note (optional)" aria-label="note"><button id="copy">Copy</button><span id="copied"></span></div>
<script>
{
const $ = id => document.getElementById(id);
function line(){
  const parts=[];
  document.querySelectorAll(".choice").forEach((ch,i)=>{
    const r=ch.querySelector("input[type=radio]:checked"); if (r) parts.push(`${i+1} ${r.value}`);
  });
  const n=$("note").value.trim();
  return "0592 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
}
function upd(){ $("out").textContent=line(); }
document.querySelectorAll(".choice input").forEach(i=>i.addEventListener("change",upd));
$("note").addEventListener("input",upd);
$("copy").addEventListener("click",async()=>{
  const t=line();
  try{ await navigator.clipboard.writeText(t); $("copied").textContent="Copied"; }
  catch(err){ const r=document.createRange(); r.selectNodeContents($("out")); const s=getSelection(); s.removeAllRanges(); s.addRange(r); $("copied").textContent="Selected – press Ctrl+C"; }
});
upd();
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
