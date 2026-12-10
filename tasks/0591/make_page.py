"""Task 0591: writes the pick page tasks/0591_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0591/make_page.py

Reads the report in tasks/0591-study-robots.md (its sections become the page's text) and the pictures in
tasks/0591/img/.
"""
from __future__ import annotations

import base64
import html
import os
import re

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.dirname(HERE)
PAGE = os.path.join(TASKS, "0591_page", "index.html")
REPORT = os.path.join(TASKS, "0591-study-robots.md")

PICKS = [
    ("first", "What to build first?", [
        ("program", "The robot core, set-up, the KRL reader and the “Run robot program” step (then the gripper)",
         "A customer's robot moves from its own program: R0, then R1 · R3a · R4a side by side, then R4b and R5."),
        ("pose", "Only posing: joints + dragging the tool point, no programs", "R0, R1, R2 – three tasks."),
        ("wait", "Wait for the company's answers", "Send the questions first.")]),
    ("lang", "Which robot language first?", [
        ("ask_krl", "Ask the company; until they answer, KUKA KRL first, then ABB RAPID",
         "One reader per language; each writes the same move list, so the order can change later."),
        ("all", "All four together (KRL, RAPID, FANUC .LS, URScript)", "Four readers side by side; UR also needs its own kinematics."),
        ("theirs", "Only what the company uses", "Nothing before their answer.")]),
    ("timing", "The film's timing", [
        ("estimate_stretch", "An estimate from the program, plus a field for the real cycle time; a joint-log replay later",
         "The path is right by construction; the time is an estimate unless the user types the real one."),
        ("estimate", "The estimate only", "Simplest; the cycle time may be noticeably off."),
        ("real", "Only real times (joint logs from a virtual controller or the robot)", "Exact, but needs the maker's tools or the robot.")]),
    ("models", "Robot models", [
        ("own", "Users bring their own (the cell STEP or the maker's download); the app ships only the invented test robot",
         "No licence question for the app; the makers' terms could not be read from here."),
        ("ros", "Ship ROS-Industrial meshes (BSD / Apache-2.0, simple looks)", "Licences verified on GitHub; plain meshes, not STEP."),
        ("makers", "Ship makers' STEP models", "Their terms are unread – not recommended until checked.")]),
    ("drag", "Dragging the tool point (live IK)", [
        ("first", "Yes, in the first round (R2 right after R1)", "Grab the gripper, the arm follows; teach points by hand."),
        ("later", "Later, after programs", "Programs and poses by joint sliders first.")]),
]

ORDER = ["In short", "The prototype (branch only; `tasks/0591/proto/`)", "What exists in the app today",
         "Working out the angles (inverse kinematics)", "Programs", "Robot models",
         "Questions for the company (to send as they are)", "Proposed tasks"]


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
        if title.startswith("The prototype"):
            for name, mime, alt, cap, cls in (
                    ("robot_cell_2560.jpg", "image/jpeg", "The invented robot on its track carrying the block",
                     "The invented cell at 4.0 s: the robot carries the block along its track to table B; the orange line "
                     "is the tool point's whole path from the program (Cycles on the processor, 2560 × 1440).", ""),
                    ("robot_cell_crop.png", "image/png", "A 100 % crop round the gripper",
                     "A 100 % crop of the same picture round the gripper: the fingers closed on the block.", ""),
                    ("robot_strip.jpg", "image/jpeg", "Six moments of the cycle",
                     "Six moments of the 11.4 s cycle: over table A, picking, lifting, along the track, placing on table B, the circle.", ""),
                    ("robot_cycle.gif", "image/gif", "The whole cycle as a small clip",
                     "The whole cycle, small (every 4th frame, 8 samples; the mp4 beside the report has every 2nd).", "clip")):
                src = img(name, mime)
                if src:
                    c = f' class="{cls}"' if cls else ""
                    b += f'<figure><img{c} src="{src}" alt="{alt}"><figcaption>{cap}</figcaption></figure>'
        short = re.sub(r"\s*\(.*$", "", title).replace("`", "")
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
<title>0591 – Robot arms and their programs</title>
<meta name="claude:search" content="A study pick page: how a 3D render app for STEP machine models could animate 6-axis industrial robots – closed-form inverse kinematics, configuration flags, KUKA KRL / ABB RAPID / FANUC / URScript programs baked to keys, an invented robot cell prototype with measured accuracy and pictures – with radio-button choices and a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: a robot arm moving from its own program, exactly where the real one would be
   COLOUR and TYPE: white page, dark text, an amber star, a green copy bar; system sans
   LAYOUT: one column up to 1060 px; tables scroll sideways on a phone */
:root{color-scheme:light}
html,body{background:#fff;color:#1c2430}
*{box-sizing:border-box;min-width:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1060px;margin:0 auto;padding:24px 24px 150px;line-height:1.5;overflow-x:clip}
h1{font-size:30px;line-height:1.1;margin:0 0 6px}h2{margin-top:36px;font-size:21px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
h3{font-size:17px}.lead,.note{color:#3d4757}
img{max-width:100%;height:auto;display:block;border-radius:4px}img.clip{width:480px;image-rendering:auto}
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
<h1>0591 – Robot arms and their programs</h1>
<p class="lead">How a customer's 6-axis robot (with a track as 7th axis) could move in Fresing Render: posed by its
joints, by dragging its tool point, and from its own program (KUKA KRL, ABB RAPID, FANUC, URScript), the gripper
opening and closing and the part carried – with a working prototype on an invented robot cell. ★ = recommended; the
bar at the bottom copies your picks.</p>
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
  return "0591 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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
