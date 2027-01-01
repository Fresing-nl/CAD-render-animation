"""1019a service sheets. Run from repository root with the project's bpy Python.
g++ -O3 -fPIC -shared tasks/1019/a/paint.cpp -o /workspace/scratch/paint.so
~/venv/bin/python tasks/1019/a/pictures.py long_round site electric
"""
from collections import defaultdict
from pathlib import Path
import ctypes
import os
import pickle
import sys

import bpy  # noqa: F401
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import cab_kit, kit, lines, looks, modular as M, truck_frame as F, truck_rig as T

OUT = Path(os.environ.get("REVIEW_DIR", "/workspace/scratch"))
DRAW = ctypes.CDLL(str(OUT/"paint.so")).draw
DRAW.restype = None
DRAW.argtypes = [ctypes.c_int]*2+[ctypes.c_void_p]*2+[ctypes.c_int]+[ctypes.c_void_p]*4+[ctypes.c_int]
INK = "#162c3e"
COLOURS = {"coolant":"#00abc5", "charge air":"#9d54d6", "brake air":"#e6544a",
           "steering oil":"#1979df", "24 V":"#e8ac18", "sensor":"#26b67f",
           "fuel":"#aa6a43", "urea":"#7b91cc", "high voltage":"#ff770e",
           "oil":"#db428e", "exhaust":"#697681", "gas":"#77a424", "hydrogen":"#316d89"}


def font(n, bold=False):
    return ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf", n)


def truck(name):
    sp = V.new("truck", design="truck_"+name, seed=3, quality="full")
    if name == "site":
        sp = V.change(sp, axles="8x4", body="tipper")
    if name == "electric":
        sp = V.change(sp, axles="4x2", engine="electric_axle")
    return F.FRAME.layout(sp)


def make(lay, name):
    """Use the same modular drawings. The cab shell supplies its service pose."""
    path = OUT/(name+".pkl")
    if path.exists() and not os.getenv("REFRESH"):
        with path.open("rb") as f:
            return pickle.load(f)
    parts, doors, roof = [], {}, []
    for p in lay.full_pieces():
        if p.kind in ("cab", "part", "cab_part", "inside") or (
                p.kind == "behind" and p.prefix not in ("behind_bumper.", "behind_steps.", "behind_steps_r.")):
            continue
        with kit.at_level("close"):
            m = M.placed(p.module.make(p.v.at(M.level_of(p.module, "full"), True)), p)
        if p.module.id == "beacons":
            roof.extend(q.moved(t=(0,0,-lay.drop)) for q in m.parts)
            continue
        parts.extend(m.parts)
        doors.update(m.doors)
    print("Chassis", name, len(parts), flush=True)
    if path.exists() and os.getenv("REFRESH") == "frame":
        with path.open("rb") as f:
            folded = pickle.load(f)[2]
    else:
        cab = cab_kit.cab(lay.cab.id, lay.one("cab"), "close", split=True)
        folded = [p.moved(t=(0, 0, lay.drop)) for p in T.service_cab(cab, .87, roof)]
    with path.open("wb") as f:
        pickle.dump((parts, doors, folded), f)
    return parts, doors, folded


def colour(p):
    if p.mat in ("body", "paint", "cab", "body2"):
        return (47, 105, 142)
    if p.mat in ("glass", "window"):
        return (77, 116, 140)
    if p.mat == "orange_plate":
        return (250, 116, 24)
    if p.mat in ("rubber", "dark", "black"):
        return (57, 63, 69)
    if p.mat == "chassis":
        return (75, 86, 94)
    rgb = looks.PLAIN.get(p.mat, ((.16, .19, .21),))[0]
    return np.clip(np.array(rgb)**.46 * 235, 39, 247)


def mesh(ps):
    sizes = np.cumsum([0]+[len(p.V) for p in ps])
    return (np.concatenate([p.V for p in ps]), np.concatenate([p.N for p in ps]),
            np.concatenate([p.T+i for i, p in zip(sizes, ps)]).astype("i4"),
            np.repeat(np.array([colour(p) for p in ps], "f4"), [len(p.T) for p in ps], axis=0))


def camera(view):
    z = np.array(view)/np.linalg.norm(view)
    x = np.cross([0, 0, 1], z)
    x /= np.linalg.norm(x)
    return np.array([x, np.cross(x, z), z])


def render(meshes, view, size, target=None, span=None, matrices=None):
    w, h = size
    axes = camera(view)
    if target is None:
        p = np.concatenate([a[0] for a in meshes.values()]) @ axes.T
        lo, hi = p.min(0), p.max(0)
        target = (lo+hi)*.5 @ axes
        span = max(hi[0]-lo[0], (hi[1]-lo[1])*w/h)*1.075
    scale = w/span
    origin = np.array([w/2, h/2, 0])-scale*(axes@target)
    def project(p):
        return np.array(p) @ axes.T*scale + origin
    image = np.full((h, w, 3), [239, 242, 242], "u1")
    depth = np.full((h, w), -1e6, "f4")
    for node, (v, n, f, c) in meshes.items():
        m = (matrices or {}).get(node)
        r = axes if m is None else axes @ m[:3, :3]
        offset = origin if m is None else origin+scale*(axes @ m[:3, 3])
        screen = np.ascontiguousarray(v @ r.T*scale + offset, "f4")
        normals = np.ascontiguousarray(n @ r.T, "f4")
        DRAW(w, h, image.ctypes.data, depth.ctypes.data, len(f), screen.ctypes.data,
             normals.ctypes.data, f.ctypes.data, c.ctypes.data, int(node == next(reversed(meshes))))
    return Image.fromarray(image), project


def chart(image, project, net, title, caption, keys=None):
    w, h = image.size
    page = Image.new("RGB", (w, h+324), INK)
    page.paste(image, (0, 120))
    d = ImageDraw.Draw(page)
    d.text((62, 26), title, font=font(53, True), fill="white")
    d.text((w-65, 38), caption, anchor="ra", font=font(38), fill="#a5d7db")
    kinds = []
    labels = []
    for number, (key, line) in enumerate(net.lines.items(), 1):
        if keys is not None and key not in keys:
            continue
        colour = COLOURS[line.kind]
        if line.kind not in kinds:
            kinds.append(line.kind)
        pts = [(float(x), float(y)+120) for x, y, _ in project(line.points)]
        d.line(pts, fill=INK, width=13, joint="curve")
        d.line(pts, fill=colour, width=8, joint="curve")
        for a,b in (pts[0], pts[-1]):
            d.ellipse((a-10,b-10,a+10,b+10), fill=colour, outline="white", width=3)
        if caption == "Below":
            anchor = pts[len(pts)//2] if len(pts)>2 else tuple((p+q)*.5 for p,q in zip(*pts))
            if len(pts)==2:
                anchor = (pts[0][0]*number/10 + pts[1][0]*(1-number/10), anchor[1])
            labels.append((number, colour, anchor))
    placed = []
    for number, colour, (x, y) in labels:
        # Keep the runs readable. Place a numbered key in the nearest free
        # space on the outside of its line and use a thin leader to the route.
        sign = -1 if y < h/2+120 else 1
        candidates = ((x+dx,y+sign*dy) for dy in range(84, 640, 72)
                      for dx in (0,-72,72,-144,144,-216,216,-288,288))
        u, v = next(((u,v) for u,v in candidates if 40<u<w-40 and 157<v<h+80
                    and all((u-p)**2+(v-q)**2>70**2 for p,q in placed)), (x,y))
        placed.append((u,v))
        d.line((x,y,u,v),fill=INK,width=7)
        d.line((x,y,u,v),fill=colour,width=4)
        d.ellipse((u-31,v-31,u+31,v+31),fill=INK,outline=colour,width=5)
        d.text((u,v-1),str(number),fill="white",font=font(31,True),anchor="mm")
    for i, kind in enumerate(kinds):
        x, y = 70+(i%5)*615, h+172+62*(i//5)
        d.rounded_rectangle((x, y, x+58, y+29), 10, COLOURS[kind])
        d.text((x+78, y-11), kind.capitalize(), font=font(39), fill="white")
    return page


def stills(name):
    lay = truck(name)
    ps, doors, cab = make(lay, name)
    net = lines.truck(lay)
    print(name, len(net.lines), net.check(), flush=True)
    title = {"long_round":"4 × 2   /   Road tractor", "site":"8 × 4   /   Site tipper", "electric":"4 × 2   /   Electric axle"}[name]
    for view, d, parts in (("below", (0, -.10, -1), ps), ("side", (.09, -1, -.035), ps+cab)):
        im, project = render({"body":mesh(parts)}, d, (3200, 1510))
        page = chart(im, project, net, title, "Below" if view=="below" else "Cab raised")
        page.resize((1600, 917), Image.Resampling.LANCZOS).save(OUT/(name+"-"+view+".jpg"), quality=88, optimize=True)
    with (OUT/(name+".md")).open("w") as out:
        print("| No. | Circuit | Line | From | To | Outside mm |\n|---:|---|---|---|---|---:|",file=out)
        for number, (key, line) in enumerate(net.lines.items(), 1):
            a, b = net.ports[line.start], net.ports[line.end]
            print(f"| {number} | {line.kind} | {key} | {a.part} | {b.part} | {line.diameter*1000:g} |", file=out)
    if name == "long_round":
        wheel_end(ps, net)
        im, _ = render({"body":mesh(ps)}, (.42, .25, -1), (2400, 1500), (-3.60, -.38, .66), 1.65)
        im.resize((1200,750),Image.Resampling.LANCZOS).save(OUT/"detail.jpg",quality=90)


def wheel_end(ps, net):
    keep = [p for p in ps if p.V[:,0].max()>-4.1 and p.V[:,0].min()<-3. and p.V[:,1].min()<-.37
            and not p.node.startswith("wheel") and not p.name.startswith(("MUD","FLAP"))]
    im, proj = render({"body":mesh(keep)}, (-1,-.28,.6), (2100,1400), (-3.82,-.556,.712), 1.07)
    d = ImageDraw.Draw(im)
    for service, labels in [("brake", ("Brake cylinder", "Brake valve")), ("speed", ("Hub pickup", "ABS socket"))]:
        line = net.lines["axle2.right "+service]
        pts = [(float(x),float(y)) for x,y,z in proj(line.points)]
        colour = COLOURS[line.kind]
        d.line(pts, fill=colour, width=8)
        for label,(x,y) in zip(labels,(pts[0],pts[-1])):
            u = max(207,min(1893,x))
            if label == "Brake cylinder":
                u -= 180
            v = y + (120 if label in ("Brake cylinder","Hub pickup") else -120)
            d.line((x,y,u,v), fill=colour,width=6)
            d.ellipse((x-13,y-13,x+13,y+13),fill=colour,outline="white",width=3)
            d.rounded_rectangle((u-195,v-38,u+195,v+38),10,fill=INK,outline=colour,width=4)
            d.text((u,v),label,fill="white",font=font(38,True),anchor="mm")
    im.resize((1200,800),Image.Resampling.LANCZOS).save(OUT/"brakes.jpg",quality=90)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        stills(name)
