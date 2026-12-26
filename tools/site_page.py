"""The page on which the owner looks at the building-site machines (task 0891g): every machine from two corners, close, moved and in grey, with its sizes and the real ones to compare.

    ~/venv/bin/python tools/site_page.py pictures [bulldozer dozer_old …]     the pictures, of all or of these machines and files (one Blender at a time, ~5 s each)
    ~/venv/bin/python tools/site_page.py page                       tasks/0891_page/g/index.html

What is shown stands in ``tasks/0891_page/g/shots.json``: [{"id", "title", "text", "sizes": [[…], …], "links": [[name, url, more]], "shots": [[file, words, kind, size, "choice=x,…",
"move=y,…", shot or "at to lens height/width", "" | "grey" | "near"]]}]. No picture of a real machine is on the page, only links."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FOLDER = os.path.join(ROOT, "tasks", "0891_page", "g")


def shown() -> list:
    with open(os.path.join(FOLDER, "shots.json"), encoding="utf-8") as f:
        return json.load(f)


def pictures(only=()):
    jobs = defaultdict(list)
    for m in shown():
        for name, _words, kind, size, more, pose, shot, how in m["shots"]:
            if only and m["id"] not in only and name not in only:
                continue
            jobs[kind, size, more, pose, how].append((name, shot))
    out = os.path.join(FOLDER, "img")
    os.makedirs(out, exist_ok=True)
    for (kind, size, more, pose, how), shots in jobs.items():
        a = [sys.executable, os.path.join(ROOT, "tools", "earth_sheet.py"), kind, "--size", size, "--set", more, "--pose", pose, "--width", "760", "--samples", "20", "--out", out, "--tag", "new"]
        a += ["--grey"] if how == "grey" else ["--level", how] if how else []
        cams = [s for _n, s in shots if " " in s]
        a += ["--shots", ",".join(s for _n, s in shots if " " not in s)] + [q for c in cams for q in ("--cam", c)]
        r = subprocess.run(a, capture_output=True, text=True)
        for name, s in shots:
            f = os.path.join(out, "_".join(x for x in ("new", how if how not in ("", "grey") else "", "grey" if how == "grey" else "", s if " " not in s else f"cam{cams.index(s)}") if x) + ".jpg")
            if not os.path.isfile(f):
                sys.exit(f"{name}: no picture\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
            os.replace(f, os.path.join(out, name + ".jpg"))
        print(kind, size, more, pose, len(shots), flush=True)


def table(rows) -> str:
    from html import escape as e
    if not rows:
        return ""
    head, *body = rows
    return f'<table><thead><tr>{"".join(f"<th>{e(c)}</th>" for c in head)}</tr></thead><tbody>{"".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in body)}</tbody></table>'


def page():
    from tools import machine_page as P
    intro = ("<p>The machines of the building site, drawn after real ones: their sizes, proportions and the way they are built. Colours, badges and shapes of the covers are ours.</p>"
             "<p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. Nothing of this is in the app yet.</p>")
    sections = [(m["id"], m["title"], P.e(m["text"]), P.pictures(FOLDER, [(s[0], s[1]) for s in m["shots"]], "two") + table(m.get("sizes"))) for m in shown()]
    links = [tuple(q) for m in shown() for q in m.get("links", ())]
    text = P.page("Machines of the building site", intro, sections, links).replace(json.dumps("0891b"), json.dumps("0891g"))
    text = text.replace("</title>", '</title><meta name="claude:search" content="Pictures of building-site machines drawn for a 3D render app: bulldozers, graders, rollers, pavers, drill and piling rigs, concrete '
                        'machines, generators, light towers. Look at every machine, tick what is right, write a remark, copy the picks.">', 1)
    with open(os.path.join(FOLDER, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("pictures", "page"):
        sys.exit(__doc__)
    pictures(a[1:]) if a[0] == "pictures" else page()
