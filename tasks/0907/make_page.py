"""The picture page of 0907c: tasks/0907_page/c/index.html, in the look and with the answer bar of the page of 0905b.

    python3 tasks/0907/make_page.py"""
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
old = open(os.path.join(HERE, "0905_page", "b", "index.html"), encoding="utf-8").read()
css = old[old.index("<style>"):old.index("</style>") + 8]
bar = old[old.index('<div id="bar">'):].replace("pick-0905b", "pick-0907c").replace("0905b OK", "0907c OK")


def fig(name, text, h=960):
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="1600" height="{h}" loading="lazy" alt="{text}"></a><figcaption>{text}</figcaption></figure>'


def block(value, title, text, *figs):
    k = f'<div class="g2">{"".join(figs[1:])}</div>' if len(figs) > 1 else ""
    return f'<section class="d"><label class="h"><input type="checkbox" value="{value}"><h2>{title}</h2></label><p>{text}</p>{figs[0]}{k}<label class="r">What should change<input type="text" data-n="{value}" aria-label="{title}: what should change"></label></section>'


body = [
    block("whole", "The whole train", "A laying machine on a crawler, an engine and clip wagon, a wagon with the gantry, then wagons with sleepers: 95 m with two of those. In front of it lies only ballast, behind it a track.",
          fig("whole", "From the front, with people for size", 800), fig("side", "From the side", 256), fig("front", "The front: from the platform the rails are watched as they are picked up")),
    block("laying part", "The laying part", "Sleepers come down the chute one behind the other. A gripper on a carriage fetches each one and sets it down. The clamps with the red rollers lead the rails over it, in and down.",
          fig("lay", "The crawler, the gripper, the chute, the clamps on the rail", 992), fig("set", "The gripper with a sleeper, close", 992), fig("clip", "On the next wagon: the seats and tools where the clips are pressed on")),
    block("gantry", "The gantry with sleepers", "It drives along the whole train on rails of its own and brings a layer of 24 sleepers forward.", fig("gantry", "The gantry with a layer in its claws, behind it a full wagon"), fig("engine", "The wagon that carries the engine", 992)),
]
other = '''<section class="d"><h2>Which way of building track</h2><p>There are three. I built the first; pick another only if you want that one instead.</p>
<label class="h"><input type="radio" name="way" value="A new track" checked><span><b>New track</b> (built). Nothing in front, a finished track behind. The clearest to see in a film.</span></label>
<label class="h"><input type="radio" name="way" value="B renewal"><span><b>Renewal in one pass.</b> The old track goes in at the front, a new one comes out behind. About twice the machine; it can grow out of the first one later.</span></label>
<label class="h"><input type="radio" name="way" value="C panels"><span><b>Whole panels of track</b> set down by portal cranes. More a crane film than a train.</span></label>
<p>What real ones look like (their makers' own pages): <a href="https://technology.plassertheurer.com/en/gleisumbau/ablauf-streckenneubau">new track, step by step</a>, <a href="https://technology.plassertheurer.com/en/gleisumbau/ablauf-gleisumbau">renewal</a>, <a href="https://www.matisa.ch/en/matisa_track_construction_trains.php">another maker's trains</a>.</p></section>'''
bar = bar.replace("ins=$('input');", "ins=$('input');").replace("const on=", "const way=document.querySelector('input[name=way]:checked').value,on=").replace("return '0907c OK: '+(", "return '0907c · way: '+way+' · OK: '+(").replace("i.type=='checkbox'?i.checked", "i.type!='text'?i.checked").replace("if(i.type=='checkbox')i.checked", "if(i.type!='text')i.checked")
css = css.replace("</style>", ".d input[type=radio]{width:24px;height:24px;flex:none;accent-color:#479b29}.d>figure{margin-bottom:14px}.d:first-child .g2{grid-template-columns:1fr}</style>")
head = '''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0907c – Track-building train</title><meta name="claude:search" content="Picture page of a made-up train that builds railway track: the whole train, the part that lays sleepers and rails, and the gantry that brings sleepers. The reader ticks what is good, writes what should change and copies the answer."><meta name="viewport" content="width=device-width,initial-scale=1">'''
top = '''<header class="band top"><div class="in"><h1>0907c – The train that builds track</h1><p>These are its shapes. It does not move yet: that is the next task. It is invented, mixed from several real ones, without a maker's name. Tick what is good, write what should change, and press Copy my answer.</p></div></header>'''
html = head + css + "</head><body>" + top + '<main class="band"><div class="in">' + "".join(body) + other + "</div></main>" + bar
os.makedirs(os.path.join(HERE, "0907_page", "c"), exist_ok=True)
open(os.path.join(HERE, "0907_page", "c", "index.html"), "w", encoding="utf-8").write(html)
print(len(html), sorted(re.findall(r'src="(img/\w+\.jpg)', html)))
