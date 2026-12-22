"""Lamps that work, prototype (task 0826; the real kit is 0836a). Kinds and states carry the names of 0836a's brief.
``light(parts, state)`` gives lit lamp faces their glowing material and says which real lights stand where; ``put(root, lights)`` makes those."""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector

STATES = {"off": (), "parked": ("position", "tail"), "driving": ("dipped", "day", "position", "tail", "plate", "marker"),
          "braking": ("dipped", "day", "position", "tail", "plate", "marker", "stop"), "hazard": ("dipped", "day", "position", "tail", "plate", "marker", "indicator"),
          "working": ("dipped", "day", "position", "tail", "plate", "marker", "work", "beacon", "cab")}
# part name + material -> (kind that lights it, glowing material)
FACES = {("HEAD LAMP LENS", "lens_glass"): ("dipped", "lit_dipped"), ("HEAD LAMP REFLECTOR", "reflector"): ("dipped", "lit_bowl"),
         ("DAY LIGHT", "white_lamp"): ("day", "lit_day"), ("TAIL LAMP", "lens_red"): ("tail", "lit_red"), ("REAR LAMP", "lens_red"): ("tail", "lit_red"),
         ("TAIL LAMP", "lens_amber"): ("indicator", "lit_amber"), ("REAR LAMP", "lens_amber"): ("indicator", "lit_amber"), ("INDICATOR REFLECTOR", "reflector"): ("indicator", "lit_amber"),
         ("MIRROR INDICATOR", "reflex_amber"): ("indicator", "lit_amber"), ("STOP LAMP", "lens_red"): ("stop", "lit_stop"), ("MARKER LAMP", "lens_white"): ("position", "lit_position"),
         ("SIDE MARKER", "reflex_amber"): ("marker", "lit_marker"), ("END MARKER", "lens_red"): ("marker", "lit_red"), ("END MARKER", "lens_white"): ("marker", "lit_position"),
         ("LIGHT BAR", "lens_amber"): ("beacon", "lit_stop_amber"), ("WORK LAMP", "white_lamp"): ("work", "lit_work")}
GLOW = {"lit_dipped": ((1, .93, .82), 60), "lit_bowl": ((1, .93, .82), 5), "lit_day": ((.93, .97, 1), 9), "lit_red": ((1, .015, .008), 2.6), "lit_stop": ((1, .015, .008), 14),
        "lit_amber": ((1, .30, .01), 8), "lit_stop_amber": ((1, .30, .01), 25), "lit_position": ((1, .95, .88), 4), "lit_marker": ((1, .30, .01), 2.2), "lit_work": ((.95, .98, 1), 40)}


def glow(key):
    m = bpy.data.materials.get("V " + key)
    if m: return m
    c, s = GLOW[key]
    m = bpy.data.materials.new("V " + key); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = .1
    p.inputs["Emission Color"].default_value = (*c, 1); p.inputs["Emission Strength"].default_value = s
    return m


def material(key):
    import looks
    return glow(key) if key.startswith("lit_") else looks.material(key)


def light(parts, state):
    on, lights = STATES[state], []
    nose, had = max(p.V[:, 0].max() for p in parts), set()
    for p in parts:
        kind, lit = FACES.get((p.name, p.mat), (None, None))
        if kind not in on: continue
        old, p.mat = p.mat, lit
        c = (p.V.min(0) + p.V.max(0)) / 2
        both = abs(c[1]) < .05 and p.V[:, 1].max() > .3                    # a cut part that holds the left and the right one
        for s in ((1, -1) if both else (1,)):
            V = p.V[p.V[:, 1] * s > 0] if both else p.V
            c = (V.min(0) + V.max(0)) / 2
            if p.name == "HEAD LAMP LENS":                                  # one real light a side, in front of the bumper
                if bool(c[1] > 0) not in had: had.add(bool(c[1] > 0)); lights.append(("dipped", (nose + .03, c[1], c[2])))
            elif kind in ("tail", "stop") and p.name != "STOP LAMP": lights.append(("tail", (V[:, 0].min() - .05, c[1], c[2])))
            elif kind == "beacon": lights.append(("beacon", (c[0], c[1], V[:, 2].max() + .06)))
            elif kind == "work": lights.append(("work", (V[:, 0].min() - .03, c[1], c[2])))
    if "plate" in on:
        for p in [p for p in parts if p.name == "PLATE LAMP"]: lights.append(("plate", tuple(p.V.mean(0) + [-.06, 0, -.01])))
    return parts, lights


def _dipped():
    """The beam of a dipped lamp: wide and flat, a sharp upper edge 1 % down that rises 15 degrees on the kerb side (right-hand traffic)."""
    d = bpy.data.lights.get("V dipped")
    if d: return d
    d = bpy.data.lights.new("V dipped", "SPOT")
    d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = 1400, (1, .93, .82), math.radians(130), .6, .03
    d.use_nodes = True
    nt = d.node_tree; em = nt.nodes["Emission"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); xyz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Normal"], xyz.inputs[0])
    def M(op, a, b=0.0, c=0.0, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if hasattr(v, "node"): nt.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    z = M("ABSOLUTE", xyz.outputs["Z"]); u = M("DIVIDE", xyz.outputs["X"], z); v = M("DIVIDE", xyz.outputs["Y"], z)
    edge = M("ADD", -.012, M("MULTIPLY", M("MAXIMUM", u, 0.0), .10))        # u > 0 = the right-hand side
    below = M("SMOOTHSTEP" if False else "MULTIPLY", M("SUBTRACT", edge, v), 60.0, clamp=True)
    wide = M("EXPONENT", M("MULTIPLY", M("MULTIPLY", u, u), -2.2))
    near = M("EXPONENT", M("MULTIPLY", M("SUBTRACT", edge, v), -9.0))        # brightest just under the edge, so far away gets as much as near
    nt.links.new(M("ADD", .004, M("MULTIPLY", below, M("MULTIPLY", wide, near))), em.inputs["Strength"])
    return d


def put(root, lights):
    sc = bpy.context.scene
    for kind, at in lights:
        if kind == "dipped":
            d = _dipped(); R = Vector((1, 0, 0)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        elif kind == "work":
            d = bpy.data.lights.get("V work") or bpy.data.lights.new("V work", "SPOT")
            d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = 600, (.95, .98, 1), math.radians(110), .7, .05
            R = Vector((-1, 0, -.55)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        else:
            e, c = {"tail": (1.5, (1, .02, .01)), "beacon": (30, (1, .30, .01)), "plate": (1.2, (1, .97, .9))}[kind]
            d = bpy.data.lights.get("V " + kind) or bpy.data.lights.new("V " + kind, "POINT")
            d.energy, d.color, d.shadow_soft_size = e, c, .04; R = Matrix.Identity(4)
        o = bpy.data.objects.new("lamp " + kind, d); sc.collection.objects.link(o)
        o.parent = root; o.matrix_basis = Matrix.Translation(at) @ R
