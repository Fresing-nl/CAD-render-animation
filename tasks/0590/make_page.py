"""Task 0590: writes the pick page tasks/0590_page/index.html (one offline file, pictures inside).

    ~/venv/bin/python tasks/0590/make_page.py

Reads the report in tasks/0590-study-auto-joints.md (its sections become the page's text) and the pictures in
tasks/0590/img/. (The page's form follows tasks/0589/make_page.py.)
"""
from __future__ import annotations

import base64
import html
import os
import re

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.dirname(HERE)
PAGE = os.path.join(TASKS, "0590_page", "index.html")
REPORT = os.path.join(TASKS, "0590-study-auto-joints.md")

PICKS = [
    ("build", "Build it?", [
        ("yes", "Yes: the finder with names and the “Find joints…” button (AJ1–AJ3)",
         "About 6–8 worker-days; the first task in three pieces side by side. Nothing changes in joints, the importer or saved projects."),
        ("check", "Only the finder as a check",
         "Shows “these parts look like they move” – no joints are made."),
        ("no", "Not now", "Joints stay one click at a time, as today.")]),
    ("catalogue", "Bought parts drawn as one solid (hinges, slewing bearings, cylinders)", [
        ("names", "Propose them from their names, the user ticks",
         "Shapes alone cannot see them (the stress model's 8 joints); the names can. Not prototyped yet."),
        ("hand", "Leave them out", "The user adds those joints by hand, as today.")]),
    ("click", "What one click makes", [
        ("propose", "Proposals only: arrows on the model and a tick list, nothing made until Make",
         "Wrong proposals cost nothing; one undo step for all."),
        ("sure", "Make the sure ones at once", "Only the doubtful ones are listed; a wrong sure one must be deleted by hand.")]),
    ("where", "Where it sits", [
        ("motion", "4 Motion > Joints, “Find joints…”", "Next to Add joint."),
        ("import", "Also a question right after an import", "“4 moving groups found – look?”")]),
    ("ml", "Machine learning", [
        ("notnow", "Not now",
         "No training data with a licence for commercial use; the rules already get the axes exact."),
        ("study", "A study task to try a trained model on the test models",
         "Research code (MIT) exists, its training data is non-commercial only.")]),
]

ORDER = ["In short", "What the app has today, and what is missing", "Ways compared",
         "The prototype (`tasks/0590/proto/`, not app code)", "Proposed tasks", "For the lead"]

PICTURES = [
    ("gantry_geometry.jpg", "The test gantry, shapes only: the Y and X slides found, the Z slide found, the spindle "
     "turning in its collar marked wrong (the test model has no spindle joint), the round table (right) missed – it "
     "floats 2.5 mm above its stand."),
    ("mill_geometry.jpg", "The test mill, shapes only: Y, X, Z and the spindle found; the cutter in its bracket read "
     "as a turn (red) – the names fix it."),
    ("cylinder_names.jpg", "The cylinder model with names: the arm's hinge, both cylinders (magenta = the joint that "
     "closes the loop) and the telescopic stages – 11 of 11."),
    ("linkage_names.jpg", "The linkage models with names: scissor lift, four-bar, slider-crank – 20 of 22 (the two "
     "rollers that roll on a flat are missed)."),
]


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
            for name, cap in PICTURES:
                src = img(name, "image/jpeg")
                if src:
                    b += (f'<figure><img src="{src}" alt="{html.escape(cap)}"><figcaption>{html.escape(cap)} '
                          f'(2560 × 1440, Cycles 24 samples on the processor; yellow = proposed, red = wrong, '
                          f'magenta = closes a loop.)</figcaption></figure>')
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
<title>0590 – Automatic joints</title>
<meta name="claude:search" content="A study pick page: finding the moving parts and joint axes (slides, turns, cylinders, mechanisms) of a machine in a flat STEP part list from contact faces, shared axes and part names – prototype scores on invented test models, speed on an 11,000-part model, ways compared incl. machine learning, proposed tasks, with radio-button choices and a Copy bar.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: a machine's parts sorted into what moves, with arrows for each proposed joint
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
<h1>0590 – Automatic joints</h1>
<p class="lead">A customer's STEP is often a flat list of parts. Can the app find what moves by itself – linear guides,
shafts in bearings, cylinders, hinges – and propose the joints for the user to tick? A prototype on the invented test
models and the 11,000-part stress model says what works, what not, and what it would cost. ★ = recommended; the bar at
the bottom copies your picks.</p>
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
  return "0590 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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
