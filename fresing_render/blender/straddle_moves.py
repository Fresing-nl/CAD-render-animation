"""What the straddling machines do (task 0889e): their joints, and two ready moves made of ordinary animation steps.

``set_up(scene, root)`` gives a machine in parts (``vehicles.add(…, parts=True)``) its joints: ahead, sideways, wheels, roll, trolley, hoist, spreader.
``boat_out`` = a boat lifted out of the water and driven off. ``stack`` = a container picked, driven and set on others. Every step can be changed
afterwards like any other. ``tasks/0889/STRADDLE-API.md``. Bends while driving are the drive's (0889c).
"""
from __future__ import annotations

import json
import math

import bpy
from mathutils import Matrix, Vector

from ..core.vehicles import spec as SP
from . import build, joints, vehicles

JOINTS = "fr_straddle"                                             # on the machine: {what: the joint's name}
LOAD = "fr_straddle_load"                                          # on something it carries: {"x", "y", "z": the joint's name}
WORDS = {"drive": "Ahead", "across": "Sideways", "steer": "Wheels turn", "trolley": "Trolley", "hoist": "Hoist"}
SPEED = {"drive": .9, "across": .7, "trolley": .8, "hoist": .55, "steer": math.radians(28)}          # metres (radians) a second at most, in a film
REACH = 200.0


def _layout(root):
    sp = vehicles.spec(root)
    d = SP.design_of(sp)
    lay = d.frame.layout(sp) if d is not None and d.frame is not None else None
    if lay is None or not hasattr(lay, "ways") or "hoist" not in lay.ways():
        raise ValueError("This machine has no hoist: pick a boat lift, a straddle carrier or a gantry")
    return sp, lay


def joints_of(root) -> dict:
    return json.loads(root.get(JOINTS, "{}"))


def joint(scene, root, what: str):
    n = joints_of(root).get(what)
    j = joints.find(scene, n) if n else None
    if j is None:
        raise ValueError(f"{root.name} has no joint '{WORDS.get(what, what)}': set it up first")
    return j


def set_up(scene, root) -> dict:
    """The machine's joints. Returns {what: the joint's name}: "drive", "across", "steer", "steer 2" …, "roll 1" …, "trolley", "hoist", "end_f", "end_r"."""
    if root.type == "MESH":
        raise ValueError("Only a machine in parts can move: add it with parts=True")
    sp, lay = _layout(root)
    if lay.got["wheels"] != "straight":
        raise ValueError("Set its wheels straight ahead first: then they turn as it drives")
    if joints_of(root):
        raise ValueError(f"{root.name} has its joints already")
    bpy.context.view_layer.update()
    obs = {o[vehicles.PART]: o for o in vehicles._own_objects(root)}
    M = root.matrix_world.copy()
    R, made, mot = M.to_3x3(), {}, {}

    def make(what, kind, objs, at, axis, base, words):
        j = joints.create(scene, kind, objs, M @ Vector(at), R @ Vector(axis), name=f"{root.name} {words}", base=base, ref=base, stack=False, allow_empty=True)
        made[what], mot[what] = j.name, j.motion
        return j

    def limits(what, lo, hi):
        joints.set_limits(joints.find(scene, made[what]), lo, hi)
    ways, nodes = lay.ways(), lay.nodes()
    with joints._batch(scene, objs=[root, *obs.values()]):
        make("drive", "SLIDE", [], (0, 0, 0), (1, 0, 0), root, WORDS["drive"])
        still = [obs["body"]] + ([obs["rope"]] if "rope" in obs and nodes["rope"].on != "trolley" else [])
        make("across", "SLIDE", still, (0, 0, 0), (0, 1, 0), mot["drive"], WORDS["across"])
        chief = ""
        for i, c in enumerate(lay.corners):
            w = "steer" if i == 0 else f"steer {i + 1}"
            make(w, "ROTATE", [obs[c.node]], (c.x, c.y, 0), (0, 0, 1), mot["across"], WORDS["steer"] if i == 0 else f"wheels {i + 1} turn")
            chief = chief or made[w]
        k = 0
        for a in lay.axle_list():
            for s, node in a.wheels.items():
                k += 1
                corner = next(i for i, c in enumerate(lay.corners) if c.node == node.rpartition(".")[0])
                make(f"roll {k}", "ROTATE", [obs[node]], (a.x, a.y if s == "L" else -a.y, a.r), (0, 1, 0), mot["steer" if corner == 0 else f"steer {corner + 1}"], f"wheel {k} rolls")
        on = mot["across"]
        if "trolley" in nodes:
            make("trolley", "SLIDE", [obs[n] for n in ("trolley", "rope") if n in obs], nodes["trolley"].pivot, (0, 1, 0), mot["across"], WORDS["trolley"])
            on = mot["trolley"]
        make("hoist", "SLIDE", [obs["hoist"]] if "hoist" in obs else [], nodes["hoist"].pivot, (0, 0, 1), on, WORDS["hoist"])
        ends = {n.partition(".")[2]: n for n in obs if n.startswith("hoist.end_")}
        for e, n in sorted(ends.items()):
            at = obs[n].matrix_world.translation
            make(e, "SLIDE", [obs[n]], M.inverted() @ at, (1, 0, 0), mot["hoist"], "Spreader " + ("front" if e == "end_f" else "rear"))
        # who follows whom
        for w in [q for q in made if q.startswith("steer ")]:
            joints.set_follows(scene, joints.find(scene, made[w]), chief, ratio=1.0)
        r = lay.wheel_["r"]
        for w in [q for q in made if q.startswith("roll ")]:       # it rolls ahead with the wheels straight, sideways with them crosswise
            j = joints.find(scene, made[w])
            joints._set_raw(j, is_motor=True)
            joints.set_follows(scene, j, made["drive"], ratio=360.0 / (2 * math.pi * r * 1000))
    for w in [q for q in made if q.startswith("roll ")]:
        joints.set_second(scene, joints.find(scene, made[w]), made["across"], ratio=360.0 / (2 * math.pi * r * 1000))
    for w in ("drive", "across"):
        limits(w, -REACH, REACH)
    for w in [q for q in made if q.startswith("steer")]:
        limits(w, -math.radians(lay.limit), math.radians(lay.limit))
    for w in ("trolley", "hoist"):
        if w in made:
            limits(w, *ways[w][1:])
    if "rope" in obs:                                              # the ropes grow shorter as it lifts: a plain driver, no script
        _rope(obs["rope"], mot["hoist"], lay.rope_long)
    if "fold0" in obs:
        _folds(obs, mot["hoist"], lay)
    root[JOINTS] = json.dumps(made)
    bpy.context.view_layer.update()
    return made


def _folds(obs, hoist, lay):
    """The hoist moves in metres. Only the odd pins travel sideways."""
    from ..core.vehicles.heavy_kinds._pantograph import COUNT, reach
    span = reach(lay.lifts)
    drop = lay.rope_long
    angle = math.asin(drop/span)
    run = math.sqrt(span*span-drop*drop)/COUNT

    def drive(ob, path, index, expression):
        d = ob.driver_add(path, index).driver
        d.type = "SCRIPTED"
        v = d.variables.new()
        v.name = "h"
        v.targets[0].id, v.targets[0].data_path = hoist, joints.COUPLING_PATH
        d.expression = expression

    for i in range(COUNT):
        ob = obs[f"fold{i}"]
        if i:
            drive(ob, "delta_location", 2, f"h*{i}/{COUNT}")
        if i % 2:
            drive(ob, "delta_location", 0, f"sqrt({span**2}-({drop}-h)**2)/{COUNT}-{run}")
        drive(ob, "delta_rotation_euler", 1, f"{(-1)**i}*(asin(({drop}-h)/{span})-{angle})")


def _rope(ob, hoist, long: float) -> None:
    fc = ob.driver_add("scale", 2)
    d = fc.driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "h"
    v.targets[0].id, v.targets[0].data_path = hoist, joints.COUPLING_PATH
    d.expression = f"1.0 - h / {long:.5f}"


# ---------------------------------------------------------------------------
# what is carried
# ---------------------------------------------------------------------------

def loose(scene, objs, name: str):
    """Things that a machine picks up get three joints, along the world's axes of the machine that takes them: see ``take``. Returns their top object."""
    bpy.context.view_layer.update()                                 # (a thing just put down has no place yet)
    top = bpy.data.objects.new(name, None)
    top.empty_display_size = .3
    (objs[0].users_collection[0] if objs[0].users_collection else scene.collection).objects.link(top)
    top[build.PROP_KIND], top[build.PROP_UID] = "assembly", f"load {top.name}"
    for i, ob in enumerate(objs):
        W = ob.matrix_world.copy()
        ob[build.PROP_KIND], ob[build.PROP_UID] = "part", f"load {top.name} {i + 1}"
        ob.parent, ob.matrix_parent_inverse, ob.matrix_basis = top, Matrix.Identity(4), W
    bpy.context.view_layer.update()
    return top


def take(scene, root, load) -> dict:
    """The load's own joints, beside the machine's: x ahead, y sideways, z up."""
    if LOAD in load:
        return json.loads(load[LOAD])
    R, base, got = root.matrix_world.to_3x3(), load, {}
    objs = [o for o in load.children if o.get(build.PROP_KIND) == "part"]
    at = objs[0].matrix_world.translation.copy()
    for k, axis, words in (("x", (1, 0, 0), "ahead"), ("y", (0, 1, 0), "sideways"), ("z", (0, 0, 1), "up")):
        j = joints.create(scene, "SLIDE", objs if k == "z" else [], at, R @ Vector(axis), name=f"{load.name} {words}", base=base, ref=base, stack=False, allow_empty=True)
        got[k], base = j.name, j.motion
    load[LOAD] = json.dumps(got)
    return got


# ---------------------------------------------------------------------------
# a film
# ---------------------------------------------------------------------------

class Moves:
    """Writes ordinary joint steps one after the other. ``go("hoist", 2.0)`` = to 2.0 m from where it was drawn; what is held goes along."""

    def __init__(self, scene, root, name: str, fps: str = "25", pace: float = 1.0):
        self.pace = pace                                            # so many times as fast as such a machine is
        self.scene, self.root, self.t, self.held = scene, root, 0.0, None
        self.a = scene.fresing.animations.add()
        self.a.name, self.a.tail, self.a.fps = name, .5, fps
        self.at = {w: 0.0 for w in joints_of(root)}
        self.load = {}

    def _step(self, joint_name: str, to: float, seconds: float, slide: bool, label: str):
        b = self.a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", joint_name, self.t, seconds, "SMOOTH", True
        if slide:
            b.to_dist = to
        else:
            b.to_angle = to
        b.name = label

    def seconds(self, what: str, by: float) -> float:
        return round(max(.8, 1.6 * abs(by) / SPEED[what] / self.pace), 2)       # smooth: at its fastest 1.6 times the average

    def go(self, what: str, to: float, label: str = "", seconds: float = 0.0, wait: bool = True) -> float:
        by = to - self.at[what]
        if abs(by) < 1e-6:
            return 0.0
        j = joint(self.scene, self.root, what)
        lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
        if j.use_limits and not lo - 1e-4 <= to <= hi + 1e-4:
            if j.kind == "ROTATE":
                raise ValueError(f"{WORDS[what]}: {math.degrees(to):.0f}° is further than it goes")
            raise ValueError(f"{WORDS[what]}: {to - lo:.1f} m from its lowest place is further than it goes ({hi - lo:.1f} m)" if what == "hoist" else f"{WORDS[what]}: {to:.1f} m is further than it goes ({lo:.1f} to {hi:.1f} m)")
        s = seconds or self.seconds(what, by)
        self._step(j.name, to, s, j.kind == "SLIDE", label or WORDS[what])
        axis = {"drive": "x", "across": "y", "trolley": "y", "hoist": "z"}.get(what)
        if self.held is not None and axis:
            at = self.load[self.held.name]
            at[axis] += by
            self._step(take(self.scene, self.root, self.held)[axis], at[axis], s, True, f"{self.held.name} goes along")
        self.at[what] = to
        if wait:
            self.t = round(self.t + s, 3)
        return s

    def pause(self, seconds: float) -> None:
        self.t = round(self.t + seconds / min(self.pace, 2.0), 3)

    def hold(self, load) -> None:
        take(self.scene, self.root, load)
        self.load.setdefault(load.name, {"x": 0.0, "y": 0.0, "z": 0.0})
        self.held = load

    def let_go(self) -> None:
        self.held = None


def boat_out(scene, root, up: float = 0.0, ahead: float = 25.0, down: float = 0.0, name: str = "Out of the water", pace: float = 1.0):
    """The boat lift stands over the water with the boat in its slings, the hoist at its lowest: it lifts, waits a moment, and drives off with it.
    ``up`` = to how high above where it was drawn (0: there); ``down`` = then lowered by so much (onto a cradle). Returns the animation;
    ``pace`` 3 = three times as fast as in the yard."""
    ways = _layout(root)[1].ways()["hoist"]
    m = Moves(scene, root, name, pace=pace)
    m.at["hoist"] = ways[1]
    m._step(joint(scene, root, "hoist").name, ways[1], 1.0, True, "In the water")
    b = m.a.blocks[-1]                                              # from its first moment there
    b.use_from, b.from_dist = False, ways[1]
    m.t = 1.0
    m.go("hoist", min(up, ways[2]), "Out of the water")
    m.pause(1.2)                                                    # it drips
    m.go("drive", ahead, "Drives off")
    if down:
        m.pause(.4)
        m.go("hoist", m.at["hoist"] - down, "Set down")
    return m.a


def stack(scene, root, load, top, ahead: float, height: float, across: float = 0.0, over: float = 0.0, name: str = "Pick and stack", pace: float = 1.0):
    """A container picked and set on others. ``load`` = what ``loose`` made; ``top`` = (x, y, z) of the middle of its top, ``ahead`` / ``across`` = how far
    it goes, ``height`` = how high its underside comes to stand above where it stands now (in the machine's own directions),
    ``over`` = how high its underside has to come on the way to pass over what stands between. A carrier drives over it
    from where it stands and on with it; a gantry's trolley goes ``across``. Returns the animation."""
    _sp, lay = _layout(root)
    if lay.got["load"] != "none":
        raise ValueError("The machine carries something already: set it to Nothing first")
    hook = lay.nodes()["hoist"].pivot
    p = root.matrix_world.inverted() @ Vector(top)
    m = Moves(scene, root, name, pace=pace)
    gantry = "trolley" in joints_of(root)
    side = "trolley" if gantry else "across"
    on = p.z - hook[2]                                              # the hoist's place on top of it
    x0, y0 = p.x - hook[0], p.y - hook[1]
    if not gantry and abs(y0) > .10:
        raise ValueError(f"The container lies {abs(y0):.1f} m beside the machine's middle: put it in line")
    if not gantry and across:
        raise ValueError("A straddle carrier goes ahead only here: across is for a gantry")
    clear = min(lay.ways()["hoist"][2], on + max(height, over, 0.0) + .55)
    if clear < on + over + .05:
        raise ValueError(f"It lifts {lay.ways()['hoist'][2] - on:.1f} m from there: too little to pass over what stands between")
    if gantry:
        m.go(side, y0, "Trolley over it")
    if clear > m.at["hoist"] + 1e-3 and not gantry:
        m.go("hoist", max(min(on + .5, lay.ways()["hoist"][2]), 0.0), "Spreader above it")
    if abs(x0) > 1e-3:
        m.go("drive", x0, "Drives over it")
    m.go("hoist", on, "Down onto it")
    m.pause(.6)                                                     # the twist locks turn
    m.hold(load)
    m.go("hoist", clear, "Picked up")
    if ahead:
        m.go("drive", x0 + ahead, "Drives with it")
    if across:
        m.go(side, y0 + across, "Trolley across")
    m.go("hoist", on + height, "Set on the others")
    m.pause(.6)
    m.let_go()
    m.go("hoist", min(on + height + .8, lay.ways()["hoist"][2]), "Free")
    return m.a
