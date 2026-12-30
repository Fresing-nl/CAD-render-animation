"""Pictures and a page of the excavators' joints (task 0908a), for the owner's OK, all from the solvers' numbers: a tiltrotator in six poses, a walking excavator
on slopes along and across, one step up a slope in six pictures.

    ~/venv/bin/python tools/joint_sheet.py --out tasks/0908_page/a                 all of them (two at a time: --part 1/2, 2/2, then --page-only)
    ~/venv/bin/python tools/joint_sheet.py --out /tmp/x --only step --width 480    a look
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import numpy as np                                                    # noqa: E402

DIG = dict(size="22", tilt="rotor_two", coupler="hitch")


def tan(a):
    return math.tan(math.radians(a))


def flat(x, y):
    return 0.0 * x


def bank(x, y):
    """A ditch beside the machine: a bank of 1 : 2 down to 1.6 m."""
    return -np.clip((y - 2.2) / 2, 0, 1.6)


def trench(x, y):
    """A trench across, 0.9 m wide."""
    return np.where(np.abs(x - 5.8) < .75, -1.1, 0.0)


# (words, choices, ground, what ``reach`` is asked for or numbers of the pose)
POSES = [
    ("Digging straight ahead, as without a tiltrotator", dict(tool="digging"), trench, dict(place=(5.8, 0, -1.0), edge=(0, 1, 0))),
    ("The same bucket tilted 45° to its left", dict(tool="digging"), flat, dict(to_raise=30.0, to_stick=-80.0, to_curl=-50.0, to_tilt_head=45.0)),
    ("Pulling a bank of 1 : 2 smooth, the edge along it", dict(tool="ditch"), bank, dict(place=(5.4, 3.6, -.70), edge=(1, 0, 0), into=(0, -.45, -.89))),
    ("The bucket turned a quarter: a trench that runs across", dict(tool="digging"), trench, dict(place=(5.8, 0, -1.0), edge=(1, 0, 0))),
    ("Turned right round: digging away from itself", dict(tool="digging"), flat, dict(to_raise=32.0, to_stick=-78.0, to_curl=-55.0, to_rotor=180.0)),
    ("A hammer held level", dict(tool="hammer"), flat, dict(to_raise=42.0, to_stick=-60.0, to_curl=18.0)),
]
STEEP = [(0, 0), (20, 0), (35, 0), (45, 0), (20, 90), (35, 90), (45, 90)]
SLOPE = 32.0


def rise(x, y):
    return np.maximum(0, x - 5.5) * tan(SLOPE)


STEP = ("bucket set in the ground", "front legs up", "the arm pulls", "last pull", "front legs down", "bucket out of the ground")
SAID = {"bucket set in the ground": "The bucket goes in the ground", "front legs up": "The front legs come up", "the arm pulls": "The arm pulls, the rear wheels roll", "last pull": "At the end of its pull",
        "front legs down": "The front legs go down", "bucket out of the ground": "The bucket comes out: again"}


def digger(own):
    from fresing_render.core import vehicles as V
    d = V.design("machine_digger")
    sp = V.new(d.kind, design=d.id, size=own["size"])
    sp = V.change(sp, **{k: v for k, v in own.items() if k != "size"})
    lost = {k: v for k, v in own.items() if sp.get(k) != v}
    if lost:
        raise ValueError(f"{lost} did not stay")
    return sp


def shots() -> list:
    """[(name, title, words, text, matrix, ground, seen from, {how big})]"""
    from fresing_render.core.vehicles import machine_frame as F, machine_stand as MS
    out = []
    for n, (words, own, ground, ask) in enumerate(POSES, 1):
        sp, S, note = digger({**DIG, **own}), None, ""
        if "place" in ask:
            R = MS.reach(sp, **ask)
            pose, note = R.pose, " ".join(R.words)
        else:
            pose = ask
        q = {**sp, **pose}
        a = MS.Arm(q)
        if note:
            print(n, note)
        t = {k[3:]: round(v) for k, v in pose.items()}
        out.append((f"tilt_{n}", words, f"boom {t.get('raise', 0)}°, stick {t.get('stick', 0)}°, bucket {t.get('curl', 0)}°, tilted {t.get('tilt_head', 0)}°, turned {t.get('rotor', 0)}°", q, np.eye(4), ground, "front", a.lay))
    walker = F.starts()["walker_14t"][1]
    for a, way in STEEP:
        ground = (lambda x, y, a=a: x * tan(a)) if way == 0 else (lambda x, y, a=a: y * tan(a))
        S = MS.stand(walker, ground)
        q = {**walker, **S.pose, "to_raise": 42.0, "to_stick": -95.0, "to_curl": -60.0}
        title = "Flat" if a == 0 else f"{a}° " + ("up the slope" if way == 0 else "across the slope")
        out.append((f"slope_{a}_{'along' if way == 0 else 'across'}", title, "The upper part stands level" if S.level else f"Its legs level part of it; it leans {S.lean:.0f}°", q, S.matrix(), ground, "side" if way == 0 else "ahead", None))
    W = MS.steps(walker, (0, 0), (12, 0), rise)
    whats = [r.what for r in W.rows]
    i0 = next(i for i in range(whats.index("front legs up") + 1, len(whats)) if whats[i] == "bucket set in the ground")      # the second pull: all four on the slope's foot
    i1 = next(i for i in range(i0, len(whats)) if whats[i] == "front legs down")
    pick = {"bucket set in the ground": i0, "front legs up": i0 + 1, "the arm pulls": (i0 + i1) // 2, "last pull": i1 - 1, "front legs down": i1, "bucket out of the ground": i1 + 1}
    for n, k in enumerate(STEP, 1):
        r = W.rows[pick[k]]
        out.append((f"step_{n}", SAID[k], f"{r.t - W.rows[i0].t:.0f} s, {r.middle[0] - W.rows[i0].middle[0]:.1f} m on; it leans {MS.lean_of(r.pitch, r.roll):.0f}°", {**walker, **r.pose}, r.matrix(), rise, "side", W.rows[(i0 + i1) // 2].matrix()))
    return out


WAY = {"front": (1.0, 1.05, .45), "side": (.12, 1.0, .14), "ahead": (1.0, .16, .16)}


def pictures(todo, folder, width, samples):
    import bpy
    from mathutils import Matrix, Vector
    import fresing_render                                             # noqa: F401
    import vehicle_sheet as VS
    from fresing_render.blender import vehicles as B
    B.FOLDER[0] = ""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam, sun = VS._stage(scene)
    floor = bpy.data.objects["floor"]
    look = floor.data.materials[0]
    next(n for n in look.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"].default_value = (.19, .15, .105, 1)      # earth: the grey machine stands out
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * .72), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 84
    scene.view_settings.exposure = .3
    for name, _t, _w, sp, T, ground, seen, more in todo:
        x = np.unique(np.concatenate([np.linspace(-30, 40, 141), [-300, 300, 5.04, 5.06, 6.54, 6.56]]))
        y = np.unique(np.concatenate([np.linspace(-35, 35, 141), [-300, 300, 2.2, 5.4]]))
        X, Y = np.meshgrid(x, y, indexing="ij")
        V = np.c_[X.ravel(), Y.ravel(), np.asarray(ground(X, Y), float).ravel()]
        i = np.arange(len(V)).reshape(X.shape)
        Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        me = bpy.data.meshes.new("ground")
        me.from_pydata(V.tolist(), [], Q.tolist())
        me.materials.append(look)
        floor.data = me
        ob = B.add(scene, sp, (0, 0, 0), lights=False)
        B.set_level(ob, "NEAR")
        B.change(scene, ob, paint={"scheme": "one", "c1": "#b9bcbe"})
        ob.matrix_world = Matrix(T.tolist())
        bpy.context.view_layer.update()
        if seen == "front":
            from fresing_render.core.vehicles import machine_frame as F
            at, half = Vector(F.FRAME.layout(sp).state.at(*F.FRAME.layout(sp).tool_at)) * .62 + Vector((1.0, 0, 2.4)) * .38, 3.9
        else:
            M = more if isinstance(more, np.ndarray) else T
            at, half = Vector((M @ np.array((-1.6 if seen == "side" else -2.6, 0, 1.55, 1))).tolist()[:3]), 5.0 if seen == "side" else 4.0
            if name.startswith("step"):
                at, half = at + Vector((1.5, 0, .7)), 5.2
        way = Vector(WAY[seen]).normalized()
        far = half * 1.12 / math.tan(math.atan(VS.SENSOR * .72 / 2 / VS.LENS))
        eye = at + way * far
        eye.z = max(eye.z, float(ground(np.array([eye.x]), np.array([eye.y]))[0]) + .6)
        cam.matrix_world = Matrix.Translation(eye) @ (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((way.x, way.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        B.remove(scene, ob)
        print(name, flush=True)


PARTS = (("tilt", "A 22 t digger with a tiltrotator", "The bucket tilts to both sides and turns right round under the stick; hoses and cylinders follow. Every tool of its size fits under it."),
         ("slope", "A walking excavator on a slope", "Each leg bends by itself until the upper part is level. What its legs cannot take up, it leans, and the app says so with the number."),
         ("step", f"One step up a slope of {SLOPE:.0f}°", "Up to about 20° it simply drives. Steeper, it pulls itself up with its bucket."))


def page(todo) -> str:
    import vehicle_sheet as VS
    out = []
    for k, (part, title, about) in enumerate(PARTS, 1):
        figs = "".join(f'<figure><a href="img/{q[0]}.jpg"><img loading="lazy" src="img/{q[0]}.jpg" width="900" height="648" alt="{html.escape(q[1])}"></a><figcaption><b>{html.escape(q[1])}</b><br>{html.escape(q[2])}</figcaption></figure>' for q in todo if q[0].startswith(part))
        out.append(f'<section class="d" id="{part}"><label class="h"><input type="checkbox" data-id="{part}" value="{k}"><h2>{k}. {html.escape(title)}</h2></label><p>{html.escape(about)}</p><div class="two">{figs}</div>'
                   f'<label>Anything to change? <input type="text" data-n="{k}" placeholder="Leave empty when it is good"></label></section>')
    style = VS.STYLE + ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,380px),1fr));gap:14px;margin-bottom:14px}figure{margin:0}figcaption{font-size:14px;padding-top:6px}"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>How excavators move (0908a)</title><meta name="claude:search" content="Rendered grey pictures of how excavators move: a tiltrotator in six poses, a walking excavator level on slopes, and one step up a slope. Each part has a tick box and a remark field; a button copies the choices."><style>{style}</style></head><body>'
            '<div class="band top"><div class="in"><h1>How excavators move</h1><p>These pictures are about the joints, not the look: that comes with 0908b to e, so the shapes are plain and grey. Every pose is worked out by the app. '
            'Tick what is good, write what should be different, then press Copy my picks and paste it in the chat. Nothing here is a load chart.</p></div></div><main class="band"><div class="in">' + "".join(out) +
            '</div></main><div id="bar"><div class="in"><input type="text" id="note" placeholder="A note about all of them"><button id="copy">Copy my picks</button><div id="out"></div></div></div>'
            f'<script>{VS.SCRIPT.replace("__TASK__", json.dumps("0908a"))}</script></body></html>')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="", help="names that begin so, by commas")
    p.add_argument("--part", default="1/1")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=14)
    p.add_argument("--page-only", action="store_true")
    a = p.parse_args(argv)
    import bpy                                                        # noqa: F401
    os.makedirs(os.path.join(a.out, "img"), exist_ok=True)
    todo = shots()
    if not a.page_only:
        only, (k, n) = tuple(q for q in a.only.split(",") if q), (int(q) for q in a.part.split("/"))
        pictures([q for q in todo if not only or q[0].startswith(only)][k - 1::n], os.path.join(a.out, "img"), a.width, a.samples)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(todo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
