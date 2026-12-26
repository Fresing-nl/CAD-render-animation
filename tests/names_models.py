"""Task 0753 (held out): small INVENTED assemblies whose joints only a part's NAME can tell – made at test time.

Written by the task's independent breaker, before the names step was tuned and without reading the finder. Every part
is ONE solid, drawn the way a supplier's CAD file comes: parts touch, a bought part (hinge, slewing ring, rotary
actuator, cylinder) is one solid with no inner gap, a carriage lies on its rail with no play. Sizes in mm.

    python tests/names_models.py <folder>          # writes names_en.step, names_nlde.step, names_control.step

Models (each under 60 parts; the truth is ``tests/data/auto_joints/names_<model>.json``):

``names_en`` – English names and catalogue-style codes, six stations on one FLOOR PLATE (z -30 … 0):
  door      (0, -1000)  DOOR FRAME (a portal, one solid, posts 120 x 120, 2220 high), DOOR LEAF (800 x 25 x 2070, 10 mm
                        from the post, 20 mm over the floor), 2 x DOOR HINGE (knuckle Ø16 + two 3 mm leaves, one solid)
                        screwed flat on the post's and the leaf's front faces: the leaf turns about the knuckles' axis
  slew      (2500, -800) PEDESTAL (tube + flange), SLEWING RING (one solid: inner ring r 300 … 380 bolted from below to
                        the flange, outer ring r 420 … 500 bolted from above to the TURNTABLE; a bridge between them),
                        TURNTABLE (disc r 520); 6 + 6 ISO 4017 M16 bolts with ISO 4032 nuts
  rail      (3500, -800) HGR20 RAIL (box 600 x 20 x 18) on the floor, HGH20CA BLOCK (box) lying on it with no play,
                        SLIDE PLATE (a rider) on the block: the block slides along the rail (x)
  actuator  (0, 800)    MOUNTING BRACKET (plate), ROTARY ACTUATOR (a cylinder Ø80 x 70, one solid, axis y), ARM on its
                        front face: the arm turns about the actuator's axis
  cylinder  (1500, 800) CYLINDER BRACKET (plate with two bores Ø20.2), PNEUMATIC CYLINDER D32x100 (barrel Ø44 + rod Ø16,
                        one solid) with its back face on the bracket and its rod end on the GUIDED PLATE (a plate fused
                        with two guide rods Ø20 that run in the bracket's bores): the plate slides along x
  shaft     (3000, 800) BEARING HOUSING (box, bore Ø47), 2 x BEARING 6204 (rings Ø47 / Ø20, pressed in: no play), SHAFT
                        Ø20 through them (no play): the shaft turns

``names_nlde`` – Dutch and German words, the same kinds drawn otherwise (other sizes, other directions):
  deur      KOZIJN (not a word the data file knows: a plain name), DEUR, 3 x SCHARNIER; the door turned 90° (it closes
            along y)
  draaikrans KOLOM (pedestal), DRAAIKRANS (one solid), BOVENBOUW (not in the data file), 8 + 8 DIN 931 / DIN 934 M16
  schiene   FUEHRUNGSSCHIENE along y, FUEHRUNGSWAGEN drawn as a U that wraps the rail (both sides and the top touch, no
            play), TRAEGERPLATTE on it
  draai     STEUNBLOK (not in the data file as one word – BLOK words are), DRAAICILINDER (a Dutch rotary actuator: a
            CILINDER word that must TURN), ZWENKARM (not in the data file) on top: a vertical axis
  zylinder  HALTER (block), ZYLINDERROHR (tube Ø50 / bore Ø20, standing; the data file reads it as a pipe) and
            KOLBENSTANGE (rod Ø20 in that bore with no play, one radius: a bare shaft in a bore to the shapes) – two
            parts: the rod slides up and down
  welle     LAGERGEHAEUSE, 2 x RILLENKUGELLAGER 6204, WELLE along y

``names_control`` – the geometry of ``names_en`` part for part, every part that is not a fastener named "Part<n>",
"Teil<n>" or "Onderdeel<n>" in turn and every sub-assembly "Assembly<n>" (``CONTROL_NAMES``). The ISO bolt and nut
names stay: they are 0751's shape-step rule (fasteners glue what they touch), not the names step under test.

Nothing of a real design: every size is made up; the codes (HGR20, HGH20CA, 6204) are catalogue-style sizes.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from fresing_render.demo_model import geom as g  # noqa: E402

MODELS = ("names_en", "names_nlde", "names_control")

GREY = (0.55, 0.57, 0.6)
DARK = (0.2, 0.21, 0.23)
BLUE = (0.18, 0.32, 0.55)
YELLOW = (0.86, 0.68, 0.12)

# names_en's roles -> the control's meaningless names (fasteners keep theirs). Kept here so the control's truth file
# can name the same parts.
CONTROL_NAMES = {
    "FLOOR PLATE": "Part1", "DOOR FRAME": "Teil2", "DOOR LEAF": "Onderdeel3", "DOOR HINGE": "Part4",
    "PEDESTAL": "Teil5", "SLEWING RING": "Onderdeel6", "TURNTABLE": "Part7",
    "HGR20 RAIL": "Teil8", "HGH20CA BLOCK": "Onderdeel9", "SLIDE PLATE": "Part10",
    "MOUNTING BRACKET": "Teil11", "ROTARY ACTUATOR": "Onderdeel12", "ARM": "Part13",
    "CYLINDER BRACKET": "Teil14", "PNEUMATIC CYLINDER D32x100": "Onderdeel15", "GUIDED PLATE": "Part16",
    "BEARING HOUSING": "Teil17", "BEARING 6204": "Onderdeel18", "SHAFT": "Part19",
    # sub-assemblies
    "NAMES-EN": "Assembly1", "DOOR.ASM": "Assembly2", "LEAF.ASM": "Assembly3", "SLEW.ASM": "Assembly4",
    "TOP.ASM": "Assembly5", "RAIL.ASM": "Assembly6", "CARRIAGE.ASM": "Assembly7", "ACTUATOR.ASM": "Assembly8",
    "ARM.ASM": "Assembly9", "CYLINDER.ASM": "Assembly10", "PLATE.ASM": "Assembly11", "SHAFT.ASM": "Assembly12",
    "ROTOR.ASM": "Assembly13",
}


class Namer:
    """Gives every part / assembly its name: as written, or the control's meaningless one (fasteners kept)."""

    def __init__(self, control: bool):
        self.control = control

    def __call__(self, name: str) -> str:
        if not self.control or name.startswith(("ISO ", "DIN ")):
            return name
        return CONTROL_NAMES[name]

    def part(self, name, shape, color=GREY):
        return g.Part(self(name), shape, color)

    def asm(self, name):
        return g.Asm(self(name))


# ------------------------------------------------------------------------------------------------ the pieces

def bolt(L: float):
    """An M16 bolt pointing +z: head Ø24 z -10 … 0, shank Ø16 z 0 … L."""
    return g.fuse(g.cyl(12.0, 10.0, (0, 0, -10.0)), g.cyl(8.0, L))


def nut():
    """An M16 nut z 0 … 13, bore Ø16."""
    return g.tube(12.0, 8.0, 13.0)


def hinge(r: float, h: float, wing: float = 55.0):
    """A one-solid hinge in its own frame: the knuckle (radius r, height h) on the z axis at (0, r), two 3 mm leaves
    in the plane y 0 … 3, one to -x and one to +x."""
    return g.fuse(g.cyl(r, h, (0.0, r, 0.0)), g.box(-wing, 0.0, 0.0, wing, 3.0, h), g.box(0.0, 0.0, 0.0, wing, 3.0, h))


def door(n: Namer, names, *, width, post, depth, height, leaf_t, gap, hinge_r, hinge_h, hinge_zs, leaf_z=20.0):
    """A door station in its own frame: the frame's left post x -post … 0, the leaf x gap … gap + width, both front
    faces in the plane y = depth; the hinges' axis at x = gap / 2, y = depth + hinge_r."""
    frame_n, leaf_n, hinge_n, asm_n, leaf_asm_n = names
    a = n.asm(asm_n)
    span = gap + width + gap
    frame = g.fuse(g.box(-post, 0, 0, post, depth, height), g.box(span, 0, 0, post, depth, height),
                   g.box(-post, 0, height - post, span + 2 * post, depth, post))
    a.add(n.part(frame_n, frame, YELLOW))
    la = n.asm(leaf_asm_n)
    la.add(n.part(leaf_n, g.box(gap, depth - leaf_t, leaf_z, width, leaf_t, height - post - 10.0 - leaf_z), BLUE))
    h = n.part(hinge_n, hinge(hinge_r, hinge_h), DARK)
    for z in hinge_zs:
        a.add(h, g.T(gap / 2.0, depth, z))
    a.add(la)
    return a


def slew(n: Namer, names, *, r_tube, r_tube_in, h_ped, r_flange, ring, r_top, top_t, bolt_n, r_in_bolts, r_out_bolts,
         bolt_name, nut_name):
    """A slewing ring station, axis = the station's z axis. ``ring`` = (r inner, r inner ring out, r outer ring in,
    r outer, inner ring height, step): inner ring z f … f + hi, outer ring z f + step … f + hi + step, a bridge between
    them (z f + step … f + hi). The flange's top f = h_ped + 40."""
    ped_n, ring_n, top_n, asm_n, top_asm_n = names
    ri, rim, rom, ro, hi, step = ring
    f = h_ped + 40.0
    a = n.asm(asm_n)
    ped = g.revolve([(r_tube_in, 0.0), (r_tube, 0.0), (r_tube, h_ped), (r_flange, h_ped), (r_flange, f),
                     (r_tube_in, f)])
    holes_in = [(r_in_bolts * math.cos(2 * math.pi * k / bolt_n), r_in_bolts * math.sin(2 * math.pi * k / bolt_n))
                for k in range(bolt_n)]
    holes_out = [(r_out_bolts * math.cos(2 * math.pi * (k + 0.5) / bolt_n),
                  r_out_bolts * math.sin(2 * math.pi * (k + 0.5) / bolt_n)) for k in range(bolt_n)]
    ped = g.cut(ped, *[g.cyl(9.0, 60.0, (x, y, h_ped - 10.0)) for x, y in holes_in])
    a.add(n.part(ped_n, ped, YELLOW))
    rg = g.revolve([(ri, f), (rim, f), (rim, f + step), (ro, f + step), (ro, f + hi + step), (rom, f + hi + step),
                    (rom, f + hi), (ri, f + hi)])
    rg = g.cut(rg, *[g.cyl(9.0, hi + 2 * step, (x, y, f - step)) for x, y in holes_in + holes_out])
    a.add(n.part(ring_n, rg, DARK))
    top_z = f + hi + step
    top = g.cut(g.cyl(r_top, top_t, (0, 0, top_z)), *[g.cyl(9.0, top_t + 2, (x, y, top_z - 1)) for x, y in holes_out])
    b_low = n.part(bolt_name, bolt(130.0), DARK)
    nt = n.part(nut_name, nut(), DARK)
    for x, y in holes_in:                                        # from below: head under the flange, nut on the ring
        a.add(b_low, g.T(x, y, h_ped))
        a.add(nt, g.T(x, y, f + hi))
    ta = n.asm(top_asm_n)
    ta.add(n.part(top_n, top, BLUE))
    for x, y in holes_out:                                       # from above: head on the top, nut under the outer ring
        ta.add(b_low, g.T(x, y, top_z + top_t) @ g.Rot((1, 0, 0), 180))
        ta.add(nt, g.T(x, y, f + step - 13.0))
    a.add(ta)
    return a


def shaft_station(n: Namer, names, *, along):
    """A housing 80 long with a bore Ø47, two 6204 rings pressed in at its ends, a shaft Ø20 through them. Built along
    x, then turned so the shaft lies along ``along`` (x or y); the shaft's axis 150 over the floor."""
    house_n, bearing_n, shaft_n, asm_n, rotor_n = names
    a = n.asm(asm_n)
    a.add(n.part(house_n, g.cut(g.box(0, -40, 0, 80, 80, 200), g.cyl(23.5, 82, (-1, 0, 150), (1, 0, 0))), YELLOW))
    b = n.part(bearing_n, g.tube(23.5, 10.0, 14.0, (0, 0, 150), (1, 0, 0)), DARK)
    a.add(b)
    a.add(b, g.T(66, 0, 0))
    ra = n.asm(rotor_n)
    ra.add(n.part(shaft_n, g.cyl(10.0, 160.0, (-40, 0, 150), (1, 0, 0)), GREY))
    a.add(ra)
    return a, (g.Rot((0, 0, 1), 90) if along == "y" else g.T())


# ------------------------------------------------------------------------------------------------ the models

def model_en(control: bool = False) -> g.Asm:
    n = Namer(control)
    root = n.asm("NAMES-EN")
    root.add(n.part("FLOOR PLATE", g.box(-500, -1500, -30, 5000, 3000, 30), GREY))

    root.add(door(n, ("DOOR FRAME", "DOOR LEAF", "DOOR HINGE", "DOOR.ASM", "LEAF.ASM"), width=800.0, post=120.0,
                  depth=120.0, height=2220.0, leaf_t=25.0, gap=10.0, hinge_r=8.0, hinge_h=120.0,
                  hinge_zs=(300.0, 1700.0)), g.T(0, -1000, 0))

    root.add(slew(n, ("PEDESTAL", "SLEWING RING", "TURNTABLE", "SLEW.ASM", "TOP.ASM"), r_tube=300.0, r_tube_in=260.0,
                  h_ped=500.0, r_flange=390.0, ring=(300.0, 380.0, 420.0, 500.0, 80.0, 20.0), r_top=520.0, top_t=40.0,
                  bolt_n=6, r_in_bolts=340.0, r_out_bolts=460.0, bolt_name="ISO 4017 M16x130",
                  nut_name="ISO 4032 M16"), g.T(2500, -800, 0))

    ra = n.asm("RAIL.ASM")
    ra.add(n.part("HGR20 RAIL", g.box(0, -10, 0, 600, 20, 18), GREY))
    ca = n.asm("CARRIAGE.ASM")
    ca.add(n.part("HGH20CA BLOCK", g.box(250, -22, 18, 90, 44, 28), DARK))
    ca.add(n.part("SLIDE PLATE", g.box(220, -50, 46, 150, 100, 12), BLUE))
    ra.add(ca)
    root.add(ra, g.T(3500, -800, 0))

    aa = n.asm("ACTUATOR.ASM")
    aa.add(n.part("MOUNTING BRACKET", g.box(-60, -20, 0, 120, 20, 300), YELLOW))
    aa.add(n.part("ROTARY ACTUATOR", g.cyl(40.0, 70.0, (0, 0, 200), (0, 1, 0)), DARK))
    arm = n.asm("ARM.ASM")
    arm.add(n.part("ARM", g.box(-20, 70, 170, 40, 15, 280), BLUE))
    aa.add(arm)
    root.add(aa, g.T(0, 800, 0))

    cy = n.asm("CYLINDER.ASM")
    cy.add(n.part("CYLINDER BRACKET", g.cut(g.box(-20, -90, 0, 20, 180, 400),
                                            *[g.cyl(10.1, 24, (-22, y, 300), (1, 0, 0)) for y in (-60, 60)]), YELLOW))
    cy.add(n.part("PNEUMATIC CYLINDER D32x100", g.fuse(g.cyl(22.0, 150.0, (0, 0, 300), (1, 0, 0)),
                                                       g.cyl(8.0, 100.0, (150, 0, 300), (1, 0, 0))), DARK))
    pa = n.asm("PLATE.ASM")
    pa.add(n.part("GUIDED PLATE", g.fuse(g.box(250, -90, 220, 20, 180, 160),
                                         *[g.cyl(10.0, 310.0, (-60, y, 300), (1, 0, 0)) for y in (-60, 60)]), BLUE))
    cy.add(pa)
    root.add(cy, g.T(1500, 800, 0))

    sa, turn = shaft_station(n, ("BEARING HOUSING", "BEARING 6204", "SHAFT", "SHAFT.ASM", "ROTOR.ASM"), along="x")
    root.add(sa, g.T(3000, 800, 0) @ turn)
    return root


def model_nlde() -> g.Asm:
    n = Namer(False)
    root = n.asm("NAMES-NLDE")
    root.add(n.part("GRONDPLAAT", g.box(-1500, -1500, -30, 6000, 3500, 30), GREY))

    root.add(door(n, ("KOZIJN", "DEUR", "SCHARNIER", "DEUR.ASM", "VLEUGEL.ASM"), width=900.0, post=140.0,
                  depth=100.0, height=2300.0, leaf_t=30.0, gap=12.0, hinge_r=9.0, hinge_h=100.0,
                  hinge_zs=(250.0, 1050.0, 1850.0)), g.T(-600, -800, 0) @ g.Rot((0, 0, 1), 90))

    root.add(slew(n, ("KOLOM", "DRAAIKRANS", "BOVENBOUW", "KRAAN.ASM", "BOVENBOUW.ASM"), r_tube=400.0, r_tube_in=350.0,
                  h_ped=600.0, r_flange=500.0, ring=(380.0, 470.0, 520.0, 620.0, 80.0, 20.0), r_top=640.0, top_t=40.0,
                  bolt_n=8, r_in_bolts=430.0, r_out_bolts=570.0, bolt_name="DIN 931 M16x130",
                  nut_name="DIN 934 M16"), g.T(1000, -500, 0))

    ra = n.asm("ACHSE.ASM")
    ra.add(n.part("FUEHRUNGSSCHIENE", g.box(-10, 0, 0, 20, 600, 18), GREY))
    ca = n.asm("SCHLITTEN.ASM")
    ca.add(n.part("FUEHRUNGSWAGEN", g.cut(g.box(-22, 250, 4, 44, 90, 42), g.box(-10, 249, 3, 20, 92, 15)), DARK))
    ca.add(n.part("TRAEGERPLATTE", g.box(-50, 220, 46, 100, 150, 12), BLUE))
    ra.add(ca)
    root.add(ra, g.T(2500, -1000, 0))

    da = n.asm("ZWENK.ASM")
    da.add(n.part("STEUNBLOK", g.box(-80, -80, 0, 160, 160, 300), YELLOW))
    da.add(n.part("DRAAICILINDER", g.cyl(35.0, 60.0, (0, 0, 300)), DARK))
    za = n.asm("ZWENKARM.ASM")
    za.add(n.part("ZWENKARM", g.box(-25, -25, 360, 325, 50, 15), BLUE))
    da.add(za)
    root.add(da, g.T(-500, 1000, 0))

    zy = n.asm("ZYLINDER.ASM")
    zy.add(n.part("HALTER", g.box(-60, -60, 0, 120, 120, 100), YELLOW))
    zy.add(n.part("ZYLINDERROHR", g.tube(25.0, 10.0, 200.0, (0, 0, 100)), DARK))
    sa_ = n.asm("STANGE.ASM")
    sa_.add(n.part("KOLBENSTANGE", g.cyl(10.0, 280.0, (0, 0, 140)), GREY))
    zy.add(sa_)
    root.add(zy, g.T(700, 1000, 0))

    wa, turn = shaft_station(n, ("LAGERGEHAEUSE", "RILLENKUGELLAGER 6204", "WELLE", "WELLE.ASM", "LAEUFER.ASM"),
                             along="y")
    root.add(wa, g.T(2500, 1000, 0) @ turn)
    return root


def build(model: str) -> g.Asm:
    return {"names_en": lambda: model_en(False), "names_nlde": model_nlde,
            "names_control": lambda: model_en(True)}[model]()


def make(folder: str, models=MODELS) -> dict:
    """Writes the models' STEP files into ``folder``; returns model -> path."""
    os.makedirs(folder, exist_ok=True)
    out = {}
    for m in models:
        root = build(m)
        path = os.path.join(folder, m + ".step")
        g.write_step(root, path)
        out[m] = path
    return out


if __name__ == "__main__":
    for m, p in make(sys.argv[1] if len(sys.argv) > 1 else ".").items():
        print(m, g.count_parts(build(m)), p)
