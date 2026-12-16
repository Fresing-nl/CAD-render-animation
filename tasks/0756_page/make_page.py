"""Writes tasks/0756_page/index.html – the owner's picks of study 0756 (one offline file, pictures inside).

    python3 tasks/0756_page/make_page.py
"""

import base64
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "..", "0756", "img")


def img(name, cap, width=None):
    with open(os.path.join(IMG, name), "rb") as f:
        b = base64.b64encode(f.read()).decode()
    w = f' style="max-width:{width}px"' if width else ""        # on the figure: the picture keeps max-width 100 %
    return (f'<figure{w}><img alt="{html.escape(cap)}" src="data:image/jpeg;base64,{b}">'
            f"<figcaption>{html.escape(cap)}</figcaption></figure>")


CH = json.load(open(os.path.join(HERE, "choices.json")))

css = """:root{color-scheme:light}html,body{background:#fff;color:#1c2430}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1100px;margin:0 auto;padding:24px 24px 150px;line-height:1.45}
h1{font-size:26px;margin-bottom:4px}h2{margin-top:36px;font-size:20px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
.lead{color:#4a5566}.choice{border:1px solid #d6dbe4;border-radius:6px;padding:12px 16px;margin:14px 0}
.choice h3{margin:0 0 6px;font-size:17px}.opt{margin:8px 0 8px 4px}.opt label{font-weight:600;cursor:pointer}
.opt p{margin:2px 0 0 24px;font-size:14px;color:#3d4757}.star{color:#b06f00}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1c2430;color:#fff;padding:10px 20px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:5}
#bar code{flex:1;min-width:200px;background:#2c3646;color:#fff;padding:6px 10px;border-radius:4px;font-size:14px;overflow-x:auto;white-space:nowrap;user-select:all}
#bar button{padding:7px 16px;font-weight:600;cursor:pointer;background:#fff;color:#1c2430;border:0;border-radius:4px}
#bar small{color:#c3ccd9}table{border-collapse:collapse;font-size:14px;margin:8px 0}
td,th{border:1px solid #d6dbe4;padding:4px 8px;text-align:left;vertical-align:top}th{background:#f3f5f9}
.scroll{overflow-x:auto}figure{margin:10px 0}figure img{max-width:100%;height:auto;border:1px solid #d6dbe4;border-radius:4px}
figcaption{font-size:13px;color:#4a5566}.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media (max-width:700px){body{padding:14px 12px 210px}h1{font-size:21px}.two{grid-template-columns:1fr}td,th{font-size:13px}}"""

body = []
body.append("<h1>0756 – Moving a building, and how the ground meets it</h1>")
body.append('<p class="lead">Study, 16 Dec 2026. Pick one answer per question (★ = recommended), then press '
            "<b>Copy</b> and paste the line in the lead chat. The report is in "
            "<code>tasks/0756-study-buildings-and-ground.md</code>, the moving part in <code>tasks/0756/MOVE.md</code>.</p>")
body.append("<h2>In short</h2><ul>")
for li in json.load(open(os.path.join(HERE, "short.json"))):
    body.append(f"<li>{li}</li>")
body.append("</ul>")
body.append("<h2>Pictures</h2>")
body.append('<div class="two">' + img("move_big25k_ghost_3_dragging.jpg", "Dragging: only the outline follows the mouse (25,000 objects loaded)")
            + img("move_big0_4_turned.jpg", "Turned 90° with R while dragging") + "</div>")
body.append(img("slope_house_20.jpg", "House on a 20 % slope – left today (a levelled pad on a man-made hill), right proposed (stepped: the plinth shows on the low side)", 860))
body.append(img("slope_shed_20.jpg", "Shed on 20 % – left today, right proposed (on posts)", 860))
body.append(img("slope_hall_20.jpg", "Hall on 20 % – left today, right proposed (a pad with a 1 : 2 bank)", 860))
body.append('<div class="two">' + img("neighbours_today.jpg", "Two buildings 3 m apart, today: the upper one's bank runs onto the lower one's edge (1.44 m)")
            + img("neighbours_proposed.jpg", "Proposed: flat ground wins, banks share (0.00 m)") + "</div>")
body.append('<div class="two">' + img("row_today.jpg", "A row along an 8 % street, today: every building on its own pad")
            + img("row_proposed.jpg", "Proposed: stepped, plinths show downhill") + "</div>")
body.append('<div class="two">' + img("away_pond.jpg", "Moved into the pond …")
            + img("away_9_back.jpg", "… and back: the picture is identical to before (0 pixels differ)") + "</div>")
body.append('<div class="two">' + img("wall_gravel.jpg", "Where wall meets ground, today: painted gravel, a soft smeared edge")
            + img("wall_gravel_strip.jpg", "Proposed: the strip as its own thin mesh, a crisp edge (304 triangles, no measurable render time)") + "</div>")
body.append('<div class="two">' + img("wall_paving_strip.jpg", "Choice: paving slabs") + img("wall_splash.jpg", "Choice: grass with a mud strip") + "</div>")
extra = os.path.join(HERE, "extra.html")
if os.path.exists(extra):
    body.append(open(extra).read())
body.append("<h2>Your picks</h2><div id=\"choices\"></div>")

js = "const CH = " + json.dumps(CH, ensure_ascii=False) + ";\n" + """
const box = document.getElementById("choices");
for (const [n, title, opts] of CH) {
  const d = document.createElement("div"); d.className = "choice"; d.innerHTML = "<h3>" + n + " · " + title + "</h3>";
  for (const [k, lab, p, rec] of opts) {
    const o = document.createElement("div"); o.className = "opt";
    o.innerHTML = '<label><input type="radio" name="c' + n + '" value="' + k + '"' + (rec ? " checked" : "") + "> " + k + " – " +
      lab.replace("★", '<span class="star">★</span>') + "</label><p>" + p + "</p>";
    d.appendChild(o);
  }
  box.appendChild(d);
}
function line() { let s = "0756 pick:"; for (const [n] of CH) { const v = document.querySelector('input[name="c' + n + '"]:checked'); s += " " + n + " " + (v ? v.value : "–") + " ·"; } return s.replace(/ ·$/, ""); }
function showLine() { document.getElementById("line").textContent = line(); }
box.addEventListener("change", showLine); showLine();
document.getElementById("copy").onclick = async () => {
  const t = line(); let ok = false;
  try { await navigator.clipboard.writeText(t); ok = true; } catch (e) {
    const ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select();
    try { ok = document.execCommand("copy"); } catch (e2) {} ta.remove(); }
  document.getElementById("copied").textContent = ok ? "Copied – paste it in the lead chat." : "Select the line and copy it by hand.";
};"""

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>0756 – Moving a building, and how the ground meets it</title>
<style>
{css}
</style>
</head>
<body>
{chr(10).join(body)}
<div id="bar"><code id="line"></code><button id="copy">Copy</button><small id="copied"></small></div>
<script>
{js}
</script>
</body>
</html>
"""
with open(os.path.join(HERE, "index.html"), "w") as f:
    f.write(page)
print(len(page))
