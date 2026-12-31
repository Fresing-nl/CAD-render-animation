"""The owner's picture rebuilt (task 0889a): a made-up ship's bow section on two rows of 20 lines, blue steelwork and stools between, chains, men, scaffolding, a crane behind.

    ~/venv/bin/python tools/spmt_proof.py --out /tmp/proof --width 1000 --samples 16 --cam "14,-15,1.7 -9,1,6.2 30 .66"

Everything but the transporter is plain and only for this picture; beams, stools and lashing become real choices in 0889d.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_sheet as S                                                                        # noqa: E402

import numpy as np                                                                            # noqa: E402

GAP, HEIGHT = 1.9, 1.35
KEEL = HEIGHT + 1.25                    # the hull's lowest point above the yard
LONG, DEEP = 27.0, 12.6                 # the section: its length on deck, its height
AFT = -27.0


def material(name, colour, rough=.5, metal=0.0, grain=0.0, plates=()):
    import bpy
    m = bpy.data.materials.new(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(q for q in N if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*colour, 1), rough, metal
    if grain:
        co, tex, tex2, r, x = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange"), N.new("ShaderNodeMix")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex2.inputs["Scale"].default_value = 1.4, 10.0, 14.0
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .32, .68, 1 - grain, 1 + grain * .5
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs["Factor"].default_value, x.inputs[6].default_value = 1.0, (*colour, 1)
        L.new(co.outputs["Object"], tex.inputs[0]), L.new(tex.outputs[0], r.inputs[0]), L.new(r.outputs[0], x.inputs[7])
        out = x.outputs[2]
        if plates:                                                  # weld seams: a paler line round every plate, some plates another shade
            br, sx, cb = N.new("ShaderNodeTexBrick"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ")
            for k, v in (("Scale", 1.0), ("Brick Width", plates[0]), ("Row Height", plates[1]), ("Mortar Size", .022), ("Mortar Smooth", .5)):
                br.inputs[k].default_value = v
            br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (1, 1, 1, 1), (.80, .82, .84, 1), (1.7, 1.55, 1.4, 1)
            L.new(co.outputs["Object"], sx.inputs[0]), L.new(sx.outputs[0], cb.inputs[0]), L.new(sx.outputs[2], cb.inputs[1]), L.new(cb.outputs[0], br.inputs[0])
            y = N.new("ShaderNodeMix")
            y.data_type, y.blend_type = "RGBA", "MULTIPLY"
            y.inputs["Factor"].default_value = 1.0
            L.new(out, y.inputs[6]), L.new(br.outputs["Color"], y.inputs[7])
            out = y.outputs[2]
        L.new(out, b.inputs["Base Color"])
    return m


class Yard:
    """Meshes collected by material, one object each at the end."""
    def __init__(self, scene):
        self.scene, self.got, self.mats = scene, {}, {}

    def add(self, mat, V, F):
        vs, fs = self.got.setdefault(mat, ([], []))
        n = sum(map(len, vs))
        vs.append(np.asarray(V, float))
        fs += [tuple(int(i) + n for i in f) for f in F]

    def box(self, mat, size, at, R=None):
        c = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * size
        self.add(mat, (c if R is None else c @ np.asarray(R).T) + at, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def beam(self, mat, a, b, h, w, web=.02, fl=.03, up=(0, 0, 1), ribs=0):
        """An I-beam from a to b (the middle of its lower flange's underside), ``ribs`` plates in its web on both sides."""
        a, b, up = (np.asarray(v, float) for v in (a, b, up))
        L = np.linalg.norm(b - a)
        x = (b - a) / L
        y = np.cross(up, x)
        y /= np.linalg.norm(y)
        R, m = np.stack([x, y, np.cross(x, y)], 1), (a + b) / 2
        for size, at in (((L, w, fl), (0, 0, fl / 2)), ((L, w, fl), (0, 0, h - fl / 2)), ((L, web, h - 2 * fl), (0, 0, h / 2)),
                         *(((.02, w - .02, h - 2 * fl), ((k + .5) / ribs * L - L / 2, 0, h / 2)) for k in range(ribs))):
            self.box(mat, size, m + R @ np.array(at), R)

    def rod(self, mat, a, b, r, n=8):
        a, b = np.asarray(a, float), np.asarray(b, float)
        x = (b - a) / np.linalg.norm(b - a)
        u = np.cross(x, (0, 0, 1) if abs(x[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(x, u)
        c = [u * math.cos(t) * r + w * math.sin(t) * r for t in np.arange(n) * 2 * math.pi / n]
        self.add(mat, [*(a + q for q in c), *(b + q for q in c)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))])

    def done(self):
        import bpy
        for mat, (vs, fs) in self.got.items():
            me = bpy.data.meshes.new(mat)
            me.from_pydata(np.concatenate(vs).tolist(), [], fs)
            me.materials.append(self.mats[mat])
            if mat.startswith("hull"):
                me.shade_smooth()
            self.scene.collection.objects.link(bpy.data.objects.new(mat, me))


def stem_at(z):
    """How far forward the hull reaches at this height: a raked stem, below it the bulb."""
    s = LONG - 6.8 + 6.8 * min(1.0, max(0.0, (z - 4.0) / (DEEP - 4.0))) ** .85 - 1.2 * max(0.0, 1 - z / 1.2)
    return max(s, LONG - 7.0 + 2.9 * math.sqrt(max(0.0, 1 - ((z - 1.9) / 1.7) ** 2)))


def half_breadth(x, z):
    """The made-up hull: half its width at x (metres from its cut end, forward) and z above the keel. 0 = outside it."""
    tip = stem_at(z)
    if x >= tip:
        return 0.0
    main = LONG - 6.8 + 6.8 * min(1.0, max(0.0, (z - 4.0) / (DEEP - 4.0))) ** .85
    wide, y = 6.6 * min(1.0, .72 + .28 * (z / DEEP) ** .7), 0.0
    if x < main:
        s = max(0.0, (x - 1.0) / (main - 1.0))
        low = min(1.0, z / 1.7)                                      # the bilge
        y = wide * (1 - s ** (1.45 + 1.6 * z / DEEP)) ** .95 * (1 - (1 - low) ** 2.4 * (.42 + .5 * s))
    q = 1 - ((z - 1.9) / 1.7) ** 2
    if q > 0:
        bulb = 1.35 * math.sqrt(q) * math.sqrt(max(0.0, 1 - (max(0.0, x - (LONG - 9.5)) / (tip - LONG + 9.5)) ** 2)) * min(1.0, max(0.0, (x - 11.0) / 6.0))
        y = (y ** 5 + bulb ** 5) ** .2                               # one runs into the other
    return y


def hull(y: Yard):
    zs = np.concatenate([np.linspace(0, 1.7, 14), np.linspace(1.85, 4.2, 18), np.linspace(4.5, DEEP, 26)])
    n = 120
    for s in (1, -1):
        rows = []
        for z in zs:
            lo, hi = 0.0, LONG
            for _ in range(30):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if half_breadth(m, z) > 0 else (lo, m)
            xs = lo * (1 - (1 - np.linspace(0, 1, n)) ** 1.7)
            rows.append([(AFT + x, s * half_breadth(x, z), KEEL + z) for x in xs])
        V = np.array(rows).reshape(-1, 3)
        F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(zs) - 1) for j in range(n - 1)]
        cut = next(i for i, z in enumerate(zs) if z > 5.4)
        for mat, a, b in (("hull red", 0, cut), ("hull grey", cut, len(zs) - 1)):
            y.add(mat, V, [f[:: s] for i, f in enumerate(F) if a <= i // (n - 1) < b])
    for z in (4.6, 8.4, DEEP):                                       # decks, open to the cut end
        xs = np.linspace(.02, LONG - .2, 40)
        P = [(x, half_breadth(x, z - .02) - .02) for x in xs if half_breadth(x, z - .02) > .05]
        V = [(AFT + x, s * w, KEEL + z - .02) for x, w in P for s in (1, -1)]
        y.add("inside", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)])
        for k in range(-5, 6):
            y.box("inside", (3.0, .012, .22), (AFT + 1.55, k * 1.05, KEEL + z - .14))
    V = [(AFT + 3.2, s * half_breadth(3.2, z), KEEL + z) for z in zs for s in (1, -1)]             # the bulkhead behind the cut, its frames
    y.add("inside", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(zs) - 1)])
    for k in range(-5, 6):
        y.box("inside", (.16, .014, DEEP - .5), (AFT + 3.1, k * 1.05, KEEL + DEEP / 2))
    for z in np.arange(1.1, DEEP, .75):                              # the shell's stiffeners seen in the cut
        for s in (1, -1):
            w = half_breadth(1.0, z)
            y.box("inside", (3.0, .26, .014), (AFT + 1.55, s * (w - .14), KEEL + z))
    xs = np.linspace(0, LONG - .1, 60)                               # the bulwark's rail and the lugs the chains go to
    P = [(AFT + x, half_breadth(x, DEEP - .01), KEEL + DEEP) for x in xs]
    for (a, b) in zip(P, P[1:]):
        for s in (1, -1):
            if a[1] > 0 and b[1] > 0:
                y.rod("hull grey", (a[0], s * a[1], a[2]), (b[0], s * b[1], b[2]), .06, 6)


def below(x, yy):
    """The hull's underside at a place: its height above the yard."""
    for z in np.linspace(0, DEEP, 500):
        if half_breadth(x - AFT, z) >= abs(yy):
            return KEEL + z
    return None


def supports(y: Yard, lay, out=None):
    """Beams across both rows, two along on them, stools of their own height with timber on top; one leans towards the flare.
    ``out`` = metres every cross beam sticks out on both sides (onto stands, task 0889c)."""
    top, w = HEIGHT, lay.wide / 2
    lines = [x - lay.t.spacing / 2 for x, _i, _n in lay.xs]
    at = [lines[k] for k in (3, 6, 9, 12, 15, 18)]
    for k, x in enumerate(at):
        long = w + (out or (.9 if k % 2 else .25))
        y.beam("blue", (x, -long, top), (x, long, top), .62, .30, ribs=11)
        for s in (1, -1):
            y.box("timber", (.36, .5, .05), (x, s * (w - 1.2), top + .645))
    for s in (1, -1):
        y.beam("blue", (at[-1] - 1.1, s * 1.25, top + .62), (at[0] + 1.6, s * 1.25, top + .62), .40, .28, ribs=22)
    dice = random.Random(5)
    for k, x in enumerate(at):
        for s in (1, -1):
            for yy in (1.25, 3.35 if k < 5 else 3.0):
                z0 = top + (1.02 if yy == 1.25 else .62)
                z1 = below(x, yy)
                if z1 is None or z1 - z0 < .10:
                    continue
                if z1 - z0 > 5.4:
                    continue
                stool(y, (x, s * yy, z0), (x, s * yy, z1 - .02), dice)
    x = at[1] + .5                                                   # the leaning one near the front, out to where the hull gets wide
    for z in np.arange(1.0, 7.0, .1):
        if half_breadth(x - AFT, z) > 4.5:
            for s in (1, -1):
                stool(y, (x - .6, s * 3.35, top + .62), (x + .9, s * (half_breadth(x + .9 - AFT, z) + .05), KEEL + z), dice)
            break


def stool(y, a, b, dice):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    z = (b - a) / L
    x = np.array([1.0, 0, 0]) - z[0] * z
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z], 1)
    wood = min(.16, L * .4)
    H = L - wood
    
    def put(mat, size, at):
        y.box(mat, size, a + R @ np.array(at), R)
    if H > .22:
        d = .42 if H < 1.6 else .54
        put("blue", (d + .1, d + .1, .025), (0, 0, .0125)), put("blue", (d + .1, d + .1, .025), (0, 0, H - .0125))
        for s in (1, -1):
            put("blue", (d, .018, H - .05), (0, s * d * .42, H / 2))
        put("blue", (.018, d * .84, H - .05), (0, 0, H / 2))
        for t in np.arange(.5, H - .2, .6):
            put("blue", (d, d * .84, .014), (0, 0, t))
        put("sign", (.24, .004, .10), (0, -d * .42 - .012, min(H * .7, 1.3)))
    else:
        put("blue", (.5, .5, max(.03, H)), (0, 0, max(.03, H) / 2))
    n = max(1, round(wood / .055))
    for k in range(n):
        s = .50 + dice.uniform(-.03, .05)
        put("timber", (s, .5, .052), (dice.uniform(-.02, .02), dice.uniform(-.02, .02), max(.03, H) + wood * (k + .5) / n))


def chain(scene, y, a, b, link, r=.013):
    """A chain with its tensioner a third of the way up, from an eye of the bed to a lug on the steel."""
    import bpy
    from mathutils import Matrix, Vector
    a, b = Vector(a), Vector(b)
    L, d = (b - a).length, (b - a).normalized()
    R = d.to_track_quat("X", "Z").to_matrix().to_4x4()
    step, t0, t1 = .072, L * .22, L * .22 + .62
    for k in range(int(L / step)):
        t = (k + .5) * step
        if t0 < t < t1:
            continue
        ob = bpy.data.objects.new("link", link)
        scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(a + d * t) @ R @ Matrix.Rotation(math.pi / 2 * (k % 2) + .6, 4, "X")
    p, q = a + d * t0, a + d * t1
    y.rod("tensioner", p + d * .12, q - d * .12, .030, 10), y.rod("steel", p, p + d * .14, .017), y.rod("steel", q - d * .14, q, .017)
    m = (p + q) / 2
    y.rod("tensioner", m, m + Vector((d.z * .2, 0, .33)) + d * .16, .013)
    y.box("steel", (.05, .05, .07), a)


def link_mesh(r=.013):
    import bpy
    me = bpy.data.meshes.new("link")
    n, m, c = 16, 6, []
    for k in range(n):
        a = 2 * math.pi * k / n
        c.append((math.cos(a) * .030 + (.022 if math.cos(a) > 0 else -.022), math.sin(a) * .030))
    V, F = [], []
    for k in range(n):
        p, q = np.array(c[k - 1]), np.array(c[(k + 1) % n])
        t = (q - p) / np.linalg.norm(q - p)
        for j in range(m):
            b = 2 * math.pi * j / m
            V.append((c[k][0] + t[1] * math.cos(b) * r * .8, c[k][1] - t[0] * math.cos(b) * r * .8, math.sin(b) * r * .8))
            F.append((k * m + j, ((k + 1) % n) * m + j, ((k + 1) % n) * m + (j + 1) % m, k * m + (j + 1) % m))
    me.from_pydata(V, [], F)
    return me


def scaffold(y, x0, x1, y0, y1, z, levels=2):
    xs, ys = np.arange(x0, x1 + .1, 2.4), np.linspace(y0, y1, max(2, round((y1 - y0) / 1.6)))
    zs = [z + 2.0 * k for k in range(levels + 1)]
    for a in xs:
        for b in ys:
            y.rod("galv", (a, b, z), (a, b, zs[-1] + 1.0), .024, 6)
    for h in zs[1:]:
        for more in (0, .5, 1.0):
            for a, b in ((ys[0], ys[0]), (ys[-1], ys[-1])):
                y.rod("galv", (x0, a, h + more), (x1, b, h + more), .024, 6)
            for a in (xs[0], xs[-1]):
                y.rod("galv", (a, ys[0], h + more), (a, ys[-1], h + more), .024, 6)
        y.box("plank", (xs[-1] - xs[0], .9, .045), ((xs[0] + xs[-1]) / 2, ys[0] + .45, h)), y.box("plank", (xs[-1] - xs[0], .9, .045), ((xs[0] + xs[-1]) / 2, ys[-1] - .45, h))
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for lo, hi in zip(zs, zs[1:]):
            for yy in (ys[0], ys[-1]):
                y.rod("galv", (a, yy, lo if i % 2 else hi), (b, yy, hi if i % 2 else lo), .022, 6)


def people(scene, where):
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import props_scale
    from fresing_render.core import props_detail
    vest = None
    for (x, yy, turn, pose, look, remote) in where:
        me = props_scale.make_mesh("PERSON", "man", {**props_detail.PERSON_DEFAULTS, "pose": pose, "outfit": "OFFSHORE", "gloves": True, "look": look}, scene=scene)
        ob = bpy.data.objects.new("man", me)
        scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation((x, yy, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        props_scale.ensure_modifier(ob, scene)

        for i, m in enumerate(me.materials):                         # his picture: men in yellow
            if m is not None and "cloth_orange" in m.name:
                if vest is None:
                    vest = m.copy()
                    b = next(q for q in vest.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
                    for k in list(b.inputs["Base Color"].links):
                        vest.node_tree.links.remove(k)
                    b.inputs["Base Color"].default_value = (.72, .62, .02, 1)
                me.materials[i] = vest
        if remote:
            y = Yard(scene)
            y.mats = {"remote": material("remote", (.75, .45, .02), .4), "knob": material("knob", (.02, .02, .02), .4)}
            M = ob.matrix_world
            p = M @ Matrix.Translation((0, -.42, 1.10))
            R = np.array(M.to_3x3())
            y.box("remote", (.34, .20, .12), tuple(p.translation), R)
            for s in (-.09, .09):
                y.rod("knob", tuple(p @ Vector((s, 0, .05))), tuple(p @ Vector((s, -.01, .13))), .014)
            y.done()


def behind(scene):
    """The yard far behind: two halls with ribs and doors, containers, lamp posts."""
    y = Yard(scene)
    y.mats = {"hall": material("hall", (.36, .40, .43), .6, 0, .12), "roof": material("roof", (.16, .17, .18), .7), "door": material("hall door", (.10, .20, .30), .5), "box a": material("box a", (.32, .06, .04), .5, 0, .2),
              "box b": material("box b", (.05, .14, .22), .5, 0, .2), "post": material("post", (.4, .4, .4), .5)}
    for x0, yy, long, high in ((-150, 95, 90, 19), (-48, 120, 70, 14), (-250, 60, 70, 22)):
        y.box("hall", (long, 40, high), (x0 + long / 2, yy + 20, high / 2)), y.box("roof", (long + 1, 41, .8), (x0 + long / 2, yy + 20, high + .4))
        for k in range(int(long / 1.2)):
            y.box("hall", (.35, .16, high), (x0 + 1.2 * k + .6, yy - .05, high / 2))
        for k in range(int(long // 24)):
            y.box("door", (11, .5, high * .66), (x0 + 13 + 24 * k, yy, high * .33))
    dice = random.Random(3)
    for k in range(16):
        for h in range(dice.choice((1, 2, 2, 3))):
            y.box(dice.choice(("box a", "box b")), (6.06, 2.44, 2.59), (-105 + 6.6 * k, 62 + 3 * (k % 2), 1.3 + 2.6 * h))
    for k in range(5):
        y.rod("post", (-140 + 38 * k, 52, 0), (-140 + 38 * k, 52, 24), .16), y.box("post", (2.6, .5, .3), (-140 + 38 * k, 52, 24))
    y.done()


def build(scene, level="close", crane=True):
    import bpy
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import spmt_frame as F
    sp = V.new("spmt", lines=20, trains="two", beside="apart", gap=GAP, height=HEIGHT, packs=1, pack_at="front", marks=["numbers", "beacons"], wear="used", dirt=.22)
    S.put(scene, sp, level)
    lay = F.FRAME.layout(sp)
    y = Yard(scene)
    y.mats = {"blue": material("blue steel", (.018, .085, .33), .42, 0, .22), "timber": material("timber", (.36, .23, .12), .8, 0, .4), "hull red": material("hull red", (.30, .052, .034), .55, 0, .28, (6.0, 2.2)),
              "hull grey": material("hull grey", (.33, .36, .37), .5, 0, .20, (6.0, 2.2)), "inside": material("inside", (.33, .11, .055), .7, 0, .3), "galv": material("galv", (.5, .51, .52), .4, .8),
              "plank": material("plank", (.42, .30, .17), .85, 0, .3), "steel": material("bare steel", (.35, .35, .35), .35, 1), "tensioner": material("tensioner", (.55, .03, .02), .4), "sign": material("sign", (.8, .8, .78), .4)}
    hull(y), supports(y, lay)
    link = link_mesh()
    link.materials.append(material("chain", (.09, .085, .08), .45, .8))
    eyes = [e for e in lay.eyes() if abs(abs(e[1]) - lay.wide / 2) < .01]
    for s in (1, -1):
        row = sorted((e for e in eyes if e[1] * s > 0), key=lambda e: -e[0])
        for k, up in ((4, 1.6), (6, -1.6), (10, 1.8), (13, -1.8), (17, 1.5), (20, -1.5)):
            e = row[k]
            x = e[0] + up
            z = 3.0 if k > 4 else 4.6
            yy = half_breadth(x - AFT, z)
            if yy > .3:
                chain(scene, y, (e[0], e[1] + s * .03, e[2]), (x, s * (yy + .03), KEEL + z), link)
                y.box("hull grey", (.22, .05, .22), (x, s * (yy + .02), KEEL + z))
    d = KEEL + DEEP
    scaffold(y, AFT + .8, AFT + 10.4, -4.6, 4.6, d, 2), scaffold(y, AFT + 13.0, AFT + 20.2, -1.9, 1.9, d, 1)
    y.done()
    front = lay.x1 + lay.pack_long
    people(scene, [(front + 1.6, -4.4, 60, "PANEL", 0, True), (front - 4.4, -6.2, 100, "POINTING", 1, False), (-9.5, -6.3, 170, "STANDING", 2, False), (front + 2.8, 3.4, -20, "WALKING", 3, False)])
    behind(scene)
    if crane:
        from fresing_render.blender import lifting
        folder = os.path.join(S.ROOT, "fresing_render", "data", "lifting", "AT-250", "AT-250.json")
        world, cam, view, have = scene.world, scene.camera, scene.view_settings, set(scene.objects)
        keep = {k: getattr(view, k) for k in ("view_transform", "look", "exposure", "gamma")}
        c = lifting.place(bpy.context, folder, (-30.0, 24.0, 0.0), math.radians(188))
        lifting.apply_pose(scene, c, "Working")
        lifting.set_values(scene, c, {"Slew": 62.0})
        scene.world, scene.camera, scene.render.film_transparent = world, cam, False      # an import brings its own light and camera
        for k, v in keep.items():
            setattr(view, k, v)
        for o in [o for o in scene.objects if o not in have and (o.type in ("LIGHT", "CAMERA") or o.is_shadow_catcher or max(o.dimensions) > 90)]:
            print("away:", o.name)
            bpy.data.objects.remove(o)
        print("crane", lifting.values(scene, c), flush=True)
    return lay


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="proof")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--no-crane", action="store_true")
    a = p.parse_args(argv)
    scene, cam, sun = S.ready(a.samples)
    build(scene, a.level, not a.no_crane)
    S.grey(scene, a.grey)
    os.makedirs(a.out, exist_ok=True)
    for k, c in enumerate(a.cam or ["15,-13.5,1.7 -8,1.5,6.0 27 .68"]):
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.name}{k + 1}.jpg"), *S.cam_text(c), a.width, turn=30)


if __name__ == "__main__":
    main()
