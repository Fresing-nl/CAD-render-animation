"""Pictures of excavators' attachments (task 0908e): contact sheets while drawing, and the page for the owner's OK.

    ~/venv/bin/python tools/attachment_sheet.py contact --out /tmp/x --only cable,rock_bucket --tonnes 22 [--colour] [--pose open=30] [--level light]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np

YELLOW, GREY = "#E8A200", "#808080"


def scene_of(width, height, samples):
    import bpy
    import fresing_render                                             # noqa: F401
    import vehicle_sheet as VS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam, sun = VS._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 84
    return scene, cam, sun


def look_at(cam, sun, at, eye):
    from mathutils import Matrix, Vector
    at, eye = Vector(at), Vector(eye)
    cam.matrix_world = Matrix.Translation(eye) @ (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
    side = Vector((eye.x - at.x, eye.y - at.y, 0)).normalized()
    sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()


def paint_of(colour) -> dict:
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    d = V.design("machine_digger")
    return B.numbers(V.change(V.new(d.kind, design=d.id), paint={"scheme": "one", "c1": colour}))


def draw(scene, pieces, colour, name="thing", level="near", at=(0, 0, 0), paint=None, clay=False):
    """Pieces as one mesh with the app's own materials."""
    import bpy
    from fresing_render.blender import build, vehicles as B
    from fresing_render.core.vehicles import machine_frame as F, modular as M
    V, N, T, mats, n = [], [], [], [], 0
    for q in pieces:
        for p in M.placed(M.model_of(q, level, False, F.BUDGET), q).parts:
            if len(p.T):
                V.append(p.V)
                N.append(p.N)
                T.append(np.asarray(p.T) + n)
                mats += ["body" if clay else p.mat] * len(p.T)
                n += len(p.V)
    V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T)
    me = build._new_mesh(name, V.astype("f4"), N.astype("f4"), T.astype("i4"))
    me.materials.clear()
    have, slot = np.unique(mats, return_inverse=True)
    for k in have:
        me.materials.append(B.material(k))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    B._attribute(me, "rest", "FLOAT_VECTOR", "POINT", (V + (6.0, 0, 3.0)).astype("f4"))
    B._attribute(me, "spray", "FLOAT", "POINT", np.zeros(len(V), "f4"))
    B._attribute(me, "zone", "FLOAT", "FACE", np.zeros(len(T), "f4"))
    ob = bpy.data.objects.new(name, me)
    for k, v in (paint or paint_of(colour)).items():
        ob[k] = v
    ob["fr_v_dirt"] = 0.0
    ob.location = at
    scene.collection.objects.link(ob)
    return ob, len(T)


DOWN = np.array([[0, 0, 1.0, 0], [0, 1.0, 0, 0], [-1.0, 0, 0, 0], [0, 0, 0, 1.0]])      # as it hangs from a stick that hangs


def contact(ids, tonnes, folder, pose, own, colour, level, width, samples, name, cols=4, turn=-32.0, under="", lie=False):
    """All of them in one picture, each as big as the others."""
    import bpy
    from mathutils import Matrix
    from fresing_render.core.vehicles import tool_row as R
    t0 = time.time()
    rows_ = math.ceil(len(ids) / cols)
    cell = width / cols
    scene, cam, sun = scene_of(width, round(cell * .92 * rows_), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cols * 1.0
    up = math.radians(24)
    for k, i in enumerate(ids):
        i, _, more = i.partition(":")
        two = [(a, num(b)) for a, b in (q.split("=") for q in more.split("+") if q)]
        m = R.F.module("tool", i)
        P = {q: v for q, v in [*pose.items(), *two] if q in {x.id for x in m.moves} and not isinstance(v, str)}
        O = {q: v for q, v in [*own.items(), *two] if q in {f.id for f in m.fields} and (isinstance(v, str) or q not in {x.id for x in m.moves})}
        if lie:
            a = R.lying(i, tonnes, O, P)
        else:
            A = R.Alone(i, tonnes, O, P)
            e = np.ptp(A.points(), axis=0)
            hangs = any(n.id == "tool_hang" for n in A.rig.nodes.values()) or e[2] > 2.2 * e[0]
            a = R.Alone(i, tonnes, O, P, under, np.eye(4) if hangs else DOWN)
        for f in a.faults():
            print("   ", i, f)
        Q = a.points()
        c, h = (Q.min(0) + Q.max(0)) / 2, np.linalg.norm(Q.max(0) - Q.min(0)) / 2
        ob, tris = draw(scene, a.pieces(), YELLOW if colour else GREY, i, level)
        s = .47 / h
        x, y = (k % cols - (cols - 1) / 2), (rows_ - 1) / 2 - k // cols
        ob.matrix_world = Matrix.Translation((x, y * .92 * math.sin(up) * 0 - y * 0, y * .92 / math.cos(up) + 5)) @ Matrix.Scale(s, 4) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation(tuple(-c))
        print(f"{i}: {np.round(Q.max(0) - Q.min(0), 2)} m, {tris} triangles", flush=True)
    d = 30
    look_at(cam, sun, (0, 0, 5), (0, -d * math.cos(up), 5 + d * math.sin(up)))
    fl = bpy.data.objects.get("floor")
    fl.location.z = -20
    scene.render.filepath = os.path.join(folder, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print(f"{name}: {time.time() - t0:.0f} s", flush=True)


def machine(text):
    """'digger:22:drill:coupler=hitch+to_feed=2' -> a machine with that tool."""
    from fresing_render.core import vehicles as V
    kind, size, tool, more = (text.split(":") + ["", ""])[:4]
    sp = V.new(kind, design="machine_" + kind, size=size)
    two = [(a, num(b)) for a, b in (q.split("=") for q in more.split("+") if q)]
    for a, b in two:
        if a in ("arm", "tilt", "coupler", "under", "thumb"):
            sp = V.change(sp, **{a: b})
    sp = V.change(sp, tool=tool)
    for a, b in two:
        if a not in ("arm", "tilt", "coupler", "under", "thumb"):
            sp = V.change(sp, **{a: b})
    return sp


def machines(texts, folder, colour, level, width, samples, name, cols=3, turn=-32.0, near=False, same=0.0):
    """Whole machines, each as big as the others in its cell; ``near`` = what hangs on the stick only."""
    import bpy                                                        # noqa: F401  (mathutils)
    from mathutils import Matrix
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F, modular as M
    t0 = time.time()
    rows_ = math.ceil(len(texts) / cols)
    scene, cam, sun = scene_of(width, round(width / cols * .80 * rows_), samples)
    cam.data.type, cam.data.ortho_scale = "ORTHO", cols * 1.0
    up = math.radians(14)
    for k, text in enumerate(texts):
        sp = machine(text)
        lay = F.FRAME.layout(sp)
        pcs = lay.pieces()
        if near == "head":
            pcs = [q for q in pcs if q.module.id in ("tilt_heads", "low", "hitch", "gripper") or q.kind in ("ram", "line") and q.node.removeprefix("ram_").startswith(("tilt_", "grip_", "thumb"))]
        elif near:
            pcs = [q for q in pcs if q.kind in ("tool", "line", "ram", "arm") and q.node not in ("boom", "body", "house")]
        ob, tris = draw(scene, pcs, YELLOW, text, level, paint=B.numbers(V.change(sp, paint={"scheme": "one", "c1": YELLOW if colour else GREY})), clay=near == "head" and not colour)
        P = np.concatenate([p.V for q in pcs if q.kind == "tool" or near != "stick" for p in M.placed(M.model_of(q, "light", False, F.BUDGET), q).parts if len(p.V)])
        a = math.radians(turn)
        X = P[:, 0] * math.cos(a) - P[:, 1] * math.sin(a)
        Z = P[:, 2] * math.cos(up) + (P[:, 0] * math.sin(a) + P[:, 1] * math.cos(a)) * math.sin(up)
        S = same or min(.94 / np.ptp(X), .75 / np.ptp(Z))
        x, z = k % cols - (cols - 1) / 2, ((rows_ - 1) / 2 - k // cols) * .80
        ob.matrix_world = Matrix.Translation((x - (X.max() + X.min()) / 2 * S, 0, 5 + (z - (Z.max() + Z.min()) / 2 * S) / math.cos(up))) @ Matrix.Scale(S, 4) @ Matrix.Rotation(a, 4, "Z")
        print(f"{text}: {tris} triangles", [c.text for c in lay.clashes], flush=True)
    d = 30
    look_at(cam, sun, (0, 0, 5), (0, -d * math.cos(up), 5 + d * math.sin(up)))
    import bpy
    bpy.data.objects["floor"].location.z = -20
    scene.render.filepath = os.path.join(folder, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print(f"{name}: {time.time() - t0:.0f} s", flush=True)


ROW = ("cable", "grading", "sorting", "hammer", "compactor", "forks_pins", "ripper", "mulcher")


def rowed(folder, name, colour, width, samples, size="22"):
    """A machine with one tool on, the others on timbers beside it as on a real site."""
    import bpy                                                        # noqa: F401
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F, tool_row as R
    t0 = time.time()
    scene, cam, sun = scene_of(width, round(width * .50), samples)
    sp = machine(f"digger:{size}:digging:tilt=rotor_two+under=low+to_raise=30+to_stick=-100+to_curl=-60")
    paint = B.numbers(V.change(sp, paint={"scheme": "one", "c1": YELLOW if colour else GREY}))
    draw(scene, F.FRAME.layout(sp).pieces(), YELLOW, "machine", "near", (0, 4.2, 0), paint=paint)
    row = R.row(ROW, float(size), at=(9.0, -4.2, 0), heading=90.0, timbers=.10)
    for k, a in enumerate(row):
        draw(scene, a.pieces(), YELLOW, f"tool {k}", "near", paint=paint)
        print(a.tool.label, [tuple(round(x, 2) for x in q) for q in a.pins()])
    wood = bpy.data.materials.new("timber")
    wood.diffuse_color = (.42, .28, .15, 1)
    wood.use_nodes = True
    wood.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.36, .23, .12, 1) if colour else (.45, .45, .45, 1)
    for a in row:
        lo, hi = a.box()
        for q in (1, -1):
            me = bpy.data.meshes.new("timber")
            x0, x1, y0, y1 = (lo[0] - .1, hi[0] + .1, *sorted(((lo[1] + hi[1]) / 2 + q * (hi[1] - lo[1]) * .27 - .05, (lo[1] + hi[1]) / 2 + q * (hi[1] - lo[1]) * .27 + .05)))
            P = [(x, y, z) for z in (0, .10) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            me.from_pydata(P, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            me.materials.append(wood)
            scene.collection.objects.link(bpy.data.objects.new("timber", me))
    cam.data.type, cam.data.lens = "PERSP", 45
    look_at(cam, sun, (1.6, -.4, 1.5), (5.5, -23.5, 7.6))
    scene.render.filepath = os.path.join(folder, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print(f"{name}: {time.time() - t0:.0f} s", flush=True)


WORK = "to_raise=40+to_stick=-95+to_curl=-35"
ON_22 = ("hammer", "cutter_head", "crusher", "screener", "pulveriser", "tree_shear", "harvester", "mulcher", "asphalt_cutter", "drill", "piler", "dredge")
ON_8 = ("cable", "grading", "sorting", "hammer", "pole_grab", "sweeper", "packer_wheel", "kerb_clamp", "auger", "tree_shear", "hedge", "level_beam")
OWN_POSE = ("harvester", "drill", "piler", "dredge")                  # stand as the app puts them
ROTOR = "to_curl=0+to_stick=-90"
HEADS = ("digger:8:digging:tilt=rotor_two+under=low+" + ROTOR, "walker:14:digging:tilt=rotor_two+under=low+" + ROTOR, "digger:22:digging:tilt=rotor_two+under=low+" + ROTOR)
KINDS = ("digger:22:sorting:tilt=rotor_two+under=gripper+to_grip=22+to_tilt_head=25+" + ROTOR, "digger:8:digging:tilt=rotor_one+under=low+" + ROTOR, "digger:8:digging:tilt=rotor_none+under=gripper+" + ROTOR,
         "digger:8:digging:tilt=tilt_only+" + ROTOR, "digger:22:digging:coupler=hitch+" + ROTOR, "digger:22:digging:thumb=thumb+coupler=hitch+to_thumb=60+" + ROTOR)


def families() -> dict:
    import bpy                                                        # noqa: F401  (mathutils)
    from fresing_render.core.vehicles.machine_kinds._attachments import FAMILIES
    return FAMILIES


def shots() -> list:
    """[(name of the picture, heading, words, what is in it)] of the page."""
    groups = families()
    from fresing_render.core.vehicles import machine_frame as F
    lab = lambda T: [F.module("tool", t).label for t in T]             # noqa: E731
    out = [("m22", "On a 22 t excavator: twelve tools", "Straight on the stick, as the heavy ones are used. The drill's mast stands up beyond the stick.", lab(ON_22)),
           ("m8", "On an 8 t excavator: twelve tools under a tiltrotator", "The same tools hang under what tilts and turns; their oil then comes out of its lower side, so no hose runs to the stick.", lab(ON_8)),
           ("row", "In a row beside the machine", "On timbers, with room for a man to walk through. Changing a tool with the machine itself is a ready move of task 0908f.", [F.module("tool", t).label for t in ROW[::-1]]),
           ("heads", "The tiltrotator, three sizes at one scale", "Head plate, tilt pin with two cylinders, turning gear with its worm and motor, the ring that turns, the lower quick coupler. Each size is drawn for its class, not stretched.", ["for an 8 t machine", "for 14 t", "for 22 t"]),
           ("kinds", "The other heads, couplers, gripper and thumb", "Each is as big as the others here.", ["Two cylinders, with a gripper, tilted 25°", "One cylinder", "Without cylinders, with a gripper", "Tilts only", "Quick coupler", "Coupler and thumb"])]
    for k, (f, T) in enumerate(groups.items(), 1):
        out.append((f"f{k}", f, "", lab(T)))
    return out


def everything(folder, part, only=()) -> None:
    """All pictures of the page, grey and in colour; ``part`` = "1/2": every second one; ``only`` = their names."""
    jobs = []
    pose = lambda t: "" if t in OWN_POSE else ":" + WORK              # noqa: E731
    for colour in (False, True):
        e = "colour" if colour else "grey"
        jobs += [(n + "_" + e, j) for n, j in zip(("m22", "m8", "row", "heads", "kinds"), [lambda c=colour, e=e: machines(["digger:22:" + t + pose(t) for t in ON_22], folder, c, "near", 1600, 12, "m22_" + e, 4, -35),
                 lambda c=colour, e=e: machines([f"digger:8:{t}:tilt=rotor_two+under=low+{WORK}" for t in ON_8], folder, c, "near", 1600, 12, "m8_" + e, 4, -35),
                 lambda c=colour, e=e: rowed(folder, "row_" + e, c, 1600, 16),
                 lambda c=colour, e=e: machines(HEADS, folder, c, "close", 1600, 16, "heads_" + e, 3, -40, "head", .50),
                 lambda c=colour, e=e: machines(KINDS, folder, c, "close", 1600, 16, "kinds_" + e, 3, -40, "head")])]
        jobs += [(f"f{k + 1}_{e}", lambda c=colour, e=e, k=k, T=T: contact(T, 22.0, folder, {"open": 30.0}, {}, c, "near", 1600 if len(T) > 1 else 800, 12, f"f{k + 1}_{e}", 4 if len(T) > 6 else 3 if len(T) > 2 else 1)) for k, T in enumerate(families().values())]
    k, n = (int(q) for q in part.split("/"))
    for _name, j in [q for q in jobs if not any(only) or q[0].split("_")[0] in only][k - 1::n]:
        j()


def page() -> str:
    import html
    import json
    import vehicle_sheet as VS
    out = []
    for k, (name, title, about, names) in enumerate(shots(), 1):
        figs = "".join(f'<figure><a href="img/{name}_{p}.jpg"><img loading="lazy" src="img/{name}_{p}.jpg" alt="{html.escape(title)}, {p}"></a></figure>' for p in ("grey", "colour"))
        what = " · ".join(html.escape(q) for q in names)
        out.append(f'<section class="d" id="{name}"><label class="h"><input type="checkbox" data-id="{name}" value="{k}"><h2>{k}. {html.escape(title)}</h2></label>' + (f"<p>{html.escape(about)}</p>" if about else "") +
                   f'<p class="names">From left to right, row by row: {what}</p><div class="two">{figs}</div><label>Anything to change? <input type="text" data-n="{k}" placeholder="Leave empty when it is good"></label></section>')
    style = VS.STYLE + ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,520px),1fr));gap:12px;margin-bottom:14px}.two img{width:100%;height:auto}.names{font-size:.92em;opacity:.8}"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Attachments for the excavators (0908e)</title><meta name="claude:search" content="A page of rendered pictures of excavator attachments: seven families of tools, tiltrotators in three sizes, couplers, a gripper, and tools on an 8 t and a 22 t machine. Each picture has a tick box and a remark field; a button copies the choices."><style>{style}</style></head><body>'
            '<div class="band top"><div class="in"><h1>Attachments for the excavators</h1><p>Every picture in grey and in colour. Tick what is good; write what should be different. Then press Copy my picks and paste it in the chat. '
            'No part shows a make; nothing here is a load chart.</p></div></div><main class="band"><div class="in">' + "".join(out) +
            '</div></main><div id="bar"><div class="in"><input type="text" id="note" placeholder="A note about all of them"><button id="copy">Copy my picks</button><div id="out"></div></div></div>'
            f'<script>{VS.SCRIPT.replace("__TASK__", json.dumps("0908e"))}</script></body></html>')


def num(x):
    try:
        return float(x)
    except ValueError:
        return x


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("contact", "machines", "row", "all", "page"))
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--tonnes", type=float, default=22.0)
    p.add_argument("--pose", default="")
    p.add_argument("--own", default="")
    p.add_argument("--under", default="")
    p.add_argument("--level", default="near")
    p.add_argument("--name", default="contact")
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--turn", type=float, default=-32.0)
    p.add_argument("--width", type=int, default=1400)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--colour", action="store_true")
    p.add_argument("--lie", action="store_true")
    p.add_argument("--near", nargs="?", const="stick", default="", choices=("stick", "head"), help="machines: only what hangs on the stick, or only its tilting head and coupler")
    p.add_argument("--part", default="1/1")
    p.add_argument("--same", type=float, default=0.0, help="machines: one scale for all (cells per metre)")
    a = p.parse_args(argv)
    if a.what == "page":
        with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
            f.write(page())
        return 0
    os.makedirs(a.out, exist_ok=True)
    pairs = lambda t: {k: num(v) for k, v in (q.split("=") for q in t.split(",") if q)}      # noqa: E731
    if a.what == "all":                                               # "all --part 1/2" and "--part 2/2" side by side, then "page"
        os.makedirs(os.path.join(a.out, "img"), exist_ok=True)
        everything(os.path.join(a.out, "img"), a.part, a.only.split(","))
        return 0
    if a.what == "row":
        rowed(a.out, a.name, a.colour, a.width, a.samples)
        return 0
    if a.what == "machines":
        machines(a.only.split(","), a.out, a.colour, a.level, a.width, a.samples, a.name, a.cols, a.turn, a.near, a.same)
        return 0
    contact(a.only.split(","), a.tonnes, a.out, pairs(a.pose), pairs(a.own), a.colour, a.level, a.width, a.samples, a.name, a.cols, a.turn, a.under, a.lie)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
