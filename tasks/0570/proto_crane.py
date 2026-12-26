"""Task 0570: a prototype overhead travelling crane (double girder, top running) as a STEP + its joint sheet.

Invented shapes only (no maker's crane): two box girders on two end carriages with wheels, a trolley with a hoist
drum and motor, a hook block with a hook, the rope as two falls of overlapping pieces. Written with the demo model's
own shape library (``fresing_render/demo_model/geom.py``, OpenCascade, mm). The app imports it like any model, the
background marks it as scenery (``build.PROP_SCENERY``) and ``rig()`` makes its joints with the app's own
``joints.create`` / ``set_follows``:

    Bridge   slide along the runway (x)          the whole bridge
    Trolley  slide along the bridge (y)           rides on Bridge
    Hoist    slide down (-z)                      rides on Trolley: the hook block
    Rope k   slide down, follows Hoist k/(N-1)    rides on Trolley: piece k of each fall (way-cover style, 0034)

    ~/venv/bin/python tasks/0570/proto_crane.py <out.step> [span_m] [rail_z_m] [lift_m]
"""

from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))

from fresing_render.demo_model import geom as G  # noqa: E402

YELLOW = (0.96, 0.72, 0.05)       # crane yellow (RAL 1003-ish)
DARK = (0.18, 0.19, 0.2)
GREY = (0.45, 0.46, 0.47)
STEEL = (0.62, 0.63, 0.64)
BLACK_YELLOW = (0.08, 0.08, 0.08)
ROPE_N = 7                         # pieces per fall (see the module text: N >= (L0 + D) / L0)


def crane(span: float = 18.0, rail_z: float = 8.0, lift: float = 6.5, wll_t: float = 10.0) -> tuple[G.Asm, dict]:
    """The crane in its rest place: runway along x, the bridge across (y), rails' top at ``rail_z`` (m)."""
    S = span * 1000.0
    Z = rail_z * 1000.0
    g_h = 900.0 + 30.0 * wll_t            # girder depth grows with the load class
    g_w = 450.0
    g_gap = 2200.0                       # girder centres (trolley gauge)
    ec_len = 4200.0                      # end carriage length (wheel base + overhang)
    wheel_r = 250.0
    z_wheel = Z + wheel_r                 # wheel axis height
    ec_h = 700.0
    ec_z0 = z_wheel - 200.0              # end carriage bottom
    g_z0 = ec_z0 + ec_h - 150.0          # girders sit on the carriages
    rail_top = g_z0 + g_h                # trolley rails on the girders' top

    bridge = G.Asm("BRIDGE.ASM")
    girder = G.Part("GIRDER", G.box_c((0.0, 0.0, g_z0 + g_h / 2), (g_w, S - 500.0, g_h)), YELLOW)
    for x in (-g_gap / 2, g_gap / 2):
        bridge.add(girder, G.T(x, 0.0, 0.0), f"Girder {'A' if x < 0 else 'B'}")
    carriage = G.Part("END CARRIAGE", G.fuse(
        G.box_c((0.0, 0.0, ec_z0 + ec_h / 2), (ec_len, 600.0, ec_h)),
        G.box_c((0.0, 0.0, ec_z0 + ec_h + 60.0), (g_gap + g_w + 400.0, 640.0, 120.0))), YELLOW)
    wheel = G.Part("WHEEL", G.fuse(G.cyl(wheel_r, 160.0, (0.0, -80.0, 0.0), (0.0, 1.0, 0.0)),
                                  G.cyl(wheel_r + 25.0, 30.0, (0.0, -110.0, 0.0), (0.0, 1.0, 0.0))), DARK)
    drive = G.Part("TRAVEL DRIVE", G.fuse(G.cyl(170.0, 520.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
                                         G.box_c((0.0, -40.0, 0.0), (420.0, 300.0, 420.0))), GREY)
    buffer_ = G.Part("BUFFER", G.cyl(110.0, 260.0, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)), BLACK_YELLOW)
    for side, y in (("left", -S / 2), ("right", S / 2)):
        bridge.add(carriage, G.T(0.0, y, 0.0) @ G.Rot((0, 0, 1), 90.0) @ G.Rot((0, 0, 1), -90.0), f"End carriage {side}")
        for x in (-ec_len / 2 + 600.0, ec_len / 2 - 600.0):
            bridge.add(wheel, G.T(x, y, z_wheel), f"Wheel {side} {'a' if x < 0 else 'b'}")
        bridge.add(drive, G.T(ec_len / 2 - 600.0, y + (-1 if y > 0 else 1) * 420.0, z_wheel + 120.0), f"Drive {side}")
        for x in (-ec_len / 2 - 260.0, ec_len / 2):
            bridge.add(buffer_, G.T(x, y, ec_z0 + 350.0), f"Buffer {side}")
    # walkway with a hand rail along girder B's outside, the panel box at mid span
    walk = G.Part("WALKWAY", G.fuse(G.box_c((g_gap / 2 + g_w / 2 + 450.0, 0.0, g_z0 + g_h - 40.0), (800.0, S - 1600.0, 40.0)),
                                    G.box_c((g_gap / 2 + g_w / 2 + 830.0, 0.0, g_z0 + g_h + 500.0), (40.0, S - 1600.0, 40.0)),
                                    *[G.box_c((g_gap / 2 + g_w / 2 + 830.0, y, g_z0 + g_h + 240.0), (40.0, 40.0, 540.0))
                                      for y in [(-S / 2 + 1000.0) + i * (S - 2000.0) / 8 for i in range(9)]]), YELLOW)
    bridge.add(walk, None, "Walkway")
    panel = G.Part("PANEL", G.box_c((g_gap / 2 + g_w / 2 + 450.0, S / 2 - 2200.0, g_z0 + g_h + 450.0), (600.0, 1200.0, 900.0)), GREY)
    bridge.add(panel, None, "Panel")
    # the load plate in the middle of girder A (black on yellow is the paint's job; a dark plate here)
    plate = G.Part("WLL PLATE", G.box_c((-g_gap / 2 - g_w / 2 - 10.0, 0.0, g_z0 + g_h / 2), (20.0, 2400.0, 700.0)), DARK)
    bridge.add(plate, None, "Load plate")

    # trolley: frame on four wheels on the girders' rails, drum across, motor + gear box
    trolley = G.Asm("TROLLEY.ASM")
    t_len, t_w = 2400.0, g_gap + g_w + 300.0
    tz = rail_top + 160.0
    frame = G.Part("TROLLEY FRAME", G.fuse(G.box_c((0.0, 0.0, tz + 120.0), (t_w, t_len, 240.0)),
                                           G.box_c((-t_w / 2 + 120.0, 0.0, tz + 400.0), (240.0, t_len, 560.0)),
                                           G.box_c((t_w / 2 - 120.0, 0.0, tz + 400.0), (240.0, t_len, 560.0))), YELLOW)
    trolley.add(frame, None, "Trolley frame")
    drum_r = 330.0
    drum = G.Part("HOIST DRUM", G.fuse(G.cyl(drum_r, t_w - 560.0, (-(t_w - 560.0) / 2, 0.0, tz + 640.0), (1.0, 0.0, 0.0)),
                                       G.cyl(drum_r + 60.0, 40.0, (-(t_w - 560.0) / 2, 0.0, tz + 640.0), (1.0, 0.0, 0.0)),
                                       G.cyl(drum_r + 60.0, 40.0, ((t_w - 560.0) / 2 - 40.0, 0.0, tz + 640.0), (1.0, 0.0, 0.0))),
                    STEEL)
    trolley.add(drum, None, "Hoist drum")
    motor = G.Part("HOIST MOTOR", G.fuse(G.cyl(260.0, 900.0, (-450.0, 800.0, tz + 520.0), (1.0, 0.0, 0.0)),
                                         G.box_c((650.0, 800.0, tz + 520.0), (500.0, 560.0, 640.0))), GREY)
    trolley.add(motor, None, "Hoist motor")
    t_wheel = G.Part("TROLLEY WHEEL", G.cyl(160.0, 120.0, (-60.0, 0.0, 0.0), (1.0, 0.0, 0.0)), DARK)
    for x in (-g_gap / 2, g_gap / 2):
        for y in (-t_len / 2 + 300.0, t_len / 2 - 300.0):
            trolley.add(t_wheel, G.T(x, y, rail_top + 160.0), "Trolley wheel")

    # hook block (its top at hook_top in the rest place = the hook fully up)
    hook_top = tz - 1500.0
    block = G.Asm("HOOK BLOCK.ASM")
    sheave_box = G.Part("HOOK BLOCK", G.fuse(G.box_c((0.0, 0.0, hook_top - 450.0), (900.0, 260.0, 900.0)),
                                            G.cyl(450.0, 260.0, (0.0, -130.0, hook_top - 450.0), (0.0, 1.0, 0.0))), YELLOW)
    block.add(sheave_box, None, "Hook block")
    shank = G.Part("HOOK SHANK", G.fuse(G.cyl(70.0, 520.0, (0.0, 0.0, hook_top - 1420.0)),
                                        G.cyl(140.0, 120.0, (0.0, 0.0, hook_top - 1020.0))), DARK)
    block.add(shank, None, "Hook shank")
    hook = G.Part("HOOK", G.fuse(G.torus_piece((0.0, 0.0, hook_top - 1700.0), (0.0, 1.0, 0.0),
                                                (-280.0, 0.0, hook_top - 1700.0), 250.0, 85.0),
                                 G.sphere(85.0, (-280.0, 0.0, hook_top - 1700.0))), DARK)
    block.add(hook, G.Rot((0, 0, 1), 90.0, (0.0, 0.0, hook_top)), "Hook")

    # the rope: two falls from the drum's underside to the block's top, ROPE_N pieces each (see the module text)
    L0 = tz + 640.0 - drum_r - hook_top             # rope length with the hook up (mm)
    D = lift * 1000.0
    piece = max(L0, (L0 + D) / ROPE_N) + 60.0        # overlap a little
    ropes = G.Asm("ROPE.ASM")
    for f, x in enumerate((-350.0, 350.0)):
        for k in range(ROPE_N):
            part = G.Part(f"ROPE {f + 1}.{k + 1}", G.cyl(18.0, piece, (0.0, 0.0, 0.0)), (0.12, 0.12, 0.12))
            # piece k's top in the rest place: interpolated between the drum (k = 0) and the block (k = N - 1)
            top = tz + 640.0 - drum_r - k / (ROPE_N - 1) * (L0 - piece)
            ropes.add(part, G.T(x, 0.0, top - piece), f"Rope {f + 1}.{k + 1}")

    root = G.Asm("OVERHEAD CRANE")
    root.add(bridge, None, "Bridge")
    root.add(trolley, None, "Trolley")
    root.add(block, None, "Hook block")
    root.add(ropes, None, "Rope")
    sheet = {"span_m": span, "rail_z_m": rail_z, "lift_m": lift, "wll_t": wll_t, "rope_n": ROPE_N,
             "hook_top_m": hook_top / 1000.0, "trolley_travel_m": (S - 500.0 - t_len) / 2000.0 - 0.6,
             "end_carriage_m": ec_len / 1000.0, "top_m": (tz + 1000.0) / 1000.0}
    return root, sheet


def write(path: str, span=18.0, rail_z=8.0, lift=6.5) -> dict:
    root, sheet = crane(span, rail_z, lift)
    G.write_step(root, path)
    with open(os.path.splitext(path)[0] + ".json", "w") as f:
        json.dump(sheet, f, indent=1)
    return sheet


def rig(scene, sheet: dict, runway: float) -> dict:
    """The crane's joints with the app's own functions (Blender side). ``runway``: bridge travel each way (m)."""
    from mathutils import Vector

    from fresing_render.blender import build, joints
    obs = {ob.get(build.PROP_NAME, ob.name): ob for ob in scene.objects if ob.get(build.PROP_KIND) in ("assembly", "part")}

    def ob(name):
        for k, v in obs.items():
            if k.lower() == name.lower() or k.lower().startswith(name.lower() + " v"):
                return v
        raise KeyError(f"{name} not in {sorted(obs)[:40]}")

    bridge = joints.create(scene, "SLIDE", [ob("BRIDGE.ASM")], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Bridge")
    bridge.limit_min, bridge.limit_max = -runway, runway
    bridge_motion = bridge.motion
    trol = joints.create(scene, "SLIDE", [ob("TROLLEY.ASM")], Vector((0, 0, 0)), Vector((0, 1, 0)), name="Trolley",
                         base=bridge_motion)
    tt = sheet["trolley_travel_m"]
    trol.limit_min, trol.limit_max = -tt, tt
    trol_motion = trol.motion          # joint items go stale when the list grows (CLAUDE.md 8): keep the Object
    hoist = joints.create(scene, "SLIDE", [ob("HOOK BLOCK.ASM")], Vector((0, 0, 0)), Vector((0, 0, -1)), name="Hoist",
                          base=trol_motion)
    hoist.limit_min, hoist.limit_max = 0.0, sheet["lift_m"]
    n = int(sheet["rope_n"])
    for k in range(1, n):
        parts = [ob(f"ROPE {f}.{k + 1}") for f in (1, 2)]
        j = joints.create(scene, "SLIDE", parts, Vector((0, 0, 0)), Vector((0, 0, -1)), name=f"Rope {k + 1}",
                          base=trol_motion)
        j.limit_min, j.limit_max = 0.0, sheet["lift_m"]
        joints.set_follows(scene, joints.find(scene, f"Rope {k + 1}"), "Hoist", ratio=k / (n - 1))
    # the first pieces never move: they ride on the trolley
    for f in (1, 2):
        r1 = ob(f"ROPE {f}.1")
        mw = r1.matrix_world.copy()
        r1.parent = ob("TROLLEY.ASM")
        r1.matrix_world = mw
    return {"Bridge": "Bridge", "Trolley": "Trolley", "Hoist": "Hoist"}


if __name__ == "__main__":
    out = sys.argv[1]
    a = [float(v) for v in sys.argv[2:5]]
    print(json.dumps(write(out, *a)))
