"""0753/0754: parts whose NAME holds a joint word but that hold still: does Find joints propose (and tick) a joint?"""
from common import *
from fresing_render.demo_model import geom as G
C = (.5, .5, .5)
def go(tag, build_fn):
    r = G.Asm(tag); build_fn(r); p = os.path.join(TMP, tag.replace(" ", "_") + ".step"); G.write_step(r, p)
    sc = fresh(p); auto_joints.look(sc)
    print(tag, "->", [(x.kind, x.name, x.count, "ticked" if x.ticked else "not ticked", getattr(x, "why", "") or getattr(x, "reason", "")) for x in auto_joints.rows()] or "nothing")
def two(name):
    def f(r):      # a machine frame and a cabinet beside it, joined by a flat plate lying on both fronts
        r.add(G.Part("MACHINE FRAME", G.box(-1000, 0, 0, 990, 500, 1000), C)); r.add(G.Part("CABINET", G.box(10, 0, 0, 600, 500, 900), C))
        r.add(G.Part(name, G.box(-60, -5, 400, 120, 5, 80), C))
    return f
def rail(railname, blk):
    def f(r):
        r.add(G.Part("PLATFORM", G.box(0, 0, 0, 3000, 1000, 20), C)); r.add(G.Part(railname, G.box(0, 0, 20, 3000, 40, 40), C)); r.add(G.Part(blk, G.box(500, -5, 60, 100, 50, 30), C)); r.add(G.Part("SIGN", G.box(500, -5, 90, 100, 5, 200), C))
    return f
def ring(name):
    def f(r):
        r.add(G.Part("PEDESTAL", G.cyl(300, 500, (0, 0, 0)), C)); r.add(G.Part(name, G.cyl(300, 30, (0, 0, 500)), C)); r.add(G.Part("MOTOR HOUSING", G.cyl(200, 300, (0, 0, 530)), C))
    return f
for n in ("HINGE PLATE", "HINGE BRACKET", "HINGE COVER", "CONNECTION PLATE"): go(n, two(n))
for a, b in (("GUARD RAIL", "SLIDE BLOCK"), ("DIN RAIL", "GUIDE BLOCK"), ("HANDRAIL", "CARRIAGE SENSOR"), ("CABLE TRAY", "SENSOR")): go(a + " + " + b, rail(a, b))
for n in ("SLEWING RING COVER", "SLEWING RING GASKET", "ROTARY TABLE BASE PLATE", "SWIVEL PLATE", "SPACER"): go(n, ring(n))
