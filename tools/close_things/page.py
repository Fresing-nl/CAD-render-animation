"""1034a - puts the page together: ``python3 page.py <folder with the pictures> <numbers.json> <words.json> <out folder>``.

The pictures come from shots.py, the numbers from check.py --json, the words (what was reached, the judge's answers, the photos' makers) from a file.
"""
import html
import json
import os
import shutil
import sys

NAMES = {"radio": "CB radio with hand microphone", "gloves": "Leather work gloves", "bag": "Soft travel bag", "bike": "Dutch city bike",
         "barbecue": "Kettle barbecue", "chair": "Folding wooden chair"}
CSS = """
:root{color-scheme:light dark;--ink:#1d2225;--soft:#5b666c;--back:#f6f6f3;--card:#fff;--line:#d9dbd5;--mark:#1f5c8a}
@media (prefers-color-scheme:dark){:root{--ink:#e9ebea;--soft:#a3adb2;--back:#16191b;--card:#1f2427;--line:#343b3f;--mark:#7db7e2}}
*{box-sizing:border-box}body{margin:0;background:var(--back);color:var(--ink);font:17px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:1240px;margin:0 auto;padding:32px 20px 80px}h1{font-size:34px;line-height:1.2;margin:0 0 18px}h2{font-size:26px;margin:64px 0 6px}
p{max-width:75ch;margin:8px 0}.lines{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 22px;margin:18px 0}
.lines b{color:var(--mark)}figure{margin:16px 0}img{width:100%;height:auto;display:block;border-radius:6px;background:var(--line)}
figcaption{color:var(--soft);font-size:15px;margin-top:6px}.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}
@media (max-width:760px){.two{grid-template-columns:1fr}h1{font-size:27px}}.wide{overflow-x:auto}table{border-collapse:collapse;font-size:15px;margin:12px 0;min-width:640px}
td,th{border-bottom:1px solid var(--line);padding:7px 14px 7px 0;text-align:left;font-variant-numeric:tabular-nums}nav a{margin-right:16px}a{color:var(--mark)}
blockquote{margin:10px 0;padding:4px 0 4px 16px;border-left:3px solid var(--mark);max-width:78ch}
"""


def main(pics, numbers, words, out):
    n, w = json.load(open(numbers)), json.load(open(words))
    os.makedirs(out, exist_ok=True)
    e = html.escape

    def fig(name, text, credit=""):
        src = next(p for p in (os.path.join(pics, name), os.path.join(pics, "photos", name)) if os.path.exists(p))
        shutil.copy(src, os.path.join(out, name))
        return f'<figure><a href="{name}"><img src="{name}" alt="{e(text)}" loading="lazy"></a><figcaption>{e(text)}{credit}</figcaption></figure>'

    def lines(rows):
        return '<div class="lines">' + "".join(f"<p><b>{e(a)}:</b> {e(b)}</p>" for a, b in rows) + "</div>"

    h = [f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>1034a – Six things that hold up close</title><meta name="claude:search" content="Pictures of six 3D models made by a script - a CB radio, work gloves, a travel bag, a city bike, a kettle barbecue and a folding chair - from far, 30 cm and 10 cm, beside real photos, with a blind judge&#39;s answers and what each costs."><style>{CSS}</style></head><body><main>',
         "<h1>1034a – Six things that hold up close, way A</h1>", lines(w["lines"]),
         "<nav>" + "".join(f'<a href="#{k}">{NAMES[k]}</a>' for k in NAMES) + "</nav>",
         fig("terrace_scene.jpg", "The three garden things together on a terrace"), fig("dash_scene.jpg", "The three cab things together on a dashboard")]
    for k, name in NAMES.items():
        t = w["things"][k]
        h += [f'<h2 id="{k}">{name}</h2>', lines(t["lines"]), fig(f"{k}_whole.jpg", "The whole thing"), '<div class="two">', fig(f"{k}_a30.jpg", "From 30 cm: " + t["a30"]),
              fig(f"{k}_b30.jpg", "From 30 cm: " + t["b30"]), "</div>", fig(f"{k}_c10.jpg", "From 10 cm: " + t["c10"]), "<h3>Beside a photo, seen from the same place</h3>", '<div class="two">']
        p = t["photo"]
        h += [fig(p["file"], "Photo: ", f'<a href="{e(p["page"])}">{e(p["title"])}</a> by {e(p["by"])}, <a href="{e(p["licurl"])}">{e(p["lic"])}</a>, made smaller'), fig(f"{k}_photo1.jpg", "Render, with the camera worked out from that photo"), "</div>",
              fig(f"{k}_over.jpg", "The model's outline (pink) laid over the same photo; the photo's maker and licence as above"), f"<p>{e(t['fit'])}</p>", "<h3>What the judge said</h3>", f"<p>{e(w['judging'])}</p>" if k == "radio" else "", "".join(f"<blockquote><b>{e(a)}</b> {e(b)}</blockquote>" for a, b in t["judge"]), fig(f"{k}_grey.jpg", "In grey: only the shape")]
    h += ["<h2>What each costs</h2>", f"<p>{e(w['cost'])}</p>", '<div class="wide"><table><tr><th></th><th>30 cm</th><th>3 m</th><th>15 m</th><th>MB (30 cm)</th><th>Seconds to make</th></tr>']
    for k, name in NAMES.items():
        c = n["cost"][k]
        h.append(f"<tr><td>{name}</td>" + "".join(f"<td>{x['triangles']:,}</td>" for x in c) + f"<td>{c[0]['mb']}</td><td>{f"{c[0]['seconds']:.0f}" if c[0]['seconds'] >= 1 else 'under 1'}</td></tr>")
    h += ["</table></div><p>The columns 30 cm, 3 m and 15 m are triangles.</p>", "</main></body></html>"]
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write("\n".join(h))


if __name__ == "__main__":
    main(*sys.argv[1:5])
