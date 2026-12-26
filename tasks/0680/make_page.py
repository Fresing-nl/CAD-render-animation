"""Writes tasks/0680_page/index.html from the task file's report and tasks/0680/img (task 0680).

Run: ~/venv/bin/python tasks/0680/make_page.py   (needs the `markdown` package)
"""
import base64
import html
import pathlib
import re

import markdown

HERE = pathlib.Path(__file__).resolve().parent
TASKS = HERE.parent
REPORT = (TASKS / "0680-study-operator-loop.md").read_text(encoding="utf-8")
OUT = TASKS / "0680_page" / "index.html"


def section(title):
    m = re.search(r"^### " + re.escape(title) + r"[^\n]*\n(.*?)(?=^### |\Z)", REPORT, re.S | re.M)
    return markdown.markdown(m.group(1), extensions=["tables"]) if m else ""


def img(name, cap, cls=""):
    p = HERE / "img" / name
    kind = "jpeg" if name.endswith(".jpg") else "png"
    data = base64.b64encode(p.read_bytes()).decode()
    return (f'<figure><img class="{cls}" src="data:image/{kind};base64,{data}" alt="{html.escape(cap)}">'
            f"<figcaption>{html.escape(cap)}</figcaption></figure>")


CHOICES = [
    ("kind", "1 · The first kind of simulator", [
        ("familiar", True, "Familiarisation on a PC",
         "The machine, its panel, its functions and its PLC on a screen: the operator learns the controls, the reach, "
         "the limits and the order of steps before the machine exists. Nothing regulates this – no approval needed."),
        ("procedure", False, "Procedure trainer with faults and an instructor",
         "A whole job with faults (a drive fails, a switch sticks, wind) and an instructor who starts, freezes and "
         "replays. Needs the instructor station (task S7, large) on top."),
        ("certified", False, "A certified simulator",
         "Counts for a certificate or replaces training hours: approval by a flag state or scheme, a DNV class, "
         "motion and physics proven. Months of work and a partner; not a first step."),
    ]),
    ("plc", "2 · The PLC side", [
        ("both", True, "Both – own logic first, PLCSIM Advanced by OPC UA next",
         "Own logic: a laptop demo with no Siemens software (sales, a first look). PLCSIM Advanced: the company's real "
         "program drives the model – what they would sell. Both ran in the prototype with the same panel."),
        ("plcsim", False, "PLCSIM Advanced only",
         "Always the real program; every demo needs Windows, TIA Portal's simulator and its licence."),
        ("own", False, "Own logic only",
         "No PLC at all: the simulator's own small logic. Cheapest, but the company's program is never tested."),
    ]),
    ("controls", "3 · The operator's controls first", [
        ("screen_pad", True, "On-screen panel + a gamepad / joystick",
         "Buttons, lamps and a joystick on the screen (or a touch screen), and any USB game controller as the joystick "
         "– works on every PC today. Measured: page → simulator 0.4 ms."),
        ("hmi", False, "The machine's real HMI beside the 3D view",
         "WinCC Unified's screens in a browser window, talking to PLCSIM Advanced as on the machine. The truest panel, "
         "but needs the company's HMI project and licences."),
        ("box", False, "A USB button box",
         "Real buttons, a mushroom E-stop and a joystick in a box (seen by the PC as a game controller). Feels real; "
         "costs hardware per seat."),
    ]),
    ("signals", "4 · How the signals enter the PLC", [
        ("db", True, "OPC UA writes into a simulation data block",
         "The simulator writes buttons and sensors into a data block; the PLC program reads it only while it runs "
         "simulated. Standard OPC UA, the same on a test-bench PLC; PLCSIM overwrites written inputs every cycle anyway."),
        ("api", False, "PLCSIM Advanced's Runtime API straight into the inputs",
         "Faster and needs no change in the PLC program, but Siemens-only, Windows-only, a native coupling to build."),
    ]),
    ("physics", "5 · The physics level", [
        ("own_small", True, "Own small models; the engine's physics for touching",
         "Drives, rope, winch, the load and the vessel as small exact models (the swing: 16 µs a frame); the engine's "
         "physics only for things that touch or lie loose. A rope of linked bodies tore in the engine."),
        ("engine", False, "The engine's physics for everything",
         "Less own code, but ropes stretch or tear under heavy loads (measured) and results differ per engine."),
        ("none", False, "No physics – the joints only",
         "The machine moves exactly as the PLC says; no swinging load. Enough for a CNC or a gantry, not for a crane."),
    ]),
    ("where", "6 · Where it lives", [
        ("separate", True, "A separate program beside the app",
         "Fresing Render stays read-only to a PLC (study 0589's pick 5). The simulator is its own program that reads "
         "0679's export – the only place anything writes, and only to a simulated PLC."),
        ("inside", False, "Inside Fresing Render",
         "One program, but the app would write to PLCs – against 0589's pick and the company-use promise."),
    ]),
    ("certified", "7 · Certified training", [
        ("later", True, "Later – only with a training centre that takes it through approval",
         "Keep the label \"familiarisation aid – not an approved simulator\"; a training centre could make a certified "
         "product of it later, as its own."),
        ("never", False, "Never",
         "Stay at familiarisation and procedures for good."),
    ]),
]


def choices_html():
    out = []
    for name, title, opts in CHOICES:
        rows = []
        for value, star, label, text in opts:
            st = '<span class="star">★</span> ' if star else ""
            chk = " checked" if star else ""
            rows.append(f'<div class="opt"><label><input type="radio" name="{name}" value="{value}"{chk}> {st}'
                        f"{html.escape(label)}</label><p>{html.escape(text)}</p></div>")
        out.append(f'<div class="choice"><h3>{html.escape(title)}</h3>{"".join(rows)}</div>')
    return "".join(out)


STYLE = (HERE.parent / "0589_page" / "index.html").read_text(encoding="utf-8")
STYLE = STYLE[STYLE.index("<style>"):STYLE.index("</style>") + 8]
STYLE = STYLE.replace("the machine's movements, the numbers the PLC programmer needs, and the PLC moving the model",
                      "the operator's panel, the PLC and the machine reacting – and where it must stop")

SCRIPT = """<div id="bar"><code id="out"></code><input id="note" placeholder="note (optional)" aria-label="note"><button id="copy">Copy</button><span id="copied"></span></div>
<script>
{
const $ = id => document.getElementById(id);
function line(){
  const parts=[];
  document.querySelectorAll(".choice").forEach((ch,i)=>{
    const r=ch.querySelector("input[type=radio]:checked"); if (r) parts.push(`${i+1} ${r.value}`);
  });
  const n=$("note").value.trim();
  return "0680 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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
</script>"""

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0680 – Operator simulators</title>
<meta name="claude:search" content="A study pick page: an operator simulator built on a 3D machine model – the operator's controls into a simulated PLC and the machine reacting in real time (measured latencies, a swinging crane load, a safety guard that writes only to a simulated PLC), what kinds of training need, the market, with radio-button choices and a Copy bar.">
{STYLE}
</head>
<body>
<h1>0680 – Operator simulators</h1>
<p class="lead">The operator's controls into a simulated PLC, the machine reacting in real time, and what training
needs – with a working prototype on the invented test gantry and test crane (measured on a 4-core web machine without a
screen). ★ = recommended; the bar at the bottom copies your picks.</p>
<h2 id="in-short">In short</h2>
{section("In short")}
<h2>The prototype</h2>
{img("latency.png", "From a click on the panel to the joints moving: each step, median and 95 % (test gantry, OPC UA test server with a 10 ms scan, 98 clicks; own logic beside it).")}
{img("crane_swing_pictures.jpg", "Test crane, 1.5 t crate: just before the E-stop during trolley travel, the stop, the first swing out, the swing back (Cycles, 12 samples).")}
{img("crane_swing.png", "The same run: trolley speed, the rope's angle and its pull – the load swings on after the stop and slowly calms.")}
{img("panel_gantry_plc.png", "The operator panel while writing to the simulated PLC (red bar), the X axis at its limit switch.", "clip")}
{img("panel_guard_real.png", "The same panel against a server that looks like a machine's PLC: read only, with the reason – 6 clicks, 0 writes.", "clip")}
<h2>Your picks</h2><p class="note">★ = recommended. The bar at the bottom copies your picks as one line to paste into the lead chat.</p>
{choices_html()}
<h2>1 · Kinds of training and what each demands</h2>
{section("1 · Kinds of training")}
<h2>2 · The loop and its latency budget</h2>
{section("2 · The loop")}
<h2>3 · Safety</h2>
{section("3 · Safety")}
<h2>5 · Real time – what the operator must feel</h2>
{section("5 · Real time")}
<h2>6 · The market</h2>
{section("6 · The market")}
<h2>Proposed tasks</h2>
{section("Proposed tasks")}
{SCRIPT}
</body>
</html>
"""
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(page, encoding="utf-8")
print(OUT, len(page))
