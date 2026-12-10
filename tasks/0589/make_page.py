"""Task 0589: writes the pick page tasks/0589_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0589/make_page.py

Reads the report in tasks/0589-study-plc-animations.md (its sections become the page's text) and the pictures in
tasks/0589/img/.
"""
from __future__ import annotations

import base64
import html
import os
import re

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.dirname(HERE)
PAGE = os.path.join(TASKS, "0589_page", "index.html")
REPORT = os.path.join(TASKS, "0589-study-plc-animations.md")

PICKS = [
    ("first", "What to build first?", [
        ("AB", "A + B now: clips of every function with values, and the export for the PLC",
         "Needs no answers from the company and is useful for any customer: about 8–10 worker-days (tasks A1, A2, B1, A3)."),
        ("B", "Only B: the export (CSV + Siemens SCL)", "One task (B1); the clips stay as today (Show every function)."),
        ("A", "Only A: the clips", "Three tasks; no export."),
        ("wait", "Nothing yet – wait for the company's answers", "Send the questions first.")]),
    ("values", "The values in the clips", [
        ("box", "A values box in a corner",
         "Every axis · value · unit · speed, the moving one highlighted; always readable, never across the model."),
        ("label", "Labels on the parts with live numbers",
         "Works with today's labels (prototyped); the box moves with the part, one text strip per frame."),
        ("both", "Both", "The box first, the label fields as a small extra.")]),
    ("plc", "The PLC moving the model", [
        ("trace", "After the company's answers, starting with the trace replay",
         "A TIA Portal trace (CSV) played as a film, like a G-code program: no network, no licence, nothing switched on."),
        ("live", "Build the live link now", "OPC UA, read-only (task C2, large); needs a Windows + PLCSIM Advanced test by you."),
        ("no", "Not at all", "Stop at clips and the export.")]),
    ("way", "If a live link: which way in?", [
        ("opcua", "OPC UA only",
         "Works with a real S7-1500 / S7-1200 (runtime licence per CPU) and PLCSIM Advanced; login and encryption; library LGPL."),
        ("opcua_putget", "OPC UA + S7 PUT/GET",
         "PUT/GET needs no licence but opens the PLC's data blocks to anyone on the network – no password."),
        ("api", "PLCSIM Advanced's own API", "Siemens' .NET DLLs, only with the simulator, and it can write – not recommended.")]),
    ("stop", "Where Fresing Render stops", [
        ("readonly", "The PLC moves the model, read-only – never sensors or signals back to the PLC",
         "Physics, sensors and material flow stay with MCD / Emulate3D / SIMIT; Fresing Render is the look and the review."),
        ("sensors", "Later: sensors into PLCSIM Advanced (towards real virtual commissioning)",
         "Light barriers as rays → PLC inputs; a big step into what the expensive tools do.")]),
]

ORDER = ["In short", "The prototype (branch only; `tasks/0589/proto/`)", "Step A – every movement, one clip each",
         "Step B – positions out for the PLC programmer", "Step C – the PLC moves the model",
         "The market (search results, 10 Dec 2026 – vendor pages could not be opened from this session)",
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
            src = img("proto_follows_tags.png", "image/png")
            if src:
                b += (f'<figure><img src="{src}" alt="The test gantry at four moments, each with the PLC tags it was '
                      f'following"><figcaption>The test gantry following the simulated PLC: four moments, each with the '
                      f'tags it was set from (Cycles, 8 samples, on the processor).</figcaption></figure>')
        if title.startswith("Step A"):
            src = img("catalogue_clip.gif", "image/gif")
            if src:
                b += (f'<figure><img class="clip" src="{src}" alt="A small clip: the gantry runs to the back and returns, '
                      f'a label shows X Y Z and C live"><figcaption>One function as its own clip, made by the render '
                      f'queue: “Gantry to the back”, out and back, its caption, and a label on the spindle whose '
                      f'numbers change every frame (prototype of the joint fields; tiny Draft size).</figcaption></figure>')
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
<title>0589 – Animations for PLC work</title>
<meta name="claude:search" content="A study pick page: how a 3D render app for STEP machine models could serve a company that writes Siemens PLC software – one clip per machine movement with live axis values, positions exported as CSV and a Siemens SCL source, and a simulated PLC moving the model over OPC UA (prototype numbers, pictures), with radio-button choices and a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: the machine's movements, the numbers the PLC programmer needs, and the PLC moving the model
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
<h1>0589 – Animations for PLC work</h1>
<p class="lead">For a company that writes Siemens PLC software for custom machines (the CAD comes from their customers):
what Fresing Render could offer in three steps – <b>A</b> every movement as its own clip with the axis values,
<b>B</b> the positions out for the PLC programmer, <b>C</b> the PLC moving the model – with a working prototype of C on
the invented test gantry. ★ = recommended; the bar at the bottom copies your picks.</p>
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
  return "0589 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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
