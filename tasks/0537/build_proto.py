"""Task 0537: prototypes of the user guide with search (findings only – the real build stays tools/build_guide.py).

    ~/venv/bin/python tasks/0537/build_proto.py a <out.html> --minisearch <minisearch dist/umd/index.js>
    ~/venv/bin/python tasks/0537/build_proto.py b <out folder> --minisearch <...>
    ~/venv/bin/python tasks/0537/build_proto.py index <out.json>

a  = route A: today's one page + a search box over the contents column + a folding contents list that follows
     the reading place. The search index is built in (a JSON block in the page); the search engine is MiniSearch
     (MIT, https://github.com/lucaong/minisearch), started at the first key press. Works from file://, offline.
b  = route B: a small offline site – one page per chapter, the pictures as files, the index as a script file (file://
     cannot fetch JSON), index.html#anchor jumps to the right chapter page (old links keep working).
index = the section index alone (route C reads it: tasks/0537/app_search.py).

The whole guide is used (not a slice): building it costs nothing and gives the real sizes.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import build_guide as BG  # noqa: E402

HEAD = re.compile(r'<a id="([^"]+)"></a>\s*<h([234])[^>]*>(.*?)</h\2>', re.S)

# a few words people type that the guide spells otherwise (a real build would keep this list in the guide's notes)
SYNONYMS = {
    "turntable": "spin rotate 360 turn around", "poses": "explode exploded view", "decals": "logo sticker text",
    "material-picker": "colour color paint", "looks": "colour color paint material", "animation": "video movie film",
    "queue": "background batch overnight", "hoses": "cable chain flexible", "cables": "rope wire",
    "drums": "winch reel spool rope wire", "first-render": "picture image render", "image-size": "resolution 4k",
    "renders-folder": "output saved", "cnc": "gcode nc program", "export-mesh": "stl obj gltf",
}


MS_NOTICE = ("/*! MiniSearch 7.2.0 – https://github.com/lucaong/minisearch – Copyright 2022 Luca Ongaro – MIT licence: "
             "permission is granted, free of charge, to use, copy, modify, merge, publish, distribute, sublicense and/or "
             "sell copies, provided this notice is included. THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY "
             "KIND. */\n")


def plain(fragment: str) -> str:
    t = re.sub(r"<img\b[^>]*>", " ", fragment)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def sections(body: str) -> list[dict]:
    """The guide's sections from the built body: anchor, level, title, chapter, path, text, first picture or not."""
    from fresing_render.core import functions as F
    fnames = {}
    for f in F.FUNCTIONS.values():
        if f.guide:
            fnames.setdefault(f.guide, []).append(f.title)
    heads = list(HEAD.finditer(body))
    out, chapter, h3 = [], "", ""
    for k, m in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(body)
        level, title = int(m.group(2)), plain(m.group(3))
        if level == 2:
            chapter, h3 = title, ""
        elif level == 3:
            h3 = title
        path = [chapter] + ([h3] if level == 4 and h3 else [])
        frag = body[m.end():end]
        out.append({"id": m.group(1), "l": level, "t": title, "c": chapter, "p": " › ".join(path),
                    "k": " ".join(fnames.get(m.group(1), [])) + " " + SYNONYMS.get(m.group(1), ""),
                    "x": plain(frag), "img": "<img" in frag})
    return out


def built_body():
    md = open(BG.SOURCE, encoding="utf-8").read()
    page, _ = BG.render(md, os.path.dirname(BG.SOURCE), BG.version(), "4 December 2026")
    return page


CSS = """
#fr-search { position: relative; margin: 0 0 14px; }
#fr-q { width: 100%; font: inherit; font-size: 15px; padding: 8px 10px 8px 32px; border: 1px solid var(--line);
  border-radius: 8px; background: var(--bg); color: var(--text); }
#fr-search::before { content: "\\2315"; position: absolute; left: 10px; top: 6px; font-size: 18px; color: var(--muted); }
#fr-res { position: fixed; z-index: 20; top: 112px; left: max(24px, calc((100vw - 1180px) / 2 + 24px)); width: 640px; max-height: 70vh; overflow: auto;
  background: var(--bg); border: 1px solid var(--line); border-radius: 10px; box-shadow: 0 8px 28px rgba(0,0,0,.25); }
#fr-res[hidden] { display: none; }
#fr-res a { display: grid; grid-template-columns: 1fr 96px; gap: 10px; padding: 10px 12px; text-decoration: none;
  color: var(--text); border-bottom: 1px solid var(--line); }
#fr-res a.sel, #fr-res a:hover { background: var(--tip); }
#fr-res .p { font-size: 12px; color: var(--muted); }
#fr-res .t { font-weight: 650; font-size: 15px; }
#fr-res .s { font-size: 13px; color: var(--muted); }
#fr-res mark { background: #ffe58a; color: #000; border-radius: 2px; }
#fr-res img { width: 96px; height: 64px; object-fit: cover; object-position: top left; border-radius: 4px; }
#fr-res .none { padding: 12px; color: var(--muted); }
#fr-res .hint { padding: 6px 12px; font-size: 12px; color: var(--muted); }
.toc details > summary { list-style: none; cursor: pointer; }
.toc details > summary::-webkit-details-marker { display: none; }
.toc details > summary a::before { content: "\\25B8  "; font-size: 11px; }
.toc details[open] > summary a::before { content: "\\25BE  "; }
.toc li a.here { color: var(--accent); font-weight: 650; }
h2.flash, h3.flash, h4.flash { animation: flash 1.6s; }
@keyframes flash { 0% { background: #ffe58a; } 100% { background: transparent; } }
"""

JS = r"""
(function () {
  var q = document.getElementById("fr-q"), res = document.getElementById("fr-res"), ms = null, sel = 0, hits = [];
  var page = window.FR_PAGE || function (id) { return "#" + id; };
  function idx() {
    if (ms) return ms;
    var t0 = performance.now(), data = window.FR_INDEX || JSON.parse(document.getElementById("fr-index").textContent);
    var stop = {a: 1, an: 1, the: 1, of: 1, to: 1, in: 1, on: 1, my: 1, i: 1, how: 1, do: 1, does: 1, is: 1, are: 1,
      where: 1, what: 1, can: 1, it: 1, and: 1, or: 1, with: 1, for: 1};
    ms = new MiniSearch({ idField: "id", fields: ["t", "k", "x"], storeFields: ["t", "p", "x", "img", "l"],
      processTerm: function (w) { w = w.toLowerCase(); return stop[w] ? null : w; },
      searchOptions: { boost: { t: 4, k: 3 }, prefix: true, fuzzy: 0.2, combineWith: "AND" } });
    ms.addAll(data);
    window.FR_INDEX_MS = Math.round(performance.now() - t0);
    return ms;
  }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]; }); }
  function snippet(text, terms) {
    var low = text.toLowerCase(), at = -1;
    for (var i = 0; i < terms.length && at < 0; i++) at = low.indexOf(terms[i].toLowerCase());
    var a = Math.max(0, at - 60), s = (a ? "… " : "") + text.substr(a, 170) + (text.length > a + 170 ? " …" : "");
    s = esc(s);
    terms.forEach(function (w) { if (w.length > 1) s = s.replace(new RegExp("(" + w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig"), "<mark>$1</mark>"); });
    return s;
  }
  function picture(id) {
    if (!window.FR_THUMB) {                     // route A: the section's first picture is in this page
      var a = document.getElementById(id), el = a, n = 0;
      while (el && n < 80) { el = el.nextElementSibling; n++;
        if (!el || (/^H[234]$/.test(el.tagName) && n > 1) || (el.tagName === "A" && el.id)) break;
        var img = el.tagName === "IMG" ? el : el.querySelector && el.querySelector("img");
        if (img) return img.src; }
      return "";
    }
    return window.FR_THUMB[id] || "";
  }
  function show() {
    var text = q.value.trim();
    if (!text) { res.hidden = true; return; }
    var t0 = performance.now();
    hits = idx().search(text);
    if (!hits.length) hits = idx().search(text, { combineWith: "OR" });
    hits = hits.slice(0, 12);
    var ms_ = Math.round(performance.now() - t0);
    sel = 0;
    if (!hits.length) { res.innerHTML = '<div class="none">Nothing found for “' + esc(text) + '”. Try another word.</div>'; res.hidden = false; return; }
    res.innerHTML = hits.map(function (h, i) {
      var terms = h.terms.concat(text.split(/\s+/)), pic = picture(h.id);
      return '<a href="' + page(h.id) + '" data-id="' + h.id + '"' + (i === sel ? ' class="sel"' : "") + '><div><div class="p">' + esc(h.p) +
        '</div><div class="t">' + esc(h.t) + '</div><div class="s">' + snippet(h.x, terms) + '</div></div>' +
        (pic ? '<img src="' + pic + '" alt="">' : "<span></span>") + "</a>";
    }).join("") + '<div class="hint">' + hits.length + " sections · " + ms_ + " ms · ↑↓ to choose, Enter to open, Esc to close</div>";
    res.hidden = false;
  }
  function go(id, href) {
    res.hidden = true;
    if (href && href.charAt(0) !== "#") { location.href = href; return; }
    location.hash = id;
    var a = document.getElementById(id), h = a && a.nextElementSibling;
    if (h) { h.classList.remove("flash"); void h.offsetWidth; h.classList.add("flash"); }
  }
  q.addEventListener("input", show);
  q.addEventListener("focus", function () { idx(); if (q.value) show(); });
  q.addEventListener("keydown", function (e) {
    var items = res.querySelectorAll("a");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); if (!items.length) return;
      items[sel].classList.remove("sel"); sel = (sel + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length;
      items[sel].classList.add("sel"); items[sel].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && items.length) { e.preventDefault(); go(items[sel].dataset.id, items[sel].getAttribute("href")); }
    else if (e.key === "Escape") { res.hidden = true; q.blur(); }
  });
  res.addEventListener("click", function (e) {
    var a = e.target.closest("a"); if (!a) return; e.preventDefault(); go(a.dataset.id, a.getAttribute("href"));
  });
  document.addEventListener("keydown", function (e) {
    if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && document.activeElement !== q)) { e.preventDefault(); q.focus(); q.select(); }
  });
  document.addEventListener("click", function (e) { if (!e.target.closest("#fr-search")) res.hidden = true; });
  // the contents follow the reading place: the chapter you read is open, its section marked
  var links = Array.prototype.slice.call(document.querySelectorAll(".toc a[href^='#']")), marks = links.map(function (l) {
    return document.getElementById(l.getAttribute("href").slice(1)); });
  var ticking = false;
  window.addEventListener("scroll", function () {
    if (ticking) return; ticking = true;
    requestAnimationFrame(function () {
      ticking = false; var best = -1;
      for (var i = 0; i < marks.length; i++) { if (marks[i] && marks[i].getBoundingClientRect().top < 120) best = i; else if (marks[i]) break; }
      links.forEach(function (l, i) { l.classList.toggle("here", i === best); });
      if (best >= 0) { var d = links[best].closest("details"); if (d && !d.open) { document.querySelectorAll(".toc details[open]").forEach(function (o) { o.open = false; }); d.open = true; } }
    });
  }, { passive: true });
})();
"""


def folding_toc(secs: list[dict], href=lambda s: "#" + s["id"]) -> str:
    """Chapters as folds, their sections inside (only the reading chapter open)."""
    out, open_ch = ['<ol class="toc">'], False
    for s in secs:
        if s["l"] == 2:
            if open_ch:
                out.append("</ol></details></li>")
            out.append(f'<li><details><summary><a href="{href(s)}">{html.escape(s["t"])}</a></summary><ol class="toc">')
            open_ch = True
        elif s["l"] == 3:
            out.append(f'<li class="toc3"><a href="{href(s)}">{html.escape(s["t"])}</a></li>')
    if open_ch:
        out.append("</ol></details></li>")
    out.append("</ol>")
    return "".join(out)


SEARCH_BOX = ('<div id="fr-search"><input id="fr-q" type="search" placeholder="Search the guide  (Ctrl+K)" '
              'autocomplete="off" aria-label="Search the guide"><div id="fr-res" hidden></div></div>')


def slice_page(page: str, keep: tuple) -> str:
    """Only the chapters whose anchors are in ``keep`` (the committed prototype: tasks/0537/proto_a_slice.html)."""
    a, b = page.index("<main>"), page.index("</main>")
    body = page[a:b]
    heads = [m for m in HEAD.finditer(body) if m.group(2) == "2"]
    parts = [body[:heads[0].start()].split("</h1>")[0] + "</h1>"]
    for k, m in enumerate(heads):
        if m.group(1) in keep:
            parts.append(body[m.start():heads[k + 1].start() if k + 1 < len(heads) else len(body)])
    return page[:a] + "".join(parts) + page[b:]


def route_a(out: str, minisearch: str, keep: tuple = ()) -> None:
    page = built_body()
    if keep:
        page = slice_page(page, keep)
    body = page[page.index("<main>"):page.index("</main>")]
    secs = sections(body)
    index = [{k: v for k, v in s.items()} for s in secs]
    page = re.sub(r'<ol class="toc">.*?</ol>\s*</nav>', lambda m: SEARCH_BOX + folding_toc(secs) + "</nav>", page,
                  count=1, flags=re.S)
    page = page.replace("</style>", CSS + "</style>", 1)
    lib = MS_NOTICE + open(minisearch, encoding="utf-8").read()
    data = json.dumps(index, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = page.replace("</body>", f'<script type="application/json" id="fr-index">{data}</script>\n'
                                   f"<script>{lib}</script>\n<script>{JS}</script>\n</body>", 1)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8").write(page)
    print("route A:", out, f"{os.path.getsize(out) / 1e6:.2f} MB; index {len(data) / 1e6:.2f} MB, {len(index)} sections;"
          f" search engine {len(lib) / 1e3:.0f} kB")


def route_b(out: str, minisearch: str) -> None:
    md = open(BG.SOURCE, encoding="utf-8").read()
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    import markdown
    body = markdown.markdown(md, extensions=["tables", "sane_lists", "md_in_html"], output_format="html")
    body = re.sub(r'<p>(<a id="[^"]+"></a>)</p>', r"\1", body)
    title_end = body.index("</h1>") + 5
    intro, body = body[:title_end], body[title_end:]
    secs = sections(body)
    chap_at = [m for m in HEAD.finditer(body) if m.group(2) == "2"]
    front = body[:chap_at[0].start()]
    pages, where = [], {}
    for k, m in enumerate(chap_at):
        end = chap_at[k + 1].start() if k + 1 < len(chap_at) else len(body)
        name = f"{k + 1:02d}-{m.group(1)}.html"
        pages.append((name, plain(m.group(3)), body[m.start():end]))
        for a in re.findall(r'<a id="([^"]+)"></a>', body[m.start():end]):
            where[a] = name
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "img"))
    for f in os.listdir(os.path.join(ROOT, "docs", "img")):
        shutil.copy(os.path.join(ROOT, "docs", "img", f), os.path.join(out, "img", f))
    style = re.search(r"<style>(.*?)</style>", BG.PAGE, re.S).group(1).replace("{{", "{").replace("}}", "}")
    open(os.path.join(out, "guide.css"), "w", encoding="utf-8").write(style + CSS)
    open(os.path.join(out, "minisearch.js"), "w", encoding="utf-8").write(MS_NOTICE + open(minisearch, encoding="utf-8").read())
    thumbs = {}
    for s in secs:
        frag_page = next(p for p in pages if p[0] == where.get(s["id"]))
        i = frag_page[2].find(f'<a id="{s["id"]}"></a>')
        j = frag_page[2].find('<a id="', i + 5)
        pic = re.search(r'src="(img/[^"]+)"', frag_page[2][i:j if j > 0 else None])
        if pic:
            thumbs[s["id"]] = pic.group(1)
    data = json.dumps(secs, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(out, "search-index.js"), "w", encoding="utf-8").write(
        f"window.FR_INDEX={data};\nwindow.FR_WHERE={json.dumps(where)};\nwindow.FR_THUMB={json.dumps(thumbs)};\n"
        "window.FR_PAGE=function(id){return (FR_WHERE[id]||'index.html')+'#'+id;};\n")

    def href(s):
        return where.get(s["id"], "index.html") + "#" + s["id"]

    toc = folding_toc(secs, href)
    ver = BG.version()

    def shell(title, main, extra=""):
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
                f'content="width=device-width, initial-scale=1"><title>{html.escape(title)} – Fresing Render user guide'
                f'</title><link rel="stylesheet" href="guide.css"></head><body><div class="wrap"><nav>'
                f'<p class="brand"><a href="index.html" style="color:inherit;text-decoration:none">Fresing Render</a></p>'
                f'<p class="meta">User guide · version {ver}</p>{SEARCH_BOX}{toc}</nav><main>{main}</main></div>'
                f'<script src="search-index.js"></script><script src="minisearch.js"></script>'
                f'<script>{extra}{JS}</script></body></html>')

    # index.html#anchor (old links, the app's open_guide) goes on to the chapter page that holds it
    redirect = ("(function(){var h=location.hash.slice(1);if(h&&window.FR_WHERE&&FR_WHERE[h])"
                "location.replace(FR_WHERE[h]+'#'+h);})();")
    cards = "".join(f'<li><a href="{n}">{html.escape(t)}</a></li>' for n, t, _ in pages)
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(
        shell("Contents", intro + front + f"<h2>Chapters</h2><ol>{cards}</ol>", redirect))
    for k, (name, title, frag) in enumerate(pages):
        frag = re.sub(r'href="#([^"]+)"', lambda m: f'href="{where.get(m.group(1), "")}#{m.group(1)}"', frag)
        nxt = (f'<p style="margin-top:48px"><a href="{pages[k + 1][0]}">Next: {html.escape(pages[k + 1][1])} →</a></p>'
               if k + 1 < len(pages) else "")
        open(os.path.join(out, name), "w", encoding="utf-8").write(shell(title, frag + nxt))
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(out) for f in fs)
    big = max((os.path.getsize(os.path.join(out, n)), n) for n, _, _ in pages)
    print(f"route B: {out} – {len(pages)} chapter pages + index, {total / 1e6:.1f} MB in all; biggest page {big[1]} "
          f"{big[0] / 1e3:.0f} kB; search-index.js {os.path.getsize(os.path.join(out, 'search-index.js')) / 1e3:.0f} kB")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("route", choices=("a", "b", "index"))
    ap.add_argument("out")
    ap.add_argument("--minisearch", default="")
    ap.add_argument("--slice", default="", help="route a: only these chapters, e.g. start,motion")
    a = ap.parse_args(argv)
    if a.route == "a":
        route_a(a.out, a.minisearch, tuple(x for x in a.slice.split(",") if x))
    elif a.route == "b":
        route_b(a.out, a.minisearch)
    else:
        page = built_body()
        secs = sections(page[page.index("<main>"):page.index("</main>")])
        json.dump(secs, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
        print("index:", a.out, len(secs), "sections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
