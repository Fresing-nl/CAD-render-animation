"""The picture page of the inside of metro and trams (task 0905h): ``~/venv/bin/python tasks/0905/make_page_h.py [--inline OUT]`` reads ``tasks/0905_page/h/img`` and ``text.json`` and writes ``index.html``;
``--inline`` writes one file with the pictures in it. The pictures: ``bash tasks/0905/saloon_pictures.sh``."""
import base64
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "tasks/0905_page/h")
old = open(os.path.join(ROOT, "tasks/0883_page/b/index.html"), encoding="utf-8").read()                 # the same dress and the same answer bar
style, script = re.search(r"<style>.*?</style>", old, re.S)[0], re.search(r"<script>.*?</script>", old, re.S)[0].replace("0883b", "0905h")
esc = html.escape
T = json.load(open(os.path.join(PAGE, "text.json"), encoding="utf-8"))                                   # every word on the page, written by hand


def pic(name, text):
    path = os.path.join(PAGE, "img", name + ".jpg")
    w, h = subprocess.check_output(["identify", "-format", "%w %h", path], text=True).split()
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{esc(text)}"></a><figcaption>{esc(text)}</figcaption></figure>'


def lines(four):
    rows = zip(("Meant to reach", "Reached", "Not part of it", "Next"), four)
    return '<div class="t"><table>' + "".join(f"<tr><td><b>{a}</b></td><td>{esc(b)}</td></tr>" for a, b in rows) + "</table></div>"


def part(k, p):
    big = "".join(pic(n, t) for n, t in p.get("big", ()))
    grids = "".join(f'<div class="g{g[0]}">' + "".join(pic(n, t) for n, t in g[1]) + "</div>" for g in p.get("grids", ()))
    return f"""<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{esc(p['value'])}" id="ok{k}"><h2>{esc(p['title'])}</h2></label>{lines(p['four'])}{big}{grids}
<label class="r">What should change?<input type="text" data-n="{esc(p['value'])}" id="say{k}"></label></section>"""


table = lambda rows: '<div class="t"><table>' + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}{' class=n' if j else ''}>{esc(str(c))}</{'th' if i == 0 else 'td'}>" for j, c in enumerate(r)) + "</tr>" for i, r in enumerate(rows)) + "</table></div>"  # noqa: E731
links = "".join(f'<li><a href="{esc(u)}">{esc(t)}</a></li>' for t, u in T["photos"])
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{esc(T['title'])}</title>
<meta name="claude:search" content="{esc(T['search'])}">
<meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>{esc(T['title'])}</h1><p>{esc(T['intro'])}</p></div></header>
<main class="band"><div class="in"><section class="d" id="d0"><h2>All of it</h2>{lines(T['all'])}</section>
{"".join(part(k + 1, p) for k, p in enumerate(T['parts']))}
<section class="d" id="d8"><h2>What it costs</h2><p>{esc(T['cost'])}</p>{table(T['numbers'])}</section>
<section class="d" id="d9"><h2>Photos we looked at</h2><p>Links only: the photos belong to their makers.</p><ul>{links}</ul></section></div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(body)
if "--inline" in sys.argv:
    data = lambda m: 'src="data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(PAGE, m[1]), "rb").read()).decode() + '"'      # noqa: E731
    one = re.sub(r'<a href="img/[^"]+">(<img[^>]+>)</a>', r"\1", body)
    open(sys.argv[sys.argv.index("--inline") + 1], "w", encoding="utf-8").write(re.sub(r'src="(img/[^"]+)"', data, one))
print(len(body), "characters")
