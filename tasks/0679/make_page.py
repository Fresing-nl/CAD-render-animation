"""Task 0679: writes the pick page tasks/0679_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0679/make_page.py

Reads the report in tasks/0679-study-simulator-export.md (its sections become the page's text) and the pictures in
tasks/0679/img/. Page frame and Copy bar as 0589's page.
"""
from __future__ import annotations

import base64
import html
import os
import re

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.dirname(HERE)
PAGE = os.path.join(TASKS, "0679_page", "index.html")
REPORT = os.path.join(TASKS, "0679-study-simulator-export.md")

PICKS = [
    ("format", "The formats", [
        ("gltf", "glTF (.glb) + the machine file",
         "Every engine reads glTF; what no standard holds (functions, joints in Fresing's words, the PLC map, ids) sits "
         "in one small open JSON file beside it. Proven on the gantry."),
        ("gltf_usd", "glTF + the machine file, and also a USD file with UsdPhysics joints",
         "For a customer with NVIDIA Omniverse / Isaac Sim: the same joints as standard USD joints (proven, a small "
         "extra task)."),
        ("usd", "USD only (+ the machine file)", "The best joint standard, but Godot does not read USD at all."),
        ("wait", "Wait for glTF's own physics", "KHR_physics_rigid_bodies is still a draft today.")]),
    ("licence", "The machine file's licence", [
        ("mit", "MIT, in its own public repository",
         "Like the toolbox format: anyone may write a reader or a writer; schema, checker and samples public."),
        ("ccby_mit", "CC BY 4.0 for the text, MIT for the code", "As Khronos and the IDTA do for their spec texts."),
        ("closed", "Keep it closed for now", "Only Fresing's own player reads it.")]),
    ("engine", "The reference player", [
        ("godot", "Godot 4",
         "No fee, no seats, no royalty – own use or sold; opens a .glb at runtime, so one program plays every export; "
         "no articulation physics yet."),
        ("omniverse", "NVIDIA Omniverse / Isaac Sim",
         "Strongest physics and USD; every PC needs an RTX card (Isaac Sim: RTX 4080+); NVIDIA's terms for selling."),
        ("unity", "Unity", "Good machine physics (articulations); Unity Industry seats above USD 1 M revenue."),
        ("unreal", "Unreal Engine", "Big and heavy; 5 % royalty above USD 1 M per product when sold."),
        ("none", "No own player – only the files", "Customers bring their own engine.")]),
    ("first", "What the first build exports", [
        ("all_now", "Model with baked looks + joints + functions + part ids + the PLC map as 0589 has it",
         "Everything the app already knows."),
        ("more", "All that, plus cables baked per function and the sea as a description",
         "After study 0680's picks."),
        ("min", "Only the model and the joints", "Functions and the PLC map later.")]),
    ("where", "Where the exporter lives", [
        ("app", "In the app: a Make output \u201cSimulator package\u201d",
         "A folder or zip with model.glb, machine.json and the licence sentence; the joints, functions and bakes only "
         "exist inside a project."),
        ("tool", "A separate command-line tool beside the app",
         "Opens a saved project in a background Blender; good for batch use, nothing to click.")]),
    ("repeat", "Repeated parts (bolts, brackets)", [
        ("own_node", "Every part its own node",
         "Every part keeps its id (25k ship: 34 instead of 20 MB); the player merges what never moves when it loads."),
        ("instanced", "GPU instancing with an id list per instanced node",
         "Smaller file, but needs a Fresing-only field: plain instancing keeps only 5,565 of 23,841 ids.")]),
]

ORDER = ["In short", "Choices for the owner", "6. The prototype", "1. The formats", "2. What Blender 5.2.3",
         "3. The machine file", "4. The engines", "5. Size and speed", "7. Looks and the assets rules",
         "Proposed tasks", "For the lead"]

PICTURES = {
    "6. The prototype": [
        (("function_0.png", "function_100.png"),
         "The function \u201cPick and index\u201d at 0 % and at 100 %, set from the machine file and drawn from "
         "model.glb by the stand-in player (software picture, no Blender). The white disc is a look lost in "
         "Blender's plain export."),
        (("opc_step2.png", "opc_step5.png"),
         "The same player following 0589's OPC UA test server, reading only: step 2 (over the pick place, down) "
         "and step 5 (across, down, the carousel one pocket on).")],
}


def sections():
    text = open(REPORT, encoding="utf-8").read()
    text = text[text.index("## Report"):]
    out = {}
    for part in re.split(r"^### ", text, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        out[title.strip()] = body
    return out


def img(name):
    p = os.path.join(HERE, "img", name)
    return "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode() if os.path.exists(p) else ""


def md(body):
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
    for want in ORDER:
        title = next(t for t in s if t.startswith(want))
        short = re.sub(r"\s*\(.*$", "", title).replace("`", "")
        if want == "Choices for the owner":
            picks = "".join(choice(i + 1, k, t, o) for i, (k, t, o) in enumerate(PICKS))
            body.append(f"<h2 id='picks'>Your picks</h2><p class='note'>★ = recommended. The bar at the bottom copies "
                        f"your picks as one line to paste into the lead chat.</p>{picks}")
            continue
        b = md(s[title])
        for names, cap in PICTURES.get(want, []):
            pics = "".join(f'<img src="{img(n)}" alt="{html.escape(cap)}">' for n in names if img(n))
            b += f'<figure class="pair">{pics}<figcaption>{html.escape(cap)}</figcaption></figure>'
        body.append(f'<h2 id="{re.sub(r"[^a-z]+", "-", short.lower()).strip("-")}">{html.escape(short)}</h2>{b}')
    page = TEMPLATE.replace("%%BODY%%", "\n".join(body))
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    open(PAGE, "w", encoding="utf-8").write(page)
    print(PAGE, os.path.getsize(PAGE) // 1024, "KB")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0679 – One standard export for operator simulators</title>
<meta name="claude:search" content="A study pick page: how a 3D render app for STEP machines can export a machine – model, joints, functions and its PLC tag map – as an open glTF file plus a small machine file that a game engine reads to become an operator simulator; formats and engines compared, a prototype that moves the test gantry from the file and from an OPC UA test server, with radio-button choices and a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: one open file for the model, one small file for what the machine does, a player that reads both
   COLOUR and TYPE: white page, dark text, an amber star, a green copy bar; system sans
   LAYOUT: one column up to 1060 px; tables scroll sideways on a phone */
:root{color-scheme:light}
html,body{background:#fff;color:#1c2430}
*{box-sizing:border-box;min-width:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1060px;margin:0 auto;padding:24px 24px 150px;line-height:1.5;overflow-x:clip}
h1{font-size:30px;line-height:1.1;margin:0 0 6px}h2{margin-top:36px;font-size:21px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
h3{font-size:17px}.lead,.note{color:#3d4757}
img{max-width:100%;height:auto;display:block;border-radius:4px}figure.pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}figure.pair figcaption{grid-column:1/-1}@media (max-width:700px){figure.pair{grid-template-columns:1fr}}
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
<h1>0679 – One standard export for operator simulators</h1>
<p class="lead">How everything Fresing Render knows about a machine – its parts and looks, its joints and limits, its
functions (lead motions) and its PLC tag map – can leave the app as one open export that a game engine reads to become an
operator simulator. Measured on the test gantry, the stress model and the 25k ship; a prototype moves the gantry from the
file and from an OPC UA test server. ★ = recommended; the bar at the bottom copies your picks.</p>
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
  return "0679 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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
