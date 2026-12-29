"""Writes ``tasks/0907_page/b/index.html`` (task 0907b): the look of 0905b's page. Run: python3 tasks/0907/make_page_b.py   (needs the pictures in its folder ``img``)"""
import os
import re
import struct

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "0907_page", "b")
old = open(os.path.join(HERE, "0905_page", "b", "index.html"), encoding="utf-8").read()
css, js = re.search(r"<style>(.*?)</style>", old, re.S)[1], re.search(r"(<div id=\"bar\">.*</script>)", old, re.S)[1].replace("pick-0905b", "pick-0907b").replace("0905b OK: ", "0907b OK: ")

MACHINES = [
    ("tamper", "Tamper", "It packs the stones under three sleepers at a time. The machine rolls on evenly; the frame with the tines stands still over the ground while they are down, then springs to the next three sleepers.",
     "30.4 m long and 3.9 m high, as the real one; 16 tines for each sleeper, 48 in all.",
     [("a", "Standard"), ("b", "Tines down, squeezing under the sleepers"), ("g", "Grey: shape only"), ("c", "Leaning front, closed house, red blocks, white bands, your colour"), ("d", "One sleeper at a time, green blocks")],
     ["Sleepers at a time: three, two, one", "Front and rear cab: upright with round lamps, or leaning back", "Way up: ladder with a place under the roof, or through the body", "Middle of the house: open or closed", "Colour of the tines' blocks: five", "Bands: dark, white, none", "Roof colour"]),
    ("regulator", "Ballast regulator", "It follows the tamper. The two wings push the stones up to the sleepers' ends, the plough shapes the middle, the brush at the rear sweeps the sleepers clean.",
     "17.2 m long, as the real one.",
     [("a", "Standard, tools up"), ("b", "Wings out, plough and brush down"), ("g", "Grey: shape only"), ("c", "With a hopper for stones, red ploughs, your colour"), ("d", "The brush")],
     ["Brush at the rear: yes or no", "Behind the cab: oil tank and valves, or a hopper for stones", "Colour of ploughs and brush: five", "Cab's roof: white, grey, as the body", "Front and rear: with a railing or without", "Length and height"]),
    ("crane", "Rail crane", "It sets track panels, points and heavy parts. Legs out, feet down, boom up, sections out, and only then it turns.",
     "15 m long on eight axles, 111 t, as the real one. At work the boom's head is 11 m high.",
     [("a", "Standard, travelling"), ("b", "On its legs"), ("g", "Grey: shape only"), ("c", "Two weights, white band, red ram, no fork for the boom, your colour")],
     ["Cab: left or right", "Cab further ahead: yes or no", "Weights behind: four, three, two", "Band on the engine house: none, dark, white, red", "Colour of the boom's ram: three", "Fork the boom lies in: on the crane, or on the next wagon"]),
    ("ballast", "Ballast wagon that empties itself", "Four flaps, two beside each rail. It drops the stones while it drives; which of the four run can be chosen in the move.",
     "15.64 m long, as the real one.",
     [("a", "Standard, full"), ("b", "Flaps open"), ("g", "Grey: shape only"), ("c", "Red frame, your colour")],
     ["How full it is, in tonnes", "Flaps: shut or open", "Falling stones: yes or no", "Frame's colour: as the tub, dark, red", "Length and height", "Coupling: screw or automatic", "Number, name and mark, as on every wagon"]),
    ("grinder", "Rail grinder", "24 turning stones give the rail's head its shape again. The frames come down first, then the stones; sparks fly only while they press.",
     "26.1 m long, as the real one.",
     [("a", "Standard"), ("b", "Stones down, sparks"), ("g", "Grey: shape only"), ("c", "No fields, green motors, upright fronts, your colour")],
     ["Fields along the side: dark, orange, red, grey, none", "Colour of the stones' motors: five", "Windows behind the front cab: yes or no", "Sparks: yes or no", "Front and rear cab: upright or leaning back", "Roof colour"]),
    ("wire", "Overhead-line car", "It takes people up to the wire. The platform rises and swings aside, the crane lifts a basket that stays level, the red bow measures the wire.",
     "18.4 m long. I found no published size for this one: it is drawn from photos, so its length is a choice from 15 to 25 m.",
     [("a", "Standard, everything folded"), ("b", "Platform, basket and bow up"), ("g", "Grey: shape only"), ("c", "No crane, white band, leaning front, your colour"), ("d", "On the platform")],
     ["Platform: yes or no", "Crane with a basket: yes or no", "Bow that measures the wire: yes or no", "Colour of platform and crane: five", "Band along the side: dark, white, red, none", "Front and rear cab: upright or leaning back", "Roof colour", "Length"]),
]
FILM = {"crane": "rail_crane", "wire": "wire_car"}


def size(path):
    b = open(path, "rb").read()
    i = 2
    while True:
        while b[i] != 0xFF:
            i += 1
        k, n = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= k <= 0xC3:
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + n


def fig(name, says):
    w, h = size(os.path.join(OUT, "img", name + ".jpg"))
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{says}"></a><figcaption>{says}</figcaption></figure>'


def section(i, label, what, real, pictures, choices):
    first, work, *rest = pictures
    film = f'<figure><video src="film/{FILM.get(i, i)}.mp4" poster="img/{i}_b.jpg" controls loop muted playsinline preload="metadata" aria-label="{label} at work"></video><figcaption>Film: how it works (5 seconds, loops)</figcaption></figure>'
    grid = "g3" if len(rest) == 3 else "g2"
    return (f'<section class="d" id="{i}"><label class="h"><input type="checkbox" value="{label.lower()}"><h2>{label}</h2></label><p>{what}</p><p>{real}</p>'
            f'<div class="g2">{fig(f"{i}_{first[0]}", first[1])}{film}</div>'
            f'<div class="g3" style="margin-top:14px">{"".join(fig(f"{i}_{k}", s) for k, s in (work, *rest)[:3])}</div>' + (f'<div class="g3" style="margin-top:14px">{fig(f"{i}_{rest[2][0]}", rest[2][1])}</div>' if len(rest) > 2 else "")
            + f'<h3>What you can choose</h3><ul class="c">{"".join(f"<li>{c}</li>" for c in choices)}</ul>'
            f'<label class="r">What should change<input type="text" data-n="{label.lower()}" id="say-{i}"></label></section>')


more = "video{display:block;width:100%;height:auto;border-radius:4px;background:#1a2027}ul.c{columns:2;margin:0;padding-left:20px;font-size:16px}ul.c li{break-inside:avoid}@media(max-width:800px){ul.c{columns:1}}"
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0907b – Machines that look after the track</title><meta name="claude:search" content="Six railway maintenance machines drawn for approval: tamper, ballast regulator, rail crane, ballast wagon, rail grinder and overhead-line car. Each has pictures, a short film of its work, a grey picture and a list of choices. Tick what is right, write what should change, copy the answer."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}{more}</style></head><body>
<header class="band top"><div class="in"><h1>Machines that look after the track</h1><p>Six machines, each with the way it works. Tick the ones that are right, write what should change at the others, then press Copy my answer and paste it into the chat.</p></div></header>
<main class="band"><div class="in">{"".join(section(*m) for m in MACHINES)}
<section class="d"><h2>For all six</h2><ul class="c"><li>Every colour is free, and the twelve paint schemes of the other trains work too</li><li>Your own logo, number and name</li><li>Clean to dirty</li><li>They couple to every wagon with buffers</li></ul>
<h3>Not made</h3><p>The ballast cleaner, the stabiliser and the measuring train. The cleaner is the largest of the three and would be a task of its own.</p></section></div></main>
{js}</body></html>'''
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
print(len(page))
