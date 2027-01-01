"""The page on which the owner looks at the port machines (task 0891e): pictures of every kind, low, half way and up, a table against the real sizes, links.

    ~/venv/bin/python tools/port_page.py make [reach stacker_old …]      makes the pictures (all, or those whose name starts so)
    ~/venv/bin/python tools/port_page.py                                 writes tasks/0891_page/e/index.html

Built on ``tools/machine_page.py``. No picture of a real machine is on it, only links."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import machine_page as P  # noqa: E402

FOLDER = os.path.join(ROOT, "tasks", "0891_page", "e")
PLACES = os.path.join(ROOT, "tools", "port_page.json")            # every kind: its pictures (name, words, what port_sheet.py is asked), its table, its links


def book():
    with open(PLACES, encoding="utf-8") as f:
        return json.load(f)


def one(shot):
    name, _said, kind, args = shot
    out = os.path.join(FOLDER, "img")
    got = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "port_sheet.py"), kind, "--tag", name, "--out", out, "--width", "1100", "--samples", "24", *args], capture_output=True, text=True)
    grey = "_grey" if "--grey" in args else ""
    made = os.path.join(out, f"{name}{grey}_cam0.jpg")
    if got.returncode or not os.path.exists(made):
        return name + ": " + got.stderr[-600:]
    os.replace(made, os.path.join(out, name + ".jpg"))
    return name


def make(only):
    os.makedirs(os.path.join(FOLDER, "img"), exist_ok=True)
    shots = [(n, said, s["kind"], args) for s in book()["sections"] for n, said, args in s["pictures"] if not only or n.startswith(tuple(only))]
    with ThreadPoolExecutor(int(os.environ.get("PORT_JOBS", "2"))) as pool:
        for r in pool.map(one, shots):
            print(r, flush=True)


def table(rows):
    body = "".join(f'<tr><td>{P.e(w)}</td><td class="n">{P.e(real)}</td><td class="n">{P.e(ours)}</td></tr>' for w, real, ours in rows)
    return f'<table class="wrap"><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th></tr></thead><tbody>{body}</tbody></table>'


def write():
    b = book()
    out = [(s["id"], s["title"], P.e(s["line"]), P.pictures(FOLDER, [(n, said) for n, said, _a in s["pictures"]], "two") + (table(s["table"]) if s.get("table") else "")) for s in b["sections"]]
    out.append(("left", "Left out, and why", "Tick when you agree; a remark when you want one of them after all.", "<ul>" + "".join(f"<li>{P.e(q)}</li>" for q in b["left"]) + "</ul>"))
    text = P.page(b["title"], "".join(f"<p>{q}</p>" for q in b["intro"]), out, [tuple(q) for q in b["links"]]).replace('"0891b"', '"0891e"').replace("</style>", "table.wrap .n{white-space:normal}table.wrap td:first-child{min-width:7.5em}</style>", 1)
    with open(os.path.join(FOLDER, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make(sys.argv[2:])
    else:
        write()
