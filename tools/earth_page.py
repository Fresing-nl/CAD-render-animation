"""The page on which the owner looks at the machines that dig, load and carry (task 0891f): pictures per kind, a table of sizes against the real ones, links.

    ~/venv/bin/python tools/earth_page.py tasks/0891_page/f                        the page from the pictures that are there
    ~/venv/bin/python tools/earth_page.py tasks/0891_page/f --make backhoe         first makes that kind's pictures again (~2 min; "all" = every kind)
"""
from __future__ import annotations

import glob
import html
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from tools import machine_page as P  # noqa: E402

e = html.escape
# kind -> (title, one line, [(picture's name, what it shows, the arguments of tools/earth_sheet.py)], [(the real one's size, wheelbase, width, height)])
KINDS: dict = {
    "wheel_loader": ("Wheel loader", "5, 12, 20 and 52 t, and one of the nineties. It bends in the middle to steer; one cylinder in the middle tips the bucket through a rocker.", [
        ("corner", "20 t, front corner", "--size 20 --shots corner"), ("rear", "20 t, rear corner", "--size 20 --shots rear"),
        ("up", "20 t: arms up, bucket tipped, bent to the side", "--size 20 --shots rear --pose raise=40,tip=-40,steer=30"), ("low", "12 t: bucket flat on the ground", "--size 12 --shots corner --pose raise=-40,tip=0"),
        ("small", "5 t", "--size 5 --shots corner"), ("large", "52 t", "--size 52 --shots corner"),
        ("old", "The nineties: square hood, painted rims", "--size 12 --set body=loader_old,place=loader_cab_old,run=four_old --shots corner"), ("grey", "Grey: only the shape speaks", "--size 20 --grey --shots corner")]),
    "yard_loader": ("Yard loader", "New: 1.9, 2.3 and 2.7 t. A small loader for farms, streets and gardens; it bends in the middle. The real ones have one arm in the middle, made of two plates.", [
        ("corner", "2.3 t, front corner", "--size 2 --shots corner"), ("rear", "2.3 t, rear corner", "--size 2 --shots rear"),
        ("up", "2.3 t: arm up, bucket tipped, bent to the side", "--size 2 --pose raise=52,tip=-35,steer=30 --shots corner"), ("cab", "2.3 t with a cab", "--size 2 --set place=yard_cab --shots corner"),
        ("large", "2.7 t with a cab, rear corner", "--size 3 --set place=yard_cab --shots rear"), ("small", "1.9 t, its arm slides out", "--size 1 --set arm=tele --pose raise=30,tip=5,extend=1 --shots corner"),
        ("side", "2.3 t from the side", "--size 2 --shots side"), ("grey", "Grey: only the shape speaks", "--size 2 --grey --shots corner")]),
    "tele_loader": ("Wheel loader with an arm that slides out", "New: 5 and 7 t. Reaches higher and further than a wheel loader of its size. The real ones have one thick arm in the middle.", [
        ("corner", "7 t, front corner", "--size 7 --shots corner"), ("rear", "7 t, rear corner", "--size 7 --shots rear"),
        ("up", "7 t: arm up and slid out, bucket tipped", "--size 7 --pose raise=48,extend=1,tip=-35 --shots corner"), ("reach", "7 t: reaching forward over a load", "--size 7 --pose raise=5,extend=1,tip=0 --shots side"),
        ("small", "5 t with forks", "--size 5 --set tool=forks --shots corner"), ("grey", "Grey: only the shape speaks", "--size 7 --grey --shots corner")]),
    "backhoe": ("Backhoe loader", "6, 8 and 9 t. In front a shovel; behind an arm that slides from side to side, swings, bends and digs, and two feet to stand on.", [
        ("corner", "8 t, front corner", "--size 8 --shots corner"), ("rear", "8 t, rear corner", "--size 8 --shots rear"),
        ("dig", "Digging: feet down, arm slid and swung to the left", "--size 8 --pose legs=100,slide=.45,hoe_swing=25,hoe=36,dip=-100,scoop=-35 --cam=\"-8.2,5.6,2.8 -3.4,.3,1.1 34 .68\""),
        ("up", "Shovel up and tipped", "--size 8 --pose raise=60,tip=-40 --cam \"5.6,4.6,2.6 -.4,0,1.9 38 .68\""),
        ("post", "The post, its frame and cylinders, close", "--size 8 --pose hoe=20,dip=-80,legs=100 --cam=\"-5.4,2.2,1.6 -3.3,0,.95 48 .68\""), ("arms", "The shovel's arms, close", "--size 8 --pose raise=-10,tip=0 --cam \"2.6,3.4,1.9 -.1,.2,1.15 48 .68\""),
        ("small", "6 t, compact", "--size 6 --shots corner"), ("large", "9 t, four large wheels, all steered", "--size 9 --set run=four_hoe_all --pose steer=12 --shots corner"),
        ("old", "The nineties: square hood, painted wings", "--size 8 --set body=backhoe_old --shots corner"), ("grey", "Grey: only the shape speaks", "--size 8 --grey --shots corner")]),
    "skid_steer": ("Skid steer loader", "2.0, 2.8 and 3.8 t. Its wheels do not steer: one side runs faster than the other. The driver climbs in over the bucket.", [
        ("corner", "3.8 t, front corner", "--size 38 --shots corner"), ("rear", "3.8 t, rear corner", "--size 38 --shots rear"),
        ("up", "Arms up, bucket tipped: they go up straight, on two links", "--size 38 --pose raise=70,tip=-40 --cam \"4.6,3.4,2.3 -.5,0,1.45 36 .85\""),
        ("small", "2 t, arms on one hinge", "--size 20 --set arm=skid_radial --shots corner"), ("cab", "Closed driver's place, door open", "--size 38 --set place=skid_cab,doors=open --pose raise=70 --cam \"5.4,4.0,2.3 -.35,0,1.75 36 .85\""),
        ("old", "The nineties: square body, painted cage", "--size 28 --set body=skid_old,place=skid_cage_old,arm=skid_radial,run=skid_block --shots corner"), ("grey", "Grey: only the shape speaks", "--size 38 --grey --shots corner")]),
    "track_loader": ("Compact track loader", "3.7 and 4.7 t: a skid steer on rubber tracks.", [
        ("corner", "4.7 t, front corner", "--size 47 --shots corner"), ("rear", "4.7 t, rear corner", "--size 47 --shots rear"),
        ("up", "Arms up", "--size 47 --pose raise=70,tip=20 --cam \"5.6,4.4,2.5 -.45,0,1.85 35 .85\""), ("small", "3.7 t with a closed driver's place and forks", "--size 37 --set arm=skid_radial,place=skid_cab,tool=forks --shots corner")]),
    "skid_roomy": ("Skid steer loader with a large cab", "New: 3.3 and 4.1 t. Two arms, glass all round, the whole front is the door.", [
        ("corner", "4.1 t, front corner", "--size 41 --shots corner"), ("rear", "4.1 t, rear corner", "--size 41 --shots rear"),
        ("up", "Arms up, bucket tipped, door open", "--size 41 --set doors=open --pose raise=60,tip=-35 --cam \"5.4,4.8,2.4 -.5,0,1.75 36 .85\""), ("small", "3.3 t", "--size 33 --shots corner")]),
    "track_roomy": ("Compact track loader with a large cab", "New: 4.3 and 5.3 t. The same on rubber tracks.", [
        ("corner", "4.3 t, front corner", "--size 43 --shots corner"), ("rear", "5.3 t, rear corner", "--size 53 --shots rear"), ("up", "5.3 t: arms up, bucket tipped", "--size 53 --pose raise=60,tip=-35 --cam \"5.8,5.0,2.5 -.5,0,1.8 36 .85\"")]),
    "crawler_loader": ("Loader on steel tracks", "New: 17 and 22 t. Digs, pushes and loads where wheels would sink in.", [
        ("corner", "22 t, front corner", "--size 22 --set tool_teeth=yes --shots corner"), ("rear", "22 t, rear corner", "--size 22 --shots rear"),
        ("up", "22 t: arms up, bucket tipped", "--size 22 --pose raise=72,tip=-40 --cam \"9.0,7.0,3.0 -.7,0,2.35 38 .8\""), ("small", "17 t", "--size 17 --shots corner")]),
    "dumper": ("Dumper that bends in the middle", "25, 29 and 39 t, six wheels. It steers by bending behind the cab and tips to the back.", [
        ("corner", "25 t, front corner", "--size 25 --shots corner"), ("rear", "25 t, rear corner", "--size 25 --shots rear"),
        ("up", "39 t: body up, bent to the side", "--size 39 --pose tip=70,steer=30 --cam \"5.0,10.5,9.5 -3.9,.4,2.2 31 .9\""), ("large", "39 t", "--size 39 --shots corner"),
        ("old", "The nineties: angular bonnet", "--size 25 --set body=dumper_old --shots corner"), ("grey", "Grey: only the shape speaks", "--size 25 --grey --shots corner")]),
    "rigid_dumper": ("Stiff dump truck", "60 t, for quarries. It does not bend: the front wheels steer.", [
        ("corner", "Front corner", "--shots corner"), ("rear", "Rear corner", "--shots rear"),
        ("up", "Bed up", "--pose tip=48 --cam \"12.5,-13.5,5.0 -2.4,0,3.6 40 .8\""), ("grey", "Grey: only the shape speaks", "--grey --shots corner")]),
    "site_dumper": ("Site dumper", "1, 1.5, 3, 6 and 9 t. The tub is in front of the driver; on some it also turns to the side.", [
        ("corner", "6 t with a roll bar", "--size 6 --shots corner"), ("rear", "9 t with a cab, rear corner", "--size 9 --set place=site_cab --shots rear"),
        ("up", "6 t: tub tipped to the front", "--size 6 --pose tip=60 --shots corner"), ("side", "6 t, tub on a turntable: tipped to the side", "--size 6 --set arm=site_turntable --pose turn=80,tip=55 --shots corner"),
        ("small", "1 t, the roll bar folded", "--size 1 --set place_bar=folded --shots corner"), ("high", "1.5 t that lifts its tub before it tips", "--size 1.5 --set arm=site_high --pose lift=60,tip=45 --shots corner"), ("grey", "Grey: only the shape speaks", "--size 6 --grey --shots corner")]),
    "site_dumper_dual": ("Site dumper, the driver's place turns", "6 and 9 t. It drives with its engine first, like a small truck; to tip, the driver turns round with seat and wheel.", [
        ("corner", "9 t, driving: the engine is in front", "--size 9 --cam=\"-7.4,4.4,2.4 -1.35,0,1.4 40 .75\""), ("rear", "6 t, from the tub's side", "--size 6 --cam \"5.6,-5.2,2.5 -1.3,0,1.35 40 .75\""),
        ("up", "9 t with panes: he looks at the tub as he tips", "--size 9 --set place=dual_cab --pose look=180,tip=60 --cam \"6.4,-6.6,2.7 -1.2,0,1.4 40 .8\""),
        ("side", "9 t, tub on a turntable: tipped to the side", "--size 9 --set arm=site_tub_dual --pose turn=80,tip=55,look=180 --cam \"6.2,5.6,2.9 -.9,.3,1.4 38 .8\"")]),
    "track_dumper": ("Tracked dumper, walked behind", "0.7 and 1.2 t on rubber tracks, with a tub or a flat bed.", [
        ("corner", "0.7 t, front corner", "--size 0.7 --shots corner"), ("rear", "1.2 t with a step to stand on, rear corner", "--size 1.2 --set place_step=step --shots rear"),
        ("up", "0.7 t: tub tipped", "--size 0.7 --pose tip=60 --shots corner"), ("flat", "0.7 t with a flat bed", "--size 0.7 --set arm=track_flat --shots corner")]),
    "track_dumper_turning": ("Tracked dumper whose top turns", "3.7 t on rubber tracks, with a roll bar or a cab.", [
        ("corner", "Front corner", "--shots corner"), ("rear", "Rear corner", "--shots rear"),
        ("up", "With a cab, turned to the side and tipped", "--set place=site_cab --pose slew=60,tip=60 --cam=\"-6.2,5.2,2.9 -.9,.3,1.35 36 .85\"")]),
    "track_dumper_cab_10t": ("Tracked dumper with a cab", "Carries 10 t over soft ground on two wide rubber tracks.", [
        ("corner", "Front corner", "--shots corner"), ("rear", "Rear corner", "--shots rear"),
        ("up", "Bed up", "--pose tip=62 --cam \"7.2,-7.6,3.4 -1.6,0,1.9 40 .8\""), ("grey", "Grey: only the shape speaks", "--grey --shots corner")]),
}


def make(folder, kind):
    import shlex
    img = os.path.join(folder, "img")
    os.makedirs(img, exist_ok=True)
    for name, _said, args in KINDS[kind][2]:
        tag = f"tmp-{kind}-{name}"
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "earth_sheet.py"), kind, *shlex.split(args), "--width", "900", "--samples", "16", "--tag", tag, "--out", img], check=True, stdout=subprocess.DEVNULL)
        os.replace(sorted(glob.glob(os.path.join(img, tag + "_*.jpg")))[0], os.path.join(img, f"{kind}_{name}.jpg"))
        print(kind, name, flush=True)


def measured(kind):
    """[(size, what, the real one's, ours)] in mm, ours from the finished pieces."""
    import bpy  # noqa: F401
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import test_earth_dumpers as D
    import test_earth_machines as T
    import test_earth_skids as S
    import test_earth_yards as Y
    from fresing_render.core.vehicles import machine_frame as F, modular as M
    out = []
    for (k, size), real in {**T.REAL, **S.REAL, **D.REAL, **Y.REAL}.items():
        if k != kind:
            continue
        lay = F.FRAME.layout(T.machine(k, size))
        parts = [(pc, M.placed(M.model_of(pc, "near", False, F.BUDGET), pc)) for pc in lay.pieces()]
        ours = T.sizes(lay, parts)
        out += [(lay.klass.label, w, a, b) for w, a, b in zip(("Wheelbase", "Width", "Height"), real, ours) if a]
    return out


def main(argv=None):
    a = list(argv or sys.argv[1:])
    folder = a[0]
    if "--make" in a:
        for k in (KINDS if a[a.index("--make") + 1] == "all" else a[a.index("--make") + 1].split(",")):
            make(folder, k)
    sections, links = [], []
    for kind, (title, line, shots) in KINDS.items():
        rows = "".join(f'<tr><td>{e(s)}</td><td>{e(w)}</td><td class="n">{r * 1000:,.0f}</td><td class="n">{o * 1000:,.0f}</td></tr>' for s, w, r, o in measured(kind))
        table = f'<table><thead><tr><th>Size</th><th>mm</th><th class="n">Real</th><th class="n">Ours</th></tr></thead><tbody>{rows}</tbody></table>'
        sections.append((kind, title, line, P.pictures(folder, [(f"{kind}_{n}", said) for n, said, _a in shots], "two") + table))
    for f in sorted(glob.glob(os.path.join(ROOT, "tasks", "0891", "REF-*.md"))):
        with open(f, encoding="utf-8") as g:
            text = g.read()
        if text.startswith("# 0891f"):
            what = re.search(r"The real (.+?) we looked at", text)[1]
            links += [(f"{what}: {t}", u, "") for t, u in re.findall(r"\[([^\]]+)\]\((https?://\S+?)\)", text)]
    intro = (f"<p>The machines that dig, load and carry, each after a real one of its size. Every body is new since you last looked, drawn after makers' drawings, tables and photographs; nine types are new. Colour, badge, name and face are ours. They are not in the app's list until you say yes.</p>"
             "<p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    text = P.page("Digging and loading", intro, sections, links).replace('"0891b"', '"0891f"')
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as g:
        g.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
