"""Prototype renders for study 0458 (Blender as a Python module, no graphics card).

    ~/venv/bin/python tasks/0458_proto/render_proto.py <out dir> [catalogue] [snap] [lift] [tandem]

Every object is made from numbers here (``shapes.py``); the hang comes from the app's own solver
(``core/lifting_hang.py``) and the snap from ``snap.py``. Cycles on the processor, small pictures.
"""

from __future__ import annotations

import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import shapes as S  # noqa: E402
import snap as SN  # noqa: E402
from fresing_render.core import lifting_hang as HG  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/0458"
WHAT = set(sys.argv[2:]) or {"catalogue", "snap", "lift", "tandem"}
os.makedirs(OUT, exist_ok=True)

COLOURS = {
    "galv": ((0.62, 0.63, 0.64), 1.0, 0.38),
    "pin": ((0.75, 0.08, 0.05), 0.4, 0.4),
    "g8": ((0.08, 0.08, 0.09), 0.7, 0.45),       # grade-8 chain: dark (powder-coated / black)
    "g8red": ((0.55, 0.05, 0.04), 0.5, 0.4),     # master links / fittings in a grade-8 colour
    "hoist": ((0.85, 0.62, 0.05), 0.0, 0.45),    # painted hoist body
    "steel": ((0.30, 0.32, 0.34), 0.9, 0.35),
    "frame": ((0.12, 0.36, 0.20), 0.0, 0.5),     # assembly A (Fresing green-ish paint)
    "skid": ((0.10, 0.25, 0.45), 0.0, 0.5),      # assembly B
    "pump": ((0.55, 0.57, 0.6), 0.2, 0.4),
    "floor": ((0.55, 0.55, 0.53), 0.0, 0.8),
    "hook": ((0.85, 0.62, 0.05), 0.1, 0.4),
}


def reset():
    _MATS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.78, 0.82, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(45), math.radians(10), math.radians(35))
    sc.collection.objects.link(sun)
    return sc


_MATS = {}


def mat(key):
    if key in _MATS:
        return _MATS[key]
    c, metal, rough = COLOURS[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    _MATS[key] = m
    return m


def obj(name, part, key, M=None, smooth=True):
    v, f = part
    v = np.asarray(v, float)
    if M is not None:
        v = v @ M[:3, :3].T + M[:3, 3]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], [list(x) for x in f])
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat(key))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def chain_obj(name, a, b, d, key="g8", twist=0.0):
    Ms, _ = S.chain_along(a, b, d, twist)
    link = S.chain_link(d)
    parts = [S.move(link, M) for M in Ms]
    return obj(name, S.join(*parts), key) if parts else None


def chain_run(name, a, b, d, phase, key="steel"):
    """Links from a to b that RUN: ``phase`` (m) moves every link along the line (a -> b); the 90° turn of a link
    belongs to the link, so it travels with it. One period = 2 pitches."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = 3.0 * d
    L = float(np.linalg.norm(b - a))
    z = (b - a) / L
    x = np.cross(z, [0, 0, 1.0]) if abs(z[2]) < 0.99 else np.array([1.0, 0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    parts = []
    k0 = math.floor(-phase / p) - 1
    for k in range(k0, k0 + int(L / p) + 3):
        s_ = phase + k * p
        if s_ < p * 0.5 or s_ > L - p * 0.5:
            continue
        ang = (math.pi / 2) * (k % 2)
        xr = x * math.cos(ang) + y * math.sin(ang)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = xr, np.cross(z, xr), z, a + z * s_
        parts.append(S.move(S.chain_link(d), M))
    return obj(name, S.join(*parts), key) if parts else None


def sag_chain(name, a, b, length, d, key="g8"):
    """A slack leg: a hanging curve of its own length between a and b, links along it."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    span = float(np.linalg.norm(b - a))
    n = 24
    sag = 0.5 * math.sqrt(max(0.0, length ** 2 - span ** 2))
    pts = [a + (b - a) * t + np.array([0, 0, -sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, n)]
    parts = []
    for i in range(n - 1):
        Ms, _ = S.chain_along(pts[i], pts[i + 1], d, (i % 2) * math.pi / 2)
        parts += [S.move(S.chain_link(d), M) for M in Ms]
    return obj(name, S.join(*parts), key) if parts else None


def camera(loc, at, lens=50, ortho=None):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    cam.location = loc
    d = Vector(at) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def render(path, w=640, h=420, samples=24):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.cycles.samples = samples
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"  {os.path.basename(path)}: {time.perf_counter() - t:.1f} s")


def floor(size=14, z=0.0):
    obj("floor", S.box((0, 0, z - 0.01), (size, size, 0.02)), "floor", smooth=False)


# ---------------------------------------------------------------------------------------------------------------------

def catalogue():
    """One tile per item of the proposed first set (and a few later ones), each framed on its own."""
    items = []
    p, jaw, ins, bar = 0.021, 0.034, 0.083, 0.019            # ~4.75 t
    items.append(("bow_shackle", "Bow shackle, safety pin", [(S.shackle(p, jaw, ins, bar, "bow", "safety"), "galv")]))
    items.append(("d_shackle", "D shackle, screw pin", [(S.shackle(p, jaw, 0.07, bar, "D", "screw"), "galv")]))
    q, bots, top = S.quad_assembly(0.026, 0.019, 0.010)
    legs = []
    for i, bp in enumerate(bots):
        for s in (-1, 1):
            Ms, _ = S.chain_along(bp, bp + np.array([s * 0.06, 0, -0.32]), 0.010, i * 0.4)
            legs += [S.move(S.chain_link(0.010), M) for M in Ms]
    items.append(("quad", "Master link + quad set, chain grade 8", [(q, "g8red"), (S.join(*legs), "g8")]))
    items.append(("master", "Master link", [(S.master_link(0.026, 0.16, 0.09), "g8red")]))
    items.append(("hook", "Self-locking hook", [(S.hook(0.05), "hook")]))
    items.append(("eyebolt", "Eye bolt (DIN 580-like)", [(S.eye_bolt(0.024), "galv")]))
    items.append(("swivel", "Swivel lift point", [(S.swivel_point(0.022), "g8red")]))
    bc, _ = S.beam_clamp(0.15, 0.016)
    items.append(("clamp", "Beam clamp", [(S.i_beam(0.5), "frame"), (S.move(bc, S.rot((0, 0, 1), 0, (0, 0, -0.15))),
                                                                     "hoist")]))
    bt, _ = S.beam_trolley(0.15, 0.3)
    items.append(("trolley", "Beam trolley", [(S.i_beam(0.6), "frame"), (S.move(bt, S.rot((0, 0, 1), 0, (0, 0, -0.15))),
                                                                       "hoist")]))
    for key, title, kind, wll, falls in (("chainhoist", "Manual chain hoist", "chain_hoist", 2.0, 1),
                                         ("leverhoist", "Lever hoist", "lever_hoist", 1.5, 1),
                                         ("electric", "Electric chain hoist", "electric_chain_hoist", 2.0, 1)):
        parts, seat, ends = S.chain_hoist(0.42, wll, 0.12, falls, 0.75, kind)
        lst = [(v, "hoist") for k, v in parts.items() if k == "body"] + \
              [(v, "galv") for k, v in parts.items() if k not in ("body",)]
        ch = []
        for a, b in ends:
            Ms, _ = S.chain_along(a, b, 0.006)
            ch += [S.move(S.chain_link(0.006), M) for M in Ms]
        lst.append((S.join(*ch), "g8"))
        items.append((key, title, lst))
    for key, title, lst in items:
        reset()
        obs = [obj(f"{key}{i}", part, m) for i, (part, m) in enumerate(lst)]
        lo = np.min([np.min(np.array([list(v.co) for v in o.data.vertices]), axis=0) for o in obs], axis=0)
        hi = np.max([np.max(np.array([list(v.co) for v in o.data.vertices]), axis=0) for o in obs], axis=0)
        c = (lo + hi) / 2
        r = float(np.linalg.norm(hi - lo)) / 2
        obj("floor", S.box((c[0], c[1], lo[2] - 0.002), (40 * r, 40 * r, 0.002)), "floor", smooth=False)
        dirv = np.array([1.0, -1.6, 0.7])
        dirv /= np.linalg.norm(dirv)
        camera(tuple(c + dirv * r * 4.2), tuple(c), lens=50)
        render(os.path.join(OUT, f"cat_{key}.png"), 300, 300, 20)
        print("    ", title)


# ---------------------------------------------------------------------------------------------------------------------

def padeye(name, p: SN.LiftPoint, key="skid"):
    """A padeye plate round the lift point: square to its hole's axis, standing up from below."""
    a = p.axis / np.linalg.norm(p.axis)
    up = np.array([0, 0, 1.0])
    side = np.cross(up, a)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = side, a, up, p.centre
    h = p.centre[2] - 0.18 + 0.04
    plate = S.join(S.box((0, 0, 0.04 - h / 2), (0.12, p.plate, h)),
                   S.move(S.tube([(0.04 * math.cos(t), 0, 0.04 * math.sin(t)) for t in np.linspace(0, math.pi, 13)],
                                 p.plate / 2, n=8), np.eye(4)))
    return obj(name, plate, key, M, smooth=False)


def skid_model(M=np.eye(4), turned=True):
    """Assembly B: a 2.2 x 1.4 m skid with a pump and a motor, 4 padeyes (snap.skid's points)."""
    pts, mass, cog = SN.skid(turned=turned)
    obs = [obj("B rails", S.join(S.box((0, -0.6, 0.08), (2.3, 0.12, 0.16)), S.box((0, 0.6, 0.08), (2.3, 0.12, 0.16)),
                                  S.box((0, 0, 0.17), (2.3, 1.36, 0.02))), "skid", M, smooth=False),
           obj("B pump", S.join(S.cyl((-0.6, 0, 0.45), (0.3, 0, 0.45), 0.24, n=28),
                                S.box((-0.15, 0, 0.24), (0.9, 0.4, 0.12))), "pump", M),
           obj("B motor", S.join(S.cyl((0.35, 0, 0.42), (0.95, 0, 0.42), 0.2, n=28),
                                 S.box((0.65, 0, 0.22), (0.6, 0.36, 0.1))), "skid", M)]
    for p in pts:
        obs.append(padeye("B padeye " + p.name, p))
        obs[-1].data.transform(Matrix(M.tolist()))
    return obs, pts, mass, cog


def snap_pictures():
    """The shackle snapped onto a padeye: plates as welded (along the skid) vs turned to the middle."""
    s = SN.Shackle.of_wll(4.75)
    hook = np.array([0.25, 0.0, 2.25])
    for turned in (False, True):
        reset()
        floor()
        obs, pts, _, cog = skid_model(turned=turned)
        p = pts[1]
        sn = SN.snap(p, s, hook)
        sh = S.shackle(s.pin, s.jaw, s.inside, 0.85 * s.pin)
        obj("shackle", sh, "galv", sn.frame)
        chain_obj("leg", sn.crown, sn.crown + (hook - sn.crown) * 0.45, 0.010, "g8",
                  twist=0.0)
        tag = "turned" if turned else "welded"
        c = p.centre + np.array([0, 0, 0.08])
        camera(tuple(c + np.array([0.75, -0.7, 0.35])), tuple(c), lens=60)
        render(os.path.join(OUT, f"snap_{tag}.png"), 480, 360, 24)
        print(f"     side angle {sn.side_angle:.1f}°")


# ---------------------------------------------------------------------------------------------------------------------

LEG = 1.9


def portal():
    """Assembly A: a portal frame 4.4 m to the beam's underside, the beam along x."""
    obj("A column 1", S.box((-2.3, 0, 2.2), (0.2, 0.2, 4.4)), "frame", smooth=False)
    obj("A column 2", S.box((2.3, 0, 2.2), (0.2, 0.2, 4.4)), "frame", smooth=False)
    obj("A beam", S.i_beam(4.9), "frame", S.rot((0, 0, 1), 0, (0, 0, 4.55)), smooth=False)
    for x in (-2.3, 2.3):
        obj("A foot", S.box((x, 0, 0.01), (0.5, 0.5, 0.02)), "frame", smooth=False)


def rig_and_hoist(susp, cls_wll, falls, headroom, chain_out, lift, pts, mass, cog, legs=None, name="H",
                  quad=True, rest_floor=True):
    """Hoist on its suspension point, a quad set on its hook, the legs to the skid's shackles; the skid hung by the
    app's solver (or left on the floor with slack legs when the hook is too low). Returns the skid's 4 x 4 pose."""
    parts, seat, ends = S.chain_hoist(headroom, cls_wll, chain_out, falls, lift, "chain_hoist")
    M0 = S.rot((0, 0, 1), 0, susp)
    for k, v in parts.items():
        obj(f"{name} {k}", v, "hoist" if k == "body" else "galv", M0)
    for i, (a, b) in enumerate(ends):
        chain_obj(f"{name} chain {i}", np.asarray(a) + susp, np.asarray(b) + susp, 0.010, "steel")
    hook_seat = seat + susp
    q, bots, top = S.quad_assembly(0.028, 0.021, 0.010)
    Mq = S.rot((0, 0, 1), math.pi / 2, hook_seat - top + np.array([0, 0, 0.0]))
    obj(f"{name} quad", q, "g8red", Mq)
    bw = [(Mq @ np.r_[b, 1])[:3] for b in bots]
    hook_pt = np.mean(bw, axis=0)
    s = SN.Shackle.of_wll(4.75)
    snaps = [SN.snap(p, s, hook_pt) for p in pts]
    crowns = [sn.crown for sn in snaps]
    if legs is None:          # the builder's "level" lengths (hook over the CoG), rounded to whole links
        over = np.array([cog[0], cog[1], cog[2] + LEG])
        L = SN.round_links(SN.level_lengths(crowns, over + (crowns[0] - crowns[0])), 10)
    else:
        L = legs
    h = HG.single(mass, cog, crowns, L, hook_pt)
    P = h.poses[0]
    lowest = (P @ np.r_[0, 0, 0.0, 1])[2]           # the skid's underside (it is at z = 0 at rest)
    on_floor = rest_floor and lowest < 0.0
    if on_floor:
        P = np.eye(4)
    for i, (sn, lg) in enumerate(zip(snaps, h.legs)):
        F = P @ sn.frame
        obj(f"{name} shackle {i}", S.shackle(s.pin, s.jaw, s.inside, 0.85 * s.pin), "galv", F)
        top_pt = bw[0] if i in (0, 3) else bw[1]
        crown = (P @ np.r_[sn.crown, 1])[:3]
        if on_floor:
            sag_chain(f"{name} leg {i}", top_pt, crown, L[i], 0.010)
        else:
            chain_obj(f"{name} leg {i}", top_pt, crown, 0.010)
    return P, h, on_floor


def lift():
    """B (2.4 t skid) lifted up to A (portal) by a CH-5 on a beam clamp: frames for a GIF."""
    frames = 8
    susp_clamp = np.array([0.25, 0.0, 4.4])
    times = []
    for k in range(frames):
        reset()
        floor()
        portal()
        bc, eye = S.beam_clamp(0.15, 0.016)
        obj("A beam clamp", bc, "hoist", S.rot((0, 0, 1), math.pi / 2, susp_clamp))
        susp = susp_clamp + np.array([0, 0, eye[2]])
        chain_out = 2.55 - 2.0 * k / (frames - 1)
        pts, mass, cog = SN.skid(turned=True)
        t0 = time.perf_counter()
        P, h, on_floor = rig_and_hoist(susp, 5.0, 2, 0.6, chain_out, 3.0, pts, mass, cog)
        times.append(time.perf_counter() - t0)
        skid_model(P)
        camera((6.6, -7.4, 3.3), (0.25, 0.0, 2.0), lens=40)
        render(os.path.join(OUT, f"lift_{k}.png"), 560, 420, 16)
        print(f"     chain out {chain_out:.2f} m, {'on the floor' if on_floor else 'hanging'}, "
              f"tilt {h.tilts[0]:.1f}°, build {times[-1] * 1000:.0f} ms")


def clip(frames=24):
    """The manual hoist's chains running: the hook goes up 0.18 m (6 links of the 10 mm load chain); the load chain
    runs up into the body, its slack end comes out, the hand chain loop runs (drawn at 1/10 of its real speed: a real
    one runs ~30-40 x the hook and would strobe at 25 frames/s)."""
    d = 0.010
    p = 3 * d
    beam_z = 2.4
    for k in range(frames):
        reset()
        obj("A beam", S.i_beam(1.6), "frame", S.rot((0, 0, 1), 0, (0, 0, beam_z + 0.15)), smooth=False)
        bc, eye = S.beam_clamp(0.15, 0.016)
        obj("A beam clamp", bc, "hoist", S.rot((0, 0, 1), math.pi / 2, (0, 0, beam_z)))
        susp = np.array([0, 0, beam_z + eye[2]])
        travel = 0.18 * k / (frames - 1)
        chain_out = 0.62 - travel
        parts, seat, ends = S.chain_hoist(0.38, 2.0, chain_out, 1, 1.2, "chain_hoist")
        for name, v in parts.items():
            obj(name, v, "hoist" if name == "body" else "galv", S.rot((0, 0, 1), 0, susp))
        (la, lb), (sa, sb), (h1a, h1b), (h2a, h2b) = ends
        # load chain: from the hook up into the body, links move up with the hook
        chain_run("load chain", lb + susp, la + susp, d, travel % (2 * p) + 0.004)
        # slack end: out of the body, down; its links move down by the same travel
        chain_run("slack end", sa + susp, sb + susp, d, travel % (2 * p))
        # the hand chain loop: one side up, the other down
        hp = (10.0 * travel * 0.3) % (2 * 0.024)
        chain_run("hand chain 1", h1a + susp, h1b + susp, 0.006, hp, "g8")
        chain_run("hand chain 2", h2b + susp, h2a + susp, 0.006, hp, "g8")
        hook_seat = seat + susp
        # a 0.4 t crate on a 2-leg round sling set straight on the hook
        cz = hook_seat[2] - 0.45
        obj("crate", S.box((0, 0, cz - 0.15), (0.6, 0.4, 0.3)), "skid", smooth=False)
        for sx in (-0.26, 0.26):
            chain_obj("leg", hook_seat + np.array([0, 0, 0.01]), np.array([sx, 0, cz]), 0.006, "g8")
        floor(6, z=0.0)
        camera((1.6, -2.7, 1.75), (0.0, 0.0, 1.45), lens=40)
        render(os.path.join(OUT, f"clip_{k:02d}.png"), 320, 400, 8)


def tandem():
    reset()
    floor()
    portal()
    pts, mass, cog = SN.skid(turned=True)
    legs = []
    for i, x in enumerate((-1.0, 1.0)):
        bc, eye = S.beam_clamp(0.15, 0.016)
        c = np.array([x, 0, 4.4])
        obj(f"A clamp {i}", bc, "hoist", S.rot((0, 0, 1), math.pi / 2, c))
        susp = c + np.array([0, 0, eye[2]])
        parts, seat, ends = S.chain_hoist(0.38, 2.0, 1.2, 1, 3.0, "chain_hoist")
        for k, v in parts.items():
            obj(f"H{i} {k}", v, "hoist" if k == "body" else "galv", S.rot((0, 0, 1), 0, susp))
        for j, (a, b) in enumerate(ends):
            chain_obj(f"H{i} chain {j}", a + susp, b + susp, 0.008, "steel")
        legs.append(seat + susp)
    s = SN.Shackle.of_wll(4.75)
    hook_of = [legs[0], legs[1], legs[1], legs[0]]
    snaps = [SN.snap(p, s, hk) for p, hk in zip(pts, hook_of)]
    import hoist as HO
    lg = [HG.Leg(n, (-1, hk), (0, sn.crown), 1.55) for n, hk, sn in zip("ABCD", hook_of, snaps)]
    h = HO.solve_fixed([HG.Body(mass, tuple(cog), "load")], lg)
    P = h.poses[0]
    for i, (sn, hk) in enumerate(zip(snaps, hook_of)):
        obj(f"shackle {i}", S.shackle(s.pin, s.jaw, s.inside, 0.85 * s.pin), "galv", P @ sn.frame)
        chain_obj(f"leg {i}", hk, (P @ np.r_[sn.crown, 1])[:3], 0.010)
    skid_model(P)
    camera((6.0, -7.4, 3.1), (0.0, 0.0, 2.0), lens=40)
    render(os.path.join(OUT, "tandem.png"), 640, 420, 24)
    for x in h.legs:
        print(f"     leg {x.name}: {x.force / 9.80665 / 1000:.2f} t at {x.angle:.1f}°")


if __name__ == "__main__":
    if "catalogue" in WHAT:
        catalogue()
    if "snap" in WHAT:
        snap_pictures()
    if "lift" in WHAT:
        lift()
    if "tandem" in WHAT:
        tandem()
    if "clip" in WHAT:
        clip()
