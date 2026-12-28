"""The picture page of the modular transporter (task 0889a): pictures by ``spmt_sheet.py`` and ``spmt_proof.py``, a tick and a remark per part, a Copy bar.

    python3 tools/spmt_page.py tasks/0889_page/a --pictures --jobs 2      # makes every picture, then the page
    python3 tools/spmt_page.py tasks/0889_page/a                          # only the page
"""
from __future__ import annotations

import argparse
import concurrent.futures
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vehicle_sheet import SCRIPT, STYLE                                                       # noqa: E402

SHEET, PROOF = os.path.join(HERE, "spmt_sheet.py"), os.path.join(HERE, "spmt_proof.py")
# (name, what to put together, cameras by name or as text, more arguments): one run each
JOBS = [
    ("module", "lines=6,wear=used", ["corner", "side", "pair", "coupling", "under", "top", "pack"], []),
    ("grey", "lines=6", ["pair", "coupling", "pack"], ["--grey"]),
    ("near", "lines=6", ["corner", "pair"], ["--level", "near"]),
    ("four", "lines=4", ["corner"], []),
    *[(f"wheels_{w}", f"lines=6,wheels={w}" + x, ["4.6,-5.2,1.3 -2.6,.1,.75 36 .6"], []) for w, x in (("straight", ""), ("left", ",radius=14"), ("cross", ""), ("spot", ""))],
    *[(f"under_{w}", f"lines=6,wheels={w}" + x, ["-3.5,-.01,15 -3.5,0,0 36 .42"], ["--wheels"]) for w, x in (("straight", ""), ("left", ",radius=14"), ("cross", ""), ("spot", ""))],
    ("low", "lines=6,height=1.15", ["4.4,-5.0,1.1 -1.6,.2,.72 40 .6"], []), ("high", "lines=6,height=1.85", ["4.4,-5.0,1.1 -1.6,.2,.72 40 .6"], []),
    ("row4", "lines=4", ["9,-9.5,3.0 -2.4,0,.7 40 .42"], []), ("row20", "lines=20", ["14,-13,4.2 -12,0,.2 40 .42"], []), ("row60", "lines=60,packs=3,pack_at=ends", ["24,-20,8.5 -13,0,-.8 46 .42"], []),
    *[(f"kind_{k}", f"lines=4,type={k}", ["4.4,-5.0,1.35 -1.5,.2,.70 40 .6"], []) for k in ("normal", "light", "heavy", "wide", "wide_single")],
    ("half", "lines=6,type=wide,trains=one_half", ["6.0,-7.2,3.8 -2.6,.3,.5 36 .6"], []), ("two", "lines=8,trains=two", ["6.4,-7.4,3.8 -3.6,.4,.4 36 .6"], []),
    ("spacer", "modules=4+spacer+4", ["7.5,-9.4,3.4 -6.5,.2,.5 40 .6"], []), ("marks", "lines=8,marks=numbers+flags+boards+beacons+night", ["6.0,-6.6,2.2 -3.2,.2,.9 36 .6"], []),
    ("worn", "lines=6,wear=worn", ["3.6,-4.4,2.6 -1.6,.1,.9 36 .6"], ["--dirt", ".7"]), ("onbed", "lines=10,pack_at=bed", ["6.4,-7.4,3.2 -5.0,.4,1.0 36 .6"], []),
]
PROOFS = ["13,-14.5,1.7 -8.5,1.5,6.2 27 .72", "4,-11,2.4 -5,-1,2.0 32 .6", "7,-6.6,1.6 1.2,-2.0,1.0 40 .6"]


def e(t):
    return html.escape(t)


def pictures(out: str, only: str, jobs: int, width: int, samples: int) -> int:
    def run(job):
        name, wish, cams, more = job
        a = [sys.executable, SHEET, "--set", wish, "--name", name + "_", "--out", out, "--width", str(width), "--samples", str(samples), *more]
        named = [c for c in cams if " " not in c]
        a += (["--shot", ",".join(named)] if named else []) + [x for c in cams if " " in c for x in ("--cam", c)]
        r = subprocess.run(a, capture_output=True, text=True)
        print(name, "ok" if r.returncode == 0 else r.stdout[-600:] + r.stderr[-1200:], flush=True)
        return r.returncode

    def big(name, more):
        r = subprocess.run([sys.executable, PROOF, "--out", out, "--name", name, "--width", str(width + 240), "--samples", str(samples + 8), *more], capture_output=True, text=True)
        print(name, "ok" if r.returncode == 0 else r.stderr[-1200:], flush=True)
        return r.returncode
    os.makedirs(out, exist_ok=True)
    want = [j for j in JOBS if re.search(only, j[0])]
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        got = [pool.submit(run, j) for j in want]
        if re.search(only, "proof"):
            got.append(pool.submit(big, "proof", [x for c in PROOFS for x in ("--cam", c)]))
        if re.search(only, "proofgrey"):
            got.append(pool.submit(big, "proofgrey", ["--grey", "--cam", PROOFS[0]]))
        return max((g.result() for g in got), default=0)


def size_of(path):
    """A jpeg's width and height, read from the file."""
    with open(path, "rb") as f:
        b = f.read()
    k = 2
    while k < len(b):
        n = int.from_bytes(b[k + 2:k + 4], "big")
        if b[k + 1] in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(b[k + 7:k + 9], "big"), int.from_bytes(b[k + 5:k + 7], "big")
        k += 2 + n
    return 0, 0


def table(head, rows):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td data-h="{e(h)}">{c}</td>' for h, c in zip(head, r)) + "</tr>" for r in rows) + "</tbody></table></div>")


def page(folder: str, title: str, lead: str, parts: list, task: str, end: str = "") -> str:
    """``parts`` = [(id, title, text, [(picture, what it shows)], columns, more html)]"""
    def shown(pics, cols):
        out = []
        for name, says in pics:
            w, h = size_of(os.path.join(folder, "img", name + ".jpg"))
            out.append(f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(says)}"></a><figcaption>{e(says)}</figcaption></figure>')
        return f'<div class="six c{cols}">{"".join(out)}</div>' if out else ""
    body = "".join(f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{i}"><h2>{n} · {e(t)}</h2></label><p>{text}</p>{shown(pics, cols)}{more}'
                   f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>' for n, (i, t, text, pics, cols, more) in enumerate(parts, 1))
    style = STYLE + """
.c1{grid-template-columns:1fr}.c2{grid-template-columns:1fr 1fr}.c4{grid-template-columns:repeat(4,1fr)}table{border-collapse:collapse;width:100%;font-size:15px;margin:4px 0 16px}th,td{text-align:left;vertical-align:top;padding:7px 12px 7px 0;border-bottom:1px solid var(--line)}
a{color:var(--green)}.end{margin-top:8px}h3{font-size:19px;margin:14px 0 6px}
@media(max-width:800px){.c1,.c2,.c4{grid-template-columns:1fr}thead{display:none}tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}td{display:block;border:0;padding:2px 0}td:before{content:attr(data-h) ": ";color:var(--soft)}}"""
    script = SCRIPT.replace("__TASK__", json.dumps(task)).replace("Copy my picks", "Copy my answer").replace("' pick: '", "' good: '")
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{style}</style></head>'
            f'<body><header class="band top"><div class="in"><h1>{e(title)}</h1>{lead}</div></header><main class="band"><div class="in">{body}{end}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my answer</button></div></div><script>{script}</script></body></html>\n')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--pictures", action="store_true")
    p.add_argument("--only", default=".", help="pictures whose job's name matches this pattern")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=24)
    a = p.parse_args(argv)
    if a.pictures and (bad := pictures(os.path.join(a.folder, "img"), a.only, a.jobs, a.width, a.samples)):
        return bad
    sys.path.insert(0, a.folder)
    import page_text as T                                                                     # the words lie beside the page
    text = page(a.folder, T.TITLE, T.LEAD, T.PARTS, getattr(T, "TASK", "0889a"), T.END)
    if hasattr(T, "SEARCH"):
        text = text.replace("</title>", f'</title><meta name="claude:search" content="{e(T.SEARCH)}">', 1)
    with open(os.path.join(a.folder, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
