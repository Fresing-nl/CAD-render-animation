"""What stands inside the truck cabs, all sizes on one sheet (task 1017a): the room as ``core/vehicles/cab_room.py`` measured it, opened at the left and above, and the
parts of its slots in it. The skin is not drawn: what one sees of floor, walls, back and front ARE the numbers.

    ~/venv/bin/python tools/cab_inside_sheet.py --out /tmp/look                                        every cab, every filled slot, driven from the left (about 2 minutes)
    ~/venv/bin/python tools/cab_inside_sheet.py --out /tmp/look --slot in_driver_seat --drive right --cabs town,site

White balls: the driver's hip and eye; the wheel's ring where nobody has drawn a wheel.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))


def shell(r) -> list:
    """The room's numbers as sheets: floor, tunnel, the right wall, the back, the front up to the screen."""
    import numpy as np
    from fresing_render.core.vehicles import kit

    def grid(name, mat, P, turn=False):
        n, m = P.shape[:2]
        F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
        T = kit.tris(np.array(F))
        V = P.reshape(-1, 3)
        return kit.part(name, mat, np.concatenate([V, V + 1e-4]), np.concatenate([T, T[:, ::-1] + len(V)]), 40)
    top = float(r.above(r.mid)) - .02
    zs = np.linspace(r.floor, top, 16)
    xs = np.linspace(r.back, float(r.ahead(0, r.floor + .1)), 18)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    front = r.ahead(0 * Z, Z)
    X = np.minimum(X, front)
    out = [grid("WALL", "trim", np.stack([X, -r.across(X, Z), Z], 2))]
    ys = np.linspace(-1, 1, 15)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    Y = Y * r.across(r.back + .25, Z)
    out.append(grid("BACK", "trim", np.stack([r.behind(Y, Z, r.back + .25), Y, Z], 2)))
    zs = np.linspace(r.floor, r.dash_top, 8)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    Y = Y * r.across(r.dash, Z)
    out.append(grid("FRONT", "trim", np.stack([r.ahead(Y, Z, r.dash - .05), Y, Z], 2)))
    half = r.across(xs, r.floor + .02)
    P = np.stack([np.stack([xs, k * half, 0 * xs + r.floor], 1) for k in ys], 0)
    out.append(grid("FLOOR", "interior", P))
    x0, x1 = r.back, r.dash
    out.append(kit.rbox("TUNNEL", "interior", (x1 - x0, 2 * r.tunnel_half, r.tunnel_top - r.floor), ((x0 + x1) / 2, 0, (r.tunnel_top + r.floor) / 2), .03, 2))
    for p in (r.hip, r.eye):
        out.append(kit.revolve("BALL", "white", [(.035 * math.sin(a), -.035 * math.cos(a)) for a in np.linspace(0, math.pi, 9)], 16, "x").moved(t=p))
    return out


def model(r, slots=()):
    """The room and what stands in it."""
    from fresing_render.core.vehicles import cab_room as R, kit
    stands, _no = R.filled(r)
    parts, there = shell(r), []
    for st in stands:
        if slots and st.place.slot not in slots or st.place.slot not in R.INSIDE:
            continue
        there.append(st)
        with kit.at_level("close"):
            for side in (1, -1) if st.place.pair else (1,):
                ps = st.part.make(st.v.at("full", False)).parts
                parts += [(p if side > 0 else p.mirrored()).moved(t=(st.place.at[0], side * st.place.at[1], st.place.at[2])) for p in ps]
    if not any(st.place.slot == "in_wheel" for st in there):
        import numpy as np
        a = np.linspace(0, 2 * math.pi, 32, endpoint=False)
        k = math.radians(52)
        ring = np.stack([-.225 * np.cos(a) * math.sin(k), .225 * np.sin(a), .225 * np.cos(a) * math.cos(k)], 1) * [-1, 1, 1]
        parts.append(kit.tube("RING", "white", ring + r.wheel, .010, 8, closed=True))
    return parts, there


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--slot", default="", help="only these slots, with commas between")
    p.add_argument("--cabs", default="", help="only these kinds")
    p.add_argument("--drive", default="left", choices=("left", "right"))
    p.add_argument("--width", type=int, default=520)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--across", type=int, default=4)
    a = p.parse_args(argv)
    import cab_sheet as CS
    import bpy
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(a.out, exist_ok=True)
    scene = CS.ready(a.samples)
    cam, sun = CS.stage(scene)
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, cab_kit, cab_room as R, kit
    sp = V.new("truck", design="truck_town", dirt=0.0, seed=3)
    got = []
    for kind, c in cab_kit.cabs().items():
        for s in c.sizes if not a.cabs or kind in a.cabs.split(",") else ():
            t = time.time()
            r = R.room(kind, s.id, a.drive)
            parts, there = model(r, [q for q in a.slot.split(",") if q])
            m = kit.Model(parts, axles=[])
            arrays, names = bake._arrays(parts, m, {})
            ob = bpy.data.objects.new("room", B._mesh("room", arrays, names, []))
            scene.collection.objects.link(ob)
            for k, v in B.numbers(sp).items():
                ob[k] = v
            ob["fr_far"] = 0
            f = os.path.join(a.out, f"{kind}_{s.id}.jpg")
            x, z = (r.back + r.dash) / 2 + .10, r.floor + .62
            CS.shoot(scene, cam, sun, f, (x + 2.2, 3.9, z + 2.5), (x, -.05, z), 40, .78, a.width)
            bpy.data.objects.remove(ob)
            got.append((f, f"{c.title}: {s.title}", ", ".join(dict.fromkeys(f"{st.part.label.removeprefix('Plain ')} {st.place.wide:.2f} m" for st in there))))
            print(got[-1][1:], round(time.time() - t, 1), "s", flush=True)
    w, h, line = a.width, round(a.width * .78), 40
    rows = math.ceil(len(got) / a.across)
    sheet = Image.new("RGB", (a.across * w, rows * (h + line)), "white")
    d, font = ImageDraw.Draw(sheet), ImageFont.load_default(15)
    for i, (f, title, what) in enumerate(got):
        x, y = i % a.across * w, i // a.across * (h + line)
        sheet.paste(Image.open(f).convert("RGB").resize((w, h)), (x, y))
        d.text((x + 6, y + h + 3), title, "black", font)
        d.text((x + 6, y + h + 20), what[:max(20, w // 8)], (90, 90, 90), font)
    sheet.save(os.path.join(a.out, "sheet.jpg"), quality=88)
    print(os.path.join(a.out, "sheet.jpg"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
