"""0797 breaks a rule three other tools lean on ("the machine stands at 0"): each one after a drag up the hill."""
from common import *
def top_spot(t):
    g = [(float(t.height(x, y)), x, y) for x in range(-55, 56, 5) for y in range(-55, 56, 5)]
    return max(g)
def start():
    sc = scene(); root = machine(sc); t = hills(sc, 160.0, 12.0); z, x, y = top_spot(t); return sc, root, t, x, y
def line(what, sc, root, floor=None):
    x, y = root.matrix_world.translation[:2]; g = float(MS.terrain(sc).height(x, y))
    print(f"  {what}: machine's feet at {low(root):+.2f} m; ground {g:+.2f} m" + (f"; hall floor {floor:+.2f} m -> machine {low(root)-floor:+.2f} m off its floor" if floor is not None else f" -> {low(root)-g:+.2f} m off the ground"))
print("1 drag into a store on the hill, store moved 1 m")
sc, root, t, x, y = start(); bid = MS.add(sc, "store", x, y); D.drag_to(sc, [root], x, y)
line("dragged in", sc, root, MS.building(sc, bid).level); MS.move(sc, bid, 1.0, 0.0); line("store moved 1 m", sc, root, MS.building(sc, bid).level)
print("  page's problems:", MS.problems(sc))
print("2 drag up the hill, then Outdoor > the machine's pad fitted")
sc, root, t, x, y = start(); D.drag_to(sc, [root], x, y); line("dragged", sc, root); MT.fit_pad(sc); line("Fit the pad", sc, root)
print("4 drag up the hill, then a ready-made hall round the machine (Simple page)")
MPR = mod("maker_presets"); sc, root, t, x, y = start(); D.drag_to(sc, [root], x, y)
e = [p for p in MPR.presets() if "ssembly" in p.name][0]; MPR.use(sc, MPR.load(e, sc))
b = MS.machine_buildings(sc); print("  the hall stands round it:", bool(b)); line("hall made", sc, root, MS.building(sc, sorted(b)[0]).level if b else 0.0)
print("5 as 1, but by the page: a store added round the machine on the hill, then its level field")
sc, root, t, x, y = start(); D.drag_to(sc, [root], x, y); bid = MS.add(sc, "store", x, y); line("store added round it", sc, root, MS.building(sc, bid).level)
try: MS.set_level(sc, bid, 1.0)
except Exception as ex: print("  Floor level refused:", ex)
