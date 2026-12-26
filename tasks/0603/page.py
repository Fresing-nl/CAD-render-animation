"""Task 0603: the page of pictures for the owner's OK (plain Python):

    python3 tasks/0603/page.py          # writes tasks/0603/index.html from tasks/0603/img and measure.json

Run it after ``bash tasks/0603/pictures.sh <renders>``. Every scene: the study's picture beside the new one, the
100 % crops (cut from the 2560 px render), the close-ups; then the sheets and the triangle table."""

from __future__ import annotations

import glob
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
SCENES = [
    ("a_basket", "(a) Round sling, basket hitch round a pipe",
     "One endless loop: two strands side by side under the pipe and over the hook."),
    ("b_choke", "(b) Round sling, choke hitch round a pipe",
     "One bight through the other; the doubled standing part runs up to the hook."),
    ("c_double_basket", "(c) Round sling, double wrap basket",
     "Two turns lie beside each other, never through themselves."),
    ("d_web_choke_beam", "(d) Two web slings choked round a box beam",
     "A wide flat band with sewn eyes; the band passes through its own eye. The pink strips are the study's "
     "markers for sharp edges."),
    ("e_chain_choke", "(e) Chain sling choked round a pipe",
     "The links lie on the pipe; the choke hook sits back on the chain."),
    ("f_spool_two_chokes", "(f) Two round slings choked round a pipe spool, from a spreader",
     "The part hangs tilted; each choke lies where the path puts it."),
    ("g_lean_and_pads", "(g) Extra: a leaning choke, and a padded web basket round a box beam",
     "Not in the study: the choke leans toward its hook; plain pads lie under the band at the padded edges."),
]


def pic(name: str, cap: str = "", cls: str = "") -> str:
    if not os.path.exists(os.path.join(IMG, name)):
        return ""
    c = f"<figcaption>{html.escape(cap)}</figcaption>" if cap else ""
    return (f'<figure class="{cls}"><a href="img/{name}"><img loading="lazy" src="img/{name}" alt="{html.escape(cap)}">'
            f"</a>{c}</figure>")


def main() -> None:
    out = ["<!doctype html><html lang='en'><head><meta charset='utf-8'>",
           "<meta name='viewport' content='width=device-width, initial-scale=1'>",
           "<title>Task 0603 – slings that look real: pictures</title><style>",
           "body{font:16px/1.45 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:16px;background:#f3f3f1;"
           "color:#1c1c1c}h1{font-size:26px}h2{font-size:20px;margin:36px 0 4px}p{margin:4px 0 10px}",
           "figure{margin:0 0 10px}img{max-width:100%;height:auto;display:block;border:1px solid #c9c9c4}",
           "figcaption{font-size:13px;color:#555;margin-top:2px}.row{display:grid;gap:10px;"
           "grid-template-columns:repeat(auto-fill,minmax(420px,1fr))}table{border-collapse:collapse}",
           "td,th{border:1px solid #bbb;padding:3px 9px;text-align:right}td:first-child,th:first-child{text-align:left}",
           "</style></head><body>",
           "<h1>Task 0603 – slings that look real</h1>",
           "<p>The study's six scenes again with the new sling shapes and looks, from the same cameras, rendered at "
           "2560 px with Cycles on a web machine (4 cores, no graphics card). Left: study 0504. Right: now. Click a "
           "picture for its full size.</p>"]
    for key, title, say in SCENES:
        if not os.path.exists(os.path.join(IMG, key + ".jpg")):
            continue
        out.append(f"<h2>{html.escape(title)}</h2><p>{html.escape(say)}</p>")
        out.append(pic(key + "_pair.jpg", "study 0504 | task 0603") or pic(key + ".jpg", "task 0603"))
        out.append(pic(key + "_pair_100.jpg", "100 % – study | now"))
        row = []
        for f in sorted(glob.glob(os.path.join(IMG, key + "_100_*.jpg"))):
            n = os.path.basename(f)
            row.append(pic(n, "100 % crop: " + n[len(key) + 5:-4].replace("_", " ")))
        for f in sorted(glob.glob(os.path.join(IMG, key + "_close_*.jpg"))):
            n = os.path.basename(f)
            row.append(pic(n, "close-up: " + n[len(key) + 7:-4].replace("_", " ")))
        out.append("<div class='row'>" + "".join(row) + "</div>")
    out.append("<h2>All scenes</h2>" + pic("contact_sheet.jpg", "the six scenes of the study, now"))
    out.append("<h2>Close-ups</h2>" + pic("close_sheet.jpg", "every close-up"))
    out.append("<h2>3D view (EEVEE, material preview quality)</h2>"
               + pic("eevee_sheet.jpg", "scenes b, d and f and their close-ups drawn with EEVEE"))
    mj = os.path.join(HERE, "measure.json")
    if os.path.exists(mj):
        with open(mj, encoding="utf-8") as fh:
            m = json.load(fh)
        out.append("<h2>Triangles and build time</h2><p>Measured on: " + html.escape(m["machine"])
                   + ". Near = close up, far = small in the picture.</p><table><tr><th>sling</th><th>near, "
                   "triangles</th><th>ms</th><th>far, triangles</th><th>ms</th></tr>")
        for r in m["slings"]:
            out.append(f"<tr><td>{html.escape(r['sling'])}</td><td>{r['near']['total']:,}</td><td>{r['near']['ms']}"
                       f"</td><td>{r['far']['total']:,}</td><td>{r['far']['ms']}</td></tr>")
        for r in m["sets"]:
            out.append(f"<tr><td>a set of {r['slings']} textile slings</td><td>{r['near']['triangles']:,}</td>"
                       f"<td>{r['near']['ms']}</td><td>{r['far']['triangles']:,}</td><td>{r['far']['ms']}</td></tr>")
        out.append("</table>")
    out.append("</body></html>")
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(x for x in out if x) + "\n")
    print("wrote", os.path.join(HERE, "index.html"))


if __name__ == "__main__":
    main()
