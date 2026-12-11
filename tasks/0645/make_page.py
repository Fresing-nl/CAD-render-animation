"""Task 0645: write the pick page ``tasks/0645_page/`` (index.html + img/) from the renders of this study.

    python3 tasks/0645/make_page.py

The renders live outside the repository (``$FR0645_OUT``, default the session's scratchpad); each goes into img/ as a
JPEG. Pictures: 1280 x 720 at 64 samples (one render ~45–95 s on the web machine; with the app's import and set-up
~3 min a job), the sharpness series 1920 x 1080 with 100 % crops, the camera sweep 960 x 540.
"""
from __future__ import annotations

import html
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("FR0645_OUT", "/tmp/claude-0/s/716724851852/scratchpad/out")
PAGE = os.path.join(os.path.dirname(HERE), "0645_page")
IMG = os.path.join(PAGE, "img")
esc = html.escape


def jpg(src: str, name: str, crop: str = "", width: int = 0, q: int = 80) -> str:
    os.makedirs(IMG, exist_ok=True)
    src = os.path.join(OUT, src)
    dst = os.path.join(IMG, name)
    if not os.path.exists(src):
        return ""
    args = ["convert", src]
    if crop:
        args += ["-crop", crop, "+repage"]
    if width:
        args += ["-resize", f"{width}x"]
    args += ["-strip", "-quality", str(q), dst]
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        subprocess.run(args, check=True)
    return "img/" + name


def results(name: str) -> dict:
    out = {}
    p = os.path.join(HERE, name)
    if os.path.exists(p):
        for line in open(p):
            d = json.loads(line)
            out[os.path.basename(d.get("out", "")) or json.dumps([d["model"], d["photo"], d["proto"], d["cam"]])] = d
    return out


def by(res: dict, model, photo, proto=(), cam="eye", size=None, out=None) -> dict | None:
    if out is not None:
        for d in res.values():
            if d.get("out") == out:
                return d
    for d in res.values():
        if d["model"] == model and d["photo"] == photo and list(d["proto"]) == list(proto) and d["cam"] == cam \
                and (size is None or d["size"] == size):
            return d
    return None


BASE = results("results_base.jsonl")
PROTO = results("results_proto.jsonl")
SWEEP = results("results_sweep.jsonl")


def fig(src: str, cap: str, extra: str = "") -> str:
    if not src:
        return f'<figure><div class="missing">missing: {esc(cap)}</div></figure>'
    return (f'<figure><a href="{src}" class="zoom"><img src="{src}" alt="{esc(cap)}" loading="lazy"></a>'
            f'<figcaption>{esc(cap)}{extra}</figcaption></figure>')


def radios(name: str, options: list, star: str) -> str:
    out = [f'<div class="pick" data-name="{esc(name)}">']
    for value, label in options:
        st = " ★" if value == star else ""
        chk = " checked" if value == star else ""
        out.append(f'<label><input type="radio" name="{esc(name)}" value="{esc(value)}"{chk}> {esc(label)}{st}</label>')
    out.append("</div>")
    return "".join(out)


def secs(d) -> str:
    return "–" if not d or d.get("render_s") is None else f'{d["render_s"]:.0f} s'


def mb(d) -> str:
    return "–" if not d else f'{d["peak_mb"] / 1024:.2f} GB'


PHOTOS = [   # id, name, kind
    ("factory_yard", "Factory Yard", "industrial yard, crates and a lamp post close"),
    ("docklands_02", "Docklands 02", "quay with water, sun"),
    ("abandoned_parking", "Abandoned Parking", "open concrete, sun"),
    ("mall_parking_lot", "Mall Parking Lot", "car park, painted bays"),
    ("urban_street_02", "Urban Street 02", "street, bollards and bins close, overcast"),
    ("autumn_field", "Autumn Field", "a field of long grass"),
    ("hangar_interior", "Hangar Interior", "indoors, a hangar"),
    ("learner_park", "Learner Park", "dusk over a car park"),
]
AUTHORS = {"factory_yard": "Sergej Majboroda", "docklands_02": "Savva Zakharov", "abandoned_parking":
           "Sergej Majboroda", "mall_parking_lot": "Sergej Majboroda", "urban_street_02": "Andreas Mischok",
           "autumn_field": "Sergej Majboroda", "hangar_interior": "Dimitrios Savva, Jarod Guest",
           "learner_park": "Greg Zaal"}
MODELS = [("mill", "Test mill · small (2.4 m)"), ("crane", "Test crane · mid (8 m)"),
          ("at100", "Lifting AT-100, Working · large (22 × 36 m)")]

# what reads as fake, per picture (judged by eye on the 1280 px renders)
NOTES = {}
exec(open(os.path.join(HERE, "notes.py")).read()) if os.path.exists(os.path.join(HERE, "notes.py")) else None


def section_today() -> str:
    h = ['<h2 id="today">1 · Today\'s "Stand on its ground", judged with real photos</h2>',
         '<p>Eight Poly Haven 360° photos (2k, as the picker gives them), three invented models, the camera at eye '
         'height (1.7 m, the same as "Photo taken at"), distance fitted to the model: mill 5.6 m, crane 12 m, '
         'AT-100 56 m (20 mm lens). No setting touched. Click a picture to see it at full size.</p>']
    for pid, name, kind in PHOTOS:
        h.append(f'<h3>{esc(name)} <small>– {esc(kind)} · '
                 f'<a href="https://polyhaven.com/a/{pid}">polyhaven.com/a/{pid}</a> · {esc(AUTHORS[pid])} · CC0</small></h3>')
        h.append('<div class="row3">')
        for m, label in MODELS:
            src = jpg(f"base/{m}_{pid}.png", f"base_{m}_{pid}.jpg", width=1280, q=80)
            d = by(BASE, m, pid)
            note = NOTES.get((m, pid), "")
            h.append(fig(src, f"{label}", f'<br><span class="judge">{esc(note)}</span>' if note else ""))
        h.append("</div>")
    return "\n".join(h)


def pair(a, b, cap_a, cap_b, width=1280) -> str:
    return f'<div class="row">{fig(a, cap_a)}{fig(b, cap_b)}</div>'


def page() -> str:
    body = [HEAD, INTRO]
    body.append(section_today())
    body.append(LIMITS())
    body.append(FIXES())
    body.append(IMPROVE())
    body.append(OTHER_WAYS())
    body.append(HOWTO())
    body.append(ELSEWHERE)
    body.append(NUMBERS())
    body.append(BUILD)
    body.append(TAIL)
    return "\n".join(body)


exec(open(os.path.join(HERE, "page_text.py")).read())

if __name__ == "__main__":
    os.makedirs(IMG, exist_ok=True)
    with open(os.path.join(PAGE, "index.html"), "w") as f:
        f.write(page())
    print("written", os.path.join(PAGE, "index.html"), len(os.listdir(IMG)), "pictures")
