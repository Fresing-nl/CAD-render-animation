"""Test tour set "bus_moves": what moves on a bus (task 0888f) – its build and its stops.

An invented city bus comes to a stop with a shelter and a charging mast, an articulated bus drives through a bend and round a roundabout, a coach
opens everything it has. ``at_the_stop``, ``round_about``, ``coach_opens`` and the checks are shared with the PC check, the tests and the clip."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set

STOP, BEND, COACH = "Bus at the stop", "Articulated bus round a roundabout", "Coach opens up"
STOPS = {STOP: "bus_stop", BEND: "bus_bends", COACH: "bus_coach"}
FAR = {STOP: (0.0, 0.0), BEND: (0.0, 60.0), COACH: (0.0, -40.0)}
STAND = 6.0
ISLAND = (9.0, 44.0)                    # the roundabout's middle, from the start of the bend
LANE = 2.5                              # metres from the middle of its lane to the line beside it
RING = 12.0                             # metres: the way of the rear axle of the front half


def _mesh(scene, name, verts, faces, colour):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*colour, 1.0)
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree is not None else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
    me.materials.append(m)
    return ob


def _band(way, wide, z, closed=False):
    """(points, faces) of a strip ``wide`` metres along a way."""
    n, V, T = len(way), [], []
    for i, (x, y) in enumerate(way):
        (x0, y0), (x1, y1) = (way[i - 1], way[(i + 1) % n]) if closed else (way[max(i - 1, 0)], way[min(i + 1, n - 1)])
        d = math.hypot(x1 - x0, y1 - y0) or 1.0
        V += [(x + q * (y0 - y1) / d, y + q * (x1 - x0) / d, z) for q in (wide / 2, -wide / 2)]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        T.append((2 * i + 1, 2 * j + 1, 2 * j, 2 * i))
    return V, T


def _disc(cx, cy, r, z, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for i in range(n)], [tuple(range(n))]


def _anim(scene, name):
    s = scene.fresing
    a = s.animations.add()
    a.name = name
    s.animations_index = len(s.animations) - 1
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    return a


def road_at_the_stop(scene) -> None:
    x, y = FAR[STOP]
    _mesh(scene, "Test road", [(x + a, y + b, 0.0) for a in (-75.0, 60.0) for b in (-1.335, 9.0)], [(0, 2, 3, 1)], (.05, .052, .056))
    _mesh(scene, "Test pavement", [(x + a, y + b, c) for a in (-75.0, 60.0) for b, c in ((-16.0, .149), (-1.34, .149), (-1.34, 0.0))], [(0, 3, 4, 1), (1, 4, 5, 2)], (.33, .32, .30))
    V, F = [], []
    for k in range(14):
        n = len(V)
        V += [(x - 72 + 9.5 * k + a, y + 3.75 + b, .002) for a in (0, 3.0) for b in (-.06, .06)]
        F.append((n, n + 2, n + 3, n + 1))
    _mesh(scene, "Test road lines", V, F, (.75, .75, .72))


def at_the_stop(scene, ramp: bool = True):
    """The city bus comes in, stops under the mast, kneels, opens, lays its ramp out, charges, and leaves. Returns (bus, animation)."""
    from .. import drive, ops_vehicle_moves as OPS, surroundings, vehicle_moves as VM
    from ...core.vehicles import bus_frame
    x, y = FAR[STOP]
    road_at_the_stop(scene)
    for kind, px, py in (("BUS_STOP", -1.4, -1.275 - .06 - 1.6), ("CHARGING_MAST", .95, -1.475)):
        ob = surroundings.add_prop(scene, kind)
        ob.location, ob.rotation_euler[2] = (x + px, y + py, 0.0), math.pi
    root = OPS.add_bus(scene, "city", (x, y, 0.0), name="City bus")
    base = -min(a.x for a in bus_frame.FRAME.layout(OPS.B.spec(root)).axle_list())
    way = [(-58.0, 3.6), (-40.0, 3.6), (-22.0, 1.0), (-11.0, 0.0), (-base, 0.0), (2.0, 0.0), (18.0, 2.6), (30.0, 3.6), (46.0, 3.6)]
    a = _anim(scene, STOP)
    item = drive.add(scene, root, [(x + p, y + q) for p, q in way], 0.0)
    item.speed = 8.5
    drive.add_step(scene, item)
    VM.stop_on_path(scene, root, item, 0, 4, STAND, ramp, a)
    return root, a


def ways_round() -> list:
    """The way of the articulated bus: a bend to the left, then half round the island."""
    cx, cy = ISLAND
    ring = [(cx + RING * math.cos(math.radians(d)), cy + RING * math.sin(math.radians(d))) for d in range(-20, 91, 22)]
    bend = [(14.0 * math.sin(math.radians(d)) - 2.0, 14.0 - 14.0 * math.cos(math.radians(d))) for d in range(0, 91, 18)]
    return [(-34.0, 0.0), (-22.0, 0.0), (-11.0, 0.0), *bend, (12.3, 20.0), (14.0, 28.0), (17.0, 34.0), *ring, (cx - 6.0, cy + 12.0), (cx - 14.0, cy + 12.0), (cx - 26.0, cy + 12.0), (cx - 46.0, cy + 12.0)]


def _way_of(track) -> list:
    return [(float(p), float(q)) for p, q in zip(track.x, track.y)]


def _evenly(way, every: float) -> list:
    """Points of a way, ``every`` metres apart."""
    out, left = [way[0]], every
    for p, q in zip(way, way[1:]):
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        while d >= left > 0:
            p = (p[0] + (q[0] - p[0]) * left / d, p[1] + (q[1] - p[1]) * left / d)
            out.append(p)
            d, left = math.hypot(q[0] - p[0], q[1] - p[1]), every
        left -= d
    return out


def _lane(scene, way) -> None:
    """The lane of the bus painted on the road: a line on both sides and a mark across every 2 m, so that one sees each wheel go."""
    def beside(off):
        V, _F = _band(way, 2 * abs(off), .004)
        return [v[:2] for v in V[0 if off > 0 else 1::2]]
    V, F = [], []
    for off in (LANE, -LANE):
        v, f = _band(beside(off), .12, .004)
        F += [tuple(i + len(V) for i in q) for q in f]
        V += v
    here, far = {q: beside(q) for q in (LANE, -LANE, LANE - .6, .6 - LANE)}, []
    for i in range(0, len(way) - 1, 4):
        far += [(here[LANE][i], here[LANE - .6][i]), (here[-LANE][i], here[.6 - LANE][i])]
    for p, q in far:
        v, f = _band([p, q], .12, .004)
        F += [tuple(i + len(V) for i in t) for t in f]
        V += v
    _mesh(scene, "Test lane", V, F, (.75, .75, .72))


def round_about(scene):
    from .. import drive, ops_vehicle_moves as OPS
    x, y = FAR[BEND]
    cx, cy = x + ISLAND[0], y + ISLAND[1]
    way = [(x + p, y + q) for p, q in ways_round()]
    _mesh(scene, "Test roundabout", [(x + a, y + b, 0.0) for a in (-50.0, 45.0) for b in (-14.0, 72.0)], [(0, 2, 3, 1)], (.05, .052, .056))
    V, F = _disc(cx, cy, 6.6, .12)
    _mesh(scene, "Test island", V, F, (.12, .20, .06))
    V, F = _band([(cx + 7.4 * math.cos(q * math.pi / 32), cy + 7.4 * math.sin(q * math.pi / 32)) for q in range(64)], 1.6, .03, True)
    _mesh(scene, "Test island edge", V, F, (.34, .18, .13))
    root = OPS.add_bus(scene, "articulated", (*way[0], 0.0), name="Articulated bus")
    a = _anim(scene, BEND)
    item = drive.add(scene, root, way, 0.0)
    item.speed = 3.0
    drive.add_step(scene, item)
    _lane(scene, _evenly(_way_of(drive.track_of(scene, item, 25.0)), .5))
    return root, a


def coach_opens(scene):
    from .. import lead_motions as LM, ops_vehicle_moves as OPS, vehicle_moves as VM
    x, y = FAR[COACH]
    _mesh(scene, "Test yard of the coach", [(x + a, y + b, 0.0) for a in (-22.0, 14.0) for b in (-12.0, 12.0)], [(0, 2, 3, 1)], (.16, .165, .17))
    root = OPS.add_bus(scene, "coach", (x, y, 0.0), name="Coach")
    place, _said = VM.look_round(scene, root)
    VM.set_place(scene, root, place)
    a, have = _anim(scene, COACH), VM.leads_of(scene, root)
    for i, lo, hi, t in (("wipers", 0, 100, .5), ("door_1", 0, 100, 2.0), ("flaps", 0, 100, 5.5), ("lift", 0, 100, 9.0), ("hatches", 0, 100, 10.0),
                         ("lift", 100, 0, 30.0), ("flaps", 100, 0, 46.0), ("door_1", 100, 0, 48.0), ("hatches", 100, 0, 48.0)):
        if i in have:
            LM.add_step(scene, a, have[i], lo, hi, start=t)
    return root, a


@tour_set("bus_moves", "What moves on a bus", added="next", order=267.5)
def build_bus_moves(b: Build):
    from .vehicle_ride import side_camera
    sc = b.scene
    _look("PRODUCT")
    made = {STOP: at_the_stop(sc)[1].name, BEND: round_about(sc)[1].name, COACH: coach_opens(sc)[1].name}
    _update()
    for name, eye, at in ((STOP, (11.5, -9.5, 4.2), (-2.0, -.5, 1.7)), (BEND, (34.0, 12.0, 26.0), (6.0, 32.0, 0.0)), (COACH, (4.0, -13.5, 3.2), (-3.6, 0.0, 1.5))):
        x, y = FAR[name]
        side_camera(b, f"{name} view", (x + eye[0], y + eye[1], eye[2]), (x + at[0], y + at[1], at[2]), 28.0)
        sc.fresing.animations[made[name]].start_shot = _shot(b, "@" + STOPS[name]).name


# ------------------------------------------------------------------------------------------------------------- the checks

def _bus(scene, name):
    from .. import vehicle_moves as VM
    root = next((o for o in VM.B.vehicles(scene) if o.name == name), None)
    _check(root is not None and VM.is_made(root), f"'{name}' has no moves")
    return root


def _world(ob):
    import bpy
    import numpy as np
    return np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world, float)


def check_stop(scene) -> str:
    """Read from the parts as Blender moves them: it stands still at the kerb, its floor goes down, the ramp's end lies on the pavement, the arm
    touches the rails, and everything is shut again before it leaves."""
    import numpy as np

    from ...core.vehicles import bus_moves as M
    from .. import animation, vehicle_moves as VM
    root, a = _bus(scene, "City bus"), animation.active(scene)
    parts, fps = VM._parts(root), animation.fps_of(a)
    steps = [b for b in a.blocks if b.kind == "LEAD"]
    kneel, ramp = steps[0], next((b for b in steps if b.lead.endswith("Ramp")), None)
    _check(ramp is not None, "the ramp has no step")
    keep, f = scene.frame_current, lambda t: animation.frame_of(a, t)
    node = next(n for n in parts if n.startswith("ramp"))
    try:
        scene.frame_set(f(kneel.start - .1))
        arrive = _world(root)
        shut = {n: np.linalg.inv(arrive) @ _world(o) for n, o in parts.items()}
        scene.frame_set(f(ramp.start + ramp.duration + 1.0))
        stands, out = _world(root), {n: _world(o) for n, o in parts.items()}
        last = max(b.start + b.duration for b in steps)
        scene.frame_set(f(last + .1))
        inv = np.linalg.inv(_world(root))
        again = {n: inv @ _world(o) for n, o in parts.items()}
    finally:
        scene.frame_set(keep)
    _check(np.hypot(*(stands - arrive)[:2, 3]) < 5e-3, "it does not stand still at the stop")
    down = float(shut[node][2, 3] - (np.linalg.inv(stands) @ out[node])[2, 3])
    _check(.05 < down < .09, f"its door side goes down {down * 1000:.0f} mm")
    from ...core.vehicles.bus_parts.moving import RAMP
    s = M.F.FRAME.layout(VM.B.spec(root)).s
    tip = (out[node] @ np.array([0.0, -s * RAMP[1], .018, 1.0]))[2]
    _check(abs(tip - .15) < .012, f"the ramp's end is {(tip - .15) * 1000:.0f} mm off the pavement")
    worst = max(float(np.abs(again[n] - shut[n]).max()) for n in parts if not n.startswith(("wheel", "steer")))
    _check(worst < 1e-3, f"something is left open when it leaves ({worst * 1000:.1f} mm)")
    head = next((n for n in parts if n.startswith("arm_head")), None)
    rails = ""
    if head:
        up = float(out[head][2, 3]) + moving_top()
        _check(abs(up - VM.place_of(root).contact) < .01, f"the charging arm stops {(VM.place_of(root).contact - up) * 1000:.0f} mm under the rails")
        rails = f", the charging arm at the rails {VM.place_of(root).contact:.2f} m up"
    return f"kneels {down * 1000:.0f} mm, the ramp lies on the pavement ({(tip - .15) * 1000:+.0f} mm){rails}, everything shut before it leaves"


def moving_top() -> float:
    """From the arm's upper hinge to the top of its rails."""
    from ...core.vehicles.bus_parts import moving
    return moving.ARM_TOP - (.10 + 2 * .045)


def rolls(scene, root, frames) -> dict:
    """The wheels of the rear halves, read picture by picture: {wheel: (metres its hub went ahead, the most its rim went further or less far, the
    most it was dragged sideways as a share of its way)}."""
    import numpy as np

    from ...core.vehicles import bus_moves as M
    from .. import vehicle_moves as VM
    piv = VM.meta(root)["pivots"]
    wheels = {n: (r, y - piv[n][1]) for _b, w in M.halves(VM.B.spec(root)) for n, (y, r) in w.items()}
    parts, seen = VM._parts(root), {n: [] for n in wheels}
    for f in frames:
        scene.frame_set(int(f))
        for n in wheels:
            seen[n].append(_world(parts[n]))
    out = {}
    for n, (r, mid_y) in wheels.items():                               # (the middle of a pair of twin tyres)
        W = np.array(seen[n])
        axle, hub = W[:, :3, 1], W[:, :3, 3] + mid_y * W[:, :3, 1]
        ahead = np.cross(axle, [0, 0, 1.0])
        go, mid = np.diff(hub, axis=0), (ahead[1:] + ahead[:-1]) / 2
        on, aside = np.einsum("ij,ij->i", go, mid), np.einsum("ij,ij->i", go, (axle[1:] + axle[:-1]) / 2)
        mark = W[:, :3, 0]
        turned = np.unwrap(np.arctan2(-mark[:, 2], np.einsum("ij,ij->i", mark, ahead)))
        rim = np.cumsum(np.diff(turned) * r - on)
        fast = np.abs(on) > .02
        out[n] = (float(np.abs(on).sum()), float(np.abs(rim).max()), float((np.abs(aside)[fast] / np.abs(on)[fast]).max(initial=0.0)))
    return out


def check_bend(scene) -> str:
    """The rear half follows: its wheels roll and are not dragged, the bellows ends where the rear half begins, it keeps off the island."""
    import bpy
    import numpy as np

    from ...core.vehicles import bus_frame, bus_moves as M
    from .. import animation, joints, vehicle_moves as VM
    root, a = _bus(scene, "Articulated bus"), animation.active(scene)
    n = scene.frame_end
    keep, bend = scene.frame_current, VM.joints_of(scene, root)[M.halves(VM.B.spec(root))[0][0]]
    turned, near, gap = [], 99.0, 0.0
    lay = bus_frame.FRAME.layout(VM.B.spec(root))
    cx, cy = FAR[BEND][0] + ISLAND[0], FAR[BEND][1] + ISLAND[1]
    parts = VM._parts(root)
    try:
        for f in range(1, n + 1, 4):
            scene.frame_set(f)
            turned.append(math.degrees(joints.get_value(bend)))
            for b in lay.bodies:
                W, o = _world(parts[b.node]), VM.meta(root)["pivots"].get(b.node, (0, 0, 0))
                for x in np.linspace(b.x1, b.x0, 9):
                    p = W @ np.array([x - o[0], lay.bus.width / 2, 0, 1.0])
                    near = min(near, math.hypot(p[0] - cx, p[1] - cy))
        scene.frame_set(1 + 4 * int(np.argmax(np.abs(turned))))
        gap = bellows_gap(scene, root)
        got = rolls(scene, root, range(1, n + 1))
    finally:
        scene.frame_set(keep)
    bpy.context.view_layer.update()
    way, rim, side = min(v[0] for v in got.values()), max(v[1] / max(v[0], 1.0) for v in got.values()), max(v[2] for v in got.values())
    most = max(abs(v) for v in turned)
    _check(most > 20.0, f"it bends only {most:.0f}°")
    _check(way > 60.0, f"a rear wheel rolled {way:.0f} m only")
    _check(rim < 1e-3, f"a rear wheel slips {rim * 1000:.1f} mm a metre")
    _check(side < .03, f"a rear wheel is dragged sideways by {side * 100:.1f} % of its way")
    _check(gap < .01, f"the bellows ends {gap * 1000:.0f} mm beside the rear half")
    _check(near > 6.6, f"it cuts {(6.6 - near) * 100:.0f} cm into the island")
    return (f"bends up to {most:.0f}°, every rear wheel rolled {way:.0f} m or more without slipping ({rim * 1000:.2f} mm a metre, {side * 100:.1f} % sideways), the "
            f"bellows meets the rear half within {gap * 1000:.1f} mm, {near - 6.6:.1f} m beside the island")


def bellows_gap(scene, root) -> float:
    """How far the end of the bellows, as drawn, lies beside where the rear half has it now (m)."""
    import numpy as np

    from .. import vehicle_moves as VM
    parts, piv = VM._parts(root), VM.meta(root)["pivots"]
    ob, rear = parts["bellows_2"], np.array(piv.get("body_2", (0, 0, 0)), float)
    now = np.c_[VM.drawn(ob), np.ones(len(VM.drawn(ob)))] @ _world(ob).T
    shape = VM.straight(ob, ob.modifiers[VM.GROUP])
    _check(len(shape) == len(now) > 0, "the bellows is not drawn as it was made")
    end = shape[:, 0] < shape[:, 0].min() + .002
    want = np.c_[shape[end] + np.array(piv["bellows_2"]) - rear, np.ones(int(end.sum()))] @ _world(parts["body_2"]).T
    return float(np.abs(now[end] - want)[:, :3].max())


def check_coach(scene) -> str:
    """The lift's plate goes up to the floor and down to the road, the flaps stay upright and go up, the door stands beside its opening."""
    from .. import animation, vehicle_moves as VM
    root, a = _bus(scene, "Coach"), animation.active(scene)
    parts = VM._parts(root)
    lift = next((b for b in a.blocks if b.lead.endswith("Wheelchair lift")), None)
    flaps = next((b for b in a.blocks if b.lead.endswith("Luggage flaps")), None)
    _check(lift is not None and flaps is not None, "the lift or the flaps have no step")
    plate, end = next(n for n in parts if n.startswith("lift") and n.count("_") == 1), next(n for n in parts if n.startswith("lift_flap"))
    back = next(b for b in a.blocks if b.lead == lift.lead and b.start > lift.start)
    flap = next(n for n in parts if n.startswith("flap_") and "arm" not in n)
    keep, f = scene.frame_current, lambda t: animation.frame_of(a, t)
    from ...core.vehicles import bus_frame
    floor = bus_frame.FRAME.layout(VM.B.spec(root)).level.floor
    try:
        scene.frame_set(1)
        low = _world(parts[flap])
        scene.frame_set(f(lift.start + lift.duration + .5))
        down, high = lowest(parts[plate]), _world(parts[flap])
        ends = lowest(parts[end])
        lies = _lean(parts[plate], parts[end])
        up, moving = 0.0, []                                       # how far it leans in every picture in which the plate is off the road
        for k in range(f(lift.start), f(back.start + back.duration) + 1, 3):
            scene.frame_set(k)
            up = max(up, float(_world(parts[plate])[2, 3]))             # (its hinge lies in the plate's face)
            if lowest(parts[plate]) > .02:
                moving.append(_lean(parts[plate], parts[end]))
    finally:
        scene.frame_set(keep)
    _check(abs(up - floor) < .005, f"the lift stops {(floor - up) * 1000:.0f} mm from the floor")
    _check(-.005 < down < .03, f"the lift stops {down * 1000:.0f} mm over the road")
    _check(lies > 90.0 and -.004 < ends < .006, f"on the road the lift's end flap is folded {lies:.0f}° and its end lies {ends * 1000:.0f} mm over the road")
    _check(len(moving) > 20 and max(moving) < .5, f"the lift's end flap is folded {max(moving, default=99):.0f}° while the lift is off the road")
    lean = math.degrees(math.acos(min(1.0, float(high[2, 2]))))
    _check(high[2, 3] - low[2, 3] > .5 and lean < .5, f"a flap goes up {high[2, 3] - low[2, 3]:.2f} m and leans {lean:.1f}°")
    return f"the lift goes up to the floor ({up:.2f} m) and down to the road ({down * 1000:.0f} mm), where its end flap folds down onto the road ({lies:.0f}°, {ends * 1000:.0f} mm), the flaps up {high[2, 3] - low[2, 3]:.2f} m and upright"


def _lean(plate, flap) -> float:
    """Degrees the lift's end flap is folded out from upright on its plate."""
    import numpy as np
    return math.degrees(math.acos(float(np.clip((_world(plate)[:3, 2] * _world(flap)[:3, 2]).sum(), -1.0, 1.0))))


def lowest(ob) -> float:
    """How high the lowest point of a part as drawn stands over the road."""
    import numpy as np

    from .. import vehicle_moves as VM
    P = np.c_[VM.drawn(ob), np.ones(len(VM.drawn(ob)))] @ _world(ob).T
    return float(P[:, 2].min())


stop("bus_stop", MOTION, "bus_moves", "A bus at the stop",
     "Press Build & play. The bus comes in with its indicator on, brakes and stands at the kerb. It kneels, its doors swing inwards, the ramp folds out "
     "onto the pavement, and the charging arm goes up to the mast. Then all of it goes back and the bus leaves. Stop here in 4 Motion > What a vehicle can "
     "do made these steps: each can be moved in 6 Animation.",
     where=places.where("FRESING_PT_vehicle_moves"), animation=STOP, play=True, since="next", check=check_stop, auto="clip", order=687)

stop("bus_bends", MOTION, "bus_moves", "A long bus round a roundabout",
     "The bus of 18 m takes a bend and goes round the island. Its rear half follows on its own wheels and stays off the island; the bellows bends evenly "
     "between the halves. Drag a point of the path and build again: it follows.",
     where=places.where("FRESING_PT_drive"), animation=BEND, play=True, since="next", check=check_bend, auto="clip", order=688)

stop("bus_coach", MOTION, "bus_moves", "Everything a coach opens",
     "The wipers wipe once, the front door swings out along the side, the luggage flaps go up and stay upright. Then the wheelchair lift: its door opens, the plate "
     "slides out, goes up to the floor and down to the road. There the flap at its end folds down onto the road, and stands up again before the lift rises. Everything goes back.",
     where=places.where("FRESING_PT_vehicle_moves"), animation=COACH, play=True, since="next", check=check_coach, auto="clip", order=689)
