"""Study 0806: how animals are stored and drawn. Per kind ONE object: its mesh = one point per animal, a Geometry Nodes tree
that reads place, turn and pose of every animal at the frame shown out of a hidden table (frames x animals points), and
puts the ready-made pose shapes there as instances. No keys, no armatures, no Python while playing; Cycles keeps every pose
once in memory however many animals show it."""

import math

import numpy as np


def material(bpy, name, coat=False, rough=0.75, wing=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = rough
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    if not coat:
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
        return m
    # the cow's coat: black patches from a noise in the rest shape, another cut per animal (``seed``)
    r = nt.nodes.new("ShaderNodeAttribute")
    r.attribute_name = "rest"
    s = nt.nodes.new("ShaderNodeAttribute")
    s.attribute_type, s.attribute_name = "INSTANCER", "seed"
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "4D"
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.15, 2.0
    nt.links.new(r.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(s.outputs["Fac"], n.inputs["W"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[1].position = 0.495, 0.51
    e[0].color, e[1].color = (0.014, 0.011, 0.010, 1), (0.66, 0.62, 0.56, 1)
    nt.links.new(n.outputs[0], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(a.outputs["Alpha"], mix.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[6])
    nt.links.new(a.outputs["Color"], mix.inputs[7])
    # dirt and hair: a fine streaky noise
    h = nt.nodes.new("ShaderNodeTexNoise")
    h.inputs["Scale"].default_value = 60.0
    nt.links.new(r.outputs["Vector"], h.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.006
    nt.links.new(h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    if "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = 0.04
    return m


def shapes(bpy, scene, name, poses, mat):
    """The pose shapes (points, faces, colours rgb or rgba, rest points or None) in a collection of their own that is never drawn itself."""
    col = bpy.data.collections.new(name)
    for i, (p, f, c, rest) in enumerate(poses):
        me = bpy.data.meshes.new(f"{name} {i:03d}")
        me.from_pydata(np.asarray(p).tolist(), [], f)
        c = np.asarray(c, np.float32)
        if c.shape[1] == 3:
            c = np.c_[c, np.ones(len(c), np.float32)]
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
        if rest is not None:
            me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rest, np.float32).ravel())
        me.shade_smooth()
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        col.objects.link(ob)
    return col


def table(bpy, scene, name, col, pos, rot, pose, scale=None, seed=None, first=1):
    """pos, rot (F, N, 3), pose (F, N), scale, seed (N,). ``first`` = the frame of row 0."""
    F, N = pose.shape
    tm = bpy.data.meshes.new(name + " table")
    tm.vertices.add(F * N)
    tm.vertices.foreach_set("co", np.asarray(pos, np.float32).ravel())
    tm.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rot, np.float32).ravel())
    tm.attributes.new("pose", "INT", "POINT").data.foreach_set("value", np.asarray(pose, np.int32).ravel())
    to = bpy.data.objects.new(name + " table", tm)
    scene.collection.objects.link(to)
    to.hide_render = to.hide_viewport = True
    me = bpy.data.meshes.new(name)
    me.vertices.add(N)
    me.attributes.new("size", "FLOAT", "POINT").data.foreach_set("value", np.asarray(np.ones(N) if scale is None else scale, np.float32))
    me.attributes.new("seed", "FLOAT", "POINT").data.foreach_set("value", np.asarray(np.arange(N) * 1.7 if seed is None else seed, np.float32))
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, k = ng.nodes.new, ng.links.new
    gi, go = n("NodeGroupInput"), n("NodeGroupOutput")
    t = n("GeometryNodeInputSceneTime")

    def math_(op, a, b=None, c=None):
        m = n("ShaderNodeMath")
        m.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                k(v, m.inputs[i])
        return m.outputs[0]

    row = math_("MINIMUM", math_("MAXIMUM", math_("FLOOR", math_("SUBTRACT", t.outputs["Frame"], first)), 0), F - 1)
    idx = math_("ADD", math_("MULTIPLY", row, N), n("GeometryNodeInputIndex").outputs[0])
    oi = n("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = to

    def sample(kind, attr):
        s = n("GeometryNodeSampleIndex")
        s.data_type = kind
        k(oi.outputs["Geometry"], s.inputs["Geometry"])
        k(idx, s.inputs["Index"])
        if attr is None:
            k(n("GeometryNodeInputPosition").outputs[0], s.inputs["Value"])
        else:
            a = n("GeometryNodeInputNamedAttribute")
            a.data_type = kind
            a.inputs["Name"].default_value = attr
            k(a.outputs["Attribute"], s.inputs["Value"])
        return s.outputs["Value"]

    sp = n("GeometryNodeSetPosition")
    k(gi.outputs[0], sp.inputs["Geometry"])
    k(sample("FLOAT_VECTOR", None), sp.inputs["Position"])
    ci = n("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True
    ins = n("GeometryNodeInstanceOnPoints")
    k(sp.outputs[0], ins.inputs["Points"])
    k(ci.outputs[0], ins.inputs["Instance"])
    ins.inputs["Pick Instance"].default_value = True
    k(sample("INT", "pose"), ins.inputs["Instance Index"])
    k(sample("FLOAT_VECTOR", "rot"), ins.inputs["Rotation"])
    sz = n("GeometryNodeInputNamedAttribute")
    sz.data_type = "FLOAT"
    sz.inputs["Name"].default_value = "size"
    k(sz.outputs["Attribute"], ins.inputs["Scale"])
    k(ins.outputs[0], go.inputs[0])
    m = ob.modifiers.new("Life", "NODES")
    m.node_group = ng
    return ob


# ------------------------------------------------------------------------------------------------ the gulls' pose list
PH = 24                                              # pictures of one wing beat


def gull_poses(gull):
    """0–23 steady beat, 24–47 half beat (blending into the glide), 48–71 take-off beat with hanging legs, 72–76 glides,
    77–84 standing (head turns), 85–88 crouch and unfold."""
    P = [gull.mesh(gull.flap(i / PH)) for i in range(PH)]
    P += [gull.mesh(gull.flap(i / PH, 0.45)) for i in range(PH)]
    P += [gull.mesh({**gull.flap(i / PH, 1.35), "legs": 0.55, "neck": 0.25, "spread": 0.9}) for i in range(PH)]
    P += [gull.mesh(dict(inner=14 + d, hand=-6 + 0.6 * d, sweep=0.10 + 0.05 * abs(d))) for d in (-4, -2, 0, 2, 4)]
    S = dict(fold=1.0, neck=1.0, legs=1.0)
    P += [gull.mesh({**S, "look": a, "neck": nk}) for a, nk in ((0, 1), (18, 1), (38, 1), (60, 1), (-20, 1), (-42, 1), (0, .78), (-62, 1))]
    P += [gull.mesh(dict(fold=1.0, neck=0.8, legs=1.0, crouch=0.6)),
          gull.mesh(dict(fold=0.55, neck=0.6, legs=1.0, crouch=0.8, inner=35, hand=35)),
          gull.mesh({**gull.flap(0.02, 1.3), "fold": 0.18, "neck": 0.5, "legs": 1.0, "crouch": 0.3}),
          gull.mesh({**gull.flap(0.22, 1.35), "legs": 0.8, "neck": 0.35, "spread": 0.9})]
    return [(p, f, c, None) for p, f, c in P]


GLIDE, STAND, UP = 72, 77, 85


def box_push(p, boxes, reach):
    """A push away from the boxes (lo, hi) for points nearer than ``reach``; also the nearest distance."""
    out, near = np.zeros_like(p), np.full(len(p), 1e9)
    for lo, hi in boxes:
        c = np.clip(p, lo, hi)
        d = p - c
        n = np.linalg.norm(d, axis=1)
        inside = n < 1e-6
        if inside.any():
            mid = (np.array(lo) + np.array(hi)) / 2
            d[inside] = p[inside] - mid + (0, 0, 1.0)
        near = np.minimum(near, n)
        w = np.clip(1 - n / reach, 0, 1) ** 2
        out += d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None] * w[:, None]
    return out, near


def fly(n, seconds, fps, centre, radius, height, boxes, seed=1, speed=11.0, warm=12.0, keep=6.0, eye=None, start=None,
        eye_keep=9.0):
    """Gulls round a ship: each flies at about ``speed`` through the air, circles an own ring round ``centre``, turns by
    banking (never tighter than 45 degrees), keeps ``keep`` m from the boxes, from the others and from the camera, glides and
    puts in a few wing beats when it has to climb or has glided long enough. Returns pos, rot, pose per frame."""
    g = np.random.default_rng(seed)
    sub = 2
    dt = 1.0 / (fps * sub)
    ang = g.uniform(0, 2 * np.pi, n)
    R = np.stack([np.asarray(radius)[0] * g.uniform(0.75, 1.25, n), np.asarray(radius)[1] * g.uniform(0.75, 1.3, n)], 1)
    zt = g.uniform(height[0], height[1], n)
    turn = np.where(g.random(n) < 0.7, 1.0, -1.0)
    p = np.stack([centre[0] + R[:, 0] * np.cos(ang), centre[1] + R[:, 1] * np.sin(ang), zt], 1) if start is None else np.array(start, float)
    v = np.stack([-np.sin(ang) * turn, np.cos(ang) * turn, 0 * ang], 1) * speed
    sp = speed * g.uniform(0.88, 1.12, n)
    bank, ph = np.zeros(n), g.uniform(0, 1, n)
    amp, left = np.zeros(n), g.uniform(0, 4, n)
    flapping = g.random(n) < 0.4
    hz = g.uniform(2.5, 3.1, n)                      # beats a second (herring gull 2.5 +- 0.33, up to 3.3)
    fr = g.uniform(0.05, 0.16, (n, 3))
    fp = g.uniform(0, 6.28, (n, 3))
    F = int(round(seconds * fps))
    steps_w = int(warm / dt)
    pos, rot, pose = np.zeros((F, n, 3)), np.zeros((F, n, 3)), np.zeros((F, n), int)
    near_all = np.full(n, 1e9)
    for s in range(-steps_w, F * sub):
        t = s * dt
        rel = p - np.array([centre[0], centre[1], 0])
        a = np.arctan2(rel[:, 1] / R[:, 1], rel[:, 0] / R[:, 0])
        rr = np.hypot(rel[:, 0] / R[:, 0], rel[:, 1] / R[:, 1])
        aim = a + turn * 0.55
        k = 0.72 + 0.28 * np.sin(6.28 * fr[:, 0] * t + fp[:, 0])
        want = np.stack([centre[0] + R[:, 0] * k * np.cos(aim), centre[1] + R[:, 1] * k * np.sin(aim),
                         zt + 3.0 * np.sin(6.28 * fr[:, 1] * t + fp[:, 1])], 1) - p
        want /= np.maximum(np.linalg.norm(want, axis=1), 1e-6)[:, None]
        ahead = p + v * 1.1
        push, _ = box_push(ahead, boxes, 16.0)
        push2, near = box_push(p, boxes, keep + 4.0)
        want += 4.0 * push + 6.0 * push2
        d = p[:, None] - p[None]
        dd = np.linalg.norm(d, axis=2) + np.eye(n) * 1e3
        want += (d / dd[..., None] * (np.clip(1 - dd / 5.0, 0, 1) ** 2)[..., None]).sum(1) * 2.5
        if eye is not None:
            e = p - np.asarray(eye)
            en = np.linalg.norm(e, axis=1)
            want += e / en[:, None] * (np.clip(1 - en / (2 * eye_keep), 0, 1) * 4)[:, None]
        want /= np.maximum(np.linalg.norm(want, axis=1), 1e-6)[:, None]
        h = np.arctan2(v[:, 1], v[:, 0])
        dh = (np.arctan2(want[:, 1], want[:, 0]) - h + np.pi) % (2 * np.pi) - np.pi
        tgt = np.clip(dh * 1.1, -0.72, 0.72)         # bank up to 41 degrees
        bank += np.clip(tgt - bank, -1.3 * dt, 1.3 * dt)
        h = h + 9.81 * np.tan(bank) / sp * dt        # a banked turn: nothing slides sideways
        climb = np.clip(want[:, 2] * 0.5, -0.22, 0.20)
        cl = np.arcsin(np.clip(v[:, 2] / np.maximum(np.linalg.norm(v, axis=1), 1e-6), -1, 1))
        cl += np.clip(climb - cl, -0.5 * dt, 0.5 * dt)
        v = np.stack([np.cos(h) * np.cos(cl), np.sin(h) * np.cos(cl), np.sin(cl)], 1) * sp[:, None]
        p = p + v * dt
        left -= dt
        flip = left < 0
        flapping = np.where(flip, ~flapping, flapping)
        left = np.where(flip, np.where(flapping, g.uniform(1.2, 3.2, n), g.uniform(1.5, 5.0, n)), left)
        on = flapping | (cl > 0.07)
        amp += np.clip(on * 1.0 - amp, -2.2 * dt, 2.8 * dt)
        ph = np.where(amp > 0.02, (ph + hz * dt) % 1.0, 0.13)
        if s >= 0 and s % sub == 0:
            f = s // sub
            near_all = np.minimum(near_all, near)
            pos[f] = p + np.stack([0 * ph, 0 * ph, 0.018 * amp * -np.cos(6.28 * ph)], 1)
            rot[f] = np.stack([-bank, -cl * 0.8 - 0.03, h], 1)
            i = (ph * PH).astype(int) % PH
            gl = GLIDE + np.clip(np.round(2 + 1.8 * np.sin(6.28 * fr[:, 2] * 3 * t + fp[:, 2])), 0, 4).astype(int)
            pose[f] = np.where(amp > 0.72, i, np.where(amp > 0.12, i + PH, gl))
    return pos, rot, pose, near_all


def choose(pos, near, n, clear, apart, eye, at, half):
    """Which of the flown birds are shown: whole way ``clear`` m from every part and never within ``apart`` m of another
    chosen one or 14 m of the lens; first those that are longest in the picture, a few of them near."""
    e = pos - np.asarray(eye)
    dist = np.linalg.norm(e, axis=2)
    look = np.asarray(at, float) - np.asarray(eye)
    look /= np.linalg.norm(look)
    seen = ((e @ look) / dist > math.cos(math.radians(half))).mean(0)
    score = seen * (1.0 + 14.0 / dist.mean(0))
    out = []
    for i in np.argsort(-score):
        if near[i] < clear or dist[:, i].min() < 14 or len(out) >= n:
            continue
        if out and np.linalg.norm(pos[:, out] - pos[:, i:i + 1], axis=2).min() < apart:
            continue
        out.append(int(i))
    return out


def flush(ground, seconds, fps, alarm, away, seed=1, look_hz=0.35, room=1.1, tries=80):
    """Gulls that stand (``ground`` = (n, 3) places, heading of the wind) and fly up: each at its own moment ``alarm`` (s).
    A crouch of 0.2 s, a jump, then steep strong beats that ease into steady flight away from the danger, into the wind. A bird whose way would come
    within ``room`` m of one before it gets another way (heading, climb, turn)."""
    g = np.random.default_rng(seed)
    n = len(ground)
    F = int(round(seconds * fps))
    pos, rot, pose = np.zeros((F, n, 3)), np.zeros((F, n, 3)), np.zeros((F, n), int)
    for i in range(n):
        best = None
        looks = g.integers(0, 7, 40)
        stand_h = ground[i, 3] + g.normal(0, 0.2)
        for attempt in range(tries):
            hd = away[i] + g.normal(0, 0.10 + 0.012 * attempt)
            p = np.array(ground[i, :3]) + (0, 0, 0.235)
            turn = (hd - stand_h + np.pi) % (2 * np.pi) - np.pi
            v = np.zeros(3)
            ph, side = 0.0, g.choice([-1, 1])
            hz0 = g.uniform(4.1, 4.7)
            climb0, cruise = math.radians(g.uniform(34, 48)), g.uniform(8.5, 10.5)
            q = p.copy()
            for f in range(F):
                t = f / fps - alarm[i]
                if t < -0.45:
                    # one look a while, never a flicker
                    pose[f, i] = STAND + looks[int((f / fps) * look_hz * 2.2 + i * 0.37) % 40]
                    pos[f, i], rot[f, i] = p, (0, 0, stand_h)
                    continue
                if t < 0:                                # it has seen it: the head up, turns the body, crouches, opens
                    k = min(1.0, (t + 0.45) / 0.30)
                    st = 0 if t < -0.22 else (1 if t < -0.13 else (2 if t < -0.05 else 3))
                    pose[f, i] = STAND if st == 0 else UP + st - 1
                    low = (0, 0.051, 0.068, 0.026)[st]
                    pos[f, i], rot[f, i] = p - (0, 0, low), (0, -0.25 * (st == 3), stand_h + turn * k * k * (3 - 2 * k))
                    q = p.copy()
                    v = np.array([math.cos(hd) * 1.6, math.sin(hd) * 1.6, 2.6])
                    continue
                u = min(t / 2.4, 1.0)
                c = climb0 * (1 - u) ** 1.2 + math.radians(6) * u
                sp = 3.2 + (cruise - 3.2) * (1 - math.exp(-t / 0.9))
                bank = side * 0.42 * math.sin(min(1.0, max(0.0, t - 0.7) / 2.2) * math.pi)
                hd += 9.81 * math.tan(bank) / max(sp, 5.0) / fps
                w = np.array([math.cos(hd) * math.cos(c), math.sin(hd) * math.cos(c), math.sin(c)]) * sp
                v += (w - v) * min(1.0, 7.0 / fps)
                q = q + v / fps
                hz = hz0 + (2.9 - hz0) * u
                ph = (0.25 + ph) if t < 1.5 / fps else (ph + hz / fps) % 1.0
                j = int(ph * PH) % PH
                pose[f, i] = j + (2 * PH if t < 0.85 else 0)
                pos[f, i] = q
                rot[f, i] = (-bank, -(c * 0.55 + 0.35 * math.exp(-t / 0.5)), hd)
            gap = np.linalg.norm(pos[:, :i] - pos[:, i:i + 1], axis=2).min() if i else 9.0
            if best is None or gap > best[0]:
                best = (gap, pos[:, i].copy(), rot[:, i].copy(), pose[:, i].copy())
            if gap > room:
                break
        pos[:, i], rot[:, i], pose[:, i] = best[1:]
    return pos, rot, pose


def shoal(n, seconds, fps, pile_r, z, seed=1, L=0.3, ring=2.6, keep=0.7, start=None, zfloor=-1e9, turn_at=None, warm=14.0, spread=1.0):
    """A shoal round a pile (at the origin): every fish follows its 7 nearest neighbours (keeps off, swims the same way, stays
    close), circles the pile ``ring`` m outside its steel and never comes nearer than ``keep``; now and then a turn runs
    through the shoal. The tail's beat follows the speed: 0.65 body lengths a beat."""
    g = np.random.default_rng(seed)
    dt = 1.0 / fps
    a0 = start if start is not None else 0.0
    a = a0 + g.normal(0, 0.45 * spread, n)
    r = pile_r + ring + g.normal(0, 0.55, n)
    p = np.stack([np.cos(a) * r, np.sin(a) * r, z + g.normal(0, 0.95 * spread, n)], 1)
    v = np.stack([-np.sin(a), np.cos(a), 0 * a], 1) * 0.8
    ph = g.uniform(0, 1, n)
    size = np.clip(g.normal(1.0, 0.10, n), 0.75, 1.3)
    sgn = np.ones(n)
    F, Wm = int(round(seconds * fps)), int(warm * fps)
    pos, rot, pose = np.zeros((F, n, 3)), np.zeros((F, n, 3)), np.zeros((F, n), int)
    gap = 1e9
    head, prev = np.arctan2(v[:, 1], v[:, 0]), None
    for s in range(-Wm, F):
        t = s * dt
        d = p[None] - p[:, None]
        dd = np.sqrt((d ** 2).sum(2)) + np.eye(n) * 1e3
        nb = np.argpartition(dd, 7, axis=1)[:, :7]
        ii = np.arange(n)[:, None]
        dn, dv = dd[ii, nb], d[ii, nb]
        sep = -(dv / dn[..., None] * np.clip(1 - dn / (1.15 * L), 0, 1)[..., None]).sum(1)
        ali = v[nb].mean(1) - v
        coh = dv.mean(1)
        rr = np.hypot(p[:, 0], p[:, 1])
        out = np.stack([p[:, 0] / rr, p[:, 1] / rr, 0 * rr], 1)
        tang = np.stack([-out[:, 1], out[:, 0], 0 * rr], 1) * sgn[:, None]
        if turn_at is not None:
            sgn = np.where(t > turn_at + 0.09 * (np.arctan2(p[:, 1], p[:, 0]) - a0 + 3.14) % 1.6, -1.0, 1.0)
        dr = rr - (pile_r + ring)
        acc = 9.0 * sep + 2.2 * ali + 0.55 * coh + 1.1 * (tang * 0.62 - v) - 0.45 * out * np.clip(dr, -2, 2)[:, None]
        acc += out * (np.clip(1 - (rr - pile_r - keep) / 1.0, 0, 3) * 5.0)[:, None]
        acc[:, 2] += 0.22 * (z - p[:, 2]) - 0.8 * v[:, 2] + np.clip(zfloor + 0.8 - p[:, 2], 0, 2) * 5
        acc += np.stack([np.sin(1.3 * p[:, 1] + 0.7 * t), np.sin(1.1 * p[:, 2] + 0.6 * t + 2), 0.5 * np.sin(0.9 * p[:, 0] + 0.8 * t + 4)], 1) * 0.35
        v = v + np.clip(acc, -6, 6) * dt
        sp = np.linalg.norm(v, axis=1)
        v *= (np.clip(sp, 0.35, 1.2) / sp)[:, None]
        p = p + v * dt
        sp = np.linalg.norm(v, axis=1)
        h = np.arctan2(v[:, 1], v[:, 0])
        dh = (h - head + np.pi) % (2 * np.pi) - np.pi
        step = np.clip(dh * 8 * dt, -5 * dt, 5 * dt)
        head = head + step
        ph = (ph + sp / (0.65 * L * size) * dt) % 1.0
        if s >= 0:
            pos[s] = p
            pit = np.arcsin(np.clip(v[:, 2] / sp, -0.6, 0.6))
            w = step / dt
            rot[s] = np.stack([np.clip(-0.10 * w, -0.35, 0.35), -pit, head], 1)
            b = np.clip(np.round(w / 1.6), -1, 1).astype(int) + 1
            pose[s] = b * 16 + (ph * 16).astype(int) % 16
            gap = min(gap, float((rr - pile_r).min()))
    return pos, rot, pose, size, gap


def fish_poses(fish, kind):
    return [(*fish.mesh(kind, i / 16, b), None) for b in (0.28, 0.0, -0.28) for i in range(16)]


# ------------------------------------------------------------------------------------------------------- the cows
def cow_colours(R):
    c = np.zeros((len(R), 4), np.float32)
    for k, col in ((1, (.03, .025, .02)), (2, (.10, .075, .07)), (3, (.50, .30, .26)), (4, (.62, .58, .52)), (5, (.02, .018, .016))):
        c[R == k] = (*col, 1.0)
    return c


WALK = 40                                            # pictures of one stride


def cow_poses(cow, rest):
    """0–39 the walk, 40–71 grazing (the muzzle works, the head swings), 72–87 standing with a lazy look and a swishing tail."""
    P = [cow.pose(rest, phase=i / WALK, swish=8 * math.sin(6.28 * i / WALK)) for i in range(WALK)]
    P += [cow.pose(rest, graze=1.0, sway=11 * math.sin(6.28 * i / 32), nod=3.0 * math.sin(6.28 * i * 4 / 32),
                   swish=22 * math.sin(6.28 * i / 32 + 1)) for i in range(32)]
    P += [cow.pose(rest, sway=26 * math.sin(6.28 * i / 16), nod=2 * math.sin(6.28 * i / 8), swish=30 * math.sin(6.28 * i / 16)) for i in range(16)]
    return [(p, f, cow_colours(r), r0) for p, f, r, r0 in P]


def herd(rows, seconds, fps, ground, stride=1.6, seed=3):
    """rows: (x, y, heading, what "walk" / "graze" / "stand", size). ``ground(x, y)`` = the height. A walking cow
    moves on one picture of its stride per film frame (0.96 m/s at 24 a second), so its feet stay exactly where they stand."""
    g = np.random.default_rng(seed)
    F, n = int(round(seconds * fps)), len(rows)
    pos, rot, pose = np.zeros((F, n, 3)), np.zeros((F, n, 3)), np.zeros((F, n), int)
    for i, (x, y, h, what, size) in enumerate(rows):
        o = g.integers(0, WALK) / WALK
        for f in range(F):
            t = f / fps
            s = stride * size * f / WALK if what == "walk" else 0.0
            px, py = x + math.cos(h) * s, y + math.sin(h) * s
            a, b = 0.6 * size, 0.2 * size
            c, d = math.cos(h), math.sin(h)
            zf, zb = ground(px + c * a, py + d * a), ground(px - c * a, py - d * a)
            zl, zr = ground(px - d * b, py + c * b), ground(px + d * b, py - c * b)
            pos[f, i] = (px, py, (zf + zb) / 2 - 0.01)
            rot[f, i] = (math.atan2(zl - zr, 2 * b), -math.atan2(zf - zb, 2 * a), h)
            if what == "walk":
                pose[f, i] = int(f + round(o * WALK)) % WALK
            elif what == "graze":
                pose[f, i] = WALK + int(((t / 3.4 + o) % 1) * 32)
            else:
                pose[f, i] = WALK + 32 + int(((t / 6.0 + o) % 1) * 16)
    return pos, rot, pose
