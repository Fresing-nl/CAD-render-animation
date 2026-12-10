"""Task 0593: writes the pick page tasks/0593_page/index.html (one offline file) from results/ and img/.

    python3 tasks/0593/make_page.py          (needs ImageMagick's `convert` for the pictures)
"""
from __future__ import annotations

import base64
import html
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "0593_page", "index.html")
E = html.escape

STYLE = open(os.path.join(HERE, "..", "0589_page", "index.html"), encoding="utf-8").read()
STYLE = STYLE[STYLE.index("<style>"):STYLE.index("</style>") + 8]
STYLE = STYLE.replace("</style>", """
.cards{border:1px solid #c9d2df;border-radius:8px;background:#f7f9fc;padding:10px 12px;max-width:620px}
.cards .ask{background:#fff;border:1px solid #d6dbe4;border-radius:6px;padding:6px 10px;margin-bottom:8px}
.card{background:#fff;border:1px solid #d6dbe4;border-left:4px solid #3b7bd1;border-radius:5px;padding:5px 9px;
 margin:5px 0;font-size:13.5px;display:flex;gap:8px;align-items:baseline}
.card .n{color:#7a8597;font-size:12px;min-width:18px}.card .t{flex:1}.card .ok{color:#2c7a3a;font-size:12px}
.card.test{border-left-color:#b06f00}.card.read{border-left-color:#9aa3b2}
.cards .foot{font-size:12.5px;color:#4a5566;margin-top:6px}
.ok{color:#2c7a3a;font-weight:600}.no{color:#a33;font-weight:600}
</style>""")

SCRIPT = """<script>
{
const $ = id => document.getElementById(id);
function line(){
  const parts=[];
  document.querySelectorAll(".choice").forEach((ch,i)=>{
    const r=ch.querySelector("input[type=radio]:checked"); if (r) parts.push(`${i+1} ${r.value}`);
  });
  const n=$("note").value.trim();
  return "0593 pick: "+parts.join(" · ")+(n?" · note: "+n:"");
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

CHOICES = [
    ("way", "Which way?", [
        ("api", True, "Claude API now; a model on your own PC later, only if the real-key test shows it is good enough",
         "Works on any PC with internet; costs cents a request; text leaves the PC."),
        ("apionly", False, "Claude API only", "No local option planned."),
        ("local", False, "A model on your own PC only",
         "Nothing leaves the PC; weaker at long plans; ~1 min a request expected; takes 18 GB of the RTX 3090."),
        ("both", False, "Both now", "Two connections to build and test at once."),
    ]),
    ("model", "Default model", [
        ("sonnet", True, "Sonnet 5.5", "Half the price of Opus; the real-key test (A0) checks it against Opus and Haiku."),
        ("opus", False, "Opus 5.5", "The strongest; about 3–7 cents a request."),
        ("haiku", False, "Haiku 5.5", "About a tenth of a cent a request; likely weaker at long plans."),
        ("a0", False, "Let the real-key test decide", "A0 picks the cheapest that gets the requests right."),
    ]),
    ("steps", "How the helper's steps run", [
        ("cards", True, "Each step a card: Accept one by one, plus “Accept all” for a plan you have seen",
         "Every accepted step is one Ctrl+Z."),
        ("plan", False, "The plan shown first, then all at once", "One undo for the whole plan."),
        ("direct", False, "Runs at once; undo afterwards", "Fastest; you see the result only at the end."),
    ]),
    ("key", "Where the key lives", [
        ("winstore", True, "Windows' password store, per user (a company's IT can fill it by script)",
         "Not readable from the settings file; never in a project."),
        ("settings", False, "In the app's settings file", "Simpler; anyone at the PC can read it."),
        ("company", False, "Only a company key, set by IT", "Users cannot use their own key."),
    ]),
    ("send", "What may leave the PC", [
        ("text", True, "Text only: the request, names, sizes, guide text", "Never the model, a render or a path."),
        ("picture", False, "Also a small picture of the view, when you tick it",
         "Lets the helper see what you see; a picture of the machine leaves the PC."),
        ("nothing", False, "Nothing: a model on your own PC only", "Then choice 1 is “local”."),
    ]),
]


def jpeg(path, width=900):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "x.jpg")
        subprocess.run(["convert", path, "-resize", f"{width}x", "-quality", "82", out], check=True)
        return "data:image/jpeg;base64," + base64.b64encode(open(out, "rb").read()).decode()


def fig(name, caption):
    return (f"<figure><img src='{jpeg(os.path.join(HERE, 'img', name))}' alt='{E(caption)}'>"
            f"<figcaption>{E(caption)}</figcaption></figure>")


def cards(run):
    """The helper window as it would look for one request: the user's words, then one card per call."""
    rows = [f"<div class='ask'><b>You:</b> {E(run['ask'])}</div>"]
    n = 0
    for t in run["transcript"]:
        if t.get("text"):
            rows.append(f"<div class='foot'><b>Helper:</b> {E(t['text'])}</div>")
        for c in t["calls"]:
            res = c["result"]
            if "did" not in res:
                continue
            n += 1
            kind = "test" if c["tool"] == "set_joint" else ""
            extra = ""
            if "left_behind" in res:
                extra = " – left behind: " + (", ".join(res["left_behind"]) or "nothing")
            rows.append(f"<div class='card {kind}'><span class='n'>{n}</span><span class='t'>{E(res['did'] + extra)}"
                        f"</span><span class='ok'>Accept ✓</span></div>")
    rows.append(f"<div class='foot'><b>Helper:</b> {E(run['answer'])}</div>")
    return "<div class='cards'>" + "".join(rows) + "</div>"


def main():
    runs = json.load(open(os.path.join(HERE, "results", "runs.json")))
    cost = json.load(open(os.path.join(HERE, "results", "cost.json")))
    by = {r["id"]: r for r in cost["requests"]}
    tot = cost["total_10_requests_usd"]
    p = []
    p.append("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
             "<meta name='viewport' content='width=device-width,initial-scale=1'>"
             "<title>0593 – an AI helper inside the app</title>" + STYLE + "</head><body>")
    p.append("<h1>An AI helper inside the app</h1><p class='lead'>Study 0593, 10 Dec 2026 – findings only. "
             "Ask in plain words; the app does it with its own functions, one step at a time, each step yours to "
             "accept.</p>")
    p.append("""<h2>In short</h2><ul>
<li><b>It can be done, and the app is ready for it.</b> The function list (316 functions), the guide's search and the
lessons' “do it for me” calls are what a helper needs. It gets about 20 plain tools that call the same code as the
buttons.</li>
<li><b>Prototype: 10 requests on the test crane and gantry, 10 right</b> – with the app's real functions, every result
checked on the project. 6 changed the project, 3 were answers only, the Client view refused the 10th.</li>
<li><b>No AI answered yet:</b> there was no API key in this session, so the calls were written out by hand beforehand.
It proves the tools and the safety, not how well a real model chooses. Task A0 measures that with a key.</li>
<li><b>The pictures caught two faults the numbers missed</b> (below). The helper now says what a test move left behind
and how far, and shows the end pose – and you still look before you accept.</li>
<li><b>Cost:</b> about 3–7 US cents a request on Opus 5.5, half on Sonnet 5.5, a tenth of a cent on Haiku 5.5
(estimates). A heavy day of 50 requests on Sonnet: about €1.</li>
<li><b>What leaves the PC:</b> text only – your request, part / joint names, sizes, guide text. Never the STEP file, a
shape, a render or a path. One switch turns it off; a company can switch it off for everyone.</li>
</ul>""")
    p.append("<h2>What it would look like</h2><p class='note'>Request 1 as step cards (the real app would show these "
             "one at a time with Accept / Skip / Undo; the amber cards are test moves).</p>")
    p.append(cards(runs[0]))
    p.append("<h2>The ten requests</h2><table><tr><th>#</th><th>Request</th><th>Expected</th><th>Steps</th>"
             "<th>Result</th><th>Opus / Sonnet / Haiku 5.5</th></tr>")
    for r in runs:
        c = by[r["id"]]["usd"]
        p.append(f"<tr><td>{r['id']}</td><td>{E(r['ask'])}</td><td>{E(r['expected'])}</td><td>{len(r['steps'])}</td>"
                 f"<td><span class='{'ok' if r['check_ok'] else 'no'}'>{'✔' if r['check_ok'] else '✘'}</span> "
                 f"{E(r['check_note'])}</td><td>${c['Opus 5.5']['cache']:.3f} / ${c['Sonnet 5.5']['cache']:.3f} / "
                 f"${c['Haiku 5.5']['cache']:.4f}</td></tr>")
    p.append(f"<tr><td></td><td><b>all ten</b></td><td></td><td></td><td></td><td><b>${tot['Opus 5.5']['cache']:.2f} / "
             f"${tot['Sonnet 5.5']['cache']:.2f} / ${tot['Haiku 5.5']['cache']:.3f}</b></td></tr></table>")
    p.append("<p class='note'>Measured on a 4-core web machine, Blender 5.2.3 as a Python module, test models at Draft. "
             "Costs are estimates from the documented prices (10 Dec 2026), with the tool list cached.</p>")
    p.append("<h2>What the pictures caught</h2>")
    p.append(fig("req1_v1_trolley_left_in_the_air.png",
                 "First run of request 1: the boom went up and the check said yes – but the trolley stayed in the air "
                 "and the cylinder's rod came off its pin."))
    p.append(fig("req1_check.png", "After the fix: the trolley rides on the boom, the cylinder follows (check view of "
                                   "the end pose)."))
    p.append(fig("req2_check.png", "Request 2: the trolley 1.5 m farther out (3.4 → 4.9 m from the pin). In the first "
                                   "run it went 1.5 m towards the pin."))
    p.append(fig("req4.png", "Request 4: on the quay, evening sun, high 3/4 camera; the render waits in the queue."))
    p.append("""<h2>Ways compared</h2><table>
<tr><th></th><th>Claude API</th><th>A model on your own PC</th></tr>
<tr><td>Quality</td><td>strong at many steps in a row; to measure in A0</td><td>weaker at long plans (public guides); not measured</td></tr>
<tr><td>Speed</td><td>~10–30 s a request expected</td><td>~1 min a request expected; shares the RTX 3090 with renders</td></tr>
<tr><td>Cost</td><td>cents a request</td><td>electricity; 18 of the card's 24 GB while it runs</td></tr>
<tr><td>Privacy</td><td>text leaves the PC; not used for training; no conversation kept by default for these models</td><td>nothing leaves the PC</td></tr>
<tr><td>Licence</td><td>Anthropic's library Apache-2.0 (fits the app's GPL)</td><td>Ollama / llama.cpp MIT, gpt-oss Apache-2.0; Qwen's weights to check</td></tr>
</table>""")
    p.append("<h2>Your picks</h2><p class='note'>★ = recommended. The bar at the bottom copies your picks as one line "
             "to paste into the lead chat.</p>")
    for i, (name, title, opts) in enumerate(CHOICES, 1):
        p.append(f"<div class='choice'><h3>{i} · {E(title)}</h3>")
        for val, star, label, more in opts:
            p.append(f"<div class='opt'><label><input type='radio' name='{name}' value='{val}'"
                     f"{' checked' if star else ''}> {'<span class=star>★</span> ' if star else ''}{E(label)}</label>"
                     f"<p>{E(more)}</p></div>")
        p.append("</div>")
    p.append("<div id='bar'><code id='out'></code><input id='note' placeholder='a note (optional)'>"
             "<button id='copy'>Copy</button><span id='copied'></span></div>")
    p.append(SCRIPT + "</body></html>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(p))
    print(OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
