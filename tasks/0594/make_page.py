"""Task 0594: writes the pick page tasks/0594_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0594/make_page.py

Reads the report in tasks/0594-study-automated-cell.md (its ### sections become the page's text), the pictures in
tasks/0594/img/ and the timetable drawing tasks/0594/img/gantt.svg (put in as it is, so its bars keep their tooltips).
"""
from __future__ import annotations

import base64
import html
import os
import re

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.dirname(HERE)
PAGE = os.path.join(TASKS, "0594_page", "index.html")
REPORT = os.path.join(TASKS, "0594-study-automated-cell.md")

PICKS = [
    ("wait", "How machines wait for each other", [
        ("clock", "Signals and a cell clock",
         "Each machine gets a short list: do something, wait for a signal, say a signal. The app works out when "
         "everything happens; a longer program moves everything after it by itself; a list that can never finish is "
         "said in words. The output is ordinary animation keys. Prototype: 4 machines, 2 parts solved in 0.14 s."),
        ("fixed", "Fixed times, placed by hand on the timeline",
         "Works today; every change in one program's length means moving everything after it by hand."),
        ("trace", "Only from a PLC trace",
         "Real times, but needs a trace from the automation company, and the parts and robot routines still need "
         "the clock.")]),
    ("part", "A part on its way through the cell", [
        ("one", "One object per part that changes hands, with its own cut",
         "Belt → gripper → vise → gripper → belt, the cut goes with it. Streams of identical products stay light "
         "(0592's instances) until a robot takes one. Measured: 0.13 s of keys for 2 parts over 4,258 frames."),
        ("copies", "A copy per holder (like today's tool copies)",
         "A pattern that exists; 3–5 objects per part, the cut copied at every hand-over, names jump in labels."),
        ("first", "Show the cut on the first part only", "Less to build; the second part arrives uncut on the outfeed.")]),
    ("time", "The cell's times", [
        ("est", "Worked out from estimates; a 'real time' field per machine stretches it; a PLC trace later",
         "The robot planner, the G-code timing and the belts give the times; a real time typed for a machine stretches "
         "its own work and the waits follow. Always shown as an estimate."),
        ("only_est", "Estimates only", "No field; the film is what the programs say."),
        ("real", "Only real times (traces, joint logs)", "Needs the company's traces before anything moves.")]),
    ("film", "Long cuts in the film", [
        ("fast", "Faster while only the mill cuts, with a '×10' caption",
         "A real program cuts for 20 minutes; the clock knows when nothing else moves, so the film runs faster there "
         "and at real speed for the robot and the belts."),
        ("real", "Always real time", "Simple; a 20-minute cut is a 20-minute film."),
        ("user", "Per step, set by the user", "Most freedom, more to set.")]),
    ("order", "Order of building", [
        ("now", "Cell clock + test cell now, beside the robot core and the conveyor logic; the cell step once robot and "
                "conveyor steps exist; the PLC parts after the company's answers",
         "CL0 and CL4 start now with 0591 R0 and 0592 K0 (and CL1 when the Machining lane is free); 6 waves, about "
         "15–18 worker-days."),
        ("cell_first", "The cell first, with the prototype's simple robot and belts",
         "A cell film sooner; the robot and belt parts are built twice."),
        ("wait", "Wait for the automation company's answers", "Nothing starts until they say what their cells hold.")]),
]

ORDER = ["In short", "What exists in the app today", "The glue designs compared",
         "The prototype (branch only; `tasks/0594/proto/` on `claude/pensive-volta-4anr74`)", "Proposed tasks",
         "Where it stops", "For the lead"]

FIGS = {
    "The prototype": [
        ("gantt.svg", "svg", "The timetable the cell clock worked out (hover a bar for its times): the robot waits for "
         "the cut, the mill waits while the robot swaps the parts – 40 s of 170."),
        ("page_over_40.jpg", "image/jpeg", "40 s: block 1 is cut behind the closed doors, block 2 waits at the "
         "infeed's end stop (made at 2560 px – img/over_40_2560.jpg –, Cycles Draft on the processor, the app's studio "
         "light; the safety fence hidden)."),
        ("page_vise_11.5.jpg", "image/jpeg", "11.5 s: the robot sets block 1 into the open vise (img/vise_11.5_2560.jpg)."),
        ("page_vise_45.jpg", "image/jpeg", "45 s: the cut under way – the doors hidden for the look inside "
         "(img/vise_45_2560.jpg)."),
        ("page_over_170.jpg", "image/jpeg", "170 s: both blocks cut and queued on the outfeed (img/over_170_2560.jpg)."),
        ("crop_100.png", "image/png", "A 100 % crop of the cut block on the outfeed at the end: the two-level pocket with "
         "its round corners and the four drilled holes – the app's own material removal."),
        ("clip.gif", "image/gif", "The first 40 s at 10× speed (Draft, 8 samples; the whole 170 s: img/clip.mp4)."),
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
            if mime == "svg":
                p = os.path.join(HERE, "img", name)
                if os.path.exists(p):
                    svg = open(p, encoding="utf-8").read().replace('width="1000" height=', 'style="width:100%;height:auto" data-h=')
                    b += f"<figure>{svg}<figcaption>{html.escape(cap)}</figcaption></figure>"
                continue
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
<title>0594 – An automated cell end to end</title>
<meta name="claude:search" content="A study pick page: how a 3D render app for STEP machine models could show a whole automated cell – a robot loading an invented CNC mill from a belt, real material removal, a second part waiting, an outfeed belt – with a cell clock of signals between the machines, a timetable, prototype numbers and pictures, proposed tasks, and radio-button choices with a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: two blocks through an invented cell, and the glue that makes the machines wait for each other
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
<h1>0594 – An automated cell end to end</h1>
<p class="lead">A whole cell in Fresing Render: a raw block arrives on a belt, a robot loads it into a mill, the vise
closes, the G-code really cuts it, the robot takes it out and puts it on the outfeed – and the next block is already
waiting. The glue the robot, conveyor and PLC studies leave open, a working prototype with two parts, the tasks in
order, and where it stops. ★ = recommended; the bar at the bottom copies your picks.</p>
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
  return "0594 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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
