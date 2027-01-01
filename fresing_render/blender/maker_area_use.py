"""What makes a generated place look worked in (task 0860h, round 2): the marks on its ground, its things, vehicles, people, the ship at the quay.

``put(scene, plan, at, z_at)`` after the ground, the halls and the props of ``maker_area`` are there. Everything carries ``maker_area.MINE``, so the
next Generate takes it away with the rest. The marks are ONE object of flat faces, each look a hair over the last, on the props' switch too.
"""
from __future__ import annotations

import math

import bpy
import numpy as np


MARKS = "GROUND_MARKS"           # its prop kind
STAMP = "fr_area_marks"
VERSION = 2
BOAT = "fr_area_boat"            # on the ship's own empty

# look -> (height over the ground in mm, how it is made, colour, roughness)
MARK_LOOKS = {
    "gravel": (3, "loose", (.25, .24, .22), .95), "gravel_new": (3, "loose", (.34, .33, .31), .95), "soil": (3, "loose", (.11, .075, .048), .95), "pavers": (4, "pavers", (.24, .215, .195), .9),
    "asphalt_old": (3, "asphalt", (.19, .187, .18), .92), "asphalt_new": (3.5, "asphalt", (.08, .08, .082), .85),
    "concrete_old": (3, "concrete", (.25, .235, .21), .92), "concrete_new": (3.5, "concrete", (.46, .45, .42), .85),
    "mend_asphalt": (5, "asphalt", (.085, .085, .086), .85), "mend_concrete": (5, "concrete", (.44, .43, .40), .85), "bitumen": (6, "plain", (.012, .012, .013), .45),
    "tyre": (7, "stain", (.018, .017, .016), .85), "rut": (7, "stain", (.10, .075, .052), .95), "damp": (7.5, "stain", (.045, .042, .038), .5), "oil": (8, "stain", (.012, .010, .009), .3),
    "rusty": (8, "stain", (.16, .07, .03), .9), "sandy": (8, "stain", (.40, .30, .19), .95), "mud": (8, "stain", (.09, .06, .04), .8), "puddle": (8.5, "puddle", (.028, .028, .026), .03),
    "white": (10, "worn", (.66, .66, .62), .7), "yellow": (10, "worn", (.62, .40, .03), .7), "green": (10, "worn", (.05, .30, .12), .7), "rail": (11, "rail", (.34, .33, .32), .35),
}
SEEN_THROUGH = ("stain", "puddle", "worn", "loose")


def material(look: str):
    name = f"FR ground {look}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None and mat.get(STAMP) == VERSION:
        return mat
    from .maker_area import _Tree
    mat = bpy.data.materials.new(name) if mat is None or mat.library is not None else mat
    _h, how, col, rough = MARK_LOOKS[look]
    t = _Tree(mat)
    dark = tuple(c * .5 for c in col)
    big, mid, fine = t.noise(.12, 3.0), t.noise(1.1, 5.0, .6), t.noise(22.0, 6.0, .65)
    c = t.mix(t.rng(mid, .35, .7, 0, .75), col, dark)
    c = t.mix(t.rng(fine, .3, .75, 0, .4), c, dark)
    if how == "loose":
        stones = t.n("TexVoronoi")
        t.put(stones.inputs["Vector"], t.geo.outputs["Position"])
        stones.inputs["Scale"].default_value = 34.0
        c = t.mix(t.rng(t.m("FRACT", t.m("MULTIPLY", stones.outputs["Color"], 7.0)), 0, 1, 0, .55), c, tuple(min(v * 1.7, .8) for v in col))
        c = t.mix(t.rng(t.noise(.5, 6.0, .65), .56, .66, 0, .7), c, (.09, .10, .045))          # moss and grass come up in it
        out = t.bsdf(c, rough, 0.0, stones.outputs["Distance"], .02)
    elif how == "pavers":
        br = t.n("TexBrick")
        t.put(br.inputs["Vector"], t.geo.outputs["Position"])
        for k, v in (("Scale", 1.0), ("Mortar Size", .004), ("Brick Width", .2), ("Row Height", .1), ("Bias", 0.0)):
            br.inputs[k].default_value = v
        t.put(br.inputs["Color1"], col)
        t.put(br.inputs["Color2"], tuple(v * .62 for v in col))
        t.put(br.inputs["Mortar"], tuple(v * .25 for v in col))
        c = t.mix(t.rng(mid, .4, .75, 0, .6), br.outputs[0], tuple(v * .4 for v in col))
        out = t.bsdf(c, rough, 0.0, t.m("SUBTRACT", 1.0, br.outputs[1]), .006)
    elif how == "rail":
        c = t.mix(t.rng(t.noise(6.0), .5, .7, 0, .6), col, (.14, .07, .04))
        out = t.bsdf(c, rough, .8)
    elif how in ("asphalt", "concrete"):
        c = t.mix(t.rng(big, .4, .65, 0, .5), c, dark)
        c = t.mix(t.rng(t.noise(.7, 6.0, .7), .60, .68, 0, .6), c, tuple(v * .22 for v in col))
        out = t.bsdf(c, rough, 0.0, fine, .003)
    else:
        out = t.bsdf(c, rough, 0.0, fine if how != "puddle" else None, .002)
    if how in SEEN_THROUGH:
        sep = t.n("SeparateXYZ")
        t.put(sep.inputs[0], t.n("UVMap").outputs[0])
        u, v = (t.m("SUBTRACT", t.m("MULTIPLY", sep.outputs[i], 2.0), 1.0) for i in (0, 1))
        r = t.m("SQRT", t.m("ADD", t.m("MULTIPLY", u, u), t.m("MULTIPLY", v, v)))              # 0 in the middle, 1 at the rim
        if how == "loose":
            # Gravel thins out among the grass. Break up both the long
            # shoulders and the end caps without widening the fitted lane.
            rim = t.m("MAXIMUM", t.m("ABSOLUTE", u), t.m("ABSOLUTE", v))
            if look == "soil":
                rim = r
            worn = t.m("MULTIPLY", t.m("SUBTRACT", mid, .5), .7)
            grit = t.m("MULTIPLY", t.m("SUBTRACT", fine, .5), .56)
            on = t.rng(t.m("ADD", rim, t.m("ADD", worn, grit)), .76, .93, 1., 0.)
            on = t.m("MULTIPLY", on, t.rng(rim, .90, .995, 1., 0.))
        elif how == "worn":                                                                      # paint that traffic has taken off
            on = t.m("MULTIPLY", t.rng(t.noise(9.0, 7.0, .7), .60, .50), t.rng(t.noise(.8, 4.0), .66, .50, .35, 1.0))
        elif how == "puddle":
            on = t.rng(t.m("ADD", r, t.m("MULTIPLY", t.m("SUBTRACT", t.noise(.7, 5.0, .6), .5), 1.5)), .62, .70, 1.0, 0.0)
            on = t.m("MULTIPLY", on, t.rng(r, .88, .97, 1.0, 0.0))
        else:
            on = t.rng(t.m("ADD", r, t.m("MULTIPLY", t.m("SUBTRACT", t.noise(1.6, 6.0, .65), .5), 1.3)), .15, .95, .85, 0.0)
            on = t.m("MULTIPLY", on, t.rng(r, .72, .98, 1.0, 0.0))                             # (never as far as the face's own edge)
        if look in ("tyre", "rut"):                                                            # across a strip only: v runs over its width
            on = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", v), .35, 1.0, 1.0, 0.0), t.rng(t.noise(.22, 4.0, .55), .32, .78, .06, .42))
        mix = t.n("MixShader")
        t.put(mix.inputs[0], on)
        t.put(mix.inputs[1], t.n("BsdfTransparent").outputs[0])
        t.put(mix.inputs[2], out)
        out = mix.outputs[0]
        mat.surface_render_method = "DITHERED"
    t.nt.links.new(out, t.out.inputs[0])
    mat[STAMP] = VERSION
    mat.diffuse_color = (*col, .5 if how in ("stain", "puddle") else 1.0)
    return mat


def _strip(P, w: float):
    """The two sides of a line of width ``w``, its corners mitred."""
    P = np.asarray(P, float)
    P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-6]]
    if len(P) < 2:
        return None
    closed = len(P) > 3 and np.hypot(*(P[0] - P[-1])) < 1e-6
    d = np.diff(P, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    # A truck that comes back down the entrance lane ends at its starting
    # point with the opposite heading. Keep both ends at full width.
    if closed and d[0] @ d[-1] < -.999:
        closed = False
    a, b = np.vstack([d[-1:] if closed else d[:1], d]), np.vstack([d, d[:1] if closed else d[-1:]])
    n = a + b
    n /= np.maximum(np.hypot(n[:, 0], n[:, 1]), 1e-6)[:, None]
    n = np.stack([-n[:, 1], n[:, 0]], 1)
    k = np.abs(n[:, 0] * -a[:, 1] + n[:, 1] * a[:, 0])
    n *= (w / 2 / np.maximum(k, .4))[:, None]
    return P + n, P - n, np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]


def _faces(marks):
    """[(look, [(x, y) …], [(u, v) …])] of the plan's rows."""
    out = []
    for m in marks:
        if m[0] == "poly":
            out.append((m[1], [tuple(q) for q in m[2]], [(.5, .5)] * len(m[2])))
        elif m[0] == "strip":
            got = _strip(m[2], m[3])
            if got:
                L, R, distance = got
                u = np.full(len(L), .5)
                if MARK_LOOKS[m[1]][1] == "loose":
                    u = .5 * np.clip(distance, 0, 1) + .5 * np.clip(1+distance-distance[-1], 0, 1)
                out += [(m[1], [tuple(R[i]), tuple(R[i + 1]), tuple(L[i + 1]), tuple(L[i])],
                         [(u[i], 0), (u[i+1], 0), (u[i+1], 1), (u[i], 1)]) for i in range(len(L) - 1)]
        else:
            _b, look, x, y, a, b, t = m
            c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            out.append((look, [(x + c * (u - .5) * a - s * (v - .5) * b, y + s * (u - .5) * a + c * (v - .5) * b) for u, v in uv], uv))
    return out


def marks(scene, coll, rows, at, z_at, show: bool):
    """The one object of everything that lies on the ground."""
    from . import maker_area as MA, surroundings as SU
    faces = _faces(rows)
    if not faces:
        return None
    looks = list(dict.fromkeys(f[0] for f in faces))
    n = {k: 0 for k in looks}
    V, uv, size, mats = [], [], [], []
    for look, P, T in faces:
        n[look] += 1
        up = MARK_LOOKS[look][0] / 1000 + n[look] % 7 * .00012                                 # two of one look that cross do not flicker
        area = sum(P[i][0] * P[i - 1][1] - P[i - 1][0] * P[i][1] for i in range(len(P)))
        if area > 0:
            P, T = P[::-1], T[::-1]
        V += [(x + at[0], y + at[1], up) for x, y in P]
        uv += T
        size.append(len(P))
        mats.append(looks.index(look))
    V = np.array(V, np.float64)
    V[:, 2] += z_at(V[:, 0], V[:, 1])
    me = bpy.data.meshes.new("FR ground marks")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", (V - [at[0], at[1], at[2]]).astype(np.float32).ravel())
    me.loops.add(len(V))
    me.loops.foreach_set("vertex_index", np.arange(len(V), dtype=np.int32))
    me.polygons.add(len(size))
    me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(size)[:-1]].astype(np.int32))
    me.polygons.foreach_set("material_index", np.array(mats, np.int32))
    me.uv_layers.new(name="UVMap", do_init=False).data.foreach_set("uv", np.array(uv, np.float32).ravel())
    for k in looks:
        me.materials.append(material(k))
    me.update(calc_edges=True)
    me.validate()
    ob = bpy.data.objects.new("Ground marks and repairs", me)
    coll.objects.link(ob)
    ob[SU.PROP_TAG] = MARKS
    ob[MA.MINE] = 1
    ob.location = at
    ob.hide_render = ob.hide_viewport = not show
    ob.visible_shadow = False
    return ob


# ------------------------------------------------------------------------------------------------------------- vehicles

def specs(p: dict) -> list:
    """The vehicles of a plan as the app's own: [(spec, x, y, turn)] – a lorry is two of them, its truck and its trailer."""
    from ..core import vehicles as V
    from ..core.vehicles import combination as C, spec as SP
    kinds = {"bus": "bus", "truck": "truck", "van": "van", "forklift": "forklift", "telehandler": "telehandler", "digger": "digger", "loader": "wheel_loader", "scissor": "scissor"}
    bodies = {"lorry_tank": "semi_tank", "lorry_flat": "semi_flat", "lorry_curtain": "semi_curtain", "lorry_box": "semi_container"}
    colours = ("RAL 9010", "RAL 5010", "RAL 3020", "RAL 2004", "RAL 7016", "RAL 6005", "RAL 1021")
    out = []
    for v in p["vehicles"]:
        s = int(v["seed"])
        if v["what"] in bodies:
            truck = V.change(V.new("truck", design=("truck_long_square", "truck_long_round")[s % 2], seed=s), paint={"scheme": "one", "c1": colours[s % len(colours)]}, dirt=.3)
            semi = V.new(bodies[v["what"]], seed=s)
            dx = C.apart(C.together([truck, semi]))[1][1]
            a = math.radians(v["turn"])
            out += [(truck, v["x"], v["y"], v["turn"]), (SP.change(semi, legs="up"), v["x"] + dx * math.cos(a), v["y"] + dx * math.sin(a), v["turn"])]
        else:
            design = {"design": ("forklift_diesel_cab", "forklift_electric_round")[s % 2]} if v["what"] == "forklift" else {}
            out.append((V.new(kinds[v["what"]], seed=s, **design), v["x"], v["y"], v["turn"]))
    return out


def put_vehicles(scene, p: dict, at, z_at) -> int:
    from . import lamps, maker_area as MA, vehicle_ahead, vehicles as B
    rows = specs(p)
    if not rows:
        return 0
    vehicle_ahead.ensure([r[0] for r in rows])
    roots = []
    for sp, x, y, t in rows:
        X, Y_ = x + at[0], y + at[1]
        root = B.add(scene, sp, (X, Y_, float(z_at(np.array([X]), np.array([Y_]))[0]) + .004), math.radians(t), lights=False)
        root[MA.MINE] = 1
        roots.append(root)
    lamps.refresh(scene, [o for r in roots for o in lamps.carriers(r)])
    for r in roots:                                        # their light is in every picture; in the view the lights' own lines lie all over the plan
        for o in r.children_recursive:
            if lamps.LIGHT in o and o.type == "LIGHT":
                o.hide_viewport = True
    return len(p["vehicles"])


# ------------------------------------------------------------------------------------------------------------- people

def put_people(scene, coll, p: dict, at, z_at, show: bool) -> None:
    from . import maker_area as MA, props_scale, surroundings as SU
    from ..core import props_detail
    for q in p["people"]:
        ch = {**props_detail.PERSON_DEFAULTS, "pose": q["pose"], "outfit": q["outfit"], "look": int(q["look"]), "helmet": q["outfit"] != "OFFICE"}
        me = props_scale.make_mesh("PERSON", "Person", ch, scene=scene)
        ob = bpy.data.objects.new("Person", me)
        coll.objects.link(ob)
        st = ob.fresing_person                                                                 # (before it is a person: no update builds it again)
        st.pose, st.outfit, st.look, st.helmet = q["pose"], q["outfit"], int(q["look"]), q["outfit"] != "OFFICE"
        ob[SU.PROP_TAG] = "PERSON"
        ob[MA.MINE] = 1
        props_scale.ensure_modifier(ob, scene)
        x, y = q["x"] + at[0], q["y"] + at[1]
        ob.location = (x, y, float(z_at(np.array([x]), np.array([y]))[0]))
        ob.rotation_euler = (0, 0, math.radians(q["turn"]))
        ob.hide_render = ob.hide_viewport = not show


# ------------------------------------------------------------------------------------------------------------- the ship

BOATS = {"ferry": ("carrier", "fast_ferry"), "tanker": ("cargo", "tanker"), "feeder": ("cargo", "container_ship"),
         "bulk": ("cargo", "bulk_carrier"), "cargo": ("cargo", "general_cargo"), "inland": ("cargo", "inland_ship"), "work": ("small", "work_boat_2")}


def put_ship(scene, coll, p: dict, at, show: bool):
    """A ship alongside, with ropes to the quay's bollards."""
    from . import boats as B, maker_area as MA, surroundings as SU, yard_goods as YG
    from ..core import area_shapes as AS, boats as C
    from ..core.boats import mooring, ship_frame as FR
    d, quay = p.get("ship"), next((s for s in p["pieces"] if s["kind"] == "quay"), None)
    if not d or quay is None:
        return None
    kind, design = BOATS[d["what"]]
    from ..core.area_gen import SHIP_LENGTH
    length = SHIP_LENGTH.get(d["what"])
    sp = C.new(kind, design=design, seed=int(p["number"]) % 9973, **({"length": length} if length else {}))
    water = at[2] - p["shore"]["top"]
    a = math.radians(d["turn"])
    root = B.add(scene, sp, (d["x"] + at[0], d["y"] + at[1], water), a, lights=False)
    root[MA.MINE] = 1
    root[BOAT] = 1
    st = next((q for q in MA.pieces(scene) if q.KIND == "quay"), None)
    if st is None or d["what"] == "work":                                                      # (a small boat has no openings for ropes)
        return root
    line = AS._Line(st.points, st.closed)
    c, s = math.cos(a), math.sin(a)
    X, Y_ = d["x"] + at[0], d["y"] + at[1]
    own = [((x - X) * c + (y - Y_) * s, (y - Y_) * c - (x - X) * s) for x, y in (line.place(k, -AS.BOLLARD_BACK) for k in AS.fittings(st)["bollards"])]
    lay = FR.FRAME.layout(sp)
    parts = mooring.parts(mooring.lines(lay, FR.joined(lay, "near"), (abs(own[0][1]), st.top - water + .40), [q[0] for q in own], 1 if own[0][1] > 0 else -1))
    if parts:
        ob = bpy.data.objects.new("Mooring ropes", YG.mesh_of("FR mooring ropes", parts))
        coll.objects.link(ob)
        ob[SU.PROP_TAG] = YG.KIND
        ob[MA.MINE] = 1
        ob.location, ob.rotation_euler = (X, Y_, water), (0, 0, a)
        ob.hide_render = ob.hide_viewport = not show
    return root


# ------------------------------------------------------------------------------------------------------------- all of it

def put(scene, p: dict, at, z_at) -> dict:
    """Goods, marks, vehicles, people and the ship of a plan with the machine's place at ``at``; ``z_at(x, y)``: the ground there."""
    from . import maker_area as MA, surroundings as SU, yard_goods as YG
    import time
    coll = SU._collection(scene, SU.PROPS_COLLECTION)
    show = scene.fresing.props_visible
    took, t = {}, time.perf_counter()

    def done(k):
        nonlocal t
        took[k], t = time.perf_counter() - t, time.perf_counter()
    marks(scene, coll, p["marks"], at, z_at, show)
    done("marks")
    if p["goods"]:
        xs = np.array([g["x"] + at[0] for g in p["goods"]])
        ys = np.array([g["y"] + at[1] for g in p["goods"]])
        for g, x, y, z in zip(p["goods"], xs, ys, z_at(xs, ys)):
            YG.add(coll, g["good"], float(x), float(y), float(z) + g["z"], g["turn"], g["seed"], g["look"], show)[MA.MINE] = 1
    done("goods")
    put_people(scene, coll, p, at, z_at, show)
    done("people")
    put_vehicles(scene, p, at, z_at)
    done("vehicles")
    put_ship(scene, coll, p, at, show)
    done("ship")
    return took
