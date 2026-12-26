"""Pictures and a page of what machines carry in front (task 0891h), for the owner's OK: every tool close up, grey and in colour, empty and with a
load, its moving parts at both ends.

    ~/venv/bin/python tools/tool_sheet.py --out tasks/0891_page/h                    all of them (four at a time: --part 1/4 … 4/4, then --page-only)
    ~/venv/bin/python tools/tool_sheet.py --out /tmp/x --only hammer --width 480     a look while drawing
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

FORK, TELE, LOAD, DIG = dict(size="3_5"), dict(size="3_5"), dict(size="12"), dict(size="22")
HANG = dict(to_raise=42.0, to_stick=-85.0)                            # an arm out in front, the tool free under it
LAID = dict(to_raise=25.0, to_stick=-85.0, to_curl=-25.0)


def s(machine, base, view="front", **own):
    return machine, {**base, **own}, view


# (tool, title, what one sees, [the pictures]); a picture = (machine, choices, seen from)
SHOTS = [
    ("forks", "Forks", "Any length from 0.80 to 2.40 m, any distance; the third with sleeves that make them longer.", [s("forklift", FORK, tool_load="cartons"), s("forklift", FORK, tool_load="ibc"), s("forklift", FORK, tool_sleeves="yes", tool_spread=.8), s("wheel_loader", LOAD, tool="forks", tool_load="timber")]),
    ("forks_move", "Forks the driver moves in and out", "A cylinder for each fork.", [s("forklift", FORK, tool="forks_move", to_spread=.3), s("forklift", FORK, tool="forks_move", to_spread=.9), s("forklift", FORK, tool="forks_move", tool_load="bricks")]),
    ("forks_turn", "Forks that turn round", "To empty a crate, right round.", [s("forklift", FORK, tool="forks_turn"), s("forklift", FORK, tool="forks_turn", tool_load="crate", to_turn=70.0, to_lift=1.4)]),
    ("clamp_bale", "Clamp for bales and boxes", "Two plates that slide together.", [s("forklift", FORK, tool="clamp_bale", to_open=1.6), s("forklift", FORK, tool="clamp_bale", tool_load="bale_square"), s("telehandler", TELE, tool="clamp_bale", tool_load="big_bag")]),
    ("clamp_roll", "Clamp for paper rolls, turning", "It grips a standing roll and lays it down.", [s("forklift", FORK, tool="clamp_roll", to_open=24.0), s("forklift", FORK, tool="clamp_roll", tool_load="paper_roll"), s("forklift", FORK, tool="clamp_roll", tool_load="paper_roll", to_turn=90.0, to_lift=1.0)]),
    ("clamp_drum", "Clamp for a drum", "", [s("forklift", dict(size="2_5"), tool="clamp_drum"), s("forklift", dict(size="2_5"), tool="clamp_drum", tool_load="drum")]),
    ("coil_ram", "Ram for coils", "", [s("forklift", dict(size="5"), tool="coil_ram"), s("forklift", dict(size="5"), tool="coil_ram", tool_load="coil")]),
    ("bale_spikes", "Spikes for bales", "Two or three.", [s("telehandler", TELE, tool="bale_spikes", tool_count="3"), s("telehandler", TELE, tool="bale_spikes", tool_load="bale_round")]),
    ("pipe_grab", "Grab for pipes and poles", "Forks under them, two arms over them.", [s("wheel_loader", LOAD, tool="pipe_grab", to_open=60.0), s("wheel_loader", LOAD, tool="pipe_grab", tool_load="logs"), s("forklift", dict(size="5"), tool="pipe_grab", tool_load="pipes")]),
    ("jib", "Crane jib", "It slides out; what hangs on it hangs straight down.", [s("telehandler", TELE, tool="jib", to_raise=20.0), s("telehandler", TELE, tool="jib", to_raise=20.0, to_out=1.1), s("telehandler", dict(size="4"), tool="jib", tool_load="big_bag", tool_long=1.0)]),
    ("hook", "Hook", "", [s("telehandler", TELE, tool="hook", to_raise=8.0), s("telehandler", dict(size="4"), tool="hook", tool_load="crate")]),
    ("winch", "Winch", "The rope runs over a wheel.", [s("telehandler", TELE, tool="winch"), s("telehandler", dict(size="4"), tool="winch", tool_load="beams", to_down=.8, to_raise=35.0)]),
    ("basket", "Work basket", "Fixed, or on a ring that turns.", [s("telehandler", TELE, tool="basket"), s("telehandler", TELE, tool="basket", tool_turns="yes", to_round=60.0, to_raise=10.0)]),
    ("bucket", "Loading buckets", "For earth, for light goods, for rock, and one that opens; an edge or teeth; new, used, worn; empty or full.",
     [s("wheel_loader", LOAD), s("wheel_loader", LOAD, tool_kind="rock", tool_teeth="yes", tool_wear="worn", tool_fill="gravel"), s("wheel_loader", LOAD, tool_kind="light", tool_fill="sand"), s("wheel_loader", LOAD, tool_kind="open", to_jaw=55.0, to_raise=10.0), s("telehandler", TELE, tool="bucket", tool_fill="earth")]),
    ("digging", "Digging bucket", "New, and worn and full.", [s("digger", DIG, tool_wear="new", **LAID), s("digger", DIG, tool_wear="worn", tool_fill="earth", to_raise=25.0, to_stick=-85.0, to_curl=-115.0), s("digger", DIG, "side", coupler="hitch", **LAID)]),
    ("ditch", "Ditch bucket, tilting", "", [s("digger", DIG, tool="ditch", **LAID), s("digger", DIG, tool="ditch", to_tilt_side=35.0, **LAID), s("digger", DIG, "rear", tool="ditch", **LAID)]),
    ("sorting", "Sorting bucket", "Stones stay in, sand falls through.", [s("digger", DIG, tool="sorting", **LAID)]),
    ("hammer", "Hammer", "", [s("digger", DIG, tool="hammer", to_raise=25.0, to_stick=-75.0, to_curl=-35.0)]),
    ("auger", "Auger", "It hangs plumb and turns.", [s("digger", DIG, tool="auger", to_raise=48.0, to_stick=-85.0)]),
    ("compactor", "Plate compactor", "", [s("digger", DIG, tool="compactor", **LAID)]),
    ("shears", "Shears", "They turn right round.", [s("digger", DIG, tool="shears", to_open=0.0, to_raise=25.0, to_stick=-55.0), s("digger", DIG, tool="shears", to_open=55.0, to_turn=90.0, to_raise=25.0, to_stick=-55.0)]),
    ("magnet", "Magnet", "", [s("digger", DIG, tool="magnet", **HANG)]),
    ("grab_sort", "Sorting grab", "", [s("digger", DIG, tool="grab_sort", to_open=0.0, **LAID), s("digger", DIG, tool="grab_sort", to_open=50.0, to_turn=60.0, **LAID)]),
    ("grab_timber", "Timber grab", "", [s("digger", DIG, tool="grab_timber", to_open=0.0, **LAID), s("digger", DIG, tool="grab_timber", to_open=50.0, to_turn=90.0, **LAID)]),
    ("grab_clam", "Clamshell grab", "", [s("digger", DIG, tool="grab_clam", to_open=0.0, **HANG), s("digger", DIG, tool="grab_clam", to_open=50.0, **HANG)]),
    ("grab_peel", "Scrap grab with five leaves", "", [s("digger", DIG, tool="grab_peel", to_open=0.0, **HANG), s("digger", DIG, tool="grab_peel", to_open=50.0, **HANG)]),
    ("container_frame", "Container frame, 20 to 45 ft", "It slides out to the box's length.", [s("forklift", dict(size="16"), tool="container_frame", to_lift=2.0), s("forklift", dict(size="16"), tool="container_frame", tool_load="c20"), s("forklift", dict(size="16"), tool="container_frame", tool_load="c40")]),
    ("broom", "Broom", "", [s("wheel_loader", dict(size="5"), tool="broom"), s("forklift", FORK, "side", tool="broom", to_swing=25.0)]),
    ("plough", "Snow plough", "It folds back on springs when it meets a kerb.", [s("wheel_loader", LOAD, tool="plough"), s("wheel_loader", LOAD, "rear", tool="plough", to_swing=-30.0)]),
    ("loads", "The loads", "What fits a tool can be picked with it; it stands against the carriage with the forks at its own width.",
     [s("forklift", FORK, tool_load=q) for q in ("pallet", "bags", "bricks", "blocks", "drums", "crate", "reel", "big_bag", "pipes", "beams", "logs")]),
    ("quick", "Quick coupler, closed", "Hooks over the bar, lock pins through the ears.", [s("telehandler", TELE, "rear", coupler="quick"), s("telehandler", TELE, "side", coupler="quick", tool="bucket")]),
]
WAY = {"front": (1.0, .85, .42), "side": (.12, 1.0, .18), "rear": (-.75, 1.0, .45)}


def text_of(shot) -> dict:
    from fresing_render.core import vehicles as V
    machine, own, _view = shot
    d = V.design("machine_" + machine)
    sp = V.new(d.kind, design=d.id, size=own["size"])
    first = {k: v for k, v in own.items() if k in ("tool", "coupler")}
    sp = V.change(sp, **first) if first else sp
    rest = {k: v for k, v in own.items() if k not in ("size", *first)}
    sp = V.change(sp, **rest) if rest else sp
    lost = {k: v for k, v in own.items() if sp.get(k) != v}
    if lost:
        raise ValueError(f"{own}: {lost} did not stay")
    return sp


def seen(sp) -> tuple:
    """The middle and half the size of what hangs in front, as it stands."""
    import numpy as np
    from fresing_render.core.vehicles import machine_frame as F, modular as M
    P = [p.V for pc in F.FRAME.layout(sp).pieces() if pc.kind == "tool" or getattr(pc.module, "role", "") == "coupler" for p in M.placed(M.model_of(pc, "light", False, F.BUDGET), pc).parts if len(p.V)]
    P = np.concatenate(P)
    lo, hi = P.min(0), P.max(0)
    return (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2


def pictures(todo, folder, width, samples, grey=True):
    import bpy
    from mathutils import Matrix, Vector
    import fresing_render                                             # noqa: F401
    import vehicle_sheet as VS
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    B.FOLDER[0] = ""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam, sun = VS._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * .72), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 82
    for tool, n, shot in todo:
        t = time.time()
        sp = text_of(shot)
        (at, half), way = seen(sp), Vector(WAY[shot[2]]).normalized()
        at = Vector(at)
        far = max(half, .6) * 1.12 / math.tan(math.atan(VS.SENSOR * .72 / 2 / VS.LENS))
        eye = at + way * far
        eye.z = max(eye.z, .35)
        cam.matrix_world = Matrix.Translation(eye) @ (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((way.x, way.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        ob = B.add(scene, sp, (0, 0, 0), lights=False)
        B.set_level(ob, "NEAR")
        for paint, colour in (("grey", VS.GREY), ("colour", V.design_of(sp).colour)):
            if paint == "grey" and not grey:
                continue
            B.change(scene, ob, paint={"scheme": "one", "c1": colour})
            r.filepath = os.path.join(folder, f"{tool}_{n + 1}_{paint}.jpg")
            bpy.ops.render.render(write_still=True)
        B.remove(scene, ob)
        print(f"{tool} {n + 1}: {time.time() - t:.0f} s", flush=True)


def page() -> str:
    import vehicle_sheet as VS
    out = []
    for k, (tool, title, about, shots) in enumerate(SHOTS, 1):
        figs = "".join(f'<figure><a href="img/{tool}_{n + 1}_{p}.jpg"><img loading="lazy" src="img/{tool}_{n + 1}_{p}.jpg" width="720" height="518" alt="{html.escape(title)}, {p}"></a></figure>' for n in range(len(shots)) for p in ("grey", "colour"))
        out.append(f'<section class="d" id="{tool}"><label class="h"><input type="checkbox" data-id="{tool}" value="{k}"><h2>{k}. {html.escape(title)}</h2></label><p>{html.escape(about)}</p><div class="two">{figs}</div>'
                   f'<label>Anything to change? <input type="text" data-n="{k}" placeholder="Leave empty when it is good"></label></section>')
    style = VS.STYLE + ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr));gap:12px;margin-bottom:14px}"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>What machines carry in front (0891h)</title><meta name="claude:search" content="A page of rendered pictures of what forklifts, telehandlers, loaders and diggers carry in front, with their loads. Each tool has a tick box and a remark field; a button copies the choices."><style>{style}</style></head><body>'
            '<div class="band top"><div class="in"><h1>What machines carry in front, and the loads</h1><p>Each tool in grey and in colour. Tick what is good; write what should be different. Then press Copy my picks and paste it in the chat. '
            'No part shows a make; nothing here is a load chart.</p></div></div><main class="band"><div class="in">' + "".join(out) +
            '</div></main><div id="bar"><div class="in"><input type="text" id="note" placeholder="A note about all of them"><button id="copy">Copy my picks</button><div id="out"></div></div></div>'
            f'<script>{VS.SCRIPT.replace("__TASK__", json.dumps("0891h"))}</script></body></html>')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="", help="tools, by commas")
    p.add_argument("--part", default="1/1", help="which share of the pictures: 2/4")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--colour-only", action="store_true")
    p.add_argument("--page-only", action="store_true")
    a = p.parse_args(argv)
    os.makedirs(os.path.join(a.out, "img"), exist_ok=True)
    if not a.page_only:
        only, (k, n) = [q for q in a.only.split(",") if q], (int(q) for q in a.part.split("/"))
        todo = [(t[0], i, q) for t in SHOTS if not only or t[0] in only for i, q in enumerate(t[3])]
        pictures(todo[k - 1::n], os.path.join(a.out, "img"), a.width, a.samples, not a.colour_only)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
