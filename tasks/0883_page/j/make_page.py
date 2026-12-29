"""Writes ``index.html`` beside the pictures (``python tasks/0883_page/j/make_page.py``)."""
import base64
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
from tools.vehicle_sheet import SCRIPT, STYLE                                              # noqa: E402

e = html.escape
ONE_FILE = len(sys.argv) > 1            # python … make_page.py <file>: the pictures inside the page
B = "https://assets.palfinger.com/"
P = B + "importdata/product-data/"
ITEMS = [
    ("trucks", "Where it stands", "Behind the cab, in the middle between two beds, or at the rear; on a flat bed, a tipper or a tractor with a fifth wheel. The size of the crane decides how much room it takes, how far back the bed starts, how high it is and how many axles the truck needs (large: 3, very large: 4).",
     [("flat_behind", "Medium, behind the cab, folded for the road"), ("flat_middle", "Medium, between two beds"), ("flat_rear", "Small, at the rear, on a small truck"),
      ("tractor", "Large, on a tractor for semi-trailers"), ("tipper", "Medium with a clamshell, lying over the bed of a tipper")]),
    ("near", "The crane from close by", "Folded as on the road. Every number of extensions from 2 to 8 has its own heads, cylinders and rods.",
     [("near_folded", "Large, remote control hanging on its hook"), ("near_levers", "Very small, worked with levers beside it"), ("near_seat", "Medium with a high seat"), ("near_jib", "Very large, with a jib folded beside the boom")]),
    ("hook", "The hook on the road (mended 25 Dec)", "The hook lies back along the free side of the boom, over a peg with a clip; the rods of the extensions are on the other side. Nothing that hangs comes closer than 2 cm to a boom, hose or rod: measured on every size, number of extensions, tool, place and pose.",
     [("hook_xs", "Very small"), ("hook_s", "Small"), ("hook_m", "Medium"), ("hook_l", "Large"), ("hook_xl", "Very large"), ("hook_winch", "Rope winch: its hook lies beside the drum"),
      ("hook_rotator", "Grab, fork, clamshell: the motor that turns them lies in two arms, the tool rides on the bed"), ("hook_jib", "A jib over the bed, its hook laid along it")]),
    ("work", "At work", "You say how far away the hook must be, how high and to which side; the crane works out its own booms. The legs go out and down on plates by themselves.",
     [("work", "Large, hook"), ("work_jib", "Very large, with the jib"), ("work_fork", "Small at the rear, pallet fork")]),
    ("grey", "The shape alone, all in one grey", "Low sun from the side. Left Close-up, right Normal (what you see from 5 to 25 m).",
     [("grey_left_close", "From the left, Close-up"), ("grey_left_near", "From the left, Normal"), ("grey_right_close", "From the right, Close-up"), ("grey_right_near", "From the right, Normal"),
      ("grey_bed_close", "Over the bed with a rope winch, Close-up"), ("grey_bed_near", "Over the bed with a rope winch, Normal")]),
    ("working", "Make it a working crane", "Two cranes, two uses. The crane on this page is for the picture: it has no joints and no load chart. The button Make it a working crane swaps the whole truck for the app’s own crane truck, at the same place, with joints, a load chart and the checks of 8 Lifting plan. "
     "That one looks different, because its weight and legs belong to its chart. Very small, small and medium become KB-20, large KB-50, very large KB-100. Undo brings the first one back. The button itself comes on the vehicle page (task 0836g).",
     [("working_before", "Before: the crane for the picture"), ("working_after", "After: KB-50, for a lifting plan")]),
]
REAL = [("PALFINGER PK 32080, drawing with sizes", B + "paldrive-images/attachments/KPPK32080M2ENAnsicht_3.pdf"),
        ("PALFINGER PK 18.001 L with high seat", P + "loader-cranes/brochures/pk-18.001l-sld-3/pk18001sld3en.pdf"),
        ("PALFINGER PK 12001 L and 15001 L", P + "loader-cranes/brochures/pk-12001-l-15001-l-performance/kppk1215lm2en.pdf"),
        ("PALFINGER PK 42002 SH, drawing (German)", P + "loader-cranes/brochures/pk-42002-sh/kphpk42002sm2deansicht.pdf"),
        ("The large cranes", P + "loader-cranes/brochures/L-kranreihe/kp-hpklrangem3-en.pdf"),
        ("What hangs on them: grabs, forks, clamshells", P + "equipment/brochures/crane-tools/KP-CRANETOOLSM4%2BEN_web.pdf")]


def size(name):
    import struct
    d = open(os.path.join(HERE, "img", name + ".jpg"), "rb").read()
    i = 2
    while d[i + 1] not in (0xC0, 0xC1, 0xC2):
        i += 2 + struct.unpack(">H", d[i + 2:i + 4])[0]
    h, w = struct.unpack(">HH", d[i + 5:i + 9])
    return w, h


def src(name):
    if not ONE_FILE:
        return f"img/{name}.jpg"
    return "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(HERE, "img", name + ".jpg"), "rb").read()).decode()


def pic(name, text):
    w, h = size(name)
    return f'<figure onclick="this.classList.toggle(&quot;big&quot;)"><img src="{src(name)}" width="{w}" height="{h}" loading="lazy" alt="{e(text)}"><figcaption>{e(text)}</figcaption></figure>'


def page():
    each = "".join(
        f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{i}"><h2>{n} · {e(t)}: good like this</h2></label><p>{e(more)}</p>'
        f'<div class="two">{"".join(pic(*q) for q in pics)}</div><input type="text" data-n="{n}" placeholder="What must change? (optional)" aria-label="What must change in {e(t)}"></section>'
        for n, (i, t, more, pics) in enumerate(ITEMS, 1))
    real = "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in REAL)
    more = ".two figure{cursor:zoom-in}.two figure.big{grid-column:1/-1;cursor:zoom-out}.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.band a{color:var(--green)}ul{margin:0;padding-left:20px}li{margin:4px 0}@media(max-width:800px){.two{grid-template-columns:1fr}}"
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0883j – Loader cranes on the truck</title><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{STYLE}{more}</style></head><body><header class="band top"><div class="in"><h1>0883j – Loader cranes on the truck</h1><p>Tick what is good, write what must change, press Copy my picks and paste the line in the chat. '
            "Click a picture to see it large.</p><p>The cabs, beds and wheels are the first simple ones of task 0883a; tasks 0883b to i replace them. Look at the crane here.</p></div></header>"
            f'<main class="band"><div class="in">{each}<h2>Real ones to compare with</h2><p>Only links; their sizes were read there, the shapes and the badge are our own.</p><ul>{real}</ul></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0883j"))}</script></body></html>\n')


if __name__ == "__main__":
    open(sys.argv[1] if ONE_FILE else os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(page())
