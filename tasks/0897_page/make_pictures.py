"""The pictures of task 0897a's page (the venv's Python, 5 - 10 s each; two calls side by side run faster):
``make_pictures.py <folder> [name …]`` the large ones · ``make_pictures.py --options <folder> <kind> …`` every option of every choice of a crane, small,
in one file ``all_<kind>.jpg`` with ``all_<kind>.json`` (what each is; an option that looks like the usual one, or that is refused, is said in words)."""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

GREY, RED, BLUE, WHITE, GREEN, YELLOW, ORANGE = "#808080", "RAL 3020", "RAL 5010", "RAL 9010", "RAL 6018", "RAL 1007", "RAL 2004"
SHOTS: dict = {}


def shot(name, choices, colour=WHITE, level="close", view=(132, 1.75, 12, -2, 0, 1.6), lens=50, low=False):
    SHOTS[name] = (choices, colour, level, view, lens, low)


def flat(axles="8x4", cab="site", **own):
    return {"kind": "truck", "design": "truck_" + cab, "axles": axles, "body": "flat", **own}


def van(design="van_large", form="chassis", **own):
    return {"kind": "van", "design": design, "form": form, "body": "flat", **own}


def inside(design="van_large", **own):
    return {"kind": "van", "design": design, "form": "closed", "crane": "door", **own}


# --- vans first (camera: azimuth, height, distance, aim x y z; x from the crane's front)
shot("van_t2", van(crane="folding"), WHITE, "close", (128, 3.3, 8.0, -.6, 0, 1.3))
shot("van_t4_work", van(crane="folding", crane_size="t4", crane_pose="work", crane_support="two"), WHITE, "close", (118, 1.8, 13.5, -1.4, 1, 1.9))
shot("van_t1_corner", van(crane="folding", crane_size="t1", crane_at="rear_right"), BLUE, "close", (152, 1.8, 7.5, .5, 0, 1.2))
shot("van_t1_bed", van(crane="folding", crane_size="t1", crane_at="rear_left", crane_pose="bed"), BLUE, "close", (150, 1.9, 9.5, 1.2, 0, 1.3))
shot("van_t2_corner_work", van(crane="folding", crane_size="t2", crane_at="rear_right", crane_pose="work"), BLUE, "close", (200, 1.9, 15.5, .2, -1.6, 2.3))
shot("van_col", van(crane="column"), YELLOW, "close", (150, 1.8, 6.2, .3, 0, 1.35))
shot("van_col_bed", van(crane="column", crane_pose="bed", crane_winch="electric"), YELLOW, "close", (150, 1.9, 6.2, .4, 0, 1.45))
shot("van_col_work", van(crane="column", crane_size="p1000", crane_pose="work"), YELLOW, "close", (215, 1.8, 9.5, 0, -.8, 1.7))
shot("van_door_in", inside(), RED, "close", (172, 1.8, 5.6, .3, -.1, 1.5))
shot("van_door_work", inside(crane_pose="work"), RED, "close", (206, 1.8, 8.0, 0, -.4, 1.5))
# --- one truck, five sizes
for i, s in enumerate(("xs", "t14", "t25", "t45", "xl")):
    shot("size_" + s, flat(crane="loader", crane_size=s), (RED, BLUE, WHITE, GREEN, YELLOW)[i], "close", (140, 5.6, 9.5, -.9, 0, 2.0))
shot("size_t150", flat("10x4", crane="loader", crane_size="t150", crane_at="rear"), ORANGE, "close", (150, 2.0, 17, 2.6, 0, 1.9))
shot("size_t150_work", flat("10x4", crane="loader", crane_size="t150", crane_at="rear", crane_pose="work", crane_jib="jib"), ORANGE, "close", (112, 2.0, 38, -6, 3, 7.5))
# --- the other kinds
shot("timber", flat("6x4", crane="timber"), GREEN, "close", (134, 1.9, 13, -1.8, 0, 1.9))
shot("timber_work", flat("6x4", crane="timber", crane_pose="work"), GREEN, "close", (118, 2.0, 19, -2.6, 2, 2.9))
shot("stiff", flat("6x4", crane="stiff"), YELLOW, "close", (130, 1.9, 13.5, -2.2, 0, 1.9))
shot("stiff_work", flat("6x4", crane="stiff", crane_pose="work"), YELLOW, "close", (112, 2.0, 24, -4, 2, 4.6))
shot("brick", flat("8x4", crane="brick", crane_along=2.0), RED, "close", (128, 2.2, 14, -1.4, 0, 1.9))
shot("brick_work", flat("8x4", crane="brick", crane_along=4.0, crane_pose="work", crane_pair="front"), RED, "close", (108, 2.2, 23, .4, 1, 2.8))
shot("demount", flat("4x2", "town", crane="demount"), BLUE, "close", (150, 1.8, 12.5, 1.6, 0, 1.5))
shot("demount_work", flat("4x2", "town", crane="demount", crane_pose="work", crane_tool="fork"), BLUE, "close", (104, 1.8, 21, .8, 1, 2.6))
shot("demount_off", flat("4x2", "town", crane="demount", crane_mount="off"), BLUE, "close", (160, 1.5, 7.5, .9, 0, .95))
# --- the stowed hook
W = (168, 4.2, 5.0, -.7, .1, 2.4)
shot("hook_t14", flat("6x2", crane="loader", crane_size="t14"), BLUE, "close", (168, 4.0, 4.9, -.6, .1, 2.35))
shot("hook_t45", flat(crane="loader", crane_size="t45"), GREEN, "close", (168, 4.7, 5.6, -.9, .1, 2.6))
shot("hook_t100", flat("10x4", crane="loader", crane_size="t100", crane_at="rear"), ORANGE, "close", (168, 4.9, 6.2, -1.1, .1, 2.8))
shot("hook_timber", flat("6x4", crane="timber"), GREEN, "close", (150, 3.6, 6.2, -.7, .1, 2.5))
shot("hook_stiff", flat("6x4", crane="stiff"), YELLOW, "close", (140, 3.4, 5.0, -3.6, 0, 2.3))
shot("hook_van", van(crane="folding"), WHITE, "close", (168, 3.2, 3.6, -.4, 0, 1.95))
shot("hook_col", van(crane="column"), YELLOW, "close", (150, 2.2, 3.2, 0, -.6, 1.6))
# --- what hangs on it, where one works from
shot("work_basket", flat(crane="loader", crane_size="l", crane_pose="work", crane_tool="basket", crane_lift=7), WHITE, "close", (112, 2.0, 22, -3, 2.6, 4.2))
shot("work_magnet", flat("6x4", crane="timber", crane_pose="work", crane_tool="magnet", crane_control="cabin"), RED, "close", (118, 2.0, 18, -2.6, 2, 2.7))
shot("work_auger", flat("6x2", crane="loader", crane_pose="work", crane_tool="auger", crane_pair="front"), YELLOW, "close", (118, 2.0, 19, -2.2, 2, 2.7))
shot("work_pipe", flat(crane="loader", crane_size="t25", crane_pose="work", crane_tool="pipe", crane_control="stand", crane_pair="rear"), BLUE, "close", (118, 2.0, 21, -2.8, 2, 3.0))
# --- grey, the sun low
for level in ("close", "near"):
    shot("grey_t25_" + level, flat(crane="loader", crane_size="t25", crane_control="seat"), GREY, level, (142, 2.3, 6.2, -.6, 0, 2.0), low=True)
    shot("grey_van_" + level, van(crane="folding"), GREY, level, (140, 1.9, 4.6, -.4, 0, 1.45), low=True)
    shot("grey_timber_" + level, flat("6x4", crane="timber"), GREY, level, (142, 2.6, 7.2, -.9, 0, 2.1), low=True)


BACK = ("REAR DOOR", "REAR GLASS", "HINGE", "DOOR HANDLE", "NUMBER PLATE", "PLATE LAMP", "BADGE")
"""Today's plain vans cannot open their doors yet (0887b - d): for the pictures of a crane inside, what hangs on the rear doors is left out."""


def frame_of(kind):
    from fresing_render.core.vehicles import truck_frame, van_frame
    return truck_frame if kind == "truck" else van_frame


def spec_of(choices: dict, colour: str) -> dict:
    from fresing_render.core import vehicles as V
    own = dict(choices)
    if own.get("crane") == "door":               # (at work it is drawn with its door open, see ``stand``)
        own.pop("crane_pose", None)
    sp = V.change(V.new(own.pop("kind"), design=own.pop("design")), **own)
    for k, v in own.items():                     # what the vehicle changed by itself is said: a picture shows what its name says
        if sp.get(k) != v:
            print(f"   {k}: asked {v}, is {sp.get(k)}")
    sp["paint"] = {"scheme": "one", "c1": colour}
    return sp


def opened(p, own):
    """The crane beside a door as it is once that door can be opened."""
    from fresing_render.core.vehicles import modular
    got = {k[6:]: x for k, x in own.items() if k.startswith("crane_") and k != "crane_at"}
    return modular.Piece(p.module, modular.Values(p.module, {**p.v._got, **got, "door_open": "yes"}), p.at, kind="crane")


def cut_open(q, x, wide=.78, low=.62, high=2.30):
    """Takes what lies behind ``x`` out of a piece, in the opening of the rear doors; its triangles are first made small there."""
    import numpy as np
    for _ in range(7):
        P = q.V[q.T]
        far = P[:, :, 0].min(1) < x
        near = far & (P[:, :, 1].min(1) < wide) & (P[:, :, 1].max(1) > -wide) & (P[:, :, 2].min(1) < high) & (P[:, :, 2].max(1) > low)
        big = near & (np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1) > .03)
        if not big.any():
            break
        T, n = q.T[big], len(q.V)
        k = len(T)
        a, b, c = T.T
        ab, bc, ca = n + np.arange(k), n + k + np.arange(k), n + 2 * k + np.arange(k)
        pairs = ((a, b), (b, c), (c, a))
        q.V = np.concatenate([q.V, *((q.V[i] + q.V[j]) / 2 for i, j in pairs)])
        q.N = np.concatenate([q.N, *((q.N[i] + q.N[j]) / 2 for i, j in pairs)])
        q.uv = None
        q.T = np.concatenate([q.T[~big], *(np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))])
    c = q.V[q.T].mean(1)
    q.T = q.T[~((c[:, 0] < x) & (abs(c[:, 1]) < wide) & (c[:, 2] > low) & (c[:, 2] < high))]


def stand(scene, sp, level, only=None, own=None):
    """The vehicle as one mesh at a level; ``only`` = the kinds of pieces to draw."""
    import bpy
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake, modular
    F = frame_of(sp["kind"])
    lay = F.FRAME.layout(sp)
    ps = [p for p in lay.pieces() if only is None or p.kind in only]
    door = sp.get("crane") == "door"
    if door:
        there = [opened(p, own or {}) for p in ps if p.kind == "crane"]
        ps = [p for p in ps if p.kind != "crane"]
    m = modular.joined(ps, lay.axle_list() if only is None else [], level, False, F.BUDGET)
    if door:
        end = min([q.V[:, 0].min() for q in m.parts if q.name == "REAR DOOR"], default=-99.0)
        m.parts = [q for q in m.parts if not (q.name.startswith(BACK) and q.V[:, 0].max() < lay.crane_x - .2)]
        for q in m.parts:                                                                  # the wall behind the doors
            cut_open(q, end + .16)
        m.parts += modular.joined(there, [], level, False, F.BUDGET).parts
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh("vehicle", a, names, m.lamps)
    ob = bpy.data.objects.new("vehicle", me)
    scene.collection.objects.link(ob)
    for k, v in B.numbers(sp).items():
        ob[k] = v
    if sp["paint"]["c1"] == GREY:
        g = bpy.data.materials.get("one grey") or bpy.data.materials.new("one grey")
        b = next(n for n in g.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.22, .22, .22, 1), .6
        for i in range(len(me.materials)):
            me.materials[i] = g
    ob["fr_v_sg"], ob["fr_v_at"] = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    return ob, lay


def stage(width, samples):
    import bpy
    import fresing_render
    from tools.vehicle_sheet import _stage
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    scene = bpy.context.scene
    cam, sun = _stage(scene)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * .625), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    return scene, cam, sun


def take(scene, cam, sun, path, view, lens, low=False):
    import bpy
    from mathutils import Matrix, Vector
    az, height, far, ax, ay, azz = view
    a = math.radians(az)
    aim, at = Vector((ax, ay, azz)), Vector((ax + far * math.cos(a), ay + far * math.sin(a), height))
    cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.data.lens = lens
    side = Vector((math.cos(a), math.sin(a), 0))
    sun.matrix_world = (Matrix.Rotation(math.radians(62 if low else 38), 3, "Z") @ side + Vector((0, 0, .42 if low else .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render(folder, names, width=1200, samples=16):
    import bpy
    os.makedirs(folder, exist_ok=True)
    scene, cam, sun = stage(width, samples)
    for n in names:
        t = time.time()
        print(n, flush=True)
        choices, colour, level, view, lens, low = SHOTS[n]
        ob, lay = stand(scene, spec_of(choices, colour), level, own=choices)
        ob.location.x = -(lay.crane_x or 0)                                   # the crane's front stands at 0
        take(scene, cam, sun, os.path.join(folder, n + ".jpg"), view, lens, low)
        bpy.data.objects.remove(ob)
        print(f"{n}: {time.time() - t:.0f} s", flush=True)


# --------------------------------------------------------------------------------------------- all options
ELSE = (({}, ""), ({"axles": "8x4"}, ""), ({"axles": "6x4"}, "here on three axles"), ({"axles": "6x2"}, "here on three axles"), ({"axles": "4x2"}, "here on two axles"), ({"crane_control": "remote"}, "here with remote control"))
"""What is tried next when an option does not go with the usual ones: (choices, what the page says then)."""
LIES = {"extensions", "by_hand", "jib", "hoses"}                       # seen best over the bed; what is only there at work at work; the rest folded
AT_WORK = {"tool", "turn", "reach", "lift", "slope"}
SMALL = (320, 200)
PLACES = {"behind_cab": "Behind the cab", "middle": "Between two beds", "rear": "At the rear", "rails": "On rails along the bed", "rear_right": "Rear corner, right", "rear_left": "Rear corner, left",
          "front_right": "Front corner, right", "front_left": "Front corner, left", "rear_door": "Beside the rear doors", "side_door": "Beside the sliding door"}


def fit(lo, hi, az=142, up=.22):
    """(distance, height above the middle) from where all of a box is in the picture (50 mm lens)."""
    import itertools
    import numpy as np
    c, a = (lo + hi) / 2, math.radians(az)
    back = np.array([math.cos(a), math.sin(a), up]) / math.sqrt(1 + up * up)          # from the thing to the camera
    right = np.array([-math.sin(a), math.cos(a), 0])
    top = np.cross(back, right)
    far = max(max(abs(q @ right) / .36, abs(q @ top) / .225) + q @ back for q in (np.array(x) - c for x in itertools.product(*zip(lo, hi)))) * 1.06
    return far / math.sqrt(1 + up * up), far * up / math.sqrt(1 + up * up)


def base_of(kind):
    if kind == "door":
        return inside()
    if kind in ("folding", "column"):
        return van(crane=kind)
    return flat("10x4" if kind == "loader" else "6x2" if kind == "timber" else "8x4", "long_round" if kind == "timber" else "site", crane=kind, **({"crane_along": 2.0} if kind == "brick" else {}))


def asked(M, f):
    """[(its text, its value)] of one choice."""
    if f.sort == "one":
        return [(o.label, o.id) for o in f.options]
    mid = f.on_step((f.lo + f.hi) / 2)
    return [(f"{x:g}", x) for x in dict.fromkeys((f.lo, mid, f.hi))]


def options(folder, kinds):
    """The crane alone, one picture for each option; a place on the whole vehicle."""
    import bpy
    import numpy as np
    from fresing_render.core.vehicles import modular
    os.makedirs(folder, exist_ok=True)
    scene, cam, sun = stage(SMALL[0], 12)
    for kind in kinds:
        base, tmp, rows, k = base_of(kind), tempfile.mkdtemp(), [], 0
        F = frame_of(base["kind"])
        M = F.module("crane", kind)
        got: dict = {}

        def one(own, whole=False, far=0.0):
            """(number of the picture, "") or (None, why there is none); a shape drawn before keeps its number."""
            nonlocal k
            sp, no, note = None, "", ""
            for more, said in ELSE:
                if base["kind"] == "truck" or not more:
                    try:
                        sp, note = spec_of({**base, **more, **own}, YELLOW), said
                        break
                    except ValueError as e:
                        no = no or str(e)
            if sp is None:
                return None, no
            if sp.get("crane") != kind or any(sp.get(n) != x for n, x in own.items() if not (kind == "door" and n == "crane_pose")):
                return None, "does not go with the others here"
            lay = F.FRAME.layout(sp)
            p = next(p for p in lay.pieces() if p.kind == "crane")
            if kind == "door":
                p = opened(p, own)
            m = modular.model_of(p, "close", False, F.BUDGET)
            shape = b"".join(np.round(q.V, 3).tobytes() for q in m.parts) + str((whole, own.get("crane_at") if whole else 0)).encode()
            if hash(shape) in got:
                return got[hash(shape)], note
            ob, lay = stand(scene, sp, "near" if whole else "close", None if whole else ("crane",), own)
            ob.location.x = -lay.crane_x
            P = np.array([v.co for v in ob.data.vertices])[:, :3] - [lay.crane_x, 0, 0]
            lo, hi = P.min(0), P.max(0)
            c, (away, above) = (lo + hi) / 2, fit(lo, hi)
            take(scene, cam, sun, os.path.join(tmp, f"{k:03d}.jpg"), (142, float(c[2] + above * max(1, far / away)), float(max(away, far)), *map(float, c)), 50)
            bpy.data.objects.remove(ob)
            got[hash(shape)] = k
            k += 1
            return k - 1, note

        def row(label, cells, usual):
            rows.append({"choice": label, "options": [{"name": t, "at": n, "why": why, "usual": t == usual} for t, (n, why) in cells]})

        row("Where it stands", [(PLACES[p], one({"crane_at": p}, kind != "door")) for p in M.places], PLACES[M.places[0]])
        for f in M.fields:
            pose = {} if f.id == "pose" else {"crane_pose": "work"} if f.id in AT_WORK else {"crane_pose": "bed"} if f.id in LIES and kind != "stiff" else {}
            if f.id == "by_hand":
                pose["crane_extensions"] = 5 if kind != "folding" else 4
            far = 0.0
            if f.id == "size":                                         # one distance for all: the sizes beside each other
                for _t, x in asked(M, f):
                    try:
                        q = next(q for q in F.FRAME.layout(spec_of({**base, "crane_size": x}, YELLOW)).pieces() if q.kind == "crane")
                    except ValueError:
                        continue
                    P = np.concatenate([w.V for w in modular.model_of(q, "near", False, F.BUDGET).parts])
                    far = max(far, fit(P.min(0), P.max(0))[0])
            row(f.label, [(t, one({**pose, "crane_" + f.id: x}, f.id == "along", far)) for t, x in asked(M, f)], "" if f.sort == "number" else f.options[0].label)
        files = [os.path.join(tmp, f"{i:03d}.jpg") for i in range(k)]
        subprocess.run(["montage", *files, "-tile", "5x", "-geometry", "+0+0", "-quality", "82", os.path.join(folder, f"all_{kind}.jpg")], check=True)
        json.dump({"label": M.label, "rows": rows, "count": k}, open(os.path.join(folder, f"all_{kind}.json"), "w"), indent=1)
        print(kind, k, "pictures", sum(len(r["options"]) for r in rows), "options", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--options":
        options(sys.argv[2], sys.argv[3:])
    else:
        render(sys.argv[1], sys.argv[2:] or list(SHOTS))
