"""Close pictures of the closed bodies and what stands in their walls (task 0893d; by hand, not part of the app).

    ~/venv/bin/python tasks/0893/shots_d.py <out> [root=<another checkout>] [only=<text>,<text>] [part=0/2] [wide=960] [samples=20] [new]

A shot = name: (the truck's choices, where the camera stands, what it looks at, lens in mm, {options}); places are the body's own: metres behind its front wall, to the left, above the
truck's frame. ``root=`` draws the same pictures with another checkout's code: before and after from one place. Options: ``level``, ``colour``, ``shape`` (height by width), ``lit``
(function of a lamp that is on), ``cab`` False = the body, its frame and wheels only.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[2:]) if __name__ == "__main__" else {}
ROOT = os.path.abspath(ARGS.get("root", os.path.dirname(os.path.dirname(HERE))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
sys.path.insert(2, HERE)
WHITE, BLUE, GREEN, SAND, RED = "#e9e9e6", "#1f4e79", "#4f7a4a", "#c9b48a", "#9b1c1f"


def truck(**choices):
    from fresing_render.core import vehicles as V
    sp = V.new("truck", design=choices.pop("design", "truck_town"), dirt=0.0, seed=3)
    order = ("body", "body_cars", "body_decks", "body_length", "body_height", "body_rear")
    sp = V.change(sp, **{n: choices[n] for n in order if n in choices})
    rest = {n: v for n, v in choices.items() if n not in order}
    return V.change(sp, **rest) if rest else sp


KEPT: dict = {}


def model(sp, level, cab):
    """The truck, every piece but the body kept from picture to picture."""
    from fresing_render.core.vehicles import modular, truck_frame as F
    lay = F.FRAME.layout(sp)
    was = modular.model_of

    def once(p, level, split, budget):
        if p.kind == "body":
            return was(p, level, split, budget)
        k = p.key, level
        if k not in KEPT:
            KEPT[k] = was(p, level, split, budget)
        return KEPT[k]
    modular.model_of = once
    try:
        return modular.joined([p for p in lay.pieces() if cab or p.kind != "cab"], lay.axle_list(), level, False, F.BUDGET), lay
    finally:
        modular.model_of = was


def shoot(shots, folder, wide=960, samples=20, say=print):
    import bpy
    import cab_sheet as C
    from fresing_render.blender import lamps as LB, vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake
    scene = C.ready(samples)
    B.FOLDER[0] = ""
    cam, sun = C.stage(scene)
    os.makedirs(folder, exist_ok=True)
    r = scene.render
    for name, (choices, at, to, lens, opt) in shots.items():
        sp = V.change(truck(**choices), paint={"scheme": "one", "c1": opt.get("colour", WHITE)})
        level = opt.get("level", "close")
        m, lay = model(sp, level, opt.get("cab", True))
        a, names = bake._arrays(m.parts, m, {})
        ob = bpy.data.objects.new("truck", B._mesh("truck", a, names, bake.clear_of_nose(m)))
        scene.collection.objects.link(ob)
        for k, v in B.numbers(sp).items():
            ob[k] = v
        ob["fr_far"] = 0
        LB.add(scene, ob, "OFF", lights="lit" in opt)
        if "lit" in opt:
            ob["fr_lamp_" + opt["lit"]] = 1.0
        put = lambda q: (lay.body_front - q[0], q[1], q[2] + lay.frame_z)                         # noqa: E731
        p, q = put(at), put(to)
        C.aim(cam, p, q, lens)
        away = math.atan2(p[1] - q[1], p[0] - q[0]) + math.radians(opt.get("sun", 42))        # over the camera's shoulder
        sun.rotation_euler = (math.radians(52), 0, away + math.pi / 2)
        scene.view_settings.exposure = .45 + opt.get("brighter", 0.0)
        r.resolution_x, r.resolution_y = opt.get("wide", wide), round(opt.get("wide", wide) * opt.get("shape", .75))
        r.filepath = os.path.join(folder, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        for o in list(scene.objects):
            if o.name not in ("floor", "cam", "sun"):
                bpy.data.objects.remove(o)
        say(name, sum(len(k.T) for k in m.parts), flush=True)


R, L = "right", "left"


def at_wall(wall, d, w, z, h=1.25, away=1.5, turn=28):
    """The camera ``away`` metres before a side wall, a little beside: (at, to) for a thing whose middle is (d, z)."""
    s = 1 if wall == L else -1
    return (d + away * math.tan(math.radians(turn)), s * (h + away), z + .25), (d, s * h, z)


def things():
    """Each of the twelve sorts, shut and open: from 1.5 m, and what a hand does there."""
    from fresing_render.core.vehicles import body_places as P
    out, at = {}, {"sliding": 2.0, "flap": 1.8, "awning": 1.4, "double": 2.0, "step": 1.6, "shutter": 2.2}
    more = {"hatch": {"wide": 1.1, "high": .8, "up": .5}, "vent": {"wide": .6, "high": .4, "up": 1.2}}
    size = {"door": (.95, 1.99, 0), "double": (1.8, 1.99, 0), "sliding": (1.2, 1.99, 0), "shutter": (1.5, 1.99, 0), "hatch": (1.1, .8, .5), "flap": (2.4, 1.0, .95), "window": (.9, .5, 1.15),
            "vent": (.6, .4, 1.2), "lamp": (.2, .1, 2.2), "ladder": (.4, 1.9, 0), "awning": (3.0, .12, 2.2), "step": (.7, .3, -.4)}
    for i in P.SORTS:
        i = i.id
        w, h, up = size[i]
        d0 = at.get(i, 2.4)
        own = {"wall": L, "at": d0, **more.get(i, {})}
        mid, z = d0 + w / 2, .21 + up + h / 2
        lens = {"window": 38, "vent": 45, "lamp": 60, "hatch": 30, "awning": 18, "flap": 20}.get(i, 20)
        for state, o in (("shut", 0), ("open", 100)):
            if o and i in ("vent", "lamp", "ladder"):
                continue
            a, t = at_wall(L, mid, w, z, away=1.5 if not (o and i in ("awning", "flap", "door", "double")) else 2.4, turn=-28 if o and i in ("door", "double", "flap") else 28)
            if o and i == "awning":                                        # from below, where its arms are
                a, t, lens = (d0 - 1.3, 1.25 + 4.6, .55), (mid + .1, 1.25 + 1.0, 1.75), 24
            out[f"t_{i}_{state}"] = (dict(body_places=[[i, {**own, **({"open": o} if o else {})}]]), a, t, lens, {"cab": False, "shape": 1.0 if h > 1.5 else .75, "colour": BLUE})
    return out


BOX, REEFER, HOUSE = {}, dict(body="reefer", body_look="steel"), dict(body="furniture", body_look="band")


def bodies():
    out = {}
    for n, own, col, le, hi in (("box", BOX, WHITE, 6.2, 2.5), ("reefer", REEFER, WHITE, 7.2, 2.65), ("furniture", HOUSE, BLUE, 7.2, 2.8)):
        t = (le * .5, 0, .75)
        out[f"{n}_rear_corner"] = own, (le + 5.6, 4.6, 1.1), (le * .72, .1, .85), 38, {"colour": col, "shape": .66}
        out[f"{n}_front_corner"] = own, (-5.8, -6.6, .9), (le * .36, -.4, .75), 34, {"colour": col, "shape": .66}
        out[f"{n}_rear"] = own, (le + 5.2, .0, .75), (le, 0, .95), 42, {"colour": col, "shape": .95}
        out[f"{n}_inside"] = {**own, "body_open": "rear"}, (le + 1.7, .25, 1.45), (le * .3, -.12, 1.0), 20, {"colour": col, "shape": .8}
        out[f"{n}_near"] = own, (le + 5.6, 4.6, 1.1), (le * .72, .1, .85), 38, {"colour": col, "shape": .66, "level": "near"}
    return out


def details():
    door = dict(body_places=[["door", {"wall": L, "at": 2.4}]])
    return {
        "c_lock": (BOX, (6.2 + .95, -.10, .85), (6.2, -.30, .75), 30, {"colour": BLUE}), "c_cam": (BOX, (6.2 + .55, .42, .40), (6.2, .16, .16), 32, {"colour": BLUE}),
        "c_hinge": (BOX, (6.2 + .55, 1.62, 1.15), (6.2, 1.17, .95), 34, {"colour": BLUE}), "c_corner": (BOX, (6.2 + .9, 1.95, .55), (6.2, 1.12, .02), 32, {"colour": BLUE}),
        "c_top": (BOX, (6.2 + 1.0, 1.9, 2.55), (6.12, 1.05, 2.48), 34, {"colour": BLUE}), "c_reefer_lock": (REEFER, (7.2 + .95, -.10, .85), (7.2, -.30, .75), 30, {}),
        "c_reefer_open": ({**REEFER, "body_open": "rear"}, (7.2 + .9, .55, 1.0), (7.0, 1.35, .45), 24, {}), "c_unit": (REEFER, (-2.0, -2.2, 3.0), (-.3, -.1, 2.33), 40, {"cab": False}),
        "c_roller": (dict(body_rear="roller"), (6.2 + 1.0, -.55, .9), (6.2, -.1, .35), 26, {"colour": BLUE}), "c_under": (BOX, (6.2 + .1, .75, -.62), (4.6, .35, .06), 20, {"cab": False}),
        "c_front": (BOX, (-1.5, 2.6, 2.6), (.1, 1.1, 2.1), 32, {"cab": False, "colour": BLUE}), "c_door_grip": (door, (2.3, 1.25 + .7, 1.0), (2.60, 1.25, .84), 30, {"cab": False, "colour": BLUE}),
        "c_door_hinge": (door, (3.70, 1.25 + .5, 1.42), (3.34, 1.25, 1.27), 34, {"cab": False, "colour": BLUE}),
        "c_lift": (dict(rear=["lamps", "tail_lift"]), (6.2 + 2.6, 2.4, .2), (6.3, .3, .1), 30, {"colour": BLUE}),
        "c_lift_down": (dict(rear=["lamps", "tail_lift"], body_open="rear"), (6.2 + 3.6, 3.0, 1.1), (6.7, .1, .05), 30, {"colour": BLUE}),
        "c_rails": (dict(body_open="rear", body_rails="two", body_rings=12, body_kick=.6, body_lights="strip", body_skin="light"), (6.2 - .6, -.2, 1.15), (3.6, 1.1, .75), 22, {"colour": BLUE}),
    }


def main():
    import bpy                                                       # noqa: F401 (brings mathutils)
    shots = {**things(), **bodies(), **details()}
    only = [t for t in ARGS.get("only", "").split(",") if t]
    names = [n for n in shots if not only or any(t in n for t in only)]
    if "new" in ARGS:
        names = [n for n in names if not os.path.exists(os.path.join(sys.argv[1], n + ".jpg"))]
    k, n = (int(q) for q in ARGS.get("part", "0/1").split("/"))
    shoot({i: shots[i] for i in names[k::n]}, sys.argv[1], int(ARGS.get("wide", 960)), int(ARGS.get("samples", 20)))


if __name__ == "__main__":
    main()
