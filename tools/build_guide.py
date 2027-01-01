"""Build the user guide: docs/guide/ (one file per chapter, task 0537b) -> one self-contained HTML page (pictures inside).

    ~/venv/bin/python tools/build_guide.py [--out dist/guide/user_guide.html]

The page works offline, can be e-mailed or copied anywhere, and prints well (browser > Print >
Save as PDF). tools/build_release.py puts it inside the extension (fresing_render/guide/) – the
Help menu opens it from there – and next to Install.bat as "User guide.html".

    ~/venv/bin/python tools/build_guide.py --report      (task 0537a: sections behind their function, no picture)

Needs the Python package "markdown" (pip install markdown).
Pictures: docs/img/*.png, made with tools/guide_screens.py from the test models only.

Task 0537a: the page has its own search (box at the top of the contents, Ctrl+K or "/") and folding contents. The rules
live in fresing_render/core/guide_search.py; the page runs the same rules in tools/guide_search.js (inlined here) over
the index this file writes into the page (one JSON block). The words people type that the guide spells otherwise:
docs/SEARCH-WORDS.md. Nothing from outside is in the page.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import html
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from fresing_render.core import guide_search as GS  # noqa: E402
from fresing_render.core import guide_source as GSRC  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
SOURCE = None                          # task 0537b: None = the files of docs/guide/ joined; a path = one .md file
SEARCH_WORDS = os.path.join(ROOT, "docs", "SEARCH-WORDS.md")
SEARCH_JS = os.path.join(ROOT, "tools", "guide_search.js")
PAGE_JS = os.path.join(ROOT, "tools", "guide_page.js")
SIZE_WARN = 15_000_000                 # bytes: the page gets heavy to e-mail above this (the test warns)
INDEX_FILE = "guide_index.json"       # task 0537c: the search index beside it (blender/search_window.INDEX_FILE)
GUIDE_FILE = "user_guide.html"        # the app template's Help menu looks for <extension>/guide/user_guide.html
DEFAULT_OUT = os.path.join(ROOT, "dist", "guide", GUIDE_FILE)


def version() -> str:
    init = open(os.path.join(ROOT, "fresing_render", "__init__.py"), encoding="utf-8").read()
    return re.search(r'__version__\s*=\s*"([^"]+)"', init).group(1)


def read_source(source: str | None = SOURCE) -> str:
    """The guide's text: the files of docs/guide/ joined in order (task 0537b; core/guide_source.py), or one .md file
    (tests). The one place that reads the source."""
    if source is None:
        return GSRC.text(ROOT)
    return open(source, encoding="utf-8").read()


def _base_dir(source: str | None) -> str:
    """Where the pictures' ``img/…`` names are read from: docs/ for the guide's own files."""
    return DOCS if source is None else os.path.dirname(source)


def _embed_images(body: str, base_dir: str) -> tuple[str, list[str]]:
    """src="img/x.png" -> data URI, so the page is one file. Returns the page and the files used."""
    used = []

    def repl(m):
        src = m.group(2)
        if src.startswith(("data:", "http:", "https:")):
            return m.group(0)
        path = os.path.normpath(os.path.join(base_dir, src))
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Picture not found: {src} (looked for {path})")
        used.append(path)
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "svg": "image/svg+xml"}[ext]
        data = base64.b64encode(open(path, "rb").read()).decode("ascii")
        return f'{m.group(1)}"data:{mime};base64,{data}"'

    return re.sub(r'(<img\b[^>]*?\bsrc=)"([^"]+)"', repl, body), used


def _toc(body: str) -> str:
    """Chapters (h2) and their sections (h3) with their anchors, for the contents list (sections since task 0124).
    Printed as it is; on screen the folding contents below take its place (task 0537a)."""
    items = []
    for m in re.finditer(r'<a id="([^"]+)"></a>\s*<h([23])[^>]*>(.*?)</h\2>', body, re.S):
        anchor, level, title = m.group(1), m.group(2), re.sub(r"<[^>]+>", "", m.group(3)).strip()
        cls = "" if level == "2" else ' class="toc3"'
        items.append(f'<li{cls}><a href="#{anchor}">{title}</a></li>')
    return "<ol class=\"toc print\">" + "".join(items) + "</ol>" if items else ""


def _folding_toc(entries: list) -> str:
    """Task 0537a: chapters as folds with their sections inside (by their names, the whole title as the tooltip) – the
    page opens the chapter you read. Every chapter's list fits one screen at 1920 x 1080 (tests/test_user_guide.py)."""
    out, open_ch = ['<ol class="toc fold">'], False
    for e in entries:
        if "alias" in e:
            continue
        a = f'<a href="#{e["id"]}">{html.escape(e["t"])}</a>'
        if e["l"] == 2:
            if open_ch:
                out.append("</ol></details></li>")
            out.append(f'<li><details><summary title="{html.escape(e["t"])}">{a}</summary><ol>')
            open_ch = True
        elif e["l"] == 3:                    # a section by its name ("Colours: the app colour …" → "Colours")
            short = GS.name(e["t"])
            tip = f' title="{html.escape(e["t"])}"' if short != e["t"] else ""
            out.append(f'<li class="toc3"><a href="#{e["id"]}"{tip}>{html.escape(short)}</a></li>')
    if open_ch:
        out.append("</ol></details></li>")
    out.append("</ol>")
    return "".join(out)


def index_entries(body: str) -> tuple[list, list]:
    """Task 0537a: the search index of a built body (pictures still as files) – every section, the names of the
    functions it explains, the own words list. Returns (entries, meanings of the words list that fit no section)."""
    from fresing_render.core import functions as F
    entries = GS.sections(body, GS.function_names(F.FUNCTIONS.values()))
    words_md = open(SEARCH_WORDS, encoding="utf-8").read() if os.path.isfile(SEARCH_WORDS) else ""
    unused = GS.attach_own_words(entries, GS.read_own_words(words_md))
    return entries, unused


SEARCH_BOX = ('<div id="fr-search" role="search"><input id="fr-q" type="search" placeholder="Search the guide" '
              'autocomplete="off" spellcheck="false" aria-label="Search the guide" aria-controls="fr-res">'
              '<kbd class="fr-key">Ctrl+K</kbd></div><div id="fr-res" hidden></div>')


def body_html(md_text: str) -> tuple[str, str]:
    """The guide's text -> (title, page body as HTML, pictures still as files)."""
    import markdown
    md_text = re.sub(r"<!--.*?-->", "", md_text, flags=re.S)        # notes for the chats stay in the source
    # the title line becomes the page header
    title_m = re.match(r"\s*#\s+(.+)\n", md_text)
    title = title_m.group(1).strip() if title_m else "Fresing Render user guide"
    if title_m:
        md_text = md_text[title_m.end():]
    body = markdown.markdown(md_text, extensions=["tables", "sane_lists", "md_in_html"], output_format="html")
    # anchors written as <a id="x"></a> on their own line come out wrapped in <p> (two on top of each other too)
    body = re.sub(r'<p>((?:<a id="[^"]+"></a>\s*)+)</p>', r"\1", body)
    return title, body


def render(md_text: str, base_dir: str, ver: str, date: str) -> tuple[str, list[str]]:
    title, body = body_html(md_text)
    entries, _unused = index_entries(body)
    body, used = _embed_images(body, base_dir)
    script = (GS.page_index_block(entries) + "\n<script>\n" + open(SEARCH_JS, encoding="utf-8").read()
              + open(PAGE_JS, encoding="utf-8").read() + "</script>")
    page = PAGE.format(title=html.escape(title), version=html.escape(ver), date=html.escape(date),
                       toc=_toc(body), fold=_folding_toc(entries), search=SEARCH_BOX, body=body, script=script)
    return page, used


def build(out_path: str = DEFAULT_OUT, source: str | None = SOURCE) -> str:
    try:
        import markdown  # noqa: F401
    except ImportError:
        sys.exit("The user guide needs the Python package 'markdown': ~/venv/bin/pip install markdown")
    text = read_source(source)
    today = datetime.date.today()
    date = f"{today.day} {today:%B %Y}"
    page, _used = render(text, _base_dir(source), version(), date)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    # task 0537c: the same index beside the page, for the app's own search (Fresing > Search…): read in a few ms
    # instead of reading a page of 11 MB
    with open(os.path.join(os.path.dirname(os.path.abspath(out_path)), INDEX_FILE), "w", encoding="utf-8") as f:
        json.dump(GS.read_page_index(page), f, ensure_ascii=False, separators=(",", ":"))
    return out_path


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{
  --bg: #ffffff; --text: #1f2328; --muted: #59636e; --line: #d8dee4; --accent: #2f6fc0;
  --tip: #eef5fd; --tip-line: #2f6fc0; --warn: #fdf4e3; --warn-line: #c27c0e; --code: #f2f4f7;
}}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg: #17191c; --text: #e6e8eb; --muted: #a0a8b2; --line: #33383f; --accent: #6aa5ef;
          --tip: #1b2735; --tip-line: #6aa5ef; --warn: #2e2618; --warn-line: #d9a24a; --code: #24282e; }}
}}
* {{ box-sizing: border-box; }}
html {{ scroll-padding-top: 16px; }}
body {{ margin: 0; background: var(--bg); color: var(--text);
       font: 16px/1.55 "Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif; }}
.wrap {{ display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 36px; max-width: 1220px;
        margin: 0 auto; padding: 32px 24px 80px; }}
nav {{ position: sticky; top: 24px; align-self: start; max-height: calc(100vh - 48px); overflow: auto; }}
nav .brand {{ font-weight: 700; font-size: 18px; margin: 0 0 2px; }}
nav .meta {{ color: var(--muted); font-size: 13px; margin: 0 0 4px; }}
.toc {{ list-style: none; padding: 0; margin: 0; border-left: 2px solid var(--line); }}
.toc li a {{ display: block; padding: 5px 0 5px 14px; color: var(--muted); text-decoration: none; font-size: 15px; }}
.toc li a:hover {{ color: var(--accent); }}
.toc li.toc3 a {{ padding: 2px 0 2px 28px; font-size: 13px; }}
main {{ min-width: 0; }}
h1 {{ font-size: 34px; line-height: 1.2; margin: 0 0 6px; }}
.sub {{ color: var(--muted); margin: 0 0 28px; }}
h2 {{ font-size: 26px; margin: 56px 0 14px; padding-top: 18px; border-top: 1px solid var(--line); clear: both; }}
h3 {{ font-size: 19px; margin: 30px 0 10px; clear: both; }}
p, li {{ max-width: 70ch; }}
a {{ color: var(--accent); }}
ol, ul {{ padding-left: 1.4em; }}
li {{ margin: 4px 0; }}
li > ul, li > ol {{ margin-top: 4px; }}
kbd {{ font: 13px/1 ui-monospace, Consolas, monospace; padding: 2px 6px; border: 1px solid var(--line);
       border-bottom-width: 2px; border-radius: 4px; background: var(--code); white-space: nowrap; }}
code {{ font: 14px ui-monospace, Consolas, monospace; background: var(--code); padding: 1px 5px; border-radius: 4px;
        white-space: nowrap; }}
b, strong {{ font-weight: 650; }}
img {{ max-width: 100%; height: auto; border-radius: 6px; }}
img.panel {{ float: right; width: 330px; margin: 4px 0 20px 28px; box-shadow: 0 1px 6px rgba(0,0,0,.25); }}
img.wide {{ display: block; width: 100%; margin: 14px 0 22px; box-shadow: 0 1px 6px rgba(0,0,0,.25); }}
img.small {{ display: block; width: 440px; margin: 10px 0 18px; box-shadow: 0 1px 6px rgba(0,0,0,.25); }}
main img {{ cursor: zoom-in; }}
#zoom {{ position: fixed; inset: 0; z-index: 10; display: flex; align-items: flex-start; justify-content: center;
        overflow: auto; padding: 24px; background: rgba(0, 0, 0, .86); cursor: zoom-out; }}
#zoom[hidden] {{ display: none; }}
#zoom img {{ max-width: none; width: auto; float: none; margin: auto; box-shadow: none; cursor: zoom-out; }}
blockquote {{ margin: 16px 0; padding: 10px 16px; background: var(--tip); border-left: 4px solid var(--tip-line);
             border-radius: 0 6px 6px 0; max-width: 70ch; }}
blockquote p {{ margin: 6px 0; }}
blockquote.warn {{ background: var(--warn); border-left-color: var(--warn-line); }}
table {{ border-collapse: collapse; margin: 14px 0 22px; font-size: 15px; }}
th, td {{ border: 1px solid var(--line); padding: 6px 10px; text-align: left; vertical-align: top; }}
th {{ background: var(--code); }}
@media (max-width: 900px) {{
  .wrap {{ grid-template-columns: 1fr; gap: 0; padding: 20px 16px 60px; }}
  nav {{ position: static; max-height: none; margin-bottom: 18px; }}
  img.panel {{ float: none; display: block; width: 100%; max-width: 360px; margin: 10px 0 18px; }}
}}
/* task 0537a: the search box, its results and the folding contents */
#fr-search {{ position: relative; margin: 0 0 10px; }}
#fr-q {{ width: 100%; font: inherit; font-size: 15px; padding: 7px 62px 7px 30px; border: 1px solid var(--line);
  border-radius: 8px; background: var(--bg); color: var(--text); }}
#fr-q:focus {{ outline: 2px solid var(--accent); outline-offset: -1px; }}
#fr-search::before {{ content: "\\2315"; position: absolute; left: 9px; top: 5px; font-size: 18px; color: var(--muted); }}
#fr-search .fr-key {{ position: absolute; right: 8px; top: 8px; font-size: 11px; color: var(--muted); pointer-events: none; }}
#fr-q:not(:placeholder-shown) + .fr-key {{ display: none; }}
#fr-q:not(:placeholder-shown) {{ padding-right: 10px; }}
#fr-res {{ position: fixed; z-index: 20; width: min(660px, calc(100vw - 32px)); max-height: 72vh; overflow: auto;
  background: var(--bg); border: 1px solid var(--line); border-radius: 10px; box-shadow: 0 8px 28px rgba(0,0,0,.28); }}
#fr-res[hidden] {{ display: none; }}
#fr-res a {{ display: grid; grid-template-columns: 1fr 104px; gap: 12px; padding: 10px 12px; text-decoration: none;
  color: var(--text); border-bottom: 1px solid var(--line); }}
#fr-res a.sel, #fr-res a:hover {{ background: var(--tip); }}
#fr-res .p {{ font-size: 12px; color: var(--muted); }}
#fr-res .t {{ font-weight: 650; font-size: 15px; }}
#fr-res .s {{ font-size: 13px; color: var(--muted); max-width: none; }}
#fr-res mark {{ background: #ffe58a; color: #000; border-radius: 2px; }}
#fr-res img {{ width: 104px; height: 70px; object-fit: cover; object-position: top left; border-radius: 4px; cursor: pointer; }}
#fr-res .none, #fr-res .also {{ padding: 9px 12px; color: var(--muted); font-size: 14px; border-bottom: 1px solid var(--line); }}
#fr-res .also b {{ color: var(--text); }}
#fr-res .hint {{ padding: 6px 12px; font-size: 12px; color: var(--muted); }}
.toc.print {{ display: none; }}
.toc.fold ol {{ list-style: none; padding: 0; margin: 0 0 4px; }}
.toc.fold summary {{ list-style: none; cursor: pointer; display: flex; align-items: baseline; }}
.toc.fold summary::-webkit-details-marker {{ display: none; }}
.toc.fold summary::before {{ content: "\\25B8"; font-size: 10px; color: var(--muted); padding-left: 6px; width: 14px; flex: none; }}
.toc.fold details[open] > summary::before {{ content: "\\25BE"; }}
.toc.fold summary a {{ padding-left: 4px; flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
/* task 0727 (0668 BC 9): a section row is 15 px, not 17: the longest chapter (5 Scene) had one row to spare */
.toc.fold li a {{ padding-top: 1px; padding-bottom: 1px; font-size: 13px; line-height: 15px; }}
.toc.fold li.toc3 a {{ padding: 0 0 0 30px; font-size: 12.5px; line-height: 14px; white-space: nowrap;
                      overflow: hidden; text-overflow: ellipsis; }}
/* task 0879b: 3 px between two section rows, not 4: 4 Motion with its 27 sections was 17 px too tall for one screen */
.toc.fold li.toc3 {{ margin: 3px 0; }}
/* 1040d: fit the longer Motion chapter on a 1080p screen without shrinking the letters. */
@media screen and (min-width: 1000px) and (max-height: 1180px) {{
  .toc.fold > li, .toc.fold li.toc3 {{ margin: 1px 0; }}
}}
.toc li a.here {{ color: var(--accent); font-weight: 650; }}
.toc li.toc3 a.here {{ background: var(--tip); border-radius: 0 4px 4px 0; }}
h2.flash, h3.flash, h4.flash {{ animation: fr-flash 1.6s; }}
@keyframes fr-flash {{ 0% {{ background: #ffe58a; }} 100% {{ background: transparent; }} }}
@media print {{
  :root {{ --bg: #fff; --text: #000; }}
  .wrap {{ display: block; padding: 0; max-width: none; }}
  nav {{ position: static; max-height: none; overflow: visible; }}
  #zoom, #fr-search, #fr-res, .toc.fold {{ display: none !important; }}
  .toc.print {{ display: block; }}
  h2 {{ break-before: page; border-top: none; }}
  img {{ break-inside: avoid; box-shadow: none; }}
  a {{ color: inherit; text-decoration: none; }}
}}
</style>
</head>
<body>
<div class="wrap">
<nav>
<p class="brand">Fresing Render</p>
<p class="meta">User guide · version {version}</p>
{search}
{fold}
{toc}
</nav>
<main>
<h1>{title}</h1>
<p class="sub">For Fresing Render {version} · made {date}</p>
{body}
</main>
</div>
<div id="zoom" hidden><img alt=""></div>
<script>
// a click on a picture shows it at full size; a click or Esc closes it
(function () {{
  var zoom = document.getElementById("zoom"), big = zoom.querySelector("img");
  document.querySelectorAll("main img").forEach(function (img) {{
    img.title = "Click to enlarge";
    img.addEventListener("click", function () {{ big.src = img.src; big.alt = img.alt; zoom.hidden = false; }});
  }});
  zoom.addEventListener("click", function () {{ zoom.hidden = true; }});
  document.addEventListener("keydown", function (e) {{ if (e.key === "Escape") zoom.hidden = true; }});
}})();
</script>
{script}
</body>
</html>
"""


def _changelog_dates() -> dict:
    months = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                                          "Dec"), 1)}
    text = open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8").read()
    return {m.group(1): datetime.date(int(m.group(4)), months[m.group(3)], int(m.group(2)))
            for m in re.finditer(r"^## (\d+\.\d+\.\d+) – (\d+) (\w{3})\w* (\d{4})", text, re.M)}


def _blame(path: str, *, rev: str | None = None, contents: str | None = None) -> list:
    """[(commit, date)] per line of ``path`` (git blame); with ``contents``: those lines blamed as an edit of ``path``
    at ``rev``. [] without the git history."""
    import subprocess
    cmd = ["git", "blame", "--line-porcelain"] + (["--contents", "-"] if contents is not None else []) + \
        ([rev] if rev else []) + ["--", os.path.relpath(path, ROOT)]
    try:
        raw = subprocess.run(cmd, cwd=ROOT, input=contents, capture_output=True, text=True, encoding="utf-8",
                             check=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    out, sha = [], ""
    for ln in raw.split("\n"):
        if re.match(r"[0-9a-f]{40} ", ln):
            sha = ln[:40]
        elif ln.startswith("committer-time "):
            out.append((sha, datetime.date.fromtimestamp(int(ln.split()[1]))))
    return out


def _split_commit() -> str:
    """The commit that split docs/USER-GUIDE.md into docs/guide/ (task 0537b), "" when not in the history."""
    import subprocess
    try:
        return subprocess.run(["git", "log", "-1", "--format=%H", "--diff-filter=D", "--", "docs/USER-GUIDE.md"],
                              cwd=ROOT, capture_output=True, text=True, check=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _line_dates(source: str | None) -> list:
    """The commit date of every line of the guide's source (git blame), [] without the git history. Task 0537b: the
    guide's files one by one, in the order of the joined text; a line last touched by the split itself takes its date
    from the old docs/USER-GUIDE.md (the joined text blamed as an edit of it just before the split)."""
    if source is not None:
        return [d for _s, d in _blame(source)]
    per_file, out = {}, []
    for path, n in GSRC.line_map(ROOT):
        if path not in per_file:
            per_file[path] = _blame(path)
        rows = per_file[path]
        if len(rows) < n:
            return []                       # a file not committed yet: no history to compare
        out.append(rows[n - 1])
    split = _split_commit()
    if split and any(sha == split for sha, _d in out):
        old = _blame(os.path.join(ROOT, "docs", "USER-GUIDE.md"), rev=split + "^", contents=GSRC.text(ROOT))
        if len(old) == len(out):
            out = [o if sha == split else (sha, d) for (sha, d), o in zip(out, old)]
    return [d for _s, d in out]


def report(source: str | None = SOURCE) -> str:
    """Task 0537a, ``--report`` (never fails): the sections older than the last change of a function they explain
    (its ``changed=``, else ``since=``, by the CHANGELOG's date; 2 days of slack – a task edits the guide before its
    merge), and the chapters and sections with no picture in them or their sub-sections."""
    from fresing_render.core import functions as F
    text = read_source(source)
    _title, body = body_html(text)
    entries = [e for e in index_entries(body)[0] if "alias" not in e]
    lines = text.split("\n")
    at = {}
    for n, ln in enumerate(lines):
        m = re.match(r'\s*<a id="([^"]+)"></a>\s*$', ln)
        if m:
            at.setdefault(m.group(1), n)
    out = []
    dates, blame = _changelog_dates(), _line_dates(source)
    order = [e for e in entries if e["id"] in at]
    behind = []
    if not blame:
        out.append("Sections behind their function: needs the git history (git fetch --unshallow origin main).")
    else:
        for k, e in enumerate(order):
            end = len(lines)
            for e2 in order[k + 1:]:
                if e2["l"] <= e["l"] or e["l"] == GS.SPOT:
                    end = at[e2["id"]]
                    break
            e["_last"] = max(blame[at[e["id"]]:end] or [datetime.date.min])
        last = {e["id"]: e.get("_last") for e in order}
        for f in F.FUNCTIONS.values():
            v = f.changed or f.since
            if f.guide in last and v in dates and last[f.guide] and (dates[v] - last[f.guide]).days > 2:
                behind.append(f"  {f.guide:28s} {f.id:34s} {v} ({dates[v]}), section last edited {last[f.guide]}")
        out.append(f"Sections behind their function ({len(behind)}): the function changed after its section was "
                   "last edited – read the section, bring it up to date:")
        out += sorted(behind) or ["  none"]
    bare = []
    for k, e in enumerate(entries):
        if e["l"] not in (2, 3):
            continue
        sub = [e]
        for e2 in entries[k + 1:]:
            if e2["l"] <= e["l"]:
                break
            sub.append(e2)
        if not any(x.get("img") for x in sub) and "<img" not in "".join(x["x"] for x in sub):
            bare.append(f"  {e['id']:28s} {e['t'][:70]}")
    out.append(f"Chapters and sections without a picture ({len(bare)}):")
    out += bare or ["  none"]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the user guide (one HTML page with the pictures inside)")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--report", action="store_true", help="list sections behind their function and sections "
                    "without a picture (builds nothing, never fails)")
    args = ap.parse_args(argv)
    if args.report:
        try:
            print(report())
        except Exception as e:  # noqa: BLE001 – a report never fails the caller
            print("The report could not be made:", e)
        return 0
    path = build(args.out)
    print("user guide:", path, f"({os.path.getsize(path) / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
