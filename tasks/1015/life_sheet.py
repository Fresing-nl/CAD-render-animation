"""Rebuild life.svg with the core planner. Run from the repository root."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fresing_render.core import garden_life, yard_life  # noqa: E402

INK, SEA, PAPER = "#203a38", "#236a70", "#faf8f0"
PLAY, WORK, WOOD, LEAF = "#ef794c", "#e7ae4c", "#c5a17c", "#6a9366"
ZONE = {"bed": "#98b383", "terrace": "#e6dac5", "lawn": "#d2e1b8", "worn": "#bb986d",
        "drive": "#d9d4c7", "path": PAPER, "apron": "#d7c6ad", "aisle": PAPER, "rail": "#829c9e",
        "walk": "#abbdb9", "coping": "#a7c7c7", "swept": PAPER, "unfinished": "#d9bc8b", "overgrown": "#83985b", "slab": "#c7c5b8"}
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1680" viewBox="0 0 1920 1680">',
       '<title>Linden Lane · 40 gardens and three working yards</title>',
       '<g font-family="DejaVu Sans, sans-serif" stroke-linejoin="round" stroke-linecap="round">']
add = svg.append


def rect(x, y, w, h, fill, stroke="none", pen=1):
    add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" stroke="{stroke}" stroke-width="{pen:g}"/>')


def label(x, y, text, size=15, colour=INK, bold=False, anchor="start"):
    add(f'<text x="{x}" y="{y}" fill="{colour}" font-size="{size}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{text}</text>')


def line(x, y, u, v, width=.065, colour=INK):
    add(f'<path d="M{x:g} {y:g}L{u:g} {v:g}" fill="none" stroke="{colour}" stroke-width="{width:g}"/>')


def circle(x, y, r, fill, stroke=INK, pen=.06):
    add(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{pen}"/>')


def fill(rings, colour, pen=0):
    d = "".join("M"+" ".join(f"{x:.2f},{y:.2f}" for x, y in r)+"Z" for r in rings)
    add(f'<path d="{d}" fill-rule="evenodd" fill="{colour}" stroke="{INK if pen else "none"}" stroke-width="{pen}"/>')


def draw(t, yard):
    kind = t["requested"]
    x, y = t["place"]
    w, d, _ = t["size"]
    a, b = w/2, d/2
    add(f'<g transform="translate({x:.3f} {y:.3f}) rotate({t["turn"]:.2f})"><title>{kind.replace("_", " ")}</title>')
    if yard:
        colour = (WORK if "forgotten" in t["why"] else
                  [SEA, "#629797", "#d18960"][t["number"] % 3] if kind == "container" else
                  PLAY if kind in ("steel_coil", "beam_rack", "hopper") else WOOD)
        if kind in ("bulk_heap", "scrap_heap", "fishing_net"):
            add(f'<ellipse rx="{a}" ry="{b}" fill="{colour}" stroke="{INK}" stroke-width=".14"/>')
            for n in range(-2, 3):
                line(n*.16*a, .2*b, n*.32*a, .65*b, .09)
        elif kind in ("steel_coil", "reel", "mooring_rope"):
            circle(0, 0, min(a, b), colour, INK, .11)
            circle(0, 0, a*.35, PAPER, INK, .08)
        else:
            rect(-a, -b, w, d, colour, INK, .12)
            for i in range(1, 5):
                line(-a+w*i/5, -.8*b, -a+w*i/5, .8*b, .08)
    elif kind.endswith("_bike"):
        for i in (-1, 1):
            line(i*.2, 0, i*a, 0, .13)
        line(-.5, 0, .5, 0, .08, PLAY)
        line(.48, -b, .48, b, .09)
        circle(-.28, 0, .11, INK)
    elif kind in ("pot", "ball", "bowl", "bucket", "lamp", "fire_bowl", "parasol", "trampoline", "tyres"):
        circle(0, 0, a, LEAF if kind == "pot" else PLAY if kind in ("ball", "bucket", "parasol") else SEA)
        if a > .3:
            circle(0, 0, a*.66, PAPER)
            if kind == "parasol":
                line(-a, 0, a, 0)
                line(0, -a, 0, a)
    elif kind == "swing":
        for i in (-1, 1):
            line(i*a, -b, i*a, b, .14, PLAY)
            rect(i*.54-.24, -.18, .48, .36, PLAY, INK, .05)
        line(-a, 0, a, 0, .09)
    else:
        colour = (PLAY if kind in ("tricycle", "sandpit", "slide", "football_goal", "playhouse", "scooter") else
                  SEA if kind in ("table", "bench", "chair", "deck_chair", "wheelie_bin") else
                  LEAF if kind in ("raised_bed", "compost_bin", "greenhouse") else
                  WOOD if kind in ("shed", "garage", "carport", "dog_house", "rabbit_hutch", "chicken_run") else WORK)
        rect(-a, -b, w, d, colour, INK, .07)
        if kind in ("shed", "garage", "carport", "greenhouse", "playhouse", "dog_house", "rabbit_hutch"):
            line(-a, 0, a, 0)
            for i in (-1, 1):
                line(i*a, 0, i*a*.6, b)
                line(i*a, 0, i*a*.6, -b)
            line(-.18, -b, .18, -b, .13, PAPER)
        elif kind in ("ladder", "raised_bed", "planks", "bench", "wheelie_bin"):
            for i in (-.6, 0, .6):
                line(i*a, -.8*b, i*a, .8*b, .055, PAPER)
        else:
            line(-.75*a, .6*b, .75*a, .6*b, .07, PAPER)
    add('</g>')


def plan(p, outline, x, y, scale, yard=False):
    add(f'<g transform="translate({x} {y}) scale({scale} {-scale})">')
    fill([outline], "#dedbd1" if yard else PAPER)
    for z in p["zones"]:
        if z["kind"] in ZONE:
            fill(z["rings"], ZONE[z["kind"]])
    fill([outline], "none", .15)
    for t in p["things"]:
        draw(t, yard)
    add('</g>')


def sheet():
    rect(0, 0, 1920, 1680, PAPER)
    label(52, 48, "1015e    /    PLAN STUDIES                                      01    RESIDENTIAL", 15, SEA, True)
    label(52, 110, "Who lives on Linden Lane?", 50, INK, True)
    label(54, 145, "Forty invented gardens on one street. Each back door is at the bottom of its plot.", 20)
    for i, (colour, word) in enumerate([(SEA, "Everyday"), (PLAY, "Play"), (WOOD, "Shelters"), (LEAF, "Growing"), (WORK, "Work and clutter")]):
        x = 1070+155*i
        rect(x, 92, 15, 15, colour)
        label(x+22, 105, word, 15)
    line(1070, 139, 1120, 139, 3)
    label(1132, 145, "5 m", 16)
    label(1860, 145, "Usual order    /    Standard amount", 16, SEA, anchor="end")
    ways = []
    rngs = [random.Random(i) for i in range(40)]
    for i, rng in enumerate(rngs):
        row, col = divmod(i, 10)
        x, y = 142+182*col, 366+257*row
        if not col:
            line(52, y-196, 1868, y-196, 1, "#b2beb3")
            rect(52, y+8, 1816, 42, "#eae8df")
        w, d = rng.randint(10, 14), rng.randint(14, 19)
        ring = [(0, 0), (w, 0), (w, d), (0, d-rng.randint(0, 3))]
        # Known doors, rear gates and occasional side-street access, all invented.
        door = w*rng.choice([.27, .33, .45, .6, .7])
        f = rng.choice([.13, .22, .45, .72, .87])
        gate = (w*f, d*f+ring[-1][1]*(1-f))
        p = garden_life.garden(ring, door=(door, 0), gate=gate, number=40+i, street="Linden Lane",
                               frontage=ring[1:3] if i%5 == 4 else (), previous=ways)
        assert not p["notes"], (i, p["notes"])
        family = p["household"]
        ways.append(family["way"])
        plan(p, ring, x-5*w, y, 10)
        line(x-5*w+10*door-5, y, x-5*w+10*door+5, y, 4)
        label(x-80, y+34, f"{i+1:02}", 15, SEA, True)
        label(x-53, y+34, family["way"].capitalize(), 14)
    label(52, 1233, "02    WORKING LAND", 15, SEA, True)
    label(52, 1280, "Room to move", 36, INK, True)
    label(410, 1278, "White lanes link the loading faces. Blue strips mark crane rails and the protected edge.", 18)
    line(1710, 1273, 1810, 1273, 3)
    label(1822, 1279, "20 m", 16)
    ring = [(0, 0), (112, 0), (112, 56), (0, 56)]
    for i, (work, title) in enumerate([("containers", "Container terminal"), ("steel", "Steel yard"), ("bulk", "Bulk handling")]):
        x = 54+626*i
        p = yard_life.yard(ring, work=work, number=21+i, rails=[([(0, 6), (112, 6)], 1.6)])
        plan(p, ring, x, 1594, 5, True)
        label(x, 1632, title, 20, INK, True)
        label(x+560, 1632, f'{len(p["things"])} positions', 16, SEA, anchor="end")
    add('</g></svg>')
    Path(__file__).with_name("life.svg").write_text("\n".join(svg)+"\n", encoding="utf-8")


if __name__ == "__main__":
    sheet()
