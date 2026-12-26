"""Write the test models of a user's OWN lifting gear as STEP assemblies (task 0605; generic, invented – no maker's
product copied).

    python tools/make_test_gear.py <folder>     writes test_gear_<name>.step for every model below
                                                (tests/data/, copies in fresing_render/data/)
    python tools/make_test_gear.py numbers      prints what every model holds (``truth``)

All sizes in mm, Z up. Every part is one solid. Three are tidily named (study 0505's models); four are **badly named
and awkward on purpose** – real gear is: a frame welded as one part, CAD default names, eyes that are only holes in a
plate, six hole positions, a tube modelled solid, hooks named in no listed word.

======================================================================================================================
test_gear_hframe    "HF-12 H-frame spreader"   tidy: one top padeye (Ø80 hole), four hooks under the arm ends named
                    HOOK A / HOOK B / HIJSHAAK C / HAKEN D; decoys: two Ø40 holes through the cross beam at mid height
test_gear_yoke      "YK-3 lifting yoke"        tidy: three Ø90 top holes in ONE plate (HIJSOOG PLAAT, 360 apart – pick
                    one by the centre of gravity), two bottom lugs (ANSCHLAGLASCHE 1 / 2), a ballast box at one end
test_gear_beam      "LB-6 lifting beam"        tidy: one top padeye, two bottom padeyes 6 m apart (PADEYE, PADEYE 1 / 2)
test_gear_welded    "Assembly1"                a 3.0 x 1.8 m frame WELDED AS ONE PART "Part1": four top lugs (Ø60, holes
                    along y) on the long beams, four bottom lugs (Ø50, holes along x) under the corners, two Ø30 drain
                    holes through a long beam at mid height (decoys); a second part "Body3" (a plate block, no points)
test_gear_adjust    "Assembly2"                an adjustable lifting beam, ONE part "Part2": its web plate stands above
                    the top flange with two Ø70 top holes (± 600) and hangs below with SIX Ø50 holes (± 1000, ± 1500,
                    ± 2000) – no padeye is a part of its own; the positions are the pairs ± 2000, ± 1500, ± 1000
test_gear_hollow    "Traverse"                 a tubular spreader whose Ø219 x 10 tube is MODELLED SOLID ("Rohr"); two
                    end pieces ("Endstück 1 / 2") each with a top (Ø65) and a bottom (Ø55) hole; a bolted flange joint
                    in the middle ("Flansch 1 / 2": 8 x Ø22 on a Ø290 circle, axes LEVEL along the tube – decoys)
test_gear_oddhooks  "CH-5"                     a beam with a top BOW of round bar ("BEUGEL") and two hooks named
                    "LASTAUFNAHME" and "Component7"; a handle ("GRIFF": a bow lying level at mid height – a decoy)

``truth(name)`` gives per model (mm): ``top`` (the points to tick), ``top_spare`` (other holes of a yoke), ``bottom``,
``decoy_holes`` (level round holes that are NOT lift points), ``bore_top`` / ``bore_bottom`` (hole Ø, None for a hook or
bow), ``kind`` (SPREADER / FRAME / YOKE / TOOL), ``positions`` (pairs of ``bottom`` indexes, widest first), the volume
as modelled and ``mass_kg`` = volume x 7,850 kg/m³; ``mass_true_kg`` where the model is not the real mass (the tube).
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from fresing_render.demo_model import geom as G  # noqa: E402
from machine_parts import part  # noqa: E402

YELLOW, GREY, RED, BLUE = (0.85, 0.55, 0.05), (0.35, 0.35, 0.38), (0.7, 0.1, 0.08), (0.1, 0.27, 0.45)
STEEL = 7850.0
NAMES = ("hframe", "yoke", "beam", "welded", "adjust", "hollow", "oddhooks")
TIDY = ("hframe", "yoke", "beam")


def padeye(cx, cy, z_base, width=220.0, height=200.0, t=40.0, hole=35.0, along="y", up=True):
    """A padeye plate standing on (up) or hanging from z_base with a round end, its hole's axis level (along x or y).
    Returns (shape, the hole's middle)."""
    sgn = 1.0 if up else -1.0
    hz = z_base + sgn * (height - width / 2)            # the hole's centre = the round end's centre
    if along == "y":                                    # plate in the x-z plane, hole along y
        body = G.box(cx - width / 2, cy - t / 2, min(z_base, hz), width, t, abs(hz - z_base))
        end = G.cyl(width / 2, t, (cx, cy - t / 2, hz), (0, 1, 0))
        h = G.cyl(hole, t + 2, (cx, cy - t / 2 - 1, hz), (0, 1, 0))
    else:
        body = G.box(cx - t / 2, cy - width / 2, min(z_base, hz), t, width, abs(hz - z_base))
        end = G.cyl(width / 2, t, (cx - t / 2, cy, hz), (1, 0, 0))
        h = G.cyl(hole, t + 2, (cx - t / 2 - 1, cy, hz), (1, 0, 0))
    return G.cut(G.fuse(body, end), h), (cx, cy, hz)


def lug_solid(cx, cy, z_base, **kw):
    """A padeye without its hole cut yet (for a frame welded as one part), the hole's cutter and its middle."""
    kw = dict(kw)
    hole = kw.pop("hole", 35.0)
    sh, p = padeye(cx, cy, z_base, hole=0.001, **kw)
    t, along = kw.get("t", 40.0), kw.get("along", "y")
    if along == "y":
        cutter = G.cyl(hole, t + 40, (p[0], p[1] - t / 2 - 20, p[2]), (0, 1, 0))
    else:
        cutter = G.cyl(hole, t + 40, (p[0] - t / 2 - 20, p[1], p[2]), (1, 0, 0))
    return sh, cutter, p


def hook(cx, cy, z_top, R=85.0, r=28.0, shank=260.0):
    """A hook under a beam end: a plate, a shank down from z_top and a bowl (a torus piece about a level axis along y,
    230° round from the shank through the bottom). Returns (shape, the bowl's inside bottom)."""
    zc = z_top - shank - R
    top_plate = G.box(cx + R - 70, cy - 70, z_top - 30, 140, 140, 30)
    sh = G.cyl(r * 1.15, shank + R + 5, (cx + R, cy, zc - 5), (0, 0, 1))
    bowl = G.torus_piece((cx, cy, zc), (0, 1, 0), (cx + R, cy, zc), 230.0, r)
    return G.fuse(top_plate, sh, bowl), (cx, cy, zc - (R - r))


def bow(cx, cy, z_base, R=110.0, r=22.0, leg=90.0, along="y"):
    """A bow of round bar standing on z_base: two legs and a half circle over them (axis level). Returns (shape, the
    bow's inside top – where a hook or shackle sits)."""
    zc = z_base + leg
    if along == "y":
        arch = G.torus_piece((cx, cy, zc), (0, 1, 0), (cx - R, cy, zc), 180.0, r)
        legs = [G.cyl(r, leg + 5, (cx + s * R, cy, z_base), (0, 0, 1)) for s in (-1, 1)]
    else:
        arch = G.torus_piece((cx, cy, zc), (-1, 0, 0), (cx, cy - R, zc), 180.0, r)
        legs = [G.cyl(r, leg + 5, (cx, cy + s * R, z_base), (0, 0, 1)) for s in (-1, 1)]
    foot = G.box(cx - (R + 60 if along == "y" else 60), cy - (60 if along == "y" else R + 60), z_base - 20,
                 2 * (R + 60) if along == "y" else 120, 120 if along == "y" else 2 * (R + 60), 20)
    return G.fuse(foot, arch, *legs), (cx, cy, zc + (R - r))


# ---------------------------------------------------------------------------------------------------------------------
# the three tidy models of study 0505

def hframe():
    a = G.Asm("HF-12 H-frame spreader")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "FRAME", "decoy_holes": 2}
    hx, hy, bh = 1500.0, 1200.0, 300.0                  # arm ends, beam depth; the beams' tops at z = 0
    a.add(part("CROSS BEAM", G.cut(G.box(-hx, -100, -bh, 2 * hx, 200, bh),
                                   G.cyl(20, 202, (0, -101, -bh / 2 - 60), (0, 1, 0)),
                                   G.cyl(20, 202, (800, -101, -bh / 2), (0, 1, 0))), YELLOW))
    for i, x in enumerate((-hx, hx)):
        a.add(part(f"SIDE BEAM {i + 1}", G.box(x - 110, -hy - 110, -bh - 1, 220, 2 * hy + 220, bh + 2), YELLOW))
    sh, p = padeye(0, 0, 0.0, width=260, height=280, t=50, hole=40, along="y")
    a.add(part("PADEYE TOP", sh, RED))
    t["top"].append(p)
    names = ["HOOK A", "HOOK B", "HIJSHAAK C", "HAKEN D"]
    k = 0
    for x in (-hx, hx):
        for y in (-hy, hy):
            sh, p = hook(x, y, -bh - 1)
            a.add(part(names[k], sh, GREY))
            t["bottom"].append(p)
            k += 1
    t["bore_top"], t["bore_bottom"] = [80.0], [None] * 4
    return a, t


def yoke():
    a = G.Asm("YK-3 lifting yoke")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "YOKE", "decoy_holes": 0}
    L, bh = 2400.0, 360.0
    a.add(part("YOKE BEAM", G.box(-L / 2, -120, -bh, L, 240, bh), YELLOW))
    plate = G.box(-520, -30, 0, 1040, 60, 260)
    holes = [G.cyl(45, 62, (x, -31, 150), (0, 1, 0)) for x in (-360.0, 0.0, 360.0)]
    a.add(part("HIJSOOG PLAAT", G.cut(plate, *holes), RED))
    # the ballast moves the centre of gravity ~70 mm towards +x: the middle hole is still the nearest
    t["top"] = [(0.0, 0.0, 150.0)]
    t["top_spare"] = [(-360.0, 0.0, 150.0), (360.0, 0.0, 150.0)]
    for i, x in enumerate((-L / 2 + 200, L / 2 - 200)):
        sh, p = padeye(x, 0, -bh, width=200, height=230, t=40, hole=32, along="y", up=False)
        a.add(part(f"ANSCHLAGLASCHE {i + 1}", sh, RED))
        t["bottom"].append(p)
    a.add(part("BALLAST", G.box(L / 2 - 500, -120, -bh - 200, 400, 240, 200), GREY))
    t["bore_top"], t["bore_bottom"] = [90.0], [64.0, 64.0]
    return a, t


def beam():
    a = G.Asm("LB-6 lifting beam")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "SPREADER", "decoy_holes": 0}
    L, bh = 6400.0, 400.0
    a.add(part("BEAM", G.box(-L / 2, -110, -bh, L, 220, bh), YELLOW))
    sh, p = padeye(0, 0, 0.0, width=240, height=260, t=50, hole=38, along="y")
    a.add(part("PADEYE", sh, RED))
    t["top"].append(p)
    for i, x in enumerate((-3000.0, 3000.0)):
        sh, p = padeye(x, 0, -bh, width=200, height=220, t=40, hole=30, along="y", up=False)
        a.add(part(f"PADEYE {i + 1}", sh, RED))
        t["bottom"].append(p)
    t["bore_top"], t["bore_bottom"] = [76.0], [60.0, 60.0]
    return a, t


# ---------------------------------------------------------------------------------------------------------------------
# the awkward ones

def welded():
    """A frame welded as one part with CAD default names."""
    a = G.Asm("Assembly1")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "FRAME", "decoy_holes": 2}
    hx, hy, b = 1500.0, 900.0, 150.0                    # the frame's middle lines, the beams' section; tops at z = 0
    solids = [G.box(-hx - b / 2, s * hy - b / 2, -b, 2 * hx + b, b, b) for s in (-1, 1)]
    solids += [G.box(s * hx - b / 2, -hy - b / 2, -b, b, 2 * hy + b, b) for s in (-1, 1)]
    cutters = []
    for sx in (-1, 1):                                   # top lugs on the long beams, holes along y
        for sy in (-1, 1):
            sh, c, p = lug_solid(sx * 1000.0, sy * hy, 0.0, width=180, height=190, t=30, hole=30, along="y")
            solids.append(sh)
            cutters.append(c)
            t["top"].append(p)
    for sx in (-1, 1):                                   # bottom lugs under the corners, holes along x
        for sy in (-1, 1):
            sh, c, p = lug_solid(sx * hx, sy * hy, -b, width=160, height=170, t=30, hole=25, along="x", up=False)
            solids.append(sh)
            cutters.append(c)
            t["bottom"].append(p)
    # two drain holes through one long beam, level, at mid height of the item: not lift points
    cutters += [G.cyl(15, b + 40, (x, -hy - b / 2 - 20, -b / 2), (0, 1, 0)) for x in (-400.0, 400.0)]
    a.add(part("Part1", G.cut(G.fuse(*solids), *cutters), YELLOW))
    a.add(part("Body3", G.box(-150, -hy - b / 2 - 12, -b + 20, 300, 12, 110), GREY))      # a plate on the side
    t["bore_top"], t["bore_bottom"] = [60.0] * 4, [50.0] * 4
    return a, t


def adjust():
    """An adjustable lifting beam, one part: the eyes are holes in its web plate; six bottom hole positions."""
    a = G.Asm("Assembly2")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "SPREADER", "decoy_holes": 0}
    L, bh, bw = 4600.0, 300.0, 200.0
    flange_t, web_t = 20.0, 30.0
    body = [G.box(-L / 2, -bw / 2, -flange_t, L, bw, flange_t),                       # top flange, top at z = 0
            G.box(-L / 2, -bw / 2, -bh, L, bw, flange_t),                             # bottom flange
            G.box(-L / 2, -web_t / 2, -bh, L, web_t, bh),                             # the web
            G.box(-800, -web_t / 2, 0, 1600, web_t, 180),                             # the web plate above: top holes
            G.box(-L / 2 + 100, -web_t / 2, -bh - 150, L - 200, web_t, 150)]          # … and below: six holes
    cutters = []
    for x in (-600.0, 600.0):
        cutters.append(G.cyl(35, web_t + 40, (x, -web_t / 2 - 20, 100), (0, 1, 0)))
        t["top"].append((x, 0.0, 100.0))
    for x in (-2000.0, -1500.0, -1000.0, 1000.0, 1500.0, 2000.0):
        cutters.append(G.cyl(25, web_t + 40, (x, -web_t / 2 - 20, -bh - 80), (0, 1, 0)))
        t["bottom"].append((x, 0.0, -bh - 80.0))
    a.add(part("Part2", G.cut(G.fuse(*body), *cutters), BLUE))
    t["positions"] = [[0, 5], [1, 4], [2, 3]]             # ± 2000, ± 1500, ± 1000
    t["bore_top"], t["bore_bottom"] = [70.0] * 2, [50.0] * 6
    return a, t


def hollow():
    """A tubular spreader whose tube is modelled solid; a bolted flange joint in the middle (level bolt holes)."""
    a = G.Asm("Traverse")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "SPREADER", "decoy_holes": 16}
    L, ro, wall = 4000.0, 109.5, 10.0
    a.add(part("Rohr", G.cyl(ro, L, (-L / 2, 0, 0), (1, 0, 0)), YELLOW))              # SOLID – really Ø219 x 10
    for i, s in enumerate((-1, 1)):
        x = s * (L / 2 - 20)
        plate = G.box(x - 20, -90, -330, 40, 180, 660)                               # a plate through the tube's end
        top = G.cyl(32.5, 60, (x - 30, 0, 250), (1, 0, 0))
        bot = G.cyl(27.5, 60, (x - 30, 0, -250), (1, 0, 0))
        cap = G.cyl(ro + 8, 60, (x - 30, 0, 0), (1, 0, 0))
        a.add(part(f"Endstück {i + 1}", G.cut(G.fuse(plate, cap), top, bot), RED))
        t["top"].append((x, 0.0, 250.0))
        t["bottom"].append((x, 0.0, -250.0))
    for i, s in enumerate((-1, 1)):
        x0 = -25.0 if s < 0 else 0.0
        fl = G.tube(170.0, ro, 25.0, (x0, 0, 0), (1, 0, 0))
        bolts = [G.cyl(11, 29, (x0 - 2, 145 * math.cos(k * math.pi / 4 + math.pi / 8),
                                145 * math.sin(k * math.pi / 4 + math.pi / 8)), (1, 0, 0)) for k in range(8)]
        a.add(part(f"Flansch {i + 1}", G.cut(fl, *bolts), GREY))
    t["bore_top"], t["bore_bottom"] = [65.0] * 2, [55.0] * 2
    tube = math.pi * (ro ** 2 - (ro - wall) ** 2) * L
    t["hollow_less_mm3"] = math.pi * ro ** 2 * L - tube                               # the model's extra volume
    return a, t


def oddhooks():
    """Hooks and a top bow named in none of the listed words; a handle bow lying level at mid height."""
    a = G.Asm("CH-5")
    t = {"top": [], "bottom": [], "top_spare": [], "kind": "SPREADER", "decoy_holes": 0}
    L, bh = 2600.0, 220.0
    a.add(part("TRAEGER", G.box(-L / 2, -90, -bh, L, 180, bh), YELLOW))
    sh, p = bow(0, 0, 0.0, R=110, r=22, leg=90, along="y")
    a.add(part("BEUGEL", sh, RED))
    t["top"].append(p)
    for name, x in (("LASTAUFNAHME", -1100.0), ("Component7", 1100.0)):
        sh, p = hook(x, 0, -bh)
        a.add(part(name, sh, GREY))
        t["bottom"].append(p)
    # a handle: a half circle of bar lying LEVEL on the beam's side at mid height (its axis is plumb): no lift point
    zc = -bh / 2 + 0.0
    handle = G.fuse(G.torus_piece((0, -90 - 60, zc), (0, 0, 1), (-80, -90 - 60, zc), 180.0, 10.0),
                    *[G.cyl(10, 65, (s * 80, -90 - 60, zc), (0, 1, 0)) for s in (-1, 1)])
    a.add(part("GRIFF", handle, GREY))
    t["bore_top"], t["bore_bottom"] = [None], [None, None]
    return a, t


MODELS = {"hframe": hframe, "yoke": yoke, "beam": beam, "welded": welded, "adjust": adjust, "hollow": hollow,
          "oddhooks": oddhooks}
_MADE: dict = {}


def model(name: str):
    """(assembly, truth) of one model, made once."""
    if name not in _MADE:
        asm, t = MODELS[name]()
        vol = sum(G.volume(n.shape) for n, *_ in G.walk(asm) if isinstance(n, G.Part))
        t["volume_mm3"] = vol
        t["mass_kg"] = vol * 1e-9 * STEEL
        if "hollow_less_mm3" in t:
            t["mass_true_kg"] = (vol - t["hollow_less_mm3"]) * 1e-9 * STEEL
        t["parts"] = [n.name for n, *_ in G.walk(asm) if isinstance(n, G.Part)]
        t["name"] = asm.name
        _MADE[name] = (asm, t)
    return _MADE[name]


def truth(name: str) -> dict:
    return model(name)[1]


def file_name(name: str) -> str:
    return f"test_gear_{name}.step"


def check(say=print) -> None:
    """The maker's own checks: every point lies where its model says, the counts add up."""
    for name in NAMES:
        asm, t = model(name)
        assert t["top"] and t["bottom"], name
        zt, zb = min(p[2] for p in t["top"]), max(p[2] for p in t["bottom"])
        assert zb < zt, (name, "a bottom point above a top point")
        assert len(t["bore_top"]) == len(t["top"]) and len(t["bore_bottom"]) == len(t["bottom"]), name
        say(f"{name}: {asm.name!r} {len(t['parts'])} parts, {len(t['top'])} top + {len(t['top_spare'])} spare, "
            f"{len(t['bottom'])} bottom, {t['decoy_holes']} decoy holes, {t['mass_kg']:.1f} kg as modelled"
            + (f" ({t['mass_true_kg']:.1f} kg real)" if "mass_true_kg" in t else ""))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "numbers"
    if out == "numbers":
        check()
    else:
        os.makedirs(out, exist_ok=True)
        check()
        for n in NAMES:
            G.write_step(model(n)[0], os.path.join(out, file_name(n)))
            print("wrote", os.path.join(out, file_name(n)))
